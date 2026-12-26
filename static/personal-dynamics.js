// Local avatars use metres and separate surfaces. Adapt the runway springs
// and corrective shapes in bind space, before applying the skin matrices.
const clamp=(n,max=1)=>Math.max(-max,Math.min(max,n));
const bell=x=>Math.max(0,1-x*x)**2;
const smooth=x=>{ x=clamp(x);return x>0?x*x*(3-2*x):0; };
const beat=(x,a,b,c)=>smooth((x-a)/(b-a))*smooth((c-x)/(c-b));
const step=1/120;

function sample(clip,t,k) {
  if(!clip||clip.length!==144||t>=3.46)return 0;
  const u=Math.min(t*8,23),i=Math.floor(u),f=u-i;
  const read=n=>clip[6*Math.max(0,Math.min(23,n))+k]/100;
  const a=read(i-1),b=read(i),c=read(i+1),d=read(i+2);
  return clamp(b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a))))*smooth(t/.25)*smooth((3.46-t)/.59);
}

// The portraits have a continuous textured face, without separate eyelids
// or teeth. Local soft masks close the lids and lift cheeks and lips without
// pulling the far side of the head or opening a hole in the mesh.
function portrait(part) {
  const a=part.xyz;
  let top=-Infinity,bottom=Infinity,front=-Infinity,noseY=0,noseX=0;
  for(let k=0;k<a.length;k+=3) {
    top=Math.max(top,a[k+1]);bottom=Math.min(bottom,a[k+1]);
    if(a[k+2]>front){front=a[k+2];noseY=a[k+1];noseX=a[k];}
  }
  const size=top-bottom,field=[];
  if(size<.1 || Math.abs((top-noseY)/size-.5)>.07)return field;
  for(let k=0;k<a.length;k+=3) {
    const u=(a[k]-noseX)/size, v=(top-a[k+1])/size;
    const x=Math.abs(u), w=size*smooth((a[k+2]-front)/(.22*size)+1);
    if(!w||v<.28||v>.75||x>.18)continue;
    const eye=bell((x-.09)/.063);
    const eyeY=v-.399;
    const lid=w*eye*eyeY*bell(eyeY/.043)*.92;
    const brow=w*eye*bell((v-.344)/.044)*.011;
    const lip=w*bell((x-.058)/.061)*bell((v-(top-noseY)/size-.099)/.06);
    const cheek=w*bell((x-.102)/.071)*bell((v-.521)/.091);
    const jaw=w*bell(x/.151)*beat(v,.577,.659,.75);
    field.push(k,u>=0?0:1,lid,brow,lip*.014+cheek*.006,lip*.008*clamp(u/.03),jaw*.016);
  }
  return field;
}

// A scan has the iris and both eyelids on one continuous surface.
// Compress the eye opening around its rig pivot while the upper lid
// descends. Keep the brow, temples and back of the head out of this mask.
function pivot(rig,name) {
  const i=rig.names.indexOf(name)*16,b=rig.inverse.subarray(i,i+16);
  return [0,4,8].map(k=>-(b[k]*b[12]+b[k+1]*b[13]+b[k+2]*b[14]));
}
function eyeFields(rig,h){
  const eyes=['Lid_L','Lid_R'].map(key=>pivot(rig,key));
  const span=Math.abs(eyes[0][0]-eyes[1][0]);
  if(span<h*.021||span>h*.057)return [];
  return eyes.map(([x,y,z],side)=>({x,y,z,span,side,midY:(eyes[0][1]+eyes[1][1])*.5}));
}

// Fitted portrait equivalents of the 11 scan correctives. Work in units
// of eye separation: a larger portrait should not keep a smaller smile.
// Unlike another set of skin joints, these fields can overlap without
// displacing the four existing weights on a cheek or lip vertex.
function expressionFields(rig,eyes,part) {
  if(part.tag!=='Portrait'||eyes.length!==2||rig.names.includes('Cheek_L'))return null;
  const [l,r]=eyes,span=l.span;
  const mouth=['Lip_L','Lip_R'].map(key=>pivot(rig,key));
  const x0=(mouth[0][0]+mouth[1][0])*.5;
  const base=(mouth[0][1]+mouth[1][1])*.5;
  const dist=(l.midY-base)/span;
  if(l.x<=r.x||dist<.66||dist>1.55||Math.abs(x0-.5*(l.x+r.x))>span*.22)return null;
  const z0=(l.z+r.z)/2;
  const {xyz}=part,rows=[];
  for(let k=0;k<xyz.length;k+=3) {
    const x=(xyz[k]-x0)/span,u=Math.abs(x),v=(l.midY-xyz[k+1])/span;
    const front=smooth((xyz[k+2]-z0+.25*span)/(.45*span));
    if(!front||u>1.13||v<-.34||v>dist+1)continue;
    const m=(xyz[k+1]-base)/span;
    const cheek=bell((u-.59)/.47)*bell((v-.60*dist)/.52);
    const squint=bell((u-.47)/.32)*bell((v-.155)/.19);
    const temple=bell((u-.81)/.32)*bell((v+.055)/.34);
    const nose=bell((u-.187)/.158)*bell((v-.706*dist)/.21);
    const upper=bell(x/.34)*bell((m-.066)/.18);
    const lower=bell(x/.35)*bell((m+.11)/.19);
    const chin=bell(x/.57)*bell((m+.60)/.44);
    if(cheek+squint+temple+nose+upper+lower+chin>0) {
      rows.push(k,x>=0?1:-1,front*span,cheek,squint,temple,nose,upper,lower,chin);
    }
  }
  return rows.length?new Float32Array(rows):null;
}

