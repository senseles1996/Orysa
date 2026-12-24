// The local GLB can have any valid idle animation. Use the additional
// anatomical layers only on a recognized studio skeleton, in metres, Y up.
const {min,max,cos,sin,hypot,sqrt,PI}=Math;
const smooth=x=>{x=min(1,max(0,x));return x*x*(3-2*x);};
const pulse=(t,a,b,c)=>smooth((t-a)/(b-a))*smooth((c-t)/(c-b));
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const length=v=>hypot(v[0],v[1],v[2]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=v=>{const n=length(v)||1;return v.map(x=>x/n);};
function multiply(dst,a,b) {
  for(let i=0;i<16;i+=4)for(let j=0;j<4;j++)
    dst[i+j]=a[j]*b[i]+a[4+j]*b[i+1]+a[8+j]*b[i+2]+a[12+j]*b[i+3];
}
function point(m,v) {
  return [0,1,2].map(k=>m[k]*v[0]+m[k+4]*v[1]+m[k+8]*v[2]+m[k+12]);
}
function place(m,p,d) {
  for(let i=0;i<3;i++)m[i+12]=d[i]-m[i]*p[0]-m[i+4]*p[1]-m[i+8]*p[2];
}
// Interpolate a rotation, not the three axes independently. Opposing
// directions otherwise collapse halfway through a cancelled salsa turn.
function orientation(m) {
  const d=m[0]+m[5]+m[10];
  if(d>0){
    const s=2*sqrt(1+d);
    return [(m[6]-m[9])/s,(m[8]-m[2])/s,(m[1]-m[4])/s,s/4];
  }
  const i=m[0]>m[5]?(m[0]>m[10]?0:2):(m[5]>m[10]?1:2);
  const j=(i+1)%3,k=(i+2)%3,s=2*sqrt(1+m[i*5]-m[j*5]-m[k*5]),q=[];
  q[i]=s/4;q[j]=(m[4*i+j]+m[4*j+i])/s;q[k]=(m[4*i+k]+m[4*k+i])/s;
  q[3]=(m[4*j+k]-m[4*k+j])/s;
  return q;
}
function rotateMatrix(m,x,y,z,w) {
  const s=2/(x*x+y*y+z*z+w*w);
  m[0]=1-s*(y*y+z*z);m[1]=s*(x*y+z*w);m[2]=s*(x*z-y*w);
  m[4]=s*(x*y-z*w);m[5]=1-s*(x*x+z*z);m[6]=s*(y*z+x*w);
  m[8]=s*(x*z+y*w);m[9]=s*(y*z-x*w);m[10]=1-s*(x*x+y*y);
}
// Shortest rotation from the bind axis to an IK segment. Neither leg
// segment is allowed to reverse, so the half-angle denominator stays positive.
function aim(bone,end,a,b) {
  const m=bone.out, d=unit(sub(b,a)), v=unit(sub(end,bone.origin));
  const [x,y,z]=cross(v,d), k=1/max(.001,1+v[0]*d[0]+v[1]*d[1]+v[2]*d[2]);
  m[0]=1-k*(y*y+z*z); m[1]=k*x*y+z; m[2]=k*x*z-y;
  m[4]=k*x*y-z; m[5]=1-k*(x*x+z*z); m[6]=k*y*z+x;
  m[8]=k*x*z+y; m[9]=k*y*z-x; m[10]=1-k*(x*x+y*y);
  place(m,bone.origin,a);
}
function roll(m,pitch,origin,target,yaw) {
  const c=cos(pitch),s=sin(pitch),a=cos(yaw),b=sin(yaw);
  m[0]=a;m[1]=0;m[2]=-b;
  m[4]=b*s;m[5]=c;m[6]=a*s;
  m[8]=b*c;m[9]=-s;m[10]=a*c;
  place(m,origin,target);
}

function legFor(parts,bones,side,height,ground) {
  const s=side>0?'_l':'_r';
  const thigh=bones['thigh'+s], calf=bones['calf'+s], foot=bones['foot'+s], ball=bones['ball'+s];
  const hip=thigh.origin,knee=calf.origin,ankle=foot.origin,toe=ball.origin;
  const upper=length(sub(hip,knee)),lower=length(sub(knee,ankle));
  if(min(upper,lower)<.12*height||max(upper,lower)>.32*height)return null;
  // Only the bottom of the foot can make contact. Retain its actual skin
  // weights so bending the toes doesn't cause the arch to penetrate the floor.
  const sole=[];
  for(const {xyz,joints,weights} of parts)for(let i=0,j=0;i<xyz.length;i+=3,j+=4) {
    if(xyz[i+1]>ground+height*.084)continue;
    let w=0,total=0;
    for(let n=j;n<j+4;n++) {
      if(joints[n]===ball.index)w+=weights[n];
      if(joints[n]===foot.index||joints[n]===ball.index)total+=weights[n];
    }
    if(total>.999)sole.push(xyz[i+1],xyz[i+2],w,xyz[i]);
  }
  if(!sole.length)return null;
  const contact=new Float32Array(sole);
  // Start with one foot slightly forward and the other turned out.
  // Both targets stay fixed while the hips move above them.
  const rest=[ankle[0]-height*(side>0?.002:-.011),ankle[1],ankle[2]-side*height*.016];
  const chain=[thigh,calf,foot,ball],local=new Float32Array(16);
  local[15]=1;
  // A knee must follow its thigh even when the two world rotations
  // straddle 180 degrees. Sample the rotation relative to each parent.
  function angles(pelvis) {
    return chain.map(({out},i)=>{
      const parent=i?chain[i-1].out:pelvis;
      for(let j=0;j<12;j+=4)for(let k=0;k<3;k++){
        const p=k*4;
        local[j+k]=parent[p]*out[j]+parent[p+1]*out[j+1]+parent[p+2]*out[j+2];
      }
      return orientation(local);
    });
  }
  let target,pitch,bend,yaw;
  function drop(pelvis) {
    const [dx,dy,dz]=sub(point(pelvis,hip),target);
    return dy-sqrt(max(0,(upper+lower-.002)**2-dx*dx-dz*dz));
  }
  return {
    snapshot(){return angles(bones.pelvis.out).map(origin=>({origin}));},
    // Pick the lowest skinned point of this shoe, including toe roll.
    support() {
      const a=foot.out,b=ball.out;
      let lowest=Infinity;
      for(let i=0;i<contact.length;i+=4){
        const y=contact[i],z=contact[i+1],w=contact[i+2],x=contact[i+3];
        const heel=x*a[1]+y*a[5]+z*a[9]+a[13];
        const tip=x*b[1]+y*b[5]+z*b[9]+b[13];
        lowest=min(lowest,heel+w*(tip-heel));
      }
      return lowest;
    },
    // IK bypasses the local quaternion path. Blend each direction and
    // re-anchor the next segment at its parent's transformed joint so
    // switching in mid-stride cannot disconnect a knee or shorten a shin.
    blend(start,f,pelvis,goal){
      let parent=pelvis;
      const targets=angles(goal);
      for(const [i,b] of chain.entries()){
        const m=b.out,track=start[i],q=targets[i];
        const ref=track.last||track.origin;
        if(q.reduce((dot,x,j)=>dot+x*ref[j],0)<0)for(let j=0;j<4;j++)q[j]*=-1;
        track.last=q;
        rotateMatrix(local,...q.map((x,j)=>track.origin[j]*(1-f)+x*f));
        multiply(m,parent,local);
        place(m,b.origin,point(parent,b.origin));
        parent=m;
      }
    },
    // Linear stance relative to a moving ground. Hermite swing matches its
    // velocity at both ends. Roll onto the heel, then pivot over the ball.
    plant(phase,pelvis) {
      yaw=0;
      const u=max(0,(phase-.6)/.4), stride=(.27-phase+smooth(u))*.40*height;
      pitch=.44*smooth((phase-.36)/.29)-.62*smooth((phase-.67)/.295)
        -.18*(1-smooth(phase/.14));
      bend=-.38*smooth((phase-.39)/.23)*(1-smooth((phase-.62)/.19));
      const c=cos(pitch),s=sin(pitch),ct=cos(pitch+bend),st=sin(pitch+bend);
      const shift=(toe[1]-ankle[1])*c-(toe[2]-ankle[2])*s;
      let lowest=Infinity;
      for(let i=0;i<contact.length;i+=4) {
        const y=contact[i],z=contact[i+1],w=contact[i+2];
        const a=(y-ankle[1])*c-(z-ankle[2])*s;
        const b=shift+(y-toe[1])*ct-(z-toe[2])*st;
        lowest=min(lowest,a+w*(b-a));
      }
      const lift=height*.034*sin(PI*u)**2;
      target=[ankle[0]-side*height*.033,ground+lift-lowest,ankle[2]+stride];

      // Limit the shared pelvis height by the reach of either leg.
      return drop(pelvis);
    },
    stand(pelvis) {
      pitch=bend=0;
      yaw=side>0?.158:.038;
      target=rest;
      return drop(pelvis);
    },
    solve(pelvis) {
      const a=point(pelvis,hip),v=sub(target,a),r=max(.0001,length(v)),dir=unit(v);
      const along=(r*r+upper*upper-lower*lower)/(2*r);
      const ahead=sqrt(max(0,upper*upper-along*along));
      const forward=unit(cross(cross(dir,[(target===rest?.36:.105)*side,0,1]),dir));
      const b=a.map((x,i)=>x+dir[i]*along+forward[i]*ahead);
      aim(thigh,knee,a,b);
      aim(calf,ankle,b,target);
      roll(foot.out,pitch,ankle,target,yaw);
      roll(ball.out,pitch+bend,toe,point(foot.out,toe),yaw);
    }
  };
}

// Measured gesture samples use the same four channels and timing as the
// runway editor (yaw, pitch, roll and shoulder inclination, at 8 Hz).
function sample(clip,t,k,stride=4) {
  if(clip?.length!==24*stride||t<0||t>=3.46)return 0;
  const u=min(t*8,23),i=Math.floor(u),f=u-i;
  const read=n=>(Number(clip[min(23,max(n,0))*stride+k])||0)/100;
  const a=read(i-1),b=read(i),c=read(i+1),d=read(i+2);
  const v=b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)));
  return min(1,max(-1,v))*smooth(t/.25)*smooth((3.46-t)/.59);
}

