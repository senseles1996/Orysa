// Maksym has the mp03 copper crop in his original head atlas. Use that
// hairline and the original normals, including the fade above the ears.
export function shortCrop(doc,head){
 const face=head.getMesh().listPrimitives()[0],skin=head.getSkin()
 const joint=skin.listJoints().findIndex(x=>x.getName()==='Head')
 if(joint<0)throw Error('Missing Head joint')
 const pos=face.getAttribute('POSITION'),uv=face.getAttribute('TEXCOORD_0')
 const normal=face.getAttribute('NORMAL'),indices=face.getIndices().getArray()
 const smooth=x=>(x=Math.min(1,Math.max(0,x)),x*x*(3-2*x))
 const plus=(a,b,k=1)=>a.map((x,i)=>x+k*b[i])
 const unit=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)}
 const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d]
 const out=[],normals=[],coords=[],joints=[],weights=[],tris=[]
 const vertex=(p,n,t)=>{
  out.push(...p);normals.push(...n);coords.push(...t)
  joints.push(joint,0,0,0);weights.push(1,0,0,0)
  return out.length/3-1
 }
 // Distance inside the cropped hair, in the original 1024px atlas.
 // Limit the geometry to the skull to avoid the inner mouth and ears.
 const edge=[[0,527],[132,472],[163,416],[209,344],[275,346],[295,254],
             [326,205],[402,140],[455,122],[512,102]]
 function depth([x,y,z],[u,v]){
  if(y<1.62 || (y<1.706&&Math.abs(x)>.084) || (y<1.716&&z>.054))return -100
  const s=1024*Math.min(u,1-u)
  for(let i=1;i<edge.length;i++){
   const [l,a]=edge[i-1],[r,b]=edge[i]
   if(s<=r)return a+(b-a)*(s-l)/(r-l)-1024*v
  }
  return -100
 }
 const vertices=Array.from({length:pos.getCount()},(_,i)=>{
  const p=pos.getElement(i,[]),n=unit(normal.getElement(i,[])),t=uv.getElement(i,[])
  const d=depth(p,t),front=smooth((p[2]+.015)/.097)*smooth((p[1]-1.728)/.047)
  const h=.00016+smooth(d/45)*(.00055+.0011*smooth((p[1]-1.714)/.07)+.0029*front)
  return {p:plus(p,n,h),n,t,d}
 })
 // Small curved tufts follow the comb direction. Sample colour at each
 // root so hair picks up the same highlights as the native short cut.
 let state=1543
 const rng=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296)
 function tufts(a,b,c){
  const area=.5*Math.hypot(...cross(plus(b.p,a.p,-1),plus(c.p,a.p,-1)))
  const count=Math.floor(area*75000+rng())
  for(let i=0;i<count;i++){
   const q=Math.sqrt(rng()),r=rng()
   const at=k=>a[k].map((x,j)=>x*(1-q)+q*(b[k][j]*(1-r)+c[k][j]*r))
   const p=at('p'),n=unit(at('n')),t=at('t'),[x,y,z]=p
   const top=smooth((y-1.713)/.064)
   if(depth(p,t)<7||top<.02)continue
   const flow=[-.52*top+.31*(rng()-.5),-.9+1.12*top+.18*rng(),-.82]
   const side=unit(cross(n,flow)),f=unit(cross(side,n))
   const len=(.004+.008*rng())*(.47+.53*top),width=.00013+.00035*rng()
   const high=(.0008+.0022*rng())*top
   const base=out.length/3
   for(const u of [0,.49,1]){
    const line=plus(plus(p,f,len*u),n,-.00035+high*(1.6*u-u*u))
    const v=unit(plus(n,f,-high*(1.6-2*u)/len))
    for(const sign of [-1,1])vertex(plus(line,side,sign*width*(1.01-u)),v,t)
   }
   for(const j of [base,base+2])tris.push(j,j+2,j+1,j+1,j+2,j+3)
  }
 }
 for(let i=0;i<indices.length;i+=3){
  const vs=[0,1,2].map(k=>vertices[indices[i+k]])
  if(vs.some(v=>v.d<0))continue
  for(const v of vs)tris.push(v.index??=vertex(v.p,v.n,v.t))
  tufts(...vs)
 }
 if(!tris.length||out.length/3>=65535)throw Error('Invalid crop size')
 const attribute=(type,data,ArrayType=Float32Array)=>doc.createAccessor()
   .setBuffer(pos.getBuffer()).setType(type).setArray(new ArrayType(data))
 const mat=face.getMaterial().clone().setName('haircut').setNormalTexture(null)
 const prim=doc.createPrimitive().setMaterial(mat).setIndices(attribute('SCALAR',tris,Uint16Array))
 for(const [key,t,data,kind] of [['POSITION','VEC3',out],['NORMAL','VEC3',normals],
   ['TEXCOORD_0','VEC2',coords],['WEIGHTS_0','VEC4',weights],['JOINTS_0','VEC4',joints,Uint16Array]]){
  prim.setAttribute(key,attribute(t,data,kind))
 }
 const mesh=doc.createMesh('haircut').addPrimitive(prim)
 head.getParentNode().addChild(doc.createNode('haircut').setMesh(mesh).setSkin(skin))
}
