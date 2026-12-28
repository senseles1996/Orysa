import copy, json, struct
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
class GLB:
 def __init__(self, path):
  b=Path(path).read_bytes()
  size=struct.unpack_from('<I',b,12)[0]
  self.j=json.loads(b[20:20+size]);self.b=bytearray(b[28+size:])
 def arr(self,a):
  a=self.j['accessors'][a];v=self.j['bufferViews'][a['bufferView']]
  dtype={5120:'int8',5121:'uint8',5122:'int16',5123:'uint16',5125:'uint32',5126:'float32'}[a['componentType']]
  n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
  dt=np.dtype(dtype)
  out=np.ndarray((a['count'],n),dtype=dt,buffer=self.b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',n*dt.itemsize),dt.itemsize)).copy()
  if a.get('normalized') and dt.kind in 'iu':out=out.astype('float32')/np.iinfo(dt).max
  return out
 def add(self,a,target=None,mi=False):
  assert a.ndim==2
  assert not len(self.b)%4
  by=a.tobytes()
  v={'buffer':0,'byteOffset':len(self.b),'byteLength':len(by)}
  if target:v['target']=target
  self.b.extend(by);self.b.extend(b'\0'*((-len(self.b))%4))
  vi=len(self.j['bufferViews']); self.j['bufferViews'].append(v)
  access={'bufferView':vi,'byteOffset':0,'componentType':{'float32':5126,'uint16':5123,'uint32':5125}[a.dtype.name],'count':len(a),'type':{1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[a.shape[1]]}
  if mi:access.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  ix=len(self.j['accessors']);self.j['accessors'].append(access)
  return ix
 def save(self,path):
  self.j['buffers'][0]['byteLength']=len(self.b)
  j=json.dumps(self.j,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
  b=b'glTF'+struct.pack('<II',2,12+8+len(j)+8+len(self.b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(self.b),b'BIN\0')+self.b
  Path(path).write_bytes(b)
class Surface:
 def __init__(self,g,pr):
  self.a={k:g.arr(v) for k,v in pr['attributes'].items()}
  self.tri=g.arr(pr['indices']).reshape(-1,3)
  p=self.a['POSITION'][self.tri]
  self.p=p
  self.q=p[:,:,:2]
  self.mins=self.q.min(1); self.maxs=self.q.max(1)
  self.x1,self.y1=(self.q[:,1]-self.q[:,0]).T
  self.x2,self.y2=(self.q[:,2]-self.q[:,0]).T
  self.den=self.x1*self.y2-self.x2*self.y1
  self.tree=cKDTree(self.a['POSITION'][:,:2])
 def get(self,x,y):
  q=np.array([x,y]);good=np.where(np.all(q>=self.mins-1e-8,axis=1)&np.all(q<=self.maxs+1e-8,axis=1)&(np.abs(self.den)>1e-10))[0]
  if len(good)==0:return
  dx,dy=(q-self.q[good,0]).T
  u=(dx*self.y2[good]-dy*self.x2[good])/self.den[good];v=(self.x1[good]*dy-dx*self.y1[good])/self.den[good]
  cand=np.where((u>=-1e-5)&(v>=-1e-5)&(u+v<=1+1e-5))[0]
  if len(cand)==0:return
  bary=np.stack([1-u-v,u,v],axis=1)[cand]
  triid=good[cand];z=(self.p[triid,:,2]*bary).sum(1);k=np.argmax(z);bc=bary[k];ti=self.tri[triid[k]]
  return z[k],ti,bc
