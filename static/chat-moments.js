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
    if (quiet() || document.querySelector(".lw9-talk") || box.querySelector(".moment-word") || navigator.connection?.saveData || box.dataset.chatPet === "none") return;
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
  // Character sheets. All artwork and colors below are app constants. No
  // sender-provided values are interpolated into an illustration.
  const extraCast = Object.create(null);
  const families8 = [
    // Tempo, tilt, jump and the primary gesture when the characters pause.
    [1,12,6,"listen"], [.92,10,7,"nod"], [1.08,14,5,"peek"],
    [1.16,9,4,"salute"], [.86,16,6,"flap"], [1.24,13,3,"drift"],
    [1.06,8,5,"wink"], [.82,11,8,"flap"], [.93,15,7,"salute"],
    [1.11,12,6,"drift"], [1,8,4,"nod"], [1.18,10,4,"peek"]
  ];
  const castSheets = `
lynx|Рись Люкс|Lux the lynx|ffdf94|bb6131
stag|Олень Явір|Alder the stag|ffcc97|b06b4d
bear|Ведмідь Медок|Honey bear|edac79|85432b
squirrel|Білка Іскра|Ember squirrel|ffbf68|dd4422
wolf|Вовк Туман|Mist wolf|c9e6ff|435c87
badger|Борсук Кремінь|Flint badger|d9e0f2|57617c
otter|Видра Ріка|Ripple otter|ffcf92|9b533c
skunk|Скунс Бін|Bean skunk|7e7099|27203f

lion|Лев Бурштин|Amber lion|ffe392|e8861e
tiger|Тигр Манго|Mango tiger|ffce65|f66816
giraffe|Жирафа Акація|Acacia giraffe|fff390|efa337
zebra|Зебра Зіп|Zip zebra|ffffff|a1b2d5
leopard|Леопард Плямка|Dapple leopard|ffe781|e99a27
rhino|Носоріг Грім|Thunder rhino|c2d5fd|767cb3
hippo|Бегемот Лотос|Lotus hippo|ffc7e6|9866b6
elephant|Слон Блу|Blue elephant|bdeefe|637ed6

redpanda|Мала панда Жаринка|Cinder red panda|ffad74|b22d20
koala|Коала Евка|Evie koala|deeeff|8397bb
kangaroo|Кенгуру Скік|Skip kangaroo|ffda96|c07a40
sloth|Лінивець Дрім|Dream sloth|ecd49d|9c6644
lemur|Лемур Зір|Gaze lemur|ccd7f8|5a5d80
tapir|Тапір Тофі|Toffee tapir|a5adca|47465c
bat|Кажан Сутінок|Dusk bat|bb98fb|53348a
mouse|Мишка Крихта|Crumb mouse|e8dafb|9584b7

cow|Корівка Мілка|Milky cow|ffffff|d7bbaa
pig|Порося Перлик|Pearl piglet|ffe1ef|f5759c
sheep|Овечка Піна|Foam sheep|ffffff|dddef8
goat|Коза Дзвінка|Bell goat|fff4cf|ce996f
horse|Коник Вихор|Gale horse|e9b77d|96392a
donkey|Віслюк Сивко|Dusty donkey|ddeaf2|7c88a3
alpaca|Альпака Вовна|Woolly alpaca|fff4d7|d2a672
chick|Курча Пік|Pip chick|fff58c|ffb026

penguin|Пінгвін Лід|Floe penguin|6c9de7|192558
parrot|Папуга Ріо|Rio parrot|ffa880|eb2952
eagle|Орел Скеля|Cliff eagle|fffdfa|b4c2de
flamingo|Фламінго Фло|Flo flamingo|ffe0e2|ff5a8b
peacock|Павич Інді|Indie peacock|78fff0|1c56cf
toucan|Тукан Ківі|Kiwi toucan|5861a1|221946
duck|Качка Ряска|Reed duck|adffb2|148981
crane|Журавель Льон|Linen crane|ffffff|b7e1f2

whale|Кит Приплив|Tide whale|a1f7ff|2173dc
orca|Косатка Хвиля|Wave orca|646aac|1c1b47
shark|Акула Фін|Finn shark|a7dff8|4b6aa8
dolphin|Дельфін Бриз|Breeze dolphin|81f9ff|118bd0
octopus|Восьминіг Чорнило|Ink octopus|ffa8eb|a649c8
seal|Тюлень Сніжок|Snow seal|ffffff|a4d9ec
turtle|Черепаха Риф|Reef turtle|daffa0|4db977
clownfish|Рибка Корал|Coral clownfish|ffcb69|ff5e27

frog|Жабка Мох|Moss frog|ecff84|42bc53
axolotl|Аксолотль Лілі|Lily axolotl|fff1fa|f28fcd
gecko|Гекон Лайм|Lime gecko|d5ff65|40be81
croc|Крокодил Ніл|Nile croc|97f7ac|248960
cobra|Кобра Сафіра|Sapphire cobra|72e6ff|45348e
iguana|Ігуана Агава|Agave iguana|d4ff96|1cb991
chameleon|Хамелеон Призма|Prism chameleon|fff799|2cbec5
salamander|Саламандра Магма|Magma salamander|6a6091|201644

bee|Бджілка Буз|Buzz bee|fffc91|ffa523
ladybird|Сонечко Дот|Dot ladybird|ff8d91|dc154a
beetle|Жук Онікс|Onyx beetle|67dfcd|242568
dragonfly|Бабка Лазур|Azure dragonfly|88ffe6|3384de
butterfly|Метелик Віола|Viola butterfly|ffddf6|ab66f6
moth|Міль Оксамит|Velvet moth|ffeec0|e08f87
snail|Равлик Винтик|Spiral snail|e2fdb8|77c299
cricket|Цвіркун Трель|Trill cricket|e3ff5c|48933d

dragon|Дракон Рубін|Ruby dragon|ff9875|c82b55
unicorn|Єдиноріг Марево|Mirage unicorn|fffefa|c8b0ff
griffin|Грифон Аурі|Auri griffin|fff5ae|de9b45
phoenix|Фенікс Фаєр|Flare phoenix|fff84b|ff481e
yeti|Єті Крижан|Frost yeti|ffffff|8ab9e9
mermaid|Русалка Перлина|Opal mermaid|ffe9c0|f6997b
fairy|Фея Роса|Dew fairy|fff0cb|ea937a
goblin|Гоблін Трюк|Trick goblin|d8fc8b|64ab60

robot|Робот Пульс|Pulse robot|e5f8ff|7081ca
rocket|Ракета Спалах|Flash rocket|ffffff|8fc5f1
star|Зірка Сяйво|Gleam star|fffccf|ffb517
moon|Місяць Серпик|Crescent moon|ffffc6|f2bc63
sun|Сонце Промінь|Ray sun|ffff88|ffb525
planet|Планета Орбіта|Orbit planet|98ffeb|6175ed
cloud|Хмарка Злива|Shower cloud|ffffff|8fcafa
comet|Комета Стріла|Arrow comet|fffbca|f37aa2

apple|Яблуко Рум'янець|Blush apple|ffb090|e2234c
pear|Груша Дюшес|Duchess pear|fff870|9ab836
strawberry|Полуниця Джем|Jam strawberry|ff99a8|ec154e
pineapple|Ананас Санні|Sunny pineapple|fff99a|ee9d26
blueberry|Чорниця Чорнилька|Berry blueberry|c7aeff|6145b4
lemon|Лимон Цедра|Zest lemon|ffff95|ffba16
watermelon|Кавун Скибка|Slice watermelon|ffcbc3|fc385a
peach|Персик Пушок|Fuzz peach|fff0b5|fd8073

cactus|Кактус Шпичка|Spike cactus|aaf7b6|269966
mushroom|Грибочок Боровик|Button mushroom|fffaca|edb684
sprout|Паросток Ростик|Bud sprout|e4ff9a|60c84c
rose|Троянда Ружа|Rouge rose|ffc3d2|ea285c
sunflower|Соняшник Зернятко|Seed sunflower|ffcc87|b56c3e
tulip|Тюльпан Зоря|Dawn tulip|ffe1ce|f75095
clover|Конюшина Удача|Lucky clover|cbff9e|2db973
acorn|Жолудь Дубко|Oak acorn|ffdd93|c87d43`;
  castSheets.trim().split("\n\n").forEach((sheet,group)=>{
    const [pace,tilt,lift,habit]=families8[group];
    sheet.split("\n").forEach((row,i)=>{
      const [id,uk,en,hi,lo]=row.split("|");
      extraCast[id]={uk,en,light:"#"+hi,dark:"#"+lo,group,habit};
      temperaments[id]=[pace+(i-3)*.023,tilt+i%3,lift+i%2];
    });
  });
  function installHabits(table) {
    const motions={
      listen:["listen",".lw-expression-head","rotate(12deg)","rotate(-6deg)"],
      nod:["nod",".lw-expression-head","translateY(4px)","translateY(-3px)"],
      peek:["peek",".lw-look","translateX(3px)","translateX(-3px)"],
      salute:["paw-wave",".lw-gesture","translateY(-12px) rotate(-14deg)","translateY(-9px) rotate(23deg)"],
      flap:["flap",".lw-gesture","translate(-4px,-7px) rotate(24deg)","translate(1px,1px) rotate(-14deg)"],
      drift:["drift",".lw-body","translateY(-5px) rotate(-6deg)","translateY(3px) rotate(4deg)"],
      wink:["wink",".lw-wink","scaleY(.08)","scaleY(1.08)"]
    };
    for(const [id,entry] of Object.entries(extraCast)) table[id]=motions[entry.habit];
  }
  function extraArt(id,fur,scene) {
    const sheet=extraCast[id];
    if (!sheet) return;
    const {group,dark}=sheet;
    const white="#fff8eb", peach="#ff989e", cocoa="#663242", ink="#30213d", gold="#ffbc28", leaf="#198970";
    const path=(d,c=fur)=>`<path d="${d}" fill="${c}"/>`;
    const oval=(x,y,w,h,c=fur)=>`<ellipse cx="${x}" cy="${y}" rx="${w}" ry="${h}" fill="${c}"/>`;
    const dot=(x,y,r,c)=>oval(x,y,r,r,c);
    const line=(d,c=ink,w=3)=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
    const both=s=>s+`<g transform="translate(96 0) scale(-1 1)">${s}</g>`;
    const round=(x,y,w,h,r,c=fur)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}"/>`;
    const polar=(s,count)=>Array.from({length:count},(_,i)=>`<g transform="rotate(${360*i/count} 48 46)">${s}</g>`).join("");
    const diamond=(x,y,c=gold)=>path(`M${x} ${y-7}l5 7-5 7-5-7Z`,c);
    const specks=(c=white)=>dot(38,30,3,c)+dot(48,27,4,c)+dot(58,30,3,c);
    const feather=(c=fur)=>path("M35 30Q33 15 50 10L48 19Q58 12 65 15L55 29Z",c);
    const ear=(c=fur,p=peach)=>dot(25,28,13,c)+dot(25,28,8,p);
    const sharp=(c=fur,p=peach)=>path("M16 40Q10 23 18 8Q34 12 42 31Z",c)+path("M22 34L21 17Q31 21 35 30Z",p);
    const petals=(c,n=5)=>polar(oval(48,14,10,12,c),n);
    const whiskers=both(line("M22 52L8 49M24 57L10 60",cocoa,2.3));
    const muzzle=(c=white)=>oval(48,57,17,11,c);
    const mask=(c=white)=>path("M18 49Q20 29 38 36L48 43L58 36Q76 29 78 49Q77 69 48 69Q19 69 18 49Z",c);
    const tusks=both(path("M29 61Q20 64 20 52Q16 71 33 68Z",white));
    const tail=(c=fur)=>path("M61 86Q90 65 75 57Q74 47 84 52C98 62 86 91 61 86Z",c);
    const mane=(c)=>polar(dot(48,19,14,c),12);
    const wings=(c)=>both(path("M25 59Q-2 50 6 20Q8 33 18 32L35 52Z",c));
    const beak=(c=gold)=>path("M40 52Q48 45 56 52L48 58Z",c);
    const sprig=(c=leaf)=>path("M47 25Q45 3 69 7Q66 24 47 25Z",c);
    const antler=line("M34 28L20 15L18 6M25 20L11 17L7 11M24 18L29 7","#85422b",5);
    const scarf=(c)=>path("M27 64L69 64L64 72L54 78L61 88L52 89L46 77L32 72Z",c);
    const blade=(c)=>path("M23 37Q12 10 23 2Q37 7 37 35Z",c)+path("M27 30L23 10L33 31Z",peach);
    const fin=(c=fur)=>path("M32 29Q40 10 60 6Q50 13 60 29Z",c);
    const shell=(c)=>path("M10 73Q6 62 17 46L23 57L35 32L48 46L61 32L73 57L79 46Q90 62 86 73Z",c);
    const antenna=(c)=>line("M33 30Q32 17 22 13",ink,3)+dot(22,13,5,c);
    let back="",rear="",head=round(15,22,66,48,24),marks="",top="",nose="",shirt="",hand=fur,iris=ink,rx=6,ry=8;
    if(group<4 || id==="seal" || id==="yeti" || id==="unicorn") {
      marks=muzzle();
      nose=path("M42 52Q48 49 54 52Q54 57 48 57Q42 57 42 52Z",ink);
    }
    if(group===4) nose=beak();
    switch(id) {
      case "lynx":
        rear=both(sharp()+path("M18 19L11 2L23 14Z",ink)+path("M21 39L6 42L11 50L6 56L26 67Z"));
        marks+=whiskers+both(dot(22,42,3,cocoa)+dot(29,29,3,cocoa)); break;
      case "stag":
        rear=both(antler+path("M35 39Q10 41 8 24Q26 22 35 39Z"));
        marks+=specks()+both(dot(24,49,2,white)); shirt=scarf(leaf); break;
      case "bear":
        rear=both(ear(fur,"#8d4529")); marks=muzzle("#ffdda8"); nose=oval(48,53,7,4,ink);
        shirt=scarf("#ec5541"); rx=5;ry=6; break;
      case "squirrel":
        back=path("M52 84C115 97 95 16 74 33Q63 45 78 48Q89 68 52 84Z")+line("M69 79Q96 72 84 45",white,4);
        rear=both(sharp()); marks=both(oval(30,54,15,13,"#fff0cb"))+muzzle()+line("M48 27V38",white,6);
        nose=beak(cocoa); break;
      case "wolf":
        rear=both(sharp(fur,"#394467")); marks=mask()+path("M32 25L48 45L64 25Z","#455783"); shirt=scarf("#34c9d6"); break;
      case "badger":
        rear=both(ear(white,ink)); marks=both(path("M29 23Q18 33 15 54Q19 62 31 66L43 50L35 25Z",ink)+dot(35,47,10,white))+muzzle(); break;
      case "otter":
        back=tail(); rear=both(ear(fur,cocoa)); marks=mask("#ffdfb4")+whiskers; shirt=diamond(48,80,"#48e3c4"); ry=6; break;
      case "skunk":
        back=path("M60 90C108 85 97 22 74 15C87 42 64 52 60 90Z")+line("M76 74Q92 57 83 29",white,6);
        rear=both(ear()); marks=path("M38 23L48 8L57 22L49 32L52 61L43 61L48 32Z",white)+muzzle()+both(dot(35,47,9,white));break;
      case "lion":
        rear=mane("#d95619")+both(ear(fur,cocoa));marks+=whiskers;top=feather("#f26f1d");shirt=diamond(48,79,gold);break;
      case "tiger":
        rear=both(ear(ink,white));marks+=both(path("M17 36L29 43L15 42M15 46L28 49L16 53M35 23L41 36L42 23Z",ink))+path("M44 22H52L48 37Z",ink);break;
      case "giraffe":
        rear=both(line("M33 30L29 10","#f8c54c",7)+dot(29,10,6,cocoa)+path("M31 36Q7 36 5 19Q26 16 31 36Z"));
        marks=both(path("M19 33L26 26L32 30L26 37Z",cocoa)+dot(21,48,5,cocoa))+muzzle("#ffe7bc"); nose=both(dot(44,54,2,cocoa)); break;
      case "zebra":
        rear=both(sharp(white,ink))+feather(ink); marks+=both(path("M17 35L30 42L15 43M15 45L27 50L16 53M31 24L39 34L38 22Z",ink)); top=path("M36 18L45 34L58 21L68 18L56 8Z",ink);break;
      case "leopard":
        rear=both(ear(ink,gold));marks+=both(line("M24 43Q16 45 22 51M30 29Q35 22 38 29",ink,4)+dot(24,58,3,ink))+dot(48,30,4,cocoa);back=tail();break;
      case "rhino":
        rear=both(sharp(fur,"#616299"));marks=muzzle("#d7d9f4");nose=both(dot(42,55,2,ink));
        top=path("M39 32Q48 32 48 7Q63 24 55 34Z",white)+path("M43 51L48 36L54 51Z",white);break;
      case "hippo":
        rear=both(ear());marks=oval(48,59,31,14,"#f4b8db");nose=both(oval(40,54,3,2,cocoa));rx=5;ry=6;break;
      case "elephant":
        rear=both(oval(18,43,17,25)+oval(18,43,11,16,"#ee92af"));
        marks=tusks; nose=path("M42 51V73C42 86 64 84 64 69Q57 63 56 71L54 50Z")+line("M46 64H52M46 69H53","#4973bd",2);break;
      case "redpanda":
        rear=both(sharp(white,cocoa));marks=both(path("M21 34L38 27L27 39Z M15 46L27 52L36 68L20 61Z",white))+muzzle();
        back=tail("#cf4b23");hand=cocoa;break;
      case "koala":
        rear=both(dot(18,31,17)+dot(18,31,12,white));marks="";nose=oval(48,50,6,8,ink);shirt=path("M46 82Q52 62 68 72Q56 85 46 82Z",leaf); break;
      case "kangaroo":
        rear=both(blade(fur)); marks=mask("#ffe7bf");shirt=path("M36 75Q48 84 60 75Q56 95 36 75Z","#b77145");back=tail(); break;
      case "sloth":
        marks=oval(48,47,29,21,"#fff0c5")+both(path("M16 56Q27 33 39 38Q50 44 27 65Z","#9f6338"));rx=5;ry=6;hand="#7e4936";break;
      case "lemur":
        rear=both(sharp(white,"#766190")); marks=both(dot(35,46,13,ink)+dot(35,46,10,"#ffce5d"))+muzzle();
        back=tail(white)+line("M78 81L86 88M82 70L91 73M81 57L88 55",ink,5);break;
      case "tapir":
        rear=both(ear(white,ink));marks=both(dot(35,47,9,white));nose=path("M41 45H55L59 58Q48 64 37 58Z","#d4ada2")+both(dot(45,54,2,ink));hand=white;break;
      case "bat":
        rear=both(sharp(fur,"#cb86c7"));back=both(path("M35 59Q21 46 3 39L4 74Q19 63 20 78Q33 66 36 78Z",dark));
        marks=mask("#e2cdff");nose=beak("#dd5e9c")+both(path("M38 58L42 65L44 58Z",white));break;
      case "mouse":
        rear=both(dot(21,25,17)+dot(21,25,12,peach));nose=dot(48,53,4,"#ff7197");marks+=whiskers;back=line("M63 83Q91 83 88 69Q84 61 80 68",peach,4);break;
      case "cow":
        rear=both(path("M36 28Q18 35 20 7Q25 19 39 15Z",gold)+path("M23 40Q4 39 5 23Q21 21 29 32Z",ink));
        marks=path("M17 37Q21 21 41 22Q43 50 16 48Z",ink)+dot(35,47,9,white)+muzzle("#ffaebd");nose=both(dot(43,54,2,cocoa));shirt=scarf("#ee4544")+dot(48,77,6,gold);break;
      case "pig":
        rear=both(sharp(fur,"#f65c84"));top=path("M16 30Q2 20 18 13L31 25Z","#fd8bb5");marks="";nose=oval(48,54,9,5,"#ec5c84")+both(dot(45,54,1.8,cocoa));break;
      case "sheep":
        rear=mane(white);head=oval(48,48,27,23,"#bb815c");
        top=both(oval(17,43,10,6,"#82563c")+dot(32,27,8,white))+dot(48,24,10,white);marks=muzzle("#edbfd1");hand="#a76549";break;
      case "goat":
        rear=both(path("M24 32Q8 21 26 6Q20 23 40 26Z","#936646")+oval(16,36,12,6));marks+=path("M41 65L48 79L57 65Z",white);shirt=scarf("#d7522c")+dot(48,79,5,gold);break;
      case "horse":
        rear=both(sharp(fur,cocoa));top=path("M15 44Q16 6 68 17L50 30L52 22L28 37L31 30Z","#622f28");
        marks=line("M48 27V53","#ffe5b0",9)+muzzle("#e6af86"); nose=both(dot(42,55,2,ink));hand="#6f4136";break;
      case "donkey":
        rear=both(blade(fur));marks=muzzle();nose=both(dot(42,55,2,ink));top=feather("#444059");shirt=scarf("#df744a");break;
      case "alpaca":
        rear=both(blade(fur)); head=oval(48,48,30,24);marks=muzzle("#ffeabc");
        top=both(dot(26,33,8,white)+dot(36,26,10,white))+dot(48,27,8,white);shirt=scarf("#159ca2");break;
      case "chick":
        top=feather("#ffa70e");marks=both(line("M18 39L29 35",gold,4));nose=beak("#f57916");hand="#fff081";break;
      case "penguin":
        marks=mask();shirt=scarf("#ff355f");back=both(oval(25,72,12,15));break;
      case "parrot":
        top=feather("#e53339");marks=mask("#ffeb8e");nose=path("M40 52Q50 40 58 54L50 53L46 59Z",ink);hand="#16cab2";back=wings("#118acc");break;
      case "eagle":
        top=both(path("M10 26L42 36L40 42L27 34Z","#85614e"));nose=path("M40 50Q49 43 58 55L52 53L46 59Z",gold);hand="#754736";back=wings("#754736");break;
      case "flamingo":
        rear=path("M32 32Q44 8 65 8Q55 13 55 30Z");nose=beak(white)+path("M42 54L54 54L48 59Z",ink);hand="#ff739b";shirt=both(line("M42 82V94","#da3c78",3));break;
      case "peacock":
        rear=both(oval(18,34,16,25,leaf)+dot(14,29,9,gold)+dot(14,29,6,"#137fbb")+oval(36,18,11,16,"#12ad89")+dot(36,14,6,"#1658ab"));
        marks=mask();top=both(line("M48 27L42 9","#05389e",2)+dot(42,9,5,"#029dc2"));break;
      case "toucan":
        marks=mask();nose=path("M38 52Q49 40 59 52L80 57Q50 61 38 52Z",gold)+path("M71 54L83 57L73 59Z",ink);shirt=scarf("#ec4f2f");break;
      case "duck":
        top=feather("#16b470");nose=oval(48,54,12,4,"#ffa62c");shirt=scarf(white);hand="#6e432e";break;
      case "crane":
        top=dot(48,22,10,"#fa3247")+both(line("M14 35L27 47L21 61",ink,5));nose=beak("#dd753c");hand=ink;back=wings(white);break;
      case "whale":
        rear=both(line("M48 27Q47 3 33 11","#19bcea",5)+dot(30,14,4,"#5de9ff"))+dot(48,6,4,"#8cefff");
        marks=path("M16 49Q48 63 80 49Q76 69 48 70Q20 69 16 49Z",white);back=tail(); break;
      case "orca":
        rear=fin()+both(oval(17,55,12,8));marks=both(oval(32,43,12,10,white))+muzzle(); hand=ink;break;
      case "shark":
        rear=fin(); marks=mask()+both(path("M37 55L41 66L44 55Z",white)+line("M20 39L23 47M24 37L27 44",dark,2));break;
      case "dolphin":
        head=oval(48,44,32,25);marks=muzzle("#b3fbff")+oval(48,52,10,4,"#6bd8ea");
        rear=path("M35 23Q46 10 68 14L58 25Z");back=both(path("M26 64L5 82Q24 86 37 66Z"));break;
      case "octopus":
        head=oval(48,40,33,30);marks=specks("#ffd3fc")+both(dot(22,35,4,white));
        back=both(line("M31 53Q17 92 9 68M42 65Q31 97 19 80",dark,8));nose=oval(48,54,5,4,"#db65ae"); break;
      case "seal":
        head=oval(48,45,32,25);marks=muzzle("#cfe4f1")+whiskers;back=tail();top=dot(48,14,11,"#f43f72")+line("M40 11L54 18",gold,4);break;
      case "turtle":
        rear=shell("#346f48")+both(line("M12 69L22 47M19 69L26 61","#80c557",4));marks=both(dot(21,43,4,dark)+dot(24,34,2,dark))+specks("#64a857");shirt=diamond(48,79,"#c9b97b");break;
      case "clownfish":
        rear=both(path("M27 48L6 30Q-2 44 6 61Z",ink)+path("M26 48L8 36L8 56Z",gold));
        marks=both(line("M30 26Q20 46 30 65",ink,12)+line("M30 26Q20 46 30 65",white,8));break;
      case "frog":
        rear=both(dot(29,29,16));marks=both(dot(33,43,12,white))+muzzle("#edffb1");rx=7;ry=9;break;
      case "axolotl":
        rear=both(path("M26 57Q-2 66 8 48Q-6 36 13 34Q2 15 18 19L34 40Z","#ff4b92")+line("M20 47L7 39M23 39L13 24M21 53L10 56","#ffb4c7",3));marks=specks(white);break;
      case "gecko":
        back=tail();marks=both(dot(34,46,11,gold)+dot(23,35,5,"#27ba7d")+dot(43,28,3,leaf));rx=4;ry=9;break;
      case "croc":
        rear=both(dot(31,24,12));marks=oval(48,58,30,13,"#cbf492")+both(dot(43,53,2,leaf)+path("M29 58L34 69L38 58Z",white));break;
      case "cobra":
        rear=oval(48,44,45,35,"#503698")+both(line("M20 29Q5 46 20 57",gold,5));marks=mask("#9deff2")+diamond(48,30);rx=4;break;
      case "iguana":
        rear=path("M15 52L9 26L24 32L18 12L37 23L48 4L58 23L78 12L72 32L88 26L79 50Z","#ff8a38");
        marks=both(dot(23,54,6,gold))+specks(leaf);back=tail();break;
      case "chameleon":
        back=line("M62 81Q92 95 91 63Q86 44 81 61Q81 70 88 66",leaf,7);
        rear=fin("#b683fb");marks=both(dot(33,46,14,"#14748e")+dot(33,46,11,"#c5ff72"));rx=6;ry=7;break;
      case "salamander":
        marks=both(oval(35,44,12,11,gold)+dot(19,47,3,gold)+dot(41,28,4,gold))+muzzle("#ffd258");
        back=tail();hand=gold;break;
      case "bee":
        rear=both(antenna(ink));back=wings("#bfedfc");marks=both(path("M31 25L18 44L24 27M42 22L37 32L34 24Z",ink));
        shirt=round(33,72,30,6,3,ink)+round(36,82,24,4,2,ink);break;
      case "ladybird":
        rear=both(antenna(ink));back=both(oval(22,61,19,25,"#ef2857")+dot(12,50,5,ink)+dot(15,71,6,ink));
        marks=mask()+both(dot(31,30,5,ink))+dot(48,28,4,ink);hand=ink;break;
      case "beetle":
        rear=path("M37 28L30 4L45 15L48 3L51 15L66 4L59 28Z",ink);
        marks=mask("#a3ede5")+line("M15 43L45 31L48 40L51 31L81 43",ink,3);hand=ink;break;
      case "dragonfly":
        back=both(oval(22,31,17,26,"#71ddec")+oval(19,62,14,19,"#84c5f1"));
        marks=both(dot(32,46,13,"#2572a4")+dot(32,46,11,"#affffa"));rx=7;ry=9;break;
      case "butterfly":
        rear=both(antenna("#af56e7"));back=both(path("M41 49Q-4-24 4 37Q6 51 19 52Q-10 83 27 81Z","#9750cf")+oval(17,29,9,13,"#ff8cbb")+dot(14,68,7,gold));
        marks=mask("#fbcdff")+diamond(48,29,"#ef609e"); break;
      case "moth":
        rear=both(path("M37 29L12 16L24 15L20 4L39 15Z",cocoa));back=wings("#ffe9ba")+both(line("M8 33L14 42L21 40",cocoa,4));
        marks=both(dot(34,47,12,cocoa)+dot(34,47,10,"#ffc683"));rx=7;ry=9;break;
      case "snail":
        rear=both(line("M30 35L21 12",dark,6)+dot(21,12,7));
        back=dot(74,63,21,"#fb9150")+line("M79 80Q98 62 80 54Q71 51 75 64Q81 71 83 62",white,4);break;
      case "cricket":
        rear=both(line("M39 34Q23 10 8 11",leaf,3));back=both(line("M29 82L11 55L7 76",dark,6));
        marks=both(oval(35,47,10,13,"#edffa9"))+path("M42 23L48 42L54 23Z",leaf);rx=4;break;
      case "dragon":
        rear=both(path("M29 34Q11 20 18 5Q23 19 39 13Z",gold)+path("M20 38L6 17L7 48L23 53Z","#932351"));
        marks=muzzle("#ffb7a3")+diamond(48,29)+both(dot(43,53,2,cocoa));back=wings("#c32e47");break;
      case "unicorn":
        rear=both(sharp(white,"#fbb5fc"));top=feather("#7eb8ff")+path("M16 46Q23 11 58 24Q41 33 16 46Z","#fe8ddb")+path("M41 28L49 1L56 27Z",gold)+line("M45 16L52 13M43 22L54 18",white,2);iris="#5145a0";break;
      case "griffin":
        rear=both(sharp(fur,cocoa));back=wings("#bd7436");marks=mask()+both(path("M19 30L42 36L33 25Z",cocoa));nose=beak("#e87524");break;
      case "phoenix":
        rear=path("M19 45L2 9L26 19L29 4L38 23L54 1L61 22L87 5L83 43Z","#ef4520");
        back=wings("#ff7c2f");marks=mask("#ffec93");nose=beak(cocoa);top=path("M35 17L48 35L57 12L48 23Z","#fe6b22");break;
      case "yeti":
        rear=mane(white)+both(path("M35 30Q15 20 16 4Q20 16 34 14Z","#5db8f0"));
        marks=mask("#68bae7");top=feather(white);hand=white;break;
      case "mermaid":
        rear=round(8,11,80,69,33,"#1b9bab");top=path("M12 44Q17 11 52 12L70 22L42 29L21 44L22 34Z","#1b9bab")+both(dot(19,54,4,white))+diamond(66,25,"#ff709c");
        shirt=scarf("#28b295");back=path("M61 89Q80 65 80 80L93 72Q90 97 61 89Z",leaf);break;
      case "fairy":
        rear=dot(48,29,28,"#ffbc5b")+dot(67,14,13,"#ffcb68")+both(path("M26 42L2 31L21 54Z"));
        back=wings("#b1eeff");top=path("M15 44Q17 11 57 16Q53 26 37 31L39 23Z",gold)+diamond(66,21,"#f8559e");shirt=scarf("#cd7fff");break;
      case "goblin":
        rear=both(path("M27 33L1 18L7 44L26 52Z")+path("M20 36L8 27L14 44Z",leaf));top=feather("#603557")+both(dot(11,45,4,gold));
        marks=both(path("M34 63L37 53L42 63Z",white));shirt=scarf("#69437d");break;
      case "robot":
        rear=both(round(8,34,16,23,5,dark))+line("M48 23V9",ink,5)+dot(48,10,7,"#fa5887");
        head=round(14,22,68,48,15);marks=round(20,32,56,26,10,"#20326b");iris="#61faff";shirt=round(36,73,24,10,4,ink)+dot(43,78,3,"#67ffac");break;
      case "rocket":
        rear=path("M20 37Q23 15 48 2Q73 15 76 37Z","#ff4959")+both(path("M20 43L3 69L30 64Z","#ff435c"));
        head=round(17,23,62,49,15);marks=round(23,34,50,23,12,"#a9f6ff");shirt=path("M35 75H61L48 96Z",gold);break;
      case "star":
        head=path("M48 4L62 28L93 34L72 56L78 84L48 70L18 84L24 56L3 34L34 28Z");marks=diamond(48,28,white);break;
      case "moon":
        rear=path("M65 10Q32 22 66 55L92 54Q75 92 26 72Q-7 32 30 13Q44 6 65 10Z","#eda952");
        head=oval(45,46,32,28);marks=dot(28,31,6,"#f4ca73")+dot(57,26,4,white)+diamond(78,21,"#f3b831");break;
      case "sun":
        rear=polar(path("M37 21L48 2L60 21Z","#ff8e27"),12);head=dot(48,46,33);marks=specks("#fff9ba");break;
      case "planet":
        head=dot(48,45,33);rear=line("M14 54Q-5 49 7 65Q17 74 75 39Q103 18 80 23L69 25","#ffc057",7);
        marks=line("M19 63Q52 65 79 32","#ffc057",5)+mask("#92ebdc")+dot(64,27,6,"#8f87fa");break;
      case "cloud":
        rear=dot(48,27,20)+both(dot(25,42,21));head=round(7,34,82,35,17);
        marks=both(dot(26,31,6,white));shirt=diamond(48,80,"#53b2ff");break;
      case "comet":
        rear=path("M19 46L54 8L50 25L95 5L75 29L93 24L76 56Z","#ff6271")+path("M33 40L83 15L66 41Z","#ffe68e");head=dot(44,47,30);marks=diamond(66,33,white);break;
      case "apple":
        head=path("M48 26C-2 4 8 81 48 69C88 81 98 4 48 26Z");top=line("M48 28L42 8",cocoa,5)+sprig();marks=oval(28,32,6,4,white);break;
      case "pear":
        head=path("M48 13Q60 13 65 28C116 83 -20 83 31 28Q36 13 48 13Z");top=line("M48 19L51 5",cocoa,5)+sprig();marks=both(dot(31,60,2,"#a2842b"));break;
      case "strawberry":
        head=path("M48 74C-5 57 9 6 48 19C87 6 101 57 48 74Z");top=path("M48 24L20 28L32 16L25 9L43 14L48 4L53 14L71 9L64 16L76 28Z",leaf);marks=both(oval(22,40,2,4,white)+oval(31,58,2,3,white))+oval(48,33,2,4,white);break;
      case "pineapple":
        head=round(16,22,64,50,19);rear=path("M32 36L16 10L36 18L36 3L48 13L60 2L60 18L80 10L64 36Z",leaf);
        marks=both(line("M31 23L19 35M42 23L16 49M18 30L30 41M19 49L38 68","#eba02b",2));break;
      case "blueberry":
        head=dot(48,44,33);top=path("M26 12L39 17L46 6L56 18L70 11L61 26L48 32L34 26Z","#4e388b");marks=mask("#caaffe");break;
      case "lemon":
        head=path("M6 45Q6 37 16 37C24 16 67 12 80 37Q99 41 80 53C69 76 27 76 16 54Q6 52 6 45Z");top=sprig();marks=both(dot(18,47,3,white));break;
      case "watermelon":
        head=path("M4 28H92Q88 76 48 76Q8 76 4 28Z",leaf)+path("M8 26H88Q84 70 48 70Q12 70 8 26Z",white)+path("M12 24H84Q80 67 48 67Q16 67 12 24Z");
        marks=both(oval(24,35,2,4,ink)+oval(42,30,2,4,ink));hand=leaf;break;
      case "peach":
        head=path("M48 26C28 4 -21 43 48 73C117 43 68 4 48 26Z");top=both(sprig())+line("M48 25Q40 28 44 36","#ed7862");break;
      case "cactus":
        head=round(21,13,54,59,25);rear=both(line("M29 62Q8 61 8 36",dark,12));
        marks=both(line("M33 28L30 21M39 24L40 17M18 50L11 44",white,2));top=dot(65,18,10,"#fc4f92")+dot(65,18,5,gold);break;
      case "mushroom":
        head=round(20,30,56,42,15);top=path("M5 32C8-5 88-5 91 32Q48 38 5 32Z","#ee3958")+both(dot(25,23,7,white))+dot(48,14,8,white);break;
      case "sprout":
        top=both(sprig())+line("M48 32V17",leaf);shirt=path("M27 72H69L62 92H34Z","#cf5d36");hand=leaf;break;
      case "rose":
        rear=polar(dot(48,23,15,"#c91651"),8);head=dot(48,45,29);
        marks=line("M24 27Q57 37 62 18L45 28L37 15","#da215c",5);hand=leaf;break;
      case "sunflower":
        rear=petals("#ffbb1b",12);head=dot(48,46,30);marks=specks("#8f4a23");hand=leaf;break;
      case "tulip":
        head=path("M14 9L35 25L48 5L61 25L82 9Q90 73 48 73Q6 73 14 9Z");
        marks=both(line("M34 26L18 13","#ec5166",4));hand=leaf;break;
      case "clover":
        rear=polar(dot(41,19,12,leaf)+dot(55,19,12,leaf),4);head=dot(48,46,28);marks=diamond(48,29,white);break;
      case "acorn":
        head=oval(48,47,29,28);top=line("M48 21L56 5",cocoa,6)+path("M11 33Q14 11 48 11Q82 11 85 33Z","#93512d")+both(line("M31 17L25 24M40 17L34 24","#d39165",3));break;
    }
    const closed=["night","laugh","hug","thanks","kiss"].includes(scene);
    const eye=closed?line("M29 48Q35 40 41 48",ink,4):oval(35,46,rx,ry,iris)+dot(33,43,2.4,"white");
    const brow=scene==="angry"?"M28 34L41 40":scene==="hmm"?"M29 39L40 34":"M30 36Q35 32 40 35";
    const cheeks=both('<g class="lw-cheek">'+oval(26,55,5,2.8,"#ff8599")+'</g>');
    const mouth=scene==="laugh"||scene==="wow"?oval(48,61,5,4,"#9f3759"):
      line("M42 59q6 "+(scene==="miss"||scene==="angry"?-5:6)+" 12 0",ink,2.7);
    const paws=both('<g class="lw-paw"><g class="lw-gesture">'+
      (group===4||group===7?path("M33 67Q21 55 14 79Q31 82 33 67Z",hand):
      oval(27,71,8,9,hand)+oval(27,71,4,4,group>=9?white:peach))+'</g></g>');
    const feet=scene==="run"?'<g class="lw-step">'+oval(36,87,9,6,hand)+'</g><g class="lw-step">'+oval(60,87,9,6,hand)+'</g>':"";
    return `<g class="lw-body">${back}${feet}${oval(48,73,22,18)}${oval(48,76,14,12,white)}${shirt}
      <g class="lw-head"><g class="lw-expression-head">
        ${rear}${head}${marks}${top}${cheeks}
        <g class="lw-eyes"><g class="lw-look">${both('<g class="lw-wink">'+eye+'</g>')}</g></g>
        ${both('<g class="lw-brow">'+line(brow,ink,2.3)+'</g>')}${nose}
        <g class="lw-mouth">${mouth}</g>
      </g></g>${paws}</g>`;
  }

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
    const [animal,light,dark] = (Object.hasOwn(extraCast,companion) && [companion,extraCast[companion].light,extraCast[companion].dark]) || cast.find(row => row[0] === companion) || cast.find(row => row[3].split(" ").includes(id)) || cast.at(-1);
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
    const face = extraArt(animal,fur,id) || `<g class="lw-body">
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
be|прывітанне|дзякуй|дабранач|добрай раніцы|я цябе кахаю|сумую па табе|я таксама|як справы|у мяне ўсё добра|цяжкі дзень|я побач|прабач|хочаш кавы|так|не
bg|здравей|благодаря|лека нощ|добро утро|обичам те|липсваш ми|и аз|как си|добре съм|тежък ден|до теб съм|извинявай|искаш ли кафе|да|не
sk|ahoj|ďakujem|dobrú noc|dobré ráno|ľúbim ťa|chýbaš mi|ja tiež|ako sa máš|mám sa dobre|ťažký deň|som tu pre teba|prepáč|dáš si kávu|áno|nie
sl|živjo|hvala|lahko noč|dobro jutro|ljubim te|pogrešam te|jaz tudi|kako si|dobro sem|težek dan|tukaj sem zate|oprosti|bi kavo|ja|ne
hr|bok|hvala|laku noć|dobro jutro|volim te|nedostaješ mi|i ja|kako si|dobro sam|težak dan|tu sam za tebe|oprosti|želiš kavu|da|ne
mk|здраво|фала|добра ноќ|добро утро|те сакам|ми недостигаш|и јас|како си|добро сум|тежок ден|тука сум за тебе|извини|сакаш кафе|да|не
lt|labas|ačiū|labanakt|labas rytas|myliu tave|pasiilgau tavęs|aš irgi|kaip sekasi|man gerai|sunki diena|aš šalia|atsiprašau|nori kavos|taip|ne
lv|sveiki|paldies|ar labu nakti|labrīt|es tevi mīlu|man tevis pietrūkst|es arī|kā tev iet|man iet labi|smaga diena|esmu tev blakus|piedod|gribi kafiju|jā|nē
et|tere|aitäh|head ööd|tere hommikust|ma armastan sind|ma igatsen sind|mina ka|kuidas sul läheb|mul läheb hästi|raske päev|olen sinu jaoks olemas|vabandust|kas soovid kohvi|jah|ei
fi|moi|kiitos|hyvää yötä|hyvää huomenta|rakastan sinua|minulla on ikävä sinua|minäkin|mitä kuuluu|hyvää kuuluu|raskas päivä|olen tukenasi|anteeksi|haluatko kahvia|kyllä|ei
no|hei|takk|god natt|god morgen|jeg elsker deg|jeg savner deg|jeg også|hvordan har du det|jeg har det bra|tung dag|jeg er her for deg|unnskyld|vil du ha kaffe|ja|nei
is|hæ|takk|góða nótt|góðan morgun|ég elska þig|ég sakna þín|ég líka|hvernig hefurðu það|mér líður vel|erfiður dagur|ég er hér fyrir þig|fyrirgefðu|viltu kaffi|já|nei
fo|hey|takk|góða nátt|góðan morgun|eg elski teg|eg sakni teg|eg eisini|hvussu hevur tú tað|eg havi tað gott|ein tungur dagur|eg eri her fyri teg|orsaka|vilt tú hava kaffi|ja|nei
fy|hoi|tankewol|lekker sliepe|goeiemoarn|ik hâld fan dy|ik mis dy|ik ek|hoe giet it|it giet goed|swiere dei|ik bin der foar dy|it spyt my|wolst kofje|ja|nee
lb|moien|merci|gutt Nuecht|gudde Moien|ech hunn dech gär|ech vermëssen dech|ech och|wéi geet et dir|mir geet et gutt|en haarden Dag|ech si fir dech do|et deet mir leed|wëlls du Kaffi|jo gär|nee
yi|העלא|אַ דאַנק|אַ גוטע נאַכט|גוט מאָרגן|איך האָב דיך ליב|איך בענק נאָך דיר|איך אויך|ווי גייט עס דיר|מיר גייט עס גוט|אַ שווערער טאָג|איך בין דאָ פֿאַר דיר|זײַ מוחל|ווילסטו קאַווע|יאָ|ניין
ga|dia duit|go raibh maith agat|oíche mhaith|maidin mhaith|tá grá agam duit|airím uaim thú|mise freisin|conas atá tú|tá mé go maith|lá crua|tá mé anseo duit|tá brón orm|ar mhaith leat caife|ba mhaith|níor mhaith
cy|helo|diolch|nos da|bore da|dw i'n dy garu di|dw i'n dy golli di|fi hefyd|sut wyt ti|dw i'n iawn|diwrnod anodd|dw i yma i ti|mae'n ddrwg gen i|wyt ti eisiau coffi|ydw|nac ydw
gd|halò|tapadh leat|oidhche mhath|madainn mhath|tha gaol agam ort|tha mi gad ionndrainn|mise cuideachd|ciamar a tha thu|tha mi gu math|latha cruaidh|tha mi an seo dhut|tha mi duilich|a bheil thu ag iarraidh cofaidh|tha|chan eil
ca|hola|gràcies|bona nit|bon dia|t'estimo|et trobo a faltar|jo també|com estàs|estic bé|dia dur|soc aquí per a tu|perdona|vols cafè|sí|no
gl|ola|grazas|boas noites|bos días|quérote|bótote de menos|eu tamén|como estás|estou ben|día duro|estou aquí para ti|perdoa|queres café|si|non
eu|kaixo|eskerrik asko|gabon|egun on|maite zaitut|faltan botatzen zaitut|nik ere bai|zer moduz zaude|ondo nago|egun gogorra|zure ondoan nago|barkatu|kafea nahi duzu|bai|ez
mt|ħelow|grazzi|il-lejl it-tajjeb|bonġu|inħobbok|nimmissjak|jien ukoll|kif int|jien tajjeb|ġurnata iebsa|jien hawn għalik|skużani|trid kafè|iva|le
sq|përshëndetje|faleminderit|natën e mirë|mirëmëngjes|të dua|më mungon|edhe unë|si je|jam mirë|ditë e vështirë|jam këtu për ty|më fal|do kafe|po|jo
hy|բարև|շնորհակալություն|բարի գիշեր|բարի լույս|սիրում եմ քեզ|կարոտում եմ քեզ|ես էլ|ինչպես ես|լավ եմ|ծանր օր|քո կողքին եմ|կներես|սուրճ կուզես|այո|ոչ
ka|გამარჯობა|მადლობა|ღამე მშვიდობისა|დილა მშვიდობისა|მიყვარხარ|მენატრები|მეც|როგორ ხარ|კარგად ვარ|მძიმე დღე|შენ გვერდით ვარ|ბოდიში|ყავა გინდა|კი|არა
az|salam|təşəkkürlər|gecən xeyrə|sabahın xeyir|səni sevirəm|sənin üçün darıxıram|mən də|necəsən|yaxşıyam|ağır gün|yanındayam|bağışla|qəhvə istəyirsən|bəli|xeyr
kk|сәлем|рақмет|қайырлы түн|қайырлы таң|сені сүйемін|сені сағындым|мен де|қалың қалай|жақсымын|ауыр күн|мен қасыңдамын|кешірші|кофе ішесің бе|иә|жоқ
ky|салам|рахмат|бейпил түн|кутман таң|мен сени сүйөм|сени сагындым|мен да|кандайсың|жакшымын|оор күн|жаныңдамын|кечир|кофе ичесиңби|ооба|жок
uz|salom|rahmat|xayrli tun|xayrli tong|seni sevaman|seni sogʻindim|men ham|qalaysan|yaxshiman|ogʻir kun|yoningdaman|kechir|qahva ichasanmi|ha|yoʻq
tg|салом|ташаккур|шаб ба хайр|субҳ ба хайр|ман туро дӯст медорам|туро пазмон шудам|ман ҳам|аҳволат чӣ хел|ман хубам|рӯзи душвор|ман дар паҳлуят ҳастам|бубахш|қаҳва мехоҳӣ|ҳа|не
tk|salam|sag bol|gijäň rahat bolsun|ertiriň haýyrly bolsun|seni söýýärin|seni küýsedim|men hem|ýagdaýyň nähili|men gowy|agyr gün|men seniň ýanyňda|bagyşla|kofe isleýärsiňmi|hawa|ýok
mn|сайн уу|баярлалаа|сайхан амраарай|өглөөний мэнд|би чамд хайртай|чамайг санаж байна|би ч бас|сонин сайхан юу байна|би сайн|хэцүү өдөр|би хажууд чинь байна|уучлаарай|кофе уух уу|тийм|үгүй
ne|नमस्ते|धन्यवाद|शुभ रात्री|शुभ प्रभात|म तिमीलाई माया गर्छु|तिम्रो याद आउँछ|म पनि|कस्तो छ|म ठीक छु|गाह्रो दिन|म तिम्रो साथमा छु|माफ गर|कफी पिउँछौ|पिउँछु|पिउँदिनँ
si|ආයුබෝවන්|ස්තූතියි|සුබ රාත්‍රියක්|සුබ උදෑසනක්|මම ඔයාට ආදරෙයි|මට ඔයාව මතක් වෙනවා|මමත්|කොහොමද|මම හොඳින්|අමාරු දවසක්|මම ඔයා එක්ක ඉන්නවා|සමාවෙන්න|කෝපි ඕනද|ඔව්|නැහැ
or|ନମସ୍କାର|ଧନ୍ୟବାଦ|ଶୁଭ ରାତ୍ରି|ସୁପ୍ରଭାତ|ମୁଁ ତୁମକୁ ଭଲ ପାଏ|ତୁମ କଥା ମନେ ପଡ଼ୁଛି|ମୁଁ ବି|କେମିତି ଅଛ|ମୁଁ ଭଲ ଅଛି|କଷ୍ଟକର ଦିନ|ମୁଁ ତୁମ ସାଙ୍ଗରେ ଅଛି|କ୍ଷମା କର|କଫି ପିଇବ|ହଁ|ନା
as|নমস্কাৰ|ধন্যবাদ|শুভৰাত্ৰি|সুপ্ৰভাত|মই তোমাক ভাল পাওঁ|তোমালৈ মনত পৰিছে|ময়ো|কেনে আছা|মই ভালে আছোঁ|কঠিন দিন|মই তোমাৰ লগত আছোঁ|ক্ষমা কৰিবা|কফি খাবা|হয়|নাই
sd|سلام|مهرباني|شب بخير|صبح جو سلام|مان توسان پيار ڪريان ٿو|تنهنجي ياد اچي ٿي|مان به|ڪيئن آهين|مان ٺيڪ آهيان|ڏکيو ڏينهن|مان توسان گڏ آهيان|معاف ڪجانءِ|ڪافي پيئندين|ها|نه
my|မင်္ဂလာပါ|ကျေးဇူးတင်ပါတယ်|ကောင်းသောညပါ|မင်္ဂလာနံနက်ခင်းပါ|မင်းကိုချစ်တယ်|မင်းကိုလွမ်းတယ်|ငါလည်းပဲ|နေကောင်းလား|နေကောင်းပါတယ်|ပင်ပန်းတဲ့နေ့|မင်းအနားမှာရှိတယ်|တောင်းပန်ပါတယ်|ကော်ဖီသောက်မလား|သောက်မယ်|မသောက်ဘူး
km|សួស្តី|អរគុណ|រាត្រីសួស្តី|អរុណសួស្តី|ខ្ញុំស្រឡាញ់អ្នក|ខ្ញុំនឹកអ្នក|ខ្ញុំក៏ដូចគ្នា|សុខសប្បាយទេ|ខ្ញុំសុខសប្បាយ|ថ្ងៃដ៏លំបាក|ខ្ញុំនៅក្បែរអ្នក|សុំទោស|ចង់ផឹកកាហ្វេទេ|ចង់|អត់ទេ
lo|ສະບາຍດີ|ຂອບໃຈ|ຝັນດີ|ສະບາຍດີຕອນເຊົ້າ|ຂ້ອຍຮັກເຈົ້າ|ຂ້ອຍຄິດຮອດເຈົ້າ|ຂ້ອຍກໍຄືກັນ|ເປັນແນວໃດແດ່|ຂ້ອຍສະບາຍດີ|ມື້ທີ່ຍາກລຳບາກ|ຂ້ອຍຢູ່ຂ້າງເຈົ້າ|ຂໍໂທດ|ຢາກດື່ມກາເຟບໍ|ແມ່ນ|ບໍ່
eo|saluton|dankon|bonan nokton|bonan matenon|mi amas vin|vi mankas al mi|ankaŭ mi|kiel vi fartas|mi fartas bone|malfacila tago|mi estas ĉi tie por vi|pardonu|ĉu vi volas kafon|jes|ne
af|hallo|dankie|goeienag|goeiemôre|ek is lief vir jou|ek mis jou|ek ook|hoe gaan dit|dit gaan goed|moeilike dag|ek is hier vir jou|jammer|wil jy koffie hê|ja|nee
zu|sawubona|ngiyabonga|ulale kahle|sawubona ekuseni|ngiyakuthanda|ngiyakukhumbula|nami|unjani|ngiyaphila|usuku olunzima|nginawe|ngiyaxolisa|uyalifuna ikhofi|yebo|cha
xh|molo|enkosi|ulale kamnandi|molweni kusasa|ndiyakuthanda|ndiyakukhumbula|nam|unjani|ndiphilile|usuku olunzima|ndinawe|ndicela uxolo|uyayifuna ikofu|ewe|hayi
yo|báwo|o ṣeun|ó dàárọ̀|ẹ káàárọ̀|mo nífẹ̀ẹ́ rẹ|mo ń ṣàárò rẹ|èmi náà|ṣé dáadáa ni|mo wà dáadáa|ọjọ́ tó le|mo wà pẹ̀lú rẹ|má bínú|ṣé o fẹ́ kọfí|bẹ́ẹ̀ ni|bẹ́ẹ̀ kọ́
ig|ndewo|ị meela|ka chi fo|ụtụtụ ọma|ahụrụ m gị n'anya|agụụ gị na-agụ m|mụ onwe m kwa|kedu ka ị mere|adị m mma|ụbọchị siri ike|anọ m n'akụkụ gị|gbaghara m|ị chọrọ kọfị|ee|mba
ha|sannu|na gode|sai da safe|ina kwana|ina son ka|ina kewar ka|ni ma|yaya kake|ina lafiya|rana mai wuya|ina tare da kai|ka yi haƙuri|kana son kofi|eh|a'a
am|ሰላም|አመሰግናለሁ|ደህና እደር|እንደምን አደርክ|እወድሃለሁ|ናፍቀኸኛል|እኔም|እንዴት ነህ|ደህና ነኝ|ከባድ ቀን|ከጎንህ ነኝ|ይቅርታ|ቡና ትፈልጋለህ|አዎ|አይ
so|salaan|mahadsanid|habeen wanaagsan|subax wanaagsan|waan ku jeclahay|waan kuu xiisay|anigana|sidee tahay|waan fiicanahay|maalin adag|waan kula joogaa|iga raalli noqo|qaxwo ma rabtaa|haa|maya
mg|salama|misaotra|tafandria mandry|arahaba tratry ny maraina|tiako ianao|malahelo anao aho|izaho koa|manao ahoana ianao|salama tsara aho|andro sarotra|eto anilanao aho|miala tsiny|te hisotro kafe ve ianao|eny|tsia
rw|muraho|murakoze|ijoro ryiza|mwaramutse|ndagukunda|ndagukumbuye|nanjye|amakuru yawe|meze neza|umunsi utoroshye|ndi kumwe nawe|mbabarira|urashaka ikawa|yego|oya
sn|mhoro|mazvita|urare zvakanaka|mangwanani|ndinokuda|ndakusuwa|neniwo|wakadii|ndiri bho|zuva rakaoma|ndinewe|ndiregerere|unoda kofi here|hongu|kwete
ht|alo|mèsi|bòn nuit|bonjou|mwen renmen w|ou manke m|mwen menm tou|kijan ou ye|mwen byen|jounen difisil|mwen la pou ou|padon|ou vle kafe|wi|non
mi|kia ora|ngā mihi|pō mārie|ata mārie|e aroha ana ahau ki a koe|kei te mokemoke au ki a koe|ko au hoki|kei te pēhea koe|kei te pai ahau|he rā uaua|kei konei ahau mōu|aroha mai|e hiahia ana koe ki te kawhe|āe|kāo
haw|aloha|mahalo|aloha pō|aloha kakahiaka|aloha au iā ʻoe|haʻo au iā ʻoe|ʻo wau pū|pehea ʻoe|maikaʻi au|he lā paʻakikī|aia au ma kou ʻaoʻao|e kala mai|makemake ʻoe i kope|ʻae|ʻaʻole
sm|talofa|faʻafetai|manuia le pō|manuia le taeao|ou te alofa ia te oe|ua ou misia oe|o aʻu foʻi|o ā mai oe|o aʻu o loo manuia|aso faigatā|ou te i ai mo oe|faʻamalie atu|e te manaʻo i se kofe|ioe|leai
jv|halo|matur nuwun|sugeng dalu|sugeng enjing|aku tresna kowe|aku kangen kowe|aku uga|piye kabarmu|kabarku apik|dina sing abot|aku ana ing kene kanggo kowe|ngapura|kowe pengin kopi|iya|ora
su|sampurasun|hatur nuhun|wilujeng wengi|wilujeng énjing|abdi bogoh ka anjeun|abdi sono ka anjeun|abdi ogé|kumaha damang|abdi damang|poé anu beurat|abdi aya di dieu kanggo anjeun|hapunten|hoyong kopi|muhun|henteu
ceb|maayong adlaw|salamat|maayong gabii|maayong buntag|gihigugma tika|gimingaw ko nimo|ako pud|kumusta ka|maayo ra ko|lisod nga adlaw|ania ra ko para nimo|pasayloa ko|ganahan ka og kape|oo|dili
ku|silav|spas|şev baş|beyanî baş|ez ji te hez dikim|bêriya te dikim|ez jî|tu çawa yî|ez baş im|rojeke dijwar|ez li kêleka te me|bibore|tu qehwe dixwazî|erê|na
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
  // The original 26 conversation paths and 29 six-answer sets share scene IDs.
  // Store translations as phrases, not rendered markup or duplicate animation data.
  // Each block starts with two rows completing the first six quick sets,
  // two rows for linked stories, then 23 rows of question + six answers.
  const phraseBooks=new Map(`
es
Acabo de llegar a casa|Sigo en camino|Te espero|En el trabajo|Ya estoy libre|Ya comí|Pidamos pizza|Aún lo pienso
Sin energía|Ya descansé|Un minuto|Vamos|Siempre|Te escucho|Qué pasó|Claro
Estoy nervioso|Bailamos|Jugamos al fútbol|Te puedo abrazar|Mi café|Aquí tienes|Qué rico|Dónde estás|Voy en camino|Espero|Está muy caliente
Estoy cansado|Tengo frío|Abrazos|Pásamela|Atrapa|Gol|Me siento mejor|Sigo nervioso|Lo logré|Estoy orgulloso de ti|Felicidades|Lo hicimos juntos|No pasa nada
Qué haces|Trabajando|Cocinando|Paseando|Estoy acostado|Leyendo|Nada
Cómo estás de ánimo|Excelente|Triste|Regular|Aburrido|Enojado|De maravilla
Cómo dormiste|Bien|Mal|Genial|Muy poco|Tuve pesadillas|Soñé contigo
Qué estás tomando|Café|Té|Agua|Chocolate caliente|Jugo|Café con leche
Cuándo llegas|Pronto|En cinco minutos|En una hora|Ya estoy aquí|Voy tarde|No sé
Nos vemos|Hoy|Mañana|Este fin de semana|Eso espero|Por supuesto|Lo dudo
Adónde vamos|Al cine|Al parque|A la playa|A bailar|A una cafetería|A casa
Quieres jugar|Claro|Estoy listo|Después del trabajo|Tú primero|Revancha|Paso
Cómo estuvo el partido|Ganamos|Perdimos|Empate|Fue difícil|Metí un gol|Qué partido
Alguna novedad|Me dieron el trabajo|Aprobé|Nada por ahora|Una sorpresa|Todo cambió|Espero una respuesta
Qué tal el trabajo|Hasta arriba|Todo en orden|Me ascendieron|Estoy harto|Difícil|Nueva idea
Te gustó|Muchísimo|Increíble|Una obra maestra|Esperaba más|No es lo mío|Guau
Qué hay en la caja|Sorpresa|Un regalo para ti|Adivina|Un libro|Fotos|Secreto
A quién extrañas|A ti|A mis amigos|A mi familia|A todos|A mi gato|Mi hogar
Necesitas apoyo|Quédate conmigo|Solo escucha|Tengo miedo|Un poco|Ya estoy mejor|Gracias
Qué te pasa|Discutimos|Se me olvidó|Me equivoqué|Fue mi culpa|Estoy atascado|Es injusto
Estás enojado|Todavía un poco|Me dolió|Ya no|Es irritante|Tengo celos|Ya basta
Estás seguro|Totalmente|Quiero intentarlo|Tengo dudas|No me lo creo|Algo anda mal|Ya veremos
Cómo te sientes|Estoy encantado|Estoy confundido|Me siento incómodo|Me da vergüenza|Estoy nervioso|Estoy desesperado
Qué planes tienes|Estudiar|Descansar|Sueño con un viaje|Voy a entrenar|Sin planes|Quiero un cambio
Por qué sonríes|Recordé un chiste|Pienso en ti|Me hicieron un cumplido|Ahora entiendo|Estoy feliz|Me emocionaste
Qué tiempo hace|Llueve|Hace sol|Hay tormenta|Nieva|Hace frío|Hace calor
Ya duermes|Aún no|Casi|No puedo dormir|Pensando|Me estoy durmiendo|Te espero

de
Gerade heimgekommen|Noch unterwegs|Ich warte auf dich|Bei der Arbeit|Jetzt hab ich Zeit|Schon gegessen|Bestellen wir Pizza|Ich überlege noch
Keine Energie|Jetzt bin ich ausgeruht|Eine Minute|Los geht's|Immer|Ich höre zu|Was ist passiert|Natürlich
Ich bin nervös|Wollen wir tanzen|Spielen wir Fußball|Darf ich dich umarmen|Mein Kaffee|Bitte schön|Lecker|Wo bist du|Bin unterwegs|Ich warte|Zu heiß
Ich bin müde|Mir ist kalt|Fühl dich gedrückt|Spiel ab|Fang|Tor|Mir geht's besser|Immer noch nervös|Ich hab's geschafft|Bin stolz auf dich|Glückwunsch|Wir haben es zusammen geschafft|Schon gut
Was machst du|Ich arbeite|Ich koche|Ich gehe spazieren|Ich liege im Bett|Ich lese|Nichts
Wie ist deine Stimmung|Ausgezeichnet|Traurig|Geht so|Gelangweilt|Wütend|Fantastisch
Wie hast du geschlafen|Gut|Schlecht|Super|Zu wenig|Ich hatte Albträume|Hab von dir geträumt
Was trinkst du|Kaffee|Tee|Wasser|Kakao|Saft|Latte macchiato
Wann kommst du an|Bald|In fünf Minuten|In einer Stunde|Bin schon da|Ich verspäte mich|Weiß nicht
Sehen wir uns|Heute|Morgen|Dieses Wochenende|Ich hoffe es|Auf jeden Fall|Das bezweifle ich
Wohin gehen wir|Ins Kino|In den Park|Ans Meer|Tanzen|Ins Café|Nach Hause
Lust zu spielen|Klar|Bin bereit|Nach der Arbeit|Du zuerst|Revanche|Ich passe
Wie war das Spiel|Wir haben gewonnen|Wir haben verloren|Unentschieden|Es war schwer|Ich hab ein Tor geschossen|Was für ein Spiel
Gibt's was Neues|Ich hab den Job|Bestanden|Bisher alles ruhig|Eine Überraschung|Alles hat sich geändert|Warte auf eine Antwort
Wie läuft die Arbeit|Ich versinke in Arbeit|Alles nach Plan|Ich wurde befördert|Hab die Nase voll|Anstrengend|Neue Idee
Hat es dir gefallen|Sehr|Unglaublich|Ein Meisterwerk|Hab mehr erwartet|Nicht mein Ding|Einfach wow
Was ist in der Kiste|Überraschung|Ein Geschenk für dich|Rate mal|Ein Buch|Fotos|Geheimnis
Wen vermisst du|Dich|Meine Freunde|Meine Familie|Alle|Meine Katze|Mein Zuhause
Brauchst du Unterstützung|Bleib bei mir|Hör einfach zu|Ich habe Angst|Ein bisschen|Jetzt geht's besser|Danke
Was ist los|Wir haben gestritten|Vergessen|Ich lag falsch|Meine Schuld|Ich komme nicht weiter|Das ist unfair
Bist du sauer|Noch ein bisschen|Ich bin verletzt|Nicht mehr|Es nervt|Ich bin eifersüchtig|Jetzt reicht's
Bist du sicher|Absolut|Ich will es versuchen|Ich habe Zweifel|Ich glaube es nicht|Da stimmt was nicht|Mal sehen
Wie fühlst du dich|Ich bin begeistert|Ich bin verwirrt|Mir ist unwohl|Mir ist das peinlich|Ich bin nervös|Ich bin verzweifelt
Was hast du vor|Lernen|Ausruhen|Träume von einer Reise|Gehe zum Training|Keine Pläne|Will was verändern
Warum lächelst du|Mir ist ein Witz eingefallen|Ich denke an dich|Hab ein Kompliment bekommen|Jetzt verstehe ich's|Ich bin glücklich|Du hast mich gerührt
Wie ist das Wetter|Es regnet|Sonnig|Gewitter|Es schneit|Kalt|Warm
Schläfst du schon|Noch nicht|Fast|Kann nicht schlafen|Ich denke nach|Schlafe gerade ein|Ich warte auf dich

fr
Je viens de rentrer|Encore en route|Je t'attends|Au travail|Je suis libre maintenant|J'ai déjà mangé|On commande une pizza|Je réfléchis encore
Plus d'énergie|Je me suis reposé|Une minute|On y va|Toujours|Je t'écoute|Que s'est-il passé|Bien sûr
Je suis nerveux|On danse|On joue au foot|Je peux te faire un câlin|Mon café|Tiens|Délicieux|Tu es où|J'arrive|J'attends|Trop chaud
Je suis fatigué|J'ai froid|Câlins|Fais la passe|Attrape|But|Je me sens mieux|Toujours nerveux|J'ai réussi|Fier de toi|Félicitations|On a réussi ensemble|C'est pas grave
Tu fais quoi|Je travaille|Je cuisine|Je me promène|Je suis allongé|Je lis|Rien
De quelle humeur es-tu|Excellente|Triste|Bof|Je m'ennuie|En colère|Au top
Tu as bien dormi|Bien|Mal|Super bien|Pas assez|J'ai fait des cauchemars|J'ai rêvé de toi
Tu bois quoi|Café|Thé|Eau|Chocolat chaud|Jus|Café au lait
Tu arrives quand|Bientôt|Dans cinq minutes|Dans une heure|Déjà là|Je suis en retard|Je sais pas
On se voit|Aujourd'hui|Demain|Ce week-end|J'espère|Certainement|J'en doute
On va où|Au cinéma|Au parc|À la mer|Danser|Au café|À la maison
Tu veux jouer|Bien sûr|Je suis prêt|Après le travail|Toi d'abord|Revanche|Je passe
C'était comment le match|On a gagné|On a perdu|Match nul|C'était dur|J'ai marqué|Quel match
Du nouveau|J'ai eu le poste|J'ai réussi l'examen|Rien pour l'instant|Une surprise|Tout a changé|J'attends une réponse
Ça va le boulot|Je suis débordé|Tout est en bonne voie|J'ai eu une promotion|J'en ai marre|Difficile|Nouvelle idée
Ça t'a plu|Beaucoup|Incroyable|Un chef-d'œuvre|Je m'attendais à mieux|Pas mon truc|Juste waouh
Il y a quoi dans la boîte|Surprise|Un cadeau pour toi|Devine|Un livre|Des photos|C'est secret
Qui te manque|Toi|Mes amis|Ma famille|Tout le monde|Mon chat|Ma maison
Besoin de soutien|Reste avec moi|Écoute-moi juste|J'ai peur|Un peu|Ça va mieux|Merci
Qu'est-ce qui ne va pas|On s'est disputés|J'ai oublié|J'avais tort|C'est ma faute|Je suis bloqué|C'est injuste
Tu es fâché|Encore un peu|Ça m'a blessé|Plus maintenant|Ça m'énerve|Je suis jaloux|Ça suffit
Tu es sûr|Absolument|Je veux essayer|J'ai des doutes|J'y crois pas|Un truc cloche|On verra
Comment tu te sens|Je suis ravi|Je suis perdu|Je suis mal à l'aise|J'ai honte|Je suis nerveux|Je suis désespéré
Tu as des projets|Étudier|Me reposer|Je rêve d'un voyage|Je pars m'entraîner|Rien de prévu|Envie de changement
Pourquoi tu souris|J'ai repensé à une blague|Je pense à toi|On m'a fait un compliment|Je viens de comprendre|Je suis heureux|Tu m'as ému
Quel temps fait-il|Il pleut|Il fait beau|Il y a de l'orage|Il neige|Il fait froid|Il fait chaud
Tu dors déjà|Pas encore|Presque|J'arrive pas à dormir|Je réfléchis|Je m'endors|Je t'attends

pt
Acabei de chegar em casa|Ainda estou a caminho|Estou te esperando|No trabalho|Agora estou livre|Já comi|Vamos pedir pizza|Ainda estou pensando
Sem energia|Já descansei|Um minuto|Vamos lá|Sempre|Estou ouvindo|O que aconteceu|Claro
Estou nervoso|Vamos dançar|Vamos jogar futebol|Posso te abraçar|Meu café|Aqui está|Uma delícia|Onde você está|Estou a caminho|Estou esperando|Quente demais
Estou cansado|Estou com frio|Abraços|Passa a bola|Pega|Gol|Estou me sentindo melhor|Ainda nervoso|Consegui|Tenho orgulho de você|Parabéns|Conseguimos juntos|Tudo bem
O que você está fazendo|Trabalhando|Cozinhando|Caminhando|Deitado|Lendo|Nada
Como está seu humor|Excelente|Triste|Mais ou menos|Entediado|Com raiva|Maravilhoso
Como dormiu|Bem|Mal|Muito bem|Pouco|Tive pesadelos|Sonhei com você
O que está bebendo|Café|Chá|Água|Chocolate quente|Suco|Café com leite
Quando você chega|Logo|Em cinco minutos|Em uma hora|Já cheguei|Estou atrasado|Não sei
Vamos nos ver|Hoje|Amanhã|Neste fim de semana|Espero que sim|Com certeza|Duvido
Aonde vamos|Ao cinema|Ao parque|À praia|Dançar|A uma cafeteria|Pra casa
Quer jogar|Claro|Estou pronto|Depois do trabalho|Você primeiro|Revanche|Vou passar
Como foi o jogo|Ganhamos|Perdemos|Empate|Foi difícil|Fiz um gol|Que jogo
Alguma novidade|Consegui o emprego|Passei|Tudo quieto por enquanto|Uma surpresa|Tudo mudou|Esperando uma resposta
Como vai o trabalho|Cheio de serviço|Tudo nos conformes|Fui promovido|Estou de saco cheio|Difícil|Ideia nova
Gostou|Muito|Incrível|Uma obra-prima|Esperava mais|Não é minha praia|Uau
O que tem na caixa|Surpresa|Um presente pra você|Adivinha|Um livro|Fotos|Segredo
De quem você sente falta|De você|Dos meus amigos|Da minha família|De todo mundo|Do meu gato|De casa
Precisa de apoio|Fica comigo|Só me escuta|Estou com medo|Um pouco|Melhor agora|Obrigado
O que houve|Brigamos|Esqueci|Eu estava errado|Culpa minha|Estou travado|É injusto
Está bravo|Um pouco ainda|Estou magoado|Não mais|Isso irrita|Estou com ciúmes|Já chega
Tem certeza|Absoluta|Quero tentar|Tenho dúvidas|Não acredito|Tem algo estranho|Vamos ver
Como você se sente|Estou encantado|Estou confuso|Estou desconfortável|Estou com vergonha|Estou nervoso|Estou desesperado
Quais são os planos|Estudar|Descansar|Sonhando com uma viagem|Vou treinar|Sem planos|Quero mudar
Por que está sorrindo|Lembrei de uma piada|Pensando em você|Recebi um elogio|Agora entendi|Estou feliz|Você me emocionou
Como está o tempo|Chovendo|Ensolarado|Trovoada|Nevando|Frio|Calor
Já dormiu|Ainda não|Quase|Não consigo dormir|Pensando|Pegando no sono|Estou te esperando

it
Sono appena tornato a casa|Sono ancora per strada|Ti aspetto|Al lavoro|Ora sono libero|Ho già mangiato|Ordiniamo una pizza|Ci sto ancora pensando
Senza energie|Mi sono riposato|Un minuto|Andiamo|Sempre|Ti ascolto|Cos'è successo|Certo
Sono nervoso|Balliamo|Giochiamo a calcio|Posso abbracciarti|Il mio caffè|Tieni|Buonissimo|Dove sei|Sto arrivando|Aspetto|Troppo caldo
Sono stanco|Ho freddo|Abbracci|Passamela|Prendi|Gol|Mi sento meglio|Ancora nervoso|Ce l'ho fatta|Sono fiero di te|Complimenti|Ce l'abbiamo fatta insieme|Non fa niente
Che fai|Lavoro|Cucino|Passeggio|Sono sdraiato|Leggo|Niente
Di che umore sei|Ottimo|Triste|Così così|Annoiato|Arrabbiato|Fantastico
Come hai dormito|Bene|Male|Benissimo|Poco|Ho avuto degli incubi|Ti ho sognato
Cosa bevi|Caffè|Tè|Acqua|Cioccolata calda|Succo|Caffellatte
Quando arrivi|Presto|Tra cinque minuti|Tra un'ora|Sono già qui|Sono in ritardo|Non lo so
Ci vediamo|Oggi|Domani|Questo fine settimana|Spero di sì|Sicuramente|Ne dubito
Dove andiamo|Al cinema|Al parco|Al mare|A ballare|Al bar|A casa
Ti va di giocare|Certo|Sono pronto|Dopo il lavoro|Prima tu|Rivincita|Passo
Com'è andata la partita|Abbiamo vinto|Abbiamo perso|Pareggio|È stata dura|Ho segnato|Che partita
Novità|Mi hanno assunto|Ho passato l'esame|Per ora tutto tranquillo|Una sorpresa|È cambiato tutto|Aspetto una risposta
Come va il lavoro|Sono sommerso|Tutto secondo i piani|Mi hanno promosso|Non ne posso più|Difficile|Nuova idea
Ti è piaciuto|Tantissimo|Incredibile|Un capolavoro|Mi aspettavo di più|Non fa per me|Semplicemente wow
Cosa c'è nella scatola|Sorpresa|Un regalo per te|Indovina|Un libro|Foto|Segreto
Chi ti manca|Tu|I miei amici|La mia famiglia|Tutti|Il mio gatto|Casa mia
Hai bisogno di supporto|Resta con me|Ascoltami e basta|Ho paura|Un po'|Ora va meglio|Grazie
Cosa c'è che non va|Abbiamo litigato|Mi sono dimenticato|Avevo torto|Colpa mia|Sono bloccato|È ingiusto
Sei arrabbiato|Ancora un po'|Mi ha ferito|Non più|È irritante|Sono geloso|Ora basta
Sei sicuro|Assolutamente|Voglio provare|Ho dei dubbi|Non ci credo|Qualcosa non va|Vedremo
Come ti senti|Sono entusiasta|Sono confuso|Mi sento a disagio|Mi vergogno|Sono nervoso|Sono disperato
Che programmi hai|Studiare|Riposare|Sogno un viaggio|Vado ad allenarmi|Nessun programma|Voglio cambiare
Perché sorridi|Ho ricordato una battuta|Penso a te|Mi hanno fatto un complimento|Ora capisco|Sono felice|Mi hai commosso
Che tempo fa|Piove|C'è il sole|Temporale|Nevica|Fa freddo|Fa caldo
Dormi già|Non ancora|Quasi|Non riesco a dormire|Penso|Mi sto addormentando|Ti aspetto

pl
Właśnie wróciłem do domu|Jeszcze w drodze|Czekam na ciebie|W pracy|Mam już czas|Już jadłem|Zamówmy pizzę|Jeszcze myślę
Brak sił|Już odpocząłem|Minutkę|Ruszajmy|Zawsze|Słucham cię|Co się stało|Oczywiście
Denerwuję się|Zatańczymy|Zagramy w piłkę|Mogę cię przytulić|Moja kawa|Proszę bardzo|Pyszne|Gdzie jesteś|Już jadę|Czekam|Za gorące
Jestem zmęczony|Zimno mi|Przytulam|Podaj|Łap|Gol|Czuję się lepiej|Nadal się denerwuję|Udało mi się|Jestem z ciebie dumny|Gratulacje|Zrobiliśmy to razem|W porządku
Co robisz|Pracuję|Gotuję|Spaceruję|Leżę|Czytam|Nic
Jaki masz nastrój|Świetny|Smutno mi|Tak sobie|Nudzi mi się|Jestem zły|Rewelacyjny
Jak ci się spało|Dobrze|Źle|Super|Za krótko|Miałem koszmary|Śniłeś mi się
Co pijesz|Kawę|Herbatę|Wodę|Kakao|Sok|Latte
Kiedy będziesz|Niedługo|Za pięć minut|Za godzinę|Już jestem|Spóźnię się|Nie wiem
Spotkamy się|Dziś|Jutro|W ten weekend|Mam nadzieję|Na pewno|Wątpię
Dokąd pójdziemy|Do kina|Do parku|Nad morze|Potańczyć|Do kawiarni|Do domu
Gramy|Jasne|Jestem gotowy|Po pracy|Ty pierwszy|Rewanż|Pasuję
Jak poszedł mecz|Wygraliśmy|Przegraliśmy|Remis|Było ciężko|Strzeliłem gola|Ale mecz
Co nowego|Dostałem pracę|Zdałem|Na razie cisza|Niespodzianka|Wszystko się zmieniło|Czekam na odpowiedź
Jak w pracy|Mam urwanie głowy|Wszystko zgodnie z planem|Dostałem awans|Mam dość|Ciężko|Nowy pomysł
Podobało ci się|Bardzo|Niesamowite|Arcydzieło|Spodziewałem się więcej|Nie dla mnie|Po prostu wow
Co jest w pudełku|Niespodzianka|Prezent dla ciebie|Zgadnij|Książka|Zdjęcia|Tajemnica
Za kim tęsknisz|Za tobą|Za przyjaciółmi|Za rodziną|Za wszystkimi|Za moim kotem|Za domem
Potrzebujesz wsparcia|Zostań ze mną|Po prostu posłuchaj|Boję się|Trochę|Już lepiej|Dziękuję
Co jest nie tak|Pokłóciliśmy się|Zapomniałem|Myliłem się|Moja wina|Utknąłem|To niesprawiedliwe
Złościsz się|Jeszcze trochę|Zabolało mnie to|Już nie|To irytujące|Jestem zazdrosny|Już wystarczy
Jesteś pewien|Zdecydowanie|Chcę spróbować|Mam wątpliwości|Nie wierzę|Coś tu nie gra|Zobaczymy
Jak się czujesz|Jestem zachwycony|Pogubiłem się|Czuję się niezręcznie|Wstyd mi|Denerwuję się|Jestem zrozpaczony
Jakie masz plany|Nauka|Odpoczynek|Marzę o podróży|Idę na trening|Brak planów|Chcę zmiany
Czemu się uśmiechasz|Przypomniał mi się żart|Myślę o tobie|Usłyszałem komplement|Teraz rozumiem|Jestem szczęśliwy|Wzruszyłeś mnie
Jaka pogoda|Pada deszcz|Słonecznie|Burza|Pada śnieg|Zimno|Ciepło
Już śpisz|Jeszcze nie|Prawie|Nie mogę zasnąć|Myślę|Zasypiam|Czekam na ciebie

zh
刚到家|还在路上|等你呢|在上班|现在有空了|吃过了|叫披萨吧|还在想
没力气了|休息好了|等我一分钟|走吧|一直都是|我在听|发生什么了|当然
我好紧张|跳舞吗|踢足球吗|可以抱抱你吗|我的咖啡呢|给你|真好喝|你在哪|在路上|等着呢|太烫了
我累了|我好冷|抱抱|传球|接住|进球了|好多了|还是紧张|我做到了|为你骄傲|恭喜|我们一起做到了|没关系
在干嘛|在工作|在做饭|在散步|躺着呢|在看书|没干嘛
心情怎么样|很好|难过|一般般|无聊|生气|超开心
睡得怎么样|挺好|不好|特别好|没睡够|做噩梦了|梦到你了
在喝什么|咖啡|茶|水|可可|果汁|拿铁
什么时候到|快了|五分钟后|一小时后|已经到了|要迟到了|不知道
能见面吗|今天|明天|这周末|希望能|当然能|估计不行
我们去哪|去看电影|去公园|去海边|去跳舞|去咖啡馆|回家
要玩吗|好呀|我准备好了|下班后|你先来|再来一局|我不玩了
比赛怎么样|我们赢了|我们输了|平局|很难打|我进球了|太精彩了
有新消息吗|我被录用了|我通过了|还没动静|有个惊喜|一切都变了|在等回复
工作怎么样|忙疯了|一切顺利|升职了|受够了|很难|有新想法
喜欢吗|很喜欢|太厉害了|简直是杰作|没达到预期|不太适合我|哇太棒了
盒子里是什么|惊喜|给你的礼物|你猜|一本书|照片|秘密
你想谁了|你|朋友们|家人|大家|我的猫|家
需要人陪吗|陪着我吧|听我说就好|我害怕|有一点|现在好多了|谢谢你
怎么了|吵架了|忘了|我错了|是我的错|卡住了|不公平
生气了吗|还有点|我很受伤|消气了|真烦|我吃醋了|够了
确定吗|非常确定|我想试试|我有疑虑|我不信|感觉不对劲|到时候再说
你现在什么感觉|我好开心|我有点懵|好尴尬|我不好意思|我好紧张|我绝望了
有什么计划|学习|休息|想去旅行|去训练|没计划|想改变一下
为什么笑|想起个笑话|在想你|有人夸我|现在懂了|我很开心|你让我很感动
天气怎么样|下雨|晴天|雷雨|下雪|冷|暖和
睡了吗|还没|快了|睡不着|在想事情|快睡着了|等你呢

ja
今帰ったよ|まだ移動中|待ってるよ|仕事中|今なら空いてる|もう食べた|ピザ頼もう|まだ考え中
もう力が出ない|ゆっくり休めた|ちょっと待って|行こう|いつでも|聞いてるよ|何があったの|もちろん
緊張してる|踊ろうか|サッカーしようか|ハグしていい|私のコーヒーは|はいどうぞ|おいしい|今どこ|向かってる|待ってる|熱すぎる
疲れたよ|寒いよ|ぎゅー|パスして|受け取って|ゴール|楽になった|まだ緊張してる|できたよ|誇りに思うよ|おめでとう|一緒にやり遂げたね|大丈夫だよ
何してる|仕事してる|料理してる|散歩してる|横になってる|本読んでる|何もしてない
今日の気分は|最高|悲しい|いまいち|退屈|イライラする|すごくいい
よく眠れた|眠れたよ|あまり眠れなかった|ぐっすり|寝足りない|悪夢を見た|君の夢を見た
何飲んでる|コーヒー|お茶|水|ココア|ジュース|ラテ
いつ着く|もうすぐ|あと5分|1時間後|もう着いた|遅れそう|わからない
会えるかな|今日|明日|今週末|会えるといいな|もちろん会えるよ|難しいかも
どこ行こうか|映画館|公園|海|踊りに行こう|カフェ|家に帰ろう
遊ばない|いいよ|準備できたよ|仕事の後で|先にどうぞ|もう一勝負|やめとく
試合どうだった|勝った|負けた|引き分け|大変だった|ゴール決めた|すごい試合だった
何か進展あった|採用された|合格した|まだ何もない|サプライズがあるよ|全部変わった|返事待ち
仕事どう|忙しすぎる|順調|昇進した|もううんざり|大変|いいこと思いついた
気に入った|すごく|信じられない|傑作だね|もっと期待してた|好みじゃない|ただただすごい
箱の中身は|お楽しみ|君へのプレゼント|当ててみて|本|写真|秘密
誰に会いたい|君だよ|友達|家族|みんな|うちの猫|実家が恋しい
支えが必要かな|そばにいて|聞いてくれるだけでいい|怖い|少しだけ|もう大丈夫|ありがとう
どうしたの|ケンカした|忘れた|間違えた|私のせい|行き詰まった|不公平だよ
怒ってる|まだちょっと|傷ついた|もう怒ってない|腹が立つ|やきもち焼いてる|もういいよ
本当にいいの|絶対に|試してみたい|迷ってる|信じてない|なんか変|様子を見よう
今どんな気持ち|うれしい|混乱してる|気まずい|恥ずかしい|緊張してる|絶望してる
予定ある|勉強する|休む|旅行に行きたいな|練習に行く|予定なし|変化がほしい
なんで笑ってるの|冗談を思い出した|君のこと考えてた|褒められた|今わかった|幸せだよ|君に感動した
天気はどう|雨|晴れ|雷雨|雪|寒い|暖かい
もう寝た|まだだよ|もうすぐ|眠れない|考え事してる|寝落ちしそう|待ってるよ

ko
방금 집에 왔어|아직 가는 중이야|너 기다리고 있어|회사야|지금은 시간 돼|벌써 먹었어|피자 시키자|아직 생각 중이야
기운이 없어|이제 푹 쉬었어|잠깐만|가자|언제나|듣고 있어|무슨 일 있었어|물론이지
나 긴장돼|같이 춤출까|축구할까|안아도 돼|내 커피는|여기 있어|맛있어|어디야|가는 중이야|기다릴게|너무 뜨거워
나 피곤해|나 추워|꼭 안아줄게|패스해 줘|받아|골이다|좀 나아졌어|아직 긴장돼|해냈어|네가 자랑스러워|축하해|우리 같이 해냈어|괜찮아
뭐 해|일하고 있어|요리 중이야|산책 중이야|누워 있어|책 읽어|아무것도 안 해
오늘 기분 어때|아주 좋아|슬퍼|그냥 그래|심심해|화나|최고야
잘 잤어|잘 잤지|잘 못 잤어|푹 잤어|잠이 부족해|악몽 꿨어|네 꿈 꿨어
뭐 마셔|커피|차|물|코코아|주스|라테
언제 도착해|곧|5분 뒤에|한 시간 뒤에|이미 왔어|좀 늦을 것 같아|모르겠어
우리 만날 수 있을까|오늘|내일|이번 주말|그랬으면 좋겠다|물론이지|힘들 것 같아
어디 갈까|영화 보러|공원으로|바다로|춤추러|카페로|집으로
같이 놀래|좋아|난 준비됐어|퇴근하고|너 먼저|한 판 더|난 빠질게
경기 어땠어|이겼어|졌어|비겼어|힘들었어|내가 골 넣었어|대단한 경기였어
새 소식 있어|취직했어|합격했어|아직 소식 없어|깜짝 소식이 있어|다 바뀌었어|답장 기다리는 중
일은 어때|너무 바빠|순조로워|승진했어|지겨워|힘들어|새로운 생각이 났어
마음에 들었어|정말 많이|대단해|걸작이야|기대에 못 미쳤어|내 취향은 아니야|진짜 감탄했어
상자 안에 뭐가 있어|깜짝 선물|네 선물이야|맞혀 봐|책 한 권|사진|비밀이야
누가 보고 싶어|너|친구들|가족|다들|우리 고양이|집이 그리워
힘이 필요해|옆에 있어 줘|그냥 들어 줘|무서워|조금|이제 좀 나아|고마워
무슨 일이야|우리 다퉜어|깜빡했어|내가 잘못했어|내 탓이야|막혔어|불공평해
화났어|아직 조금|상처받았어|이젠 아니야|짜증 나|질투 나|이제 그만해
확실해|그럼|시도해 보고 싶어|의심스러워|안 믿어|뭔가 이상해|두고 보자
지금 어떤 느낌이야|너무 기뻐|혼란스러워|어색해|창피해|긴장돼|절망적이야
계획 있어|공부할 거야|쉴 거야|여행 가고 싶어|훈련하러 가|계획 없어|변화가 필요해
왜 웃어|농담이 생각났어|네 생각 중이야|칭찬받았어|이제 알겠어|행복해|네 덕분에 감동했어
날씨 어때|비 와|맑아|천둥 번개 쳐|눈 와|추워|따뜻해
벌써 자|아직|거의|잠이 안 와|생각 중이야|잠들 것 같아|너 기다리고 있어

hi
अभी घर पहुँचा|अभी रास्ते में हूँ|तुम्हारा इंतज़ार है|काम पर हूँ|अब फुर्सत है|खा लिया|पिज़्ज़ा मँगाएँ|अभी सोच रहा हूँ
दम नहीं है|अब आराम मिल गया|एक मिनट|चलो|हमेशा|सुन रहा हूँ|क्या हुआ|बिल्कुल
घबराहट हो रही है|डांस करें|फुटबॉल खेलें|गले लगा लूँ|मेरी कॉफी|ये लो|बहुत स्वादिष्ट|कहाँ हो|आ रहा हूँ|इंतज़ार कर रहा हूँ|बहुत गरम है
थक गया हूँ|ठंड लग रही है|झप्पी|पास दो|पकड़ो|गोल|अब बेहतर लग रहा है|अभी भी घबराहट है|मैंने कर दिखाया|तुम पर गर्व है|बधाई हो|हमने मिलकर कर दिखाया|कोई बात नहीं
क्या कर रहे हो|काम कर रहा हूँ|खाना बना रहा हूँ|टहल रहा हूँ|लेटा हूँ|पढ़ रहा हूँ|कुछ नहीं
मूड कैसा है|बढ़िया|उदास हूँ|बस ठीक ठाक|बोर हो रहा हूँ|गुस्सा है|ज़बरदस्त
नींद कैसी आई|अच्छी|बुरी|बहुत अच्छी|पूरी नहीं हुई|डरावने सपने आए|सपने में तुम आए
क्या पी रहे हो|कॉफी|चाय|पानी|कोको|जूस|लाते
कब पहुँचोगे|जल्द ही|पाँच मिनट में|एक घंटे में|पहुँच गया|देर हो रही है|पता नहीं
मिलेंगे क्या|आज|कल|इस वीकेंड|उम्मीद तो है|ज़रूर|लगता नहीं
कहाँ चलें|फ़िल्म देखने|पार्क में|समुद्र किनारे|डांस करने|कैफ़े में|घर
खेलोगे|हाँ ज़रूर|मैं तैयार हूँ|काम के बाद|पहले तुम|फिर से खेलें|मैं नहीं खेलूँगा
मैच कैसा रहा|हम जीत गए|हम हार गए|बराबरी रही|मुश्किल था|मैंने गोल किया|क्या मैच था
कोई खबर|नौकरी मिल गई|पास हो गया|अभी कुछ नहीं|सरप्राइज़ है|सब बदल गया|जवाब का इंतज़ार है
काम कैसा चल रहा है|बहुत काम है|ठीक चल रहा है|प्रमोशन मिला|तंग आ गया हूँ|मुश्किल है|नया आइडिया आया
पसंद आया|बहुत ज़्यादा|कमाल का|शाहकार है|और उम्मीद थी|मेरी पसंद का नहीं|बस वाह
डिब्बे में क्या है|सरप्राइज़|तुम्हारे लिए तोहफ़ा|अंदाज़ा लगाओ|एक किताब|तस्वीरें|राज़ है
किसकी याद आ रही है|तुम्हारी|दोस्तों की|परिवार की|सबकी|मेरी बिल्ली की|घर की
साथ चाहिए|मेरे पास रहो|बस सुनो|डर लग रहा है|थोड़ा सा|अब ठीक हूँ|शुक्रिया
क्या परेशानी है|हमारी बहस हुई|भूल गया|मैं गलत था|मेरी गलती है|फँस गया हूँ|ये नाइंसाफ़ी है
नाराज़ हो|अभी भी थोड़ा|बुरा लगा|अब नहीं|चिढ़ हो रही है|जलन हो रही है|बस बहुत हुआ
पक्का है|एकदम पक्का|कोशिश करना चाहता हूँ|शक है|यकीन नहीं होता|कुछ गड़बड़ है|देखेंगे
कैसा महसूस कर रहे हो|बहुत खुश हूँ|उलझन में हूँ|अजीब लग रहा है|शर्म आ रही है|घबरा रहा हूँ|बेबस हूँ
क्या प्लान है|पढ़ाई|आराम|घूमने के सपने|ट्रेनिंग पर जा रहा हूँ|कोई प्लान नहीं|बदलाव चाहिए
मुस्कुरा क्यों रहे हो|चुटकुला याद आया|तुम्हारा ख्याल आया|तारीफ़ मिली|अब समझ आया|खुश हूँ|तुमने दिल छू लिया
मौसम कैसा है|बारिश हो रही है|धूप है|आँधी तूफ़ान|बर्फ़ पड़ रही है|ठंड है|गरमी है
सो गए क्या|अभी नहीं|लगभग|नींद नहीं आ रही|सोच रहा हूँ|आँख लग रही है|तुम्हारा इंतज़ार है

ar
وصلت البيت للتو|ما زلت في الطريق|أنتظرك|في العمل|تفرغت الآن|أكلت بالفعل|لنطلب بيتزا|ما زلت أفكر
لا طاقة لي|ارتحت الآن|دقيقة واحدة|هيا بنا|دائما|أنا أستمع|ماذا حدث|بالتأكيد
أنا متوتر|هل نرقص|هل نلعب كرة القدم|هل يمكنني أن أحضنك|قهوتي|تفضل|لذيذ|أين أنت|في الطريق|أنتظر|ساخنة جدا
أنا متعب|أشعر بالبرد|أحضنك|مرر الكرة|خذها|هدف|أشعر بتحسن|ما زلت متوترا|نجحت|أنا فخور بك|مبروك|نجحنا معا|لا بأس
ماذا تفعل|أعمل|أطبخ|أتمشى|مستلقي|أقرأ|لا شيء
كيف مزاجك|ممتاز|حزين|عادي|أشعر بالملل|غاضب|رائع
كيف نمت|جيدا|بشكل سيئ|رائع|لم أنم كفاية|رأيت كوابيس|حلمت بك
ماذا تشرب|قهوة|شاي|ماء|كاكاو|عصير|لاتيه
متى تصل|قريبا|بعد خمس دقائق|بعد ساعة|وصلت|سأتأخر|لا أعرف
هل سنلتقي|اليوم|غدا|نهاية الأسبوع|أتمنى ذلك|طبعا|أشك في ذلك
إلى أين نذهب|إلى السينما|إلى الحديقة|إلى البحر|لنرقص|إلى المقهى|إلى البيت
هل نلعب|أكيد|أنا جاهز|بعد العمل|أنت أولا|أريد جولة أخرى|سأعتذر هذه المرة
كيف كانت المباراة|فزنا|خسرنا|تعادل|كانت صعبة|سجلت هدفا|يا لها من مباراة
هل من جديد|حصلت على الوظيفة|نجحت في الامتحان|لا جديد بعد|مفاجأة|تغير كل شيء|أنتظر الرد
كيف العمل|غارق في العمل|حسب الخطة|حصلت على ترقية|سئمت|صعب|فكرة جديدة
هل أعجبك|جدا|لا يصدق|تحفة|توقعت أكثر|ليس من ذوقي|مذهل
ماذا في الصندوق|مفاجأة|هدية لك|خمن|كتاب|صور|سر
من تشتاق إليه|إليك|أصدقائي|عائلتي|الجميع|قطتي|البيت
تحتاج دعما|ابق معي|فقط استمع|أنا خائف|قليلا|أفضل الآن|شكرا لك
ما الخطب|تشاجرنا|نسيت|كنت مخطئا|غلطي|أنا عالق|هذا ظلم
هل أنت غاضب|ما زلت غاضبا قليلا|أنا مجروح|لم أعد غاضبا|هذا مزعج|أنا أغار|كفى
هل أنت متأكد|تماما|أريد المحاولة|لدي شكوك|لا أصدق|هناك شيء غريب|سنرى
بماذا تشعر|أنا مسرور|أنا حائر|أشعر بعدم الارتياح|أنا محرج|أنا متوتر|أنا يائس
ما خططك|أدرس|أرتاح|أحلم برحلة|ذاهب للتمرين|بلا خطط|أريد التغيير
لماذا تبتسم|تذكرت نكتة|أفكر فيك|تلقيت مديحا|فهمت الآن|أنا سعيد|تأثرت بك
كيف الطقس|تمطر|مشمس|عاصفة رعدية|ثلج|بارد|دافئ
هل نمت|ليس بعد|تقريبا|لا أستطيع النوم|أفكر|يغلبني النوم|كنت أنتظرك

he
הרגע הגעתי הביתה|עדיין בדרך|מחכה לך|בעבודה|פנוי עכשיו|כבר אכלתי|נזמין פיצה|עדיין חושב
אין לי כוח|נחתי עכשיו|רק דקה|בוא נלך|תמיד|אני מקשיב|מה קרה|כמובן
אני לחוץ|נרקוד|נשחק כדורגל|אפשר לחבק אותך|הקפה שלי|בבקשה|טעים|איפה אתה|בדרך|מחכה|חם מדי
אני עייף|קר לי|חיבוקים|תמסור|תפוס|גול|אני מרגיש טוב יותר|עדיין לחוץ|הצלחתי|גאה בך|כל הכבוד|עשינו את זה ביחד|זה בסדר
מה אתה עושה|עובד|מבשל|מטייל|שוכב|קורא|כלום
איך מצב הרוח|מצוין|עצוב|ככה ככה|משועמם|כועס|מדהים
איך ישנת|טוב|גרוע|מעולה|לא מספיק|היו לי סיוטים|חלמתי עליך
מה אתה שותה|קפה|תה|מים|קקאו|מיץ|לאטה
מתי תגיע|בקרוב|בעוד חמש דקות|בעוד שעה|כבר פה|אני מאחר|לא יודע
ניפגש|היום|מחר|בסוף השבוע|מקווה שכן|בטח|בספק
לאן נלך|לקולנוע|לפארק|לים|לרקוד|לבית קפה|הביתה
רוצה לשחק|בכיף|אני מוכן|אחרי העבודה|אתה קודם|עוד סיבוב|אוותר
איך היה המשחק|ניצחנו|הפסדנו|תיקו|היה קשה|הבקעתי|איזה משחק
מה חדש|התקבלתי לעבודה|עברתי|בינתיים שקט|הפתעה|הכל השתנה|מחכה לתשובה
איך בעבודה|עמוס מאוד|לפי התוכנית|קיבלתי קידום|נמאס לי|קשה|רעיון חדש
אהבת|מאוד|לא ייאמן|יצירת מופת|ציפיתי ליותר|לא בשבילי|פשוט וואו
מה בקופסה|הפתעה|מתנה בשבילך|תנחש|ספר|תמונות|סוד
למי אתה מתגעגע|אליך|לחברים|למשפחה|לכולם|לחתול שלי|לבית
צריך תמיכה|תישאר איתי|רק תקשיב|אני מפחד|קצת|עכשיו יותר טוב|תודה לך
מה לא בסדר|רבנו|שכחתי|טעיתי|באשמתי|אני תקוע|זה לא הוגן
אתה כועס|עדיין קצת|נפגעתי|כבר לא|זה מעצבן|אני מקנא|די כבר
אתה בטוח|לגמרי|אני רוצה לנסות|יש לי ספקות|אני לא מאמין|משהו מוזר|נראה
איך אתה מרגיש|אני מאושר|אני מבולבל|לא נעים לי|אני נבוך|אני לחוץ|אני מיואש
יש תוכניות|לומד|נח|חולם על טיול|יוצא לאימון|אין תוכניות|רוצה שינוי
למה אתה מחייך|נזכרתי בבדיחה|חושב עליך|קיבלתי מחמאה|עכשיו הבנתי|אני שמח|ריגשת אותי
איך מזג האוויר|יורד גשם|יש שמש|סופת רעמים|שלג|קר|חמים
כבר ישן|עוד לא|כמעט|לא נרדם|חושב|מתחיל להירדם|חיכיתי לך

fa
تازه رسیدم خونه|هنوز تو راهم|منتظرتم|سر کارم|الان آزادم|غذا خوردم|پیتزا سفارش بدیم|هنوز دارم فکر می‌کنم
انرژی ندارم|الان استراحت کردم|یه دقیقه|بریم|همیشه|گوش می‌دم|چی شد|حتما
استرس دارم|برقصیم|فوتبال بازی کنیم|می‌تونم بغلت کنم|قهوه من|بفرما|خوشمزه‌ست|کجایی|تو راهم|منتظرم|خیلی داغه
خسته‌ام|سردمه|بغلت می‌کنم|پاس بده|بگیر|گل|بهتر شدم|هنوز استرس دارم|انجامش دادم|بهت افتخار می‌کنم|تبریک|با هم انجامش دادیم|اشکالی نداره
چیکار می‌کنی|کار می‌کنم|آشپزی می‌کنم|قدم می‌زنم|دراز کشیدم|کتاب می‌خونم|هیچی
حس و حالت چطوره|عالی|ناراحتم|معمولی|حوصله‌ام سر رفته|عصبانیم|فوق‌العاده
چطور خوابیدی|خوب|بد|عالی|کم خوابیدم|کابوس دیدم|خوابت رو دیدم
چی می‌نوشی|قهوه|چای|آب|کاکائو|آبمیوه|لاته
کی می‌رسی|به زودی|پنج دقیقه دیگه|یه ساعت دیگه|رسیدم|دیر می‌رسم|نمی‌دونم
همدیگه رو می‌بینیم|امروز|فردا|آخر هفته|امیدوارم|حتما|شک دارم
کجا بریم|سینما|پارک|دریا|رقص|کافه|خونه
بازی کنیم|باشه|آماده‌ام|بعد از کار|اول تو|دوباره بازی کنیم|من نیستم
بازی چطور بود|بردیم|باختیم|مساوی شد|سخت بود|گل زدم|چه بازی‌ای
چه خبر|استخدام شدم|قبول شدم|فعلا خبری نیست|یه سورپرایز|همه چیز عوض شد|منتظر جوابم
کار چطوره|سرم شلوغه|طبق برنامه|ترفیع گرفتم|کلافه شدم|سخته|ایده جدید
خوشت اومد|خیلی|باورنکردنی|شاهکاره|بیشتر انتظار داشتم|سلیقه من نیست|واقعا محشره
توی جعبه چیه|سورپرایز|هدیه برای تو|حدس بزن|کتاب|عکس|رازه
دلت برای کی تنگ شده|تو|دوستام|خانواده‌ام|همه|گربه‌ام|خونه
حمایت می‌خوای|کنارم بمون|فقط گوش بده|می‌ترسم|کمی|الان بهترم|ممنونم
مشکل چیه|دعوامون شد|یادم رفت|اشتباه کردم|تقصیر منه|گیر کردم|منصفانه نیست
عصبانی هستی|هنوز یه کم|دلم شکسته|دیگه نه|اعصابم رو خرد می‌کنه|حسودیم می‌شه|دیگه بسه
مطمئنی|کاملا|می‌خوام امتحان کنم|شک دارم|باورم نمی‌شه|یه چیزی درست نیست|می‌بینیم
چه حسی داری|خیلی خوشحالم|گیج شدم|معذبم|خجالت می‌کشم|استرس دارم|ناامیدم
چه برنامه‌ای داری|درس می‌خونم|استراحت می‌کنم|رویای سفر دارم|می‌رم تمرین|برنامه‌ای ندارم|تغییر می‌خوام
چرا می‌خندی|یاد یه جوک افتادم|به تو فکر می‌کنم|ازم تعریف کردن|الان فهمیدم|خوشحالم|تحت تاثیرم قرار دادی
هوا چطوره|بارون میاد|آفتابیه|رعد و برق|برف|سرده|گرمه
خوابیدی|هنوز نه|تقریبا|خوابم نمی‌بره|فکر می‌کنم|دارم خوابم می‌بره|منتظرت بودم

ur
ابھی گھر پہنچا|ابھی راستے میں ہوں|تمہارا انتظار ہے|کام پر ہوں|اب فارغ ہوں|کھا لیا|پیزا منگواتے ہیں|ابھی سوچ رہا ہوں
ہمت نہیں|اب آرام کر لیا|ایک منٹ|چلو|ہمیشہ|سن رہا ہوں|کیا ہوا|ضرور
گھبرا رہا ہوں|ناچیں|فٹ بال کھیلیں|گلے لگا لوں|میری کافی|یہ لو|مزے دار|کہاں ہو|راستے میں ہوں|انتظار ہے|بہت گرم
میں تھکا ہوں|سردی لگ رہی ہے|گلے لگاتا ہوں|پاس دو|پکڑو|گول|اب بہتر ہوں|اب بھی گھبراہٹ ہے|میں نے کر دکھایا|تم پر فخر ہے|مبارک ہو|ہم نے مل کر کیا|کوئی بات نہیں
کیا کر رہے ہو|کام کر رہا ہوں|کھانا بنا رہا ہوں|ٹہل رہا ہوں|لیٹا ہوں|پڑھ رہا ہوں|کچھ نہیں
مزاج کیسا ہے|بہترین|اداس|بس ٹھیک|بور ہو رہا ہوں|غصے میں ہوں|زبردست
نیند کیسی رہی|اچھی|بری|بہترین|پوری نہیں ہوئی|ڈراؤنے خواب آئے|تمہارا خواب دیکھا
کیا پی رہے ہو|کافی|چائے|پانی|کوکو|جوس|لاتے
کب پہنچو گے|جلد|پانچ منٹ میں|ایک گھنٹے میں|پہنچ گیا|دیر ہو رہی ہے|پتا نہیں
ملیں گے|آج|کل|ہفتے کے آخر میں|امید ہے|ضرور|شک ہے
کہاں چلیں|سینما|پارک|سمندر پر|ناچنے|کیفے|گھر
کھیلنا ہے|بالکل|میں تیار ہوں|کام کے بعد|پہلے تم|دوبارہ مقابلہ|میں نہیں کھیلوں گا
میچ کیسا رہا|جیت گئے|ہار گئے|برابر رہا|مشکل تھا|میں نے گول کیا|کیا میچ تھا
کوئی خبر|نوکری مل گئی|پاس ہو گیا|ابھی خاموشی ہے|ایک سرپرائز|سب بدل گیا|جواب کا انتظار ہے
کام کیسا ہے|بہت کام ہے|منصوبے کے مطابق|ترقی مل گئی|تنگ آ گیا|مشکل|نیا خیال
پسند آیا|بہت زیادہ|ناقابل یقین|شاہکار|زیادہ امید تھی|میرے لیے نہیں|واہ
ڈبے میں کیا ہے|سرپرائز|تمہارے لیے تحفہ|اندازہ لگاؤ|کتاب|تصویریں|راز
کس کی یاد آتی ہے|تمہاری|دوستوں کی|گھر والوں کی|سب کی|اپنی بلی کی|گھر کی
سہارے کی ضرورت ہے|میرے ساتھ رہو|بس سنو|مجھے ڈر لگ رہا ہے|تھوڑا|اب بہتر ہے|شکریہ
کیا مسئلہ ہے|ہماری لڑائی ہوئی|بھول گیا|میں غلط تھا|میری غلطی|پھنس گیا|یہ ناانصافی ہے
ناراض ہو|ابھی تھوڑا|دل دکھا ہے|اب نہیں|چڑ ہوتی ہے|مجھے حسد ہے|بس کرو
یقین ہے|بالکل|کوشش کرنا چاہتا ہوں|شک ہے|یقین نہیں آتا|کچھ گڑبڑ ہے|دیکھیں گے
کیسا محسوس کر رہے ہو|بہت خوش ہوں|الجھن میں ہوں|عجیب لگ رہا ہے|شرمندہ ہوں|گھبرا رہا ہوں|مایوس ہوں
کیا ارادہ ہے|پڑھائی|آرام|سفر کا خواب|ورزش کرنے جا رہا ہوں|کوئی منصوبہ نہیں|تبدیلی چاہتا ہوں
کیوں مسکرا رہے ہو|ایک لطیفہ یاد آیا|تمہارا خیال آیا|تعریف ہوئی|اب سمجھ آیا|میں خوش ہوں|تم نے دل چھو لیا
موسم کیسا ہے|بارش|دھوپ|گرج چمک|برف|سردی|گرمی
سو گئے|ابھی نہیں|تقریباً|نیند نہیں آ رہی|سوچ رہا ہوں|نیند آ رہی ہے|تمہارا انتظار تھا

tr
Eve yeni geldim|Hâlâ yoldayım|Seni bekliyorum|İşteyim|Artık müsaitim|Yemek yedim|Pizza söyleyelim|Hâlâ düşünüyorum
Halim kalmadı|Dinlendim artık|Bir dakika|Hadi gidelim|Her zaman|Dinliyorum|Ne oldu|Tabii ki
Çok heyecanlıyım|Dans edelim mi|Futbol oynayalım mı|Sana sarılabilir miyim|Kahvem nerede|Buyur|Çok lezzetli|Neredesin|Yoldayım|Bekliyorum|Çok sıcak
Yoruldum|Üşüyorum|Sarıldım|Pas ver|Yakala|Gol|Daha iyiyim|Hâlâ heyecanlıyım|Başardım|Seninle gurur duyuyorum|Tebrikler|Birlikte başardık|Sorun değil
Ne yapıyorsun|Çalışıyorum|Yemek yapıyorum|Yürüyorum|Uzanıyorum|Kitap okuyorum|Hiç
Keyfin nasıl|Harika|Üzgünüm|Eh işte|Sıkıldım|Kızgınım|Muhteşem
Nasıl uyudun|İyi|Kötü|Çok iyi|Yetmedi|Kabus gördüm|Rüyamda seni gördüm
Ne içiyorsun|Kahve|Çay|Su|Kakao|Meyve suyu|Latte
Ne zaman geleceksin|Yakında|Beş dakikaya|Bir saate|Geldim bile|Gecikiyorum|Bilmiyorum
Görüşecek miyiz|Bugün|Yarın|Bu hafta sonu|Umarım|Kesinlikle|Sanmıyorum
Nereye gidelim|Sinemaya|Parka|Deniz kenarına|Dansa|Kafeye|Eve
Oynayalım mı|Olur|Hazırım|İşten sonra|Önce sen|Rövanş|Ben pas
Maç nasıldı|Kazandık|Kaybettik|Berabere|Zordu|Gol attım|Ne maçtı
Haber var mı|İşe alındım|Geçtim|Şimdilik sessiz|Sürpriz var|Her şey değişti|Cevap bekliyorum
İşler nasıl|Başımı kaşıyacak vaktim yok|Yolunda|Terfi aldım|Bıktım|Zor|Yeni bir fikrim var
Beğendin mi|Çok|İnanılmaz|Şaheser|Daha fazlasını bekliyordum|Bana göre değil|Vay be
Kutuda ne var|Sürpriz|Sana hediye|Tahmin et|Bir kitap|Fotoğraflar|Sır
Kimi özledin|Seni|Arkadaşlarımı|Ailemi|Herkesi|Kedimi|Evimi
Desteğe ihtiyacın var mı|Yanımda kal|Sadece dinle|Korkuyorum|Biraz|Şimdi daha iyiyim|Teşekkür ederim
Sorun ne|Tartıştık|Unuttum|Yanıldım|Benim hatam|Takıldım|Bu haksızlık
Kızgın mısın|Hâlâ biraz|Kırıldım|Artık değil|Sinir bozucu|Kıskanıyorum|Yeter artık
Emin misin|Kesinlikle|Denemek istiyorum|Şüphelerim var|İnanmıyorum|Bir tuhaflık var|Göreceğiz
Nasıl hissediyorsun|Çok sevindim|Kafam karıştı|Tuhaf hissediyorum|Utandım|Gerginim|Çaresizim
Planın var mı|Ders çalışacağım|Dinleneceğim|Seyahat hayali kuruyorum|Antrenmana gidiyorum|Planım yok|Değişiklik istiyorum
Neden gülümsüyorsun|Bir fıkra hatırladım|Seni düşünüyorum|İltifat aldım|Şimdi anladım|Mutluyum|Beni duygulandırdın
Hava nasıl|Yağmurlu|Güneşli|Gök gürültülü sağanak|Kar yağıyor|Soğuk|Ilık
Uyudun mu|Henüz değil|Neredeyse|Uyuyamıyorum|Düşünüyorum|Uykuya dalıyorum|Seni bekliyorum

id
Baru sampai rumah|Masih di jalan|Nunggu kamu|Di kantor|Sekarang sudah luang|Sudah makan|Pesan pizza yuk|Masih mikir
Habis tenaga|Sudah cukup istirahat|Sebentar|Ayo berangkat|Selalu|Aku dengarkan|Ada apa tadi|Tentu saja
Aku gugup|Mau menari bareng|Main bola yuk|Boleh aku peluk|Kopiku mana|Ini dia|Enak banget|Kamu di mana|Lagi di jalan|Menunggu|Terlalu panas
Aku lelah|Aku kedinginan|Peluk dulu|Umpan ke sini|Tangkap|Gol|Sudah lebih baik|Masih gugup|Aku berhasil|Bangga padamu|Selamat|Kita berhasil bersama|Tidak apa-apa
Lagi apa|Lagi kerja|Masak|Jalan-jalan|Rebahan|Baca buku|Tidak ngapa-ngapain
Suasana hatimu gimana|Bagus banget|Sedih|Biasa saja|Bosan|Marah|Luar biasa
Tidurmu gimana|Nyenyak|Kurang nyenyak|Pulas sekali|Kurang tidur|Mimpi buruk|Mimpiin kamu
Minum apa|Kopi|Teh|Air putih|Cokelat panas|Jus|Latte
Kapan sampai|Sebentar lagi|Lima menit lagi|Satu jam lagi|Sudah sampai|Terlambat nih|Tidak tahu
Kita jadi ketemu|Hari ini|Besok|Akhir pekan ini|Semoga|Pasti|Sepertinya tidak
Kita ke mana|Ke bioskop|Ke taman|Ke pantai|Pergi menari|Ke kafe|Pulang
Mau main|Boleh|Aku siap|Sepulang kerja|Kamu duluan|Main lagi|Aku lewat dulu
Gimana pertandingannya|Kita menang|Kita kalah|Seri|Berat|Aku cetak gol|Seru banget
Ada kabar baru|Aku diterima kerja|Aku lulus|Belum ada kabar|Ada kejutan|Semua berubah|Menunggu balasan
Kerjaan gimana|Menumpuk|Sesuai rencana|Naik jabatan|Sudah muak|Sulit|Ada ide baru
Kamu suka|Suka banget|Luar biasa|Mahakarya|Harapanku lebih tinggi|Bukan seleraku|Wah keren
Apa isi kotaknya|Kejutan|Hadiah untukmu|Coba tebak|Buku|Foto|Rahasia
Kangen siapa|Kamu|Teman-temanku|Keluargaku|Semuanya|Kucingku|Rumah
Butuh dukungan|Temani aku|Dengarkan saja|Aku takut|Sedikit|Sekarang mendingan|Terima kasih
Ada masalah apa|Kami bertengkar|Lupa|Aku keliru|Salahku|Aku buntu|Tidak adil
Kamu marah|Masih sedikit|Aku sakit hati|Sudah tidak|Bikin kesal|Aku cemburu|Sudah cukup
Kamu yakin|Yakin sekali|Aku mau coba|Aku ragu|Aku tidak percaya|Ada yang aneh|Kita lihat saja
Apa yang kamu rasakan|Aku senang sekali|Aku bingung|Aku canggung|Aku malu|Aku gugup|Aku putus asa
Ada rencana|Belajar|Istirahat|Ingin liburan|Mau latihan|Tidak ada rencana|Ingin perubahan
Kenapa senyum|Ingat lelucon|Lagi mikirin kamu|Dapat pujian|Sekarang aku paham|Aku bahagia|Aku terharu karenamu
Cuacanya gimana|Hujan|Cerah|Hujan petir|Salju|Dingin|Hangat
Sudah tidur|Belum|Hampir|Tidak bisa tidur|Lagi mikir|Hampir tertidur|Menunggu kamu

vi
Vừa về nhà|Vẫn đang trên đường|Đang đợi bạn|Đang ở chỗ làm|Giờ rảnh rồi|Ăn rồi|Đặt pizza nhé|Vẫn đang nghĩ
Hết sức rồi|Nghỉ đủ rồi|Chờ một phút|Đi thôi|Lúc nào cũng vậy|Mình đang nghe|Có chuyện gì vậy|Tất nhiên
Mình hồi hộp quá|Nhảy cùng nhau nhé|Đá bóng không|Mình ôm bạn được không|Cà phê của mình đâu|Của bạn đây|Ngon quá|Bạn ở đâu|Đang tới|Đang đợi|Nóng quá
Mình mệt rồi|Mình lạnh quá|Ôm nhé|Chuyền đi|Bắt lấy|Vào rồi|Thấy đỡ hơn rồi|Vẫn hồi hộp|Mình làm được rồi|Tự hào về bạn|Chúc mừng|Chúng ta cùng làm được rồi|Không sao đâu
Đang làm gì|Đang làm việc|Đang nấu ăn|Đang đi dạo|Đang nằm|Đang đọc sách|Không làm gì cả
Tâm trạng thế nào|Rất tốt|Buồn|Bình thường|Chán|Bực mình|Tuyệt vời
Ngủ thế nào|Ngon|Không ngon|Rất ngon|Chưa đủ giấc|Gặp ác mộng|Mơ thấy bạn
Đang uống gì|Cà phê|Trà|Nước|Ca cao|Nước ép|Latte
Khi nào đến|Sắp rồi|Năm phút nữa|Một tiếng nữa|Đến rồi|Sắp trễ rồi|Không biết
Mình có gặp nhau không|Hôm nay|Ngày mai|Cuối tuần này|Mong là vậy|Chắc chắn rồi|Chắc khó
Mình đi đâu đây|Đi xem phim|Ra công viên|Ra biển|Đi nhảy|Ra quán cà phê|Về nhà
Chơi không|Chơi chứ|Mình sẵn sàng rồi|Tan làm nhé|Bạn trước đi|Đấu lại|Mình xin kiếu
Trận đấu thế nào|Thắng rồi|Thua rồi|Hòa|Khó lắm|Mình ghi bàn|Trận đấu quá hay
Có tin gì mới không|Mình được nhận rồi|Mình đậu rồi|Vẫn im ắng|Có bất ngờ|Mọi thứ thay đổi rồi|Đang chờ hồi âm
Công việc thế nào|Bận túi bụi|Đúng tiến độ|Được thăng chức|Chán ngấy rồi|Khó|Có ý tưởng mới
Thích không|Rất thích|Không thể tin nổi|Một kiệt tác|Mình kỳ vọng hơn|Không hợp gu mình|Quá đỉnh
Trong hộp có gì|Bất ngờ|Quà cho bạn|Đoán xem|Một cuốn sách|Ảnh|Bí mật
Bạn nhớ ai|Bạn|Bạn bè|Gia đình|Mọi người|Mèo nhà mình|Nhớ nhà
Cần người bên cạnh không|Ở lại với mình|Chỉ cần lắng nghe|Mình sợ|Một chút|Giờ đỡ rồi|Cảm ơn
Sao vậy|Bọn mình cãi nhau|Quên mất|Mình sai rồi|Lỗi của mình|Mình bí rồi|Không công bằng
Bạn giận à|Vẫn còn một chút|Mình bị tổn thương|Hết rồi|Bực thật|Mình ghen|Đủ rồi
Bạn chắc chứ|Chắc chắn|Mình muốn thử|Mình còn nghi ngờ|Mình không tin|Có gì đó không ổn|Để xem
Bạn cảm thấy thế nào|Mình vui lắm|Mình bối rối|Mình thấy khó xử|Mình ngượng quá|Mình hồi hộp|Mình tuyệt vọng
Có kế hoạch gì không|Học bài|Nghỉ ngơi|Mơ đi du lịch|Đi tập|Chưa có kế hoạch|Muốn thay đổi
Sao bạn cười|Nhớ ra một câu chuyện cười|Đang nghĩ về bạn|Được khen|Giờ hiểu rồi|Mình hạnh phúc|Bạn làm mình cảm động
Thời tiết thế nào|Mưa|Nắng|Mưa giông|Có tuyết|Lạnh|Ấm
Ngủ chưa|Chưa|Sắp rồi|Không ngủ được|Đang suy nghĩ|Sắp ngủ rồi|Đang đợi bạn

ru
Только что вернулся домой|Ещё в пути|Жду тебя|На работе|Уже свободен|Уже поел|Давай закажем пиццу|Ещё думаю
Нет сил|Уже отдохнул|Минутку|Поехали|Всегда|Я слушаю|Что случилось|Конечно
Я волнуюсь|Потанцуем|Сыграем в футбол|Можно тебя обнять|Мой кофе|Держи|Вкусно|Ты где|Уже еду|Жду|Слишком горячо
Я устал|Мне холодно|Обнимаю|Дай пас|Лови|Гол|Мне уже лучше|Всё ещё волнуюсь|У меня получилось|Горжусь тобой|Поздравляю|Мы сделали это вместе|Всё в порядке
Что делаешь|Работаю|Готовлю|Гуляю|Лежу|Читаю|Ничего
Как настроение|Отличное|Грустно|Так себе|Скучно|Злюсь|Потрясающее
Как спалось|Хорошо|Плохо|Прекрасно|Мало|Снились кошмары|Ты мне приснилась
Что пьёшь|Кофе|Чай|Воду|Какао|Сок|Латте
Когда будешь|Скоро|Через пять минут|Через час|Уже здесь|Опаздываю|Не знаю
Увидимся|Сегодня|Завтра|На выходных|Надеюсь|Обязательно|Сомневаюсь
Куда пойдём|В кино|В парк|На море|Танцевать|В кафе|Домой
Поиграем|Давай|Я готов|После работы|Ты первый|Реванш|Я пас
Как игра|Мы выиграли|Проиграли|Ничья|Было тяжело|Я забил|Вот это матч
Есть новости|Меня взяли на работу|Я сдал|Пока тихо|Есть сюрприз|Всё изменилось|Жду ответа
Как работа|Завал|Всё по плану|Меня повысили|Надоело|Сложно|Новая идея
Понравилось|Очень|Невероятно|Шедевр|Ожидал большего|Не моё|Просто вау
Что в коробке|Сюрприз|Подарок для тебя|Угадай|Книга|Фотографии|Секрет
По кому скучаешь|По тебе|По друзьям|По семье|По всем|По коту|По дому
Нужна поддержка|Побудь со мной|Просто послушай|Мне страшно|Немного|Уже легче|Спасибо
Что не так|Поссорились|Забыл|Я ошибся|Моя вина|Я застрял|Это несправедливо
Сердишься|Ещё немного|Мне обидно|Уже нет|Это раздражает|Ревную|Хватит уже
Ты уверен|Абсолютно|Хочу попробовать|Есть сомнения|Не верю|Что-то не так|Посмотрим
Как ты себя чувствуешь|Я в восторге|Я растерян|Мне неловко|Мне стыдно|Я волнуюсь|Я в отчаянии
Какие планы|Учиться|Отдыхать|Мечтаю о путешествии|Иду на тренировку|Без планов|Хочу перемен
Почему улыбаешься|Вспомнил шутку|Думаю о тебе|Мне сделали комплимент|Теперь понял|Я счастлив|Ты меня растрогала
Как погода|Дождь|Солнечно|Гроза|Снег|Холодно|Тепло
Уже спишь|Ещё нет|Почти|Не спится|Думаю|Засыпаю|Жду тебя

bn
এইমাত্র বাড়ি এলাম|এখনও পথে আছি|তোমার অপেক্ষায় আছি|কাজে আছি|এখন ফাঁকা|খেয়ে নিয়েছি|পিৎজা অর্ডার করি|এখনও ভাবছি
শক্তি নেই|এখন বিশ্রাম হয়ে গেছে|এক মিনিট|চলো|সবসময়|শুনছি|কী হয়েছে|অবশ্যই
খুব দুশ্চিন্তা হচ্ছে|নাচবে|ফুটবল খেলবে|তোমাকে জড়িয়ে ধরি|আমার কফি|এই নাও|দারুণ স্বাদ|কোথায় আছো|আসছি|অপেক্ষা করছি|বড্ড গরম
আমি ক্লান্ত|ঠান্ডা লাগছে|জড়িয়ে ধরলাম|পাস দাও|ধরো|গোল|এখন ভালো লাগছে|এখনও চিন্তা হচ্ছে|আমি পেরেছি|তোমাকে নিয়ে গর্বিত|অভিনন্দন|আমরা একসাথে পেরেছি|ঠিক আছে
কী করছো|কাজ করছি|রান্না করছি|হাঁটছি|শুয়ে আছি|পড়ছি|কিছু না
মন কেমন|চমৎকার|মন খারাপ|এই তো|বোর লাগছে|রাগ হচ্ছে|অসাধারণ
ঘুম কেমন হলো|ভালো|খারাপ|দারুণ|ঘুম হয়নি ঠিকমতো|দুঃস্বপ্ন দেখেছি|তোমাকে স্বপ্নে দেখেছি
কী খাচ্ছো এখন|কফি|চা|জল|কোকো|জুস|লাতে
কখন পৌঁছাবে|শিগগিরই|পাঁচ মিনিটে|এক ঘণ্টায়|পৌঁছে গেছি|দেরি হচ্ছে|জানি না
দেখা হবে|আজ|কাল|এই সপ্তাহান্তে|আশা করি হবে|নিশ্চয়ই|সন্দেহ আছে
কোথায় যাব|সিনেমা দেখতে|পার্কে|সমুদ্রের ধারে|নাচতে|ক্যাফেতে|বাড়ি
খেলবে|নিশ্চয়ই|আমি তৈরি|কাজের পরে|আগে তুমি|আবার খেলি|আমি থাকছি না
খেলা কেমন হলো|আমরা জিতেছি|আমরা হেরেছি|ড্র হয়েছে|কঠিন ছিল|গোল করেছি|কী ম্যাচ ছিল
কোনো খবর|চাকরি পেয়েছি|পাস করেছি|এখনও কিছু না|একটা চমক|সব বদলে গেছে|উত্তরের অপেক্ষায়
কাজ কেমন চলছে|অনেক চাপ|ঠিক চলছে|প্রমোশন পেয়েছি|আর পারছি না|কঠিন|নতুন ভাবনা
পছন্দ হয়েছে|খুবই|অবিশ্বাস্য|অনবদ্য সৃষ্টি|আরও আশা করেছিলাম|আমার পছন্দের নয়|এক কথায় দারুণ
বাক্সে কী আছে|সারপ্রাইজ|তোমার জন্য উপহার|আন্দাজ করো|একটা বই|ছবি|গোপন কথা
কার কথা মনে পড়ছে|তোমার|বন্ধুদের|পরিবারের|সবার|আমার বিড়ালের|বাড়ির
পাশে কাউকে দরকার|আমার পাশে থাকো|শুধু শোনো|ভয় লাগছে|একটু|এখন ভালো|ধন্যবাদ
কী সমস্যা|ঝগড়া হয়েছে|ভুলে গেছি|আমি ভুল ছিলাম|আমার দোষ|আটকে গেছি|এটা অন্যায়
রাগ করেছো|এখনও একটু|কষ্ট পেয়েছি|এখন আর না|বিরক্ত লাগছে|হিংসে হচ্ছে|অনেক হয়েছে
তুমি নিশ্চিত|একদম|চেষ্টা করতে চাই|সন্দেহ আছে|বিশ্বাস হচ্ছে না|কিছু একটা ঠিক নেই|দেখা যাবে
কেমন লাগছে|ভীষণ খুশি|বুঝতে পারছি না|অস্বস্তি লাগছে|লজ্জা লাগছে|নার্ভাস লাগছে|অসহায় লাগছে
কী প্ল্যান|পড়াশোনা|বিশ্রাম|বেড়ানোর স্বপ্ন দেখছি|প্র্যাকটিসে যাচ্ছি|কিছু ভাবিনি|পরিবর্তন চাই
হাসছো কেন|একটা কৌতুক মনে পড়ল|তোমার কথা ভাবছি|প্রশংসা পেলাম|এবার বুঝেছি|আমি খুশি|তুমি মন ছুঁয়ে গেলে
আবহাওয়া কেমন|বৃষ্টি হচ্ছে|রোদ উঠেছে|বজ্রঝড়|তুষারপাত|ঠান্ডা|গরম
ঘুমিয়ে পড়েছো|এখনও না|প্রায়|ঘুম আসছে না|ভাবছি|ঘুমিয়ে পড়ছি|তোমার অপেক্ষায় আছি

nl
Net thuis|Nog onderweg|Ik wacht op je|Op het werk|Nu vrij|Al gegeten|Laten we pizza bestellen|Ik denk nog na
Geen energie|Nu uitgerust|Eén minuutje|Laten we gaan|Altijd|Ik luister|Wat is er gebeurd|Natuurlijk
Ik ben zenuwachtig|Zullen we dansen|Zullen we voetballen|Mag ik je knuffelen|Mijn koffie|Alsjeblieft|Heerlijk|Waar ben je|Ik ben onderweg|Ik wacht|Te heet
Ik ben moe|Ik heb het koud|Knuffels|Speel over|Vang|Doelpunt|Ik voel me beter|Nog steeds zenuwachtig|Het is me gelukt|Trots op je|Gefeliciteerd|We hebben het samen gedaan|Het is oké
Wat doe je|Werken|Koken|Wandelen|Ik lig op bed|Lezen|Niks
Hoe is je humeur|Uitstekend|Verdrietig|Gaat wel|Ik verveel me|Boos|Fantastisch
Hoe heb je geslapen|Goed|Slecht|Heerlijk|Te weinig|Nachtmerries gehad|Van je gedroomd
Wat drink je|Koffie|Thee|Water|Chocolademelk|Sap|Latte
Wanneer ben je er|Straks|Over vijf minuten|Over een uur|Ik ben er al|Ik ben wat later|Weet ik niet
Zien we elkaar|Vandaag|Morgen|Dit weekend|Ik hoop het|Zeker|Ik betwijfel het
Waar gaan we heen|Naar de bioscoop|Naar het park|Naar zee|Dansen|Naar een café|Naar huis
Zin om te spelen|Tuurlijk|Ik ben er klaar voor|Na het werk|Jij eerst|Revanche|Ik pas
Hoe was de wedstrijd|We hebben gewonnen|We hebben verloren|Gelijkspel|Het was zwaar|Ik heb gescoord|Wat een wedstrijd
Nog nieuws|Ik heb de baan|Ik ben geslaagd|Nog niets|Een verrassing|Alles is veranderd|Ik wacht op antwoord
Hoe gaat het op je werk|Ik kom om in het werk|Alles volgens plan|Promotie gekregen|Ik ben het zat|Zwaar|Nieuw idee
Vond je het leuk|Heel erg|Ongelooflijk|Een meesterwerk|Ik had meer verwacht|Niks voor mij|Gewoon wauw
Wat zit er in de doos|Verrassing|Een cadeau voor jou|Raad eens|Een boek|Foto's|Geheim
Wie mis je|Jou|Mijn vrienden|Mijn familie|Iedereen|Mijn kat|Thuis
Heb je steun nodig|Blijf bij me|Luister gewoon|Ik ben bang|Een beetje|Nu beter|Dank je
Wat is er aan de hand|We hadden ruzie|Vergeten|Ik had het mis|Mijn schuld|Ik zit vast|Dat is niet eerlijk
Ben je boos|Nog een beetje|Ik ben gekwetst|Niet meer|Het irriteert me|Ik ben jaloers|Nu is het genoeg
Weet je het zeker|Absoluut|Ik wil het proberen|Ik twijfel|Ik geloof het niet|Er klopt iets niet|We zullen zien
Hoe voel je je|Ik ben dolblij|Ik ben in de war|Ik voel me ongemakkelijk|Ik schaam me|Ik ben zenuwachtig|Ik ben wanhopig
Nog plannen|Studeren|Uitrusten|Ik droom van een reis|Ik ga trainen|Geen plannen|Ik wil verandering
Waarom glimlach je|Ik moest aan een grap denken|Ik denk aan je|Ik kreeg een compliment|Nu snap ik het|Ik ben blij|Je raakte me
Hoe is het weer|Het regent|Zonnig|Onweer|Het sneeuwt|Koud|Warm
Slaap je al|Nog niet|Bijna|Ik kan niet slapen|Aan het nadenken|Ik val in slaap|Ik wacht op je

sv
Kom precis hem|Fortfarande på väg|Väntar på dig|På jobbet|Ledig nu|Har redan ätit|Vi beställer pizza|Jag funderar fortfarande
Ingen energi|Utvilad nu|En minut|Nu kör vi|Alltid|Jag lyssnar|Vad hände|Självklart
Jag är nervös|Ska vi dansa|Ska vi spela fotboll|Får jag krama dig|Mitt kaffe|Varsågod|Jättegott|Var är du|På väg|Jag väntar|För varmt
Jag är trött|Jag fryser|Kramar|Passa|Fånga|Mål|Jag mår bättre|Fortfarande nervös|Jag klarade det|Stolt över dig|Grattis|Vi gjorde det tillsammans|Det är okej
Vad gör du|Jobbar|Lagar mat|Promenerar|Ligger ner|Läser|Inget
Hur är humöret|Utmärkt|Ledsen|Sådär|Uttråkad|Arg|Fantastiskt
Hur sov du|Bra|Dåligt|Jättebra|För lite|Hade mardrömmar|Drömde om dig
Vad dricker du|Kaffe|Te|Vatten|Varm choklad|Juice|Latte
När kommer du|Snart|Om fem minuter|Om en timme|Redan här|Jag blir sen|Vet inte
Ska vi ses|Idag|Imorgon|I helgen|Jag hoppas det|Absolut|Jag tvivlar på det
Vart ska vi gå|På bio|Till parken|Till havet|Ut och dansa|Till ett kafé|Hem
Vill du spela|Visst|Jag är redo|Efter jobbet|Du först|Revansch|Jag avstår
Hur gick matchen|Vi vann|Vi förlorade|Oavgjort|Det var tufft|Jag gjorde mål|Vilken match
Något nytt|Jag fick jobbet|Jag klarade provet|Tyst än så länge|En överraskning|Allt har förändrats|Väntar på svar
Hur går det på jobbet|Fullt upp|Allt går enligt plan|Jag blev befordrad|Jag är less|Tufft|Ny idé
Gillade du det|Väldigt mycket|Otroligt|Ett mästerverk|Hade väntat mig mer|Inte min grej|Bara wow
Vad är det i lådan|Överraskning|En present till dig|Gissa|En bok|Foton|Hemligt
Vem saknar du|Dig|Mina vänner|Min familj|Alla|Min katt|Mitt hem
Behöver du stöd|Stanna hos mig|Bara lyssna|Jag är rädd|Lite|Bättre nu|Tack
Vad är fel|Vi bråkade|Glömde|Jag hade fel|Mitt fel|Jag har fastnat|Det är orättvist
Är du arg|Lite fortfarande|Jag är sårad|Inte längre|Det är irriterande|Jag är svartsjuk|Nu räcker det
Är du säker|Absolut|Jag vill försöka|Jag tvivlar|Jag tror inte på det|Något känns fel|Vi får se
Hur känner du dig|Jag är överlycklig|Jag är förvirrad|Jag känner mig obekväm|Jag skäms|Jag är nervös|Jag är desperat
Några planer|Plugga|Vila|Drömmer om en resa|Ska träna|Inga planer|Jag vill ha förändring
Varför ler du|Kom på ett skämt|Tänker på dig|Fick en komplimang|Nu fattar jag|Jag är glad|Du rörde mig
Hur är vädret|Det regnar|Soligt|Åska|Det snöar|Kallt|Varmt
Sover du redan|Inte än|Nästan|Kan inte sova|Funderar|Håller på att somna|Väntar på dig

cs
Právě jsem přišel domů|Ještě jsem na cestě|Čekám na tebe|V práci|Teď mám čas|Už jsem jedl|Objednáme si pizzu|Ještě přemýšlím
Nemám sílu|Už jsem si odpočinul|Minutku|Jdeme na to|Vždycky|Poslouchám tě|Co se stalo|Samozřejmě
Jsem nervózní|Zatančíme si|Zahrajeme si fotbal|Můžu tě obejmout|Moje káva|Tady máš|Výborné|Kde jsi|Už jedu|Čekám|Moc horké
Jsem unavený|Je mi zima|Objímám tě|Přihraj|Chytej|Gól|Je mi líp|Pořád jsem nervózní|Dokázal jsem to|Jsem na tebe hrdý|Gratuluju|Dokázali jsme to spolu|To je v pohodě
Co děláš|Pracuju|Vařím|Jdu na procházku|Ležím|Čtu|Nic
Jakou máš náladu|Výbornou|Je mi smutno|Nic moc|Nudím se|Mám vztek|Úžasnou
Jak ses vyspal|Dobře|Špatně|Skvěle|Málo|Měl jsem noční můry|Zdálo se mi o tobě
Co piješ|Kávu|Čaj|Vodu|Kakao|Džus|Latte
Kdy dorazíš|Brzy|Za pět minut|Za hodinu|Už jsem tady|Mám zpoždění|Nevím
Uvidíme se|Dnes|Zítra|O víkendu|Doufám|Určitě|Pochybuju
Kam půjdeme|Do kina|Do parku|K moři|Tancovat|Do kavárny|Domů
Zahrajeme si|Jasně|Jsem připravený|Po práci|Ty první|Odveta|Vynechám to
Jak dopadl zápas|Vyhráli jsme|Prohráli jsme|Remíza|Bylo to těžké|Dal jsem gól|To byl zápas
Něco nového|Dostal jsem tu práci|Udělal jsem zkoušku|Zatím ticho|Překvapení|Všechno se změnilo|Čekám na odpověď
Jak je v práci|Mám toho moc|Všechno jde podle plánu|Povýšili mě|Už toho mám dost|Náročné|Nový nápad
Líbilo se ti to|Moc|Neuvěřitelné|Mistrovské dílo|Čekal jsem víc|Nic pro mě|Prostě wow
Co je v krabici|Překvapení|Dárek pro tebe|Hádej|Kniha|Fotky|Tajemství
Kdo ti chybí|Ty|Kamarádi|Rodina|Všichni|Moje kočka|Domov
Potřebuješ podporu|Zůstaň se mnou|Jen poslouchej|Mám strach|Trochu|Už je líp|Díky
Co se děje|Pohádali jsme se|Zapomněl jsem|Mýlil jsem se|Moje chyba|Nevím si rady|To není fér
Zlobíš se|Ještě trochu|Mrzí mě to|Už ne|Štve mě to|Žárlím|Už dost
Jsi si jistý|Naprosto|Chci to zkusit|Mám pochybnosti|Nevěřím tomu|Něco nehraje|Uvidíme
Jak se cítíš|Jsem nadšený|Jsem zmatený|Je mi trapně|Stydím se|Jsem nervózní|Jsem zoufalý
Jaké máš plány|Učit se|Odpočívat|Sním o cestování|Jdu na trénink|Žádné plány|Chci změnu
Proč se usmíváš|Vzpomněl jsem si na vtip|Myslím na tebe|Někdo mě pochválil|Už chápu|Jsem šťastný|Dojalo mě to
Jaké je počasí|Prší|Slunečno|Bouřka|Sněží|Zima|Teplo
Už spíš|Ještě ne|Skoro|Nemůžu usnout|Přemýšlím|Usínám|Čekám na tebe

el
Μόλις γύρισα σπίτι|Ακόμα στον δρόμο|Σε περιμένω|Στη δουλειά|Τώρα μπορώ|Έφαγα ήδη|Ας παραγγείλουμε πίτσα|Ακόμα το σκέφτομαι
Δεν έχω ενέργεια|Ξεκουράστηκα|Ένα λεπτό|Πάμε|Πάντα|Σε ακούω|Τι έγινε|Φυσικά
Έχω άγχος|Χορεύουμε|Παίζουμε ποδόσφαιρο|Να σε αγκαλιάσω|Ο καφές μου|Ορίστε|Νόστιμο|Πού είσαι|Στον δρόμο|Περιμένω|Πολύ ζεστό
Είμαι κουρασμένος|Κρυώνω|Αγκαλιές|Δώσε πάσα|Πιάσε|Γκολ|Νιώθω καλύτερα|Ακόμα έχω άγχος|Τα κατάφερα|Είμαι περήφανος για σένα|Συγχαρητήρια|Τα καταφέραμε μαζί|Δεν πειράζει
Τι κάνεις τώρα|Δουλεύω|Μαγειρεύω|Περπατάω|Ξαπλώνω|Διαβάζω|Τίποτα
Πώς είναι η διάθεσή σου|Άριστη|Θλιμμένη|Έτσι κι έτσι|Βαριέμαι|Θυμωμένος|Καταπληκτική
Πώς κοιμήθηκες|Καλά|Άσχημα|Τέλεια|Λίγο|Είδα εφιάλτες|Σε είδα στον ύπνο μου
Τι πίνεις|Καφέ|Τσάι|Νερό|Κακάο|Χυμό|Λάτε
Πότε φτάνεις|Σύντομα|Σε πέντε λεπτά|Σε μια ώρα|Έφτασα|Θα αργήσω|Δεν ξέρω
Θα βρεθούμε|Σήμερα|Αύριο|Το Σαββατοκύριακο|Το ελπίζω|Σίγουρα|Αμφιβάλλω
Πού να πάμε|Σινεμά|Στο πάρκο|Στη θάλασσα|Για χορό|Για καφέ|Σπίτι
Θες να παίξουμε|Φυσικά|Είμαι έτοιμος|Μετά τη δουλειά|Πρώτα εσύ|Ρεβάνς|Πάσο
Πώς ήταν ο αγώνας|Κερδίσαμε|Χάσαμε|Ισοπαλία|Ήταν δύσκολο|Έβαλα γκολ|Τι ματς
Κανένα νέο|Πήρα τη δουλειά|Πέρασα|Ησυχία μέχρι τώρα|Μια έκπληξη|Όλα άλλαξαν|Περιμένω απάντηση
Πώς πάει η δουλειά|Πνίγομαι|Όλα βάσει σχεδίου|Πήρα προαγωγή|Αγανάκτησα|Δύσκολα|Νέα ιδέα
Σου άρεσε|Πάρα πολύ|Απίστευτο|Αριστούργημα|Περίμενα περισσότερα|Δεν είναι για μένα|Απλά ουάου
Τι έχει το κουτί|Έκπληξη|Δώρο για σένα|Μάντεψε|Βιβλίο|Φωτογραφίες|Μυστικό
Ποιος σου λείπει|Εσύ|Οι φίλοι μου|Η οικογένειά μου|Όλοι|Η γάτα μου|Το σπίτι μου
Χρειάζεσαι στήριξη|Μείνε μαζί μου|Απλά άκου|Φοβάμαι|Λίγο|Καλύτερα τώρα|Ευχαριστώ
Τι συμβαίνει|Μαλώσαμε|Ξέχασα|Έκανα λάθος|Φταίω εγώ|Κόλλησα|Είναι άδικο
Είσαι θυμωμένος|Λίγο ακόμα|Πληγώθηκα|Όχι πια|Είναι εκνευριστικό|Ζηλεύω|Αρκετά πια
Είσαι σίγουρος|Απόλυτα|Θέλω να δοκιμάσω|Έχω αμφιβολίες|Δεν το πιστεύω|Κάτι δεν πάει καλά|Θα δούμε
Πώς νιώθεις|Χαίρομαι πολύ|Μπερδεύτηκα|Νιώθω άβολα|Ντρέπομαι|Έχω άγχος|Είμαι απελπισμένος
Έχεις σχέδια|Μελετάω|Ξεκουράζομαι|Ονειρεύομαι ταξίδι|Πάω για προπόνηση|Κανένα σχέδιο|Θέλω αλλαγή
Γιατί χαμογελάς|Θυμήθηκα ένα αστείο|Σε σκέφτομαι|Μου έκαναν κομπλιμέντο|Τώρα κατάλαβα|Είμαι χαρούμενος|Με συγκίνησες
Πώς είναι ο καιρός|Βρέχει|Λιακάδα|Καταιγίδα|Χιόνι|Κρύο|Ζέστη
Κοιμάσαι ήδη|Όχι ακόμα|Σχεδόν|Δεν με παίρνει ο ύπνος|Σκέφτομαι|Με παίρνει ο ύπνος|Σε περίμενα

th
เพิ่งถึงบ้าน|ยังเดินทางอยู่|รอเธออยู่|อยู่ที่ทำงาน|ตอนนี้ว่างแล้ว|กินแล้ว|สั่งพิซซ่ากัน|ยังคิดอยู่
หมดแรง|พักพอแล้ว|ขอหนึ่งนาที|ไปกันเถอะ|เสมอ|ฟังอยู่|เกิดอะไรขึ้น|แน่นอน
ตื่นเต้นจัง|เต้นรำกันไหม|เตะบอลกันไหม|ขอกอดได้ไหม|กาแฟของฉันล่ะ|นี่ไง|อร่อยมาก|อยู่ไหน|กำลังไป|รออยู่|ร้อนเกินไป
เหนื่อยจัง|หนาวจัง|กอดนะ|ส่งบอลมา|รับนะ|เข้าประตูแล้ว|ดีขึ้นแล้ว|ยังตื่นเต้นอยู่|ทำได้แล้ว|ภูมิใจในตัวเธอ|ยินดีด้วย|เราทำได้ด้วยกัน|ไม่เป็นไร
ทำอะไรอยู่|ทำงานอยู่|ทำอาหาร|เดินเล่น|นอนเล่น|อ่านหนังสือ|ไม่ได้ทำอะไร
วันนี้อารมณ์เป็นไง|ดีมาก|เศร้า|เฉยๆ|เบื่อ|โกรธ|สุดยอด
เมื่อคืนหลับเป็นไงบ้าง|หลับดี|หลับไม่ดี|หลับสนิทมาก|นอนไม่พอ|ฝันร้าย|ฝันถึงเธอ
ดื่มอะไรอยู่|กาแฟ|ชา|น้ำเปล่า|โกโก้|น้ำผลไม้|ลาเต้
จะถึงเมื่อไหร่|อีกไม่นาน|อีกห้านาที|อีกหนึ่งชั่วโมง|ถึงแล้ว|จะไปสาย|ไม่รู้
เราจะได้เจอกันไหม|วันนี้|พรุ่งนี้|สุดสัปดาห์นี้|หวังว่าจะได้เจอ|แน่นอน|คงยาก
ไปไหนกันดี|ไปดูหนัง|ไปสวนสาธารณะ|ไปทะเล|ไปเต้นรำ|ไปร้านกาแฟ|กลับบ้าน
มาเล่นกันไหม|เอาสิ|พร้อมแล้ว|หลังเลิกงาน|เธอก่อน|ขอแก้มือ|ขอผ่าน
แข่งเป็นไงบ้าง|เราชนะ|เราแพ้|เสมอกัน|ยากมาก|ยิงประตูได้|มันสุดๆ
มีข่าวอะไรใหม่ไหม|ได้งานแล้ว|สอบผ่านแล้ว|ยังเงียบอยู่|มีเซอร์ไพรส์|ทุกอย่างเปลี่ยนไปแล้ว|รอคำตอบอยู่
งานเป็นไงบ้าง|งานล้นมือ|ตามแผน|ได้เลื่อนตำแหน่ง|เบื่อเต็มที|ยาก|มีไอเดียใหม่
ชอบไหม|ชอบมาก|เหลือเชื่อ|ผลงานชิ้นเอก|คาดหวังไว้มากกว่านี้|ไม่ใช่แนวฉัน|ว้าวมาก
ในกล่องมีอะไร|เซอร์ไพรส์|ของขวัญให้เธอ|ทายสิ|หนังสือ|รูปถ่าย|ความลับ
คิดถึงใคร|เธอ|เพื่อนๆ|ครอบครัว|ทุกคน|แมวของฉัน|บ้าน
อยากได้กำลังใจไหม|อยู่เป็นเพื่อนหน่อย|แค่ฟังก็พอ|กลัว|นิดหน่อย|ตอนนี้ดีขึ้นแล้ว|ขอบคุณ
เป็นอะไรไป|ทะเลาะกัน|ลืม|ฉันคิดผิด|ความผิดฉันเอง|ไปต่อไม่ถูก|ไม่ยุติธรรม
โกรธอยู่ไหม|ยังนิดหน่อย|เสียใจนะ|หายแล้ว|น่าหงุดหงิด|หึงนะ|พอได้แล้ว
แน่ใจไหม|แน่ใจที่สุด|อยากลอง|ยังสงสัยอยู่|ไม่เชื่อ|รู้สึกแปลกๆ|ไว้ดูกัน
รู้สึกยังไงบ้าง|ดีใจมาก|สับสน|อึดอัด|เขิน|ประหม่า|หมดหวัง
มีแผนอะไรไหม|เรียน|พักผ่อน|ฝันอยากไปเที่ยว|ไปซ้อม|ไม่มีแผน|อยากเปลี่ยนแปลง
ยิ้มทำไม|นึกถึงมุกตลก|กำลังคิดถึงเธอ|มีคนชม|เข้าใจแล้ว|มีความสุข|เธอทำให้ฉันซึ้งใจ
อากาศเป็นไงบ้าง|ฝนตก|แดดออก|ฝนฟ้าคะนอง|หิมะตก|หนาว|อบอุ่น
หลับหรือยัง|ยังเลย|เกือบแล้ว|นอนไม่หลับ|กำลังคิด|กำลังจะหลับ|รอเธออยู่

sw
Nimefika nyumbani sasa hivi|Bado niko njiani|Nakusubiri|Niko kazini|Sasa niko huru|Nimeshakula|Tuagize piza|Bado nawaza
Sina nguvu|Nimepumzika sasa|Dakika moja|Twende|Daima|Nakusikiliza|Nini kilitokea|Bila shaka
Nina wasiwasi|Tucheze dansi|Tucheze mpira|Naweza kukukumbatia|Kahawa yangu iko wapi|Hii hapa|Ni tamu|Uko wapi|Niko njiani|Nasubiri|Ina joto sana
Nimechoka|Ninasikia baridi|Nakukumbatia|Piga pasi|Daka|Goli|Najisikia vizuri zaidi|Bado nina wasiwasi|Nimefanikiwa|Najivunia wewe|Hongera|Tumefanikiwa pamoja|Ni sawa
Unafanya nini|Nafanya kazi|Napika|Natembea|Nimelala kitandani|Nasoma kitabu|Hakuna
Leo una hisia gani|Vizuri sana|Nina huzuni|Hivi hivi|Nimechoshwa|Nina hasira|Ajabu sana
Ulilalaje|Vizuri|Vibaya|Vizuri sana|Sikulala vya kutosha|Niliota ndoto mbaya|Nilikuota
Unakunywa nini|Kahawa|Chai|Maji|Kakao|Juisi|Kahawa ya maziwa
Utafika lini|Hivi karibuni|Baada ya dakika tano|Baada ya saa moja|Nimefika tayari|Ninachelewa|Sijui
Tutaonana|Leo|Kesho|Mwishoni mwa wiki hii|Natumaini hivyo|Hakika|Nina shaka
Twende wapi|Sinema|Bustani|Pwani|Tukacheze dansi|Mkahawani|Nyumbani
Unataka kucheza|Sawa|Niko tayari|Baada ya kazi|Wewe kwanza|Turudie mchezo|Nitapita zamu hii
Mechi ilikuwaje|Tulishinda|Tulishindwa|Sare|Ilikuwa ngumu|Nilifunga goli|Mechi ya kusisimua
Kuna habari mpya|Nimepata kazi|Nimefaulu|Bado kimya|Kuna jambo la kushangaza|Kila kitu kimebadilika|Nasubiri jibu
Kazi inaendaje|Nina kazi nyingi sana|Inaenda vizuri|Nimepandishwa cheo|Nimechoshwa nayo|Ngumu|Wazo jipya
Uliipenda|Sana|Haiaminiki|Kazi ya kiwango cha juu|Nilitarajia zaidi|Siipendi sana|Nimevutiwa sana
Kuna nini kwenye sanduku|Mshangao|Zawadi yako|Bahatisha|Kitabu|Picha|Siri
Unamkosa nani|Wewe|Marafiki zangu|Familia yangu|Kila mtu|Paka wangu|Nyumbani
Unahitaji msaada|Kaa nami|Nisikilize tu|Naogopa|Kidogo|Sasa nafuu|Asante
Kuna shida gani|Tuligombana|Nilisahau|Nilikosea|Kosa langu|Nimekwama|Si haki
Una hasira|Bado kidogo|Nimeumia|Sina tena|Inakera|Nina wivu|Imetosha sasa
Una uhakika|Kabisa|Nataka kujaribu|Nina mashaka|Siamini|Kuna kitu hakiko sawa|Tutaona
Unajisikiaje|Nimefurahi sana|Nimechanganyikiwa|Najisikia vibaya|Nina aibu|Nina wasiwasi|Nimekata tamaa
Una mipango gani|Kusoma|Kupumzika|Naota kuhusu safari|Naenda mazoezini|Sina mipango|Nataka mabadiliko
Kwa nini unatabasamu|Nimekumbuka mzaha|Nakuwaza|Nimesifiwa|Sasa nimeelewa|Nina furaha|Umenigusa moyo
Hali ya hewa ikoje|Mvua inanyesha|Kuna jua|Mvua ya radi|Theluji|Baridi|Joto la wastani
Umelala tayari|Bado|Karibu|Siwezi kulala|Nawaza|Naanza kusinzia|Nakusubiri

ro
Tocmai am ajuns acasă|Încă pe drum|Te aștept|La serviciu|Acum sunt liber|Am mâncat deja|Hai să comandăm pizza|Încă mă gândesc
N-am energie|M-am odihnit|Un minut|Hai să mergem|Mereu|Te ascult|Ce s-a întâmplat|Desigur
Am emoții|Dansăm|Jucăm fotbal|Pot să te îmbrățișez|Cafeaua mea|Poftim|Delicios|Unde ești|Sunt pe drum|Aștept|Prea fierbinte
Sunt obosit|Mi-e frig|Îmbrățișări|Pasează|Prinde|Gol|Mă simt mai bine|Încă am emoții|Am reușit|Sunt mândru de tine|Felicitări|Am reușit împreună|E în regulă
Ce faci acum|Lucrez|Gătesc|Mă plimb|Stau întins|Citesc|Nimic
Cum stai cu moralul|Excelent|Sunt trist|Așa și așa|Mă plictisesc|Sunt furios|Minunat
Cum ai dormit|Bine|Prost|Foarte bine|Prea puțin|Am avut coșmaruri|Te-am visat
Ce bei|Cafea|Ceai|Apă|Cacao|Suc|Latte
Când ajungi|În curând|În cinci minute|Într-o oră|Am ajuns deja|Întârzii|Nu știu
Ne vedem|Azi|Mâine|În weekend|Sper că da|Sigur|Mă îndoiesc
Unde mergem|La cinema|În parc|La mare|La dans|La o cafenea|Acasă
Vrei să ne jucăm|Sigur|Sunt gata|După muncă|Tu primul|Revanșă|Zic pas
Cum a fost meciul|Am câștigat|Am pierdut|Egal|A fost greu|Am dat gol|Ce meci
Ceva noutăți|Am primit postul|Am trecut examenul|Deocamdată liniște|O surpriză|Totul s-a schimbat|Aștept un răspuns
Cum e la muncă|Sunt plin de treabă|Totul merge conform planului|Am fost promovat|M-am săturat|Greu|O idee nouă
Ți-a plăcut|Foarte mult|Incredibil|O capodoperă|Mă așteptam la mai mult|Nu e pentru mine|Pur și simplu wow
Ce e în cutie|Surpriză|Un cadou pentru tine|Ghicește|O carte|Poze|Secret
De cine ți-e dor|De tine|De prieteni|De familie|De toți|De pisica mea|De casă
Ai nevoie de sprijin|Stai cu mine|Doar ascultă|Mi-e frică|Puțin|Acum e mai bine|Mulțumesc
Ce nu e în regulă|Ne-am certat|Am uitat|Am greșit|Vina mea|M-am blocat|Nu e corect
Ești supărat|Încă puțin|M-a durut|Nu mai sunt|Mă enervează|Sunt gelos|Ajunge
Ești sigur|Absolut|Vreau să încerc|Am îndoieli|Nu cred|Ceva nu e în regulă|Mai vedem
Cum te simți|Sunt încântat|Sunt confuz|Mă simt stânjenit|Mi-e rușine|Am emoții|Sunt disperat
Ce planuri ai|Învăț|Mă odihnesc|Visez la o călătorie|Merg la antrenament|Niciun plan|Vreau o schimbare
De ce zâmbești|Mi-am amintit o glumă|Mă gândesc la tine|Am primit un compliment|Acum înțeleg|Sunt fericit|M-ai emoționat
Cum e vremea|Plouă|E soare|Furtună|Ninge|E frig|E cald
Dormi deja|Încă nu|Aproape|Nu pot să adorm|Mă gândesc|Adorm|Te aștept

hu
Most értem haza|Még úton vagyok|Várlak|Dolgozom|Most ráérek|Már ettem|Rendeljünk pizzát|Még gondolkodom
Semmi erőm|Kipihentem magam|Egy perc|Induljunk|Mindig|Figyelek|Mi történt|Persze
Izgulok|Táncolunk|Focizunk|Megölelhetlek|A kávém|Tessék|Finom|Hol vagy|Úton vagyok|Várok|Túl forró
Fáradt vagyok|Fázom|Ölellek|Passzolj|Kapd el|Gól|Jobban vagyok|Még izgulok|Sikerült|Büszke vagyok rád|Gratulálok|Együtt sikerült|Semmi baj
Mit csinálsz|Dolgozom|Főzök|Sétálok|Fekszem|Olvasok|Semmit
Milyen a kedved|Kitűnő|Szomorú|Elmegy|Unatkozom|Dühös|Fantasztikus
Hogy aludtál|Jól|Rosszul|Remekül|Keveset|Rémálmaim voltak|Rólad álmodtam
Mit iszol|Kávét|Teát|Vizet|Kakaót|Gyümölcslevet|Tejeskávét
Mikor érsz ide|Hamarosan|Öt perc múlva|Egy óra múlva|Már itt vagyok|Kések|Nem tudom
Találkozunk|Ma|Holnap|Hétvégén|Remélem|Biztosan|Kétlem
Hova menjünk|Moziba|A parkba|A tengerhez|Táncolni|Kávézóba|Haza
Játszunk|Persze|Készen állok|Munka után|Te kezdj|Visszavágót kérek|Kihagyom
Milyen volt a meccs|Nyertünk|Vesztettünk|Döntetlen|Nehéz volt|Gólt rúgtam|Micsoda meccs
Van valami hír|Megkaptam az állást|Átmentem|Eddig csend van|Meglepetés|Minden megváltozott|Válaszra várok
Hogy megy a munka|El vagyok havazva|Terv szerint|Előléptettek|Elegem van|Nehéz|Új ötlet
Tetszett|Nagyon|Hihetetlen|Mestermű|Többet vártam|Nem nekem való|Egyszerűen hú
Mi van a dobozban|Meglepetés|Ajándék neked|Találd ki|Könyv|Fényképek|Titok
Ki hiányzik|Te|A barátaim|A családom|Mindenki|A macskám|Az otthonom
Kell támogatás|Maradj velem|Csak hallgass meg|Félek|Egy kicsit|Már jobb|Köszönöm
Mi a baj|Összevesztünk|Elfelejtettem|Tévedtem|Az én hibám|Elakadtam|Ez igazságtalan
Haragszol|Még egy kicsit|Rosszul esett|Már nem|Idegesítő|Féltékeny vagyok|Elég már
Biztos vagy benne|Teljesen|Kipróbálnám|Vannak kétségeim|Nem hiszem el|Valami nem stimmel|Meglátjuk
Hogy érzed magad|Nagyon örülök|Összezavarodtam|Kínosan érzem magam|Zavarban vagyok|Izgulok|Kétségbe vagyok esve
Van terved|Tanulok|Pihenek|Utazásról álmodom|Edzésre megyek|Nincs tervem|Változást akarok
Miért mosolyogsz|Eszembe jutott egy vicc|Rád gondolok|Megdicsértek|Most már értem|Boldog vagyok|Meghatottál
Milyen az idő|Esik|Napos|Zivatar|Havazik|Hideg|Meleg
Alszol már|Még nem|Majdnem|Nem tudok aludni|Gondolkodom|Elalszom|Rád vártam

da
Lige kommet hjem|Stadig på vej|Venter på dig|På arbejde|Har fri nu|Har allerede spist|Lad os bestille pizza|Jeg tænker stadig
Ingen energi|Frisk igen|Et øjeblik|Så går vi|Altid|Jeg lytter|Hvad skete der|Selvfølgelig
Jeg er nervøs|Skal vi danse|Skal vi spille fodbold|Må jeg give dig et kram|Min kaffe|Værsgo|Lækkert|Hvor er du|På vej|Jeg venter|For varmt
Jeg er træt|Jeg fryser|Kram|Aflever|Grib|Mål|Jeg har det bedre|Stadig nervøs|Jeg klarede det|Stolt af dig|Tillykke|Vi gjorde det sammen|Det er okay
Hvad laver du|Arbejder|Laver mad|Går en tur|Ligger ned|Læser|Ingenting
Hvordan er humøret|Fremragende|Trist|Sådan lidt blandet|Jeg keder mig|Sur|Fantastisk
Hvordan sov du|Godt|Dårligt|Rigtig godt|For lidt|Havde mareridt|Drømte om dig
Hvad drikker du|Kaffe|Te|Vand|Kakao|Juice|Latte
Hvornår kommer du|Snart|Om fem minutter|Om en time|Er her allerede|Jeg er forsinket|Ved ikke
Skal vi ses|I dag|I morgen|I weekenden|Det håber jeg|Helt sikkert|Det tvivler jeg på
Hvor skal vi tage hen|I biografen|I parken|Til havet|Ud at danse|På café|Hjem
Vil du spille|Selvfølgelig|Jeg er klar|Efter arbejde|Dig først|Revanche|Jeg springer over
Hvordan gik kampen|Vi vandt|Vi tabte|Uafgjort|Det var hårdt|Jeg scorede|Sikke en kamp
Noget nyt|Jeg fik jobbet|Jeg bestod|Stille indtil videre|En overraskelse|Alt har ændret sig|Venter på svar
Hvordan går det på arbejdet|Har alt for travlt|Alt går efter planen|Jeg blev forfremmet|Jeg er træt af det|Hårdt|Ny idé
Kunne du lide det|Meget|Utroligt|Et mesterværk|Havde forventet mere|Ikke lige mig|Bare wow
Hvad er der i kassen|Overraskelse|En gave til dig|Gæt|En bog|Billeder|Hemmelighed
Hvem savner du|Dig|Mine venner|Min familie|Alle|Min kat|Mit hjem
Har du brug for støtte|Bliv hos mig|Bare lyt|Jeg er bange|Lidt|Bedre nu|Tak
Hvad er der galt|Vi skændtes|Det glemte jeg|Jeg tog fejl|Min skyld|Jeg sidder fast|Det er uretfærdigt
Er du sur|Stadig lidt|Jeg er såret|Ikke længere|Det er irriterende|Jeg er jaloux|Nu er det nok
Er du sikker|Absolut|Jeg vil prøve|Jeg er i tvivl|Jeg tror ikke på det|Noget er galt|Vi får se
Hvordan føler du dig|Jeg er begejstret|Jeg er forvirret|Jeg føler mig akavet|Jeg er flov|Jeg er nervøs|Jeg er desperat
Har du planer|Læse op|Slappe af|Drømmer om en rejse|Skal til træning|Ingen planer|Jeg vil have forandring
Hvorfor smiler du|Kom i tanke om en vittighed|Tænker på dig|Fik et kompliment|Nu forstår jeg|Jeg er glad|Du rørte mig
Hvordan er vejret|Det regner|Solskin|Tordenvejr|Det sner|Koldt|Varmt
Sover du allerede|Ikke endnu|Næsten|Kan ikke sove|Tænker|Falder i søvn|Venter på dig

pa
ਹੁਣੇ ਘਰ ਪਹੁੰਚਿਆ|ਹਾਲੇ ਰਾਹ ਵਿੱਚ ਹਾਂ|ਤੇਰੀ ਉਡੀਕ ਹੈ|ਕੰਮ ਤੇ ਹਾਂ|ਹੁਣ ਵਿਹਲਾ ਹਾਂ|ਖਾ ਲਿਆ|ਪੀਜ਼ਾ ਮੰਗਵਾਈਏ|ਅਜੇ ਸੋਚ ਰਿਹਾ ਹਾਂ
ਹਿੰਮਤ ਨਹੀਂ ਰਹੀ|ਹੁਣ ਆਰਾਮ ਕਰ ਲਿਆ|ਇੱਕ ਮਿੰਟ|ਚੱਲੋ|ਹਮੇਸ਼ਾ|ਸੁਣ ਰਿਹਾ ਹਾਂ|ਕੀ ਹੋਇਆ|ਬਿਲਕੁਲ
ਘਬਰਾਹਟ ਹੋ ਰਹੀ ਹੈ|ਨੱਚੀਏ|ਫੁੱਟਬਾਲ ਖੇਡੀਏ|ਜੱਫੀ ਪਾ ਲਵਾਂ|ਮੇਰੀ ਕੌਫੀ|ਆਹ ਲੈ|ਬੜਾ ਸਵਾਦ|ਕਿੱਥੇ ਹੋ|ਆ ਰਿਹਾ ਹਾਂ|ਉਡੀਕ ਰਿਹਾ ਹਾਂ|ਬਹੁਤ ਗਰਮ ਹੈ
ਥੱਕ ਗਿਆ ਹਾਂ|ਠੰਢ ਲੱਗ ਰਹੀ ਹੈ|ਜੱਫੀਆਂ|ਪਾਸ ਦੇ|ਫੜ|ਗੋਲ|ਹੁਣ ਚੰਗਾ ਲੱਗ ਰਿਹਾ ਹੈ|ਹਾਲੇ ਵੀ ਘਬਰਾਹਟ ਹੈ|ਮੈਂ ਕਰ ਵਿਖਾਇਆ|ਤੇਰੇ ਤੇ ਮਾਣ ਹੈ|ਵਧਾਈਆਂ|ਅਸੀਂ ਮਿਲ ਕੇ ਕਰ ਵਿਖਾਇਆ|ਕੋਈ ਗੱਲ ਨਹੀਂ
ਕੀ ਕਰ ਰਹੇ ਹੋ|ਕੰਮ ਕਰ ਰਿਹਾ ਹਾਂ|ਰੋਟੀ ਬਣਾ ਰਿਹਾ ਹਾਂ|ਸੈਰ ਕਰ ਰਿਹਾ ਹਾਂ|ਲੰਮਾ ਪਿਆ ਹਾਂ|ਪੜ੍ਹ ਰਿਹਾ ਹਾਂ|ਕੁਝ ਨਹੀਂ
ਮੂਡ ਕਿਵੇਂ ਹੈ|ਵਧੀਆ|ਉਦਾਸ ਹਾਂ|ਬਸ ਠੀਕ ਠਾਕ|ਬੋਰ ਹੋ ਰਿਹਾ ਹਾਂ|ਗੁੱਸੇ ਵਿੱਚ ਹਾਂ|ਕਮਾਲ
ਨੀਂਦ ਕਿਵੇਂ ਆਈ|ਚੰਗੀ|ਮਾੜੀ|ਬਹੁਤ ਵਧੀਆ|ਪੂਰੀ ਨਹੀਂ ਹੋਈ|ਡਰਾਉਣੇ ਸੁਪਨੇ ਆਏ|ਸੁਪਨੇ ਵਿੱਚ ਤੂੰ ਆਇਆ
ਕੀ ਪੀ ਰਹੇ ਹੋ|ਕੌਫੀ|ਚਾਹ|ਪਾਣੀ|ਕੋਕੋ|ਜੂਸ|ਲਾਤੇ
ਕਦੋਂ ਪਹੁੰਚੋਗੇ|ਛੇਤੀ|ਪੰਜ ਮਿੰਟਾਂ ਵਿੱਚ|ਇੱਕ ਘੰਟੇ ਵਿੱਚ|ਪਹੁੰਚ ਗਿਆ|ਦੇਰ ਹੋ ਰਹੀ ਹੈ|ਪਤਾ ਨਹੀਂ
ਮਿਲਾਂਗੇ|ਅੱਜ|ਕੱਲ੍ਹ|ਇਸ ਵੀਕਐਂਡ|ਉਮੀਦ ਤਾਂ ਹੈ|ਜ਼ਰੂਰ|ਸ਼ੱਕ ਹੈ
ਕਿੱਥੇ ਚੱਲੀਏ|ਫ਼ਿਲਮ ਦੇਖਣ|ਪਾਰਕ ਵਿੱਚ|ਸਮੁੰਦਰ ਕੰਢੇ|ਨੱਚਣ|ਕੈਫੇ|ਘਰ
ਖੇਡੋਗੇ|ਜ਼ਰੂਰ|ਮੈਂ ਤਿਆਰ ਹਾਂ|ਕੰਮ ਤੋਂ ਬਾਅਦ|ਪਹਿਲਾਂ ਤੂੰ|ਦੁਬਾਰਾ ਖੇਡੀਏ|ਮੈਂ ਨਹੀਂ ਖੇਡਣਾ
ਮੈਚ ਕਿਵੇਂ ਰਿਹਾ|ਅਸੀਂ ਜਿੱਤ ਗਏ|ਅਸੀਂ ਹਾਰ ਗਏ|ਬਰਾਬਰ ਰਿਹਾ|ਔਖਾ ਸੀ|ਮੈਂ ਗੋਲ ਕੀਤਾ|ਕੀ ਮੈਚ ਸੀ
ਕੋਈ ਖ਼ਬਰ|ਨੌਕਰੀ ਮਿਲ ਗਈ|ਪਾਸ ਹੋ ਗਿਆ|ਹਾਲੇ ਕੁਝ ਨਹੀਂ|ਸਰਪ੍ਰਾਈਜ਼ ਹੈ|ਸਭ ਬਦਲ ਗਿਆ|ਜਵਾਬ ਦੀ ਉਡੀਕ ਹੈ
ਕੰਮ ਕਿਵੇਂ ਚੱਲ ਰਿਹਾ|ਬਹੁਤ ਕੰਮ ਹੈ|ਠੀਕ ਚੱਲ ਰਿਹਾ|ਤਰੱਕੀ ਹੋ ਗਈ|ਅੱਕ ਗਿਆ ਹਾਂ|ਔਖਾ ਹੈ|ਨਵਾਂ ਖ਼ਿਆਲ ਆਇਆ
ਪਸੰਦ ਆਇਆ|ਬਹੁਤ ਜ਼ਿਆਦਾ|ਯਕੀਨ ਨਹੀਂ ਹੁੰਦਾ|ਸ਼ਾਹਕਾਰ ਹੈ|ਹੋਰ ਉਮੀਦ ਸੀ|ਮੇਰੀ ਪਸੰਦ ਦਾ ਨਹੀਂ|ਬੱਸ ਵਾਹ
ਡੱਬੇ ਵਿੱਚ ਕੀ ਹੈ|ਸਰਪ੍ਰਾਈਜ਼|ਤੇਰੇ ਲਈ ਤੋਹਫ਼ਾ|ਅੰਦਾਜ਼ਾ ਲਾ|ਕਿਤਾਬ|ਫੋਟੋਆਂ|ਰਾਜ਼ ਹੈ
ਕਿਸਦੀ ਯਾਦ ਆ ਰਹੀ ਹੈ|ਤੇਰੀ|ਦੋਸਤਾਂ ਦੀ|ਪਰਿਵਾਰ ਦੀ|ਸਭ ਦੀ|ਮੇਰੀ ਬਿੱਲੀ ਦੀ|ਘਰ ਦੀ
ਸਾਥ ਚਾਹੀਦਾ|ਮੇਰੇ ਕੋਲ ਰਹਿ|ਬਸ ਸੁਣ|ਡਰ ਲੱਗ ਰਿਹਾ ਹੈ|ਥੋੜ੍ਹਾ|ਹੁਣ ਠੀਕ ਹਾਂ|ਧੰਨਵਾਦ
ਕੀ ਗੱਲ ਹੈ|ਬਹਿਸ ਹੋ ਗਈ|ਭੁੱਲ ਗਿਆ|ਮੈਂ ਗਲਤ ਸੀ|ਮੇਰੀ ਗਲਤੀ ਹੈ|ਫਸ ਗਿਆ ਹਾਂ|ਇਹ ਬੇਇਨਸਾਫ਼ੀ ਹੈ
ਨਾਰਾਜ਼ ਹੋ|ਅਜੇ ਥੋੜ੍ਹਾ|ਦਿਲ ਦੁਖਿਆ|ਹੁਣ ਨਹੀਂ|ਖਿਝ ਆ ਰਹੀ ਹੈ|ਈਰਖਾ ਹੋ ਰਹੀ ਹੈ|ਬੱਸ ਬਹੁਤ ਹੋ ਗਿਆ
ਪੱਕਾ ਯਕੀਨ ਹੈ|ਇੱਕਦਮ|ਕੋਸ਼ਿਸ਼ ਕਰਨੀ ਹੈ|ਮੈਨੂੰ ਸ਼ੱਕ ਹੈ|ਮੰਨਣ ਨੂੰ ਜੀ ਨਹੀਂ ਕਰਦਾ|ਕੁਝ ਗੜਬੜ ਹੈ|ਦੇਖਾਂਗੇ
ਕਿਵੇਂ ਮਹਿਸੂਸ ਕਰ ਰਹੇ ਹੋ|ਬਹੁਤ ਖ਼ੁਸ਼ ਹਾਂ|ਉਲਝਣ ਹੈ|ਅਜੀਬ ਲੱਗ ਰਿਹਾ ਹੈ|ਸ਼ਰਮ ਆ ਰਹੀ ਹੈ|ਘਬਰਾ ਰਿਹਾ ਹਾਂ|ਬੇਵੱਸ ਹਾਂ
ਕੀ ਪਲਾਨ ਹੈ|ਪੜ੍ਹਾਈ|ਆਰਾਮ|ਘੁੰਮਣ ਦੇ ਸੁਪਨੇ|ਟ੍ਰੇਨਿੰਗ ਤੇ ਚੱਲਿਆ|ਕੋਈ ਪਲਾਨ ਨਹੀਂ|ਬਦਲਾਅ ਚਾਹੀਦਾ
ਮੁਸਕਰਾ ਕਿਉਂ ਰਹੇ ਹੋ|ਚੁਟਕਲਾ ਯਾਦ ਆਇਆ|ਤੇਰੇ ਬਾਰੇ ਸੋਚ ਰਿਹਾ ਹਾਂ|ਤਾਰੀਫ਼ ਹੋਈ|ਹੁਣ ਸਮਝ ਆਈ|ਖ਼ੁਸ਼ ਹਾਂ|ਤੂੰ ਦਿਲ ਛੂਹ ਲਿਆ
ਮੌਸਮ ਕਿਵੇਂ ਹੈ|ਮੀਂਹ ਪੈ ਰਿਹਾ|ਧੁੱਪ ਹੈ|ਗਰਜ ਨਾਲ ਮੀਂਹ|ਬਰਫ਼ ਪੈ ਰਹੀ|ਠੰਢ ਹੈ|ਨਿੱਘਾ ਹੈ
ਸੌਂ ਗਏ|ਅਜੇ ਨਹੀਂ|ਲਗਭਗ|ਨੀਂਦ ਨਹੀਂ ਆਉਂਦੀ|ਸੋਚ ਰਿਹਾ ਹਾਂ|ਅੱਖ ਲੱਗ ਰਹੀ ਹੈ|ਤੇਰੀ ਉਡੀਕ ਹੈ

mr
आत्ताच घरी आलो|अजून वाटेत आहे|तुझी वाट बघतोय|कामावर आहे|आता मोकळा आहे|जेवण झालं|पिझ्झा मागवूया|अजून विचार करतोय
त्राण नाही|आता आराम झाला|एक मिनिट|चल जाऊया|नेहमीच|ऐकतोय|काय झालं|नक्कीच
धाकधूक होतेय|नाचूया का|फुटबॉल खेळूया का|मिठी मारू का|माझी कॉफी|हे घे|खूप चविष्ट|कुठे आहेस|येतोय|वाट बघतोय|खूप गरम आहे
दमलोय|थंडी वाजतेय|मिठी|पास दे|पकड|गोल|आता बरं वाटतंय|अजून धाकधूक होतेय|मी करून दाखवलं|तुझा अभिमान आहे|अभिनंदन|आपण मिळून केलं|ठीक आहे
काय करतोयस|काम करतोय|स्वयंपाक करतोय|फिरतोय|आडवा झालोय|वाचतोय|काही नाही
मूड कसा आहे|उत्तम|उदास आहे|ठीकठाक|कंटाळा आलाय|राग आलाय|एकदम भारी
झोप कशी झाली|चांगली|वाईट|मस्त|पुरी नाही झाली|वाईट स्वप्नं पडली|तुझं स्वप्न पडलं
काय पितोयस|कॉफी|चहा|पाणी|कोको|ज्यूस|लाते
कधी पोहोचशील|लवकरच|पाच मिनिटांत|तासाभरात|पोहोचलो|उशीर होतोय|माहीत नाही
भेटूया का|आज|उद्या|या वीकेंडला|तशी आशा आहे|नक्की|शंका आहे
कुठे जाऊया|सिनेमाला|बागेत|समुद्रकिनारी|नाचायला|कॅफेत|घरी
खेळणार का|नक्की|मी तयार आहे|कामानंतर|आधी तू|पुन्हा खेळूया|मी राहू देतो
सामना कसा झाला|आम्ही जिंकलो|आम्ही हरलो|बरोबरी झाली|कठीण होता|मी गोल केला|काय सामना होता
काही बातमी|नोकरी मिळाली|पास झालो|अजून काही नाही|सरप्राइज आहे|सगळं बदललं|उत्तराची वाट बघतोय
काम कसं चाललंय|भरपूर काम आहे|सुरळीत चाललंय|बढती मिळाली|वैतागलोय|अवघड आहे|नवी कल्पना सुचली
आवडलं का|खूपच|अविश्वसनीय|उत्कृष्ट कलाकृती|जास्त अपेक्षा होत्या|माझ्या आवडीचं नाही|फक्त वा
डब्यात काय आहे|सरप्राइज|तुझ्यासाठी भेट|ओळख बघू|पुस्तक|फोटो|गुपित
कोणाची आठवण येतेय|तुझी|मित्रांची|घरच्यांची|सगळ्यांची|माझ्या मांजरीची|घराची
आधार हवाय का|सोबत राहा|फक्त ऐक|भीती वाटतेय|थोडा|आता ठीक आहे|धन्यवाद
काय अडचण आहे|आमचं भांडण झालं|विसरलो|मी चुकलो|दोष माझा आहे|अडकलोय|हा अन्याय आहे
रागावलास का|अजून थोडा|मन दुखलं|आता नाही|चिडचिड होतेय|हेवा वाटतोय|बस झालं
खात्री आहे का|अगदी|प्रयत्न करायचाय|शंका आहे|विश्वास बसत नाही|काहीतरी चुकतंय|बघूया
कसं वाटतंय|खूप आनंद झालाय|गोंधळलोय|अवघडल्यासारखं वाटतंय|लाज वाटतेय|दडपण आलंय|हताश झालोय
काय बेत आहे|अभ्यास|विश्रांती|सहलीची स्वप्नं|सरावाला निघालो|काही ठरलं नाही|बदल हवा आहे
का हसतोयस|विनोद आठवला|तुझा विचार करतोय|कौतुक झालं|आता कळलं|खुश आहे|तुझ्यामुळे मन भरून आलं
हवामान कसं आहे|पाऊस पडतोय|ऊन पडलंय|विजांचा कडकडाट|बर्फ पडतोय|थंडी आहे|उबदार
झोपलास का|अजून नाही|जवळजवळ|झोप येत नाही|विचार करतोय|डोळा लागतोय|तुझी वाट बघतोय

te
ఇప్పుడే ఇంటికొచ్చా|ఇంకా దారిలోనే ఉన్నా|నీ కోసం చూస్తున్నా|పనిలో ఉన్నా|ఇప్పుడు ఖాళీ|తినేశా|పిజ్జా తెప్పిద్దాం|ఇంకా ఆలోచిస్తున్నా
ఓపిక లేదు|ఇప్పుడు విశ్రాంతి తీసుకున్నా|ఒక్క నిమిషం|వెళ్దాం|ఎప్పుడూ|వింటున్నా|ఏమైంది|తప్పకుండా
టెన్షన్‌గా ఉంది|డాన్స్ చేద్దామా|ఫుట్‌బాల్ ఆడదామా|నిన్ను కౌగిలించుకోవచ్చా|నా కాఫీ|ఇదిగో|భలే రుచిగా ఉంది|ఎక్కడున్నావు|వస్తున్నా|ఎదురు చూస్తున్నా|చాలా వేడిగా ఉంది
అలసిపోయా|చలి వేస్తోంది|కౌగిలింతలు|పాస్ ఇవ్వు|పట్టుకో|గోల్|ఇప్పుడు కాస్త బాగుంది|ఇంకా టెన్షన్‌గా ఉంది|నేను సాధించా|నిన్ను చూస్తే గర్వంగా ఉంది|అభినందనలు|కలిసి సాధించాం|పర్లేదు
ఏం చేస్తున్నావు|పని చేస్తున్నా|వంట చేస్తున్నా|నడుస్తున్నా|పడుకున్నా|చదువుతున్నా|ఏమీ లేదు
మూడ్ ఎలా ఉంది|అద్భుతం|బాధగా ఉంది|ఏదో అలా|బోర్ కొడుతోంది|కోపంగా ఉంది|సూపర్
నిద్ర ఎలా పట్టింది|బాగా|సరిగా పట్టలేదు|హాయిగా|సరిపోలేదు|పీడకలలు వచ్చాయి|నువ్వు కలలోకి వచ్చావు
ఏం తాగుతున్నావు|కాఫీ|టీ|నీళ్లు|కోకో|జ్యూస్|లాటే
ఎప్పుడు చేరుకుంటావు|త్వరలోనే|ఐదు నిమిషాల్లో|గంటలో|వచ్చేశా|ఆలస్యమవుతోంది|తెలీదు
కలుద్దామా|ఇవాళ|రేపు|ఈ వారాంతంలో|అనే ఆశిస్తున్నా|తప్పకుండా|అనుమానమే
ఎక్కడికి వెళ్దాం|సినిమాకి|పార్కుకి|సముద్ర తీరానికి|డాన్స్ చేయడానికి|కేఫేకి|ఇంటికి
ఆడదామా|సరే|నేను రెడీ|పని అయ్యాక|ముందు నువ్వు|మళ్లీ ఆడదాం|నేను ఆడను
మ్యాచ్ ఎలా జరిగింది|మేము గెలిచాం|మేము ఓడాం|డ్రా అయింది|కష్టంగా అనిపించింది|గోల్ కొట్టా|ఏం మ్యాచ్
ఏమైనా వార్తలు|ఉద్యోగం వచ్చింది|పాస్ అయ్యా|ఇంకా ఏమీ లేదు|ఒక సర్‌ప్రైజ్|అంతా మారిపోయింది|జవాబు కోసం చూస్తున్నా
పని ఎలా సాగుతోంది|పని బోలెడు|సజావుగా ఉంది|ప్రమోషన్ వచ్చింది|విసుగెత్తింది|కష్టంగా ఉంది|కొత్త ఆలోచన
నచ్చిందా|చాలా బాగా|నమ్మలేకపోతున్నా|గొప్ప కళాఖండం|ఇంకా ఆశించా|నా అభిరుచి కాదు|వావ్ అంతే
పెట్టెలో ఏముంది|సర్‌ప్రైజ్|నీ కోసం బహుమతి|ఊహించు|పుస్తకం|ఫోటోలు|రహస్యం
ఎవరు గుర్తొస్తున్నారు|నువ్వు|నా స్నేహితులు|మా వాళ్లు|అందరూ|నా పిల్లి|మా ఇల్లు
తోడు కావాలా|నా పక్కనే ఉండు|వింటే చాలు|భయంగా ఉంది|కొంచెం|ఇప్పుడు బాగుంది|ధన్యవాదాలు
సమస్య ఏంటి|గొడవ పడ్డాం|మర్చిపోయా|నేను పొరబడ్డా|నా తప్పు|ఇరుక్కుపోయా|ఇది అన్యాయం
కోపం వచ్చిందా|ఇంకా కొంచెం|బాధపడ్డా|ఇప్పుడు లేదు|చిరాకుగా ఉంది|అసూయగా ఉంది|ఇక చాలు
ఖచ్చితమేనా|కచ్చితంగా|ప్రయత్నించాలని ఉంది|సందేహంగా ఉంది|నేను నమ్మను|ఏదో తేడాగా ఉంది|చూద్దాం
ఎలా అనిపిస్తోంది|చాలా సంతోషంగా ఉంది|అయోమయంగా ఉంది|ఇబ్బందిగా ఉంది|సిగ్గుగా ఉంది|కంగారుగా ఉంది|దిక్కుతోచడం లేదు
ఏమైనా ప్లాన్స్|చదువుకోవాలి|విశ్రాంతి|యాత్ర గురించి కలలు కంటున్నా|సాధనకు వెళ్తున్నా|ఏమీ లేవు|మార్పు కావాలి
ఎందుకు నవ్వుతున్నావు|జోక్ గుర్తొచ్చింది|నీ గురించే ఆలోచిస్తున్నా|ప్రశంస దక్కింది|ఇప్పుడు అర్థమైంది|సంతోషంగా ఉన్నా|నా మనసు తాకావు
వాతావరణం ఎలా ఉంది|వర్షం పడుతోంది|ఎండగా ఉంది|ఉరుములతో వాన|మంచు పడుతోంది|చల్లగా ఉంది|వెచ్చగా ఉంది
నిద్రపోయావా|ఇంకా లేదు|దాదాపు|నిద్ర పట్టడం లేదు|ఆలోచిస్తున్నా|నిద్ర వస్తోంది|నీ కోసం చూస్తున్నా

ta
இப்போதான் வீட்டுக்கு வந்தேன்|இன்னும் வழியில்தான் இருக்கேன்|உனக்காகக் காத்திருக்கேன்|வேலையில் இருக்கேன்|இப்போ நேரம் இருக்கு|சாப்பிட்டாச்சு|பீட்சா ஆர்டர் பண்ணலாம்|இன்னும் யோசிக்கிறேன்
தெம்பே இல்லை|இப்போ ஓய்வெடுத்தாச்சு|ஒரு நிமிஷம்|போகலாம்|எப்போதும்|கேட்கிறேன்|என்ன ஆச்சு|கண்டிப்பா
பதற்றமா இருக்கு|நடனமாடலாமா|கால்பந்து விளையாடலாமா|உன்னைக் கட்டிப்பிடிக்கலாமா|என் காபி|இந்தா|ரொம்ப சுவையா இருக்கு|எங்க இருக்க|வந்துட்டு இருக்கேன்|காத்திருக்கேன்|ரொம்பச் சூடா இருக்கு
களைப்பா இருக்கு|குளிருது|கட்டிப்பிடிக்கிறேன்|பாஸ் பண்ணு|பிடி|கோல்|இப்போ பரவாயில்லை|இன்னும் பதற்றமா இருக்கு|சாதிச்சிட்டேன்|உன்னை நினைச்சா பெருமையா இருக்கு|வாழ்த்துகள்|சேர்ந்து சாதிச்சோம்|பரவாயில்லை
என்ன செய்ற|வேலை செய்றேன்|சமைக்கிறேன்|நடக்கிறேன்|படுத்திருக்கேன்|படிக்கிறேன்|ஒண்ணுமில்லை
மனநிலை எப்படி இருக்கு|அருமை|சோகமா இருக்கு|ஏதோ சுமாரா|போர் அடிக்குது|கோபமா இருக்கு|அசத்தல்
தூக்கம் எப்படி இருந்தது|நல்லா|மோசம்|அருமையா|போதலை|கெட்ட கனவு வந்தது|கனவில் நீ வந்தாய்
என்ன குடிக்கிற|காபி|டீ|தண்ணீர்|கோகோ|ஜூஸ்|லாட்டே
எப்போ வருவ|சீக்கிரம்|ஐந்து நிமிஷத்தில்|ஒரு மணி நேரத்தில்|வந்தாச்சு|தாமதமாகுது|தெரியலை
சந்திக்கலாமா|இன்று|நாளை|இந்த வார இறுதியில்|நம்புறேன்|நிச்சயமா|சந்தேகம்தான்
எங்கே போகலாம்|சினிமாவுக்கு|பூங்காவுக்கு|கடற்கரைக்கு|நடனமாட|கஃபேக்கு|வீட்டுக்கு
விளையாடலாமா|சரி|நான் தயார்|வேலை முடிந்ததும்|முதலில் நீ|மறுபடியும் ஆடலாம்|நான் வரலை
போட்டி எப்படி இருந்தது|ஜெயிச்சோம்|தோற்றோம்|சமன்|கடினமா இருந்தது|கோல் போட்டேன்|என்ன ஒரு போட்டி
ஏதும் செய்தி இருக்கா|வேலை கிடைச்சது|தேர்ச்சி பெற்றேன்|இன்னும் ஒண்ணுமில்லை|ஒரு ஆச்சரியம்|எல்லாம் மாறிடுச்சு|பதிலுக்குக் காத்திருக்கேன்
வேலை எப்படி போகுது|நிறைய வேலை|சரியா போகுது|பதவி உயர்வு கிடைச்சது|வெறுத்துப் போச்சு|கஷ்டம்|புது யோசனை
பிடிச்சதா|ரொம்பவே|நம்ப முடியலை|தலைசிறந்த படைப்பு|இன்னும் எதிர்பார்த்தேன்|எனக்கு ஒத்து வரலை|வாவ்
பெட்டியில் என்ன இருக்கு|சர்ப்ரைஸ்|உனக்கு ஒரு பரிசு|ஊகித்துப் பார்|ஒரு புத்தகம்|படங்கள்|ரகசியம்
யார் நினைவு வருது|நீ|என் நண்பர்கள்|என் குடும்பம்|எல்லாரும்|என் பூனை|என் வீடு
துணை வேணுமா|என்னுடன் இரு|கேட்டால் போதும்|பயமா இருக்கு|கொஞ்சம்|இப்போ நல்லா இருக்கு|நன்றி
என்ன பிரச்சினை|சண்டை போட்டோம்|மறந்துட்டேன்|நான் தவறிட்டேன்|என் தவறு|மாட்டிக்கிட்டேன்|இது அநியாயம்
கோபமா இருக்கியா|இன்னும் கொஞ்சம்|மனசு வலிக்குது|இப்போ இல்லை|எரிச்சலா இருக்கு|பொறாமையா இருக்கு|போதும்
உறுதியா|நிச்சயம்|முயற்சி செய்ய விருப்பம்|சந்தேகம் இருக்கு|நம்ப மாட்டேன்|ஏதோ சரியில்லை|பார்க்கலாம்
எப்படி உணர்கிறாய்|ரொம்ப மகிழ்ச்சி|குழப்பமா இருக்கு|சங்கடமா இருக்கு|வெட்கமா இருக்கு|பதறுகிறேன்|வழியே தெரியலை
ஏதும் திட்டம் இருக்கா|படிப்பு|ஓய்வு|பயணக் கனவு|பயிற்சிக்குப் போறேன்|திட்டம் இல்லை|மாற்றம் வேணும்
ஏன் சிரிக்கிற|ஜோக் நினைவுக்கு வந்தது|உன்னை நினைச்சேன்|பாராட்டு கிடைச்சது|இப்போ புரியுது|சந்தோஷமா இருக்கேன்|மனசைத் தொட்டுட்டாய்
வானிலை எப்படி இருக்கு|மழை பெய்யுது|வெயில்|இடி மின்னலுடன் மழை|பனி பொழியுது|குளிர்|இதமான சூடு
தூங்கிட்டியா|இன்னும் இல்லை|கிட்டத்தட்ட|தூக்கம் வரலை|யோசிக்கிறேன்|தூக்கம் வருது|உனக்காகக் காத்திருக்கேன்

gu
હમણાં જ ઘરે પહોંચ્યો|હજુ રસ્તામાં છું|તારી રાહ જોઉં છું|કામ પર છું|હવે નવરો છું|જમી લીધું|પિઝા મંગાવીએ|હજુ વિચારું છું
શક્તિ નથી|હવે આરામ કરી લીધો|એક મિનિટ|ચાલો|હંમેશાં|સાંભળું છું|શું થયું|ચોક્કસ
ગભરામણ થાય છે|ડાન્સ કરીએ|ફૂટબોલ રમીએ|તને ભેટી શકું|મારી કોફી|આ લે|બહુ સ્વાદિષ્ટ|ક્યાં છો|આવું છું|રાહ જોઉં છું|બહુ ગરમ છે
થાકી ગયો છું|ઠંડી લાગે છે|વહાલભરી ઝપ્પી|પાસ આપ|પકડી લે|ગોલ|હવે સારું લાગે છે|હજુ ગભરામણ થાય છે|મેં કરી બતાવ્યું|તારા પર ગર્વ છે|અભિનંદન|આપણે સાથે કરી બતાવ્યું|કંઈ વાંધો નહીં
શું કરો છો|કામ કરું છું|રસોઈ કરું છું|ચાલવા નીકળ્યો છું|આડો પડ્યો છું|વાંચું છું|કંઈ નહીં
મૂડ કેવો છે|સરસ|ઉદાસ છું|બસ ઠીકઠાક|કંટાળો આવે છે|ગુસ્સો આવે છે|જબરદસ્ત
ઊંઘ કેવી આવી|સારી|ખરાબ|મસ્ત|પૂરતી નહીં|ડરામણાં સપનાં આવ્યાં|તારું સપનું આવ્યું
શું પીઓ છો|કોફી|ચા|પાણી|કોકો|જ્યૂસ|લાતે
ક્યારે પહોંચશો|જલદી|પાંચ મિનિટમાં|એક કલાકમાં|પહોંચી ગયો|મોડું થાય છે|ખબર નથી
મળીશું|આજે|કાલે|આ વીકએન્ડમાં|આશા છે|જરૂર|શંકા છે
ક્યાં જઈએ|ફિલ્મ જોવા|બગીચામાં|દરિયાકિનારે|ડાન્સ કરવા|કાફેમાં|ઘરે
રમવું છે|જરૂર|હું તૈયાર છું|કામ પછી|પહેલાં તું|ફરી રમીએ|હું નહીં રમું
મેચ કેવી રહી|અમે જીત્યા|અમે હાર્યા|ડ્રો થઈ|અઘરી હતી|મેં ગોલ કર્યો|શું મેચ હતી
કંઈ સમાચાર|નોકરી મળી ગઈ|પાસ થઈ ગયો|હજુ કંઈ નથી|એક સરપ્રાઇઝ|બધું બદલાઈ ગયું|જવાબની રાહ જોઉં છું
કામ કેવું ચાલે છે|ખૂબ કામ છે|બરાબર ચાલે છે|પ્રમોશન મળ્યું|કંટાળી ગયો છું|અઘરું છે|નવો વિચાર
ગમ્યું|બહુ જ|માની ન શકાય એવું|ઉત્કૃષ્ટ કૃતિ|વધુ અપેક્ષા હતી|મને ન ફાવે|બસ વાહ
ડબ્બામાં શું છે|સરપ્રાઇઝ|તારા માટે ભેટ|અંદાજ લગાવ|એક પુસ્તક|ફોટા|રહસ્ય છે
કોની યાદ આવે છે|તારી|મિત્રોની|પરિવારની|બધાની|મારી બિલાડીની|ઘરની
સાથ જોઈએ છે|મારી સાથે રહે|બસ સાંભળ|ડર લાગે છે|થોડો|હવે સારું છે|આભાર
શું તકલીફ છે|ઝઘડો થયો|ભૂલી ગયો|હું ખોટો હતો|મારી ભૂલ છે|અટકી ગયો છું|આ અન્યાય છે
ગુસ્સે છો|હજુ થોડો|મને દુઃખ થયું|હવે નહીં|ચીડ આવે છે|ઈર્ષ્યા થાય છે|બસ બહુ થયું
ખાતરી છે|એકદમ|પ્રયત્ન કરવો છે|મને શંકા છે|હું માનતો નથી|કંઈક ખોટું લાગે છે|જોઈશું
કેવું લાગે છે|ખૂબ ખુશ છું|મૂંઝવણ છે|અજીબ લાગે છે|શરમ આવે છે|ઘબરાઉં છું|લાચાર છું
શું પ્લાન છે|ભણવાનું|આરામ|ફરવા જવાનાં સપનાં|પ્રેક્ટિસ કરવા જાઉં છું|કોઈ પ્લાન નથી|ફેરફાર જોઈએ છે
કેમ હસો છો|જોક યાદ આવ્યો|તારા વિશે વિચારું છું|વખાણ થયાં|હવે સમજાયું|ખુશ છું|તેં દિલ જીતી લીધું
હવામાન કેવું છે|વરસાદ પડે છે|તડકો છે|ગાજવીજ સાથે વરસાદ|બરફ પડે છે|ઠંડી છે|ગરમ છે
સૂઈ ગયા|હજુ નહીં|લગભગ|ઊંઘ નથી આવતી|વિચારું છું|આંખ મીંચાય છે|તારી રાહ જોઉં છું

kn
ಈಗಷ್ಟೇ ಮನೆಗೆ ಬಂದೆ|ಇನ್ನೂ ದಾರಿಯಲ್ಲಿದ್ದೇನೆ|ನಿನಗಾಗಿ ಕಾಯುತ್ತಿದ್ದೇನೆ|ಕೆಲಸದಲ್ಲಿದ್ದೇನೆ|ಈಗ ಬಿಡುವಿದೆ|ತಿಂದು ಆಯಿತು|ಪಿಜ್ಜಾ ತರಿಸೋಣ|ಇನ್ನೂ ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ
ಶಕ್ತಿ ಇಲ್ಲ|ಈಗ ವಿಶ್ರಾಂತಿ ಪಡೆದೆ|ಒಂದು ನಿಮಿಷ|ಹೋಗೋಣ|ಯಾವಾಗಲೂ|ಕೇಳುತ್ತಿದ್ದೇನೆ|ಏನಾಯಿತು|ಖಂಡಿತ
ಆತಂಕವಾಗುತ್ತಿದೆ|ಡಾನ್ಸ್ ಮಾಡೋಣವಾ|ಫುಟ್ಬಾಲ್ ಆಡೋಣವಾ|ನಿನ್ನನ್ನು ಅಪ್ಪಿಕೊಳ್ಳಬಹುದಾ|ನನ್ನ ಕಾಫಿ|ಇಗೋ ತಗೋ|ತುಂಬಾ ರುಚಿ|ಎಲ್ಲಿದ್ದೀಯ|ಬರುತ್ತಿದ್ದೇನೆ|ಕಾಯುತ್ತಿದ್ದೇನೆ|ತುಂಬಾ ಬಿಸಿ
ದಣಿದಿದ್ದೇನೆ|ಚಳಿಯಾಗುತ್ತಿದೆ|ಅಪ್ಪುಗೆ|ಪಾಸ್ ಮಾಡು|ಹಿಡಿ|ಗೋಲ್|ಈಗ ಚೆನ್ನಾಗಿದೆ|ಇನ್ನೂ ಆತಂಕವಿದೆ|ನಾನು ಸಾಧಿಸಿದೆ|ನಿನ್ನ ಬಗ್ಗೆ ಹೆಮ್ಮೆ ಇದೆ|ಅಭಿನಂದನೆಗಳು|ನಾವು ಒಟ್ಟಿಗೆ ಸಾಧಿಸಿದೆವು|ಪರವಾಗಿಲ್ಲ
ಏನು ಮಾಡುತ್ತಿದ್ದೀಯ|ಕೆಲಸ ಮಾಡುತ್ತಿದ್ದೇನೆ|ಅಡುಗೆ ಮಾಡುತ್ತಿದ್ದೇನೆ|ನಡೆಯುತ್ತಿದ್ದೇನೆ|ಮಲಗಿದ್ದೇನೆ|ಓದುತ್ತಿದ್ದೇನೆ|ಏನೂ ಇಲ್ಲ
ಮೂಡ್ ಹೇಗಿದೆ|ಚೆನ್ನಾಗಿದೆ|ಬೇಸರವಾಗಿದೆ|ಹೇಗೋ ಇದೆ|ಬೋರ್ ಆಗುತ್ತಿದೆ|ಸಿಟ್ಟಾಗಿದೆ|ಅದ್ಭುತ
ನಿದ್ರೆ ಹೇಗಿತ್ತು|ಚೆನ್ನಾಗಿತ್ತು|ಕೆಟ್ಟದಾಗಿತ್ತು|ತುಂಬಾ ಚೆನ್ನಾಗಿತ್ತು|ಸಾಲಲಿಲ್ಲ|ಕೆಟ್ಟ ಕನಸು ಕಂಡೆ|ನಿನ್ನ ಕನಸು ಕಂಡೆ
ಏನು ಕುಡಿಯುತ್ತಿದ್ದೀಯ|ಕಾಫಿ|ಚಹಾ|ನೀರು|ಕೋಕೋ|ಜ್ಯೂಸ್|ಲಾಟೆ
ಯಾವಾಗ ತಲುಪುವೆ|ಬೇಗನೆ|ಐದು ನಿಮಿಷಗಳಲ್ಲಿ|ಒಂದು ಗಂಟೆಯಲ್ಲಿ|ಬಂದೇ ಬಿಟ್ಟೆ|ತಡವಾಗುತ್ತಿದೆ|ಗೊತ್ತಿಲ್ಲ
ಭೇಟಿಯಾಗೋಣವಾ|ಇಂದು|ನಾಳೆ|ಈ ವಾರಾಂತ್ಯದಲ್ಲಿ|ಅಂತ ಆಶಿಸುತ್ತೇನೆ|ಖಂಡಿತ|ಅನುಮಾನ ಇದೆ
ಎಲ್ಲಿಗೆ ಹೋಗೋಣ|ಸಿನಿಮಾಗೆ|ಪಾರ್ಕಿಗೆ|ಸಮುದ್ರ ತೀರಕ್ಕೆ|ಡಾನ್ಸ್ ಮಾಡಲು|ಕೆಫೆಗೆ|ಮನೆಗೆ
ಆಡೋಣವಾ|ಸರಿ|ನಾನು ಸಿದ್ಧ|ಕೆಲಸದ ನಂತರ|ಮೊದಲು ನೀನು|ಮತ್ತೆ ಆಡೋಣ|ನಾನು ಆಡುವುದಿಲ್ಲ
ಪಂದ್ಯ ಹೇಗಿತ್ತು|ನಾವು ಗೆದ್ದೆವು|ನಾವು ಸೋತೆವು|ಡ್ರಾ ಆಯಿತು|ಕಷ್ಟವಾಗಿತ್ತು|ನಾನು ಗೋಲ್ ಹೊಡೆದೆ|ಎಂಥ ಪಂದ್ಯ
ಏನಾದರೂ ಸುದ್ದಿ|ಕೆಲಸ ಸಿಕ್ಕಿತು|ಪಾಸ್ ಆದೆ|ಇನ್ನೂ ಏನೂ ಇಲ್ಲ|ಒಂದು ಸರ್ಪ್ರೈಸ್|ಎಲ್ಲವೂ ಬದಲಾಯಿತು|ಉತ್ತರಕ್ಕಾಗಿ ಕಾಯುತ್ತಿದ್ದೇನೆ
ಕೆಲಸ ಹೇಗೆ ನಡೆಯುತ್ತಿದೆ|ತುಂಬಾ ಕೆಲಸವಿದೆ|ಸರಿಯಾಗಿ ಸಾಗುತ್ತಿದೆ|ಬಡ್ತಿ ಸಿಕ್ಕಿತು|ಸಾಕಾಗಿದೆ|ಕಷ್ಟ|ಹೊಸ ಯೋಚನೆ
ಇಷ್ಟವಾಯಿತಾ|ತುಂಬಾನೇ|ನಂಬಲಸಾಧ್ಯ|ಅದ್ಭುತ ಕೃತಿ|ಹೆಚ್ಚು ನಿರೀಕ್ಷೆ ಇತ್ತು|ನನ್ನ ರುಚಿಗೆ ತಕ್ಕದಲ್ಲ|ವಾವ್
ಪೆಟ್ಟಿಗೆಯಲ್ಲಿ ಏನಿದೆ|ಸರ್ಪ್ರೈಸ್|ನಿನಗಾಗಿ ಉಡುಗೊರೆ|ಊಹಿಸು|ಒಂದು ಪುಸ್ತಕ|ಫೋಟೋಗಳು|ಗುಟ್ಟು
ಯಾರು ನೆನಪಾಗುತ್ತಿದ್ದಾರೆ|ನೀನು|ನನ್ನ ಸ್ನೇಹಿತರು|ನನ್ನ ಕುಟುಂಬ|ಎಲ್ಲರೂ|ನನ್ನ ಬೆಕ್ಕು|ಮನೆ
ಬೆಂಬಲ ಬೇಕಾ|ನನ್ನ ಜೊತೆಯಲ್ಲಿರು|ಸುಮ್ಮನೆ ಕೇಳು|ಭಯವಾಗುತ್ತಿದೆ|ಸ್ವಲ್ಪ|ಈಗ ವಾಸಿ|ಧನ್ಯವಾದಗಳು
ಏನು ತೊಂದರೆ|ಜಗಳವಾಯಿತು|ಮರೆತುಬಿಟ್ಟೆ|ನಾನು ತಪ್ಪಾಗಿ ತಿಳಿದೆ|ನನ್ನ ತಪ್ಪು|ಸಿಕ್ಕಿಹಾಕಿಕೊಂಡಿದ್ದೇನೆ|ಇದು ಅನ್ಯಾಯ
ಸಿಟ್ಟಾಗಿದ್ದೀಯಾ|ಇನ್ನೂ ಸ್ವಲ್ಪ|ನೋವಾಗಿದೆ|ಈಗ ಇಲ್ಲ|ಕಿರಿಕಿರಿಯಾಗುತ್ತಿದೆ|ಅಸೂಯೆಯಾಗುತ್ತಿದೆ|ಇನ್ನು ಸಾಕು
ಖಚಿತವಾಗಿದೆಯಾ|ಖಂಡಿತವಾಗಿಯೂ|ಪ್ರಯತ್ನಿಸಬೇಕು|ಅನುಮಾನವಿದೆ|ನಾನು ನಂಬುವುದಿಲ್ಲ|ಏನೋ ಸರಿಯಿಲ್ಲ|ನೋಡೋಣ
ಹೇಗೆ ಅನಿಸುತ್ತಿದೆ|ತುಂಬಾ ಸಂತೋಷವಾಗಿದೆ|ಗೊಂದಲವಾಗಿದೆ|ಮುಜುಗರವಾಗುತ್ತಿದೆ|ನಾಚಿಕೆಯಾಗುತ್ತಿದೆ|ಗಾಬರಿಯಾಗಿದೆ|ದಿಕ್ಕೇ ತೋಚುತ್ತಿಲ್ಲ
ಏನು ಯೋಜನೆ|ಓದು|ವಿಶ್ರಾಂತಿ|ಪ್ರವಾಸದ ಕನಸು|ಅಭ್ಯಾಸಕ್ಕೆ ಹೊರಟೆ|ಏನೂ ಯೋಜನೆ ಇಲ್ಲ|ಬದಲಾವಣೆ ಬೇಕು
ಯಾಕೆ ನಗುತ್ತಿದ್ದೀಯ|ಹಾಸ್ಯ ನೆನಪಾಯಿತು|ನಿನ್ನ ಬಗ್ಗೆ ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ|ಹೊಗಳಿಕೆ ಸಿಕ್ಕಿತು|ಈಗ ಅರ್ಥವಾಯಿತು|ಖುಷಿಯಾಗಿದೆ|ಮನ ಮುಟ್ಟಿದೆ ನೀನು
ಹವಾಮಾನ ಹೇಗಿದೆ|ಮಳೆ ಬರುತ್ತಿದೆ|ಬಿಸಿಲಿದೆ|ಗುಡುಗು ಸಹಿತ ಮಳೆ|ಹಿಮ ಬೀಳುತ್ತಿದೆ|ಚಳಿ|ಬೆಚ್ಚಗಿದೆ
ನಿದ್ರೆ ಬಂತಾ|ಇನ್ನೂ ಇಲ್ಲ|ಬಹುತೇಕ|ನಿದ್ರೆ ಬರುತ್ತಿಲ್ಲ|ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ|ನಿದ್ರೆ ಬರುತ್ತಿದೆ|ನಿನಗಾಗಿ ಕಾಯುತ್ತಿದ್ದೇನೆ

ml
ഇപ്പോൾ വീട്ടിലെത്തി|ഇപ്പോഴും വഴിയിലാണ്|നിന്നെ കാത്തിരിക്കുന്നു|ജോലിയിലാണ്|ഇപ്പോൾ ഒഴിവുണ്ട്|കഴിച്ചു|പിസ്സ ഓർഡർ ചെയ്യാം|ഇപ്പോഴും ആലോചിക്കുന്നു
ശക്തിയില്ല|ഇപ്പോൾ വിശ്രമിച്ചു|ഒരു മിനിറ്റ്|പോകാം|എപ്പോഴും|ഞാൻ കേൾക്കുന്നു|എന്തു പറ്റി|തീർച്ചയായും
എനിക്ക് ആശങ്കയുണ്ട്|നൃത്തം ചെയ്യാമോ|ഫുട്ബോൾ കളിക്കാമോ|ഞാൻ കെട്ടിപ്പിടിക്കട്ടെ|എന്റെ കാപ്പി|ഇതാ|രുചിയുണ്ട്|എവിടെയാണ്|വഴിയിലാണ്|കാത്തിരിക്കുന്നു|നല്ല ചൂട്
ഞാൻ ക്ഷീണിച്ചു|എനിക്ക് തണുക്കുന്നു|കെട്ടിപ്പിടിക്കുന്നു|പാസ് താ|പിടിക്കൂ|ഗോൾ|ഇപ്പോൾ ആശ്വാസമുണ്ട്|ഇപ്പോഴും ആശങ്കയുണ്ട്|ഞാൻ ചെയ്തു|നിന്നെക്കുറിച്ച് അഭിമാനമുണ്ട്|അഭിനന്ദനങ്ങൾ|നാം ഒരുമിച്ച് ചെയ്തു|സാരമില്ല
എന്ത് ചെയ്യുന്നു|ജോലി ചെയ്യുന്നു|പാചകം ചെയ്യുന്നു|നടക്കുന്നു|കിടക്കുന്നു|വായിക്കുന്നു|ഒന്നുമില്ല
മാനസികാവസ്ഥ എങ്ങനെ|നന്നായിരിക്കുന്നു|ദുഃഖം|അങ്ങനെ പോകുന്നു|ബോറടിക്കുന്നു|ദേഷ്യം|ഗംഭീരം
ഉറക്കം എങ്ങനെയായിരുന്നു|നന്നായി|മോശം|അടിപൊളി|മതിയായില്ല|ദുഃസ്വപ്നങ്ങൾ കണ്ടു|നിന്നെ സ്വപ്നം കണ്ടു
എന്താണ് കുടിക്കുന്നത്|കാപ്പി|ചായ|വെള്ളം|കൊക്കോ|ജ്യൂസ്|ലാറ്റെ
എപ്പോൾ എത്തും|ഉടൻ|അഞ്ചു മിനിറ്റിൽ|ഒരു മണിക്കൂറിൽ|എത്തിക്കഴിഞ്ഞു|വൈകുന്നു|അറിയില്ല
നമുക്ക് കാണാമോ|ഇന്ന്|നാളെ|ഈ വാരാന്ത്യം|പ്രതീക്ഷിക്കുന്നു|ഉറപ്പായും|സംശയമുണ്ട്
എവിടെ പോകാം|സിനിമയ്ക്ക്|പാർക്കിൽ|കടൽത്തീരത്ത്|നൃത്തത്തിന്|കഫേയിൽ|വീട്ടിലേക്ക്
കളിക്കണോ|ശരി|ഞാൻ തയ്യാർ|ജോലി കഴിഞ്ഞ്|ആദ്യം നീ|വീണ്ടും കളിക്കാം|ഞാനില്ല
കളി എങ്ങനെയായിരുന്നു|ജയിച്ചു|തോറ്റു|സമനില|ബുദ്ധിമുട്ടായിരുന്നു|ഞാൻ ഗോളടിച്ചു|എന്തൊരു കളി
എന്തെങ്കിലും വാർത്തയുണ്ടോ|ജോലി കിട്ടി|പാസായി|ഇതുവരെ ഒന്നുമില്ല|ഒരു സർപ്രൈസ്|എല്ലാം മാറി|മറുപടിക്കായി കാത്തിരിക്കുന്നു
ജോലി എങ്ങനെ|വലിയ തിരക്ക്|പദ്ധതി പോലെ|സ്ഥാനക്കയറ്റം കിട്ടി|മടുത്തു|പ്രയാസം|പുതിയ ആശയം
ഇഷ്ടപ്പെട്ടോ|ഒരുപാട്|വിശ്വസിക്കാനാകുന്നില്ല|മികച്ച സൃഷ്ടി|കൂടുതൽ പ്രതീക്ഷിച്ചു|എനിക്ക് ചേരില്ല|വൗ
പെട്ടിയിൽ എന്താ|സർപ്രൈസ്|നിനക്കൊരു സമ്മാനം|ഊഹിക്കൂ|പുസ്തകം|ഫോട്ടോകൾ|രഹസ്യം
ആരെയാണ് ഓർക്കുന്നത്|നിന്നെ|കൂട്ടുകാരെ|കുടുംബത്തെ|എല്ലാവരെയും|എന്റെ പൂച്ചയെ|വീടിനെ
സഹായം വേണോ|കൂടെ ഇരിക്കൂ|ഒന്നു കേൾക്കൂ|പേടിയാകുന്നു|കുറച്ച്|ഇപ്പോൾ ഭേദമാണ്|നന്ദി
എന്താണ് പ്രശ്നം|വഴക്കിട്ടു|മറന്നു|എനിക്ക് തെറ്റി|എന്റെ തെറ്റ്|കുടുങ്ങി|ഇത് അനീതിയാണ്
ദേഷ്യമാണോ|ഇനിയും കുറച്ച്|വിഷമമായി|ഇപ്പോൾ ഇല്ല|ശല്യമാണ്|അസൂയ തോന്നുന്നു|ഇനി മതി
ഉറപ്പാണോ|തീർച്ചയായും|ശ്രമിക്കണം|സംശയങ്ങളുണ്ട്|വിശ്വസിക്കുന്നില്ല|എന്തോ ശരിയല്ല|കാണാം
എന്ത് തോന്നുന്നു|വളരെ സന്തോഷം|ആശയക്കുഴപ്പമുണ്ട്|അസ്വസ്ഥത തോന്നുന്നു|നാണമാകുന്നു|എനിക്ക് ആശങ്കയുണ്ട്|നിരാശയാണ്
എന്താ പരിപാടി|പഠിക്കുന്നു|വിശ്രമിക്കുന്നു|യാത്ര സ്വപ്നം കാണുന്നു|പരിശീലനത്തിന് പോകുന്നു|പദ്ധതിയില്ല|മാറ്റം വേണം
എന്താ ചിരിക്കുന്നത്|തമാശ ഓർമ്മ വന്നു|നിന്നെ ഓർക്കുന്നു|പ്രശംസ കിട്ടി|ഇപ്പോൾ മനസ്സിലായി|സന്തോഷത്തിലാണ്|നീ മനസ്സിൽ തൊട്ടു
കാലാവസ്ഥ എങ്ങനെ|മഴ|വെയിൽ|ഇടിമിന്നൽ|മഞ്ഞ്|തണുപ്പ്|ചൂട്
ഉറങ്ങിയോ|ഇതുവരെ ഇല്ല|ഏതാണ്ട്|ഉറക്കം വരുന്നില്ല|ആലോചിക്കുന്നു|ഉറങ്ങാൻ പോകുന്നു|നിന്നെ കാത്തിരുന്നു

ms
Baru sampai rumah|Masih dalam perjalanan|Tunggu awak|Di tempat kerja|Dah lapang sekarang|Dah makan|Jom pesan piza|Masih fikir
Dah tak larat|Dah cukup rehat|Tunggu sekejap|Jom pergi|Sentiasa|Saya dengar|Apa yang berlaku|Mestilah
Saya gementar|Nak menari bersama|Jom main bola|Boleh saya peluk awak|Mana kopi saya|Ini dia|Sedapnya|Awak di mana|Dalam perjalanan|Sedang menunggu|Terlalu panas
Saya penat|Saya kesejukan|Peluk sikit|Hantar bola|Sambut|Gol|Dah rasa lega|Masih gementar|Saya berjaya|Bangga dengan awak|Tahniah|Kita berjaya bersama|Tak apa
Tengah buat apa|Tengah kerja|Memasak|Berjalan-jalan|Berbaring|Membaca|Tak buat apa-apa
Macam mana mood awak|Bagus sangat|Sedih|Biasa saja|Bosan|Marah|Hebat
Tidur lena tak|Lena|Tak lena|Sangat lena|Tak cukup tidur|Mimpi buruk|Mimpikan awak
Minum apa tu|Kopi|Teh|Air kosong|Koko|Jus|Latte
Bila nak sampai|Sekejap lagi|Lima minit lagi|Sejam lagi|Dah sampai|Agak lewat|Tak tahu
Kita jadi jumpa tak|Hari ini|Esok|Hujung minggu ini|Harap begitulah|Sudah tentu|Rasanya tak
Kita nak ke mana|Ke pawagam|Ke taman|Ke pantai|Pergi menari|Ke kafe|Balik rumah
Nak main tak|Boleh|Saya dah bersedia|Lepas kerja|Awak dulu|Lawan semula|Saya tak ikut
Macam mana perlawanan tadi|Kita menang|Kita kalah|Seri|Susah juga|Saya jaringkan gol|Hebat betul perlawanan
Ada berita baru|Saya dapat kerja|Saya lulus|Masih senyap|Ada kejutan|Semuanya berubah|Tunggu jawapan
Kerja macam mana|Banyak sangat kerja|Ikut rancangan|Naik pangkat|Dah muak|Susah|Ada idea baru
Awak suka tak|Suka sangat|Luar biasa|Karya agung|Saya harap lebih lagi|Bukan cita rasa saya|Memang hebat
Apa dalam kotak tu|Kejutan|Hadiah untuk awak|Cuba teka|Sebuah buku|Gambar|Rahsia
Rindu siapa|Awak|Kawan-kawan|Keluarga|Semua orang|Kucing saya|Rumah
Perlukan sokongan|Temankan saya|Dengar saja|Saya takut|Sikit|Dah okey sekarang|Terima kasih
Apa masalahnya|Kami bergaduh|Terlupa|Saya silap|Salah saya|Saya buntu|Tak adil
Awak marah ke|Masih sikit|Saya terasa hati|Dah tak marah|Geram betul|Saya cemburu|Cukuplah
Awak pasti ke|Memang pasti|Saya nak cuba|Saya ragu-ragu|Saya tak percaya|Rasa macam ada yang tak kena|Kita tengok nanti
Apa yang awak rasa|Saya gembira sangat|Saya keliru|Saya rasa kekok|Saya malu|Saya gementar|Saya putus asa
Ada rancangan tak|Belajar|Berehat|Teringin nak melancong|Pergi berlatih|Tiada rancangan|Nak perubahan
Kenapa awak senyum|Teringat lawak|Teringat awak|Dapat pujian|Sekarang saya faham|Saya bahagia|Awak buat saya terharu
Cuaca macam mana|Hujan|Cerah|Ribut petir|Salji|Sejuk|Panas suam
Dah tidur ke|Belum lagi|Hampir|Tak boleh tidur|Tengah fikir|Hampir tertidur|Tunggu awak

tl
Kakauwi ko lang|Nasa daan pa|Hinihintay kita|Nasa trabaho|Puwede na ako ngayon|Kumain na ako|Order tayo ng pizza|Nag-iisip pa
Wala na akong lakas|Nakapagpahinga na|Sandali lang|Tara na|Lagi|Nakikinig ako|Anong nangyari|Siyempre
Kinakabahan ako|Sayaw tayo|Laro tayo ng football|Puwede ba kitang yakapin|Nasaan ang kape ko|Heto na|Ang sarap|Nasaan ka|Papunta na ako|Naghihintay|Napakainit
Pagod na ako|Nilalamig ako|Yakap|Ipasa mo|Saluhin mo|Gol|Mas mabuti na ang pakiramdam ko|Kinakabahan pa rin|Nagawa ko|Proud ako sa iyo|Binabati kita|Nagawa natin nang magkasama|Ayos lang
Anong ginagawa mo|Nagtatrabaho|Nagluluto|Naglalakad|Nakahiga|Nagbabasa|Wala lang
Kumusta ang mood mo|Napakaganda|Malungkot|Sakto lang|Nababagot|Galit|Ang saya
Kumusta ang tulog mo|Maayos|Hindi maganda|Mahimbing|Kulang|Binangungot ako|Napanaginipan kita
Anong iniinom mo|Kape|Tsaa|Tubig|Kakaw|Katas ng prutas|Latte
Kailan ka darating|Malapit na|Limang minuto pa|Isang oras pa|Nandito na|Mahuhuli ako|Di ko alam
Magkikita ba tayo|Ngayon|Bukas|Ngayong katapusan ng linggo|Sana|Sigurado|Parang hindi
Saan tayo pupunta|Sa sinehan|Sa parke|Sa dagat|Sasayaw tayo|Sa kapihan|Uwi na
Gusto mong maglaro|Sige|Handa na ako|Pagkatapos ng trabaho|Ikaw muna|Bawi tayo|Pass muna ako
Kumusta ang laro|Nanalo kami|Natalo kami|Tabla|Mahirap|Nakaiskor ako|Ang ganda ng laban
May balita ba|Natanggap ako sa trabaho|Pumasa ako|Tahimik pa|May sorpresa|Nagbago ang lahat|Naghihintay ng sagot
Kumusta ang trabaho|Tambak ang gawain|Nasa plano ang lahat|Na-promote ako|Sawa na ako|Mahirap|May bagong ideya
Nagustuhan mo ba|Sobra|Di kapani-paniwala|Isang obra maestra|Mas mataas ang inaasahan ko|Hindi ko hilig|Ang galing
Ano ang laman ng kahon|Sorpresa|Regalo para sa iyo|Hulaan mo|Libro|Mga litrato|Sikreto
Sino ang nami-miss mo|Ikaw|Mga kaibigan ko|Pamilya ko|Lahat|Pusa ko|Bahay namin
Kailangan mo ng suporta|Samahan mo ako|Makinig ka lang|Natatakot ako|Kaunti|Mas maayos na|Salamat
Anong problema|Nag-away kami|Nakalimutan ko|Mali ako|Kasalanan ko|Di ako makausad|Hindi patas
Galit ka ba|Kaunti pa|Nasaktan ako|Hindi na|Nakakainis|Nagseselos ako|Tama na
Sigurado ka ba|Siguradong sigurado|Gusto kong subukan|Nagdududa ako|Hindi ako naniniwala|Parang may mali|Tingnan natin
Anong nararamdaman mo|Tuwang-tuwa ako|Nalilito ako|Naiilang ako|Nahihiya ako|Kinakabahan ako|Desperado ako
May plano ka ba|Mag-aaral|Magpapahinga|Nangangarap maglakbay|Pupunta sa ensayo|Walang plano|Gusto ko ng pagbabago
Bakit ka nakangiti|May naalala akong biro|Iniisip kita|May pumuri sa akin|Nakuha ko na|Masaya ako|Naantig mo ang puso ko
Kumusta ang panahon|Umuulan|Maaraw|May pagkulog at pagkidlat|Umuulan ng niyebe|Malamig|Medyo mainit
Tulog ka na ba|Hindi pa|Malapit na|Hindi ako makatulog|Nag-iisip|Nakakatulog na|Hinihintay kita

ps
اوس کور ته ورسېدم|لا په لاره یم|ستا په تمه یم|په کار کې یم|اوس وزګار یم|ډوډۍ مې خوړلې|پیزا راوغواړو|لا فکر کوم
ځواک نه لرم|اوس مې آرام وکړ|یوه دقیقه|ځو|تل|اورم دې|څه وشول|خامخا
اندېښمن یم|نڅا وکړو|فوټبال وکړو|غېږ درکړم|زما قهوه|دا واخله|خوندوره ده|چېرته یې|په لاره یم|منتظر یم|ډېره ګرمه ده
ستړی یم|یخ مې کېږي|غېږ درکوم|پاس راکړه|ونیسه|ګول|اوس ښه یم|لا اندېښمن یم|ومې کړ|ویاړ درباندې کوم|مبارک شه|په ګډه مو وکړ|پروا نه لري
څه کوې|کار کوم|پخلی کوم|ګرځم|پروت یم|کتاب لولم|هېڅ
مزاج دې څنګه دی|ډېر ښه|خفه یم|عادي|زړه مې تنګ دی|غوسه یم|په زړه پورې
خوب دې څنګه و|ښه|بد|عالي|لږ و|بد خوبونه مې ولیدل|په خوب کې مې ولیدې
څه څښې|قهوه|چای|اوبه|کاکاو|جوس|لاته
کله رارسېږې|ژر|پنځه دقیقې وروسته|یو ساعت وروسته|راورسېدم|ناوخته کېږي|نه پوهېږم
سره ګورو|نن|سبا|د اونۍ په پای کې|هیله لرم|خامخا|شک لرم
چېرته لاړ شو|سینما ته|پارک ته|سمندر ته|نڅا ته|کافې ته|کور ته
لوبه وکړو|بالکل|چمتو یم|له کار وروسته|لومړی ته|بیا سیالي|زه نه لوبېږم
لوبه څنګه وه|وګټله|وبایلله|مساوي شوه|سخته وه|ګول مې وواهه|څه لوبه وه
څه خبر|دنده مې وموندله|بریالی شوم|تر اوسه چوپتیا ده|یو حیرانتیا|هر څه بدل شول|ځواب ته منتظر یم
کار څنګه دی|ډېر کار دی|له پلان سره سم|ترقي مې وکړه|تنګ شوم|سخت دی|نوی نظر
خوښ دې شو|ډېر|باور نه کېږي|شاهکار|ډېره تمه مې لرله|زما د خوښې نه دی|واو
په بکس کې څه دي|حیرانتیا|ستا لپاره ډالۍ|اټکل وکړه|کتاب|عکسونه|راز
څوک دې یادېږي|ته|ملګري مې|کورنۍ مې|ټول|پیشو مې|کور
ملاتړ ته اړتیا لرې|راسره پاتې شه|یوازې واوره|وېرېږم|لږ|اوس ښه یم|مننه
ستونزه څه ده|شخړه مو وکړه|هېر مې کړل|زه غلط وم|زما تېروتنه وه|بند پاتې یم|دا بې انصافي ده
غوسه یې|لا لږ|زړه مې خوږ دی|نور نه|ځوروي مې|حسد کوم|بس دی
ډاډه یې|پوره ډاډه|هڅه کول غواړم|شک لرم|باور نه کوم|یو څه سم نه دي|وبه ګورو
څنګه احساس کوې|ډېر خوښ یم|ګنګس یم|ناآرامه یم|شرمېږم|اندېښمن یم|ناهیلی یم
څه پلان لرې|زده کړه کوم|آرام کوم|د سفر خوب وینم|تمرین ته ځم|پلان نه لرم|بدلون غواړم
ولې موسکېږې|ټوکه مې یاده شوه|ستا په فکر کې یم|ستاینه مې وشوه|اوس پوه شوم|خوشحاله یم|زړه دې راته نرم کړ
هوا څنګه ده|باران دی|لمر دی|تندر دی|واوره|یخ دی|توده ده
ویده شوې|لا نه|نږدې|خوب نه راځي|فکر کوم|خوب راځي|ستا په تمه وم
`.trim().split("\n\n").map(block=>{
    const [code,...rows]=block.split("\n");
    return [code,rows.map(row=>row.split("|"))];
  }));
  function dialoguesFor(code) {
    if (code==="uk" || code==="en")
      return stories.map(d=>(code==="uk"?d.uaCue:d.enCue).split(" → "));
    const [first,more,events,replies,...questions]=phraseBooks.get(code);
    const [,hi,thanks,,morning,love,miss,too,check,fine,hard,care,sorry,coffee,yes,no]=languages.find(l=>l[0]===code);
    const [,home,busy,hungry,tired,ready,talk,later,very,almost,bit]=translations.find(l=>l[0]===code);
    const [nervous,dance,play,hug,mine,here,tasty,where,coming,wait,hot]=events;
    const [spent,cold,hugs,pass,catchIt,goal,better,still,won,proud,congrats,together,okay]=replies;
    const ask=word=>word+(["zh","ja"].includes(code)?"？":["ar","fa","ur","ps"].includes(code)?"؟":code==="el"?";":"?");
    const [homeNow,road,waiting,work,free,ate,pizza,thinking]=first;
    const [weak,rested,minute,go,always,listening,what,sure]=more;
    const starts=[
      [home,yes,no,homeNow,road,almost,waiting],
      [busy,yes,no,later,bit,work,free],
      [hungry,yes,no,very,ate,pizza,thinking],
      [tired,yes,no,very,bit,weak,rested],
      [ready,yes,no,almost,minute,go,always],
      [talk,yes,no,later,listening,what,sure]
    ];
    return [
      [hi,hi],[ask(check),fine],[ask(check),hard],[nervous,care,thanks],
      [ask(coffee),yes],[ask(dance),yes],[ask(play),yes],[ask(hug),sure],
      [ask(mine),here,tasty],[miss,too],[love,too],[ask(where),coming],
      [coming,wait],[morning,ask(mine)],[ask(mine),here],[ask(mine),here,hot],
      [spent,care],[cold,hugs],[pass,catchIt],[pass,catchIt,goal],[nervous,care],
      [nervous,care,better],[nervous,care,still],[won,proud],[won,congrats,together],[sorry,okay],
      ...starts.concat(questions).flatMap(([q,...answers])=>answers.map(a=>[ask(q),a]))
    ];
  }

  // Only exact full-utterance matches participate in these additional transitions.
  // The partner's UI language never changes which story plays.
  const startsByWord=new Map(), continuations=new Map();
  function openingFor(word,intent,id) {
    startsByWord.set(wordKey(word),{intent,cue:{id}});
  }
  function follow(intent,word,id,next) {
    if (!continuations.has(intent)) continuations.set(intent,new Map());
    continuations.get(intent).set(wordKey(word),{scene:storyById.get(id),intent:next});
  }
  for (const [code,rows] of phraseBooks) {
    const [nervous,dance,play,hug,mine,here,tasty,where,coming,wait,hot]=rows[2];
    const [spent,cold,hugs,pass,catchIt,goal,better,still,won,proud,congrats,together,okay]=rows[3];
    for (const [word,intent,id] of [
      [nervous,"worried","hmm"],[dance,"offerDance","dance"],[play,"offerGame","ball"],
      [hug,"offerHug","hmm"],[mine,"order","coffee"],[where,"where","find"],
      [coming,"driving","car"],[spent,"tired","night"],[cold,"cold","ice"],
      [pass,"pass","ball"],[won,"achieved","cup"]
    ]) openingFor(word,intent,id);
    follow("offerHug",rows[1][7],"acceptHug");
    follow("order",here,"serve","served");
    follow("served",tasty,"savour");
    follow("served",hot,"steam");
    follow("where",coming,"onway","driving");
    follow("driving",wait,"arrived");
    follow("morning",mine,"brew","order");
    follow("cold",hugs,"blanket");
    follow("pass",catchIt,"assist","passed");
    follow("passed",goal,"score");
    follow("supported",better,"ease");
    follow("supported",still,"steady","worried");
    follow("achieved",proud,"proud","praised");
    follow("achieved",congrats,"proud","praised");
    follow("praised",together,"shareWin");
    follow("sorry",okay,"peace");
    dialoguesFor(code).slice(26).forEach(([q,a],i)=>{
      const scene=stories[i+26];
      const intent="short"+Math.floor(i/6);
      questions.set(wordKey(q),{intent,cue:{id:scene.a}});
      responses.get(intent).set(wordKey(a),scene);
    });
  }
  function continuationFor(raw,prior) {
    if (!prior || raw.includes("🙄")) return;
    const beat=continuations.get(prior.intent)?.get(wordKey(raw));
    if (!beat || (/[?？؟]/.test(raw) && !["brew","unwrap"].includes(beat.scene.id))) return;
    return {...beat,cue:{id:beat.scene.b},started:prior.started,depth:prior.depth+1};
  }
  // Every story advances only on a new reply from the other participant.
  const scripts=`
be|Дагані мяне|Бягу за табой|Я хаваюся|Я цябе знайшоў|Мы пасварыліся|Давай памірымся|Я табе дарую|Зноў сябры|Падарунак для цябе|Што ўнутры|Маленькая зорачка|Загадай жаданне
bg|Хвани ме|Гоня те|Крия се|Намерих те|Скарахме се|Хайде да се сдобрим|Прощавам ти|Пак сме приятели|Подарък за теб|Какво има вътре|Малка звездичка|Намисли си желание
sk|Chyť ma|Naháňam ťa|Schovávam sa|Našiel som ťa|Pohádali sme sa|Zmierme sa|Odpúšťam ti|Zase kamaráti|Darček pre teba|Čo je vnútri|Malá hviezdička|Niečo si želaj
sl|Ujemi me|Lovim te|Skrivam se|Našel sem te|Sprla sva se|Pobotajva se|Odpustim ti|Spet prijatelja|Darilo zate|Kaj je notri|Majhna zvezdica|Nekaj si zaželi
hr|Uhvati me|Lovim te|Skrivam se|Našao sam te|Posvađali smo se|Pomirimo se|Opraštam ti|Opet prijatelji|Poklon za tebe|Što je unutra|Mala zvijezda|Zaželi želju
mk|Фати ме|Те бркам|Се кријам|Те најдов|Се скаравме|Ајде да се смириме|Ти простувам|Пак сме пријатели|Подарок за тебе|Што има внатре|Мала ѕвездичка|Замисли желба
lt|Pagauk mane|Vejuosi tave|Slepiuosi|Radau tave|Susipykome|Susitaikykime|Atleidžiu tau|Vėl draugai|Dovana tau|Kas viduje|Maža žvaigždutė|Sugalvok norą
lv|Noķer mani|Es tevi ķeru|Es slēpjos|Atradu tevi|Mēs sastrīdējāmies|Salabsim|Es tev piedodu|Atkal draugi|Dāvana tev|Kas tur iekšā|Maza zvaigznīte|Iedomājies vēlēšanos
et|Püüa mind kinni|Ajan sind taga|Peidan end|Leidsin su üles|Me läksime tülli|Lepime ära|Annan sulle andeks|Jälle sõbrad|Kingitus sulle|Mis seal sees on|Väike täheke|Soovi midagi
fi|Ota minut kiinni|Juoksen perässäsi|Olen piilossa|Löysin sinut|Me riitelimme|Tehdään sovinto|Annan sinulle anteeksi|Taas ystäviä|Lahja sinulle|Mitä sisällä on|Pieni tähti|Toivo jotain
no|Ta meg igjen|Jeg løper etter deg|Jeg gjemmer meg|Fant deg|Vi kranglet|La oss bli venner igjen|Jeg tilgir deg|Venner igjen|En gave til deg|Hva er inni|En liten stjerne|Ønsk deg noe
is|Náðu mér|Ég elti þig|Ég er í felum|Ég fann þig|Við rifumst|Sættumst|Ég fyrirgef þér|Vinir aftur|Gjöf handa þér|Hvað er inni í þessu|Lítil stjarna|Óskaðu þér einhvers
fo|Fanga meg|Eg renni aftan á tær|Eg fjali meg|Eg fann teg|Vit klandraðust|Lat okkum semjast|Eg fyrigevi tær|Vinir aftur|Ein gáva til tín|Hvat er í|Ein lítil stjørna|Ynsk tær okkurt
fy|Pak my|Ik rin dy efternei|Ik ferstopje my|Ik ha dy fûn|Wy hiene rûzje|Litte wy it goedmeitsje|Ik ferjou dy|Wer freonen|In kado foar dy|Wat sit deryn|In lyts stjerke|Doch in winsk
lb|Fänk mech|Ech lafen dir no|Ech verstoppe mech|Ech hunn dech fonnt|Mir hunn eis gestridden|Komm mir verdroen eis erëm|Ech verzeien dir|Erëm Frënn|E Kaddo fir dech|Wat ass dran|E klenge Stär|Wënsch dir eppes
yi|כאַפּ מיך|איך לויף נאָך דיר|איך באַהאַלט זיך|איך האָב דיך געפֿונען|מיר האָבן זיך געקריגט|לאָמיר זיך איבערבעטן|איך בין דיר מוחל|ווידער פֿרײַנד|אַ מתּנה פֿאַר דיר|וואָס איז אינעווייניק|אַ קליין שטערנדל|ווינטש זיך עפּעס
ga|Beir orm|Táim sa tóir ort|Táim i bhfolach|Fuair mé thú|Bhíomar ag argóint|Déanaimis síocháin|Maithim duit|Cairde arís|Bronntanas duit|Cad atá istigh ann|Réalta bheag|Déan guí
cy|Dal fi|Dw i'n rhedeg ar dy ôl di|Dw i'n cuddio|Ces i hyd i ti|Buon ni'n dadlau|Gad i ni gymodi|Dw i'n maddau i ti|Ffrindiau eto|Anrheg i ti|Beth sydd y tu mewn|Seren fach|Gwna ddymuniad
gd|Beir orm|Tha mi às do dhèidh|Tha mi am falach|Lorg mi thu|Bha sinn ag argamaid|Dèanamaid sìth|Tha mi a' toirt maitheanas dhut|Caraidean a-rithist|Tiodhlac dhut|Dè tha na bhroinn|Rionnag bheag|Dèan miann
ca|Atrapa'm|Et persegueixo|M'amago|T'he trobat|Ens vam barallar|Fem les paus|Et perdono|Amics de nou|Un regal per a tu|Què hi ha a dins|Una estrelleta|Demana un desig
gl|Atrápame|Vou detrás de ti|Estou agochado|Atopeite|Discutimos|Facemos as paces|Perdóote|Amigos outra vez|Un agasallo para ti|Que hai dentro|Unha estreliña|Pide un desexo
eu|Harrapa nazazu|Zure atzetik nabil|Ezkutatuta nago|Aurkitu zaitut|Haserretu egin gara|Egin ditzagun bakeak|Barkatzen dizut|Berriro lagun|Opari bat zuretzat|Zer dago barruan|Izartxo bat|Eskatu desio bat
mt|Aqbadni|Qed niġri warajk|Qed nistaħba|Sibtek|Iġġilidna|Ejja nagħmlu paċi|Naħfirlek|Ħbieb mill-ġdid|Rigal għalik|X'hemm ġewwa|Stilla żgħira|Agħmel xewqa
sq|Më kap|Po të ndjek|Po fshihem|Të gjeta|U zumë|Le të pajtohemi|Të fal|Përsëri miq|Një dhuratë për ty|Çfarë ka brenda|Një yll i vogël|Shpreh një dëshirë
hy|Բռնիր ինձ|Քեզ եմ հետապնդում|Թաքնվում եմ|Քեզ գտա|Մենք վիճեցինք|Եկ հաշտվենք|Ներում եմ քեզ|Նորից ընկերներ|Նվեր քեզ համար|Ինչ կա ներսում|Փոքրիկ աստղ|Երազանք պահիր
ka|დამიჭირე|მოგდევ|ვიმალები|გიპოვე|ვიჩხუბეთ|მოდი შევრიგდეთ|გპატიობ|ისევ მეგობრები|საჩუქარი შენთვის|რა არის შიგნით|პატარა ვარსკვლავი|სურვილი ჩაიფიქრე
az|Məni tut|Arxanca qaçıram|Gizlənirəm|Səni tapdım|Mübahisə etdik|Gəl barışaq|Səni bağışlayıram|Yenə dostuq|Sənin üçün hədiyyə|İçində nə var|Balaca ulduz|Arzu tut
kk|Мені ұстап ал|Артыңнан қуып келемін|Тығылып жатырмын|Сені таптым|Біз ұрысып қалдық|Кел татуласайық|Сені кешіремін|Қайта доспыз|Саған сыйлық|Ішінде не бар|Кішкентай жұлдыз|Тілек тіле
ky|Мени карма|Артыңдан кууп келем|Жашынып жатам|Сени таптым|Урушуп кеттик|Кел жарашалы|Сени кечирем|Кайра доспуз|Сага белек|Ичинде эмне бар|Кичинекей жылдыз|Тилек тиле
uz|Meni ushla|Ortingdan yuguryapman|Yashirinyapman|Seni topdim|Biz urishib qoldik|Kel yarashaylik|Seni kechiraman|Yana doʻstmiz|Senga sovgʻa|Ichida nima bor|Kichkina yulduz|Tilak tila
tg|Маро бигир|Аз пасат медавам|Пинҳон мешавам|Туро ёфтам|Мо ҷанҷол кардем|Биё оштӣ кунем|Туро мебахшам|Боз дӯстем|Туҳфа барои ту|Дарунаш чист|Ситораи хурд|Орзу кун
tk|Meni tut|Yzyňdan ylgaýaryn|Gizlenýärin|Seni tapdym|Biz dawalaşdyk|Gel ýaraşaly|Seni bagyşlaýaryn|Ýene dost bolduk|Saňa sowgat|Içinde näme bar|Kiçijik ýyldyz|Dileg et
mn|Намайг бариарай|Араас чинь хөөж байна|Би нуугдаж байна|Чамайг оллоо|Бид маргалдсан|Эвлэрье|Би чамайг уучиллаа|Дахиад найзууд|Чамд өгөх бэлэг|Дотор нь юу байгаа вэ|Бяцхан од|Хүслээ хэлээрэй
ne|मलाई समात|म तिमीलाई पछ्याउँदै छु|म लुक्दै छु|तिमीलाई भेट्टाएँ|हाम्रो झगडा भयो|मिलौँ न|मैले तिमीलाई माफ गरेँ|फेरि साथी|तिमीलाई उपहार|भित्र के छ|सानो तारा|इच्छा माग
si|මාව අල්ලන්න|මම ඔයා පස්සේ දුවනවා|මම හැංගෙනවා|ඔයාව හොයාගත්තා|අපි රණ්ඩු වුණා|අපි යාළු වෙමු|මම ඔයාට සමාව දෙනවා|ආයෙත් යාළුවෝ|ඔයාට තෑග්ගක්|ඇතුළේ මොනවද|පුංචි තරුවක්|ප්‍රාර්ථනාවක් කරන්න
or|ମୋତେ ଧର|ମୁଁ ତୁମ ପଛରେ ଦୌଡ଼ୁଛି|ମୁଁ ଲୁଚୁଛି|ତୁମକୁ ପାଇଲି|ଆମର ଝଗଡ଼ା ହେଲା|ଚାଲ ମିଶିଯିବା|ମୁଁ ତୁମକୁ କ୍ଷମା କରୁଛି|ପୁଣି ସାଙ୍ଗ|ତୁମ ପାଇଁ ଉପହାର|ଭିତରେ କଣ ଅଛି|ଛୋଟ ତାରାଟିଏ|କିଛି ଇଚ୍ଛା କର
as|মোক ধৰা|মই তোমাৰ পিছে পিছে দৌৰিছোঁ|মই লুকাই আছোঁ|তোমাক বিচাৰি পালোঁ|আমাৰ কাজিয়া হ'ল|ব'লা মিলি যাওঁ|মই তোমাক ক্ষমা কৰিলোঁ|আকৌ বন্ধু|তোমাৰ বাবে উপহাৰ|ভিতৰত কি আছে|এটা সৰু তৰা|এটা ইচ্ছা কৰা
sd|مون کي پڪڙ|مان تنهنجي پٺيان ڊوڙان پيو|مان لڪي رهيو آهيان|مون توکي ڳولي ورتو|اسان جهيڙو ڪيو|اچ ته صلح ڪريون|مون توکي معاف ڪيو|وري دوست|تنهنجي لاءِ تحفو|اندر ڇا آهي|هڪ ننڍو تارو|ڪا خواهش ڪر
my|ငါ့ကိုဖမ်းပါ|မင်းနောက်လိုက်နေတယ်|ငါပုန်းနေတယ်|မင်းကိုတွေ့ပြီ|ငါတို့ရန်ဖြစ်ခဲ့တယ်|ပြန်တည့်ကြရအောင်|မင်းကိုခွင့်လွှတ်တယ်|ပြန်ပြီးသူငယ်ချင်းတွေဖြစ်ပြီ|မင်းအတွက်လက်ဆောင်|အထဲမှာဘာရှိလဲ|ကြယ်လေးတစ်ပွင့်|ဆုတောင်းလိုက်ပါ
km|ចាប់ខ្ញុំមក|ខ្ញុំកំពុងរត់តាមអ្នក|ខ្ញុំកំពុងលាក់ខ្លួន|រកអ្នកឃើញហើយ|យើងបានឈ្លោះគ្នា|តោះផ្សះផ្សាគ្នា|ខ្ញុំអភ័យទោសឱ្យអ្នក|ជាមិត្តគ្នាវិញ|អំណោយសម្រាប់អ្នក|នៅខាងក្នុងមានអ្វី|ផ្កាយតូចមួយ|សូមប៉ងប្រាថ្នា
lo|ຈັບຂ້ອຍໃຫ້ໄດ້|ຂ້ອຍກຳລັງແລ່ນຕາມເຈົ້າ|ຂ້ອຍກຳລັງລີ້|ພົບເຈົ້າແລ້ວ|ພວກເຮົາຖຽງກັນ|ມາຄືນດີກັນ|ຂ້ອຍໃຫ້ອະໄພເຈົ້າ|ເປັນໝູ່ກັນອີກ|ຂອງຂວັນສຳລັບເຈົ້າ|ຂ້າງໃນມີຫຍັງ|ດາວດວງນ້ອຍ|ອະທິຖານເລີຍ
eo|Kaptu min|Mi postkuras vin|Mi kaŝas min|Mi trovis vin|Ni kverelis|Ni repaciĝu|Mi pardonas vin|Denove amikoj|Donaco por vi|Kio estas interne|Malgranda stelo|Deziru ion
af|Vang my|Ek jaag jou|Ek kruip weg|Ek het jou gekry|Ons het gestry|Kom ons maak vrede|Ek vergewe jou|Weer vriende|Geskenk vir jou|Wat is binne|Klein sterretjie|Maak 'n wens
zu|Ngibambe|Ngiyakujaha|Ngiyacasha|Ngikutholile|Saxabana|Asibuyisane|Ngiyakuxolela|Singabangani futhi|Isipho sakho|Kukhonani ngaphakathi|Inkanyezi encane|Yenza isifiso
xh|Ndibambe|Ndiyakuleqa|Ndizifihlile|Ndikufumene|Saxabana|Masixolelane|Ndiyakuxolela|Singabahlobo kwakhona|Isipho sakho|Yintoni engaphakathi|Inkwenkwezi encinci|Yenza umnqweno
yo|Mú mi|Mò ń lé ọ|Mò ń fara pamọ́|Mo ti rí ọ|A jiyàn|Jẹ́ ká parí ìjà|Mo dárí jì ọ́|Ọ̀rẹ́ lẹ́ẹ̀kan sí i|Ẹ̀bùn fún ọ|Kí ló wà nínú rẹ̀|Ìràwọ̀ kékeré|Sọ ohun tí o fẹ́
ig|Jide m|Ana m achụ gị|Ana m ezo|Ahụla m gị|Anyị sere okwu|Ka anyị mee udo|Agbagharala m gị|Ndị enyi ọzọ|Onyinye maka gị|Gịnị dị n'ime ya|Obere kpakpando|Rịọ ihe ị chọrọ
ha|Kama ni|Ina binka da gudu|Ina ɓoye|Na same ka|Mun yi faɗa|Mu sasanta|Na yafe maka|Mun sake zama abokai|Kyauta a gare ka|Me ke ciki|Ƙaramin tauraro|Ka yi fata
am|ያዘኝ|እያሳደድኩህ ነው|ተደብቄያለሁ|አገኘሁህ|ተጣላን|እንታረቅ|ይቅር ብዬሃለሁ|እንደገና ጓደኛሞች|ለአንተ ስጦታ|ውስጡ ምን አለ|ትንሽ ኮከብ|ምኞትህን ተመኝ
so|I qabo|Waan ku eryanayaa|Waan dhuumanayaa|Waan ku helay|Waan murannay|Aan heshiinno|Waan ku cafiyey|Mar kale saaxiibbo|Hadiyad kuu ah|Maxaa ku jira|Xiddig yar|Wax rajee
mg|Sambory aho|Manenjika anao aho|Miafina aho|Hitako ianao|Nifamaly isika|Andao hihavana|Mamela anao aho|Mpinamana indray|Fanomezana ho anao|Inona no ao anatiny|Kintana kely|Manaova firariantsoa
rw|Mfata|Ndagukurikira|Ndihishe|Nakubonye|Twaratonganye|Twiyunge|Ndakubabariye|Twongeye kuba inshuti|Impano yawe|Harimo iki|Akanyenyeri gato|Ifuze ikintu
sn|Ndibate|Ndiri kukudzingirira|Ndakahwanda|Ndakuwana|Takapopotedzana|Ngatiyananei|Ndakuregerera|Tave shamwari zvakare|Chipo chako|Chii chiri mukati|Nyeredzi diki|Shuvira chimwe chinhu
ht|Kenbe m|M ap kouri dèyè w|M ap kache|M jwenn ou|Nou te fè kont|Ann fè lapè|M padone w|Zanmi ankò|Yon kado pou ou|Kisa ki anndan an|Yon ti zetwal|Fè yon swè
mi|Hopukina ahau|Kei te whai ahau i a koe|Kei te huna ahau|Kua kitea koe e au|I tautohe tāua|Kia houhia te rongo|Ka murua e au tō hē|He hoa anō tāua|He koha māu|He aha kei roto|He whetū iti|Hiahia ki tētahi mea
haw|E hopu mai iaʻu|Ke alualu nei au iā ʻoe|Ke peʻe nei au|Ua loaʻa ʻoe iaʻu|Ua hoʻopaʻapaʻa kāua|E kuʻikahi kāua|Ke kala aku nei au iā ʻoe|He mau hoa hou kāua|He makana nāu|He aha ko loko|He hōkū liʻiliʻi|E noi i kou makemake
sm|Puʻe aʻu|O loo ou tuliina oe|O loo ou lafi|Ua ou maua oe|Sa ta misa|Ta toe lelei|Ua ou faamagaloina oe|Ua ta toe uō|Se meaalofa mo oe|O le ā le mea o loo i totonu|Se fetu laʻitiiti|Fai se manaʻoga
jv|Cekelen aku|Aku ngoyak kowe|Aku ndhelik|Ketemu kowe|Awake dhewe padu|Ayo padha rukun|Aku ngapura kowe|Kekancan maneh|Hadiah kanggo kowe|Apa isine|Lintang cilik|Nyuwuna sing kok karepake
su|Téwak abdi|Abdi ngudag anjeun|Abdi nyumput|Kapanggih anjeun|Urang paséa|Hayu urang akur deui|Abdi ngahampura anjeun|Babaturan deui|Kado kanggo anjeun|Naon eusina|Béntang leutik|Pék ménta kahayang
ceb|Dakpa ko|Gigukod tika|Nagtago ko|Nakit-an tika|Naglalis ta|Mag-uli ta|Gipasaylo tika|Amigo na pud ta|Regalo para nimo|Unsay naa sa sulod|Gamay nga bituon|Pangandoy og usa ka butang
ku|Min bigire|Ez li dû te direvim|Ez xwe vedişêrim|Min tu dîtî|Me nîqaş kir|Em li hev bên|Ez te dibexşînim|Dîsa heval|Diyariyek ji te re|Di hundir de çi heye|Stêrkeke biçûk|Daxwazekê bike
uk|Наздожени мене|Біжу за тобою|Я ховаюсь|Я тебе знайшов|Ми посварилися|Давай помиримося|Я тобі пробачаю|Знову друзі|Маю для тебе подарунок|Що всередині|Маленька зірочка|Загадай бажання
en|Catch me|I'm chasing you|I'm hiding|Found you|We argued|Let's make peace|I forgive you|Friends again|A gift for you|What's inside|A little star|Make a wish
es|Atrápame|Voy a por ti|Me estoy escondiendo|Te encontré|Nos peleamos|Hagamos las paces|Te perdono|Amigos otra vez|Un regalo para ti|Qué hay dentro|Una estrellita|Pide un deseo
de|Fang mich|Ich jage dich|Ich verstecke mich|Hab dich gefunden|Wir haben gestritten|Vertragen wir uns wieder|Ich verzeihe dir|Wieder Freunde|Ein Geschenk für dich|Was ist drin|Ein kleiner Stern|Wünsch dir was
fr|Attrape-moi|Je te cours après|Je me cache|Je t'ai trouvé|On s'est disputés|Faisons la paix|Je te pardonne|De nouveau amis|Un cadeau pour toi|Qu'est-ce qu'il y a dedans|Une petite étoile|Fais un vœu
pt|Me pega|Estou correndo atrás de você|Estou me escondendo|Te achei|A gente brigou|Vamos fazer as pazes|Eu te perdoo|Amigos de novo|Um presente para você|O que tem dentro|Uma estrelinha|Faça um pedido
it|Prendimi|Ti sto inseguendo|Mi nascondo|Ti ho trovato|Abbiamo litigato|Facciamo pace|Ti perdono|Di nuovo amici|Un regalo per te|Cosa c'è dentro|Una stellina|Esprimi un desiderio
pl|Złap mnie|Gonię cię|Chowam się|Mam cię|Pokłóciliśmy się|Pogódźmy się|Wybaczam ci|Znów przyjaciele|Prezent dla ciebie|Co jest w środku|Mała gwiazdka|Pomyśl życzenie
zh|来抓我呀|我在追你|我躲起来了|找到你了|我们吵架了|我们和好吧|我原谅你了|又是好朋友了|送你一个礼物|里面是什么|一颗小星星|许个愿吧
ja|捕まえてみて|追いかけてるよ|隠れてるよ|見つけたよ|ケンカしちゃったね|仲直りしよう|許すよ|また友達だね|君にプレゼント|中身は何|小さな星|願い事をして
ko|나 잡아 봐|쫓아가고 있어|나 숨었어|찾았다|우리 싸웠잖아|우리 화해하자|용서할게|다시 친구야|널 위한 선물이야|안에 뭐가 있어|작은 별 하나|소원을 빌어 봐
hi|मुझे पकड़ो|मैं तुम्हारे पीछे दौड़ रहा हूँ|मैं छिप रहा हूँ|तुम्हें ढूँढ लिया|हमारा झगड़ा हुआ|चलो सुलह करें|मैंने तुम्हें माफ़ किया|फिर से दोस्त|तुम्हारे लिए एक तोहफ़ा|अंदर क्या है|एक छोटा सा तारा|कोई मुराद माँगो
ar|امسكني|أنا أركض خلفك|أنا أختبئ|وجدتك|تشاجرنا|لنتصالح|سامحتك|أصدقاء من جديد|هدية لك|ماذا بداخلها|نجمة صغيرة|تمن أمنية
he|תפוס אותי|אני רץ אחריך|אני מתחבא|מצאתי אותך|רבנו|בוא נשלים|אני סולח לך|שוב חברים|מתנה בשבילך|מה יש בפנים|כוכב קטן|תבקש משאלה
fa|منو بگیر|دارم دنبالت می‌دوم|دارم قایم می‌شم|پیدات کردم|دعوامون شد|بیا آشتی کنیم|بخشیدمت|دوباره دوستیم|یه هدیه برات دارم|توش چیه|یه ستاره کوچولو|یه آرزو کن
ur|مجھے پکڑو|میں تمہارے پیچھے بھاگ رہا ہوں|میں چھپ رہا ہوں|تمہیں ڈھونڈ لیا|ہماری لڑائی ہو گئی|چلو صلح کر لیں|میں نے تمہیں معاف کیا|پھر سے دوست|تمہارے لیے ایک تحفہ|اندر کیا ہے|ایک ننھا سا ستارہ|کوئی خواہش مانگو
tr|Yakala beni|Peşinden koşuyorum|Saklanıyorum|Seni buldum|Tartıştık|Hadi barışalım|Seni affettim|Yine arkadaşız|Sana bir hediye|İçinde ne var|Küçük bir yıldız|Bir dilek tut
id|Tangkap aku|Aku mengejarmu|Aku bersembunyi|Ketemu kamu|Kita bertengkar|Yuk baikan|Aku memaafkanmu|Berteman lagi|Hadiah untukmu|Apa isinya|Bintang kecil|Ucapkan permintaan
vi|Bắt mình đi|Mình đang đuổi theo bạn|Mình đang trốn|Tìm thấy bạn rồi|Chúng mình cãi nhau|Làm hòa nhé|Mình tha thứ cho bạn|Lại là bạn bè|Quà cho bạn đây|Bên trong có gì|Một ngôi sao nhỏ|Ước một điều đi
ru|Догони меня|Бегу за тобой|Я прячусь|Нашёл тебя|Мы поссорились|Давай помиримся|Я тебя прощаю|Снова друзья|Подарок для тебя|Что внутри|Маленькая звёздочка|Загадай желание
bn|আমাকে ধরো|আমি তোমার পিছু ছুটছি|আমি লুকোচ্ছি|তোমাকে পেয়ে গেছি|আমাদের ঝগড়া হয়েছে|চলো মিটমাট করি|তোমাকে ক্ষমা করলাম|আবার বন্ধু|তোমার জন্য একটা উপহার|ভেতরে কী আছে|একটা ছোট্ট তারা|মনে মনে কিছু চাও
nl|Pak me dan|Ik ren achter je aan|Ik verstop me|Ik heb je gevonden|We hadden ruzie|Laten we het goedmaken|Ik vergeef je|Weer vrienden|Een cadeautje voor jou|Wat zit erin|Een klein sterretje|Doe een wens
sv|Fånga mig|Jag jagar dig|Jag gömmer mig|Jag hittade dig|Vi bråkade|Ska vi bli sams|Jag förlåter dig|Vänner igen|En present till dig|Vad är det i|En liten stjärna|Önska dig något
cs|Chyť mě|Honím tě|Schovávám se|Mám tě|Pohádali jsme se|Usmiřme se|Odpouštím ti|Zase kamarádi|Dárek pro tebe|Co je uvnitř|Malá hvězdička|Něco si přej
el|Πιάσε με|Σε κυνηγάω|Κρύβομαι|Σε βρήκα|Μαλώσαμε|Ας τα βρούμε|Σε συγχωρώ|Πάλι φίλοι|Ένα δώρο για σένα|Τι έχει μέσα|Ένα μικρό αστέρι|Κάνε μια ευχή
th|จับฉันให้ได้สิ|กำลังวิ่งไล่เธออยู่|ฉันซ่อนอยู่|เจอเธอแล้ว|เราทะเลาะกัน|เราดีกันนะ|ฉันให้อภัยเธอ|เป็นเพื่อนกันอีกครั้ง|ของขวัญให้เธอ|ข้างในมีอะไร|ดาวดวงเล็ก|อธิษฐานสิ
sw|Nikamate|Ninakukimbiza|Nimejificha|Nimekupata|Tuligombana|Tupatane|Nimekusamehe|Marafiki tena|Zawadi kwa ajili yako|Kuna nini ndani|Nyota ndogo|Tamani kitu
ro|Prinde-mă|Alerg după tine|Mă ascund|Te-am găsit|Ne-am certat|Hai să ne împăcăm|Te iert|Iar prieteni|Un cadou pentru tine|Ce e înăuntru|O steluță|Pune-ți o dorință
hu|Kapj el|Kergetlek|Elbújok|Megtaláltalak|Összevesztünk|Béküljünk ki|Megbocsátok|Megint barátok|Ajándék neked|Mi van benne|Egy kis csillag|Kívánj valamit
da|Fang mig|Jeg løber efter dig|Jeg gemmer mig|Jeg fandt dig|Vi skændtes|Lad os blive gode venner igen|Jeg tilgiver dig|Venner igen|En gave til dig|Hvad er der indeni|En lille stjerne|Ønsk dig noget
pa|ਮੈਨੂੰ ਫੜ|ਮੈਂ ਤੇਰੇ ਪਿੱਛੇ ਦੌੜ ਰਿਹਾ ਹਾਂ|ਮੈਂ ਲੁਕ ਰਿਹਾ ਹਾਂ|ਤੈਨੂੰ ਲੱਭ ਲਿਆ|ਸਾਡੀ ਲੜਾਈ ਹੋ ਗਈ|ਚਲ ਸੁਲ੍ਹਾ ਕਰੀਏ|ਮੈਂ ਤੈਨੂੰ ਮਾਫ਼ ਕੀਤਾ|ਫਿਰ ਤੋਂ ਦੋਸਤ|ਤੇਰੇ ਲਈ ਇੱਕ ਤੋਹਫ਼ਾ|ਅੰਦਰ ਕੀ ਹੈ|ਇੱਕ ਨਿੱਕਾ ਤਾਰਾ|ਕੋਈ ਮੁਰਾਦ ਮੰਗ
mr|मला पकड|मी तुझ्या मागे धावतोय|मी लपतोय|तुला शोधलं|आपलं भांडण झालं|चल समेट करूया|मी तुला माफ केलं|पुन्हा मित्र|तुझ्यासाठी एक भेट|आत काय आहे|एक छोटासा तारा|मनात इच्छा धर
te|నన్ను పట్టుకో|నీ వెనక పరిగెడుతున్నా|నేను దాక్కుంటున్నా|నిన్ను కనిపెట్టా|మనం గొడవపడ్డాం|రాజీ పడదాం|నిన్ను క్షమించా|మళ్లీ స్నేహితులం|నీకో బహుమతి|లోపల ఏముంది|ఓ చిన్న నక్షత్రం|ఒక కోరిక కోరుకో
ta|என்னைப் பிடி|உன்னைத் துரத்துகிறேன்|நான் ஒளிந்திருக்கிறேன்|உன்னைக் கண்டுபிடித்தேன்|நாம் சண்டை போட்டோம்|சமாதானம் ஆகலாம்|உன்னை மன்னித்தேன்|மீண்டும் நண்பர்கள்|உனக்காக ஒரு பரிசு|உள்ளே என்ன இருக்கு|ஒரு குட்டி நட்சத்திரம்|ஒரு ஆசையை நினைத்துக்கொள்
gu|મને પકડ|હું તારી પાછળ દોડું છું|હું સંતાઈ રહ્યો છું|તને શોધી લીધો|આપણો ઝઘડો થયો|ચાલ સમાધાન કરીએ|મેં તને માફ કર્યો|ફરી મિત્રો|તારા માટે એક ભેટ|અંદર શું છે|એક નાનકડો તારો|એક ઇચ્છા કર
kn|ನನ್ನನ್ನು ಹಿಡಿ|ನಿನ್ನ ಹಿಂದೆ ಓಡುತ್ತಿದ್ದೇನೆ|ನಾನು ಅಡಗುತ್ತಿದ್ದೇನೆ|ನಿನ್ನನ್ನು ಹುಡುಕಿದೆ|ನಾವು ಜಗಳವಾಡಿದೆವು|ರಾಜಿಯಾಗೋಣ|ನಿನ್ನನ್ನು ಕ್ಷಮಿಸಿದೆ|ಮತ್ತೆ ಸ್ನೇಹಿತರು|ನಿನಗೊಂದು ಉಡುಗೊರೆ|ಒಳಗೆ ಏನಿದೆ|ಒಂದು ಪುಟ್ಟ ನಕ್ಷತ್ರ|ಒಂದು ಆಸೆ ಕೇಳಿಕೋ
ml|എന്നെ പിടിക്കൂ|നിന്റെ പിന്നാലെ ഓടുന്നു|ഞാൻ ഒളിക്കുകയാണ്|നിന്നെ കണ്ടുപിടിച്ചു|നമ്മൾ വഴക്കിട്ടു|നമുക്ക് പിണക്കം മാറ്റാം|ഞാൻ നിന്നോട് ക്ഷമിച്ചു|വീണ്ടും കൂട്ടുകാർ|നിനക്കൊരു സമ്മാനം|അകത്ത് എന്താണ്|ഒരു കുഞ്ഞു നക്ഷത്രം|ഒരു ആഗ്രഹം മനസ്സിൽ വിചാരിക്കൂ
ms|Tangkap saya|Saya mengejar awak|Saya sedang bersembunyi|Dah jumpa awak|Kita bergaduh|Mari berbaik semula|Saya maafkan awak|Kita kawan semula|Hadiah untuk awak|Apa di dalamnya|Sebiji bintang kecil|Buat satu permintaan
tl|Hulihin mo ako|Hinahabol kita|Nagtatago ako|Nahanap kita|Nag-away tayo|Magbati na tayo|Pinapatawad kita|Magkaibigan ulit|Regalo para sa iyo|Ano ang laman|Isang munting bituin|Humiling ka
ps|ما ونیسه|زه درپسې منډې وهم|زه پټېږم|پیدا مې کړې|موږ شخړه وکړه|راځه روغه وکړو|ما وبخښلې|بیا ملګري شوو|ستا لپاره ډالۍ|دننه څه دي|یو کوچنی ستوری|یوه هیله وکړه
`.trim().split("\n").map(row=>row.split("|"));
  const chapters=[
    [["chase","run","run","star","Навздогін","Catch me"],["hideout","run","find","magic","Хованки","Hide"],["found","find","wave","sun","Знайшлися","Found you"]],
    [["truce","angry","hmm","star","Крок назустріч","A first step"],["forgive","hmm","thanks","heart","Пробачення","Forgiveness"],["friends","thanks","wave","sun","Знову друзі","Friends again"]],
    [["unwrap","box","hmm","box","Що всередині?","What's inside?"],["starlight","hmm","magic","star","Зірочка","A little star"],["wish","magic","wow","magic","Бажання","Make a wish"]]
  ];
  const journeys=chapters.flatMap((parts,i)=>parts.map(([id,a,b,prop,uk,en],j)=>{
    const scene={id,a,b,prop,uk,en,part:j+1};
    storyById.set(id,scene);
    return scene;
  }));
  function scriptFor(code) {
    const row=scripts.find(r=>r[0]===code);
    return chapters.map((_,i)=>row.slice(1+i*4,5+i*4));
  }
  for (const [code] of scripts) {
    scriptFor(code).forEach(([start,...rest],i)=>{
      const first=chapters[i][0];
      openingFor(start,first[0],first[1]);
      rest.forEach((word,j)=>{
        const id=chapters[i][j][0];
        follow(id,word,id,chapters[i][j+1]?.[0]);
      });
    });
  }
  for (const [id,...forms] of [
    ["chase","Біжу","Наздожену","Already chasing"],
    ["hideout","Я ховаюся","Ховаюся","I am hiding"],
    ["found","Знайшов","Знайшла","Я тебе знайшла","Знайшов тебе","Знайшла тебе","I found you"],
    ["truce","Миримось","Давай миритись","Давай помиримось","Let's make up"],
    ["forgive","Пробачаю","Я пробачаю","Прощаю тебе"],
    ["friends","Знов друзі","Ми знову друзі"],
    ["unwrap","А що там","Що там","What's in it"],
    ["starlight","Зірочка","Зірка","A star"],
    ["wish","Загадуй бажання","Загадай щось"]
  ]) {
    const chapter=chapters.find(parts=>parts.some(p=>p[0]===id));
    const next=chapter[chapter.findIndex(p=>p[0]===id)+1]?.[0];
    for (const phrase of forms) follow(id,phrase,id,next);
  }
  openingFor("Наздожени","chase","run");
  openingFor("Ми посварились","truce","angry");
  openingFor("Подарунок для тебе","unwrap","box");

  const feelings=new Map();
  const emotionWords=`
uk|радість|смуток|злість|нудьга|захват|страх|здивування|полегшення|самотність|гордість|збентеження|натхнення
en|happy|sadness|anger|boredom|excited|scared|surprised|relieved|lonely|proud|embarrassed|inspired
es|felicidad|tristeza|enojo|aburrimiento|entusiasmo|miedo|asombro|alivio|soledad|orgullo|vergüenza|inspiración
de|Freude|Traurigkeit|Wut|Langeweile|Begeisterung|Angst|Erstaunen|Erleichterung|Einsamkeit|Stolz|Verlegenheit|Inspiration
fr|joie|tristesse|colère|ennui|enthousiasme|peur|étonnement|soulagement|solitude|fierté|gêne|inspiration
pt|felicidade|tristeza|raiva|tédio|empolgação|medo|espanto|alívio|solidão|orgulho|vergonha|inspiração
it|felicità|tristezza|rabbia|noia|entusiasmo|paura|stupore|sollievo|solitudine|orgoglio|imbarazzo|ispirazione
pl|radość|smutek|złość|nuda|ekscytacja|strach|zdziwienie|ulga|samotność|duma|zakłopotanie|inspiracja
zh|开心|伤心|愤怒|好无聊|兴奋|害怕|惊讶|松了口气|孤独|自豪|尴尬|灵感
ja|喜び|悲しみ|怒り|退屈だな|わくわく|恐怖|びっくり|安心|寂しい|誇らしい|照れくさい|ひらめき
ko|행복|슬픔|분노|지루함|설렘|두려움|놀람|안도감|외로움|자부심|부끄러움|영감
hi|खुशी|उदासी|गुस्सा|ऊब|उत्साह|डर|हैरानी|राहत|अकेलापन|गर्व|शर्मिंदगी|प्रेरणा
ar|فرح|حزن|غضب|ملل|حماس|خوف|دهشة|ارتياح|وحدة|فخر|إحراج|إلهام
he|שמחה|עצב|כעס|שעמום|התרגשות|פחד|תדהמה|הקלה|בדידות|גאווה|מבוכה|השראה
fa|شادی|غم|خشم|بی‌حوصلگی|هیجان|ترس|تعجب|آسودگی|تنهایی|افتخار|خجالت|الهام
ur|خوشی|اداسی|غصہ|بوریت|جوش|خوف|حیرت|سکون|تنہائی|فخر|شرمندگی|الہام
tr|mutluluk|üzüntü|öfke|can sıkıntısı|heyecan|korku|şaşkınlık|rahatlama|yalnızlık|gurur|utanç|ilham
id|bahagia|kesedihan|amarah|kebosanan|antusias|takut|terkejut|lega|kesepian|bangga|malu|terinspirasi
vi|hạnh phúc|buồn bã|tức giận|chán nản|háo hức|sợ hãi|ngạc nhiên|nhẹ nhõm|cô đơn|tự hào|xấu hổ|cảm hứng
ru|радость|грусть|злость|скука|восторг|страх|удивление|облегчение|одиночество|гордость|смущение|вдохновение
bn|আনন্দ|দুঃখ|রাগ|একঘেয়েমি|উত্তেজনা|ভয়|বিস্ময়|স্বস্তি|একাকিত্ব|গর্ব|লজ্জা|অনুপ্রেরণা
nl|blijdschap|verdriet|woede|verveling|enthousiasme|angst|verbazing|opluchting|eenzaamheid|trots|schaamte|inspiratie
sv|glädje|sorg|ilska|tristess|upprymdhet|rädsla|förvåning|lättnad|ensamhet|stolthet|förlägenhet|inspiration
cs|radost|smutek|vztek|nuda|nadšení|strach|údiv|úleva|samota|hrdost|rozpaky|inspirace
el|χαρά|λύπη|θυμός|βαρεμάρα|ενθουσιασμός|φόβος|έκπληκτος|ανακούφιση|μοναξιά|περηφάνια|αμηχανία|έμπνευση
th|ความสุข|ความเศร้า|ความโกรธ|ความเบื่อ|ตื่นเต้น|ความกลัว|ประหลาดใจ|โล่งใจ|ความเหงา|ภูมิใจ|อับอาย|แรงบันดาลใจ
sw|furaha|huzuni|hasira|nimeboeka|msisimko|hofu|nimeshangaa|nafuu|upweke|fahari|aibu|msukumo
ro|bucurie|tristețe|furie|plictiseală|entuziasm|frică|uimire|ușurare|singurătate|mândrie|jenă|inspirație
hu|öröm|szomorúság|harag|unalom|izgatottság|félelem|meglepettség|megkönnyebbülés|magány|büszkeség|zavarban|ihlet
da|glæde|tristhed|vrede|kedsomhed|begejstring|frygt|forundring|lettelse|ensomhed|stolthed|forlegenhed|inspiration
pa|ਖੁਸ਼ੀ|ਉਦਾਸੀ|ਗੁੱਸਾ|ਬੋਰੀਅਤ|ਉਤਸ਼ਾਹ|ਡਰ|ਹੈਰਾਨੀ|ਰਾਹਤ|ਇਕੱਲਾਪਣ|ਮਾਣ|ਸ਼ਰਮਿੰਦਗੀ|ਪ੍ਰੇਰਣਾ
mr|आनंद|दुःख|राग|कंटाळा|उत्साह|भीती|आश्चर्य|दिलासा|एकटेपणा|अभिमान|संकोच|प्रेरणा
te|సంతోషం|విచారం|కోపం|విసుగు|ఉత్సాహం|భయం|ఆశ్చర్యం|ఉపశమనం|ఒంటరితనం|గర్వం|సిగ్గు|ప్రేరణ
ta|மகிழ்ச்சி|சோகம்|கோபம்|சலிப்பு|உற்சாகம்|பயம்|ஆச்சரியம்|நிம்மதி|தனிமை|பெருமை|சங்கடம்|உத்வேகம்
gu|ખુશી|ઉદાસી|ગુસ્સો|કંટાળો|ઉત્સાહ|ડર|આશ્ચર્ય|રાહત|એકલતા|ગર્વ|શરમ|પ્રેરણા
kn|ಸಂತೋಷ|ದುಃಖ|ಕೋಪ|ಬೇಸರ|ಉತ್ಸಾಹ|ಭಯ|ಆಶ್ಚರ್ಯ|ನೆಮ್ಮದಿ|ಒಂಟಿತನ|ಹೆಮ್ಮೆ|ಮುಜುಗರ|ಸ್ಫೂರ್ತಿ
ml|സന്തോഷം|സങ്കടം|കോപം|മടുപ്പ്|ആവേശം|ഭയം|അത്ഭുതം|ആശ്വാസം|ഏകാന്തത|അഭിമാനം|ചമ്മൽ|പ്രചോദനം
ms|gembira|kesedihan|kemarahan|kebosanan|teruja|takut|terkejut|lega|kesunyian|bangga|malu|terinspirasi
tl|saya|lungkot|pagkagalit|pagkainip|sabik|takot|gulat|ginhawa|pangungulila|pagmamalaki|nahihiya|inspirasyon
ps|خوښي|خپګان|غوسه|ستړیا|لېوالتیا|وېره|حیران|ډاډ|یوازیتوب|ویاړ|شرم|الهام
`.trim().split("\n").map(row=>row.split("|"));
  const emotionIds=[0,60,80,93,2,71,40,51,62,22,47,5];
  for (const m of moods) for (const w of [m.uk,m.en]) feelings.set(wordKey(w),m);
  for (const [, ...words] of emotionWords)
    words.forEach((w,i)=>feelings.set(wordKey(w),moods[emotionIds[i]]));
  for (const [code,forms] of [
    [0,"я щаслива|я щасливий|щаслива|щасливий|мені радісно|i'm happy|so happy"],
    [2,"я в захваті|неймовірно круто|я вражена|я вражений|thrilled"],
    [5,"я натхненний|я натхненна|я надихнувся|я надихнулася|feeling inspired"],
    [22,"я пишаюся собою|пишаюсь собою|proud of myself"],
    [47,"мені ніяково|незручно вийшло|i'm embarrassed"],
    [51,"нарешті видихнула|нарешті видихнув|мені полегшало|what a relief"],
    [60,"сумненько|засмутилася|засмутився|я засмучена|я засмучений|feeling down"],
    [62,"мені самотньо|так самотньо|я почуваюсь самотньо|i feel lonely"],
    [71,"мені лячно|страшнувато|мені страшно|i'm scared"],
    [80,"злюся|я злюсь|я злюся|i'm angry"],
    [93,"мені нудно|сумую від нудьги|i'm bored"]
  ]) for (const w of forms.split("|")) feelings.set(wordKey(w),moods[code]);
  function emotionalWord(raw) {
    if (/[?؟？🙄]/u.test(raw)) return;
    const mood=feelings.get(wordKey(raw));
    if (mood) return {cue:{id:mood.b},mood,intent:[6,7].includes(mood.family)?"worried":undefined};
  }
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
  const followChat=window.OrysaConversation({wordKey,languages});
  function understand(raw,prior,side,now) {
    if (window.OrysaDialogue9?.pauseForHealth(raw)) return {};
    const turn=scripted(raw,prior,side,now);
    if (mode!=="all" || box.dataset.hidden==="1" || raw.length>300) return turn;
    return followChat(raw,prior,side,now,turn);
  }
  function scripted(raw, prior, side, now) {
    if (mode === "off") return {};
    const line = normalize(raw.replace(/☕/gu," кава ").replace(/⚽/gu," футбол ")
      .replace(/🤗/gu," обіймаю ").replace(/👍/gu," так "));
    if (!line || line.length>240 || /[«»“”"]/.test(raw)) return {};
    const has = alternatives => alternatives.split("|").some(s=>(" "+line+" ").includes(" "+s+" "));
    if (has("помер|померла|померли|загинув|загинула|смерть|похорон|лікарні|співчуваю|умер|умерла|died|passed away|funeral|zmarł|zmarła|жалоба|відчепись|припини|стоп|stop")) return {};
    if (mode==="all" && !responses.has(prior?.intent) && ["не можу заснути","я не можу заснути","не могу уснуть","i can t sleep","nie mogę zasnąć"].includes(line)) {
      return {cue:{id:"night"},intent:"tired"};
    }
    if (mode==="all") {
      const context = prior && prior.side!==side && now>=prior.time && now-prior.time<60000 &&
        now-prior.started<90000 && prior.depth<3 ? prior : null;
      const common=world.reply(raw,context) || continuationFor(raw,context) || shortReply(raw,context) ||
        world.begin(raw) ||
        (!raw.includes("🙄") && startsByWord.get(wordKey(raw))) || everyday(raw,context) || emotionalWord(raw);
      if (common) {
        const tone=common.mood || common.scene?.mood;
        if (!tone) return common;
        const shade=world.shade(tone,world.intensity(raw.trim()));
        return common.scene ? {...common,scene:{...common.scene,mood:shade}} : {...common,mood:shade};
      }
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
  const world=window.OrysaLivingWorld({wordKey,moods,motion,uk,closed:()=>closed});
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
  installHabits(habits);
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
      if (level===3) {
        world.perform(actor,(seed+style*5+index)%world.steps.length,(seed+count+index)%world.gestures);
        return;
      }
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
  // Traverse the shared gutter only after the second automatic token has landed.
  // Move the buttons themselves so their hit targets always follow the artwork.
  function directTravel(one,two,scene,route) {
    const actors=[one,two], animations=[], stamp=activity;
    const preview=one.closest(".lw-stage");
    // Hundreds of preview options can be stepped through with the keyboard.
    // Reuse no listeners when a preview is replaced.
    if (preview) preview.dispatchEvent(new Event("lw-preview-stop"));
    const kind=scene.action || (["chase","race","assist","kickoff","pass"].includes(scene.id) ? "chase" :
      ["hideout","found"].includes(scene.id) ? scene.id :
      ["score","victory","proud","shareWin"].includes(scene.id) ? "cheer" :
      ["brew","serve","steam","savour"].includes(scene.id) ? "serve" :
      ["friends","forgive","peace","reunion","acceptHug","echo","comfort"].includes(scene.id) ? "meet" :
      scene.mood?.family>=6 || ["truce","listen","rest","steady","roughDay","blanket"].includes(scene.id) ? "comfort" : "greet");
    function ready() {
      return activity===stamp && enabled() && mode==="all" && !navigator.connection?.saveData &&
        actors.every(n=>n.isConnected) && (preview ? preview.closest("dialog")?.open :
          !quiet() && performance.now()>=typingUntil);
    }
    if (!ready()) return ()=>{};
    let startTimer, endTimer;
    function stop() {
      clearTimeout(startTimer);
      clearTimeout(endTimer);
      for (const a of animations) a.cancel();
      for (const n of actors) delete n.dataset.travel;
      window.removeEventListener("resize",stop);
      document.removeEventListener("visibilitychange",stop);
      editor.removeEventListener("input",stop);
      motion.removeEventListener("change",stop);
      preview?.removeEventListener("lw-preview-stop",stop);
    }
    window.addEventListener("resize",stop);
    document.addEventListener("visibilitychange",stop);
    editor.addEventListener("input",stop);
    motion.addEventListener("change",stop);
    preview?.addEventListener("lw-preview-stop",stop);
    // A late animation frame can leave the return pass in the air at
    // 3.5 s. Let it land before walking, within the original actor lifetime.
    let retries=0;
    startTimer=setTimeout(function approach(){
      if (!ready()) return stop();
      if (one.querySelector(".lw-token")?.getAnimations().some(a=>a.playState==="running")) {
        if (++retries>8) return stop();
        startTimer=setTimeout(approach,50);
        return;
      }
      const rects=actors.map(n=>n.getBoundingClientRect());
      const [a,b]=rects;
      if (rects.some(r=>!r.width || !r.height || r.bottom<=0 || r.top>=innerHeight)) return stop();
      const start=Math.max(0,route?.start??0), end=Math.min(innerWidth,route?.end??0);
      const clear=end-start>=48 && b.top-a.top>=42 &&
        rects.every(r=>r.left>=start-.5 && r.right<=end+.5);
      const gap=b.top-a.top, dx=b.left-a.left;
      // In a narrow lane the two actors approach in single file. Only pass
      // one another if both full-width targets fit side by side.
      const pass=clear && Math.abs(dx)>=Math.max(a.width,b.width)-.5;
      const span=clear ? Math.min(gap,128) : 0;
      const room=Math.max(0,span-40);
      for (const [i,n] of actors.entries()) {
        const r=rects[i], dir=i?-1:1;
        const x=dir*dx, lead=(kind==="chase" || kind==="serve") && !i;
        let across=pass ? span*.48 : room*.45;
        let inward=pass ? 0 : x*.22;
        if (kind==="chase" && pass) across=span;
        if (kind==="meet" && pass) inward=x*.08;
        if (kind==="comfort") across*=i?1.2:.25;
        if (kind==="serve") across*=i?1.35:.35;
        if (kind==="cheer") across*=.55;
        if (kind==="hideout") across*=i ? .86:.22;
        const action=clear?kind:"bob";
        n.dataset.travel=action;
        const beat=(offset,progress,lift=0,squash=1)=>{
          const tx=clear?Math.max(start-r.left,Math.min(end-r.right,inward*progress)):0;
          const ty=dir*across*progress+lift;
          return {offset,transform:`translate(${tx}px,${ty}px) scaleY(${squash})`,easing:"ease-in-out"};
        };
        const leap=kind==="cheer"?9:kind==="comfort"?1:4;
        const frames=[beat(0,0),beat(lead ? .18:.1,0,1,.94),
          beat(lead ? .4:.32,.78,-leap),beat(.5,1,0,.97),
          beat(.65,scene.id==="steam" ? .12:.97,kind==="cheer"?-leap:0),
          beat(.84,.3,-leap*.65),beat(.93,0,1,.96),beat(1,0)];
        const timing={id:"lw-travel",duration:1330};
        animations.push(n.animate(frames,timing));
        if ((kind==="hideout" || kind==="found") && !i) {
          const svg=n.querySelector("svg");
          const edge=n.classList.contains("from-right")?"0 0 0 66%":"0 66% 0 0";
          const clips=kind==="hideout"?["0",edge,edge,"0"]:["0",edge,"0","0"];
          if (svg) animations.push(svg.animate(clips.map(v=>({clipPath:`inset(${v})`})),
            {...timing,id:"lw-peek",easing:"ease-in-out"}));
        }
      }
      endTimer=setTimeout(stop,1360);
    },3500);
    return stop;
  }
  // A short exchange during the two prop passes. Animate the outer rig
  // joints, leaving facial expressions, item handling and hit targets alone.
  function playTogether(one,two,kind,seed) {
    const actors=[one,two], stamp=activity;
    const ready=()=>stamp===activity && mode==="all" && frequency!=="rare" &&
      !navigator.connection?.saveData && performance.now()>=typingUntil && !quiet() &&
      actors.every(n=>box.contains(n) && n.closest(".moment-word"));
    if (!ready()) return ()=>{};

    // Both tracks use the same clock. The first character invites, the
    // second catches the cue, and the final pose is shared.
    const tracks={
      listen:  ["look down down glance look breathe settle", "look lean nod lean nod breathe settle"],
      toast:   ["look dip raise reach lift cheer settle", "look glance dip reach lift cheer settle"],
      laugh:   ["look grin giggle grin giggle grin settle", "look glance grin giggle grin giggle settle"],
      dance:   ["look left right left right lift settle", "look dip left right left lift settle"],
      greet:   ["look wave flick wave nod look settle", "look lean nod wave flick wave settle"],
      promise: ["look chest lean nod chest nod settle", "look glance chest nod lean nod settle"],
      cuddle:  ["look offer reach fold nest nest settle", "look glance offer fold nest nest settle"],
      wonder:  ["look point high high blink high settle", "look lean point high high blink settle"],
      play:    ["look crouch peek crouch spring grin settle", "look glance crouch spring peek grin settle"],
      sleep:   ["look yawn droop nap breathe nap settle", "look nod yawn droop nap breathe settle"],
      wait:    ["look aside tap aside tap nod settle", "look nod glance tap aside nod settle"],
      share:   ["look chest offer reach nod grin settle", "look lean reach chest bow grin settle"]
    };
    if (!Object.hasOwn(tracks,kind)) return ()=>{};
    const animations=[], listeners=new AbortController();
    let endTimer, stopped=false;
    const changes=new MutationObserver(()=>{if (!ready()) stopActing();});
    function stopActing(){
      if (stopped) return;
      stopped=true;
      clearTimeout(startTimer);
      clearTimeout(endTimer);
      changes.disconnect();
      listeners.abort();
      animations.forEach(a=>a.cancel());
      for (const n of actors) delete n.dataset.acting;
    }
    // Wait out the entrance so the gaze follows the final bubble geometry.
    const startTimer=setTimeout(()=>{
      if (!ready()) return stopActing();
      const [a,b]=actors.map(n=>n.getBoundingClientRect());
      if ([a,b].some(r=>!r.width || !r.height || r.bottom<0 || r.top>innerHeight)) return stopActing();
      const dx=b.left+b.width/2-a.left-a.width/2, dy=b.top+b.height/2-a.top-a.height/2;
      const distance=Math.hypot(dx,dy)||1;
      const variant=(Number(seed)>>>0)%3;
      const duration=2200+variant*80;
      // A palm is [inward, down, turn]. Both SVG arms have mirrored coordinates.
      const low=[0,0,0], chest=[12,-2,32], up=[-4,-19,-30], out=[-8,-8,-32];
      // [head tilt, drop, eye openness, near palm, far palm, gaze override]
      const poses={
        look:[4,0,1], glance:[-6,1,1.1], down:[-9,5,.62,chest,low,[0,4]],
        lean:[13,1,1.08,out], nod:[4,6,.5,chest], breathe:[4,-2,.7,chest,chest],
        settle:[0,0,1,low,low,[0,0]], dip:[-4,4,.72,chest,chest],
        raise:[-9,-2,1,up,chest], reach:[7,-1,1,[-10,-15,-38],out],
        lift:[0,-5,.28,up,up], cheer:[8,-2,.85,up,out],
        grin:[-9,1,.62,chest,chest], giggle:[10,-4,.12,[11,-12,36],[11,-12,36]],
        left:[-14,-2,1,up,out], right:[14,2,.8,out,up],
        wave:[7,-1,1,[-9,-18,-48]], flick:[-5,-2,.75,[1,-21,12]],
        chest:[-5,0,.9,chest,low], offer:[-6,1,1,out,out],
        nest:[14,2,.1,[14,-6,43],[14,-6,43]], fold:[9,2,.5,chest,chest],
        point:[-10,-2,1.15,up,low,[2,-3]], high:[-4,-5,1.23,out,out,[0,-4]],
        blink:[-5,-2,.1,out,out,[0,-3]], crouch:[-9,5,.54,chest,chest],
        peek:[13,1,1.18,low,[10,-11,42]], spring:[-11,-5,1.1,up,out],
        yawn:[-8,-3,.28,[12,-12,21]], droop:[9,5,.3,chest],
        nap:[14,4,.08,[11,-9,24],chest], aside:[-10,0,.85,low,chest,[-3,0]],
        tap:[-4,3,.82,[9,-4,10],chest,[0,3]], bow:[3,6,.18,chest,chest]
      };
      for (const [i,actor] of actors.entries()) {
        const side=i?-1:1;
        const dir=side*(Math.abs(dx)>3?Math.sign(dx):variant===1?-1:1);
        const gaze=[3.6*side*dx/distance,3*side*dy/distance];
        const keys=tracks[kind][i].split(" ").map(key=>poses[key]);
        const animate=(node,pose)=>{
          if (!node) return;
          const frames=keys.map((key,index)=>({
            transform:pose(...key), offset:[0,.15,.31,.48,.63,.79,1][index],
            easing:"cubic-bezier(.38,0,.24,1)"
          }));
          animations.push(node.animate(frames,{id:"lw-together",duration}));
        };
        actor.dataset.acting=kind;
        animate(actor.querySelector(".lw-head"),(tilt,y)=>
          `translateY(${y}px) rotate(${dir*tilt}deg)`);
        animate(actor.querySelector(".lw-eyes"),(tilt,y,scale,near,far,aim)=>
          `translate(${aim?dir*aim[0]:gaze[0]}px,${aim?aim[1]:gaze[1]}px) scaleY(${scale})`);
        const paws=actor.querySelectorAll(".lw-paw");
        for (const [j,paw] of paws.entries()) {
          const facing=j===(dir>0?1:0);
          animate(paw,(tilt,y,scale,near=low,far=low)=>{
            const [x,dy,angle]=facing?near:far;
            return `translate(${x}px,${dy}px) rotate(${angle}deg)`;
          });
        }
      }
      // End before the 3.5 s between-message movement and personal habits.
      endTimer=setTimeout(stopActing,duration+40);
    },760);
    changes.observe(box,{childList:true,subtree:true});
    for (const [target,event] of [[editor,"input"],[motion,"change"],[window,"resize"],
        [document,"visibilitychange"],[document,"pointerdown"],[document,"keydown"],
        [document,"orysa:chat-locked"],[document,"orysa:depart"]]) {
      target.addEventListener(event,stopActing,{signal:listeners.signal,capture:true,passive:true});
    }
    return stopActing;
  }

  function choreography(scene) {
    if (scene.acting) return scene.acting;
    const named={
      helloBack:"greet",listen:"listen",steady:"listen",roughDay:"listen",ease:"promise",peace:"promise",
      forgive:"promise",truce:"promise",friends:"greet",comfort:"cuddle",acceptHug:"cuddle",
      loveletter:"cuddle",reunion:"cuddle",echo:"cuddle",blanket:"cuddle",rest:"sleep",
      laugh:"laugh",dawn:"toast",brew:"toast",acceptCoffee:"toast",serve:"share",savour:"toast",
      steam:"wonder",arrived:"greet",onway:"wait",proud:"toast",shareWin:"toast",pass:"play",
      acceptDance:"dance",disco:"dance",encore:"dance",score:"toast",chase:"play",found:"laugh",hideout:"play"
    };
    return named[scene.id] || ({chase:"play",hideout:"play",found:"wonder",cheer:"toast",serve:"share",
      meet:"greet",comfort:"listen"})[scene.action] || (scene.mood?.family>=6?"listen":"share");
  }
  function connectActors(one,two,scene,route) {
    const actors = [one,two];
    const acting=choreography(scene);
    // Quiet exchanges use gaze, posture and timing alone. Never throw a
    // celebratory prop into a conversation about fatigue or support.
    const silent=scene.acting && !scene.glyph;
    let stopActing=()=>{};
    if (silent) actors.forEach(n=>n.classList.add("lw-quiet"));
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
      truce:[props.rain,star],forgive:[star,heart],friends:[heart,props.sun],
      unwrap:[props.box,star],starlight:[star,props.magic],wish:[props.magic,star],
      chase:[star,props.fire],hideout:[props.magic,star],found:[star,props.sun],
      comfort:[props.miss,heart], spell:[props.magic,star], race:[props.car,props.fire]
    }[scene.id];
    const symbol=scene.glyph?world.token(scene.glyph,scene.item?.wrapped):art[scene.prop];
    // The prop in each hand must match the object in flight, including after a catch.
    if (scene.glyph) {
      one.querySelector(".lw-prop").innerHTML=symbol;
      two.querySelector(".lw-prop").innerHTML=world.token(scene.glyph);
    }
    token.innerHTML = `<svg viewBox="-24 -24 48 48">${symbol}</svg>`;
    if (!silent) one.append(token);
    const reverse = ["serve","onway","rest","blanket","assist","peace","listen","proud"].includes(scene.id);
    let turn = 0, flight, taps = 0, stopTravel=()=>{};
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
      if (silent) {
        const [a,b]=({
          listen:["tired","attentive"],cuddle:["tender","tender"],promise:["attentive","relieved"],
          wonder:["surprise","attentive"],wait:["attentive","attentive"],share:["tender","tender"],
          laugh:["play","play"]
        })[acting] || ["attentive","play"];
        emote(one,a,1);
        emote(two,b,-1,310);
        return;
      }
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
        truce:["sad","attentive"],forgive:["attentive","relieved"],friends:["tender","play"],
        unwrap:["play","surprise"],starlight:["surprise","tender"],wish:["tender","relieved"],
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
      if (scene.action && !scene.mood) {
        const choice=["chase","hideout","found","cheer","serve","meet","comfort","greet"].indexOf(scene.action);
        world.perform(sender,[7,13,11,22,9,5,14,1][choice],(turn+choice*6)%world.gestures);
      }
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
      if (scene.item?.wrapped && turn===2) {
        const revealed=world.token(scene.glyph);
        token.querySelector("svg").innerHTML=revealed;
        one.querySelector(".lw-prop").innerHTML=revealed;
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
      stopActing();
      stopTravel();
      activity++;
      if (motion.matches || !actors.every(a=>a.isConnected)) return;
      send();
      if (local) localCount++;
      else remoteCount = count;
      const total = localCount + remoteCount;
      token.dataset.passes = String(total);
      if (silent) stopActing=playTogether(one,two,acting,tapId+total);
      else if (taps < 3 && total >= 3) actors.forEach(celebrate);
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
      if (!silent && n===(reverse?two:one)) n.classList.add("lw-holding");
      const caption=uk ? scene.uk : scene.en;
      const again=silent ? (uk?"Повторити":"Replay") : (uk?"Передати ще раз":"Pass again");
      n.setAttribute("aria-label",caption+" · "+again);
      n.addEventListener("click",e => {
        e.stopPropagation();
        if (motion.matches) return;
        interact(true);
      });
    }
    if (!taps && tapId) stopActing=playTogether(one,two,acting,tapId);
    if (!taps && !silent) stopTravel=directTravel(one,two,scene,route);
    pauseAfter(actors,silent || scene.mood?.family>=6 || ["listen","steady","roughDay","rest","peace","gratitude"].includes(scene.id));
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
  const heroNames = {};
  // A scene is scoped to one open DM. Keep only one topic and a short deadline.
  // No draft access, automatic sends, persisted text or recursive chat events.
  const dialogue = window.OrysaDialogue9;
  const talkKey = pairKey && pairKey + ":talk9";
  let talking = true, story = null, playback = null, nextTalk = 0, forgetTopic;
  try { talking = !talkKey || localStorage.getItem(talkKey)!=="off"; } catch {}
  function endTalk(reset=false) {
    if (playback) {
      playback.abort();
      playback = null;
    }
    if (reset) { clearTimeout(forgetTopic); story = null; nextTalk = 0; }
  }
  async function topicFor(id, signal) {
    const token = document.querySelector('meta[name="csrf-token"]')?.content;
    if (!token || box.dataset.livingAi!=="1") return "";
    const request = new AbortController();
    const cancel = () => request.abort();
    signal.addEventListener("abort",cancel,{once:true});
    const limit = setTimeout(cancel,1350);
    try {
      const res = await fetch("/messages/"+encodeURIComponent(box.dataset.pollUser)+"/living-intent",{
        method:"POST", signal:request.signal, credentials:"same-origin", cache:"no-store",
        headers:{"Content-Type":"application/json","X-CSRF-Token":token,Accept:"application/json"},
        body:JSON.stringify({id})
      });
      if (!res.ok) return "";
      const result = await res.json();
      return result.ok && result.id===id ? result.intent : "";
    } catch { return ""; }
    finally { clearTimeout(limit); signal.removeEventListener("abort",cancel); }
  }

  function startTalk(row,id,side,clock,turn) {
    const last = story;
    story = null;
    if (!dialogue || !talking || !shared || mode!=="all" || box.dataset.hidden==="1" ||
        turn.bridge || turn.item || turn.local || turn.scene || row.querySelector(".bubble-quote,.bubble-attachment,.bubble-voice")) return;
    const text = textBody(row)?.textContent.trim() || "";
    if (!dialogue.eligible(text)) return;
    const previousTopic = last && last.side!==side && clock>=last.clock && clock-last.clock<45000 &&
      performance.now()-last.seen<45000 && textBody(last.row) ? last.intent : null;
    const left = pick(side), right = pick(1-side);
    const request = {text,previous:previousTopic,key:id,uk,left,right};
    const local = dialogue.plan(request);
    // Keep one-word tricks and existing interactive duets. Give a real reply
    // one chance to continue; do not interrupt every message in a busy thread.
    const follow = previousTopic && local && !last.follow && frequency!=="rare" &&
      ["agree","curious","thanks","laugh",previousTopic].includes(local.intent);
    if ((!local && (text.length<3 || box.dataset.livingAi!=="1")) ||
        (!follow && performance.now()<nextTalk) ||
        (turn.cue && !/\s/u.test(text) && !follow && local?.intent!=="greet")) return;
    playback = new AbortController();
    const {signal} = playback;
    const current = () => !signal.aborted && latest===id && !quiet() && mode==="all" &&
      talking && shared && box.dataset.hidden!=="1" && textBody(row)?.textContent.trim()===text &&
      (!previousTopic || !!textBody(last.row));
    const begin = setTimeout(async()=>{
      if (!current()) return;
      const intent = local ? "" : await topicFor(id,signal);
      if (!current()) return;
      const plan = local || (intent && dialogue.plan({...request,intent}));
      if (!plan) return;
      const rect = row.getBoundingClientRect(), area = box.getBoundingClientRect();
      // The conversation grows with the document and can start far above
      // the viewport. The sticky header and composer bound its visible part.
      const visibleTop = Math.max(0,area.top,portrait.closest(".conversation-head").getBoundingClientRect().bottom);
      const visibleBottom = Math.min(innerHeight,area.bottom,editor.form.getBoundingClientRect().top);
      if (rect.bottom<=visibleTop || rect.top>=visibleBottom || visibleBottom-visibleTop<172) return;
      const below = visibleBottom-rect.bottom>=110;
      if (!below && rect.top<visibleTop+108) return;
      const stage = document.createElement("div");
      stage.className = "lw9-talk";
      stage.dataset.topic = plan.intent;
      stage.dataset.source = intent ? "minilm" : "local";
      stage.setAttribute("role","group");
      stage.setAttribute("aria-label",uk?"Діалог героїв":"Companion dialogue");
      const face = (hero,cue) => {
        const node = document.createElement("span");
        node.className = "lw9-face";
        node.setAttribute("aria-hidden","true");
        draw(node,cue,hero,true);
        return node;
      };
      const actors = [face(left,plan.cue),face(right,plan.cue==="night"?"hug":plan.cue)];
      const balloon = document.createElement("span");
      balloon.className = "lw9-balloon";
      const who = document.createElement("b"), words = document.createElement("span");
      balloon.append(who,words);
      const dismiss = document.createElement("button");
      dismiss.type = "button";
      dismiss.className = "lw9-dismiss";
      dismiss.setAttribute("aria-label",uk?"Приховати діалог героїв":"Dismiss companion dialogue");
      dismiss.textContent = "×";
      stage.append(actors[0],balloon,actors[1],dismiss);
      stage.style.width = Math.min(356,area.width)+"px";
      stage.style.left = (area.left+area.width/2)+"px";
      stage.style.top = (below ? rect.bottom+9 : visibleTop+9)+"px";
      stage.classList.toggle("lw9-docked",!below);
      box.querySelectorAll(".moment-peek,.moment-word").forEach(n=>n.remove());
      clearTimeout(wordTimer);
      // The transformed main establishes its own fixed positioning context.
      // Keep the temporary overlay viewport-relative and outside the message log.
      document.body.append(stage);
      let timer;
      signal.addEventListener("abort",()=>{ clearTimeout(timer); stage.remove(); },{once:true});
      const hide = () => endTalk();
      dismiss.addEventListener("click",hide,{signal});
      box.addEventListener("scroll",hide,{signal,passive:true});
      window.addEventListener("scroll",hide,{signal,passive:true});
      window.addEventListener("resize",hide,{signal,passive:true});
      tools?.addEventListener("toggle",()=>{if(tools.open)hide();},{signal});
      const now = performance.now();
      story = {row,side,intent:plan.intent,clock,seen:now,follow:!!follow};
      clearTimeout(forgetTopic);
      forgetTopic = setTimeout(()=>{story=null;},45000);
      nextTalk = now + ({rare:45000,normal:12000,often:6000})[frequency];
      function speak(index) {
        if (!current() || index>=plan.lines.length) return hide();
        const speaker = index%2;
        const animal = actors[speaker].dataset.animal;
        stage.dataset.speaker = String(speaker);
        who.textContent = heroNames[animal] || (uk?"Герой":"Companion");
        words.textContent = plan.lines[index];
        balloon.animate([{opacity:0,transform:"translateY(3px)"},{opacity:1,transform:"none"}],
          {duration:145,easing:"ease-out"});
        express(actors[speaker],moods[plan.mood],0);
        emote(actors[1-speaker],"tender",speaker?-1:1,420);
        timer = setTimeout(()=>speak(index+1),Math.max(2150,1050+plan.lines[index].length*57));
      }
      speak(0);
    },300);
    signal.addEventListener("abort",()=>clearTimeout(begin),{once:true});
  }
  function onNew(id) {
    if (!Number.isSafeInteger(id) || id <= latest) return;
    latest = id;
    endTalk();
    // A chat update can arrive before the queued media-query change event.
    if (motion.matches) { refresh(); return; }
    activity++;
    clearTimeout(wordTimer);
    const prior = previous;
    previous = null;
    if (quiet()) { story=null; return; }
    const row = document.getElementById("msg-" + id);
    if (!row?.matches(".bubble-row.bubble-new")) { story=null; return; }
    const body = textBody(row);
    if (!body) { story=null; return; }
    const now = performance.now(), side = row.matches(".mine") ? 0 : 1;
    // Use the server's message timestamps, not the arrival time of a poll batch.
    const sent = Date.parse(row.querySelector("time.bubble-time")?.dateTime || "");
    const clock = Number.isFinite(sent) ? sent : now;
    const valid = prior && textBody(prior.row) && (!prior.origin || textBody(prior.origin)) && clock>=prior.time && now-prior.seen<90000;
    const turn = understand(body.textContent,valid ? prior : null,side,clock);
    if (turn.bridge) {
      story=null;
      previous = {...prior,bridged:true,row:turn.clarification ? row : prior.row,origin:prior.row};
      return;
    }
    // Two ordinary turns can still get a quiet glance. No claim about
    // agreement, mood or presence, and no outbound event for automatic scenes.
    const lively=shared && mode==="all" && frequency!=="rare" && box.dataset.hidden!=="1";
    if (!turn.cue && turn.thread?.kind==="plain") {
      if (lively && valid && prior.thread?.kind==="plain" && side!==prior.side &&
          clock-prior.time<25000 && now>=nextDuo && now>=nextWord) {
        turn.cue={id:"hey"};
        turn.scene={id:"life-attention",a:"hey",b:"hey",uk:"Розмова",en:"Conversation",
          acting:"wait",prop:"star",glyph:""};
        turn.depth=1;
      } else {
        startTalk(row,id,side,clock,turn);
        if (lively) previous={row,side,id:"hey",thread:turn.thread,time:clock,seen:now,depth:0,started:clock};
        return;
      }
    }
    startTalk(row,id,side,clock,turn);
    const {cue,local,scene} = turn;
    if (!cue) {
      box.querySelectorAll(".moment-word").forEach(n=>n.remove());
      return;
    }
    const continuation = turn.depth>1 && prior?.chain;
    // Auto picks share a stable identity on the two devices. An actual
    // response is allowed through the decorative single-word cooldown.
    const duet = (now>=nextDuo || (scene?.part && frequency!=="rare") || continuation || lively) && scene;
    const state = {row,side,id:cue.id,thread:turn.thread,time:clock,seen:now,intent:turn.intent,depth:turn.depth||0,
      started:turn.started??clock,chain:!!duet};
    previous = local || (turn.depth && !turn.intent && !turn.thread) ? null : state;
    if (!duet && now < nextWord) return;
    clearTimeout(wordTimer);
    wordTimer = setTimeout(() => {
      if (quiet()) return;
      if (duet && !textBody(prior.row)) return;
      const current = space(row);
      if (!current) return;
      const other = duet && space(prior.row);
      const across = other && current.rect.top >= other.rect.bottom &&
        current.rect.top-other.rect.bottom < 34;
      if (!across && !(duet && (turn.depth || lively || bothChosen()) && textBody(prior.row)) && performance.now()<nextWord) return;
      echoTap = null;
      box.querySelectorAll(".moment-peek,.moment-word").forEach(n=>n.remove());
      const node = actor(current);
      if ((lively || bothChosen()) && (duet || local)) node.classList.add("lw-linked");
      if (across || (duet && (turn.depth || lively || bothChosen()) && textBody(prior.row))) remember(duet);
      if (across) {
        const first = actor(other);
        if (lively || bothChosen()) first.classList.add("lw-linked");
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
        connectActors(first,node,duet,{start,end});
      } else if (duet && (turn.depth || lively || bothChosen()) && textBody(prior.row)) {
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
        if (turn.item) node.querySelector(".lw-prop").innerHTML=world.token(turn.item.glyph,turn.item.wrapped);
        if (turn.mood) express(node,turn.mood,120);
        else if (turn.intent==="worried") emote(node,"sad");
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

  // Local edits and removals dispatch before the next poll. Drop the context
  // as well, since the current reply might rely on the previous row.
  box.addEventListener("messagechange",({detail})=>{
    if (detail?.deleted || detail?.edited || detail?.edited_at) endTalk(true);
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
        if (change.id===latest || story?.row.id==="msg-"+change.id || !row) endTalk(true);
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
    title.textContent = t("Живі слова 9.0","Living Words 9.0");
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
    for (const [id,c] of Object.entries(extraCast)) names[id]=t(c.uk,c.en);
    Object.assign(heroNames,names);
    const pairLabels = animals.map(id=>names[id]);
    const mine = choice(t("Мій герой","My companion"),animals,pairLabels,pair[0]);
    const theirs = choice(t("Співрозмовник","Chat partner"),animals,pairLabels,pair[1]);
    const syncStatus = document.createElement("small");
    syncStatus.className = "lw-sync";
    syncStatus.setAttribute("role","status");
    settings.append(syncStatus);
    const speech = document.createElement("label");
    speech.className = "lw9-switch";
    const allow = document.createElement("input");
    allow.type = "checkbox";
    allow.checked = talking;
    speech.append(t("Діалоги героїв","Companion dialogue"),allow);
    const note = document.createElement("small");
    note.className = "lw-sync";
    note.textContent = t("Герої говорять між собою. Їхні репліки зникають і не надсилаються від вашого імені.",
      "Companions talk to each other. Their lines disappear and are never sent as your messages.");
    if (box.dataset.livingAi==="1") note.textContent += t(" Тему нових повідомлень може визначати MiniLM на сервері Orysa.",
      "MiniLM on Orysa’s server can identify the topic of new messages.");
    allow.addEventListener("change",()=>{
      talking = allow.checked;
      endTalk(true);
      try { if (talkKey) localStorage.setItem(talkKey,talking?"on":"off"); } catch {}
    });
    settings.append(speech,note);
    // Only render the active shelf. Browsing never sends a message or changes a hero.
    const workshop=document.createElement("section");
    workshop.className="lw8";
    const tabs=document.createElement("div"),shelf=document.createElement("div");
    tabs.className="lw8-tabs";shelf.className="lw8-shelf";
    workshop.append(tabs,shelf);
    settings.insertBefore(workshop,syncStatus.nextSibling);
    const button=(text,fn)=>{
      const b=document.createElement("button");b.type="button";b.textContent=text;
      b.addEventListener("click",fn);return b;
    };
    const select=(label,choices)=>{
      const field=document.createElement("select");field.setAttribute("aria-label",label);
      choices.forEach((text,i)=>field.add(new Option(text,i)));return field;
    };
    const lwNote=(text="")=>{const p=document.createElement("p");p.textContent=text;return p;};
    let panel=-1,cleanup=()=>{};
    function draft(line) {
      if (!line || editor.value.trim() || editor.disabled || editor.readOnly || quietWithoutDialog()) return;
      tools.close();
      editor.value=line;
      editor.dispatchEvent(new Event("input",{bubbles:true}));
      editor.focus();
    }
    function quietWithoutDialog() {
      return closed || !box.isConnected || document.hidden || !!document.querySelector(".chats-obscured,.incoming-call,[data-recording]");
    }
    function toDraft(label,line){
      const b=button(label,()=>draft(line));b.className="lw8-draft";
      if (editor.value.trim() || editor.disabled || editor.readOnly) {
        b.disabled=true;b.textContent=t("Чернетка вже зайнята","Composer already in use");
      }
      return b;
    }
    function gallery() {
      const tiles=document.createElement("div");tiles.className="lw8-gallery";
      const groups=select(t("Колекція","Collection"),t(
        ["Улюбленці","Ліс","Савана","Дика природа","Ферма","Птахи","Океан","Рептилії","Комахи","Казка","Небо","Фрукти","Сад"],
        ["Favorites","Forest","Savanna","Wildlife","Farm","Birds","Ocean","Reptiles","Insects","Fantasy","Sky","Fruit","Garden"]));
      groups.selectedIndex=(extraCast[pair[0]]?.group??-1)+1;
      function paint(){
        tiles.replaceChildren();
        for(const id of animals.slice(1)){
          if ((extraCast[id]?.group??-1)!==+groups.value-1)continue;
          const b=button("",()=>{
            if(mine.disabled||saving)return;
            mine.value=id;mine.dispatchEvent(new Event("change",{bubbles:true}));
            paint();
          });
          b.className="lw8-choice";b.setAttribute("aria-pressed",String(pair[0]===id));
          const avatar=document.createElement("span");
          draw(avatar,"wave",id,true);avatar.className="lw-partner";b.title=names[id];
          const text=document.createElement("span");text.textContent=names[id];
          b.append(avatar,text);tiles.append(b);
        }
      }
      groups.onchange=paint;
      const update=()=>{for(const b of tiles.children)b.setAttribute("aria-pressed",String(b.title===names[pair[0]]));};
      const watcher=new MutationObserver(update);
      watcher.observe(mine,{attributes:true,attributeFilter:["disabled"]});
      cleanup=()=>watcher.disconnect();
      shelf.append(groups,tiles);paint();
    }
    function motions(){
      const emotion=select(t("Емоція","Feeling"),moods.map(m=>t(m.uk,m.en)));
      const level=select(t("Сила","Intensity"),t(["Ледь помітно","Легко","Звично","Яскраво","Максимально"],["Subtle","Soft","Natural","Bright","Intense"]));
      level.value="2";
      const step=select(t("Рух","Movement"),world.steps.map((_,i)=>t("Рух ","Move ")+(i+1)));
      const pose=select(t("Жест","Gesture"),Array.from({length:world.gestures},(_,i)=>t("Жест ","Gesture ")+(i+1)));
      const actor=button("",play);
      actor.className="lw8-perform lw-partner";
      actor.setAttribute("aria-label",t("Повторити","Replay"));
      function play(){
        const m=world.shade(moods[+emotion.value],+level.value);
        draw(actor,m.b,pick(0,m.b),true);
        express(actor,m,50);world.perform(actor,+step.value,+pose.value);
      }
      for(const select of [emotion,level,step,pose])select.onchange=play;
      const row=document.createElement("div");row.className="lw8-row";row.append(step,pose);
      const random=button(t("Імпровізація","Improvise"),()=>{
        for(const s of [emotion,level,step,pose])s.selectedIndex=Math.floor(Math.random()*s.length);
        play();
      });
      shelf.append(actor,emotion,level,row,random);play();
    }
    let itemLanguage;
    function objects(){
      const categories=Object.keys(world.titles);
      const group=select(t("Предмети","Objects"),Object.values(world.titles));
      const icons=document.createElement("div");icons.className="lw8-icons";
      const locale=select(t("Мова обміну","Exchange language"),[]);
      locale.className="lw8-locale";
      for (const [code,name] of Object.entries({...titles,...additional})) locale.add(new Option(name,code));
      locale.value=itemLanguage || language.value;
      const kind=select(t("Передача","Exchange"),[]);
      const replies=select(t("Репліка","Response"),[]);
      const stage=button("",()=>stage.querySelector(".lw-partner")?.click());
      stage.className="lw8-stage";stage.setAttribute("aria-label",t("Передати","Pass"));
      const send=document.createElement("div"),info=lwNote();
      const offer=previous?.side===1 && previous.intent?.startsWith("item/") &&
        performance.now()-previous.seen<60000 && textBody(previous.row) &&
        previous.intent.split("/");
      const incoming=offer && world.inventory[offer[1]];
      if(incoming)group.value=String(categories.indexOf(incoming.group));
      let current=incoming;
      function show(){
        const k=+kind.value, j=Math.max(0,replies.selectedIndex);
        const [intro,...answers]=world.exchanges.get(locale.value)[k];
        const phrase=intro+" "+current.sign;
        const scene=world.propScene(current,k,j);
        paired(stage,scene.a,scene.b,scene);
        info.textContent=phrase+" → "+answers[j];
        const first=toDraft(t("Почати","Start"),phrase);
        const answer=toDraft(t("Відповісти","Reply"),answers[j]);
        if (first.disabled) send.replaceChildren(first);
        else send.replaceChildren(first,answer);
      }
      function refreshReplies(selected=0){
        replies.replaceChildren();
        world.exchanges.get(locale.value)[+kind.value].slice(1).forEach((line,j)=>replies.add(new Option(line,j)));
        replies.value=String(selected);
        show();
      }
      function translate(initial) {
        const k=initial && offer ? +offer[2] : +kind.value, j=+replies.value;
        kind.replaceChildren();
        world.exchanges.get(locale.value).forEach(([line],i)=>kind.add(new Option(line,i)));
        kind.value=String(k);
        for (const node of [kind,replies,info]) {node.lang=locale.value;node.dir="auto";}
        if(!initial) refreshReplies(j);
      }
      function populate(){
        const data=world.inventory.filter(x=>x.group===categories[+group.value]);
        icons.replaceChildren();if(!data.includes(current))current=data[0];
        for (const item of data) {
          const tile=button(item.glyph,()=>{
            icons.querySelector('[aria-pressed="true"]')?.setAttribute("aria-pressed","false");
            current=item;tile.setAttribute("aria-pressed","true");show();
          });
          tile.setAttribute("aria-pressed",String(current===item));
          icons.append(tile);
        }
        icons.scrollTop=0;
        const picked=icons.querySelector('[aria-pressed=true]');
        if (picked) icons.scrollTop=picked.offsetTop-icons.firstElementChild.offsetTop;
        refreshReplies();
      }
      locale.onchange=()=>{itemLanguage=locale.value;translate(false);};
      group.onchange=populate;kind.onchange=()=>refreshReplies();replies.onchange=show;
      const row=document.createElement("div");row.className="lw8-row";row.append(kind,replies);
      send.className="lw8-row";
      const hint=lwNote(t("Вставити в чернетку","Insert into draft"));
      const controls=document.createElement("div");controls.className="lw8-row";controls.append(group,locale);
      shelf.append(controls,icons,stage,row,info,hint,send);translate(true);populate();
    }
    function tales(){
      const titles=select(t("Історія","Story"),world.library.map(story=>t(...story.name)));
      const endings=select(t("Продовження","Branch"),[]);
      const stage=button("",next);stage.className="lw8-stage";
      stage.setAttribute("aria-label",t("Далі","Continue"));
      const log=document.createElement("div");log.className="lw8-lines";
      const send=document.createElement("div"),advance=button("",next);
      let scene=1;
      function next(){scene=scene%3+1;paint();}
      function paint(){
        const s=world.library[+titles.value],j=+endings.value,b=s.branches[j];
        const shot=world.sceneFor(s,j,scene);
        paired(stage,shot.a,shot.b,shot,(scene-1)%2);
        advance.textContent=scene===3?t("З початку","Replay"):t("Далі","Next")+" · "+scene+"/3";
        log.replaceChildren();
        for (const [i,pair] of [s.open,s.reply,b.prompt,b.end].slice(0,scene+1).entries()) {
          const line=lwNote(t(...pair));
          line.className=i%2?"other":"mine";log.append(line);
        }
        send.replaceChildren(toDraft(t("Почати з чернетки","Draft the first line"),t(...s.open)));
      }
      function refresh(){
        endings.replaceChildren();
        world.library[+titles.value].branches.forEach((b,j)=>endings.add(new Option(t(...b.prompt),j)));
        scene=1;paint();
      }
      titles.onchange=refresh;endings.onchange=()=>{scene=2;paint();};
      shelf.append(titles,endings,stage,log,advance,send);refresh();
    }
    function games(){
      const g=window.OrysaLivingGames(shelf,{t,button,select,draw,hero:()=>pick(0,"wave"),perform:world.perform,motion,notify:()=>{}});
      cleanup=g.cancel;
    }
    const sections=[gallery,tales,objects,motions,games];
    function openShelf(i){
      cleanup();cleanup=()=>{};
      panel=i;
      [...tabs.children].forEach((b,k)=>b.setAttribute("aria-pressed",String(k===i)));
      shelf.replaceChildren();shelf.hidden=i<0;
      if(i>=0)sections[i]();
    }
    t(["Герої","Історії","Речі","Рухи","Ігри"],["Heroes","Stories","Items","Moves","Games"])
      .forEach((text,i)=>tabs.append(button(text,()=>openShelf(panel===i?-1:i))));
    openShelf(-1);
    tools.addEventListener("close",()=>openShelf(-1));
    settings.addEventListener("toggle",()=>{if(!settings.open)openShelf(-1);});
    document.addEventListener("visibilitychange",()=>{if(document.hidden)openShelf(-1);});

    const syncLabel = () => shared
      ? t("Герої реагують на вашу розмову самі. Якщо обоє виберете героя, то бачитимете й дотики одне одного.",
          "Your characters react as you chat. Choose a character each to share taps too.")
      : t("Локально на цьому пристрої","On this device only");
    syncStatus.textContent = syncLabel();
    const deck = document.createElement("section");
    deck.className = "lw-deck";
    const demo = document.createElement("button");
    demo.type = "button";
    demo.className = "lw-stage";
    const picker = document.createElement("select");
    picker.setAttribute("aria-label",t("Дуети","Duets"));
    const repertoire = [...stories,...journeys,...duets];
    const language = document.createElement("select");
    language.className="lw-language";
    language.setAttribute("aria-label",t("Мова прикладів","Example language"));
    const titles={"uk": "Українська", "en": "English", "es": "Español", "de": "Deutsch", "fr": "Français", "pt": "Português", "it": "Italiano", "pl": "Polski", "zh": "中文", "ja": "日本語", "ko": "한국어", "hi": "हिन्दी", "ar": "العربية", "he": "עברית", "fa": "فارسی", "ur": "اردو", "tr": "Türkçe", "id": "Bahasa Indonesia", "vi": "Tiếng Việt", "ru": "Русский", "bn": "বাংলা", "nl": "Nederlands", "sv": "Svenska", "cs": "Čeština", "el": "Ελληνικά", "th": "ไทย", "sw": "Kiswahili", "ro": "Română", "hu": "Magyar", "da": "Dansk", "pa": "ਪੰਜਾਬੀ", "mr": "मराठी", "te": "తెలుగు", "ta": "தமிழ்", "gu": "ગુજરાતી", "kn": "ಕನ್ನಡ", "ml": "മലയാളം", "ms": "Bahasa Melayu", "tl": "Filipino", "ps": "پښتو"};
    const additional={"be": "Беларуская", "bg": "Български", "sk": "Slovenčina", "sl": "Slovenščina", "hr": "Hrvatski", "mk": "Македонски", "lt": "Lietuvių", "lv": "Latviešu", "et": "Eesti", "fi": "Suomi", "no": "Norsk", "is": "Íslenska", "fo": "Føroyskt", "fy": "Frysk", "lb": "Lëtzebuergesch", "yi": "ייִדיש", "ga": "Gaeilge", "cy": "Cymraeg", "gd": "Gàidhlig", "ca": "Català", "gl": "Galego", "eu": "Euskara", "mt": "Malti", "sq": "Shqip", "hy": "Հայերեն", "ka": "ქართული", "az": "Azərbaycanca", "kk": "Қазақша", "ky": "Кыргызча", "uz": "Oʻzbekcha", "tg": "Тоҷикӣ", "tk": "Türkmençe", "mn": "Монгол", "ne": "नेपाली", "si": "සිංහල", "or": "ଓଡ଼ିଆ", "as": "অসমীয়া", "sd": "سنڌي", "my": "မြန်မာဘာသာ", "km": "ខ្មែរ", "lo": "ລາວ", "eo": "Esperanto", "af": "Afrikaans", "zu": "IsiZulu", "xh": "IsiXhosa", "yo": "Yorùbá", "ig": "Igbo", "ha": "Hausa", "am": "አማርኛ", "so": "Soomaali", "mg": "Malagasy", "rw": "Ikinyarwanda", "sn": "ChiShona", "ht": "Kreyòl ayisyen", "mi": "Te reo Māori", "haw": "ʻŌlelo Hawaiʻi", "sm": "Gagana Sāmoa", "jv": "Basa Jawa", "su": "Basa Sunda", "ceb": "Binisaya", "ku": "Kurdî"};
    for (const [code,name] of Object.entries(titles)) language.add(new Option(name,code));
    for (const [code,name] of Object.entries(additional)) language.add(new Option(name+t(" · базові"," · basic"),code));
    const primary=document.documentElement.lang.split("-")[0];
    language.value=Object.hasOwn(titles,primary)?primary:"en";
    settings.append(language);
    const search=document.createElement("input");
    search.type="search";
    search.placeholder=t("Запитання, відповідь чи емоція","Question, answer or feeling");
    search.setAttribute("aria-label",search.placeholder);
    let cards;
    function localize() {
      const code=language.value, basic=Object.hasOwn(additional,code), chapters=scriptFor(code);
      const samples=basic ? [] : dialoguesFor(code);
      if (basic) {
        const [,hi,thanks,,morning,love,miss,too,check,fine,hard,care,sorry,coffee,yes]=languages.find(l=>l[0]===code);
        for (const [i,row] of [[0,[hi,hi]],[1,[check,fine]],[2,[check,hard]],[4,[coffee,yes]],[9,[miss,too]],[10,[love,too]]])
          samples[i]=row;
      }
      label.textContent=basic?t("Базові фрази · 3 історії","Basic phrases · 3 stories"):t("200 діалогів · 3 історії · 100 емоцій","200 dialogues · 3 stories · 100 emotions");
      const localized=code!=="uk" && code!=="en";
      picker.lang=recipe.lang=code;
      picker.dir=recipe.dir=["ar","fa","ps","ur","he","sd","ug","yi","ckb"].includes(code)?"rtl":"ltr";
      cards=repertoire.map((d,i)=>{
        const lines=samples[i] || (d.part && chapters[Math.floor((i-stories.length)/3)].slice(0,d.part+1));
        if(basic && !lines) return null;
        const example=lines ? lines.join(" → ") : t(d.uaCue,d.enCue);
        const name=d.part ? d.part+"/3 · "+lines.at(-1) :
          d.mood ? example+(localized?"":" · "+t(d.mood.uk,d.mood.en)) :
          localized && lines ? example : t(d.uk,d.en);
        return {d,example,name,text:wordKey([d.uk,d.en,d.uaCue,d.enCue,example].join(" "))};
      }).filter(Boolean);
      filterCards();
    }
    function filterCards() {
      const q=wordKey(search.value);
      const intent=questions.get(q)?.intent;
      const matches=new Set();
      if (q) for (const answers of responses.values()) {
        const response=answers.get(q);
        if (response) matches.add(response.id);
      }
      picker.replaceChildren();
      for (const {d,text,name} of cards) {
        if (!q || text.includes(q) || (intent && d.id.startsWith(intent+"_")) || matches.has(d.id))
          picker.add(new Option(name,d.id));
      }
    }
    language.addEventListener("change",()=>{
      const selected=picker.value;
      search.value="";
      localize();
      if (selected && [...picker.options].some(o=>o.value===selected)) picker.value=selected;
      showPair();
    });
    search.addEventListener("input",()=>{filterCards();showPair();});
    search.addEventListener("keydown",e=>{if(e.key==="Enter")e.preventDefault();});
    const info = document.createElement("small");
    const recipe = document.createElement("strong");
    const label = document.createElement("span");
    label.textContent = t(stories.length+" діалогів · 3 історії · 100 емоцій",stories.length+" dialogues · 3 stories · 100 emotions");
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
      language.hidden=deck.hidden=workshop.hidden=!active;
      speech.hidden=note.hidden=!active || !shared || !dialogue || box.dataset.hidden==="1";
      if(!active || !tools.open) openShelf(-1);
      mine.disabled = !active || saving;
      theirs.disabled = !active || shared;
      demo.replaceChildren();
      if (!active || !settings.open || !tools.open) return;
      if (!cards) localize();
      const card = cards.find(option=>option.d.id===picker.value);
      const d=card?.d;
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
      recipe.textContent = card.example;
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
      if (scene) {
        draw(preview,scene.id,pick(0,scene.id));
        const emotion=feelings.get(wordKey(lookup.value));
        if (emotion?.b===scene.id) {
          caption.textContent=t(emotion.uk,emotion.en);
          express(preview,emotion,0);
        }
      }
    }
    function filterScenes() {
      const query = normalize(lookup.value);
      list.replaceChildren();
      const emotion=feelings.get(wordKey(lookup.value));
      if (emotion) list.add(new Option(t(emotion.uk,emotion.en),emotion.b));
      for (const scene of catalog) {
        if (scene.id===emotion?.b) continue;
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
    endTalk(true);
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
