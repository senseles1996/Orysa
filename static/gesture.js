// The input never leaves this browser. Store only 24 samples of four angles.
export async function readMotion(file,workerURL,signal,progress) {
  const invalid=()=>new Error('invalid');
  if(!file || !file.type.startsWith('video/') || file.size>120*1024*1024)throw invalid();
  const video=document.createElement('video');
  video.muted=video.playsInline=true;
  video.preload='auto';
  let worker;
  const url=URL.createObjectURL(file);
  function wait(target,event,start,timeout=9000) {
    return new Promise((ok,fail)=>{
      const done=e=>{
        clearTimeout(timer);
        signal.removeEventListener('abort',done);
        target.removeEventListener('error',done);
        target.removeEventListener(event,done);
        if(e?.type===event)ok(e);else fail(invalid());
      };
      const timer=setTimeout(done,timeout);
      signal.addEventListener('abort',done);
      target.addEventListener('error',done);
      target.addEventListener(event,done);
      if(signal.aborted)return done();
      try { start(); } catch { done(); }
    });
  }
  try {
    await wait(video,'loadeddata',()=>{video.src=url;});
    if(!Number.isFinite(video.duration)||video.duration<1.2||!video.videoWidth)throw invalid();
    worker=new Worker(workerURL);
    const canvas=document.createElement('canvas');
    canvas.width=canvas.height=192;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    const factor=192/Math.max(video.videoWidth,video.videoHeight);
    const w=video.videoWidth*factor,h=video.videoHeight*factor;
    const frames=[];
    for(let i=0;i<24;i++) {
      const time=(i+.25)*Math.min(3,video.duration)/24;
      await wait(video,'seeked',()=>{video.currentTime=time;});
      ctx.drawImage(video,(192-w)/2,(192-h)/2,w,h);
      const rgba=ctx.getImageData(0,0,192,192).data;
      const {data}=await wait(worker,'message',()=>worker.postMessage({gesture:true,rgba},[rgba.buffer]),30000);
      if(data.error)throw invalid();
      frames.push(data.points);
      progress(i+1);
    }
    return pack(frames);
  } finally {
    worker?.terminate();
    video.removeAttribute('src');video.load();URL.revokeObjectURL(url);
  }
}

function pack(frames) {
  if(frames.filter(Boolean).length<16)throw Error('visibility');
  const series=[];
  for(let k=0;k<4;k++) {
    const channel=frames.map(f=>f?.[k]);
    const known=channel.filter(Number.isFinite);
    if(known.length<12){series.push(new Array(24).fill(0));continue;}
    // Fill short gaps before smoothing. Never turn a missed detection into zero rotation.
    const values=channel.map((v,i)=>{
      if(Number.isFinite(v))return v;
      let a=i,b=i;
      while(a>=0&&!Number.isFinite(channel[a]))a--;
      while(b<24&&!Number.isFinite(channel[b]))b++;
      return a<0?channel[b]:b===24?channel[a]:channel[a]+(channel[b]-channel[a])*(i-a)/(b-a);
    });
    const at=i=>values[Math.min(23,Math.max(0,i))];
    const clean=values.map((v,i)=>[at(i-1),v,at(i+1)].sort((a,b)=>a-b)[1]);
    const base=(clean[0]+clean[1]+clean[2])/3;
    series.push(clean.map((v,i)=>{
      const smoothed=(2*v+(clean[i-1]??v)+(clean[i+1]??v))/4;
      return Math.round(Math.max(-100, Math.min(100,(smoothed-base)*[235,350,-310,-370][k])));
    }));
  }
  const clip=frames.flatMap((_,i)=>series.map(axis=>axis[i]));
  if(!clip.some(v=>Math.abs(v)>7))throw Error('still');
  return clip;
}
