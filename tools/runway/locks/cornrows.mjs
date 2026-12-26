// Original woven hair for Denys. Fit the root of each row to the actual
// cranium in its bind pose, following the existing close-cropped hairline.
import assert from 'node:assert/strict'
import {fibers} from './texture.mjs'
const tau=2*Math.PI
const add3=([a,b,c],[x,y,z],k=1)=>[a+x*k,b+y*k,c+z*k]
const dot=([a,b,c],[x,y,z])=>a*x+b*y+c*z
const cross=([a,b,c],[x,y,z])=>[b*z-c*y,c*x-a*z,a*y-b*x]
const unit=a=>{const r=Math.hypot(...a);return a.map(x=>x/r)}
const smooth=x=>x<=0?0:x>=1?1:x*x*(3-2*x)
const mix=(a,b,k)=>add3(a,add3(b,a,-1),k)
const tangent=(rows,i)=>unit(add3(rows[Math.min(rows.length-1,i+1)],rows[Math.max(i-1,0)],-1))

// Precompute ray/triangle intersections from the centre of the head.
// Exclude neck and internal details, and choose the outermost intersection.
function projectHead(head){
 const origin=[0,1.694,.012],p=head.getAttribute('POSITION')
 const vertex=i=>add3(p.getElement(i,[]),origin,-1)
 const indices=head.getIndices().getArray(),triangles=[]
 for(let i=0;i<indices.length;i+=3){
  const a=vertex(indices[i]),b=vertex(indices[i+1]),c=vertex(indices[i+2])
  if(Math.max(a[1],b[1],c[1])<-.108)continue
  const u=cross(a,b),v=cross(b,c),w=cross(c,a)
  const det=dot(a,v)
  if(Math.abs(det)<1e-12)continue
  const inv=a=>a.map(k=>k/det)
  triangles.push([inv(u),inv(v),inv(w)])
 }
 return dir=>{
  let r=0
  for(const [u,v,w] of triangles){
   const a=dot(u,dir)
   if(a<0)continue
   const b=dot(v,dir)
   if(b<0)continue
   const c=dot(w,dir)
   if(c>=0)r=Math.max(r,1/(a+b+c))
  }
  assert(r>.062&&r<.157,'missing scalp intersection '+dir+' radius '+r)
  return add3(origin,dir,r)
 }
}
function path(project,lane){
 const u=lane/5,edge=Math.abs(u)
 const points=[]
 for(let i=0;i<=118;i++){
  const t=i/118
  const start=.622+.124*edge**2+.043*smooth((edge-.78)/.22),end=3.937-.40*edge**2
  const a=start+(end-start)*t
  const angle=u*(.859+.295*Math.sin(Math.PI*t)**2-.26*smooth((t-.62)/.39))
  const dir=[Math.sin(angle),Math.sin(a)*Math.cos(angle),Math.cos(a)*Math.cos(angle)]
  points.push(project(dir))
 }
 // Smooth only the guide. Resample by accumulated distance, keeping each
 // individual link the same length through the turns on the crown.
 const raw=points.map((x,i)=>mix(x,mix(points[i-1]||x,points[i+1]||x,.5),.64))
 const lengths=[0]
 for(let i=1;i<raw.length;i++)lengths.push(lengths[i-1]+Math.hypot(...add3(raw[i],raw[i-1],-1)))
 const length=lengths.at(-1),count=Math.ceil(length/.00195)
 let j=1
 const position=[],out=[],across=[]
 for(let i=0;i<=count;i++){
  const s=i/count*length
  while(lengths[j]<s)j++
  position.push(mix(raw[j-1],raw[j],(s-lengths[j-1])/(lengths[j]-lengths[j-1])))
 }
 for(let i=0;i<=count;i++){
  const T=tangent(position,i),r=add3(position[i],[0,1.694,.012],-1)
  const lateral=unit(cross(T,r))
  across.push(lateral)
  out.push(unit(cross(lateral,T)))
 }
 return {position,out,across,length,count}
}

export function cornrows({d,head,att,add,headJoint}){
 const project=projectHead(head),P=[],N=[],C=[],J=[],W=[],I=[],UV=[]
 function thread(line,guide,radius,shade,segments){
  let axis=guide.across[0]
  for(let i=0;i<line.length;i++){
   const T=tangent(line,i),b=unit(cross(T,axis))
   axis=unit(cross(b,T))
   const t=i/(line.length-1),base=P.length/3
   for(let j=0;j<segments;j++){
    const a=j/segments*tau,c=Math.cos(a),s=Math.sin(a)
    const radial=axis.map((v,k)=>v*c+b[k]*s)
    const v=add3(line[i],radial,radius[i]*(1+.032*Math.sin(a*4+i*.071)))
    const n=unit(add3(radial,guide.out[i],.18))
    const value=shade*(.7+.26*Math.max(0,dot(radial,guide.out[i]))+.16*Math.sin(j*17+t*3.7)+.055*Math.sin(i*.23+j*.88))
    P.push(...v);N.push(...n);J.push(headJoint,0,0,0);W.push(255,0,0,0)
    C.push(...[215,160,136].map(k=>Math.round(k*value)))
    UV.push(j/segments,t)
    if(i){
     const k=base+j,l=base+(j+1)%segments
     I.push(k-segments,l-segments,k,k,l-segments,l)
    }
   }
  }
 }
 for(let lane=-5;lane<=5;lane++){
  const guide=path(project,lane),{position,out,across,length,count}=guide
  for(let k=0;k<3;k++){
   const line=[],radius=[]
   for(let i=0;i<=count;i++){
    const t=i/count
    const scale=(.95+.16*Math.sin(t*Math.PI)-.26*smooth((t-.72)/.28))*
        (.48+.52*smooth(t/.061))*(.45+.55*smooth((1-t)/.073))
    const phase=tau*(t*length/.060+k/3)+lane*.28
    const off=.0049*scale*Math.cos(phase)
    const height=(.0032+.00235*Math.sin(phase*2))*scale-.004*(1-smooth(t/.044))-.004*smooth((t-.95)/.05)
    const X=add3(add3(position[i],across[i],off),out[i],height)
    line.push(X)
    radius.push(.00355*scale)
   }
   thread(line,guide,radius,[.85,1,.914][k],9)
   // Fine highlights on the ridges of each of the interleaved sections.
   const fine=line.map((p,i)=>{
    const phase=tau*(i/count*length/.060+k/3)+lane*.28
    return add3(add3(p,out[i],.965*radius[i]),across[i],.31*radius[i]*Math.sin(phase))
   })
   thread(fine,guide,radius.map(r=>r*.068),1.12,4)
  }
 }
 const mat=d.createMaterial('Braids').setBaseColorFactor([.039,.030,.028,1]).setMetallicFactor(0).setRoughnessFactor(.58)
 const p=d.createPrimitive().setMaterial(mat).setIndices(att('SCALAR',I,P.length/3>65535?Uint32Array:Uint16Array))
 p.setAttribute('POSITION',att('VEC3',P))
 p.setAttribute('NORMAL',att('VEC3',N))
 p.setAttribute('COLOR_0',att('VEC3',C,Uint8Array).setNormalized(true))
 p.setAttribute('TEXCOORD_0',att('VEC2',UV))
 p.setAttribute('JOINTS_0',att('VEC4',J,Uint8Array))
 p.setAttribute('WEIGHTS_0',att('VEC4',W,Uint8Array).setNormalized(true))
 fibers(d,p)
 add(2,'Cornrows',p)
}
