// Import individual GLBs or the mobile models in a studio export. Only read
// the directory and selected entries. No extraction, URLs or archive scripts.
import { inspectAvatar } from './personal-format.js?v=2';

const maxModels=8, maxBytes=8*1024*1024;
function fail(code='invalid') {
  throw Object.assign(new Error(code),{code});
}
function size(n,max=maxBytes) {
  if(!Number.isInteger(n)||n<1||n>max)fail('size');
}
function view(bytes) {
  const data=new DataView(bytes);
  return {u16:i=>data.getUint16(i,true),u32:i=>data.getUint32(i,true)};
}
function avatar(buffer) {
  size(buffer.byteLength);
  try {return {name:inspectAvatar(buffer).name,buffer};}
  catch {fail();}
}

const table=Uint32Array.from({length:256},(_,n)=>{
  for(let i=0;i<8;i++)n=(n>>>1)^((n&1)?0xedb88320:0);
  return n;
});
function crc32(bytes) {
  let n=0xffffffff;
  for(let i=0;i<bytes.length;i++)n=table[(n^bytes[i])&255]^(n>>>8);
  return (n^0xffffffff)>>>0;
}

async function inflate(bytes,length) {
  let decoder;
  try {decoder=new DecompressionStream('deflate-raw');}
  catch {fail('unsupported');}
  // Split the input too. A decoder can emit a large output for one chunk
  // before its consumer has a chance to check the declared size.
  let offset=0;
  const source=new ReadableStream({
    pull(controller) {
      if(offset===bytes.length)return controller.close();
      const part=bytes.subarray(offset,offset+2048);
      offset+=part.length;
      controller.enqueue(part);
    }
  });
  const reader=source.pipeThrough(decoder).getReader();
  const output=new Uint8Array(length);
  let pos=0;
  for(;;) {
    const {value,done}=await reader.read();
    if(done)break;
    if(pos+value.length>length) {
      await reader.cancel();
      fail();
    }
    output.set(value,pos);
    pos+=value.length;
  }
  if(pos!==length)fail();
  return output;
}

// The studio exports a single-volume ZIP with no archive comment, data
// descriptors or ZIP64. Reject unfamiliar layouts instead of guessing.
async function mobileModels(file) {
  size(file.size,64*1024*1024);
  const end=view(await file.slice(-22).arrayBuffer());
  const count=end.u16(10), start=end.u32(16), length=end.u32(12);
  if(end.u32(0)!==0x06054b50||end.u32(4)||end.u16(8)!==count||end.u16(20)||
     count>64||length>65536||start+length!==file.size-22)fail();
  const directory=await file.slice(start,start+length).arrayBuffer();
  const {u16,u32}=view(directory), decode=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
  const selected=[], offsets=[];
  let p=0;
  for(let i=0;i<count;i++) {
    if(p+46>length||u32(p)!==0x02014b50||u16(p+34))fail();
    const n=u16(p+28), offset=u32(p+42);
    const next=p+46+n+u16(p+30)+u16(p+32);
    if(next>length||offset+30+n>start)fail();
    offsets.push(offset);
    const path=decode.decode(new Uint8Array(directory,p+46,n));
    if(/^Mobile\/[^/\\:\x00-\x1f]{1,128}\.glb$/i.test(path)) {
      if(selected.length===maxModels)fail('limit');
      const flags=u16(p+8), method=u16(p+10), packed=u32(p+20), bytes=u32(p+24);
      if((flags&~0x806)||![0,8].includes(method))fail('unsupported');
      size(bytes);
      size(packed,maxBytes+65536);
      if(method===0&&bytes!==packed)fail();
      selected.push({offset,n,path,flags,method,packed,bytes,crc:u32(p+16)});
    }
    p=next;
  }
  if(p!==length||!selected.length||new Set(offsets).size!==count)fail();
  const result=[];
  for(const {offset,n,path,flags,method,packed,bytes,crc} of selected) {
    const header=await file.slice(offset,offset+30+n).arrayBuffer();
    const h=view(header), data=offset+30+n+h.u16(28);
    const next=Math.min(start,...offsets.filter(v=>v>offset));
    if(h.u32(0)!==0x04034b50||h.u16(6)!==flags||h.u16(8)!==method||h.u32(14)!==crc||
       h.u32(18)!==packed||h.u32(22)!==bytes||h.u16(26)!==n||data+packed>next||
       decode.decode(new Uint8Array(header,30,n))!==path)fail();
    const raw=new Uint8Array(await file.slice(data,data+packed).arrayBuffer());
    const out=method===8?await inflate(raw,bytes):raw;
    if(crc32(out)!==crc)fail();
    result.push(avatar(out.buffer));
  }
  return result;
}

export async function readAvatars(files) {
  if(!files.length)fail();
  if(files.length>maxModels)fail('limit');
  if(files.length===1&&/\.zip$/i.test(files[0].name)) {
    try {return await mobileModels(files[0]);}
    catch(e) {
      if(['size','unsupported','limit'].includes(e.code))throw e;
      fail();
    }
  }
  for(const file of files) {
    if(!/\.glb$/i.test(file.name))fail();
    size(file.size);
  }
  const result=[];
  for(const file of files)result.push(avatar(await file.arrayBuffer()));
  return result;
}
