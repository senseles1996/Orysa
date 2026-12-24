/**
 * Prepare modular garments from Orysa's MetaPerson rendering sample wardrobe.
 * Run with Node and @gltf-transform/{core,extensions,functions} 4.5.1 and sharp installed.
 * node build.mjs path/to/static/models
 * Original actors, bind matrices, head morphs and animations are retained.
 */
import {NodeIO, VertexLayout, PropertyType} from '@gltf-transform/core'
import {ALL_EXTENSIONS} from '@gltf-transform/extensions'
import {copyToDocument, prune, unpartition, sparse, dedup} from '@gltf-transform/functions'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import sharp from 'sharp'
import assert from 'node:assert/strict'
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE)
const path=id=>resolve(process.argv[2]||'static/models',id+'.glb')
const node=(d,key)=>d.getRoot().listNodes().find(n=>n.getName()===key)
const mesh=(d,key)=>node(d,key).getMesh()
const prim=(d,key)=>mesh(d,key).listPrimitives()[0]
const joints=d=>node(d,'AvatarBody').getSkin().listJoints().map(b=>b.getName())
const smooth=(a,b,x)=>{const f=Math.max(0,Math.min(1,(x-a)/(b-a)));return f*f*(3-2*f)}
const rise=.00998825
const label=(n,orysaSlot,orysaLook)=>{
  const extras={orysaSlot,orysaLook}
  for(const item of [n,n.getMesh(),...n.getMesh().listPrimitives()])item.setExtras({...item.getExtras(),...extras})
  return n
}

// The raised jacket collar originally occluded part of the neck. Recover only
// missing lower triangles via the matching MetaPerson neck UVs, preserving
// animation vertex indices and the actor's own complexion and scan material.
function neckline(doc,src,offset,limit){
  const dst=prim(doc,'AvatarHead'),donor=prim(src,'AvatarHead')
  const uv=p=>p.getAttribute('TEXCOORD_0'),pos=p=>p.getAttribute('POSITION')
  // Some sources use normalized USHORT UVs and some full float.
  const near=new Map(),known=[]
  for(let i=0;i<pos(dst).getCount();i++)if(pos(dst).getElement(i,[])[1]<limit+.06)known.push([...uv(dst).getElement(i,[]),i])
  for(let i=0;i<pos(donor).getCount();i++){
    if(pos(donor).getElement(i,[])[1]-offset>limit+.06)continue
    const [u,v]=uv(donor).getElement(i,[])
    const match=known.find(([x,y])=>Math.abs(x-u)<.000025 && Math.abs(y-v)<.000025)
    if(match)near.set(i,match[2])
  }
  const added=[],faces=[],transfer=new Map(),base=pos(dst).getCount()
  const tri=donor.getIndices().getArray()
  for(let j=0;j<tri.length;j+=3){
    const face=tri.subarray(j,j+3)
    if(!face.some(i=>!near.has(i) && pos(donor).getElement(i,[])[1]-offset<limit))continue
    for(const i of face){
      if(near.has(i)){faces.push(near.get(i));continue}
      if(!transfer.has(i)){transfer.set(i,base+added.length);added.push(i)}
      faces.push(transfer.get(i))
    }
  }
  function grow(dst,source,sem){
    const n=dst.getElementSize(),a=dst.getArray(),result=new a.constructor(a.length+n*added.length)
    result.set(a);dst.setArray(result)
    if(source)for(const [i,j] of transfer){
      const value=source.getElement(i,[])
      if(sem==='POSITION')value[1]-=offset
      dst.setElement(j,value)
      if(sem==='WEIGHTS_0'&&result instanceof Uint16Array){
        const w=result.subarray(j*n,j*n+n)
        w[w.indexOf(Math.max(...w))]+=65535-w.reduce((a,b)=>a+b,0)
      }
    }
  }
  for(const name of dst.listSemantics())grow(dst.getAttribute(name),donor.getAttribute(name),name)
  for(const t of dst.listTargets())for(const name of t.listSemantics())grow(t.getAttribute(name))
  const idx=dst.getIndices(),arr=idx.getArray()
  idx.setArray(new arr.constructor([...arr,...faces]))
  console.log('Neckline',added.length,faces.length/3)
}

