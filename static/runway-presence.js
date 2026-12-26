// Add breathing and a relaxed arm chain over the authored weight transfer.
// Leave the pelvis, legs and both foot contacts under clip control.
const smooth=x=>x<=0?0:x>=1?1:x*x*x*(10+x*(-15+6*x));
const pulse=(t,start,peak,end)=>smooth((t-start)/(peak-start))*smooth((end-t)/(end-peak));
const hold=(t,start,inEnd,outStart,end)=>smooth((t-start)/(inEnd-start))*smooth((end-t)/(end-outStart));
// Close quickly, hold for a frame, then ease open. A continuous envelope
// also gives the low-frame-rate renderer a chance to sample full closure.
const blinkAt=(t,at,width)=>hold((t-at)/width,-.08,0,.022,.174);

// Interpolate all three lights from the last displayed frame. A second tap
// can redirect a fade without a jump, even on the software renderer.
export function lightBlend(presets) {
  const channels=['key','fill','edge'];
  const copy=()=>Object.fromEntries(channels.map(k=>[k,presets[0][k].slice()]));
  const from=copy(), current=copy();
  let target, elapsed=1;
  return {
    set(index,animate) {
      const next=presets[index]||presets[0];
      if(target===next && animate)return;
      for(const k of channels)for(let i=0;i<3;i++)from[k][i]=current[k][i];
      elapsed=target&&animate?0:1;
      target=next;
    },
    sample(dt,moving) {
      if(!target)return presets[0];
      elapsed=moving?Math.min(1,elapsed+dt/.56):1;
      const mix=smooth(elapsed);
      for(const k of channels)for(let i=0;i<3;i++){
        const end=target[k][i], start=from[k][i];
        current[k][i]=elapsed===1?end:start+(end-start)*mix;
      }
      return current;
    }
  };
}

