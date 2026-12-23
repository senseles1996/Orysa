// Masks stay in the rest pose so pigments follow the skin as the skeleton moves.
import {BufferAttribute} from 'three';

const pigments = [[1,1,1],[.36,.34,.41],[.63,.65,.73],[1.04,.83,1.35],[1.34,1.24,1.13],
                  [1.53,.63,.57],[.55,1.12,1.25]];
const hairDyes = [[1,1,1],[.65,.64,.70],[1.28,.87,.65],[1.68,1.43,1.08],[1.12,.86,1.42]];
function ramp(a,b,x) {
  const t=Math.max(0,Math.min(1,(x-a)/(b-a)));
  return t*t*(3-2*t);
}
// Front and back UV islands of the paired Sofia reference. The opening of
// the jacket is off-centre, so screen-space bands also recoloured the lining.
function contour(v, points) {
  for (let i=1;i<points.length;i++) {
    const [a,x]=points[i-1], [b,y]=points[i];
    if (v<=b) return x+(y-x)*Math.max(0,(v-a)/(b-a));
  }
  return points.at(-1)[1];
}
function jacket(u,v) {
  if(u>=525) {
    const edge=contour(u,[[525,634],[620,629],[651,574],[850,574],[886,626],[995,641]]);
    return ramp(207,216,v)*(1-ramp(edge-6,edge+3,v));
  }
  const left=contour(v,[[216,267],[297,313],[377,317],[463,302],[582,266]]);
  const right=contour(v,[[216,353],[287,366],[342,378],[396,402],[474,406],[594,428]]);
  const edge=contour(u,[[170,635],[197,646],[240,601],[250,574],[414,565],[431,593],[479,630]]);
  return ramp(213,226,v)*(1-ramp(edge-5,edge+4,v))*
    (1-ramp(left-3,left+4,u)*ramp(right+4,right-3,u));
}
const centers=[0,0,0,0,0,0,0,0,.002,.008,.002,.005,.041,.0033,-.0105];
export function zones(mesh,num) {
  const xyz=mesh.userData.base;
  const weights=new Float32Array(xyz.length/3*2);
  for(let i=0,j=0;i<xyz.length;i+=3,j+=2) {
    const x=Math.abs(xyz[i]), y=xyz[i+1], z=xyz[i+2];
    // The hand samples a patch of the cheek. It must not inherit a sleeve dye.
    if(y<.518&&y>.375&&x>.103&&mesh.geometry.attributes.skinWeight.getX(j/2)>0){
      const bone=mesh.skeleton.bones[mesh.geometry.attributes.skinIndex.getX(j/2)].name;
      if(/Wrist|Thumb|Index|Middle|Ring|Pinky/.test(bone))continue;
    }
    if(num===13||num===14) {
      const axis=Math.abs(xyz[i]-centers[num]), short=num===14;
      const nape=short?ramp(.014,-.021,z)*ramp(.895,.917,y):ramp(.004,-.028,z)*ramp(.778,.81,y)*(1-ramp(.067,.091,axis));
      const side=short?ramp(.039,.05,axis)*ramp(.923,.945,y):
        ramp(.038,.053,axis)*ramp(.792,.843,y)*(1-ramp(.066,.093,axis));
      const crown=short?ramp(.953,.967,y):ramp(.936,.949,y);
      const locks=Math.max(crown,side,nape);
      weights[j+1]=locks;
      const sleeve=short?ramp(.489,.52,y):ramp(.684,.717,y);
      const seam=ramp(short?.496:.468,short?.523:.5,y);
      const joint=mesh.geometry.attributes.skinIndex.getX(j/2);
      const arm=joint===5||joint===6||joint===11||joint===12||joint===18||joint===36;
      const top=arm?sleeve:seam;
      const neck=1-ramp(short?.818:.794,short?.847:.831,y)*(1-ramp(.027,.064,axis));
      weights[j]=top*(1-locks)*neck*(1-ramp(.815,.85,y));
      continue;
    }
    if(num>7) {
      const k=num-8, axis=Math.abs(xyz[i]-centers[num]);
      const nape=ramp([-.012,-.02,0,-.015,-.01][k],[-.043,-.048,-.015,-.041,-.039][k],z);
      const tip=[.776,.707,.89,.60,.793][k];
      const back=nape*ramp(tip-.016,tip+.046,y)*(1-ramp(.068,.107,axis));
      const side=ramp(.039,.058,axis)*ramp(.8,.863,y)*(1-ramp(.064,.10,axis));
      const fringe=num===11?1-ramp(.889,.923,y):1;
      const locks=num===10?0:fringe*Math.max(side,back,ramp(.947,.976,y));
      weights[j+1]=locks;
      const end=[.636,.582,.534,.379,.536][k];
      const sleeve=ramp(.08,.119,x)*ramp(num===12?.654:num===8?.472:.493,num===12?.68:num===8?.493:.53,y);
      const collar=1-ramp(.789,.848,y)*(1-ramp(.022,.060,axis));
      weights[j]=(1-locks)*Math.max(ramp(end-.014,end+.017,y),sleeve)*collar*(1-ramp(.806,.848,y));
      continue;
    }
    if(num===7) {
      const uv=mesh.geometry.attributes.uv, u=uv.getX(j/2)*1024, v=uv.getY(j/2)*2048;
      if(v>1536){
        weights[j+1]=Math.max(ramp(.943,.976,y),ramp(.025,.054,x),1-ramp(.008,.027,z));
        continue;
      }
      weights[j]=jacket(u,v);
      const forehead=contour(v,[[48,331],[67,285],[104,273],[159,249],[195,278],[233,262]]);
      weights[j+1]=(1-ramp(193,233,v))*(u>525?1:Math.max(1-ramp(48,72,v),
         1-ramp(forehead-8,forehead+5,u),ramp(336+v*.22,344+v*.22,u)));
      continue;
    }
    const sleeve=ramp(.068,.094,x);
    const garment=ramp(.475,.514,y)*
      (1-ramp(.779,.828,y))*(1-ramp(.762,.8,y)*(1-ramp(.017,.06,x)));
    weights[j]=Math.max(garment,sleeve*ramp(.491,.553,y)*(1-ramp(.773,.81,y)));
    const hairline=num===3 ? .962 : .952;
    weights[j+1]=Math.max(ramp(hairline,hairline+.017,y),
      ramp(.907,.945,y)*Math.max(ramp(.041,.057,x),1-ramp(-.008,.009,z)));
  }
  mesh.geometry.setAttribute('portraitZones',new BufferAttribute(weights,2));
}
export function sculpt(mesh, {body=0,jaw=0,face=0,tone=0,hair=0,features,contour}) {
  const crown=mesh.material.uniforms.modelID.value===13;
  const pos=mesh.geometry.attributes.position, base=mesh.userData.base;
  mesh.material.uniforms.dye.value.fromArray(pigments[tone]||pigments[0]);
  mesh.material.uniforms.hairDye.value.fromArray(hairDyes[hair]||hairDyes[0]);
  for (let v=0;v<pos.count;v++) {
    const i=3*v, x=base[i], y=base[i+1], z=base[i+2];
    const lower=ramp(.847,.876,y)*(1-ramp(.888,.922,y));
    const head=ramp(.84,.9,y)*(1-ramp(.961,1,y));
    const torso=ramp(.06,.43,y)*(1-ramp(.732,.857,y));
    const width=body*.012*torso+face*.012*head+jaw*.013*lower;
    let dx=0,dy=0,dz=0;
    if(features && y>.835) {
      const [length,cheek,eyes,lip,nose,bridge,chin,lowerLip]=features;
      const num=mesh.material.uniforms.modelID.value;
      const cy=[0,.921,.949,.939,.943,.941,.944,.943,.928,.933,.916,.925,.906,.923,.921][num];
      const center=centers[num];
      const axis=x-center;
      const spot=(px,py,sx,sy)=>Math.exp(-(((Math.abs(axis)-px)/sx)**2+((y-cy-py*(num>=13?1.27:1))/sy)**2));
      const mask=ramp(.006,.039,z);
      dx=mask*axis*(cheek*.011*spot(.031,-.019,.023,.023)+eyes*.016*spot(.016,0,.012,.009)+
         lip*.024*spot(.015,-.033,.012,.012)+nose*.027*spot(.005,-.018,.008,.008));
      dz=mask*.00054*(bridge*spot(0,-.016,.009,.016)+cheek*.47*spot(.023,-.013,.018,.015)+
           lowerLip*.45*spot(0,-.036,.012,.007)+chin*.5*spot(0,-.051,.018,.014));
      dy=mask*((y-cy)*length*.009*head-.0004*chin*spot(0,-.05,.02,.014));
    }
    pos.setXYZ(v,x*(1+width)+dx,(crown?crownHeight(x,y,z):y)+dy,z*(1+body*.011*torso+jaw*.004*lower)+dz);
  }
  if(features&&contour)refinePortrait(mesh,contour);
  pos.needsUpdate=true;
  mesh.userData.fitted=Boolean(body || jaw || face || features);
}

