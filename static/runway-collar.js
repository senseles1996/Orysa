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
  if(id===3)return fitRawEdge(mesh);
  if(id===7)return fitSofia(mesh);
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
// Look7 has a separate 1024x2048 atlas. Its torso clips the neck at
// latitude 129, hiding the brighter skin strip baked into row 141.
function fitSofia(mesh) {
  if(mesh.userData.collarFitted)return;
  const {position:p,normal:n,uv}=mesh.geometry.attributes;
  if(!p||!n||!uv||p.count!==38836||n.count!==p.count||uv.count!==p.count)return;
  // Check both UV islands and the topology before touching either.
  const matches=(i,y,x,v)=>Math.abs(p.getY(i)-y)<1e-5 &&
    Math.abs(uv.getX(i)*1024-x)<.02 && Math.abs(uv.getY(i)*2048-v)<.02;
  if(!matches(48,1,512,1558)||!matches(13725,.853199,512,1988)||
     !matches(129*stride,.865692,28.195,1947.133)||
     !matches(130*stride-1,.865692,995.805,1947.133)||
     !matches(13790,.865199,302,233)||!matches(13856,.86129,303.796,238.056))return;
  function soften(i,q) {
    // Ease normals from the two surfaces toward a shared throat contour.
    const nx=n.getX(i)*(1-q)+q*p.getX(i)/.040;
    const ny=n.getY(i)*(1-q)+q*.4, nz=n.getZ(i)*(1-q)+q*.90;
    const len=Math.hypot(nx,ny,nz)||1;
    n.setXYZ(i,nx/len,ny/len,nz/len);
  }
  for(let i=110*stride;i<rows*stride;i++){
    const q=smooth(110,129,Math.floor(i/stride))*smooth(0,.020,p.getZ(i));
    if(!q)continue;
    soften(i,q);
    const u=uv.getX(i);
    uv.setY(i,Math.min(2009/2048,uv.getY(i)+q*60/2048));
    uv.setX(i,u+q*(.490-.81*u));
  }
  // The jacket slopes out from the vertical nape. Ease only the neck
  // normals into that slope below the hairline, with the same direction
  // at both copies of the split atlas edge.
  for(let row=118;row<rows;row++){
    const start=row*stride, edge=uv.getX(start+stride-1);
    const weight=smooth(117,129,row);
    for(let i=start;i<start+stride;i++){
      const x=p.getX(i), z=p.getZ(i);
      const q=weight*smooth(.008,-.003,z);
      if(!q)continue;
      const nx=n.getX(i)*(1-q)+q*x/.027;
      const ny=n.getY(i)*(1-q)+q*3.35;
      const nz=n.getZ(i)*(1-q)+q*(z-.003)/.034;
      const len=Math.hypot(nx,ny,nz)||1;
      n.setXYZ(i,nx/len,ny/len,nz/len);
      // On the right the ribbed trim ends short of the shoulder.
      // Bring it forward without moving the UV seam or the jacket.
      if(x>0){
        const u=uv.getX(i);
        uv.setX(i,u+q*(edge-u)*.34);
      }
    }
  }
  // Only the front halves of the first two rings of the torso.
  for(let r=0;r<2;r++)for(let col=0;col<33;col++){
    const i=rows*stride+r*66+col;
    const q=(r ? .45 : 1)*smooth(.009,.024,p.getZ(i));
    if(!q)continue;
    soften(i,q);
    uv.setX(i,uv.getX(i)+q*(.302-uv.getX(i))*.42);
  }
  n.needsUpdate=uv.needsUpdate=true;
  mesh.userData.collarFitted=true;
}

// Raw Edge has a split cylindrical head and two separate torso islands.
// Keep filtering inside the fabric at the shoulders and blend lighting
// across overlapping rings in rest space, before any animated pose.
function fitRawEdge(mesh) {
  if(mesh.userData.collarFitted)return;
  const {position:p,normal:n,uv}=mesh.geometry.attributes;
  if(p?.count!==33646||n?.count!==p.count||uv?.count!==p.count||
     Math.abs(p.getY(8584)-.863)>.0001||Math.abs(uv.getX(7855)*1024-217)>1)return;
  // The cap duplicates the top ring with independent UVs.
  for(let i=15712;i<15776;i++){
    p.setX(i,p.getX(i)*.65);
    p.setZ(i,p.getZ(i)*.77);
  }
  for(let i=7693;i<9244;i++){
    // Tuck the first jacket ring under the throat instead of leaving
    // an exposed horizontal shelf where the torso begins.
    if(i>=8584 && i<8782){
      const t=(i-8584)/66|0;
      const scale=[.65,.82,.93][t];
      p.setX(i,p.getX(i)*scale);
      p.setZ(i,p.getZ(i)*[.77,.90,.97][t]);
    }
    const x=p.getX(i), y=p.getY(i), z=p.getZ(i);
    if(y<.831||y>.8752)continue;
    const px=uv.getX(i)*1024, py=uv.getY(i)*2304;
    if(py<300) {
      const front=px<512;
      const center=front?258:768;
      const radius=(front?40:39)+Math.max(0,py-209)*1.38;
      uv.setX(i,(center+Math.max(-radius,Math.min(radius,px-center)))/1024);
    }
    const w=smooth(.841,.854,y)*(1-smooth(.866,.875,y));
    if(!w)continue;
    const nx=x*24,ny=.08+smooth(.027,.056,Math.abs(x))*.85,nz=(z-.002)*25;
    const a=n.getX(i)*(1-w)+nx*w,b=n.getY(i)*(1-w)+ny*w,c=n.getZ(i)*(1-w)+nz*w;
    const len=Math.hypot(a,b,c)||1;
    n.setXYZ(i,a/len,b/len,c/len);
  }
  p.needsUpdate=n.needsUpdate=uv.needsUpdate=true;
  mesh.userData.collarFitted=true;
}
