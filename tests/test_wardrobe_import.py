"""Round-trip three real rigged garments with a synthetic, local reference map."""
from pathlib import Path
import io
import json
import struct
import tempfile
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("PIL"), "Pillow required for the offline tool")
class ImportPBR(unittest.TestCase):
    def test_garment_roundtrip(self):
        from tools.runway.wardrobe.import_pbr import read_glb, transfer
        from PIL import Image
        for actor, name in (("marta","outfit_top_look2"), ("marta","outfit_bottom"), ("denys","outfit_shoes_look1")):
            base = Path("static/models") / (actor+"-closet.glb")
            if not base.exists():
                self.skipTest("Decode wardrobe assets before testing")
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                doc, data = read_glb(base)
                mesh = next(i for i,m in enumerate(doc["meshes"]) if m.get("name")==name)
                part, = doc["meshes"][mesh]["primitives"]
                img = io.BytesIO()
                Image.new("RGB",(8,8),(0,182,0)).save(img, "PNG")
                doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=img.tell()))
                doc["images"].append(dict(bufferView=len(doc["bufferViews"])-1,mimeType="image/png"))
                doc["textures"].append(dict(source=len(doc["images"])-1))
                pbr = doc["materials"][part["material"]]["pbrMetallicRoughness"]
                pbr["metallicRoughnessTexture"] = dict(index=len(doc["textures"])-1)
                buf = data+img.getvalue()
                doc["buffers"][0]["byteLength"] = len(buf)
                buf += b"\0"*(-len(buf)%4)
                meta = json.dumps(doc).encode()
                meta += b" "*(-len(meta)%4)
                donor, output = Path(temp)/"donor.glb", Path(temp)/"preview.glb"
                donor.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(meta)+len(buf),len(meta),b"JSON")
                                  +meta+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
                transfer(base, donor, output, name, mesh)
                orig, old = read_glb(base)
                result, new = read_glb(output)
                self.assertTrue(new.startswith(old))
                for key in ("nodes","skins","animations","accessors"):
                    self.assertEqual(orig[key], result[key])
                self.assertEqual(orig["materials"],result["materials"][:-1])
                self.assertEqual(result["meshes"][mesh]["primitives"][0]["material"],len(orig["materials"]))
                self.assertIn("metallicRoughnessTexture",result["materials"][-1]["pbrMetallicRoughness"])
                print(actor,name,output.stat().st_size-base.stat().st_size,"bytes added for test tile")
                with self.assertRaises(FileExistsError):
                    transfer(base, donor, output, name, mesh)
                other = next(i for i,m in enumerate(doc["meshes"]) if m.get("name")=="outfit_bottom_look2")
                with self.assertRaisesRegex(ValueError, "topology"):
                    transfer(base, donor, output, name, other)
