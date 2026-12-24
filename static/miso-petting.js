// The cat and the visitor share one scene and one world-space arm target.
// Evaluate a point on a skinned triangle rather than tracking a head pivot.
function crown(cat,head){
  const skin=cat.getObjectByName('maine-coon-cat');
  const positions=skin.geometry.attributes.position,indices=skin.geometry.index;
  const inverse=skin.skeleton.boneInverses[skin.skeleton.bones.indexOf(head)];
  const local=inverse.clone().multiply(skin.bindMatrix);
  const a=head.position.clone(),b=a.clone(),c=a.clone();
  const read=(i,v)=>v.fromBufferAttribute(positions,i).applyMatrix4(local);
  let height=0,anchor;
  for(let i=0;i<indices.count;i+=3){
    const j=indices.getX(i),k=indices.getX(i+1),l=indices.getX(i+2);
    read(j,a);
    if(a.y<0||Math.abs(a.z)>.10||Math.abs(a.x)>.08)continue;
    read(k,b);read(l,c);
    const d=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z);
    if(Math.abs(d)<1e-10)continue;
    const u=((b.z-c.z)*-c.x+(c.x-b.x)*-c.z)/d;
    const v=((c.z-a.z)*-c.x+(a.x-c.x)*-c.z)/d;
    const w=1-u-v;
    if(Math.min(u,v,w)<0)continue;
    const y=u*a.y+v*b.y+w*c.y;
    if(y>height){height=y;anchor={j,k,l,u,v,w};}
  }
  if(!anchor)throw Error('Missing crown');
  const {j,k,l,u,v,w}=anchor;
  return point=>{
    skin.getVertexPosition(j,a);skin.getVertexPosition(k,b);skin.getVertexPosition(l,c);
    return point.copy(a).multiplyScalar(u).addScaledVector(b,v).addScaledVector(c,w).applyMatrix4(skin.matrixWorld);
  };
}
const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);};

