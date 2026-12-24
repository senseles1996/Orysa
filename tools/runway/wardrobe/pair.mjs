// Reuse the sewn pieces on matching rest rigs. Neither the donor skeleton nor
// its face, animation or complexion belongs in the destination document.
import assert from 'node:assert/strict'
import {PropertyType} from '@gltf-transform/core'
import {KHRMeshQuantization} from '@gltf-transform/extensions'
import {copyToDocument,prune,dedup,unpartition,sparse} from '@gltf-transform/functions'
import {io,path,node,mesh,prim,joints,label,ankleLining,neckline} from './build.mjs'

for(const [id,source] of [['solomiia','marta'],['maksym','denys']]){
  const doc=await io.read(path(id)),donor=await io.read(path(source+'-closet'))
  const owner=node(doc,'AvatarBody'),skin=owner.getSkin(),parent=owner.getParentNode()
  const female=id==='solomiia',complexion=prim(doc,'AvatarBody').getMaterial()
  assert.deepEqual(joints(doc),joints(donor),'Expect matching joint order')
  assert.deepEqual(node(doc,'Hips').getTranslation(),node(donor,'Hips').getTranslation())
  // Inputs use both quantized and floating-point vertex attributes.
  if(donor.getRoot().listExtensionsRequired().some(e=>e.extensionName==='KHR_mesh_quantization')){
    doc.createExtension(KHRMeshQuantization).setRequired(true)
  }
  label(owner,'top',0)
  for(const slot of ['top','bottom','shoes'])label(node(doc,'outfit_'+slot),slot,0)
  ankleLining(prim(doc,'AvatarBody'),joints(doc),female)
  neckline(doc,donor,0,female?1.49:1.515)

  // Original garments already represent look 1 on each donor, except shoes.
  // Convert donor look 0 into the new look 1. The evening jacket is layered
  // over a light shirt, so both parts must be switched at the same time.
  const pieces=[
    ['AvatarBody','top',1],['outfit_top','top',1],['outfit_bottom','bottom',1],
    ['outfit_shoes_look1','shoes',1],['AvatarBody_look2','top',2],
    ['outfit_top_look2','top',2],['outfit_bottom_look2','bottom',2],
    ['outfit_shoes_look2','shoes',2]
  ]
  if(female)pieces.push(['Orysa_Jacket','top',1])
  const shared=copyToDocument(doc,donor,pieces.map(([key])=>mesh(donor,key)))
  for(const [key,slot,look] of pieces){
    const name=key.replace(/_look[12]$/,'')+'_look'+look
    const item=shared.get(mesh(donor,key)).setName(name)
    if(key.startsWith('AvatarBody'))for(const p of item.listPrimitives())p.setMaterial(complexion)
    const part=doc.createNode(name).setMesh(item).setSkin(skin)
    if(parent)parent.addChild(part)
    else doc.getRoot().listScenes()[0].addChild(part)
    label(part,slot,look)
  }
  const meta=doc.getRoot().getAsset(),provenance=donor.getRoot().getAsset()
  meta.extras={...meta.extras,orysaCloset:1,garmentSources:[id,source+'-closet'],garmentNotice:provenance.copyright}
  await doc.transform(prune({keepAttributes:true}),dedup({propertyTypes:[PropertyType.TEXTURE]}),unpartition(),sparse({ratio:.48}))
  await io.write(path(id+'-closet'),doc)
  console.log(id,prim(doc,'AvatarHead').getAttribute('POSITION').getCount(),'head vertices')
}
