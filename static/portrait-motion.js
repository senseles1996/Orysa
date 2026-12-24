// Retarget the 21 arms-down runway channels to the avatar's T-pose. Build
// from inverse binds once. Native face, gaze and hair tracks keep playing.
const tracks=['Hips','Spine','Spine1','Neck','Head',
  ...['Left','Right'].flatMap(side=>['Shoulder','Arm','ForeArm','Hand',
    'UpLeg','Leg','Foot','ToeBase'].map(s=>side+s))];
const smooth=x=>x*x*(3-2*x);

// A size change alters garment ease, not the length of the T-pose arms.
// Keep the original anchors and measure sleeve radius along each bind arm
// so the same cut follows both an extended hand and a bent elbow.
export function fitTop(mesh,height){
  const {position}=mesh.geometry.attributes;
  let original,offset,waist,shoulder,previous=0;
  const ramp=x=>smooth(Math.max(0,Math.min(1,x)));
  function measure(){
    const {bones,boneInverses}=mesh.skeleton;
    const bind=name=>mesh.position.clone().setFromMatrixPosition(
      boneInverses[bones.findIndex(b=>b.name===name)].clone().invert());
    const neck=bind('Neck'),hips=bind('Hips');
    const arms=['Left','Right'].map(side=>['Arm','ForeArm','Hand'].map(key=>bind(side+key)));
    waist=bind('Spine').y;shoulder=bind('Spine2').y;
    original=position.clone();
    offset=new Float32Array(original.count*3);
    let edge=0;
    for(let i=0;i<original.count;i++)edge=Math.max(edge,Math.abs(original.getX(i)));
    for(let i=0;i<original.count;i++){
      const x=original.getX(i),y=original.getY(i),z=original.getZ(i),r=Math.abs(x);
      const [arm,elbow,wrist]=arms[x>=0?0:1];
      const sleeve=ramp((r-Math.abs(arm.x)+height*.026)/(height*.06))*
        ramp((y-arm.y+height*.11)/(height*.05));
      const neckLock=ramp((neck.y-y-height*.03)/(height*.055));
      const hemLock=ramp((y-hips.y-height*.087)/(height*.053));
      const trunk=(1-sleeve)*neckLock*hemLock;
      const [a,b]=r<Math.abs(elbow.x)?[arm,elbow]:[elbow,wrist];
      const u=Math.max(0,Math.min(1,(x-a.x)/(b.x-a.x)));
      // Short sleeves end above the elbow. Jacket shell and stitching
      // share one wrist anchor even when their outer edges differ.
      const end=edge<Math.abs(elbow.x)?edge-height*.013:Math.abs(wrist.x)-height*.035;
      const ease=sleeve*ramp((end-r)/(height*.055));
      offset[3*i]=trunk*x;
      offset[3*i+1]=ease*(y-a.y-(b.y-a.y)*u);
      offset[3*i+2]=trunk*z+ease*(z-a.z-(b.z-a.z)*u);
    }
  }
  // Keep only the vertices that can flutter. Corresponding jacket layers
  // use the same spatial weights, including the brass and stitched edges.
  let strips,load;
  function preparePanels(){
    if(!original)measure();
    const panels=[];
    for(let i=0;i<position.count;i++){
      const x=original.getX(i),y=original.getY(i);
      const arm=Math.abs(x)>height*.127;
      const j=i*3,dx=arm?0:offset[j],dy=offset[j+1],dz=offset[j+2];
      const radius=Math.hypot(dx,dy,dz);
      if(radius<1e-5)continue;
      const gain=arm?ramp((Math.abs(x)/height-.127)/.041):
        ramp((.127-Math.abs(x)/height)/.041)*ramp((shoulder+.09-y)/.155);
      if(gain<=0)continue;
      const lo=arm?(x>0?2:3):0,hi=arm?lo:1;
      const t=arm?0:ramp((y-waist)/(shoulder-waist));
      // Project displacement onto the outward fitting axis. Prevent an
      // inward swing from consuming any clearance in the fitted garment.
      const weight=gain*radius/Math.max(arm ? .055 : .145,radius);
      panels.push(j,lo,hi,t,dx/radius,dy/radius,dz/radius,weight);
    }
    strips=new Float32Array(panels);
  }
  function write(load){
    const base=original.array,s=previous*.46;
    for(let i=0;i<strips.length;i+=8){
      const j=strips[i],x=strips[i+4],y=strips[i+5],z=strips[i+6];
      let amount=0;
      if(load){
        const v=load[strips[i+1]],w=load[strips[i+2]],t=strips[i+3];
        const push=x*(v.x+t*(w.x-v.x))+y*(v.y+t*(w.y-v.y))+z*(v.z+t*(w.z-v.z));
        amount=strips[i+7]*Math.max(0,push);
      }
      position.setXYZ(j/3,base[j]+s*offset[j]+amount*x,
        base[j+1]+s*offset[j+1]+amount*y,base[j+2]+s*offset[j+2]+amount*z);
    }
    position.needsUpdate=true;
  }
  const resize=size=>{
    if(size===previous)return;
    if(!original)measure();
    const k=size*.46;
    for(let i=0;i<original.count;i++)position.setXYZ(i,
      original.getX(i)+k*offset[3*i],
      original.getY(i)+k*offset[3*i+1],
      original.getZ(i)+k*offset[3*i+2]);
    position.needsUpdate=true;
    previous=size;
    if(load)write(load);
  };
  resize.drape=(forces,paused=false)=>{
    if(!mesh.visible||!mesh.parent.visible)forces=null;
    if((!forces&&!load)||(paused&&forces===load))return;
    if(!strips)preparePanels();
    load=forces;
    write(load);
  };
  return resize;
}

