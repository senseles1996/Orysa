"""Executable JS policy tests that do not need a browser or real user data."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node.js needed for browser policy checks")
class FoundationsTests(unittest.TestCase):
    def run_js(self, code):
        subprocess.run(["node", "--input-type=module", "-e", code],
                       cwd=ROOT, check=True, timeout=30)

    def test_sound_and_motion_gates(self):
        self.run_js(r"""
            import assert from 'node:assert/strict';
            import vm from 'node:vm';
            import fs from 'node:fs';
            const document=new EventTarget(), window=new EventTarget(), reduce=new EventTarget();
            const storage=new Map();
            const localStorage={getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)};
            let now=0,plays=0,paused=0,haptics=0,busy=false;
            const input={checked:false};
            Object.assign(document,{hidden:false,body:{classList:{contains:()=>false}},
              documentElement:{dataset:{fluid:'fluid'},removeAttribute(){delete this.dataset.fluid}},
              getElementById:()=>null,querySelector:s=>s==='[data-orysa-message-sound]'?input:busy?{}:null,querySelectorAll:()=>[]});
            reduce.matches=false;
            class Audio extends EventTarget {
              play(){plays++;return Promise.resolve();}
              pause(){paused++} removeAttribute(){} load(){}
            }
            const ctx=vm.createContext({document,window,localStorage,AbortController,Audio,
              matchMedia:()=>reduce,performance:{now:()=>now},
              navigator:{vibrate:()=>{haptics++;return true}},console});
            vm.runInContext(fs.readFileSync('static/fluid-motion.js','utf8'),ctx);
            vm.runInContext(fs.readFileSync('static/sound-identity.js','utf8'),ctx);
            assert.equal(window.orysaMotion.duration.tab,240);
            assert.equal(window.orysaHaptic('reaction'),true);
            assert.equal(window.orysaHaptic('hold'),false);
            assert.equal(haptics,1);
            now=100;reduce.matches=true;
            assert.equal(window.orysaFluidStill(),true);
            assert.equal(window.orysaCueTime(150),0);
            assert.equal(window.orysaHaptic('reaction'),false);
            reduce.matches=false;document.hidden=true;
            assert.equal(window.orysaHaptic('reaction'),false);
            document.hidden=false;
            window.orysaSound.message();assert.equal(plays,0);
            storage.set('orysa-message-sound','1');
            window.orysaSound.message();assert.equal(plays,1);
            window.orysaSound.message();assert.equal(plays,1);
            window.orysaSound.stop();assert.equal(paused,1);
            window.orysaSound.message();assert.equal(plays,1);
            now=1800;busy=true;
            window.orysaSound.message();assert.equal(plays,1);
            busy=false;window.orysaRingtone={active:true};
            window.orysaSound.message();assert.equal(plays,1);
            window.orysaRingtone.active=false;
            window.orysaSound.message();assert.equal(plays,2);
            document.hidden=true;document.dispatchEvent(new Event('visibilitychange'));
            assert.equal(paused,2);
            document.hidden=false;
            window.orysaSound.sent();window.orysaSound.confirm();assert.equal(plays,2);
            storage.set('orysa-send-sound','1');window.orysaSound.sent();assert.equal(plays,3);
            storage.set('orysa-system-sound','1');window.orysaSound.confirm();assert.equal(plays,3);
            window.orysaSound.stop();window.orysaSound.confirm();assert.equal(plays,4);
            window.orysaSound.stop();window.orysaSound.confirm();assert.equal(plays,4);
            now=2000;assert.equal(window.orysaHaptic('goal'),true);
            const event=new Event('storage');Object.defineProperties(event,{key:{value:'orysa-fluid'},newValue:{value:'off'}});
            window.dispatchEvent(event);assert.equal(window.orysaHaptic('goal'),false);
        """)

    def test_smart_cache_is_bounded_and_never_stores_private_responses(self):
        self.run_js(r"""
            import assert from 'node:assert/strict';
            import vm from 'node:vm';
            import fs from 'node:fs';
            const origin='https://orysa.test', map=new Map(), handlers={};
            const cache={
              async keys(){return [...map.keys()].map(url=>new Request(url))},
              async match(req){return map.get(req.url)?.clone()},
              async put(req,res){map.set(req.url,res)},
              async delete(req){return map.delete(req.url)}
            };
            let requests=0;
            const fetch=async req=>{
              requests++;
              return new Response('abc',{headers:{
                'Content-Length':req.url.includes('large')?'2097152':'3','Content-Type':req.url.includes('html')?'text/html':'application/javascript',
                'Cache-Control':req.url.includes('private')?'private, no-store':
                  req.url.includes('?v=release')?'public, max-age=31536000, immutable':'public, max-age=3600'
              }});
            };
            const self={location:{origin},addEventListener:(name,call)=>handlers[name]=call};
            const ctx=vm.createContext({self,URL,Request,Response,fetch,
              caches:{open:async()=>cache},console});
            vm.runInContext(fs.readFileSync('static/sw.js','utf8').replaceAll('__SW_VERSION__','release'),ctx);
            async function issue(path,opts={}){
              let response,finished;
              handlers.fetch({request:new Request(origin+path,opts),
                respondWith:p=>response=p,waitUntil:p=>finished=p});
              if(!response)return false;
              assert.equal((await response).status,200);
              await finished;
              return true;
            }
            assert.equal(await issue('/static/test.js?v=release'),true);
            assert.equal(await issue('/static/test.js?v=release'),true);
            assert.equal(requests,1);
            assert.equal(await issue('/static/private.js?v=release'),true);
            assert.equal(map.has(origin+'/static/private.js?v=release'),false);
            for(const path of ['/media/x.mp4','/settings','/static/z.mp3','/static/z.glb',
                '/static/test.js?v=old','/static/test.js?arbitrary=1','/static/sw.js'])
              assert.equal(await issue(path),false,path);
            assert.equal(await issue('/static/test.js?v=release',{headers:{Range:'bytes=0-1'}}),false);
            assert.equal(await issue('/static/test.js?v=release',{headers:{Authorization:'test'}}),false);
            const before=requests;
            await Promise.all(Array.from({length:8},()=>issue('/static/concurrent.js?v=release')));
            assert.equal(requests-before,1);
            const privateBefore=requests;
            await Promise.all(Array.from({length:3},()=>issue('/static/private2.js?v=release')));
            assert.equal(requests-privateBefore,3);
            await issue('/static/html.js?v=release');
            assert.equal(map.has(origin+'/static/html.js?v=release'),false);
            for(let i=0;i<110;i++)await issue('/static/d'+i+'.js?v=release');
            assert.equal(map.size,96);
            assert.equal(map.has(origin+'/static/d109.js?v=release'),true);
            assert.equal(map.has(origin+'/static/d0.js?v=release'),false);
            for(let i=0;i<16;i++)await issue('/static/large'+i+'.js?v=release');
            const total=[...map.values()].reduce((n,r)=>n+Number(r.headers.get('Content-Length')),0);
            assert.ok(total<=24*1024*1024,total);
            assert.equal(map.size,12);
            assert.equal(map.has(origin+'/static/large15.js?v=release'),true);
        """)
