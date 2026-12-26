// Language links work without JavaScript. Audio is only fetched on demand.
(() => {
  let replay = () => {};
  function setupWelcome() {
    const languages = document.querySelector("#arrival .languages");
    if (navigator.standalone || /\bOrysa(?:IOS|Android)\/\d+/.test(navigator.userAgent || ""))
      document.querySelector(".arrival-install")?.remove();
    const button = document.querySelector("#arrival .sound");
    if (!languages || !button) return;
    const summary = languages.querySelector("summary");
    document.addEventListener("keydown", e => {
      if (languages.open && e.key === "Escape") {
        languages.open = false;
        summary.focus();
      }
    });
    for (const event of ["focusin", "pointerdown"]) {
      document.addEventListener(event, e => {
        if (!languages.contains(e.target)) languages.open = false;
      });
    }
    window.addEventListener("pageshow", () => { languages.open = false; });
    const sound = new Audio();
    function mute() {
      sound.pause();
      button.setAttribute("aria-pressed","false");
    }
    if (sound.canPlayType("audio/mpeg")) {
      button.hidden = false;
      button.addEventListener("click", () => {
        if (!sound.paused) return mute();
        if (!sound.src) sound.src = button.dataset.src;
        else if (sound.readyState) sound.currentTime = 0;
        sound.play().catch(mute);
      });
      sound.addEventListener("playing", () => {
        if (document.hidden) return mute();
        if (button.getAttribute("aria-pressed") !== "true") replay();
        button.setAttribute("aria-pressed","true");
      });
      sound.addEventListener("ended", mute);
      sound.addEventListener("pause", () => button.setAttribute("aria-pressed","false"));
      sound.addEventListener("error", mute);
      window.addEventListener("pagehide", mute);
      document.addEventListener("visibilitychange", () => { if (document.hidden) mute(); });
    }
  }
  // Keep the hands joined when the scene carries over to the forms.
  const entry = document.querySelector(".entry-scene");
  if (!entry) setupWelcome();
  const scene = entry || document.getElementById("arrival");
  const image = scene?.querySelector("picture img");
  const canvas = scene?.querySelector("canvas");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const ctx = canvas?.getContext("2d");
  if (!image || !ctx) return;
  const smooth = x => x<=0 ? 0 : x>=1 ? 1 : x*x*(3-2*x);
  // Coordinates are in the portrait artwork at 500px wide, with the origin
  // at the crossing. Both glints follow the arcs back to the same point.
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", "M0 0 C80 -55 119 -88 179 -44 C232 1 165 108 57 39 Q20 12 0 0");
  const length = path.getTotalLength();
  const arc = Array.from({length:241}, (_,i) => path.getPointAtLength(length * i / 240));
  const pi = Math.PI;
  let start, tick, wide;

  function align() {
    // Match the actual CSS cover crop, including the tablet art direction.
    const pos = getComputedStyle(image).objectPosition.split(" ").map(parseFloat);
    const box = image.getBoundingClientRect(), sky = canvas.getBoundingClientRect();
    const scale = Math.max(box.width / image.naturalWidth, box.height / image.naturalHeight);
    const ratio = Math.min(2, devicePixelRatio, 1536 / Math.max(sky.width, sky.height));
    canvas.width = Math.round(sky.width * ratio);
    canvas.height = Math.round(sky.height * ratio);
    ctx.scale(ratio, ratio);
    ctx.translate(box.left - sky.left + (box.width - image.naturalWidth * scale) * pos[0] / 100,
                  box.top - sky.top + (box.height - image.naturalHeight * scale) * pos[1] / 100);
    wide = image.naturalWidth > image.naturalHeight;
    ctx.scale(scale,scale);
  }

  function light(x,y,r,h,color,alpha) {
    ctx.save();
    ctx.translate(x,y);
    ctx.scale(r,h);
    const gradient = ctx.createRadialGradient(0,0,0,0,0,1);
    gradient.addColorStop(0, "#fff");
    gradient.addColorStop(.22, color + "bd");
    gradient.addColorStop(1, color + "00");
    ctx.globalAlpha = alpha * ctx.globalAlpha;
    ctx.fillStyle = gradient;
    ctx.fillRect(-1,-1,2,2);
    ctx.restore();
  }

  function ray(side,progress) {
    const color = side === 1 ? "#bdaaff" : "#ff9972";
    ctx.save();
    ctx.scale(side,side);
    for (let i=28; i>=0; i--) {
      const p = arc[Math.round(240 * progress) - i*2];
      if (!p) continue;
      const power = (1-i/29) ** 2;
      light(p.x,p.y,13,13,color,.19*power);
      light(p.x,p.y,4,4,color,.85*power);
      if (i === 0) {
        light(p.x,p.y,53,46,color,.56);
        light(p.x,p.y,64,2,color,.94);
        light(p.x,p.y,1.6,18,color,.78);
      }
    }
    ctx.restore();
  }

  // Trace each silhouette in source coordinates, preserving the two windows.
  const glass = [
    new Path2D("M56 190C56 102 132 35 224 35C316 35 405 106 486 167C560 118 640 62 721 62C815 62 878 135 878 205C878 289 797 359 716 359C630 359 551 282 463 231C387 285 313 351 226 353C130 353 56 285 56 190Z M110 200C169 121 304 131 427 210C283 316 135 295 110 200Z M513 190C614 108 773 92 799 219C718 285 626 270 513 190Z"),
    new Path2D("M45 165C45 91 116 37 197 37C273 37 351 100 413 144C473 105 534 55 614 55C690 55 757 116 757 177C757 244 689 303 616 303C539 303 457 228 394 194C332 238 264 295 193 295C110 295 45 235 45 165Z M91 166C156 100 251 111 362 175C244 263 118 243 91 166Z M438 159C536 90 652 82 690 184C603 248 514 212 438 159Z")
  ];
  // A low-resolution colour field for the sky hidden by the original mark.
  // Interpolate horizontally as well as vertically across the warm horizon.
  let sky;
  function makeSky(w,h) {
    const rows = wide ? [
      "232c64 34346d 2f3573 28306d 1f2a64","30336d 3d407c 41407d 353879 2e326e",
      "403b76 554781 554583 46407c 3b3776","52457e 72558b 655088 604d85 50417a",
      "644e80 946392 865e90 755889 5a497e","78547e b46d90 9b6896 96618a 735588",
      "945c81 ee7a80 ce7891 bd7089 915d86","ae5e7a f56c6f fd867c e17683 c56b82"
    ] : [
      "5f5a90 545086 464a82 3e477f 3b457d","6e6199 62588e 555188 4f5086 444b85",
      "81699d 765e90 645a91 59548c 55538b","9773a1 916e9c 7b6496 726398 685b92",
      "b581a3 b27ca1 966f99 956b95 806594","cf8ca2 d6859d b37b99 ac7193 976995",
      "e79393 ed9395 d38294 c1758d ab6987","f59390 fe9385 ee8586 d67083 ae6d82"
    ];
    const field = document.createElement("canvas");
    field.width=5; field.height=rows.length;
    const paint = field.getContext("2d");
    rows.forEach((row,j) => row.split(" ").forEach((hex,i) => {
      paint.fillStyle="#"+hex;
      paint.fillRect(i,j,1,1);
    }));
    const layer = document.createElement("canvas");
    layer.width=w; layer.height=h;
    const c = layer.getContext("2d");
    c.save();
    c.imageSmoothingQuality="high";
    if (!wide) {
      c.clip(new Path2D("M0 0H941V334L863 355L831 390H117L65 340H0Z"));
    }
    c.drawImage(field,-w/8,-h/14,w*1.25,h*8/7);
    c.restore();
    c.globalCompositeOperation="destination-in";
    for (const vertical of [true,false]) {
      const fade=c.createLinearGradient(0,0,vertical?0:w,vertical?h:0);
      const edge=vertical ? .074 : .048;
      fade.addColorStop(0,"transparent");
      fade.addColorStop(edge,"black");
      fade.addColorStop(1-edge,"black");
      fade.addColorStop(1,"transparent");
      c.fillStyle=fade;
      c.fillRect(0,0,w,h);
    }
    return layer;
  }

  function lift(dy,angle) {
    const outline = glass[+wide];
    const [x,y,w,h,cx,cy] = wide ? [810,200,800,330,400,170] : [0,340,941,390,469,198];
    ctx.save();
    ctx.translate(x,y);
    if (sky?.width !== w) sky = makeSky(w,h);
    ctx.globalAlpha = smooth(-dy/3);
    ctx.drawImage(sky,0,0);
    ctx.globalAlpha = 1;
    ctx.translate(cx,cy+dy);
    ctx.rotate(angle);
    ctx.translate(-cx,-cy);
    ctx.clip(outline,"evenodd");
    ctx.drawImage(image,x,y,w,h,0,0,w,h);
    ctx.restore();
  }

  // Articulated limbs in a local reference frame. Shoulders stay attached
  // to the coats. Each wrist follows a separate arc into the shared grip.
  function limb(a,b,top,bottom,colors) {
    const len = Math.hypot(b[0]-a[0],b[1]-a[1]);
    ctx.save();
    ctx.translate(...a);
    ctx.rotate(Math.atan2(b[1]-a[1],b[0]-a[0]));
    const shade = ctx.createLinearGradient(0,-top,0,top);
    colors.forEach((color,i) => shade.addColorStop(i/(colors.length-1),color));
    ctx.fillStyle = shade;
    ctx.beginPath();
    ctx.moveTo(0,-top);
    ctx.quadraticCurveTo(len*.52,-top*1.06,len,-bottom);
    ctx.arc(len,0,bottom,-pi/2,pi/2);
    ctx.quadraticCurveTo(len*.4,top,0,top);
    ctx.arc(0,0,top,pi/2,1.5*pi);
    ctx.fill();
    ctx.restore();
  }
  const skin = ["#77414b","#532e35","#45222b","#2d131c"];
  const sleeve = ["#0d0b15","#100c16","#16121e","#362032"];
  const palm = ["#85444a","#4b252b","#271219"];
  function embrace(t) {
    if (t <= 0) return;
    ctx.save();
    ctx.translate(wide ? 1050 : 282, wide ? 510 : 699);
    ctx.scale(1/3,1/3);
    if (wide) ctx.transform(.844,0,0,.87,20,-6);
    // Fill the small area revealed by the moving arms with adjacent water.
    ctx.save();
    const edge = wide ? "H624L625 450L628 371" : "H635L636 450L630 371";
    ctx.clip(new Path2D("M481 278Q470 307 461 336L462 397Q492 449 485 542"+edge+"L636 234L619 222L490 261Z"));
    const sx = wide ? 1204 : 454, sy = wide ? 571 : 770;
    ctx.drawImage(image,sx,sy,wide?18:24,wide?103:116,454,213,204,348);
    ctx.restore();
    const reach = smooth((t-.24)/.33), follow = smooth((t-.31)/.26);
    const settle = smooth((t-.57)/.21);
    const sway = Math.sin(settle*pi)*6;
    const w = [497+57*follow+sway,490-55*follow+14*settle];
    const m = [644-61*reach+sway,451-19*reach+14*settle];
    const elbow = [481+27*follow,393-24*follow+6*settle];
    const cuff = [630-21*reach,368-20*reach+7*settle];
    limb([469,290],elbow,18,14,skin);
    limb(elbow,w,14,9,skin);
    limb([652,251],cuff,25,23,sleeve);
    limb(cuff,[m[0]+3,m[1]-9],23,17,sleeve);
    limb([m[0]+8,m[1]-16],m,18,15,sleeve);
    // The nearer thumb crosses the joined palms as the fingers close.
    const clasp = smooth((t-.51)/.09);
    const left = [w[0]+18*follow,w[1]+31-10*follow];
    const right = [m[0]-14*reach,m[1]+32-9*reach];
    limb(m,right,10,10,["#3a1a25","#21131b","#191018"]);
    limb(w,left,9,8,palm);
    limb([left[0]-4,left[1]-5],[left[0]+3+6*clasp,left[1]+4-7*clasp],5,3,skin);
    ctx.restore();
  }
  const duration = 4400;
  let finished = false, releasing = false;
  function frame(t) {
    ctx.save();
    ctx.resetTransform();
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.restore();
    ctx.save();
    const float = Math.sin(pi*smooth(t/.95));
    const dy = (wide ? -32 : -44)*float;
    const angle = Math.sin(2*pi*t)*.034*float;
    if (float > .001) lift(dy, angle);
    embrace(releasing && t < .22 ? 1-smooth(t/.22) : t);
    if (t >= 1) { ctx.restore(); return; }

    // Light travels with the floating glass and meets the hands at 2.5s.
    ctx.save();
    ctx.translate(wide ? 1210 : 469, (wide ? 370 : 538) + dy);
    ctx.rotate(angle);
    ctx.scale(wide ? 1.63 : 1.882, wide ? 1.56 : 1.882);
    ctx.globalCompositeOperation = "lighter";
    const phase = Math.min(1,t/.57);
    const progress = .5 - .5*Math.cos(pi*phase);
    if (phase < 1) {
      ctx.save();
      ctx.globalAlpha = Math.min(1,(1-phase)*10);
      ray(1,progress);
      ray(-1,progress);
      ctx.restore();
    }
    const glow = Math.exp(-(((t-.57)/.075)**2));
    light(0,0,99,52,"#ffafac",.58*glow);
    light(0,0,155,3,"#fff2cd",glow);
    // Sparks lift from the glass, with different launch speeds and drag.
    for (let i=0;i<30;i++) {
      const age = (t-.013*i)*2.05;
      if (age<=0 || age>=1) continue;
      const p = arc[(i*67)%240];
      const x = (i%2 ? -p.x : p.x) + (i%7-3)*age*5;
      const y = -Math.abs(p.y) - (40+i%5*13)*age + 16*age*age;
      light(x,y,1.5+i%4,1.5+i%4,"#ffccec",Math.sin(age*pi)*.76);
    }
    ctx.restore();
    ctx.translate(wide ? 1210 : 469, wide ? 370 : 538);
    ctx.scale(wide ? 1.63 : 1.882, wide ? 1.56 : 1.882);
    ctx.globalCompositeOperation = "lighter";
    const water = wide ? 151 : 139;
    const sun = wide ? -127 : -125;
    light(sun,water-8,86,42,"#ff9a52",.54*Math.sin(pi*t));
    light(0,wide ? 176 : 167,22,19,"#ffc784",.42*glow);
    for (let i=0; i<46; i++) {
      const wave = Math.sin(7*pi*t + i*13.6);
      const x = (i%3 === 0 ? 114 : sun) + Math.sin(i*19)*20 + wave*5;
      light(x,water + i*1.95 + wave*.95,13+wave*9,1.4,"#ffc392",.71*wave**2*Math.sin(pi*t));
    }
    ctx.restore();
  }
  function draw(now) {
    start ??= now;
    const t = reduce.matches || document.hidden ? 1 : Math.min(1,(now-start)/duration);
    frame(t);
    finished = t >= 1;
    if (!finished) tick = requestAnimationFrame(draw);
  }
  function begin() {
    if (!image.naturalWidth) return;
    cancelAnimationFrame(tick);
    align();
    start = undefined;
    finished = !!entry || reduce.matches || !!navigator.connection?.saveData || document.hidden;
    if (finished) frame(1);
    else tick = requestAnimationFrame(draw);
  }
  replay = () => {
    releasing = finished || (start !== undefined && performance.now()-start > duration*.57);
    begin();
  };
  function layout() {
    if (!image.naturalWidth) return;
    align();
    if (finished) frame(1);
  }
  image.addEventListener("load", layout);
  window.addEventListener("resize", layout);
  if ("ResizeObserver" in window) new ResizeObserver(layout).observe(canvas.parentElement);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && image.naturalWidth) {
      cancelAnimationFrame(tick);
      finished = true;
      frame(1);
    }
  });
  if (image.complete) begin();
  else image.addEventListener("load", begin, {once:true});
})();
