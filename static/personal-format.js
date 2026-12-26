// Local studio avatars use a narrow GLB 2.0 subset: one rig in bind space,
// indexed triangles, opaque RGB or embedded JPEG, optional rotation tracks.
// This reader never resolves URLs, invokes extensions or loads external files.
function check(ok) {
  if (!ok) throw Error('Unsupported avatar');
}
function list(value,limit) {
  check(Array.isArray(value) && value.length<=limit);
  return value;
}
function at(array,id) {
  check(Number.isInteger(id) && id>=0 && id<array.length);
  return array[id];
}
function unit(values,n) {
  for(let i=0;i<values.length;i+=n) {
    let length=0;
    for(let j=i;j<i+n;j++)length+=values[j]*values[j];
    check(Math.abs(length-1)<.001);
  }
}
const gamma=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;

// Count decoded pixels before creating any Image or blob URLs. Accept the
// studio's 8-bit baseline JPEG only, including a single frame and scan.
function jpeg(bytes) {
  const word=i=>bytes[i]*256+bytes[i+1];
  check(word(0)===0xffd8 && word(bytes.length-2)===0xffd9);
  let size=null;
  for(let p=2;p<bytes.length;) {
    const marker=bytes[p+1], length=word(p+2);
    check(bytes[p]===255 && length>=2 && p+2+length<=bytes.length);
    if(marker===0xc0) {
      const h=word(p+5),w=word(p+7);
      check(!size && length===17 && bytes[p+4]===8 && bytes[p+9]===3);
      check(w>0 && h>0 && w<=2048 && h<=2048);
      size={bytes,w,h};
    } else if(marker===0xda) {
      check(size && length===12 && bytes[p+4]===3);
      for(let i=p+2+length;i<bytes.length-2;i++) {
        if(bytes[i]===255)check(bytes[++i]===0);
      }
      return size;
    } else check([0xdb,0xc4,0xe0].includes(marker));
    p+=length+2;
  }
  throw Error('Missing JPEG scan');
}

function readRig(doc,attr) {
  const [skin]=list(doc.skins,1), count=list(skin.joints,62).length;
  check(count>0 && skin.skeleton===0 && list(doc.nodes,count+1).length===count+1);
  const [scene]=list(doc.scenes,1);
  check((doc.scene??0)===0 && list(scene.nodes,2).length===2 && scene.nodes.includes(0) && scene.nodes.includes(count));
  const mesh=doc.nodes[count];
  check(mesh.mesh===0 && mesh.skin===0 && !mesh.matrix && !mesh.scale && !mesh.rotation && !mesh.translation && !mesh.children);
  const inverse=attr(skin.inverseBindMatrices,'MAT4',count);
  const parents=new Int16Array(count).fill(-1);
  const translations=new Float32Array(count*3), rotations=new Float32Array(count*4);
  for(let i=0;i<count;i++) {
    const n=doc.nodes[i];
    check(skin.joints[i]===i && (i===0 || parents[i]>=0));
    check(!n.matrix && !n.scale && n.mesh===undefined && n.skin===undefined);
    for(const c of list(n.children??[],count)) {
      check(Number.isInteger(c) && c>i && c<count && parents[c]===-1);
      parents[c]=i;
    }
    const t=list(n.translation??[0,0,0],3), r=list(n.rotation??[0,0,0,1],4);
    check(t.length===3 && t.every(x=>Number.isFinite(x) && Math.abs(x)<=4));
    check(r.length===4 && r.every(Number.isFinite));
    translations.set(t,3*i);rotations.set(r,4*i);
  }
  unit(rotations,4);
  const tracks=[];
  let duration=0;
  const [clip]=list(doc.animations??[],1);
  if(clip) {
    const samplers=list(clip.samplers,count);
    for(const channel of list(clip.channels,count)) {
      const {node:joint,path}=channel.target;
      const sampler=at(samplers,channel.sampler);
      check(path==='rotation' && Number.isInteger(joint) && joint>=0 && joint<count);
      check(!tracks.some(t=>t.joint===joint) && (sampler.interpolation??'LINEAR')==='LINEAR');
      const times=attr(sampler.input,'SCALAR');
      check(times.length>=2 && times.length<=256 && times[0]===0);
      for(let j=1;j<times.length;j++)check(times[j]>times[j-1]);
      duration ||= times[times.length-1];
      check(duration===times[times.length-1]);
      const values=attr(sampler.output,'VEC4',times.length);
      unit(values,4);
      tracks.push({joint,times,rotations:values});
    }
  }
  const names=skin.joints.map(i=>typeof doc.nodes[i].name==='string'?doc.nodes[i].name.slice(0,48):'');
  return {parents,translations,rotations,inverse,tracks,duration,names};
}

