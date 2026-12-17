"""The local adapter receives normalized coordinates, including for portrait shots."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PhotoReviewTest(unittest.TestCase):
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
