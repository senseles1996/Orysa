"""Extract the CC0 MakeHuman hm08 left hand, preserving knuckles and skin weights.

python3 hand_source.py path/to/base.obj path/to/rig.game_engine.json path/to/weights.game_engine.json
The compact neutral template is checked in. No external download is needed at build time.
"""
import json
import sys
from pathlib import Path
import numpy as np

def extract(base, skeleton, painted):
    groups, coords, faces = {}, [], []
    for line in Path(base).read_text().splitlines():
        if line.startswith("v "):
            coords.append([float(v) for v in line.split()[1:]])
        if line.startswith("g "):
            group = line.split()[1]
            groups[group] = set()
        if line.startswith("f "):
            indices = [int(v.split("/")[0])-1 for v in line.split()[1:]]
            groups[group].update(indices)
            if group == "body":
                for i in range(1,len(indices)-1):
                    faces.append([indices[0],indices[i],indices[i+1]])
    p = np.array(coords)
    rig = json.loads(Path(skeleton).read_text())
    weights = json.loads(Path(painted).read_text())
    assert weights['license']=='CC0'
    def joint(name):
        return p[list(groups[rig[name+'_l']['head']['cube_name']])].mean(axis=0)
    origin = joint('hand')
    down = joint('middle_01')-origin
    down /= np.linalg.norm(down)
    normal = np.cross(joint('index_01')-joint('pinky_01'),down)
    normal /= np.linalg.norm(normal)
    basis = np.stack([normal,-down,np.cross(normal,-down)],axis=1)*.050
    points = (p-origin)@basis
    mask = (points[:,1]<.023) & (np.linalg.norm(points,axis=1)<.119)
    tri = np.array(faces)
    tri = tri[mask[tri].all(axis=1)]
    ids,idx = np.unique(tri.ravel(),return_inverse=True)
    names = [f'{name}_0{i}' for name in ('thumb','index','middle','ring','pinky') for i in range(1,4)]
    pivots = np.array([(joint(n)-origin)@basis for n in names])
    w = np.zeros((len(p),16))
    for i,name in enumerate(['hand',*names]):
        for vertex,weight in weights['weights'][name+'_l']:
            w[vertex,i]=weight
    w=w[ids]
    w[:,0]+=np.maximum(0,1-w.sum(axis=1))
    print(len(ids),points[ids].min(axis=0),points[ids].max(axis=0))
    data=dict(names=names, vertices=points[ids].round(6).tolist(), faces=idx.reshape(-1,3).tolist(),
              joints=pivots.round(6).tolist(), weights=w.round(5).tolist())
    Path(__file__).with_name('hand.json').write_text(json.dumps(data,separators=(',',':'))+'\n')

if __name__=='__main__':
    extract(*sys.argv[1:])
