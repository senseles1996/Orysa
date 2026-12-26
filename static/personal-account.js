// One owner-only account view, alongside the existing offline collection.
// Remote bytes are lazy, shared by the live canvases for this page only.
// Merely visiting a profile must never upload any local file or recording.
import * as local from './personal-store.js?v=7';
import {inspectAvatar} from './personal-format.js?v=2';
export {addAvatars,removeAvatar} from './personal-store.js?v=7';

const sessions=new Map();
const csrf=()=>globalThis.document?.querySelector('meta[name="csrf-token"]')?.content;
function fail(code){throw Object.assign(new Error(code),{code});}
function session(owner) {
  if(typeof owner!=='string'||!/^[1-9]\d{0,18}$/.test(owner))fail('invalid');
  if(!sessions.has(owner))sessions.set(owner,{});
  return sessions.get(owner);
}
async function request(owner,path='',revision,config,body) {
  const token=csrf();
  if(!token)fail('session');
  const write=revision!==undefined&&path!=='/file';
  const headers={'X-Avatar-Owner':owner,'Accept':path==='/file'?'model/gltf-binary':'application/json'};
  if(revision!==undefined)headers['X-Avatar-Revision']=revision||'none';
  if(write)headers['X-CSRF-Token']=token;
  if(config)headers['X-Avatar-Config']=encodeURIComponent(JSON.stringify(config));
  if(body)headers['Content-Type']='model/gltf-binary';
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),revision===undefined?3800:60000);
  try {
    const res=await fetch('/api/personal-avatar'+path,{
      method:write?'POST':'GET',headers,body,credentials:'same-origin',mode:'same-origin',
      redirect:'error',cache:'no-store',signal:controller.signal
    });
    if(!res.ok)fail(({401:'session',403:'session',409:'stale',413:'size',429:'rate',507:'space'})[res.status]||'sync');
    if(path==='/file') {
      if(!res.headers.get('Content-Type')?.startsWith('model/gltf-binary')||
         Number(res.headers.get('Content-Length'))>8388608)fail('sync');
      const buffer=await res.arrayBuffer();
      if(!buffer.byteLength||buffer.byteLength>8388608)fail('sync');
      return buffer;
    }
    const data=await res.json();
    if(data.owner!==owner)fail('session');
    if(data.active===null && data.revision==='')return data;
    if(!data.active||!/^[0-9a-f]{32}$/.test(data.revision)||typeof data.name!=='string'||
       data.active.partner||data.active.motion===5)fail('sync');
    data.active=local.selection(data.active);
    return data;
  } catch(error) {
    if(typeof error.code==='string')throw error;
    fail('sync');
  } finally {clearTimeout(timer);}
}

function account(owner) {
  const state=session(owner);
  if(!csrf())return null;
  if(state.meta)return state.meta;
  // The profile, wardrobe and editor may all mount in the same frame.
  state.pending??=request(owner).then(meta=>state.meta=meta).catch(()=>null)
    .finally(()=>{state.pending=null;});
  return state.pending;
}

export async function listAvatars(owner) {
  const [shelf,meta]=await Promise.all([local.listAvatars(owner),account(owner)]);
  const active=meta?.active;
  const following=!!active && (shelf.preference==='follow'||(!shelf.active&&shelf.preference!=='hidden'));
  const items=shelf.items.slice();
  if(active&&!items.some(item=>item.id===active.id))items.push({id:active.id,name:meta.name,remote:true});
  return {items,active:following?structuredClone(active):shelf.active,account:meta,following};
}

export async function readAvatar(owner,id) {
  const own=await local.readAvatar(owner,id);
  if(own)return own;
  const meta=await account(owner);
  if(meta?.active?.id!==id)return null;
  const state=session(owner);
  if(!state.bytes) {
    state.bytes=request(owner,'/file',meta.revision).then(async buffer=>{
      const hash=await crypto.subtle.digest('SHA-256',buffer);
      const digest=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
      if(digest!==id)fail('sync');
      inspectAvatar(buffer);
      return buffer;
    });
  }
  const pending=state.bytes;
  try {
    const buffer=await pending;
    if(state.meta?.active?.id!==id)fail('stale');
    return buffer.slice(0);
  } catch(error) {
    if(pending===state.bytes)state.bytes=null;
    throw error;
  }
}

async function check(owner,previous,revision) {
  const state=session(owner), shelf=await local.listAvatars(owner),meta=state.meta;
  if(revision!==undefined&&meta?.revision!==revision)fail('stale');
  const active=meta?.active && (shelf.preference==='follow'||(!shelf.active&&shelf.preference!=='hidden'))
    ?meta.active:shelf.active;
  if(previous!==undefined&&local.selectionKey(previous)!==local.selectionKey(active))fail('stale');
  return shelf;
}

// Only this explicit command can POST a model. Re-saving the same model is
// a small revision-checked update, even from a device with no local copy.
export async function syncAvatar(owner,draft,previous,revision) {
  const active=local.selection(draft);
  if(!active||active.partner||active.motion===5)fail('invalid');
  const state=session(owner);
  const shelf=await check(owner,previous,revision);
  const meta=state.meta;
  if(!meta||meta.revision!==revision)fail('sync');
  const same=meta.active?.id===active.id;
  const item=shelf.items.find(i=>i.id===active.id);
  const name=same?meta.name:item?.name;
  const body=same?undefined:await local.readAvatar(owner,active.id);
  if(!same&&(!name||!body))fail('missing');
  const next=await request(owner,same?'/view':'',revision,{name,active},body);
  if(next.active?.id!==active.id)fail('sync');
  state.meta=next;
  if(!same)state.bytes=null;
  // Keep the offline fallback only where the owner already had this GLB.
  await local.setActive(owner,item?active:null,shelf.active,'follow',shelf.preference||'');
  return next;
}

export async function clearAccount(owner,revision) {
  const state=session(owner);
  if(!revision||state.meta?.revision!==revision)fail('stale');
  const next=await request(owner,'/clear',revision);
  if(next.active)fail('sync');
  state.meta=next;
  state.bytes=null;
}

// Wardrobe saves follow the opted-in single model. Private duos and motion
// samples never go to the server, even if one model is already synced.
export async function setActive(owner,draft,previous) {
  const active=local.selection(draft);
  const shelf=await check(owner,previous);
  const meta=session(owner).meta;
  if(active && !active.partner && active.motion!==5 && meta?.active?.id===active.id &&
      (shelf.preference==='follow'||!shelf.active)) {
    await syncAvatar(owner,active,previous,meta.revision);
    return true;
  }
  if(meta?.active && active && [active.id,active.partner].includes(meta.active.id) &&
     !shelf.items.some(item=>item.id===meta.active.id)) {
    // A device-only pair/clip needs a durable local copy of its actor.
    const buffer=await readAvatar(owner,meta.active.id);
    await local.addAvatars(owner,[{name:meta.name,buffer}]);
  }
  await local.setActive(owner,active,shelf.active,!active&&meta?.active?'hidden':undefined,shelf.preference||'');
  return false;
}
