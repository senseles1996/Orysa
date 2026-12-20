// Device storage only. The account adapter handles explicit sync separately.
// Reading this shelf never reads or decodes model bytes.
import { cleanFit } from './personal-fit.js?v=1';
import { inspectAvatar } from './personal-format.js?v=2';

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
            if(shelf.items.length||shelf.preference)shelves.put(shelf,owner);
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

// Copy just the bounded samples before opening IndexedDB. Reading each
// index also rejects sparse tracks that Array.prototype.every would skip.
function samples(track,count,low) {
  if(!Array.isArray(track)||track.length!==count)fail('invalid');
  const copy=[];
  for(let i=0;i<count;i++) {
    const n=track[i];
    if(!Number.isInteger(n)||n<low||n>100)fail('invalid');
    copy.push(n);
  }
  return copy;
}

// A wardrobe fit is an edit of a specific saved person or pair. Compare
// that snapshot in the same transaction as the write, even across tabs.
export const selectionKey=value=>value==null?'':JSON.stringify(value,(_key,v)=>
  v && typeof v==='object' && !Array.isArray(v)
    ?Object.fromEntries(Object.keys(v).sort().map(key=>[key,v[key]])):v);
export function selection(config) {
  let active=null;
  if(config!==null) {
    const {id,partner,frame,angle,light,scene,motion,look,partnerLook}=config??{};
    checkId(id);
    if(![frame,light,scene].every(n=>[0,1,2].includes(n))||
       !Number.isInteger(angle)||Math.abs(angle)>180||
       !Number.isInteger(motion)||motion<0||motion>13)fail('invalid');
    active={id,frame,angle,light,scene,motion};
    if(partner!=null&&partner!=='') {
      checkId(partner);
      if(partner===id)fail('invalid');
      active.partner=partner;
    }
    if(look!==undefined) {
      if(![0,1,2,3].includes(look))fail('invalid');
      active.look=look;
    }
    if(partnerLook!==undefined) {
      if(!active.partner||![0,1,2,3].includes(partnerLook))fail('invalid');
      active.partnerLook=partnerLook;
    }
    for(const key of ['fit','partnerFit']) {
      if(config[key]===undefined)continue;
      const fit=cleanFit(config[key]),count=Object.keys(fit).length;
      if(!count||count!==Object.keys(config[key]).length||key==='partnerFit'&&!active.partner)fail('invalid');
      active[key]=fit;
    }
    if(motion===5) {
      active.gesture=samples(config.gesture,96,-100);
      if(config.emotes!==undefined)active.emotes=samples(config.emotes,144,0);
    }
  }
  return active;
}

// A device may hide its account view without deleting the account model.
// Compare both the old pin and this preference inside the same transaction.
export async function setActive(owner,config,previous,preference,before) {
  const expected=previous===undefined?undefined:selectionKey(previous);
  const active=selection(config);
  if(preference!==undefined&&!['follow','hidden'].includes(preference))fail('invalid');
  return access(owner,true,shelf=>{
    if(before!==undefined && before!==(shelf.preference||''))fail('stale');
    if(expected!==undefined && selectionKey(shelf.active)!==expected)fail('stale');
    const owns=id=>shelf.items.some(item=>item.id===id);
    if(active&&(!owns(active.id)||(active.partner&&!owns(active.partner))))fail('missing');
    shelf.active=active;
    if(preference)shelf.preference=preference;
    else delete shelf.preference;
  });
}

export async function removeAvatar(owner,id) {
  checkId(id);
  return access(owner,true,(shelf,models)=>{
    models.delete([owner,id]);
    shelf.items=shelf.items.filter(item=>item.id!==id);
    if(shelf.active?.id===id||shelf.active?.partner===id)shelf.active=null;
  });
}
