// Original 64-bar scores. Both listeners synthesize the same notes locally.
// Timing is always derived from the room clock, including when joining mid-note.
(() => {
  "use strict";
  const bpm = {dusk: 80, bloom: 112, tide: 68};
  const tau = Math.PI * 2;
  const seconds = ms => Number.isFinite(ms) ? Math.max(ms, 0) / 1000 : 0;
  const pitch = semitones => 2 ** (semitones / 12);

  function score(id) {
    const beat = 60 / bpm[id];
    const notes = [];
    const dusk = id === "dusk", bloom = id === "bloom";
    // Bass, then a closely voiced right hand. Each line resolves to the next.
    const chords = dusk ? [
      [38,53,57,60,64], [31,53,57,59,64], [36,52,55,59,62], [33,52,55,60,64],
      [29,52,57,60,67], [28,50,55,59,64], [38,53,57,60,64], [31,53,57,59,62]
    ] : bloom ? [
      [42,57,61,64,68], [38,54,57,61,64], [33,52,57,59,61], [40,56,59,64,66],
      [42,57,61,64,68], [38,54,57,61,64], [33,52,57,61,64], [40,56,59,64,68]
    ] : [
      [38,54,57,61,64], [33,52,57,61,64], [35,54,57,62,66], [31,50,57,59,62],
      [38,54,57,62,64], [40,55,59,62,66], [31,55,59,62,69], [33,52,57,62,64]
    ];
    const hook = dusk ? [
      [76,72,69], [71,74,69], [67,71,74], [76,72,69],
      [72,76,79], [76,74,71], [69,72,76], [74,71,67]
    ] : bloom ? [
      [73,76,81], [81,78,76], [76,73,71], [71,68,71],
      [73,76,81], [83,81,78], [76,73,76], [71,76,68]
    ] : [
      [69,76,73], [71,69,64], [73,74,78], [74,71,69],
      [66,69,76], [71,74,78], [81,79,74], [76,74,69]
    ];
    for (let bar = 0; bar < 64; bar++) {
      const section = bar >> 3, i = bar % 8;
      const lift = section === 3 || section === 6;
      const bridge = section === 4;
      const outro = section === 7;
      const intro = section === 0;
      const line = (i + (bridge ? (bloom ? 2 : 4) : 0)) % 8;
      const [bass, ...keys] = chords[line];
      const [a,b,c] = hook[line];
      // Duration and offset in beats. The pan index selects one of five buses.
      function add(at, voice, midi, length, gain, pan=0) {
        notes.push({time:(bar*4+at)*beat, voice, midi, length:length*beat, gain, pan});
      }
      function pad(volume) {
        keys.forEach((n,k) => add(k*.029,"pad",n,4.12,volume,[1,-2,2,-1][k]));
      }
      if (id === "tide") {
        if (i%2 === 0) add(0,"swell",0,7.98,.13,i%4 ? 2 : -2);
        if (!intro || i > 1) pad(bridge ? .05 : .063);
        add(0,"bass",bass,3.65,.12);
        const pattern = i%2 ? [0,2,1,3,1,2] : [0,1,3,2,1,3];
        pattern.forEach((k,j) => {
          if ((intro || outro) && j > 3 || bridge && j%2) return;
          add([.02,.54,1,1.53,2.52,3.48][j],"string",keys[k],2,j ? .095 : .14,j%2 ? -1 : 1);
        });
        if (lift || section===2 || (i%2 && !intro && !outro)) {
          add(.51,"bell",a,3,.077,-1);
          add(1.99,"bell",b,2,.07,1);
          if (lift || i%2) add(2.96,"bell",c,2,.054);
        }
        continue;
      }
      const drums = !bridge && (!intro || i>=4) && (!outro || i<4);
      const fill = drums && i===7;
      if (dusk) {
        const stabs = i%2 ? [[0,1.32],[1.64,.67],[3.05,.8]] : [[0,2.15],[2.63,1.15]];
        if (bridge || intro && i<2) stabs.splice(0,stabs.length,[0,3.65]);
        for (const [at, length] of stabs) keys.forEach((n,k) => {
          add(at+k*.018,"piano",n,length,at ? .099 : .127,k<2 ? -1 : 1);
        });
        if (lift || bridge) pad(.037);
        if (!intro || i>=2) {
          add(0,"bass",bass,1.95,.24);
          add(2.59,"bass",bass+(i%2 ? 7 : 12),.78,.18);
          if (drums && i%2) add(3.59,"bass",chords[(line+1)%8][0]-1,.37,.14);
        }
        if (!intro && !outro && (i%2===0 || section>1)) {
          add(i%2 ? .6 : .04,"bell",a,1.14,.13);
          add(1.6,"bell",b,.86,.122,1);
          add(2.6,"bell",c,1.17,.11,-1);
          if (lift || i===7) add(3.6,"bell",b,.37,.065,1);
        }
        if (drums) {
          for (const at of i%2 ? [0,1.6,2.59] : [0,2.02]) add(at,"kick",0,.64,.34);
          for (const at of [1.03,3.04]) add(at,"rim",0,.47,.17);
          if (fill) add(3.62,"rim",0,.3,.09,-1);
        }
      } else {
        if (intro || bridge || outro || lift) pad(.048);
        if (!bridge) {
          for (let j=0; j<4; j++) {
            if (fill && j===3 || outro && i>3 && j%2) continue;
            if (!intro || i>=4) add(j,"bass",bass,.48,.195);
            if (drums) add(j+.5,"bass",bass+12,.4,.126);
            keys.forEach((n,k) => add(j+.49+k*.005,"keys",n,.41,.087,k%2 ? -1 : 1));
          }
        } else add(0,"bass",bass,3.65,.165);
        if (intro || lift || section===2 || bridge || outro) {
          const pattern = i%2 ? [2,1,3,1,2,0,1,0] : [0,1,2,3,1,2,3,2];
          pattern.forEach((k,j)=>{
            if (bridge && j%2 || outro && i>3 && j>2) return;
            add(j*.5,"bell",keys[k]+12,.51,.058,j%2 ? -2 : 2);
          });
        }
        if (!intro && !bridge && !outro) {
          add(0,"lead",a,i%2 ? 1.45 : .92,.144);
          if (!(i%2)) add(1,"lead",a,.43,.093);
          add(1.5,"lead",b,.96,.125);
          add(2.5,"lead",c,1.24,.139);
          if (lift) add(3.5,"lead",b,.44,.08);
        }
        if (drums) {
          for (const j of [0,1,2,3]) if (!fill || j!==3) add(j,"kick",0,.78,.39);
          for (const j of [1,3]) add(j+.013,"rim",0,.55,.18);
          if (fill) for (const at of [3.5,3.75]) add(at,"rim",0,.25,.119,1);
        }
      }
      if (drums) for (let j=0; j<4; j++) {
        add(j+(dusk ? .592 : .5),"hat",0,bloom ? .39 : .24,.098,j%2 ? -1 : 1);
        if (lift || j%2) add(j,"hat",0,.14,.049,1);
      }
    }
    return {notes:notes.sort((a,b)=>a.time-b.time), duration:256*beat, beat};
  }

  // Render each instrument once, not once per note. All variation is seeded.
  function instruments(ctx, id) {
    const buffers = {};
    let seed = 354239;
    function sample(name, midi, length, attack, render, rate=24000) {
      const buffer = ctx.createBuffer(1, Math.ceil(length*rate), rate);
      const samples = buffer.getChannelData(0);
      const omega = tau * 440 * pitch(midi-69);
      let low=0, slow=0;
      for (let i=0; i<samples.length; i++) {
        seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
        const t = i/rate, noise = seed/2147483648-1;
        low += .24*(noise-low);
        slow += .024*(noise-slow);
        const env = Math.min(1,t/attack,(length-t)/.04);
        samples[i] = render(t,t*omega,noise,low,slow)*env;
      }
      buffers[name] = {midi,buffer};
    }
    const sin=Math.sin, exp=Math.exp;
    sample("bass",36,7,.012,(t,x) =>
      (.8*sin(x)+.19*sin(2*x)+.045*sin(3*x))*exp(-t*.57));
    sample("pad",62,9,.72,(t,x) =>
      (.48*sin(x)+.32*sin(x*1.002)+.29*sin(x*.997)+.1*sin(2*x))*(1+.11*sin(3*t)));
    sample("bell",74,5,.008,(t,x) =>
      (sin(x+.27*sin(2*x)*exp(-6*t))*.83+.18*sin(2.008*x)*exp(-3*t)+.11*sin(3.99*x)*exp(-7*t))*exp(-1.55*t));
    if (id==="tide") {
      sample("string",58,4,.004,(t,x,n,l) =>
        (.68*sin(x)+.29*sin(2.002*x)*exp(-2.1*t)+.2*sin(3.005*x)*exp(-4*t)
         +.15*sin(5.014*x)*exp(-6*t)+.39*l*exp(-47*t))*exp(-1.45*t));
      sample("swell",0,8,.2,(t,x,n,l,s) =>
        (s*2.3+l*.23+n*.028)*sin(t*tau/16)**2*(1+.14*sin(3.7*t)),12000);
    } else {
      sample("kick",0,.54,.002,(t,x,n) =>
        .97*sin(tau*(51*t+3.7*(1-exp(-39*t))))*exp(-9*t)+n*.09*exp(-139*t));
      sample("rim",0,.36,.002,(t,x,n,l,s) =>
        .44*sin(tau*196*t)*exp(-32*t)+(l-s)*1.15*exp(-15*t)+(n-l)*.23*exp(-25*t));
      sample("hat",0,.26,.002,(t,x,n,l) => (n-l)*.8*exp(-25*t));
      if (id==="dusk") {
        sample("piano",59,5,.005,(t,x,n,l) =>
          (.71*sin(x+sin(2*x)*1.19*exp(-7*t))+.18*sin(x*1.003)+.21*sin(2*x)*exp(-t*2)
           +.22*l*exp(-70*t))*exp(-1.04*t)*(1+.075*sin(t*27)));
      } else {
        sample("keys",61,2,.023,(t,x) =>
          (.57*sin(x)+.31*sin(x*1.006)+.26*sin(2*x)+.18*sin(3*x)+.12*sin(4*x))*exp(-3*t));
        sample("lead",73,3,.038,(t,x) =>
          (.58*sin(x+.21*sin(t*32))+.29*sin(x*.996)+.16*sin(2.003*x)+.086*sin(3*x))*exp(-.58*t));
      }
    }
    return buffers;
  }

  function create(id) {
    if (!Object.hasOwn(bpm,id)) throw new RangeError("Unknown Orysa station");
    const {notes,duration,beat}=score(id);
    let ctx, bank, master, active, dead=false, volume=.72;
    function unlock() {
      try {
        if (dead) throw new Error("Music player closed");
        if (!ctx) {
          const Audio = window.AudioContext || window.webkitAudioContext;
          ctx = new Audio({latencyHint:"playback"});
          const limiter = ctx.createDynamicsCompressor();
          limiter.threshold.value=-10;
          limiter.knee.value=8;
          limiter.ratio.value=5;
          limiter.attack.value=.004;
          limiter.release.value=.17;
          master=ctx.createGain();
          master.gain.value=volume;
          limiter.connect(ctx.destination);
          master.connect(limiter);
        }
        // Safari requires resume in the gesture itself, before any async work.
        const ready=ctx.resume();
        if (!bank) bank=instruments(ctx,id);
        return ready;
      } catch (err) { return Promise.reject(err); }
    }
    function pause() {
      if (!active) return;
      const run=active, now=ctx.currentTime;
      active=null;
      run.stopBass?.();
      clearInterval(run.timer);
      run.bus.gain.cancelScheduledValues(now);
      run.bus.gain.setTargetAtTime(0,now,.007);
      for (const source of run.voices) source.stop(now+.045);
      // Also disconnect the delay tails, even if the device suspended audio.
      setTimeout(()=>run.bus.disconnect(),65);
    }
    function play(positionMs) {
      if (dead || !bank) return;
      pause();
      const start=ctx.currentTime+.045, elapsed=seconds(positionMs);
      const bus=ctx.createGain();
      bus.gain.value=0;
      bus.gain.setTargetAtTime(1,start,.016);
      bus.connect(master);
      // Keep the low end in the centre. Short stereo reflections on melodic voices only.
      const sends=[-.6,-.28,0,.28,.6].map(pan=>{
        const out=ctx.createStereoPanner();
        out.pan.value=pan;
        out.connect(bus);
        return out;
      });
      for (const [offset,amount,pan] of [[.75,.18,0],[1.5,.084,4]]) {
        const delay=ctx.createDelay(2), gain=ctx.createGain();
        delay.delayTime.value=beat*offset;
        gain.gain.value=amount;
        delay.connect(gain);
        gain.connect(sends[pan]);
        for (const i of [1,2,3]) sends[i].connect(delay);
      }
      const run=active={start,elapsed,bus,voices:new Set()};
      run.stopBass=window.OrysaStations?.followBass?.(ctx,bus);
      function queue(n,when,skip) {
        const {buffer,midi}=bank[n.voice];
        const rate=pitch(n.midi-midi);
        const remaining=Math.min(n.length,buffer.duration/rate)-skip;
        if (remaining<=.008) return;
        const gain=ctx.createGain(), source=ctx.createBufferSource();
        source.buffer=buffer;
        source.playbackRate.value=rate;
        gain.gain.value=n.gain;
        const fade=Math.min(remaining*.45,n.voice==="pad" ? .67 : .087);
        gain.gain.setValueAtTime(n.gain,when+remaining-fade);
        gain.gain.linearRampToValueAtTime(0,when+remaining);
        source.connect(gain);
        gain.connect(n.midi && n.voice!=="bass" ? sends[n.pan+2] : bus);
        run.voices.add(source);
        source.onended=()=>{ run.voices.delete(source); source.disconnect(); gain.disconnect(); };
        source.start(when,skip*rate);
        source.stop(when+remaining);
      }
      let until=elapsed-8;
      function fill() {
        if (run!==active) return;
        const now=Math.max(0,ctx.currentTime-start);
        const from=Math.max(until,elapsed+now-8), to=elapsed+now+1.55;
        // Include sustained notes spanning a seek or the end of the score.
        for (let loop=Math.floor(from/duration); loop<=Math.floor(to/duration); loop++) {
          const base=loop*duration;
          for (const n of notes) {
            const time=base+n.time;
            if (time>=to) break;
            if (time<from) continue;
            const skip=Math.max(0,elapsed+now-time);
            if (n.length>skip) queue(n,start+Math.max(now,time-elapsed),skip);
          }
        }
        until=to;
      }
      fill();
      run.timer=setInterval(fill,290);
      // A playing score outlives the view. Its own pause/destroy clears the timer.
      window.OrysaNavigation?.retainInterval(run.timer);
    }
    function sync(positionMs) {
      if (!active) return;
      const drift=seconds(positionMs)-active.elapsed-(ctx.currentTime-active.start);
      if (Math.abs(drift)>.5) play(positionMs);
    }
    function setVolume(value) {
      if (!Number.isFinite(value)) return;
      volume=Math.min(1,Math.max(0,value));
      if (master) master.gain.setTargetAtTime(volume,ctx.currentTime,.024);
    }
    function destroy() {
      if (dead) return;
      dead=true;
      pause();
      if (ctx) ctx.close().catch(()=>{});
      ctx=master=bank=null;
    }
    return {unlock,play,pause,sync,setVolume,destroy};
  }
  window.OrysaMusic=Object.freeze({create});
})();
