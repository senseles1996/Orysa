// Low-power path for Orysa's opaque, fully framed GLB figures and items.
// Keep the animated skeleton, fitted geometry, projection and camera controls.
// Evaluate skinning on the CPU only on demand. Skip reflective/translucent FX.
import { Matrix4, Vector3 } from "three";

export function canvasRenderer(canvas) {
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas unavailable");
  canvas.dataset.renderer = "canvas";
  let sizeW, sizeH, w, h, frame, depth, dpr = 1;
  let work = new Float32Array(0);
  const mvp = new Matrix4(), point = new Vector3();
  const texels = new WeakMap();
  const clamp = x => Math.max(0,Math.min(255,x));
  function texture(map) {
    const img = map?.image;
    if (!img?.width || !img.height || img.data) return null;
    if (!texels.has(img)) {
      const src = document.createElement("canvas");
      const scale = Math.min(1,768/Math.max(img.width,img.height));
      src.width = Math.max(1, Math.round(img.width*scale));
      src.height = Math.max(1, Math.round(img.height*scale));
      const tmp = src.getContext("2d");
      tmp.drawImage(img,0,0,src.width,src.height);
      texels.set(img,tmp.getImageData(0,0,src.width,src.height));
    }
    return texels.get(img);
  }
  function draw(mesh) {
    if (!mesh.isMesh || mesh.parent?.isScene) return;
    const mat = mesh.material;
    if (!mat?.color || mat.opacity < .45 || !mat.visible) return;
    const g = mesh.geometry, count = g.attributes.position.count;
    const tex = g.attributes.uv && texture(mat.map);
    const paint = mat.userData.previewColor && !tex ? mat.userData.previewColor : mat.color;
    const rgb = paint.clone().convertLinearToSRGB();
    const verts = mat.vertexColors && g.attributes.color;
    if (work.length < count * 10) work = new Float32Array(count * 10);
    const p = work;
    const indices = g.index?.array;
    const size = indices ? indices.length : count;
    const end = Math.min(size,g.drawRange.start + g.drawRange.count);
    const start = g.drawRange.start;
    // 0..2 world position, then projected x, y, z, smooth normal and shade.
    for (let i=0; i<count; i++) {
      const j = i*10;
      mesh.getVertexPosition(i,point).applyMatrix4(mesh.matrixWorld);
      p[j]=point.x; p[j+1]=point.y; p[j+2]=point.z;
      point.applyMatrix4(mvp);
      p[j+3]=(point.x+1)*w/2-.5;
      p[j+4]=(1-point.y)*h/2-.5;
      p[j+5]=point.z;
      p[j+6]=p[j+7]=p[j+8]=0;
    }
    for (let i=start; i<end; i+=3) {
      const a=(indices?indices[i]:i)*10, b=(indices?indices[i+1]:i+1)*10, c=(indices?indices[i+2]:i+2)*10;
      const x=p[b]-p[a], y=p[b+1]-p[a+1], z=p[b+2]-p[a+2];
      const X=p[c]-p[a], Y=p[c+1]-p[a+1], Z=p[c+2]-p[a+2];
      const nx=y*Z-z*Y, ny=z*X-x*Z, nz=x*Y-y*X;
      p[a+6]+=nx; p[b+6]+=nx; p[c+6]+=nx;
      p[a+7]+=ny; p[b+7]+=ny; p[c+7]+=ny;
      p[a+8]+=nz; p[b+8]+=nz; p[c+8]+=nz;
    }
    for (let i=0; i<count*10; i+=10) {
      const x=p[i+6], y=p[i+7], z=p[i+8];
      const len=Math.sqrt(x*x+y*y+z*z)||1;
      p[i+9]=.56+.54*Math.max(0,(.42*x+.51*y+.75*z)/len)+.15*Math.max(0,-x/len);
    }
    const dst=frame.data, uv=g.attributes.uv;
    for (let i=start; i<end; i+=3) {
      const A=indices?indices[i]:i, B=indices?indices[i+1]:i+1, C=indices?indices[i+2]:i+2;
      const a=A*10,b=B*10,c=C*10;
      const x=p[a+3],y=p[a+4],z=p[a+5];
      const bx=p[b+3]-x,by=p[b+4]-y,cx=p[c+3]-x,cy=p[c+4]-y;
      const area=bx*cy-by*cx;
      if (Math.abs(area)<1e-6 || (area>0 && mat.side===0 && mesh.isSkinnedMesh)) continue;
      const top=Math.max(0,Math.ceil(y+Math.min(0,by,cy)));
      const bottom=Math.min(h-1,Math.floor(y+Math.max(0,by,cy)));
      const left=Math.max(0,Math.ceil(x+Math.min(0,bx,cx)));
      const right=Math.min(w-1,Math.floor(x+Math.max(0,bx,cx)));
      if (left>right || top>bottom) continue;
      for(let row=top;row<=bottom;row++) for(let col=left;col<=right;col++) {
        const u=((col-x)*cy-(row-y)*cx)/area, v=((row-y)*bx-(col-x)*by)/area, t=1-u-v;
        if (Math.min(u,v,t)<-1e-5) continue;
        const k=row*w+col, d=z*t+p[b+5]*u+p[c+5]*v;
        if (d>=depth[k] || d< -1) continue;
        const light=p[a+9]*t+p[b+9]*u+p[c+9]*v;
        let r=255,g=255,blue=255;
        if (tex) {
          const U=uv.getX(A)*t+uv.getX(B)*u+uv.getX(C)*v;
          const V=uv.getY(A)*t+uv.getY(B)*u+uv.getY(C)*v;
          const ix=Math.min(tex.width-1,Math.max(0,Math.floor(U*tex.width)));
          const iy=Math.min(tex.height-1,Math.max(0,Math.floor((mat.map.flipY?1-V:V)*tex.height)));
          const idx=(iy*tex.width+ix)*4;
          if(tex.data[idx+3]<mat.alphaTest*255) continue;
          r=tex.data[idx];g=tex.data[idx+1];blue=tex.data[idx+2];
        } else if (verts) {
          r*=Math.sqrt(verts.getX(A));g*=Math.sqrt(verts.getY(A));blue*=Math.sqrt(verts.getZ(A));
        }
        depth[k]=d;
        dst[4*k]=clamp(rgb.r*r*light);
        dst[4*k+1]=clamp(rgb.g*g*light);
        dst[4*k+2]=clamp(rgb.b*blue*light);
        dst[4*k+3]=255;
      }
    }
  }
  return {
    cpu:true, domElement:canvas, shadowMap:{}, capabilities:{getMaxAnisotropy:()=>1},
    setPixelRatio(value) { dpr=value; },
    getPixelRatio() { return dpr; },
    getSize(target) { return target.set(sizeW,sizeH); },
    getContext() { return ctx; },
    setSize(width,height) {
      sizeW = width; sizeH = height;
      const scale=Math.min(dpr,640/Math.max(width,height));
      const W=Math.max(1,Math.round(width*scale)), H=Math.max(1,Math.round(height*scale));
      if (W===w && H===h) return;
      canvas.width=w=W; canvas.height=h=H;
      depth=new Float32Array(w*h);
      frame=ctx.createImageData(w,h);
      this.dirty=true;
    },
    render(scene,camera) {
      scene.updateMatrixWorld(true);
      camera.updateMatrixWorld(true);
      mvp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
      frame.data.fill(0);depth.fill(1);
      scene.traverseVisible(draw);
      ctx.putImageData(frame,0,0);
      this.dirty=false;
    },
    dispose() { work=frame=depth=null; }
  };
}
