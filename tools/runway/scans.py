"""Rig seven licensed, fully clothed HSRD-100 LOD1 scans for the studio.

Source ZIPs from Digital Reality Lab, see static/scans-LICENSE.txt.
Load OBJ and PNG data only. Reprojection islands are generated from the actual
triangles, including the occlusion depth. No reference photos are needed.
"""
import json
import struct
import sys
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import Delaunay

import motion
from tailor import HAND, hand, WRIST
from scan_atlas import pad_face

ROOT=Path(__file__).resolve().parents[2]
SOURCES=['HSR0015-Body-032','HSR0028-Body-058','HSR0042-Body-011','HSR0081-Body-004','HSR0102-Body-042',
         'HSR0027-Body-053','HSR0040-Body-037']
CREDIT='Digital Reality Lab, HSRD-100 (2025), https://huggingface.co/datasets/digitalrealitylab/HSRD-100 — CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ — Orysa mesh, texture and rig adaptation of '
INITIAL=motion.BIND.copy()
SIZE=2048


def unpack(work,i):
    geo=work/f'{i}geo.npz'
    texture=work/f'{i}texture.png'
    if not geo.exists() or not texture.exists():
        with ZipFile(work/(SOURCES[i]+'.zip')) as z:
            data=z.read(next(n for n in z.namelist() if n.endswith('.obj'))).splitlines()
            points=np.loadtxt([v[2:] for v in data if v.startswith(b'v ')])[:,[0,2,1]]*[-1,1,1]
            points[:,1]-=points[:,1].min()
            points/=points[:,1].max()
            points[:,[0,2]]-=np.median(points[(points[:,1]>.55)&(points[:,1]<.7)][:,[0,2]],axis=0)
            uv=np.loadtxt([s[3:] for s in data if s.startswith(b'vt ')])[:,:2]
            faces=np.array([s[2:].replace(b'/',b' ').split() for s in data if s.startswith(b'f ')],int).reshape(-1,3,2)-1
            np.savez(geo,xyz=points,uv=uv,faces=faces)
            image=Image.open(BytesIO(z.read(next(n for n in z.namelist() if 'diffuse.png' in n)))).convert('RGB')
            image.thumbnail((3072,3072),Image.Resampling.LANCZOS)
            image.save(texture)
    data=np.load(geo)
    points,tex,f=data['xyz'],data['uv'],data['faces']
    tex[:,1]=1-tex[:,1]
    return points,tex,f,np.asarray(Image.open(texture))


def render(pos,uv,faces,texture,width,height):
    # Orthographic projection with a depth buffer and bilinear filtering.
    zbuffer=np.full((height,width),-1.e4)
    coords=np.zeros((height,width,2))
    for corners in faces:
        a,b,c=pos[corners[:,0]]
        ab=b-a
        ac=c-a
        det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<.001:continue
        x0,y0=np.maximum(0,np.floor(np.minimum(a,np.minimum(b,c))[:2]).astype(int))
        x1,y1=np.minimum([width,height],1+np.maximum(a,np.maximum(b,c))[:2].astype(int))
        if x0>=x1 or y0>=y1:continue
        y,x=np.ogrid[y0:y1,x0:x1]
        u=((x-a[0])*ac[1]-(y-a[1])*ac[0])/det
        v=((y-a[1])*ab[0]-(x-a[0])*ab[1])/det
        z=a[2]+ab[2]*u+ac[2]*v
        dst=zbuffer[y0:y1,x0:x1]
        mask=(u>=-.0001)&(v>=-.0001)&(u+v<=1.0001)&(z>dst)
        dst[mask]=z[mask]
        t,r,s=uv[corners[:,1]]
        coords[y0:y1,x0:x1][mask]=t+(r-t)*u[mask,None]+(s-t)*v[mask,None]
    sample=(coords*texture.shape[0]-.5).transpose(2,0,1)[::-1]
    rgb=np.stack([map_coordinates(ch,sample,order=1,mode='nearest') for ch in texture.transpose(2,0,1)],axis=-1)
    rgb[zbuffer<-1]=[65,61,76]
    return rgb,zbuffer


def orient(i,p):
    # Stabilize the upper body about its spine. Keep asymmetric poses.
    x,y,z=p.T
    yaw=[.21,.071,.156,-.17,-.08,.39,.23][i]
    c,s=np.cos(yaw),np.sin(yaw)
    p[:,[0,2]]=np.c_[c*x+s*z,c*z-s*x]
    p[:,0]-=np.median(x[(y>.75)&(y<.79)])*.5
    # Bring a strongly angled head towards a three-quarter portrait.
    a=[.0,.02,-.10,.155,.39,-.46,-.22][i]*motion.smooth((y-.804)/.094)
    cx=np.median(x[y>.904])
    cz=np.median(z[y>.904])
    p[:,[0,2]]=np.c_[cx+(x-cx)*np.cos(a)+(z-cz)*np.sin(a),
                      cz+(z-cz)*np.cos(a)-(x-cx)*np.sin(a)]
    return p


