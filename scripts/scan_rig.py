"""Extend two fitted HSRD scans, preserving skin order and existing animation tracks."""
import json
import struct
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
