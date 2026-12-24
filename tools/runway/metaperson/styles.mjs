/**
 * Sculpt the two stylings on MetaPerson. Run node styles.mjs <models directory>
 * with @gltf-transform/core, /functions, /extensions 4.5.1.
 */
import {NodeIO, VertexLayout} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {shortCrop} from "./crop.mjs"
import {prune, unpartition, sparse} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const folder=process.argv[2]||'out'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const open=name=>io.read(resolve(folder,name+'.glb'))
const node=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)
const clamp=x=>Math.max(0,Math.min(1,x))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
const bell=(x,r)=>Math.exp(-x*x/(r*r))
function sculpt(d,female){
 const eye=female?1.619:1.673,chin=female?1.517:1.557
 for(const key of ['AvatarHead','AvatarEyelashes','AvatarLeftEyeball','AvatarRightEyeball','AvatarTeethLower','AvatarTeethUpper']){
  const pts=node(d,key).getMesh().listPrimitives()[0].getAttribute('POSITION').getArray()
  for(let i=0;i<pts.length;i+=3){
   const x=pts[i],y=pts[i+1],z=pts[i+2],a=Math.abs(x),s=Math.sign(x)
   const front=smooth((z-.015)/.053),mid=smooth((y-chin+.030)/.028)
   const socket=bell(y-eye,.020)*bell(a-.032,.025)
   const cheek=bell(a-.046,.032)*bell(y-eye+.035,.032)
   const lip=bell(y-eye+.066,.017)*bell(a,.038)
   const nose=bell(a,.015)*bell(y-eye+.030,.026)
   const jaw=bell(y-chin-.022,.037)*smooth(a/.048)
   const tip=bell(y-chin,.018)*bell(a,.042)
   pts[i]+=front*mid*s*((female?.0019:-.0021)*socket+(female?.003:-.002)*cheek+
    (female?-.0047:.0053)*jaw+(female?.003:-.002)*lip*smooth(a/.024))
   pts[i+1]+=front*mid*((female?.003:-.0035)*tip+(female?.001:-.002)*lip)
   pts[i+2]+=front*mid*((female?-.0036:.0028)*nose+(female?.0019:.003)*tip+
    (female?.003:.001)*cheek+(female?.002:0)*lip)
  }
 }
}
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i])
const mul=(a,k)=>a.map(v=>v*k),unit=a=>mul(a,1/Math.max(.000001,Math.hypot(...a)))
const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a]
function along(curve,t){
 const n=curve.length-1,q=clamp(t)*n,i=Math.min(n-1,Math.floor(q)),u=q-i
 const prev=curve[Math.max(0,i-1)],a=curve[i],b=curve[i+1],next=curve[Math.min(n,i+2)]
 return a.map((x,j)=>x+.5*u*((b[j]-prev[j])+u*((2*prev[j]-5*x+4*b[j]-next[j])+u*(3*(x-b[j])+next[j]-prev[j]))))
}
function plaits(d){
 const root=d.getRoot(),parent=node(d,'AvatarBody').getParentNode(),skin=node(d,'AvatarBody').getSkin()
 const bones=skin.listJoints().map(n=>n.getName())
 const keys=['Head','Neck','Spine2','Spine1'].map(n=>bones.indexOf(n))
 assert(keys.every(i=>i>=0))
 const P=[],N=[],C=[],I=[],J=[],W=[],U=[],delta=[],circle=Math.PI*2
 function tube(points,radius,color,segments=9,ellipse=.91){
  let axis=[1,0,0]
  for(let i=0;i<points.length;i++){
   const t=i/(points.length-1),centre=points[i]
   const tangent=unit(sub(points[Math.min(points.length-1,i+1)],points[Math.max(0,i-1)]))
   const b=unit(cross(tangent,axis));axis=unit(cross(b,tangent))
   const shoulder=smooth((1530-centre[1])/140),neck=smooth((1625-centre[1])/105)
   const lower=smooth((1360-centre[1])/235),lift=(1-shoulder)*neck
   const weights=[(1-shoulder)*(1-neck),lift,shoulder*(1-lower*.21),shoulder*lower*.21]
   const start=P.length/3
   for(let j=0;j<segments;j++){
    const a=circle*j/segments,f=Math.cos(a),g=Math.sin(a)
    const radial=add(mul(axis,f),mul(b,g*ellipse))
    const v=add(centre,mul(radial,radius(t)))
    const variation=(.85+.15*Math.cos(a*3+.5*t)+.055*Math.sin(i*.21+j*53))
    P.push(...mul(v,.001));N.push(...unit(add(mul(axis,f*ellipse),mul(b,g))))
    C.push(...mul(color,variation));J.push(...keys.map((k,c)=>weights[c]>0?k:0));W.push(...weights)
    U.push(j/segments,t)
    delta.push(.021*lower+.003*lift,.0015*lower,.0035*lower)
    if(i){
     const j0=start+j,j1=start+(j+1)%segments
     I.push(j0-segments,j1-segments,j0,j0,j1-segments,j1)
    }
   }
  }
 }
 for(const side of [-1,1]){
  const guide=[[12,1727,34],[35,1728,44],[55,1714,46],[72,1696,31],[81,1673,2],
    [86,1630,-27],[83,1591,-34],[80,1551,-20],[80,1510,15],
    [88,1476,65],[91,1441,96],[96,1400,111],[101,1356,142],
    [106,1310,171],[110,1260,186],[116,1212+side*5,189],[119,1177+side*6,186]]
   .map(([x,y,z])=>[side*x,y,z])
  const count=275
  const taper=t=>(.50+.60*smooth(t/.24)-.52*smooth((t-.46)/.56)-.39*smooth((t-.96)/.052))*(.12+.88*smooth(t/.065))
  for(let k=0;k<3;k++){
   const path=[]
   let lateral=[1,0,0]
   for(let i=0;i<=count;i++){
    const t=i/count,mid=along(guide,t)
    const down=unit(sub(along(guide,t+.001),along(guide,t-.001)))
    const normal=unit(cross(down,lateral));lateral=unit(cross(normal,down))
    const ph=circle*(t*5.45+k/3)+.27*side
    path.push(add(mid,mul(add(mul(lateral,11.2*Math.cos(ph)),mul(normal,6.25*Math.sin(ph*2))),taper(t))))
   }
   const tone=[.207,.096,.043]
   tube(path,t=>8.1*taper(t),mul(tone,[.87,1.07,1][k]),12)
   for(let j=0;j<5;j++){
    const fine=path.map((p,i)=>{
     const u=i/count,theta=circle*(j/5+.19*u+.03*Math.cos(u*36+j))
     return add(p,mul([Math.cos(theta),0,Math.sin(theta)],(7.6+.8*Math.sin(21*u+j))*taper(u)))
    })
    tube(fine,t=>taper(t)*(.27+.09*(j%3)),mul(tone,[1.8,.57,1.47,1.22,.72][j]),4)
   }
  }
  const end=along(guide,.963)
  const bands=[-3,-1,1,3].map(d=>add(end,[0,d,0]))
  tube(bands,()=>9.2,[.043,.024,.021],16,1)
  tube(bands.slice(1,3),()=>9.5,[.64,.395,.124],16,1)
  for(let j=0;j<10;j++){
   const tuft=Array.from({length:15},(_,i)=>{
    const t=i/14,a=j*2.41
    return add(end,[Math.cos(a)*(4+t*6)+side*5*t,-t*(40+j%4*3),Math.sin(a)*(4+t*7)-t*6])
   })
   tube(tuft,t=>2.4*(1-t)+.06,mul([.207,.096,.043],.72+.1*(j%5)),5)
  }
 }
 const buf=root.listBuffers()[0]
 const att=(type,arr,ctor=Float32Array)=>d.createAccessor().setType(type).setArray(new ctor(arr)).setBuffer(buf)
 const mat=d.createMaterial('Braids').setMetallicFactor(0).setRoughnessFactor(.52).setDoubleSided(true)
 const prim=d.createPrimitive().setMaterial(mat).setIndices(att('SCALAR',I,P.length/3>65534?Uint32Array:Uint16Array))
 for(const [a,kind,arr,ctor] of [['POSITION','VEC3',P],['NORMAL','VEC3',N],['COLOR_0','VEC3',C],['TEXCOORD_0','VEC2',U],['JOINTS_0','VEC4',J,Uint8Array],['WEIGHTS_0','VEC4',W]])prim.setAttribute(a,att(kind,arr,ctor))
 for(const sign of [1,-1])prim.addTarget(d.createPrimitiveTarget(sign===1?'PlaitRight':'PlaitLeft').setAttribute('POSITION',att('VEC3',delta.map((k,i)=>i%3===0?k*sign:k))))
 const mesh=d.createMesh('YarynaBraids').addPrimitive(prim).setWeights([0,0])
 parent.addChild(d.createNode('Braids').setMesh(mesh).setSkin(skin))
}
async function finish(doc,name,description){
 const root=doc.getRoot(),asset=root.getAsset()
 asset.extras={...asset.extras,orysaStyle:description}
 root.listAnimations()[0].setName(name+'Greeting')
 await doc.transform(prune({keepAttributes:true}),unpartition(),sparse({ratio:.48}))
 await io.write(resolve(folder,name+'.glb'),doc)
}
const y=await open('solomiia')
sculpt(y,true)
const hair=node(y,'haircut').getMesh()
for(const p of hair.listPrimitives()){
 const attr=p.getAttribute('POSITION')
 for(let i=0;i<attr.getCount();i++){
  const pt=attr.getElement(i,[]),[x,h,z]=pt
  const back=smooth((-z-.026)/.053)*smooth((h-1.64)/.061)
  const v=[x/.092,(h-1.618)/.129,z/.109]
  const gain=1-back*Math.max(0,1-1.017/Math.hypot(...v))
  attr.setElement(i,[x*gain,1.618+(h-1.618)*gain,z*gain])
 }
}
plaits(y)
node(y,'outfit_top').getMesh().listPrimitives()[0].getMaterial().setBaseColorFactor([1,.21,.29,1])
await finish(y,'yaryna','Solomiia base. Sculpted face and twin woven plaits by Orysa.')
const m=await open('mp03')
sculpt(m,false)
const glasses=node(m,'glasses')
if(glasses)glasses.dispose()
shortCrop(m,node(m,'AvatarHead'))
node(m,'outfit_top').getMesh().listPrimitives()[0].getMaterial().setBaseColorFactor([.34,.24,.76,1])
await finish(m,'maksym','Ostap base. Sculpted face and fitted short crop by Orysa.')
