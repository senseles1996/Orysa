import fs from 'node:fs';
import path from 'node:path';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
await MeshoptDecoder.ready;
const [src,dst,...names]=process.argv.slice(2);
fs.mkdirSync(dst,{recursive:true});
for(const name of names){
 const f=fs.readFileSync(path.join(src,name+'.glb')),n=f.readUInt32LE(12),j=JSON.parse(f.subarray(20,20+n)),bin=f.subarray(28+n);let chunks=[],offset=0;
 for(const v of j.bufferViews){const m=v.extensions?.EXT_meshopt_compression;let b;if(m){b=Buffer.alloc(m.count*m.byteStride);MeshoptDecoder.decodeGltfBuffer(b,m.count,m.byteStride,bin.subarray(m.byteOffset??0,(m.byteOffset??0)+m.byteLength),m.mode,m.filter??'NONE');}else b=bin.subarray(v.byteOffset??0,(v.byteOffset??0)+v.byteLength);
 const pad=(4-offset%4)%4;if(pad){chunks.push(Buffer.alloc(pad));offset+=pad;}v.buffer=0;v.byteOffset=offset;delete v.extensions;chunks.push(b);offset+=b.length;}
 if(offset%4){chunks.push(Buffer.alloc(4-offset%4));offset+=4-offset%4;}j.buffers=[{byteLength:offset}];j.extensionsUsed=j.extensionsUsed?.filter(x=>x!=='EXT_meshopt_compression');j.extensionsRequired=j.extensionsRequired?.filter(x=>x!=='EXT_meshopt_compression');if(!j.extensionsRequired?.length)delete j.extensionsRequired;
 let json=Buffer.from(JSON.stringify(j));if(json.length%4)json=Buffer.concat([json,Buffer.alloc(4-json.length%4,32)]);
 const h=Buffer.alloc(20),bh=Buffer.alloc(8);h.writeUInt32LE(0x46546c67,0);h.writeUInt32LE(2,4);h.writeUInt32LE(28+json.length+offset,8);h.writeUInt32LE(json.length,12);h.writeUInt32LE(0x4e4f534a,16);bh.writeUInt32LE(offset,0);bh.writeUInt32LE(0x004e4942,4);
 fs.writeFileSync(path.join(dst,name+'.glb'),Buffer.concat([h,json,bh,...chunks]));
}