// One clock drives the rib cage, shirt and facial controls. Sample it by
// time rather than frame number so even the slower software path stays in
// sync. In a pair, +1 is the person on the left, looking right at a partner.
export function presenceAt(t,mode=0,side=0,attention=0) {
  const offset=side<0?1.93:0;
  const rhythm=t*(side<0?1.45:1.58)+offset+.19*sin(.71*t+offset)+.24*sin(.33*t);
  const breath=.58*sin(rhythm)+.105*sin(2*rhythm-.45);
  const clock=(t+.28*sin(.59*t)+offset)%16.6;
  const blink=max(pulse(clock,2.2,2.277,2.42),pulse(clock,5.43,5.51,5.66),
    pulse(clock,9.8,9.88,10.02),pulse(clock,10.1,10.17,10.32),pulse(clock,14.28,14.36,14.5));
  // Eyes acquire a target before the neck turns. The small corrective
  // shifts settle on the target rather than drifting continuously.
  const lookAt=(u,at,end)=>smooth((u-at)/.105)*smooth((end-u)/.143);
  const phase=t%6.8;
  const follow=mode===4?lookAt(phase,.17,1.77)-.72*lookAt(phase,2.92,4.41):0;
  const fix=lookAt(clock,.79,1.35)-.81*lookAt(clock,4.2,4.78)+.86*lookAt(clock,8.8,9.6)
    -.84*lookAt(clock,11.1,11.53)+.72*lookAt(clock,15.06,16.23);
  const gaze=mode===5||mode===2?0:min(1,max(-1,follow+.28*fix+attention*6));
  if(mode>=8&&mode<=11) {
    const smile=mode<10?.56*(.5-.5*cos(t*1.85+offset))**2:.68*pulse(t%(mode===10?6.8:6.1),.18,.76,2.72);
    return {breath,blink,gaze,yaw:0,pitch:0,lean:0,smile,brow:.34*smile};
  }
  // Keep scripted and recorded expressions on their original timeline.
  if(mode!==0&&mode!==14)return {breath,blink,gaze,yaw:0,pitch:0,lean:0,smile:0,brow:0};
  const idle=t+.38*sin(.34*t), rest=idle%16.6;
  const check=pulse(rest,1.41,2.12,3.52);
  const reply=pulse(rest,1.97,2.67,4.03);
  const look=side<0?reply:check;
  const aside=pulse(clock,6.91,7.68,8.65);
  const returnLook=side<0?pulse(rest,11.6,12.41,13.57):pulse(rest,12.23,13.05,14.14);
  const drift=.012*sin(.93*t+offset)+.007*sin(1.71*t+2*offset);
  // Direct manipulation takes precedence over a spontaneous glance.
  const free=1-smooth(Math.abs(attention)/.086);
  const yaw=(side||1)*free*((side ? .184 : .106)*look-.079*aside+.116*returnLook);
  const pitch=free*(.031*aside-.014*look+.025*pulse(clock,3.25,3.61,4.12));
  const smile=.26*pulse(clock,3.8,4.71,6.83)+.19*returnLook;
  const lead=lookAt(rest,side<0?1.82:1.26,side<0?2.62:2.14)-.69*lookAt(clock,6.76,7.59)
    +.76*lookAt(rest,side<0?11.45:12.08,side<0?12.53:13.06);
  return {breath,blink,yaw,pitch,lean:drift,brow:.16*look+.09*aside,smile,
    gaze:min(1,max(-1,gaze+(side||1)*free*.82*lead))};
}

