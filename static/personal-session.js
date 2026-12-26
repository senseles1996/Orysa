// Local navigation only. A shop visit may restore framing, never a draft,
// inventory or price. A pair can be reordered in the studio while we're away.
const ttl=30*60*1000;
const origin=value=>['#world-room','#studio'].includes(value)?value:'';
const selection=/^#(?:piece=[a-z0-9_]{1,48}(?:&runway=[1-6])?|outfit=[1-6])$/;
const key=owner=>'orysa:closet:1:'+owner;
function framing(room) {
  if(!room||![0,1,2].includes(room.frame)||![0,1,2].includes(room.light)||
     !Number.isInteger(room.angle)||Math.abs(room.angle)>180)return;
  return {light:room.light,frame:room.frame,angle:room.angle};
}

export function remember(owner,active,actor,trip) {
  const id=actor===1?active?.partner:active?.id;
  if(!owner||!id)return;
  const state={id,other:(actor?active.id:active.partner)||null,at:Date.now()};
  if(trip) {
    state.back=origin(trip.back);
    if(state.back==='#world-room')state.room=framing(trip.room);
    state.walk=!!trip.walk;
    if(Number.isFinite(trip.rotation))state.rotation=trip.rotation%(2*Math.PI);
    if(selection.test(trip.hash))state.hash=trip.hash;
  }
  try {sessionStorage.setItem(key(owner),JSON.stringify(state));} catch {}
}

export function resume(owner,active,returning) {
  if(!owner||!active)return {};
  let state;
  try {
    const raw=sessionStorage.getItem(key(owner));
    sessionStorage.removeItem(key(owner));
    state=JSON.parse(raw);
  } catch {return {};}
  if(!Number.isSafeInteger(state?.at)||Date.now()<state.at||Date.now()-state.at>ttl)return {};
  const actor=active.partner&&active.partner===state.id?1:0;
  if((actor?active.partner:active.id)!==state.id||
     ((actor?active.id:active.partner)||null)!==state.other)return {};
  remember(owner,active,actor);
  if(!returning||typeof state.walk!=='boolean')return {actor};
  return {
    actor,walk:state.walk,back:origin(state.back),
    ...(state.back==='#world-room'&&framing(state.room)?{room:framing(state.room)}:{}),
    rotation:Number.isFinite(state.rotation)&&Math.abs(state.rotation)<=2*Math.PI?state.rotation:undefined,
    hash:typeof state.hash==='string'&&selection.test(state.hash)?state.hash:undefined
  };
}
