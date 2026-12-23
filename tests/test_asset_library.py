"""Offline library tests with tiny generated glTF 2.0 documents."""
import base64
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from scripts import asset_library as library


TRIANGLE = struct.pack("<9f3H", 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 2)
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


def basic():
    return {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(TRIANGLE)}],
        "bufferViews": [{"buffer": 0, "byteLength": 36},
                        {"buffer": 0, "byteOffset": 36, "byteLength": 6}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
                      {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "nodes": [{"mesh": 0}], "scenes": [{"nodes": [0]}], "scene": 0,
    }


def glb(doc=None, data=TRIANGLE):
    meta = json.dumps(doc or basic()).encode()
    meta += b" " * (-len(meta) % 4)
    data += bytes(-len(data) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(meta)+len(data), len(meta), b"JSON")
            + meta + struct.pack("<I4s", len(data), b"BIN\0") + data)


class AssetLibrary(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, name, value):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())
        return p

    def scan(self, **kwargs):
        return library.catalogue(self.root, **kwargs)

    def test_packed_parts_and_generated_copy_count_once(self):
        raw = glb()
        packed = base64.b64encode(raw)
        name = "assets-b64/static/models/prop.glb.b64.part"
        self.put(name+"001", packed[71:])
        self.put(name+"000", packed[:71])
        summary = self.scan()
        self.assertEqual(summary["errors"], [])
        m, = summary["models"]
        self.assertEqual(m["path"], "static/models/prop.glb")
        self.assertEqual(m["sha256"], library.digest(raw))
        self.assertEqual(m["triangles"], 1)
        self.assertEqual(m["size_bytes"], len(raw))
        self.assertEqual(len(m["package"]["files"]), 2)
        self.put(m["path"], raw)
        duplicate, = self.scan()["models"]
        self.assertEqual(duplicate["warnings"], ["license_unconfirmed"])
        doc = basic()
        doc["asset"]["generator"] = "Studio rig adaptation"
        self.put(m["path"], glb(doc))
        runtime, = self.scan()["models"]
        self.assertNotEqual(runtime["sha256"], runtime["package"]["sha256"])
        self.assertIn("runtime_differs_from_package", runtime["warnings"])

    def test_corrupt_or_missing_parts_fail_despite_good_runtime_copy(self):
        self.put("static/a.glb", glb())
        self.put("assets-b64/static/a.glb.b64", b"!!!")
        self.put("assets-b64/static/b.glb.b64.part000", b"QQ")
        self.put("assets-b64/static/b.glb.b64.part002", b"==")
        self.put("assets-b64/static/c.glb.b64", base64.b64encode(glb()))
        self.put("assets-b64/static/c.glb.b64.part000", base64.b64encode(glb()))
        valid = glb()
        self.put("assets-b64/static/d.glb.b64", base64.encodebytes(valid))
        report = self.scan()
        self.assertEqual(report["summary"]["errors"], 3)
        self.assertEqual([m["path"] for m in report["models"]], ["static/d.glb"])

    def test_brand_and_figure_packages_start_at_one_and_reject_gaps(self):
        raw = glb()
        packed = base64.encodebytes(raw)
        prefix = "assets-b64/static/models/brand-sneakers.glb.b64.part"
        self.put(prefix+"003", packed[139:])
        middle = self.put(prefix+"002", packed[67:139])
        first = self.put(prefix+"001", packed[:67])
        result = self.scan()
        self.assertEqual(result["errors"], [])
        model, = result["models"]
        self.assertEqual(model["sha256"], library.digest(raw))
        self.assertEqual(model["package"]["files"], [prefix+f"{i:03}" for i in (1, 2, 3)])
        middle.unlink()
        self.assertIn("part 2", self.scan()["errors"][0]["error"])
        first.unlink()
        self.assertIn("missing initial", self.scan()["errors"][0]["error"])

    def test_gltf_local_buffer_inline_and_packed_images(self):
        doc = basic()
        doc["buffers"][0]["uri"] = "a%20b.bin"
        doc["images"] = [{"uri": "data:image/png;base64," + base64.b64encode(PNG).decode()},
                         {"uri": "textures/test.png"}]
        doc["textures"] = [{"source": 0}, {"source": 1}]
        self.put("static/scenes/a b.bin", TRIANGLE)
        self.put("assets-b64/static/scenes/textures/test.png.b64", base64.b64encode(PNG))
        self.put("static/scenes/test.gltf", doc)
        model, = self.scan()["models"]
        self.assertEqual(len(model["sidecars"]), 2)
        self.assertEqual(model["sidecars"][0]["sha256"], library.digest(TRIANGLE))
        self.assertEqual(model["texture_bytes"], 2*len(PNG))
        self.assertEqual([i["width"] for i in model["image_info"]], [1, 1])

    def test_refuse_remote_uris_path_traversal_and_symlinks(self):
        secret = self.put("private.bin", TRIANGLE)
        link = self.root / "static/link.bin"
        link.parent.mkdir()
        link.symlink_to(secret)
        for uri in ("https://example.org/x", "file:///tmp/x", "%2e%2e/private.bin",
                    "../private.bin", "//server/share", "link.bin", "missing.bin"):
            with self.subTest(uri=uri):
                doc = basic()
                doc["buffers"][0]["uri"] = uri
                self.put("static/test.gltf", doc)
                self.assertEqual(self.scan()["summary"]["errors"], 1)

    def test_overflow_indices_animation_and_image_reference_errors_are_isolated(self):
        self.put("static/ok.glb", glb())
        self.put("static/truncated.glb", glb()[:-1])
        self.put("static/indices.glb", glb(data=TRIANGLE[:-2]+b"\x03\x00"))
        for i, patch in enumerate((
            {"bufferViews": [{"buffer": 0, "byteLength": 200}]},
            {"accessors": [{**basic()["accessors"][0], "count": 9999}]},
            {"animations": [{"channels": [{"sampler": 0}], "samplers": []}]},
            {"textures": [{"source": 12}]},
            {"skins": [{"joints": [0, 0]}]},
            {"images": [{"bufferView": 0, "mimeType": "image/png"}]},
            {"nodes": [{"mesh": 34}]},
        )):
            self.put(f"static/bad{i}.glb", glb({**basic(), **patch}))
        report = self.scan()
        self.assertEqual(report["summary"]["models"], 1)
        self.assertEqual(report["summary"]["errors"], 9)
        self.assertEqual(report["models"][0]["vertices"], 3)

    def test_animation_skin_and_extras(self):
        doc = basic()
        doc["asset"]["extras"] = {"nameUk": "Кубок", "lod": 1, "category": "award",
                                   "creator": "Orysa", "license": None}
        doc["skins"] = [{"joints": [1]}]
        doc["nodes"] = [{"mesh": 0, "skin": 0}, {}]
        data = TRIANGLE + bytes(2) + struct.pack("<3f", 0, 1, 2) + bytes(12) + struct.pack("<4f", 1, 0, 0, 0)*3
        doc["buffers"][0]["byteLength"] = len(data)
        for start, length, kind, shape in ((44, 12, 5126, "SCALAR"), (56, 12, 5121, "VEC4"), (68, 48, 5126, "VEC4")):
            doc["accessors"].append({"count": 3, "type": shape, "componentType": kind,
                                     "bufferView": len(doc["bufferViews"])})
            doc["bufferViews"].append({"buffer": 0, "byteOffset": start, "byteLength": length})
        doc["meshes"][0]["primitives"][0]["attributes"].update(JOINTS_0=3, WEIGHTS_0=4)
        doc["accessors"][2].update(min=[0], max=[2])
        doc["animations"] = [{"name": "Rise", "samplers": [{"input": 2, "output": 0}],
                              "channels": [{"sampler": 0, "target": {"node": 1, "path": "translation"}}]}]
        self.put("assets3d/award.lod1.glb", glb(doc, data))
        model, = self.scan()["models"]
        self.assertEqual(model["joints"], 1)
        self.assertEqual(model["skinned_meshes"], 1)
        self.assertEqual(model["clips"], [{"name": "Rise", "channels": 1, "end_seconds": 2}])
        self.assertEqual(model["metadata"]["lod"], 1)
        self.assertIsNone(model["license"])

    def test_exact_manifest_match_and_escaped_html(self):
        source = {"origin": "Example", "license": "CC0-1.0"}
        labels = {"static/a.glb": {"source": "sample"}, "static/gone.glb": {}}
        self.put("assets3d/manifest.json", {"schema": 1, "sources": {"sample": source}, "models": labels})
        self.put("static/a.glb", glb())
        unsafe = "</script><img src=x onerror=alert(1)>"
        doc = basic()
        doc["asset"]["extras"] = {"nameUk": unsafe}
        self.put("assets3d/a.glb", glb(doc))
        report = self.scan()
        self.assertIsNone(report["models"][0]["license"])
        self.assertEqual(report["models"][1]["license"], "CC0-1.0")
        self.assertEqual(self.scan(require_listed=True)["summary"]["errors"], 1)
        html = library.report_html(report)
        self.assertNotIn(unsafe, html)
        self.assertIn("default-src 'none'", html)
        self.assertEqual(report, json.loads(html.split('id="data">')[1].split("</script>")[0]))

    def test_cli_exit_codes_and_determinism(self):
        out = self.root / "output"
        args = ["--root", str(self.root), "--json", str(out/"report.json"), "--html", str(out/"report.html")]
        with redirect_stderr(StringIO()):
            self.assertEqual(library.main(args), 1)
            self.put("static/a.glb", glb())
            self.assertEqual(library.main(args), 0)
            initial = [p.read_bytes() for p in sorted(out.iterdir())]
            self.assertEqual(library.main(args), 0)
            self.assertEqual(initial, [p.read_bytes() for p in sorted(out.iterdir())])
