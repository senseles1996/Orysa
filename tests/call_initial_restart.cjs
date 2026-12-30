// Drive the production poll/restart functions with a deterministic clock.
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const source = readFileSync(join(__dirname, "../static/calls.js"), "utf8");
function section(first, next) {
  const start = source.indexOf(first);
  const end = source.indexOf(next, start);
  assert.ok(start >= 0 && end > start);
  return source.slice(start, end);
}
const functions = section("async function restartIce(", "var lastRemoteOffer") +
  section("function watchCall(", "function begin(isCaller");
async function scenario(error, outcome) {
  const attempts = [], sent = [], events = {};
  let now = 0;
  const listeners = {addEventListener(name, fn) { events[name] = fn; }};
  const peer = {
    signalingState: "stable", connectionState: "connecting",
    async createOffer(options) {
      if (options?.iceRestart) {
        attempts.push(now);
        if (attempts.length === 1 || outcome === "persistent") throw {name: error};
      }
      return {toJSON: () => ({type: "offer"})};
    },
    async setLocalDescription(desc) { this.localDescription = desc; }
  };
  const noop = () => {};
  const context = {
    pc: peer, callId: 10, generation: 1, connectTimer: 77, disconnectTimer: null,
    makingRestart: false, wasConnected: false, restartAt: 0, restartRetried: false,
    readCall: async () => ({status: "accepted"}), startConnectDeadline: noop,
    document: listeners, window: listeners, startPolling: noop, holdAndroidCall: noop,
    Date: {now: () => now}, signal: kind => sent.push(kind), say: noop, T: {},
    setInterval: noop, AbortController, checkMic: noop
  };
  const check = vm.runInNewContext(functions + "\nwatchCall(1, true)", context);
  async function poll(time) {
    now = time;
    check();
    await new Promise(resolve => setImmediate(resolve));
  }
  await poll(0);
  peer.remoteDescription = {};
  await poll(100);
  await poll(10100);
  if (outcome === "cancel") context.generation++;
  if (outcome === "recovered") {
    context.wasConnected = true;
    context.connectTimer = null;
    peer.connectionState = "connected";
  }
  await poll(10200);
  await poll(11600);
  await poll(13100);
  assert.deepEqual(attempts, ["success", "persistent"].includes(outcome) ? [10100, 11600] : [10100]);
  assert.equal(sent.length, outcome === "success" ? 2 : 1);
  assert.equal(context.connectTimer, outcome === "recovered" ? null : 77);
}
(async () => {
  for (const outcome of ["success", "persistent", "cancel", "recovered"])
    await scenario("OperationError", outcome);
  await scenario("InvalidStateError", "fatal");
  console.log("5 initial ICE restart scenarios passed");
})().catch(error => {console.error(error); process.exitCode = 1;});
