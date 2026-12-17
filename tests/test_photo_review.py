"""The local adapter receives normalized coordinates, including for portrait shots."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PhotoReviewTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Requires Node.js")
    def test_cheek_contour_independent_of_face_width(self):
        script = """
const assert = require("node:assert/strict");
const {proportionsFromLandmarks: measure} = require(process.argv[1]);
function portrait(bulge, angle=0, mirror=1) {
  const points = [];
  const c = Math.cos(angle), s = Math.sin(angle);
  for (const [id,x,y] of [[234,-40,0],[454,40,0],[10,0,-50],[152,0,50],
                           [172,-30,30],[397,30,30],[132,-35-bulge,15],[361,35+bulge,15]]) {
    points[id] = {x:(80+x*c-y*s)/160, y:(120+x*s+y*c)/240};
  }
  if (mirror < 0) {
    for (const p of points) if (p) p.x = 1-p.x;
    for (const [a,b] of [[234,454],[132,361],[172,397]]) [points[a],points[b]]=[points[b],points[a]];
  }
  return points;
}
const decode = points => measure(points,160,240);
const [flat, neutral, full] = [0,2,4].map(b => decode(portrait(b)));
assert.ok(flat.cheek_full < neutral.cheek_full && neutral.cheek_full < full.cheek_full);
assert.ok(Math.abs(neutral.cheek_full - 1) < 1e-10);
for (const key of ["face_width","face_length","jaw_width"]) assert.equal(flat[key],full[key]);
for (const mirror of [-1,1]) {
  const rotated = decode(portrait(4,Math.PI/9,mirror));
  assert.ok(Math.abs(full.cheek_full-rotated.cheek_full) < 1e-10);
}
// Check that the estimates move the mesh at cheek height while leaving
// reference vertices below the cheek band unchanged.
const {deformHeadPositions} = require(require("node:path").join(
    require("node:path").dirname(process.argv[1]), "face-morphs.js"));
const mesh = new Float32Array([.05,1.47,.12, .01,1.32,.09, .10,1.20,.05]);
const [a,b,c] = [flat,neutral,full].map(p => deformHeadPositions(mesh,p));
for (const i of [0,2]) assert.ok(a[i] < b[i] && b[i] < c[i]);
assert.deepEqual(a.slice(3),c.slice(3));
const sparse = portrait(4);
delete sparse[132];
for (const invalid of [{x:NaN,y:.5},{x:.2,y:.9},{x:.01,y:.5625}]) {
  const broken = portrait(4);
  broken[132] = invalid;
  assert.deepEqual(decode(broken),decode(sparse));
}
"""
        subprocess.run(["node", "-e", script,
                        str(Path(__file__).resolve().parents[1] / "static/photo3d.js")],
                       check=True, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "Requires Node.js")
    def test_landmark_aspect_and_invalid_input(self):
        script = """
const assert = require("node:assert/strict");
const {portraitFrame, proportionsFromLandmarks, estimateFromPixels} = require(process.argv[1]);
const box = {x:320,y:50,width:60,height:100};
assert.deepEqual(portraitFrame(box,400,200), [300,15,100,170]);
assert.deepEqual(portraitFrame({...box,x:0,y:0},400,200), [0,0,60,100]);
for (const bad of [null, {...box,x:NaN}, {...box,width:90}, {...box,height:0}])
  assert.equal(portraitFrame(bad,400,200), null);
const points = [];
for (const [i,x,y] of [[234,11,100],[454,89,100],[10,50,50],[152,50,150],
                       [172,22,125],[397,78,125]]) {
  points[i] = {x:x/100, y:y/200};
}
const props = proportionsFromLandmarks(points, 100, 200);
assert.equal(props.face_width, 1);
assert.equal(props.face_length, 1);
points[10].x = NaN;
assert.equal(proportionsFromLandmarks(points), null);
assert.equal(proportionsFromLandmarks([]), null);
const est = estimateFromPixels(new Uint8ClampedArray(1600), 20, 20,
  {skin_tone:["#ffe0bd"],hair_color:["#1a1a1a"]}, points);
assert.equal(est.source, "local-estimator-v2");
"""
        subprocess.run(["node", "-e", script,
                        str(Path(__file__).resolve().parents[1] / "static/photo3d.js")],
                       check=True, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "Requires Node.js")
    def test_bounded_header_inspection(self):
        script = """
const assert = require("node:assert/strict");
const {imageSize, decodeOptions} = require(process.argv[1]);
const cases = [
  ["89504e470d0a1a0a0000000d494844520000040000000300", [1024,768]],
  ["474946383961000400030000", [1024,768]],
  ["ffd8ffe1000601234567ffffc20011080300040003", [1024,768]],
  ["524946460000000057454250565038580000000000000000ff0300ff0200", [1024,768]],
  ["52494646000000005745425056503820000000000000009d012a00440083", [1024,768]],
  ["5249464600000000574542505650384c000000002fff03ffc00000000000", [1024,1021]],
];
(async () => {
  for (const [hex, dimensions] of cases) {
    const bytes = Buffer.from(hex, "hex");
    assert.deepEqual(imageSize(bytes), dimensions);
    for (let i=0; i<bytes.length; i++) imageSize(bytes.subarray(0,i));
    assert.equal((await decodeOptions(new Blob([bytes]))).resizeWidth, 512);
  }
  assert.equal(imageSize(Buffer.from("ffd8ffe10000ffffffffffff","hex")),null);
  const header=Buffer.from("89504e470d0a1a0a0000000d4948445200002ee000001f40","hex");
  await assert.rejects(decodeOptions({slice(start,end) {
    assert.deepEqual([start,end],[0,262144]);
    return {arrayBuffer:async () => header.buffer.slice(header.byteOffset,header.byteOffset+header.length)};
  }}),RangeError);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        subprocess.run(["node", "-e", script,
                        str(Path(__file__).resolve().parents[1] / "static/photo3d.js")],
                       check=True, timeout=15)
