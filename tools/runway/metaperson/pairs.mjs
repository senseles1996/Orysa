import {NodeIO, VertexLayout} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {copyToDocument, prune, unpartition, sparse} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const read=name=>io.read(resolve(name+'.glb'))
const node=(d,name)=>d.getRoot().listNodes().find(n=>n.getName()===name)
for(const n of [8,9]){
 const d=await read(process.argv[2]||'core/static/models/marta'),root=d.getRoot(),folder='base/model9/'
 const src=await read('mp'+n+'-raw')
 const names=d=>d.getRoot().listSkins()[0].listJoints().map(b=>b.getName())
 const sk=names(d),map=names(src).map(name=>sk.indexOf(name))
 assert(map.every(i=>i>=0))
 const anim=root.listAnimations()[0]
 anim.setName(n===8?'EvaGreeting':'EmiliaGreeting')
 const meta=root.getAsset()
 meta.copyright+= '\n'+readFileSync(n===8?'eva-license.txt':folder+'LICENSE','utf8')
 meta.extras={...meta.extras,orysaStyle:n===8?'Avatar SDK sample_avatar, adapted to Marta':'Avatar SDK MetaPersonFemale, adapted to Marta'}
 const textures=new Map()
 function texture(name){
  if(!textures.has(name))textures.set(name,d.createTexture(name).setImage(readFileSync(folder+name)).setMimeType('image/jpeg'))
  return textures.get(name)
 }
 const parts=['AvatarHead','AvatarEyelashes','AvatarLeftEyeball','AvatarRightEyeball','AvatarTeethLower','AvatarTeethUpper']
 if(n===8)parts.push('haircut')
 const meshes=copyToDocument(d,src,parts.map(k=>node(src,k).getMesh()).concat(n===8?[node(src,'AvatarBody').getMesh()]:[]))
 for(const name of parts){
  const dst=node(d,name),old=dst.getMesh(),mesh=meshes.get(node(src,name).getMesh()).setName(name)
  const prim=mesh.listPrimitives()[0],orig=old.listPrimitives()[0],mat=orig.getMaterial()
  const joints=prim.getAttribute('JOINTS_0')
  joints.setArray(joints.getArray().map(v=>map[v]))
  if(n===9){
   prim.setMaterial(mat)
   if(name==='AvatarHead')mat.setBaseColorTexture(texture('AvatarHeadFemale_Color_1K.jpg')).setNormalTexture(texture('AvatarHeadFemale_Normal1_1K.jpg')).setBaseColorFactor([1,.99,.99,1])
   if(name.endsWith('Eyeball'))mat.setBaseColorTexture(texture('AvatarEyes_Color_512.jpg'))
  }else{
   const p=prim.getMaterial()
   if(name==='AvatarHead')p.setNormalScale(.24).setRoughnessFactor(.8)
   if(name==='AvatarEyelashes')p.setAlphaMode('MASK').setAlphaCutoff(.19).setDoubleSided(true)
   if(name==='haircut')p.setAlphaMode('MASK').setAlphaCutoff(.28).setRoughnessFactor(.8).setDoubleSided(true)
   if(name.endsWith('Eyeball'))p.setNormalScale(.064).setRoughnessFactor(.26)
  }
  const order=orig.listTargets().map(t=>t.getName())
  for(const t of [...prim.listTargets()])if(!order.includes(t.getName()))prim.removeTarget(t)
  const keys=prim.listTargets().map(t=>t.getName())
  const ch=anim.listChannels().find(c=>c.getTargetNode()===dst&&c.getTargetPath()==='weights')
  if(ch){
   if(!keys.length){anim.removeChannel(ch);ch.dispose()}
   else {
    const sm=ch.getSampler(),attr=sm.getOutput()
    const a=attr.getArray(),b=new Float32Array(a.length/order.length*keys.length)
    for(let i=0;i<b.length;i++)b[i]=a[Math.floor(i/keys.length)*order.length+order.indexOf(keys[i%keys.length])]
    sm.setOutput(attr.clone().setArray(b));mesh.setWeights(keys.map(()=>0));dst.setWeights([])
   }
  }
  dst.setMesh(mesh)
 }
 const torso=node(d,'AvatarBody').getMesh().listPrimitives()[0]
 if(n===9)torso.getMaterial().setBaseColorTexture(texture('AvatarBodyFemale_Color_1K.jpg')).setNormalTexture(texture('AvatarBodyFemale_Normal1_1K.jpg')).setBaseColorFactor([1,.99,.99,1])
 else torso.setMaterial(meshes.get(node(src,'AvatarBody').getMesh()).listPrimitives()[0].getMaterial().setNormalScale(.46))
 if(n===9)node(d,'haircut').getMesh().listPrimitives().forEach(p=>p.getMaterial().setBaseColorFactor([.96,.63,.35,1]))
 for(const mat of root.listMaterials()){
  if(['Orysa_Oxblood','Orysa_Welt'].includes(mat.getName()))mat.setBaseColorFactor(n===8?[.061,.19,.245,1]:[.34,.19,.385,1])
 }
 await d.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.48}))
 await io.write('out/mp0'+n+'.glb',d)
 console.log('exported',n)
}