// Separate drawcord islands from the hoodie's shell without slicing the fabric.
function takeShell(p){
  const points=p.getAttribute('POSITION'),idx=p.getIndices(),tri=idx.getArray()
  const seen=new Map(),groups=Array.from({length:points.getCount()},(_,i)=>i)
  const find=i=>groups[i]===i?i:(groups[i]=find(groups[i]))
  const union=(i,j)=>groups[find(i)]=find(j)
  for(let i=0;i<groups.length;i++){
    const key=points.getElement(i,[]).map(z=>Math.round(z*1e4)).join(',')
    if(seen.has(key))union(i,seen.get(key))
    seen.set(key,i)
  }
  for(let j=0;j<tri.length;j+=3){union(tri[j],tri[j+1]);union(tri[j],tri[j+2])}
  const count=Array(groups.length).fill(0)
  for(let i=0;i<count.length;i++)count[find(i)]++
  const keep=count.indexOf(Math.max(...count)),remap=new Map()
  const filtered=tri.filter(i=>find(i)===keep).map(i=>{if(!remap.has(i))remap.set(i,remap.size);return remap.get(i)})
  idx.setArray(filtered)
  for(const key of p.listSemantics()){
    const attr=p.getAttribute(key),a=attr.getArray(),stride=attr.getElementSize()
    const b=new a.constructor(remap.size*stride)
    for(const [i,n] of remap)b.set(a.subarray(i*stride,(i+1)*stride),n*stride)
    attr.setArray(b)
  }
}
// Generate fitted knit detail in garment space. UV charts remain unchanged, so
// original normal maps and the new albedo follow the same folds in motion.
async function knit(doc,p,design){
  const size=1536, map=Buffer.alloc(size*size*3),filled=new Uint8Array(size*size)
  const palette=[
    [[178,80,48],[234,180,120],[90,39,42],[245,221,184],[195,107,72]],
    [[56,109,91],[42,85,75],[51,100,87],[113,153,125],[48,96,83]],
    [[222,146,63],[48,62,70],[241,194,128],[238,221,192],[198,119,42]]
  ][design]
  const base=palette[0]
  const xyz=p.getAttribute('POSITION'),uv=p.getAttribute('TEXCOORD_0')
  const vertices=Array.from({length:xyz.getCount()},(_,i)=>{
    const [u,v]=uv.getElement(i,[])
    return [u*size-.5,v*size-.5,...xyz.getElement(i,[])]
  })
  const id=p.getIndices().getArray()
  function yarn(x,y,z){
    const arm=Math.abs(x)
    if(design===0){
      const cuff=arm>.57
      if(!cuff && arm>.175)return 0
      if(cuff&&arm>.67)return 2
      if(y<1.027)return y<1.011?2:4
      const r=cuff?(arm-.619)*1.32:y-1.286
      const s=cuff?.055*Math.atan2(z-.022,y-1.39):x
      const T=Math.abs(r),W=Math.abs(s/.068-Math.round(s/.068))*.068
      if(T>.052)return 0
      if(T>.048)return 2
      if(T>.044)return 1
      if(T>.04)return 2
      if(T>.035)return 4
      const cut=Math.abs(W+T-.034)
      if(cut<.0032)return 3
      if(cut<.008)return 2
      if(W+T<.0085)return 2
      if((T<.004||W<.004)&&W+T<.02)return 3
      return W+T<.026?1:0
    }
    if(design===1){
      if(arm>.652||y<.948)return 1
      if(arm>.628||y<.961)return 2
      return 0
    }
    // Contrast sleeve binding, two narrow stitched rows.
    if(arm>.233){
      const r=arm-.071*(y-1.421)
      if(r>.323)return 1
      if(r>.315)return 3
      if(r>.308)return 1
    }
    if(y<.951)return 4
    return 0
  }
  for(let j=0;j<id.length;j+=3){
    const a=vertices[id[j]],b=vertices[id[j+1]],c=vertices[id[j+2]]
    const left=Math.max(0,Math.ceil(Math.min(a[0],b[0],c[0])))
    const right=Math.min(size-1,Math.floor(Math.max(a[0],b[0],c[0])))
    const top=Math.max(0,Math.ceil(Math.min(a[1],b[1],c[1])))
    const bottom=Math.min(size-1,Math.floor(Math.max(a[1],b[1],c[1])))
    const dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1]
    const det=dx*ey-dy*ex
    if(Math.abs(det)<1e-8)continue
    for(let v=top;v<=bottom;v++)for(let u=left;u<=right;u++){
      const h=((u-a[0])*ey-(v-a[1])*ex)/det,t=((v-a[1])*dx-(u-a[0])*dy)/det
      if(h<0||t<0||h+t>1)continue
      const sample=i=>a[i]*(1-h-t)+b[i]*h+c[i]*t
      const color=palette[yarn(sample(2),sample(3),sample(4))]
      const index=v*size+u
      filled[index]=1
      for(let i=0;i<3;i++)map[3*index+i]=color[i]
    }
  }
  // Extend stitching under chart margins to avoid white seams at fractional LOD.
  for(let pass=1;pass<=5;pass++){
    for(let v=1;v<size-1;v++)for(let u=1;u<size-1;u++){
      const pix=v*size+u
      if(filled[pix])continue
      for(const q of [pix-1,pix+1,pix-size,pix+size]){
        if(filled[q]!==pass)continue
        for(let k=0;k<3;k++)map[pix*3+k]=map[q*3+k]
        filled[pix]=pass+1
        break
      }
    }
  }
  let random=1103
  for(let j=0;j<filled.length;j++){
    random=Math.imul(random,1664525)+1013904223|0
    const thread=1+(random>>16)*.000002+.018*Math.cos(j*1.48)+.024*Math.sin(Math.floor(j/size)*2.8)
    for(let k=0;k<3;k++){
      const idx=j*3+k
      map[idx]=Math.min(255,Math.round((filled[j]?map[idx]:base[k])*thread))
    }
  }
  const img=await sharp(map,{raw:{width:size,height:size,channels:3}}).jpeg({quality:86,chromaSubsampling:'4:4:4'}).toBuffer()
  const tex=doc.createTexture('Knit_'+design).setMimeType('image/jpeg').setImage(img)
  p.getMaterial().setBaseColorTexture(tex).setBaseColorFactor([1,1,1,1])
}

