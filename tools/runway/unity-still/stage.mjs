// Prepare a frozen skinned frame from the studio state for the glTFast Unity player.
import {NodeIO,Document} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {copyToDocument,prune,unpartition,dedup} from '@gltf-transform/functions'
import sharp from 'sharp'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
const poses=JSON.parse(readFileSync('poses.json')),io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
const doc=new Document(),scene=doc.createScene('Orysa'),buf=doc.createBuffer();doc.getRoot().setDefaultScene(scene)
const folder=process.env.ORYSA_MODELS
if(!folder)throw Error('Set ORYSA_MODELS to static/models first')
const file=name=>io.read(join(folder,name+'.glb'))
const product=(a,b)=>a.map((v,i)=>[0,1,2,3].reduce((s,j)=>s+a[(i%4)+4*j]*b[4*Math.floor(i/4)+j],0))
const rad=d=>Math.PI*d/180
const R=[Math.cos(rad(25)),0,Math.sin(rad(25)),Math.sin(rad(25))*.5, Math.cos(rad(30)), -.5*Math.cos(rad(25)),-Math.sin(rad(25))*Math.cos(rad(30)),.5,Math.cos(rad(25))*Math.cos(rad(30))]
const pair=process.argv.includes('--pair')
const pitch=rad(pair?11:18),cp=Math.cos(pitch),sp=Math.sin(pitch)
const xyz=(x,a,b)=>{const y=cp*a-sp*b,z=sp*a+cp*b;return [x*R[0]+y*R[3]+z*R[6],x*R[1]+y*R[4]+z*R[7],x*R[2]+y*R[5]+z*R[8]]}
async function actor(label,panX,panY,panZ,turn){
 const desc=poses[label],{id,s,morphs,nodes}=desc
 const name=({15:'marta',16:'solomiia',25:'maksym',17:'denys',26:'zlata',27:'taras'})[id]
 const modular=[15,16,17,25].includes(id),source=await file(name+(modular?'-closet':''))
 const group=source.getRoot().listNodes()
 if(s.hairStyle){
   const hair=await file(name+'-hair'),skin=group.find(n=>n.getName()==='haircut').getSkin()
   for(const n of hair.getRoot().listNodes().filter(n=>n.getExtras().style===s.hairStyle)){
     const m=n.getMesh()
     const target=source.createNode(n.getName()).setSkin(skin).setMesh(copyToDocument(source,hair,[m]).get(m))
     group.push(target)
   }
 }
 for(const n of group){
   const tf=nodes[n.getName()]
   if(tf)n.setTranslation(tf[0]).setRotation(tf[1]).setScale(tf[2])
 }
 const meshes=[],rot=rad(turn),ct=Math.cos(rot),st=Math.sin(rot),mins=[100,100,100],maxs=[-100,-100,-100]
 for(const n of group){
   const mesh=n.getMesh(),nm=n.getName()
   if(!mesh||!n.getSkin())continue
   if(s.hairStyle&&nm==='haircut')continue
   const {orysaSlot:slot,orysaLook:look}=n.getExtras()
   if(slot&&look!==s[{top:'topStyle',bottom:'bottomStyle',shoes:'shoeStyle'}[slot]])continue
   const skin=n.getSkin(),inv=skin.getInverseBindMatrices()
   const joints=skin.listJoints().map((b,i)=>product(b.getWorldMatrix(),inv.getElement(i,[])))
   const w=morphs[nm]||morphs[mesh.getName()]||[]
   for(const p of mesh.listPrimitives()){
     const P=p.getAttribute('POSITION'),N=p.getAttribute('NORMAL'),J=p.getAttribute('JOINTS_0'),W=p.getAttribute('WEIGHTS_0')
     if(!P||!J||!W)throw Error(nm)
     const arr=new Float32Array(P.getArray()),norm=new Float32Array(N.getArray())
     for(const [k,t] of p.listTargets().entries()){
       if(w[k]){
         for(const [att,out] of [['POSITION',arr],['NORMAL',norm]]){
           const v=t.getAttribute(att)?.getArray()
           if(v)for(let l=0;l<v.length;l++)out[l]+=w[k]*v[l]
         }
       }
       p.removeTarget(t)
     }
     const j=[],weights=[]
     for(let u=0;u<P.getCount();u++){
       J.getElement(u,j);W.getElement(u,weights)
       let x=0,y=0,z=0,nx=0,ny=0,nz=0,i=u*3
       for(let a=0;a<4;a++){
         const m=joints[j[a]],q=weights[a]
         if(q<=0)continue
         x+=q*(arr[i]*m[0]+arr[i+1]*m[4]+arr[i+2]*m[8]+m[12]); y+=q*(arr[i]*m[1]+arr[i+1]*m[5]+arr[i+2]*m[9]+m[13]);z+=q*(arr[i]*m[2]+arr[i+1]*m[6]+arr[i+2]*m[10]+m[14])
         nx+=q*(norm[i]*m[0]+norm[i+1]*m[4]+norm[i+2]*m[8]); ny+=q*(norm[i]*m[1]+norm[i+1]*m[5]+norm[i+2]*m[9]);nz+=q*(norm[i]*m[2]+norm[i+1]*m[6]+norm[i+2]*m[10])
       }
       const X=ct*x+st*z,Y=y,Z=-st*x+ct*z
       for(const [idx,v] of [X,Y,Z].entries()){mins[idx]=Math.min(mins[idx],v);maxs[idx]=Math.max(maxs[idx],v)}
       arr.set(xyz(X+panX,Y+panY,Z+panZ),i)
       const mag=Math.hypot(nx,ny,nz)||1
       norm.set(xyz((ct*nx+st*nz)/mag,ny/mag,(-st*nx+ct*nz)/mag),i)
     }
     p.setAttribute('POSITION',P.clone().setNormalized(false).setArray(arr)).setAttribute('NORMAL',N.clone().setNormalized(false).setArray(norm))
     for(const key of ['JOINTS_0','WEIGHTS_0','TANGENT','JOINTS_1','WEIGHTS_1'])p.setAttribute(key,null)
   }
   mesh.setWeights([])
   meshes.push(mesh)
 }
 console.log(label,meshes.length,mins.map(v=>v.toFixed(2)),maxs.map(v=>v.toFixed(2)))
 const copied=copyToDocument(doc,source,meshes)
 for(const m of meshes)scene.addChild(doc.createNode(label+'_'+m.getName()).setMesh(copied.get(m)))
}
const cast=JSON.parse(readFileSync(pair?'pair.json':'lineup.json'))
for (const entry of cast)await actor(...entry)
// Faint contact shadows fixed to the floor under each pair of shoes.
function shadow(x,y,z,rx,rz){
 const N=48,v=[],uv=[]
 for(let i=0;i<N;i++){
   const p=i*2*Math.PI/N
   v.push(...xyz(x,y,z),...xyz(x+rx*Math.cos(p),y,z+rz*Math.sin(p)),
           ...xyz(x+rx*Math.cos(p+2*Math.PI/N),y,z+rz*Math.sin(p+2*Math.PI/N)))
   uv.push(.5,.5,.5+.5*Math.cos(p),.5+.5*Math.sin(p),.5+.5*Math.cos(p+2*Math.PI/N),.5+.5*Math.sin(p+2*Math.PI/N))
 }
 const a=(x,t)=>doc.createAccessor().setType(t).setBuffer(buf).setArray(new Float32Array(x))
 const p=doc.createPrimitive().setAttribute('POSITION',a(v,'VEC3')).setAttribute('TEXCOORD_0',a(uv,'VEC2')).setMaterial(shade)
 scene.addChild(doc.createNode('floor').setMesh(doc.createMesh('floor').addPrimitive(p)))
}
if (pair) {
  // The glTFast viewer aims at the centre of the combined bounds. Include
  // both feet in the model and centre the portrait on the upper body.
  const extent=1.33
  const bounds=doc.createAccessor().setType('VEC3').setBuffer(buf)
    .setArray(new Float32Array([-1,-1,-1,1,1,1,-1,-1,-1].map(v=>v*extent)))
  const frame=doc.createMesh('frame').addPrimitive(doc.createPrimitive().setAttribute('POSITION',bounds))
  scene.addChild(doc.createNode('framing bounds').setMesh(frame))
} else {
  const map=Buffer.alloc(256*256*4)
  for(let y=0;y<256;y++)for(let x=0;x<256;x++){const d=((x-127.5)**2+(y-127.5)**2)/128**2;map.set([69,61,82,Math.round(75*Math.exp(-4.8*d)*Math.max(0,1-d))],4*(256*y+x))}
  const tex=doc.createTexture('contact').setImage(await sharp(map,{raw:{width:256,height:256,channels:4}}).png().toBuffer()).setMimeType('image/png')
  const shade=doc.createMaterial('ambient occlusion').setBaseColorTexture(tex).setAlphaMode('BLEND').setMetallicFactor(0).setDoubleSided(true)
  for(const [label,x,y,z] of cast)shadow(x,y,z+.06,.76,.52)
}
await doc.transform(prune({keepAttributes:true}),unpartition(),dedup())
for(const m of doc.getRoot().listMaterials()){
 m.setMetallicFactor(Math.min(.16,m.getMetallicFactor())).setRoughnessFactor(Math.max(.41,m.getRoughnessFactor()))
 if(m.getAlphaMode()==='MASK')m.setDoubleSided(true)
}
for(const t of doc.getRoot().listTextures()){
 const image=sharp(t.getImage())
 const info=await image.metadata()
 if((info.width>1024||info.height>1024)&&process.env.PROOF)image.resize(1024,1024,{fit:'inside'})
 if(t.getMimeType()==='image/webp'||process.env.PROOF){
   if(info.hasAlpha)t.setImage(await image.png().toBuffer()).setMimeType('image/png')
   else t.setImage(await image.jpeg({quality:95}).toBuffer()).setMimeType('image/jpeg')
 }
}
await io.write('studio.glb',doc)