def projection(p):
    eye=p[(p[:,1]>.917)&(p[:,1]<.967),0]
    center=np.percentile(eye,[8,92]).mean()
    return np.stack([256+(p[:,0]-center)*2960,216+(.93-p[:,1])*2910,p[:,2]],1)


def prepare(work,i):
    p,t,f,img=unpack(work,i)
    orient(i,p)
    face=projection(p)
    selected=(p[f[:,:,0],1].max(1)>.837)
    rgb,depth=render(face,t,f[selected],img,512,512)
    Image.fromarray(rgb).save(work/f'face{i}.png')
    np.save(work/f'depth{i}.npy',depth)
    print(i,flush=True)


# Millimetres in normalized rest space. Each capture has a different stride,
# shoulder line and arm position. The two arm guides run from shoulder to cuff.
ARMS=[
 [(-93,-14,-116,-6,-136,14),(93,-12,112,13,114,46)],
 [(-95,-25,-120,-16,-147,-30),(96,-15,111,9,115,50)],
 [(-128,-8,-173,-3,-187,6),(124,24,157,44,141,84)],
 [(-95,0,-125,29,-146,78),(105,0,104,-22,127,-25)],
 [(-67,0,-105,4,-114,20),(116,4,134,-5,134,15)],
 [(-91,6,-123,5,-164,-20),(104,2,151,58,171,155)],
 [(-112,-9,-153,-46,-196,-74),(112,-10,152,0,150,49)]]
LEGS=[
 [(-53,-31,-21,-22),(59,-75,45,-196)],
 [(-34,-12,-23,-18),(52,-63,53,-129)],
 [(-57,-38,-80,-63),(69,21,81,22)],
 [(-81,-5,-59,-167),(42,32,19,35)],
 [(-12,19,-2,17),(75,-71,74,-174)],
 [(-13,29,-2,6),(79,-38,52,-160)],
 [(-60,38,-61,25),(35,-84,21,-159)]]
S=motion.smooth


def segment(p,tri,i):
    # Select sleeves by minimum path length on the surface. Unlike an x cut
    # this separates the wrist from the pocket directly behind it.
    x,y,z=p.T
    picks=[]
    for sign,guide in zip([-1,1],ARMS[i]):
        x0,z0,x1,z1,x2,z2=guide
        ax=np.interp(y,[.45,.50,.625,.794],[x2,x2,x1,x0])*.001
        az=np.interp(y,[.45,.50,.625,.794],[z2,z2,z1,z0])*.001
        r=np.hypot(x-ax,z-az)
        picks.append(r)
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    a,b=edges.T
    graph=coo_matrix((np.linalg.norm(p[a]-p[b],axis=1),(a,b)),shape=(len(x),len(x))).tocsr()
    part=np.where(y>.833,0,1)
    radius=.048 if i==2 else .035 if i>=5 else .031
    for sign,r in zip([-1,1],picks):
        side=sign*x
        candidates=(y>.365)&(y<.83)&(side>.058)&(r<radius+.039)
        sleeve=(side>[.105,.106,.142,.112,.087 if sign<0 else .121,.117 if sign<0 else .134,.134][i])&(r<radius+.018)
        sleeve&=(y<.793)&(y>.402)
        torso=(side<.074)|(r>radius+.04)|(y<.382)
        arm=dijkstra(graph,indices=np.flatnonzero(sleeve),directed=False,min_only=True)
        root=dijkstra(graph,indices=np.flatnonzero(torso),directed=False,min_only=True)
        part[candidates&((arm<root)|(r<radius*.65))]=sign*2
    return part