export function motionFor(model,readClip) {
  const {parents,translations,rotations,inverse,tracks,duration,names=[]}=model.rig;
  const q=rotations.slice(),local=new Float32Array(16),result=new Float32Array(inverse.length);
  const bones=Array.from(parents,(parent,index)=>{
    const bind=inverse.subarray(index*16,index*16+16);
    const origin=[0,4,8].map(i=>-(bind[i]*bind[12]+bind[i+1]*bind[13]+bind[i+2]*bind[14]));
    return {parent,index,origin,bind,world:new Float32Array(16),out:result.subarray(index*16,index*16+16)};
  });
  const map=Object.fromEntries(bones.map(b=>[names[b.index],b]));
  const valid=names.length>=53&&new Set(names).size===names.length&&
    ['Root','pelvis','spine_01','spine_02','spine_03','neck_01','head',
      ...['thigh','calf','foot','ball','clavicle','upperarm','lowerarm','hand'].flatMap(k=>[k+'_l',k+'_r'])]
      .every(key=>Object.hasOwn(map,key));
  const legs=valid?[1,-1].map(side=>legFor(model.parts,map,side,model.height,model.lo[1])):[];
  // Only lower arms on studio bodies authored with a wide A-pose. A
  // relaxed import or a user-supplied idle may already rest on the hips.
  const relaxed=valid&&legs.every(Boolean)&&['l','r'].every((s,i)=>{
    const [x,y]=sub(map['hand_'+s].origin,map['upperarm_'+s].origin);
    return map['Forearm_'+s.toUpperCase()]&&y<-.2*model.height&&
      x*(i?-1:1)>model.height*.09&&Math.abs(x)<model.height*.135;
  });
  local[15]=1;

  // Express a rotation around the avatar's bind-space X, Y or Z axis in
  // each joint's own local frame. The two body shapes have different rest axes.
  function rotate(name,axis,radians) {
    const bone=map[name];
    if(!bone||!radians)return;
    const i=4*bone.index,j=4*axis,b=bone.bind,s=sin(radians/2),w=cos(radians/2);
    const x=s*b[j],y=s*b[j+1],z=s*b[j+2];
    const a=q[i],c=q[i+1],d=q[i+2],e=q[i+3];
    q[i]=a*w+e*x+c*z-d*y;
    q[i+1]=c*w+e*y+d*x-a*z;
    q[i+2]=d*w+e*z+a*y-c*x;
    q[i+3]=e*w-a*x-c*y-d*z;
  }

  // The catalogue has one fewer spine link. Map tracks by anatomy, never
  // by the order of the GLB joints. Correct the A-pose on both sides of
  // the elbow so the hand follows the forearm instead of splaying out.
  const tracksByName=['pelvis','spine_01','spine_03','neck_01','head',
    ...['_l','_r'].flatMap(s=>['clavicle','upperarm','lowerarm','hand','thigh','calf','foot','ball'].map(k=>k+s))];
  const basePose=q.slice();
  function perform(clip) {
    const amount=clip.contact;
    if(!amount)return;
    basePose.set(q);
    for(let i=0;i<tracksByName.length;i++) {
      const name=tracksByName[i],bone=map[name],k=bone.index*4,b=bone.bind;
      const arm=i===6||i===14,elbow=i===7||i===15,wrist=i===8||i===16;
      const side=i<13?1:-1;
      const src=clip.q[i];
      const gain=i===3||i===4?.82:arm?.88:elbow?.94:wrist?.84:i===5||i===13?.8:1;
      const scalar=src.w+(src.w<0?-1:1)*(1/gain-1);
      const inv=1/(hypot(src.x,src.y,src.z,scalar)||1);
      const x=src.x*inv,y=src.y*inv,z=src.z*inv,w=scalar*inv;
      const u=b[0]*x+b[4]*y+b[8]*z,v=b[1]*x+b[5]*y+b[9]*z,r=b[2]*x+b[6]*y+b[10]*z;
      for(let j=0;j<4;j++)q[k+j]=rotations[k+j];
      if(relaxed&&elbow)rotate(name,2,side*.15);
      if(relaxed&&wrist)rotate(name,2,side*.33);
      const A=q[k],B=q[k+1],C=q[k+2],D=q[k+3];
      q[k]=A*w+D*u+B*r-C*v;
      q[k+1]=B*w+D*v+C*u-A*r;
      q[k+2]=C*w+D*r+A*v-B*u;
      q[k+3]=D*w-A*u-B*v-C*r;
      if(relaxed&&arm)rotate(name,2,-side*.15);
      if(relaxed&&elbow)rotate(name,2,-side*.33);
      if(relaxed&&wrist)rotate(name,2,-side*.14);
      if(amount<1){
        const dot=q[k]*basePose[k]+q[k+1]*basePose[k+1]+q[k+2]*basePose[k+2]+q[k+3]*basePose[k+3];
        const alpha=dot<0?-amount:amount;
        for(let j=k;j<k+4;j++)q[j]=basePose[j]*(1-amount)+alpha*q[j];
      }
    }
  }

  function layer(t,mode,tilt,clip,stride,emotes,life,weight,sit) {
    const phase=t%(mode===5?4.35:6.8), rec=mode===5?clip:null;
    const nod=mode===3?pulse(phase,.28,.59,.93)-.21*pulse(phase,.81,1,1.29)+.52*pulse(phase,1.14,1.32,1.7):0;
    const turn=u=>mode===4?.38*pulse(u,.32,1.18,2.92)-.26*pulse(u,3.07,4.04,5.3):0;
    const glance=turn(phase);
    const yaw=tilt+life.yaw+glance+sample(rec,phase,0)*.43+.008*sin(t*2.1)+.006*sin(t*3.21);
    const pitch=life.pitch+nod*.206+sample(rec,phase,1)*.237+.012*sin(t*1.71);
    const roll=sample(rec,phase,2)*.27-yaw*.099,shoulder=sample(rec,phase-.082,3)*.112;
    const walking=mode===1, step=walking?cos(2*PI*stride):0;
    const sway=walking?sin(2*PI*stride)*.025:life.lean+.008*sin(t*1.08);
    const smile=mode===7||mode===6?pulse(phase,.15,1.08,3.45):life.smile;
    const wave=mode===6?smooth((phase-.2)/.83)*(1-smooth((phase-2.52)/.89)):0;
    // Lean over the feet before the hips travel back, then settle upright.
    const reach=mode===14?pulse(t,.12,.69,1.59):0;
    rotate('spine_01',0,.31*reach+.052*sit);
    rotate('spine_02',0,.16*reach);
    rotate('neck_01',0,-.22*reach);
    rotate('pelvis',1,-step*.072);
    // The supporting hip rises slightly. Counter-rotate the rib cage so
    // the head stays above the feet as the other knee softens.
    rotate('pelvis',2,.046*weight);
    rotate('spine_01',2,-.094*weight);
    rotate('neck_01',2,(mode===5?.048:-.021)*weight);
    rotate('head',2,mode===0?-.039*weight:0);
    rotate('spine_01',1,step*.094);
    rotate('spine_01',2,sway);
    rotate('spine_02',2,-sway*.58);
    // Counter the small thoracic extension at the neck so the head does
    // not tip back on every breath.
    const inhale=life.breath*(mode===0?1:walking?.27:mode===5?0:.58);
    rotate('spine_02',0,walking?.04:-smile*.01-inhale*.014);
    rotate('spine_03',0,-.009*inhale);
    // The torso follows the gaze and then the neck. Distribute the
    // delayed turn across two vertebrae without changing the final aim.
    const trunk=.21*(yaw-glance+turn(phase-.155));
    const neck=.32*(yaw-glance+turn(phase-.062));
    rotate('spine_02',1,.35*trunk);
    rotate('spine_03',1,.65*trunk+.079*step);
    rotate('spine_03',2,shoulder*.74);
    rotate('neck_01',1,neck);
    rotate('neck_01',0,.31*pitch+.016*inhale);
    rotate('neck_01',2,.28*roll-.2*shoulder);
    rotate('head',1,yaw-trunk-neck);
    rotate('head',0,.69*pitch-smile*.037);
    rotate('head',2,.72*roll-.54*shoulder);
    if(map.Jaw) {
      const expr=k=>mode===5?sample(emotes,phase,k,6):0;
      const blink=life.blink;
      rotate('Jaw',0,expr(0)*.08+smile*.018);
      for(const [i,side] of ['L','R'].entries()) {
        const amount=min(1,smile*(i?.89:1)+expr(1+i));
        rotate('Lip_'+side,0,-.208*amount);
        rotate('Lip_'+side,1,(i?-1:1)*.078*amount);
        rotate('Brow_'+side,0,-.11*(expr(3)+nod*.49+smile*.67+life.brow));
        rotate('Lid_'+side,0,.075*min(1,expr(4+i)+blink+smile*.08));
      }
    }
    for(const side of [1,-1]) {
      const suffix=side>0?'_l':'_r',raise=side>0?wave:0;
      const settle=mode===0?.024*sin(1.14*t+.58*side)+.011*sin(.57*t+side):0;
      const ease=relaxed?1-raise:0;
      const swing=side*step, bend=walking?.27+.09*swing:.047+settle+ease*(.21-.036*side);
      rotate('clavicle'+suffix,0,-.22*settle);
      rotate('clavicle'+suffix,2,.065*raise+side*.019*inhale);
      rotate('upperarm'+suffix,2,.168*raise-.109*sit*side-(walking?.124:.066+.081*ease)*side);
      rotate('upperarm'+suffix,0,-.49*reach-.28*sit+.35*swing+.38*bend-.441*raise);
      // Flex toward the camera before rotating the palm out. Spread the
      // rotation over the arm to prevent wrist collapse under linear skinning.
      rotate('lowerarm'+suffix,0,-.505*sit-bend-1.393*raise);
      rotate('lowerarm'+suffix,1,-1.015*raise);
      const tuck=ease*side*(walking?.075:.17-.012*side+.28*settle);
      rotate('lowerarm'+suffix,2,.569*raise-tuck);
      const twist=-side*(walking?(relaxed?.46:.78):.22)*(1-raise)-.16*raise;
      const forearm=side>0?'Forearm_L':'Forearm_R';
      rotate(forearm,1,.58*twist);
      rotate(forearm,0,-.19*twist*side);
      rotate('hand'+suffix,1,twist);
      rotate('hand'+suffix,0,.18*sit+raise*(.04+.29*sin(8.4*phase)*pulse(phase,.74,1.52,3))+.6*settle);
      rotate('hand'+suffix,2,tuck+.055*ease*side+.684*raise);
      let d=0;
      for(const digit of ['thumb','index','middle','ring','pinky']) {
        for(let i=1;i<=3;i++) {
          const key=digit+'_0'+i+suffix;
          const flex=(walking?.135:.045)+.012*d+.015*sin(2.8*t-.24*d-.31*i+side*.87);
          // In the studio bind pose the palm faces the thigh. Flex the
          // digits across the palm with a progressively deeper ulnar curl.
          const curl=d===0?.067:(.15+.038*d+.034*sin(t*1.82+side-.19*d))*(i===2?1.35:i===3?.65:1);
          rotate(key,0,-flex*(1-raise*.76)*(1-.8*ease)+ease*(i===1?.094*(2.4-d):0));
          rotate(key,2,-side*ease*curl);
          rotate(key,2,raise*(.027*sin(8*phase-.32*d-.41*i)+(i===1?(2-d)*.018:0)));
        }
        d++;
      }
    }
  }
  // The viewer resets the clip clock on a mode change. Blend the actual
  // rendered quaternions, so reversing a transition doesn't jump back to
  // either clip. Offline samplers without a live clock stay stateless.
  const canPerform=!!readClip&&valid&&legs.every(Boolean);
  const goalWorld=new Float32Array(16),goalPelvis=new Float32Array(16);
  let previousMode,previousTime=0,from,walkingLast=false,shiftX=0,shiftY=0,shiftZ=0;
  // Dimension the cushion and the seated hip target from this skeleton.
  const h=model.height,depth=.211*h;
  const seat=canPerform?{
    x:map.pelvis.origin[0],z:map.pelvis.origin[2]-depth,
    top:(map.calf_l.origin[1]+map.calf_r.origin[1])/2-.031*h,
    floor:model.lo[1]
  }:null;
  function pose(elapsed,mode=0,tilt=0,gesture,emotes,life) {
    const clip=canPerform&&mode>=8&&mode<=13?readClip(mode,elapsed):null;
    const sitting=seat&&mode===14;
    const sit=sitting?smooth((elapsed-.37)/1.06):0;
    if(!valid||!life||mode===2||elapsed>=(from?.rising ? .92 : .46))from=null;
    else if(previousMode!==undefined&&elapsed===0&&(mode!==previousMode||previousTime>0)){
      from={rising:!!pose.seated,q:q.slice(),last:q.slice(),x:shiftX,y:shiftY,z:shiftZ,limbs:[]};
      if(legs.every(Boolean)&&(walkingLast||sitting||mode===1||clip||(relaxed&&previousMode===2)))
        from.limbs=legs.map(leg=>leg.snapshot());
    }
    previousMode=mode;previousTime=elapsed;
    const fade=from?smooth(elapsed/(from.rising ? .92 : .46)):1;
    pose.seated=!!sitting||!!from?.rising;
    shiftX=shiftY=shiftZ=0;
    q.set(rotations);
    const delay=valid&&mode===0&&model.partnerSide<0 ? .37*duration : 0;
    const t=duration&&mode!==2 ? (elapsed+delay)%duration : 0;
    for(const {joint,times,rotations:r} of tracks) {
      let end=1;
      while(end<times.length-1&&times[end]<t)end++;
      const k=4*end;
      const f=max(0,min(1,(t-times[end-1])/(times[end]-times[end-1])));
      const sign=r[k-4]*r[k]+r[k-3]*r[k+1]+r[k-2]*r[k+2]+r[k-1]*r[k+3]<0?-1:1;
      for(let j=0;j<4;j++)q[4*joint+j]=r[k-4+j]*(1-f)+sign*r[k+j]*f;
    }
    const stride=elapsed/1.18%1;
    const walking=mode===1&&legs.length===2&&legs.every(Boolean);
    const standing=(sitting||relaxed)&&!walking&&mode!==2&&!clip;
    const weight=standing&&!sitting ? .14+.71*cos(elapsed*.52+(model.partnerSide<0?2.4:.36))+.074*sin(elapsed*1.17):0;
    if(valid&&mode!==2)layer(elapsed,mode===1&&!walking?0:mode,tilt,gesture,stride,emotes,
      life||presenceAt(elapsed,mode,model.partnerSide,tilt),weight,sit);
    if(clip)perform(clip);
    const solveGoal=from?.limbs.length&&(walking||standing);
    for(let i=0;i<bones.length;i++) {
      const {parent,world,bind,out}=bones[i],k=i*4;
      local[12]=translations[3*i];local[13]=translations[3*i+1];local[14]=translations[3*i+2];
      // Solve the destination stance before blending it. A turning hip
      // cannot reach the forward-facing ankle targets halfway through.
      if(solveGoal&&bones[i]===map.pelvis) {
        rotateMatrix(local,q[k],q[k+1],q[k+2],q[k+3]);
        if(parent<0)goalWorld.set(local);
        else multiply(goalWorld,bones[parent].world,local);
        multiply(goalPelvis,goalWorld,bind);
      }
      if(from){
        const a=from.last;
        const dot=q[k]*a[k]+q[k+1]*a[k+1]+q[k+2]*a[k+2]+q[k+3]*a[k+3];
        for(let j=k;j<k+4;j++){
          a[j]=dot<0?-q[j]:q[j];
          q[j]=from.q[j]*(1-fade)+a[j]*fade;
        }
      }
      rotateMatrix(local,q[k],q[k+1],q[k+2],q[k+3]);
      if(parent<0)world.set(local);
      else multiply(world,bones[parent].world,local);
      multiply(out,world,bind);
      if((walking||from||standing||clip)&&bones[i]===map.pelvis) {
        const x=model.height*(clip?clip.p.x:walking?.013*sin(stride*2*PI):.022*weight);
        shiftX=fade*x+(from?from.x*(1-fade):0);
        shiftZ=fade*(clip?h*clip.p.z:-depth*sit)+(from?from.z*(1-fade):0);
        out[12]+=shiftX;world[12]+=shiftX;
        out[14]+=shiftZ;world[14]+=shiftZ;
        const goal=solveGoal?goalPelvis:out;
        if(solveGoal){
          goal[12]+=x;
          goal[14]-=depth*sit;
        }
        const lower=walking?max(legs[0].plant(stride,goal),legs[1].plant((stride+.5)%1,goal),
          model.height*(.011+.006*cos(stride*4*PI))):standing?max(legs[0].stand(goal),legs[1].stand(goal),
            sitting?sit*(map.pelvis.origin[1]-seat.top-.057*h):-Infinity):0;
        if(solveGoal)goal[13]-=lower;
        shiftY=-fade*lower+(from?from.y*(1-fade):0);
        out[13]+=shiftY;world[13]+=shiftY;
      }
    }
    const goal=solveGoal?goalPelvis:map.pelvis?.out;
    if(walking||standing)for(const leg of legs)leg.solve(goal);
    walkingLast=walking||!!clip||!!from?.limbs.length;
    if(from?.limbs.length)
      legs.forEach((leg,i)=>leg.blend(from.limbs[i],fade,map.pelvis.out,goal));
    // The blended ankles can put both soles above the floor, especially
    // when cancelling a turn. Apply one signed offset after the final pose.
    if(clip||from?.limbs.length) {
      const correction=model.lo[1]-min(legs[0].support(),legs[1].support());
      shiftY+=correction;
      for(const b of bones)if(b.parent>=0)b.out[13]+=correction;
    }
    return result;
  }
  pose.seat=seat;
  pose.canPerform=canPerform;
  // Per-rig capabilities. A valid GLB can be a static mesh with one joint.
  // A custom idle is still usable even when the anatomical rig is absent.
  pose.motions=[2];
  if(duration||valid)pose.motions.push(0);
  if(valid) {
    pose.motions.push(3,4,5,6);
    if(legs.every(Boolean))pose.motions.push(1);
    if(map.Jaw&&map.Lip_L&&map.Lip_R)pose.motions.push(7);
    if(canPerform)pose.motions.push(8,9,10,11,12,13,14);
  }
  return pose;
}
