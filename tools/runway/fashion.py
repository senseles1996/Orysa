"""Mila, Leo and Sofia. Project paired campaign photographs onto tailored 3D geometry."""
from math import pi, sin, cos, exp
from pathlib import Path
import bpy
import numpy as np
import portrait_uv as portrait


def fashion(index):
    male = index == 2
    sofia = index == 6
    name = 'sofia' if sofia else 'leo' if male else 'mila'
    src = Path(__file__).resolve().parent / (name + '.png')
    image = bpy.data.images.load(str(src))
    rgba = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(rgba)
    mask = rgba.reshape(1536, 1024, 4)[::-1, :, :3].min(axis=2) < .72
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    emission = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(tex.outputs[0], emission.inputs[0])
    tree.links.new(emission.outputs[0], tree.nodes['Material Output'].inputs[0])
    top, sole, cx, bx = (20, 1517, 257, 772) if male else (16, 1525, 261, 769)
    if sofia:
        top, sole, cx, bx = 27, 1512, 276, 749
    length = sole-top
    def limits(y, back, leg=0):
        center = bx if back else cx
        if sofia and leg and not back:
            center = int(np.interp(y,[760,830,1000,1260,1510],[312,304,271,244,221]))
        side = -leg if back else leg
        lo = center if side > 0 else ((525 if sofia else 512) if back else 0)
        hi = center if side < 0 else (1024 if back else (525 if sofia else 512))
        line = np.flatnonzero(mask[y, lo:hi]) + lo
        if not len(line):
            return limits(y+1 if y < 300 else y-1, back, leg)
        return float(line[0]+1), float(line[-1]-1)

    verts, faces, uv = [], [], []
    interp = np.interp
    def loft(rows, shape, n):
        # Side seams share vertices with separate front and back texture coordinates.
        previous = last_part = None
        for y in rows:
            left,right,bl,br,front,rear,z,part = shape(y)
            ring, coords = [], []
            for j in range(2*n+1):
                theta = j*pi/n
                u,v = -cos(theta),sin(theta)
                f = .5*(1+u)
                aa,bb = (left,right) if j<=n else (bl,br)
                trim = min((bb-aa)*.125, 4 if 65<y<230 else 6)
                sample = f+(1-2*f)**3*trim/max(1,bb-aa)
                tx = aa+sample*(bb-aa) if j<=n else bb-sample*(bb-aa)
                if part == 'face':
                    px = portrait.U0 + j/(2*n)*(portrait.U1-portrait.U0)
                    py = portrait.V0 + 3*(y-top)
                    coords.append(((px+.5)/portrait.W,1-(py+.5)/portrait.H))
                else:
                    coords.append((tx/1024,1-(y+.5)/(1536 if sofia else portrait.H)))
                if j==2*n:
                    break
                x = left+(right-left)*f-cx
                d = v*(front if v>0 else rear)
                if part=='face' and v>0:
                    # Anatomical landmarks in the frontal images. Separate the brow,
                    # socket, cheek plane, lips and chin from the plane of the nose.
                    yy = y+27 if male else y
                    def spot(px,py,sx,sy):
                        return exp(-((abs(x)-px)/sx)**2-((yy-py)/sy)**2)
                    d += v*(10*spot(0,152,9,23) + 12*spot(0,167,12,10)
                            + 6*spot(9,171,6,4) - 7*spot(24,139,17,8)
                            + 5*spot(25,126,22,7) + 6*spot(32,158,14,11)
                            + 7*spot(0,188,18,6) + 6*spot(0,196,15,4)
                            + 9*spot(0,210,15,9))
                if part=='curls' and v>0:
                    d += v*(22*exp(-((x-60)/15)**2-((y-126)/16)**2)
                            + 11*exp(-((x-54)/34)**2-((y-169)/23)**2))
                if part=='body':
                    d += 3*v*sin(u*13+y*.01)*sin(pi*(y-240)/670)
                ring.append(len(verts))
                verts.append((x/length,-(z+d)/length,1-(y-top)/length))
            if previous:
                if last_part == 'face' and part != 'face':
                    # Switch UV islands at one shared ring. No end caps through
                    # the neck, no triangle interpolating across the atlas.
                    old = []
                    for j in range(2*n+1):
                        f = .5*(1-cos(j*pi/n))
                        aa,bb = (cx, False) if j<=n else (bx, True)
                        left,right = limits(neck,bb)
                        r = 46 if male else 40
                        lo,hi = max(left,aa-r),min(right,aa+r)
                        u = f+(1-2*f)**3*4/max(1,hi-lo)
                        tx = lo+u*(hi-lo) if j<=n else hi-u*(hi-lo)
                        old.append((tx/1024,1-(neck+.5)/portrait.H))
                for j in range(2*n):
                    k=(j+1)%(2*n)
                    faces.append((previous[j],ring[j],ring[k],previous[k]))
                    uv.extend([old[j],coords[j],coords[j+1],old[j+1]])
            else:
                faces.append(ring)
                uv.extend([coords[n//2]]*len(ring))
            previous,old=ring,coords
            last_part = part
        faces.append(ring[::-1])
        uv.extend([coords[n//2]]*len(ring))

    def head(y):
        if sofia:
            # Model the hair envelope separately from the alpha of flyaway hairs.
            # A single stray strand must not shift an entire row of face normals.
            at=[27,35,51,75,94,115,137,158,178,194,207,216,224,231]
            a=interp(y,at,[268,249,229,208,196,183,172,169,165,174,185,199,219,260])
            b=interp(y,at,[300,318,342,358,370,379,380,381,375,358,349,348,350,354])
            c=interp(y,at,[741,722,697,678,668,660,655,660,669,678,700,711,711,706])
            d=interp(y,at,[772,790,810,828,837,845,851,851,845,836,814,791,795,800])
            keys=[27,47,82,138,170,207,235]
            front=interp(y,keys,[20,67,85,93,81,46,41])
            rear=interp(y,keys,[32,74,103,103,92,75,49])
            return a,b,c,d,front,rear,3,'curls'
        a,b=portrait.head_outline(y,male)
        c,d=a,b
        if male:
            keys=[20,35,58,84,120,147,167,186,196,204,215,245,262]
            front=[32,66,79,85,82,80,77,71,67,41,39,43,45]
            rear=[38,71,91,102,101,90,78,65,59,56,54,52,50]
        else:
            keys=[16,29,42,56,78,110,139,164,186,208,217,224,246,266]
            front=[7,24,37,53,68,74,74,72,66,62,56,36,35,42]
            rear=[36,64,74,80,88,96,94,88,74,59,52,48,46,42]
        shift=interp(y,[top,61,94,179,218,246],[-22,0,5,7,4,0])
        return a,b,c,d,interp(y,keys,front),interp(y,keys,rear),shift,'face'
    neck = 207 if male else 241
    if sofia:
        neck=229
    else:
        portrait.bake(rgba.reshape(1536,1024,4)[::-1],top,neck,male,tex)
    def bodice(y):
        a,b=limits(y,False)
        c,d=limits(y,True)
        if sofia:
            keys=[229,247,285,350,427,514,580,652,716,774]
            l=interp(y,keys,[261,234,161,163,177,178,187,180,169,158])
            r=interp(y,keys,[353,354,432,419,403,409,425,447,452,456])
            half=interp(y,keys,[43,66,133,145,132,115,111,128,140,151])
            depth=interp(y,keys,[43,59,92,112,128,106,99,107,114,99])
            return max(a,l),min(b,r),max(c,bx-half),min(d,bx+half),depth,.94*depth,0,'body'
        keys=[neck,263,302,400,532,700,786,820,890,905]
        half=interp(y,keys,[46,131,170,160,145,155,158,155,158,160])
        if male:
            half+=interp(y,[207,277,310,500,742,812,814,846],[0,34,29,10,3,53,0,0])
        depth=interp(y,[neck,277,330,434,560,730,820,906],[43,91,112,129,106,113,104,89])
        return max(cx-half,a),min(cx+half,b),max(bx-half,c),min(bx+half,d),depth,depth*.87,0,'body'
    fork = 774 if sofia else 897 if male else 903
    if sofia:
        # A single surface over the neckline avoids a dark end-cap seam on turns.
        def joined(y):
            if y <= 211:
                return head(y)
            if y >= 243:
                return bodice(y)
            a, b = head(min(y,231)), bodice(max(y,229))
            t = (y-211)/32
            t = t*t*(3-2*t)
            return (*(u+(v-u)*t for u,v in zip(a[:7],b[:7])), 'body')
        loft(list(range(top,245,2))+list(range(245,fork,4))+[fork],joined,40)
    else:
        def neckline(y):
            if y <= neck:
                return head(y)
            b = bodice(y)
            if y >= neck+26:
                return b
            a = head(y)
            # Transition to the rear collar on its own UV island.
            a = (*a[:2],bx-(a[1]-a[0])*.45,bx+(a[1]-a[0])*.45,*a[4:])
            t = (y-neck)/26
            t = t*t*(3-2*t)
            return (*(u+(v-u)*t for u,v in zip(a[:7],b[:7])), 'body')
        loft(list(range(top,neck,2))+list(range(neck, fork,4))+[fork],neckline,40)
    for side in (-1,1):
        def sleeve(y):
            a,b=limits(y,False)
            c,d=limits(y,True)
            if male:
                keys=[290,325,413,548,632,742,774]
                inner=[173,149,144,141,130,99,108]
                z=[-2,0,-12,0,31,84,86]
                depth=[10,41,53,60,66,48,8]
            else:
                keys=[282,316,395,542,648,748,833,868,894]
                inner=[113,104,103,112,118,119,132,135,142]
                z=[0,0,-6,-2,-4,3,8,12,15]
                depth=[10,48,65,69,71,68,46,33,7]
            if sofia:
                keys=[278,323,435,498,555,605,638,654]
                ix=interp(y,keys,[133,123,112,107,99,95,93,90])
                z=interp(y,keys,[0,-7,-12,5,34,61,74,78])
                depth=interp(y,keys,[15,56,58,65,64,53,34,8])
                if side < 0:
                    a=max(a,interp(y,keys,[142,107,68,49,64,115,174,219]))
                    b=interp(y,keys,[169,184,177,167,192,231,269,255])
                    c=bx+ix
                else:
                    b=min(b,interp(y,keys,[424,479,488,504,520,510,467,431]))
                    a=interp(y,keys,[410,404,405,403,395,398,408,421])
                    d=bx-ix
                return a,b,c,d,depth,depth,z,'arm'
            ix=interp(y,keys,inner)
            if male and y>690:
                width=interp(y,[690,742,774],[214,174,121])
                a,b,c,d=max(a,cx-width),min(b,cx+width),max(c,bx-width),min(d,bx+width)
            if side<0:
                b=max(a+8,cx-ix)
                c=min(d-8,bx+ix)
            else:
                a=min(b-8,cx+ix)
                d=max(c+8,bx-ix)
            radius=interp(y,keys,depth)
            return a,b,c,d,radius,radius,interp(y,keys,z),'arm'
        loft(range(278,655,4) if sofia else range(290 if male else 282,775 if male else 895,4),sleeve,14)
        def leg(y):
            a,b=limits(y,False,side)
            c,d=limits(y,True,side)
            toe=interp(y,[1390,1488,sole],[0,1,1])
            depth=interp(y,[fork,1090,1282,1395,1468,sole],[95,86,77,85,97,92])
            return a,b,c,d,depth+47*toe,depth,42*toe,'leg'
        loft(list(range(fork-8,sole,5))+[sole],leg,16)

    mesh=bpy.data.meshes.new(f'Look{index+1}')
    mesh.from_pydata(verts,[],faces)
    mesh.uv_layers.new().data.foreach_set('uv',np.array(uv,dtype=np.float32).ravel())
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    obj=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj
