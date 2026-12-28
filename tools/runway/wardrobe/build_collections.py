#!/usr/bin/env python3
"""Offline shared wardrobe authoring. Does not alter the renderer, base outfits or rig.

Requires NumPy, SciPy and Pillow. Input: original decoded closets, CC0 MakeHuman
fisherman sweater OBJ and CC0 Poly Haven 4K scans. Output: separate closure-safe
GLB variants; optional repository-format base64 export.
"""
import argparse
import base64
import copy
import io
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from PIL import Image

from collection_fit import read_obj, read_geo, replacement_geometry, target_ring, ring_components, align_loop
from collection_glb import GLB, Surface

ACTORS = {
    'marta': ('outfit_top_look2', 'AvatarBody_look2'),
    'solomiia': ('outfit_top_look2', 'AvatarBody_look2'),
    'denys': ('outfit_top_look1', 'AvatarBody_look1'),
    'maksym': ('outfit_top', 'AvatarBody'),
}
# Stable IDs, category, source scanned fabric, linear RGB tint.
STYLES = {
    3: ('fisherman', 'knitted_fleece', (.36, .055, .075)),
    4: ('cardigan', 'knitted_fleece', (.052, .24, .18)),
    5: ('sport_track', 'jogging_melange', (.035, .085, .15)),
    6: ('business', 'cotton_jersey', (.72, .69, .61)),
    7: ('premium', 'poly_wool_herringbone', (.09, .07, .115)),
}

def smoothstep(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def skin_weights(a, q, joint_count):
    dd, ii = cKDTree(a['POSITION']).query(q, k=10)
    ww = 1/(dd+.003)**2
    ww /= ww.sum(1)[:,None]
    allw = np.zeros((len(q), joint_count))
    old = a['WEIGHTS_0'].astype(float)
    old /= np.maximum(old.sum(1)[:,None],1e-9)
    np.add.at(allw, (np.arange(len(q))[:,None,None],a['JOINTS_0'][ii]),old[ii]*ww[...,None])
    bi=np.argsort(-allw,axis=1)[:,:4]
    bw=np.take_along_axis(allw,bi,axis=1)
    bw /= np.maximum(bw.sum(1)[:,None],1e-9)
    return bi.astype('uint16'), bw.astype('float32')

def fitted_source(g,src,target,body,female):
    # The MakeHuman design was fitted against the female rig first. Retarget
    # its topology to the male rig (shoulder, torso, cuffs, skin seam separately).
    if female:
        data,idx=replacement_geometry('marta',src,g.j,g.b,target,body)
        data['JOINTS_0']=data['JOINTS_0'].astype('uint16')
        return data,idx
    # A shared fisherman design is reconstructed from the same original
    # pattern and projected onto the second distinct body shape.
    donor,_=read_geo(g.j,g.b,target)
    r,uv,fs,fts=read_obj(src)
    r*=.1;r[:,1]+=1
    x,y,z=r.T;xx=np.abs(x)
    q=np.stack([x*np.interp(y,[1.11,1.32,1.50,1.69],[1.22,1.5,1.36,1.11]),
                np.interp(y,[1.11,1.22,1.34,1.46,1.58,1.69],[.935,1.04,1.16,1.29,1.41,1.49]),
                z*np.interp(y,[1.11,1.34,1.5,1.69],[1.24,1.24,1.14,1.04])-.006],axis=1)
    ax=np.interp(xx,[.15,.19,.24,.32,.40,.51],[.18,.23,.30,.43,.55,.725])
    sy=np.interp(xx,[.16,.19,.225,.26,.295,.33,.365,.4,.435,.47,.505],
                 [1.565,1.547,1.516,1.486,1.448,1.411,1.383,1.346,1.303,1.286,1.282])
    sz=np.interp(xx,[.16,.19,.225,.26,.295,.33,.365,.4,.435,.47,.505],
                 [.026,.028,.022,.025,.025,.032,.053,.096,.155,.175,.177])
    dy=np.interp(ax,[.18,.26,.33,.4,.47,.54,.61,.68,.725],
                 [1.435,1.435,1.42,1.415,1.415,1.416,1.425,1.431,1.43])
    dz=np.interp(ax,[.18,.26,.33,.4,.47,.54,.61,.68,.725],
                 [-.012,-.02,-.026,-.028,-.022,-.015,.005,.025,.040])
    ry=np.interp(xx,[.16,.28,.36,.43,.51],[.88,.78,.74,.81,.95])
    rz=np.interp(xx,[.16,.28,.36,.43,.51],[.79,.76,.67,.74,.79])
    arm=np.stack([np.sign(x)*ax,dy+(y-sy)*ry,dz+(z-sz)*rz],1)
    mix=np.maximum(smoothstep((xx-.16)/.08)*np.clip((y-1.30)/.20,0,1),
                   np.clip((xx-.2)/.075,0,1))
    q=q*(1-mix[:,None])+arm*mix[:,None]
    a=donor['POSITION'];dn=donor['NORMAL'].astype(float)
    dn/=np.maximum(np.linalg.norm(dn,axis=1)[:,None],1e-9)
    for _ in range(2):
        d,i=cKDTree(a).query(q,k=10)
        w=1/(d+.006)**2;w/=w.sum(1)[:,None]
        centers=(a[i]*w[...,None]).sum(1)
        no=(dn[i]*w[...,None]).sum(1);no/=np.maximum(np.linalg.norm(no,axis=1)[:,None],1e-9)
        sd=(no*(q-centers)).sum(1)
        neck=(xx<.115)&(q[:,1]>1.42)
        q+=no*np.clip(.004-sd,0,.05)[:,None]*np.where(neck,0,.74)[:,None]
    rings=ring_components(r,fs)
    neck=target_ring(g.j,g.b,target,lambda v:len(v)>25 and v[:,1].mean()>1.40 and abs(v[:,0].mean())<.12)
    si=next(i for i in rings if len(i)>15 and r[i,1].mean()>1.6)
    align_loop(r,q,si,neck,[0,2],1.0,.14,{1:.001})
    for sign in (-1,1):
        ci=next(i for i in rings if r[i,0].mean()*sign>.4)
        cuff=target_ring(g.j,g.b,body,lambda v:v[:,0].mean()*sign>.60)
        align_loop(r,q,ci,cuff,[1,2],1.38,.095,{0:sign*.002})
    bi,bw=skin_weights(donor,q,len(g.j['skins'][0]['joints']))
    n=np.zeros_like(q)
    tris=q[fs];fn=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    for aidx in range(3):np.add.at(n,fs[:,aidx],fn)
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
    pair,inv=np.unique(np.stack([fs.ravel(),fts.ravel()],1),axis=0,return_inverse=True)
    vr,vt=pair.T
    tex=uv[vt].copy();tex[:,1]=1-tex[:,1]
    return dict(POSITION=q[vr].astype('float32'),NORMAL=n[vr].astype('float32'),
                TEXCOORD_0=tex.astype('float32'),JOINTS_0=bi[vr],WEIGHTS_0=bw[vr]),inv.astype('uint16').reshape(-1,1)


def make_garment(g,src,target,body,female):
    """Use the proven rig-native seam topology, with source-derived torso ease.

    The direct source fit produced detached cuffs and skin intersections in
    animated poses; the native neckline, wrists and their existing weights
    are therefore preserved exactly. The external mesh controls only the
    bounded torso-volume adaptation, away from all skin-cut boundaries.
    """
    node=next(n for n in g.j['nodes'] if n.get('name')==target)
    prim=g.j['meshes'][node['mesh']]['primitives'][0]
    d={k:g.arr(v) for k,v in prim['attributes'].items()}
    d['JOINTS_0']=d['JOINTS_0'].astype('uint16')
    d['WEIGHTS_0']=d['WEIGHTS_0'].astype('float32')
    d['WEIGHTS_0']/=np.maximum(d['WEIGHTS_0'].sum(1)[:,None],1e-9)
    q,_=fitted_source(g,src,target,body,female)
    pos=d['POSITION'];n=d['NORMAL']
    # Use garment silhouette as a limited outward-only adjustment. This
    # retains a clearance envelope and never touches the neck/hand seams.
    dist,near=cKDTree(q['POSITION']).query(pos,k=6)
    w=1/(dist+.006)**2;w/=w.sum(1)[:,None]
    desired=(q['POSITION'][near]*w[...,None]).sum(1)
    signed=((desired-pos)*n).sum(1)
    mask=(1-smoothstep((np.abs(pos[:,0])-.105)/.075))*smoothstep((1.36-pos[:,1])/.10)*smoothstep((pos[:,1]-1.03)/.09)
    d['POSITION']=(pos+n*np.clip(signed,0,.016)[:,None]*mask[:,None]).astype('float32')
    return d,g.arr(prim['indices']).astype('uint16').reshape(-1,1)

def texture(g, name, image):
    bio=io.BytesIO()
    image.save(bio,format='JPEG',quality=88,optimize=True,subsampling=0)
    b=bio.getvalue()
    vi=len(g.j['bufferViews'])
    g.j['bufferViews'].append(dict(buffer=0,byteOffset=len(g.b),byteLength=len(b)))
    g.b.extend(b);g.b.extend(b'\0'*((-len(g.b))%4))
    ii=len(g.j['images']);g.j['images'].append(dict(bufferView=vi,mimeType='image/jpeg',name=name))
    ti=len(g.j['textures']);g.j['textures'].append(dict(source=ii,sampler=0,name=name))
    return ti

def pbr(g, root, name, cache):
    if name in cache:return cache[name]
    # Normalize only diffuse chroma to let the tint remain independent of
    # body type. Preserve measured spatial color variations and roughness.
    # Source 4K scans are baked to 1024px mobile maps, tiled in the atlas.
    d=root/name
    maps=[]
    for suffix in ('diff','nor_gl','rough'):
        im=Image.open(d/f'{name}_{suffix}_4k.jpg').convert('RGB')
        tile=im.resize((384,384),Image.Resampling.LANCZOS)
        field=Image.new('RGB',(1152,1152))
        for y in range(3):
            for x in range(3):field.paste(tile,(384*x,384*y))
        if suffix=='diff':
            lum=np.asarray(field.convert('L'),dtype=float)
            lum=np.clip(lum*185/max(np.median(lum),1),64,250).astype('uint8')
            field=Image.fromarray(lum,'L').convert('RGB')
        elif suffix=='rough':
            rough=np.asarray(field.convert('L'))
            # glTF metallic-roughness uses G=roughness B=metallic.
            field=Image.fromarray(np.stack((np.full_like(rough,255),rough,np.zeros_like(rough)),2))
        maps.append(texture(g,f'orysa_cc0_{name}_{suffix}_1152',field))
    cache[name]=maps
    return maps

def material(g, name, maps, color, metallic=0, roughness=1, normal=.68):
    m=dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[*color,1],
            metallicFactor=metallic,roughnessFactor=roughness))
    if maps:
        m['pbrMetallicRoughness'].update(baseColorTexture={'index':maps[0]},
            metallicRoughnessTexture={'index':maps[2]})
        m['normalTexture']={'index':maps[1],'scale':normal}
    i=len(g.j['materials']);g.j['materials'].append(m);return i