// Stock body meshes have cut-outs where one specific shoe hides the ankle.
// Build a small tapered bridge inside the existing skin. Following foot and
// calf together keeps the joint covered when the toe pivots during a step.
function ankleLining(p,bones,female){
  const segments=24,stride=segments+1,start=p.getAttribute('POSITION').getCount()
  const rows=[],indices=[],levels=[.042,.058,.075,.096,.114,.132,.156]
  for(const sign of [-1,1]){
    const side=sign<0?'Right':'Left',foot=bones.indexOf(side+'Foot'),leg=bones.indexOf(side+'Leg')
    assert(foot>=0&&leg>=0)
    for(const y of levels){
      const w=smooth(.042,.141,y),t=smooth(.072,.139,y)
      const cx=sign*((female?.102:.130)-.002*t),cz=female?-.023-.008*t:-.04-.006*t
      const rx=(female?.024:.028)+.001*t,rz=(female?.028:.033)+.002*(1-t)
      for(let q=0;q<=segments;q++){
        const angle=q*2*Math.PI/segments,u=Math.sin(angle),v=Math.cos(angle)
        const len=Math.hypot(u/rx,v/rz)
        const i=start+rows.length
        rows.push({
          POSITION:[cx+rx*u,y,cz+rz*v],NORMAL:[u/rx/len,0,v/rz/len],
          TEXCOORD_0:[(female?.556:.155)+.048*q/segments,.966-(y-.042)*.114],
          JOINTS_0:[w<1?foot:0,w>0?leg:0,0,0],WEIGHTS_0:[1-w,w,0,0]
        })
        if(q<segments&&y!==levels.at(-1))indices.push(i,i+1,i+1+stride,i,i+1+stride,i+stride)
      }
    }
  }
  for(const name of p.listSemantics()){
    const a=p.getAttribute(name),src=a.getArray()
    const out=new src.constructor(src.length+rows.length*a.getElementSize())
    out.set(src);a.setArray(out)
    rows.forEach((row,i)=>a.setElement(start+i,row[name]))
  }
  const index=p.getIndices(),source=index.getArray()
  index.setArray(new source.constructor([...source,...indices]))
}

