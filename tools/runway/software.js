import {scanPixel} from './scan-layers.js';
// Fallback renderer with the same glTF joints, camera and depth order as WebGL2.
// Evaluate diffuse and rim lighting per vertex to keep the CPU path usable.
export function software(canvas,wide) {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw Error('Canvas 2D unavailable');
  const base = Math.min(390, Math.max(258, Math.ceil(innerHeight*.44)));
  const h = canvas.height = base*3;
  let w = canvas.width = wide?Math.round(h*.54):base;
  let depth = new Float32Array(w*h);
  let image = ctx.createImageData(w,h);
  let pixels = new Uint32Array(image.data.buffer);
  let source, texture, projected = new Float32Array(0);

  function draw(mesh, light,zoom,cameraY) {
    depth.fill(-Infinity);
    pixels.fill(0);
    raster(mesh,light,zoom,cameraY);
    for(const garment of mesh.userData.clothes||[])raster(garment,light,zoom,cameraY);
    const vest=mesh.userData.vest;
    if(vest)raster(vest,light,zoom,cameraY);
    ctx.putImageData(image,0,0);
  }
  // Apply the same eye projection as the shader, only to the face inset.
  // Keep the source atlas immutable so gaze, blinks and recorded winks can overlap.
  function eyePixel(x,y,uniforms,sample){
    const left=x<256;
    const socket=(left?uniforms.leftSocket:uniforms.rightSocket).value;
    const u=(x+.5-socket[0])/24, v=(y+.5-2048-socket[1])/socket[2]+u*socket[3];
    const r=u*u+v*v;
    if(r>=1.25)return sample;
    const aperture=Math.min(1,(1.25-r)/.61);
    const lids=uniforms.scanLids?.value;
    const recorded=lids?.[left?0:1];
    const closure=recorded>=0?recorded:uniforms.blink.value;
    const curve=.28-.4*u*u, upper=-1.17+closure*(curve+1.17);
    const lower=1.08+closure*(curve-1.08);
    // Preserve the iris while the lid is open. Occlude reflections on a wink.
    const inside=v>upper+.1&&v<lower-.07;
    const dx=u-uniforms.glance.value*.196+.19;
    const dy=(v+.24)*.52;
    const glint=inside?(1-closure)*Math.max(0,1-95*(dx*dx+dy*dy))**2:0;
    let tint=1;
    let color=texture[y*2048+x-Math.round(4.71*uniforms.glance.value)];
    if(closure>.04&&(v<upper+.1||v>lower-.07)){
      const skinRow=y-Math.round(12.8+v*5.12);
      color=texture[skinRow*2048+x];
      tint=1-.54*Math.max(0,1-Math.abs(v-upper)/.26)*Math.min(1,closure*3.6);
    }
    let result=0;
    for(let shift=0;shift<=16;shift+=8){
      const a=(sample>>shift)&255,b=(color>>shift)&255;
      result|=Math.min(255,Math.round(a+(tint*b-a+glint*61)*aperture))<<shift;
    }
    return result;
  }
  function raster(mesh,light,zoom,cameraY) {
    const map = mesh.material.map.image;
    if (map !== source) {
      const sheet = document.createElement('canvas');
      sheet.width = map.width;
      sheet.height = map.height;
      const tmp = sheet.getContext('2d');
      tmp.drawImage(map,0,0);
      texture = new Uint32Array(tmp.getImageData(0,0,map.width,map.height).data.buffer);
      source = map;
    }
    const {attributes, index} = mesh.geometry;
    const pos = attributes.position.array, uv = attributes.uv.array;
    const normal = attributes.normal.array, joints = attributes.skinIndex.array;
    const weights = attributes.skinWeight.array, matrices = mesh.skeleton.boneMatrices;
    const count = attributes.position.count, g = pos.length;
    if (projected.length < count*5) projected = new Float32Array(count*5);
    const p = projected;
    const uniforms = mesh.material.uniforms;
    const scan=uniforms.modelID.value>7 && map.width===2048 && map.height===2560;
    const zone=attributes.portraitZones.array;
    const cloth=uniforms.dye.value, hair=uniforms.hairDye.value;
    const {x:lx,y:ly,z:lz} = uniforms.key.value;
    const [red,green,blue] = light.edge;
    for (let v=0; v<count; v++) {
      const i=v*3, x=pos[i],y=pos[i+1],z=pos[i+2];
      const nx=normal[i],ny=normal[i+1],nz=normal[i+2];
      let px=0,py=0,pz=0,dx=0,dy=0,dz=0;
      for (let j=v*4;j<v*4+4;j++) {
        const t=weights[j];
        if (!t) break;
        const m=joints[j]*16;
        px+=t*(x*matrices[m]+y*matrices[m+4]+z*matrices[m+8]+matrices[m+12]);
        py+=t*(x*matrices[m+1]+y*matrices[m+5]+z*matrices[m+9]+matrices[m+13]);
        pz+=t*(x*matrices[m+2]+y*matrices[m+6]+z*matrices[m+10]+matrices[m+14]);
        dx+=t*(nx*matrices[m]+ny*matrices[m+4]+nz*matrices[m+8]);
        dy+=t*(nx*matrices[m+1]+ny*matrices[m+5]+nz*matrices[m+9]);
        dz+=t*(nx*matrices[m+2]+ny*matrices[m+6]+nz*matrices[m+10]);
      }
      const focal = zoom*h*3.020/(3.19-pz);
      p[i] = w/2 + focal*px - .5;
      p[i+1] = h/2 + (cameraY-py)*focal - .5;
      p[i+2] = pz;
      p[g+v] = .73 + Math.max(0,Math.min(1,lx*dx+ly*dy+lz*dz+.16))*.38;
      const edge = Math.max(0, .85*dx+.35*dy-.32*dz);
      p[g+count+v] = 56*edge*edge + 36*(1-Math.abs(dz))**3;
    }
    const ids = index.array;
    const end=Math.min(ids.length,mesh.geometry.drawRange.count);
    for (let i=0; i<end; i+=3) {
      const a=ids[i], b=ids[i+1], d=ids[i+2];
      const x=p[3*a], y=p[3*a+1], z=p[3*a+2];
      const bx=p[3*b]-x, by=p[3*b+1]-y, bz=p[3*b+2]-z;
      const dx=p[3*d]-x, dy=p[3*d+1]-y, dz=p[3*d+2]-z;
      const area=bx*dy-by*dx;
      if (Math.abs(area)<1e-6) continue;
      const x0=Math.max(0,Math.ceil(x+Math.min(0,bx,dx)));
      const y0=Math.max(0,Math.ceil(y+Math.min(0,by,dy)));
      const x1=Math.min(w-1,Math.floor(x+Math.max(0,bx,dx)));
      const y1=Math.min(h-1,Math.floor(y+Math.max(0,by,dy)));
      const ca=zone[a*2], cb=zone[b*2]-ca, cd=zone[d*2]-ca;
      const ha=zone[a*2+1], hb=zone[b*2+1]-ha, hd=zone[d*2+1]-ha;
      const gain=p[g+a], gb=p[g+b]-gain, gd=p[g+d]-gain;
      const rim=p[g+count+a], rb=p[g+count+b]-rim, rd=p[g+count+d]-rim;
      const u=uv[2*a], v=uv[2*a+1];
      const bu=uv[2*b]-u, bv=uv[2*b+1]-v;
      const du=uv[2*d]-u, dv=uv[2*d+1]-v;
      for (let row=y0; row<=y1; row++) {
        for (let col=x0; col<=x1; col++) {
          const r=((col-x)*dy-(row-y)*dx)/area;
          const t=((row-y)*bx-(col-x)*by)/area;
          if (r<-.00001 || t<-.00001 || r+t>1.00001) continue;
          const offset=row*w+col, distance=z+bz*r+dz*t;
          if (distance<=depth[offset]) continue;
          depth[offset]=distance;
          const tx=Math.max(0,Math.min(map.width-1,Math.floor((u+bu*r+du*t)*map.width)));
          const ty=Math.max(0,Math.min(map.height-1,Math.floor((v+bv*r+dv*t)*map.height)));
          let sampled=scanPixel(attributes.scanCloth,texture[ty*map.width+tx],a,b,d,r,t,pos,uv,uniforms.scanCut?.value);
          if(scan&&ty>2228&&ty<2358&&tx>152&&tx<360)sampled=eyePixel(tx,ty,uniforms,sampled);
          const value=gain+gb*r+gd*t, shine=rim+rb*r+rd*t;
          const tc=ca+cb*r+cd*t, th=ha+hb*r+hd*t;
          const rr=Math.min(255,(sampled&255)*value*(1+(cloth.x-1)*tc+(hair.x-1)*th)+red*shine);
          const gg=Math.min(255,((sampled>>8)&255)*value*(1+(cloth.y-1)*tc+(hair.y-1)*th)+green*shine);
          const bb=Math.min(255,((sampled>>16)&255)*value*(1+(cloth.z-1)*tc+(hair.z-1)*th)+blue*shine);
          pixels[offset]=0xff000000 | rr | (gg<<8) | (bb<<16);
        }
      }
    }
  }
  draw.resize=aspect=>{
    const width=Math.round(h*aspect);
    if(width===w)return;
    w=canvas.width=width;
    depth=new Float32Array(w*h);
    image=ctx.createImageData(w,h);
    pixels=new Uint32Array(image.data.buffer);
  };
  return draw;
}
