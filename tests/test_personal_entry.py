"""Private collection entry must preserve only the allowlisted login route."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalEntryTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_private_entry(self):
        subprocess.run(['node', '--input-type=module', '-e', r"""
            import assert from 'node:assert/strict';
            import {readFileSync} from 'node:fs';
            import {runInNewContext} from 'node:vm';
            const studio=readFileSync('static/model-studio.js','utf8');
            const app=readFileSync('static/app.js','utf8');
            const route=app.slice(app.indexOf('// Fixed destinations only.'),app.indexOf('// The four campaign'));
            function visit(pathname, hash, signedIn=false) {
              const form={before(node){this.note=node;}},link={},target={dataset:{},replaceChildren(node){this.note=node;}};
              const document={
                documentElement:{lang:'uk'},
                getElementById:id=>id==='portrait-editor'?target:null,
                createElement:()=>({append(){}}),
                querySelectorAll:()=>[link],
                querySelector:s=>s.startsWith('meta[')?(signedIn?{content:'token'}:null):form
              };
              const location={pathname,hash,replace(url){this.redirect=url;}};
              runInNewContext(pathname==='/model'?studio:route,{document,location,matchMedia:()=>({})});
              return {form,link,target,redirect:location.redirect};
            }
            assert.equal(visit('/model','#mine').redirect,'/login#mine');
            const blocked=visit('/model','#mine',true);
            assert.equal(blocked.redirect,undefined);
            assert.match(blocked.target.note.textContent,/18/);
            for(const path of ['/login','/register']){
              const {form,link}=visit(path,'#mine');
              assert.equal(form.action,path+'#mine');
              assert.equal(link.hash,'#mine');
              assert.match(form.note.textContent,/Мої 3D/);
            }
            assert.equal(visit('/welcome','#mine').form.action,'/welcome/finish#mine');
            assert.equal(visit('/','#mine',true).redirect,'/model#mine');
            assert.equal(visit('/','#model',true).redirect,'/model#draft');
            assert.equal(visit('/','#mine').redirect,undefined);
            assert.equal(visit('/','#mine/other',true).redirect,undefined);
        """], cwd=Path(__file__).resolve().parent.parent, check=True, timeout=15)
