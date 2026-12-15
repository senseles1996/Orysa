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
const {proportionsFromLandmarks, estimateFromPixels} = require(process.argv[1]);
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
