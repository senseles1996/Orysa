// Orysa real-time video filters (expanded, TikTok-style + shock)
(function () {
  const FILTERS = {
    none: "none",
    dawn: "sepia(0.35) saturate(1.25) hue-rotate(-8deg) brightness(1.05)",
    plum: "sepia(0.2) saturate(1.1) hue-rotate(18deg) brightness(0.96)",
    warm: "sepia(0.45) saturate(1.15) brightness(1.03)",
    mono: "grayscale(1) contrast(1.08)",
    cool: "saturate(1.2) hue-rotate(20deg) brightness(1.02)",
    vivid: "saturate(1.6) contrast(1.1)",
    vintage: "sepia(0.6) contrast(0.9) brightness(0.95)",
    glow: "brightness(1.1) saturate(1.3) blur(0.3px)",
    neon: "saturate(2) hue-rotate(90deg) contrast(1.2)",
    sunset: "sepia(0.5) saturate(1.4) hue-rotate(-15deg) brightness(1.08)",
    dream: "brightness(1.05) saturate(0.8) contrast(0.95) blur(0.4px)",
    glitch: "contrast(1.4) saturate(1.8) hue-rotate(40deg)",
    vhs: "sepia(0.3) contrast(1.2) saturate(0.7) brightness(0.9)",
    pixel: "contrast(1.3) saturate(0.6)",
    rainbow: "hue-rotate(180deg) saturate(1.8)",
    invert: "invert(1) hue-rotate(180deg)",
    beauty: "brightness(1.08) contrast(0.95) saturate(1.1) blur(0.4px)",
    grain: "contrast(1.15) brightness(0.98)",
    split: "sepia(0.4) hue-rotate(30deg) saturate(1.3)",
    cyber: "saturate(1.5) hue-rotate(200deg) contrast(1.3) brightness(1.05)",
    horror: "grayscale(0.8) contrast(1.4) brightness(0.8) sepia(0.3)"
  };
  const LABELS = {
    none: "Без", dawn: "Світанок", plum: "Слива", warm: "Теплий",
    mono: "Ч/Б", cool: "Холодний", vivid: "Яскравий", vintage: "Вінтаж", glow: "Сяйво",
    neon: "Неон", sunset: "Захід", dream: "Мрія",
    glitch: "Глітч", vhs: "VHS", pixel: "Піксель", rainbow: "Веселка",
    invert: "Інверт", beauty: "Краса", grain: "Зерно", split: "Спліт",
    cyber: "Кібер", horror: "Хорор"
  };

  function apply(el, name) {
    if (!el) return;
    el.style.filter = FILTERS[name] || "none";
    el.dataset.filter = name || "none";
  }

  function picker(onChange) {
    const bar = document.createElement("div");
    bar.className = "filter-bar";
    bar.style.cssText = "display:flex;gap:.35rem;overflow-x:auto;padding:.35rem 0;scrollbar-width:none";
    Object.keys(FILTERS).forEach(name => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.textContent = LABELS[name] || name;
      btn.dataset.filter = name;
      btn.style.fontSize = "0.8rem";
      btn.addEventListener("click", () => {
        bar.querySelectorAll("button").forEach(b => b.classList.remove("selected"));
        btn.classList.add("selected");
        onChange(name);
      });
      bar.append(btn);
    });
    return bar;
  }

  window.OrysaFilters = { FILTERS, LABELS, apply, picker };
})();
