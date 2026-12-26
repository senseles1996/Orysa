// Shared orthographic renderer for the small game boards. No context per WebGL
// surface, asset fetches or idle frame loop. Z is resolved for every pixel.
(() => {
  "use strict";
  const rad=Math.PI/180, {cos,sin,min,max,sqrt}=Math;
  const solids=new Map();
  function mesh(type,round,detail) {
    const key=type+":"+round+":"+detail;
    if(solids.has(key))return solids.get(key);
    const vertices=[], triangles=[];
    function vertex(x,y,z,nx,ny,nz) {
      vertices.push(x,y,z,nx,ny,nz);
      return vertices.length/6-1;
    }
    function quad(a,b,c,d){triangles.push(a,b,c,a,c,d);}
    if(type==="box"){
      // Normals at each bevel edge join the flat faces continuously.
      const values=round?[-1,-1+round,1-round,1]:[-1,1], n=values.length;
      for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
        const base=vertices.length/6;
        for(let i=0;i<n;i++)for(let j=0;j<n;j++){
          const p=[0,0,0], normal=[0,0,0];
          p[axis]=normal[axis]=sign;
          p[(axis+1)%3]=values[i];p[(axis+2)%3]=values[j];
          if(round) {
            for(let k=0;k<3;k++)if(Math.abs(p[k])===1)normal[k]=p[k];
            const length=Math.hypot(...normal);
            for(let k=0;k<3;k++)if(normal[k]){
              normal[k]/=length;
              p[k]-=Math.sign(p[k])*round*(1-Math.abs(normal[k]));
            }
          }
          vertex(...p,...normal);
          if(i&&j){const a=base+(i-1)*n+j-1;quad(a,a+1,a+n+1,a+n);}
        }
      }
    }else if(type==="sphere"){
      const n=detail, rings=n/2;
      for(let j=0;j<=rings;j++){
        const a=j*Math.PI/rings, y=cos(a);
        for(let i=0;i<n;i++){
          const b=i*2*Math.PI/n,x=sin(a)*cos(b),z=sin(a)*sin(b);
          vertex(x,y,z,x,y,z);
          if(j){const k=(j-1)*n+i,l=(j-1)*n+(i+1)%n;quad(k,l,l+n,k+n);}
        }
      }
    }else{
      const n=detail;
      for(let i=0;i<n;i++){
        const x=cos(i*2*Math.PI/n),z=sin(i*2*Math.PI/n);
        vertex(x,-1,z,0,-1,0);
        vertex(x,-1,z,x,0,z);
        vertex(x,1,z,x,0,z);
        vertex(x,1,z,0,1,0);
      }
      for(let i=0;i<n;i++){
        const a=i*4,b=(i+1)%n*4;
        quad(a+1,a+2,b+2,b+1);
        if(i&&i<n-1)triangles.push(0,a,b,3,a+3,b+3);
      }
    }
    const result={v:new Float32Array(vertices),t:new Uint16Array(triangles)};
    solids.set(key,result);
    return result;
  }
  const scratch=new Float32Array(6*32*17);
  const resize=typeof ResizeObserver==="function" && new ResizeObserver(entries=>{
    for(const {target} of entries) if(target.clientWidth && target.clientHeight) target.paintBoard?.();
  });
  function scene(canvas,options={}) {
    if(!canvas)return null;
    const ctx=canvas.getContext("2d",{alpha:true});
    if(!ctx)return null;
    const camera={width:7,elevation:55,yaw:0,...options};
    const parts=[];
    let image,depth,w,h,basis,zoom;
    function setCamera(data){
      Object.assign(camera,data);
      const a=camera.elevation*rad,b=camera.yaw*rad;
      basis=[cos(b),0,-sin(b),sin(a)*sin(b),-cos(a),sin(a)*cos(b),
        cos(a)*sin(b),sin(a),cos(a)*cos(b)];
    }
    setCamera({});
    function project(x,y,z) {
      const width=canvas.clientWidth||canvas.width,height=canvas.clientHeight||canvas.height;
      const k=width/camera.width,b=basis;
      return [width/2+k*(x*b[0]+z*b[2]),height/2+k*(x*b[3]+y*b[4]+z*b[5])];
    }
    function add(type,x,y,z,dx,dy,dz,color,o={}){
      const hex=color.substring(1);
      parts.push({type,x,y,z,dx,dy,dz,o,
        tint:parseInt(hex.length===3?hex.replace(/./g,"$&$&"):hex.slice(0,6),16)});
    }
    function raster(a,b,c){
      const v=scratch, ax=v[a],ay=v[a+1],bx=v[b],by=v[b+1],cx=v[c],cy=v[c+1];
      const ex=bx-ax,ey=by-ay,fx=cx-ax,fy=cy-ay;
      let det=ex*fy-ey*fx;
      if(Math.abs(det)<.002)return;
      const x0=max(0,Math.ceil(min(ax,bx,cx))),x1=min(w-1,Math.floor(max(ax,bx,cx)));
      const y0=max(0,Math.ceil(min(ay,by,cy))),y1=min(h-1,Math.floor(max(ay,by,cy)));
      if(x0>x1||y0>y1)return;
      const ux=fy/det,uy=-fx/det,vx=-ey/det,vy=ex/det;
      const az=v[a+2],bz=v[b+2]-az,cz=v[c+2]-az;
      const data=image.data;
      for(let y=y0;y<=y1;y++){
        let u=(x0-ax)*ux+(y-ay)*uy,t=(x0-ax)*vx+(y-ay)*vy;
        for(let x=x0,k=y*w+x0;x<=x1;x++,k++,u+=ux,t+=vx){
          if(u<-.00002||t<-.00002||u+t>1.00002)continue;
          const d=az+u*bz+t*cz;
          if(d<=depth[k])continue;
          depth[k]=d;
          const idx=k*4,r=1-u-t;
          data[idx]=r*v[a+3]+u*v[b+3]+t*v[c+3];
          data[idx+1]=r*v[a+4]+u*v[b+4]+t*v[c+4];
          data[idx+2]=r*v[a+5]+u*v[b+5]+t*v[c+5];
          data[idx+3]=255;
        }
      }
    }
    function drawPart({type,x,y,z,dx,dy,dz,tint,o}){
      // Reserve the fine mesh for visible silhouettes, not tiny decorations.
      const radius=zoom*(type==="sphere"?max(dx,dy,dz):max(dx,dz));
      const detail=type==="box"?0:radius>=48?32:radius<9?12:type==="sphere"?20:24;
      const shape=mesh(type,type==="box"&&o.round?min(.85,max(.06,Math.round(20*o.round/min(dx,dy,dz))/20)):0,detail);
      const X=(o.rx||0)*rad,Y=(o.ry||0)*rad,Z=(o.rz||0)*rad;
      const sx=sin(X),cx=cos(X),sy=sin(Y),cy=cos(Y),sz=sin(Z),cz=cos(Z);
      const m=basis,v=shape.v,p=scratch;
      const r=tint>>16,g=tint>>8&255,b=tint&255;
      const metal=o.metal??.06,rough=o.rough??.48;
      const shininess=6+(1-rough)**2*80;
      // A cool area light grazes the varnish. Metals take on their own
      // colour at the highlight, while plastic keeps a white reflection.
      const gloss=1-rough,colour=metal*.65;
      const sr=1-colour*(1-r/255),sg=1-colour*(1-g/255),sb=1-colour*(1-b/255);
      for(let i=0;i<v.length;i+=6){
        for(let j=0;j<2;j++){
          const index=i+j*3;
          let u=v[index]*(j?1:dx),k=v[index+1]*(j?1:dy),q=v[index+2]*(j?1:dz);
          // On a shallow table the edge radius is measured in world units.
          if(!j && type==="box" && o.round && o.edge!==false){
            const edge=min(dx,dy,dz);
            u=Math.sign(u)*(dx-edge+edge*Math.abs(v[index]));
            k=Math.sign(k)*(dy-edge+edge*Math.abs(v[index+1]));
            q=Math.sign(q)*(dz-edge+edge*Math.abs(v[index+2]));
          }
          if(j && type==="sphere" && (dx!==dy||dy!==dz)){
            u/=dx;k/=dy;q/=dz;
            const length=sqrt(u*u+k*k+q*q);
            u/=length;k/=length;q/=length;
          }
          const l=k*cx-q*sx, n=k*sx+q*cx;
          const s=u*cy+n*sy;
          const px=s*cz-l*sz+(j?0:x),py=s*sz+l*cz+(j?0:y),pz=n*cy-u*sy+(j?0:z);
          const right=px*m[0]+pz*m[2],down=px*m[3]+py*m[4]+pz*m[5],near=px*m[6]+py*m[7]+pz*m[8];
          if(!j){
            p[i]=w/2+zoom*right-.5;p[i+1]=h/2+zoom*down-.5;p[i+2]=zoom*near;
          } else {
            const diffuse=max(0,-.48*right-.68*down+.55*near);
            const highlight=max(0,-.27*right-.39*down+.879*near)**shininess;
            const edge=max(0,.82*right-.46*down+.33*near)**10;
            const rim=(1-min(1,Math.abs(near)))**3;
            const bounce=max(0,down)*max(0,near);
            const light=.445+.625*diffuse+.085*py+(.12+.14*metal)*rim;
            const strip=max(0,1-7*Math.abs(down+.22))*max(0,near-.5);
            const spec=(36+88*metal+72*gloss)*highlight+strip*gloss*(32+66*metal);
            p[i+3]=r*light+sr*spec+edge*22+bounce*13;
            p[i+4]=g*light+sg*spec+edge*41+2+bounce*9;
            p[i+5]=b*light+sb*spec+edge*66+6+rim*9+bounce*7;
          }
        }
      }
      const t=shape.t;
      for(let i=0;i<t.length;i+=3)raster(t[i]*6,t[i+1]*6,t[i+2]*6);
    }
    function draw(){
      const cw=camera.pixelWidth||canvas.clientWidth,ch=camera.pixelHeight||canvas.clientHeight;
      if(!cw||!ch)return false;
      const density=min(camera.density||2,max(camera.minDensity||2,window.devicePixelRatio||1),sqrt(380000/(cw*ch)));
      w=max(1,Math.round(cw*density));h=max(1,Math.round(ch*density));zoom=w/camera.width;
      if(!image||image.width!==w||image.height!==h){
        canvas.width=w;canvas.height=h;image=ctx.createImageData(w,h);depth=new Float32Array(w*h);
      }else image.data.fill(0);
      depth.fill(-Infinity);
      for(const part of parts)drawPart(part);
      // Small screen-space contact shadows where neighbouring objects meet.
      if(camera.shadows!==false){
        const data=image.data,d=max(1,Math.round(density*2)),v=d*w;
        for(let y=d;y<h-d;y++)for(let k=y*w+d;k<(y+1)*w-d;k++){
          const z=depth[k];
          if(z===-Infinity)continue;
          const level=z+1.15*d;
          const occ=(depth[k-d]>level)+(depth[k+d]>level)+(depth[k-v]>level)+(depth[k+v]>level);
          if(occ){const shade=1-occ*.082,i=k*4;data[i]*=shade;data[i+1]*=shade;data[i+2]*=shade;}
        }
      }
      // Resolve the supersampled launcher art into screen pixels. Direct
      // CSS reduction otherwise aliases thin rails and diagonal card edges.
      if(camera.miniature && density>(window.devicePixelRatio||1)+.25){
        const factor=window.devicePixelRatio||1;
        const source=document.createElement("canvas");
        source.width=w;source.height=h;
        const tmp=source.getContext("2d");
        if(tmp){
          tmp.putImageData(image,0,0);
          canvas.width=max(1,Math.round(cw*factor));canvas.height=max(1,Math.round(ch*factor));
          ctx.imageSmoothingQuality="high";
          ctx.drawImage(source,0,0,canvas.width,canvas.height);
          return true;
        }
      }
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
      ctx.putImageData(image,0,0);
      return true;
    }
    if(!camera.pixelWidth && resize){
      canvas.paintBoard=draw;
      resize.observe(canvas);
    }
    return {draw,project,camera:setCamera,clear(){parts.length=0;},
      box:(x,y,z,w,h,d,c,o)=>add("box",x,y,z,w/2,h/2,d/2,c,o),
      ellipsoid:(x,y,z,rx,ry,rz,c,o)=>add("sphere",x,y,z,rx,ry,rz,c,o),
      sphere:(x,y,z,r,c,o)=>add("sphere",x,y,z,r,r,r,c,o),
      cylinder:(x,y,z,r,h,c,o)=>add("cylinder",x,y,z,r,h/2,r,c,o)};
  }
  // Small original tabletop models in the launcher. A model is rendered only
  // while its host has dimensions. The buttons and their names remain HTML.
  function miniature(host,key){
    if(!resize)return;
    const canvas=document.createElement("canvas");
    canvas.className="game-miniature";
    canvas.setAttribute("aria-hidden","true");
    const view=scene(canvas,{width:8.3,elevation:36,yaw:-26,density:3,minDensity:3,miniature:true});
    if(!view)return;
    const {box,cylinder:disc,sphere}=view;
    const ivory="#ffedcf",gold="#e7ac50",navy="#132139",mint="#60e7c8",ruby="#ce3151";
    const brass={metal:.8,rough:.24}, satin={round:.09,rough:.35};
    if(key==="pool"){
      view.camera({width:8.7,elevation:29,yaw:22});
      for(const [x,y,z,c] of [[-1.46,-.18,-1.27,"#ffbd31"],[1.36,-.18,-1.28,"#1496ea"],[0,-.18,1.15,"#202138"]]){
        sphere(x,y,z,1.36,c,{rough:.18,metal:.37});
        disc(x+.334,y+.64,z+1,.63,.16,ivory,{rx:57,ry:19});
      }
      for(const y of [.30,.81]){
        disc(.40,y,2.49-(y-.33)*.65,.23,.07,navy,{rx:57,ry:19});
        disc(.417,y+.024,2.53-(y-.33)*.65,.091,.08,ivory,{rx:57,ry:19});
      }
    }else if(key==="hockey"){
      view.camera({width:8.4,elevation:32,yaw:24});
      for(const [x,z,c] of [[-1.41,-.53,"#fd3866"],[1.65,.47,"#39dcff"]]){
        disc(x,-.54,z,1.48,.47,c,brass);disc(x,-.27,z,1.30,.08,ivory);
        disc(x,-.13,z,1.23,.21,c);disc(x,.25,z,.62,.84,c);
        view.ellipsoid(x,.65,z,.64,.4,.64,c,brass);
      }
      disc(.24,-.6,2.25,.74,.29,navy);disc(.24,-.43,2.25,.64,.07,gold);
    }else if(key==="tennis"){
      view.camera({width:8.6,elevation:45,yaw:-30});
      box(.05,-.4,1.57,.74,.49,3.19,"#edaa70",satin);
      box(.05,-.10,2.21,.16,.15,1.78,navy);
      disc(.05,-.51,-.77,2.07,.21,navy);
      disc(.05,-.32,-.77,2.09,.19,ivory);
      disc(.05,-.14,-.77,2.05,.22,"#d62447",{rough:.79});
      sphere(1.19,.8,.18,.82,"#fffaf0");
    }else if(key==="tower"){
      view.camera({width:9.5,elevation:19,yaw:35});
      for(let i=0;i<4;i++){
        const y=i*1.42-2.49,x=i===3?.92:0;
        box(x,y,0,2.98,1.22,2.86,i%2?"#185171":"#6d385e",satin);
        for(const j of [-1,0,1]){
          const light=(i+j)%2?gold:"#b2effe";
          box(x+.84*j,y,1.46,.59,.68,.07,light);
          box(x+1.51,y,.84*j,.07,.68,.59,light);
        }
        box(x,y+.56,0,3.33,.21,3.24,ivory);
      }
      box(.92,3.1,0,.13,.99,.13,gold);
    }else if(key==="sky"){
      view.camera({width:8.2,elevation:15,yaw:-18});
      for(const k of [-1,1]){
        const x=1.75*k,y=.52*k,c=k===1?ruby:mint;
        disc(x,y-1.1,0,1.52,.74,"#644b83");
        disc(x,y-.68,0,1.59,.24,c);
        sphere(x,y+.5,0,1.23,ivory);
        view.ellipsoid(x,y+.57,1,.93,.65,.42,navy,brass);
        for(const j of [-1,1])sphere(x+j*.32,y+.63,1.38,.15,c);
        disc(x,y+1.97,0,.07,.65,navy);
        sphere(x,y+2.25,0,.24,c);
      }
    }else if(key==="penalty"){
      view.camera({width:8.7,elevation:29,yaw:15});
      sphere(0,0,0,2.42,"#fffceb",{rough:.7});
      for(let i=0;i<12;i++){
        const h=1-(i+.5)/6,a=i*2.3999632,k=sqrt(1-h*h);
        disc(2.32*k*sin(a),2.32*h,2.32*k*cos(a),.77,.15,navy,{rx:Math.acos(h)/rad,ry:a/rad});
      }
    }else if(key==="four"){
      view.camera({width:9.2,elevation:16,yaw:-26});
      box(0,0,0,5.45,3.9,.48,"#5144a1",satin);
      for(let j=0;j<3;j++)for(let i=0;i<4;i++){
        const fill=["0121","1212","2111"][j][i];
        disc((i-1.5)*1.23,1.25-j*1.25,.27,.575,.09,navy,{rx:90});
        if(fill!=="0")disc((i-1.5)*1.23,1.25-j*1.25,.39,.49,.29,fill==="1"?gold:"#cfacff",{rx:90,metal:.45});
      }
      for(const x of [-2.45,2.45])box(x,-1.96,0,.54,.24,1.8,ivory,satin);
    }else if(key==="duel"){
      view.camera({yaw:0,elevation:27});
      for(const [x,z,r,c] of [[0,0,1.52,"#79fbe2"],[1.72,1.15,.68,ivory],[-1.9,-1,.52,gold]]){
        disc(x,-.92,z,r,.25,gold,brass);
        sphere(x,r-1,z,r,c,{metal:.74,rough:.24});
      }
      for(let i=0;i<12;i++)sphere(2.64*cos(i*.5236),.03,2.55*sin(i*.5236),.1,ivory);
    }else if(key==="puzzle"){
      view.camera({yaw:25,elevation:44,width:9});
      for(let i=0;i<4;i++){
        const x=i%2?1.14:-1.14,z=i<2?-1.14:1.14,y=i===1?.92:-.37;
        box(x,y,z,2.16,.54,2.16,[gold,ruby,mint,"#b294fc"][i],satin);
        disc(x+(i%2?-.5:.5),y+.28,z,.3,.09,ivory);
      }
    }else if(key==="race"){
      view.camera({width:9.4,elevation:24,yaw:34});
      box(0,-.41,0,5.85,.99,2.82,"#fa533a",{round:.32,metal:.45});
      box(-.37,.24,0,3.15,1.16,2.39,"#23394a",{round:.48,edge:false,metal:.68});
      box(-.5,.83,0,2.21,.1,1.96,ruby,satin);
      for(const side of [-1,1]){
        for(const axle of [-1.87,1.87]){
          disc(axle,-.65,1.35*side,.73,.51,navy,{rx:90});
          disc(axle,-.65,1.62*side,.42,.06,gold,{rx:90,...brass});
          disc(axle,-.65,1.68*side,.19,.05,navy,{rx:90});
        }
        box(2.94,-.2,.93*side,.12,.24,.61,"#fffbd9",satin);
        box(1.95,.11,side*.3,1.75,.035,.24,ivory);
      }
      box(2.99,-.6,0,.14,.28,1.22,navy);
      box(-2.67,.32,0,.42,.15,3.16,navy);
      box(-2.67,.17,0,.2,.42,1.25,ruby);
    }else if(key==="fleet"){
      view.camera({yaw:29,elevation:24,width:9.4});
      for(let i=-3;i<=3;i++){
        box(i,-1.12,0,1.04,.7,2.15-i*i*.17,"#3b5074",satin);
        box(i,-.65,0,1.04,.38,2.24-i*i*.17,"#e4eef4",satin);
      }
      box(-.5,-.1,0,2.65,.74,1.5,"#77a8bb");
      box(-.5,.38,0,1.96,.36,1.3,navy);
      box(-.5,.65,0,2.26,.2,1.45,ivory);
      disc(-.73,1.39,0,.085,1.65,gold,brass);
      box(-.28,1.86,0,.95,.56,.09,ruby);
      for(let j=0;j<6;j++)box(j*.36-1.4,-.09,.77,.23,.28,.08,navy);
      for(const z of [-1.18,1.18])box(0,-1.45,z,4.7,.16,.32,mint,satin);
    }else if(key==="detective"){
      view.camera({yaw:-13,elevation:58,width:9.1});
      box(-.62,-.55,.1,3.24,.22,4.46,"#d79a69",{ry:-9});
      box(-.62,-.41,.1,3.01,.13,4.18,ivory,{ry:-9});
      for(let i=0;i<6;i++)box(-.7,-.31,-1.2+i*.47,2,.013,.08,"#9b6641",{ry:-9});
      disc(-.43,.36,-.58,1.52,.46,gold,brass);
      disc(-.43,.61,-.58,1.23,.12,"#23496a",{metal:.9});
      for(let i=0;i<5;i++)sphere(-.43-.88*cos(.2+i*.26),.7,-.58-.87*sin(.2+i*.26),.11,"#b0feff");
      box(1.27,.36,.95,2.24,.49,.54,navy,{ry:-42,round:.18});
      box(2.11,.36,1.73,.41,.51,.56,gold,{ry:-42,...brass});
    }else if(key==="sketch"){
      view.camera({yaw:-13,elevation:54});
      box(0,-.47,0,4.04,.24,4.28,"#df9d72",satin);
      box(0,-.22,0,3.94,.26,4.14,ivory,satin);
      for(let j=0;j<6;j++)disc(-1.63+j*.65,-.06,-2,.11,.49,navy,{rx:90});
      for(let j=0;j<18;j++)sphere(-1.4+j*.14,.05,.77*sin(j*.46),.14,ruby);
      disc(.96,.41,-.13,.27,4.89,"#fa964b",{rx:90,ry:-28});
      disc(2.04,.41,-2.14,.29,.54,navy,{rx:90,ry:-28});
      sphere(-.2,.41,2.03,.2,"#2e3141");
    }else if(key==="deberts"||key==="durak"){
      view.camera({elevation:61,yaw:9,width:9.6});
      for(let i=0;i<2;i++){
        const x=i?1:-1.14,y=i?.32:-.33,ry=i?-23:21;
        box(x,y,0,3.05,.24,4.23,i?ivory:gold,{ry,round:.1});
        if(!i){
          box(x,y+.14,0,2.71,.06,3.9,key==="durak"?"#126560":"#89143d",{ry});
          for(let j=-1;j<=1;j++)box(x+j*.64,y+.2,-.25*j,.13,.1,3.56,gold,{ry});
        }else if(key==="deberts"){
          box(x,y+.14,0,1.53,.1,1.53,ruby,{ry:ry+45});
        }else{
          for(const sign of [-1,1])disc(x+sign*.41,y+.13,sign*.14,.59,.12,navy);
          box(x+.14,y+.14,-.38,1.11,.1,1.11,navy,{ry:ry+45});
          box(x-.24,y+.14,.69,.39,.11,.89,navy,{ry});
        }
      }
    }else return;
    host.replaceChildren(canvas);
  }
  window.Orysa3D={scene,miniature};
})();
