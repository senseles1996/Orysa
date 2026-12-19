// The male angular portraits from head_mesh (tools/runway/head.py) have
// 142 latitudes, including the open collar, and a duplicate nape UV seam.
// Work on the rest mesh before shape keys, garment sizing and skinning.
const rows=142, stride=97, last=(rows-1)*stride;
function smooth(a,b,q) {
  const t=Math.max(0,Math.min(1,(q-a)/(b-a)));
  return t*t*(3-2*t);
}
function section(q,curly) {
  // Ease the jaw into the sternomastoid and widen toward the clavicles.
  // Leave extra space at the front of the chin and behind the ears.
  const cheek=smooth(.365,.635,q)*(1-smooth(.66,.79,q));
  const throat=smooth(.69,.871,q);
  return [1-(curly ? .156 : .078)*cheek+.282*throat,1+.095*throat];
}
export function fitCollar(mesh,id) {
  if(![2,4,6].includes(id)||mesh.userData.collarFitted)return;
  const {position:p,normal:n,uv}=mesh.geometry.attributes;
  if(!p||!n||!uv||p.count<rows*stride)return;
  const height=p.getY(0)-p.getY(last);
  // Fail closed on a replacement asset, a reordered scan or another atlas.
  const center=(256+((id-1)%3)*512)/1536;
  if(!(height>.12&&height<.16))return;
  for(let row=0;row<rows;row++) {
    const a=row*stride;
    if(Math.abs(p.getY(a)-(1-height*row/(rows-1)))>1e-5||
       Math.abs(p.getY(a)-p.getY(a+96))>1e-5||
       Math.abs(uv.getX(a+48)-center)>1e-5||
       Math.abs(uv.getX(a+96)-uv.getX(a)-2*Math.PI*78/1536)>1e-5)return;
  }
  for(let row=0;row<rows;row++) {
    const q=row/(rows-1);
    if(q<=.365)continue;
    const [sx,sz]=section(q,id===4);
    const [loX,loZ]=section(q-.0001,id===4);
    const [hiX,hiZ]=section(q+.0001,id===4);
    const dx=(hiX-loX)/(.0002*height), dz=(hiZ-loZ)/(.0002*height);
    for(let i=row*stride;i<(row+1)*stride;i++){
      const x=p.getX(i), z=p.getZ(i);
      p.setX(i,x*sx); p.setZ(i,z*sz);
      // Inverse transpose of the varying radial scale. Preserve the
      // already welded normals across the two copies of the nape.
      const nx=n.getX(i)/sx, nz=n.getZ(i)/sz;
      const ny=n.getY(i)+nx*x*dx+nz*z*dz;
      const len=Math.hypot(nx,ny,nz)||1;
      n.setXYZ(i,nx/len,ny/len,nz/len);
      // Keep the dark side-view border out of the front of the neck.
      // Sample the same person's central strip below the chin only.
      const u=uv.getX(i)-center;
      const front=1-smooth(.029,.089,Math.abs(u));
      uv.setX(i,center+u*(1-.46*front*smooth(.724,.84,q)));
    }
  }
  p.needsUpdate=n.needsUpdate=uv.needsUpdate=true;
  mesh.userData.collarFitted=true;
}