// Four spring masses follow the skinned waist, chest and forearms in metres.
// Sampling off the bone axis captures a turn as well as a linear acceleration.
// Remove the viewer transform before differentiating so dragging the character
// or changing body proportions cannot launch a simulated gust.
function danceCloth(root,bones,bind,garments){
  const inverse=root.matrixWorld.clone(),local=inverse.clone();
  const vec=()=>root.position.clone().setScalar(0);
  const sites=['Spine','Spine2','LeftForeArm','RightForeArm'].map((name,i)=>{
    const b=bones[name],rest=bind.get(b),arm=i>1;
    const pin=vec().set(0,0,arm ? .04 : .095).applyQuaternion(rest.q.clone().invert());
    return {b,rest,pin,prev:vec(),speed:vec(),shift:vec(),velocity:vec(),load:vec(),
      rate:arm ? 31 : i ? 26 : 20,limit:arm ? .007 : i ? .008 : .013};
  });
  const forces=sites.map(site=>site.load),direction=bones.Spine.quaternion.clone();
  const p=vec(),speed=vec(),accel=vec();
  let samples=0,lastDt=0;
  return (mode,dt)=>{
    const dance=mode===8||mode===9||(mode>=19&&mode<=23);
    if(mode===2||dt>.15||(!dance&&samples<2)){
      if(samples){
        for(const s of sites){s.shift.setScalar(0);s.velocity.setScalar(0);}
        for(const garment of garments)garment.drape(null);
        samples=0;
      }
      return;
    }
    if(dt<=0){
      if(samples)for(const garment of garments)garment.drape(forces,true);
      return;
    }
    // Update the four ancestor chains after the foot solver has shifted hips.
    root.updateWorldMatrix(true,false);
    inverse.copy(root.matrixWorld).invert();
    // The two velocities are measured at the midpoints of their frames.
    const interval=(lastDt+dt)/2;
    lastDt=dt;
    // Fixed upper step keeps the spring stable on low-refresh devices.
    const steps=Math.ceil(dt*120),h=dt/steps;
    let energy=0;
    for(const s of sites){
      const {b,pin,prev,velocity,shift,load,rest,rate,limit}=s;
      b.updateWorldMatrix(true,false);
      local.multiplyMatrices(inverse,b.matrixWorld);
      p.copy(pin).applyMatrix4(local);
      speed.subVectors(p,prev).divideScalar(dt);
      prev.copy(p);
      if(dance&&samples>=2){
        accel.subVectors(s.speed,speed).divideScalar(interval).clampLength(0,38);
      }else accel.setScalar(0);
      s.speed.copy(speed);
      for(let i=0;i<steps;i++){
        velocity.multiplyScalar(1-1.38*rate*h).addScaledVector(shift,-rate*rate*h).addScaledVector(accel,.38*h);
        shift.addScaledVector(velocity,h).clampLength(0,limit);
      }
      direction.setFromRotationMatrix(local).normalize().invert().premultiply(rest.q);
      load.copy(shift).applyQuaternion(direction);
      energy+=shift.lengthSq()+velocity.lengthSq()/(rate*rate);
    }
    samples=Math.min(2,samples+1);
    if(!dance&&energy<1e-10)samples=0;
    for(const garment of garments)garment.drape(samples?forces:null);
  };
}

