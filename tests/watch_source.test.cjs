// Offline regression tests: the real provider is never requested.
const assert = require("node:assert/strict");
const {test} = require("node:test");
const listeners = new Set();
global.window = {
  addEventListener(type, fn) { if(type==="message") listeners.add(fn); },
  removeEventListener(type, fn) { if(type==="message") listeners.delete(fn); }
};
global.document = {
  createElement() {
    const sent = [];
    return {
      sent, contentWindow:{postMessage(data,origin){sent.push({data,origin});}},
      addEventListener(){}, remove(){this.removed=true;}
    };
  }
};
require("../static/together-video.js");
const {source,linked}=window.OrysaVideo;

test("one classifier accepts ordinary public links and rejects dangerous ones",()=>{
  const cases=[
    ["https://youtu.be/Xz_18-04ax9?t=30","youtube"],
    ["https://www.youtube.com/shorts/Xz_18-04ax9?si=private","youtube"],
    ["https://www.tiktok.com/@creator/video/1234567890123456789?is_from_webapp=1","tiktok"],
    ["https://vimeo.com/123456789?share=copy","vimeo"],
    ["https://www.instagram.com/reel/AbC123/?igsh=share","external"],
    ["https://vm.tiktok.com/abcd/","external"],
    ["https://media.example.com/live/index.m3u8?quality=720","file"],
    ["https://cdn.example.org/play?id=42&download=1","candidate"],
    ["https://media.example.com/video.mp4?signature=1",null],
    ["https://evil.com@media.example.org/video",null],
    ["https://media.example.org/%2e%2e/video",null],
    ["https://127.0.0.1/video",null],
    ["https://media.example.org/view#access_token=secret",null],
  ];
  for(const [url,kind] of cases) assert.equal(source(url)?.kind??null,kind,url);
  assert.equal(source(cases[0][0]).start,30000);
});

for (const [src,origin,ready,method] of [
  ["https://www.tiktok.com/@creator/video/1234567890123456789","https://www.tiktok.com",
   {"x-tiktok-player":true,type:"onPlayerReady"},"seekTo"],
  ["https://vimeo.com/123456789","https://player.vimeo.com", {event:"ready"},"setCurrentTime"],
]) test(origin+" bridge queues until ready and checks exact window and origin",()=>{
  const status=[],mount={replaceChildren(frame){this.frame=frame;}};
  const player=linked(mount,{src},0,{canPlay:()=>true,onStatus:s=>status.push(s),onControl(){}});
  const f=mount.frame;
  player.play(3500);
  assert.equal(f.sent.length,0);
  const emit=(e)=>{for(const listener of listeners) listener(e);};
  emit({origin:"https://evil.example",source:f.contentWindow,data:ready});
  emit({origin,source:{},data:ready});
  assert.equal(f.sent.length,0);
  emit({origin,source:f.contentWindow,data:ready});
  assert.ok(f.sent.some(x=>(x.data.method||x.data.type)===method&&x.data.value===3.5));
  assert.ok(f.sent.some(x=>(x.data.method||x.data.type)==="play"));
  assert.ok(f.sent.every(x=>x.origin===origin));
  player.pause(4100);
  assert.ok(f.sent.some(x=>(x.data.method||x.data.type)==="pause"));
  player.destroy();
  assert.equal(listeners.size,0);
  assert.equal(f.removed,true);
});

test("fallback does not mount any external document",async()=>{
  const mount={replaceChildren(...nodes){this.nodes=nodes;}};
  const status=[];
  const player=linked(mount,{src:"https://www.instagram.com/reel/AbC123/"},0,
    {canPlay:()=>true,onStatus:s=>status.push(s),onControl(){}});
  await new Promise(resolve=>setTimeout(resolve,5));
  assert.deepEqual(mount.nodes,[]);
  assert.deepEqual(status,["external"]);
  player.destroy();
});

test("shared captions, HTTPS upgrades and Unicode filenames",()=>{
  const {pasted}=window.OrysaVideo;
  assert.equal(pasted("Дивись https://vm.tiktok.com/abc/ 👀").kind,"external");
  assert.equal(pasted("youtu.be/Xz_18-04ax9?t=15").start,15000);
  assert.equal(pasted("http://media.example.com/Кіт.mp4").url,"https://media.example.com/%D0%9A%D1%96%D1%82.mp4");
  for(const raw of ["https://one.com https://two.com","javascript:https://example.com","http://localhost/a","https://example.com/?token=x"])
    assert.equal(pasted(raw),null);
});