def primitive(g, data, idx, mat, style):
    w=data['WEIGHTS_0'];j=data['JOINTS_0']
    assert abs(w.sum(1)-1).max()<2e-5 and j.max()<73 and np.isfinite(data['POSITION']).all()
    assert idx.max()<len(w)
    return dict(attributes={k:g.add(v,34962,k=='POSITION') for k,v in data.items()},
                indices=g.add(idx,34963),mode=4,material=mat,extras=dict(orysaSlot='top',orysaLook=style))

class Detail:
    """Skinned, separately surfaced decorative geometry (no floating decals)."""
    def __init__(self, surface):
        self.s=surface;self.p=[];self.uv=[];self.j=[];self.w=[];self.idx=[]
    def add(self,x,y,h):
        hit=self.s.get(float(x),float(y))
        if hit is None or hit[0]<.005:raise ValueError((x,y,hit))
        z,tri,bc=hit
        uv=bc@self.s.a['TEXCOORD_0'][tri]
        b={}
        for ti,v in zip(tri,bc):
            for j,w in zip(self.s.a['JOINTS_0'][ti],self.s.a['WEIGHTS_0'][ti]):
                b[int(j)]=b.get(int(j),0)+float(w*v)
        ww=sorted(b.items(),key=lambda v:v[1],reverse=True)[:4]
        while len(ww)<4:ww.append((0,0))
        weights=np.maximum([v[1] for v in ww],0);weights/=weights.sum()
        self.p.append((x,y,z+h));self.uv.append(uv);self.j.append([v[0] for v in ww]);self.w.append(weights)
        return len(self.p)-1
    def quad(self,a,b,c,d):
        self.idx.extend(((a,b,c),(a,c,d)))
    def grid(self, pts, height):
        start=len(self.p)
        rows,cols=pts.shape[:2]
        for row in range(rows):
            for col in range(cols):self.add(*pts[row,col],float(height(row/(rows-1),col/(cols-1))))
        for r in range(rows-1):
            for c in range(cols-1):
                i=start+r*cols+c;self.quad(i,i+1,i+cols+1,i+cols)
    def strip(self, path, width, h=.003):
        path=np.asarray(path)
        pts=[]
        for i,p in enumerate(path):
            d=path[min(i+1,len(path)-1)]-path[max(i-1,0)]
            d/=np.linalg.norm(d)
            side=np.array([d[1],-d[0]])
            w=width if np.isscalar(width) else width[i]
            pts.append([p+a*w*.5*side for a in np.linspace(-1,1,5)])
        self.grid(np.array(pts),lambda u,v:h+.001*np.sin(np.pi*v))
    def panel(self,x1,x2,y1,y2,h=.004):
        rows=[]
        for y in np.linspace(y1,y2,24):
            t=(y-y1)/(y2-y1)
            shift=.005*(1-min(t/.18,1))**2
            rows.append([(x,y) for x in np.linspace(x1+shift,x2-shift,15)])
        self.grid(np.asarray(rows),lambda u,v:h+.002*np.sin(np.pi*u)*np.sin(np.pi*v))
    def disc(self,x,y,r):
        M=24;start=len(self.p);self.add(x,y,.009)
        for a,h in [(.65,.009),(.88,.010),(1,.005)]:
            for t in np.arange(M)*2*np.pi/M:self.add(x+r*a*np.cos(t),y+r*a*np.sin(t),h)
        for k in range(M):self.idx.append((start,start+1+k,start+1+(k+1)%M))
        for i in range(2):
            for k in range(M):
                a=start+1+i*M+k;b=start+1+i*M+(k+1)%M;self.quad(a,a+M,b+M,b)
    def as_primitive(self,g,m,style):
        P=np.array(self.p,'float32');I=np.array(self.idx,'uint16')
        N=np.zeros_like(P);f=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]])
        rev=f[:,2]<0;I[rev]=I[rev][:,[0,2,1]];f[rev]*=-1
        for k in range(3):np.add.at(N,I[:,k],f)
        N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-9)
        d=dict(POSITION=P,NORMAL=N,TEXCOORD_0=np.array(self.uv,'float32'),
               JOINTS_0=np.array(self.j,'uint16'),WEIGHTS_0=np.array(self.w,'float32'))
        return primitive(g,d,I.reshape(-1,1),m,style)

