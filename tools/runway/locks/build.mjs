/** Refit Orysa's local MetaPerson hair models. See README.md for usage. */
import {NodeIO, VertexLayout} from '@gltf-transform/core'
import {ALL_EXTENSIONS,KHRMeshQuantization} from '@gltf-transform/extensions'
import {copyToDocument, prune, unpartition, sparse} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {rename} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {cornrows} from './cornrows.mjs'
import {fibers} from './texture.mjs'
const models=resolve(process.argv[2] || 'static/models')
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const read=name=>io.read(resolve(models,name+'.glb'))
const find=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)
const skinNames=skin=>skin.listJoints().map(n=>n.getName())
const clamp=x=>Math.max(0,Math.min(1,x))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
function adapt(prim,fn){
 const pos=prim.getAttribute('POSITION'),normal=prim.getAttribute('NORMAL')
 const x=[],y=[],z=[],r=[]
 for(let i=0;i<pos.getCount();i++){
  const p=pos.getElement(i,[]),pt=fn(...p)
  pos.setElement(i,pt)
  const n=normal.getElement(i,[])
  // Transform normals by the cofactor of the local Jacobian.
  for(const [j,col] of [x,y,z].entries()){
   const offset=p.slice();offset[j]+=.00001
   const next=fn(...offset)
   for(let k=0;k<3;k++)col[k]=next[k]-pt[k]
  }
  for(let j=0;j<3;j++){
   const a=(j+1)%3,b=(j+2)%3
   r[j]=(y[a]*z[b]-z[a]*y[b])*n[0]+(z[a]*x[b]-x[a]*z[b])*n[1]+(x[a]*y[b]-y[a]*x[b])*n[2]
  }
  const len=Math.hypot(...r)
  if(len>1e-13)normal.setElement(i,r.map(v=>v/len))
 }
}
async function make(base){
 const d=await read(base),root=d.getRoot(),rig=find(d,'AvatarRoot'),skin=find(d,'AvatarBody').getSkin()
 const head=find(d,'AvatarHead').getMesh().listPrimitives()[0]
 const buf=root.listBuffers()[0]
 const att=(type,arr,T=Float32Array)=>d.createAccessor().setType(type).setArray(new T(arr)).setBuffer(buf)
 for(const a of root.listAnimations())a.dispose()
 for(const n of root.listNodes())if(n.getMesh())n.dispose()
 const names=skinNames(skin)
 function add(style,label,p,extras={},weights=[]){
  const name='Hair'+style+'_'+label
  // Preserve metre-scale positions, bind matrices, and shape deltas
  // exactly. Pack only normalized directions, colours and influences.
  const pos=p.getAttribute('POSITION')
  if(pos.getCount()<65535)p.getIndices().setArray(Uint16Array.from(p.getIndices().getArray()))
  for(const [key,Ctor,scale] of [['NORMAL',Int8Array,127],['TEXCOORD_0',Uint16Array,65535],
      ['COLOR_0',Uint8Array,255],['WEIGHTS_0',Uint16Array,65535]]){
   const a=p.getAttribute(key)
   if(!a||a.getNormalized())continue
   const data=a.getArray()
   if(key==='TEXCOORD_0'&&data.some(v=>v>1||v<0))continue
   const encoded=Ctor.from(data,k=>Math.round(Math.max(key==='NORMAL'?-1:0,Math.min(1,k))*scale))
   if(key==='WEIGHTS_0')for(let i=0;i<encoded.length;i+=4){
    let lead=i,total=0
    for(let j=i;j<i+4;j++){if(encoded[j]>encoded[lead])lead=j;total+=encoded[j]}
    encoded[lead]+=65535-total
   }
   a.setArray(encoded).setNormalized(true)
  }
  const joints=p.getAttribute('JOINTS_0')
  const weights0=p.getAttribute('WEIGHTS_0').getArray()
  joints.setArray(Uint8Array.from(joints.getArray(),(k,i)=>weights0[i]?k:0))
  const mesh=d.createMesh(name).addPrimitive(p).setWeights(weights).setExtras({...extras,style})
  rig.addChild(d.createNode(name).setMesh(mesh).setSkin(skin).setExtras({style}))
 }
 async function take(src,part,style,label,mod){
  const donor=find(src,part),other=skinNames(donor.getSkin())
  const source=donor.getMesh()
  const mesh=copyToDocument(d,src,[source]).get(source)
  for(const [index,p] of mesh.listPrimitives().entries()){
   const joints=p.getAttribute('JOINTS_0').getArray()
   for(let j=0;j<joints.length;j++){
    const index=names.indexOf(other[joints[j]])
    assert(index>=0)
    joints[j]=index
   }
   // Explicit RGBA PNGs keep the cutout alpha channel available in Unity
   // and in web viewers that lack EXT_texture_webp.
   const tex=p.getMaterial().getBaseColorTexture()
   if(tex?.getMimeType()==='image/webp'){
    const gamma=(label==='SidePart'||label==='Waves')?['-channel','RGB','-gamma','1.16','+channel']:[]
    const png=execFileSync('convert',['webp:-',...gamma,'-strip','png32:-'],{input:tex.getImage(),maxBuffer:32<<20})
    tex.setImage(new Uint8Array(png)).setMimeType('image/png')
   }
   mod(p,index)
   const extras={...mesh.getExtras()}
   const targets=p.listTargets().map(t=>t.getName())
   if(targets.length&&targets.every(Boolean))extras.targetNames=targets
   add(style,label+'_'+index,p,extras,targets.map(()=>0))
  }
 }
 function swing(p,fn,prefix='Sweep'){
  const position=p.getAttribute('POSITION')
  for(const s of [1,-1]){
   const deltas=[]
   for(let i=0;i<position.getCount();i++)deltas.push(...fn(...position.getElement(i,[]),s))
   p.addTarget(d.createPrimitiveTarget(prefix+(s===1?'Right':'Left')).setAttribute('POSITION',att('VEC3',deltas)))
  }
 }
 function weightPonytail(p){
  const J=p.getAttribute('JOINTS_0'),W=p.getAttribute('WEIGHTS_0')
  const pos=p.getAttribute('POSITION')
  for(let i=0;i<pos.getCount();i++){
   const [x,y,z]=pos.getElement(i,[])
   const blend=smooth((1.60-y)/.175)*smooth((-z-.085)/.035)
   const spine=smooth((1.54-y)/.16)
   J.setElement(i,[names.indexOf('Head'),names.indexOf('Neck'),names.indexOf('Spine2'),0])
   W.setElement(i,[1-blend,blend*(1-spine),blend*spine,0])
  }
  swing(p,(x,y,z,s)=>{
   const k=smooth((1.625-y)/.42)*smooth((-z-.080)/.05)
   return [.049*k*s,.0035*k,-.021*k]
  },'Plait')
 }
 if(base==='solomiia'){
  // The donor crown was made on Solomiia's skull. Preserve the individual
  // honey, biscuit and brown materials as well as the independent plaits.
  const plaits=await read('yaryna')
  await take(await read('marta'),'haircut',1,'Waves',p=>{
   adapt(p,(x,y,z)=>{
    const top=smooth((y-1.596)/.119)
    const back=smooth((.019-z)/.108)
    return [x*(1.043+.056*top+.059*smooth((y-1.588)/.05)*smooth((1.714-y)/.036)),y+.003+.014*top,z-.016*back+.003*top]
   })
   p.getMaterial().setBaseColorFactor([1,.972,.725,1])
  })
  await take(plaits,'haircut',2,'Crown',()=>{})
  await take(plaits,'Braids',2,'Plaits',p=>{
   fibers(d,p)
   adapt(p,(x,y,z)=>[x,y,z+.008*smooth((1.536-y)/.089)])
  })
 }else if(base==='maksym'){
  await take(await read('denys'),'haircut',1,'Curls',p=>{
   adapt(p,(x,y,z)=>{
    const front=smooth((z-.028)/.092)
    const crown=smooth((y-1.735)/.086)
    return [x*1.067-.002*crown,y+.003+.008*crown-.008*front,z*1.084+.001]
   })
   p.getMaterial().setBaseColorFactor([.498,.274,.136,1])
  })
  // Redistribute the wave cards around an offset part. Keep the nape
  // longer than the temples and lift the front clear of the brow.
  await take(await read('marta'),'haircut',2,'SidePart',p=>{
   adapt(p,(x,y,z)=>{
    const front=smooth((z-.012)/.084),crest=smooth((y-1.594)/.118)
    const nape=smooth((-z+.021)/.115),short=smooth((1.689-y)/.141)
    const lift=Math.exp(-(((x+.034)/.052)**2))*front*crest
    const part=Math.exp(-(((x-.025)/.012)**2))*crest*smooth((z+.043)/.129)
    const temple=smooth((y-1.535)/.084)*smooth((1.735-y)/.065)*smooth((.088-z)/.055)
    const offset=smooth((-x+.013)/.062)*front*crest
    const lower=smooth((1.639-y)/.099)
    const width=.980+.056*crest-.119*short+.024*front+.097*temple
    return [x*width-.004*crest*front-.007*offset,
      1.836+(y-1.748)*.905+.005*lift-.007*part+short*(.027+.020*front-.018*nape)-.022*front*crest-.009*offset-.004*temple,
      z*(1.062-.103*short)+.010+.009*front-.017*nape+.009*offset-.012*lower*front]
   })
   p.getMaterial().setBaseColorFactor([1,.84,.632,1])
  })
 }else if(base==='marta'){
  const pony=await read('mp08'),plaits=await read('yaryna')
  await take(pony,'haircut',1,'Ponytail',p=>{
   adapt(p,(x,y,z)=>[x*.949,1.619+(y-1.619)*.975,z*.976+.002])
   p.getMaterial().setBaseColorFactor([.76,.54,.36,1])
   weightPonytail(p)
  })
  const cap=(x,y,z)=>{
   const nape=smooth((-z-.016)/.065)
   const temple=smooth((z-.014)/.042)*smooth((1.69-y)/.07)
   const upper=smooth((y-1.62)/.095)
   const lower=smooth((1.663-y)/.073)*smooth((-z-.005)/.052)
   const tuck=smooth((1.626-y)/.032)*smooth((-z-.004)/.061)
   return [x*(.946+.033*nape+.059*temple-.202*tuck),1.62+(y-1.62)*.91-.003-.002*nape-.054*lower,z*.936+.013-.010*nape-.014*temple+.004*upper+.046*tuck+.009*lower]
  }
  await take(plaits,'haircut',2,'Crown',p=>adapt(p,cap))
  await take(plaits,'Braids',2,'Plaits',p=>{
   fibers(d,p)
   adapt(p,(x,y,z)=>{
    const high=smooth((y-1.475)/.14)
    const crown=[x*.927,1.62+(y-1.62)*.880-.003,z*.907+.012]
    const front=smooth((1.546-y)/.087)
    return [x+(crown[0]-x)*high,y+(crown[1]-y)*high,z+(crown[2]-z)*high+front*.016]
   })
  })
 }else{
  await take(await read('mp05'),'haircut',1,'Quiff',p=>{
   adapt(p,(x,y,z)=>{
    const crest=smooth((y-1.718)/.083)
    const front=smooth((z-.034)/.061)*smooth((y-1.695)/.044)
    const taper=smooth((1.654-y)/.054)*smooth((-z-.008)/.042)
    const scale=1-.076*taper
    return [(x*1.082-.009*crest)*scale,1.675+(y-1.675)*1.178+.008*crest-.012*front,(z*1.108+.003+.003*front)*scale]
   })
   p.getMaterial().setBaseColorFactor([.16,.084,.052,1])
   swing(p,(x,y,z,s)=>{
    const k=smooth((y-1.78)/.059)*smooth((z+.064)/.1)
    return [.0068*k*s,.001*k,-.001*k]
   })
  })
  cornrows({d,head,att,add,headJoint:names.indexOf('Head')})
 }
 if(base==='solomiia'){
  await take(await read('mp08'),'haircut',3,'Ponytail',p=>{
   adapt(p,(x,y,z)=>{
    const temples=smooth((y-1.565)/.072)*smooth((1.71-y)/.062)
    const tail=smooth((1.625-y)/.135)*smooth((-z-.102)/.043)
    return [x*(1.026+.122*temples),1.619+(y-1.619)*1.11+.006,z*1.074-.002-.036*tail]
   })
   p.getMaterial().setBaseColorFactor([.97,.82,.53,1])
   weightPonytail(p)
  })
 }else{
  // Use the original Unity model 4 cards and the same UVs on each actor.
  // Shorten the rear length on broader heads without changing the hairline.
  await take(await io.read(fileURLToPath(new URL('./sdk04-hair.glb',import.meta.url))),'haircut',3,'Natural',p=>{
   adapt(p,(x,y,z)=>{
    const fringe=smooth((z-.043)/.055)*smooth((1.713-y)/.082)
    const lower=Math.max(0,1.629-y)
    const crown=smooth((y-1.622)/.098)
    if(base==='marta')return [x*1.011,y+.002+.007*fringe,z*1.006+.002*fringe]
    const high=base==='maksym'
    const thick=smooth((y-1.545)/.076)
    const width=(high?1.115:1.091)-.058*(1-thick)
    const height=1.68+(y-1.61)*(high?1.155:1.123)+.005*fringe+(high ? .009 : .004)*crown
    const back=smooth((.022-z)/.101)
    const short=smooth(lower/.135)
    return [x*width,height+lower*(.32-.13*back),z*(high?1.13:1.082)+.006-.009*back-.005*short*back]
   })
   p.getMaterial().setBaseColorFactor(base==='maksym'?[1,.98,.96,1]:base==='marta'?[1,.8,.63,1]:[.52,.30,.23,1])
   swing(p,(x,y,z,s)=>{
    const k=smooth(((base==='marta'?1.63:1.73)-y)/.23)
    return [.026*k*s,.002*k,-.013*k]
   },'BobSweep')
  })
 }

 d.createExtension(KHRMeshQuantization).setRequired(true)
 const asset=root.getAsset()
 asset.extras={orysa:'Interchangeable hairstyles • '+base}
 await d.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.42}))
 assert.deepEqual(skinNames(skin),names)
 const path=resolve(models,base+'-hair.glb')
 const tmp=path+'.building.glb'
 await io.write(tmp,d)
 const reread=(await io.read(tmp)).getRoot()
 assert.equal(reread.listSkins().length,1)
 assert.deepEqual(skinNames(reread.listSkins()[0]),names)
 for(const node of reread.listNodes().filter(n=>n.getMesh())){
  const mesh=node.getMesh()
  console.log(node.getName(),node.getExtras(),mesh.getExtras(),mesh.listPrimitives()[0].getAttribute('POSITION').getCount())
 }
 assert.deepEqual([...new Set(reread.listNodes().filter(n=>n.getMesh()).map(n=>n.getExtras().style))],[1,2,3])
 await rename(tmp,path)
}
for(const name of process.argv.slice(3).length?process.argv.slice(3):['marta','denys','solomiia','maksym'])await make(name)
