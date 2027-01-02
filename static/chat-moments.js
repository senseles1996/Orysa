// Small, local effects. Never send new presence signals or read the draft for content.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const portrait = document.querySelector(".conversation-head .chat-portrait");
  const editor = document.querySelector(".message-form #reply-box");
  if (!box || !portrait || !editor || portrait.querySelector('[data-face="assistant"]')) return;
  const main = box.closest("main");
  const motion = matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)");
  const history = ["saved", "q", "before", "around", "unread"].some(k => new URLSearchParams(location.search).has(k));
  let closed = false, timer, typingUntil = 0, nextSpark = 0, nextSmile = 0;
  const key = box.dataset.catUser && "orysa:moments:1:" + box.dataset.catUser;
  const modes = ["all", "cats", "off"];
  const intervals = {rare:45000, normal:18000, often:7000};
  let mode = "all", frequency = "normal";
  try {
    const saved = key && JSON.parse(localStorage.getItem(key));
    if (modes.includes(saved?.mode)) mode = saved.mode;
    if (Object.hasOwn(intervals, saved?.frequency)) frequency = saved.frequency;
  } catch {}
  const enabled = () => mode !== "off" && !closed && !motion.matches && !document.hidden && box.isConnected;
  const quiet = () => !enabled() || history || box.matches(".msg-selecting") ||
    document.querySelector("dialog[open],.chats-obscured,.incoming-call,[data-recording]");

  function effect(host, kind) {
    const node = document.createElement(kind === "word" ? "button" : "span");
    if (kind === "word") node.type = "button";
    node.className = "chat-moment moment-" + kind;
    node.setAttribute("aria-hidden", "true");
    host.append(node);
    queueMicrotask(()=>setTimeout(() => node.remove(), kind === "peek" ? 4400 : kind === "word" ?
      (node.classList.contains("lw-linked") ? 8500 : 5500) : 3000));
    return node;
  }

  // Only peek into unused horizontal room alongside a visible message.
  // Each pet supplies its own local portrait crop in chat-moments.css.
  function peek() {
    if (!enabled()) return;
    timer = setTimeout(peek, 7500);
    if (quiet() || box.querySelector(".moment-word") || navigator.connection?.saveData || box.dataset.chatPet === "none") return;
    const top = portrait.closest(".conversation-head").getBoundingClientRect().bottom;
    const bottom = editor.form.getBoundingClientRect().top;
    const candidates = box.querySelectorAll(".bubble-row[id]:not(.ob-row,.four-row,.duel-row) > .bubble:has(> p,.note-disc,.voice-note,.chat-photo):not(:has(dialog[open]))");
    for (const bubble of Array.from(candidates).reverse()) {
      const rect = bubble.getBoundingClientRect();
      if (rect.bottom <= top) break;
      if (rect.top < top || rect.bottom > bottom || rect.height < 28 || bubble.offsetParent === null) continue;
      const row = bubble.parentElement.getBoundingClientRect();
      const fromRight = rect.left - row.left > row.right - rect.right;
      if ((fromRight ? rect.left-row.left : row.right-rect.right) < 42) continue;
      const node = effect(bubble, "peek");
      node.classList.toggle("from-right", fromRight);
      node.dataset.pet = mode === "cats" ? "miso" : box.dataset.chatPet || "miso";
      clearTimeout(timer);
      timer = setTimeout(peek, intervals[frequency] * 2 + Math.random() * 8000);
      break;
    }
  }

  // Match complete words only in newly committed, visible plain text.
  // Handle both the optimistic server acknowledgement and later polls once.
  const normalize = value => value.normalize("NFC").toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu," ").trim();
  const catalog = `
love|люблю|кохаю|обожнюю|люблю тебе|кохаю тебе|моє серце|моє кохання|любов|закоханий|закохана|серденько|ти моє щастя|love|i love you|my love|sweetheart
miss|сумую|скучив|скучила|сумно|сумую за тобою|мені тебе бракує|тужу|мені сумно|не вистачає тебе|засумував|засумувала|скучаю|miss you|i miss you|missing you|lonely
hug|обіймаю|обійми|обіймаю тебе|обіймашки|обіймемося|обійми мене|міцно обіймаю|пригорни мене|пригортаю|хочу обіймів|обнімаю|обійму|hugs|hug|hug me|big hug
kiss|цілую|цьом|цьомаю|поцілунок|цілую тебе|поцілуй мене|чмок|чмоки|поцілунки|цьомки|цілунки|поцілую|kiss|kisses|kiss me|mwah
night|добраніч|на добраніч|солодких снів|спокійної ночі|надобраніч|гарних снів|спатки|лягаю спати|ніченька|тихої ночі|приємних снів|солодких сновидінь|goodnight|good night|sweet dreams|sleep well
sun|доброго ранку|добрий ранок|ранку|прокидайся|доброго рання|сонечко|сонце|світанок|я прокинувся|я прокинулась|прокинулася|вставай|good morning|morning|sunshine|rise and shine
laugh|ахаха|хаха|ахах|хахаха|ахахаха|смішно|регочу|сміюсь|сміюся|ржу|лол|хіхі|lol|haha|hahaha|lmao
run|пішли|ходімо|погнали|рушаймо|поїхали|побігли|гайда|біжу|виходжу|біжимо|поспішаю|ходи сюди|let's go|let us go|hurry up|on my way
find|де ти|ти де|де ви|ви де|куди зник|куди зникла|де подівся|де поділася|шукаю тебе|знайди мене|ти куди|де ти є|where are you|where r u|find me|where did you go
hmm|серйозно|справді|точно|ти впевнений|ти впевнена|невже|сумніваюсь|хм|хмм|жартуєш|ти жартуєш|правда|really|seriously|are you sure|hmm
ice|холодно|холод|мороз|змерз|змерзла|замерзаю|крига|сніг|сніжок|зима|холодина|брр|cold|freezing|snow|winter
fire|жарко|спекотно|спека|гаряче|вогонь|полум'я|палаю|горить|запалюй|вогник|вогнище|жара|hot|fire|flames|burning
cash|гроші|грошики|грошенята|бабки|долари|зарплата|зарплатня|прибуток|готівка|мільйон|гривні|бакси|money|cash|payday|dollars
cake|з днем народження|вітаю з днем народження|день народження|з днюхою|з дн|іменини|з іменинами|іменинник|іменинниця|тортик|святкуємо|з ювілеєм|happy birthday|birthday|happy bday|hbd
flag|україна|україну|україні|україни|україно|слава україні|героям слава|українець|українка|рідна україна|українці|моя країна|ukraine|ukrainian|slava ukraini|glory to ukraine
cup|перемога|перемогли|переможемо|виграли|виграв|виграла|чемпіон|чемпіонка|кубок|переможець|чемпіони|ми перемогли|victory|winner|champion|we won
car|bmw|бмв|авто|машина|тачка|автомобіль|беха|автівка|за кермом|перегони|дрифт|автоперегони|car|racing|drift|vroom
coffee|кава|каву|кавусі|кавусю|кавуся|кавка|кавоварка|лате|капучино|еспресо|американо|на каву|coffee|latte|cappuccino|espresso
beer|пиво|пивко|пивка|пивце|келихи|будьмо|за здоров'я|тост|лагер|пінне|на пиво|цокаємось|beer|beers|cheers|lager
magic|магія|чари|диво|магічно|чаклунство|чарівно|чарівник|чарівниця|абракадабра|фокус|дива|казка|magic|magical|wizard|abracadabra
box|усик|usyk|бокс|боксер|боксери|нокаут|ринг|аперкот|спаринг|рукавички|джеб|боксуємо|boxing|boxer|knockout|uppercut
ten|мессі|месі|messi|лео мессі|ліонель мессі|лео месі|ліонель месі|лео месси|месси|ліонель|леонель мессі|леонель месі|leo messi|lionel messi|lm10|messi10
seven|роналду|ronaldo|роналдо|роні|кріштіану|криштіану|кріштіану роналду|кріштіано роналдо|криштіану роналду|роналду сім|сіууу|сіуу|cr7|cristiano|cristiano ronaldo|siuuu
ball|футбол|football|soccer|гол|хет-трик|м'яч|футболіст|пенальті|забили|голевий пас|ворота|матч|goal|penalty|kickoff|ball
cat|котик|кіт|киця|kitty|cat|кішечка|кішка|кошеня|котики|котя|котяра|мяу|няв|kitten|meow|cats
hey|що ти|шо ти|what's up|як ти|як справи|як ся маєш|як воно|що нового|як життя|шо нового|чим займаєшся|що робиш|how are you|what up|sup|how's it going
wow|ого|нічого собі|вау|wow|неймовірно|ого ого|огооо|очманіти|вражає|отакої|круто|клас|amazing|awesome|incredible|whoa
angry|я злюся|я злюсь|i'm angry|i am angry|злюсь|злюся|серджуся|злий|зла|бісить|дістало|обурений|обурена|angry|furious|mad at you
wave|привіт|вітаю|привітик|хай|доброго дня|добрий день|добрий вечір|здоровенькі були|привіт усім|доброго вечора|салют|вітання|hello|hi|hey|hiya
thanks|дякую|спасибі|вдячний|вдячна|дуже дякую|щиро дякую|красно дякую|дякую тобі|подяка|дякую вам|спасибки|дяк|thanks|thank you|thank you so much|thx
dance|танці|танцюю|танцюй|танцюємо|танець|дискотека|вечірка|музика|пісня|ритм|запалюємо|потанцюємо|dance|dancing|party|music
rain|дощ|дощик|злива|гроза|парасоля|ллє|мокро|дощить|мряка|грім|блискавка|калюжі|rain|rainy|storm|umbrella
`.trim().split("\n").map(line => {
    const [id,...words] = line.split("|");
    return {id, words, keys:words.map(normalize)};
  });
  const index = new Map(catalog.flatMap(scene => scene.keys.map(k => [k,scene])));
  const longest = Math.max(...Array.from(index.keys(), k => k.split(" ").length));
  function match(text) {
    const tokens = normalize(text).split(" ");
    for (let size = Math.min(longest,tokens.length); size; size--) {
      for (let i = 0; i+size <= tokens.length; i++) {
        const scene = index.get(tokens.slice(i,i+size).join(" "));
        if (scene && (mode === "all" || mode === "cats" && scene.id === "cat")) return scene;
      }
    }
  }

  // All markup is local artwork. Neither message text nor search terms enter the SVG.
  const heart = '<path fill="#ff366d" d="M0 14C-38-10-9-23 0-10C10-23 38-10 0 14"/><path stroke="#ffd4df" stroke-width="3" fill="none" d="M-13-5q1-6 6-5"/>';
  const star = '<path fill="#ffdc65" d="M0-15Q2-2 13 0Q2 2 0 15Q-2 2-13 0Q-2-2 0-15"/>';
  const mug = '<path stroke="#ffe9bb" stroke-width="5" fill="none" d="M8-7Q27-8 21 3Q18 8 10 7"/><path fill="#ffae29" d="M-13-10H13V9Q13 15 6 15H-6Q-13 15-13 9Z"/><path stroke="#fff4cd" stroke-width="4" d="M-6-6V9M3-6V9"/><path stroke="white" stroke-width="9" stroke-linecap="round" d="M-12-11H11"/>';
  const ball = '<circle r="16" fill="white"/><path fill="#232744" d="M0-8L8-2 5 6H-5L-8-2ZM-15-5L-9-3-13 4ZM15-5L9-3 13 4ZM-5-15H5L0-10ZM-11 11L-6 8-5 15ZM11 11L6 8 5 15Z"/>';
  const props = {
    love:heart, miss:'<path fill="#60ceff" d="M0-17Q-21 12 0 14Q21 12 0-17"/><circle cx="-4" cy="5" r="3" fill="white"/>',
    kiss:'<path fill="#ff3979" d="M-19 0Q-6-15 0-8Q6-15 19 0Q0 24-19 0"/><path d="M-15 0Q0 5 15 0" stroke="#981e54" fill="none" stroke-width="3"/>',
    night:'<path fill="#ffe498" d="M1-18A18 18 0 1 0 18 7Q-7 10 1-18"/>',
    sun:'<circle r="12" fill="#ffca41"/><circle r="17" stroke="#ffbd31" stroke-width="6" stroke-dasharray="5 6" fill="none"/>',
    find:'<path stroke="#643774" stroke-width="8" d="M7 7L21 21"/><circle r="15" fill="#9eeeff" fill-opacity=".55" stroke="#f7bc52" stroke-width="5"/><path stroke="white" stroke-width="4" d="M-8 0Q-8-7-2-8" fill="none"/>',
    ice:'<path stroke="#a9f6ff" stroke-width="4" stroke-linecap="round" d="M0-19V19M-17-10L17 10M-17 10L17-10M-6-15L0-10 6-15M-6 15L0 10 6 15" fill="none"/>',
    fire:'<path fill="#ff4935" d="M-16 0Q-3-6-5-23Q6-16 7-5L14-11Q25 16 0 18Q-19 18-16 0"/><path fill="#ffcf37" d="M0-6Q18 15 0 17Q-16 16 0-6"/>',
    cash:'<rect x="-20" y="-11" width="40" height="22" rx="4" fill="#4cd8a1" stroke="#baffbc" stroke-width="3"/><circle r="7" fill="#158f73"/>',
    cake:'<path stroke="white" stroke-width="4" d="M0-6V-16"/><circle cy="-19" r="4" fill="#ffbd32"/><rect x="-18" y="-6" width="36" height="22" rx="5" fill="#ff82ac"/><path stroke="#fff6de" stroke-width="6" stroke-linecap="round" d="M-16-5H16M-15 6H15"/>',
    flag:'<path stroke="#dae9fa" stroke-width="4" d="M-17 21V-17"/><path fill="#146bde" d="M-16-16Q-8-21 2-16T20-16V-3Q13 2 2-3T-16-3Z"/><path fill="#ffdb37" d="M-16-3Q-8-8 2-3T20-3V10Q13 15 2 10T-16 10Z"/>',
    cup:'<path stroke="#ffc142" stroke-width="4" fill="none" d="M-10-10H-18Q-16 3-5 2M10-10H18Q16 3 5 2"/><path fill="#ffda56" d="M-13-15H13Q13 3 3 6V12H10V17H-10V12H-3V6Q-13 3-13-15"/>',
    car:'<path fill="#408aff" d="M-32 8V-2L-21-7-13-17H10L20-7 32-4V8Z"/><path fill="#a6f9ff" d="M-16-7L-10-14H8L14-7Z"/><g fill="#272240" stroke="#bed0fb" stroke-width="3"><circle cx="-18" cy="8" r="7"/><circle cx="18" cy="8" r="7"/></g>',
    coffee:'<path stroke="#fdab7d" stroke-width="5" fill="none" d="M11-4Q29-8 20 4L10 6"/><path fill="#fff0da" d="M-16-8H16Q16 16 0 16Q-16 16-16-8"/><ellipse cy="-7" rx="14" ry="5" fill="#965043"/><path class="lw-steam" stroke="white" stroke-width="3" fill="none" d="M-4-15q-6-6 0-13M5-16q-6-6 0-13"/>',
    beer:`<g transform="translate(-12 0) scale(-.77 .77) rotate(-16)">${mug}</g><g transform="translate(12 0) scale(.77) rotate(-16)">${mug}</g>`,
    magic:'<path stroke="#6654cf" stroke-width="6" d="M-13 16L6-6"/>'+star,
    box:'<path fill="#ef2350" stroke="#a41342" stroke-width="2" d="M-12 18V8Q-26-17-6-19Q12-22 10-6Q24-6 10 8V18Z"/><path stroke="white" stroke-width="5" d="M-11 11H10"/>',
    ten:ball, seven:ball, ball, cat:heart, thanks:heart, hug:heart,
    dance:'<path fill="#8b58fc" d="M-10-10L15-17V8H10V-8L-5-4V14H-10Z"/><g fill="#ef73ff"><ellipse cx="-12" cy="13" rx="8" ry="6"/><ellipse cx="8" cy="8" rx="8" ry="6"/></g>',
    rain:'<path fill="#7e62ff" d="M-27 0Q0-40 27 0Z"/><path fill="#f486c9" d="M-12 0Q0-39 12 0Z"/><path fill="none" stroke="#ffd789" stroke-width="4" d="M0 0V14Q0 23 8 16"/>'
  };
  // Each rig uses the same landmarks. Character controls timing, never the intent.
  const temperaments = {
    cat:[1,9,5], bunny:[.88,12,7], fox:[.84,15,6], owl:[1.3,18,2],
    coon:[.93,14,5], hedgehog:[1.12,6,3], bruno:[.78,13,9],
    panda:[1.38,7,3], nova:[.95,17,8]
  };
  function emote(host, feeling, direction=1, delay=0) {
    host.dataset.feeling = feeling;
    if (motion.matches || document.hidden) return;
    const [pace, lean, lift] = temperaments[host.dataset.animal] || temperaments.cat;
    const gentle = ["tender","tired","sad","attentive","relieved"].includes(feeling);
    const tilt = lean * direction * (gentle ? .48 : 1);
    const height = gentle ? 1 : lift;
    const duration = (gentle ? 1040 : 780)*pace;
    function play(selector, frames) {
      for (const part of host.querySelectorAll(selector)) {
        part.getAnimations().filter(a=>a.id==="lw-expression").forEach(a=>a.cancel());
        part.style.transformBox = "fill-box";
        part.style.transformOrigin = "center";
        part.animate(frames,{id:"lw-expression",duration,delay,easing:"ease-in-out"});
      }
    }
    if (feeling==="sad") {
      for (const path of host.querySelectorAll(".lw-mouth path"))
        path.setAttribute("d","M43 60q5 -5 10 0");
    }
    const tired = feeling==="tired" || feeling==="sad";
    play(".lw-expression-head",["none",`translateY(2px) rotate(${-tilt*.45}deg)`,
      `translateY(${tired ? 4 : -height}px) rotate(${tilt}deg)`, "none"].map(transform=>({transform})));
    play(".lw-look",[{transform:"none"},{transform:"scaleY(.08)",offset:.16},
      {transform:`translate(${direction*2}px,${tired?2:-1}px) scaleY(${tired ? .52 : gentle ? .83 : 1.1})`,offset:.34},
      {transform:`translateX(${direction*2}px)`,offset:.77},{transform:"none"}]);
    play(".lw-brow",[{transform:"none"},{transform:`translateY(${gentle?1:-3}px) rotate(${gentle?-17:9}deg)`},{transform:"none"}]);
    play(".lw-cheek",[{opacity:.45},{opacity:1,transform:"scale(1.28)"},{opacity:.45}]);
    play(".lw-mouth",[{transform:"none"},{transform:feeling==="surprise"?"scale(.7,1.65)":
      gentle?"scale(.82,.8)":"scale(1.27,1.1)"},{transform:"none"}]);
    if (feeling==="attentive" || feeling==="relieved" || feeling==="proud") {
      const proud = feeling==="proud", calm = feeling==="relieved";
      const nod = proud ? -lift : calm ? 3 : 2;
      const beats = ["owl","panda","hedgehog"].includes(host.dataset.animal) ? 1 : 2;
      const frames = ["none"];
      for (let i=0;i<(calm?1:beats);i++) {
        frames.push(`translateY(${nod}px) rotate(${tilt/(i+1)}deg)`, "none");
      }
      play(".lw-expression-head",frames.map(transform=>({transform})));
      play(".lw-look",["none",`translateX(${direction*2}px) scaleY(${calm ? .08:proud ? .55:.92})`,
        `translateX(${direction*2}px) scaleY(${calm ? .12:1})`,"none"].map(transform=>({transform})));
      if (calm || proud) {
        for (const path of host.querySelectorAll(".lw-mouth path"))
          path.setAttribute("d",proud?"M40 57q8 12 16 0":"M42 58q6 6 12 0");
      }
    }
    if (host.dataset.animal==="panda" && !tired) {
      play(".lw-gesture", ["none","translate(3px,-4px)","translate(7px,-14px)","translate(7px,-14px)","none"]
        .map(transform=>({transform})));
    } else play(".lw-gesture",[{transform:"none"},{transform:`translate(${gentle?6:-3}px,${gentle?-6:-10}px) rotate(-24deg)`},{transform:"none"}]);
    if (host.dataset.animal==="cat") play(".lw-ear", [0,-14,8,-5,0].map(a=>({transform:`rotate(${a}deg)`})));
    if (host.dataset.animal==="bruno") play(".lw-ear", [0,18,-15,12,0].map(a=>({transform:`rotate(${a}deg)`})));
    if (host.dataset.animal==="nova") play(".lw-orbit", [{transform:"rotate(0deg)"},{transform:"rotate(360deg)"}]);
  }
  function mood(id) {
    if (["night","rain"].includes(id)) return "tired";
    if (["miss","angry"].includes(id)) return "sad";
    if (["hug","kiss","love","thanks"].includes(id)) return "tender";
    return ["find","hey","wow","hmm"].includes(id) ? "surprise" : "play";
  }
  let serial = 0;
  function draw(host, id, companion, duo=false) {
    const paint = "lw-" + (++serial);
    const fur = `url(#${paint})`;
    const cast = [
      ["bunny","#ffe1ed","#ee77a7","love hug kiss thanks wave cake run"],
      ["fox","#ffda80","#ef692d","fire sun dance cup laugh magic"],
      ["owl","#cdc2ff","#6244ca","wow night coffee rain hmm"],
      ["coon","#bdd9f6","#526799","hey find flag car cash beer"],
      ["hedgehog","#ffbb80","#994d32","angry box"],
      ["bruno","#ffe3a6","#bf602c",""],
      ["panda","#ffffff","#c1cfde",""],
      ["nova","#b9fbff","#7855f4",""],
      ["cat","#94fff0","#189aaf","cat miss ten seven ball ice"]
    ];
    const [animal,light,dark] = cast.find(row => row[0] === companion) || cast.find(row => row[3].split(" ").includes(id)) || cast.at(-1);
    const bunny = animal === "bunny", owl = animal === "owl", spiky = animal === "hedgehog";
    const sad = id === "miss", frown = id === "angry", sleepy = id === "night";
    const badge = {ten:"10",seven:"7",angry:"!",wow:"!",hey:"?",hmm:"?",night:"z",laugh:"ha"}[id];
    const [x,y] = ({
      find:[62,47],night:[25,20],rain:[68,22],car:[50,81],hug:[50,24],
      fire:[73,29],miss:[64,64],sun:[71,26],run:[18,71],ice:[74,28]
    })[id] || [66,72];
    const panda = animal==="panda", dog = animal==="bruno", nova = animal==="nova";
    const ear = panda ? '<circle cx="24" cy="27" r="14" fill="#24203a"/><circle cx="23" cy="26" r="7" fill="#554760"/>'
      : dog ? '<path class="lw-ear" fill="#783727" d="M34 25Q11 17 7 39T18 63Q26 62 27 46Z"/>'
      : nova ? '<g transform="translate(30 17) scale(.75)"><g class="lw-orbit">'+star+'</g></g>'
      : bunny ? '<ellipse cx="31" cy="28" rx="10" ry="24" transform="rotate(-16 31 28)"/>'
      : animal === "coon" ? '<circle cx="28" cy="33" r="13"/>'
      : '<path class="lw-ear" d="M20 46Q13 5 25 16L46 34Z"/>';
    const eyesClosed = sleepy || ["laugh","hug","thanks","kiss"].includes(id);
    const eye = eyesClosed ? '<path d="M29 49q6 -8 12 0" fill="none" stroke="#312038" stroke-width="4" stroke-linecap="round"/>'
      : `<ellipse cx="35" cy="47" rx="${owl?9:6}" ry="${owl?10:8}" fill="#241b3d"/><circle cx="33" cy="44" r="2.6" fill="white"/>`;
    const sides = fragment => fragment + `<g transform="translate(96 0) scale(-1 1)">${fragment}</g>`;
    const face = `<g class="lw-body">
      ${id === "run" ? `<g fill="${fur}"><ellipse class="lw-step" cx="37" cy="87" rx="10" ry="7"/><ellipse class="lw-step" cx="61" cy="87" rx="10" ry="7"/></g>` : ""}
      <ellipse cx="48" cy="72" rx="23" ry="19" fill="${fur}"/>
      <ellipse cx="48" cy="74" rx="15" ry="14" fill="#fff5de"/>
      ${dog ? '<path fill="#2780ee" d="M28 62Q48 71 68 62L63 71L48 82L33 71Z"/><circle cx="48" cy="73" r="3" fill="#ffe279"/>' :
         nova ? '<path fill="#473899" d="M29 63L48 72L67 63L62 81Q48 92 34 81Z"/><g transform="translate(48 78) scale(.4)">'+star+'</g>' :
         panda ? '<path fill="#57b28c" d="M46 74Q42 64 27 69Q32 81 46 74M50 74Q54 64 69 69Q64 81 50 74"/>' : ""}
      <g class="lw-head" fill="${fur}"><g class="lw-expression-head">
        ${spiky ? '<path d="M12 49L6 31 21 34 16 14 34 23 43 6 56 22 73 11 72 29 90 26 82 52Z"/>' :
          panda || dog || nova ? sides(ear) : sides(ear+`<path fill="#ff999f" d="M24 34Q19 13 26 23L36 32Z"/>`)}
        <rect x="14" y="23" width="68" height="47" rx="24"/>
        ${dog ? '<path fill="#fff3db" d="M42 24Q48 29 54 24L59 47H37Z"/>' : ""}
        ${nova ? '<path fill="none" stroke="#ecffff" stroke-width="2.5" d="M21 39Q27 26 43 27"/>' : ""}
        <path fill="#fff6e6" d="M18 51Q22 32 48 42Q74 32 78 51C78 76 18 76 18 51"/>
        ${panda ? sides('<ellipse cx="34" cy="47" rx="11" ry="12" fill="#302943" transform="rotate(27 34 47)"/>') : ""}
        ${animal === "coon" ? sides('<ellipse cx="33" cy="47" rx="13" ry="11" fill="#47517d"/>') : ""}
        ${sides('<ellipse class="lw-cheek" cx="26" cy="56" rx="5" ry="3" fill="#ff92a1"/>')}
        <g class="lw-eyes"><g class="lw-look">${sides('<g class="lw-wink">'+eye+'</g>')}</g></g>
        ${!frown && id!=="hmm" ? sides('<path class="lw-brow" d="M29 36q5 -4 10 -2" stroke="#42243a" stroke-width="2.4" stroke-linecap="round" fill="none"/>') : ""}
        ${frown ? sides('<path stroke="#392238" stroke-width="4" d="M28 35L42 42"/>') : ""}
        ${id === "hmm" ? '<path stroke="#41284f" stroke-width="4" d="M55 36L68 30"/>' : ""}
        <path fill="${owl?"#f18d24":"#54263c"}" d="M43 51Q48 48 53 51L48 56Z"/>
        <g class="lw-mouth">${id === "laugh" || id === "wow" ? '<ellipse cx="48" cy="61" rx="6" ry="5" fill="#b23757"/>' :
          `<path d="M43 59q5 ${sad||frown?-6:5} 10 0" fill="none" stroke="#522543" stroke-width="2.8" stroke-linecap="round"/>`}
      </g></g></g>
      ${sides(`<g class="lw-paw"><g class="lw-gesture"><ellipse cx="27" cy="71" rx="8" ry="9" fill="${fur}"/><ellipse cx="27" cy="70" rx="4" ry="4" fill="#ffabb5"/></g></g>`)}
      </g>`;
    host.dataset.animal = animal;
    host.dataset.scene = id;
    host.innerHTML = `<svg viewBox="0 0 100 100" aria-hidden="true" focusable="false">
      <defs><radialGradient id="${paint}" cx=".4" cy=".2" r=".85"><stop stop-color="${light}"/><stop offset="1" stop-color="${dark}"/></radialGradient></defs>
      <ellipse cx="49" cy="91" rx="27" ry="5" fill="#261441" opacity=".15"/>
      ${id==="hug" && !duo ? `<g transform="translate(-5 24) scale(.71)"><g class="lw-close">${face}</g></g><g transform="translate(105 24) scale(-.71 .71)"><g class="lw-close">${face}</g></g>` : face}
      <g transform="translate(${x} ${y})"><g class="lw-prop">${props[id] || star}</g></g>
      ${badge ? `<g transform="translate(76 23)"><circle r="16" fill="#34255a"/><text fill="white" x="0" y="7" font-size="20" text-anchor="middle" font-weight="900">${badge}</text></g>` : ""}
      ${[12,86,52].map((cx,i)=>`<g transform="translate(${cx} ${[34,57,18][i]}) scale(.52)"><g class="lw-dust">${id==="rain" ? props.miss : id==="cake" ? `<rect width="10" height="20" fill="${["#fc4684","#66ffe2","#ffca3e"][i]}"/>` : star}</g></g>`).join("")}
    </svg>`;
    emote(host,mood(id),host.classList.contains("from-right")?-1:1,110);
  }
  function react(host) {
    if (motion.matches) return;
    const puppet = host.closest("[data-animal]");
    if (puppet) emote(puppet,mood(puppet.dataset.scene));
    host.getAnimations().filter(a => a.id === "encore").forEach(a => a.cancel());
    host.animate([{transform:"none"},{transform:"translateY(4%) scale(1.08,.84)",offset:.18},
      {transform:"translateY(-14%) rotate(-16deg) scale(1.09)",offset:.45},
      {transform:"rotate(10deg)",offset:.76},{transform:"none"}],
      {duration:620,easing:"ease-in-out",id:"encore"});
    host.querySelectorAll(".lw-dust").forEach(n => n.getAnimations().forEach(a => {a.currentTime = 0;}));
  }
  // A single cue and a reference to its row are kept for the next live turn.
  const pairKey = key && box.dataset.inboxId && box.dataset.hidden !== "1" && key + ":pair:" + box.dataset.inboxId;
  const animals = ["auto",...Object.keys(temperaments)];
  let pair = ["auto","auto"];
  try {
    const saved = pairKey && JSON.parse(localStorage.getItem(pairKey));
    if (Array.isArray(saved) && saved.length === 2 && saved.every(x => animals.includes(x))) pair = saved;
  } catch {}
  const versions = [-1,-1];
  let shared = false, saving = false, updatePicker, echoTap, waitingTap;
  const bothChosen = () => shared && pair.every(id=>id!=="auto") && box.dataset.hidden!=="1";
  function receiveCast(state, allowTap=false) {
    if (closed || box.dataset.hidden==="1" || !Array.isArray(state) || state.length!==2 ||
        !state.every(v=>Array.isArray(v) && animals.includes(v[0]) &&
          Number.isSafeInteger(v[1]) && v[1]>=0)) return;
    let changed = !shared;
    shared = true;
    for (const [i,[hero,version,tap,count]] of state.entries()) {
      if (version<=versions[i]) continue;
      versions[i] = version;
      changed ||= pair[i]!==hero;
      pair[i] = hero;
      if (allowTap && i===1 && Number.isSafeInteger(tap) && bothChosen() && !quiet()) {
        if (Number.isInteger(count) && count>=1 && count<=12 && !echoTap?.(tap,count)) {
          waitingTap = {tap,count,until:performance.now()+2200};
        }
      }
    }
    if (changed) updatePicker?.();
  }
  try { receiveCast(JSON.parse(box.dataset.livingCast || "null")); } catch {}
  async function publish(data) {
    const token = document.querySelector('meta[name="csrf-token"]')?.content;
    if (!token || closed || !shared || box.dataset.hidden==="1") throw Error();
    const controller = new AbortController();
    const timeout = setTimeout(()=>controller.abort(),8000);
    try {
      const response = await fetch("/messages/"+encodeURIComponent(box.dataset.pollUser)+"/living-cast", {
        method:"POST", signal:controller.signal, credentials:"same-origin",
        headers:{"Content-Type":"application/json","X-CSRF-Token":token,Accept:"application/json"},
        body:JSON.stringify(data)
      });
      if (!response.ok) throw Error();
      const result = await response.json();
      if (!result.ok || !result.living_cast) throw Error();
      receiveCast(result.living_cast,true);
    } finally { clearTimeout(timeout); }
  }
  const duets = [
    ["pass","ball","ball","ball","Пас у ворота","Goal rush","Футбол + гол","Football + goal"],
    ["loveletter","love","kiss","heart","Повітряний поцілунок","Flying kiss","Люблю + цілую","Love + kiss"],
    ["comfort","miss","hug","heart","Теплі обійми","Warm embrace","Сумую + обіймаю","Miss you + hugs"],
    ["dawn","sun","coffee","coffee","Ранкове кафе","Morning café","Добрий ранок + кава","Morning + coffee"],
    ["eclipse","night","sun","sun","Зміна орбіти","Orbit shift","Добраніч + ранку","Good night + morning"],
    ["duel","ice","fire","fire","Вогонь і крига","Fire and ice","Холодно + жарко","Cold + hot"],
    ["disco","dance","fire","dance","Біт удвох","Double beat","Танці + вогонь","Dance + fire"],
    ["party","cake","thanks","star","Сюрприз","Surprise","З днем народження + дякую","Happy birthday + thanks"],
    ["rainbow","rain","sun","sun","Після дощу","Sun shower","Дощ + сонце","Rain + sunshine"],
    ["toast","beer","beer","beer","Будьмо!","Cheers!","Пивко + будьмо","Beer + cheers"],
    ["victory","flag","cup","cup","Кубок перемоги","Victory lap","Україна + перемога","Ukraine + victory"],
    ["spell","magic","wow","star","Зоряний фокус","Starlight","Магія + вау","Magic + wow"],
    ["highfive","wave","wave","star","Дай п’ять","High five","Привіт + привіт","Hi + hello"],
    ["race","car","run","car","Стартуємо","Take off","BMW + погнали","BMW + let's go"],
    ["encore","dance","dance","dance","На біс","Encore","Музика + танці","Music + dance"],
    ["spark","love","love","heart","Взаємність","Together","Люблю + кохаю","Love + love"]
  ].map(([id,a,b,prop,uk,en,uaCue,enCue]) => ({id,a,b,prop,uk,en,uaCue,enCue}));
  function combo(a,b) {
    const sport = id => ["seven","ten"].includes(id) ? "ball" : id;
    a = sport(a); b = sport(b);
    return duets.find(d => (d.a === a && d.b === b) || (d.a === b && d.b === a));
  }
  function combined(text) {
    if (mode !== "all") return;
    const tokens = normalize(text).split(" ");
    let first;
    for (let i=0; i<tokens.length; i++) {
      for (let size=Math.min(longest,tokens.length-i); size; size--) {
        const hit = index.get(tokens.slice(i,i+size).join(" "));
        if (!hit) continue;
        const scene = first && combo(first,hit.id);
        if (scene) return {scene, a:first, b:hit.id};
        first = hit.id;
        i += size-1;
        break;
      }
    }
  }
  // Dialogue rules are directional. Only the current turn and a bounded state are used.
  const stories = [
    ["helloBack","wave","wave","star","Привіт у відповідь","Wave back","Привіт → Привіт","Hello → Hi"],
    ["goodDay","hmm","sun","sun","Гарні новини","Feeling good","Як ти? → Чудово","How are you? → Great"],
    ["roughDay","hmm","rain","rain","Важкий день","Rough day","Як ти? → Так собі","How are you? → Rough day"],
    ["gratitude","hug","thanks","heart","Дякую за підтримку","Thanks for caring","Я хвилююся → Я поруч → Дякую","I am nervous → I'm here → Thanks"],
    ["acceptCoffee","coffee","wave","coffee","Кава на двох","Coffee for two","Хочеш кави? → Так","Coffee? → Yes"],
    ["acceptDance","dance","dance","dance","Запрошення на танець","Dance invitation","Потанцюємо? → Залюбки","Shall we dance? → Sure"],
    ["kickoff","ball","run","ball","Початок гри","Kickoff","Зіграємо у футбол? → Давай","Football? → Sure"],
    ["acceptHug","hmm","hug","heart","Обійми за згодою","A welcome hug","Можна обійняти? → Так","Can I hug you? → Yes"],
    ["savour","coffee","thanks","heart","Смачна кава","Delicious","Де моя кава? → Тримай → Смачно","My coffee? → Here you go → Delicious"],
    ["reunion","miss","hug","heart","Зустріч","Reunion","Сумую → Я теж","Miss you → Me too"],
    ["echo","love","love","heart","Взаємність","Love returned","Люблю тебе → І я тебе","Love you → Me too"],
    ["onway","find","car","car","Вже в дорозі","On my way","Ти де? → Вже їду","Where are you? → On my way"],
    ["arrived","car","wave","star","Нарешті тут","Here at last","Вже їду → Чекаю","On my way → Waiting"],
    ["brew","sun","coffee","coffee","Час на каву","Coffee time","Доброго ранку → Де моя кава?","Morning → Where is my coffee?"],
    ["serve","coffee","coffee","coffee","Тримай чашку","Your cup","Де моя кава? → Тримай","My coffee? → Here you go"],
    ["steam","coffee","wow","fire","Обережно, гаряче","Too hot","Де моя кава? → Тримай → Гаряча!","My coffee? → Here you go → Too hot!"],
    ["rest","night","hug","star","Я поруч","By your side","Я втомилась → Я поруч","I'm tired → I'm here"],
    ["blanket","ice","hug","heart","Зігріти","Keep warm","Мені холодно → Обіймаю","I'm cold → Hugs"],
    ["assist","ball","ball","ball","В один дотик","One touch","Дай пас → Лови","Pass it → Catch"],
    ["score","ball","cup","star","Гольова передача","Assist","Дай пас → Лови → Гол!","Pass it → Catch → Goal!"],
    ["listen","hmm","hug","star","Слухаю тебе","Listening","Я хвилююся → Я поруч","I'm nervous → I'm here"],
    ["ease","hug","sun","sun","Полегшення","Relief","Я хвилююся → Я поруч → Мені вже краще","I am nervous → I'm here → I feel better"],
    ["steady","hug","hmm","star","Без поспіху","Take your time","Я хвилююся → Я поруч → Досі хвилююся","I am nervous → I'm here → Still nervous"],
    ["proud","cup","thanks","star","Пишаюся тобою","Proud of you","У мене вийшло → Пишаюся тобою","I did it → Proud of you"],
    ["shareWin","thanks","cup","cup","Спільна перемога","Shared win","У мене вийшло → Вітаю → Разом змогли","I did it → Congrats → We did it together"],
    ["peace","hmm","hug","heart","Миримося","Make up","Вибач → Все добре","Sorry → It's okay"]
  ].map(([id,a,b,prop,uk,en,uaCue,enCue])=>({id,a,b,prop,uk,en,uaCue,enCue}));
  const storyById = new Map(stories.map(s=>[s.id,s]));
  const phrases = [
    ["tired","night","я втомився|я втомилась|я втомилася|я устал|я устала|i m tired|i am tired|jestem zmęczony|jestem zmęczona"],
    ["sorry","hmm","вибач|вибач мені|пробач|прости|извини|sorry|i m sorry|przepraszam"],
    ["where","find","ти де|де ти|ты где|где ты|where are you|gdzie jesteś"],
    ["driving","car","вже їду|я вже їду|їду|уже еду|on my way|i m on my way|już jadę"],
    ["morning","sun","доброго ранку|добрий ранок|доброе утро|morning|good morning|dzień dobry"],
    ["order","coffee","де моя кава|а де моя кава|хочу кави|можна каву|где мой кофе|my coffee|where is my coffee|gdzie moja kawa"],
    ["pass","ball","дай пас|пасуй|пас мені|дай пас мне|pass it|pass the ball|podaj piłkę"],
    ["cold","ice","мені холодно|я змерзла|я змерз|мне холодно|i m cold|zimno mi"],
    ["miss","miss","я за тобою скучив|я за тобою скучила|сумую за тобою|я скучаю|i miss you|tęsknię za tobą|tęsknię"],
    ["love","love","я тебе кохаю|я тебе люблю|люблю тебе|я тебя люблю|i love you|love you|kocham cię"]
  ];
  const replies = [
    ["miss","reunion","я теж|і я|і я теж|я також|взаємно|я тоже|me too|same here|ja też"],
    ["love","echo","я теж|і я|і я тебе|я також|взаємно|я тоже|me too|you too|ja też"],
    ["where","onway","вже їду|я вже їду|їду|уже еду|on my way|i m on my way|już jadę","driving"],
    ["driving","arrived","чекаю|я чекаю|жду|waiting|i m waiting|czekam"],
    ["morning","brew","де моя кава|а де моя кава|каву|кава|где мой кофе|my coffee|where is my coffee|coffee|gdzie moja kawa","order"],
    ["order","serve","тримай|ось|ось твоя кава|держи|here you go|proszę","served"],
    ["served","steam","гаряча|гаряче|ой гаряча|горячо|too hot|горячий|gorąca"],
    ["tired","rest","я поруч|відпочинь|обіймаю|я рядом|i m here|rest up|jestem obok"],
    ["cold","blanket","обіймаю|зігрію|обнимаю|hugs|przytulam"],
    ["pass","assist","лови|тримай|catch|catch it|łap","passed"],
    ["passed","score","гол|гооол|забив|забила|goal|gol"],
    ["sorry","peace","все добре|усе добре|мир|всё хорошо|it s okay|no worries|w porządku"]
  ];
  // Resolve an answer only against the other person's recent speech act.
  // Tokens and message content are discarded after classification.
  function meaning(line,raw,prior) {
    const tokens = new Set(line.split(" "));
    const any = (...words) => words.some(word=>tokens.has(word));
    const has = terms => terms.split("|").some(term=>(" "+line+" ").includes(" "+term+" "));
    const asks = raw.includes("?") || has("можна|давай|хочеш|чи хочеш|може|можемо|let s|would you|shall we|можно|хочешь|chcesz");
    const agree = has("так|давай|згоден|згодна|авжеж|звісно|залюбки|хочу|чому б і ні|yes|sure|sounds good|please do|да|конечно|давай же|tak|jasne");
    const mutual = has("і я|я теж|я також|мені теж|мені також|взаємно|так само|навзаєм|me too|same here|likewise|я тоже|и я|взаимно|ja też|wzajemnie");
    const directed = any("тебе","тобою","тобі","тобой","тебя","you","cię","tobą");
    const coffee = any("кава","каву","кави","кавою","кавусю","еспресо","лате","капучино","coffee","latte","кофе","kawę","kawa");
    const football = any("футбол","футболу","м'яч","мяч","soccer","football","piłkę") || has("м яч");
    const hug = any("обійняти","обійму","обійми","обіймів","обіймаю","обіймашки","hug","hugs","обнять","обнимаю","przytulić");
    const dance = any("потанцюємо","танцювати","потанцювати","танець","танці","dance","dancing","потанцуем","zatańczymy");
    const care = has("поряд з тобою|я поруч|я поряд|я з тобою|можеш на мене розраховувати|відпочинь|мені можна написати|i m here|i am here|i m with you|i ve got you|я рядом|я с тобой|jestem obok");
    const delivery = any("лови","тримай","держи","catch","łap") || has("ось тобі|будь ласка ось|готово|here you go|here it is|there you go|вот тебе|proszę");
    const driving = has("в дорозі|у дорозі|вже близько|за хвилину буду|on my way|almost there|в пути|już jadę") ||
      any("їду","виїхав","виїхала","підʼїжджаю","підходжу","еду","jadę");
    const opening = (intent,id) => ({intent,cue:{id}});
    const answer = (name,intent) => {
      const scene = storyById.get(name);
      return {cue:{id:scene.b},intent,scene,depth:prior.depth+1,started:prior.started};
    };
    if (has("розійшлися|погано почуваюся|потрібна допомога|небезпека|втрата|траур|досить|залиш мене|дай спокій|відмовляюся|передумав|передумала|іншим разом|облиш|мені боляче|розлучаємося|відчепися|leave me alone|maybe later|отстань|хватит|zostaw mnie")) return {};
    if (has("він сказав|вона написала|він написав|вона сказала|ти казав|ти казала|he said|she said|you said|он сказал|она сказала")) return {};
    if (prior && !raw.includes("?")) {
      const from = prior.intent;
      if (raw.includes("🙄") || has("жартую|сарказм|just kidding|just joking|шучу|żartuję")) return {};
      if (from==="worried" && (care || has("слухаю тебе|я слухаю|я в тебе вірю|i m listening|i believe in you|я слушаю|słucham cię")))
        return answer("listen","supported");
      if (from==="supported") {
        if (has("досі хвилююся|все ще хвилююсь|мені досі страшно|still nervous|still worried|всё ещё волнуюсь|nadal się boję"))
          return answer("steady","worried");
        if (has("мені вже краще|стало легше|мені легше|я заспокоїлась|я заспокоївся|i feel better|i m calmer|мне легче|już mi lepiej"))
          return answer("ease");
      }
      if (from==="achieved" && has("вітаю|молодець|пишаюся тобою|пишаюсь тобою|congrats|congratulations|proud of you|поздравляю|gratulacje"))
        return answer("proud","praised");
      if (from==="praised" && has("разом змогли|це наша перемога|ми це зробили|we did it together|мы смогли|razem daliśmy radę"))
        return answer("shareWin");
      if (from==="where" && driving) return answer("onway","driving");
      if (from==="driving" && any("чекаю","зустрічаю","жду","waiting","czekam")) return answer("arrived");
      if (from==="served" && any("гаряча","гаряче","гарячий","пече","hot","горячо","gorąca")) return answer("steam");
      if (from==="served" && any("смачно","смачна","дякую","спасибі","thanks","delicious","спасибо","dziękuję")) return answer("savour");
      if (from==="pass" && delivery) return answer("assist","passed");
      if (from==="passed" && any("гол","гооол","забив","забила","goal","gol")) return answer("score");
      if (from==="tired" && (care || hug)) return answer("rest");
      if (from==="cold" && (hug || any("зігрію","ковдру","плед","blanket"))) return answer("blanket");
      if (from==="sorry" && has("все добре|усе добре|все гаразд|пробачаю|не ображаюсь|мир|it s okay|we re good|всё хорошо|w porządku")) return answer("peace");
      if (from==="order" && delivery) return answer("serve","served");
      if (from==="miss" && hug) return answer("reunion");
      if (from==="love" && has("і я тебе|я тебе теж|love you too|и я тебя")) return answer("echo");
      // Do not attach an unrelated object to a short agreement.
      if (tokens.size<=9 && !coffee && !dance && !football && !any("але","зате","but","но","ale","проте","тільки","завтра","tomorrow")) {
        if (mutual && (from==="miss" || from==="love")) return answer(from==="miss"?"reunion":"echo");
        if (agree && !any("інше","іншу","додому","спати","пізніше","later")) {
          if (from==="offerCoffee") return answer("acceptCoffee","order");
          if (from==="offerDance") return answer("acceptDance");
          if (from==="offerGame") return answer("kickoff","pass");
          if (from==="offerHug") return answer("acceptHug");
        }
      }
    }
    if (!raw.includes("?") && !has("жартую|сарказм|just kidding") && !raw.includes("🙄")) {
      if (has("я хвилююся|я хвилююсь|мені тривожно|мені страшно|я нервую|i m nervous|i am nervous|i m worried|я волнуюсь|я боюсь|boję się"))
        return opening("worried","hmm");
      if (has("у мене вийшло|в мене вийшло|я впорався|я впоралась|я впоралася|i did it|i made it|у меня получилось|udało mi się"))
        return opening("achieved","cup");
    }
    if (prior?.intent==="morning" && coffee) return answer("brew","order");
    if (has("де ти|ти де|where are you|где ты|ты где|gdzie jesteś")) {
      if (any("був","була","купив","купила","взяв","знайшов","працюєш","вчора","yesterday")) return {};
      return opening("where","find");
    }
    if (asks && coffee && !any("моя","my","мою","мій","mine","мені","мне")) return opening("offerCoffee","coffee");
    if (asks && dance) return opening("offerDance","dance");
    if (asks && football) return opening("offerGame","ball");
    if (asks && hug) return opening("offerHug","hmm");
    if (coffee && (asks || any("хочу","зроби","приготуй","want","poproszę"))) return opening("order","coffee");
    if (any("пасуй","пас","pass","podaj") && !any("boarding","exam","тест","пароль")) return opening("pass","ball");
    if (asks && (directed || has("чому|why|почему|dlaczego")) && any("люблю","кохаю","love","сумую","miss","скучив","скучила")) return {};
    if (asks) return;
    if (driving) return opening("driving","car");
    if (any("виснажений","виснажена","втомився","втомилася","втомилась","стомився","стомилась","змучився","змучилась","tired","exhausted","устал","устала","zmęczona","zmęczony") ||
        has("без сил|валюся з ніг|валюсь з ніг|вже сил немає|важкий день|ледве тримаюсь|worn out|long day|с ног валюсь|brak mi sił")) return opening("tired","night");
    if (any("змерзла","змерз","замерзла","замерз","мерзну","змерзаю","freezing") || has("мені холодно|i m cold|мне холодно|zimno mi")) return opening("cold","ice");
    if (any("пробач","вибач","вибачай","перепрошую","sorry","прости","извини","przepraszam")) return opening("sorry","hmm");
    if (directed && any("скучив","скучила","сумую","заскучив","заскучила","бракує","miss","missing","скучаю","tęsknię")) return opening("miss","miss");
    if (directed && any("люблю","кохаю","обожнюю","love","kocham") && !coffee && !football && !any("як","when","коли","за","якби","если","if")) return opening("love","love");
  }
  // Whole utterances only. Never scan a longer sentence for a short translated "yes".
  const meanings = ["wave","thanks","night","sun","love","miss","mutual","check","fine","hard","care","sorry","offerCoffee","agree","decline"];
  const languages = `
uk|привіт|дякую|добраніч|доброго ранку|люблю тебе|сумую за тобою|я теж|як ти|у мене все добре|важкий день|я поруч|вибач|хочеш кави|так|ні
en|hello|thanks|good night|good morning|i love you|i miss you|me too|how are you|i'm fine|rough day|i'm here|sorry|want coffee|yes|no
es|hola|gracias|buenas noches|buenos días|te amo|te extraño|yo también|cómo estás|estoy bien|día difícil|estoy contigo|perdón|quieres café|sí|no
de|hallo|danke|gute nacht|guten morgen|ich liebe dich|ich vermisse dich|ich auch|wie geht's|mir geht's gut|schwerer tag|ich bin für dich da|tut mir leid|möchtest du kaffee|ja|nein
fr|salut|merci|bonne nuit|bonjour|je t'aime|tu me manques|moi aussi|comment ça va|ça va bien|journée difficile|je suis là|pardon|tu veux un café|oui|non
pt|olá|obrigado|boa noite|bom dia|eu te amo|sinto sua falta|eu também|como você está|estou bem|dia difícil|estou com você|desculpa|quer café|sim|não
it|ciao|grazie|buonanotte|buongiorno|ti amo|mi manchi|anch'io|come stai|sto bene|giornata difficile|sono qui per te|scusa|vuoi un caffè|sì|no
pl|cześć|dzięki|dobranoc|dzień dobry|kocham cię|tęsknię za tobą|ja też|jak się masz|u mnie dobrze|ciężki dzień|jestem obok|przepraszam|chcesz kawy|tak|nie
zh|你好|谢谢|晚安|早上好|我爱你|我想你|我也是|你好吗|我很好|今天很累|我在你身边|对不起|想喝咖啡吗|好啊|不要
ja|こんにちは|ありがとう|おやすみ|おはよう|愛してる|会いたい|私も|元気|元気だよ|大変な一日だった|そばにいるよ|ごめん|コーヒー飲む|うん|いいえ
ko|안녕|고마워|잘 자|좋은 아침|사랑해|보고 싶어|나도|잘 지내|잘 지내고 있어|힘든 하루였어|내가 곁에 있어|미안해|커피 마실래|응|아니
hi|नमस्ते|धन्यवाद|शुभ रात्रि|सुप्रभात|मुझे तुमसे प्यार है|तुम्हारी याद आती है|मैं भी|कैसे हो|मैं ठीक हूँ|आज का दिन कठिन था|मैं तुम्हारे साथ हूँ|माफ़ करना|कॉफी लोगे|हाँ|नहीं
ar|مرحبا|شكرا|تصبح على خير|صباح الخير|أحبك|اشتقت لك|وأنا أيضا|كيف حالك|أنا بخير|يوم صعب|أنا معك|آسف|تريد قهوة|نعم|لا
he|שלום|תודה|לילה טוב|בוקר טוב|אני אוהב אותך|אני מתגעגע אליך|גם אני|מה שלומך|אני בסדר|יום קשה|אני איתך|סליחה|רוצה קפה|כן|לא
fa|سلام|ممنون|شب بخیر|صبح بخیر|دوستت دارم|دلم برات تنگ شده|من هم|حالت چطوره|خوبم|روز سختی بود|کنارت هستم|ببخشید|قهوه می‌خوای|بله|نه
ur|السلام علیکم|شکریہ|شب بخیر|صبح بخیر|مجھے تم سے محبت ہے|تمہاری یاد آتی ہے|میں بھی|کیسے ہو|میں ٹھیک ہوں|آج مشکل دن تھا|میں تمہارے ساتھ ہوں|معاف کرنا|کافی پیو گے|ہاں|نہیں
tr|merhaba|teşekkürler|iyi geceler|günaydın|seni seviyorum|seni özledim|ben de|nasılsın|iyiyim|zor bir gündü|yanındayım|özür dilerim|kahve ister misin|evet|hayır
id|halo|terima kasih|selamat malam|selamat pagi|aku cinta kamu|aku kangen kamu|aku juga|apa kabar|aku baik baik saja|hari yang berat|aku di sini|maaf|mau kopi|iya|tidak
vi|xin chào|cảm ơn|chúc ngủ ngon|chào buổi sáng|anh yêu em|anh nhớ em|em cũng vậy|bạn khỏe không|mình khỏe|một ngày khó khăn|mình ở bên bạn|xin lỗi|uống cà phê không|vâng|không
ru|привет|спасибо|спокойной ночи|доброе утро|я тебя люблю|скучаю по тебе|я тоже|как дела|у меня всё хорошо|тяжёлый день|я рядом|извини|хочешь кофе|да|нет
bn|হ্যালো|ধন্যবাদ|শুভ রাত্রি|সুপ্রভাত|আমি তোমাকে ভালোবাসি|তোমাকে মিস করি|আমিও|কেমন আছো|আমি ভালো আছি|আজ কঠিন দিন ছিল|আমি তোমার পাশে আছি|দুঃখিত|কফি খাবে|হ্যাঁ|না
nl|hallo|bedankt|welterusten|goedemorgen|ik hou van je|ik mis je|ik ook|hoe gaat het|het gaat goed|zware dag|ik ben er voor je|sorry|wil je koffie|ja|nee
sv|hej|tack|god natt|god morgon|jag älskar dig|jag saknar dig|jag också|hur mår du|jag mår bra|jobbig dag|jag finns här|förlåt|vill du ha kaffe|ja|nej
cs|ahoj|děkuji|dobrou noc|dobré ráno|miluji tě|chybíš mi|já taky|jak se máš|mám se dobře|těžký den|jsem tu pro tebe|promiň|chceš kávu|ano|ne
el|γεια|ευχαριστώ|καληνύχτα|καλημέρα|σ' αγαπώ|μου λείπεις|κι εγώ|τι κάνεις|είμαι καλά|δύσκολη μέρα|είμαι δίπλα σου|συγγνώμη|θέλεις καφέ|ναι|όχι
th|สวัสดี|ขอบคุณ|ฝันดี|อรุณสวัสดิ์|รักนะ|คิดถึงนะ|ฉันก็เหมือนกัน|สบายดีไหม|สบายดี|วันนี้เหนื่อยมาก|อยู่ข้างเธอนะ|ขอโทษ|เอากาแฟไหม|ใช่|ไม่
sw|habari|asante|usiku mwema|habari za asubuhi|nakupenda|ninakukosa|mimi pia|hujambo|sijambo|siku ngumu|niko pamoja nawe|samahani|unataka kahawa|ndiyo|hapana
ro|salut|mulțumesc|noapte bună|bună dimineața|te iubesc|mi-e dor de tine|și eu|ce faci|sunt bine|zi grea|sunt aici pentru tine|scuze|vrei cafea|da|nu
hu|szia|köszönöm|jó éjt|jó reggelt|szeretlek|hiányzol|én is|hogy vagy|jól vagyok|nehéz nap volt|itt vagyok neked|bocsánat|kérsz kávét|igen|nem
da|hej|tak|godnat|godmorgen|jeg elsker dig|jeg savner dig|også mig|hvordan har du det|jeg har det godt|hård dag|jeg er her for dig|undskyld|vil du have kaffe|ja|nej
pa|ਸਤ ਸ੍ਰੀ ਅਕਾਲ|ਧੰਨਵਾਦ|ਸ਼ੁਭ ਰਾਤ|ਸ਼ੁਭ ਸਵੇਰ|ਮੈਂ ਤੈਨੂੰ ਪਿਆਰ ਕਰਦਾ ਹਾਂ|ਤੇਰੀ ਯਾਦ ਆਉਂਦੀ ਹੈ|ਮੈਂ ਵੀ|ਕਿਵੇਂ ਹੋ|ਮੈਂ ਠੀਕ ਹਾਂ|ਅੱਜ ਔਖਾ ਦਿਨ ਸੀ|ਮੈਂ ਤੇਰੇ ਨਾਲ ਹਾਂ|ਮਾਫ਼ ਕਰਨਾ|ਕੌਫੀ ਪੀਓਗੇ|ਹਾਂ|ਨਹੀਂ
mr|नमस्कार|धन्यवाद|शुभ रात्री|शुभ सकाळ|माझं तुझ्यावर प्रेम आहे|तुझी आठवण येते|मी पण|कसा आहेस|मी ठीक आहे|आजचा दिवस कठीण होता|मी तुझ्यासोबत आहे|माफ कर|कॉफी घेणार|हो|नाही
te|నమస్కారం|ధన్యవాదాలు|శుభ రాత్రి|శుభోదయం|నిన్ను ప్రేమిస్తున్నాను|నువ్వు గుర్తొస్తున్నావు|నేను కూడా|ఎలా ఉన్నావు|నేను బాగున్నాను|ఇవాళ కష్టంగా ఉంది|నేను నీతో ఉన్నాను|క్షమించు|కాఫీ కావాలా|అవును|కాదు
ta|வணக்கம்|நன்றி|இனிய இரவு|காலை வணக்கம்|நான் உன்னை காதலிக்கிறேன்|உன்னை நினைக்கிறேன்|நானும்|எப்படி இருக்கிறாய்|நான் நன்றாக இருக்கிறேன்|இன்று கடினமான நாள்|நான் உன்னுடன் இருக்கிறேன்|மன்னிக்கவும்|காபி வேண்டுமா|ஆம்|இல்லை
gu|નમસ્તે|આભાર|શુભ રાત્રી|શુભ સવાર|હું તને પ્રેમ કરું છું|તારી યાદ આવે છે|હું પણ|કેમ છો|હું મજામાં છું|આજનો દિવસ મુશ્કેલ હતો|હું તારી સાથે છું|માફ કરજો|કોફી જોઈએ|હા|ના
kn|ನಮಸ್ಕಾರ|ಧನ್ಯವಾದಗಳು|ಶುಭ ರಾತ್ರಿ|ಶುಭೋದಯ|ನಾನು ನಿನ್ನನ್ನು ಪ್ರೀತಿಸುತ್ತೇನೆ|ನಿನ್ನ ನೆನಪಾಗುತ್ತಿದೆ|ನಾನೂ ಕೂಡ|ಹೇಗಿದ್ದೀಯ|ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ|ಇಂದು ಕಷ್ಟದ ದಿನ|ನಾನು ನಿನ್ನ ಜೊತೆ ಇದ್ದೇನೆ|ಕ್ಷಮಿಸು|ಕಾಫಿ ಬೇಕಾ|ಹೌದು|ಇಲ್ಲ
ml|നമസ്കാരം|നന്ദി|ശുഭ രാത്രി|സുപ്രഭാതം|ഞാൻ നിന്നെ സ്നേഹിക്കുന്നു|നിന്നെ മിസ് ചെയ്യുന്നു|ഞാനും|സുഖമാണോ|സുഖമാണ്|ഇന്ന് പ്രയാസമുള്ള ദിവസമായിരുന്നു|ഞാൻ കൂടെയുണ്ട്|ക്ഷമിക്കണം|കാപ്പി വേണോ|അതെ|ഇല്ല
ms|hai|terima kasih|selamat malam|selamat pagi|saya sayang awak|saya rindu awak|saya juga|apa khabar|saya baik|hari yang sukar|saya di sini|maaf|nak kopi|ya|tidak
tl|kumusta|salamat|magandang gabi|magandang umaga|mahal kita|miss kita|ako rin|kumusta ka|mabuti naman|mahirap na araw|nandito ako|pasensya na|gusto mo ng kape|oo|hindi
ps|سلام|مننه|شپه مو پخیر|سهار مو پخیر|مینه درسره لرم|ته مې یادېږې|زه هم|څنګه یې|زه ښه یم|سخته ورځ وه|زه درسره یم|بخښنه غواړم|قهوه غواړې|هو|نه
`.trim().split("\n").map(line=>line.split("|"));
  const lexicon = new Map();
  const wordKey = s=>normalize(s.replace(/İ/g,"i").replace(/[\u064b-\u065f\u0640]/g,""));
  function learn(word,kind) {
    const key = wordKey(word);
    if (!lexicon.has(key)) lexicon.set(key,new Set());
    lexicon.get(key).add(kind);
  }
  for (const [, ...words] of languages) words.forEach((w,i)=>learn(w,meanings[i]));
  const informal = {
    wave:"hi|hey|привітики|здоров|добрий вечір|хелоу|ку ку|йо|привіт усім|hey there|hiya|hey hey|cómo andas|приветик|siema|coucou|olá pessoal|你好呀|嗨|やあ",
    thanks:"дяки|дяк|дуже дякую|щиро дякую|спасибі тобі|thx|ty|tysm|thank u|thanks a lot|спс|огромное спасибо|dziękuję|muchas gracias|obrigada|merci beaucoup|شكراً|감사합니다|謝謝",
    check:"як справи|як ти там|як воно|як настрій|як пройшов день|як твій день|шо там|що нового|how are u|how r u|hru|how's it going|what's up|how was your day|как ты|как день|co tam|jak tam|qué tal|ça va|wie geht es dir|tudo bem|你好嗎",
    fine:"супер|чудово|норм|нормально|все ок|все супер|усе добре|все чудово|все добре|дуже добре|i'm good|all good|pretty good|great|fine|всё отлично|всё хорошо|отлично|dobrze|muy bien|très bien",
    hard:"так собі|день був важкий|важко сьогодні|день не задався|сьогодні важко|мені сумно|bad day|hard day|not great|so so|так себе|тяжелый день|kiepsko|más o menos",
    care:"я з тобою|я поряд|я тут для тебе|тримаю за тебе кулаки|i'm here for you|i've got you|я с тобой|jestem z tobą|aquí estoy",
    night:"солодких снів|добраніч тобі|гарних снів|gn|gnight|night night|споки|сладких снов|おやすみなさい",
    sun:"доброго раночку|гарного дня|gm|buen día|おはようございます",
    love:"кохаю тебе|люблю тебе дуже|ily|luv u|love u|te quiero|eu amo você|我愛你|אני אוהבת אותך",
    miss:"дуже сумую за тобою|скучив за тобою|скучила за тобою|miss u|imy|te echo de menos|我想你了",
    mutual:"я так само|і я теж|same here|me 2|тоже|moi aussi|ich dich auch",
    agree:"ага|авжеж|окей|ок|окі|окі докі|окей давай|з радістю|sure thing|yep|yup|ok|okay|давай|конечно|jasne|claro|oui volontiers",
    decline:"пас|не зараз|не сьогодні|ні дякую|може потім|nope|nah|no thanks|not now|не сейчас|nie teraz|no gracias|non merci"
  };
  for (const [kind,words] of Object.entries(informal)) for (const w of words.split("|")) learn(w,kind);
  const previewScene = {mutual:"hug",check:"hmm",fine:"sun",hard:"rain",care:"hug",sorry:"hmm",offerCoffee:"coffee"};
  // Local nearest-neighbour matching for minor spelling variations in long greetings.
  // Do not infer consent, intimacy, distress or refusal from approximate matches.
  const grams = word=>new Set(Array.from({length:word.length-2},(_,i)=>word.slice(i,i+3)));
  const samples = [...lexicon].filter(([w,k])=>w.length>=10 && k.size===1 &&
    ["thanks","wave","check","sun","night"].includes([...k][0])).map(([w,k])=>[w,grams(w),k]);
  function classify(key) {
    if (lexicon.has(key)) return lexicon.get(key);
    if (key.length<10 || key.length>48) return;
    const query = grams(key);
    let best=.73, result;
    for (const [w,features,k] of samples) {
      if (Math.abs(w.length-key.length)>1 || w[0]!==key[0]) continue;
      let common=0;
      for (const part of features) if (query.has(part)) common++;
      const score=2*common/(features.size+query.size);
      if (score<=best) continue;
      let i=0;
      while (i<w.length && w[i]===key[i]) i++;
      if (w.slice(i+Number(w.length>=key.length))!==key.slice(i+Number(key.length>=w.length))) continue;
      best=score;
      result=k;
    }
    return result;
  }
  function everyday(raw,prior) {
    const kinds=classify(wordKey(raw));
    if (!kinds) return;
    const ask=/[?？؟]/u.test(raw);
    const from=prior?.intent;
    const answer=(id,intent)=>{
      const scene=storyById.get(id);
      return {scene,cue:{id:scene.b},depth:prior.depth+1,started:prior.started,intent};
    };
    if (kinds.has("decline") || raw.includes("🙄")) return {};
    if (!ask && prior) {
      if (kinds.has("mutual") && ["love","miss"].includes(from)) return answer(from==="love"?"echo":"reunion");
      if (kinds.has("agree") && from==="offerCoffee") return answer("acceptCoffee","order");
      if (kinds.has("agree") && from==="offerGame") return answer("kickoff","pass");
      if (kinds.has("agree") && from==="offerDance") return answer("acceptDance");
      if (kinds.has("agree") && from==="offerHug" && kinds.size===1) return answer("acceptHug");
      if (kinds.has("fine") && from==="sorry") return answer("peace");
      if (kinds.has("fine") && from==="check") return answer("goodDay");
      if (kinds.has("hard") && from==="check") return answer("roughDay","worried");
      if (kinds.has("care") && from==="worried") return answer("listen","supported");
      if (kinds.has("care") && from==="tired") return answer("rest");
      if (kinds.has("thanks") && from==="served") return answer("savour");
      if (kinds.has("thanks") && from==="supported") return answer("gratitude");
      if (kinds.has("wave") && from==="hello") return answer("helloBack");
    }
    if (kinds.has("check")) return {intent:"check",cue:{id:"hmm"}};
    if (kinds.has("offerCoffee")) return {intent:"offerCoffee",cue:{id:"coffee"}};
    if (ask) return {};
    if (kinds.has("hard")) return {intent:"worried",cue:{id:"rain"}};
    if (kinds.has("sorry")) return {intent:"sorry",cue:{id:"hmm"}};
    if (kinds.has("care")) return {cue:{id:"hug"}};
    for (const id of ["wave","thanks","night","sun","love","miss"]) {
      if (kinds.has(id)) return {cue:{id},intent:({wave:"hello",sun:"morning",miss:"miss",love:"love"})[id]};
    }
  }
  // Ten families. Each expression has its own intensity, gaze and head movement.
  // Values are authored rig controls, never an assessment of the actual speaker.
  const families = [
    // actor, prop, smile, eye opening, head tilt, lift, brow
    ["sun","sun",9,1.05,9,6,-3],["thanks","heart",6,.8,12,2,-1],
    ["cup","cup",5,1,4,7,-2],["find","star",1,1.15,17,1,-4],
    ["hey","magic",0,1.32,-8,5,-6],["night","star",4,.64,6,0,1],
    ["miss","rain",-6,.72,9,-4,3],["hmm","star",-3,1.24,-9,-2,-3],
    ["angry","fire",-7,.85,-6,2,4],["rain","night",-2,.48,12,-5,3]
  ];
  const moods = `
Радість/Joy|Веселість/Amusement|Захват/Delight|Ейфорія/Euphoria|Грайливість/Playfulness|Натхнення/Inspiration|Задоволення/Satisfaction|Передчуття/Anticipation|Тріумф/Triumph|Завзяття/Enthusiasm
Ніжність/Tenderness|Вдячність/Gratitude|Симпатія/Fondness|Турбота/Care|Довіра/Trust|Захоплення/Admiration|Приязнь/Friendliness|Зворушення/Being moved|Співчуття/Compassion|Закоханість/Infatuation
Впевненість/Confidence|Рішучість/Determination|Гордість/Pride|Сміливість/Courage|Надія/Hope|Оптимізм/Optimism|Азарт/Thrill|Відвага/Boldness|Піднесення/Exhilaration|Мотивація/Motivation
Цікавість/Curiosity|Зацікавленість/Interest|Зосередженість/Focus|Замисленість/Reflection|Сумнів/Doubt|Вагання/Hesitation|Нетерпіння/Impatience|Зачарованість/Fascination|Очікування/Expectancy|Скепсис/Scepticism
Здивування/Surprise|Подив/Wonder|Приголомшення/Astonishment|Розгубленість/Confusion|Недовіра/Disbelief|Ніяковість/Awkwardness|Сором’язливість/Shyness|Збентеження/Embarrassment|Осяяння/Realisation|Благоговіння/Awe
Спокій/Calm|Полегшення/Relief|Затишок/Cosiness|Умиротворення/Serenity|Безтурботність/Ease|Розслабленість/Relaxation|Терпіння/Patience|Прийняття/Acceptance|Безпека/Safety|Мрійливість/Dreaminess
Смуток/Sadness|Туга/Longing|Самотність/Loneliness|Ностальгія/Nostalgia|Розчарування/Disappointment|Жаль/Regret|Каяття/Remorse|Вразливість/Vulnerability|Зневіра/Discouragement|Меланхолія/Melancholy
Тривога/Anxiety|Страх/Fear|Хвилювання/Nervousness|Занепокоєння/Worry|Настороженість/Wariness|Невпевненість/Insecurity|Переляк/Fright|Напруга/Tension|Зніяковіння/Fluster|Нерішучість/Indecision
Злість/Anger|Роздратування/Irritation|Обурення/Indignation|Досада/Annoyance|Образа/Hurt|Ревнощі/Jealousy|Розпач/Desperation|Невдоволення/Displeasure|Впертість/Stubbornness|Фрустрація/Frustration
Втома/Fatigue|Сонливість/Drowsiness|Виснаження/Exhaustion|Нудьга/Boredom|Байдужість/Indifference|Перевантаження/Overwhelm|Апатія/Apathy|Розсіяність/Distraction|Спустошення/Emptiness|Пересичення/Weariness
`.trim().split(/[|\n]/).map((entry,code)=>{
    const [uk,en]=entry.split("/");
    const family=Math.floor(code/10);
    const [b,prop,smile,eyes,tilt,lift,brows]=families[family];
    const power=[.84,.66,1.12,1.24,.92,.98,.74,.8,1.18,1.04][code%10];
    return {code,uk,en,b,prop,family,smile:smile*power,eyes:eyes*power,
      tilt:tilt*power*(code%2?-1:1),lift:lift*power,brows:brows*power};
  });
  function express(actor,m,delay) {
    actor.dataset.emotion=String(m.code);
    if (motion.matches || document.hidden) return;
    const duration=temperaments[actor.dataset.animal][0]*(m.family===9?1360:960);
    function move(selector,transform) {
      for(const n of actor.querySelectorAll(selector)) {
        n.getAnimations().filter(a=>a.id==="lw-expression").forEach(a=>a.cancel());
        n.style.transformOrigin="center";
        n.style.transformBox="fill-box";
        n.animate(["none",transform,transform,"none"].map(transform=>({transform})),
          {duration,delay,easing:"ease-in-out",id:"lw-expression"});
      }
    }
    move(".lw-expression-head",`translateY(${-m.lift}px) rotate(${m.tilt}deg)`);
    move(".lw-look",`translateX(${Math.sign(m.tilt)*2}px) scaleY(${m.eyes})`);
    move(".lw-brow",`translateY(${m.brows}px) rotate(${m.tilt}deg)`);
    for(const mouth of actor.querySelectorAll(".lw-mouth path"))
      mouth.setAttribute("d",`M41 59q7 ${m.smile} 14 0`);
  }
  const questions=new Map(), responses=new Map();
  // The first six rows also have translated question and reply aliases.
  const quick=`
wave|Ти вдома/Are you home|Так/Yes:52|Ні/No:50|Вже вдома/Just got home:58|Ще в дорозі/Still on my way:38|Майже/Almost:07|Чекаю тебе/Waiting for you:13
hmm|Зайнятий/Busy|Так/Yes:32|Ні/No:54|Пізніше/Later:56|Трохи/A bit:33|На роботі/At work:20|Вже вільний/Free now:51
cake|Хочеш їсти/Hungry|Так/Yes:07|Ні/No:06|Дуже/Very:36|Вже поїв/Already ate:06|Замовимо піцу/Let's order pizza:09|Ще думаю/Still thinking:79
night|Втомився/Are you tired|Так/Yes:90|Ні/No:25|Дуже/Very:92|Трохи/A bit:91|Без сил/No energy:98|Вже відпочив/Rested now:55
run|Готовий/Ready|Так/Yes:21|Ні/No:35|Майже/Almost:38|Хвилинку/One minute:77|Поїхали/Let's go:28|Завжди/Always:27
hey|Можемо поговорити/Can we talk|Так/Yes:14|Ні/No:50|Пізніше/Later:56|Я слухаю/I am listening:18|Що сталося/What happened:73|Звісно/Of course:16
find|Що робиш/What are you doing|Працюю/Working:32|Готую/Cooking:06|Гуляю/Walking:54|Лежу/Lying down:55|Читаю/Reading:37|Нічого/Nothing:93
hmm|Як твій настрій/How's your mood|Чудовий/Excellent:00|Сумно/Sad:60|Ніяк/Meh:96|Нудно/Bored:93|Злюсь/Angry:80|Настрій супер/Amazing:03
sun|Як спалось/How did you sleep|Добре/Well:53|Погано/Badly:90|Чудово/Great:06|Мало/Not enough:91|Були кошмари/Had nightmares:76|Бачив тебе уві сні/Dreamed of you:59
coffee|Що п'єш/What are you drinking|Каву/Coffee:06|Чай/Tea:52|Воду/Water:50|Какао/Cocoa:63|Сік/Juice:00|Лате/Latte:54
car|Коли будеш/When will you arrive|Скоро/Soon:24|За п'ять хвилин/In five minutes:20|За годину/In an hour:56|Вже тут/Already here:40|Запізнююсь/Running late:72|Не знаю/Don't know:43
wave|Побачимось/Will we meet|Сьогодні/Today:07|Завтра/Tomorrow:24|На вихідних/This weekend:09|Сподіваюсь/I hope so:24|Звичайно/Certainly:12|Сумніваюсь/I doubt it:34
dance|Куди підемо/Where shall we go|В кіно/To the movies:31|У парк/To the park:53|На море/To the sea:02|На танці/Dancing:04|В кафе/To a cafe:16|Додому/Home:52
ball|Зіграємо/Wanna play|Давай/Sure:26|Я готовий/I'm ready:21|Після роботи/After work:38|Ти перший/You first:04|Хочу реванш/Rematch:88|Я пас/I'll pass:57
cup|Як гра/How was the game|Перемогли/We won:08|Програли/We lost:64|Нічия/A draw:57|Було важко/It was hard:77|Я забив/I scored:22|Оце матч/What a match:42
magic|Є новини/Any news|Мене взяли/I got the job:03|Я склав/I passed:08|Поки тихо/Quiet so far:38|Є сюрприз/A surprise:04|Все змінилось/Everything changed:42|Чекаю відповідь/Waiting for a reply:70
hmm|Як робота/How's work|Завал/Swamped:95|Все за планом/On track:20|Отримав підвищення/Got promoted:22|Дістало/Fed up:99|Складно/Hard:89|Нова ідея/New idea:05
wow|Сподобалось/Did you like it|Дуже/Very much:02|Неймовірно/Incredible:41|Це шедевр/A masterpiece:49|Очікував більшого/Expected more:64|Не моє/Not my thing:94|Просто вау/Just wow:15
box|Що в коробці/What's in the box|Сюрприз/Surprise:04|Подарунок для тебе/A gift for you:10|Вгадай/Guess:30|Книжка/A book:31|Фото/Photos:63|Секрет/Secret:46
love|За ким сумуєш/Who do you miss|За тобою/You:61|За друзями/My friends:63|За родиною/My family:67|За всіма/Everyone:62|За котом/My cat:12|За домом/Home:69
hug|Потрібна підтримка/Need support|Побудь поруч/Stay with me:67|Просто послухай/Just listen:14|Мені страшно/I'm scared:71|Трохи/A little:75|Вже легше/Better now:51|Дякую тобі/Thank you:11
hmm|Що трапилось/What is wrong|Посварились/We argued:84|Забув/Forgot:97|Я помилився/I was wrong:65|Винен я/My fault:66|Не виходить/I'm stuck:68|Це несправедливо/It's unfair:82
angry|Ти сердишся/Are you angry|Ще трохи/A little still:81|Мені прикро/I'm hurt:84|Вже ні/Not anymore:51|Це дратує/It's irritating:83|Я ревную/I'm jealous:85|Набридло/Enough already:87
find|Ти впевнений/Are you sure|Абсолютно/Absolutely:20|Хочу спробувати/I want to try:23|Є сумніви/I have doubts:34|Не вірю/I don't believe it:44|Щось тут не так/Something feels off:74|Побачимо/We'll see:39
hey|Що відчуваєш/How do you feel|Я в захваті/I'm delighted:02|Я розгубився/I'm confused:43|Я ніяковію/I feel awkward:45|Мені соромно/I'm embarrassed:47|Я хвилююсь/I'm nervous:72|Я в розпачі/I'm desperate:86
sun|Які плани/Any plans|Вчуся/Studying:29|Відпочивати/Resting:55|Мрію про подорож/Dreaming of a trip:59|Біжу на тренування/Off to train:21|Без планів/No plans:54|Хочу змін/I want change:05
laugh|Чому усміхаєшся/Why are you smiling|Згадав жарт/Remembered a joke:01|Думаю про тебе/Thinking of you:19|Мене похвалили/Got a compliment:78|Зрозумів/I get it now:48|Я щасливий/I'm happy:00|Ти мене зворушила/You moved me:17
rain|Як погода/How's the weather|Дощить/Raining:69|Сонячно/Sunny:00|Гроза/Thunderstorm:74|Сніг/Snow:41|Холодно/Cold:87|Тепло/Warm:52
night|Вже спиш/Asleep yet|Ще ні/Not yet:91|Майже/Almost:55|Не спиться/Can't sleep:70|Думаю/Thinking:33|Вже засинаю/Falling asleep:53|Чекав на тебе/Waiting for you:10
`.trim().split("\n").map((line,i)=>{
    const [a,q,...answers]=line.split("|");
    const [uq,eq]=q.split("/");
    const intent="short"+i;
    for (const key of [uq,eq]) questions.set(wordKey(key),{intent,cue:{id:a}});
    const map=new Map();
    responses.set(intent,map);
    return answers.map((entry,j)=>{
      const [phrase,num]=entry.split(":");
      const [ua,ea]=phrase.split("/");
      const mood=moods[Number(num)];
      const scene={id:intent+"_"+j,a,b:mood.b,prop:mood.prop,mood,
        uk:uq+"? · "+mood.uk,en:eq+"? · "+mood.en,
        uaCue:uq+"? → "+ua,enCue:eq+"? → "+ea};
      for (const key of [ua,ea]) map.set(wordKey(key),scene);
      stories.push(scene);
      storyById.set(scene.id,scene);
      return scene;
    });
  });
  const translations=`
uk|ти вдома|зайнятий|хочеш їсти|втомився|готовий|можемо поговорити|пізніше|дуже|майже|трохи
en|are you home|busy|hungry|are you tired|ready|can we talk|later|very|almost|a bit
es|estás en casa|estás ocupado|tienes hambre|estás cansado|listo|podemos hablar|más tarde|mucho|casi|un poco
de|bist du zu hause|hast du zu tun|hast du hunger|bist du müde|bereit|können wir reden|später|sehr|fast|ein bisschen
fr|tu es chez toi|tu es occupé|tu as faim|tu es fatigué|prêt|on peut parler|plus tard|très|presque|un peu
pt|está em casa|está ocupado|está com fome|está cansado|pronto|podemos conversar|mais tarde|muito|quase|um pouco
it|sei a casa|sei occupato|hai fame|sei stanco|pronto|possiamo parlare|più tardi|molto|quasi|un po'
pl|jesteś w domu|zajęty|jesteś głodny|jesteś zmęczony|gotowy|możemy porozmawiać|później|bardzo|prawie|trochę
zh|你在家吗|忙吗|饿了吗|累吗|准备好了吗|能聊聊吗|晚点|非常|快了|有一点
ja|家にいる|忙しい|お腹すいた|疲れた|準備できた|話せる|あとで|とても|もう少しで|少し
ko|집이야|바빠|배고파|피곤해|준비됐어|얘기할 수 있어|나중에|많이|거의|조금
hi|घर पर हो|व्यस्त हो|भूख लगी है|थक गए हो|तैयार हो|बात कर सकते हैं|बाद में|बहुत|लगभग|थोड़ा
ar|هل أنت في البيت|مشغول|هل أنت جائع|هل أنت متعب|جاهز|هل يمكننا التحدث|لاحقا|جدا|تقريبا|قليلا
he|אתה בבית|עסוק|אתה רעב|אתה עייף|מוכן|אפשר לדבר|אחר כך|מאוד|כמעט|קצת
fa|خونه‌ای|سرت شلوغه|گرسنه‌ای|خسته‌ای|آماده‌ای|می‌تونیم حرف بزنیم|بعدا|خیلی|تقریبا|کمی
ur|گھر پر ہو|مصروف ہو|بھوک لگی ہے|تھک گئے ہو|تیار ہو|کیا ہم بات کر سکتے ہیں|بعد میں|بہت|تقریباً|تھوڑا
tr|evde misin|meşgul müsün|aç mısın|yorgun musun|hazır mısın|konuşabilir miyiz|sonra|çok|neredeyse|biraz
id|di rumah|sibuk|lapar|capek|siap|bisa bicara|nanti|sangat|hampir|sedikit
vi|ở nhà không|bận không|đói không|mệt không|sẵn sàng chưa|nói chuyện được không|để sau|rất|gần rồi|một chút
ru|ты дома|занят|хочешь есть|устал|готов|можем поговорить|позже|очень|почти|немного
bn|বাড়িতে আছো|ব্যস্ত|খিদে পেয়েছে|ক্লান্ত|প্রস্তুত|কথা বলতে পারি|পরে|খুব|প্রায়|একটু
nl|ben je thuis|druk|heb je honger|ben je moe|klaar|kunnen we praten|later|heel erg|bijna|een beetje
sv|är du hemma|upptagen|hungrig|är du trött|redo|kan vi prata|senare|väldigt|nästan|lite
cs|jsi doma|máš práci|máš hlad|jsi unavený|připraven|můžeme si promluvit|později|velmi|skoro|trochu
el|είσαι σπίτι|είσαι απασχολημένος|πεινάς|κουράστηκες|έτοιμος|μπορούμε να μιλήσουμε|αργότερα|πολύ|σχεδόν|λίγο
th|อยู่บ้านไหม|ยุ่งไหม|หิวไหม|เหนื่อยไหม|พร้อมไหม|คุยกันได้ไหม|ทีหลัง|มาก|เกือบแล้ว|นิดหน่อย
sw|uko nyumbani|una shughuli|una njaa|umechoka|uko tayari|tunaweza kuzungumza|baadaye|sana|karibu|kidogo
ro|ești acasă|ești ocupat|ți-e foame|ești obosit|gata|putem vorbi|mai târziu|foarte|aproape|puțin
hu|otthon vagy|elfoglalt vagy|éhes vagy|fáradt vagy|készen állsz|beszélhetünk|később|nagyon|majdnem|kicsit
da|er du hjemme|har du travlt|sulten|er du træt|klar|kan vi tale|senere|meget|næsten|lidt
pa|ਘਰ ਹੋ|ਰੁੱਝੇ ਹੋ|ਭੁੱਖ ਲੱਗੀ ਹੈ|ਥੱਕ ਗਏ ਹੋ|ਤਿਆਰ ਹੋ|ਗੱਲ ਕਰ ਸਕਦੇ ਹਾਂ|ਬਾਅਦ ਵਿੱਚ|ਬਹੁਤ|ਲਗਭਗ|ਥੋੜ੍ਹਾ
mr|घरी आहेस|कामात आहेस|भूक लागली का|थकला आहेस|तयार आहेस|आपण बोलू शकतो का|नंतर|खूप|जवळजवळ|थोडं
te|ఇంట్లో ఉన్నావా|బిజీగా ఉన్నావా|ఆకలిగా ఉందా|అలసిపోయావా|సిద్ధమా|మాట్లాడగలమా|తర్వాత|చాలా|దాదాపు|కొంచెం
ta|வீட்டில் இருக்கிறாயா|வேலையாக இருக்கிறாயா|பசிக்கிறதா|சோர்வாக இருக்கிறாயா|தயாரா|பேசலாமா|பிறகு|மிகவும்|கிட்டத்தட்ட|கொஞ்சம்
gu|ઘરે છો|વ્યસ્ત છો|ભૂખ લાગી છે|થાકી ગયા છો|તૈયાર છો|વાત કરી શકીએ|પછી|ખૂબ|લગભગ|થોડું
kn|ಮನೆಯಲ್ಲಿದ್ದೀಯಾ|ಬಿಡುವಿಲ್ಲವೇ|ಹಸಿವಾಗಿದೆಯಾ|ದಣಿದಿದ್ದೀಯಾ|ಸಿದ್ಧವೇ|ಮಾತನಾಡಬಹುದಾ|ನಂತರ|ತುಂಬಾ|ಬಹುತೇಕ|ಸ್ವಲ್ಪ
ml|വീട്ടിലാണോ|തിരക്കാണോ|വിശക്കുന്നുണ്ടോ|ക്ഷീണിച്ചോ|തയ്യാറാണോ|സംസാരിക്കാമോ|പിന്നീട്|വളരെ|ഏകദേശം|കുറച്ച്
ms|di rumah ke|sibuk ke|lapar ke|penat ke|dah bersedia|boleh kita bercakap|nanti|sangat|hampir|sikit
tl|nasa bahay ka ba|abala ka ba|gutom ka ba|pagod ka ba|handa ka na ba|puwede ba tayong mag-usap|mamaya|sobra|halos|kaunti
ps|په کور کې یې|بوخت یې|وږی یې|ستړی یې|چمتو یې|خبرې کولی شو|وروسته|ډېر|نږدې|لږ
`.trim().split("\n").map(row=>row.split("|"));
  for (const [code,...words] of translations) {
    const [yes,no]=languages.find(row=>row[0]===code).slice(-2);
    for(let i=0;i<6;i++) {
      const intent="short"+i;
      questions.set(wordKey(words[i]),{intent,cue:{id:quick[i][0].a}});
      const answers=responses.get(intent);
      answers.set(wordKey(yes),quick[i][0]);
      answers.set(wordKey(no),quick[i][1]);
      // "Later", "very", "almost", "a bit" map to different responses per question.
      for (const [column,row,slot] of [[6,1,2],[6,5,2],[7,2,2],[7,3,2],[8,0,4],[8,4,2],[9,1,3],[9,3,3]]) {
        if (row===i) answers.set(wordKey(words[column]),quick[row][slot]);
      }
    }
  }
  const variants=[
    "вдома|ти вже вдома|ти дома|дома|дома ли ты|home yet|are you at home",
    "зайнята|ти зайнятий|ти зайнята|занята|are you busy",
    "голодна|голодний|ти голодна|ти голодний|are you hungry",
    "втомилась|втомивсь|втомилася|ти втомився|ти втомилась|устала|tired",
    "готова|ти готова|ти готовий|are you ready",
    "є хвилинка|є хвилина|поговоримо|можеш говорити|got a minute",
    "що робиш зараз|шо робиш|що поробляєш|wyd|what are you up to"
  ];
  variants.forEach((row,i)=>row.split("|").forEach(w=>questions.set(wordKey(w),{intent:"short"+i,cue:{id:quick[i][0].a}})));
  function shortReply(raw,prior) {
    const key=wordKey(raw);
    if (!key || /🙄|🤡/.test(raw)) return;
    const scene=responses.get(prior?.intent)?.get(key);
    if (scene && !/[?？؟]/u.test(raw)) {
      const intent=[6,7,9].includes(scene.mood.family)?"worried":undefined;
      return {scene,intent,cue:{id:scene.b},started:prior.started,depth:prior.depth+1};
    }
    return questions.get(key);
  }
  // Optional, local relationship memory. Keep only bounded gesture counters.
  const memoryKey=pairKey && pairKey+":gestures:1";
  function recall() {
    if (!memoryKey || box.dataset.hidden==="1") return;
    try {
      const state=JSON.parse(localStorage.getItem(memoryKey));
      if (!state) return;
      if (state.until>Date.now() && Array.isArray(state.traits) && state.traits.length===3 &&
          state.traits.every(v=>Number.isInteger(v)&&v>=0&&v<=999)) return state.traits;
      localStorage.removeItem(memoryKey);
    } catch {}
  }
  function saveTraits(traits) {
    if (!memoryKey || box.dataset.hidden==="1") return;
    try {
      if (!traits) localStorage.removeItem(memoryKey);
      else localStorage.setItem(memoryKey,JSON.stringify({traits,until:Date.now()+90*86400000}));
    } catch {}
  }
  function personality(traits) {
    const count=traits.reduce((a,b)=>a+b,0);
    return {count,level:count>=24?3:count>=10?2:count>=3?1:0,
      style:traits.indexOf(Math.max(...traits))};
  }
  function remember(scene) {
    const traits=recall();
    if (!traits || !scene || mode!=="all") return;
    const style=["heart","rain","night"].includes(scene.prop) ||
      ["listen","rest","steady","roughDay"].includes(scene.id) ? 0 :
      ["ball","dance","fire","cup","magic"].includes(scene.prop)?1:2;
    if (traits[style]>=999) for(let i=0;i<3;i++) traits[i]=Math.floor(traits[i]/2);
    traits[style]++;
    saveTraits(traits);
  }
  function understand(raw, prior, side, now) {
    if (mode === "off") return {};
    const line = normalize(raw.replace(/☕/gu," кава ").replace(/⚽/gu," футбол ")
      .replace(/🤗/gu," обіймаю ").replace(/👍/gu," так "));
    if (!line || line.length>240 || /[«»“”"]/.test(raw)) return {};
    const has = alternatives => alternatives.split("|").some(s=>(" "+line+" ").includes(" "+s+" "));
    if (has("помер|померла|померли|загинув|загинула|смерть|похорон|лікарні|співчуваю|умер|умерла|died|passed away|funeral|zmarł|zmarła|жалоба|відчепись|припини|стоп|stop")) return {};
    if (mode==="all" && ["не можу заснути","я не можу заснути","не могу уснуть","i can t sleep","nie mogę zasnąć"].includes(line)) {
      return {cue:{id:"night"},intent:"tired"};
    }
    if (mode==="all") {
      const context = prior && prior.side!==side && now>=prior.time && now-prior.time<60000 &&
        now-prior.started<90000 && prior.depth<3 ? prior : null;
      const common=shortReply(raw,context) || everyday(raw,context);
      if (common) return common;
    }
    if (!["не вистачає тебе","мені не вистачає тебе","чому б і ні"].includes(line) && has("не|ні|ніколи|нет|никогда|no|not|never|don t|dont|can t|cannot|nie|nigdy")) return {};
    if (mode === "cats") return {cue:match(raw)};
    // A short follow-up from the same speaker may clarify the source of worry.
    // Keep the original deadline, without retaining the additional text.
    if (prior?.intent==="worried" && prior.side===side && !prior.bridged &&
        now>=prior.time && now-prior.time<20000 && !raw.includes("?") &&
        ["завтра іспит","завтра співбесіда","через іспит","через співбесіду","через роботу",
         "перед виступом","exam tomorrow","interview tomorrow","about work","завтра экзамен","jutro egzamin"].includes(line))
      return {bridge:true,clarification:true};
    const turn = prior && prior.side!==side && now>=prior.time && now-prior.time<60000 && now-prior.started<90000;
    const read = meaning(line,raw,turn && prior.depth<3 ? prior : null);
    if (read) return read;
    if (turn && prior.depth<3 && !raw.includes("?")) {
      const rule = replies.find(([from,,terms])=>from===prior.intent && terms.split("|").includes(line));
      if (rule) {
        const scene = storyById.get(rule[1]);
        return {cue:{id:scene.b},intent:rule[3],scene,depth:prior.depth+1,started:prior.started};
      }
    }
    if (turn && !prior.bridged && ["секунду","зачекай секундочку","хвилинку","one sec","just a moment","секунду пожалуйста","chwileczkę"].includes(line)) {
      return {bridge:true};
    }
    const phrase = phrases.find(([, ,terms])=>terms.split("|").includes(line));
    const local = !phrase && combined(line);
    const cue = phrase ? {id:phrase[1]} : match(line);
    if (!phrase && !local && cue?.id==="love" && !index.has(line) &&
        !has("тебе|тебя|you|cię")) return {};
    if (!cue) return {};
    if (cue.id==="love" && (raw.includes("?") || has("каву|шоколад|піцу|футбол|coffee|pizza|кофе|kawę"))) return {};
    const intent = phrase?.[0] || ({find:"where",sun:"morning",miss:"miss",love:"love",coffee:"order",ice:"cold"})[cue.id];
    return {cue,intent,local,scene:!local && turn && combo(prior.id,cue.id)};
  }
  const uk = document.documentElement.lang === "uk";
  const pick = (side,id) => {
    if (mode === "cats") return "cat";
    if (pair[side] !== "auto") return pair[side];
    if (shared) return (Number(box.dataset.catUser)<Number(box.dataset.inboxId)) !== !!side ? "cat" : "fox";
    if (!id) return side ? "fox" : "cat";
  };
  // The travelling object lives inside the launcher's coordinate space so it scrolls with the rows.
  // One quiet call and response per pause. Geometry, network timing and locale
  // never choose the initiator. No typing/presence events are sent.
  const habits = {
    cat:["ear-flick",".lw-ear","rotate(-22deg)","rotate(9deg)"],
    fox:["wink",".lw-wink","scaleY(.08)","scaleY(1.12)"],
    bunny:["paw-wave",".lw-gesture","translateY(-10px) rotate(-23deg)","translateY(-8px) rotate(18deg)"],
    owl:["tilt",".lw-expression-head","rotate(17deg)","rotate(-6deg)"],
    coon:["peek",".lw-look","translateX(-3px)","translateX(3px)"],
    hedgehog:["tuck",".lw-expression-head","translateY(5px) scale(.92)","translateY(-1px)"],
    bruno:["flop",".lw-ear","rotate(23deg)","rotate(-17deg)"],
    panda:["rub",".lw-gesture","translate(6px,-17px)","translate(3px,-14px)"],
    nova:["spin",".lw-orbit","rotate(120deg)","rotate(280deg)"]
  };
  let activity=0;
  function habit(actor,calm=false) {
    const [name,selector,a,b]=habits[actor.dataset.animal];
    const parts=actor.querySelectorAll(calm?".lw-expression-head":selector);
    const beats=calm ? ["none","rotate(5deg) translateY(2px)","none"] :
      ["none",a,b,name==="spin"?"rotate(360deg)":"none"];
    actor.dataset.habit=calm?"nod":name;
    for (const part of parts) {
      part.style.transformBox="fill-box";
      part.style.transformOrigin="center";
      part.animate(beats.map(transform=>({transform})),{id:"lw-habit",
        duration:780*temperaments[actor.dataset.animal][0],easing:"ease-in-out"});
      if (name==="wink" || name==="paw-wave") break;
    }
  }
  function pauseAfter(actors,calm=false) {
    if (frequency==="rare" || mode!=="all" || navigator.connection?.saveData ||
        !actors[0].closest(".moment-word")) return;
    const stamp=activity;
    const seed=Number(actors.at(-1).closest(".bubble-row")?.id.slice(4)) || 0;
    const {level,style,count}=personality(recall() || [0,0,0]);
    function improvise(actor,index) {
      habit(actor,calm);
      if (calm || !level) return;
      // Subtle flourishes only. The shared scene and tap order never change.
      const choice=(seed+count+index+actor.dataset.animal.length)%3;
      const accent=actor.querySelector([".lw-look",".lw-gesture",".lw-expression-head"][choice]);
      if (level>=2 && accent) {
        accent.style.transformOrigin="center";
        accent.style.transformBox="fill-box";
        const response=["scaleY(.25)","translateY(-5px)",`rotate(${index?-9:9}deg)`][choice];
        accent.animate(["none",response,"none"].map(transform=>({transform})),
          {id:"lw-accent",delay:level===3?220:90,duration:450,easing:"ease-in-out"});
      }
      const amplitude=level+choice+1;
      const part=actor.querySelector(".lw-body");
      const gesture=[`rotate(${amplitude}deg)`,`translateY(-${amplitude}px)`,
        `translateX(${(index?-1:1)*amplitude*.6}px) rotate(${-amplitude}deg)`][style];
      part?.animate([{transform:"none"},{transform:gesture},{transform:"none"}],
        {id:"lw-flourish",duration:520+choice*90,iterations:style===1 && level>=2?2:1,easing:"ease-in-out"});
    }
    function ready() {
      return activity===stamp && !quiet() && performance.now()>=typingUntil && actors.every(n=>{
        if (!n.isConnected) return false;
        const rect=n.getBoundingClientRect();
        return rect.height>0 && rect.bottom>0 && rect.top<innerHeight;
      });
    }
    setTimeout(()=>{
      if (!ready()) return;
      improvise(actors[0],0);
      if (actors[1]) setTimeout(()=>{ if (ready()) improvise(actors[1],1); },880);
    },actors.length===2?3580:1920);
  }
  function connectActors(one,two,scene) {
    const actors = [one,two];
    const token = document.createElement("span");
    token.className = "lw-token";
    token.setAttribute("aria-hidden","true");
    const art = {heart,star,...props};
    const exchange = {
      eclipse:[props.night,props.sun], duel:[props.fire,props.ice], rainbow:[props.miss,props.sun],
      party:[props.cake,heart], dawn:[props.sun,props.coffee], victory:[props.flag,props.cup],
      reunion:[heart,heart], echo:[heart,props.kiss], onway:[props.car,star],
      arrived:[star,heart], brew:[props.sun,props.coffee], serve:[props.coffee,heart],
      steam:[props.fire,props.ice], rest:[props.night,heart], blanket:[heart,props.sun],
      score:[props.cup,star], peace:[star,heart],
      comfort:[props.miss,heart], spell:[props.magic,star], race:[props.car,props.fire]
    }[scene.id];
    token.innerHTML = `<svg viewBox="-24 -24 48 48">${art[scene.prop]}</svg>`;
    one.append(token);
    const reverse = ["serve","onway","rest","blanket","assist","peace","listen","proud"].includes(scene.id);
    let turn = 0, flight, taps = 0;
    function celebrate(n) {
      const colors = ["#ffd464","#ff96cf","#72fadd","#b7afff"];
      for (let i=0;i<12;i++) {
        const dot = document.createElement("i");
        dot.className = "lw-comet";
        dot.style.background = colors[i%4];
        n.append(dot);
        const angle = i*Math.PI/6;
        const r = Math.min(n.clientWidth*.47,36);
        const x = Math.cos(angle)*r, y = Math.sin(angle)*r;
        const burst = dot.animate([{transform:"scale(.25)",opacity:0},
          {transform:`translate(${x*.6}px,${y*.6-8}px) scale(1)`,opacity:1,offset:.36},
          {transform:`translate(${x}px,${y+8}px) scale(.4)`,opacity:0}],
          {duration:680+(i%3)*90,easing:"ease-out"});
        burst.onfinish = ()=>dot.remove();
      }
    }
    function send() {
      if (closed || document.hidden || motion.matches || !actors.every(n=>n.isConnected)) return;
      const [sender,receiver] = (turn++ % 2 === 1) !== reverse ? [two,one] : actors;
      const a = sender.getBoundingClientRect(), b = receiver.getBoundingClientRect();
      const origin = one.getBoundingClientRect();
      const dx = b.left-a.left, dy = b.top-a.top;
      const x = a.left-origin.left, y = a.top-origin.top;
      if (!a.width || !b.width) return;
      const sign = dx < 0 ? -1 : 1;
      const pass = scene.prop === "ball", rhythm = scene.prop === "dance";
      const duration = (pass ? 810 : rhythm ? 720 : 1120) * (.8+.2*temperaments[sender.dataset.animal][0]);
      const soft = scene.prop==="heart" || scene.id==="rest";
      // Keep emotional roles fixed when tapping sends the token back.
      const roles = {
        roughDay:["attentive","sad"], gratitude:["attentive","tender"],
        listen:["sad","attentive"], steady:["attentive","sad"],
        ease:["tender","relieved"], proud:["surprise","proud"], shareWin:["proud","proud"]
      }[scene.id];
      const feeling = (actor,fallback) => roles ? roles[actor===one?0:1] : fallback;
      emote(sender,feeling(sender,soft?"tender":"play"),sign);
      // A reply changes the previous actor's expression instead of replaying sadness.
      if (soft && turn===1 && ["miss","hmm","ice"].includes(one.dataset.scene)) {
        for (const mouth of one.querySelectorAll(".lw-mouth path")) {
          mouth.setAttribute("d","M42 58q6 8 12 0");
          if (one.dataset.scene==="miss") mouth.animate([{opacity:0},{opacity:1}],
            {duration:340,delay:duration*.55,fill:"backwards",id:"lw-relief"});
        }
      }
      emote(receiver,feeling(receiver,soft?"tender":scene.id==="steam"?"surprise":"play"),-sign,duration*.55);
      if (scene.mood) {
        if (scene.mood.family>=6) emote(one,"attentive",sign);
        express(two,scene.mood,receiver===two?duration*.55:0);
      }
      // Wide messages leave no continuous corridor. Teleport between two sparks there.
      const portal = Math.abs(dy)>95 || (Math.abs(dy)>22 && Math.abs(dx)>49);
      const vertical = Math.abs(dy)>22;
      const boost = scene.id==="race" ? 0 : scene.prop==="heart" ? 9 : 4;
      const points = [];
      for (let i=0;i<=24;i++) {
        const t=i/24, arc=Math.sin(Math.PI*t);
        const rise = vertical ? 0 : rhythm ? Math.abs(Math.sin(2*Math.PI*t))*15 : arc*(pass?24:12+boost);
        const p = portal ? (t<.5 ? 0 : 1) : t;
        const steady = scene.prop==="coffee" || scene.prop==="car";
        const spin = steady ? 3*Math.sin(2*Math.PI*t) : pass ? 540*t : scene.prop==="star" ? 180*t : 15*Math.sin(2*Math.PI*t);
        const scale = .62+.55*arc;
        const opacity = Math.min(1,arc*5,portal ? Math.max(0,(Math.abs(t-.5)-.09)*5) : 1);
        points.push({transform:`translate(${x+dx*p}px,${y+dy*p-rise}px) rotate(${sign*spin}deg) scale(${scale})`,opacity});
      }
      flight?.cancel();
      flight = token.animate(points,{duration,easing:"ease-in-out",id:"lw-flight"});
      actors.forEach(n => n.querySelector("svg").getAnimations().filter(a=>a.id==="lw-catch").forEach(a=>a.cancel()));
      for (const [n,delay,dir] of [[sender,0,sign],[receiver,duration*.69,-sign]]) {
        n.querySelector("svg").animate([
          {transform:"none"},{transform:`translateY(2px) scale(1.08,.86) rotate(${-8*dir}deg)`},
          {transform:`translateY(-5px) rotate(${11*dir}deg)`},{transform:"none"}
        ],{duration:470,delay,easing:"ease-in-out",id:"lw-catch"});
      }
      if (exchange) token.querySelector("svg").innerHTML = exchange[(turn-1)%2];
      sender.classList.remove("lw-holding");
      receiver.classList.remove("lw-holding");
      flight.onfinish = () => { if (receiver.isConnected) receiver.classList.add("lw-holding"); };
    }
    const anchor = two.closest(".bubble-row");
    const tapId = Number(anchor?.id.slice(4));
    let localCount = 0, remoteCount = 0, flushTimer, sentAt = -Infinity;
    function flush() {
      if (!bothChosen() || quiet() || !anchor?.isConnected || !two.isConnected) return;
      sentAt = performance.now();
      publish({tap:tapId,count:localCount}).catch(()=>{});
    }
    function interact(local,count) {
      activity++;
      if (motion.matches || !actors.every(a=>a.isConnected)) return;
      send();
      if (local) localCount++;
      else remoteCount = count;
      const total = localCount + remoteCount;
      token.dataset.passes = String(total);
      if (taps < 3 && total >= 3) actors.forEach(celebrate);
      taps = total;
      if (local && tapId && bothChosen() && localCount<=12) {
        clearTimeout(flushTimer);
        flushTimer = setTimeout(flush,Math.max(160,550-(performance.now()-sentAt)));
      }
    }
    if (tapId) {
      echoTap = (id,count) => {
        if (id!==tapId || !two.isConnected) return false;
        if (count>remoteCount) interact(false,count);
        return true;
      };
      if (waitingTap?.tap===tapId && waitingTap.until>performance.now()) {
        echoTap(tapId,waitingTap.count);
        waitingTap = null;
      }
    }
    for (const n of actors) {
      n.dataset.duet = scene.id;
      if (n===(reverse?two:one)) n.classList.add("lw-holding");
      n.setAttribute("aria-label",uk ? scene.uk+" · Передати ще раз" : scene.en+" · Pass again");
      n.addEventListener("click",e => {
        e.stopPropagation();
        if (motion.matches) return;
        interact(true);
      });
    }
    pauseAfter(actors,scene.mood?.family>=6 || ["listen","steady","roughDay","rest","peace","gratitude"].includes(scene.id));
    // Begin after the entrance. User taps take precedence over the automatic return.
    setTimeout(()=>{ if (!turn) send(); },480);
    setTimeout(()=>{ if (turn===1 && !taps) send(); },2240);
  }
  function paired(host,a,b,scene,side=0) {
    host.replaceChildren();
    host.classList.add("lw-pair");
    const actors = [a,b].map((id,i)=>{
      const n = document.createElement("span");
      n.className = "lw-partner";
      host.append(n);
      draw(n,id,pick(i ? 1-side : side),true);
      return n;
    });
    connectActors(...actors,scene);
  }
  let latest = Number(box.dataset.lastId) || 0, nextWord = 0, wordTimer;
  let previous, nextDuo = 0;
  function textBody(row) {
    if (!row || !box.contains(row) || row.matches(".ob-row,.duel-row,.four-row")) return;
    const bubble = row.querySelector(".bubble");
    const body = bubble?.querySelector(":scope > p");
    if (!body || bubble.querySelector(".forwarded-from,.msg-edited") ||
        body.querySelector("button,a,code,q,img,audio,video") || /https?:|\|\|/i.test(body.textContent)) return;
    return body;
  }
  function space(row) {
    const body = textBody(row);
    if (!body) return;
    const bubble = body.parentElement;
    const rect = bubble.getBoundingClientRect(), bounds = row.getBoundingClientRect();
    if (rect.top < portrait.closest(".conversation-head").getBoundingClientRect().bottom ||
        rect.bottom > editor.form.getBoundingClientRect().top || rect.height < 28) return;
    const left = rect.left - bounds.left, right = bounds.right - rect.right;
    if (Math.max(left,right)<50) return;
    const fromRight = left>right;
    return {bubble,rect,fromRight,room:Math.max(left,right),start:fromRight?bounds.left:rect.right+4,
      end:fromRight?rect.left-4:bounds.right};
  }
  function actor(place) {
    const node = effect(place.bubble,"word");
    node.classList.toggle("from-right",place.fromRight);
    node.removeAttribute("aria-hidden");
    node.setAttribute("aria-label",uk ? "Оживити персонажа" : "Animate character");
    for (const event of ["pointerdown","touchstart","mousedown","dblclick"]) {
      node.addEventListener(event,e=>e.stopPropagation());
    }
    return node;
  }
  function onNew(id) {
    if (!Number.isSafeInteger(id) || id <= latest) return;
    latest = id;
    activity++;
    clearTimeout(wordTimer);
    const prior = previous;
    previous = null;
    if (quiet()) return;
    const row = document.getElementById("msg-" + id);
    if (!row?.matches(".bubble-row.bubble-new")) return;
    const body = textBody(row);
    if (!body) return;
    const now = performance.now(), side = row.matches(".mine") ? 0 : 1;
    // Use the server's message timestamps, not the arrival time of a poll batch.
    const sent = Date.parse(row.querySelector("time.bubble-time")?.dateTime || "");
    const clock = Number.isFinite(sent) ? sent : now;
    const valid = prior && textBody(prior.row) && (!prior.origin || textBody(prior.origin)) && clock>=prior.time && now-prior.seen<90000;
    const turn = understand(body.textContent,valid ? prior : null,side,clock);
    if (turn.bridge) {
      previous = {...prior,bridged:true,row:turn.clarification ? row : prior.row,origin:prior.row};
      return;
    }
    const {cue,local,scene} = turn;
    if (!cue) {
      box.querySelectorAll(".moment-word").forEach(n=>n.remove());
      return;
    }
    const continuation = turn.depth>1 && prior?.chain;
    const duet = (now>=nextDuo || continuation || (bothChosen() && frequency!=="rare")) && scene;
    const state = {row,side,id:cue.id,time:clock,seen:now,intent:turn.intent,depth:turn.depth||0,
      started:turn.started??clock,chain:!!duet};
    previous = local || (turn.depth && !turn.intent) ? null : state;
    if (!duet && now < nextWord) return;
    clearTimeout(wordTimer);
    wordTimer = setTimeout(() => {
      if (quiet()) return;
      const current = space(row);
      if (!current) return;
      const other = duet && space(prior.row);
      const across = other && current.rect.top >= other.rect.bottom &&
        current.rect.top-other.rect.bottom < 34;
      if (!across && !(duet && (turn.depth || bothChosen()) && textBody(prior.row)) && performance.now()<nextWord) return;
      echoTap = null;
      box.querySelectorAll(".moment-peek,.moment-word").forEach(n=>n.remove());
      const node = actor(current);
      if (bothChosen() && (duet || local)) node.classList.add("lw-linked");
      if (across || (duet && (turn.depth || bothChosen()) && textBody(prior.row))) remember(duet);
      if (across) {
        const first = actor(other);
        if (bothChosen()) first.classList.add("lw-linked");
        draw(first,prior.id,pick(prior.side),true);
        draw(node,cue.id,pick(side),true);
        const start = Math.max(current.start,other.start), end = Math.min(current.end,other.end);
        if (end-start >= 48 && current.rect.top-other.rect.top >= 44) {
          // Align both actors in the empty lane between opposite bubbles.
          for (const [n,slot] of [[first,other],[node,current]]) {
            n.style.right = "auto";
            const offset = Math.min(23,(end-start-48)/2) * (slot.fromRight?1:-1);
            n.style.left = ((start+end-46)/2+offset-slot.rect.left)+"px";
          }
        }
        connectActors(first,node,duet);
      } else if (duet && (turn.depth || bothChosen()) && textBody(prior.row)) {
        node.style.width = Math.min(current.room-5,98)+"px";
        paired(node,duet.a,duet.b,duet,prior.side);
        node.setAttribute("aria-label",uk ? duet.uk : duet.en);
        node.addEventListener("click",e=>{e.stopPropagation();node.firstElementChild.click();});
      } else if (local) {
        node.style.width = Math.min(current.room-5,98)+"px";
        paired(node,local.a,local.b,local.scene,side);
        node.setAttribute("aria-label",uk ? local.scene.uk : local.scene.en);
        node.addEventListener("click",e=>{e.stopPropagation();node.firstElementChild.click();});
      } else {
        draw(node,cue.id,pick(side,cue.id));
        if (turn.intent==="worried") emote(node,"sad");
        pauseAfter([node],["worried","tired","sorry","miss"].includes(turn.intent) || cue.id==="night");
        node.addEventListener("click",e => { e.stopPropagation(); react(node.firstElementChild); });
      }
      nextWord = performance.now()+intervals[frequency];
      if (duet || local) nextDuo = nextWord;
    },420);
  }
  box.addEventListener("chatack", () => onNew(Number(box.dataset.lastId)));
  box.addEventListener("chatupdate", ({detail}) => {
    if (shared && box.dataset.hidden==="1") {
      shared = false;
      pair = ["auto","auto"];
      versions.fill(-1);
      updatePicker?.();
      refresh();
    }
    receiveCast(detail.living_cast,true);
    for (const message of detail.messages || []) onNew(message.id);
  });

  // The existing dots own the peer's typing timeout. A single passing spark,
  // even when both people keep typing for a while.
  function spark() {
    const now = performance.now();
    if (mode !== "all" || now >= typingUntil || now < nextSpark || !portrait.parentElement.querySelector(".peer-typing:not([hidden])") ||
        portrait.querySelector(".moment-smile") || quiet()) return;
    const node = effect(portrait, "spark");
    node.dataset.letter = Array.from(box.dataset.selfName?.trim() || "•")[0];
    nextSpark = now + 10000;
  }
  editor.addEventListener("input", () => {
    if (editor !== document.activeElement || !editor.value.trim()) { typingUntil = 0; return; }
    activity++;
    typingUntil = performance.now() + 2800;
    spark();
  });
  const stop = () => { typingUntil = 0; };
  editor.addEventListener("blur", stop);
  editor.form.addEventListener("submit", stop);

  // Seed from rendered history. Only an increase acknowledged by the server
  // triggers a grin, never reopening a chat, removing a reaction or editing text.
  const laughs = new WeakMap();
  const count = text => Number(text?.match(/😂 (\d+)/u)?.[1] || 0);
  for (const bar of box.querySelectorAll(".bubble-reactions")) {
    laughs.set(bar.closest(".bubble-row"), count(bar.textContent));
  }
  box.addEventListener("chatupdate", ({detail}) => {
    for (const change of detail.changes || []) {
      const row = document.getElementById("msg-" + change.id);
      if (change.deleted || change.edited || change.edited_at) {
        if (previous?.row === row || previous?.origin === row) previous = null;
        if (row?.querySelector(".moment-word")) box.querySelectorAll(".moment-word").forEach(n=>n.remove());
      }
      if (change.deleted || !box.contains(row)) continue;
      const before = laughs.get(row) || 0;
      const after = count(change.reactions?.join(" "));
      laughs.set(row, after);
      if (mode !== "all" || after <= before || performance.now() < nextSmile || quiet()) continue;
      nextSmile = performance.now() + 4000;
      portrait.querySelector(".moment-spark")?.remove();
      effect(portrait, "smile");
    }
    if (detail.typing) spark();
  });

  let refreshPair;
  const tools = document.querySelector("dialog.chat-tools");
  if (tools) {
    const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
    const settings = document.createElement("details");
    settings.className = "moments-settings";
    const title = document.createElement("summary");
    title.textContent = t("Живі слова 6.0","Living Words 6.0");
    settings.append(title);
    function choice(label, values, labels, selected) {
      const line = document.createElement("label");
      const select = document.createElement("select");
      values.forEach((v,i) => select.add(new Option(labels[i],v)));
      select.value = selected;
      line.append(label, select);
      settings.append(line);
      return select;
    }
    const show = choice(t("Показувати","Show"), modes,
      t(["Усі ефекти","Лише котики","Вимкнено"],["All effects","Cats only","Off"]), mode);
    const rate = choice(t("Частота","Frequency"), Object.keys(intervals),
      t(["Рідко","Звичайна","Часто"],["Rarely","Normal","Often"]), frequency);
    rate.disabled = mode === "off";
    const names = {
      auto:t("Авто","Auto"),cat:t("Місо","Miso"),fox:t("Лис","Fox"),bunny:t("Зайчик","Bunny"),
      owl:t("Сова","Owl"),coon:t("Єнот","Raccoon"),hedgehog:t("Їжак","Hedgehog"),
      bruno:t("Бруно","Bruno"),panda:t("Панда","Panda"),nova:t("Нова","Nova")
    };
    const pairLabels = animals.map(id=>names[id]);
    const mine = choice(t("Мій герой","My companion"),animals,pairLabels,pair[0]);
    const theirs = choice(t("Співрозмовник","Chat partner"),animals,pairLabels,pair[1]);
    const syncStatus = document.createElement("small");
    syncStatus.className = "lw-sync";
    syncStatus.setAttribute("role","status");
    settings.append(syncStatus);
    const syncLabel = () => shared
      ? t("Ваш вибір бачить співрозмовник. Коли обоє виберете героя, дотики в дуеті теж передаватимуться.",
          "Your partner sees your choice. Choose both heroes to share duet taps.")
      : t("Локально на цьому пристрої","On this device only");
    syncStatus.textContent = syncLabel();
    const deck = document.createElement("section");
    deck.className = "lw-deck";
    const demo = document.createElement("button");
    demo.type = "button";
    demo.className = "lw-stage";
    const picker = document.createElement("select");
    picker.setAttribute("aria-label",t("Дуети","Duets"));
    const repertoire = [...stories,...duets];
    const search=document.createElement("input");
    search.type="search";
    search.placeholder=t("Запитання, відповідь чи емоція","Question, answer or feeling");
    search.setAttribute("aria-label",search.placeholder);
    const cards=repertoire.map(d=>({d,text:wordKey([d.uk,d.en,d.uaCue,d.enCue].join(" "))}));
    function filterCards() {
      const q=wordKey(search.value);
      const intent=questions.get(q)?.intent;
      const matches=new Set();
      if (q) for (const answers of responses.values()) {
        const response=answers.get(q);
        if (response) matches.add(response.id);
      }
      picker.replaceChildren();
      for (const {d,text} of cards) {
        if (!q || text.includes(q) || (intent && d.id.startsWith(intent+"_")) || matches.has(d.id))
          picker.add(new Option(d.mood?t(d.uaCue,d.enCue)+" · "+t(d.mood.uk,d.mood.en):t(d.uk,d.en),d.id));
      }
    }
    filterCards();
    search.addEventListener("input",()=>{filterCards();showPair();});
    search.addEventListener("keydown",e=>{if(e.key==="Enter")e.preventDefault();});
    const info = document.createElement("small");
    const recipe = document.createElement("strong");
    const label = document.createElement("span");
    label.textContent = t(stories.length+" діалогів · 100 емоцій · 16 дуетів",stories.length+" dialogues · 100 emotions · 16 duets");
    const hintTap = document.createElement("small");
    hintTap.textContent = t("Три дотики до пари відкривають зорепад","Tap the pair three times for a star shower");
    deck.append(label,search,picker,demo,recipe,hintTap,info);
    settings.append(deck);
    const memory=document.createElement("section");
    memory.className="lw-memory";
    const heading=document.createElement("strong");
    heading.textContent=t("Пам’ять цієї пари","Pair memory");
    const details=document.createElement("p");
    const toggle=document.createElement("button");
    toggle.type="button";
    memory.append(heading,details,toggle);
    settings.append(memory);
    function memoryStatus() {
      memory.hidden=!memoryKey || box.dataset.hidden==="1" || mode!=="all";
      const traits=recall();
      const {level,style,count}=personality(traits || [0,0,0]);
      const name=t(["турбота","гра","цікавість"],["care","play","curiosity"])[style];
      details.textContent=(traits?t("Спільних сцен: ","Shared scenes: ")+count+
        (level?" · "+name+" · "+level+"/3":"")+". ":"")+
        t("Лише лічильники на цьому пристрої. Скидання після 90 днів без спільних сцен.",
          "Counters on this device only. Resets after 90 days without a shared scene.");
      toggle.textContent=traits?t("Очистити й вимкнути","Clear and disable"):t("Увімкнути пам’ять","Enable memory");
      toggle.setAttribute("aria-pressed",String(!!traits));
    }
    toggle.addEventListener("click",()=>{
      saveTraits(recall()?null:[0,0,0]);
      memoryStatus();
    });

    memoryStatus();
    function showPair() {
      const active = mode === "all";
      memoryStatus();
      deck.hidden = !active;
      mine.disabled = !active || saving;
      theirs.disabled = !active || shared;
      demo.replaceChildren();
      if (!active || !settings.open || !tools.open) return;
      const d = repertoire.find(option=>option.id===picker.value);
      picker.hidden=demo.hidden=hintTap.hidden=info.hidden=!d;
      if (!d) {
        recipe.textContent=t("Збігів немає","No results");
        return;
      }
      const traits = {
        cat:t("Місо · допитливий","Miso · curious"),bruno:t("Бруно · енергійний","Bruno · energetic"),
        panda:t("Панда · спокійна","Panda · mellow"),nova:t("Нова · мрійлива","Nova · dreamy")
      };
      const who = [traits[pair[0]] || mine.selectedOptions[0].text,
        traits[pair[1]] || theirs.selectedOptions[0].text].join("  /  ");
      info.textContent = who + " · " + (storyById.has(d.id)
        ? t("Відповідайте по черзі протягом хвилини. ","Take turns within a minute.")
        : t("Напишіть разом або по черзі.","Type together or take turns."));
      demo.setAttribute("aria-label",t("Повернути пас","Pass back"));
      recipe.textContent = t(d.uaCue,d.enCue);
      hintTap.hidden = motion.matches;
      paired(demo,d.a,d.b,d);
    }
    picker.addEventListener("change",showPair);
    demo.addEventListener("click",e=>{
      if (e.target === demo) demo.firstElementChild?.click();
    });
    updatePicker = () => {
      mine.value = pair[0];
      theirs.value = pair[1];
      syncStatus.textContent = syncLabel();
      if (settings.open && tools.open) play();
      showPair();
    };
    for (const select of [mine,theirs]) select.addEventListener("change",async ()=>{
      if (shared) {
        if (select!==mine || saving) return updatePicker();
        const hero = mine.value;
        saving = true;
        mine.disabled = true;
        syncStatus.textContent = t("Зберігаємо…","Saving…");
        let failed = false;
        try { await publish({hero}); } catch { failed = true; }
        saving = false;
        if (closed) return;
        updatePicker();
        if (failed) syncStatus.textContent = t("Не вдалося зберегти. Повтори вибір.","Could not save. Choose again.");
        return;
      }
      pair = [mine.value,theirs.value];
      try { if (pairKey) localStorage.setItem(pairKey,JSON.stringify(pair)); } catch {}
      play();
      refresh();
    });
    tools.addEventListener("close",()=>{settings.open=false;demo.replaceChildren();});
    refreshPair = showPair;
    const studio = document.createElement("div");
    studio.className = "lw-studio";
    const preview = document.createElement("button");
    preview.type = "button";
    preview.className = "lw-preview";
    preview.setAttribute("aria-label",t("Повторити рух","Replay motion"));
    const lookup = document.createElement("input");
    lookup.type = "search";
    lookup.placeholder = t("Пошук фраз · 40 мов","Search phrases · 40 languages");
    lookup.setAttribute("aria-label",lookup.placeholder);
    const list = document.createElement("select");
    list.setAttribute("aria-label",t("Сцена","Scene"));
    const caption = document.createElement("p");
    caption.setAttribute("aria-live","polite");
    const hint = document.createElement("small");
    hint.textContent = t("Торкнись для повтору або проведи по персонажу", "Tap to replay or drag over the character");
    studio.append(preview, lookup, list, hint, caption);
    settings.append(studio);
    function play() {
      const scene = catalog.find(s => s.id === list.value);
      preview.hidden = list.hidden = !scene;
      hint.hidden = !scene || motion.matches;
      caption.textContent = scene ? scene.words.join(" · ") : t("Збігів немає","No results");
      if (scene) draw(preview,scene.id,pick(0,scene.id));
    }
    function filterScenes() {
      const query = normalize(lookup.value);
      list.replaceChildren();
      for (const scene of catalog) {
        const hit = scene.keys.findIndex(key => key.includes(query));
        if (hit<0) {
          const alt = [...lexicon].find(([word,kinds])=>word.includes(wordKey(lookup.value)) &&
            [...kinds].some(k=>(previewScene[k]||k)===scene.id));
          if (alt) list.add(new Option(alt[0],scene.id));
          continue;
        }

        const label = query ? scene.words[hit] : t(scene.words[0],scene.words.find(w => /^[a-z]/.test(w)));
        list.add(new Option(label,scene.id));
      }
      play();
    }
    lookup.addEventListener("input",filterScenes);
    lookup.addEventListener("keydown",e => { if (e.key === "Enter") e.preventDefault(); });
    list.addEventListener("change",play);
    // Follow a finger inside the preview only. Chat scrolling remains native.
    let tracking = false, moved = false;
    preview.addEventListener("pointerdown", e => {
      if (!e.isPrimary || motion.matches) return;
      tracking = true;
      moved = false;
      preview.setPointerCapture(e.pointerId);
    });
    preview.addEventListener("pointermove", e => {
      if (!tracking || !e.isPrimary || motion.matches) return;
      const rect = preview.getBoundingClientRect();
      const axis = v => Math.max(-1,Math.min(1,v * 2 - 1));
      const x = axis((e.clientX - rect.left) / rect.width);
      const y = axis((e.clientY - rect.top) / rect.height);
      moved = true;
      for (const head of preview.querySelectorAll(".lw-head")) head.style.rotate = x*14 + "deg";
      for (const eyes of preview.querySelectorAll(".lw-eyes")) eyes.style.translate = x*3+"px "+y*2+"px";
    });
    preview.addEventListener("lostpointercapture",() => {
      tracking = false;
      for (const part of preview.querySelectorAll(".lw-head,.lw-eyes")) {
        part.style.rotate = part.style.translate = "";
      }
    });
    preview.addEventListener("click",e => {
      if (e.detail && moved) return;
      play();
      react(preview);
    });
    settings.addEventListener("toggle",() => {
      showPair();
      if (settings.open) filterScenes();
      else {preview.replaceChildren(); lookup.value = "";}
    });
    settings.addEventListener("change", e => {
      if (e.target !== show && e.target !== rate) return;
      mode = show.value;
      frequency = rate.value;
      rate.disabled = mode === "off";
      nextWord = nextDuo = 0;
      showPair();
      play();
      try { if (key) localStorage.setItem(key, JSON.stringify({mode,frequency})); } catch {}
      refresh();
    });
    tools.insertBefore(settings, tools.querySelector(".chat-manage-row,.chat-block-link"));
  }

  function refresh() {
    previous = null;
    echoTap = waitingTap = null;
    if (closed || document.hidden || motion.matches) {
      tools?.querySelector(".lw-stage")?.replaceChildren();
    }
    if (!closed && !document.hidden) refreshPair?.();
    clearTimeout(wordTimer);
    clearTimeout(timer);
    stop();
    main.querySelectorAll(".chat-moment").forEach(n => n.remove());
    main.classList.toggle("moments-ready", enabled());
    if (enabled() && !history) timer = setTimeout(peek, 2400 + Math.random() * 1200);
  }
  function close() {
    closed = true;
    refresh();
    motion.removeEventListener("change", refresh);
  }
  box.addEventListener("chatdenied", close);
  document.addEventListener("orysa:chat-locked", close);
  window.addEventListener("orysa:depart", close);
  document.addEventListener("visibilitychange", refresh);
  motion.addEventListener("change", refresh);
  refresh();
})();