def front_range(s):
    ys=np.linspace(.94,1.51,285)
    good=[float(y) for y in ys if all((r:=s.get(x,float(y))) and r[0]>.018 for x in [-.02,0,.02])]
    if not good:raise ValueError('Missing garment front')
    return min(good)+.018,max(good)-.020

def detail(g,s,style,maps,color):
    if style==3:return []
    y0,y1=front_range(s)
    span=y1-y0
    trim=Detail(s);accent=Detail(s);buttons=Detail(s)
    trimcolor=tuple(c*.56 for c in color)
    bcolor=(.045,.032,.021)
    def vertical(a,b,w=.025):
        trim.strip([[0,y] for y in np.linspace(a,b,64)],w)
    if style==4:
        vertical(y0,y1)
        for sign in [-1,1]:
            # Real knit patch pockets and bound openings.
            x1,x2=sorted((sign*.037,sign*.088))
            a=y0+.09*span;b=y0+.35*span
            accent.panel(x1,x2,a,b)
            trim.strip([[x,b] for x in np.linspace(x1,x2,20)],.012)
        for y in np.linspace(y0+.05*span,y1-.04*span,5):buttons.disc(0,y,.0088)
    elif style==5:
        trimcolor=(.025,.39,.40)
        vertical(y0+.015,y1,.018)
        # Contrast tape on a track top, continuous slanted athletic yoke.
        for sign in [-1,1]:
            trim.strip([[sign*x,y1-.09*span-.4*x] for x in np.linspace(.023,.085,32)],.022)
        accent.strip([[0,y] for y in np.linspace(y0+.025,y1-.004,65)],.0045,.006)
        buttons.panel(-.006,.006,y1-.042,y1-.022,.011)
        bcolor=(.30,.37,.36)
    elif style==6:
        trimcolor=tuple(c*.86 for c in color)
        vertical(y0,y1,.024)
        # Pointed collar panels following the neckline; shirt-style button placket.
        for sign in [-1,1]:
            trim.strip([[sign*(.022+.055*t), y1-.012-.069*t] for t in np.linspace(0,1,30)],np.linspace(.033,.003,30),.0045)
        for y in np.linspace(y0+.03*span,y1-.10*span,6):buttons.disc(0,y,.0057)
        accent.strip([[x,y1-.19*span] for x in np.linspace(.041,.095,25)],.011)
        bcolor=(.49,.46,.40)
    else:
        trimcolor=(.027,.023,.036)
        # Sculpted lapels, understated welt pockets and warm hardware.
        vertical(y0+.01,y1-.11,.022)
        for sign in [-1,1]:
            trim.strip([[sign*(.015+.077*t), y1-.13+.12*t] for t in np.linspace(0,1,30)],np.linspace(.025,.037,30),.0045)
            accent.strip([[sign*x,y0+.27*span+.10*x] for x in np.linspace(.042,.095,20)],.012)
        for y in [y0+.25*span,y0+.48*span]:buttons.disc(0,y,.009)
        bcolor=(.25,.155,.068)
    out=[]
    for mesh,name,matmaps,clr,met,rough in [
        (trim,'trim',maps,trimcolor,0,1),
        (accent,'seam',maps,tuple(c*.85 for c in color),0,1),
        (buttons,'hardware',None,bcolor,.18,.47)]:
        if mesh.p:
            mat=material(g,f'outfit_top_{STYLES[style][0]}_{name}',matmaps,clr,met,rough)
            out.append(mesh.as_primitive(g,mat,style))
    return out

