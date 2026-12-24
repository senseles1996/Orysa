/** Check packed wardrobes against their unmodified animated source actors. */
import assert from 'node:assert/strict'
import {resolve} from 'node:path'
import {readFile} from 'node:fs/promises'
import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import validator from 'gltf-validator'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
const path=key=>resolve(process.argv[2]||'static/models',key+'.glb')
const names=skin=>skin.listJoints().map(node=>node.getName())
const node=(root,key)=>root.listNodes().find(n=>n.getName()===key)
const head=root=>node(root,'AvatarHead').getMesh().listPrimitives()[0]
const samplerKey=channel=>[channel.getTargetNode().getName(),channel.getTargetPath()]
for(const actor of process.argv.length>3?process.argv.slice(3):['marta','denys','solomiia','maksym']){
  const bytes=await readFile(path(actor+'-closet'))
  const {issues}=await validator.validateBytes(new Uint8Array(bytes))
  assert.equal(issues.numErrors,0,JSON.stringify(issues.messages.filter(m=>m.severity===0).slice(0,5)))
  const source=(await io.read(path(actor))).getRoot()
  const result=(await io.readBinary(bytes)).getRoot()
  assert.equal(result.listSkins().length,1)
  assert.equal(result.listAnimations().length,source.listAnimations().length)
  for(const name of ['AvatarHead','AvatarBody','haircut','outfit_top','outfit_bottom','outfit_shoes']){
    const original=node(source,name).getMesh().listPrimitives()
    const packed=node(result,name).getMesh().listPrimitives()
    assert.equal(packed.length,original.length)
    for(const [i,p] of packed.entries()){
      const a=p.getMaterial(),b=original[i].getMaterial()
      assert.deepEqual(a.getBaseColorFactor(),b.getBaseColorFactor())
      assert.deepEqual(a.getBaseColorTexture()?.getImage(),b.getBaseColorTexture()?.getImage())
      const before=original[i].getAttribute('POSITION').getArray()
      assert.deepEqual(p.getAttribute('POSITION').getArray().subarray(0,before.length),before)
    }
  }
  const skin=node(result,'AvatarBody').getSkin()
  assert.deepEqual(names(skin),names(node(source,'AvatarBody').getSkin()))
  assert.deepEqual(head(result).listTargets().map(t=>t.getName()),head(source).listTargets().map(t=>t.getName()))
  // Vertex order is essential for landmarks recorded on the source model.
  for(const attr of ['POSITION','TEXCOORD_0','WEIGHTS_0','JOINTS_0']){
    const before=head(source).getAttribute(attr).getArray()
    assert.deepEqual(head(result).getAttribute(attr).getArray().subarray(0,before.length),before)
  }
  // The spare garments expose parts of the neck that were hidden by the
  // original top. Match UVs with tolerance for normalized USHORT storage.
  const donor={solomiia:'marta',maksym:'denys'}[actor]
  if(donor){
    const cover=head((await io.read(path(donor+'-closet'))).getRoot())
    const src=cover.getAttribute('TEXCOORD_0'),dst=head(result).getAttribute('TEXCOORD_0')
    const limit=actor==='solomiia'?1.52:1.54
    const points=Array.from({length:dst.getCount()},(_,i)=>dst.getElement(i,[]))
    for(let i=0;i<src.getCount();i++){
      if(cover.getAttribute('POSITION').getElement(i,[])[1]>limit)continue
      const [u,v]=src.getElement(i,[])
      assert(points.some(([a,b])=>Math.abs(a-u)<.000025&&Math.abs(b-v)<.000025),'Missing neckline UV '+i)
    }
  }
  const channels=root=>root.listAnimations()[0].listChannels()
  assert.deepEqual(channels(result).map(samplerKey),channels(source).map(samplerKey))
  for(const [i,channel] of channels(result).entries()){
    const actual=channel.getSampler(),original=channels(source)[i].getSampler()
    assert.deepEqual(actual.getInput().getArray(),original.getInput().getArray())
    assert.deepEqual(actual.getOutput().getArray(),original.getOutput().getArray())
  }
  const wardrobe=result.listNodes().filter(n=>n.getExtras().orysaSlot)
  const actors=new Set()
  for(const n of wardrobe){
    assert.equal(n.getSkin(),skin)
    const {orysaSlot,orysaLook}=n.getExtras()
    assert(['top','bottom','shoes'].includes(orysaSlot))
    assert([0,1,2].includes(orysaLook)||(orysaSlot==='bottom'&&orysaLook===3))
    const mesh=n.getMesh()
    assert.equal(mesh.getExtras().orysaLook,orysaLook)
    assert.equal(mesh.getExtras().orysaSlot,orysaSlot)
    for(const p of mesh.listPrimitives()){
      assert(p.getAttribute('POSITION').getCount()>0)
      if(p.getMaterial().getName()==='AvatarBody')actors.add(p.getMaterial())
    }
  }
  assert.equal(actors.size,1,'All exposed body segments must share one complexion')
  // ARPI is packed without the shirt, shoes and complete-outfit body masks.
  const jeans=node(result,'outfit_bottom_look3').getMesh().listPrimitives()[0]
  const material=jeans.getMaterial(),pos=jeans.getAttribute('POSITION')
  assert.equal(pos.getCount(),10328)
  assert.equal(jeans.getIndices().getCount(),56736)
  assert(pos.getMin([])[1]>.078&&pos.getMin([])[1]<.149,'Cuffs must cover ankle lining')
  assert(pos.getMax([])[1]<1.09&&pos.getMax([])[1]>1.04,'Waist height out of bounds')
  assert.equal(material.getName(),'outfit_bottom')
  for(const t of [material.getBaseColorTexture(),material.getNormalTexture()]){
    assert(t?.getImage()?.length,'Missing ARPI texture')
    assert.deepEqual(t.getSize(),[1024,1024])
  }
  let choices=0
  for(let top=0;top<3;top++)for(let bottom=0;bottom<4;bottom++)for(let shoes=0;shoes<3;shoes++){
    const active=wardrobe.filter(n=>n.getExtras().orysaLook===({top,bottom,shoes})[n.getExtras().orysaSlot])
    const materials=active.flatMap(n=>n.getMesh().listPrimitives().map(p=>p.getMaterial().getName()))
    for(const key of ['AvatarBody','outfit_top','outfit_bottom','outfit_shoes'])assert.equal(materials.filter(m=>m===key).length,1)
    choices++
  }
  console.log({actor,choices,joints:names(skin).length,channels:channels(result).length,morphs:head(result).listTargets().length,errors:issues.numErrors,warnings:issues.numWarnings})
}
