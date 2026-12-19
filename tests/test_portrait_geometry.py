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
                const {source, dst, faces, depth} = faceTriangles(scan, uv, triangles);
                assert.deepEqual({source, dst, faces, depth}, faceTriangles(points, uv, triangles));
                assert.equal(source.length, 471);
                assert.equal(dst.length, 471);
                assert.equal(depth.length, 471);
                for (let i=468; i<471; i++) {
                    const ring = faces.filter(([center]) => center === i).map(([,a]) => a);
                    assert.ok(ring.length > 2);
                    assert.equal(depth[i], ring.reduce((s,j) => s+uv[j][2],0)/ring.length);
                    for (const mesh of [source, dst]) {
                        const center = [0,1].map(k => ring.reduce((s,j) => s+mesh[j][k],0)/ring.length);
                        assert.deepEqual(mesh[i], center);
                    }
                }
            }
            assert.equal(JSON.stringify({refs, triangles, points, scan}), before);
            assert.throws(() => faceTriangles(points.slice(1), refs[0], triangles), /missing/);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_photos_fade_at_jaw_without_losing_lip_detail_on_refit(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code = fs.readFileSync('static/portrait-scan.js');
            const {faceLayout, faceTriangles, transferFace} =
                await import('data:text/javascript;base64,' + code.toString('base64'));
            const {refs,triangles} = JSON.parse(fs.readFileSync('static/face-atlas.json'));
            const looks = refs.map(faceLayout);
            const image = (width,height) =>
                ({width,height,data:new Uint8ClampedArray(width*height*4)});
            const paint = (frame,points,{width,height,uv}) => {
                const out = image(width,height);
                transferFace(out,frame,faceTriangles(points,uv,triangles));
                return out;
            };
            const texel = ({data,width},[x,y]) => {
                const i = 4*(Math.round(y)*width + Math.round(x));
                return Array.from(data.subarray(i,i+4));
            };
            const solid = image(1,1);
            const rgba = [190,120,85,255];
            solid.data.set(rgba);
            const source = refs[0].map(() => [0,0]);
            const scans = looks.map(look => paint(solid,source,look));
            for (const [i,look] of looks.entries()) {
                const patch = scans[i], uv = look.uv;
                for (const n of [10,234,454,172,397,152]) {
                    assert.equal(texel(patch,uv[n])[3],0,'face outline '+(i+1));
                }
                const [x,y] = uv[152];
                const middle = texel(patch,[x,y-25])[3];
                assert.ok(middle>0 && middle<255,'soft jaw '+(i+1));
                for (const [j,target] of looks.entries()) {
                    const refit = paint(patch,uv,target);
                    if (i===j) assert.equal(texel(refit,[x,y-25])[3],middle,'double mask '+(i+1));
                    // A cheek triangle overlaps landmark 91 when fitting look 11 to 12.
                    for (const n of [33,263,1,61,91,17,321,291]) {
                        assert.deepEqual(texel(refit,target.uv[n]),rgba,
                            'feature '+n+' on '+(i+1)+' to '+(j+1));
                    }
                }
            }

            // Halfway into transparent black, only opacity should change.
            const edge = image(2,1);
            edge.data.set(rgba);
            const result = paint(edge,source.map(()=>[.5,0]),looks[0]);
            const pixel = texel(result,looks[0].uv[1]);
            assert.deepEqual(pixel.slice(0,3),rgba.slice(0,3));
            assert.ok(Math.abs(pixel[3]-127.5)<=.5);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=45)
