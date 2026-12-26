"""Exercise the angular UV seam and the rest-mesh guard without a browser."""
from pathlib import Path
import shutil
import subprocess
import unittest


class RunwayCollarTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_rest_shape_seam_and_untouched_models(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const src = fs.readFileSync('static/runway-collar.js');
            const {fitCollar} = await import('data:text/javascript;base64,'+src.toString('base64'));
            function fixture(id) {
              const data = new Float32Array((142*97+1)*8);
              for(let i=0; i<142*97; i++) {
                const a=((i%97)/48-1)*Math.PI, q=Math.floor(i/97)/141;
                const u=(256+((id-1)%3)*512+a*78)/1536;
                const x=Math.sin(a), z=Math.cos(a);
                data.set([.03*x,1-.145*q,.03*z,x,0,z,u,.68+.26*q],i*8);
              }
              function attribute(k) {
                return {count:data.length/8,
                  getX:i=>data[i*8+k],getY:i=>data[i*8+k+1],getZ:i=>data[i*8+k+2],
                  setX:(i,x)=>data[i*8+k]=x,setZ:(i,z)=>data[i*8+k+2]=z,
                  setXYZ:(i,x,y,z)=>data.set([x,y,z],i*8+k)};
              }
              const attributes={position:attribute(0),normal:attribute(3),uv:attribute(6)};
              return {mesh:{geometry:{attributes},userData:{}},data};
            }
            for(let id=1;id<=12;id++) {
              const {mesh,data}=fixture(id), old=data.slice();
              fitCollar(mesh,id);
              if(![2,4,6].includes(id)) {assert.deepEqual(old,data); continue;}
              // Keep the crown, the eye line UV strip and the first torso vertex.
              assert.deepEqual(data.slice(0,50*97*8),old.slice(0,50*97*8));
              assert.deepEqual(data.slice(-8),old.slice(-8));
              assert(data[(125*97+72)*8] > .035);
              assert(data[(90*97+72)*8] < .03);
              for(let row=0;row<142;row++) {
                const first=row*97*8;
                for(let k=0;k<6;k++)assert(Math.abs(data[first+k]-data[first+96*8+k])<1e-6);
                for(let i=first;i<first+97*8;i+=8) {
                  assert(Math.abs(Math.hypot(data[i+3],data[i+4],data[i+5])-1)<1e-5);
                  if(i>first)assert(data[i+6]>data[i-2]);
                  if(row<102)assert.equal(data[i+6],old[i+6]);
                }
              }
              const once=data.slice();
              fitCollar(mesh,id);
              assert.deepEqual(once,data);
              const other=fixture(id);
              other.data[95*97*8+1]=.5;
              const replacement=other.data.slice();
              fitCollar(other.mesh,id);
              assert.deepEqual(other.data,replacement);
            }
        """], check=True, timeout=12, cwd=Path(__file__).resolve().parents[1])

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_sofia_atlas_is_guarded_and_does_not_move_vertices(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const src = fs.readFileSync('static/runway-collar.js');
            const {fitCollar} = await import('data:text/javascript;base64,'+src.toString('base64'));
            function attribute() {
              const count=38836, a=new Float32Array(3*count);
              return {count,a,getX:i=>a[i*3],getY:i=>a[i*3+1],getZ:i=>a[i*3+2],
                setX:(i,x)=>a[i*3]=x,setY:(i,y)=>a[i*3+1]=y,
                setXYZ:(i,x,y,z)=>a.set([x,y,z],i*3)};
            }
            const position=attribute(),normal=attribute(),uv=attribute();
            const mesh={geometry:{attributes:{position,normal,uv}},userData:{}};
            for(const [i,y,x,v] of [[48,1,512,1558],[13725,.853199,512,1988],
                                    [13790,.865199,302,233],[13856,.86129,303.796,238.056]]) {
              position.setXYZ(i,0,y,.03);
              normal.setXYZ(i,0,0,1);
              uv.setXYZ(i,x/1024,v/2048,0);
            }
            const left=129*97, right=left+96, side=right-16, jacket=13823;
            for(const i of [left,right]){
              position.setXYZ(i,0,.865692,-.03073);
              normal.setXYZ(i,0,.16,-.987);
              uv.setXYZ(i,(i===left?28.195:995.805)/1024,1947.133/2048,0);
            }
            position.setXYZ(side,.0229,.865692,-.0142);
            normal.setXYZ(side,.9,.1,-.4);
            uv.setXYZ(side,834.5/1024,1947.133/2048,0);
            position.setXYZ(jacket,0,.865199,-.03);
            normal.setXYZ(jacket,0,.985,-.173);
            uv.setXYZ(jacket,752/1024,233/2048,0);
            const before=position.a.slice(),original=uv.a.slice();
            const originalNormals=normal.a.slice();
            uv.setX(48,0);
            fitCollar(mesh,7);
            assert.equal(mesh.userData.collarFitted,undefined);
            uv.setX(48,.5);
            uv.setX(right,.3);
            fitCollar(mesh,7);
            assert.equal(mesh.userData.collarFitted,undefined);
            assert.deepEqual(normal.a,originalNormals);
            uv.setX(right,original[right*3]);
            assert.deepEqual(uv.a,original);
            fitCollar(mesh,7);
            assert.equal(mesh.userData.collarFitted,true);
            assert.deepEqual(position.a,before);
            assert.deepEqual(uv.a.slice(0,110*97*3),original.slice(0,110*97*3));
            assert.notEqual(uv.getY(13725),original[13725*3+1]);
            const at=(a,i)=>a.slice(3*i,3*i+3);
            assert.deepEqual(at(normal.a,left),at(normal.a,right));
            assert(normal.getY(left)>.8 && normal.getZ(left)<0);
            assert(uv.getX(side)>original[side*3] && uv.getX(side)<uv.getX(right));
            for(const i of [left,right,jacket])assert.deepEqual(at(uv.a,i),at(original,i));
            assert.deepEqual(at(normal.a,jacket),at(originalNormals,jacket));
            for(const i of [13725,13790,13856,left,right,side]) {
              assert(Math.abs(Math.hypot(normal.getX(i),normal.getY(i),normal.getZ(i))-1)<1e-5);
            }
            const once=uv.a.slice(),onceNormals=normal.a.slice();
            fitCollar(mesh,7);
            assert.deepEqual(uv.a,once);
            assert.deepEqual(normal.a,onceNormals);
        """], check=True, timeout=12, cwd=Path(__file__).resolve().parents[1])
