#!/usr/bin/env python3
"""Inventory a standalone GLB and optionally compare an exact transferred copy.

    python3 scripts/check_glb_master.py master.glb [download.glb] --require-rig

Use the final GLB after assembly. Store the report privately with the master.
The SHA-256 covers every byte, including textures, weights and metadata. Counts
describe the glTF declarations without decompressing geometry or decoding images.
This is an offline transfer check, not a renderer or a full glTF validator.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def _ref(items, index):
    _check(type(index) is int and 0 <= index < len(items), "invalid glTF reference")
    return items[index]


def _layout(doc, bin_size):
    _check(doc["asset"]["version"] == "2.0", "expected glTF 2.0")
    buffers = doc["buffers"]
    _check(0 <= bin_size - buffers[0]["byteLength"] <= 3, "BIN length mismatch")
    meshopt = "EXT_meshopt_compression"
    for i, buf in enumerate(buffers):
        _check("uri" not in buf, "master must embed buffers in the BIN chunk")
        if i:
            _check(buf.get("extensions", {}).get(meshopt, {}).get("fallback") is True,
                   "unsupported secondary buffer")
    views = doc["bufferViews"]
    for view in views:
        compressed = view.get("extensions", {}).get(meshopt)
        if view["buffer"]:
            _check(compressed and compressed["buffer"] == 0, "missing meshopt data")
        for item in (view, compressed) if compressed else (view,):
            size = _ref(buffers, item["buffer"])["byteLength"]
            offset = item.get("byteOffset", 0)
            _check(offset >= 0 and 0 < item["byteLength"] <= size - offset,
                   "buffer view out of bounds")
    for image in doc.get("images", []):
        _check("uri" not in image, "master must embed all images as buffer views")
        _ref(views, image["bufferView"])


def _inventory(doc, require_rig):
    nodes, meshes, skins = doc["nodes"], doc["meshes"], doc.get("skins", [])
    accessors = doc["accessors"]

    def count(index, shape=None):
        item = _ref(accessors, index)
        n = item["count"]
        _check(type(n) is int and n > 0, "invalid accessor count")
        _check(not shape or item["type"] == shape, "unexpected accessor shape")
        if "bufferView" in item:
            _ref(doc["bufferViews"], item["bufferView"])
        return n

    joints, bound = set(), set()
    for skin in skins:
        ids = skin["joints"]
        _check(ids and len(ids) == len(set(ids)), "missing or duplicate joints")
        for joint in ids:
            _ref(nodes, joint)
        joints.update(ids)
        if "inverseBindMatrices" in skin:
            _check(count(skin["inverseBindMatrices"], "MAT4") >= len(ids),
                   "missing inverse bind matrices")
    for node in nodes:
        if "skin" in node:
            _ref(skins, node["skin"])
            _ref(meshes, node["mesh"])
            bound.add(node["mesh"])
    _check(not require_rig or bound, "no mesh bound to a skin")

    positions, morph_names = set(), set()
    triangles = primitives = weight_sets = morph_targets = 0
    for mi, mesh in enumerate(meshes):
        parts = mesh["primitives"]
        targets = len(parts[0].get("targets", []))
        morph_targets += targets  # Targets are shared by primitives of this mesh.
        morph_names.update(mesh.get("extras", {}).get("targetNames", []))
        for part in parts:
            primitives += 1
            attrs = part["attributes"]
            n = count(attrs["POSITION"], "VEC3")
            positions.add(attrs["POSITION"])
            sets = {key[7:] for key in attrs if key.startswith("JOINTS_")}
            weights = {key[8:] for key in attrs if key.startswith("WEIGHTS_")}
            _check(sets == weights and (mi not in bound or "0" in sets),
                   "missing JOINTS / WEIGHTS pair")
            for index in sets:
                _check(count(attrs["JOINTS_" + index], "VEC4") == n
                       and count(attrs["WEIGHTS_" + index], "VEC4") == n,
                       "skin attributes do not cover every vertex")
            weight_sets += len(sets)
            _check(len(part.get("targets", [])) == targets, "morph count mismatch")
            for target in part.get("targets", []):
                _check(target and all(count(i) == n for i in target.values()),
                       "incomplete morph target")
            elements = count(part["indices"], "SCALAR") if "indices" in part else n
            mode = part.get("mode", 4)
            if mode == 4:
                _check(elements % 3 == 0, "incomplete triangle")
                triangles += elements // 3
            elif mode in (5, 6):
                triangles += max(0, elements - 2)
    _check(primitives, "no mesh primitives")
    clips = doc.get("animations", [])
    return dict(length_unit="m", meshes=len(meshes), primitives=primitives,
                vertices=sum(count(i) for i in positions), triangles=triangles,
                skins=len(skins), joints=len(joints), skinned_meshes=len(bound),
                joint_weight_pairs=weight_sets, morph_targets=morph_targets,
                morph_names=sorted(morph_names), animations=len(clips),
                animation_channels=sum(len(clip["channels"]) for clip in clips),
                images=len(doc.get("images", [])), textures=len(doc.get("textures", [])),
                extensions=doc.get("extensionsUsed", []))


def inspect_glb(path, *, require_rig=False):
    """Stream the binary payload. Never rewrite a model, resolve URIs or send data."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as src:
        header = src.read(20)
        _check(len(header) == 20, "truncated GLB")
        magic, version, size, meta_size, kind = struct.unpack("<4sIII4s", header)
        _check((magic, version, kind) == (b"glTF", 2, b"JSON"), "invalid GLB header")
        _check(0 < meta_size <= 32 * 1024 * 1024 and meta_size % 4 == 0,
               "invalid or oversized metadata")
        meta, chunk = src.read(meta_size), src.read(8)
        _check(len(chunk) == 8, "missing BIN header")
        bin_size, kind = struct.unpack("<I4s", chunk)
        _check(kind == b"BIN\0" and bin_size > 0
               and 28 + meta_size + bin_size == size, "expected a single BIN chunk")
        try:
            doc = json.loads(meta.decode("utf-8"))
            _layout(doc, bin_size)
            report = _inventory(doc, require_rig)
        except (IndexError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            raise ValueError("malformed GLB metadata") from exc
        for part in (header, meta, chunk):
            digest.update(part)
        remaining = bin_size
        while remaining:
            block = src.read(min(remaining, 1024 * 1024))
            _check(block, "truncated BIN")
            digest.update(block)
            remaining -= len(block)
        _check(not src.read(1), "unexpected data after BIN")
    # The older item-car, item-room and item-sneakers exports omit the final
    # BIN padding. Preserve those bytes and flag the issue instead of repairing it.
    warnings = ["unaligned_BIN_chunk"] if bin_size % 4 else []
    return dict(sha256=digest.hexdigest(), size_bytes=size, warnings=warnings, **report)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("copy", type=Path, nargs="?")
    parser.add_argument("--require-rig", action="store_true",
                        help="Reject a master without a skinned mesh")
    args = parser.parse_args(argv)
    try:
        report = inspect_glb(args.master, require_rig=args.require_rig)
        if args.copy:
            other = inspect_glb(args.copy)
            changes = {k: other[k] for k in report if report[k] != other[k]}
            report.update(identical=not changes, changed_in_copy=changes)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("identical", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