def fit(i,p,tri,parts):
    x,y,z=p.T
    bind={}
    original=p.copy()
    for side,sign,guide in zip(['R','L'],[-1,1],ARMS[i]):
        a,b,c,d,e,f=np.array(guide)*.001
        sleeve=parts==2*sign
        wrist=np.array([sign*(.163 if i in (2,6) else .146),.493,.027])
        # Straighten the forearm and slightly open the pose. The same local
        # wrist frame can now be used by all the phalanges of the MPFB hand.
        reach=S((.73-y[sleeve])/.218)
        centre=np.interp(y[sleeve],[.49,.625,.79],[e,c,a])
        depth=np.interp(y[sleeve],[.49,.625,.79],[f,d,b])
        x[sleeve]+=reach*(wrist[0]-e)
        z[sleeve]+=reach*(wrist[2]-f)
        cuff=S((.536-y[sleeve])/.043)
        x[sleeve]+=cuff*(wrist[0]-x[sleeve])*.64
        z[sleeve]+=cuff*(wrist[2]-z[sleeve])*.62
        if i>=5:
            # The new walking scans have one hand reaching forward and one
            # behind. Align both arm axes before calculating the twist joints.
            target=.166 if i==6 else .124
            level=[.49,.51,.565,.625,.70,.755,.79]
            tx=sign*np.array([abs(wrist[0]),abs(wrist[0]),.165 if i==6 else .136,
                              target,.148 if i==6 else .111,.130 if i==6 else .102,abs(a)])
            tz=[.027,.025,.013,.003,-.004,-.007,b]
            # Measured cross sections of the original sleeves, from cuff up.
            ax,az={
                (5,-1):([170,159,133,123,109,101,91],[-24,-17,-5,5,12,13,6]),
                (5, 1):([171,171,164,151,137,120,104],[157,148,96,58,23,10,2]),
                (6,-1):([200,191,168,153,134,122,112],[-76,-71,-59,-46,-20,-11,-9]),
                (6, 1):([150,151,158,152,137,124,112],[54,44,18,0,-9,-10,-10])
            }[i,sign]
            h=y[sleeve]
            dx=original[sleeve,0]-np.interp(h,level,ax)*.001*sign
            dz=original[sleeve,2]-np.interp(h,level,az)*.001
            cuff=S((.548-h)/.052)
            taper=(1-.3*cuff)*(.84 if i==5 else .96)
            blend=S((.795-h)/.096)
            x[sleeve]=original[sleeve,0]+blend*(np.interp(h,level,tx)+dx*taper-original[sleeve,0])
            z[sleeve]=original[sleeve,2]+blend*(np.interp(h,level,tz)+dz*taper-original[sleeve,2])
            a,c,d=sign*(.129 if i==6 else .101),sign*target,.003
        if i==0:
            # Blend the trimmed surface into an elliptical arm and cuff.
            section=S((.714-y[sleeve])/.102)
            cx=centre+reach*(wrist[0]-e)
            cz=depth+reach*(wrist[2]-f)
            radius=np.interp(y[sleeve],[.49,.57,.65,.72],[.016,.021,.022,.024])
            dx=x[sleeve]-cx
            dz=z[sleeve]-cz
            length=np.maximum(.004,np.hypot(dx,dz))
            pull=section*(radius/length-1)*.73
            x[sleeve]+=dx*pull
            z[sleeve]+=dz*pull
        if i>=5:
            # Keep the scanned wrist within the reconstructed palm.
            near=sleeve&(y<.526)
            radial=p[near][:,[0,2]]-wrist[[0,2]]
            norm=np.linalg.norm(radial,axis=1)
            f0=S((.526-y[near])/.032)*np.maximum(0,1-.014/np.maximum(norm,.0001))
            x[near]-=radial[:,0]*f0
            z[near]-=radial[:,1]*f0
            # Remove surplus width from the rear of the scanned elbows.
            arm=sleeve&(y<.72)&(y>.51)
            hh=y[arm]
            dx=x[arm]-np.interp(hh,level,tx)
            dz=z[arm]-np.interp(hh,level,tz)
            length=np.hypot(dx,dz)
            limit=np.interp(hh,[.51,.56,.645,.72],[.016,.022,.027,.033])*(1.2 if i==6 else 1)
            amt=S((.72-hh)/.055)*np.maximum(0,1-limit/np.maximum(.001,length))
            x[arm]-=amt*dx
            z[arm]-=amt*dz
        bind['Wrist_'+side]=wrist
        bind['Elbow_'+side]=[c,.622,d]
        bind['Shoulder_'+side]=[a,.787,b]
        bind['Forearm_'+side]=[(c+wrist[0])/2,.564,(d+wrist[2])/2]
        finger_offset=wrist-WRIST*[sign,1,1]
        for key,where in zip([k for k in motion.NAMES if k.endswith('_'+side) and k[:-3] in motion.FINGERS],
                             hand(sign,i+8)[1]):
            bind[key]=where+finger_offset
    # Bring the feet back underneath the hips before applying the IK clips.
    offsets=[]
    for sign,(kx,kz,fx,fz) in zip([-1,1],LEGS[i]):
        kx,kz,fx,fz=np.array([kx,kz,fx,fz])*.001
        cx=np.interp(y,[.063,.254,.455],[fx,kx,.052*sign])
        cz=np.interp(y,[.063,.254,.455],[fz,kz,0])
        offsets.append([cx,cz,np.hypot(x-cx,z-cz)])
    lower=(y<(.36 if i==3 else .46))&(np.abs(parts)!=2)
    right=offsets[0][2]<offsets[1][2]
    for sign,(cx,cz,_) in zip([-1,1],offsets):
        mask=lower&(right==(sign<0))
        parts[mask]=3*sign
        blend=S(((.36 if i==3 else .46)-y[mask])/(.16 if i==3 else .24))
        x[mask]+=blend*(sign*.06-cx[mask])
        z[mask]+=blend*(.005-cz[mask])
        y[mask]-=y[mask].min()*S((.185-y[mask])/.115)
    if i>=5:
        settle_stride(i,p,parts,original)
    if i==0:
        # Smooth only the contact edge. Preserve the photographed seam in front.
        x0=np.where(x<0,.099,.088)
        edge=S((abs(x)-.069)/.016)*S((.68-y)/.07)*S((y-.352)/.092)*(abs(parts)!=2)
        expected=x0-.49*abs(z)**2/.078
        x+=np.sign(x)*edge*(expected-abs(x))*.58
        # Move the occluded strip of the original inner sleeve underneath
        # the sweater. This prevents the darker reverse side from projecting
        # through when the arm swings away from the waist.
        side=(abs(parts)!=2)&(abs(x)>.059)&(y>.49)&(y<.747)
        width=np.interp(y[side],[.49,.565,.61,.637,.668,.7,.747],
                        [.106,.084,.077,.074,.076,.083,.104])
        ax=abs(x[side])
        outer=np.maximum(.003,width-.059)
        x[side]=np.sign(x[side])*(.059+outer*np.tanh((ax-.059)/outer*1.28))
        # Round the cuff before attaching the knitted band to each wrist.
        for sign in (-1,1):
            mask=(parts==2*sign)&(y<.552)
            centre=.143*sign
            dx=x[mask]-centre
            dz=z[mask]-.026
            r=np.hypot(dx,dz*.83)
            pull=S((.552-y[mask])/.03)*np.maximum(0.,1-.016/np.maximum(.001,r))
            x[mask]-=dx*pull
            z[mask]-=dz*pull
    return bind


