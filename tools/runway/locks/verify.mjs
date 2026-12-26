/** node verify.mjs /path/to/static/models */
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import validator from 'gltf-validator'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
const path=name=>resolve(process.argv[2]||'static/models',name+'.glb')
for(const base of ['marta','denys','solomiia','maksym']){
 const bytes=await readFile(path(base+'-hair'))
 const {issues}=await validator.validateBytes(new Uint8Array(bytes))
 assert.equal(issues.numErrors,0,JSON.stringify(issues.messages.filter(m=>m.severity===0)))
 const root=(await io.readBinary(bytes)).getRoot()
 const skins=root.listSkins()
 assert.equal(skins.length,1)
 assert.equal(root.listAnimations().length,0)
 const names=skin=>skin.listJoints().map(n=>n.getName())
 for(const suffix of ['','-closet']){
  const target=(await io.read(path(base+suffix))).getRoot().listSkins()[0]
  assert.deepEqual(names(skins[0]),names(target))
  assert.deepEqual(skins[0].getInverseBindMatrices().getArray(),target.getInverseBindMatrices().getArray())
 }
 const counts=[0,0,0,0]
 for(const n of root.listNodes().filter(n=>n.getMesh())){
  const style=n.getExtras().style
  assert.equal(n.getMesh().getExtras().style,style)
  assert([1,2,3].includes(style))
  assert.equal(n.getSkin(),skins[0])
  for(const p of n.getMesh().listPrimitives()){
   counts[style]++
   const W=p.getAttribute('WEIGHTS_0')
   for(let i=0;i<W.getCount();i++)assert(Math.abs(W.getElement(i,[]).reduce((a,b)=>a+b)-1)<.0001)
   if(style===3){
    const m=p.getMaterial()
    assert.equal(m.getName(),'haircut')
    assert.equal(m.getAlphaMode(),'MASK')
    assert.equal(m.getDoubleSided(),true)
    assert.equal(p.getAttribute('POSITION').getCount(),base==='solomiia'?37099:48345)
    if(base!=='solomiia')assert(m.getNormalTexture())
   }
  }
 }
 assert.deepEqual(counts,[0,1,['marta','solomiia'].includes(base)?4:1,1])
 console.log(base,{bytes:bytes.length,joints:names(skins[0]).length,counts,errors:issues.numErrors,warnings:issues.numWarnings})
}
