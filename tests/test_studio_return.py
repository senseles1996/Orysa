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
        start = js[js.index("  build();compose();\n  if(mine &&"):js.index("\n  }\n  const profile=document.getElementById")]
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            const tick=()=>new Promise(resolve=>setImmediate(resolve));
            async function check(cancel) {
                const editor=Object.assign(new EventTarget(),{
                    querySelector:()=>({}),classList:{add(){}},hidden:false});
                const mine={},location={hash:'#studio'},ownerKey='1',look=0,state={},openOnLoad=false;
                const build=()=>{},compose=()=>{},showProfile=()=>{},t=x=>x,icon=()=>{};
                let collection={active:{id:'first'}},busy=false,capture=null,privateMode=false;
                let shelf,previous,draft={},paused=false,loaded=false,disposed=false,resolvePanel;
                const pending=new Promise(resolve=>{resolvePanel=resolve});
                let current=collection;
                const localStore=async()=>({listAvatars:()=>current});
                const renders=[];
                const load=()=>renders.push(draft.id || 'catalog');
        """ + opening + start + """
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
        """], check=True, timeout=10)
