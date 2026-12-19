// Upgrade the first studio rig in memory. Validate both joint order and
// parentage first. Existing extended rigs and other imports pass through.
const layout=[];
function joint(name,parent) {
  return layout.push([name,parent])-1;
}
joint('Root',-1);
joint('pelvis',0);
for(let i=1;i<=3;i++)joint('spine_0'+i,i);
for(const side of ['_l','_r']) {
  let hand=4;
  for(const key of ['clavicle','upperarm','lowerarm','hand'])hand=joint(key+side,hand);
  for(const finger of ['index','middle','pinky','ring','thumb']) {
    let parent=hand;
    for(let i=1;i<=3;i++)parent=joint(finger+'_0'+i+side,parent);
  }
}
joint('head',joint('neck_01',4));
for(const side of ['_l','_r']) {
  let parent=1;
  for(const key of ['thigh','calf','foot','ball'])parent=joint(key+side,parent);
}

function smooth(t) {
  t=Math.min(1,Math.max(0,t));
  return t*t*(3-2*t);
}
// Pivot in model space from a rigid, column-major inverse bind matrix.
function origin(m) {
  return [0,4,8].map(i=>-m[i]*m[12]-m[i+1]*m[13]-m[i+2]*m[14]);
}
function extend(array,length) {
  const result=new array.constructor(length);
  result.set(array);
  return result;
}

export function extendRig(model) {
  const {rig,parts}=model;
  if(rig.names?.length!==layout.length || layout.some(([name,parent],i)=>
    rig.names[i]!==name || rig.parents[i]!==parent))return model;
  const face=parts.find(p=>p.tag==='Portrait');
  const arms=['L','R'].map(side=>parts.find(p=>p.tag==='Arm.'+side));
  if(!face || arms.some(p=>!p))return model;
  const bind=i=>rig.inverse.subarray(i*16,i*16+16);
  const head=rig.names.indexOf('head'), [cx,cy,cz]=origin(bind(head));
  const {xyz}=face;
  let width=0,rise=0;
  for(let i=0;i<xyz.length;i+=3) {
    width=Math.max(width,Math.abs(xyz[i]-cx));
    rise=Math.max(rise,xyz[i+1]-cy);
  }
  if(width<.06 || width>.14 || rise<.15 || rise>.3)return model;
  const bones=[];
  function add(name,parent,point) {
    // Give each added control neutral world axes by expressing its position
    // and unit orientation in the parent's rest space.
    const m=bind(parent),[x,y,z]=point;
    const t=[0,1,2].map(i=>m[i]*x+m[i+4]*y+m[i+8]*z+m[i+12]);
    const q=[m[6]-m[9],m[8]-m[2],m[1]-m[4],1+m[0]+m[5]+m[10]];
    const n=Math.hypot(...q);
    bones.push({name,parent,t,q:q.map(v=>v/n),x,y,z,part:null});
    return bones[bones.length-1];
  }
  for(const [i,side] of ['l','r'].entries()) {
    const elbow=rig.names.indexOf('lowerarm_'+side), a=origin(bind(elbow));
    const wrist=origin(bind(rig.names.indexOf('hand_'+side)));
    const dir=wrist.map((v,j)=>v-a[j]),length=Math.hypot(...dir);
    if(length<.15 || length>.43)return model;
    const roll=add('Forearm_'+side.toUpperCase(),elbow,a.map((v,j)=>v+.55*dir[j]));
    roll.part=arms[i];
    roll.weight=(x,y,z)=>{
      const f=((x-a[0])*dir[0]+(y-a[1])*dir[1]+(z-a[2])*dir[2])/(length*length);
      // The wrist stays a sibling, so fade the roll before the seam.
      return .92*smooth((f-.1)/.44)*smooth((.95-f)/.28);
    };
  }
  // Locate the eye socket as a depression between the brow and cheekbone.
  // Both resolutions have the same bind landmarks but different tessellation.
  let eyeY=cy+rise*.34,depth=Infinity;
  for(let i=0;i<xyz.length;i+=3) {
    const x=Math.abs(xyz[i]-cx),y=xyz[i+1],z=xyz[i+2];
    if(Math.abs(x-width*.36)<.004 && y>cy+rise*.26 && y<cy+rise*.41 && z>cz+.06 && z<depth) {
      eyeY=y;depth=z;
    }
  }
  function control(name,x,y,rx,ry,amount,behind,above=0) {
    let z=-Infinity;
    for(let i=0;i<xyz.length;i+=3) {
      if(Math.abs(xyz[i]-x)<.005 && Math.abs(xyz[i+1]-y)<.005)z=Math.max(z,xyz[i+2]);
    }
    const bone=add(name,head,[x,y+above,z-behind]);
    bone.part=face;
    bone.weight=(px,py,pz)=>{
      if(pz<cz+.03)return 0;
      const d=((px-x)/rx)**2+((py-y)/ry)**2;
      return d>8?0:amount*Math.exp(-d)*smooth((pz-cz-.03)/.035);
    };
  }
  control('Jaw',cx,cy-rise*.135,width*.56,.031,.90,.065,.048);
  for(const sign of [1,-1])control(sign>0?'Brow_L':'Brow_R',cx+sign*width*.36,eyeY+.021,.023,.010,.87,.017);
  for(const sign of [1,-1])control(sign>0?'Lid_L':'Lid_R',cx+sign*width*.36,eyeY+.004,.016,.006,.93,.016);
  for(const sign of [1,-1])control(sign>0?'Lip_L':'Lip_R',cx+sign*width*.24,cy+.001,.016,.013,.88,.022);
  if(bones.some(b=>![...b.t,...b.q].every(Number.isFinite)))return model;

  const next={...rig,names:rig.names.slice()};
  const count=layout.length+bones.length;
  next.parents=extend(rig.parents,count);
  next.rotations=extend(rig.rotations,count*4);
  next.translations=extend(rig.translations,count*3);
  next.inverse=extend(rig.inverse,count*16);
  // The decoder may use views into the original GLB, shared with the local
  // store. Only copy attributes whose influences actually change.
  for(const part of [face,...arms]) {
    part.weights=part.weights.slice();
    part.joints=part.joints.slice();
  }
  for(const {name,parent,x,y,z,t,q,part,weight} of bones) {
    const id=next.names.push(name)-1;
    next.parents[id]=parent;
    next.rotations.set(q,id*4);
    next.translations.set(t,id*3);
    next.inverse.set([1,0,0,0,0,1,0,0,0,0,1,0,-x,-y,-z,1],id*16);
    // Only redistribute the parent influence. Keep other layers intact.
    const {weights,joints,xyz}=part;
    for(let i=0,j=0;i<xyz.length;i+=3,j+=4) {
      let src=-1,free=-1;
      for(let k=j;k<j+4;k++) {
        if(joints[k]===parent && weights[k]>0)src=k;
        else if(free<0 && weights[k]===0)free=k;
      }
      if(src<0 || free<0)continue;
      const share=weights[src]*weight(xyz[i],xyz[i+1],xyz[i+2]);
      if(share<.001)continue;
      weights[src]-=share;
      weights[free]=share;
      joints[free]=id;
    }
  }
  model.rig=next;
  return model;
}
