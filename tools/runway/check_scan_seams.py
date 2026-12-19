"""Measure RGB seams on Orysa's five scanned heads, without private portraits.

Run with Python 3, NumPy and Pillow. Accepts decoded runway-3.glb through
runway-7.glb, or their .glb.b64 copies directly. Compares equal 3D locations
on the two sides of each split UV edge, before lighting and animation.
"""
import base64
from io import BytesIO
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image


def read_scan(path):
    buf = path.read_bytes()
    if path.suffix == '.b64':
        buf = base64.b64decode(buf)
    if buf[:8] != b'glTF\x02\0\0\0':
        raise ValueError('Expected a binary GLB 2.0')
    length = struct.unpack_from('<I', buf, 12)[0]
    doc = json.loads(buf[20:20+length])
    binary = memoryview(buf)[28+length:]

    def view(index):
        table = doc['bufferViews'][index]
        offset = table.get('byteOffset', 0)
        return binary[offset:offset+table['byteLength']]

    def array(index):
        a = doc['accessors'][index]
        shape = (a['count'], {'VEC2': 2, 'VEC3': 3, 'SCALAR': 1}[a['type']])
        dtype = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]
        item = np.dtype(dtype).itemsize
        stride = doc['bufferViews'][a['bufferView']].get('byteStride', item * shape[1])
        return np.ndarray(shape, dtype=dtype, buffer=view(a['bufferView']),
                          offset=a.get('byteOffset', 0), strides=(stride, item))

    node, = [n for n in doc['nodes'] if n['name'] in {f'Look{i}' for i in range(8, 13)} and 'mesh' in n]
    prim = doc['meshes'][node['mesh']]['primitives'][0]
    attrs = prim['attributes']
    mat = doc['materials'][prim['material']]['pbrMetallicRoughness']
    tex = doc['textures'][mat['baseColorTexture']['index']]
    img = doc['images'][tex['source']]
    atlas = Image.open(BytesIO(view(img['bufferView']))).convert('RGB')
    if atlas.size != (2048, 2560):
        raise ValueError('Expected a 2048×2560 HSRD atlas')
    return (node['name'], array(attrs['POSITION']), array(attrs['TEXCOORD_0']),
            array(prim['indices']).reshape(-1, 3), atlas)


def seam_samples(xyz, uv, faces):
    # Adjacent triangles duplicate the edge positions when switching atlas
    # islands. Match both endpoints in rest space, independent of winding.
    island = (uv[:, 0] < .25) & (uv[:, 1] > .8)
    weld = np.unique(xyz, axis=0, return_inverse=True)[1].reshape(-1)
    groups = [{}, {}]
    # The lower end of the chin and temples are the region of interest.
    for f in faces[(xyz[faces, 1].max(axis=1) > .82) & (xyz[faces, 1].min(axis=1) < .96)]:
        book = groups[int(island[f].all())]
        for a, b in zip(f, (f[1], f[2], f[0])):
            if weld[a] == weld[b]:
                continue
            if weld[a] > weld[b]:
                a, b = b, a
            book[weld[a], weld[b]] = (a, b)
    shared = sorted(groups[0].keys() & groups[1].keys())
    if not shared:
        raise ValueError('No paired head UV edges')
    edges = np.array([[book[key] for key in shared] for book in groups])
    t = np.array([.125, .375, .625, .875])[None, None, :, None]
    pairs = uv[edges]
    coords = pairs[:, :, :1]*(1-t) + pairs[:, :, 1:] * t
    return coords.reshape(2, -1, 2)


def report(atlas, coords):
    # Use texel centres and bilinear filtering at four approximate mip levels.
    results = []
    for level in range(4):
        mip = atlas if level == 0 else atlas.reduce(2**level)
        p = coords * mip.size - .5
        xy = np.floor(p).astype(int)
        frac = p - xy
        pixels = np.asarray(mip)
        rgb = np.zeros((*p.shape[:-1], 3))
        for u in range(2):
            for v in range(2):
                x, y = np.clip(xy + (u, v), 0, np.array(mip.size)-1).transpose(2, 0, 1)
                weight = np.prod(1-np.abs(frac-(u, v)), axis=-1)
                rgb += pixels[y, x] * weight[..., None]
        gap = np.abs(rgb[0] - rgb[1]).mean(axis=1)
        results.append(dict(level=level, mean=round(float(gap.mean()), 2),
                            p95=round(float(np.percentile(gap, 95)), 2)))
    return results


if __name__ == '__main__':
    if not sys.argv[1:]:
        raise SystemExit('Pass runway-3.glb … runway-7.glb or their .glb.b64 paths')
    for file in sys.argv[1:]:
        name, xyz, uv, faces, atlas = read_scan(Path(file))
        paired = seam_samples(xyz, uv, faces)
        print(json.dumps(dict(file=file, model=name, edges=paired.shape[1]//4, rgb=report(atlas, paired))))
