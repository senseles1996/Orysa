"""Fit a continuous angular UV strip to each portrait without a seam at the ears.
Source scans are the fictional Orysa cast. Reuse the side views of the two
campaign templates for the unseen part of the temples, ears and neck.
"""
import json
from io import BytesIO
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter
from scipy.interpolate import PchipInterpolator, LinearNDInterpolator

SOURCE=json.loads(Path(__file__).with_name('source-landmarks.json').read_text())
REMAP=(2,4,5,6,7)
# crown, eye line, chin, collar, eye axis, rear axis, half turn in px / radian
SHAPE={2:(39,80,129,165,378,1150,38),4:(74,123,171,205,129,897,38),
       5:(74,130,175,210,374,1151,37),6:(79,123,168,207,618,1403,37),
       7:(27,106,180,245,323,749,63)}


def layout(n):
    return (512,1536,154,430) if n==7 else (256+(n-1)%3*512,1024,78,408)


def axes(n,y):
    top,eye,chin,collar,front,back,sx=SHAPE[n]
    x=front+np.zeros_like(y)
    return x,sx


def remap(n):
    ref=np.array(SOURCE['refs'][n-1])/10.
    top,eye,chin,collar,*_=SHAPE[n]
    mid,h,scale,dy=layout(n)
    x,y,z=ref.T
    axis,sx=axes(n,y)
    if n==7:
        # The campaign shot has a strong yaw. Fit the visible points to the
        # neutral female template before projecting onto the curved surface.
        x,y,z=np.asarray(SOURCE['refs'][4]).T*.1
        axis,sx=373.5,36.5
        y=np.interp(y,[108,130,142,155,175.4],[67,106,130,153,180])
    uv=np.stack([mid+(x-axis)*scale/sx,h+22+(y-top)*dy/(collar-top),z],1)
    return np.rint(uv*10).astype(int).tolist()


REF=[remap(i) if i in REMAP else ref for i,ref in enumerate(SOURCE['refs'],1)]


def sample(img,x,y):
    return np.stack([map_coordinates(plane,[y,x],order=1,mode='nearest')
                     for plane in img.transpose(2,0,1)],-1).astype(float)


def templates(path):
    data=path.read_bytes()
    size=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+size])
    for image in doc['images']:
        if image['name'] not in ('Mila UV','Leo UV'):continue
        view=doc['bufferViews'][image['bufferView']]
        start=28+size+view.get('byteOffset',0)
        yield image['name'],np.asarray(Image.open(BytesIO(data[start:start+view['byteLength']])))