def settle_stride(i,p,parts,original):
    # Register each leg in its own moving cross-section, with a shared
    # rotation and translation at the hips to keep the inseam continuous.
    x,y,z=p.T
    lower=(y<.64)&(np.abs(parts)!=2)
    ox,h,oz=original[lower].T
    level=[.064,.125,.185,.22,.254,.31,.355,.41,.46,.52,.58,.64]
    if i==5:
        guides=[[-2,-8,-14,-16,-16,-24,-21,-32,-36,-34,-42,-45],
                [ 6, 7, 14, 20, 29, 36, 40, 42, 41, 34, 31, 28],
                [52,42,54,71,79,78,81,80,76,70,62,56],
                [-160,-145,-94,-56,-38,-9,-10,-5,4,4,7,17]]
    else:
        guides=[[-61,-60,-60,-61,-60,-58,-56,-60,-59,-58,-58,-57],
                [ 25, 28, 27, 29, 38, 41, 40, 34, 22, 17, 13, 10],
                [ 21, 16, 21, 22, 35, 28, 35, 41, 44, 46, 48, 50],
                [-159,-143,-123,-111,-84,-66,-45,-24,-12,-9,-6,-4]]
    ax,az,bx,bz=[.001*np.interp(h,level,row) for row in guides]
    theta=np.arctan2(bz-az,bx-ax)
    c,s=np.cos(theta),np.sin(theta)
    side=np.where((ox-(ax+bx)/2)*c+(oz-(az+bz)/2)*s<0,-1,1)
    parts[lower]=np.where(h<.46,3*side,1)
    cx=np.where(side==-1,ax,bx)
    cz=np.where(side==-1,az,bz)
    dx,dz=ox-cx,oz-cz
    # Below the knee the planted shoe already faces the camera.
    angle=theta*S((h-.18)/.15)-(.36 if i==5 else .10)*(1-S((h-.085)/.10))
    target=np.interp(h,[.064,.255,.32,.38,.46,.64],[.060,.060,.056,.051,.052,.055])
    step=S((.64-h)/.07)
    tx=dx*np.cos(angle)+dz*np.sin(angle)+target*side
    tz=dz*np.cos(angle)-dx*np.sin(angle)+np.interp(h,[.064,.13,.255,.37,.46],[-.004,-.008,.002,.012,.005])
    x[lower]=ox+step*(tx-ox)
    z[lower]=oz+step*(tz-oz)
    # Keep the seam high, with continuous falloff into the inner thigh.
    gap=.085 if i==5 else .025
    fade=S((h-.23)/.095)*S((.466-h)/.124)
    y[lower]=h+gap*fade*S((.055-abs(tx))/.047)
    if i==5:
        # Smooth out a flat scanning remnant above the crown.
        cap=y>.97
        y[cap]=.970+(y[cap]-.970)/(1+45*(y[cap]-.970))


