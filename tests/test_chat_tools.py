import shutil
import subprocess
import unittest


class ChatToolsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_search_filters_and_voice_controls(self):
        subprocess.run(["node", "-e", r"""
          const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
          const src=fs.readFileSync('static/clear-chat.js','utf8');
          function control() {
            return {addEventListener(k,fn){this[k]=fn}, setAttribute(k,v){this[k]=v},value:'',
                    append(){},prepend(){},after(){},cloneNode:control,querySelector:()=>null};
          }
          const empty={getAttribute:()=>'status',textContent:'empty'};
          let search,missed=false,observe;
          const filters={...control(),nextElementSibling:empty,before(x){search=x},
            querySelectorAll:()=>[control(),{getAttribute:()=>String(missed)}]};
          const rows=['Анна','Іван'].map((textContent,i)=>({
            dataset:{at:'2026-12-30T10:00:00Z'},querySelectorAll:()=>[],
            querySelector:()=>({...control(),textContent,pathname:'/profile/user'+i}),
            classList:{contains:()=>i===1}
          }));
          const history={...control(),closest:()=>({querySelector:control}),querySelector:()=>filters,querySelectorAll:()=>rows};
          function note(){
            return {...control(),playbackRate:1,paused:true,pause(){this.paused=true},
              parentElement:{classList:{add(){}},append(x){this.speed=x}}};
          }
          const notes=[note()],chat={querySelectorAll:()=>notes};
          const document={documentElement:{lang:'uk'},createElement:control,
            querySelector:s=>s.includes('personal-history')?history:s==='main .conversation'?chat:null};
          vm.runInNewContext(src,{document,window:control(),MutationObserver:class{
            constructor(fn){observe=fn} observe(){}
          }});
          search.value=' АННА '; search.input();
          assert.deepEqual(rows.map(r=>r.hidden),[false,true]);
          missed=true; filters.click();assert.equal(empty.hidden,false);
          search.value='@USER1';search.input();assert.equal(empty.hidden,true);
          search.value='';search.input();assert.deepEqual(rows.map(r=>r.hidden),[true,false]);
          missed=false;filters.click();assert.equal(rows[0].hidden,false);
          const a=notes[0],b=note();notes.push(b);
          const row={nodeType:1,matches:()=>false,querySelectorAll:()=>[b]};
          observe([{addedNodes:[row]}]);
          for(const rate of [1.25,1.5,2,1]){
            b.parentElement.speed.click();assert.equal(b.playbackRate,rate);
          }
          a.paused=b.paused=false;b.play();assert(a.paused);assert(!b.paused);
          a.play();assert(!b.paused);
        """], check=True)
