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
                    looks=[runway.outfit(i) for i in range(len(runway.LOOKS))],
                    atelier=[look["fit"] for look in app.ATELIER_LOOKS])
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const {items,colors,looks,atelier}=JSON.parse(fs.readFileSync(0,'utf8'));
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
            for(const outfit of [...looks,...atelier]) {
              const trio=selection({...outfit,scene:'loft'},'looks');
              assert.deepEqual(trio,outfit);
              const both=tryOn(first,1,trio,items);
                const missingTop=items.filter(([slot,id])=>slot!=='top'||id!==trio.top);
                assert.equal(costume(both,1,missingTop).fit.top,undefined);
                assert.deepEqual(costume(both,1),{look:2,fit:trio});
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

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_runway_return_and_delayed_profile_mount(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import vm from 'node:vm';
            const read=name=>fs.readFileSync('static/'+name+'.js','utf8');
            const memory=new Map();
            globalThis.sessionStorage={setItem:(k,v)=>memory.set(k,v),
                getItem:k=>memory.get(k),removeItem:k=>memory.delete(k)};
            const nav=await import('data:text/javascript;base64,'+
                Buffer.from(read('personal-session')).toString('base64'));
            const pair={id:'a',partner:'b',look:1,partnerLook:2};
            const room={frame:1,light:2,angle:-45};
            const trip={back:'#world-room',room,hash:'#piece=hoodie&runway=2',
                        rotation:1,walk:true};
            nav.remember('7',pair,1,trip);
            assert.deepEqual(nav.resume('8',pair,true),{});
            assert.deepEqual(nav.resume('7',{id:'b',partner:'a'},true),{actor:0,...trip});
            assert.deepEqual(nav.resume('7',pair,true),{actor:1});
            assert.deepEqual(nav.resume('7',{id:'a',partner:'c'},true),{});

            const closet=read('world-closet');
            const publish=closet.slice(closet.indexOf('  const inventory='),
                                       closet.indexOf('  const uk ='));
            const studio=read('model-studio');
            const boot=studio.slice(studio.lastIndexOf('  const profile=document.getElementById'),
                                    studio.lastIndexOf('})();'));
            for(const partner of ['b','c']) {
                const root=new EventTarget();
                root.dataset={scan:'7',collection:JSON.stringify({
                    items:[['top','hoodie','',false]],balance:80,outfit:{top:'old'},looks:[1]
                })};
                vm.runInNewContext(publish+`
                    let wallet=30,saved={top:'old'},draft={top:'preview'};
                    items[0][3]=true;publishInventory();
                `,{root});
                const inventory=JSON.parse(root.dataset.collection);
                assert.equal(inventory.balance,30);
                assert.equal(inventory.outfit.top,'old');
                assert.deepEqual(inventory.looks,[1]);
                let finish;
                const delayed=new Promise(resolve=>{finish=resolve});
                let prepared=0;
                const ready=new Promise(resolve=>vm.runInNewContext(
                    'let collection,wardrobeItems;const mount=()=>done({collection,wardrobeItems});(function(){'+boot+'})();',{
                    document:{getElementById:id=>id==='world-room'?root:null},
                    prepareOwner:profile=>{assert.equal(profile,root);prepared++;},
                    localStore:async()=>({listAvatars:()=>delayed}),setTimeout:()=>{},
                    done:resolve
                }));
                assert.equal(prepared,1,'profile controls must be ready while avatars are loading');
                const event=new Event('personal-saved');
                event.detail={...pair,partnerLook:3};
                root.dispatchEvent(event);
                finish({active:{...pair,partner}});
                const {collection,wardrobeItems}=await ready;
                assert.equal(prepared,1,'mount must not initialize profile controls twice');
                assert.equal(wardrobeItems[0][3],true);
                assert.equal(collection.active.partner,partner);
                assert.equal(collection.active.look,1);
                assert.equal(collection.active.partnerLook,partner==='b'?3:2);
            }
        """], check=True)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_cancel_login_preserves_runway_selection(self):
        subprocess.run(["node", "-e", r"""
            const assert=require('node:assert/strict'),vm=require('node:vm');
            const js=require('node:fs').readFileSync('static/app.js','utf8');
            const start=js.lastIndexOf('(() => {',js.indexOf('const look = /^#outfit='));
            const code=js.slice(start,js.indexOf('})();',start)+5);
            for(const pathname of ['/login','/register']) {
              for(const [hash,expected] of [['#outfit=2','/shop/runway?look=2'],
                ['#piece=hoodie&runway=2','/shop?piece=hoodie&look=2'],
                ['#wardrobe','/shop'],['#outfit=9',undefined]]) {
                const back={};
                const document={documentElement:{lang:'uk'},querySelector:()=>({before(){}}),
                  createElement:tag=>tag==='a'?back:{append(){}},querySelectorAll:()=>[]};
                vm.runInNewContext(code,{location:{pathname,hash},document});
                assert.equal(back.href,expected);
              }
            }
        """], check=True)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_room_angle_pause_and_fitting_motion(self):
        subprocess.run(["node", "-e", r"""
            const assert=require('node:assert/strict'),vm=require('node:vm');
            const read=file=>require('node:fs').readFileSync('static/'+file+'.js','utf8');
            const js=read('model-studio');
            const host={append(){},prepend(){},classList:{add(){},remove(){}}};
            const state={profile:{},owner:true,roomDraft:false,cover:{id:'a'},room:{light:2},
              draft:{angle:-47,frame:1,light:0},paused:true,compose(){},wrap:{parentElement:host}};
            vm.runInNewContext(js.slice(js.indexOf('let host, prior;'),
              js.indexOf('if(owner && cover)')),state);
            const actor=state.profile.roomActor;
            actor.mount(host);
            assert.equal(state.draft.angle,-47);
            assert.equal(state.draft.light,2);
            assert.equal(state.draft.frame,0);
            state.draft.angle=90;
            state.paused=false;
            assert.equal(actor.isPaused('a'),true);
            assert.equal(actor.isPaused('b'),false);
            actor.unmount();
            assert.deepEqual(state.draft,{angle:-47,frame:1,light:0});
            assert.equal(state.paused,true);
            const pc=read('personal-closet');
            const init=pc.slice(pc.indexOf('walking??='),pc.indexOf('let field=fitting'));
            for(const [motion,paused,walk,expected] of [
              [1,true,undefined,2],[5,true,false,2],[1,false,false,2],
              [5,false,false,5],[2,false,true,1],[1,false,undefined,1]]) {
              const got=[];
              vm.runInNewContext(init+'applyMotion();walking=true;applyMotion();',
                {current:{motion},paused,walking:walk,model:{pose:m=>got.push(m)}});
              assert.deepEqual(got,[expected,1]);
            }
        """], check=True)
