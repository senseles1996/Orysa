// A private fit is a small overlay on one person's original four looks.
// No model bytes, prices, ownership flags or public avatar fields are stored.
const cuts={
  top:['tshirt','hoodie','shirt','jacket','sweater','blazer','orysa_loop','orysa_pulse','orysa_grid',
       'sofia_biker','sofia_bomber','sofia_lilac','sofia_trench'],
  bottoms:['jeans','trousers','shorts','cargo','skirt'],
  shoes:['sneakers','boots','shoes','platform','sandals']
};
const dyes={top:'top_color',bottoms:'bottom_color',shoes:'shoe_color'};
export function canFit(field,key) {
  return Object.hasOwn(cuts,field) && cuts[field].includes(key);
}

// Pass server-provided inventory for every committed view. The temporary
// fitting room can deliberately preview locked items by omitting it.
export function cleanFit(value,items) {
  const result={};
  if(!value||typeof value!=='object'||Array.isArray(value))return result;
  for(const [field,dye] of Object.entries(dyes)) {
    const key=value[field],color=value[dye];
    if(!canFit(field,key)||typeof color!=='string'||!/^#[a-fA-F0-9]{6}$/.test(color))continue;
    if(items!==undefined&&!items?.some(([f,k,,owned])=>f===field&&k===key&&owned===true))continue;
    result[field]=key;
    result[dye]=color;
  }
  return result;
}

export function costume(config,index,items) {
  const look=config[index?'partnerLook':'look']??0;
  const fit=cleanFit(config[index?'partnerFit':'fit'],items);
  return Object.keys(fit).length?{look,fit}:look;
}

// Return just the selected slot (or a complete runway trio). A preview
// must never silently buy or commit a different tab's pending choice.
export function selection(draft,slot) {
  if(slot==='looks')return cleanFit(draft);
  const field=slot==='coats'?'top':slot;
  return cleanFit({[field]:draft[field],[dyes[field]]:draft[dyes[field]]});
}
export function tryOn(config,index,preview,items) {
  const result={...config};
  for(const key of ['fit','partnerFit']) {
    const outfit=cleanFit(config[key],items);
    if(key===(index?'partnerFit':'fit'))Object.assign(outfit,preview);
    if(Object.keys(outfit).length)result[key]=outfit;
    else delete result[key];
  }
  return result;
}