def pair_shoes(i,p,parts,f,t):
    # One boot was captured in toe-off. Mirror the planted boot and
    # stitch the two rings inside the denim, leaving all UV seams intact.
    tri=f[:,:,0]
    level=.184
    low=p[tri,1].mean(1)<level
    remove=low&(parts[tri[:,0]]==3)
    source=f[low&(parts[tri[:,0]]==-3)]
    other=f[~remove]
    def edge_loop(rows):
        e=np.concatenate([rows[:,[j,(j+1)%3]] for j in range(3)])
        a,b=e[:,:,0].T
        edge=e[~np.isin(b*len(p)+a,a*len(p)+b)]
        edge=edge[(abs(p[edge[:,:,0],1]-level)<.02).all(1)]
        ids=np.unique(edge[:,:,0])
        x,y,z=p[ids].T
        return ids[np.argsort(np.arctan2(z+.005,abs(x)-.06))]
    first=edge_loop(f[remove])
    foot=edge_loop(source)
    ids,inv=np.unique(source[:,:,0],return_inverse=True)
    reflected=p[ids]*[-1,1,1]
    reflected[:,1]-=.002*S((reflected[:,1]-.14)/.04)
    second=len(p)+np.searchsorted(ids,foot)
    source=source.copy()
    source[:,:,0]=len(p)+inv.reshape(-1,3)
    source=source[:,::-1]
    p=np.vstack([p,reflected])
    parts=np.r_[parts,np.full(len(ids),3)]
    # Match both rings to a smooth common cross section with a 2 mm cuff.
    loops=[first,second]
    for ix,ring in enumerate(loops):
        x,y,z=p[ring].T
        ang=np.arctan2(z+.005,x-.060)
        p[ring]=np.c_[.060+.033*np.cos(ang),0*y+level-ix*.002,-.005+.036*np.sin(ang)]
    # Match the radius either side of the join to avoid a ledge.
    mid=(parts==3)&(abs(p[:,1]-level)<.065)
    x,h,z=p[mid].T
    theta=np.arctan2(z+.005,x-.060)
    gain=S((.065-abs(h-level))/.057)
    p[mid,0]=x+gain*(.060+.033*np.cos(theta)-x)
    p[mid,2]=z+gain*(-.005+.036*np.sin(theta)-z)
    def angles(ids):
        a=np.arctan2(p[ids,2]+.005,p[ids,0]-.06)
        return np.r_[a,a[0]+2*np.pi]
    a,b=angles(first),angles(second)
    m=n=0
    seam=[]
    while m<len(first) or n<len(second):
        u,v=first[m%len(first)],second[n%len(second)]
        if n==len(second) or (m<len(first) and a[m+1]<b[n+1]):
            m+=1
            seam.append([u,first[m%len(first)],v])
        else:
            n+=1
            seam.append([u,second[n%len(second)],v])
    stitch=np.stack([seam,np.full_like(seam,len(t))],axis=2)
    return p,parts,np.vstack([other,source,stitch]),np.vstack([t,[900/SIZE,(SIZE+100)/SIZE]])


