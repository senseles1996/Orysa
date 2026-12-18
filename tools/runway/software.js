// Orthographic, textured triangle rasterizer for devices without WebGL2.
// Input is the same indexed, unlit standing mesh as in the GPU renderer.
export function software(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw Error('Canvas 2D unavailable');
  const w = canvas.width = Math.min(512, Math.max(384, Math.ceil(innerHeight*.61)));
  const h = canvas.height = w*3;
  const depth = new Float32Array(w*h);
  const image = ctx.createImageData(w,h);
  const pixels = new Uint32Array(image.data.buffer);
  let source, texture, projected = new Float32Array(0);

  return mesh => {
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
    if (projected.length < pos.length) projected = new Float32Array(pos.length);
    const c = Math.cos(mesh.rotation.y), s = Math.sin(mesh.rotation.y);
    const p = projected;
    for (let i=0; i<pos.length; i+=3) {
      p[i] = w/2 + h*(pos[i]*c + pos[i+2]*s) - .5;
      p[i+1] = (1-pos[i+1])*h - .5;
      p[i+2] = pos[i+2]*c - pos[i]*s;
    }
    depth.fill(-Infinity);
    pixels.fill(0);
    const ids = index.array;
    for (let i=0; i<ids.length; i+=3) {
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
          const tx=Math.floor((u+bu*r+du*t)*map.width);
          const ty=Math.floor((v+bv*r+dv*t)*map.height);
          pixels[offset]=texture[ty*map.width+tx];
        }
      }
    }
    ctx.putImageData(image,0,0);
  };
}
