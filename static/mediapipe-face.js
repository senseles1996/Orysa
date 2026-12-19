// Loaded after explicit consent only. Inference uses this origin and CPU WASM.
(() => {
  if(window.OrysaFaceLandmarker)return;
  async function start(signal) {
    const {FaceLandmarker, FilesetResolver}=await import('/static/vision-tasks.js');
    signal?.throwIfAborted();
    const response=await fetch('/static/face_landmarker.task',{signal});
    if(!response.ok)throw Error('model');
    const modelAssetBuffer=new Uint8Array(await response.arrayBuffer());
    signal?.throwIfAborted();
    const files=await FilesetResolver.forVisionTasks('/static');
    signal?.throwIfAborted();
    return FaceLandmarker.createFromOptions(files, {
      baseOptions:{modelAssetBuffer,delegate:'CPU'},
      runningMode:'IMAGE',numFaces:2,outputFaceBlendshapes:true,
      minFaceDetectionConfidence:.56, minFacePresenceConfidence:.58
    });
  }

  // A cancelled scan can finish WASM initialization after a retry starts.
  // Only release the detector belonging to that scan.
  function session(signal) {
    let job;
    return {
      async measure(source) {
        signal?.throwIfAborted();
        const detector=await (job ||=start(signal).catch(err=>{job=null;throw err;}));
        signal?.throwIfAborted();
        const result=detector.detect(source);
        if (result.faceLandmarks.length!==1)throw Error(result.faceLandmarks.length?'many':'missing');
        const channels=Object.fromEntries(result.faceBlendshapes[0].categories.map(c=>[c.categoryName,c.score]));
        return {points:result.faceLandmarks[0],channels};
      },
      async detect(source){return (await this.measure(source)).points;},
      close() {const done=job;job=null;done?.then(d=>d.close(),()=>{});}
    };
  }
  window.OrysaFaceLandmarker={...session(),session};
})();