function parse(buffer) {
  check(buffer instanceof ArrayBuffer && buffer.byteLength>=28 && buffer.byteLength<=8*1024*1024);
  const header=new DataView(buffer), u32=i=>header.getUint32(i,true);
  check(u32(0)===0x46546c67 && u32(4)===2 && u32(8)===buffer.byteLength);
  const size=u32(12), start=28+size;
  check(size%4===0 && size<=131072 && start<buffer.byteLength && u32(16)===0x4e4f534a);
  const length=u32(start-8);
  check(length%4===0 && start+length===buffer.byteLength && u32(start-4)===0x004e4942);
  const doc=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array(buffer,20,size)));
  const [bin]=list(doc.buffers,1);
  check(doc.asset.version==='2.0' && !doc.extensionsRequired && !doc.extensionsUsed);
  check(bin.byteLength===length && bin.uri===undefined);
  const views=list(doc.bufferViews,256),accessors=list(doc.accessors,256);
  for(const v of views) {
    const offset=v.byteOffset??0;
    check(v.buffer===0 && !v.byteStride && !v.extensions && Number.isInteger(offset) && offset>=0 && offset%4===0);
    check(Number.isInteger(v.byteLength) && v.byteLength>0 && v.byteLength<=length-offset);
  }
  function view(id,C) {
    const v=at(views,id);
    check(v.byteLength%C.BYTES_PER_ELEMENT===0);
    return new C(buffer,start+(v.byteOffset??0),v.byteLength/C.BYTES_PER_ELEMENT);
  }
  function attr(id,type,count,component=5126) {
    const a=at(accessors,id);
    check(a.type===type && a.componentType===component && !a.sparse && !a.normalized && !a.byteOffset);
    const limit=type==='SCALAR'?(component===5123?750000:256):65535;
    check(Number.isInteger(a.count) && a.count>0 && a.count<=limit && (count==null || count===a.count));
    const values=view(a.bufferView,component===5126?Float32Array:component===5123?Uint16Array:Uint8Array);
    const stride={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[type];
    check(a.count===values.length/stride);
    if(component===5126) {
      for(let i=0;i<values.length;i++)check(Math.abs(values[i])<=64);
    }
    return values;
  }
  const rig=readRig(doc,attr);
  const textures=list(doc.textures??[],12);
  let pixels=0;
  const images=list(doc.images??[],12).map(entry=>{
    check(entry.mimeType==='image/jpeg' && entry.uri===undefined);
    const image=jpeg(view(entry.bufferView,Uint8Array));
    pixels+=image.w*image.h;
    check(pixels<=10*1024*1024);
    return image;
  });
  const [mesh]=list(doc.meshes,1),materials=list(doc.materials,20);
  const parts=[],lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  let vertices=0,indices=0,edgeBudget=0;
  for(const p of list(mesh.primitives,20)) {
    check((p.mode??4)===4 && !p.extensions && !p.targets);
    const a=p.attributes, xyz=attr(a.POSITION,'VEC3'), count=xyz.length/3;
    const index=attr(p.indices,'SCALAR',null,5123);
    vertices+=count;indices+=index.length;
    check(vertices<=130000 && index.length%3===0 && indices<=750000);
    // Bound overdraw from repeated full-body triangles, even for tiny files.
    for(let i=0;i<index.length;i++) {
      check(index[i]<count);
      const j=3*index[i],k=3*index[i%3===2?i-2:i+1];
      edgeBudget+=(xyz[j]-xyz[k])**2+(xyz[j+1]-xyz[k+1])**2+(xyz[j+2]-xyz[k+2])**2;
    }
    for(let i=0;i<xyz.length;i++) {
      const axis=i%3;
      lo[axis]=Math.min(lo[axis],xyz[i]);hi[axis]=Math.max(hi[axis],xyz[i]);
    }
    const norm=attr(a.NORMAL,'VEC3',count);
    unit(norm,3);
    const weights=attr(a.WEIGHTS_0,'VEC4',count),joints=attr(a.JOINTS_0,'VEC4',count,5121);
    for(let i=0;i<weights.length;i++)check(joints[i]<rig.parents.length && weights[i]>=0 && weights[i]<=1);
    for(let i=0;i<weights.length;i+=4)check(Math.abs(weights[i]+weights[i+1]+weights[i+2]+weights[i+3]-1)<.001);
    const mat=at(materials,p.material),pbr=mat.pbrMetallicRoughness;
    check((mat.alphaMode??'OPAQUE')==='OPAQUE' && !pbr.baseColorFactor);
    const tex=pbr.baseColorTexture;
    let image=null,uv=null,colors=null;
    if(tex) {
      check(!tex.texCoord && a.COLOR_0===undefined);
      image=at(images,at(textures,tex.index).source);
      // The software path makes a pixel buffer per primitive.
      check(!parts.some(part=>part.image===image));
      uv=attr(a.TEXCOORD_0,'VEC2',count);
      for(let i=0;i<uv.length;i++)check(uv[i]>=0 && uv[i]<=1);
    } else {
      colors=attr(a.COLOR_0,'VEC3',count).map(x=>{check(x>=0 && x<=1);return gamma(x);});
    }
    const tag=typeof mat.name==='string'?mat.name.slice(0,48):'';
    parts.push({xyz,norm,index,image,uv,colors,weights,joints,tag});
  }
  const height=hi[1]-lo[1],width=hi[0]-lo[0];
  check(height>=.5 && height<=3 && width>0 && width<=height*1.5 && hi[2]-lo[2]<=height);
  check(edgeBudget<=40*height*height);
  const name=typeof mesh.name==='string'?Array.from(mesh.name.replace(/[^\p{L}\p{N} ._’-]/gu,'').trim()).slice(0,32).join(''):'';
  return {name:name||'Avatar',parts,images,rig,lo,hi,height,width};
}

