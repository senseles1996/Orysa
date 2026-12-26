// In rest coordinates, before skinning. Identical deformations in WebGL and
// the software renderer. UV duplicates must move by the same amount.
const clamp=(n,max=1)=>Math.max(-max,Math.min(max,n));
const bell=x=>Math.max(0,1-x*x)**2;
const step=1/120;

export function dynamicsFor(mesh,id) {
  const {position,skinIndex,portraitZones}=mesh.geometry.attributes;
  const bones=mesh.skeleton.bones;
  const at=key=>bones.find(b=>b.name==='L'+id+'_'+key);
  const head=at('Head'), neck=at('Neck');
  const muscles=['Elbow_R','Elbow_L','Knee_R','Knee_L','Shoulder_R','Shoulder_L'].map(at);
  const rest=position.array.slice(), a=position.array;
  const tip=[.89,.89,.89,.90,.9,.895,.9,.848,.776,.707,.923,.60,.793,.792,.914][id];
  const length=Math.min(1,(.966-tip)*3.8);
  const hem=[0,.47,.5,.5,.52,.18,.46,.59,.64,.578,.54,.404,.55,.486,.52][id];
  const locks=[],fabric=[],shape=[];
  for(let i=0;i<position.count;i++){
    const k=3*i,x=a[k],y=a[k+1],z=a[k+2];
    const strand=portraitZones.getY(i);
    if(strand>.001 && y<.966) {
      const t=Math.min(1,(.966-y)/(.966-tip));
      const f=t*3, q=Math.min(2,Math.floor(f));
      const w=strand*t*(.42+.58*t)*length;
      locks.push(k,q,f-q,w,.6*Math.sin(46*x+23*z)+.4*Math.sin(62*z));
    }
    const bone=bones[skinIndex.getX(i)].name;
    const side=x<0?0:1,sign=side?1:-1;
    const arm=/Shoulder|Elbow|Forearm/.test(bone);
    const cloth=bell((y-hem)/(id===5?.24:.099))*(1-strand);
    if(cloth && !arm && Math.abs(x)<.143 && !/Wrist|Thumb|Index|Middle|Ring|Pinky/.test(bone)){
      fabric.push(k,cloth*(id===5?1.45:1),Math.sin(x*41+z*17),Math.cos(x*41+z*17));
    }
    // Positional correctives driven by measured joint flexion. The skin moves
    // toward the belly of a muscle at contraction and narrows near the tendon.
    if(arm){
      const mid=bell((y-.697)/.084);
      const deltoid=bell((y-.762)/.055);
      const fore=bell((y-.586)/.063);
      if(mid+deltoid+fore>0)shape.push(k,side,sign*(mid*.0019+fore*.0012),mid*.0041+fore*.001,sign*deltoid*.0027,0);
    } else if(/Knee|Hip/.test(bone)) {
      const calf=bell((y-.181)/.085),quad=bell((y-.352)/.099);
      if(calf+quad>0)shape.push(k,side+2,sign*(quad*.002+calf*.0008),quad*.003-calf*.002,0,0);
    } else if(/Spine|Chest|Collar/.test(bone)) {
      const ribs=bell((y-.685)/.137)*(1-strand);
      if(ribs)shape.push(k,6,x*.021*ribs,z*.041*ribs,0,.0011*ribs);
    }
  }
  const hair=new Float32Array(locks),hems=new Float32Array(fabric),flex=new Float32Array(shape);
  const force=new Float32Array(7);
  const angle=new Float64Array(5),speed=new Float64Array(5);
  let prev=0,accum=0,seeded=false;
  function impulse(delta){
    const turn=clamp(Math.atan2(Math.sin(delta),Math.cos(delta)),.72);
    for(let i=0;i<5;i++)speed[i]=clamp(speed[i]-turn*(i===4?3.6:2.4+i*1.65),9);
  }
  function reset(){
    angle.fill(0);speed.fill(0);accum=0;seeded=false;
  }
  function apply(dt,time,walk,running){
    if(!running){
      if(seeded){a.set(rest);position.needsUpdate=true;reset();}
      return;
    }
    const yaw=head.rotation.y+neck.rotation.y;
    if(seeded)impulse((yaw-prev)*1.16);
    seeded=true;prev=yaw;
    accum+=Math.min(.1,dt);
    const wind=.047*Math.sin(time*1.57)+.021*Math.sin(time*2.36)+.062*walk*Math.sin(time*4.62);
    while(accum>=step){
      accum-=step;
      for(let i=0;i<5;i++){
        const rate=i===4?11:17-i*2;
        const goal=i===0?wind:i===4?wind*.6:angle[i-1]*.81+wind*.31;
        speed[i]+=step*(rate*rate*(goal-angle[i])-rate*(i===4?1.07:1.28)*speed[i]);
        angle[i]=clamp(angle[i]+step*speed[i],.54);
      }
    }
    for(let j=0;j<6;j++){
      const q=muscles[j].quaternion;
      force[j]=Math.min(1,Math.hypot(q.x,q.y,q.z)*(j<2?1.15:2.15));
    }
    force[6]=.57*Math.sin(1.57*time)+.115*Math.sin(3.14*time-.4);
    a.set(rest);
    for(let j=0;j<flex.length;j+=6){
      const k=flex[j],m=flex[j+1],gain=force[m];
      a[k]+=flex[j+2]*gain+flex[j+4]*force[4+(m%2)];
      a[k+1]+=flex[j+5]*gain;
      a[k+2]+=flex[j+3]*gain;
    }
    const wave=Math.sin(time*2.24),swell=Math.cos(time*2.24);
    for(let j=0;j<hems.length;j+=4){
      const k=hems[j],w=hems[j+1];
      const ripple=w*(hems[j+2]*wave+hems[j+3]*swell)*(.0013+walk*.0011);
      a[k]+=w*angle[4]*rest[k+2]*.32;
      a[k+1]+=ripple*.58;
      a[k+2]+=ripple-w*angle[4]*rest[k]*.32;
    }
    for(let j=0;j<hair.length;j+=5){
      const k=hair[j],q=hair[j+1],w=hair[j+3];
      const swing=angle[q]+(angle[q+1]-angle[q])*hair[j+2];
      const drift=w*(swing*(.058+.011*hair[j+4])+.0032*hair[j+4]*swell);
      a[k]+=drift;
      a[k+1]+=Math.abs(drift)*.16;
      a[k+2]+=w*swing*rest[k]*.27-Math.abs(drift)*.17;
    }
    position.needsUpdate=true;
  }
  return {apply,rest,turn:impulse,capture(fresh=false){rest.set(a);if(fresh)reset();}};
}
