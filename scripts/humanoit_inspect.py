"""Local, read-only Humanoit baseline. Never uploads assets or enables licensing.

Inspect GLB 2.0 metadata and compute the exact file digest. This is a
structural inventory, not validation of geometry, face likeness, or rights.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

MAX_METADATA = 8 * 1024 * 1024


def inspect_glb(path: Path, *, rig: bool = False) -> dict:
    size = path.stat().st_size
    with path.open("rb") as handle:
        header = handle.read(20)
        if len(header) != 20:
            raise ValueError("truncated GLB header")
        magic, version, declared, length, kind = struct.unpack("<4sIII4s", header)
        if (magic, version, declared, kind) != (b"glTF", 2, size, b"JSON"):
            raise ValueError("invalid GLB 2.0 envelope")
        if not 0 < length <= MAX_METADATA or length % 4 or 20 + length > size:
            raise ValueError("invalid metadata length")
        doc = json.loads(handle.read(length))
        digest = hashlib.sha256(header)
        handle.seek(20)
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    if not isinstance(doc, dict) or doc.get("asset", {}).get("version") != "2.0":
        raise ValueError("invalid glTF metadata")
    arrays = {}
    for key in ("nodes", "skins", "meshes", "images", "textures", "materials", "animations", "accessors", "buffers"):
        values = doc.get(key, [])
        if not isinstance(values, list) or any(not isinstance(value, dict) for value in values):
            raise ValueError("invalid " + key)
        arrays[key] = values
    primitives = [p for mesh in arrays["meshes"] for p in mesh.get("primitives", [])]
    def vertex_count(primitive):
        index = primitive.get("attributes", {}).get("POSITION")
        if type(index) is not int or not 0 <= index < len(arrays["accessors"]):
            raise ValueError("invalid POSITION accessor")
        value = arrays["accessors"][index].get("count")
        if type(value) is not int or value < 0:
            raise ValueError("invalid vertex count")
        return value
    # Use max per primitive, not sum: shared face targets are not distinct names.
    result = {
        "schema": "orysa-humanoit-inventory/1",
        "sha256": digest.hexdigest(),
        "bytes": size,
        "nodes": len(arrays["nodes"]),
        "skins": len(arrays["skins"]),
        "max_joints_per_skin": max((len(skin.get("joints", [])) for skin in arrays["skins"]), default=0),
        "primitive_vertices": sum(map(vertex_count, primitives)),
        "max_morph_targets_per_primitive": max((len(p.get("targets", [])) for p in primitives), default=0),
        "materials": len(arrays["materials"]),
        "textures": len(arrays["textures"]),
        "animations": len(arrays["animations"]),
        "external_assets_declared": any("uri" in item for key in ("images", "buffers") for item in arrays[key]),
        "extensions": sorted(set(doc.get("extensionsUsed", []))),
        "rights_review": "required",
        "production_ready": False,
    }
    if rig:
        if __package__:
            from .humanoit_rig import rig_contract
        else:
            from humanoit_rig import rig_contract
        result["rig"] = rig_contract(doc)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path, nargs="+")
    parser.add_argument("--rig", action="store_true", help="include semantic rig and face mappings")
    args = parser.parse_args()
    # Output no filesystem paths or embedded model/author names.
    print(json.dumps([inspect_glb(path, rig=args.rig) for path in args.models], indent=2))


if __name__ == "__main__":
    main()