// Palm coordinates are calibrated on each rig: +Y along the fingers, +Z
// through the soft side. The exported wrist axes differ between the two.
function petArm(actor){
  const b=actor.bones,arm=b.LeftArm,elbow=b.LeftForeArm,wrist=b.LeftHand;
  const vec=()=>arm.position.clone().setScalar(0),quat=()=>arm.quaternion.clone().identity();
  const x=vec(),y=vec(),z=vec(),basis=arm.matrix.clone();
  const knuckle=f=>b['LeftHand'+f+'1'].position;
  const frame=q=>{
    y.normalize();z.crossVectors(x,y).normalize();x.crossVectors(y,z).normalize();
    return q.setFromRotationMatrix(basis.makeBasis(x,y,z));
  };
  x.subVectors(knuckle('Pinky'),knuckle('Index'));
  y.copy(knuckle('Middle')).addScaledVector(knuckle('Index'),.4).addScaledVector(knuckle('Ring'),.3);
  const palm=frame(quat()),inverse=palm.clone().invert();
  const digits=['Index','Middle','Ring','Pinky','Thumb'].map(name=>{
    const key='LeftHand'+name;
    return [1,2,3].map(i=>{
      const bone=b[key+i];
      return {bone,rest:bone.quaternion.clone(),axis:b[key+(i+1)].position.clone().normalize()};
    });
  });
  // Palm surface depth in mm sampled by casting through AvatarBody at
  // six positions along the stroke. Keep a 1 mm allowance for the coat.
  const profile=actor.id===15?[22,21.5,21.2,21.6,22.5,23]:[19.2,19.7,21.1,22.8,22.4,21.4];
  const lengths=[elbow.position.length(),wrist.position.length()];
  const upper=quat(),fore=quat(),hand=quat(),turn=quat(),local=quat(),world=quat();
  const twist=[b.LeftForeArm1,b.LeftForeArm2].filter(Boolean);
  const start=vec(),dir=vec(),pole=vec(),delta=vec(),axis=vec(),goal=vec(),target=vec(),from=vec();
  function fingers(press){
    for(let i=0;i<digits.length;i++){
      local.identity();
      for(let j=0;j<3;j++){
        const {bone,axis,rest}=digits[i][j];
        const curl=.12+j*.28+i*.041+press*(.085+.08*j);
        if(i===4)goal.set(-.86+j*.15,.69,.26+j*.18);
        else goal.set((i-1.15)*.084,Math.cos(curl),Math.sin(curl));
        goal.normalize().applyQuaternion(palm).applyQuaternion(turn.copy(local).invert());
        from.copy(axis).applyQuaternion(rest);
        bone.quaternion.multiplyQuaternions(turn.setFromUnitVectors(from,goal),rest);
        local.multiply(bone.quaternion);
      }
    }
  }
  return (point,normal,stroke,press,lift)=>{
    // Slide the pads along the fur. Rotate the fingers to ease around the
    // back of the skull as the wrist lowers. Solve in the same world frame.
    y.set(1,0,-.64).addScaledVector(normal,-normal.x+.64*normal.z);
    x.crossVectors(normal,y);
    frame(hand);
    const t=(1-stroke)*5,j=Math.min(4,Math.floor(t));
    const depth=profile[j]+(profile[j+1]-profile[j])*(t-j);
    goal.set(0,.106-.045*stroke,(depth+1)*.001).applyQuaternion(hand);
    target.subVectors(point,goal).addScaledVector(normal,lift);
    hand.multiply(inverse);
    arm.getWorldPosition(start);
    dir.subVectors(target,start);
    const [a,b]=lengths,d=Math.max(Math.abs(a-b)+.001,Math.min(a+b-.001,dir.length()));
    dir.normalize();
    const reach=(d*d+a*a-b*b)/(2*d);
    const drop=Math.sqrt(Math.max(0,a*a-reach*reach));
    pole.set(-.79,-.55,.7);
    pole.addScaledVector(dir,-pole.dot(dir)).normalize();
    delta.copy(dir).multiplyScalar(reach).addScaledVector(pole,drop);
    axis.subVectors(target,start).sub(delta).normalize();
    arm.parent.getWorldQuaternion(world);
    upper.multiplyQuaternions(world,arm.quaternion);
    from.copy(elbow.position).normalize().applyQuaternion(upper);
    upper.premultiply(turn.setFromUnitVectors(from,delta.normalize()));
    arm.quaternion.multiplyQuaternions(world.invert(),upper);
    fore.multiplyQuaternions(upper,elbow.quaternion);
    from.copy(wrist.position).normalize().applyQuaternion(fore);
    fore.premultiply(turn.setFromUnitVectors(from,axis));
    // Spread the palm's pronation over the forearm twist chain.
    turn.copy(fore).multiply(wrist.quaternion).invert().premultiply(hand);
    const k=turn.x*axis.x+turn.y*axis.y+turn.z*axis.z;
    turn.set(axis.x*k,axis.y*k,axis.z*k,turn.w).normalize();
    local.copy(fore).invert().multiply(turn).multiply(fore).invert();
    for(const bone of twist)bone.quaternion.premultiply(world.identity().slerp(local,1-bone.position.length()/b));
    fore.premultiply(turn);
    elbow.quaternion.multiplyQuaternions(local.copy(upper).invert(),fore);
    // Share axial roll with the upper arm so the sleeve cannot collapse
    // around a single joint. The shoulder, wrist and elbow stay in place.
    from.copy(elbow.position).normalize();
    const e=elbow.quaternion,roll=e.x*from.x+e.y*from.y+e.z*from.z;
    turn.set(from.x*roll,from.y*roll,from.z*roll,e.w).normalize();
    local.identity().slerp(turn,.64);
    arm.quaternion.multiply(local);e.premultiply(local.invert());
    wrist.quaternion.multiplyQuaternions(fore.invert(),hand);
    fingers(press);
  };
}

