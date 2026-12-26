// Three views of one pose. Only read the already dressed scene and never tick
// the mixer, copy the scan texture or persist the user's photo in the studio.
const width=1280,height=2160;
const angles=[0,Math.PI*.40,Math.PI*.93];

function framing(root,frame){
  // Accumulate bounds in world space, including the actual skin and current
  // expression, so a ponytail, a lean or a raised arm changes the framing.
  const p=root.position.clone(),views=angles.map(a=>({
    cos:Math.cos(a),sin:Math.sin(a),left:Infinity,right:-Infinity,near:-Infinity
  }));
  let bottom=Infinity,top=-Infinity;
  root.updateMatrixWorld(true);
  root.traverseVisible(mesh=>{
    if(!mesh.isMesh)return;
    const head=mesh.userData.style!=null||/^(AvatarHead|haircut|Honey|Brown|Biscuit|Braids)/i.test(mesh.material.name);
    if(frame===2&&!head)return;
    const count=mesh.geometry.attributes.position.count;
    for(let i=0;i<count;i++){
      mesh.getVertexPosition(i,p).applyMatrix4(mesh.matrixWorld);
      top=Math.max(top,p.y);bottom=Math.min(bottom,p.y);
      // Frame the torso at waist level even if the dancer steps sideways.
      if(frame===1&&!head&&mesh.material.name!=='outfit_top')continue;
      const x=p.x-root.position.x,z=p.z-root.position.z;
      for(const view of views){
        const across=x*view.cos+z*view.sin;
        view.left=Math.min(view.left,across);
        view.right=Math.max(view.right,across);
        view.near=Math.max(view.near,z*view.cos-x*view.sin);
      }
    }
  });
  const span=Math.max(...views.map(v=>v.right-v.left)),depth=Math.max(...views.map(v=>v.near));
  const extent=frame===0?Math.max((top-bottom)*1.10,span*height/width*1.07):
    frame===1?Math.max(.54,(top-bottom)*.57):Math.max(.22,span*height/width*1.09);
  if(!Number.isFinite(extent+depth+top+bottom))throw Error('Empty rig');
  return {views,extent,depth,center:frame===0?(top+bottom)*.5:top-extent*.44};
}

export async function portraitStill({actor,scene,camera,renderer},frame){
  if(!actor||!renderer||renderer.getContext().isContextLost())throw Error('Model unavailable');
  const {root}=actor,live=renderer.domElement,angle=root.rotation.y;
  const original=[live.width,live.height];
  const {views,extent,depth,center}=framing(root,frame);
  const sheet=document.createElement('canvas');
  sheet.width=3*width;sheet.height=height;
  try{
    const ctx=sheet.getContext('2d',{alpha:false});
    if(!ctx)throw Error('Canvas unavailable');
    const lens=camera.clone();
    lens.position.set(0,center,3.19+root.position.z);
    lens.aspect=width/height;
    lens.zoom=(3.19-depth)*2*Math.tan(lens.fov*Math.PI/360)/extent;
    try{
      // Reuse one context and keep the depth and MSAA buffers small on phones.
      renderer.setSize(width,height/2,false);
      for(const [index,view] of views.entries()){
        root.rotation.y=angle+angles[index];
        lens.position.x=root.position.x+(view.left+view.right)*.5;
        const x=width*index;
        const bg=ctx.createRadialGradient(x+width*.53,810,40,x+width*.5,990,1630);
        bg.addColorStop(0,'#fcf6f0');bg.addColorStop(.55,'#ede6e3');bg.addColorStop(1,'#c9bdc2');
        ctx.fillStyle=bg;ctx.fillRect(x,0,width,height);
        for(const y of [0,height/2]){
          lens.setViewOffset(width,height,0,y,width,height/2);
          renderer.render(scene,lens);
          const gl=renderer.getContext();
          if(gl.drawingBufferWidth!==width||gl.drawingBufferHeight!==height/2)throw Error('Incomplete export');
          ctx.drawImage(live,x,y);
        }
      }
      ctx.fillStyle='#fff9f3';
      for(const x of [width,width*2])ctx.fillRect(x-2,0,4,height);
    }finally{
      root.rotation.y=angle;
      renderer.setSize(...original,false);
      renderer.render(scene,camera);
    }
    return await new Promise((resolve,reject)=>sheet.toBlob(blob=>
      blob?resolve(blob):reject(Error('PNG unavailable')),'image/png'));
  }finally{sheet.width=sheet.height=0;}
}
