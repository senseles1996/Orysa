import { Bone, Skeleton, SkinnedMesh, Uint16BufferAttribute, Float32BufferAttribute,
  Mesh, SphereGeometry, MeshPhysicalMaterial, Color } from 'three';

// Pivots are calibrated for Orysa's seated puppy in item-puppy.glb.
// The feet stay planted while the ribcage, head, ears and tail move separately.
export function rigPuppy(root, canvas, signal, animate) {
  const model=root.getObjectByName('item-puppy');
  if(!model?.isMesh || model.isSkinnedMesh)return;
  const geom=model.geometry, p=geom.attributes.position;
  geom.computeBoundingBox();
  const unit=geom.boundingBox.max.z;
  const body=new SkinnedMesh(geom,model.material);
  body.name=model.name;
  body.position.copy(model.position);
  body.quaternion.copy(model.quaternion);
  body.scale.copy(model.scale);
  model.parent.add(body);
  model.removeFromParent();
  const bone=(name,parent,x,y,z)=>{
    const b=new Bone();
    b.name=name;
    b.position.set(x*unit,y*unit,z*unit);
    parent.add(b);
    return b;
  };
  const seat=bone('Seat',body,0,0,0);
  const chest=bone('Chest',seat,0,-.46,.04);
  const head=bone('Head',chest,0,.63,.19);
  const tail=bone('Tail',seat,0,-.58,-.59);
  const tip=bone('Tip',tail,0,.28,-.21);
  const left=bone('Left ear',head,.39,.5,.04);
  const right=bone('Right ear',head,-.39,.5,.04);
  const ids=new Uint16Array(p.count*4), weights=new Float32Array(p.count*4);
  const coat=new Float32Array(p.count*3);
  const honey=new Color('#d49658'), cream=new Color('#ffebcf'), brown=new Color('#884321');
  const pigment=new Color();
  const fade=t=>{t=Math.min(1,Math.max(0,t));return t*t*(3-2*t);};
  for(let i=0;i<p.count;i++) {
    const x=p.getX(i)/unit,y=p.getY(i)/unit,z=p.getZ(i)/unit;
    const bib=fade((z-.15)/.22)*fade((.31-Math.abs(x))/.17)*fade((.21-y)/.19);
    const muzzle=fade((z-.76)/.12)*fade((.53-y)/.12);
    const ears=fade((Math.abs(x)-.32)/.15)*fade((y-.17)/.18);
    const socks=fade((-y-.74)/.19);
    pigment.copy(honey).lerp(cream,Math.max(bib,muzzle,socks)).lerp(brown,ears)
      .multiplyScalar(.96+.04*Math.sin(90*x+124*y+65*z)).toArray(coat,i*3);
    const wag=fade((-z-.56)/.19)*fade((y+.8)/.29);
    if(wag>0) {
      const end=fade((y+.5)/.31);
      ids.set([0,3,4,0],i*4);
      weights.set([1-wag,wag*(1-end),wag*end,0],i*4);
    } else {
      const upper=fade((y+.71)/.74);
      const neck=fade((y-.035)/.27);
      const ear=fade((Math.abs(x)-.37)/.21)*fade((y-.19)/.15);
      ids.set([0,1,2,x>0?5:6],i*4);
      weights.set([1-upper,upper-neck,neck*(1-ear),neck*ear],i*4);
    }
  }
  geom.setAttribute('skinIndex',new Uint16BufferAttribute(ids,4));
  geom.setAttribute('skinWeight',new Float32BufferAttribute(weights,4));
  geom.setAttribute('color',new Float32BufferAttribute(coat,3));
  body.material.color.set(0xffffff);
  body.material.vertexColors=true;
  body.material.emissiveIntensity=.008;
  const detail=(x,y,z,rx,ry,rz,color)=>{
    const piece=new Mesh(new SphereGeometry(1,20,14),new MeshPhysicalMaterial({
      color,roughness:.22,clearcoat:.78,clearcoatRoughness:.12
    }));
    piece.position.set(x*unit,(y-.17)*unit,(z-.23)*unit);
    piece.scale.set(rx*unit,ry*unit,rz*unit);
    head.add(piece);
    return piece;
  };
  for(const side of [-1,1]){
    detail(.215*side,.564,.765,.061,.069,.056,0x1a0c06);
    detail(.215*side-.012,.59,.816,.011,.011,.007,0xfff8e8);
  }
  detail(0,.392,.967,.095,.067,.054,0x29160e);
  const rig=new Skeleton([seat,chest,head,tail,tip,left,right]);
  body.bind(rig);
  body.frustumCulled=false;
  signal.addEventListener('abort',()=>rig.dispose(),{once:true});
  if(!animate)return;
  canvas.dataset.companion='ready';
  let interest=0,target=0,turn=0,phase=0;
  function attend(event) {
    const rect=canvas.getBoundingClientRect();
    target=Math.min(1,Math.max(-1,2*(event.clientX-rect.left)/rect.width-1));
    interest=1;
  }
  canvas.addEventListener('pointermove',attend,{signal});
  canvas.addEventListener('pointerdown',attend,{signal});
  canvas.addEventListener('focus',()=>{interest=1;},{signal});
  return dt=>{
    phase+=dt;
    interest*=Math.exp(-dt*.81);
    const glance=.23*Math.tanh(2.5*Math.sin(phase*1.08));
    turn+=(glance*(1-interest)+target*.52*interest-turn)*(1-Math.exp(-dt*5.3));
    head.rotation.y=turn;
    head.rotation.z=-.23*turn+.16*interest+.065*Math.sin(phase*1.6);
    head.rotation.x=-.06*interest+.045*Math.sin(phase*2.17);
    chest.rotation.x=.015*Math.sin(phase*3.1);
    const wag=.22+.32*interest+.08*Math.sin(phase*2.33);
    tail.rotation.z=wag*Math.sin(phase*10);
    tip.rotation.z=.78*wag*Math.sin(phase*10-.82);
    left.rotation.z=.058*Math.sin(phase*2.14)+interest*.16;
    right.rotation.z=-.066*Math.sin(phase*2.14-.55)-interest*.11;
  };
}
