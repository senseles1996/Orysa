"""Offline texture preflight for MetaPerson GLB 2.0 files. Requires Pillow.

python check_hair.py avatar.glb [more.glb ...]
Exit 0 if every hair primitive has 4096×4096 color, normal and AO maps,
1 for missing or differently sized maps, 2 for invalid/unsupported input.
Pixel dimensions cannot prove detail, provenance or the absence of upscaling.
"""
import argparse
import io
import json
from pathlib import Path
import re
import struct
import sys

from PIL import Image

MIB = 1024 * 1024
HAIR = re.compile(r"^(?:avatar[_ -]?)?hair(?:cut|card|style)?(?:s|\d|[_ .-]|$)", re.I)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def item(items, idx):
    require(isinstance(items, list) and type(idx) is int and 0 <= idx < len(items),
            "invalid GLB index")
    return items[idx]


def inspect_file(path):
    require(path.is_file() and 28 <= path.stat().st_size <= 256 * MIB, "invalid file size")
    with path.open("rb") as src:
        magic, version, total, size, tag = struct.unpack("<4sIII4s", src.read(20))
        require((magic, version, tag) == (b"glTF", 2, b"JSON") and size % 4 == 0
                and size <= 4 * MIB and total == path.stat().st_size, "invalid GLB header")
        doc = json.loads(src.read(size).decode("utf-8"))
        length, kind = struct.unpack("<I4s", src.read(8))
        start = src.tell()
        require(kind == b"BIN\0" and length % 4 == 0 and start + length == total,
                "expected one embedded binary chunk")
        buf = item(doc["buffers"], 0)
        limit = buf["byteLength"]
        require(len(doc["buffers"]) == 1 and "uri" not in buf and type(limit) is int
                and 0 < limit <= length <= limit + 3, "invalid embedded buffer")
        cache = {}

        def dimensions(ref):
            if ref is None:
                return None
            tex = item(doc["textures"], ref["index"])
            idx = tex.get("extensions", {}).get("EXT_texture_webp", tex)["source"]
            img = item(doc["images"], idx)
            if idx in cache:
                return cache[idx]
            require("uri" not in img and len(cache) < 48, "external or excessive images")
            view = item(doc["bufferViews"], img["bufferView"])
            offset, count = view.get("byteOffset", 0), view["byteLength"]
            require(view["buffer"] == 0 and type(offset) is int and type(count) is int
                    and offset >= 0 and 0 < count <= 80 * MIB and offset + count <= limit,
                    "invalid image range")
            src.seek(start + offset)
            with Image.open(io.BytesIO(src.read(count)), formats=("JPEG", "PNG", "WEBP")) as image:
                require(max(image.size) <= 4096 and image.get_format_mimetype() == img["mimeType"],
                        "unsupported resolution or MIME mismatch")
                image.load()
                cache[idx] = image.size
            return cache[idx]

        rows = []
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                mat = item(doc["materials"], prim["material"]) if "material" in prim else {}
                name = mesh.get("name", "")
                if not (HAIR.match(name) or HAIR.match(mat.get("name", ""))):
                    continue
                require(len(rows) < 128, "excessive hair primitives")
                rows.append((name, dimensions(mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")),
                             dimensions(mat.get("normalTexture")), dimensions(mat.get("occlusionTexture"))))
        require(rows, "no named hair primitives")
        return rows


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("files", type=Path, nargs="+")
    status = 0
    for path in args.parse_args().files:
        try:
            rows = inspect_file(path)
            print(f"{path.name!r}  mesh / color / normal / AO")
            for name, *sizes in rows:
                print(f"  {name!r}", *("%dx%d" % s if s else "missing" for s in sizes))
                if any(s != (4096, 4096) for s in sizes):
                    status = max(status, 1)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, struct.error,
                SyntaxError, RecursionError, Image.DecompressionBombError) as exc:
            print(f"{path.name!r}: {str(exc)!r}", file=sys.stderr)
            status = 2
    return status


if __name__ == "__main__":
    sys.exit(main())