def detach(p,parts,f,img,t):
    # Scanners merge cloth at the inner arm and fingers resting on trousers.
    # Split the contact surface before bending the elbow. Fill exposed side
    # polygons on a local YZ plane, interpolating the colour at the cut.
    tri=f[:,:,0]
    arms=np.abs(parts)==2
    cut=(arms[tri].sum(1)%3!=0)&(p[tri,1].mean(1)<.72)
    cut|=((p[:,1]<.485)&arms)[tri].any(1)
    kept=f[~cut]
    def edges(rows):
        return np.concatenate([rows[:,[j,(j+1)%3]] for j in range(3)])
    boundary=edges(kept)
    a,b=boundary[:,:,0].T
    deleted=edges(f[cut])[:,:,0]
    edge=boundary[np.isin(b*len(p)+a,deleted[:,0]*len(p)+deleted[:,1])]
    edge=edge[parts[edge[:,0,0]]==parts[edge[:,1,0]]]
    a,b=edge[:,:,0].T
    graph=coo_matrix((np.ones(len(a)),(a,b)),shape=(len(p),len(p)))
    _,labels=connected_components(graph,directed=False)
    fills=[]
    for group in np.unique(labels[a]):
        ring=edge[labels[a]==group]
        points,ix=np.unique(ring[:,:,0],return_index=True)
        if len(points)<4 or np.ptp(p[points,1])<.012:continue
        coords=p[points,1:]
        faces=Delaunay(coords,qhull_options='QJ').simplices
        # Odd crossing rule also works for concave outlines.
        # Close an open seam at the armpit or cuff within the same part.
        counts=np.bincount(ring[:,:,0].ravel(),minlength=len(p))
        ends=points[counts[points]%2==1]
        contour=ring[:,:,0]
        if len(ends):
            ends=ends[np.argsort(p[ends,1])]
            contour=np.vstack([contour,ends.reshape(-1,2)])
        y,z=coords[faces].mean(axis=1).T[:,:,None]
        Y,Z=p[contour,1:].transpose(2,1,0)
        sides=(Z[0]>z)!=(Z[1]>z)
        intercept=Y[0]+(Y[1]-Y[0])*(z-Z[0])/(Z[1]-Z[0]+1e-12)
        faces=faces[(sides&(y<intercept)).sum(axis=1)%2==1]
        if not len(faces):continue
        neg=(np.mean(p[points,0])<0)^arms[points[0]]
        if neg:faces=faces[:,::-1]
        ref=t[ring[:,:,1].ravel()[ix]]
        rgb=img[tuple(np.clip(ref[:,::-1]*len(img),0,len(img)-1).astype(int).T)]
        fills.append((points,faces,rgb))
    return kept,fills