def ramp(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return (u*u*(3-2*u))[:,:,None]


def fit_bob(band,ear,rear,y,u,v,a):
    # Reproject the three-quarter portrait into the rest-pose UVs, then
    # feather its boundary into the temples. Keep the bob out of the eyes.
    neutral=np.array(REF[6])[:,:2]*.1
    captured=np.array(SOURCE['refs'][6])[:,:2]*.1
    region=(slice(68,354),slice(366,658))
    coords=LinearNDInterpolator(neutral,captured)(u[region],v[region]+1536)
    valid=np.isfinite(coords[:,:,0])
    xx,yy=np.nan_to_num(coords).transpose(2,0,1)
    # Avoid folding the less visible temple back over the far eye.
    image=sample(band,xx,yy)
    # The far cheek is hidden by a curl in the reference. Reconstruct it
    # from its visible counterpart without mirroring the entire expression.
    mix=ramp(529,584,u[region])
    mix=np.where(valid[:,::-1,None],mix,0)
    image=image*(1-mix)+image[:,::-1]*mix
    mask=gaussian_filter(np.clip(distance_transform_edt(valid)/28,0,1),1.9)
    mask*=valid
    mask=mask[:,:,None]
    neck=ramp(179,195,y)
    hair=np.maximum(ramp(.71,1.02,a)*(1-neck),1-ramp(39,62,y))
    base=ear*(1-hair)+rear*hair
    base[region]=image*mask+base[region]*(1-mask)
    return base


def texture(data,ids,profiles):
    src=np.asarray(Image.open(BytesIO(data)).convert('RGB'))
    h,w=src.shape[:2]
    # Extend the outside hair colours beneath subpixel highlights on the edge.
    band=src[:255].copy()
    mask=band.min(2)>135
    band[mask]=band[tuple(distance_transform_edt(mask,return_distances=False,return_indices=True)[:,mask])]
    out=np.zeros((h+512,w,3),dtype=np.uint8)
    out[:h]=src
    # Extend textile colours into the UV padding for mipmapped cuffs and hems.
    if w==1536:
        white=src.min(2)>191
        near=distance_transform_edt(white,return_distances=False,return_indices=True)
        out[:h][white]=src[tuple(near[:,white])]
    for n in ids:
        top,eye,chin,collar,front,back,_=SHAPE[n]
        mid,_,scale,dy=layout(n)
        left,right=(0,1024) if n==7 else (mid-256,mid+256)
        v,u=np.mgrid[:512,left:right]
        angle=(u-mid)/scale
        a=np.abs(angle)
        y=top+np.clip((v-22)/dy,0,1)*(collar-top)
        cx,sx=axes(n,y)
        dx=angle*sx
        front_y=y
        # Clamp the crown to a narrower footprint than the cheek plane.
        # This avoids sampling highlights from outside the hair silhouette.
        extent=np.interp(y,[top,top+8,eye-8,eye],[.22,.52,.89,1.])
        head=sample(band,cx+dx*extent,front_y)
        # The edge of the ear lies on the lateral plane, never on the eye.
        female=n in (5,7)
        side=profiles['Mila UV' if female else 'Leo UV']
        zone=[top,eye,chin,collar]
        old=np.interp(y,zone,[16,135,211,241] if female else [20,110,197,207])
        bx=(262+angle*(1000/(np.pi*2)))%1000
        ear=sample(side,bx,1548+3*(old-(16 if female else 20)))
        # Match cheek luminance without tinting dark hair speculars.
        gains={2:[.95,.96,.98],4:[1.03,1.08,1.12],5:[.71,.57,.52],
               6:[.64,.54,.5],7:[1.06,.96,.9]}[n]
        ear*=np.array(gains)
        span=np.interp(y,[top,top+14,eye,chin,collar],
                       [14,32,61,56,28] if n==7 else [4,12,22,23,15] if n==5 else [4,17,27,24,16])
        rear=sample(band,back-np.sin(angle)*span,y)
        if n==7:
            # Wrap the curls from the rear view over both temples.
            rear=sample(band,back-np.sin(angle)*span*np.minimum(1,1.32-.6*np.cos(angle*2.4)),np.maximum(top+7,y))
        if n in (2,5,6):
            # Match the closely cropped hair above the ear.
            close=ramp(1.04,1.38,a)*(1-ramp(eye-6,eye+10,y))
            ear=ear*(1-close)+rear*close
        m=ramp(.51,.975,a)
        if n==7:
            fitted=fit_bob(band,ear,rear,y,u,v,a)
            blend=ramp(1.78,2.33,a)
            out[h:,left:right]=np.clip(fitted*(1-blend)+rear*blend,0,255)
            continue
        if n in (2,5,6):
            # Short haircuts leave the upper part of the temple exposed.
            ear=ear*ramp(eye-20,eye-4,y)+rear*(1-ramp(eye-20,eye-4,y))
        # Blend in a continuous ear plane. Suppress hard edge texels of the
        # profile stock above the cheek and below the chin.
        jaw=ramp(eye+6,chin-9,y)*(1-ramp(chin,collar,y))
        m=m*(1-.74*jaw)+.74*jaw*ramp(.66,1.32,a)
        result=head*(1-m)+ear*m
        k=ramp(1.85,2.49,a)
        out[h:,left:right]=np.clip(result*(1-k)+rear*k,0,255)
    buf=BytesIO()
    Image.fromarray(out).save(buf,format='JPEG',quality=96,subsampling=0)
    return buf.getvalue()


def head_mesh(n,atlas,stop):
    top,eye,chin,collar,*_=SHAPE[n]
    mid,h,scale,dy=layout(n)
    # Ring sections have separate front and nape radii. The jaw recedes into
    # the neck independently of the skull. Keep the crown tangent smooth.
    rows=142
    steps=96
    q=np.linspace(0,1,rows)[:,None]
    phase=np.linspace(-np.pi,np.pi,steps+1)[None,:]
    u=np.sin(phase)
    v=np.cos(phase)
    keys=[0,.024,.087,.174,.285,.398,.532,.632,.707,.738,.805,.935,1]
    def spline(values):
        return PchipInterpolator(keys,values)(q)*.001
    width=spline([3,20,34,41,44,44,42,39,35,29,24,26,31])
    forward=spline([2,18,36,43,47,48,48,46,44,40,23,24,27])
    rear=spline([5,26,46,55,61,64,60,50,41,34,31,34,36])
    shift=spline([-10,-9,-7,-4,0,1,3,4,4,4,3,3,2])
    # Interpolate the vertical landmarks to keep the eyes and jaw on the
    # same anatomical planes for both cropped and high-volume hairstyles.
    y_src=np.interp(q,[0,.386,.733,1],[top,eye,chin,collar])
    vv=h+22+(y_src-top)*dy/(collar-top)
    cols=mid+phase*scale
    tx,ty=np.broadcast_arrays(cols,vv)
    uv=np.stack([tx,ty],-1).reshape(-1,2)/atlas
    def spot(px,py,sx,sy):
        return np.exp(-(((np.abs(phase)-px)/sx)**2+((q-py)/sy)**2))
    curls=spot(1.82,.38,1.21,.355)*(.009 if n==7 else .008 if n==4 else 0)
    if n==7:curls+=spot(1.92,.62,.93,.15)*.007
    bun=spot(3.14,.12,.58,.098)*.015 if n==5 else 0
    ear=spot(1.52,.48,.19,.088)*.004
    x=u*(width+curls+ear)
    z=shift+v*(np.where(v>0,forward,rear)+curls+bun)
    z+=.008*spot(0,.465,.13,.097)+.009*spot(0,.512,.152,.048)
    z+=.005*spot(.15,.535,.09,.032)-.004*spot(.39,.391,.204,.046)
    z+=.003*spot(.385,.346,.26,.046)+.005*spot(.48,.49,.29,.07)
    z+=.006*spot(0,.598,.24,.025)+.005*spot(0,.644,.24,.027)+.007*spot(0,.705,.205,.044)
    y=1-q*(1-stop)+np.zeros_like(x)
    if n==5:y+=spot(3.14,.097,.62,.11)*.018
    pos=np.stack([x,y,z],-1).reshape(-1,3)
    grid=np.arange(x.size).reshape(x.shape)
    a=grid[:-1,:-1].ravel()
    b=a+steps+1
    cap=np.stack([np.zeros(steps-2,int),grid[0,1:-2],grid[0,2:-1]],1)
    tri=np.vstack([np.stack([a,b,b+1],1),np.stack([a,b+1,a+1],1),cap])
    return pos,uv,tri
