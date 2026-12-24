// Orysa characters sculpted from clothed MetaPerson SDK samples.
// node pair-two.mjs <static/models> in the environment described in README.md.
import {NodeIO,VertexLayout} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {copyToDocument,prune,unpartition,sparse} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const dir=process.argv[2]||'static/models'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const node=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)
const open=id=>io.read(resolve(dir,id+'.glb'))
const weight=(a,r)=>Math.exp(-a*a/(r*r))
const clamp=x=>Math.max(0,Math.min(x,1))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
for(const [label,base,donor,part] of [['zlata','mp09','solomiia','haircut'],['taras','mp05','mp03','glasses']]){
 const d=await open(base),src=await open(donor),female=label==='zlata'
 const target=node(d,'AvatarBody'),skin=target.getSkin(),source=node(src,part)
 const keys=skin.listJoints().map(j=>j.getName())
 const map=source.getSkin().listJoints().map(b=>keys.indexOf(b.getName()))
 assert(map.every(j=>j>=0))
 const hair=source.getMesh(),copy=copyToDocument(d,src,[hair]).get(hair)
 if(female)node(d,'haircut').dispose()
 for(const p of copy.listPrimitives()){
   const joints=p.getAttribute('JOINTS_0')
   joints.setArray(joints.getArray().map(i=>map[i]))
   const a=p.getAttribute('POSITION')
   for(let i=0;i<a.getCount();i++){
     const [x,y,z]=a.getElement(i,[])
     a.setElement(i,female?[1.065*x,1.618+(y-1.618)*1.024,z*1.02+.001]:
       [x*1.03,y+.012,z+.006])
   }
   if(female)p.getMaterial().setBaseColorFactor([.36,.095,.028,1])
 }
 target.getParentNode().addChild(d.createNode(part).setMesh(copy).setSkin(skin))
 const eye=female?1.621:1.686
 for(const name of ['AvatarHead','AvatarEyelashes','AvatarLeftEyeball','AvatarRightEyeball','AvatarTeethLower','AvatarTeethUpper']){
   const a=node(d,name).getMesh().listPrimitives()[0].getAttribute('POSITION')
   for(let i=0;i<a.getCount();i++){
     const [x,y,z]=a.getElement(i,[]),s=Math.sign(x),r=Math.abs(x),h=y-eye
     const front=smooth((z-.018)/.050)*smooth((h+.147)/.039)
     const cheek=weight(r-.053,.023)*weight(h+.036,.032)
     const jaw=weight(h+.084,.033)*smooth((r-.012)/.04)
     const brow=weight(h-.018,.015)*weight(r-.037,.031)
     const nose=weight(h+.032,.022)*weight(r,.014)
     const mouth=weight(h+.069,.011)*weight(r,.024)
     const chin=weight(h+.112,.021)*weight(r,.034)
     const orbit=weight(h,.017)*weight(r-.032,.021)
     a.setElement(i,[x+s*front*(female?.0038*cheek-.003*jaw+.0012*orbit:.004*jaw-.002*cheek-.001*orbit),
       y+front*(female?.0015*brow+.0035*chin-.001*orbit:-.002*brow-.003*chin+.0015*mouth),
       z+front*(female?.003*mouth-.003*nose+.002*brow:.004*chin+.002*nose+.0018*brow)])
   }
 }
 for(const m of d.getRoot().listMaterials()){
   if(/^Orysa_(Welt|Oxblood)/.test(m.getName()))m.setBaseColorFactor([.055,.29,.16,1])
   if(m.getName()==='outfit_bottom')m.setBaseColorFactor(female?[.51,.31,.29,1]:[.2,.31,.58,1])
   if(!female&&m.getName()==='outfit_top')m.setBaseColorFactor([1,.31,.12,1])
   if(!female&&m.getName()==='haircut')m.setBaseColorFactor([.54,.49,.48,1])
 }
 const asset=d.getRoot().getAsset()
 asset.extras={...asset.extras,orysaStyle:label+' by Orysa. Sources '+base+' and '+donor}
 d.getRoot().listAnimations()[0].setName(label+'Greeting')
 await d.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.48}))
 await io.write(resolve(dir,label+'.glb'),d)
}
