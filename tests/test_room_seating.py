"""Furniture stays rooted to the floor across sizes, modes and lighting."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class RoomSeatingTests(unittest.TestCase):
    def test_furniture_meshes(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const {furnishings}=await import('data:text/javascript;base64,'+
                fs.readFileSync('static/room-seating.js').toString('base64'));
            for(const height of [1.53,1.8,2.04]) {
              const floor=-.12,top=floor+.24*height,root=7;
              let seat='',light=false;
              const parts=furnishings({x:.04,z:-.2,floor,top},height,root,
                k=>k==='lamp'?light:seat);
              const visible=()=>parts.filter(p=>p.visible()).map(p=>p.tag);
              assert.deepEqual(visible(),[]);
              seat='chair';
              assert.deepEqual(visible(),['chair']);
              seat='sofa';light=true;
              assert.deepEqual(visible(),['sofa','lamp']);
              for(const {tag,xyz,index,joints,weights,norm,colors} of parts){
                assert.ok(index.length>0&&index.length%3===0);
                assert.ok(index.every(i=>3*i<xyz.length));
                assert.ok(norm.every(Number.isFinite)&&xyz.every(Number.isFinite));
                assert.equal(colors.length,xyz.length);
                assert.equal(norm.length,xyz.length);
                let low=Infinity,contact=false;
                for(let j=0;j<xyz.length/3;j++){
                  assert.equal(joints[4*j],root);
                  assert.equal(weights[4*j],1);
                  low=Math.min(low,xyz[3*j+1]);
                  if(Math.abs(xyz[3*j+1]-top)<1e-6)contact=true;
                }
                assert.ok(Math.abs(low-floor)<1e-6,tag);
                if(tag!=='lamp')assert.ok(contact,'seat top matches hip target');
              }
            }
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)