def scanned(work,i):
    p,t,f,img=unpack(work,i)
    orient(i,p)
    face=projection(p)
    rgb=np.array(Image.open(work/f'face{i}.png'))
    depth=np.load(work/f'depth{i}.npy')
    # The frontal island is only assigned to visible facial triangles.
    u,v=np.clip(face[:,:2].round().astype(int),0,511).T
    flags=(u>6)&(u<506)&(v>6)&(v<506)&(abs(face[:,2]-depth[v,u])<.009)
    parts=segment(p,f[:,:,0],i)
    if i==0:
        # Indigo denim and knitwear touch at both hips. Separate them using
        # diffuse colour before estimating the inside of the sleeve.
        raw=f.reshape(-1,2)
        rgb=img[tuple(np.clip(t[raw[:,1],::-1]*len(img),0,len(img)-1).astype(int).T)].astype(float)
        colour=np.zeros_like(p)
        np.add.at(colour,raw[:,0],rgb)
        colour/=np.maximum(1,np.bincount(raw[:,0],minlength=len(p)))[:,None]
        x,y,z=p.T
        blue=colour[:,2]-colour[:,0]
        area=(abs(x)>.067)&(abs(x)<.129)&(y>.403)&(y<.625)
        parts[area&(blue>10)]=1
        knit=area&(y>.511)&(blue<6)&(abs(x)>.07)
        parts[knit]=np.sign(x[knit]).astype(int)*2
        # The forehead has a tiny tracking marker in the source UV island.
        # Relocate just those samples to the adjacent unobstructed skin.
        u,v=np.mgrid[:512,:512]
        stamp=(u-114)**2+(v-242)**2<39
        rgb_face=np.array(Image.open(work/f'face{i}.png'))
        rgb_face[stamp]=rgb_face[u[stamp],v[stamp]+13]
        rgb=rgb_face
    a,b=f[:,:,0].ravel(),np.roll(f[:,:,0],1,axis=1).ravel()
    _,labels=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(p),len(p))),directed=False)
    # Reject disconnected reconstruction debris and flatten fragments of floor.
    f=f[(labels[f[:,0,0]]==np.bincount(labels).argmax())&(p[f[:,:,0],1].max(1)>.004)]
    # Clip the thin stage markers and discard the leftover islands.
    foot=p[f[:,:,0],1].max(1)
    sides=np.where(p[f[:,:,0],0].mean(1)<0,0,1)
    if i>=5:
        sides=(p[f[:,:,0],2].mean(1)<-.055).astype(int)
    ankle=np.asarray(LEGS[i])[sides,2:]*.001
    delta=p[f[:,:,0],:][:,:,[0,2]].mean(1)-ankle
    f=f[(foot>.028)|((abs(delta[:,0])<.049)&(delta[:,1]>-.059)&(delta[:,1]<.146))]
    if i==0:
        # Remove the remaining paper calibration tag under the left boot.
        sole=(p[f[:,:,0],1].max(1)<.026)
        stripe=img[tuple(np.clip(t[f[sole,:,1],::-1]*len(img),0,len(img)-1).astype(int).transpose(2,0,1))]
        sole[sole]=stripe.max(axis=(1,2))>160
        f=f[~sole]
    if i>=5:
        # Crop remaining floor markers at the rear of the planted heel.
        heel=p[f[:,:,0]].mean(1)
        f=f[~((heel[:,1]<.012)&(heel[:,2]<(-.016 if i==6 else -.029)))]
    f,fills=detach(p,parts,f,img,t)
    anchors=fit(i,p,f[:,:,0],parts)
    if i>=5:
        p,parts,f,t=pair_shoes(i,p,parts,f,t)
        flags=np.pad(flags,(0,len(p)-len(flags)))
        # Relax short reconstruction spikes around the elbows and crotch.
        tri=f[:,:,0]
        u,v=tri.ravel(),np.roll(tri,1,axis=1).ravel()
        g=coo_matrix((np.ones(len(u)),(u,v)),shape=(len(p),len(p))).tocsr()
        g=g+g.T
        degree=np.asarray(g.sum(axis=1)).ravel()
        x,h,z=p.T
        gain=np.maximum(S((h-.48)/.032)*S((.775-h)/.057),
                        S((h-.28)/.05)*S((.49-h)/.045)*(abs(x)<.05))
        gain[degree==0]=0
        for _ in range(6):
            p+=.53*gain[:,None]*(g@p/np.maximum(1,degree)[:,None]-p)
        # A folded UV island next to the waist contains unrelated pattern
        # samples. Reproject the occluded side with a small fabric swatch.
        if i==5:
            cx,h,cz=p[f[:,:,0]].mean(1).T
            panel=(h>.51)&(h<.652)&(cz<.045)&(abs(parts[f[:,:,0]])!=2).all(1)
            f[panel,:,1]=len(t)+np.clip(((p[f[panel,:,0],1]-.50)*600).astype(int),0,95)
            t=np.vstack([t,np.c_[np.full(96,872.),SIZE+166+np.arange(96)]/SIZE])
    uv=t*SIZE
    # Duplicate seam vertices so the original atlas keeps the side and nape.
    island=flags[f[:,:,0]].all(axis=1)
    f[island,:,1]=f[island,:,0]+len(t)
    tex=np.vstack([uv,face[:,:2]+[.5,SIZE+.5]])
    pairs,faces=np.unique(f.reshape(-1,2),axis=0,return_inverse=True)
    xyz=p[pairs[:,0]]
    tex=tex[pairs[:,1]]
    labels=parts[pairs[:,0]]
    faces=faces.reshape(-1,3)
    # Fill the three remaining tiles with representative skin to keep the
    # fingers independent of the user-specific portrait.
    atlas=Image.new('RGB',(SIZE,SIZE+512))
    atlas.paste(Image.fromarray(img).resize((SIZE,SIZE),Image.Resampling.LANCZOS))
    atlas.paste(Image.fromarray(pad_face(rgb,depth)),(0,SIZE))
    refs=np.array(motion.REF[i+7])*.1
    px,py=np.round(refs[205,:2]).astype(int)-[0,SIZE]
    swatch=rgb[py-11:py+11,px-11:px+11]
    tone=tuple(int(v) for v in np.median(swatch,axis=(0,1)))
    atlas.paste(tone,(530,SIZE,SIZE,SIZE+512))
    if i>=5:
        atlas.paste((62,77,92),(884,SIZE+90,913,SIZE+114))
        for row in range(100):
            dye=[223,113,54] if row<73 else [65,51,49] if row<81 else [218,190,156]
            color=tuple(round(v*(.98+.035*np.sin(.18*row))) for v in dye)
            atlas.paste(color,(860,SIZE+165+row,884,SIZE+166+row))
    for k,(points,facets,colors) in enumerate(fills):
        # One small shaded fabric tile per patch in the unused atlas strip.
        tile=1000+(k%14)*72
        top=SIZE+(k//14)*72
        med=np.median(colors,axis=0)
        if not np.any(np.abs(parts[points])==2):
            # Mix fabric from the intact side into the occluded patch.
            med=np.array([[83,111,141],[44,55,76],[30,52,43],[188,164,139],[96,73,134],[203,106,53],[69,72,85]][i])
        elif i==3: med=np.array([189,168,146])
        if i==0:
            # Match the occluded sleeve to the fabric rather than the shadow.
            med=np.array([95,101,75]) if abs(parts[points[0]])==2 else np.array([69,101,129])
        patch=np.uint8(med[None,None,:]*np.linspace(.91,1.02,72)[None,:,None])
        atlas.paste(Image.fromarray(patch).resize((72,72)),(tile,top))
        faces=np.vstack([faces,len(xyz)+facets])
        xyz=np.vstack([xyz,p[points]])
        labels=np.r_[labels,parts[points]]
        tex=np.vstack([tex,np.c_[tile+12+np.linspace(0,47,len(points)),np.full(len(points),top+36)]])
    for sign,side in [(-1,'R'),(1,'L')]:
        fingers,_=hand(sign,i+8)
        fingers+=anchors['Wrist_'+side]-WRIST*[sign,1,1]
        facets=np.asarray(HAND['faces'])[:,::sign]
        faces=np.vstack([faces,len(xyz)+facets])
        xyz=np.vstack([xyz,fingers])
        labels=np.r_[labels,np.full(len(fingers),sign*4)]
        tex=np.vstack([tex,np.tile([800,SIZE+256],(len(fingers),1))])
    if i in (0,6):
        # Give the sweater a real, ribbed closed cuff so its cut edge is
        # inside the fabric in profile, during elbow bend and wrist rotation.
        rings=[(.532,.012),(.522,.0178),(.517,.0185),(.510,.0180),
               (.505,.0175),(.495,.0170),(.479,.0168),(.477,.0162),(.477,.008)]
        for sign in [-1,1]:
            count=80
            theta=np.arange(count)*2*np.pi/count
            rows=[]
            for h,radius in rings:
                r=radius+.00026*np.cos(32*theta)
                rows.append(np.stack([(.163 if i==6 else .143)*sign+r*np.cos(theta),np.full(count,h),
                                      .026+1.31*r*np.sin(theta)],axis=1))
            rows=np.vstack(rows)
            start=len(xyz)
            a=np.arange(count*(len(rings)-1))+start
            b=a+np.where((a-start)%count==count-1,1-count,1)
            faces=np.vstack([faces,np.stack([a,b,a+count],1),np.stack([b,b+count,a+count],1)])
            xyz=np.vstack([xyz,rows])
            labels=np.r_[labels,np.full(len(rows),sign*2)]
            tex=np.vstack([tex,np.tile([634,SIZE+196],(len(rows),1))])
        atlas.paste((44,51,65) if i==6 else (94,99,69),(603,SIZE+171,669,SIZE+230))
    stream=BytesIO()
    atlas.save(stream,format='JPEG',quality=91,subsampling=0)
    return (xyz,tex/atlas.size,faces,labels,atlas.size,anchors),stream.getvalue()


def compile_scan(work,i):
    num=i+8
    path=work/f'runway-{i+3}.glb'
    motion.BIND[:]=INITIAL
    if not (work/f'face{i}.png').exists():prepare(work,i)
    data,jpeg=scanned(work,i)
    # The same packer is used for both scanned and procedural costumes.
    doc={'asset':{'version':'2.0','copyright':CREDIT+SOURCES[i]},'scene':0,'scenes':[{'nodes':[0]}],
         'nodes':[{'name':f'Look{num}','mesh':0}], 'accessors':[],
         'meshes':[{'name':f'Look{num}','primitives':[{'material':0,'attributes':{}}]}],
         'materials':[{'doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},
                        'metallicFactor':0.,'roughnessFactor':.76}}],
         'textures':[{'sampler':0,'source':0}],'samplers':[{'magFilter':9729,'minFilter':9987}],
         'images':[{'mimeType':'image/jpeg','bufferView':0}],
         'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(jpeg)}],'buffers':[{'byteLength':len(jpeg)}]}
    header=json.dumps(doc).encode()
    header+=b' '*(-len(header)%4)
    # The intermediate will immediately be packed into a standard glTF file.
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(header)+len(jpeg),len(header),0x4e4f534a)+header+
                     struct.pack('<II',len(jpeg),0x004e4942)+jpeg)
    motion.build(path,{},data)


if __name__=='__main__':
    work=Path(sys.argv[1]).resolve()
    motion.REF[7:]=json.loads(Path(__file__).with_name('scan-landmarks.json').read_text())
    for index in (map(int,sys.argv[2:]) if len(sys.argv)>2 else range(len(SOURCES))):
        compile_scan(work,index)
    (ROOT/'static/face-atlas.json').write_text(json.dumps(dict(refs=motion.REF,triangles=motion.SOURCE['triangles']),separators=(',',':'))+'\n')