// Follow each lip corner independently, tying squint to the lower lid,
// temple to brow and chin and lower lip to the jaw. Blend at the midline.
function express(a,rows,left,right,lidL,lidR,brow,jaw) {
  const smile=(left+right)*.5;
  for(let j=0;j<rows.length;j+=10){
    const k=rows[j],side=rows[j+1],gain=rows[j+2];
    const lift=side>0?left:right,blink=side>0?lidL:lidR;
    const cheek=rows[j+3]*lift, squint=rows[j+4]*clamp(.69*lift*(1-blink)+.35*blink);
    const temple=rows[j+5]*brow,nose=rows[j+6]*lift;
    const upper=rows[j+7]*smile,lower=rows[j+8],chin=rows[j+9];
    a[k]+=side*gain*(cheek*.018+temple*.003+nose*.007);
    a[k+1]+=gain*(cheek*.031+squint*.019+temple*.014+nose*.011+
      upper*.034+lower*(.019*smile-.021*jaw)-chin*.009*jaw);
    a[k+2]+=gain*(cheek*.018+squint*.011+upper*.005+lower*.009*smile-chin*.012*jaw);
  }
}

function prepare(part,h,floor,hasFaceRig,eyes,rig) {
  const expression=expressionFields(rig,eyes,part);
  const {tag,xyz:a}=part;
  const lids=[],hair=[],fabric=[],flex=[],face=tag==='Portrait'&&!hasFaceRig?portrait(part):[];
  const arm=/^Arm\.[LR]$/.test(tag), leg=/^Leg\.[LR]$/.test(tag);
  let hem=Infinity;
  if(tag==='Tee')for(let i=1;i<a.length;i+=3)hem=Math.min(hem,a[i]);
  for(let k=0;k<a.length;k+=3){
    const x=a[k]/h,y=(a[k+1]-floor)/h,z=a[k+2]/h;
    const left=x>0?1:0, sign=left?1:-1;
    if(tag==='Portrait'||tag==='Model')for(const eye of eyes){
      // Fitted portraits use a shared horizontal eye line. The scan
      // pivots sit slightly outside the iris centres.
      const dx=(a[k]-eye.x)/eye.span+(expression ? .057 : 0);
      const dy=expression?(a[k+1]-eye.midY)/eye.span+.043:
        (a[k+1]-(tag==='Model'?eye.midY:eye.y-.04*eye.span))/eye.span;
      if(Math.abs(dx)>.32||Math.abs(dy)>.20)continue;
      const w=smooth((a[k+2]-eye.z)/(.16*eye.span));
      const lid=w*smooth((.32-Math.abs(dx))/.2)*smooth((.20-Math.abs(dy))/.099);
      if(lid){
        const arch=expression ? .014-.14*dx*dx : 0;
        lids.push(k,eye.side,-lid*clamp(dy+arch,.096)*eye.span*(expression ? .63 : .805),
          w*eye.span*(expression ? .044 : .032)*bell(dx/.22)*bell(dy/.169),lid*eye.span*.008);
      }
    }
    if(arm){
      const mid=bell((y-.697)/.081), delt=bell((y-.762)/.054), fore=bell((y-.586)/.062);
      if(mid+delt+fore>0)flex.push(k,left,sign*h*(mid*.0019+fore*.0012),h*(mid*.0041+fore*.001),sign*h*delt*.0027,0);
    } else if(leg){
      const calf=bell((y-.181)/.078),quad=bell((y-.352)/.083);
      const w=h*smooth(Math.abs(x)/.041);
      if(calf+quad>0)flex.push(k,left+2,sign*w*(quad*.002+calf*.0008),w*(quad*.003-calf*.002),0,0);
    } else if(tag==='Tee'){
      const ribs=bell((y-.685)/.115);
      if(ribs)flex.push(k,6,a[k]*.021*ribs,a[k+2]*.041*ribs,0,.0011*h*ribs);
      const cloth=bell((a[k+1]-hem)/(.079*h));
      if(cloth)fabric.push(k,cloth,Math.sin(x*41+z*17),Math.cos(x*41+z*17));
    } else if(tag==='Skirt'){
      // Pin the yoke under the coat. Both UV edges are the same back seam.
      const i=k/3*2,u=part.uv[i]%1,v=part.uv[i+1];
      const weight=v*smooth((v-.5)*2),phase=(u-.5)*2*Math.PI;
      if(weight)fabric.push(k,weight,Math.sin(phase),Math.cos(phase));
    } else if(tag==='Bun'||tag==='Portrait'){
      const t=smooth((y-(tag==='Bun'?.941:.962))/.043);
      if(t)hair.push(k,t*(tag==='Bun'?1:.35),Math.sin(46*x+23*z),Math.min(2,Math.floor(t*3)));
    }
  }
  return {part,expression,rest:a.slice(),lids:new Float32Array(lids),hair:new Float32Array(hair),hems:new Float32Array(fabric),
          flex:new Float32Array(flex),face:new Float32Array(face)};
}

