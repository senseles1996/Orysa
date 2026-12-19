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
              .replace('./personal-format.js',source(fs.readFileSync('static/personal-format.js')));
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
            await addAvatars('2',[one]);
            await removeAvatar('1',id);
            assert.deepEqual(await listAvatars('1'),{items:[],active:null});
            assert.equal(await readAvatar('1',id),null);
            await assert.rejects(setActive('1',pin),{code:'missing'});
            assert.deepEqual(await readAvatar('2',id),one.buffer);
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])