export function inspectAvatar(buffer) {
  return {name:parse(buffer).name};
}

export async function decodeAvatar(buffer) {
  const {images,...model}=parse(buffer);
  for(const source of images) {
    const url=URL.createObjectURL(new Blob([source.bytes],{type:'image/jpeg'}));
    try {
      const image=new Image();
      image.src=url;
      await image.decode();
      check(image.naturalWidth===source.w && image.naturalHeight===source.h);
      for(const part of model.parts)if(part.image===source)part.image=image;
    } finally { URL.revokeObjectURL(url); }
  }
  const {parts,lo,hi,height}=model, mx=(lo[0]+hi[0])/2;
  function center(a,b,side=0) {
    let x0=Infinity,x1=-Infinity,z0=Infinity,z1=-Infinity;
    for(const {xyz} of parts)for(let j=0;j<xyz.length;j+=3) {
      const y=(xyz[j+1]-lo[1])/height;
      if(y<a || y>b || (xyz[j]-mx)*side<0)continue;
      x0=Math.min(x0,xyz[j]);x1=Math.max(x1,xyz[j]);z0=Math.min(z0,xyz[j+2]);z1=Math.max(z1,xyz[j+2]);
    }
    return Number.isFinite(z0)?[(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0]:[mx,(hi[2]+lo[2])/2,0,0];
  }
  return {...model,pads:[center(0,.022,-1),center(0,.022,1)],center:center(.34,.74),head:center(.876,.96)};
}
