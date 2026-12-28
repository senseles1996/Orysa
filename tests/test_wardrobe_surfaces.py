"""The wardrobe surface pass is local and never replaces authored PBR maps."""
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class WardrobeSurfaceTests(unittest.TestCase):
    def test_material_priority_and_shared_tiles(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import {wardrobeSurfaces} from './static/portrait-player.js';
            class Texture {
              constructor(image){this.image=image;this.repeat={set(){}}}
            }
            let allocations=0;
            globalThis.document={createElement(tag){
              assert.equal(tag,'canvas');
              allocations++;
              const tile={getContext:()=>({
                createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
                putImageData:p=>tile.data=p.data
              })};
              return tile;
            }};
            const row=(name,props={})=>({name,isMeshStandardMaterial:true,roughness:.7,...props});
            const authored=new Texture(), detail=new Texture();
            const mats=[row('outfit_top',{normalMap:detail}),row('outfit_top'),
              row('outfit_bottom'),row('outfit_shoes'),row('Orysa_Oxblood'),
              row('outfit_bottom',{roughnessMap:authored}),row('AvatarBody'),row('Orysa_Brass')];
            const root={traverse:fn=>mats.forEach(material=>fn({
              isMesh:true,material,geometry:{attributes:{uv:{}}}
            }))};
            wardrobeSurfaces(root,19);
            assert.equal(allocations,0);
            wardrobeSurfaces(root,15);
            wardrobeSurfaces(root,15);
            assert.equal(allocations,4);
            assert.equal(mats[0].normalMap,detail);
            assert.equal(mats[0].bumpMap,undefined);
            assert.equal(mats[0].roughnessMap,mats[1].roughnessMap);
            assert.equal(mats[5].roughnessMap,authored);
            assert.equal(mats[5].roughness,.7);
            for(const mat of mats.slice(6))assert.equal(mat.roughnessMap,undefined);
            const tiles=new Set(mats.slice(0,5).map(m=>m.roughnessMap));
            assert.equal(tiles.size,4);
            for(const tile of tiles){
              assert.equal(tile.image.width,128);
              assert.ok(new Set(tile.image.data.filter((v,i)=>i%4===1)).size>30);
            }
        """],check=True)
