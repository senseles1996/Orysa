// One photo per worker. Only the two shoulder coordinates leave this worker.
import {setBackend, tensor4d} from "@tensorflow/tfjs-core";
import "@tensorflow/tfjs-backend-cpu";
import {loadGraphModel} from "@tensorflow/tfjs-converter";

async function locate(rgba) {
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
  const shoulders = [5,6].map(id => {
    const [y,x,score] = points.slice(id*3, id*3+3);
    return {x:(x*192-24)/144, y, score};
  }).sort((a,b) => a.x-b.x);
  const [a,b] = shoulders;
  if (!shoulders.every(p => p.score >= .45 && p.x > .04 && p.x < .96 && p.y > .05 && p.y < .92)
      || b.x-a.x < .13 || Math.abs(a.y-b.y) > .45*(b.x-a.x)) return null;
  // Joints lie slightly inside the clothing seam.
  return shoulders.map((p,i) => {
    const other = shoulders[1-i];
    return {x:p.x+.08*(p.x-other.x), y:p.y+.08*(p.y-other.y)};
  });
}
self.onmessage = async ({data}) => {
  try { self.postMessage({points:await locate(data)}); }
  catch { self.postMessage({error:true}); }
};
