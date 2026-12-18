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
export function zones(mesh,num) {
  const xyz=mesh.userData.base;
  const weights=new Float32Array(xyz.length/3*2);
  for(let i=0,j=0;i<xyz.length;i+=3,j+=2) {
    const x=Math.abs(xyz[i]), y=xyz[i+1], z=xyz[i+2];
    if(num===7) {
      const uv=mesh.geometry.attributes.uv, u=uv.getX(j/2)*1024, v=uv.getY(j/2)*1536;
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
export function sculpt(mesh, {body=0,jaw=0,face=0,tone=0,hair=0}) {
  const pos=mesh.geometry.attributes.position, base=mesh.userData.base;
  mesh.material.uniforms.dye.value.fromArray(pigments[tone]||pigments[0]);
  mesh.material.uniforms.hairDye.value.fromArray(hairDyes[hair]||hairDyes[0]);
  for (let v=0;v<pos.count;v++) {
    const i=3*v, x=base[i], y=base[i+1], z=base[i+2];
    const lower=ramp(.847,.876,y)*(1-ramp(.888,.922,y));
    const head=ramp(.84,.9,y)*(1-ramp(.961,1,y));
    const torso=ramp(.06,.43,y)*(1-ramp(.732,.857,y));
    const width=body*.012*torso+face*.012*head+jaw*.013*lower;
    pos.setXYZ(v,x*(1+width),y,z*(1+body*.011*torso+jaw*.004*lower));
  }
  pos.needsUpdate=true;
  mesh.userData.fitted=Boolean(body || jaw || face);
}
