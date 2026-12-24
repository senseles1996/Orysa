// 14/15 use the native right-arm greeting with a posed wrist and fingers.
// 16 is the original Avatar SDK greeting. 17 corrects contact on the Mixamo clap.
const smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);};
// Four contacts in the 35-frame Mixamo Clapping loop, starting at .9 s.
const beats=[0,8,18,26,35];
export function portraitGesture(bones){
  const digits=['Index','Middle','Ring','Pinky','Thumb'];
  for(const s of ['Right','Left']){
    if(!bones[s+'ForeArm']||!bones[s+'Hand']||!bones[s+'Arm']||
       digits.some(d=>[1,2,3,4].some(i=>!bones[s+'Hand'+d+i])))return null;
  }
  const clip={t:0,weight:0,engage:0};
  function sample(mode,time){
    if(mode<14||mode>17)return null;
    const local=time%5.6;
    if(mode===17){
      // Use native expression keys underneath the full Mixamo retarget.
      clip.t=.12+1.11*(1-Math.cos(local*2*Math.PI/5.6));
      clip.weight=1;
      clip.engage=smooth(local/.89)*smooth((4.62-local)/.87);
      return clip;
    }
    if(local<3.84){
      clip.t=5.55+local;
      clip.weight=smooth(local/.37)*smooth((3.84-local)/.45);
    }else{
      clip.t=.12+local-3.84;
      clip.weight=smooth((local-3.84)/.42)*smooth((5.6-local)/.48);
    }
    clip.engage=smooth((local-.35)/.55)*smooth((3.4-local)/.62);
    return clip;
  }

  const model=bones.RightHand;
  const vec=(x=0,y=0,z=0)=>model.position.clone().set(x,y,z);
  const quat=()=>model.quaternion.clone().identity();
  const matrix=model.matrix.clone(),x=vec(),y=vec(),z=vec();
  function basis(out){
    y.normalize();
    z.crossVectors(x,y).normalize();
    x.crossVectors(y,z).normalize();
    return out.setFromRotationMatrix(matrix.makeBasis(x,y,z));
  }
  const rows=[],chain=[];
  for(let n=bones.RightArm;n&&n!==bones.Hips.parent.parent;n=n.parent)chain.unshift(n);
  function armRig(side,s){
    const upper=bones[side+'Arm'],elbow=bones[side+'ForeArm'],wrist=bones[side+'Hand'];
    const knuckle=f=>bones[side+'Hand'+f+'1'].position;
    x.subVectors(knuckle('Index'),knuckle('Pinky')).multiplyScalar(s);
    y.copy(knuckle('Middle')).addScaledVector(knuckle('Index'),.4).addScaledVector(knuckle('Ring'),.3);
    const palm=basis(quat()),invPalm=palm.clone().invert();
    const pad=knuckle('Middle').clone().add(knuckle('Ring')).multiplyScalar(.37);
    const twistBones=['1','2'].map(i=>bones[side+'ForeArm'+i]).filter(Boolean);
    rows.push(upper,elbow,wrist,...twistBones);
    function curl(spread,angles){
      return angles.map(angle=>{
        const a=angle*Math.PI/180;
        return vec(s*Math.sin(spread),Math.cos(spread)*Math.cos(a),Math.cos(spread)*Math.sin(a));
      });
    }
    const fist=[curl(-.10,[79,175,238]),curl(-.021,[83,179,243]),
                curl(.039,[84,178,242]),curl(.079,[84,178,238])];
    const sign=[curl(.19,[2,5,9]),curl(-.23,[2,6,10]),...fist.slice(2)];
    const up=[vec(.85,.37,.35),vec(.99,.11,.12),vec(.99,.06,.04)];
    const flex=[vec(.35,.72,.72),vec(-.46,.67,.62),vec(-.94,.43,.23)];
    const flat=[curl(.11,[2,5,9]),curl(.023,[3,6,9]),curl(-.047,[3,6,8]),curl(-.13,[4,8,12]),
                [vec(.68*s,.73,-.15),vec(.51*s,.86,-.14),vec(.32*s,.93,-.09)]];
    const fingers=digits.map((finger,index)=>{
      const name=side+'Hand'+finger;
      return [0,1,2].map(j=>{
        const bone=bones[name+(j+1)],tip=bones[name+(j+2)];
        const goal=v=>v[j].clone().normalize().applyQuaternion(palm);
        rows.push(bone);
        return {bone,axis:tip.position,peace:goal(index===4?flex:sign[index]),
          like:goal(index===4?up:fist[index]),flat:goal(flat[index])};
      });
    });
    const length=elbow.position.length(),reach=wrist.position.length();
    return {s,upper,elbow,wrist,invPalm,pad,fingers,length,reach,twistBones,
      sourcePalm:vec(),sourceWrist:vec(),sourceRotation:quat(),sourceElbow:vec(),shoulder:vec()};
  }
  const arms=[armRig('Right',1),armRig('Left',-1)];
  // The three source hand rigs place the wrist pivot at different depths.
  // Identify their palm profiles from the bind offsets (metres). Match the
  // contact at the metacarpal pads, not the centre of the wrist bones.
  const middle=bones.RightHandMiddle1.position;
  const [clearance,cant]=middle.length()<.086?[.02855,.084]:
    Math.abs(middle.x)>.012?[.0278,.126]:[.02352,.109];
  const saved=rows.map(b=>b.quaternion.clone());
  let active=false;
  function restore(){
    if(active)rows.forEach((bone,i)=>bone.quaternion.copy(saved[i]));
    active=false;
  }
  const identity=quat(),parent=quat(),prefix=quat(),palmTarget=quat(),turn=quat(),fore=quat();
  const twist=quat(),local=quat(),from=vec(),to=vec(),axis=vec();
  function wristPose(rig,weight){
    const {elbow,wrist,twistBones}=rig;
    fore.multiplyQuaternions(parent,elbow.quaternion);
    from.copy(wrist.position).normalize().applyQuaternion(fore);
    fore.premultiply(turn.setFromUnitVectors(from,axis));
    turn.copy(fore).multiply(wrist.quaternion).invert().premultiply(palmTarget);
    const k=turn.x*axis.x+turn.y*axis.y+turn.z*axis.z;
    twist.set(k*axis.x,k*axis.y,k*axis.z,turn.w).normalize().slerp(identity,.34);
    // Progressively share pronation with the two forearm twist bones.
    const l=local.copy(fore).invert().multiply(twist).multiply(fore).invert();
    for(const b of twistBones){
      const f=1-b.position.length()/rig.reach;
      b.quaternion.premultiply(turn.identity().slerp(l,weight*f));
    }
    fore.premultiply(twist);
    elbow.quaternion.slerp(local.copy(parent).invert().multiply(fore),weight);
    wrist.quaternion.slerp(local.copy(fore).invert().multiply(palmTarget),weight);
  }
  function fingerPose({fingers},pose,t,weight){
    for(let i=0;i<fingers.length;i++){
      prefix.identity();
      for(let j=0;j<3;j++){
        const part=fingers[i][j],bone=part.bone;
        const delay=(3-i)*.022+j*.016;
        const amount=pose==='flat'?weight:smooth((t-.54-delay)/.56)*smooth((2.91-t-delay)/.62);
        from.copy(part.axis).normalize().applyQuaternion(bone.quaternion);
        to.copy(part[pose]).applyQuaternion(local.copy(prefix).invert());
        turn.setFromUnitVectors(from,to).multiply(bone.quaternion);
        prefix.multiply(turn);
        bone.quaternion.slerp(turn,amount);
      }
    }
  }
  const target=vec(),ray=vec(),pole=vec(),swing=quat(),mid=vec();
  function applause(t,weight){
    // Read both uncorrected elbows and palm pads in local chest coordinates
    // before moving either arm. The captured shoulder, elbow plane, midpoint,
    // depth, wrist roll and opening amplitude depend on the actual source clip.
    for(const rig of arms){
      const {upper,elbow,wrist,pad,shoulder,sourceElbow,sourceWrist,sourceRotation,sourcePalm}=rig;
      const clavicle=upper.parent;
      shoulder.copy(upper.position).applyQuaternion(clavicle.quaternion).add(clavicle.position);
      parent.multiplyQuaternions(clavicle.quaternion,upper.quaternion);
      sourceElbow.copy(elbow.position).applyQuaternion(parent);
      fore.multiplyQuaternions(parent,elbow.quaternion);
      sourceWrist.copy(wrist.position).applyQuaternion(fore).add(sourceElbow).add(shoulder);
      sourceRotation.multiplyQuaternions(fore,wrist.quaternion);
      sourcePalm.copy(pad).applyQuaternion(sourceRotation).add(sourceWrist);
    }
    mid.copy(arms[0].sourcePalm).lerp(arms[1].sourcePalm,.5);
    const frame=((t-.90)*30+105)%35;
    let nearest=4;
    for(const beat of beats)nearest=Math.min(nearest,Math.abs(frame-beat));
    // As the arms lower, the next clap's midpoint can already be out of
    // reach. Fade the target itself before the elbow solver, so the elbow
    // never locks straight while the palms are returning to rest.
    const release=1-(1-smooth((nearest-.28)/3.69))*smooth(weight);
    for(const rig of arms){
      const {s,upper,elbow,length,reach,pad,invPalm,shoulder,sourceElbow,sourceWrist,sourceRotation}=rig;
      // The fitted palm geometry meets on a shared plane for a short
      // interval. Blend back to the captured wrist as the hands separate.
      const pitch=(s>0?.48:.94)+.06*Math.cos(t*2.4);
      y.set(s*cant,Math.cos(pitch),Math.sin(pitch)).normalize();
      x.set(0,s*Math.sin(pitch),-s*Math.cos(pitch));
      basis(palmTarget).multiply(invPalm).slerp(sourceRotation,.44*release);
      target.copy(mid);target.x-=s*clearance;
      target.sub(from.copy(pad).applyQuaternion(palmTarget)).lerp(sourceWrist,release);
      const clavicle=upper.parent;
      ray.subVectors(target,shoulder);
      const d=Math.max(.05,Math.min(ray.length(),length+reach-.001));
      ray.normalize();
      const along=(d*d+length*length-reach*reach)/(2*d);
      const depth=Math.sqrt(Math.max(0,length*length-along*along));
      pole.copy(sourceElbow);
      pole.addScaledVector(ray,-pole.dot(ray)).normalize();
      to.copy(ray).multiplyScalar(along).addScaledVector(pole,depth).normalize();
      parent.multiplyQuaternions(clavicle.quaternion,upper.quaternion);
      from.copy(elbow.position).normalize().applyQuaternion(parent);
      parent.premultiply(swing.setFromUnitVectors(from,to));
      upper.quaternion.slerp(local.copy(clavicle.quaternion).invert().multiply(parent),weight);
      axis.copy(target).sub(shoulder).addScaledVector(to,-length).normalize();
      wristPose(rig,weight);
      fingerPose(rig,'flat',t,weight);
    }
  }
  function apply(mode,time){
    if(mode!==14&&mode!==15&&mode!==17)return;
    const t=time%5.6,like=mode===15;
    const envelope=mode===17?smooth((t-.49)/.31)*smooth((4.46-t)/.51):smooth((t-.49)/.71)*smooth((2.91-t)/.78);
    if(!envelope)return;
    active=true;
    rows.forEach((b,i)=>saved[i].copy(b.quaternion));
    if(mode===17)return applause(t,envelope);
    const pulse=.026*Math.sin((t-1.24)*5.8);
    parent.identity();
    for(const b of chain)parent.multiply(b.quaternion);
    if(like){
      axis.set(.37,.36+pulse,.86);
      x.set(.13,.98,-.06);y.set(.33,.06+pulse,.97);
    }else{
      axis.set(.08,.78,.63);
      x.set(.98,.04,-.18);y.set(-.08+pulse,.99,.11);
    }
    axis.normalize();
    basis(palmTarget).multiply(arms[0].invPalm);
    wristPose(arms[0],envelope);
    fingerPose(arms[0],like?'like':'peace',t,envelope);
  }
  return {sample,restore,apply};
}
