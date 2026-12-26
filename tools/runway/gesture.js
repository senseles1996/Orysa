// Upper body layer in the skeleton's local frame. All dimensions are radians.
// The greeting transfers weight into the collar, elbow, wrist and individual phalanges.
const faceKeys=['Jaw','Brow_L','Brow_R','Lid_L','Lid_R','Lip_L','Lip_R'];
const waveKeys=['Collar_L','Shoulder_L','Elbow_L','Forearm_L','Wrist_L',
  ...['Thumb','Index','Middle','Ring','Pinky'].flatMap(d=>[1,2,3].map(k=>d+k+'_L'))];
const trunk=['Chest','Neck','Head'];
const smooth=t=>{t=Math.min(1,Math.max(0,t));return t*t*(3-2*t);};
const beat=(t,start,mid,end)=>smooth((t-start)/(mid-start))*smooth((end-t)/(end-mid));
function motion(clip,t,k,stride=4) {
  if(!clip || t<0 || t>=3.46)return 0;
  const u=Math.min(t*8,23),i=Math.floor(u);
  const read=n=>clip[Math.min(23,Math.max(n,0))*stride+k]/100;
  const a=read(i-1),b=read(i),c=read(i+1),d=read(i+2),f=u-i;
  // Cubic interpolation around the sample, then return smoothly to the idle pose.
  const value=b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)));
  return Math.max(-1,Math.min(1,value))*smooth(t/.25)*smooth((3.46-t)/.59);
}

export function gestureRig(root,id) {
  const joints=Object.fromEntries([...trunk,...faceKeys,...waveKeys].map(k=>[k,root.getObjectByName('L'+id+'_'+k)]));
  const bones=Object.values(joints).filter(Boolean);
  const base=bones.map(b=>b.quaternion.clone());
  // Hold a local offset from the moving idle pose instead of a world-space
  // snapshot. Interrupting a raised hand must not teleport it back to rest.
  const offsets=base.map(q=>q.clone().identity());
  const outgoing=offsets.map(q=>q.clone());
  let release=1, gaze=0, previousGaze=0;
  let clip=null, expression=null, time=0, mode=0, strength=0;
  return {
    before() {bones.forEach((b,i)=>b.quaternion.copy(base[i]));},
    select(next,frames,emotes) {
      expression=next===5?emotes:null;
      const nextClip=next===5?frames:null;
      if(next!==mode||clip!==nextClip){
        if(next===2)release=1;
        else if((mode>=3&&mode<=7)||release<1){
          offsets.forEach((q,i)=>outgoing[i].copy(q));
          previousGaze=gaze;
          release=0;
        }
        time=0;strength=0;
      }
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
      // Split the motion across the thorax and neck on narrow collar rigs.
      const share=id<=7?.25:.07;
      chest.rotateY(share*turn);
      neck.rotateY((.32-share*.5)*turn);
      neck.rotateX(.31*pitch);
      neck.rotateZ(.28*roll-.2*shoulder);
      head.rotateY((.68-share*.5)*turn-.12*follow);
      head.rotateX(.69*pitch);
      head.rotateZ(.72*roll-.54*shoulder);
      // Recorded coefficients are independent of the head pose and stay in
      // the local coordinate system of the face. There are no camera frames here.
      const greeting=mode===6;
      const smile=(mode===7||greeting)?beat(phase,.15,1.08,3.45):0;
      const lift=phase>.2 && phase<3.4 && greeting ?
        smooth((phase-.2)/.81)*smooth((3.4-phase)/.86):0;
      const sample=n=>motion(expression,phase,n,6);
      if(joints.Jaw) {
        joints.Jaw.rotateX(sample(0)*.135+smile*.024);
        for(const [i,side] of ['L','R'].entries()) {
          const amount=smile*(i?.89:1)+sample(1+i);
          joints['Lip_'+side].rotateX(-.237*amount);
          joints['Lip_'+side].rotateY((i?-1:1)*.084*amount);
          joints['Brow_'+side].rotateX(-.16*(sample(3)+nod*.49+smile*.67));
          joints['Lid_'+side].rotateX(sample(4+i)*.191+smile*.03);
        }
      }
      if(lift && joints.Wrist_L) {
        // The collar initiates the reach. The elbow follows, and the hand
        // drops last. Each sweep has a softer, slightly shorter return.
        const raise=(delay)=>smooth((phase-.2-delay)/.76)*smooth((3.4-phase)/(.91-delay));
        const lead=raise(0),arm=raise(.065),bend=raise(.133),palm=raise(.187);
        const sweep=t=>Math.sin(8.1*t+.19*Math.sin(3*t))*beat(t,.78,1.54,2.92);
        chest.rotateY(-.057*lead);
        neck.rotateY(.022*lead);
        head.rotateZ(-.045*arm);
        joints.Collar_L.rotateZ(.106*lead);
        joints.Shoulder_L.rotateZ(.17*arm);
        joints.Shoulder_L.rotateX(-.38*arm);
        joints.Elbow_L.rotateX(-2.21*bend);
        joints.Forearm_L.rotateY((-1.12+.12*sweep(phase+.055))*bend);
        joints.Wrist_L.rotateY(-.36*palm);
        joints.Wrist_L.rotateX((.11+.33*sweep(phase))*palm);
        for(let i=0;i<15;i++) {
          const digit=Math.floor(i/3), k=i%3;
          const joint=joints[waveKeys[5+i]];
          joint.rotateZ(palm*(.046+.017*digit+.03*Math.sin(8*phase-.32*digit-.41*k)));
          if(!k)joint.rotateX((digit-2)*.129*palm);
        }
      }
      release=Math.min(1,release+dt/.49);
      const blend=smooth(release),target=2.1*(yaw(phase+.116)-yaw(phase))+.47*turn;
      gaze=previousGaze+(target-previousGaze)*blend;
      if(release<1||(mode>=3&&mode<=7)){
        for(let i=0;i<bones.length;i++){
          const q=bones[i].quaternion;
          const offset=offsets[i].copy(base[i]).invert().multiply(q);
          if(release<1){
            offset.slerp(outgoing[i],1-blend);
            q.copy(base[i]).multiply(offset);
          }
        }
      }
      return gaze;
    }
  };
}

// Sample an independent set of joints so downloading never rewinds the viewer.
// Preserve all unmodified keys in Idle, including feet, breathing and weight shifts.
export function bakeGesture({root,idle,motion,frames,emotes},id) {
  if(![3,4,5,6,7].includes(motion))return null;
  const idleClip=idle.getClip();
  const joints=new Map();
  const keys=[...trunk,...(emotes||motion>=6?faceKeys:[]),...(motion===6?waveKeys:[])];
  for(const key of keys) {
    const name='L'+id+'_'+key;
    const track=idleClip.tracks.find(t=>t.name===name+'.quaternion');
    if(!track)throw Error('Incomplete idle animation');
    joints.set(name,{joint:root.getObjectByName(name).clone(false),sampler:track.createInterpolant()});
  }
  const rig=gestureRig({getObjectByName:name=>joints.get(name)?.joint},id);
  rig.select(motion,frames,emotes);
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
  return {name:['Nod','Glance','Gesture','Wave','Smile'][motion-3]+id,times,tracks};
}
