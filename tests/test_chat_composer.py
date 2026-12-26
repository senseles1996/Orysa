import shutil
import subprocess
import unittest


class ChatComposerTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_keyboard_draft_and_recording(self):
        subprocess.run(["node", "-e", r"""
          const assert=require('node:assert/strict'),vm=require('node:vm');
          const src=require('fs').readFileSync('static/app.js','utf8');
          const init=src.slice(src.indexOf('function setupMessageComposer'),
                               src.indexOf("document.querySelectorAll('main > form.message-form"));
          const events={}, touch={matches:false}, send={getAttribute:()=>null};
          let count=0;
          const form={requestSubmit(s){assert.equal(s,send);count++},querySelector:()=>send};
          const field={style:{},form,scrollHeight:92,addEventListener(k,fn){events[k]=fn},
            setAttribute(k,v){this[k]=v}};
          const original={form,attributes:[{name:'maxlength',value:'500'},{name:'type',value:'text'}],
            value:'Привіт',replaceWith(x){assert.equal(x,field)}};
          vm.runInNewContext(init+'setupMessageComposer(original)',{original,matchMedia:()=>touch,
            document:{createElement:()=>field},window:{addEventListener(){}},requestAnimationFrame:f=>f()});
          assert.equal(field.value,'Привіт');assert.equal(field.maxlength,'500');
          assert.equal(field.style.height,'92px');
          const enter=opts=>events.keydown({key:'Enter',preventDefault(){},...opts});
          enter({shiftKey:true});enter({isComposing:true});enter({repeat:true});
          assert.equal(count,0);enter();assert.equal(count,1);
          touch.matches=true;enter();assert.equal(count,1);enter({ctrlKey:true});assert.equal(count,2);
          send.disabled=true;enter({ctrlKey:true});assert.equal(count,2);
          field.value='';field.scrollHeight=44;events.composerresize();
          assert.equal(field.style.height,'44px');
          const clock=src.slice(src.indexOf('var voiceClock'),src.indexOf('function resetRecording'));
          let tick,now=0,shown,progress;
          const ctx={form:{style:{setProperty(key,value){
              assert.equal(key,'--voice-progress'); progress=value;
            }}},button:{toggleAttribute(){},after(el){shown=el}},
            document:{createElement:()=>({setAttribute(){}})},startedAt:0,
            Date:{now:()=>now},setInterval(fn){tick=fn},clearInterval(){tick=null}};
          vm.runInNewContext(clock,ctx);
          ctx.recordingTime(true);assert.equal(progress,'0%');
          now=60000;tick();assert.equal(progress,'50%');
          now=67000;tick();assert.equal(shown.textContent,'1:07 / 2:00');
          now=121000;tick();assert.equal(shown.textContent,'2:00 / 2:00');assert.equal(progress,'100%');
          ctx.recordingTime(false);assert(shown.hidden);assert.equal(tick,null);
        """], check=True)
