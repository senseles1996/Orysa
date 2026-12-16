// One photo per worker. Return shoulders and, only for the rigged hoodie, visible arm joints.
import {setBackend, tensor4d} from "@tensorflow/tfjs-core";
import "@tensorflow/tfjs-backend-cpu";
import {loadGraphModel} from "@tensorflow/tfjs-converter";

async function locate({rgba, sleeves}) {
  await setBackend("cpu");
  const model = await loadGraphModel(new URL("movenet-v4.json", self.location.href).href);
  const rgb = new Int32Array(192 * 192 * 3);
  for (let i = 0, j = 0; i < rgba.length; i += 4) {
    rgb[j++] = rgba[i];
    rgb[j++] = rgba[i+1];
    rgb[j++] = rgba[i+2];
  }
  const input = tensor4d(rgb, [1,192,192,3], "int32");
  const output = model.execute(input);
  const points = await output.data();
  // MoveNet single pose has 17 [y,x,confidence] triples. The visible
  // portrait occupies columns 24 through 167 of the letterboxed input.
  function joint(id) {
    const [y,x,score] = points.slice(id*3, id*3+3);
    return {id, x:(x*192-24)/144, y, score};
  }
  const shoulders = [5,6].map(joint).sort((a,b) => a.x-b.x);
  const [a,b] = shoulders;
  if (!shoulders.every(p => p.score >= .45 && p.x > .04 && p.x < .96 && p.y > .05 && p.y < .92)
      || b.x-a.x < .13 || Math.abs(a.y-b.y) > .45*(b.x-a.x)) return null;
  // Joints lie slightly inside the clothing seam.
  return shoulders.map((p,i) => {
    const other = shoulders[1-i];
    const result = {x:p.x+.08*(p.x-other.x), y:p.y+.08*(p.y-other.y)};
    if (sleeves) {
      const elbow = joint(p.id+2), wrist = joint(p.id+4);
      const visible = q => q.score >= .45 && q.x > 0 && q.x < 1 && q.y > 0 && q.y < 1;
      if (visible(elbow)) {
        const delta = (u,v) => ({x:(v.x-u.x)*144, y:(v.y-u.y)*192});
        result.upper = delta(p, elbow);
        if (visible(wrist)) result.lower = delta(elbow, wrist);
      }
    }
    return result;
  });
}
self.onmessage = async ({data}) => {
  try { self.postMessage({points:await locate(data instanceof Uint8ClampedArray ? {rgba:data} : data)}); }
  catch { self.postMessage({error:true}); }
};
