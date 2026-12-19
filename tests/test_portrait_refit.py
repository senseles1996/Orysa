"""Exercise the studio's temporary bitmap path without a DOM or private photos."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PortraitRefitTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_cache_retry_cancellation_and_release(self):
        subprocess.run(['node', '--input-type=module', '-e', """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code=fs.readFileSync('static/portrait-scan.js');
            const {retarget,faceLayout}=await import('data:text/javascript;base64,'+code.toString('base64'));
            const atlas=JSON.parse(fs.readFileSync('static/face-atlas.json'));
            const {x,y,w,h,width,height}=faceLayout(atlas.refs[0]);
            const source={num:1,x,y,w,h,image:{width,height}};
            const requests=[],surfaces=[];
            let offline=true,incomplete=true,closed=0,afterCopy;
            globalThis.fetch=async url=>{
                requests.push(url);
                return {ok:!offline,json:async()=>incomplete?{...atlas,refs:atlas.refs.slice(0,1)}:atlas};
            };
            globalThis.document={createElement(tag){
                assert.equal(tag,'canvas');
                const frame=(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)});
                const surface={getContext:()=>({
                    drawImage(image){assert.equal(image,source.image)},
                    getImageData:(x,y,w,h)=>frame(w,h),
                    createImageData:frame,putImageData(){}
                })};
                surfaces.push(surface);
                return surface;
            }};
            globalThis.createImageBitmap=async canvas=>{
                assert.ok(canvas.width>0 && canvas.height>0);
                afterCopy?.();
                return {close(){closed++}};
            };
            const url=path=>path+'?v=1';
            await assert.rejects(retarget(source,2,url),/atlas/);
            offline=false;
            await assert.rejects(retarget(source,2,url),/atlas/);
            incomplete=false;
            for(const n of [2,6,12]) {
                const fit=await retarget(source,n,url);
                assert.equal(fit.num,n);
                assert.ok(!('blob' in fit));
                fit.image.close();
            }
            assert.equal(requests.length,3);
            const job=new AbortController();
            afterCopy=()=>job.abort();
            await assert.rejects(retarget(source,3,url,job.signal),{name:'AbortError'});
            assert.equal(closed,4);
            await assert.rejects(retarget(source,3,url,job.signal),{name:'AbortError'});
            assert.equal(closed,4);
            afterCopy=null;
            const updated=await retarget(source,7,path=>path+'?v=2');
            updated.image.close();
            assert.equal(requests.length,4);
            assert.equal(requests.at(-1),'/static/face-atlas.json?v=2');
            const slow=new AbortController();
            let finish;
            globalThis.createImageBitmap=()=>new Promise(done=>{
                finish=()=>done({close(){closed++}});
                queueMicrotask(()=>slow.abort());
            });
            const timer=setTimeout(()=>assert.fail('Waiting for a cancelled bitmap'),1000);
            await assert.rejects(retarget(source,6,url,slow.signal),{name:'AbortError'});
            clearTimeout(timer);
            assert.ok(surfaces.every(s=>s.width===0 && s.height===0));
            assert.equal(closed,5);
            finish();
            await Promise.resolve();
            assert.equal(closed,6);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)
