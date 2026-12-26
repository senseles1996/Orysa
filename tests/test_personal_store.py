"""Exercise account isolation and pinning with synthetic local avatars."""
from pathlib import Path
import shutil
import subprocess
import unittest

if __package__:
    from .test_personal_format import AVATAR_JS
else:
    from test_personal_format import AVATAR_JS


class PersonalStoreTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_private_collection(self):
        subprocess.run(['node', '--input-type=module', '-e', AVATAR_JS + """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import {webcrypto} from 'node:crypto';
            globalThis.crypto ??= webcrypto;
            const source=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
            const code=fs.readFileSync('static/personal-store.js','utf8')
              .replace('./personal-fit.js?v=1',source(fs.readFileSync('static/personal-fit.js')))
              .replace('./personal-format.js?v=2',source(fs.readFileSync('static/personal-format.js')));
            const {addAvatars,readAvatar,listAvatars,setActive,removeAvatar}=await import(source(code));

            // Minimal serial IndexedDB double. Requests complete in order;
            // the next transaction sees only committed keys and copied values.
            let data=new Map();
            function request(result) {
              const req={result};
              queueMicrotask(()=>req.onsuccess?.());
              return req;
            }
            globalThis.indexedDB={open:()=>request({close(){},transaction(){
              const next=structuredClone(data);
              const tx={abort(){tx.aborted=true;},objectStore(name){
                const key=k=>JSON.stringify([name,k]);
                return {get:k=>request(next.get(key(k))),
                  put:(v,k)=>next.set(key(k),structuredClone(v)),
                  delete:k=>next.delete(key(k))};
              }};
              setImmediate(()=>{
                if(tx.aborted)return tx.onabort();
                data=next;
                tx.oncomplete();
              });
              return tx;
            }})};

            const one={name:'First',buffer:avatar('First')};
            const [id,duplicate]=await addAvatars('1',[one,{...one,name:'Duplicate'}]);
            assert.equal(id,duplicate);
            const pin={id,frame:1,angle:-30,scene:2,light:0,motion:0};
            await setActive('1',pin);
            assert.deepEqual(await listAvatars('1'),{items:[{id,name:'First'}],active:pin});
            assert.deepEqual(await listAvatars('2'),{items:[],active:null});
            assert.equal(await readAvatar('2',id),null);
            await assert.rejects(setActive('2',pin),{code:'missing'});
            for(const partner of [undefined,null,'']) {
              await setActive('1',{...pin,partner});
              assert.deepEqual((await listAvatars('1')).active,pin);
            }
            const two={name:'Second',buffer:avatar('Second')};
            const [partner]=await addAvatars('2',[two]);
            const duo={...pin,partner};
            for(const bad of [id,'bad',false]) {
              await assert.rejects(setActive('1',{...pin,partner:bad}),{code:'invalid'});
            }
            await assert.rejects(setActive('1',duo),{code:'missing'});
            await assert.rejects(setActive('2',duo),{code:'missing'});
            assert.deepEqual((await listAvatars('1')).active,pin);
            await addAvatars('1',[two]);
            await addAvatars('2',[one]);
            const gesture=Array.from({length:96},(_,i)=>i%2?-100:100);
            const emotes=Array.from({length:144},(_,i)=>i%2?0:100);
            const clip={...pin,motion:5,look:3,gesture};
            await setActive('1',clip);
            assert.deepEqual((await listAvatars('1')).active,clip);
            const pairedClip={...clip,partner,partnerLook:0,emotes};
            const pending=setActive('1',pairedClip);
            const expected=structuredClone(pairedClip);
            gesture[0]=0;emotes[0]=0;
            await pending;
            assert.deepEqual((await listAvatars('1')).active,expected);
            // The wardrobe may replace just the looks. Even if a second tab
            // changes only a motion sample, an older selection must not win.
            const outfit={...expected,look:2,partnerLook:1};
            await setActive('1',outfit,expected);
            assert.deepEqual((await listAvatars('1')).active,outfit);
            await assert.rejects(setActive('1',pin,expected),{code:'stale'});
            await setActive('1',{...outfit,gesture},outfit);
            await assert.rejects(setActive('1',pin,outfit),{code:'stale'});
            await setActive('1',expected,{...outfit,gesture});
            const fit={top:'hoodie',top_color:'#d2b89c'};
            const partnerFit={shoes:'platform',shoe_color:'#22252a'};
            const custom={...expected,fit,partnerFit};
            const writing=setActive('1',structuredClone(custom),expected);
            await writing;
            assert.deepEqual((await listAvatars('1')).active,custom);
            await assert.rejects(setActive('1',expected,{...custom,fit:{...fit,top:'shirt'}}),{code:'stale'});
            await setActive('1',expected,{...custom,fit:{top_color:fit.top_color,top:fit.top}});
            for(const bad of [
              {...pin,partnerFit},{...pin,fit:{top:'hoodie'}},{...pin,fit:{...fit,owned:true}},
              {...pin,fit:{...fit,top:'boots'}},{...pin,fit:{...fit,top_color:'inherit'}},
              {...pin,partnerLook:0},{...duo,partnerLook:4},{...duo,partnerLook:1.5},
              {...pin,look:-1},{...pin,look:'2'},{...pin,look:null},
              ...[-1,15,'1',.5,5].map(motion=>({...pin,motion})),
              ...[new Int8Array(96),Array(96),gesture.slice(1),[...gesture,0],
                  ...[-101,101,.5,'5'].map(n=>Array(96).fill(n))].map(gesture=>({...clip,gesture})),
              ...[null,Array(144),emotes.slice(1),[...emotes,0],Array(144).fill(-1),
                  Array(144).fill(101)].map(emotes=>({...clip,emotes}))
            ])await assert.rejects(setActive('1',bad),{code:'invalid'});
            assert.deepEqual((await listAvatars('1')).active,expected);
            for(const motion of [0,1,2,3,4,6,7,8,9,10,11,12,13,14]) {
              const styled={...duo,motion,look:motion%4,partnerLook:3-motion%4};
              await setActive('1',{...styled,gesture,emotes});
              assert.deepEqual((await listAvatars('1')).active,styled);
            }
            await setActive('1',duo);
            await setActive('2',duo);
            assert.deepEqual((await listAvatars('1')).active,duo);
            await removeAvatar('1',partner);
            assert.equal((await listAvatars('1')).active,null);
            await assert.rejects(setActive('1',pin,duo),{code:'stale'});
            await assert.rejects(setActive('1',duo),{code:'missing'});
            assert.deepEqual((await listAvatars('2')).active,duo);
            await addAvatars('1',[two]);
            await setActive('1',duo);
            await removeAvatar('1',id);
            assert.equal((await listAvatars('1')).active,null);
            await setActive('1',{...pin,id:partner});
            await removeAvatar('1',partner);
            assert.deepEqual(await listAvatars('1'),{items:[],active:null});
            assert.equal(await readAvatar('1',id),null);
            await assert.rejects(setActive('1',pin),{code:'missing'});
            assert.deepEqual(await readAvatar('2',id),one.buffer);

            // Exercise the account adapter against ephemeral devices. Neither a
            // read nor a local pin may send the GLB or a personal motion track.
            let revision=0, cloud={owner:'1',revision:'',active:null}, uploads=0, files=0, edits=0;
            const accountCode=fs.readFileSync('static/personal-account.js','utf8')
              .replaceAll('./personal-store.js?v=7',source(code))
              .replace('./personal-format.js?v=2',source(fs.readFileSync('static/personal-format.js')));
            const openDevice=tag=>import(source(accountCode)+'#'+tag);
            globalThis.document={querySelector:()=>({content:'token'})};
            globalThis.fetch=async(path,{method,headers,body,cache,credentials})=>{
              assert.equal(cache,'no-store');
              assert.equal(credentials,'same-origin');
              assert.equal(headers['X-Avatar-Owner'],'1');
              if(method==='POST') {
                assert.equal(headers['X-CSRF-Token'],'token');
                if(headers['X-Avatar-Revision']!==(cloud.revision||'none'))return {ok:false,status:409};
                if(path.endsWith('/clear'))cloud={owner:'1',revision:'',active:null};
                else {
                  if(path.endsWith('/view')){edits++;assert.equal(body,undefined);}
                  else {uploads++;assert.deepEqual(body,one.buffer);}
                  const payload=JSON.parse(decodeURIComponent(headers['X-Avatar-Config']));
                  assert.equal('gesture' in payload.active,false);
                  assert.equal('emotes' in payload.active,false);
                  cloud={...payload,owner:'1',revision:String(++revision).padStart(32,'0')};
                }
              } else if(path.endsWith('/file')) {
                files++;
                return {ok:true,headers:{get:key=>key==='Content-Type'?'model/gltf-binary':null},
                  arrayBuffer:async()=>one.buffer.slice(0)};
              }
              return {ok:true,json:async()=>structuredClone(cloud)};
            };
            const desktop=await openDevice('desktop');
            await desktop.addAvatars('1',[one]);
            assert.equal((await desktop.listAvatars('1')).active,null);
            await desktop.setActive('1',pin,null);
            assert.equal(uploads,0);
            await assert.rejects(desktop.syncAvatar('1',clip,pin,''),{code:'invalid'});
            await desktop.syncAvatar('1',pin,pin,'');
            assert.equal(uploads,1);
            const originalData=data;
            data=new Map();
            const phone=await openDevice('phone');
            const synced=await phone.listAvatars('1');
            assert.deepEqual(synced.active,pin);
            assert.equal(files,0);
            await Promise.all([phone.readAvatar('1',id),phone.readAvatar('1',id)]);
            assert.equal(files,1);
            assert.equal(await readAvatar('1',id),null);
            assert.equal(await phone.setActive('1',{...pin,look:2},pin),true);
            assert.equal(edits,1);
            assert.equal(uploads,1);
            await phone.setActive('1',null,{...pin,look:2});
            assert.equal((await phone.listAvatars('1')).active,null);
            assert.equal(cloud.active.look,2);
            data=originalData;
            await assert.rejects(desktop.setActive('1',{...pin,look:1},pin),{code:'stale'});
            const fresh=await openDevice('reload');
            const latest=await fresh.listAvatars('1');
            assert.equal(latest.active.look,2);
            await fresh.clearAccount('1',latest.account.revision);
            assert.equal(cloud.active,null);
            assert.deepEqual(await readAvatar('1',id),one.buffer);
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])
