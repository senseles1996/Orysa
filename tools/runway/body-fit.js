// Derive the rest surface of a full-length athletic suit once per portrait.
// Keep the scan's indexing, skin weights, UVs and the untouched extremities.
// Section measurements are in thousandths of the standing height.
export function fitBody(mesh){
  const base=mesh.userData.base, out=base.slice();
  const id=mesh.material.uniforms.modelID.value;
  const male=id===10||id===14;
  const {skinIndex,skinWeight,portraitZones}=mesh.geometry.attributes;
  const ids=mesh.geometry.index.array, count=base.length/3;
  const mix=(a,b,t)=>a+(b-a)*t;
  function ease(a,b,x){
    const t=Math.max(0,Math.min(1,(x-a)/(b-a)));
    return t*t*(3-2*t);
  }
  // Weld coincident points across texture islands for every smoothing pass.
  const weld=new Map(),rep=new Uint32Array(count),hair=new Float32Array(count);
  for(let v=0;v<count;v++){
    const k=3*v;
    const key=Math.round(base[k]*1e5)+Math.round(base[k+1]*1e5)*65536+
              Math.round(base[k+2]*1e5)*8589934592;
    if(!weld.has(key))weld.set(key,v);
    const i=rep[v]=weld.get(key);
    if(portraitZones)hair[i]=Math.max(hair[i],portraitZones.getY(v));
  }
  const links=new Uint32Array(ids.length),weights=new Float32Array(ids.length);
  const degree=new Float32Array(count),s=new Float32Array(base.length);
  // Long triangles sometimes span opposite sides of a sleeve. The very
  // short edges on UV boundaries need the strongest continuity instead.
  for(let i=0;i<ids.length;i++){
    const v=rep[ids[i]],a=3*v,b=3*rep[ids[i%3===2?i-2:i+1]];
    const d=(base[a]-base[b])**2+(base[a+1]-base[b+1])**2+(base[a+2]-base[b+2])**2;
    const w=1/(.000001+d);
    links[i]=a;
    weights[i]=w;
    degree[v]+=w;degree[b/3]+=w;
  }
  function relax(steps){
    for(let pass=0;pass<steps;pass++){
      s.fill(0);
      for(let i=0;i<links.length;i++){
        const a=links[i],b=links[i%3===2?i-2:i+1],w=weights[i];
        s[a]+=out[b]*w;s[a+1]+=out[b+1]*w;s[a+2]+=out[b+2]*w;
        s[b]+=out[a]*w;s[b+1]+=out[a+1]*w;s[b+2]+=out[a+2]*w;
      }
      for(let v=0;v<count;v++){
        if(!degree[v])continue;
        for(let k=v*3;k<v*3+3;k++)out[k]+=.55*(s[k]/degree[v]-out[k]);
      }
    }
  }
  relax(9);
  // h, source centre X/Z, target half width/depth, fitted centre X/Z.
  // Follow each joint chain, smoothing through the cuff, knee and hip.
  const sleeve=id===13?[
    [480,146,27,13,15,146,27],[520,144,23,15,18,144,23],
    [580,133,10,20,22,133,10],[630,122,2,21,23,122,2],
    [690,114,-5,23,27,114,-5],[750,118,4,26,34,118,4],
    [815,115,4,23,29,115,4]
  ]:male?[
    [480,163,27,14,16,163,27],[520,166,21,17,20,163,24],
    [576,167,7,24,26,165,13],[620,166,3,24,25,165,4],
    [696,152,1,30,33,149,-1],[765,137,1,34,38,135,-3],
    [815,132,0,31,36,132,0]
  ]:[
    [480,146,27,13,15,146,27],[520,143,24,15,18,143,24],
    [572,136,14,19,21,135,12],[620,124,1,19,21,124,1],
    [702,108,-12,21,25,108,-10],[765,103,-14,24,31,103,-13],
    [815,101,-12,21,26,101,-12]
  ];
  const leg=id===13?[
    [80,58,-5,24,30,58,-5],[140,64,-7,22,26,63,-7],
    [195,62,-3,28,33,61,-3],[246,58,2,32,36,58,2],
    [282,56,9,31,35,56,9],[340,55,16,37,42,55,15],
    [409,55,16,44,49,53,14],[470,54,6,47,51,52,6]
  ]:male?[
    [80,57,-10,23,29,57,-10],[140,61,-14,23,28,60,-12],
    [206,61,-12,32,35,60,-12],[257,62,-3,32,35,61,-3],
    [298,61,14,31,34,60,12],[351,66,20,41,45,61,17],
    [404,64,16,47,50,58,12],[470,60,6,48,54,56,6]
  ]:[
    [80,62,16,24,29,62,16],[133,65,4,20,26,64,4],
    [187,62,1,25,31,61,0],[248,57,-6,31,35,57,-6],
    [282,58,2,30,33,58,3],[340,52,0,35,39,52,0],
    [409,47,-11,40,45,47,-10],[470,45,-8,43,46,45,-8]
  ];
  // Keep the fitted waist centered while following each scan's chest depth.
  const core=id===13?[
    [367,0,7,95,56,0,7],[446,0,5,98,63,0,5],
    [517,0,9,94,69,0,8],[578,0,28,83,64,0,15],
    [635,0,38,76,58,0,20],[688,0,40,82,67,0,24],
    [728,0,36,88,73,0,24],[770,0,12,91,62,0,9],
    [831,0,-6,89,53,0,-6]
  ]:id===14?[
    [367,0,6,100,56,0,6],[453,0,5,103,76,0,5],
    [509,0,5,100,80,0,5],[583,0,5,94,76,0,5],
    [644,0,14,99,80,0,11],[718,0,6,109,81,0,5],
    [778,0,-6,115,73,0,-6],[838,0,8,96,60,0,8]
  ]:male?[
    [367,0,19,102,56,0,14],[453,0,8,105,76,0,5],
    [509,0,-5,101,80,0,0],[583,0,12,94,76,0,9],
    [644,0,10,99,80,0,8],[718,0,6,111,87,0,5],
    [778,0,3,120,77,0,4],[838,0,15,96,60,0,15]
  ]:[
    [367,0,-7,85,45,0,-7],[446,0,-11,87,49,0,-11],
    [517,0,-16,86,60,0,-16],[558,0,-7,77,55,0,-7],
    [621,0,6,65,49,0,2],[674,0,-1,71,56,0,-1],
    [720,0,0,81,64,0,0],[771,0,-9,86,55,0,-9],
    [831,0,-10,88,52,0,-10]
  ];
  const section=new Float32Array(7);
  function fit(profile,x,y,z,amount){
    let j=1;
    while(j<profile.length-1 && profile[j][0]<y)j++;
    const a=profile[j-1],b=profile[j],t=ease(a[0],b[0],y);
    for(let k=1;k<7;k++)section[k]=mix(a[k],b[k],t);
    const dx=x-section[1],dz=z-section[2];
    const r=Math.hypot(dx/section[3],dz/section[4]);
    // Limit growth in concavities. Filled-in folds should stay continuous.
    const scale=mix(1,1/Math.max(.60,r),amount);
    return [mix(section[1],section[5],amount)+scale*dx,
            mix(section[2],section[6],amount)+scale*dz];
  }
  const influence=new Float32Array(count);
  for(let v=0;v<count;v++){
    if(rep[v]!==v)continue;
    const k=v*3,h=base[k+1]*1000;
    if(h<=85||h>=831)continue;
    let arm=0,hand=0;
    for(let i=v*4;i<v*4+4;i++){
      const j=skinIndex.array[i],w=skinWeight.array[i];
      if(j===5||j===6||j===11||j===12||j===18||j===36)arm+=w;
      if(j===7||j===13||(j>=20&&j<=34)||(j>=38&&j<=52))hand+=w;
    }
    const blend=ease(85,135,h)*(1-ease(772,831,h))*(1-ease(.1,.68,hair[v]));
    influence[v]=blend*(1-ease(.12,.65,hand)*(1-ease(474,487,h)));
    if(!influence[v])continue;
    const sign=Math.sign(out[k]), x=Math.abs(out[k])*1000,y=out[k+1]*1000,z=out[k+2]*1000;
    const armPart=ease(.13,.87,arm+hand),torso=ease(355,459,y);
    // Suppress the cropped knit hem and the denim folds over the knees.
    const hem=id===13?1-ease(17,57,Math.abs(y-486)):male?1-ease(14,67,Math.abs(y-548)):1-ease(24,63,Math.abs(y-628));
    const trunk=fit(core,x,y,z,mix(male?.89:.79,.995,hem)*(1-ease(700,786,y)*ease(64,115,x)));
    const thigh=fit(leg,x,y,z,mix(.989,male?.76:.61,ease(315,394,y)));
    const wrist=fit(sleeve,x,y,z,(male?.98:.74)*(1-.45*ease(688,778,y)));
    out[k]=sign*.001*mix(mix(thigh[0],trunk[0],torso),wrist[0],armPart);
    out[k+2]=.001*mix(mix(thigh[1],trunk[1],torso),wrist[1],armPart);
  }
  relax(8);
  for(let v=0;v<count;v++){
    const j=rep[v],w=.968*influence[j];
    for(let a=0;a<3;a++)s[3*v+a]=mix(base[3*v+a],out[3*j+a],w);
  }
  return s;
}
