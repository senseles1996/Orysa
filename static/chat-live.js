// A single mounted court for a live session. The transport owns identity,
// reconnection and the match clock. Only normalized finger targets leave here.
(() => {
  'use strict';
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
  const lerp=(a,b,f)=>a+(b-a)*f;
  const tickMs=1000/120;
  const keys={ArrowLeft:[-1,0],KeyA:[-1,0],ArrowRight:[1,0],KeyD:[1,0],
    ArrowUp:[0,-1],KeyW:[0,-1],ArrowDown:[0,1],KeyS:[0,1]};

  function mount(root,{game,me,send,skin='classic',t=(uk,en)=>en}){
    const hockey=game==='hockey',side=me===0?1:-1;
    const [width,front,back,speed]=hockey?[2.475,.54,4.86,18]:[2.74,3.55,5.21,16];
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const frame=document.createElement('div');
    frame.className='live-sport rally-game';frame.dataset.game=game;
    const host=document.createElement('div');
    host.className='live-court rally-host';
    host.tabIndex=0;
    host.setAttribute('role','application');
    const title=hockey?t('Аерохокей','Air hockey'):t('Настільний теніс','Table tennis');
    const tool=hockey?t('біту','mallet'):t('ракетку','paddle');
    host.setAttribute('aria-label',title+'. '+t('Торкнися поля, щоб спрямувати '+tool+'. Змахни для удару. Також діють WASD і стрілки.',
      'Tap to position your '+tool+'. Flick to strike. WASD and arrow keys also work.'));
    host.setAttribute('aria-keyshortcuts','ArrowUp ArrowDown ArrowLeft ArrowRight W A S D');
    const count=document.createElement('span');
    count.className='live-count';count.hidden=true;
    count.setAttribute('aria-hidden','true');
    const hint=document.createElement('span');
    hint.className='live-hint';
    hint.textContent=hockey?t('Торкнися поля або веди біту','Tap the table or move the mallet'):
      t('Торкнися поля або веди ракетку','Tap the table or move the paddle');
    hint.hidden=true;
    frame.append(host,count,hint);root.append(frame);
    const court=window.OrysaRally.surface(host,hockey,true,skin);
    const held=new Set(),history=[],trail=[];
    let forehand=0;
    let wide=false,ready=false,closed=false,active=false,pressed=null;
    let local=null,goal=null,dirty=false,nextSend=0,lastInput=-Infinity;
    let raf=0,stamp=0,cursor=0,latest=null,lastEvent=0,flash=null;
    let serveIndex=0,localGrip=1,peerGrip=-1,hand=1,rivalHand=-1;
    function cancelPreview(){
      const id=pressed?.id;
      pressed=null;
      if(id!=null&&host.hasPointerCapture(id))host.releasePointerCapture(id);
    }
    function reset(){
      held.clear();cancelPreview();
      dirty=false;goal=null;lastInput=-Infinity;
    }
    function request(){
      if(!raf&&!closed&&ready)raf=requestAnimationFrame(render);
    }
    function sendTarget(now){
      if(!active||!dirty||now<nextSend||!goal)return;
      dirty=false;nextSend=now+25;
      send(Number((goal.x/width).toFixed(4)),Number(((goal.z-front)/(back-front)).toFixed(4)));
    }
    function setTarget(x,z){
      const point={x:clamp(x,-width,width),z:clamp(z,front,back)};
      if(!goal||Math.abs(point.x-goal.x)+Math.abs(point.z-goal.z)>.0005){
        goal=point;dirty=true;lastInput=performance.now();
        sendTarget(lastInput);request();
      }
    }
    function point(e){
      const rect=host.getBoundingClientRect();
      // In landscape the table turns with the device. The local player's
      // half stays nearest their hand, on the right edge of the screen.
      const px=wide?rect.bottom-e.clientY:e.clientX-rect.left;
      const py=wide?e.clientX-rect.left:e.clientY-rect.top;
      // No vertical offset: the hand is already gone when the bat arrives.
      return court.pick(px,py,hockey ? .31 : .87);
    }
    function preview(e,move=false){
      const p=pressed;
      const [x,z]=point(e);
      // A tap is an absolute interception point. A flick anywhere on the
      // court is relative to the current bat, never to the touch-down point.
      // Only displacement matters. Holding longer cannot charge a shot.
      const length=Math.hypot(e.clientX-p.px,e.clientY-p.py);
      const dx=x-p.x,dz=z-p.z;
      // A drag that starts on the bat must reach the simulation BEFORE
      // release. Preserve the grab offset, even at the centre line. A
      // stationary touch never submits anything until it becomes a tap.
      if(p.grab&&(p.direct||length>=5)){
        p.direct=true;
        p.target=[clamp(p.fromX+dx,-width,width),clamp(p.fromZ+dz,front,back)];
        if(move)setTarget(...p.target);
        return;
      }
      const reach=hockey?2.5:1.9;
      const gain=Math.min(1.6,reach/Math.max(.001,Math.hypot(dx,dz)));
      p.target=length<9?[clamp(p.x,-width,width),clamp(p.z,front,back)]:
        [clamp(p.fromX+dx*gain,-width,width),clamp(p.fromZ+dz*gain,front,back)];
      request();
    }
    host.onpointerdown=e=>{
      if(!active||!ready||!local||e.button!==0||!e.isPrimary||pressed!==null)return;
      e.preventDefault();
      held.clear();
      const [x,z]=point(e);
      pressed={id:e.pointerId,x,z,px:e.clientX,py:e.clientY,fromX:local.x,fromZ:local.z,
        grab:Math.hypot(x-local.x,z-local.z)<=(hockey ? .53 : .59)};
      host.focus({preventScroll:true});
      host.setPointerCapture(e.pointerId);
      preview(e);
    };
    host.onpointermove=e=>{
      if(active&&pressed?.id===e.pointerId)preview(e,true);
    };
    host.onpointerup=e=>{
      if(pressed?.id!==e.pointerId)return;
      if(active&&ready){
        preview(e);
        setTarget(...pressed.target);
      }
      cancelPreview();
    };
    host.onpointercancel=host.onlostpointercapture=e=>{
      if(pressed?.id===e.pointerId)cancelPreview();
    };
    host.onkeydown=e=>{
      if(!active||!keys[e.code]||e.metaKey||e.ctrlKey||e.altKey||pressed!==null)return;
      e.preventDefault();held.add(e.code);request();
    };
    host.onkeyup=e=>held.delete(e.code);
    host.onblur=()=>{held.clear();cancelPreview();};
    host.oncontextmenu=e=>e.preventDefault();
    function input(dt,now){
      if(!active||!local)return;
      if(held.size){
        let dx=0,dy=0;
        for(const key of held){dx+=keys[key][0];dy+=keys[key][1];}
        const step=dt*7.4/Math.max(1,Math.hypot(dx,dy));
        const from=goal||local;
        setTarget(from.x+(wide?-dy:dx)*step,from.z+(wide?dx:dy)*step);
      }
      sendTarget(now);
      // Predict only this player's bat, at the same bounded speed used by
      // the simulation. The ball, all contacts and goals come from snapshots.
      const server=latest.players[me];
      const next=goal&&now-lastInput<285?goal:{x:side*server.x,z:side*server.z};
      const dx=next.x-local.x,dz=next.z-local.z;
      const rate=Math.min(1,dt*speed/Math.max(.0001,Math.hypot(dx,dz)));
      local.x+=dx*rate;local.z+=dz*rate;
    }
    function onContact(event,now){
      if(!event||event.tick<=lastEvent||event.tick>cursor)return;
      lastEvent=event.tick;
      if(!reduced)flash={x:event.x*side,z:event.z*side,start:now,y:event.y,kind:event.kind};
      const kind=event.kind==='goal'&&event.by!==me?'miss':event.kind;
      const velocity=latest.ball;
      const speed=Math.hypot(velocity.vx,velocity.vy,velocity.vz);
      const pan=side*(wide?event.z/5.4:event.x/3);
      root.sound?.(kind,event.kind==='goal'?1:clamp(speed/(hockey?17:13),.3,1),pan);
    }
    // Sample positions from authoritative ticks. A stroke or bank inside a
    // network frame splits the path at the reported contact, including for
    // the trail. Free flight in tennis is a parabola through the endpoints.
    function ballAt(tick,index){
      const a=history[index].s,b=history[index+1]?.s||a;
      let start=a.tick,end=b.tick,from=a.ball,to=b.ball;
      const hit=b.event;
      const contact=hit&&hit.kind!=='goal'&&hit.tick>start&&hit.tick<=end;
      if(contact&&tick<hit.tick){
        end=hit.tick;to=hit;
      }else if(contact&&hit.tick<end){
        start=hit.tick;from=hit;
      }
      const f=end>start?clamp((tick-start)/(end-start),0,1):0;
      let x=lerp(from.x,to.x,f),y=lerp(from.y,to.y,f);
      if(!hockey&&!contact&&!a.countdown&&!b.countdown){
        const bend=.5*f*(1-f)*(end-start)/120;
        x+=(from.vx-to.vx)*bend;
        y+=(from.vy-to.vy)*bend;
      }
      return [x*side,lerp(from.z,to.z,f)*side,y];
    }
    function render(now){
      raf=0;
      if(closed||!ready||!frame.isConnected)return;
      const dt=stamp?clamp((now-stamp)/1000,0,.05):1/60;
      stamp=now;
      input(dt,now);
      // Interpolate about one incoming frame behind the server. Stop at the
      // newest authoritative sample instead of inventing a late collision.
      const newest=history.at(-1);
      if(newest){
        const estimate=latest.tick+(now-newest.time)/tickMs-4.4;
        cursor=active?clamp(Math.max(cursor,estimate),history[0].s.tick,latest.tick):latest.tick;
        while(history.length>1&&history[1].s.tick<=cursor-10)history.shift();
      }
      let index=0;
      while(history[index+1]?.s.tick<=cursor)index++;
      const a=history[index]?.s,b=history[index+1]?.s||a;
      const f=a&&a!==b?clamp((cursor-a.tick)/(b.tick-a.tick),0,1):0;
      const ball=a?ballAt(cursor,index):[0,0,hockey ? .176 : .87];
      let opponent={x:0,z:-4.56},twist=0;
      trail.length=0;
      if(a){
        onContact(a.event,now);onContact(b.event,now);
        if(!reduced&&active&&!a.countdown){
          // Fixed 75 ms exposure, independent of phone refresh rate.
          // A late packet never duplicates the same ball seven times.
          let sample=0;
          for(let i=7;i>0;i--){
            const tick=cursor-i*9/7;
            if(tick<history[0].s.tick)continue;
            while(history[sample+1]?.s.tick<=tick)sample++;
            if(!history[sample].s.countdown)trail.push(ballAt(tick,sample));
          }
        }
        const da=b.ball.angle-a.ball.angle;
        twist=a.ball.angle+Math.atan2(Math.sin(da),Math.cos(da))*f+(hockey?(me===1?Math.PI:0):ball[1]*3);
        const u=a.players[1-me],v=b.players[1-me];
        opponent={x:lerp(u.x,v.x,f)*side,z:lerp(u.z,v.z,f)*side};
        const remaining=lerp(a.countdown,b.countdown,f);
        count.hidden=!active||remaining<=0;
        if(!count.hidden){
          const text=remaining.toFixed(1);
          if(count.textContent!==text)count.textContent=text;
        }
      }
      const self=local||{x:0,z:4.56};
      if(Math.abs(self.x)>1.7)hand=-Math.sign(self.x);
      if(Math.abs(opponent.x)>1.7)rivalHand=-Math.sign(opponent.x);
      // Roll the wrist through a neutral grip instead of teleporting the
      // handle from one edge of the blade to the other in a single frame.
      const wrist=(pose,to)=>reduced?to:pose+clamp(to-pose,-dt*13,dt*13);
      localGrip=wrist(localGrip,hand);peerGrip=wrist(peerGrip,rivalHand);
      const life=flash?clamp((now-flash.start)/240,0,1):1;
      const impact=b?.event?.tick<=cursor?b.event:a?.event;
      const swing=i=>impact?.kind==='strike'&&impact.by===i&&!reduced?
        Math.sin(Math.PI*clamp((cursor-impact.tick)/22,0,1)):0;
      // Follow a sweeping hand before contact as well as on a return.
      const blade=(athlete,direction)=>clamp((-direction*athlete.vz+.32*Math.abs(athlete.vx))/20,0,.66);
      forehand=lerp(forehand,!hockey&&!reduced&&active&&b?blade(b.players[me],side):0,1-Math.exp(-dt*29));
      const away=!hockey&&!reduced&&active&&b?blade(b.players[1-me],-side):0;
      const players=[[self.x,self.z,1,Math.max(forehand,swing(me)),localGrip],
        [opponent.x,opponent.z,-1,Math.max(away,swing(1-me)),peerGrip]];
      // Keep the destination visible during the bat's independent travel.
      const focus=pressed?.target||(goal&&now-lastInput<300?[goal.x,goal.z]:null);
      hint.hidden=!active||serveIndex!==0||!a?.countdown||!!goal||!!pressed;
      const pose={players,ball,twist,focus,tail:trail,time:now,reduced,limit:a?.limit||5,
        scores:a?[a.scores[me],a.scores[1-me]]:null,spin:a?.ball.spin||0,
        incoming:!hockey&&active&&a&&!a.countdown?{
          vx:a.ball.vx*side,vy:a.ball.vy,vz:a.ball.vz*side,spin:a.ball.spin*side,
          dt:(cursor-a.tick)/120,reduced,landed:a.event?.kind==='bump'&&a.event.z*side>0
        }:null,
        flash:life<1?[flash.x,flash.z,life,flash.y,flash.kind]:null};
      court.paint(pose);
      if(active&&a&&!a.countdown)root.sport?.record(cursor*tickMs,pose);
      if(active||life<1)request();
    }
    function update(snapshot,running=true){
      if(closed||!snapshot||snapshot.game!==game)return;
      if(latest&&snapshot.tick<latest.tick){
        // A restarted server may recover a saved score with a fresh clock.
        // Only a paused session may establish a new time origin.
        if(active)return;
        latest=null;lastEvent=0;
      }
      if(!running&&!active&&!snapshot.done&&latest?.tick===snapshot.tick)return;
      const now=performance.now();
      const enabled=!!running&&!snapshot.done;
      const total=snapshot.scores[0]+snapshot.scores[1];
      if(!latest||active!==enabled||!enabled||total!==serveIndex||snapshot.tick-latest.tick>24){
        // A reconnect or a new point has no path from the old ball position.
        history.length=0;trail.length=0;flash=null;cursor=snapshot.tick;
        local={x:side*snapshot.players[me].x,z:side*snapshot.players[me].z};
        if(!latest||!enabled||!active){
          reset();
          if(!snapshot.done)lastEvent=snapshot.event?.tick||0;
        }
      }
      if(!snapshot.done&&(!enabled||!active||total!==serveIndex||snapshot.tick-latest.tick>24))
        root.sport?.clear();
      active=enabled;serveIndex=total;latest=snapshot;
      // The transport replaces a finished court with a result immediately.
      if(snapshot.done){
        onContact(snapshot.event,now);
        const b=snapshot.ball;
        root.sport?.finish(snapshot.tick*tickMs,[side*b.x,side*b.z,b.y],
          [snapshot.scores[me],snapshot.scores[1-me]]);
      }
      if(history.at(-1)?.s.tick===snapshot.tick)history.pop();
      history.push({s:snapshot,time:now});
      if(history.length>18)history.shift();
      frame.classList.toggle('live-running',active);
      request();
    }
    function resize(){
      if(closed)return;
      const w=frame.clientWidth,h=frame.clientHeight;
      ready=false;cancelPreview();
      if(!w||!h)return;
      wide=w>h*1.22;
      frame.classList.toggle('live-wide',wide);
      const cw=wide?h:w,ch=wide?w:h;
      host.style.width=cw+'px';host.style.height=ch+'px';
      ready=court.size(cw,ch);
      request();
    }
    const observer=new ResizeObserver(resize);
    observer.observe(frame);
    return {update,destroy(){
      if(closed)return;
      closed=true;active=false;reset();
      observer.disconnect();cancelAnimationFrame(raf);
      frame.remove();
    }};
  }
  window.OrysaLive={mount};
})();
