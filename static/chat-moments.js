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
    setTimeout(() => node.remove(), kind === "peek" ? 4400 : kind === "word" ? 5500 : 3000);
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
  const normalize = value => value.normalize("NFC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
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
      ["cat","#94fff0","#189aaf","cat miss ten seven ball ice"]
    ];
    const [animal,light,dark] = cast.find(row => row[0] === companion) || cast.find(row => row[3].split(" ").includes(id));
    const bunny = animal === "bunny", owl = animal === "owl", spiky = animal === "hedgehog";
    const sad = id === "miss", frown = id === "angry", sleepy = id === "night";
    const badge = {ten:"10",seven:"7",angry:"!",wow:"!",hey:"?",hmm:"?",night:"z",laugh:"ha"}[id];
    const [x,y] = ({
      find:[62,47],night:[25,20],rain:[68,22],car:[50,81],hug:[50,24],
      fire:[73,29],miss:[64,64],sun:[71,26],run:[18,71],ice:[74,28]
    })[id] || [66,72];
    const ear = bunny ? '<ellipse cx="31" cy="28" rx="10" ry="24" transform="rotate(-16 31 28)"/>'
      : animal === "coon" ? '<circle cx="28" cy="33" r="13"/>'
      : '<path d="M20 46Q13 5 25 16L46 34Z"/>';
    const eyesClosed = sleepy || ["laugh","hug","thanks","kiss"].includes(id);
    const eye = eyesClosed ? '<path d="M29 49q6 -8 12 0" fill="none" stroke="#312038" stroke-width="4" stroke-linecap="round"/>'
      : `<ellipse cx="35" cy="47" rx="${owl?9:6}" ry="${owl?10:8}" fill="#241b3d"/><circle cx="33" cy="44" r="2.6" fill="white"/>`;
    const sides = fragment => fragment + `<g transform="translate(96 0) scale(-1 1)">${fragment}</g>`;
    const face = `<g class="lw-body">
      ${id === "run" ? `<g fill="${fur}"><ellipse class="lw-step" cx="37" cy="87" rx="10" ry="7"/><ellipse class="lw-step" cx="61" cy="87" rx="10" ry="7"/></g>` : ""}
      <ellipse cx="48" cy="72" rx="23" ry="19" fill="${fur}"/>
      <ellipse cx="48" cy="74" rx="15" ry="14" fill="#fff5de"/>
      <g class="lw-head" fill="${fur}">
        ${spiky ? '<path d="M12 49L6 31 21 34 16 14 34 23 43 6 56 22 73 11 72 29 90 26 82 52Z"/>' :
          sides(ear+`<path fill="#ff999f" d="M24 34Q19 13 26 23L36 32Z"/>`)}
        <rect x="14" y="23" width="68" height="47" rx="24"/>
        <path fill="#fff6e6" d="M18 51Q22 32 48 42Q74 32 78 51C78 76 18 76 18 51"/>
        ${animal === "coon" ? sides('<ellipse cx="33" cy="47" rx="13" ry="11" fill="#47517d"/>') : ""}
        ${sides('<ellipse cx="26" cy="56" rx="5" ry="3" fill="#ff92a1"/>')}
        <g class="lw-eyes">${sides(eye)}</g>
        ${frown ? sides('<path stroke="#392238" stroke-width="4" d="M28 35L42 42"/>') : ""}
        ${id === "hmm" ? '<path stroke="#41284f" stroke-width="4" d="M55 36L68 30"/>' : ""}
        <path fill="${owl?"#f18d24":"#54263c"}" d="M43 51Q48 48 53 51L48 56Z"/>
        ${id === "laugh" || id === "wow" ? '<ellipse cx="48" cy="61" rx="6" ry="5" fill="#b23757"/>' :
          `<path d="M43 59q5 ${sad||frown?-6:5} 10 0" fill="none" stroke="#522543" stroke-width="2.8" stroke-linecap="round"/>`}
      </g>
      ${sides(`<g class="lw-paw"><ellipse cx="27" cy="71" rx="8" ry="9" fill="${fur}"/><ellipse cx="27" cy="70" rx="4" ry="4" fill="#ffabb5"/></g>`)}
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
  }
  function react(host) {
    if (motion.matches) return;
    host.getAnimations().filter(a => a.id === "encore").forEach(a => a.cancel());
    host.animate([{transform:"none"},{transform:"translateY(4%) scale(1.08,.84)",offset:.18},
      {transform:"translateY(-14%) rotate(-16deg) scale(1.09)",offset:.45},
      {transform:"rotate(10deg)",offset:.76},{transform:"none"}],
      {duration:620,easing:"ease-in-out",id:"encore"});
    host.querySelectorAll(".lw-dust").forEach(n => n.getAnimations().forEach(a => {a.currentTime = 0;}));
  }
  // Keep only the immediately preceding live cue in memory. No transcript or draft scanning.
  const pairKey = key && box.dataset.inboxId && box.dataset.hidden !== "1" && key + ":pair:" + box.dataset.inboxId;
  const animals = ["auto","cat","fox","bunny","owl","coon","hedgehog"];
  let pair = ["auto","auto"];
  try {
    const saved = pairKey && JSON.parse(localStorage.getItem(pairKey));
    if (Array.isArray(saved) && saved.length === 2 && saved.every(x => animals.includes(x))) pair = saved;
  } catch {}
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
  const uk = document.documentElement.lang === "uk";
  const pick = (side,id) => {
    if (mode === "cats") return "cat";
    if (pair[side] !== "auto") return pair[side];
    if (!id) return side ? "fox" : "cat";
  };
  // The travelling object lives inside the launcher's coordinate space so it scrolls with the rows.
  function connectActors(one,two,scene) {
    const actors = [one,two];
    const token = document.createElement("span");
    token.className = "lw-token";
    token.setAttribute("aria-hidden","true");
    const art = {heart,star,...props};
    const exchange = {
      eclipse:[props.night,props.sun], duel:[props.fire,props.ice], rainbow:[props.miss,props.sun],
      party:[props.cake,heart], dawn:[props.sun,props.coffee], victory:[props.flag,props.cup],
      comfort:[props.miss,heart], spell:[props.magic,star], race:[props.car,props.fire]
    }[scene.id];
    token.innerHTML = `<svg viewBox="-24 -24 48 48">${art[scene.prop]}</svg>`;
    one.append(token);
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
      const [sender,receiver] = turn++ % 2 ? [two,one] : actors;
      const a = sender.getBoundingClientRect(), b = receiver.getBoundingClientRect();
      const origin = one.getBoundingClientRect();
      const dx = b.left-a.left, dy = b.top-a.top;
      const x = a.left-origin.left, y = a.top-origin.top;
      if (!a.width || !b.width) return;
      const sign = dx < 0 ? -1 : 1;
      const pass = scene.id === "pass", rhythm = scene.prop === "dance";
      const duration = pass ? 810 : rhythm ? 720 : 1120;
      // Wide messages leave no continuous corridor. Teleport between two sparks there.
      const portal = Math.abs(dy)>95 || (Math.abs(dy)>22 && Math.abs(dx)>49);
      const vertical = Math.abs(dy)>22;
      const boost = scene.id==="race" ? 0 : scene.prop==="heart" ? 9 : 4;
      const points = [];
      for (let i=0;i<=24;i++) {
        const t=i/24, arc=Math.sin(Math.PI*t);
        const rise = vertical ? 0 : rhythm ? Math.abs(Math.sin(2*Math.PI*t))*15 : arc*(pass?24:12+boost);
        const p = portal ? (t<.5 ? 0 : 1) : t;
        const spin = pass ? 540*t : scene.prop==="star" ? 180*t : 15*Math.sin(2*Math.PI*t);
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
    for (const n of actors) {
      n.dataset.duet = scene.id;
      if (n===one) n.classList.add("lw-holding");
      n.setAttribute("aria-label",uk ? scene.uk+" · Передати ще раз" : scene.en+" · Pass again");
      n.addEventListener("click",e => {
        e.stopPropagation();
        if (motion.matches) return;
        send();
        if (++taps === 3) actors.forEach(celebrate);
      });
    }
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
    const prior = previous;
    previous = null;
    if (quiet()) return;
    const row = document.getElementById("msg-" + id);
    if (!row?.matches(".bubble-row.bubble-new")) return;
    const body = textBody(row);
    if (!body) return;
    const cue = match(body.textContent);
    if (!cue) return;
    const now = performance.now(), side = row.matches(".mine") ? 0 : 1;
    const local = combined(body.textContent);
    const scene = !local && mode === "all" && prior && prior.side !== side &&
      now-prior.time < 60000 && combo(prior.id,cue.id);
    previous = local ? null : {row,side,id:cue.id,time:now};
    // One reply may finish a live scene during its solo cooldown, never a chain.
    const duet = now>=nextDuo && scene;
    if (!duet && now < nextWord) return;
    clearTimeout(wordTimer);
    wordTimer = setTimeout(() => {
      if (quiet()) return;
      const current = space(row);
      if (!current) return;
      const other = duet && space(prior.row);
      const across = other && current.rect.top >= other.rect.bottom &&
        current.rect.top-other.rect.bottom < 34;
      if (!across && performance.now()<nextWord) return;
      box.querySelectorAll(".moment-peek,.moment-word").forEach(n=>n.remove());
      const node = actor(current);
      if (across) {
        const first = actor(other);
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
      } else if (local) {
        node.style.width = Math.min(current.room-5,98)+"px";
        paired(node,local.a,local.b,local.scene,side);
        node.setAttribute("aria-label",uk ? local.scene.uk : local.scene.en);
        node.addEventListener("click",e=>{e.stopPropagation();node.firstElementChild.click();});
      } else {
        draw(node,cue.id,pick(side,cue.id));
        node.addEventListener("click",e => { e.stopPropagation(); react(node.firstElementChild); });
      }
      nextWord = performance.now()+intervals[frequency];
      if (across || local) nextDuo = nextWord;
    },420);
  }
  box.addEventListener("chatack", () => onNew(Number(box.dataset.lastId)));
  box.addEventListener("chatupdate", ({detail}) => {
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
    title.textContent = t("Живі слова 2.0","Living Words 2.0");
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
    const pairLabels = t(["Авто","Кіт","Лис","Зайчик","Сова","Єнот","Їжак"],
      ["Auto","Cat","Fox","Bunny","Owl","Raccoon","Hedgehog"]);
    const mine = choice(t("Мій герой","My companion"),animals,pairLabels,pair[0]);
    const theirs = choice(t("Співрозмовник","Chat partner"),animals,pairLabels,pair[1]);
    const deck = document.createElement("section");
    deck.className = "lw-deck";
    const demo = document.createElement("button");
    demo.type = "button";
    demo.className = "lw-stage";
    const picker = document.createElement("select");
    picker.setAttribute("aria-label",t("Дуети","Duets"));
    duets.forEach(d=>picker.add(new Option(t(d.uk,d.en),d.id)));
    const info = document.createElement("small");
    info.textContent = t("Лише в цьому чаті на цьому пристрої. Спробуйте обидві фрази разом або по черзі впродовж хвилини.",
      "Only in this chat on this device. Try both phrases together or take turns within a minute.");
    const recipe = document.createElement("strong");
    const label = document.createElement("span");
    label.textContent = t("Дуети · 16","Duets · 16");
    const hintTap = document.createElement("small");
    hintTap.textContent = t("Три дотики до пари відкривають зорепад","Tap the pair three times for a star shower");
    deck.append(label,picker,demo,recipe,hintTap,info);
    settings.append(deck);
    function showPair() {
      const active = mode === "all";
      deck.hidden = !active;
      mine.disabled = theirs.disabled = !active;
      demo.replaceChildren();
      if (!active || !settings.open || !tools.open) return;
      const d = duets[picker.selectedIndex];
      demo.setAttribute("aria-label",t("Повернути пас","Pass back"));
      recipe.textContent = t(d.uaCue,d.enCue);
      hintTap.hidden = motion.matches;
      paired(demo,d.a,d.b,d);
    }
    picker.addEventListener("change",showPair);
    demo.addEventListener("click",e=>{
      if (e.target === demo) demo.firstElementChild?.click();
    });
    for (const select of [mine,theirs]) select.addEventListener("change",()=>{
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
    lookup.placeholder = t("Пошук серед 512 фраз","Search 512 phrases");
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
        if (hit < 0) continue;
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
