// Private GLBs stay on this device. Owner IDs come only from the owner's
// data-scan attribute. Loading the list never reads or decodes the GLBs.
import { inspectAvatar } from './personal-format.js';

const limit=8, maxBytes=8*1024*1024;
function fail(code) {
  throw Object.assign(new Error(code),{code});
}
function checkOwner(owner) {
  if(typeof owner!=='string'||!/^[1-9]\d{0,18}$/.test(owner))fail('invalid');
}
function checkId(id) {
  if(typeof id!=='string'||!/^[a-f0-9]{64}$/.test(id))fail('invalid');
}

function open() {
  if(!globalThis.indexedDB)fail('unavailable');
  return new Promise((resolve,reject)=>{
    const req=indexedDB.open('orysa-personal-avatars',1);
    let blocked=false;
    req.onupgradeneeded=()=>{
      req.result.createObjectStore('shelves');
      req.result.createObjectStore('models');
    };
    req.onblocked=()=>{
      blocked=true;
      reject(Object.assign(new Error('blocked'),{code:'blocked'}));
    };
    req.onerror=()=>reject(req.error);
    req.onsuccess=()=>{
      const db=req.result;
      db.onversionchange=()=>db.close();
      if(blocked)db.close();
      else resolve(db);
    };
  });
}

// Read the current shelf *inside* the write transaction, including for
// removals. Concurrent tabs cannot clobber each other's lists or resurrect a
// missing selection. Only resolve after both the index and bytes commit.
async function access(owner,write,run) {
  checkOwner(owner);
  const db=await open();
  try {
    return await new Promise((resolve,reject)=>{
      const tx=db.transaction(['shelves','models'],write?'readwrite':'readonly');
      const shelves=tx.objectStore('shelves');
      const current=shelves.get(owner);
      let result,failure;
      tx.onabort=()=>reject(failure||tx.error||new Error('aborted'));
      tx.oncomplete=()=>resolve(result);
      current.onsuccess=()=>{
        try {
          const shelf=current.result??{items:[],active:null};
          result=run(shelf,tx.objectStore('models'));
          if(write) {
            if(shelf.items.length)shelves.put(shelf,owner);
            else shelves.delete(owner);
          }
        } catch(e) {
          failure=e;
          tx.abort();
        }
      };
    });
  } finally {db.close();}
}

export function listAvatars(owner) {
  return access(owner,false,shelf=>shelf);
}

export async function readAvatar(owner,id) {
  checkId(id);
  const request=await access(owner,false,(_,models)=>models.get([owner,id]));
  return request.result??null;
}

export async function addAvatars(owner,entries) {
  checkOwner(owner);
  if(!Array.isArray(entries)||!entries.length)fail('invalid');
  if(entries.length>limit)fail('limit');
  if(!globalThis.crypto?.subtle)fail('unavailable');
  // Snapshot before hashing so validation, identity and stored bytes agree.
  // Hashing happens outside the IDB transaction to avoid auto-commit.
  const pending=entries.map(entry=>{
    const raw=entry?.buffer;
    if(!(raw instanceof ArrayBuffer)||!raw.byteLength)fail('invalid');
    if(raw.byteLength>maxBytes)fail('size');
    const buffer=raw.slice(0);
    const name=typeof entry.name==='string'?entry.name.trim():'';
    if(!name||name.length>80||/[<>\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(name))fail('invalid');
    try {inspectAvatar(buffer);} catch {fail('invalid');}
    return {name,buffer};
  });
  const ids=await Promise.all(pending.map(async ({buffer})=>{
    const digest=await crypto.subtle.digest('SHA-256',buffer);
    return Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
  }));
  return access(owner,true,({items},models)=>{
    pending.forEach(({name,buffer},i)=>{
      const id=ids[i];
      if(items.some(item=>item.id===id))return;
      if(items.length>=limit)fail('limit');
      models.put(buffer,[owner,id]);
      items.push({id,name});
    });
    return ids;
  });
}

export async function setActive(owner,config) {
  let active=null;
  if(config!==null) {
    const {id,frame,angle,light,scene,motion}=config??{};
    checkId(id);
    if(![frame,light,scene].every(n=>[0,1,2].includes(n))||
       !Number.isInteger(angle)||Math.abs(angle)>180||![0,2].includes(motion))fail('invalid');
    active={id,frame,angle,light,scene,motion};
  }
  return access(owner,true,shelf=>{
    if(active&&!shelf.items.some(item=>item.id===active.id))fail('missing');
    shelf.active=active;
  });
}

export async function removeAvatar(owner,id) {
  checkId(id);
  return access(owner,true,(shelf,models)=>{
    models.delete([owner,id]);
    shelf.items=shelf.items.filter(item=>item.id!==id);
    if(shelf.active?.id===id)shelf.active=null;
  });
}
