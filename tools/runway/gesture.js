// Upper body layer in the skeleton's local frame. All dimensions are radians.
// Hands stay by the jacket. Yaw starts at the eyes, followed by neck and chest.
const smooth=t=>{t=Math.min(1,Math.max(0,t));return t*t*(3-2*t);};
const beat=(t,start,mid,end)=>smooth((t-start)/(mid-start))*smooth((end-t)/(end-mid));
function motion(clip,t,k) {
  if(!clip || t<0 || t>=3.46)return 0;
  const u=Math.min(t*8,23),i=Math.floor(u);
  const read=n=>clip[Math.min(23,Math.max(n,0))*4+k]/100;
  const a=read(i-1),b=read(i),c=read(i+1),d=read(i+2),f=u-i;
  // Cubic interpolation around the sample, then return smoothly to the idle pose.
  const value=b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)));
  return Math.max(-1,Math.min(1,value))*smooth(t/.25)*smooth((3.46-t)/.59);
}

export function gestureRig(root,id) {
  const bones=['Chest','Neck','Head'].map(name=>root.getObjectByName('L'+id+'_'+name));
  const base=bones.map(b=>b.quaternion.clone());
  let clip=null, time=0, mode=0, strength=0;
  return {
    before() {bones.forEach((b,i)=>b.quaternion.copy(base[i]));},
    select(next,frames) {
      const nextClip=next===5?frames:null;
      if(next!==mode||clip!==nextClip){time=0;strength=0;}
      mode=next;
      clip=nextClip;
    },
    pose(dt,clock,tilt,period=mode===5?4.35:6.8,drift=1) {
      bones.forEach((b,i)=>base[i].copy(b.quaternion));
      const [chest,neck,head]=bones;
      time+=dt;
      strength+=(1-strength)*(1-Math.exp(-dt*7));
      const phase=time%period;
      const nod=mode===3?beat(phase,.28,.59,.93)-.21*beat(phase,.81,1,1.29)
                     +.52*beat(phase,1.14,1.32,1.7):0;
      const look=t=>mode===4 ? .38*beat(t,.32,1.18,2.92)-.26*beat(t,3.07,4.04,5.3) : 0;
      const yaw=t=>look(t)+motion(clip,t,0)*.43;
      const turn=tilt+strength*yaw(phase)+drift*(.008*Math.sin(clock*2.1)+.006*Math.sin(clock*3.21));
      const pitch=drift*.012*Math.sin(clock*1.71)+Math.abs(tilt)*.09+strength*(nod*.206+motion(clip,phase,1)*.237);
      const roll=strength*motion(clip,phase,2)*.27-turn*.099;
      const shoulder=strength*motion(clip,phase-.082,3)*.112;
      const follow=strength*yaw(phase-.13);
      chest.rotateY(.18*follow);
      chest.rotateZ(shoulder*.74);
      chest.rotateX(nod*.023);
      neck.rotateY(.32*turn);
      neck.rotateX(.31*pitch);
      neck.rotateZ(.28*roll-.2*shoulder);
      head.rotateY(.68*turn-.12*follow);
      head.rotateX(.69*pitch);
      head.rotateZ(.72*roll-.54*shoulder);
      return 2.1*(yaw(phase+.116)-yaw(phase))+.47*turn;
    }
  };
}

// Sample an independent set of joints so downloading never rewinds the viewer.
// Preserve all unmodified keys in Idle, including feet, breathing and weight shifts.
export function bakeGesture({root,idle,motion,frames},id) {
  if(![3,4,5].includes(motion))return null;
  const idleClip=idle.getClip();
  const joints=new Map();
  for(const key of ['Chest','Neck','Head']) {
    const name='L'+id+'_'+key;
    const track=idleClip.tracks.find(t=>t.name===name+'.quaternion');
    if(!track)throw Error('Incomplete idle animation');
    joints.set(name,{joint:root.getObjectByName(name).clone(false),sampler:track.createInterpolant()});
  }
  const rig=gestureRig({getObjectByName:name=>joints.get(name).joint},id);
  rig.select(motion,frames);
  const count=Math.round(idleClip.duration*30)+1;
  const step=idleClip.duration/(count-1), times=new Float32Array(count);
  const tracks={};
  for(const name of joints.keys())tracks[name]=new Float32Array(count*4);
  for(let i=0;i<count;i++){
    const time=times[i]=i*step;
    for(const {joint,sampler} of joints.values())joint.quaternion.fromArray(sampler.evaluate(time));
    // Fit complete gestures inside the 12 s breathing cycle. End at rest.
    rig.pose(i?step:0,time,0,idleClip.duration/(motion===5?3:2),smooth((idleClip.duration-time)/.6));
    for(const [name,{joint}] of joints)joint.quaternion.toArray(tracks[name],i*4);
  }
  return {name:['Nod','Glance','Gesture'][motion-3]+id,times,tracks};
}
