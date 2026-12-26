// Loaded after explicit consent only. Inference uses this origin and CPU WASM.
(() => {
  if(window.OrysaFaceLandmarker)return;
  async function start(){
    const {FaceLandmarker, FilesetResolver}=await import('/static/vision-tasks.js');
    return FaceLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/static'), {
      baseOptions:{modelAssetPath:'/static/face_landmarker.task',delegate:'CPU'},
      runningMode:'IMAGE',numFaces:2,outputFaceBlendshapes:true,
      minFaceDetectionConfidence:.56, minFacePresenceConfidence:.58
    });
  }
  // A late permission response or aborted file job must never dispose of a
  // subsequent capture's detector while it is in use.
  function createSession() {
    let job;
    return {
      async measure(source) {
        const detector=await (job ||=start().catch(err=>{job=null;throw err;}));
        const result=detector.detect(source);
        if (result.faceLandmarks.length!==1)throw Error(result.faceLandmarks.length?'many':'missing');
        const channels=Object.fromEntries(result.faceBlendshapes[0].categories.map(c=>[c.categoryName,c.score]));
        return {points:result.faceLandmarks[0],channels};
      },
      async detect(source){return (await this.measure(source)).points;},
      close() {const done=job;job=null;done?.then(d=>d.close(),()=>{});}
    };
  }
  window.OrysaFaceLandmarker={...createSession(),createSession};
})();
