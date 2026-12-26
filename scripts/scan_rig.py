"""Extend fitted HSRD scans, preserving skin order and existing animation tracks."""
import json
import struct
from heapq import heapify, heappop, heappush
import math
from math import exp

# MediaPipe landmark, radius (normalized height), parent.
REGIONS = [
    ("Cheek_R",205,.015,4), ("Cheek_L",425,.015,4),
    ("Squint_R",145,.008,4), ("Squint_L",374,.008,4),
    ("Temple_R",46,.009,4), ("Temple_L",276,.009,4),
    ("Nose_R",98,.006,4), ("Nose_L",327,.006,4),
    ("UpperLip",0,.008,4), ("LowerLip",17,.008,53),
    ("Chin",152,.012,53),
]


def extend_scan(path, number, refs):
    raw = path.read_bytes()
    length = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+length])
    buf = bytearray(raw[28+length:])
    skin = doc["skins"][0]
    if len(skin["joints"]) == 60 + len(REGIONS):
        return
    if len(skin["joints"]) != 60 or doc["meshes"][0]["name"] != "Look"+str(number):
        raise ValueError("Unexpected scan rig")
    attrs = doc["meshes"][0]["primitives"][0]["attributes"]

    def offset(index, fmt):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        if view.get("byteStride",struct.calcsize(fmt)) != struct.calcsize(fmt):
            raise ValueError("Unexpected interleaved buffer")
        return view.get("byteOffset",0) + a.get("byteOffset",0)

    pos = offset(attrs["POSITION"],"<3f")
    uv = offset(attrs["TEXCOORD_0"],"<2f")
    ids = offset(attrs["JOINTS_0"],"<4B")
    weights = offset(attrs["WEIGHTS_0"],"<4f")
    count = doc["accessors"][attrs["POSITION"]]["count"]
    matrices = doc["accessors"][skin["inverseBindMatrices"]]
    start = offset(skin["inverseBindMatrices"],"<16f")
    block = buf[start:start+64*60]
    # Re-centre each hinge inside the scan. Compensate child translations
    # and the inverse bind matrices, keeping the wrist and face at rest.
    def move_joint(index, dx, dz):
        node = doc["nodes"][skin["joints"][index]]
        for axis,delta in ((0,dx),(2,dz)):
            node["translation"][axis] += delta
            for child in node["children"]:
                doc["nodes"][child]["translation"][axis] -= delta
            offset = index*64+48+axis*4
            origin = struct.unpack_from("<f",block,offset)[0]
            struct.pack_into("<f",block,offset,origin-delta)

    if number == 10:
        # Dan leans forward and his left elbow sat at the front of the sleeve.
        move_joint(3,0,.017)
        move_joint(4,0,.037)
        move_joint(6,.006,.008)
        move_joint(12,.004,-.030)
        move_joint(18,.005,.004)
        move_joint(36,.004,-.019)
    elif number == 8:
        move_joint(6,-.005,.007)
        move_joint(12,.014,-.012)
        move_joint(18,-.003,.006)
        move_joint(36,.008,-.010)
    candidates = {}
    for i in range(count):
        xyz = struct.unpack_from("<3f",buf,pos+12*i)
        if xyz[1]>.83 and xyz[2]>.01:
            u,v = struct.unpack_from("<2f",buf,uv+8*i)
            if v>.8 and u<.25:
                candidates[xyz] = (u*2048,v*2560)
    targets = []
    for name,mark,radius,parent in REGIONS:
        x,y,_ = refs[mark]
        pivot = min(candidates,key=lambda q:(candidates[q][0]-x*.1)**2+(candidates[q][1]-y*.1)**2)
        origin = struct.unpack_from("<3f",block,parent*64+48)
        node = len(doc["nodes"])
        doc["nodes"][skin["joints"][parent]].setdefault("children",[]).append(node)
        doc["nodes"].append(dict(name=f"L{number}_{name}",translation=[a+b for a,b in zip(pivot,origin)]))
        targets.append((len(skin["joints"]),pivot,radius))
        skin["joints"].append(node)
        block.extend(struct.pack("<16f",1,0,0,0,0,1,0,0,0,0,1,0,*[-q for q in pivot],1))
    def ease(a,b,x):
        t = min(1,max(0,(x-a)/(b-a)))
        return t*t*(3-2*t)

    # Diffuse the arm/torso boundary along the surface, never across
    # empty space. Join matching positions on different UV islands.
    coords = [struct.unpack_from("<3f",buf,pos+12*i) for i in range(count)]
    weld = {}
    rep = [weld.setdefault(xyz,i) for i,xyz in enumerate(coords)]
    neighbours = {}
    for i,(x,y,z) in enumerate(coords):
        if rep[i]==i and .487<y<.848 and abs(x)>.038:
            neighbours[i] = set()
    index = doc["meshes"][0]["primitives"][0]["indices"]
    first = offset(index,"<I")
    for k in range(0,doc["accessors"][index]["count"],3):
        a,b,c = (rep[t] for t in struct.unpack_from("<3I",buf,first+4*k))
        for v,l,r in ((a,b,c),(b,c,a),(c,a,b)):
            if v in neighbours:
                neighbours[v].update((l,r))
    def skin_at(i):
        js = struct.unpack_from("<4B",buf,ids+4*i)
        ws = struct.unpack_from("<4f",buf,weights+16*i)
        return {j:v for j,v in zip(js,ws) if v>0}
    source = {v:skin_at(v) for v in set(rep)}
    field = source.copy()
    active = {}
    for v,near in neighbours.items():
        x,y,z = coords[v]
        if not near or any(j>=37 or 20<=j<35 for j in source[v]):
            continue
        fade = ease(.487,.541,y)*(1-ease(.824 if number in (13,14) else .792,.843,y))*ease(.038,.075,abs(x))
        # Larger patches at the shoulder, shorter ones around the cuff.
        links = []
        for other in sorted(near):
            dist2 = sum((b-a)**2 for a,b in zip(coords[v],coords[other]))
            links.append((other,1/(.000004+dist2)))
        total = sum(t for _,t in links)
        active[v] = ([(i,t/total) for i,t in links],fade, .65 if y<.60 else 1.)
    for _ in range(52):
        updated = {}
        for v,(near,fade,rate) in active.items():
            blended = {j:t*(1-rate) for j,t in source[v].items()}
            for other,weight in near:
                scale = rate*weight
                for j,t in field[other].items():
                    blended[j] = blended.get(j,0)+scale*t
            updated[v] = {j:t for j,t in blended.items() if t>.0002}
        field.update(updated)

    # Diffusion alone leaves a crease where each sleeve and the torso meet
    # along a few short edges. Limit changes in arm influence per edge by
    # the shoulder lever arm, capped so the fade ends above the elbow.
    for joints in ((5,6,18),(11,12,36)):
        origin = struct.unpack_from("<3f",block,joints[0]*64+48)
        radii = {v:sum((b+a)**2 for a,b in zip(coords[v],origin))**.5 for v in active
                 if .635<coords[v][1]<(.835 if number in (13,14) else .81) and coords[v][0]*origin[0]<0}
        links = {}
        influence = {}
        for v,radius in radii.items():
            total = sum(field[v].values())
            field[v] = {j:t/total for j,t in field[v].items()}
            influence[v] = sum(field[v].get(j,0) for j in joints)
            links[v] = []
            for other,_ in active[v][0]:
                if other not in radii:
                    continue
                length = math.dist(coords[v],coords[other])
                lever = min(.093,max(.04,radius,radii[other]))
                links[v].append((other,.90*length/lever))

        # Shortest paths give the steepest admissible fields above and
        # below the source. Their midpoint avoids favouring either side.
        def envelope(sign):
            bound = {v:sign*t for v,t in influence.items()}
            queue = [(value,v) for v,value in bound.items()]
            heapify(queue)
            while queue:
                value,v = heappop(queue)
                if value>bound[v]:
                    continue
                for other,limit in links[v]:
                    if value+limit<bound[other]:
                        bound[other] = value+limit
                        heappush(queue,(value+limit,other))
            return bound

        lower,negative_upper = envelope(1),envelope(-1)
        for v,old in influence.items():
            amount = (lower[v]-negative_upper[v])*.5
            delta = amount-old
            if abs(delta)<.00001:
                continue
            # Transfer weight to the proximal joint on the receiving side.
            target = joints[0] if delta>0 else 2
            scale = (1-amount)/(1-old) if delta>0 else amount/old
            for j in field[v]:
                if (j in joints)==(delta<0):
                    field[v][j] *= scale
            field[v][target] = field[v].get(target,0)+abs(delta)

    for i,v in enumerate(rep):
        x,y,z = coords[i]
        if v in active:
            amount = active[v][1]
            vals = {j:t*(1-amount) for j,t in source[v].items()}
            for j,t in field[v].items():
                vals[j] = vals.get(j,0)+amount*t
        elif .79<y<.91:
            vals = source[v].copy()
        else:
            continue
        if .79<y<.91 and abs(x)<.09:
            # The chin projects well in front of Dan's neck. Keep the jaw
            # attached to the head; feather the nape down toward the chest.
            chin = ease(.048,.094,z) if number==10 else ease(.021,.053,z)
            gain = chin*ease(.804,.846,y)*(1-ease(.04,.079,abs(x)))
            for j in (2,3):
                delta = gain*vals.get(j,0)
                vals[j] = vals.get(j,0)-delta
                vals[4] = vals.get(4,0)+delta
        if number in (8,13) and .79<y<.91:
            # Spread the neck bend over the long hair on the back of the head.
            mix = ease(.005,-.03,z)*ease(.79,.816,y)*(1-ease(.886,.91,y))
            head = vals.get(4,0)
            neck = vals.get(3,0)
            change = mix*((head+neck)*ease(.803,.898,y)-head)
            vals[3],vals[4] = neck-change,head+change
        keep = sorted(((t,j) for j,t in vals.items() if t>0),reverse=True)[:4]
        total = sum(t for t,_ in keep)
        keep += [(0,0)]*(4-len(keep))
        struct.pack_into("<4f",buf,weights+16*i,*(v/total for v,_ in keep))
        struct.pack_into("<4B",buf,ids+4*i,*(j for _,j in keep))

    # Evaluate in rest space, including both copies of a UV boundary.
    used = set()
    for i in range(count):
        x,y,z = struct.unpack_from("<3f",buf,pos+12*i)
        # The scan joins both trouser legs in a low seam. Raise the
        # inseam on Dan and share the centre between hips during wide steps.
        if .24<y<.47 and abs(x)<.045:
            if number==10:
                lift = .067*ease(.24,.32,y)*(1-ease(.32,.47,y))
                y += lift*(1-ease(.004,.045,abs(x)))
                struct.pack_into("<f",buf,pos+12*i+4,y)
            if y>.365 and abs(x)<.033:
                pairs = list(zip(struct.unpack_from("<4f",buf,weights+16*i),
                                 struct.unpack_from("<4B",buf,ids+4*i)))
                leg = sum(v for v,k in pairs if k in (8,14))
                if leg>0:
                    fraction = ease(-.028,.028,x)
                    share = ease(.365,.394,y)*(1-ease(.436,.47,y))
                    left = sum(v for v,k in pairs if k==14)
                    left += (leg*fraction-left)*share
                    pairs = [(v,k) for v,k in pairs if k not in (8,14) and v>0]
                    pairs.extend([(left,14),(leg-left,8)])
                    ranked = sorted(pairs,reverse=True)[:4]
                    total = sum(v for v,_ in ranked)
                    ranked += [(0,0)]*(4-len(ranked))
                    struct.pack_into("<4f",buf,weights+16*i,*(v/total for v,_ in ranked))
                    struct.pack_into("<4B",buf,ids+4*i,*(k for _,k in ranked))
        if y<.83 or z<.01:
            continue
        gains = []
        for k,(a,b,c),r in targets:
            dist = ((x-a)**2+(y-b)**2+(z-c)**2)/(r*r)
            if dist < 4:
                gains.append((.55*exp(-dist),k))
        if not gains:
            continue
        old = list(zip(struct.unpack_from("<4f",buf,weights+16*i),struct.unpack_from("<4B",buf,ids+4*i)))
        gain,k = max(gains)
        ranked = sorted([(v*(1-gain),j) for v,j in old]+[(gain,k)],reverse=True)[:4]
        total = sum(v for v,_ in ranked)
        used.update(j for v,j in ranked if v>0)
        struct.pack_into("<4f",buf,weights+16*i,*(v/total for v,j in ranked))
        struct.pack_into("<4B",buf,ids+4*i,*(j for v,j in ranked))
    if not all(k in used for k,_,_ in targets):
        raise ValueError("Unweighted expression joint")
    matrices.update(bufferView=len(doc["bufferViews"]),byteOffset=0,count=len(skin["joints"]))
    doc["bufferViews"].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(block)))
    buf.extend(block)
    doc["buffers"][0]["byteLength"] = len(buf)
    meta = json.dumps(doc,separators=(",",":")).encode()
    meta += b" "*(-len(meta)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(meta)+len(buf),len(meta),b"JSON")+meta+
                     struct.pack("<I4s",len(buf),b"BIN\0")+buf)
