// A single pass of light across the glass. The page works before the image
// loads, without canvas, or with motion turned off.
(() => {
  const image = document.querySelector("#arrival picture img");
  const canvas = document.querySelector("#arrival canvas");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  if (!image || !canvas || reduce.matches || navigator.connection?.saveData) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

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
    const unit = image.naturalWidth * scale / (wide ? 1000 : 500);
    ctx.scale(unit,unit);
    ctx.translate(wide ? 724 : 249, wide ? 221 : 286);
    if (wide) ctx.scale(.975,.93);
    ctx.globalCompositeOperation = "lighter";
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

  function stop() {
    cancelAnimationFrame(tick);
    window.removeEventListener("resize", align);
    window.removeEventListener("pagehide", stop);
    document.removeEventListener("visibilitychange", stop);
    canvas.remove();
  }
  function draw(now) {
    start ??= now;
    const t = (now - start) / 2800;
    if (t >= 1 || reduce.matches || document.hidden) return stop();
    ctx.save();
    ctx.resetTransform();
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.restore();
    if (t < .76) {
      const phase = t / .76;
      const progress = .5 - .5 * Math.cos(pi*phase);
      ctx.save();
      ctx.globalAlpha = Math.min(1, (1 - phase) * 10);
      ray(1,progress);
      ray(-1,progress);
      ctx.restore();
    }
    // Reunite at the crossing, then dissolve into tiny ripples on the sea.
    const glow = Math.exp(-(((t - .75) / .085) ** 2));
    light(0,0,108,61,"#ffafac",.65*glow);
    light(0,0,178,3,"#fff2cd",glow);
    const sun = wide ? -127 : -125;
    const water = wide ? 151 : 139;
    light(sun,water-8,86,42,"#ff9a52",.5*Math.sin(pi*t));
    for (let i=0; i<26; i++) {
      const wave = Math.sin(5*pi*t + i*13.6);
      light((i%3 === 0 ? 114 : sun) + Math.sin(i*19)*18 + wave*4,
        water + i*3.3, 12+wave*7, 1.6, "#ffc392", .68*wave**2*Math.sin(pi*t));
    }
    tick = requestAnimationFrame(draw);
  }
  function begin() {
    if (!image.naturalWidth || document.hidden || reduce.matches) return;
    align();
    window.addEventListener("resize", align);
    window.addEventListener("pagehide", stop);
    document.addEventListener("visibilitychange", stop);
    tick = requestAnimationFrame(draw);
  }
  if (image.complete) begin();
  else image.addEventListener("load", begin, {once:true});
})();
