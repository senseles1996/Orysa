"""Geometry fitting utilities for the CC0 fisherman garment. Offline only."""
import numpy as np
import json, struct
from scipy.spatial import cKDTree
def read_glb(p):
 b=p.read_bytes(); n=struct.unpack_from('<I',b,12)[0]; return json.loads(b[20:20+n]),bytearray(b[28+n:])
def read_acc(j,b,i):
 a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']];typ={5120:'i1',5122:'<i2',5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]; cols={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],cols),np.dtype(typ),b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',np.dtype(typ).itemsize*cols),np.dtype(typ).itemsize)).copy()
def read_geo(j,b,name):
 pr=j['meshes'][next(n['mesh'] for n in j['nodes'] if n.get('name')==name)]['primitives'][0];return dict((k,read_acc(j,b,v)) for k,v in pr['attributes'].items()),read_acc(j,b,pr['indices']).reshape(-1,3)
def read_obj(path):
 v=[]; vt=[]; fs=[]; fts=[]
 for l in open(path):
  ss=l.split()
  if not ss:continue
  if ss[0]=='v':v.append([float(x) for x in ss[1:4]])
  if ss[0]=='vt':vt.append([float(x) for x in ss[1:3]])
  if ss[0]=='f':
   kv=[[int(v) for v in c.split('/')[:2]] for c in ss[1:]]
   for k in range(1,len(kv)-1):
    tri=np.array([kv[0],kv[k],kv[k+1]])-1
    fs.append(tri[:,0]);fts.append(tri[:,1])
 return np.array(v),np.array(vt),np.array(fs),np.array(fts)
def ring_components(v,fs):
 from scipy.sparse import csr_matrix
 from scipy.sparse.csgraph import connected_components
 e=np.sort(np.concatenate([fs[:,[0,1]],fs[:,[1,2]],fs[:,[2,0]]]),axis=1)
 u,c=np.unique(e,axis=0,return_counts=True);e=u[c==1]
 a=csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),len(v)))
 _,l=connected_components(a,directed=False)
 return [np.unique(e[l[e[:,0]]==k]) for k in np.unique(l[e[:,0]])]
def target_ring(js,b,name,selector):
 g,f=read_geo(js,b,name);v=g['POSITION']
 unique,inv=np.unique(np.rint(v*100000).astype('int32'),axis=0,return_inverse=True)
 uv=unique/100000
 loops=ring_components(uv,inv.ravel()[f])
 return uv[next(i for i in loops if selector(uv[i]))]
def align_loop(origin,q,indices,target,axes,scale,radius,coord=None):
 # Map by angle around the boundary center to a donor opening. Interpolate the deformation into nearby triangles.
 a=origin[indices]
 c=q[indices]
 T=np.array(target); ca=c[:,axes];cc=ca.mean(0); ta=T[:,axes];tc=ta.mean(0)
 ang=np.arctan2(ta[:,1]-tc[1],ta[:,0]-tc[0])
 ref=np.arctan2(ca[:,1]-cc[1],ca[:,0]-cc[0])
 # interpolate periodic angular samples with existing curvature
 order=np.argsort(ang); xx=ang[order]
 xx=np.concatenate([xx[-1:]-2*np.pi,xx,xx[:1]+2*np.pi])
 yy=np.concatenate([T[order][-1:],T[order],T[order][:1]],axis=0)
 dest=np.stack([np.interp(ref,xx,yy[:,k]) for k in range(3)],1)
 dest[:,axes]=tc+(dest[:,axes]-tc)*scale
 for k,val in (coord or {}).items():
  dest[:,k]+=val
 # source-nearest boundary offsets and smooth taper by physical source distance
 d,near=cKDTree(a).query(origin,k=min(5,len(a))); w=1/(d+.003)**3
 w/=w.sum(axis=1)[:,None]
 offs=dest-q[indices]; mix=np.clip(1-d[:,0]/radius,0,1);mix=mix*mix*(3-2*mix)
 q+=(offs[near]*w[...,None]).sum(axis=1)*mix[:,None]
 q[indices]=dest
 return indices