export function presenceFor(root,id,notify) {
  const joint=name=>root.getObjectByName('L'+id+'_'+name);
  const pelvis=joint('Pelvis'), spine=joint('Spine'), chest=joint('Chest');
  const neck=joint('Neck'), head=joint('Head');
  const browL=joint('Brow_L'), browR=joint('Brow_R');
  const lipL=joint('Lip_L'), lipR=joint('Lip_R');
  const arms=['R','L'].map((side,i)=>({
    sign:i?1:-1, collar:joint('Collar_'+side), shoulder:joint('Shoulder_'+side),
    elbow:joint('Elbow_'+side), forearm:joint('Forearm_'+side), wrist:joint('Wrist_'+side),
    swing:0, tip:0
  })).filter(a=>a.shoulder&&a.elbow&&a.wrist);
  // The gesture rig already restores the face, neck, chest and left arm.
  // Three's mixer may skip writing a static track on dt=0 redraws.
  const right=arms.find(a=>a.sign<0);
  const extra=[spine,right?.collar,right?.shoulder,right?.elbow,right?.forearm,right?.wrist]
    .filter(Boolean).map(bone=>({bone,base:bone.quaternion.clone()}));
  const direction=id%3===1?1:-1;
  const period=9.4+(id*1.59)%5.1;
  const offset=(id*3.75)%period;
  let focus=0, approach=3, near=false, applied=false, age=0;
  let elapsed=0, blink=0, heading, lagYaw=0;
  function before(){
    if(!applied)return;
    for(const {bone,base} of extra)bone.quaternion.copy(base);
    applied=false;
  }
  function pose(dt,clock,walk,zoom,enabled,motion=0) {
    if(!enabled){age=elapsed=blink=lagYaw=0;heading=undefined;return 0;}
    // Time never advances on a resize, a pause or a pointer redraw.
    if(dt>0){
      elapsed+=dt;
      // Let the head trail a drag slightly. Use the shortest arc across
      // the angle seam and ignore camera resets and full pose changes.
      const angle=root.rotation?.y||0;
      const diff=angle-(heading??angle);
      heading=angle;
      const turn=Math.atan2(Math.sin(diff),Math.cos(diff));
      lagYaw=Math.abs(turn)>.8||motion>1 ? 0 :
        Math.max(-.067,Math.min(.067,lagYaw*Math.exp(-dt*8)-.17*turn));
      if(zoom>1.5&&!near){near=true;approach=0;}
      if(zoom<1.2)near=false;
      approach+=dt;
      focus+=((near?1:0)-focus)*(1-Math.exp(-dt*4));
      // Yield to an authored gesture over its cross-fade. A redraw at
      // the moment of selection must still match the last visible pose.
      age=motion>1 ? Math.max(0,age-dt/.38) : Math.min(1,age+dt/.58);
    }
    const t=(elapsed+offset)%period;
    // A blink often accompanies a shift of attention. Vary the third
    // interval between turns, without random jumps on pause or redraw.
    const cycle=Math.floor((elapsed+offset)/period);
    const timing=Math.sin(id+cycle*2.41);
    const last=(period+6.97)*.5+.48*timing;
    blink=Math.max(blinkAt(t,1.84+.07*timing,.94),
      blinkAt(t,5.13-.09*timing,1.02+.1*timing),
      blinkAt(t,last,1.08),
      (cycle+id)%4===0?.79*blinkAt(t,last+.36,.88):0);
    if(elapsed<.6)blink*=smooth((elapsed-.3)/.3);
    const weight=smooth(age);
    if(weight===0)return 0;
    for(const {bone,base} of extra)base.copy(bone.quaternion);
    applied=true;
    // A shorter inhale, a soft release, and small cadence variations.
    const phase=clock*(1.39+.054*(id%5))+offset+.16*Math.sin(clock*.73+id);
    const breath=(Math.sin(phase)-.13*Math.sin(2*phase))*(1-.47*walk);
    const trailing=Math.sin(phase-.32)*(1-.47*walk);
    const idle=1-walk;
    // Keep the head over the supporting foot and let the ribcage settle
    // against the transfer already keyed into the pelvis.
    const support=Math.tanh((pelvis?.position.x||0)*66);
    const lean=weight*support*(.021-.011*walk);
    const attention=direction*(1-.85*focus)*(1-.60*walk);
    // Acquire a target, hold it steady as the head catches up, then
    // return the gaze before the neck unwinds. Small corrective glances
    // leave the face mostly still between turns, especially in close-up.
    const eyes=attention*(hold(t,.66,.82,1.8,1.99)-.77*hold(t,5.08,5.26,6.49,6.68));
    const look=attention*(hold(t,.82,1.53,1.87,2.95)-.77*hold(t,5.23,5.92,6.44,7.39));
    const adjust=direction*(.097*hold(t,3.34,3.49,3.94,4.14)-.074*hold(t,7.53,7.67,8.18,8.39));
    const nod=pulse(approach,.14,.52,1.11)-.19*pulse(approach,.54,.98,1.6);
    const smile=pulse(approach,.02,.76,2.53);
    const lift=weight*Math.min(1,pulse(t,6.38,6.84,7.62)+smile);
    const soften=.24*idle*(1-smile)*pulse(t,6.76,7.39,8.89);
    // Soften the mechanical sweep of the base idle and let the eyes
    // find the target a fraction of a second before each turn.
    const scan=idle*(neck.quaternion.y+head.quaternion.y);
    const follow=weight*idle*lagYaw;
    const yaw=.8*follow+weight*(.093*look-(.67+.76*focus)*scan);
    spine?.rotateZ(-lean);
    spine?.rotateX(-.006*weight*breath);
    chest.rotateX(weight*(-.013*breath+.006*nod));
    chest.rotateZ(.44*lean);
    chest.rotateY(.012*weight*look+.2*follow);
    neck.rotateX(weight*(.008*trailing+.016*nod));
    neck.rotateZ(.29*lean);
    neck.rotateY(.34*yaw);
    head.rotateX(weight*(.009*trailing+.039*nod-.012*look));
    head.rotateY(.66*yaw);
    head.rotateZ(.24*lean+weight*(-.016*look+.011*direction*smile));
    browL?.rotateX(-.058*lift);
    browR?.rotateX(-.044*lift);
    lipL?.rotateX(-.081*weight*(smile+soften));
    lipR?.rotateX(-.066*weight*(smile+soften));
    for(const a of arms){
      const {sign,collar,shoulder,elbow,forearm,wrist}=a;
      // Follow the actual arm swing, including a partial walk blend.
      // Elbow and hand arrive in order, independent of display rate.
      const drive=2*shoulder.quaternion.x;
      if(dt>0){
        a.swing+=(drive-a.swing)*(1-Math.exp(-dt*12));
        a.tip+=(a.swing-a.tip)*(1-Math.exp(-dt*9));
      }
      const lag=a.tip-drive;
      const settle=idle*(sign===direction?pulse(t,1.25,2.66,4.95):pulse(t,5.5,6.95,8.94));
      const rise=weight*(.015*breath+.004*sign*trailing+.017*settle);
      collar?.rotateZ(sign*rise);
      collar?.rotateY(sign*weight*(.011*breath+.068*drive));
      shoulder.rotateZ(-sign*.69*rise+.48*lean);
      shoulder.rotateX(weight*(.022+.014*trailing+.022*settle));
      // Let the resting arm hang with a soft bend without locking
      // straight through the back of the elbow.
      elbow.rotateX(weight*(-.074-.036*walk-.058*settle+.29*a.swing+.11*lag));
      forearm?.rotateY(sign*weight*(.019*trailing+.043*settle+.18*lag));
      wrist.rotateX(weight*(.013*trailing+.025*settle+.36*lag));
      wrist.rotateZ(-sign*weight*(.007*breath+.022*settle));
    }
    return weight*(.46*eyes-.30*look+adjust)-1.45*follow;
  }
  const layer={pose,before,get blink(){return blink;}};
  if(!notify)return layer;
  const hip=joint('Hip_L'), knee=joint('Knee_L');
  const foot=joint('Foot_R'), toe=joint('Toe_R');
  const points=[[0,0],[0,0],[0,0]];
  // Both renderers use a camera looking down -Z. Express the projection
  // in heights from the centre line and top edge of the unscaled figure.
  // MatrixWorld already includes all turns, weight transfers and steps.
  function project(out,camera,x,y,z) {
    const scale=.5*camera.projectionMatrix.elements[5]/(camera.position.z-z);
    out[0]=(x-camera.position.x)*scale;
    out[1]=.5+(camera.position.y-y)*scale;
  }
  function sample(out,camera,from,to,k) {
    const a=from.matrixWorld.elements,b=to.matrixWorld.elements;
    project(out,camera,
      a[12]+k*(b[12]-a[12]),a[13]+k*(b[13]-a[13]),a[14]+k*(b[14]-a[14]));
  }
  function landmarks(camera) {
    const m=chest.matrixWorld.elements;
    project(points[0],camera,
      m[12]-.052*m[0]+.031*m[4]+.023*m[8],
      m[13]-.052*m[1]+.031*m[5]+.023*m[9],
      m[14]-.052*m[2]+.031*m[6]+.023*m[10]);
    sample(points[1],camera,hip,knee,.44);
    sample(points[2],camera,foot,toe||foot,.41);
    notify(points,id);
  }
  layer.landmarks=landmarks;
  return layer;
}
