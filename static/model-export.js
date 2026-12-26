// Extract just one character from a local, versioned Orysa GLB sheet.
// Use the original skeleton and animation channels, not the live deformed pose.
export async function exportModel({sheet,number,positions,colors,animation,atlas}) {
  const response=await fetch(sheet);
  if(!response.ok) throw Error('Model unavailable');
  const bytes=await response.arrayBuffer();
  const header=new DataView(bytes);
  const len=header.getUint32(12,true);
  const source=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,len)));
  const start=28+len;
  const originalRoot=source.nodes.findIndex(n=>n.name==='Cast'+number);
  const root=source.nodes[originalRoot];
  const meshNode=root.children.find(n=>source.nodes[n].mesh!=null);
  const model=source.nodes[meshNode];
  const skin=source.skins[model.skin];
  const mesh=source.meshes[model.mesh];
  const primitive=mesh.primitives[0];
  const material=source.materials[primitive.material];
  const tex=material.pbrMetallicRoughness.baseColorTexture;
  const texture=source.textures[tex.index];
  const image=source.images[texture.source];
  const index=[originalRoot,meshNode,...skin.joints];
  const mapNode=id=>{
    const n=index.indexOf(id);
    if(n<0) throw Error('Cross-rig reference');
    return n;
  };
  const nodes=index.map(i=>{
    const original=source.nodes[i];
    const node={...original};
    if(node.children) node.children=node.children.map(mapNode);
    if(i===meshNode) node.mesh=node.skin=0;
    return node;
  });
  const chunks=[],accessors=[],bufferViews=[],seen=new Map();
  let size=0;
  function append(data) {
    const align=(4-size%4)%4;
    if(align){chunks.push(new Uint8Array(align));size+=align;}
    const view={buffer:0,byteOffset:size,byteLength:data.byteLength};
    chunks.push(data);
    size+=data.byteLength;
    return bufferViews.push(view)-1;
  }
  function copyView(id){
    const v=source.bufferViews[id];
    if(v.byteStride) throw Error('Unexpected interleaved Orysa sheet');
    return append(new Uint8Array(bytes,start+(v.byteOffset||0),v.byteLength));
  }
  function copy(id){
    if(seen.has(id))return seen.get(id);
    const a=source.accessors[id];
    const out=accessors.push({...a,bufferView:copyView(a.bufferView)})-1;
    seen.set(id,out);return out;
  }
  const base=source.accessors[primitive.attributes.POSITION];
  if(base.count*3!==positions.length || colors.length!==positions.length) throw Error('Wrong mesh');
  const min=[Infinity,Infinity,Infinity],max=min.map(()=>-Infinity);
  for(let i=0;i<positions.length;i++) {
    const k=i%3;
    min[k]=Math.min(min[k],positions[i]);max[k]=Math.max(max[k],positions[i]);
  }
  const attributes={};
  for(const [key,id] of Object.entries(primitive.attributes)) {
    attributes[key]=key==='POSITION'?accessors.push({...base,bufferView:append(positions),min,max})-1:copy(id);
  }
  // Vertex attributes must begin on a four-byte boundary, including RGB dyes.
  const rgba=new Uint8Array(base.count*4);
  for(let i=0,j=0;i<colors.length;i+=3,j+=4){
    rgba[j]=colors[i];rgba[j+1]=colors[i+1];rgba[j+2]=colors[i+2];rgba[j+3]=255;
  }
  attributes.COLOR_0=accessors.push({bufferView:append(rgba),type:'VEC4',normalized:true,
                                  componentType:5121,count:base.count})-1;
  const animations=source.animations.filter(a=>['Idle'+number,'Stride'+number].includes(a.name));
  for(const anim of animations) {
    for(const c of anim.channels)c.target.node=mapNode(c.target.node);
    for(const s of anim.samplers){s.input=copy(s.input);s.output=copy(s.output);}
  }
  if(animations.length!==2)throw Error('Missing animation');
  if(animation) {
    const {times,tracks,name}=animation;
    const idle=animations.find(a=>a.name==='Idle'+number);
    const count=times.length;
    const input=accessors.push({bufferView:append(times),type:'SCALAR',componentType:5126,
      count,min:[0],max:[times[count-1]]})-1;
    const samplers=idle.samplers.slice();
    for(const [joint,values] of Object.entries(tracks)) {
      const channel=idle.channels.find(c=>c.target.path==='rotation'&&nodes[c.target.node].name===joint);
      if(!channel||values.length!==count*4)throw Error('Invalid gesture track');
      const output=accessors.push({bufferView:append(values),type:'VEC4',componentType:5126,count})-1;
      samplers[channel.sampler]={input,output,interpolation:'LINEAR'};
    }
    animations.push({name,channels:idle.channels,samplers});
  }
  const indexRef=copy(primitive.indices);
  const bindRef=copy(skin.inverseBindMatrices);
  if(atlas) {
    const jpeg=await new Promise(resolve=>atlas.toBlob(resolve,'image/jpeg',.955));
    if(!jpeg)throw Error('Texture export failed');
    image.mimeType=jpeg.type;
    image.bufferView=append(new Uint8Array(await jpeg.arrayBuffer()));
  } else image.bufferView=copyView(image.bufferView);
  tex.index=0;
  const sampler=source.samplers[texture.sampler];
  const scale=[1.71,1.648,1.843,1.783,1.733,1.64,1.80][number-8] ?? (number===3?1.87:1.78);
  nodes[0].scale=[scale,scale,scale];
  const doc={asset:{...source.asset,generator:'Orysa Studio'},scene:0,scenes:[{nodes:[0]}],
    nodes,animations,accessors,bufferViews,buffers:[{byteLength:size}],
    meshes:[{name:mesh.name,primitives:[{...primitive,indices:indexRef,material:0,attributes}]}],
    skins:[{...skin,skeleton:mapNode(skin.skeleton),joints:skin.joints.map(mapNode),inverseBindMatrices:bindRef}],
    materials:[material],textures:[{source:0,sampler:0}],samplers:[sampler],images:[image]};
  const json=new TextEncoder().encode(JSON.stringify(doc));
  const pad=new Uint8Array((4-json.length%4)%4).fill(32);
  const end=new Uint8Array((4-size%4)%4);
  const total=28+json.length+pad.length+size+end.length;
  return new Blob([new Uint32Array([0x46546c67,2,total,json.length+pad.length,0x4e4f534a]),json,pad,
    new Uint32Array([size+end.length,0x004e4942]),...chunks,end],{type:'model/gltf-binary'});
}
