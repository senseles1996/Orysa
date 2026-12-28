"""Offline transfer of an authorized, UV-aligned glTF metallic/roughness map.

Use only on trusted local GLBs. Requires Pillow. No model downloads, no
inference and no external URIs. Re-unwraps must be baked back to the original
garment UV layout before transfer. Output is always a separate preview GLB.
"""
import argparse
import io
import json
from pathlib import Path
import struct

from PIL import Image


def read_glb(path):
    data = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected a glTF 2 binary")
    doc = json.loads(data[20:20+length])
    size, kind = struct.unpack_from("<I4s", data, 20+length)
    binary = data[28+length:]
    if (kind != b"BIN\0" or size != len(binary) or len(doc["buffers"]) != 1
            or any("uri" in obj for obj in doc["buffers"] + doc.get("images", []))):
        raise ValueError("Only embedded resources are supported")
    return doc, binary


def view(doc, binary, index):
    info = doc["bufferViews"][index]
    offset, length = info.get("byteOffset", 0), info["byteLength"]
    if info["buffer"] or offset < 0 or length < 1 or offset+length > len(binary) or info.get("extensions"):
        raise ValueError("Invalid or compressed view")
    return binary[offset:offset+length]


def layout(doc, binary, primitive):
    if primitive.get("mode", 4) != 4:
        raise ValueError("Expected triangles")
    for index in (primitive["indices"], primitive["attributes"]["TEXCOORD_0"]):
        acc = doc["accessors"][index]
        if "sparse" in acc:
            raise ValueError("Sparse UV and index accessors are not supported")
        data = view(doc, binary, acc["bufferView"])
        fmt = "<" + {"SCALAR":1, "VEC2":2}[acc["type"]] * {
            5121:"B", 5123:"H", 5125:"I", 5126:"f"}[acc["componentType"]]
        stride = doc["bufferViews"][acc["bufferView"]].get("byteStride", struct.calcsize(fmt))
        scale = {5121:255, 5123:65535}[acc["componentType"]] if acc.get("normalized") else 1
        yield tuple(tuple(round(v/scale, 6) for v in struct.unpack_from(
            fmt, data, acc.get("byteOffset", 0)+i*stride)) for i in range(acc["count"]))


def transfer(closet, donor, output, mesh_name, donor_mesh=0, donor_primitive=0):
    doc, binary = read_glb(closet)
    src, buf = read_glb(donor)
    mesh, = [m for m in doc["meshes"] if m.get("name") == mesh_name]
    part, = mesh["primitives"]
    material = doc["materials"][part["material"]]
    if material["name"] not in {"outfit_top", "outfit_bottom", "outfit_shoes"}:
        raise ValueError("Select a single garment, not a body or accessory")
    other = src["meshes"][donor_mesh]["primitives"][donor_primitive]
    if tuple(layout(doc, binary, part)) != tuple(layout(src, buf, other)):
        raise ValueError("UVs or topology differ, rebake to garment UVs first")
    pbr = src["materials"][other["material"]]["pbrMetallicRoughness"]
    ref = pbr["metallicRoughnessTexture"]
    if ref.get("texCoord", 0) or ref.get("extensions"):
        raise ValueError("Expected an untransformed UV0 map")
    image = src["images"][src["textures"][ref["index"]]["source"]]
    with Image.open(io.BytesIO(view(src, buf, image["bufferView"]))) as im:
        if max(im.size) > 2048 or im.format not in {"PNG", "JPEG", "WEBP"}:
            raise ValueError("Use a PNG, JPEG or WebP up to 2048 pixels")
        out = io.BytesIO()
        im.convert("RGB").save(out, "PNG")
    pixels = out.getvalue()
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=len(pixels)))
    doc["images"].append(dict(bufferView=len(doc["bufferViews"])-1, mimeType="image/png"))
    doc["textures"].append(dict(source=len(doc["images"])-1))
    updated = dict(material["pbrMetallicRoughness"], metallicRoughnessTexture=dict(index=len(doc["textures"])-1),
                   metallicFactor=pbr.get("metallicFactor", 1), roughnessFactor=pbr.get("roughnessFactor", 1))
    part["material"] = len(doc["materials"])
    doc["materials"].append(dict(material, pbrMetallicRoughness=updated))
    binary += pixels
    doc["buffers"][0]["byteLength"] = len(binary)
    binary += b"\0" * (-len(binary) % 4)
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    with output.open("xb") as f:
        f.write(struct.pack("<4sIII4s", b"glTF", 2, 28+len(meta)+len(binary), len(meta), b"JSON"))
        f.write(meta)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0"))
        f.write(binary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("closet", "donor", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("mesh_name")
    parser.add_argument("--donor-mesh", type=int, default=0)
    parser.add_argument("--donor-primitive", type=int, default=0)
    transfer(**vars(parser.parse_args()))