def append_look(g, original, skin, body, pr, style, maps, color):
    j=g.j;root=next(n for n in j['nodes'] if n.get('name')=='AvatarRoot')
    extras=dict(orysaSlot='top',orysaLook=style)
    name=STYLES[style][0]
    new=copy.deepcopy(pr);new['material']=material(g,f'outfit_top_{name}',maps,color)
    new['extras']=extras.copy()
    # All designs are distinct mesh nodes using a common skinned pattern.
    surface=Surface(g,new)
    primitives=[new]+detail(g,surface,style,maps,color)
    top=copy.deepcopy(original);top.update(name=f'outfit_top_look{style}_{name}',mesh=len(j['meshes']),extras=extras.copy())
    j['meshes'].append(dict(name=top['name'],primitives=primitives,extras=extras.copy()))
    newbody=copy.deepcopy(body);newbody.update(name=f'AvatarBody_look{style}_{name}',mesh=len(j['meshes']),extras=extras.copy())
    bm=copy.deepcopy(j['meshes'][body['mesh']]);bm.update(name=newbody['name'],extras=extras.copy())
    for p in bm['primitives']:p['extras']=extras.copy()
    j['meshes'].append(bm)
    root['children'].extend([len(j['nodes']),len(j['nodes'])+1]);j['nodes'].extend([top,newbody])
    print(name,len(primitives),'primitives')

def build(actor, source, dst, mapsroot, obj):
    g=GLB(source);j=g.j
    target,bodyname=ACTORS[actor]
    assert len(j['skins'][0]['joints'])==73
    original=next(n for n in j['nodes'] if n['name']==target)
    body=next(n for n in j['nodes'] if n['name']==bodyname)
    assert all(n.get('extras',{}).get('orysaLook',0)<3 for n in j['nodes'] if n.get('extras',{}).get('orysaSlot')=='top')
    d,idx=make_garment(g,obj,target,bodyname,actor in ('marta','solomiia'))
    pr=primitive(g,d,idx,0,3)
    cache={}
    for style,(name,tex,color) in STYLES.items():
        maps=pbr(g,mapsroot,tex,cache)
        append_look(g,original,original['skin'],body,pr,style,maps,color)
    dst.parent.mkdir(parents=True,exist_ok=True)
    g.save(dst)
    print(actor,dst.stat().st_size)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--closets',type=Path,required=True)
    ap.add_argument('--textures',type=Path,required=True)
    ap.add_argument('--fisherman',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--b64',type=Path)
    ap.add_argument('--actors',nargs='+',choices=ACTORS,default=list(ACTORS))
    args=ap.parse_args()
    for actor in args.actors:
        name=f'{actor}-closet.glb'
        dst=args.output/name
        build(actor,args.closets/name,dst,args.textures,args.fisherman)
        if args.b64:
            data=base64.b64encode(dst.read_bytes());args.b64.mkdir(parents=True,exist_ok=True)
            for p in args.b64.glob(name+'.b64.part*'):p.unlink()
            for i in range(0,len(data),6500000):
                p=args.b64/f'{name}.b64.part{i//6500000+1:03}'
                p.write_bytes(data[i:i+6500000])
if __name__=='__main__':main()
