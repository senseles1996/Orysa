// app.py maps /static/vendor/<name> to static/<name>. Each operation owns
// a dedicated worker and transfers only a small decoded image, never the file.
(() => {
  window.OrysaFaceLandmarker = {
    detect(canvas, signal, palettes, onReady) {
      if (!window.Worker || !window.OffscreenCanvas || !window.crypto?.subtle ||
          signal.aborted) return null;
      return new Promise(resolve => {
        const worker = new Worker("/static/face-worker.js?v=face-1.4.0-cfb66f4-6", {type:"module"});
        let finished = false;
        const cancel = () => finish(null);
        function finish(result) {
          if (finished) return;
          finished = true;
          signal.removeEventListener("abort", cancel);
          worker.terminate();
          resolve(result);
        }
        signal.addEventListener("abort", cancel, {once:true});
        worker.onerror = worker.onmessageerror = cancel;
        worker.onmessage = async ({data}) => {
          if (data.state !== "ready") return finish(data.state === "unavailable" ? null : data);
          if (finished) return;
          let bitmap;
          try {
            onReady?.();
            bitmap = await createImageBitmap(canvas);
            if (finished) return bitmap.close();
            worker.postMessage({bitmap, palettes}, [bitmap]);
          } catch {
            bitmap?.close();
            cancel();
          }
        };
      });
    }
  };
})();