export async function createPetting(live,id,url,signal){
  const {petGuest}=await import(url('/static/portrait-player.js'));
  const {cat,head,neck,camera,scene,parts}=live;
  const surface=crown(cat,head);
  const ears=['earL_01','earR_01'].map(name=>{
    const bone=cat.getObjectByName(name);
    return {bone,rest:bone.quaternion.clone()};
  });
  const actor=await petGuest(live.api,id,url,signal);
  const {root,bones:b}=actor;
  const reach=petArm(actor);
  const save=[];
  root.traverse(o=>{if(o.isBone)save.push({bone:o,q:o.quaternion.clone()});});
  const lids=[];
  root.traverse(o=>{
    for(const side of ['Left','Right']){
      const i=o.morphTargetDictionary?.['eyeBlink'+side];
      if(i!=null)lids.push({values:o.morphTargetInfluences,i});
    }
  });
  const original=cat.scale.clone(),point=cat.position.clone(),normal=point.clone(),focus=point.clone();
  const restNeck=neck.position.clone();
  let start=0,until=0;
  let entered=0;
  function pat(now){
    if(now>until)start=now;
    until=Math.max(until,now+4.1);
  }
  let mounted=false;
  return {id,pat,actor,point,normal,focus,
    mount(now){
      mounted=true;original.copy(cat.scale);scene.add(root);
      cat.scale.copy(original).multiplyScalar(.91);
      root.position.set(-.316,id===15?-.66:-.715,-.044);
      root.rotation.y=.42;
      entered=now;pat(now);
    },
    restore(){neck.position.copy(restNeck);for(const {bone,rest} of ears)bone.quaternion.copy(rest);},
    draw(time,still,side){
      cat.position.set(.414,.050,-.106);
      cat.rotation.set(0,-.87,0);
      const age=still?.6:Math.max(0,time-start);
      const elapsed=still?0:time;
      const phase=age%1.88;
      const rest=still?1:ease((until-time)/.55);
      const touch=still?1:ease((time-entered)/.58);
      const glide=(.5-.5*Math.cos(phase*2*Math.PI/1.88))*rest;
      const press=touch*(.45+.2*rest+.35*glide);
      const blink=ease((phase-.52)/.38)*ease((1.68-phase)/.54)*touch*rest;
      // Lean into the palm, tip the ears out of the path and follow the
      // stroke with a delayed tail curl. All offsets are on the idle pose.
      const [left,right,tail,tip]=parts;
      for(const {bone,rest} of parts)rest.copy(bone.quaternion);
      restNeck.copy(neck.position);
      neck.position.y+=.021*press;
      neck.position.x+=.012*side;
      neck.rotateX(-.17-.19*press);
      head.rotateY(.19-.12*press+.13*side);
      head.rotateX(-.04-.16*press);
      head.rotateZ(.06*press-.15*side);
      for(const {bone,rest} of ears)rest.copy(bone.quaternion);
      ears[0].bone.rotateZ(-.255*touch);
      ears[1].bone.rotateZ(.255*touch);
      left.bone.rotateZ(-.23*touch);
      right.bone.rotateZ(.23*touch);
      tail.bone.rotateX(.28*press);tail.bone.rotateY(.14*press*Math.sin(3.3*age));
      tip.bone.rotateY(.45*press*Math.sin(3.3*age-.8));
      live.coat.blink.value=Math.max(.08+.1*press,blink,.83*ease((age%5.6-4.5)/.14)*ease((4.94-age%5.6)/.22));
      live.coat.alert.value=.15*(1-press);
      live.coat.gaze.value[0]=-.055+.07*side;
      live.coat.gaze.value[1]=.105+.036*press;
      cat.updateMatrixWorld(true);
      head.getWorldPosition(focus);
      surface(point);
      normal.set(0,1,0).transformDirection(head.matrixWorld);
      for(const {bone,q} of save)bone.quaternion.copy(q);
      const breath=Math.sin(elapsed*1.87);
      b.Spine.rotateX(.12+.008*breath);
      b.Spine1.rotateZ(-.106-.035*press);
      b.Spine2.rotateY(.07+.084*press);
      b.Spine2.rotateX(.10+.034*press);
      b.Neck.rotateY(.20);
      b.Head.rotateX(.136+.058*press+.016*breath);
      b.Head.rotateY(.225+.085*press);
      b.Head.rotateZ(-.053+.029*glide);
      for(const eye of [b.LeftEye,b.RightEye]){
        eye.rotateX(.095+.012*breath);eye.rotateY(.16);
      }
      const eyeAge=(elapsed+1.1)%3.71;
      for(const {values,i} of lids)values[i]=ease(eyeAge/.08)*ease((.215-eyeAge)/.12);
      reach(point,normal,glide*touch,press,.051*(1-touch));
      live.fill.intensity=1.84;live.rim.intensity=1.48;
      camera.position.set(.01,.91,1.59);
      camera.lookAt(0,.754,0);
    },
    close(){actor.close();if(mounted){live.fill.intensity=1.13;cat.scale.copy(original);cat.position.setScalar(0);}}
  };
}
