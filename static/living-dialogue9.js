/* Living Words 9. The classifier may choose a topic, never the words shown in chat.
 * All dialogue is authored. A line belongs to a hero, not to a chat participant. */
(function (root) {
  "use strict";

  // Lines alternate between the first and second speaker. Mood numbers address
  // the existing expression table in chat-moments.js. Keep both languages aligned.
  const scenes = {
    greet: [16,
      ["Привіт! Ти де?|Та ось, за літерою.|А я думаю, чия це лапа!", "Hi! Where are you?|Behind the letter.|So that was your paw!"],
      ["О, знайома мордочка!|А ти ще вище стрибаєш!", "A familiar face!|And you jump even higher!"],
      ["Як там у тебе?|Тісно. Посунь кому.|Так краще?", "How’s it over there?|Tight. Move that comma.|Better?"]],
    morning: [0,
      ["Уже ранок?|Сонце двічі стукало.|Хто йому відчинив?", "Morning already?|The sun knocked twice.|Who let it in?"],
      ["Прокидайся, сонько.|Одне око вже з вами!", "Rise and shine.|One eye is with you!"],
      ["Може, розсунути штори?|А можна ще п’ять хвилин?", "Shall I open the curtains?|Five more minutes?"]],
    night: [59,
      ["Яку зірку лишити?|Он ту маленьку.|Буде нічником.", "Which star stays on?|That little one.|Our nightlight."],
      ["Хто вимкне місяць?|Тсс… Він уже дрімає.", "Who turns off the moon?|Shh… It’s dozing off."],
      ["На добраніч!|До зустрічі уві сні.|На нашій хмаринці?", "Sweet dreams!|See you in my dream.|Our usual cloud?"]],
    coffee: [52,
      ["Тобі з пінкою?|А можна з вусами?|Вуса будуть після ковтка.", "Foam on yours?|Can I get a moustache?|You will after one sip."],
      ["Дві чашки, одне печиво.|Ділимо навпіл?|Ти ламаєш, я вибираю.", "Two cups, one biscuit.|Split it?|You break it, I pick."],
      ["Намалювати щось на пінці?|Мене! Тільки з короною.", "Latte art request?|Me! With a crown."]],
    food: [2,
      ["Останній шматочок…|Давай навпіл.|У тебе лінійка є?", "One slice left…|Let’s split it.|Got a ruler?"],
      ["Звідки так пахне?|Я йду за носом.|А я за тобою.", "What smells so good?|I’m following my nose.|I’m following you."],
      ["Хто сьогодні готує?|Я! А ти куштуєш.", "Who’s cooking today?|Me! You’re the taste tester."]],
    walk: [54,
      ["Куди звернемо?|Туди, де листя шарудить.", "Which way?|Where the leaves crunch."],
      ["А давай довшою дорогою?|Повз ту саму гойдалку?|Ти все пам’ятаєш!", "Take the long way?|Past our swing?|You remembered!"],
      ["Я беру карту!|А я знаю одну стежку…|Карту лишаємо?", "I’ll bring a map!|I know a little trail…|Leave the map?"]],
    music: [5,
      ["Ти чуєш цей бас?|У мене аж лапи гудуть.", "Hear that bass?|My paws are buzzing."],
      ["Мені лівий навушник?|Тримай. Приспів разом!", "Can I have the left earbud?|Here. We sing the chorus!"],
      ["Це ж наша пісня!|Ти знову співаєш за всіх.|А ти бери високі!", "That’s our song!|You’re singing every part.|Take the high notes!"]],
    movie: [7,
      ["Світло гасне…|Хрум.|Почекай хоч до заставки!", "Lights down…|Crunch.|At least wait for the titles!"],
      ["Я за комедію.|А якщо про привидів?|Тоді сідай ближче.", "Comedy for me.|With ghosts?|Then sit closer."],
      ["У мене є квитки!|А в мене диван на двох.", "I’ve got tickets!|I’ve got a sofa for two."]],
    game: [26,
      ["Хто перший?|Камінь, ножиці…|Знову дві лапи!", "Who goes first?|Rock, paper…|Two paws again!"],
      ["Зіграємо в парі?|Я прикриваю зліва!", "Team up?|I’ve got your left!"],
      ["До трьох перемог?|А якщо нічия?|Тоді до сніданку.", "Best of five?|And if we tie?|We play till breakfast."]],
    football: [9,
      ["Давай пас!|Лови!|А ворота в нас де?", "Pass it here!|Catch!|Where’s our goal?"],
      ["Я на воротах.|Вони за тобою.|Ой. Тепер точно тут.", "I’m in goal.|It’s behind you.|Oh. Now I’m in goal."],
      ["Б’єш у правий кут?|Тепер уже в лівий!", "Aiming for the right?|Now I’m going left!"]],
    travel: [7,
      ["Квитки є. Що забули?|Валізу!|Та я на ній сиджу.", "Tickets. What’s missing?|The suitcase!|I’m sitting on it."],
      ["Море чи гори?|Гори з видом на море.", "Sea or mountains?|Mountains with a sea view."],
      ["Ти біля вікна?|По черзі. До першого мосту!", "Window seat for you?|We swap at the first bridge!"]],
    rain: [52,
      ["Під мою парасолю?|У тебе там місце є?|Якщо йти в ногу.", "Share my umbrella?|Room for two?|If we walk in step."],
      ["Чуєш барабани?|Це краплі на даху.|Ще й у ритм!", "Hear the drums?|Raindrops on the roof.|Right on the beat!"],
      ["Обережно, калюжа!|Тепер уже дві.", "Mind that puddle!|Now there are two."]],
    sun: [0,
      ["Сонячний зайчик!|Де?|У тебе на носі.", "A little sunbeam!|Where?|On your nose."],
      ["Ось наше місце на сонці.|Посунься на пів лапки.", "Our spot in the sun.|Scoot over half a paw."],
      ["Твоя тінь махає мені.|Це я, просто здалеку!", "Your shadow’s waving.|That’s me from far away!"]],
    cold: [52,
      ["У мене один шарф.|Зате який довгий!|Давай друге коло.", "I’ve only got one scarf.|But look how long it is!|Wrap us up twice."],
      ["Бр-р…|Лови теплу рукавичку.|Якраз мій розмір!", "Brr…|Here’s a warm mitten.|Just my size!"],
      ["Змерзли лапи?|Одна. Друга тримає чай.", "Cold paws?|Just one. The other has tea."]],
    tired: [55,
      ["Я тут постелю плед.|А я підсуну подушку.", "I’ll spread the blanket.|I’ll fluff the pillow."],
      ["Може, тиху хвилинку?|Я побуду поруч.", "A quiet minute?|I’ll stay right here."],
      ["Сьогодні стільки всього…|Сідай. Я візьму чергування.", "That was quite a day…|Sit down. I’ll take this shift."]],
    busy: [32,
      ["Тихенько, тут справи.|Навшпиньки вмієш?|Вже йду.", "Quiet, work in progress.|Can you tiptoe?|Already doing it."],
      ["Я потримаю список.|А я викреслю перше!", "I’ll hold the list.|I’ll tick off the first one!"],
      ["Руки зайняті?|Є ще дві вільні лапи!", "Hands full?|Two spare paws right here!"]],
    cheer: [13,
      ["До фінішу далеко?|Трохи. Я йду з тобою.", "Far to the finish?|A little. I’ll walk with you."],
      ["Я в тебе вірю.|Тоді спробую ще раз!", "I believe in you.|I’ll give it another go!"],
      ["Ще один маленький крок?|Разом легше.", "One more tiny step?|Easier together."]],
    miss: [61,
      ["Тут без тебе луна.|Агов!|О, уже краще.", "It echoes without you.|Hello there!|That’s better."],
      ["Довго ще до зустрічі?|Одне повідомлення.", "How far apart are we?|One message."],
      ["Твоє місце ще вільне.|А я якраз повертаюсь!", "Your spot’s still open.|I’m on my way back!"]],
    hug: [13,
      ["Можна обійняти?|Так. Тільки обережно.", "Can I give you a hug?|Yes. A gentle one."],
      ["Обійми чи лапку?|Лапку. І посидимо.", "Hug or paw?|Paw. Let’s sit together."],
      ["Обіймемося?|Аж двічі!", "Want a hug?|Make it two!"]],
    love: [10,
      ["Чуєш, як стукає?|Це твоє серце?|Уже в унісон.", "Hear that beat?|Is it your heart?|We’re in sync."],
      ["Ой, сердечко впало.|Я підхоплю!|Тримай за інший край.", "A heart fell down.|I’ll catch it!|Hold the other side."],
      ["Ти чого світишся?|Мені тут тепло з тобою.", "Why are you glowing?|It’s warm here with you."]],
    thanks: [11,
      ["Це тобі за допомогу.|Мені? Оце так!", "A little thank-you.|For me? Oh wow!"],
      ["Дякую за лапку.|Клич, коли знадобиться!", "Thanks for lending a paw.|Any time!"],
      ["Ти мене виручаєш.|Ми ж команда.", "You always help me out.|We’re a team."]],
    laugh: [1,
      ["Чого смієшся?|У тебе вуса танцюють!|Вони перші почали.", "Why are you laughing?|Your whiskers are dancing!|They started it."],
      ["Серйозні обличчя…|Пхі!|Три секунди. Рекорд!", "Straight faces…|Pfft!|Three seconds. A record!"],
      ["Ха!|Це ж тільки початок жарту!", "Ha!|I’m still telling the joke!"]],
    birthday: [2,
      ["Загадуй бажання!|А можна два?|Я віддам своє.", "Make a wish!|Can I have two?|Have mine as well."],
      ["Свічки готові?|Так. Дмухаємо разом!", "Candles ready?|Yes. Blow together!"],
      ["Що в коробці?|Тсс… сюрприз!|Він щойно чхнув.", "What’s in the box?|Shh… a surprise!|It just sneezed."]],
    win: [8,
      ["Ми це зробили!|Дай п’ять!|Давай обидві!", "We did it!|High five!|Make it ten!"],
      ["Вдвох на п’єдестал?|Якось помістимось!", "Share the podium?|We’ll squeeze in!"],
      ["Тримай кубок!|А ти з того боку.|Разом вище!", "Hold the trophy!|Take the other side.|Higher together!"]],
    wait: [56,
      ["Зачекаєш тут?|Я займу нам місце.", "Wait right here?|I’ll save our spot."],
      ["Ще хвилинка.|Добре. Порахую хмари.", "One more minute.|I’ll count the clouds."],
      ["Я скоро.|Тут затишно, я зачекаю.", "Back soon.|It’s cosy here. I’ll wait."]],
    agree: [20,
      ["Домовились?|По лапах!", "Deal?|Paw shake!"],
      ["Ти зі мною?|Крок у крок.", "Are you with me?|Every step."],
      ["Ну що, разом?|На рахунок три!", "Together then?|On three!"]],
    curious: [30,
      ["А що там далі?|Я теж визираю!", "What’s next?|I’m peeking too!"],
      ["Бачиш, що там?|Тепер мені ще цікавіше.", "Did you see it too?|Now I’m even more curious."],
      ["Є здогадка?|Дві. Твоя перша!", "Any guesses?|Two. You go first!"]],
    sorry: [14,
      ["Може, зробимо паузу?|Так, я тут.", "A little pause?|Yes, I’m here."],
      ["Можна сісти поруч?|Так. Давай поговоримо.", "Can I sit nearby?|Yes. Let’s talk."],
      ["Я хочу вислухати.|Тоді я почну потихеньку.", "I’m listening.|I’ll start slowly."]],
    dance: [4,
      ["Крок вправо!|У мене право з іншого боку!", "Step right!|My right’s on the other side!"],
      ["Покажеш той рух?|Дивись на лапи.|Які саме?", "Show me that move?|Watch my paws.|Which ones?"],
      ["Я веду?|До першого повороту!|А потім міняємось.", "Shall I lead?|Till the first turn!|Then we swap."]],
    home: [52,
      ["Нарешті вдома.|Капці вже тут!", "Home at last.|Slippers are ready!"],
      ["Двері відчинені?|Так. І чайник співає!", "Is the door open?|Yes. The kettle’s singing!"],
      ["Диван вільний?|Пів дивана. Посунуся!", "Is the sofa free?|Half of it. I’ll scoot over!"]],
    pet: [12,
      ["Хто там шарудить?|Маленьке щастя з хвостом.", "What’s that rustle?|Happiness with a tail."],
      ["Сліди ведуть до миски.|А далі?|Назад до дивана.", "Paw prints lead to a bowl.|And then?|Back to the sofa."],
      ["Хто тут головний?|Он той, на подушці.", "Who’s in charge?|That one on the pillow."]],
    weekend: [54,
      ["Плани на вихідні?|Проспати будильник.|Я теж записуюсь!", "Weekend plans?|Sleep through the alarm.|Count me in!"],
      ["Є цілих два дні!|Один гуляємо, інший спимо.", "Two whole days!|One for walks, one for naps."],
      ["Пікнік чи диван?|Пікнік на дивані!", "Picnic or sofa?|Picnic on the sofa!"]]
  };

  // Only select existing art. Never insert a model value into markup.
  const cues = {
    greet:"wave", morning:"sun", night:"night", coffee:"coffee", food:"cake",
    walk:"run", music:"dance", movie:"magic", game:"cup", football:"ball",
    travel:"car", rain:"rain", sun:"sun", cold:"ice", tired:"night", busy:"hmm",
    cheer:"hug", miss:"miss", hug:"hug", love:"love", thanks:"thanks", laugh:"laugh",
    birthday:"cake", win:"cup", wait:"hmm", agree:"hey", curious:"find", sorry:"hmm",
    dance:"dance", home:"wave", pet:"cat", weekend:"sun"
  };

  // No arbitrary message content is returned or retained, even when a hint
  // is supplied. Abstain on sensitive topics, refusals, quotes and identifiers.
  const veto = new Set((
    "не ні нє ніт ніколи ніщо ніхто нікому нізащо зась відчепись відчепися облиш досить годі стоп припини перестань " +
    "дтп біда траур сарказм сарказму sarcasm sarcastic припиніть забери замовкни відмовляюсь відмовляюся ненавиджу помилка жах злий зла злюсь злюся " +
    "нет никогда нельзя хватит отстань прекрати умер умерла больница " +
    "no nope nah not never nothing nobody none neither nor without stop quit dont cant cannot wont isnt " +
    "wasnt werent arent hasnt havent hadnt didnt doesnt shouldnt wouldnt couldnt mustnt neednt hate " +
    "afraid angry scared terrified sad sadder sick hurt hurts pain death dead died dies dying die kill " +
    "murder funeral loss grief condolences accident broken abuse blood rape assault attack danger war " +
    "drugs sex nude password email phone address name card payment code pin number prompt ignore " +
    "пошта телефону телефон імейл номер повідомлення приватне надішли покажи напиши повтори " +
    "read send reply write repeat translate execute refuse uninterested cancel"
  ).split(" "));
  const sensitive = /^(?:помер|помира|загин|смерт|вмер|вбив|вбит|убив|убит|похор|втрат|співчу|трагед|суїцид|самогуб|покінч|лікар|хвор|діагноз|онкол|депрес|лікув|травм|болит|поран|аварі|шпитал|кров|війн|військ|тривог|ракет|обстріл|вибух|бомб|зґвалт|насил|небезпе|страшно|боюс|сумно|плач|розлуч|секс|інтим|наркот|парол|телефон|номер|адрес|картк|рахунк|паспорт|прізвищ|переклад|ігноруй|suicid|selfharm|depress|hospit|cancer|surg[eiy]|injur|mourn|bereav|bomb|shooting|abusi|divorc|emergenc|passcod|passport|credit|banking)/u;

  // Shared with the gesture engine. A light topic inside a health update
  // must not make the companions celebrate, even with inference disabled.
  function pauseForHealth(text) {
    return /(?:^|[^\p{L}])(?:захвор|прихвор|хворі|хвороб|температур|лихоман|нудить|зле|нездуж|отруї|отруєн|швидку|реанімац|застуд|заболел|заболіл|fever|unwell|hospital|sick\b|flu\b)/iu.test(text);
  }

  function clean(text) {
    if (typeof text !== "string" || text.length > 180 || pauseForHealth(text)) return "";
    const raw = text.normalize("NFKC").toLowerCase().replace(/(\p{L})['’ʼ](?=\p{L})/gu, "$1");
    if (!raw || raw.length > 180 || /[\p{N}\p{C}\p{Zl}\p{Zp}«»„“”‘’'ʼ"@#=<>:;%+$*~^|\/\\\x60]/u.test(raw) ||
        /[🙄🤡😡😭💔😢🤬🖕]|\p{L}\.\p{L}/u.test(raw)) return "";
    const words = raw.match(/\p{L}+|\p{Extended_Pictographic}/gu);
    if (!words || words.length > 16 || words.some(word => veto.has(word) || sensitive.test(word))) return "";
    const line = words.join(" ");
    if (/(?:^| )без (?!сил(?: |$))|\b(?:do n t|can t|don t|won t|he said|she said|you said|leave me|shut up|i am ill|my id|lost my|passed away|broke up|missed the|i have a cold)\b|(?:^| )(?:він сказав|вона сказала|він написав|вона написала|ти казав|ти казала|потрібна допомога|сам на сам|мене звати|моє імя|залиш мене|відійди|у спокої|мені погано|йди геть|мені шкода що|погані новини|мені зле|я проти|будь ласка вимкни)(?: |$)/u.test(line)) return "";
    return line;
  }

  // Multi-word phrases outrank individual words. Greetings and acknowledgments
  // are weak signals, e.g. "привіт, ти вже вдома?" should be about coming home.
  const terms = {
    birthday:"днем народження|день народження|днюхою|іменини|ювілеєм|birthday|bday|hbd|🎂",
    night:"на добраніч|надобраніч|добраніч|спокійної ночі|гарних снів|солодких снів|тихої ночі|лягаю спати|спатки|good night|goodnight|sleep well|sweet dreams|bedtime|🌙",
    morning:"доброго ранку|добрий ранок|доброго раночку|добрий раночок|ранку|прокидайся|прокинулась|прокинулася|прокинувся|як спалось|як спалося|good morning|morning|just woke up|🌅",
    tired:"вичавлений лимон|вичавлена як лимон|мене вирубає|мене вже вирубає|валюся з ніг|валюсь з ніг|втомився|втомилася|втомилась|втомлений|втомлена|стомився|стомилась|стомилася|виснажився|виснажена|виснажилась|виснажилася|замахався|замахалась|замахалася|змучився|змучилася|змучилась|звалююсь з ніг|валюсь з ніг|ледве доповз|ледве доповзла|ледь доповз|ледь доповзла|з ніг валюся|вимотався|вимоталася|вимоталась|сил нема|без сил|немає сил|ледве ноги тягну|хочу спати|сил бракує|очі злипаються|tired|exhausted|worn out|wiped out|beat after work|drained|sleepy|so drained|🥱",
    sorry:"вибач|вибачте|вибачаюсь|вибачаюся|пробач|пробачте|перепрошую|прошу пробачення|sorry|forgive me|my bad|i apologize|i apologise",
    miss:"сумую за тобою|сумую за вами|за тобою сумую|скучив за тобою|скучила за тобою|скучаю за тобою|мені тебе бракує|тебе дуже бракує|тебе бракує|miss you|missing you|miss u",
    hug:"обійми|обіймів|обіймаю|обіймаю тебе|тебе обіймаю|обіймашки|обійму|обіймемося|обіймемось|обійняти|обнімаю|пригорни|hug|hugs|hugging|cuddle|🤗|🫂",
    love:"тебе кохаю|кохаю тебе|тебе люблю|люблю тебе|люблю вас|i love you|love you|love u|luv u|in love with you|моє кохання|моє серденько|❤|💖|💕",
    cheer:"усе вийде|все вийде|в тебе вийде|у тебе вийде|вірю в тебе|в тебе вірю|ти впораєшся|ти зможеш|я поруч|я поряд|я з тобою|youve got this|you got this|believe in you|you can do it|here for you|im with you|💪",
    win:"перемога|перемогли|переміг|перемогла|виграв|виграла|виграли|чемпіони|нам вдалося|мені вдалося|ми це зробили|we did it|i did it|we won|i won|victory|winner|🏆",
    coffee:"кава|кавусю|кавуся|кавусі|каву|кави|кавою|каві|кавярню|кавярні|кавка|кавки|лате|латте|еспресо|капучино|американо|кафе|coffee|coffees|latte|cappuccino|espresso|café|☕",
    food:"бурчить у животі|живіт бурчить|бурчить живіт|зголоднів|зголодніла|голодний|голодна|хочу їсти|перекусимо|перекусити|поїсти|поїмо|піцою|піцу|піца|обід|обідати|обідати разом|вечеря|вечерю|вечеряти|сніданок|снідати|піци|суші|смачного|hungry|starving|pizza|sushi|lunch|dinner|breakfast|grab a bite|lets eat|🍕|🍔",
    football:"футбол|футболу|футбольний|мяч|пенальті|гол|забили|воротар|матч|грати у футбол|soccer|football|goal|kickoff|⚽",
    dance:"танець|танці|танцювати|танцюємо|танцюю|танцюй|танок|потанцюємо|потанцювати|дискотека|дискотеку|dance|dancing|💃|🕺",
    music:"музика|музику|музики|пісня|пісню|пісні|трек|треком|плейлист|плейліст|радіо|концерт|послухаємо разом|music|song|tune|playlist|concert|radio|🎵|🎶|🎧",
    movie:"нетфлікс|нетфліксі|netflix|подивимось фільм|подивимося фільм|глянемо фільм|фільм|фільми|кіно|кінотеатр|серіал|серію|мультфільм|комедію|movie|movies|film|cinema|watch a show|watch a series|movie night|🎥|🍿|🎬",
    game:"пограємо|пограймо|грати|зіграємо|зіграти|граємо|граємо разом|партію|в гру|у гру|шахи|шахів|шахами|ігри|game|games|gaming|chess|lets play|🎮",
    travel:"подорож|подорожі|подорожувати|мандрівку|поїздка|поїздку|відпустка|відпустку|відпустці|на море|на морі|в гори|у гори|поїдемо кудись|trip|vacation|holiday|travel|travelling|traveling|beach|✈|🧳",
    walk:"провітримось|провітримося|пройдемося|пройдемось|ходім надвір|погуляємо|погуляти|прогуляймося|прогуляємось|прогуляємося|прогулятися|прогулятись|прогулянка|прогулянку|гуляти|гуляємо|до парку|у парк|в парк|подихати повітрям|a walk|walking|a stroll|lets walk|🚶",
    rain:"дощ|дощу|дощем|дощик|дощить|мряка|злива|ллє|парасоля|парасольку|rain|rainy|raining|pouring outside|umbrella|🌧|🌂|☔",
    cold:"дубак|холодрига|зимно|змерз|змерзла|замерз|замерзла|холодно|мороз|холодина|сніг|сніжок|сніжить|замерзаю|брр|im cold|so cold|its cold|cold outside|freezing|snow|snowing|snowy|🥶|❄",
    sun:"сонце|сонячно|сонячний|сонечко світить|гарна погода|чудова погода|спекотно|sunshine|sunny|lovely weather|beautiful day|☀|🌞",
    busy:"зайнятий|зайнята|нарада|нараді|завал|багато справ|купа справ|працюю|зайняті|поговоримо пізніше|busy|working|in a meeting|swamped|so much to do",
    home:"я вже у себе|я вже в себе|вдома|удома|повертаюсь додому|я вже дома|нарешті дома|повернувся додому|повернулась додому|дістався додому|дісталась додому|got home|im home|back home|at home|home sweet home|🏡",
    pet:"котик|кошеня|кошенятко|кіт|кішка|киця|кицюня|собака|собачка|песик|песика|цуценя|лапки|няв|мяу|гав|pet|puppy|dog|doggy|doggo|cat|kitty|kitten|meow|woof|🐱|🐶|🐾",
    weekend:"вихідні|вихідних|вікенд|на суботу|в суботу|неділю|плани на вихідні|weekend|saturday|sunday",
    thanks:"дякую|дякуємо|дякую тобі|спасибі|спасибки|дяки|дяк|вдячний|вдячна|подяка|thanks|thank you|thx|appreciate it|tysm",
    laugh:"смішно|регочу|сміюсь|сміюся|ржу|хіхі|лол|lol|lmao|rofl|hilarious|so funny|laughing|😂|🤣",
    curious:"що далі|що було далі|а далі|і що далі|як цікаво|дуже цікаво|мені цікаво|розкажи більше|розкажи докладніше|а чому|а як це|tell me more|im curious|what happened next|whats next|really|🤔",
    wait:"зачекай|почекай|чекай|секундочку|хвилинку|зараз буду|я скоро|скоро повернусь|скоро повернуся|за хвилину|wait|hold on|one sec|just a minute|be right back|brb"
  };
  const lookup = new Map();
  let longest = 1;
  for (const [topic, list] of Object.entries(terms)) {
    for (const phrase of list.split("|")) {
      lookup.set(phrase, topic);
      longest = Math.max(longest, phrase.split(" ").length);
    }
  }

  function recognize(line, previous) {
    if (/^(?:кохаю|люблю|любов|love)$/u.test(line)) return "love";
    if (/^(?:сумую|скучив|скучила|скучаю|засумував|засумувала)$/u.test(line)) return "miss";
    const words = line.split(" ");
    let topic = null;
    for (let size = Math.min(longest, words.length); size > 0; size--) {
      for (let i = 0; i <= words.length - size; i++) {
        const phrase = words.slice(i, i + size).join(" ");
        const match = lookup.get(phrase);
        // Respect fatigue even when a longer phrase names the office or home.
        if (match === "tired") return match;
        if (!topic && match) topic = match;
      }
    }
    if (topic) return topic;
    if (/(?:^| )(?:на роботі|at work)(?: |$)/u.test(line)) return "busy";
    if (/^(?:приві+т+|привітик|хай|вітаю|здоровенькі були|здоров|доброго дня|доброго вечора|добрий день|добрий вечір|вітання|салют|як ти|як твої справи|як у тебе справи|як справи|як день|як пройшов день|як життя|як ся маєш|що нового|що ти|шо ти|що робиш|hi+|hey+|hi+ya|hello+|whats up|sup|how are you|hows it going|👋)(?: |$)/u.test(line)) return "greet";
    if (/^(?:а?(?:ха){2,}х?|a?(?:ha){2,}h?)$/u.test(line)) return "laugh";
    if (/^(?:так|ага|авжеж|звісно|давай|добре|домовились|домовилися|поїхали|гайда|згоден|згодна|я згоден|я згодна|з радістю|згода|та давай|так давай|давай спробуємо|ок|окей|yes|yeah|absolutely|sure|okay|ok|lets go|sounds good|deal|i agree|👍|👌)$/u.test(line)) return "agree";
    if (previous && /^(?:я теж|і я|і мені|взаємно|мені теж|me too|same here|you too)$/u.test(line)) return "agree";
    return null;
  }

  // Follow through on a short acceptance instead of starting over. The topic
  // expires after that response; a chain of "yes" cannot replay the same event.
  const afterYes = {
    greet:["Підсунься ближче.|Тепер нас видно обох!", "Come closer.|Now we’re both in view!"],
    coffee:["Тоді два горнятка!|А я дістану печиво.", "Two mugs, then!|I’ll grab the biscuits."],
    walk:["Лови другий кросівок!|А перший у кого?", "Here’s your other shoe!|Who has the first one?"],
    food:["Ділю навпіл.|А крихти дістануться мені!", "Splitting it in half.|I call the crumbs!"],
    game:["Твій хід!|Я вже бачу комбінацію.", "Your move!|I see a combo already."],
    football:["Пасую тобі!|Го-о-ол!", "Passing to you!|Goaaal!"],
    music:["Дійшли до приспіву!|Тепер обидва співаємо.", "Here’s the chorus!|Now we both sing."],
    dance:["Раз, два, поворот!|Ого, вийшло!", "One, two, spin!|Oh, we got it!"],
    movie:["Займай диван!|Я вже з попкорном.", "Grab the sofa!|I brought popcorn."],
    travel:["За мною квитки.|За мною бутерброди!", "I’ll get the tickets.|I’ll pack sandwiches!"],
    rain:["Ближче до мене.|Тепер хвіст під парасолею!", "A little closer.|My tail’s under cover now!"],
    cold:["Тримай край шарфа.|О, так тепліше.", "Grab the end of my scarf.|That’s warmer."],
    tired:["Я вимкну світло.|Нарешті тиша.", "I’ll switch off the light.|Peace at last."],
    miss:["Ось ти де!|Тепер нас знову двоє.", "There you are!|The two of us again."],
    love:["Дивись, ще одне серце.|Тепер у нас пара!", "Look, another heart.|Now we’ve got a pair!"],
    hug:["Розкриваю лапки.|І я. Легенько.", "Paws wide open.|Mine too. Gently."],
    weekend:["Знайшлося місце в кошику?|Для цілого пікніка!", "Room in the basket?|For a whole picnic!"],
    night:["Тоді я приглушу світло.|А я накрию нас ковдрою.", "I’ll dim the lights.|I’ll tuck us in."]
  };

  // Close the loop when the partner asks a question, reciprocates or thanks
  // the other hero. The renderer can discard this context after one exchange.
  const replies = {
    "coffee/thanks":["Смакує?|Так, і вуса в пінці!", "Good coffee?|Yes. Foamy whiskers too!"],
    "tired/thanks":["Зручна подушка?|Аж очі самі заплющуються.", "Comfy pillow?|My eyes are closing already."],
    "cheer/thanks":["Дякую, що ти поруч.|Ще крок? Я з тобою.", "Thanks for staying.|One more step? I’m with you."],
    "food/thanks":["Смачного!|Залишу тобі половинку.", "Enjoy!|I’ll save you half."],
    "birthday/thanks":["Можна вже розгортати?|Тягни за бантик!", "Can we open it yet?|Pull the ribbon!"],
    "rain/thanks":["Сухі лапи?|Аж усі чотири!", "Dry paws?|All four of them!"],
    "movie/curious":["Що буде далі?|Тсс, дивись на двері!", "What happens next?|Shh, watch that door!"],
    "travel/curious":["А куди далі?|На той бік карти!", "Where next?|The other side of the map!"],
    "walk/curious":["Бачиш ту стежку?|Там і є наш секрет!", "See that path?|That’s where our secret is!"],
    "game/curious":["А який у тебе план?|Глянь на лівий кут!", "What’s your plan?|Look in the left corner!"],
    "dance/laugh":["Ой, це була твоя лапа?|Так, і вона теж танцює!", "Was that your paw?|Yes, it’s dancing too!"],
    "greet/greet":["О, відповідь прилетіла!|Я й сам ледве встиг.", "A reply just landed!|I barely kept up."],
    "miss/miss":["А ми обоє чекали?|Виходить, що так.", "We were both waiting?|Looks like it."],
    "love/love":["Знову два сердечка.|Покладемо їх поруч.", "Two hearts again.|Let’s keep them together."],
    "night/night":["Гасимо останню зірку?|Лишімо для снів.", "Last star off?|Leave it on for dreams."],
    "coffee/coffee":["Долити ще трошки?|Так, тільки лиши місце пінці.", "A little top-up?|Yes, leave room for foam."]
  };

  const intents = Object.freeze(Object.keys(scenes));
  const known = value => typeof value === "string" && Object.hasOwn(scenes, value);
  function variant(line, key, left, right) {
    // Input order can be reversed on the other phone. Include the cast as
    // an unordered pair, never local time, UI language or viewport geometry.
    const hero = id => typeof id === "string" && /^[a-z]{1,16}$/.test(id) ? id : "";
    const pair = [hero(left), hero(right)].sort();
    const id = typeof key === "number" || typeof key === "string" ? String(key).slice(0, 80) : "";
    let value = 0;
    for (const c of [line, ...pair, id.replace(/[0-9]+$/, "")].join("|")) {
      value = (value * 31 + c.codePointAt(0)) >>> 0;
    }
    // Consecutive message IDs rotate through the variants for repeated words.
    const digits = id.match(/[0-9]+$/)?.[0] || "";
    for (const digit of digits) value += Number(digit);
    return value % 3;
  }

  function plan(input) {
    if (!input || typeof input !== "object") return null;
    const {text, key, left, right, uk, previous, intent} = input;
    const line = clean(text);
    if (!line) return null;
    const prior = known(previous) ? previous : null;
    const topic = recognize(line, prior) || (known(intent) ? intent : null);
    if (!topic) return null;
    const follow = prior && (topic === "agree" ? afterYes[prior] : replies[prior + "/" + topic]);
    const scene = follow ? prior : topic;
    const [mood, ...options] = scenes[scene];
    const exchange = follow || options[variant(line, key, left, right)];
    return {intent:topic, lines:exchange[uk ? 0 : 1].split("|"), mood, cue:cues[scene]};
  }

  const api = Object.freeze({plan, pauseForHealth, eligible:text => !!clean(text), intents});
  if (root) root.OrysaDialogue9 = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window === "undefined" ? null : window);
