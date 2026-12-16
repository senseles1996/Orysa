#!/usr/bin/env python3
"""Оптимізація Hyper3D GLB для веба: децимація кластеризацією вершин,
квантизація позицій (KHR_mesh_quantization), нормалі int8, індекси uint16.
Вхідні моделі ~29 МБ / 500k вершин без текстур; вихід — сотні КБ.
Використання: optimize_glb.py in.glb out.glb [ціль_вершин] [--colors]
"""
import json
import struct
import argparse

import numpy as np


def read_glb(path, *, with_colors=False):
    d = open(path, "rb").read()
    ln = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + ln])
    off = 20 + ln
    bln = struct.unpack("<I", d[off:off + 4])[0]
    buf = d[off + 8:off + 8 + bln]
    prim = j["meshes"][0]["primitives"][0]

    def acc(name, dtype, comp):
        a = j["accessors"][prim["attributes"][name]] if name != "idx" \
            else j["accessors"][prim["indices"]]
        bv = j["bufferViews"][a["bufferView"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(buf, dtype=dtype, count=a["count"] * comp,
                             offset=start).reshape(a["count"], comp).copy()

    pos = acc("POSITION", np.float32, 3)
    nrm = acc("NORMAL", np.float32, 3)
    idx = acc("idx", np.uint32, 1).ravel()
    if with_colors:
        # TripoSR's trimesh export uses tightly packed normalized RGBA8.
        colors = j["accessors"][prim["attributes"]["COLOR_0"]]
        view = j["bufferViews"][colors["bufferView"]]
        if (colors["componentType"] != 5121 or colors["type"] != "VEC4"
                or not colors.get("normalized") or colors["count"] != len(pos)
                or view.get("byteStride", 4) != 4):
            raise ValueError("Expected one normalized RGBA8 color per vertex")
        return pos, nrm, idx, acc("COLOR_0", np.uint8, 4)
    return pos, nrm, idx


def cluster(pos, nrm, idx, target, colors=None):
    lo, hi = pos.min(0), pos.max(0)
    extent = float((hi - lo).max())
    cell_lo, cell_hi = extent / 4000, extent / 10
    best = None
    for _ in range(24):
        cell = (cell_lo + cell_hi) / 2
        keys = np.floor((pos - lo) / cell).astype(np.int64)
        key = (keys[:, 0] * 1000003 + keys[:, 1]) * 1000003 + keys[:, 2]
        uniq, inv = np.unique(key, return_inverse=True)
        if len(uniq) > target:
            cell_lo = cell
        else:
            cell_hi = cell
            best = (uniq, inv)
            if len(uniq) > target * 0.92:
                break
    uniq, inv = best
    n = len(uniq)
    new_pos = np.zeros((n, 3), np.float64)
    new_nrm = np.zeros((n, 3), np.float64)
    np.add.at(new_pos, inv, pos)
    np.add.at(new_nrm, inv, nrm)
    counts = np.bincount(inv, minlength=n).astype(np.float64)
    new_pos /= counts[:, None]
    ln = np.linalg.norm(new_nrm, axis=1, keepdims=True)
    new_nrm = new_nrm / np.maximum(ln, 1e-9)
    tris = inv[idx].reshape(-1, 3)
    ok = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) \
        & (tris[:, 0] != tris[:, 2])
    tris = tris[ok]
    # Sorted vertex IDs identify duplicates but discard face winding.
    # Keep the original order so front faces remain visible in WebGL.
    _, first = np.unique(np.sort(tris, axis=1), axis=0, return_index=True)
    tris = tris[first]
    result = (new_pos.astype(np.float32), new_nrm.astype(np.float32),
              tris.ravel().astype(np.uint32))
    if colors is None:
        return result
    rgba = np.zeros((n, 4), np.float64)
    np.add.at(rgba, inv, colors)
    return (*result, np.rint(rgba / counts[:, None]).astype(np.uint8))


def write_glb(path, pos, nrm, idx, name, colors=None):
    center = (pos.min(0) + pos.max(0)) / 2
    half = float(((pos.max(0) - pos.min(0)) / 2).max()) or 1.0
    q = np.round((pos - center) / half * 32767).astype(np.int16)
    n8 = np.round(np.clip(nrm, -1, 1) * 127).astype(np.int8)
    assert len(pos) < 65536
    i16 = idx.astype(np.uint16)
    chunks = [q.tobytes(), n8.tobytes(), i16.tobytes()]
    if colors is not None:
        chunks.append(colors.tobytes())
    blob = b""
    views = []
    for c in chunks:
        while len(blob) % 4:
            blob += b"\0"
        views.append({"buffer": 0, "byteOffset": len(blob),
                      "byteLength": len(c)})
        blob += c
    j = {
        "asset": {"version": "2.0", "generator": "Orysa optimize_glb"},
        "extensionsUsed": ["KHR_mesh_quantization"],
        "extensionsRequired": ["KHR_mesh_quantization"],
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name,
                   "translation": [float(x) for x in center],
                   "scale": [half / 32767] * 3}],
        "meshes": [{"name": name, "primitives": [{
            "attributes": {"POSITION": 0, "NORMAL": 1},
            "indices": 2, "material": 0, "mode": 4}]}],
        "materials": [{"name": "orysa-item", "doubleSided": True,
                       "pbrMetallicRoughness": {
                           "baseColorFactor": [0.85, 0.82, 0.9, 1],
                           "metallicFactor": 0.05,
                           "roughnessFactor": 0.45}}],
        "accessors": [
            {"bufferView": 0, "componentType": 5122, "count": len(pos),
             "type": "VEC3",
             "min": [int(x) for x in q.min(0)],
             "max": [int(x) for x in q.max(0)]},
            {"bufferView": 1, "componentType": 5120, "count": len(pos),
             "type": "VEC3", "normalized": True},
            {"bufferView": 2, "componentType": 5123, "count": len(idx),
             "type": "SCALAR"}],
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    if colors is not None:
        j["meshes"][0]["primitives"][0]["attributes"]["COLOR_0"] = 3
        j["accessors"].append({"bufferView": 3, "componentType": 5121,
                               "count": len(pos), "type": "VEC4", "normalized": True})
        j["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"] = [1] * 4
    js = json.dumps(j, separators=(",", ":")).encode()
    while len(js) % 4:
        js += b" "
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<I", len(js)) + b"JSON" + js
    out += struct.pack("<I", len(blob)) + b"BIN\0" + blob
    open(path, "wb").write(out)
    return len(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src")
    parser.add_argument("dst")
    parser.add_argument("target", nargs="?", type=int, default=22000)
    parser.add_argument("--colors", action="store_true", help="Keep TripoSR RGBA8 vertex colors")
    args = parser.parse_args()
    dst = args.dst
    pos, nrm, idx, *colors = read_glb(args.src, with_colors=args.colors)
    p2, n2, i2, *rgba = cluster(pos, nrm, idx, args.target, *colors)
    size = write_glb(dst, p2, n2, i2, dst.rsplit("/", 1)[-1][:-4], *rgba)
    print(f"{dst}: {len(pos)}->{len(p2)} вершин, "
          f"{len(idx)//3}->{len(i2)//3} трикутників, {size//1024} КБ")
