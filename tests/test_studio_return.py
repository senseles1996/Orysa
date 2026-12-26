"""Exercise the real studio loader with a delayed personal panel import."""
from pathlib import Path
import shutil
import subprocess
import unittest


class StudioReturnTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_private_selection_survives_hidden_startup(self):
        js = (Path(__file__).resolve().parents[1] / "static/model-studio.js").read_text()
        opening = js[js.index("  async function openMine()"):js.index("  if(mine)mine.onclick")]
        opening = opening.replace("import(versioned('/static/personal-studio.js'))", "pending")
        start = js[js.rindex("  build();compose();\n"):js.index("\n  }\n  const profile=document.getElementById")]
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            const tick=()=>new Promise(resolve=>setImmediate(resolve));
            async function check(cancel,late=false) {
                const editor=Object.assign(new EventTarget(),{
                    querySelector:()=>({}),classList:{add(){}},hidden:false});
                const mine={},location={hash:'#studio'},ownerKey='1',look=0,state={},openOnLoad=false;
                const build=()=>{},compose=()=>{},showProfile=()=>{},t=x=>x,icon=()=>{};
                let collection={active:{id:'first'}},busy=false,capture=null,privateMode=false;
                let shelf,previous,draft={},paused=false,loaded=false,disposed=false,resolvePanel;
                const pending=new Promise(resolve=>{resolvePanel=resolve});
                let current=collection, finishRead;
                const pendingCollection=new Promise(resolve=>{finishRead=resolve});
                if(late)collection=null;
                const localStore=async()=>({listAvatars:()=>current});
                const renders=[];
                const load=()=>renders.push(draft.id || 'catalog');
        """ + opening + start + """
                if(late){
                    assert.deepEqual(renders,['catalog']);
                    if(cancel)editor.dispatchEvent(new Event('pointerdown'));
                    resolvePanel({personalPanel:({choose})=>({open:data=>choose(data.active.id)})});
                    finishRead(current);
                    await tick();
                    assert.deepEqual(renders,cancel?['catalog']:['catalog','first']);
                    return;
                }
                editor.hidden=true;
                resolvePanel({personalPanel:({choose})=>({open:data=>choose(data.active.id)})});
                await tick();
                assert.deepEqual(renders,[]);
                current={active:{id:'updated'}};
                disposed=cancel;
                editor.hidden=false;
                editor.dispatchEvent(new Event('studioshown'));
                await tick();
                for(let i=0;i<20;i++)editor.dispatchEvent(new Event('studioshown'));
                await tick();
                assert.deepEqual(renders,cancel?[]:['updated']);
                assert.equal(mine.disabled,false);
            }
            await check(false);
            await check(true);
            await check(false,true);
            await check(true,true);
        """], check=True, timeout=10)