// The uppermost hair patch in scan 13 was cut level during capture.
// Reshape only the crown, with a smooth fade below the cropped patch.
// Use original coordinates so UV seam twins move together on every fit.
function crownHeight(x,y,z){
  if(y<=.965)return y;
  const radius=((x-.009)/.033)**2+((z-.024)/.046)**2;
  const cap=.9805-.006*Math.min(1.45,radius);
  // Smooth quadratic cap. Continue with slope .04 to preserve vertex order.
  const d=Math.max(0,y-cap+.005);
  return y-48*Math.min(d,.010)**2-.96*Math.max(0,d-.010);
}
function refinePortrait(mesh,controls){
  if(!Array.isArray(controls)||controls.length!==6||
    !controls.every(v=>Number.isInteger(v)&&Math.abs(v)<=10))return;
  const id=mesh.material.uniforms.modelID.value;
  const eyeY=({8:.928,9:.933,10:.916,13:.923,14:.921})[id];
  if(!eyeY)return;
  const [width,brow,nose,lip,chin,cheek]=controls;
  const rest=mesh.userData.base,pos=mesh.geometry.attributes.position;
  const scale=id>=13?1.27:1;
  for(let k=0;k<rest.length;k+=3){
    const x=rest[k]-centers[id],ax=Math.abs(x),y=(rest[k+1]-eyeY)/scale;
    if(ax>.061||y<-.068||y>.034||rest[k+2]<=.006)continue;
    const face=ramp(.006,.039,rest[k+2])*ramp(.061,.046,ax)*
      ramp(-.068,-.054,y)*ramp(.034,.024,y);
    const spot=(cx,cy,rx,ry)=>Math.exp(-(((ax-cx)/rx)**2+((y-cy)/ry)**2));
    const eye=spot(.016,0,.012,.008),mouth=spot(0,-.033,.017,.008);
    const pad=spot(.027,-.016,.014,.015);
    pos.array[k]+=face*(Math.sign(x)*(ax-.016)*width*.012*eye+
      x*chin*.009*spot(.012,-.049,.018,.009));
    pos.array[k+1]+=face*scale*(brow*.00021*spot(.017,.012,.014,.006)
      -nose*.00024*spot(0,-.019,.008,.010)+lip*(y+.033)*.023*mouth);
    pos.array[k+2]+=face*(lip*.00014*mouth+cheek*.00026*pad);
  }
}
