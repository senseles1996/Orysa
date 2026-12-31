// Run the shipped IIFE against a deterministic clock and observer deliveries.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const source = readFileSync(join(__dirname, "../static/feed-views.js"), "utf8");

function card(id, kind = "post") {
  return {id:kind+"-"+id, dataset:{feedView:id.toString(16).padStart(32,"0")},
    isConnected:true, matches:selector=>selector.includes("."+kind+"[data-feed-view]")};
}
function page(initial, token = "csrf") {
  const events = {}, requests = [], watched = new Map(), timers = new Map();
  let now = 0, serial = 0, mutate, resize;
  const on = (name, fn, {signal} = {}) => {
    events[name] = fn;
    signal?.addEventListener("abort", () => { if (events[name] === fn) delete events[name]; });
  };
  const attributes = new Map();
  const root = {
    hasAttribute:name=>attributes.has(name),
    setAttribute:(name,value)=>attributes.set(name,value),
    querySelectorAll:selector=>initial.filter(c=>c.isConnected && c.matches(selector))
  };
  const document = {visibilityState:"visible", addEventListener:on,
    querySelector:q=>q==="main" ? root : q==='meta[name="csrf-token"]' ? {content:token} : null};
  class IntersectionObserver {
    constructor(fn, {threshold}) { this.deliver = fn; this.threshold = threshold; this.records = []; }
    observe(c) { watched.set(c, this); }
    unobserve(c) { if (watched.get(c) === this) watched.delete(c); }
    disconnect() { for (const c of watched.keys()) this.unobserve(c); }
    takeRecords() { return this.records.splice(0); }
  }
  class MutationObserver {
    constructor(fn) { this.fn = fn; }
    observe() { mutate = this.fn; }
    disconnect() { mutate = null; }
  }
  class ResizeObserver {
    constructor(fn) { resize = fn; }
    observe() {}
    unobserve() {}
    disconnect() { resize = null; }
  }
  const window = {innerHeight:600, addEventListener:on, IntersectionObserver, ResizeObserver};
  const mount = () => vm.runInNewContext(source, {
    window, document, AbortController, IntersectionObserver, MutationObserver, ResizeObserver,
    setTimeout(fn, delay) { timers.set(++serial, {time:now+delay, fn}); return serial; },
    clearTimeout(id) { timers.delete(id); },
    fetch(path, options) {
      assert.equal(path, "/feed/views");
      assert.equal(options.method, "POST");
      assert.equal(options.keepalive, true);
      assert.equal(options.headers["X-CSRF-Token"], token);
      assert.equal(options.headers["Content-Type"], "application/json");
      requests.push(JSON.parse(options.body).views);
      return Promise.resolve({ok:true});
    }
  });
  mount();
  return {
    watched, requests, events, mount,
    tick(ms) {
      const end = now + ms;
      while (true) {
        const next = [...timers].sort((a,b)=>a[1].time-b[1].time)[0];
        if (!next || next[1].time > end) break;
        timers.delete(next[0]);
        now = next[1].time;
        next[1].fn();
      }
      now = end;
    },
    show(c, ratio, height = 400, queued = false) {
      const io = watched.get(c);
      assert.ok(io, c.id + " should be observed");
      const entry = {target:c, boundingClientRect:{height,width:320},
        intersectionRatio:ratio, isIntersecting:ratio>0};
      if (queued) io.records.push(entry);
      else io.deliver([entry], io);
    },
    resize(c, height) { resize([{target:c, borderBoxSize:[{blockSize:height}]}]); },
    change(addedNodes, removedNodes = []) { mutate([{addedNodes,removedNodes}]); },
    visibility(value) { document.visibilityState = value; events.visibilitychange(); }
  };
}

{
  const a = card(1), b = card(2,"slide"), dup = card(1,"slide");
  const p = page([a,b,dup]);
  p.show(a,.5); p.tick(999); p.show(a,.49); p.tick(1500);
  p.show(a,1); p.tick(950); p.show(a,.2,400,true); p.tick(500);
  assert.equal(p.requests.length,0);
  p.show(a,.5); p.show(b,.7); p.show(dup,1);
  p.tick(999); assert.ok(p.watched.has(a));
  p.tick(1); assert.equal(p.watched.size,0);
  p.tick(249); assert.equal(p.requests.length,0);
  p.tick(251);
  assert.deepEqual(p.requests,[[{id:1,receipt:a.dataset.feedView},{id:2,receipt:b.dataset.feedView}]]);
  p.change([a,dup]); assert.equal(p.watched.size,0);
}
{
  const a = card(3), b = card(4);
  const p = page([a,b]);
  p.show(a,1); p.tick(800); p.visibility("hidden"); p.tick(2000);
  assert.equal(p.watched.size,0);
  p.visibility("visible"); p.show(a,1); p.tick(300);
  p.events.pagehide(); p.visibility("visible"); p.tick(2000);
  assert.equal(p.watched.size,0); assert.equal(p.requests.length,0);
  p.events.pageshow({persisted:true});
  p.show(a,1); p.tick(1000); p.show(b,1); p.tick(100);
  p.events.pagehide();
  assert.deepEqual(p.requests,[[{id:3,receipt:a.dataset.feedView}]]);
  p.events.pageshow({persisted:true}); p.tick(3000);
  assert.ok(!p.watched.has(a) && p.watched.has(b)); assert.equal(p.requests.length,1);
}
{
  const a = card(5), invalid = card(6);
  invalid.dataset.feedView = "bad";
  assert.equal(page([a],"").watched.size,0);
  const p = page([invalid,card(0),card(7,"other")]);
  assert.equal(p.watched.size,0);
  const tree = {childElementCount:1, querySelectorAll:()=>[a]};
  p.change([tree]); p.show(a,1); p.tick(900);
  a.isConnected = false; p.change([], [tree]); p.tick(2000);
  assert.equal(p.requests.length,0); assert.equal(p.watched.size,0);
  a.isConnected = true; p.change([a]);
  p.show(a,.24,1200); assert.equal(p.watched.get(a).threshold,.25);
  p.tick(1500); assert.equal(p.requests.length,0);
  p.show(a,.25,1200); p.tick(800);
  p.resize(a,800); assert.equal(p.watched.get(a).threshold,.375);
  p.show(a,.3,800); p.tick(1500); assert.equal(p.requests.length,0);
  p.show(a,.375,800); p.tick(1000); p.visibility("hidden");
  assert.deepEqual(p.requests,[[{id:5,receipt:a.dataset.feedView}]]);
}
{
  const a = card(8), b = card(9);
  const p = page([a,b]);
  p.show(a,1); p.tick(800);
  const observer = p.watched.get(a);
  p.mount();
  assert.equal(p.watched.get(a),observer);
  p.show(b,1); p.tick(200);
  p.events["orysa:depart"]();
  assert.equal(p.watched.size,0);
  assert.equal(p.events.visibilitychange,undefined);
  assert.equal(p.events.pageshow,undefined);
  p.tick(2000);
  assert.deepEqual(p.requests,[[{id:8,receipt:a.dataset.feedView}]]);
}
{
  const cards = Array.from({length:103},(_,i)=>card(i+1));
  const p = page(cards);
  for (const c of cards) p.show(c,1);
  p.tick(1500);
  assert.deepEqual(p.requests.map(r=>r.length),[50,50,3]);
  assert.equal(new Set(p.requests.flat().map(view=>view.id)).size,103);
}
console.log("Feed views passed: continuous exposure, batching, deduplication, visibility, BFCache, DOM and tall cards");
