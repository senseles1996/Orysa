"""Regression checks for the two landmark layouts used by the studio."""
import shutil
import subprocess
import unittest
from pathlib import Path


class PortraitGeometryTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_iris_landmarks_do_not_replace_the_eye_or_mouth_centres(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code = fs.readFileSync('static/portrait-scan.js');
            const {faceTriangles} = await import('data:text/javascript;base64,' + code.toString('base64'));
            const {refs, triangles} = JSON.parse(fs.readFileSync('static/face-atlas.json'));
            const points = refs[0].map(([x,y]) => [x/10,y/10]);
            const scan = points.concat(Array.from({length:10}, (_,i) => [9999+i,9999]));
            const before = JSON.stringify({refs, triangles, points, scan});
            for (const uv of refs) {
                const {source, dst, faces} = faceTriangles(scan, uv, triangles);
                assert.deepEqual({source, dst, faces}, faceTriangles(points, uv, triangles));
                assert.equal(source.length, 471);
                assert.equal(dst.length, 471);
                for (let i=468; i<471; i++) {
                    const ring = faces.filter(([center]) => center === i).map(([,a]) => a);
                    assert.ok(ring.length > 2);
                    for (const mesh of [source, dst]) {
                        const center = [0,1].map(k => ring.reduce((s,j) => s+mesh[j][k],0)/ring.length);
                        assert.deepEqual(mesh[i], center);
                    }
                }
            }
            assert.equal(JSON.stringify({refs, triangles, points, scan}), before);
            assert.throws(() => faceTriangles(points.slice(1), refs[0], triangles), /missing/);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)
