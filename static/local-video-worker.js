import {Input,BlobSource,MP4,QTFF,WEBM,Output,WebMOutputFormat,Mp4OutputFormat,BufferTarget,Conversion,canEncodeVideo,canEncodeAudio} from './mediabunny-1.66.8.js';
const formats={webm:WebMOutputFormat,mp4:Mp4OutputFormat};
const check=(ok,message)=>{if(!ok)throw Error(message)};
self.onmessage=async({data:{file,fmt,start,end,rate}})=>{
 const t=performance.now();let input,verify;
 try{
 check(file.size>0&&file.size<=1000000000&&/\.(mp4|webm|mov)$/i.test(file.name),'Файл або розмір не підтримується');
 check(['webm','mp4'].includes(fmt)&&[0,800000,1600000,3200000].includes(rate),'Профіль');
 const open=blob=>new Input({source:new BlobSource(blob),formats:[MP4,QTFF,WEBM]});
 input=open(file);const tracks=await input.getTracks(),v=await input.getPrimaryVideoTrack(),a=await input.getPrimaryAudioTrack();
 check(v&&tracks.length===(a?2:1),'Потрібне одне відео, максимум одна аудіодоріжка, без інших доріжок');
 const rotation=await v.getRotation();
 check(!await v.hasHighDynamicRange(),'HDR не перевірений для SDR-експорту. Збережіть оригінал.');
 const w=await v.getDisplayWidth(),h=await v.getDisplayHeight();
 check(w>0&&h>0&&w*h<=3840*2160&&Math.max(w,h)<=3840,'Завеликий кадр');
 const duration=await v.computeDuration();end??=duration;
 // Container duration may include trailing audio (e.g. Opus padding). Never extend the clip.
 if(end>duration && end-duration<=0.08)end=duration;
 check(Number.isFinite(duration)&&start>=0&&end>start&&end<=duration+.001&&end-start<=60,'Перевірте межі кліпу');
 const scale=Math.min(1,(rate===0?1920:rate===800000?854:1280)/Math.max(w,h)),width=2*Math.round(w*scale/2),height=2*Math.round(h*scale/2);
 const codec=fmt==='webm'?'vp9':'avc';
 const audio=fmt==='webm'?'opus':'aac';
 rate=Math.min(rate||Math.min(6000000,Math.max(650000,Math.round(width*height*3)),Math.max(450000,Math.round(file.size*6/duration))),Math.floor(23*1048576*8/(end-start))-256000);
 check(await v.canDecode(),'Недоступний декодер '+await v.getCodec());
 if(a)check(await a.canDecode(),'Недоступний аудіодекодер '+await a.getCodec());
 check(await canEncodeVideo(codec,{width,height,bitrate:rate}),'Недоступний енкодер '+codec);
 const copyAAC=!!a&&audio==='aac'&&(await a.getCodec())==='aac';
 if(a&&!copyAAC)check(await canEncodeAudio(audio),'Недоступний аудіоенкодер '+audio+'. Спробуйте WebM.');
 const target=new BufferTarget();target.on('write',({end})=>check(end<=25*1048576,'Експорт понад 25 МіБ'));
 const output=new Output({target,format:new formats[fmt]()});
 const job=await Conversion.init({input,output,trim:{start,end},copy:{boundaryPolicy:'shrink',boundaryTolerance:.05,shiftTolerance:0},tags:{creationTime:null},video:{codec,width,height,allowRotationMetadata:false,fit:'contain',bitrate:rate,forceTranscode:true},audio:copyAAC?{codec:audio}:{codec:audio,bitrate:96000,forceTranscode:true}});
 check(job.isValid&&!job.discardedTracks.length&&job.utilizedTracks.length===tracks.length,'Не вдалося зберегти всі доріжки');
 job.onProgress=p=>postMessage({progress:p});await job.execute();
 check(target.buffer.byteLength<=25*1048576,'Зменште бітрейт або тривалість');
 const blob=new Blob([target.buffer],{type:'video/'+fmt});
 verify=open(blob);const vv=await verify.getPrimaryVideoTrack(),aa=await verify.getPrimaryAudioTrack();
 check(vv&&!!a===!!aa&&await vv.getCodec()===codec&&(!aa||await aa.getCodec()===audio),'Перевірка доріжок');
 check(await vv.getDisplayWidth()===width&&await vv.getDisplayHeight()===height&&await vv.getRotation()===0,'Поворот або розмір не збережено');
 const seconds=await vv.computeDuration();check(Math.abs(seconds-(end-start))<.15,'Тривалість не збігається');
 const audioStart=aa?await aa.getFirstTimestamp():null,audioEnd=aa?await aa.computeDuration():null;
 if(aa)check(Number.isFinite(audioStart)&&Number.isFinite(audioEnd)&&Math.abs(audioStart)<.08&&Math.abs(audioEnd-seconds)<.08,'Перевірте синхронізацію звуку або оберіть WebM');
 postMessage({blob,metrics:{ms:Math.round(performance.now()-t),inputBytes:file.size,bytes:blob.size,audioStart,audioEnd,rotation,copyAAC,seconds,width,height,codec,audio:a?audio:null}});
 }catch(e){postMessage({error:String(e.message||e).slice(0,240)})}finally{verify?.dispose();input?.dispose()}
};
