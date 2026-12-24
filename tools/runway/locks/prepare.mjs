// Extract only the original skinned lock mesh from the SDK model 4 FBX conversion.
import assert from 'node:assert/strict'
import {NodeIO} from '@gltf-transform/core'
import {prune} from '@gltf-transform/functions'
import {readFileSync} from 'node:fs'
const io=new NodeIO(),d=await io.read('mp4-raw.glb')
const n=d.getRoot().listNodes().find(n=>n.getName()==='haircut')
assert.equal(n.getMesh().listPrimitives()[0].getAttribute('POSITION').getCount(),48345)
d.getRoot().getAsset().copyright=readFileSync('sdk/LICENSE','utf8')
for(const obj of d.getRoot().listNodes())if(obj!==n&&obj.getMesh())obj.dispose()
const tex=d.createTexture('HairCard0').setImage(readFileSync('base/model4/HairCard0_Color_1K.png')).setMimeType('image/png')
const mat=d.createMaterial('haircut').setBaseColorTexture(tex).setAlphaMode('MASK').setAlphaCutoff(.25).setRoughnessFactor(.76).setDoubleSided(true).setMetallicFactor(0)
const normal=d.createTexture('HairCard0 Normal').setImage(readFileSync('base/model4/HairCard0_Normal_1K.jpg')).setMimeType('image/jpeg')
mat.setNormalTexture(normal).setNormalScale(.55)
for(const p of n.getMesh().listPrimitives())p.setMaterial(mat)
await d.transform(prune({keepAttributes:true}))
await io.write('sdk04-hair.glb',d)