def replacement_geometry(actor,src,j,b,target,body='AvatarBody_look2'):
 v,uv,fs,fts=read_obj(src)
 v*=.1;v[:,1]+=1
 ga,gt=read_geo(j,b,target)
 a=ga['POSITION']
 q=v.copy(); x,y,z=v.T
 xx=np.abs(x)
 # Piecewise anthropometric retargeting from source garment (native MakeHuman pose)
 if actor=='marta':
  yy=np.interp(y,[1.11,1.22,1.34,1.46,1.58,1.69],[1.025,1.10,1.19,1.29,1.39,1.47])
  # Match waist/bust width but preserve inset crew neckline.
  sx=np.interp(y,[1.11,1.22,1.36,1.5,1.64,1.69],[1.075,1.20,1.20,1.085,.99,.92])
  sz=np.interp(y,[1.11,1.34,1.5,1.69],[1.12,1.16,1.04,1.04])
  off=np.interp(y,[1.11,1.33,1.5,1.69],[-.014,-.020,-.015,-.028])
  q[:,0]=x*sx;q[:,1]=yy;q[:,2]=z*sz+off
  ax=np.interp(xx,[.15,.19,.24,.32,.40,.51],[.15,.19,.275,.42,.545,.706])
  srcY=np.interp(xx,[.16,.19,.225,.26,.295,.33,.365,.4,.435,.47,.505],[1.565,1.547,1.516,1.486,1.448,1.411,1.383,1.346,1.303,1.286,1.282])
  srcZ=np.interp(xx,[.16,.19,.225,.26,.295,.33,.365,.4,.435,.47,.505],[.026,.028,.022,.025,.025,.032,.053,.096,.155,.175,.177])
  dstY=np.interp(ax,[.15,.26,.33,.4,.47,.54,.61,.68,.71],[1.40,1.388,1.383,1.38,1.379,1.38,1.389,1.399,1.4])
  dstZ=np.interp(ax,[.15,.26,.33,.4,.47,.54,.61,.68,.71],[-.019,-.0275,-.0255,-.0185,-.009,.0075,.02,.0375,.044])
  ry=np.interp(xx,[.16,.28,.36,.43,.51],[.76,.69,.66,.77,.90])
  rz=np.interp(xx,[.16,.28,.36,.43,.51],[.67,.68,.58,.65,.70])
  arm=np.stack([np.sign(x)*ax,dstY+(y-srcY)*ry,dstZ+(z-srcZ)*rz],1)
  mix=np.clip((xx-.15)/.07,0,1)
  mix=mix*mix*(3-2*mix)*np.clip((y-1.30)/.20,0,1)
  # Full sleeves begin at x > 0.23; do not use the cutoff of sleeve y there.
  mix=np.maximum(mix,np.clip((xx-.20)/.065,0,1))
  q=q*(1-mix[:,None])+arm*mix[:,None]
 else:
  yy=np.interp(y,[1.063,1.15,1.25,1.4,1.5,1.61,1.677],[.94,1.02,1.1,1.24,1.35,1.45,1.525])
  sx=np.interp(y,[1.063,1.25,1.4,1.5,1.677],[1.03,1.03,1.03,1.04,1.04])
  q[:,0]=x*sx;q[:,1]=yy;q[:,2]=z*1.09-.018
  # The original polo sleeves incline down slightly. Raise outer cuffs to the T pose.
  q[:,1]+=np.clip((xx-.165)/.17,0,1)*.10
  q[:,2]-=np.clip((xx-.165)/.17,0,1)*.027
 # Soft expansion beyond the donor clothing's nearest surface. Keep the mesh source topology.
 # Estimate closest donor normals averaged from the triangulated original.
 dn=ga['NORMAL'].astype(float);dn/=np.maximum(np.linalg.norm(dn,axis=1)[:,None],1e-9)
 d,idx=cKDTree(a).query(q,k=10); w=1/(d+.006)**2; w/=w.sum(axis=1)[:,None]
 centers=(a[idx]*w[...,None]).sum(axis=1)
 no=(dn[idx]*w[...,None]).sum(axis=1);no/=np.maximum(np.linalg.norm(no,axis=1)[:,None],1e-9)
 sd=(no*(q-centers)).sum(axis=1)
 # A loose sweater should be outside donor envelope, except its crewneck which differs from the hoodie.
 neck=(xx<.12)&(q[:,1]>1.405)
 # Correct deep intersections only; avoid conforming new garment entirely to old.
 strength=np.where(neck,.0,.68)
 push=np.clip(.002-sd,0,.05)*strength
 q+=no*push[:,None]
 rings=ring_components(v,fs)
 neckring=target_ring(j,b,target,lambda vv:len(vv)>25 and vv[:,1].mean()>1.40 and abs(vv[:,0].mean())<.12)
 # Fit crewneck opening to the existing skin seam. Move its front/back edge just inside the head's base.
 if actor=='marta':
  si=next(i for i in rings if len(i)>15 and v[i,1].mean()>1.6)
  align_loop(v,q,si,neckring,[0,2],1.0,.12,{1:.001})
  for sign in (-1,1):
   ci=next(i for i in rings if v[i,0].mean()*sign>.40)
   cuff=target_ring(j,b,target,lambda vv:vv[:,0].mean()*sign>.60)
   align_loop(v,q,ci,cuff,[1,2],1.05,.095,{0:sign*.003})
 else:
  # Fit cuff to the cut edge of the skin mesh; the cuff overlaps the cut edge by 2 cm.
  for sign in (-1,1):
   ci=next(i for i in rings if v[i,0].mean()*sign>.22)
   cuff=target_ring(j,b,body,lambda vv:vv[:,0].mean()*sign>.22)
   align_loop(v,q,ci,cuff,[1,2],1.12,.09,{0:sign*.022})
  # Main neckline + collar remain distinct. Narrow the deeper open seam toward the skin seam.
  si=max([i for i in rings if v[i,1].mean()>1.56 and len(i)>20],key=lambda i:len(i))
  align_loop(v,q,si,neckring,[0,2],.94,.065,{1:.006})

 # Transfer bone weights from skinned donor by weighted nearest-vertex blend; normalized 4 influence.
 dd,ii=cKDTree(a).query(q,k=10);ww=1/(dd+.003)**2;ww/=ww.sum(axis=1)[:,None]
 W=np.zeros((len(q),len(j['skins'][0]['joints'])))
 bw=ga['WEIGHTS_0'].astype(float);bw/=np.maximum(bw.sum(axis=1)[:,None],1e-9)
 rr=np.arange(len(q))[:,None,None];np.add.at(W,(rr,ga['JOINTS_0'][ii]),bw[ii]*ww[...,None])
 bi=np.argsort(-W,axis=1)[:,:4]; bw=np.take_along_axis(W,bi,axis=1);bw/=np.maximum(bw.sum(axis=1)[:,None],1e-9)
 # Calculate smooth normals from the original topology, not duplicate atlas seam vertices.
 tris=q[fs];n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
 nvs=np.zeros_like(q)
 for k in range(3):np.add.at(nvs,fs[:,k],n)
 nvs/=np.maximum(np.linalg.norm(nvs,axis=1)[:,None],1e-9)
 # Make one vertex per unique position + uv pair (retain all source UVs).
 pairs=np.stack([fs.ravel(),fts.ravel()],1);pair,inv=np.unique(pairs,axis=0,return_inverse=True)
 vr,vt=pair.T
 tex=uv[vt].copy(); tex[:,1]=1-tex[:,1]
 data={'POSITION':q[vr].astype('<f4'),'NORMAL':nvs[vr].astype('<f4'),'TEXCOORD_0':tex.astype('<f4'),'JOINTS_0':bi[vr].astype('uint8'),'WEIGHTS_0':bw[vr].astype('<f4')}
 arr=inv.astype('<u2').reshape(-1,1)
 return data,arr
