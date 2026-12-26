"""Test the local GLB reader with a tiny synthetic rig, without personal files."""
from pathlib import Path
import shutil
import subprocess
import unittest


AVATAR_JS = r"""
function avatar(name='Studio', mutate=()=>{}) {
  const doc={asset:{version:'2.0'},scene:0,scenes:[{nodes:[0,1]}],
    nodes:[{translation:[0,0,0],rotation:[0,0,0,1]},{mesh:0,skin:0}],
    accessors:[],bufferViews:[],materials:[{pbrMetallicRoughness:{}}]};
  const bin=new Uint8Array(1024);
  let used=0;
  function append(data) {
    bin.set(new Uint8Array(data.buffer),used);
    const view=doc.bufferViews.push({buffer:0,byteOffset:used,byteLength:data.byteLength})-1;
    used=(used+data.byteLength+3)&~3;
    return view;
  }
  function attribute(type,array,componentType=5126) {
    const C=componentType===5123?Uint16Array:componentType===5121?Uint8Array:Float32Array;
    const data=new C(array);
    const bufferView=append(data);
    const count=data.length/({MAT4:16,SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[type]);
    return doc.accessors.push({componentType,type,count,bufferView})-1;
  }
  const inverse=attribute('MAT4',[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
  doc.skins=[{joints:[0],skeleton:0,inverseBindMatrices:inverse}];
  const attributes={
    POSITION:attribute('VEC3',[-.2,0,0,.2,0,0,0,1.72,0]),
    NORMAL:attribute('VEC3',[0,0,1,0,0,1,0,0,1]),
    WEIGHTS_0:attribute('VEC4',[1,0,0,0,1,0,0,0,1,0,0,0]),
    JOINTS_0:attribute('VEC4',Array(12).fill(0),5121),
    COLOR_0:attribute('VEC3',Array(9).fill(.3)),
  };
  const indices=attribute('SCALAR',[0,1,2],5123);
  doc.meshes=[{name,primitives:[{attributes,indices,material:0}]}];
  doc.buffers=[{byteLength:used}];
  mutate(doc,bin,attribute,append);
  doc.buffers[0].byteLength=used;
  const text=new TextEncoder().encode(JSON.stringify(doc));
  const size=(text.length+3)&~3;
  const raw=new Uint8Array(28+size+used);
  new Uint32Array(raw.buffer,0,5).set([0x46546c67,2,raw.length,size,0x4e4f534a]);
  raw.fill(32,20,20+size);raw.set(text,20);
  new Uint32Array(raw.buffer,20+size,2).set([used,0x004e4942]);
  raw.set(bin.subarray(0,used),28+size);
  return raw.buffer;
}
"""


class PersonalFormatTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_local_avatar_validation(self):
        subprocess.run(['node', '--input-type=module', '-e', AVATAR_JS + r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code=fs.readFileSync('static/personal-format.js');
            const {inspectAvatar,decodeAvatar}=await import('data:text/javascript;base64,'+code.toString('base64'));
            const valid=avatar();
            assert.deepEqual(inspectAvatar(valid),{name:'Studio'});
            assert.equal(inspectAvatar(avatar('  <Тест> /\u202e  ')).name,'Тест');
            const model=await decodeAvatar(valid);
            assert.equal(model.parts.length,1);
            assert.equal(model.rig.parents[0],-1);
            assert.equal(model.rig.duration,0);
            assert.ok(model.parts[0].colors[0]>.5);
            assert.deepEqual([...model.parts[0].index],[0,1,2]);

            // Every invalid binary must fail before the first DOM call.
            for(const change of [
              d=>d.buffers[0].uri='external.glb',
              d=>d.images=[{uri:'external.jpg'}],
              d=>d.extensionsRequired=['EXT_meshopt_compression'],
              d=>d.bufferViews[0].byteOffset=4_000_000_000,
              d=>d.accessors[0].count=999999,
              d=>d.accessors[0].type='VEC4',
              d=>d.accessors[0].sparse={},
              d=>d.nodes[0].children=[0],
              d=>d.nodes[0].rotation=[0,0,0,0],
              d=>d.meshes[0].primitives[0].indices=-1,
              (d,b)=>new Float32Array(b.buffer,d.bufferViews[1].byteOffset,1)[0]=NaN,
              (d,b)=>b[d.bufferViews[4].byteOffset]=1,
              (d,b)=>b[d.bufferViews[6].byteOffset]=3,
            ]) assert.throws(()=>inspectAvatar(avatar('Bad',change)));
            assert.throws(()=>inspectAvatar(valid.slice(0,-1)));
            assert.throws(()=>inspectAvatar(new ArrayBuffer(8*1024*1024+1)));

            const animated=avatar('Animated',(doc,bin,attribute)=>{
              const input=attribute('SCALAR',[0,5]);
              const output=attribute('VEC4',[0,0,0,1,0,0,0,1]);
              doc.animations=[{channels:[{sampler:0,target:{node:0,path:'rotation'}}],samplers:[{input,output}]}];
            });
            const rig=(await decodeAvatar(animated)).rig;
            assert.equal(rig.duration,5);
            assert.equal(rig.tracks[0].rotations.length,8);

            // Synthetic JPEG markers exercise the pre-decode pixel guard. Simulate a
            // decoding failure on the browser side and verify release of the blob URL.
            function texture(w,h) {
              return avatar('Texture',(d,b,attribute,append)=>{
                const raw=[255,216,255,192,0,17,8,h>>8,h&255,w>>8,w&255,3,1,17,0,2,17,0,3,17,0,
                           255,218,0,12,3,1,0,2,0,3,0,0,63,0,1,255,217];
                const bufferView=append(new Uint8Array(raw));
                d.images=[{mimeType:'image/jpeg',bufferView}];d.textures=[{source:0}];
                d.materials[0].pbrMetallicRoughness.baseColorTexture={index:0};
                const a=d.meshes[0].primitives[0].attributes;
                delete a.COLOR_0;
                a.TEXCOORD_0=attribute('VEC2',[0,0,1,0,1,1]);
              });
            }
            assert.throws(()=>inspectAvatar(texture(8192,8192)));
            const good=texture(16,32);
            assert.equal(inspectAvatar(good).name,'Texture');
            let revoked=false;
            URL.createObjectURL=()=> 'blob:local';
            URL.revokeObjectURL=url=>{assert.equal(url,'blob:local');revoked=true;};
            globalThis.Image=class {async decode(){throw Error('Decode failed');}};
            await assert.rejects(decodeAvatar(good),/Decode failed/);
            assert.ok(revoked);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)
