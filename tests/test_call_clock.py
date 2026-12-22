import shutil
import subprocess
import unittest


class CallClockTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_connected_time_only(self):
        subprocess.run(["node", "-e", r"""
          const assert=require('node:assert/strict'), vm=require('node:vm');
          const src=require('fs').readFileSync('static/calls.js','utf8');
          let now=0, node, count=0, tick;
          const ctx={performance:{now:()=>now},document:{createElement:()=>({setAttribute(){}})},
            statusEl:{after(el){node=el;count++}},
            setInterval(fn){assert.equal(tick,undefined);tick=fn;return 1},
            clearInterval(){tick=undefined}};
          vm.runInNewContext(src.slice(src.indexOf('var clock,'),src.indexOf('function say(')),ctx);
          const update=ctx.updateClock;
          update(false); assert.equal(count,0);
          now=8000;update(true);assert.equal(node.textContent,'00:00');
          now+=61000;tick();assert.equal(node.textContent,'01:01');
          update(true);update(false);assert(node.hidden);assert.equal(tick,undefined);
          now+=90000;update(true);assert.equal(node.textContent,'01:01');
          now+=3600000;tick();assert.equal(node.textContent,'1:01:01');
          update(false,true);assert.equal(tick,undefined);
          update(true);assert.equal(node.textContent,'00:00');assert.equal(count,1);
        """], check=True)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_leave_while_answer_is_pending(self):
        subprocess.run(["node", "-e", r"""
          const assert=require('node:assert/strict'),vm=require('node:vm');
          const src=require('fs').readFileSync('static/calls.js','utf8');
          const answer=src.slice(src.indexOf('function answerIncoming('),
                                 src.indexOf('  if (incoming &&'));
          const hide=src.slice(src.lastIndexOf('window.addEventListener("pagehide"'),
                               src.indexOf('function setupConversation()'));
          async function run(action,success,leave) {
            let resolve,events=[],pagehide;
            const ctx={ringing:true,accept:{},acceptVoice:{},decline:{},generation:0,busy:false,
              callId:9,accepting:false,uk:false,AbortController,setTimeout,clearTimeout,
              pauseIncoming(){},say(){},setBusy(v){ctx.busy=v},T:{},
              api:()=>new Promise(done=>resolve=done),
              clearIncoming(){ctx.ringing=false},finishIncoming(){events.push('finish')},
              begin(){events.push('media')},readIncoming(){events.push('read')},
              endCall(notify){events.push(notify?'end':'stop')},
              window:{addEventListener(_,fn){pagehide=fn}},
              navigator:{sendBeacon(){events.push('beacon')}},Blob,csrf:''};
            vm.runInNewContext(answer+hide,ctx);
            ctx.answerIncoming(action);
            assert(ctx.accept.disabled && ctx.acceptVoice.disabled && ctx.decline.disabled);
            if(leave)pagehide();
            assert.deepEqual(events,[]);
            resolve({ok:success,id:9,status:'accepted'});
            await new Promise(done=>setImmediate(done));
            if(!leave)pagehide();
            return events;
          }
          (async()=>{
            assert.deepEqual(await run('accept',true,true),['end']);
            assert.deepEqual(await run('accept',false,true),['read']);
            assert.deepEqual(await run('decline',true,true),['finish']);
            assert.deepEqual(await run('accept',true,false),['media','beacon','stop']);
          })().catch(e=>{console.error(e);process.exitCode=1});
        """], check=True)
