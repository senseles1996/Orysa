/**
 * Attach the actor's rigged motion to the SDK #3/#5 alternatives.
 * Input Blender converted GLBs (export.py), SDK Materials model3 and model5,
 * and the Orysa Denys GLB. Node 20+, @gltf-transform packages 4.5.1.
 */
import {NodeIO, VertexLayout} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {copyToDocument, prune, unpartition, sparse} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const read=name=>io.read(resolve(name+'.glb'))
const base=await read(process.argv[2]||'core/static/models/denys')
const node=(d,name)=>d.getRoot().listNodes().find(n=>n.getName()===name)
for(const n of [3,5]){
 const d=await read('mp'+n+'-raw'),root=d.getRoot(),folder='base/model'+n+'/'
 const source=base.getRoot().listAnimations()[0]
 const target=d.createAnimation((n===3?'Ostap':'Roman')+'Greeting')
 const names=d=>d.getRoot().listSkins()[0].listJoints().map(b=>b.getName())
 assert.deepEqual(names(d),names(base))
 Object.assign(root.getAsset(),base.getRoot().getAsset())
 root.getAsset().extras={...base.getRoot().getAsset().extras,orysaStyle:'Avatar SDK Unity sample '+n+', adapted to Orysa motion.'}
 const maps={
  AvatarBody:['AvatarBodyMale_Color_1K.jpg','AvatarBodyMale_Normal1_1K.jpg',.42,.65,[1,.98,.97]],
  AvatarHead:['AvatarHeadMale_Color_1K.jpg','AvatarHeadMale_Normal1_1K.jpg',.24,.78,[1,.98,.97]],
  AvatarEyelashes:[null,null,0,1,[.019,.008,.004]],
  AvatarLeftEyeball:['AvatarEyes_Color_512.jpg','AvatarEyes_Normal_512.jpg',.065,.265,[1,1,.955]],
  AvatarTeethLower:['AvatarTeeth_Color_1K.jpg','AvatarTeeth_Normal1_1K.jpg',.48,.48,[1,.94,.86]],
  outfit_top:n===3?['longsleeve_Debed_Color_1K.jpg','longsleeve_Debed_Normal_1K.jpg',.47,.75,[.42,.55,.52]]:['t-shirt_KARI_Color_1K.jpg','KARI_Normal_1K.jpg',.47,.75,[.95,.82,.72]],
  outfit_bottom:n===3?['jeans_AZAT_Color_1K.jpg','jeans_AZAT_Normal_1K.jpg',.53,.8,[1,.91,.86]]:['pants_SEVAN_Color_1K.jpg','SEVAN_Normal_1K.jpg',.53,.8,[.73,.65,.57]],
  outfit_shoes:n===3?['sneakers_AZAT_Color_1K.jpg','sneakers_AZAT_Normal_1K.jpg',.5,.55,[1,.92,.85]]:['sneakers_SEVAN_Color_1K.jpg',null,.5,.55,[1,.96,.9]],
  glasses:['glasses_02_Color_256.png',null,0,.29,[.5,.45,.39]],
  haircut:['HairCard1_Color_1K.png','HairCard1_Normal_1K.jpg',.52,.86,[.31,.17,.09]]
 }
 maps.AvatarRightEyeball=maps.AvatarLeftEyeball;maps.AvatarTeethUpper=maps.AvatarTeethLower
 const textures=new Map()
 function texture(name){
  if(!textures.has(name))textures.set(name,d.createTexture(name).setImage(readFileSync(folder+name)).setMimeType(name.endsWith('png')?'image/png':'image/jpeg'))
  return textures.get(name)
 }
 for(const m of root.listMeshes()){
  const key=m.getName(),[albedo,normal,scale,roughness,color]=maps[key]
  const mat=d.createMaterial(key).setBaseColorFactor([...color,1]).setRoughnessFactor(roughness).setMetallicFactor(0)
  if(albedo)mat.setBaseColorTexture(texture(albedo))
  if(normal)mat.setNormalTexture(texture(normal)).setNormalScale(scale)
  if(key==='haircut'||key==='glasses')mat.setAlphaMode('MASK').setAlphaCutoff(key==='haircut'?.27:.46)
  if(['haircut','glasses','AvatarEyelashes','outfit_top'].includes(key))mat.setDoubleSided(true)
  for(const p of m.listPrimitives())p.setMaterial(mat)
 }
 const keep=source.listChannels().filter(c=>c.getTargetNode().getName()!=='haircut')
 const copied=copyToDocument(d,base,[...new Set(keep.map(c=>c.getSampler()))])
 for(const c of keep){
  const src=c.getTargetNode(),dest=node(d,src.getName())
  assert(dest,'missing joint '+src.getName())
  const path=c.getTargetPath()
  const sm=copied.get(c.getSampler())
  if(path==='translation'){
   const shift=dest.getTranslation().map((v,i)=>v-src.getTranslation()[i])
   if(shift.some(x=>Math.abs(x)>1e-6)){
    const a=sm.getOutput(),b=a.clone().setArray(a.getArray().map((v,i)=>v+shift[i%3]))
    sm.setOutput(b)
   }
  }
  if(path==='weights'){
   const order=z=>z.getMesh().listPrimitives()[0].listTargets().map(t=>t.getName())
   assert.deepEqual(order(src),order(dest))
  }
  target.addSampler(sm).addChannel(d.createAnimationChannel().setTargetNode(dest).setTargetPath(path).setSampler(sm))
 }
 await d.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.48}))
 await io.write('out/mp0'+n+'.glb',d)
 console.log('exported',n)
}
