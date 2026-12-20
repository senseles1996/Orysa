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
function roll(m,pitch,origin,target) {
  m[0]=1;m[1]=m[2]=m[4]=m[8]=0;
  m[5]=m[10]=cos(pitch);m[6]=sin(pitch);m[9]=-m[6];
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
  let target,pitch,bend;
  return {
    snapshot(){return [thigh,calf,foot,ball].map(b=>b.out.slice());},
    // IK bypasses the local quaternion path. Blend each direction and
    // re-anchor the next segment at its parent's transformed joint so
    // switching in mid-stride cannot disconnect a knee or shorten a shin.
    blend(start,f,pelvis){
      let parent=pelvis;
      for(const [i,b] of [thigh,calf,foot,ball].entries()){
        const m=b.out,old=start[i];
        const axis=k=>unit([0,1,2].map(j=>old[k+j]*(1-f)+m[k+j]*f));
        const x=axis(0),z=unit(cross(x,axis(4))),y=cross(z,x);
        m.set(x,0);m.set(y,4);m.set(z,8);
        place(m,b.origin,point(parent,b.origin));
        parent=m;
      }
      // The straightened leg can extend past the planted foot during
      // a crossfade. Return the actual sole penetration for both legs
      // to share one vertical correction.
      let lift=0;
      const a=foot.out,b=ball.out;
      for(let i=0;i<contact.length;i+=4){
        const y=contact[i],z=contact[i+1],w=contact[i+2],x=contact[i+3];
        const heel=x*a[1]+y*a[5]+z*a[9]+a[13];
        const toe=x*b[1]+y*b[5]+z*b[9]+b[13];
        lift=max(lift,ground-heel-w*(toe-heel));
      }
      return lift;
    },
    // Linear stance relative to a moving ground. Hermite swing matches its
    // velocity at both ends. Roll onto the heel, then pivot over the ball.
    plant(phase,pelvis) {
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
      const [dx,dy,dz]=sub(point(pelvis,hip),target);
      return dy-sqrt(max(0,(upper+lower-.002)**2-dx*dx-dz*dz));
    },
    solve(pelvis) {
      const a=point(pelvis,hip),v=sub(target,a),r=max(.0001,length(v)),dir=unit(v);
      const along=(r*r+upper*upper-lower*lower)/(2*r);
      const ahead=sqrt(max(0,upper*upper-along*along));
      const forward=unit(cross(cross(dir,[.105*side,0,1]),dir));
      const b=a.map((x,i)=>x+dir[i]*along+forward[i]*ahead);
      aim(thigh,knee,a,b);
      aim(calf,ankle,b,target);
      roll(foot.out,pitch,ankle,target);
      roll(ball.out,pitch+bend,toe,point(foot.out,toe));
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
  // Keep scripted and recorded expressions on their original timeline.
  if(mode!==0)return {breath,blink,gaze,yaw:0,pitch:0,lean:0,smile:0,brow:0};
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

export function motionFor(model) {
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

  function layer(t,mode,tilt,clip,stride,emotes,life) {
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
    rotate('pelvis',1,-step*.072);
    rotate('spine_01',1,step*.094);
    rotate('spine_01',2,sway);
    rotate('spine_02',2,-sway*.58);
    // Keep weight changes above the pelvis. Counter the small thoracic
    // extension at the neck; the head should not tip back on every breath.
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
      const swing=side*step, bend=walking?.27+.09*swing:.047+settle;
      rotate('clavicle'+suffix,0,-.22*settle);
      rotate('clavicle'+suffix,2,.065*raise+side*.019*inhale);
      rotate('upperarm'+suffix,2,.09*raise-(walking?.124:.066)*side);
      rotate('upperarm'+suffix,0,.35*swing+.38*bend-.57*raise);
      // Flex toward the camera before rotating the palm out. Spread the
      // rotation over the arm to prevent wrist collapse under linear skinning.
      rotate('lowerarm'+suffix,0,-bend-2.38*raise);
      rotate('lowerarm'+suffix,1,-2.48*raise);
      rotate('lowerarm'+suffix,2,-.59*raise);
      const twist=-side*(walking?.78:.22)*(1-raise)-.55*raise;
      const forearm=side>0?'Forearm_L':'Forearm_R';
      rotate(forearm,1,.58*twist);
      rotate(forearm,0,-.19*twist*side);
      rotate('hand'+suffix,1,twist);
      rotate('hand'+suffix,0,.25*raise+.6*settle);
      rotate('hand'+suffix,2,raise*(-.065+.24*sin(8.4*phase)*pulse(phase,.74,1.52,3)));
      let d=0;
      for(const digit of ['thumb','index','middle','ring','pinky']) {
        for(let i=1;i<=3;i++) {
          const key=digit+'_0'+i+suffix;
          const flex=(walking?.135:.045)+.012*d+.015*sin(2.8*t-.24*d-.31*i+side*.87);
          rotate(key,0,-flex*(1-raise*.76));
          rotate(key,2,raise*(.027*sin(8*phase-.32*d-.41*i)+(i===1?(2-d)*.018:0)));
        }
        d++;
      }
    }
  }
  // The viewer resets the clip clock on a mode change. Blend the actual
  // rendered quaternions, so reversing a transition doesn't jump back to
  // either clip. Offline samplers without a live clock stay stateless.
  let previousMode,previousTime=0,from,walkingLast=false,shiftX=0,shiftY=0;
  return (elapsed,mode=0,tilt=0,gesture,emotes,life)=>{
    if(!valid||!life||mode===2||elapsed>=.46)from=null;
    else if(previousMode!==undefined&&elapsed===0&&(mode!==previousMode||previousTime>0)){
      from={q:q.slice(),x:shiftX,y:shiftY,limbs:[]};
      if(legs.every(Boolean)&&(walkingLast||mode===1))from.limbs=legs.map(leg=>leg.snapshot());
    }
    previousMode=mode;previousTime=elapsed;
    const fade=from?smooth(elapsed/.46):1;
    shiftX=shiftY=0;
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
    if(valid&&mode!==2)layer(elapsed,mode===1&&!walking?0:mode,tilt,gesture,stride,emotes,
      life||presenceAt(elapsed,mode,model.partnerSide,tilt));
    for(let i=0;i<bones.length;i++) {
      const {parent,world,bind,out}=bones[i],k=i*4;
      if(from){
        const a=from.q;
        const dot=q[k]*a[k]+q[k+1]*a[k+1]+q[k+2]*a[k+2]+q[k+3]*a[k+3];
        const f=dot<0?-fade:fade;
        for(let j=k;j<k+4;j++)q[j]=a[j]*(1-fade)+q[j]*f;
      }
      const x=q[k],y=q[k+1],z=q[k+2],w=q[k+3],s=2/(x*x+y*y+z*z+w*w);
      local[0]=1-s*(y*y+z*z); local[1]=s*(x*y+z*w); local[2]=s*(x*z-y*w);
      local[4]=s*(x*y-z*w); local[5]=1-s*(x*x+z*z); local[6]=s*(y*z+x*w);
      local[8]=s*(x*z+y*w); local[9]=s*(y*z-x*w); local[10]=1-s*(x*x+y*y);
      local[12]=translations[3*i];local[13]=translations[3*i+1];local[14]=translations[3*i+2];
      if(parent<0)world.set(local);
      else multiply(world,bones[parent].world,local);
      multiply(out,world,bind);
      if((walking||from)&&bones[i]===map.pelvis) {
        shiftX=(walking?fade*model.height*.013*sin(stride*2*PI):0)+(from?from.x*(1-fade):0);
        out[12]+=shiftX;world[12]+=shiftX;
        shiftY=(walking?-fade*max(legs[0].plant(stride,out),legs[1].plant((stride+.5)%1,out),
          model.height*(.011+.006*cos(stride*4*PI))):0)+(from?from.y*(1-fade):0);
        out[13]+=shiftY;world[13]+=shiftY;
      }
    }
    if(walking)for(const leg of legs)leg.solve(map.pelvis.out);
    walkingLast=walking||!!from?.limbs.length;
    if(from?.limbs.length){
      const lift=max(...legs.map((leg,i)=>leg.blend(from.limbs[i],fade,map.pelvis.out)));
      shiftY+=lift;
      for(const b of bones)if(b.parent>=0)b.out[13]+=lift;
    }
    return result;
  };
}