function soleHull(mesh,bind,height){
  const {position,skinIndex,skinWeight}=mesh.geometry.attributes;
  const {bones,boneInverses}=mesh.skeleton;
  // Bound each longitudinal slice of both soles with eight support planes.
  const hull=new Map();
  for(let i=0;i<position.count;i++){
    const y=position.getY(i);
    if(y>height*.042)continue;
    const x=position.getX(i),z=position.getZ(i);
    const strip=(x>0?100:0)+Math.floor(z*45);
    for(const a of [-1,0,1])for(const b of [-1,0,1]){
      const key=strip*10+3*a+b,score=y+.75*(a*x+b*z);
      if(!hull.has(key)||hull.get(key).score>score)hull.set(key,{i,score});
    }
  }
  const probes=[];
  for(const i of new Set(Array.from(hull.values(),v=>v.i))){
    const point=mesh.position.clone().fromBufferAttribute(position,i);
    const links=[];
    for(let k=0;k<4;k++){
      const weight=skinWeight.getComponent(i,k);
      if(!weight)continue;
      const j=skinIndex.getComponent(i,k),bone=bones[j];
      const local=point.clone().applyMatrix4(boneInverses[j]);
      const axis=point.clone().sub(bind.get(bone).p).divideScalar(height);
      links.push({bone,local,weight,axis});
    }
    probes.push({links,side:point.x>0?0:1,point,prev:point.clone()});
  }
  return probes;
}

function ground(root,hips,probes,basis,height,drift){
  const inv=root.matrixWorld.clone(),p=hips.position.clone(),delta=p.clone();
  let previous=Infinity;
  return (dt,strength,planned,advance)=>{
    if(!strength||!probes.length){previous=Infinity;drift.setScalar(0);return;}
    root.updateMatrixWorld(true);
    inv.copy(root.matrixWorld).invert();
    let low=Infinity;
    for(const {links,point,prev} of probes){
      prev.copy(point);
      point.setScalar(0);
      for(const link of links)point.addScaledVector(
        p.copy(link.local).applyMatrix4(link.bone.matrixWorld),link.weight);
      point.applyMatrix4(inv);
      low=Math.min(low,point.y);
    }
    if(dt>0&&previous!==Infinity){
      // The periodic plan carries the long stride. Correct residual slip
      // measured on the displayed feet, including interrupted crossfades.
      delta.setScalar(0);
      let total=0;
      for(const {prev,point} of probes){
        const h=Math.max(prev.y-previous,point.y-low);
        const w=Math.max(0,1-h/(height*.0083));
        if(!w)continue;
        delta.addScaledVector(p.subVectors(prev,point),w);total+=w;
      }
      delta.y=0;
      drift.multiplyScalar(Math.exp(-dt*(planned?.88:2)));
      if(total){
        delta.divideScalar(total);
        // In-place walking deliberately moves the support backwards.
        // Correct variations in sole velocity, not the conveyor speed.
        if(advance)delta.z-=height*advance*dt;
        drift.add(delta.clampLength(0,height*1.8*dt));
      }
      drift.clampLength(0,height*(planned?.061:.052));
    }
    previous=low;
    p.copy(drift).multiplyScalar(strength);
    p.y=-low*Math.min(1,4*strength);
    hips.position.add(p.applyQuaternion(basis));
  };
}

