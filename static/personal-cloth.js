// Adapt the runway sleeveSolver and settleClothes to the studio bind pose.
// dynamicsFor restores these panels and applies muscle flex first. Only
// the spring state persists between frames, never a deformed vertex.
const {abs,min,max,sin,sqrt}=Math;
const clamp=(x,bound)=>max(-bound,min(bound,x));
const bell=x=>max(0,1-x*x)**2;
const ramp=x=>{const t=min(1,max(0,x));return t*t*(3-2*t);};

// Rotation of one joint relative to another in bind space. Skin matrices
// include the parents, so a torso twist alone does not bend the elbow.
function dot(a,i,b,j) {
  return a[i]*b[j]+a[i+1]*b[j+1]+a[i+2]*b[j+2];
}
function halfCos(a,i,b,j) {
  const trace=dot(a,i,b,j)+dot(a,i+4,b,j+4)+dot(a,i+8,b,j+8);
  return sqrt(max(0,min(1,(1+trace)*.25)));
}

function spring(upper,lower) {
  const previous=new Float32Array(12);
  let last=0,lag=0,speed=0,seeded=false;
  return {
    reset(){seeded=false;lag=speed=0;},
    sample(m,dt) {
      const bend=1-halfCos(m,upper,m,lower);
      if(seeded&&dt>0) {
        // X and Z components of inverse(previous) * upper, shortest arc.
        const div=4*max(.001,halfCos(previous,0,m,upper));
        const dx=dot(previous,8,m,upper+4)-dot(previous,4,m,upper+8);
        const dz=dot(previous,4,m,upper)-dot(previous,0,m,upper+4);
        speed-=clamp(8*((dx+.6*dz)/div+.65*(bend-last)),2.5);
        const steps=Math.ceil(dt*120),step=dt/steps;
        for(let n=0;n<steps;n++) {
          speed-=step*(324*lag+24*speed);
          lag=clamp(lag+step*speed,.14);
        }
      }
      previous.set(m.subarray(upper,upper+12));
      last=bend;seeded=true;
      return {bend,lag};
    }
  };
}

// The rolled linen mesh has a sewn return at the elbow, followed by the
// exposed forearm. Do not apply cuff offsets to arbitrary imported skin.
function turnedEdgeAtHem({uv,norm},arm) {
  let inside=0,outside=0,count=0;
  for(let j=0,k=0;j<uv.length;j+=2,k+=3) {
    if(arm ? uv[j+1]<.32||uv[j+1]>.388 : uv[j+1]<.965)continue;
    const a=(uv[j]-.5)*2*Math.PI;
    const d=norm[k]*sin(a)+norm[k+2]*Math.cos(a);
    if(d<-.5)inside++;
    if(d>.5)outside++;
    count++;
  }
  return inside>=8&&inside>.11*count&&outside>.30*count;
}

function panel(part,source,arm,model,side) {
  const {xyz,uv,norm,joints,weights}=part;
  if(!uv||!norm||!weights||!joints)return null;
  const {height:h,lo,rig}=model;
  const suffix=side.toLowerCase();
  const [upper,lower,roll]=[arm?'upperarm':'thigh',arm?'lowerarm':'calf','Forearm']
    .map((name,i)=>rig.names.indexOf(name+'_'+(i===2?side:suffix)));
  if(upper<0||lower<0)return null;
  const base=source?.xyz;
  const layered=base?.length===xyz.length&&source.image!==part.image;
  if(!layered&&!turnedEdgeAtHem(part,arm))return null;
  const rows=[];
  for(let k=0,i=0;k<xyz.length;k+=3,i++){
    const x=xyz[k]/h,y=(xyz[k+1]-lo[1])/h,z=xyz[k+2]/h,v=uv[2*i+1];
    if(arm?(y<.48||y>.805||abs(x)<.067):(y<.194||y>.364))continue;
    let power=0;
    for(let j=4*i;j<4*i+4;j++)
      if(joints[j]===upper||joints[j]===lower||joints[j]===roll)power+=weights[j];
    if(power<.01)continue;
    // Store the actual outward displacement of a fitted layer. The sewn
    // boundaries and every exposed patch of skin are pinned to the body.
    const dx=layered?xyz[k]-base[k]:norm[k]*.005*h;
    const dy=layered?xyz[k+1]-base[k+1]:norm[k+1]*.005*h;
    const dz=layered?xyz[k+2]-base[k+2]:norm[k+2]*.005*h;
    const space2=dx*dx+dy*dy+dz*dz;
    if(space2<1e-10)continue;
    if(arm) {
      const pin=ramp((v-.06)/.10)*(layered?ramp((1-v)/.11)*ramp(sqrt(space2)/(.005*h)):ramp((.365-v)/.034));
      const cuff=power*pin*bell((y-.608)/.122);
      const shoulder=power*pin*bell((y-.706)/.092);
      if(cuff+shoulder>0)
        rows.push(k,cuff,shoulder,sin(y*265+x*23+z*41),dx,dy,dz,1/space2);
    } else {
      const fold=bell((y-.279)/.085)*.16*sin(259*y+21*x+34*z)*power;
      rows.push(k,fold*dx,fold*dy,fold*dz);
    }
  }
  if(!rows.length)return null;
  const field=new Float32Array(rows),joint=spring(upper*16,lower*16);
  function apply(m,dt) {
    if(!arm){
      const knee=min(1,3*(1-halfCos(m,upper*16,m,lower*16)));
      for(let j=0;j<field.length;j+=4){
        const k=field[j];
        for(let d=0;d<3;d++)xyz[k+d]+=knee*field[j+d+1];
      }
      return;
    }
    const {bend,lag}=joint.sample(m,dt);
    const compression=h*(.003*bend+.006*abs(lag)),shift=h*.009*lag;
    for(let j=0;j<field.length;j+=8) {
      const k=field[j],cuff=field[j+1],shoulder=field[j+2];
      const fold=field[j+3]*cuff*compression;
      const x=norm[k]*fold,y=norm[k+1]*fold+shift*cuff;
      const z=norm[k+2]*fold+shift*2*(cuff+.47*shoulder);
      const dx=field[j+4],dy=field[j+5],dz=field[j+6];
      // Preserve 72% of the fitted gap along the original drape direction.
      const push=max(0,-.28-(x*dx+y*dy+z*dz)*field[j+7]);
      xyz[k]+=x+push*dx;
      xyz[k+1]+=y+push*dy;
      xyz[k+2]+=z+push*dz;
    }
  }
  return {apply,reset:joint.reset};
}

export function clothFor(model,original=model) {
  const active=[];
  if(model.rig?.names)for(const part of model.parts) {
    const match=/^(Arm|Leg)\.([LR])$/.exec(part.tag);
    if(!match)continue;
    const source=original.parts.find(p=>p.tag===part.tag);
    const layer=panel(part,source,match[1]==='Arm',model,match[2]);
    if(layer)active.push(layer);
  }
  return (dt,time,mode,tilt,gesture,emotes,matrices)=>{
    for(const layer of active) {
      if(mode===2||!matrices)layer.reset();
      else layer.apply(matrices,min(.12,max(0,dt)));
    }
  };
}
