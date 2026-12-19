// A small layer on top of Idle. gestureRig.before() restores these joints
// before every mixer update, including redraws caused by a camera change.
// Leave the hip and both leg chains entirely to the authored animation.
const smooth=x=>x<=0?0:x>=1?1:x*x*(3-2*x);
const pulse=(t,start,peak,end)=>smooth((t-start)/(peak-start))*smooth((end-t)/(end-peak));

export function presenceFor(root,id,notify) {
  const joint=name=>root.getObjectByName('L'+id+'_'+name);
  const chest=joint('Chest'), neck=joint('Neck'), head=joint('Head');
  const browL=joint('Brow_L'), browR=joint('Brow_R');
  const lipL=joint('Lip_L'), lipR=joint('Lip_R');
  const direction=id%2?1:-1;
  const period=9.4+(id*1.59)%5.1;
  const offset=(id*3.75)%period;
  let focus=0, approach=3, near=false;
  function pose(dt,clock,walk,zoom,enabled) {
    if(!enabled)return 0;
    // Greet a close camera just once. Rotating, resizing or repainting a
    // paused frame must never retrigger or advance a facial expression.
    if(dt>0) {
      if(zoom>1.5&&!near) { near=true; approach=0; }
      if(zoom<1.2)near=false;
      approach+=dt;
      focus+=((near?1:0)-focus)*(1-Math.exp(-dt*4));
    }
    const weight=(1-walk)*smooth(clock/.45);
    if(weight<.001)return 0;
    const t=(clock+offset)%period;
    // A slow exhale and a glance that leads the neck. Each character has a
    // different resting cadence independent of the repeating base clip.
    const breath=weight*pulse(t,.1,1.65,4.15);
    const glance=direction*weight*(1-.8*focus);
    const yaw=glance*pulse(t,3.9,4.68,6.85);
    const eyes=glance*pulse(t,3.76,4.1,6.26);
    const nod=weight*(pulse(approach,.14,.45,.94)-.22*pulse(approach,.46,.90,1.42));
    const smile=weight*pulse(approach,.02,.68,2.53);
    const lift=weight*pulse(t,6.38,6.74,7.44)+smile;
    chest.rotateX(-.010*breath+.008*nod);
    chest.rotateY(.010*yaw);
    neck.rotateX(.008*breath+.020*nod);
    neck.rotateY(.027*yaw);
    head.rotateX(.042*nod);
    head.rotateY(.05*yaw);
    head.rotateZ(-.019*yaw+.013*direction*smile);
    browL?.rotateX(-.058*lift);
    browR?.rotateX(-.044*lift);
    lipL?.rotateX(-.081*smile);
    lipR?.rotateX(-.066*smile);
    return .32*eyes-.19*yaw;
  }
  if(!notify)return {pose};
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
  return {pose,landmarks};
}
