// Bake the Orysa pet scene for the default Unity glTFast demonstration camera.
import {eyes} from './eyes.mjs'
import {NodeIO,Document} from '@gltf-transform/core'
import {copyToDocument,prune,unpartition,dedup} from '@gltf-transform/functions'
import sharp from 'sharp'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'

const poses=JSON.parse(readFileSync('poses.json')),io=new NodeIO()
const doc=new Document(),scene=doc.createScene('Miso'),buf=doc.createBuffer()
doc.getRoot().setDefaultScene(scene)
const src=join(process.argv[2],'static')
const rad=d=>Math.PI*d/180
// Camera yaw 25 degrees and elevation 30 degrees.
const R=[Math.cos(rad(25)),0,Math.sin(rad(25)),Math.sin(rad(25))*.5, Math.cos(rad(30)), -.5*Math.cos(rad(25)),-Math.sin(rad(25))*Math.cos(rad(30)),.5,Math.cos(rad(25))*Math.cos(rad(30))]
const view=(x,y,z)=>[x*R[0]+y*R[3]+z*R[6],x*R[1]+y*R[4]+z*R[7],x*R[2]+y*R[5]+z*R[8]]
const turn=rad(Number(process.env.ANGLE||-49)),pitch=rad(10)
const cp=Math.cos(pitch),sp=Math.sin(pitch),ct=Math.cos(turn),st=Math.sin(turn)
const xyz=(x,y,z)=>{
  const u=x*ct+z*st+.165,h=y-.382,d=-x*st+z*ct-.08
  return view(u,h*cp-d*sp,h*sp+d*cp)
}
const attr=(v,t='VEC3',T=Float32Array)=>doc.createAccessor().setBuffer(buf).setType(t).setArray(new T(v))
const add=(name,p)=>scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)))
const lit=(name,color)=>doc.createMaterial(name).setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(1).setBaseColorFactor([...color,1])
// Retain the exact source UVs and gear vertex colours. Only positions and
// normals change after three.js evaluates the current skinned animation.
for(const {index,name,position} of poses){
 let p
 if(name==='miso-whiskers'){
   p=doc.createPrimitive().setIndices(attr(index,'SCALAR',Uint16Array)).setMaterial(lit(name,[.68,.59,.5]).setEmissiveFactor([.18,.14,.1]))
 }else{
   const isCat=name==='maine-coon-cat'
   const root=await io.read(join(src,isCat?'models/miso-maine-coon.glb':'miso-gear.glb'))
   const m=root.getRoot().listMeshes().find(m=>m.getName()===name.replace('miso-',''))
   p=copyToDocument(doc,root,[m]).get(m).listPrimitives()[0]
   const faces=p.getIndices().getArray()
   if(p.getAttribute('POSITION').getCount()*3!==position.length ||
      faces.length!==index.length || faces.some((value,i)=>value!==index[i])){
     throw Error('Bind mesh changed. Run pose.py again using the same local assets.')
   }
   p.setAttribute('JOINTS_0',null).setAttribute('WEIGHTS_0',null)
   const mat=p.getMaterial()
   if(isCat)mat.setEmissiveTexture(mat.getBaseColorTexture()).setEmissiveFactor([.12,.08,.08])
 }
 const a=new Float32Array(position.length),n=new Float32Array(position.length)
 for(let i=0;i<a.length;i+=3)a.set(xyz(position[i],position[i+1],position[i+2]),i)
 for(let i=0;i<index.length;i+=3){
  const u=index[i]*3,v=index[i+1]*3,w=index[i+2]*3
  const x=a[v]-a[u],y=a[v+1]-a[u+1],z=a[v+2]-a[u+2],l=a[w]-a[u],m=a[w+1]-a[u+1],o=a[w+2]-a[u+2]
  for(const k of [u,v,w]){n[k]+=y*o-z*m;n[k+1]+=z*l-x*o;n[k+2]+=x*m-y*l}
 }
 for(let i=0;i<n.length;i+=3){
  const mag=Math.hypot(n[i],n[i+1],n[i+2])
  if(mag>0){n[i]/=mag;n[i+1]/=mag;n[i+2]/=mag}else n[i+2]=1
 }
 if(name==='maine-coon-cat')await eyes(doc,attr,add,view,p,a,index)
 add(name,p.setAttribute('POSITION',attr(a)).setAttribute('NORMAL',attr(n)))
}
function plane(name,mat,fn){
 const v=[],uv=[]
 for(const [x,y] of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]]){
   v.push(...fn(x,y));uv.push((1+x)*.5,(1-y)*.5)
 }
 add(name,doc.createPrimitive().setAttribute('POSITION',attr(v)).setAttribute('TEXCOORD_0',attr(uv,'VEC2')).setMaterial(mat))
}
const bg=process.env.BG||'studio-horizon'
const tex=doc.createTexture(bg).setImage(await sharp(join(src,bg+'.webp')).resize(2280,1282).blur(8).jpeg({quality:97}).toBuffer()).setMimeType('image/jpeg')
const w=Number(process.env.W||1.72)
plane(bg,lit(bg,[0,0,0]).setEmissiveTexture(tex).setEmissiveFactor([.92,.83,.77]),(x,y)=>view(w*x,w*9/16*y+.005,-.61))
async function sprite(name,c,glow,fn){
 const a=Buffer.alloc(256*256*4)
 for(let y=0;y<256;y++)for(let x=0;x<256;x++){
   const d=((x-127.5)**2+(y-127.5)**2)/128**2
   a.set([...c,Math.round(255*fn(d)*Math.max(0,1-d))],4*(256*y+x))
 }
 const map=doc.createTexture(name).setImage(await sharp(a,{raw:{width:256,height:256,channels:4}}).png().toBuffer()).setMimeType('image/png')
 return lit(name,[1,1,1]).setAlphaMode('BLEND').setBaseColorFactor([1,1,1,.9215686]).setBaseColorTexture(map).setEmissiveFactor(glow)
}
// Soft contact patches for the idle clip at 0.32 s.
const shade=await sprite('soft contact',[23,12,24],[0,0,0],d=>Math.exp(-4*d))
for(const [x,z,r,h] of [[-.02,.03,.38,.88],[-.075,.39,.111,.16],[.010,.35,.115,.16],[-.1,-.092,.099,.15],[.031,-.081,.099,.15]]){
 plane('paw shadow',shade,(u,v)=>xyz(x+u*r,z > .2 ? .024 : .015,z-v*h))
}
const light=await sprite('glow',[20,170,190],[.1,.68,.9],d=>Math.min(1,Math.exp(-149*d)+.40*Math.exp(-7*d)))
for(const [x,y,z,r] of [[-.33,.258,.09,.112],[-.41,.205,.09,.046],[-.43,.161,.08,.031],[.51,.19,-.16,.068],[.582,.152,-.11,.04],[.622,.16,-.1,.023]]){
 plane('firefly',light,(u,v)=>view(x+u*r,y+v*r,z))
}
// Include both sides of the frame in the importer bounds with zero visible area.
const extent=Number(process.env.EXTENT||2.51)
add('framing bounds',doc.createPrimitive().setAttribute('POSITION',attr([-1,-1,-1,1,1,1,-1,-1,-1].map(v=>v*extent))))
await doc.transform(prune({keepAttributes:true}),unpartition(),dedup())
await io.write('Miso.glb',doc)
