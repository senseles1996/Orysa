// Extract just the cuffed jeans from the official ARPI LOD1 outfit. The SDK
// supplies a single primitive containing the shirt, trousers and both shoes.
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {copyToDocument,prune,unpartition,sparse} from '@gltf-transform/functions'
import {io,path,node,joints,label} from './build.mjs'

const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
assert.equal(hash(await readFile(process.argv[3])),
  '1933c88c9d9bb65378da2bb83e22f6cec66dd0b1c5794cd699d1a0fe49d176f1','Unexpected ARPI source')
const src=await io.read(process.argv[3]),outfit=node(src,'ARPI')
const part=outfit.getMesh().listPrimitives()[0],material=part.getMaterial()
const color=material.getBaseColorTexture(),normal=material.getNormalTexture()
assert.equal(hash(color.getImage()),'837f645d09c30062cd061c63df1f8871b32dbfe69df1ed33aaf0a33969abe883')
assert.equal(hash(normal.getImage()),'afd2f53737f2e3be05f9bd543d0f624806abc6af9e879bda9525c239da7e008f')
const donors=outfit.getSkin().listJoints().map(n=>n.getName())

// Join split vertices for component analysis only. Retain the original UVs,
// normals, weights and all the separate pockets, rivets, cuffs and belt loops.
function jeans(){
  const pos=part.getAttribute('POSITION'),indices=part.getIndices().getArray()
  const first=new Map(),parent=Array.from({length:pos.getCount()},(_,i)=>i)
  function find(i){
    while(parent[i]!==i)i=parent[i]=parent[parent[i]]
    return i
  }
  for(let i=0;i<parent.length;i++){
    const key=pos.getElement(i,[]).map(v=>Math.round(v*50000)).join(',')
    if(first.has(key))parent[i]=first.get(key)
    else first.set(key,i)
  }
  for(let i=0;i<indices.length;i+=3){
    const a=find(indices[i])
    parent[find(indices[i+1])]=a
    parent[find(indices[i+2])]=a
  }
  const omit=new Set()
  for(let i=0;i<parent.length;i++){
    const y=pos.getElement(i,[])[1]
    if(y<.15||y>1.2)omit.add(find(i))
  }
  const keep=parent.map((_,i)=>i).filter(i=>!omit.has(find(i)))
  assert.equal(keep.length,10328)
  const remap=new Map(keep.map((old,i)=>[old,i]))
  const triangles=indices.filter(i=>remap.has(i)).map(i=>remap.get(i))
  assert.equal(triangles.length%3,0)
  return {keep,triangles}
}
const {keep,triangles}=jeans()
const smooth=(a,b,v)=>{
  const t=Math.max(0,Math.min(1,(v-a)/(b-a)))
  return t*t*(3-2*t)
}
function fit(x,y,z,female){
  // Land the cuffs inside the existing ankle lining. Keep the knee at its
  // bind height. The male rig has wider feet and a shallower hip curve.
  const cuff=1-smooth(.23,.49,y)
  if(female)return [x,y+.001788-.072*cuff,z]
  const ankle=1-smooth(.21,.52,y),leg=1-smooth(.46,.82,y)
  const belt=smooth(.86,1.03,y)
  return [
    x*(1+.006*belt)+Math.sign(x)*(.014*leg+.011*ankle),
    y-.055*cuff-.018*belt,
    z*(1+.047*leg)+.024*smooth(.33,.65,y)-.010*ankle-.004*belt*smooth(-.02,.06,z)
  ]
}
function direction(point,normal,female){
  // Inverse transpose of the fit Jacobian, retaining the source shading.
  const [x,y,z]=point,[a,b,c]=normal,d=.00001
  const derivative=(i,u,v,w)=>(fit(x+u*d,y+v*d,z+w*d,female)[i]-fit(x-u*d,y-v*d,z-w*d,female)[i])/(2*d)
  const nx=a/derivative(0,1,0,0),nz=c/derivative(2,0,0,1)
  const ny=(b-nx*derivative(0,0,1,0)-nz*derivative(2,0,1,0))/derivative(1,0,1,0)
  const length=Math.hypot(nx,ny,nz)
  return [nx/length,ny/length,nz/length]
}

for(const actor of ['marta','solomiia','denys','maksym']){
  const female=['marta','solomiia'].includes(actor)
  const file=path(actor+'-closet'),doc=await io.read(file)
  assert.deepEqual(joints(doc),donors,'Expected identical joint order')
  const name='outfit_bottom_look3'
  assert(!node(doc,name),'Rebuild the base wardrobes before adding ARPI')
  const original=node(doc,'outfit_bottom'),buffer=doc.getRoot().listBuffers()[0]
  const attr=(type,array)=>doc.createAccessor().setBuffer(buffer).setType(type).setArray(array)
  const p=doc.createPrimitive().setIndices(attr('SCALAR',triangles))
  for(const key of part.listSemantics()){
    const source=part.getAttribute(key),width=source.getElementSize()
    assert(!source.getNormalized())
    const array=new (source.getArray().constructor)(keep.length*width)
    for(const [i,old] of keep.entries()){
      let v=source.getElement(old,[])
      if(key==='POSITION')v=fit(...v,female)
      if(key==='NORMAL')v=direction(part.getAttribute('POSITION').getElement(old,[]),v,female)
      array.set(v,i*width)
    }
    p.setAttribute(key,attr(source.getType(),array))
  }
  // Only the two rendering maps travel with the garment. The complete
  // outfit's skin visibility masks cannot be used on arbitrary combinations.
  const copied=copyToDocument(doc,src,[color,normal])
  p.setMaterial(doc.createMaterial('outfit_bottom').setBaseColorTexture(copied.get(color))
    .setNormalTexture(copied.get(normal)).setNormalScale(material.getNormalScale())
    .setMetallicFactor(material.getMetallicFactor()).setRoughnessFactor(material.getRoughnessFactor()))
  const mesh=doc.createMesh(name).addPrimitive(p)
  const n=doc.createNode(name).setMesh(mesh).setSkin(original.getSkin())
  original.getParentNode().addChild(n)
  label(n,'bottom',3)
  const asset=doc.getRoot().getAsset()
  asset.extras={...asset.extras,arpi:'MetaPerson Loader Unity, ARPI LOD1 jeans, Avatar SDK 2023, BSD-3-Clause'}
  await doc.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.48}))
  await io.write(file,doc)
  console.log(actor,keep.length,'ARPI vertices',triangles.length/3,'triangles')
}