export function portraitMotion(root,bones,shoes,height,clipSampler,garments=[]){
  const joints=tracks.map(key=>bones[key]);
  if(!shoes?.skeleton||joints.some(j=>!j)||!clipSampler)return null;
  const hip=bones.Hips,quat=()=>hip.quaternion.clone().identity(),vec=()=>hip.position.clone().setScalar(0);
  const {bones:skin,boneInverses}=shoes.skeleton,bind=new Map();
  root.updateMatrixWorld(true);
  for(let i=0;i<skin.length;i++){
    const m=boneInverses[i].clone().invert();
    bind.set(skin[i],{p:vec().setFromMatrixPosition(m),q:quat().setFromRotationMatrix(m).normalize()});
  }
  const cloth=garments.length?danceCloth(root,bones,bind,garments):null;
  const basis=hip.parent.getWorldQuaternion(quat()).invert().multiply(root.getWorldQuaternion(quat()));
  const centre=bind.get(hip).p.clone();
  const correction=new Map();
  // The dressed rest frame provides the arm roll, including thumb direction.
  // Straighten its relaxed elbow into the clip's rest vector on each side.
  for(const [side,sign] of [['Left',1],['Right',-1]]){
    for(const [name,next,link] of [['Arm','ForeArm',[sign*.033,-.163,-.011]],
      ['ForeArm','Hand',[sign*.006,-.152,.034]],['Hand','HandMiddle1',[sign*.005,-.09,.018]]]){
      const node=bones[side+name],end=bones[side+next];
      const rest=node.getWorldQuaternion(quat()).multiply(bind.get(node).q.clone().invert());
      const direction=vec().subVectors(bind.get(end).p,bind.get(node).p).applyQuaternion(rest).normalize();
      const orient=quat().setFromUnitVectors(direction,vec().set(...link).normalize());
      correction.set(node,orient.multiply(rest));
    }
  }
  const identity=quat(),tmp=quat();
  const mappings=[];
  function map(b,i,gain){
    const parent=b===hip?basis.clone():bind.get(b.parent).q.clone().invert();
    const pre=parent.multiply((correction.get(b.parent)||identity).clone().invert());
    const post=(correction.get(b)||identity).clone().multiply(bind.get(b).q);
    mappings.push({b,i,pre,post,gain});
  }
  joints.forEach((b,i)=>{
    if(i===2){map(b,i,.65);map(bones.Spine2,i,.35);return;}
    if(i===3){map(b,i,.33);map(bones.Neck1,i,.27);map(bones.Neck2,i,.22);return;}
    const k=(i-5)%8;
    map(b,i,i===4?.82:k===0?.78:k===1?.91:k===2?.92:k===3?.82:1);
  });
  const all=skin.filter(b=>!/(Eye|HeadTop|Toe_End)/.test(b.name));
  const saved=all.map(b=>b.quaternion.clone()),from=saved.map(q=>q.clone());
  const rest=all.map(b=>bind.get(b.parent)?.q.clone().invert().multiply(bind.get(b).q));
  // Under a deep bend the captured knee can fold across the thigh's
  // local hinge. Share that roll with the thigh around the exact hip-knee
  // axis, cancelling it on the shin. Knee, ankle and shoe stay in place.
  const shin=vec(),knees=['Left','Right'].map(side=>{
    const hip=bones[side+'UpLeg'],knee=bones[side+'Leg'],foot=bones[side+'Foot'];
    const axis=knee.position.clone().normalize();
    const across=vec().crossVectors(axis,vec().set(0,0,1)).normalize();
    const front=vec().crossVectors(across,axis);
    return {hip,knee,foot,axis,across,front};
  });
  const hands=['Left','Right'].map((side,i)=>{
    const forearm=bones[side+'ForeArm'],palm=bones[side+'Hand'];
    const axis=palm.position.clone().normalize();
    const twist=[1,2].map(index=>{
      const bone=bones[side+'ForeArm'+index];
      const ratio=bone.position.dot(axis)/palm.position.length();
      const rest=bind.get(forearm).q.clone().invert().multiply(bind.get(bone).q);
      return {bone,rest,ratio};
    });
    const digits=[];
    for(const [n,finger] of ['Thumb','Index','Middle','Ring','Pinky'].entries()){
      for(let j=1;j<=3;j++){
        const bone=bones[side+'Hand'+finger+j];
        const straight=bind.get(bone.parent).q.clone().invert().multiply(bind.get(bone).q);
        digits.push({bone,n,j,relaxed:bone.quaternion.clone(),straight});
      }
    }
    const axisInClip=axis.clone().applyQuaternion(bind.get(forearm).q).applyQuaternion(correction.get(forearm));
    return {i,axis,twist,digits,axisInClip};
  });
  function articulate(q,mode,time){
    for(const {hip,knee,foot,axis,across,front} of knees){
      shin.copy(foot.position).normalize().applyQuaternion(knee.quaternion);
      const flex=-shin.dot(front);
      if(flex<=.2)continue;
      const amount=smooth(Math.min(1,(flex-.2)/.5));
      const roll=-.16*amount*Math.tanh(4.8*shin.dot(across)/flex);
      hip.quaternion.multiply(tmp.setFromAxisAngle(axis,roll));
      knee.quaternion.premultiply(tmp.invert());
    }
    for(const {i,axis,twist,digits,axisInClip:a} of hands){
      const wrist=q[8+8*i],elbow=q[7+8*i];
      const dot=a.x*wrist.x+a.y*wrist.y+a.z*wrist.z;
      const angle=Math.atan2(dot*Math.sign(wrist.w),Math.abs(wrist.w));
      for(const {bone,rest,ratio} of twist)
        bone.quaternion.setFromAxisAngle(axis,angle*ratio*1.5).multiply(rest);
      const wave=mode===17||((mode===10||mode===11)&&i===1);
      const effort=Math.hypot(elbow.x,elbow.y,elbow.z);
      // As a speaking palm turns outward, extend the thumb and index
      // a little earlier than the ring finger. Keep the hand relaxed
      // while the elbow is down, even between emphatic phrases.
      const open=mode===18?smooth(Math.min(1,effort*1.35+.45*Math.abs(angle))):0;
      const curl=.52+.36*effort+.09*Math.sin(2.6*time+2.1*i)+.15*Math.abs(angle);

      for(const {bone,n,j,relaxed,straight} of digits){
        const reach=open*(.43-.038*n+.023*(3-j));
        const amount=wave?.12+.012*n:Math.max(.12,Math.min(1.13,
          curl+.063*(n-2)+.04*Math.sin(3.42*time-.31*j-.58*n)-reach));
        bone.quaternion.copy(straight).slerp(relaxed,amount);
      }
    }
  }
  const reference=joints.map(b=>({
    position:vec().subVectors(bind.get(b).p,bind.get(b.parent)?.p||vec()).divideScalar(height),
    quaternion:quat()
  }));
  const drift=vec();
  let read,place;
  function footwear(mesh){
    const probes=soleHull(mesh,bind,height);
    read=clipSampler({joints,reference,probes});
    place=ground(root,hip,probes,basis,height,drift);
  }
  footwear(shoes);
  const prior=vec(),start=vec(),pos=vec(),unplaced=vec(),arc=quat(),lastArc=quat();
  let applied=false,mode=0,elapsed=1,contact=0,startingContact=0;
  function restore(){
    if(!applied)return;
    applied=false;
    all.forEach((b,i)=>b.quaternion.copy(saved[i]));
    hip.position.copy(prior);
  }
  return {
    restore,footwear,
    select(key){
      if(key===mode)return;
      if(mode>=8||key>=8||elapsed<1){
        all.forEach((b,i)=>from[i].copy(b.quaternion));
        // Reapply the same contact correction to the blended pose only once.
        start.copy(applied?unplaced:hip.position);
        lastArc.identity();
        startingContact=contact;
        elapsed=key===2?1:0;
      }
      mode=key;
    },
    apply(time,dt){
      const sample=read(mode,time);
      if(!sample&&elapsed===1){contact=0;place(dt,0);cloth?.(mode,dt);return;}
      applied=true;prior.copy(hip.position);
      all.forEach((b,i)=>saved[i].copy(b.quaternion));
      if(sample){
        const mix=sample.contact;
        all.forEach((b,i)=>{if(rest[i])b.quaternion.copy(rest[i]);});
        for(const {b,i,pre,post,gain} of mappings){
          const q=sample.q[i];
          const clapArm=mode===17&&((i>=5&&i<=8)||(i>=13&&i<=16));
          tmp.copy(q).slerp(identity,clapArm?0:1-gain);
          b.quaternion.multiplyQuaternions(pre,tmp).multiply(post).normalize();
        }
        articulate(sample.q,mode,time);
        pos.set(sample.p.x,0,sample.p.z).multiplyScalar(height).add(centre);
        hip.position.copy(pos.applyQuaternion(basis));
        if(mix<1){
          hip.position.lerp(prior,1-mix);
          all.forEach((b,i)=>b.quaternion.slerp(saved[i],1-mix));
        }
      }
      elapsed=Math.min(1,elapsed+dt/.49);
      contact=sample?.contact||0;
      if(elapsed<1){
        const t=1-smooth(elapsed);
        contact+=(startingContact-contact)*t;
        all.forEach((b,i)=>{
          if(b!==hip){b.quaternion.slerp(from[i],t);return;}
          // Maintain one continuous arc while the incoming or outgoing
          // pelvis crosses the half-turn of a spin.
          arc.copy(from[i]).invert().multiply(b.quaternion);
          if(arc.dot(lastArc)<0)arc.set(-arc.x,-arc.y,-arc.z,-arc.w);
          lastArc.copy(arc);
          const n=Math.hypot(arc.x,arc.y,arc.z);
          b.quaternion.copy(from[i]);
          if(n>1e-7){
            const angle=(1-t)*Math.atan2(n,arc.w),k=Math.sin(angle)/n;
            b.quaternion.multiply(arc.set(k*arc.x,k*arc.y,k*arc.z,Math.cos(angle))).normalize();
          }
        });
        hip.position.lerp(start,t);
      }
      unplaced.copy(hip.position);
      place(dt,contact,sample?.planned,sample?.p.advance);
      cloth?.(mode,dt);
    }
  };
}
