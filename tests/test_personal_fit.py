"""The private dressing room must use the exact SKU, dye and person's inventory."""
import json
import shutil
import subprocess
import unittest

from test_app import social_app as app
import runway


class FittingTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_catalogue_and_runway_fit_isolation(self):
        rows = [[field, key, label, True] for field in runway.SLOTS
                for key, label in app.AVATAR_OPTIONS[field]]
        data = dict(items=rows, colors=app.GARMENT_COLORS,
                    looks=[runway.outfit(i) for i in range(len(runway.LOOKS))])
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const {items,colors,looks}=JSON.parse(fs.readFileSync(0,'utf8'));
            const uri='data:text/javascript;base64,'+fs.readFileSync('static/personal-fit.js').toString('base64');
            const {costume,selection,canFit,tryOn,cleanFit}=await import(uri);
            const dyes={top:'top_color',bottoms:'bottom_color',shoes:'shoe_color'};
            const first={look:1,partnerLook:2,fit:{top:'hoodie',top_color:'#d2b89c'}};
            const before=structuredClone(first);
            for(const [field,key] of items) {
              assert(canFit(field,key),key);
              const spec={[field]:key,[dyes[field]]:colors[key]};
              const draft={...looks[0],...spec};
              const layer=selection(draft,key.startsWith('sofia_')?'coats':field);
              assert.deepEqual(layer,spec);
              const pair=tryOn(first,1,layer,items);
              assert.deepEqual(pair.fit,first.fit);
              assert.deepEqual(costume(pair,1,items),{look:2,fit:spec});
              // A locked item renders only during explicit preview.
              assert.equal(costume(pair,1,items.filter(([f])=>f!==field)),2);
              assert.deepEqual(costume(pair,1),{look:2,fit:spec});
              assert.equal(costume(pair,1,[[field,key,'',false]]),2);
            }
            for(const outfit of looks) {
              const trio=selection({...outfit,scene:'loft'},'looks');
              assert.deepEqual(trio,outfit);
              const both=tryOn(first,1,trio,items);
              const next=tryOn(both,1,{top:'orysa_loop',top_color:'#ffffff'},items);
              assert.deepEqual(next.partnerFit,{...trio,top:'orysa_loop',top_color:'#ffffff'});
              assert.deepEqual(costume(both,0,items),{look:1,fit:first.fit});
              assert.deepEqual(costume(both,1,items),{look:2,fit:outfit});
            }
            assert.deepEqual(first,before);
            assert.equal(canFit('accessory','cap'),false);
            assert.equal(canFit('top','cargo'),false);
            assert.deepEqual(cleanFit({top:'hoodie',top_color:'url(example)'}),{});
            assert.deepEqual(cleanFit({shoes:'sandals',shoe_color:'#22252a'},null),{});
        """], input=json.dumps(data), text=True, check=True)