function refit(p,fn){
  const points=p.getAttribute('POSITION')
  for(let i=0;i<points.getCount();i++)points.setElement(i,fn(...points.getElement(i,[])))
}
function pullover(x,y,z){
  const side=Math.abs(x),body=1-smooth(.155,.208,side),waist=1-smooth(1.13,1.38,y)
  const hood=body*smooth(1.30,1.46,y)
  const back=smooth(-.065,-.145,z)*hood
  const top=smooth(1.455,1.51,y)*hood
  const band=1-smooth(.945,1.245,y)
  const cuff=smooth(.188,.30,side)*(1-smooth(.61,.68,side))
  return [x*(1-.119*waist*body-.10*top),
    y+.064*band-.031*top+(1.397-y)*.275*cuff,
    z*(1-.058*waist*body)+.032*band*smooth(0,.11,z)+.048*back+(side*.108-.039-z)*.26*cuff]
}
function cigarette(x,y,z){
  const side=Math.sign(x),cx=side*(.104-.012*smooth(.19,.68,y)),cz=-.037+.035*smooth(.18,.49,y)
  const t=1-smooth(.075,.62,y)
  return [x+.39*t*(cx-x),y+.063*(1-smooth(.015,.49,y)),z+.42*t*(cz-z)]
}
function footwear(p,female){
  // Match the spread and toe-out of the destination's bind pose. Apply the
  // rotation to normals/tangents too, keeping the sole plane on the floor.
  const P=p.getAttribute('POSITION')
  // Decode quantized unit directions before rotating to avoid accumulating
  // quantization drift in the normalized vectors.
  for(const name of ['NORMAL','TANGENT']){
    const a=p.getAttribute(name)
    if(!a)continue
    const rows=new Float32Array(a.getCount()*a.getElementSize())
    for(let i=0;i<a.getCount();i++)rows.set(a.getElement(i,[]),i*a.getElementSize())
    a.setNormalized(false).setArray(rows)
  }
  for(let i=0;i<P.getCount();i++){
    const [x,y,z]=P.getElement(i,[]),s=Math.sign(x)
    const angle=s*(female?-.20:.20),c=Math.cos(angle),t=Math.sin(angle)
    const rotate=(u,v)=>[u*c+v*t,-u*t+v*c]
    const [u,v]=rotate(x-s*(female?.132:.102),z+(female?.044:.016))
    P.setElement(i,[s*(female?.102:.132)+u*(female?.86:1.06),y*(female?.94:1.43),v*(female?.957:1.067)-(female?.016:.044)])
    for(const name of ['NORMAL','TANGENT']){
      const a=p.getAttribute(name)
      if(!a)continue
      const r=a.getElement(i,[])
      ;[r[0],r[2]]=rotate(r[0],r[2])
      const len=Math.hypot(r[0],r[1],r[2])
      for(let k=0;k<3;k++)r[k]/=len
      a.setElement(i,r)
    }
  }
}
export {io,path,node,mesh,prim,joints,label,ankleLining,neckline}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const models={}
  for(const id of ['marta','solomiia','mp03','mp05','denys'])models[id]=await io.read(path(id))
  for(const id of ['marta','denys']){
    const female=id==='marta',doc=await io.read(path(id))
    const owner=node(doc,'AvatarBody'),skin=owner.getSkin(),parent=owner.getParentNode()
    const bodyMaterial=prim(doc,'AvatarBody').getMaterial()
    const baseBones=joints(doc)
    ankleLining(prim(doc,'AvatarBody'),baseBones,female)
    const add=(src,key,slot,look)=>{
      const from=models[src],source=mesh(from,key)
      const unique=key+'_look'+look
      const item=copyToDocument(doc,from,[source]).get(source).setName(unique)
      const next=doc.createNode(unique).setMesh(item).setSkin(skin)
      if(parent)parent.addChild(next)
      else doc.getRoot().listScenes()[0].addChild(next)
      const mapping=joints(from).map(b=>baseBones.indexOf(b))
      assert(mapping.every(i=>i>=0))
      for(const p of item.listPrimitives()){
        const j=p.getAttribute('JOINTS_0')
        j.setArray(j.getArray().map(v=>mapping[v]))
        if(src==='mp05'&&slot!=='shoes')refit(p,(x,y,z)=>[x,y-rise*smooth(.065,.21,y),z])
        if(key==='AvatarBody')p.setMaterial(bodyMaterial)
      }
      label(next,slot,look)
      return item.listPrimitives()[0]
    }
    for(const key of ['AvatarBody','outfit_top',...(female?['Orysa_Jacket']:[])])label(node(doc,key),'top',0)
    for(const slot of ['bottom','shoes'])label(node(doc,'outfit_'+slot),slot,0)
    if(female)neckline(doc,models.solomiia,0,1.46)
    else {neckline(doc,models.mp03,0,1.515);neckline(doc,models.mp05,rise,1.515)}
    for(const look of [1,2]){
      const second=look===2
      const donor=female?'solomiia':second?'mp05':'mp03'
      ankleLining(add(donor,'AvatarBody','top',look),baseBones,female)
      const top=add(donor,'outfit_top','top',look)
      const pants=add(donor,'outfit_bottom','bottom',look)
      const shoes=add(female?(second?'mp05':'denys'):(second?'marta':'mp05'),'outfit_shoes','shoes',look)
      if(female){
        if(!second)refit(pants,(x,y,z)=>[x,y+.027*(1-smooth(.012,.221,y))*smooth(-.077,.043,z),z])
        if(second){
          takeShell(top);refit(top,pullover)
          top.getMaterial().setRoughnessFactor(.84)
          refit(pants,cigarette)
          pants.getMaterial().setBaseColorFactor([.185,.25,.325,1])
          shoes.getMaterial().setBaseColorFactor([.92,.48,.41,1])
        }
      }else{
        refit(top,(x,y,z)=>{const t=1-smooth(1.034,1.16,y);return [x*(1+.035*t),y,z*(1+.054*t)]})
        if(second){
          top.getMaterial().setRoughnessFactor(.85)
          pants.getMaterial().setBaseColorFactor([.97,.93,.84,1])
          shoes.getMaterial().setBaseColorFactor([.54,.37,.227,1])
        }else {
          top.getMaterial().setRoughnessFactor(.84)
        }
      }
      if(!female||second)await knit(doc,top,female?0:look)
      if(female||second)footwear(shoes,female)
      else refit(shoes,(x,y,z)=>[x,y+.022*smooth(.04,.115,y),z])
    }
    const meta=doc.getRoot().getAsset()
    meta.extras={...meta.extras,orysaCloset:1,garmentSources:['marta','solomiia','denys','mp03','mp05']}
    await doc.transform(prune({keepAttributes:true}),dedup({propertyTypes:[PropertyType.TEXTURE]}),unpartition(),sparse({ratio:.48}))
    await io.write(path(id+'-closet'),doc)
    console.log('Finished',id)
  }
}