export function dynamicsFor(model) {
  const h=model.height, names=model.rig.names||[];
  const hasFaceRig=['Jaw','Brow_L','Brow_R','Lid_L','Lid_R','Lip_L','Lip_R'].every(k=>names.includes(k));
  const eyes=hasFaceRig&&model.rig.inverse?eyeFields(model.rig,h):[];
  const fields=model.parts.filter(p=>(eyes.length&&p.tag==='Model')||/^(Tee|Portrait|Bun|Arm\.[LR]|Leg\.[LR])$/.test(p.tag)||(p.tag==='Skirt'&&p.uv))
    .map(p=>prepare(p,h,model.lo[1],hasFaceRig,eyes,model.rig));
  const changed=new Set(fields.map(f=>f.part));
  const joints=['lowerarm_r','lowerarm_l','calf_r','calf_l','upperarm_r','upperarm_l','head'].map(k=>16*names.indexOf(k));
  const hasSkirt=fields.some(f=>f.part.tag==='Skirt');
  const pelvis=16*names.indexOf('pelvis'),leftThigh=16*names.indexOf('thigh_l'),rightThigh=16*names.indexOf('thigh_r');
  const force=new Float32Array(7),angle=new Float64Array(5),speed=new Float64Array(5);
  let previous=null,from=null;
  let prev=0,accum=0,seeded=false,prevHips=0,hemAngle=0,hemSpeed=0;
  function turn(delta,headOnly=false){
    const impulse=clamp(Math.atan2(Math.sin(delta),Math.cos(delta)),.72);
    for(let i=0;i<5;i++)speed[i]=clamp(speed[i]-impulse*(i===4?3.6:2.4+i*1.65),9);
    if(hasSkirt&&!headOnly)hemSpeed=clamp(hemSpeed-impulse*3,1.45);
  }
  function apply(dt,time,mode,tilt=0,gesture,emotes,matrices,life) {
    if(mode===2){
      if(seeded)for(const {part,rest} of fields)part.xyz.set(rest);
      previous=from=null;
      angle.fill(0);speed.fill(0);accum=hemAngle=hemSpeed=0;seeded=false;
      return;
    }
    const head=joints[6],walk=mode===1?1:0;
    const yaw=matrices&&head>=0?Math.atan2(matrices[head+8],matrices[head+10]):tilt;
    if(seeded)turn((yaw-prev)*1.16,true);
    // Inertia follows changes in the actual step, including IK and stopping.
    // A glance alone must not move the skirt.
    if(hasSkirt&&matrices&&pelvis>=0&&leftThigh>=0&&rightThigh>=0){
      const hips=Math.atan2(matrices[pelvis+8],matrices[pelvis+10])
                 +.42*(matrices[leftThigh+6]-matrices[rightThigh+6]);
      const delta=hips-prevHips;
      if(seeded)hemSpeed=clamp(hemSpeed-4*Math.atan2(Math.sin(delta),Math.cos(delta)),1.45);
      prevHips=hips;
    }
    seeded=true;prev=yaw;
    accum+=Math.min(.1,Math.max(0,dt));
    const wind=.047*Math.sin(time*1.57)+.021*Math.sin(time*2.36)+.062*walk*Math.sin(time*4.62);
    while(accum>=step){
      accum-=step;
      if(hasSkirt){
        hemSpeed-=step*(100*hemAngle+12*hemSpeed);
        hemAngle=clamp(hemAngle+step*hemSpeed,.078);
      }
      for(let i=0;i<5;i++){
        const rate=i===4?11:17-i*2;
        const goal=i===0?wind:i===4?wind*.6:angle[i-1]*.81+wind*.31;
        speed[i]+=step*(rate*rate*(goal-angle[i])-rate*(i===4?1.07:1.28)*speed[i]);
        angle[i]=clamp(angle[i]+step*speed[i],.54);
      }
    }
    // Half-angle from the trace of each pose rotation relative to bind.
    for(let j=0;j<6;j++){
      const k=joints[j];
      const n=matrices&&k>=0?(3-matrices[k]-matrices[k+5]-matrices[k+10])*.25:0;
      force[j]=Math.min(1,Math.sqrt(Math.max(0,n))*(j<2?1.15:2.15));
    }
    force[6]=life?.breath??(.57*Math.sin(1.57*time)+.115*Math.sin(3.14*time-.4));
    const wave=Math.sin(time*2.24),swell=Math.cos(time*2.24);
    const phase=time%(mode===5?4.35:6.8);
    const smile=(mode===7||mode===6)?beat(phase,.15,1.08,3.45):(life?.smile||0);
    const value=k=>mode===5?sample(emotes,phase,k):0;
    const lipL=clamp(smile+value(1)),lipR=clamp(.89*smile+value(2));
    const lift=clamp(value(3)+smile*.67+(life?.brow||0)+(mode===3?.49*beat(phase,.28,.59,.93):0));
    const blinkTime=time%11.7;
    const blink=at=>beat(blinkTime-at,0,.078,.215);
    const close=life?.blink??Math.max(blink(2.17),blink(6.08),blink(6.43),blink(10.18));
    // Crossfade the surface corrections with the animated skeleton.
    // A rapid reversal starts from the last rendered expression.
    if(!life||time>=.46)from=null;
    else if(previous&&time===0&&(mode!==previous.mode||previous.time>0))from=previous.values;
    const values=[value(0),lipL,lipR,lift,clamp(close+value(4)),clamp(close+value(5)),clamp(life?.gaze||0)];
    if(from){
      const fade=smooth(time/.46);
      for(let i=0;i<values.length;i++)values[i]=from[i]+(values[i]-from[i])*fade;
    }
    previous={mode,time,values};
    const [jaw,left,right,brow,lidL,lidR,gaze]=values;
    for(const {part,rest,flex,hems,hair,face,lids,expression} of fields){
      const a=part.xyz;
      a.set(rest);
      for(let j=0;j<flex.length;j+=6){
        const k=flex[j],m=flex[j+1],gain=force[m];
        a[k]+=flex[j+2]*gain+flex[j+4]*force[4+(m%2)];
        a[k+1]+=flex[j+5]*gain;
        a[k+2]+=flex[j+3]*gain;
      }
      for(let j=0;j<hems.length;j+=4){
        const k=hems[j],w=hems[j+1];
        if(part.tag==='Skirt'){
          // Tangent to the elliptical hem, with a little lift as it swings.
          const drift=h*w*hemAngle;
          a[k]+=drift*.115*hems[j+3];
          a[k+1]+=Math.abs(drift)*.035;
          a[k+2]-=drift*.078*hems[j+2];
          continue;
        }
        const ripple=w*(hems[j+2]*wave+hems[j+3]*swell)*(.0013+walk*.0011)*h;
        a[k]+=w*angle[4]*rest[k+2]*.18;
        a[k+1]+=ripple*.46;
        a[k+2]+=ripple-w*angle[4]*rest[k]*.18;
      }
      for(let j=0;j<hair.length;j+=4){
        const k=hair[j],w=hair[j+1],q=hair[j+3];
        const swing=(angle[q]+angle[q+1])*.5;
        const drift=h*w*(swing*.011+.00032*hair[j+2]*swell);
        a[k]+=drift;
        a[k+1]+=Math.abs(drift)*.16;
        a[k+2]+=w*swing*rest[k]*.13-Math.abs(drift)*.17;
      }
      for(let j=0;j<lids.length;j+=5){
        const k=lids[j],side=lids[j+1],lid=side?lidR:lidL;
        a[k]+=lids[j+3]*gaze*(1-lid);
        a[k+1]+=lids[j+2]*lid+lids[j+4]*(side?right:left);
      }
      if(expression)express(a,expression,left,right,lidL,lidR,brow,jaw);
      for(let j=0;j<face.length;j+=7){
        const k=face[j],side=face[j+1],lift=side?right:left,lid=side?lidR:lidL;
        a[k]+=face[j+5]*lift;
        a[k+1]+=face[j+2]*lid+face[j+3]*brow+face[j+4]*lift-face[j+6]*jaw;
        a[k+2]-=face[j+6]*jaw*.34;
      }
    }
  }
  return {apply,turn,changed};
}
