"""Exercise the local archive reader with synthetic payloads only."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
import zipfile


def bundle(method, paths):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', method) as archive:
        for i, path in enumerate(paths):
            archive.writestr(path, bytes([i + 1]) * 5000)
    return stream.getvalue().hex()


class PersonalImportTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_import_and_rejection(self):
        paths = ['Mobile/a.glb', 'GLB/other.glb', 'Mobile/b.glb', 'Mobile/../skip.glb']
        data = {
            'stored': bundle(zipfile.ZIP_STORED, paths),
            'compressed': bundle(zipfile.ZIP_DEFLATED, paths),
            'many': bundle(zipfile.ZIP_DEFLATED, ['Mobile/%s.glb' % n for n in range(9)])
        }
        subprocess.run(['node', '--input-type=module', '-e', """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import {Blob} from 'node:buffer';
            const bundles=JSON.parse(fs.readFileSync(0,'utf8'));
            const code=fs.readFileSync('static/personal-import.js','utf8')
              .replace("import { inspectAvatar } from './personal-format.js?v=2';",
                       "const inspectAvatar=b=>({name:String(new Uint8Array(b)[0])});");
            const {readAvatars}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
            const file=(bytes,name='pack.zip')=>Object.assign(new Blob([bytes]),{name});
            const read=b=>readAvatars([file(b)]);
            const bad=async b=>assert.rejects(read(b),{code:'invalid'});
            const stored=Buffer.from(bundles.stored,'hex');
            const compressed=Buffer.from(bundles.compressed,'hex');
            const check=async b=>assert.deepEqual((await read(b)).map(a=>[a.name,a.buffer.byteLength]),
                                                [['1',5000],['3',5000]]);
            await check(stored);
            await bad(stored.subarray(0,18));
            const damaged=Buffer.from(stored);
            damaged[12000]^=1; // Second selected avatar fails its CRC. Reject the entire batch.
            await bad(damaged);
            const offset=Buffer.from(stored);
            offset.writeUInt32LE(offset.length-10,offset.length-6);
            await bad(offset);
            await assert.rejects(read(Buffer.from(bundles.many,'hex')),{code:'limit'});
            const a=file([1],'look.glb');
            assert.equal((await readAvatars([a])).length,1);
            await assert.rejects(readAvatars([a,file(stored)]),{code:'invalid'});
            await assert.rejects(readAvatars([{name:'big.glb',size:8388609}]),{code:'size'});
            let supported=false;
            try {new DecompressionStream('deflate-raw');supported=true;} catch {}
            if(supported) {
              await check(compressed);
              const capped=Buffer.from(compressed);
              capped.writeUInt32LE(1,22);
              capped.writeUInt32LE(1,capped.readUInt32LE(capped.length-6)+24);
              await bad(capped);
            }
            globalThis.DecompressionStream=undefined;
            await assert.rejects(read(compressed),{code:'unsupported'});
        """], text=True, input=json.dumps(data), check=True, timeout=15,
            cwd=Path(__file__).resolve().parents[1])
