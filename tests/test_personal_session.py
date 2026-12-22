"""Continuity of a private fitting across shop and runway navigation."""
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class FittingSessionTests(unittest.TestCase):
    def test_focus_and_one_shot_shop_return(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const src=fs.readFileSync('static/personal-session.js').toString('base64');
            const {remember,resume}=await import('data:text/javascript;base64,'+src);
            const data=new Map();
            globalThis.sessionStorage={
              getItem:k=>data.get(k)??null,
              setItem:(k,v)=>data.set(k,v),
              removeItem:k=>data.delete(k)
            };
            const a='a'.repeat(64),b='b'.repeat(64),c='c'.repeat(64);
            const pair={id:a,partner:b,name:'secret',fit:{top:'private'}};
            const trip={hash:'#piece=sweater&runway=1',rotation:1.2,back:'#world-room',walk:true};
            remember('51',pair,1,{...trip,balance:900,fit:{top:'hidden'}});
            assert(!/secret|fit|balance|hidden|private/.test([...data.values()][0]));
            assert.deepEqual(resume('52',pair,true),{});
            assert.deepEqual(resume('51',pair,true),{actor:1,...trip});
            assert.deepEqual(resume('51',pair,true),{actor:1});
            const room={frame:1,light:2,angle:-28};
            remember('51',pair,1,{...trip,room:{...room,extra:'discard'}});
            assert.deepEqual(resume('51',pair,true),{actor:1,...trip,room});
            remember('51',pair,1,{...trip,room:{...room,light:3}});
            assert.deepEqual(resume('51',pair,true),{actor:1,...trip});
            assert.deepEqual(resume('51',{id:b,partner:a},true),{actor:0});
            assert.deepEqual(resume('51',{id:b,partner:c},true),{});
            remember('51',pair,0,{...trip,hash:'#outfit=6',back:'#studio'});
            assert.equal(resume('51',pair,true).hash,'#outfit=6');
            remember('51',pair,1,trip);
            assert.deepEqual(resume('51',pair,false),{actor:1});
            assert.deepEqual(resume('51',pair,true),{actor:1});
            remember('51',pair,1,{...trip,hash:'#piece=x&runway=7',rotation:Infinity,back:'//elsewhere'});
            const invalid=resume('51',pair,true);
            assert(!invalid.hash&&!invalid.back&&invalid.rotation===undefined);
            remember('51',pair,0,trip);
            const time=Date.now();
            Date.now=()=>time+31*60*1000;
            assert.deepEqual(resume('51',pair,true),{});
            const solo={id:b};
            remember('51',solo,0,trip);
            assert.deepEqual(resume('51',solo,true),{actor:0,...trip});
            sessionStorage.getItem=()=>'{';
            assert.deepEqual(resume('51',solo,true),{});
            Object.defineProperty(globalThis,'sessionStorage',{get(){throw Error('private mode')}});
            remember('51',pair,0,trip);
            assert.deepEqual(resume('51',pair,true),{});
        """], check=True)

    def test_mission_links_preserve_item_variant_and_skip_guest_bag(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import vm from 'node:vm';
            const src=fs.readFileSync('static/clear-nav.js','utf8');
            function route(hash) {
              let result=null;
              const claim={action:'https://example.org/missions/first_post/claim'};
              const main={
                classList:{add(){}},
                querySelector(s){return s==='h1'?{after:a=>result=a.href}:null;},
                querySelectorAll(){return [claim];}
              };
              const document=Object.assign(new EventTarget(),{
                documentElement:{lang:'uk'},createElement:()=>({}),
                querySelector:s=>s==='main.container'?main:null
              });
              vm.runInNewContext(src,{document,location:{pathname:'/missions',hash},URL});
              if(result)assert.equal(claim.action,'/missions/first_post/claim'+hash);
              return result;
            }
            assert.equal(route('#shop=boots&look=2'),'/shop?piece=boots&look=2');
            assert.equal(route('#piece=sweater&runway=6'),'/me?tab=wardrobe&piece=sweater&runway=6');
            assert.equal(route('#outfit=1'),'/me?tab=wardrobe&runway=1');
            assert.equal(route('#bag=5'),'/shop/runway?look=5#resume');
            for(const invalid of ['#bag=7','#shop=//example.org','#shop=x&look=1&buy=1',
                                  '#piece=sweater&runway=0','#outfit=6#bag',''])
              assert.equal(route(invalid),null);
        """], check=True)
