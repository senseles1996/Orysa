"""Rig the fitted, metre-normalised Blender meshes. Requires numpy and scipy.
Use after build.py. Inverse bind matrices and rest joints are in glTF Y-up space.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from head import SOURCE, texture as fit_texture, templates
from tailor import HAND, WRIST, FINGERS, REF, hand, tailor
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
# The original 17 names remain stable for old animation consumers. Add
# independent shoulder girdle, forearm roll, toe, finger and facial controls.
for sign, side, j in [(-1,'R',5),(1,'L',11)]:
    BIND[j+1]=[sign*.126,.623,-.011]
    BIND[j+2]=(WRIST*[sign,1,1]).tolist()
    for key,parent,where in [('Collar',2,[sign*.024,.802,-.004]),
                              ('Forearm',j+1,[sign*.133,.565,.01]),
                              ('Toe',j+5,[sign*.06,.024,.058])]:
        NAMES.append(key+'_'+side)
        PARENT.append(parent)
        BIND.append(where)
    # Collar is a child of the chest. The upper arm pivots from its tip.
    PARENT[j]=len(BIND)-3
    PARENT[j+2]=len(BIND)-2
    for name in FINGERS:
        for k in range(3):
            NAMES.append(f'{name}{k+1}_{side}')
            PARENT.append(j+2 if k==0 else len(BIND)-1)
            BIND.append([0,0,0])
for label in ['Jaw','Brow_R','Brow_L','Lid_R','Lid_L','Lip_R','Lip_L']:
    NAMES.append(label)
    PARENT.append(4)
    BIND.append([0,.91,.032])
BIND = np.array(BIND)
ORDER=[]
while len(ORDER)<len(BIND):
    ORDER.extend([i for i,p in enumerate(PARENT) if i not in ORDER and (p<0 or p in ORDER)])



def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def skeleton_weights(pos, parts, uv, look, image_size):
    x,y,z = pos.T
    weights = np.zeros((len(pos),len(BIND)))
    def add(key,f):
        weights[:,NAMES.index(key)]+=f
    pelvis,spine,neck,head=(smooth((y-a)/(b-a)) for a,b in
                              ((.459,.59),(.568,.728),(.779,.857),(.841,.884)))
    weights[:,:5]=np.stack([1-pelvis,pelvis-spine,spine-neck,neck-head,head],1)
    for sign,side,j in [(-1,'R',5),(1,'L',11)]:
        arm=(parts==sign*2)*smooth((.828-y)/.067)
        elbow=smooth((.678-y)/.113)
        twist=smooth((.593-y)/.062)
        wrist=smooth((.519-y)/.041)
        weights[:,:5]*=1-arm[:,None]
        weights[:,j:j+3]+=arm[:,None]*np.stack([1-elbow,elbow-twist,wrist],1)
        add('Forearm_'+side,arm*(twist-wrist))
        collar=weights[:,2]*smooth((x*sign-.026)/.065)*smooth((y-.685)/.09)
        add('Collar_'+side,collar)
        weights[:,2]-=collar
        leg=(parts==sign*3)*smooth((.501-y)/.112)
        knee,foot=smooth((.319-y)/.126),smooth((.115-y)/.066)
        toe=foot*smooth((z-.044)/.045)
        if look==5:
            # A pleated skirt spans both legs. Transfer a small amount of
            # movement from each knee without pulling its hem into trousers.
            skirt=(parts==1)*smooth((.52-y)/.36)*smooth((sign*x+.025)/.066)
            weights[:,:5]*=1-.26*skirt[:,None]
            weights[:,j+3]+=.14*skirt
            weights[:,j+4]+=.12*skirt
        weights[:,:5]*=1-leg[:,None]
        weights[:,j+3:j+6]+=leg[:,None]*np.stack([1-knee,knee-foot,foot-toe],1)
        add('Toe_'+side,leg*toe)
        _,pivots=hand(sign,look)
        fingers=NAMES.index('Thumb1_'+side)
        BIND[fingers:fingers+15]=pivots
        mask=parts==sign*4
        weights[mask]=0
        palm=np.array(HAND['weights'])
        weights[mask,j+2]=palm[:,0]
        weights[mask,fingers:fingers+15]=palm[:,1:]
    # Compute attachment and falloff in the texture's own face coordinates.
    pixels=uv*image_size
    ref=np.array(REF[look-1])[:,:2]*.1
    span=np.linalg.norm(ref[33]-ref[263])
    face=(parts==0)&(z>.008)
    if look>=8:
        # Derive the face weights from position across *both* sides of UV
        # seams. A duplicated vertex must never tear away from the jaw.
        center=np.median(x[(pixels[:,1]>2048)&(y>.9)]-
                         (pixels[(pixels[:,1]>2048)&(y>.9),0]-256.5)/2960)
        pixels=np.c_[256.5+(x-center)*2960,2264.5+(.93-y)*2910]
    for name,landmark,rx,ry,strength in [
        ('Jaw',152,.47,.29,.88),('Brow_R',105,.22,.084,.86),('Brow_L',334,.22,.084,.86),
        ('Lid_R',159,.142,.046,.93),('Lid_L',386,.142,.046,.93),
        ('Lip_R',61,.162,.129,.85),('Lip_L',291,.162,.129,.85)]:
        delta=pixels-ref[landmark]
        fall=np.exp(-((delta/(span*np.array([rx,ry])))**2).sum(1))*face
        at=pos[fall.argmax()].copy()
        if name=='Jaw':at+=np.array([0,.027,-.044])
        elif name.startswith('Lip'):at+=np.array([0,0,-.02])
        else:at+=np.array([0,0,-.016])
        BIND[NAMES.index(name)]=at
        gain=np.minimum(1.,fall/np.maximum(.2,fall.max()))*strength
        add(name,gain*weights[:,4])
        weights[:,4]*=1-gain
    joints=np.argsort(-weights,axis=1,kind='stable')[:,:4]
    w=np.take_along_axis(weights,joints,axis=1)
    assert np.all(w>=-1e-7) and np.all(w.sum(axis=1)>.1)
    return joints,w/w.sum(axis=1,keepdims=True)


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
            arm = (.174 if look==5 else .226)*c(a-.18)
            rot[j] = [arm,0,.036*sign]
            rot[j+1] = [arm-.066+.038*c(a+.4),.035*sign,.022*sign]
            rot[j+2] = [arm-.028,0,0]
            offset[j,1] = lift*.32
        else:
            ankle = BIND[j+5]
            toe = 0
            rot[j] = [-.03*sign*shift+.023*inhale, .011*shift, sign*(.035+.014*inhale)]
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
    # Express distal motions in parent coordinates. The hand inherits the
    # forearm, and the three joints of each finger curl with a slight delay.
    extra={}
    for sign,j,side in [(-1,5,'R'),(1,11,'L')]:
        localphase=p+(PI if sign==1 else 0)
        flex=.5+.5*s((1 if walk else 3)*localphase+k)
        i=NAMES.index('Collar_'+side)
        rot[i]=rot[2]+[.009*c(2*p),.016*s(localphase),.013*sign*flex]
        rot[i+1]=rot[j+1]+[.012*s(localphase),sign*.057*(flex-.5),0]
        extra[i+2]=[.16*max(0,-s(localphase))**2 if walk else 0,0,0]
        for which in range(5):
            for segment in range(3):
                drift=s((1 if walk else 2)*p+k-.29*which-.32*segment)
                bend=(.033+.013*which+.025*drift)*(1 if segment==0 else .65)
                extra[i+3+which*3+segment]=[.015*drift,sign*.012*drift,-sign*bend]
    for label,angle in [('Jaw',.021+.019*s(3*p+k)),('Lip_L',-.055*(1+c(2*p+k))),
                        ('Lip_R',-.05*(1+c(2*p+k+.19))),('Brow_L',-.061*s(3*p+k)),
                        ('Brow_R',-.06*s(3*p+k+.14))]:
        extra[NAMES.index(label)]=[angle,0,0]
    for side in ['R','L']:
        blink=sum(np.exp(-((phase-t)/.007)**2) for t in [.18,.54,.854]) if not walk else 0.
        extra[NAMES.index('Lid_'+side)]=[blink*.17,0,0]
    world = Rotation.from_rotvec(rot).as_matrix()
    for j in ORDER:
        if j in extra:
            world[j]=world[PARENT[j]]@Rotation.from_rotvec(extra[j]).as_matrix()
    positions = BIND.copy()
    local = np.zeros_like(BIND)
    quats = [None]*len(PARENT)
    for j in ORDER:
        parent=PARENT[j]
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
        quats[j]=Rotation.from_matrix(matrix).as_quat()
    return local, np.array(quats)


def build(path, profiles, scanned=None):
    raw = path.read_bytes()
    size = struct.unpack_from('<I',raw,12)[0]
    doc = json.loads(raw[20:20+size])
    if doc.get('skins'):
        raise ValueError('Start from the unrigged output of build.py')
    binary = bytearray(raw[28+size:])
    # Some suits share an atlas. Pack their angular portraits once.
    originals={}
    for image in doc['images']:
        ids={'1f08':[2], 'c45f':[4,5,6], 'sofia':[7]}.get(image.get('name'))
        if not ids:continue
        blob=doc['bufferViews'][image['bufferView']]
        start=blob.get('byteOffset',0)
        raw_image=binary[start:start+blob['byteLength']]
        originals[image['bufferView']]=raw_image
        pixels=fit_texture(raw_image,ids,profiles)
        blob.update(byteOffset=len(binary),byteLength=len(pixels))
        binary.extend(pixels)
    def read(index):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        return np.frombuffer(binary, dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],
                             count=a['count']*dict(VEC3=3,VEC2=2,SCALAR=1)[a['type']],
                             offset=v.get('byteOffset',0)+a.get('byteOffset',0)).copy()
    def store(values,kind,component=5126,limits=False):
        values=np.array(values,dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[component])
        binary.extend(b'\0'*(-len(binary)%4))
        v=dict(buffer=0,byteOffset=len(binary),byteLength=values.nbytes)
        binary.extend(values.tobytes())
        a=dict(bufferView=len(doc['bufferViews']),componentType=component,count=len(values),type=kind)
        if limits:
            a.update(min=np.atleast_1d(values.min(axis=0)).tolist(),max=np.atleast_1d(values.max(axis=0)).tolist())
        doc['bufferViews'].append(v)
        doc['accessors'].append(a)
        return len(doc['accessors'])-1

    bind = np.repeat(np.eye(4)[None,:,:],len(BIND),axis=0)
    doc['skins'],doc['animations'] = [],[]
    nodes = doc['nodes']
    for idx,node in enumerate(nodes.copy()):
        num = int(node['name'][4:])
        p = doc['meshes'][node['mesh']]['primitives'][0]
        attrs=p['attributes']
        material=doc['materials'][p['material']]['pbrMetallicRoughness']
        texture=doc['textures'][material['baseColorTexture']['index']]
        image=doc['images'][texture['source']]
        ib=doc['bufferViews'][image['bufferView']]
        i0=ib.get('byteOffset',0)
        image_bytes=binary[i0:i0+ib['byteLength']]
        if scanned is None:
            pos=read(attrs['POSITION']).reshape(-1,3)
            triangles=read(p['indices']).reshape(-1,3)
            uv=read(attrs['TEXCOORD_0']).reshape(-1,2)
            size=(1024,2304) if num in (1,3) else (1024,2048) if num==7 else (1536,1536)
            pos,uv,triangles,parts=tailor(num,pos,uv,triangles,originals.get(image['bufferView'],image_bytes))
        else:
            pos,uv,triangles,parts,size,anchors=scanned
        attrs['POSITION']=store(pos,'VEC3',limits=True)
        attrs['TEXCOORD_0']=store(uv,'VEC2')
        p['indices']=store(triangles.ravel(),'SCALAR',5123 if len(pos)<65536 else 5125)
        joints,weights=skeleton_weights(pos,parts,uv,num,size)
        if scanned is not None:
            for key,anchor in anchors.items():
                BIND[NAMES.index(key)]=anchor
        bind[:,3,:3]=-BIND
        matrices=store(bind,'MAT4')
        print(num,len(pos),len(BIND),len(np.unique(joints[weights>.01])),flush=True)
        attrs['NORMAL']=store(smooth_normals(pos,triangles),'VEC3')
        attrs['JOINTS_0']=store(joints,'VEC4',5121)
        attrs['WEIGHTS_0']=store(weights,'VEC4')
        root = len(nodes)
        nodes.append(dict(name='Cast'+str(num),children=[idx,root+1]))
        doc['scenes'][0]['nodes'][idx]=root
        for j,name in enumerate(NAMES):
            delta=BIND[j] if j==0 else BIND[j]-BIND[PARENT[j]]
            nodes.append(dict(name=f'L{num}_{name}',translation=delta.tolist()))
        for j in range(1,len(NAMES)):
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
    # Discard the unrigged source buffers and their duplicate vertices.
    used=set()
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            used.update(prim['attributes'].values())
            used.add(prim['indices'])
    for anim in doc['animations']:
        for s in anim['samplers']:
            used.update([s['input'],s['output']])
    used.update(s['inverseBindMatrices'] for s in doc['skins'])
    remap={i:n for n,i in enumerate(sorted(used))}
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            prim['attributes']={k:remap[i] for k,i in prim['attributes'].items()}
            prim['indices']=remap[prim['indices']]
    for anim in doc['animations']:
        for s in anim['samplers']:
            s['input'],s['output']=remap[s['input']],remap[s['output']]
    for skin in doc['skins']:
        skin['inverseBindMatrices']=remap[skin['inverseBindMatrices']]
    doc['accessors']=[doc['accessors'][i] for i in sorted(used)]
    packed=bytearray()
    views=[]
    for a in doc['accessors']+doc['images']:
        v=doc['bufferViews'][a['bufferView']].copy()
        offset=v.get('byteOffset',0)
        packed.extend(b'\0'*(-len(packed)%4))
        v['byteOffset']=len(packed)
        packed.extend(binary[offset:offset+v['byteLength']])
        a['bufferView']=len(views)
        views.append(v)
    doc['bufferViews']=views
    binary=packed
    doc['buffers'][0]['byteLength']=len(binary)
    binary.extend(b'\0'*(-len(binary)%4))
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(meta)+len(binary),len(meta),0x4e4f534a)
                     +meta+struct.pack('<II',len(binary),0x004e4942)+binary)


if __name__ == '__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else HERE
    profiles=dict(templates(folder/'runway-0.glb'))
    for sheet in range(3):
        build(folder/f'runway-{sheet}.glb',profiles)
    atlas=HERE.parent/'face-atlas.json'
    scans=json.loads(Path(__file__).with_name('scan-landmarks.json').read_text())
    atlas.write_text(json.dumps(dict(refs=REF+scans,triangles=SOURCE['triangles']),separators=(',',':'))+'\n')
