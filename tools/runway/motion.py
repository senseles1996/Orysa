"""Rig the fitted, metre-normalised Blender meshes. Requires numpy and scipy.
Use after build.py. Inverse bind matrices and rest joints are in glTF Y-up space.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parents[2] / 'static' / 'models'
PI = np.pi
NAMES = ['Pelvis', 'Spine', 'Chest', 'Neck', 'Head']
PARENT = [-1, 0, 1, 2, 3]
BIND = [[0, .47, 0], [0, .554, 0], [0, .692, 0], [0, .834, 0], [0, .877, .002]]
for sign, side in [(-1, 'R'), (1, 'L')]:
    start = len(BIND)
    NAMES.extend(f'{n}_{side}' for n in ('Shoulder', 'Elbow', 'Wrist', 'Hip', 'Knee', 'Foot'))
    PARENT.extend([2, start, start+1, 0, start+3, start+4])
    BIND.extend([[sign*.093, .786, 0], [sign*.12, .616, 0], [sign*.11, .46, .013],
                 [sign*.053, .471, 0], [sign*.056, .257, .009], [sign*.059, .05, 0]])
BIND = np.array(BIND)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def skeleton_weights(pos, faces, look):
    x, y, z = pos.T
    n = len(pos)
    # Identify separate sleeves by their connected components. The other four
    # looks need softer shoulders since sleeves and torso share the same shell.
    graph = coo_matrix((np.ones(faces.size), (faces.ravel(), np.roll(faces, 1, 1).ravel())),shape=(n,n))
    count, parts = connected_components(graph, directed=False)
    arms = np.zeros(n)
    legs = np.sign(x)
    for component in range(count):
        mask = parts == component
        if mask.sum() < 100:
            continue
        yy = y[mask]
        if yy.max() < .46:
            legs[mask] = np.sign(x[mask].mean())
        if yy.max() < .85 and yy.max() > .69 and np.abs(x[mask].mean()) > .06:
            arms[mask] = smooth((.822-yy)/.11)
    if look not in (1,3,7):
        arms = smooth((np.abs(x)-.07)/.052)*smooth((.833-y)/.124)*smooth((y-.389)/.127)
    weights = np.zeros((n,len(BIND)))
    pelvis, spine, neck, head = (smooth((y-a)/(b-a)) for a,b in
                                ((.459,.59),(.568,.728),(.779,.857),(.841,.884)))
    weights[:, :5] = np.array([1-pelvis, pelvis-spine, spine-neck, neck-head, head]).T
    weights *= (1-arms[:,None])
    for s, i in ((-1,5),(1,11)):
        arm = arms*(s*x > 0)
        elbow, wrist = smooth((.69-y)/.14), smooth((.51-y)/.088)
        weights[:,i:i+3] += arm[:,None]*np.stack([1-elbow,elbow-wrist,wrist],axis=1)
        # The skirt moves as a single garment above the ankles.
        knee, foot = smooth((.322-y)/.127), smooth((.112-y)/.065)
        thigh = smooth((.502-y)/.131) if look!=5 else smooth((.136-y)/.062)
        leg = thigh*(s*legs>=0)*(1-arms)
        weights[:,:5] *= 1-leg[:,None]
        weights[:,i+3:i+6] += leg[:,None]*np.stack([1-knee,knee-foot,foot],axis=1)
    joints = np.argsort(-weights,axis=1,kind='stable')[:,:4]
    w = np.take_along_axis(weights,joints,axis=1)
    return joints, w/w.sum(axis=1,keepdims=True)


def smooth_normals(pos, faces):
    a,b,c = pos[faces].transpose(1,0,2)
    face = np.cross(b-a,c-a)
    _,weld = np.unique(pos.round(6),axis=0,return_inverse=True)
    normals = np.zeros_like(pos)
    for column in faces.T:
        np.add.at(normals, weld[column], face)
    v = normals[weld]
    # Smooth folds, preserving creases with a separate topological boundary.
    for _ in range(2):
        avg = np.zeros_like(pos)
        np.add.at(avg, weld[faces.ravel()], np.repeat(v[faces].mean(axis=1),3,axis=0))
        avg = avg[weld]
        v += .32*avg
        v /= np.maximum(1e-12,np.linalg.norm(v,axis=1,keepdims=True))
    v[np.linalg.norm(v,axis=1)<.2] = [0,0,1]
    return v


def pose(look, phase, walk):
    """World-space solution with a planted foot interval and a bent swing knee."""
    s,c = np.sin, np.cos
    p = phase*2*PI
    k = (look-1)*.59
    rot = np.zeros_like(BIND)
    offset = np.zeros_like(BIND)
    if walk:
        sway = .012*s(p)
        stride = .094 if look!=5 else .029
        offset[0] = [sway,-.014-.005*c(2*p),0]
        rot[0] = [0,.094*c(p),.039*s(p)]
        rot[1] = [-.022, .013*c(p),-.006*s(p)]
        rot[2] = [-.008, -.104*c(p),-.038*s(p)]
        rot[3] = [ .032+.018*c(2*p),-.025*c(p),-.012*s(p)]
        rot[4] = [-.02+.013*s(2*p),.014*s(p),.012*s(p)]
    else:
        inhale = .86*s(3*p+k)+.14*s(6*p+k-.6)
        shift = s(p+k)-.35*s(2*p+k+.5)
        sway = .014*shift
        offset[0] = [sway,-.0025+.0006*c(2*p),.0016*c(2*p+k)]
        rot[0] = [0,.05*c(p+k),-.052*shift]
        rot[1] = [.012-.019*inhale,.035*c(p+k),.03*shift]
        rot[2] = [-.024*inhale,-.072*shift,.057*shift]
        offset[2,1] = .0024*inhale
        gaze = .19*np.tanh(1.75*s(p+k+.42))+.068*s(3*p+k-.15)
        rot[3] = [.032+.018*c(3*p+k),gaze*.43,-.012*shift]
        rot[4] = [-.014+.044*s(2*p+k)+.017*s(5*p+k),gaze,.063*c(p+k+.47)]
    for sign, j in [(-1,5),(1,11)]:
        if walk:
            cycle = (phase + (.5 if sign>0 else 0)) % 1
            a = cycle*2*PI
            swing = max(0.,-s(a))
            # Move the sole backwards at a constant speed during contact.
            z = stride * (1-4*cycle if cycle < .5 else -1+2*smooth((cycle-.5)*2))
            ankle = [sign*(.052-.022*(1-swing)),.05+.061*swing**1.55,z]
            toe = -.29*swing*c(a)
            lift = .011*swing
            arm = (.069 if look in (2,3,4,6,7) else .21)*c(a-.18)
            rot[j] = [arm,0,.036*sign]
            rot[j+1] = [arm-.066+.038*c(a+.4),.035*sign,.022*sign]
            rot[j+2] = [arm-.028,0,0]
            offset[j,1] = lift*.32
        else:
            ankle = BIND[j+5]
            toe = 0
            rot[j] = [-.03*sign*shift+.023*inhale, .011*shift, sign*(.019+.014*inhale)]
            rot[j+1] = [.026*sign*shift+.016*c(2*p+k),.022*shift,sign*.012]
            rot[j+2] = [.019*s(3*p+k),.014*shift,.017*sign*shift]
        hip = BIND[0]+offset[0]+Rotation.from_rotvec(rot[0]).apply(BIND[j+3]-BIND[0])
        delta = np.array(ankle)-hip
        distance = np.linalg.norm(delta)
        bend = np.arccos(np.clip(distance/.421,0,1))
        roll = np.arctan2(delta[0],-delta[1])
        pitch = -np.arctan2(delta[2],-delta[1])
        rot[j+3] = [pitch-bend+.04,0,roll]
        rot[j+4] = [pitch+bend-.04,0,roll]
        rot[j+5] = [toe,0,0]
    # Convert rotations to the joint hierarchy. For the feet retain the exact
    # contact point to avoid accumulation of small errors at the shoe soles.
    world = Rotation.from_rotvec(rot).as_matrix()
    positions = BIND.copy()
    local = np.zeros_like(BIND)
    quats = []
    for j,parent in enumerate(PARENT):
        if parent<0:
            positions[j] += offset[j]
            local[j] = positions[j]
            matrix = world[j]
        else:
            positions[j] = positions[parent]+world[parent]@(BIND[j]-BIND[parent])+offset[j]
            if j in (10,16):
                sign = -1 if j==10 else 1
                positions[j] = BIND[j]
                if walk:
                    phase0 = (phase + (.5 if sign>0 else 0)) % 1
                    swing = max(0.,-s(phase0*2*PI))
                    z = stride*(1-4*phase0 if phase0<.5 else -1+2*smooth((phase0-.5)*2))
                    positions[j] = [sign*(.052-.022*(1-swing)),.05+.061*swing**1.55,z]
            local[j] = world[parent].T@(positions[j]-positions[parent])
            matrix = world[parent].T@world[j]
        quats.append(Rotation.from_matrix(matrix).as_quat())
    return local, np.array(quats)


def build(path):
    raw = path.read_bytes()
    size = struct.unpack_from('<I',raw,12)[0]
    doc = json.loads(raw[20:20+size])
    if doc.get('skins'):
        raise ValueError('Start from the unrigged output of build.py')
    binary = bytearray(raw[28+size:])
    def read(index):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        return np.frombuffer(binary, dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],
                             count=a['count']*(3 if a['type']=='VEC3' else 1),
                             offset=v.get('byteOffset',0)+a.get('byteOffset',0)).copy()
    def store(values,kind,component=5126,limits=False):
        values=np.array(values,dtype='<f4' if component==5126 else 'u1')
        binary.extend(b'\0'*(-len(binary)%4))
        v=dict(buffer=0,byteOffset=len(binary),byteLength=values.nbytes)
        binary.extend(values.tobytes())
        a=dict(bufferView=len(doc['bufferViews']),componentType=component,count=len(values),type=kind)
        if limits:
            a.update(min=[float(values.min())],max=[float(values.max())])
        doc['bufferViews'].append(v)
        doc['accessors'].append(a)
        return len(doc['accessors'])-1

    bind = np.repeat(np.eye(4)[None,:,:],len(BIND),axis=0)
    bind[:,3,:3] = -BIND
    matrices = store(bind,'MAT4')
    doc['skins'],doc['animations'] = [],[]
    nodes = doc['nodes']
    for idx,node in enumerate(nodes.copy()):
        num = int(node['name'][4:])
        p = doc['meshes'][node['mesh']]['primitives'][0]
        attrs=p['attributes']
        pos=read(attrs['POSITION']).reshape(-1,3)
        triangles=read(p['indices']).reshape(-1,3)
        joints,weights = skeleton_weights(pos,triangles,num)
        attrs['NORMAL']=store(smooth_normals(pos,triangles),'VEC3')
        attrs['JOINTS_0']=store(joints,'VEC4',5121)
        attrs['WEIGHTS_0']=store(weights,'VEC4')
        root = len(nodes)
        nodes.append(dict(name='Cast'+str(num),children=[idx,root+1]))
        doc['scenes'][0]['nodes'][idx]=root
        for j,name in enumerate(NAMES):
            delta=BIND[j] if j==0 else BIND[j]-BIND[PARENT[j]]
            nodes.append(dict(name=f'L{num}_{name}',translation=delta.tolist()))
            if j:
                nodes[root+1+PARENT[j]].setdefault('children',[]).append(root+1+j)
        node['skin'] = len(doc['skins'])
        doc['skins'].append(dict(name=f'Rig{num}',inverseBindMatrices=matrices,skeleton=root+1,
                                 joints=list(range(root+1,root+1+len(BIND)))))
        for clip,seconds,n in [('Idle',12,72),('Stride',1.36,36)]:
            frames = [pose(num,t/n,clip=='Stride') for t in range(n+1)]
            time = store(np.linspace(0,seconds,n+1),'SCALAR',limits=True)
            anim=dict(name=clip+str(num),channels=[],samplers=[])
            for field,tracks in zip(('translation','rotation'),zip(*frames)):
                for j,values in enumerate(np.array(tracks).transpose(1,0,2)):
                    if field=='translation' and np.ptp(values,axis=0).max()<.000001:
                        continue
                    target=dict(node=root+1+j,path=field)
                    output=store(values,'VEC3' if field=='translation' else 'VEC4')
                    anim['channels'].append(dict(sampler=len(anim['samplers']),target=target))
                    anim['samplers'].append(dict(input=time,output=output,interpolation='LINEAR'))
            doc['animations'].append(anim)
    doc['buffers'][0]['byteLength']=len(binary)
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(meta)+len(binary),len(meta),0x4e4f534a)
                     +meta+struct.pack('<II',len(binary),0x004e4942)+binary)


if __name__ == '__main__':
    for sheet in range(3):
        build((Path(sys.argv[1]) if len(sys.argv)>1 else HERE)/f'runway-{sheet}.glb')
