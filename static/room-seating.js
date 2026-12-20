// Furniture uses the same metre scale, root, camera and depth test as the
// actor. Each finish is baked into one indexed mesh per selectable item.
export function furnishings({x,z,top,floor},h,root,choice) {
  const level=(top-floor)/h;
  const walnut=[.31,.19,.15], brass=[.77,.57,.32], dark=[.13,.105,.105];
  function mesh(tag,visible,build) {
    const xyz=[],norm=[],colors=[],joints=[],weights=[],index=[];
    // Sample the fillet of each face, keeping just two samples across its
    // flat centre. Coincident edges share the same analytic normal.
    function box(cx,cy,cz,w,height,d,r,color,tilt=0) {
      const c=Math.cos(tilt),s=Math.sin(tilt);
      const half=[w/2,height/2,d/2];
      const radius=Math.min(r,...half);
      const inner=half.map(a=>a-radius);
      const grid=half.map((a,k)=>[-a,-a+radius*.5,-inner[k],inner[k],a-radius*.5,a]);
      for(let k=0;k<3;k++)for(const sign of [-1,1]){
        const u=(k+1)%3,v=(k+2)%3;
        for(let i=0;i<6;i++)for(let j=0;j<6;j++){
          const q=[];
          q[k]=sign*half[k];q[u]=grid[u][j];q[v]=grid[v][i];
          const base=q.map((a,t)=>Math.max(-inner[t],Math.min(inner[t],a)));
          const diff=q.map((a,t)=>a-base[t]),len=Math.hypot(...diff);
          const n=diff.map(a=>a/len);
          const [a,b,e]=base.map((f,t)=>f+radius*n[t]);
          const p=xyz.length/3;
          xyz.push(x+h*(cx+a),floor+h*(cy+b*c-e*s),z+h*(cz+b*s+e*c));
          norm.push(n[0],n[1]*c-n[2]*s,n[2]*c+n[1]*s);
          // Soft occlusion at the skirting and under each cushion lip.
          const light=.76+.24*Math.min(1,(cy+b)/.22)-.16*Math.max(0,-n[1]);
          colors.push(...color.map(v=>v*light));
          joints.push(root,0,0,0);weights.push(1,0,0,0);
          if(i&&j){
            if(sign>0)index.push(p-7,p-6,p,p-7,p,p-1);
            else index.push(p-7,p,p-6,p-7,p-1,p);
          }
        }
      }
    }
    function shade(cx,cy,cz){
      const count=64;
      for(const [i,[y,r]] of [[-.074,.084],[-.069,.084],[.068,.052],[.073,.052]].entries()){
        const trim=i===0||i===3;
        for(let j=0;j<count;j++){
          const a=2*Math.PI*j/count,u=Math.cos(a),v=Math.sin(a),radius=r+(j%2?.003:0);
          const b=xyz.length/3,c=j===count-1?b-j:b+1;
          xyz.push(x+h*(cx+radius*u),floor+h*(cy+y),z+h*(cz+radius*v));
          norm.push(.97*u,.243,.97*v);
          colors.push(...(trim?brass:j%2?[1,.926,.771]:[1,.79,.5]));
          joints.push(root,0,0,0);weights.push(1,0,0,0);
          if(i)index.push(b-count,b,c,c,c-count,b-count);
        }
      }
    }
    // Pillow edges pinch towards a sewn seam. Bulge the two panels
    // independently and tilt the pillow into the corner of the seat.
    function pillow(side,color){
      const n=14;
      for(const face of [-1,1])for(let i=0;i<=n;i++)for(let j=0;j<=n;j++){
        const u=2*j/n-1,v=2*i/n-1,p=xyz.length/3;
        const f=(1-u*u)*(1-v*v),d=face*.04*Math.sqrt(f);
        const a=.068*u*(1-.07*v*v),b=.076*v*(1-.07*u*u);
        const nx=u*(1-v*v)*.61,ny=v*(1-u*u)*.55,nz=face*Math.sqrt(f+.002);
        const l=Math.hypot(nx,ny,nz);
        xyz.push(x+h*(side*(.247+.22*b)+a),floor+h*(level+.075+b+.28*d),z+h*(.016+d-.28*b));
        norm.push(nx/l,(ny+.28*nz)/l,(nz-.28*ny)/l);
        colors.push(...color.map(value=>value*(.76+.24*Math.sqrt(f))));
        joints.push(root,0,0,0);weights.push(1,0,0,0);
        if(i&&j){
          const a=p-n-2;
          if(face>0)index.push(a,a+1,p,p,p-1,a);
          else index.push(a,p,a+1,p,a,p-1);
        }
      }
    }
    build(box,shade,pillow);
    return {tag,visible,xyz:new Float32Array(xyz),norm:new Float32Array(norm),
      colors:new Float32Array(colors),joints:new Uint8Array(joints),
      weights:new Float32Array(weights),index:new Uint16Array(index)};
  }
  const seats=['chair','sofa'].map(kind=>mesh(kind,()=>choice()===kind,(box,shade,pillow)=>{
    const sofa=kind==='sofa',w=sofa?.814:.493;
    const velvet=sofa?[.32,.46,.445]:[.64,.346,.246];
    const pad=sofa?[.46,.601,.56]:[.79,.477,.33];
    const cushion=sofa?[.53,.65,.608]:[.86,.563,.411];
    for(const side of [-1,1]){
      for(const front of [-1,1]){
        const a=side*(w/2-.051),b=.132*front-.021;
        box(a,.052,b,.032,.104,.032,.006,walnut);
        box(a,.01,b,.033,.02,.033,.004,brass);
      }
      box(side*(w/2-.038),(level+.18)/2,-.024,.076,level+.012,.389,.036,velvet);
    }
    box(0,.096,-.024,w-.021,.036,.39,.013,walnut);
    box(0,(level+.042)/2,-.024,w-.035,level-.139,.376,.021,velvet);
    box(0,level+.045,-.191,w-.066,.331,.079,.034,velvet,-.09);
    box(0,level-.039,.014,w-.145,.078,.337,.034,pad);
    const count=sofa?3:1,span=(w-.144)/count;
    for(let i=0;i<count;i++)box((i-(count-1)/2)*span,level+.106,-.131,
      span-.002,.236,.108,.045,cushion,-.13);
    if(sofa)for(const side of [-1,1])
      pillow(side,side<0?[.89,.706,.481]:[.87,.82,.715]);
  }));
  const lamp=mesh('lamp',()=>choice('lamp'),(box,shade)=>{
    const a=-.32,b=-.315;
    box(a,.008,b,.119,.016,.119,.007,dark);
    box(a,.022,b,.059,.019,.059,.007,brass);
    box(a,.335,b,.009,.64,.009,.004,brass);
    shade(a,.675,b);
  });
  return [...seats,lamp];
}
