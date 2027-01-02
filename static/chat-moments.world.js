// All catalog data stays on the device. Look up full turns, not substrings in a conversation.
window.OrysaLivingWorld = ({wordKey,moods,motion,uk,closed}) => {
  const t=(a,b)=>uk?a:b;
  const items={"symbols": "💌 💘 💝 💖 💗 💓 💞 💕 💟 ❣️ ❤️ 🩷 🧡 💛 💚 💙 🩵 💜 🤎 🖤 🩶 🤍 💋 💯 💥 💫 💦 💨 💬 🗨️ 🗯️ 💭 💤 ♈ ♉ ♊ ♋ ♌ ♍ ♎ ♏ ♐ ♑ ♒ ♓ ⛎", "pets": "🐵 🐒 🦍 🦧 🐶 🐕 🦮 🐩 🐺 🦊 🦝 🐱 🐈 🦁 🐯 🐅 🐆 🐴 🫎 🫏 🐎 🦄 🦓 🦌 🦬 🐮 🐂 🐃 🐄 🐷 🐖 🐗 🐽 🐏 🐑 🐐 🐪 🐫 🦙 🦒 🐘 🦣 🦏 🦛 🐭 🐁 🐀 🐹 🐰 🐇 🐿️ 🦫 🦔 🦇 🐻 🐨 🐼 🦥 🦦 🦨 🦘 🦡 🐾 🦃 🐔 🐓 🐣 🐤 🐥 🐦 🐧 🕊️ 🦅 🦆 🦢 🦉 🦤 🪶 🦩 🦚 🦜 🪽 🪿 🐸 🐊 🐢 🦎 🐍 🐲 🐉 🦕 🦖 🐳 🐋 🐬 🦭 🐟 🐠 🐡 🦈 🐙 🐚 🪸 🪼 🐌 🦋 🐛 🐜 🐝 🪲 🐞 🦗 🪳 🕷️ 🕸️ 🦂 🦟 🪰 🪱 🦠", "plants": "💐 🌸 💮 🪷 🏵️ 🌹 🥀 🌺 🌻 🌼 🌷 🪻 🌱 🪴 🌲 🌳 🌴 🌵 🌾 🌿 ☘️ 🍀 🍁 🍂 🍃 🪹 🪺 🍄", "food": "🍇 🍈 🍉 🍊 🍋 🍌 🍍 🥭 🍎 🍏 🍐 🍑 🍒 🍓 🫐 🥝 🍅 🫒 🥥 🥑 🍆 🥔 🥕 🌽 🌶️ 🫑 🥒 🥬 🥦 🧄 🧅 🥜 🫘 🌰 🫚 🫛 🍞 🥐 🥖 🫓 🥨 🥯 🥞 🧇 🧀 🍖 🍗 🥩 🥓 🍔 🍟 🍕 🌭 🥪 🌮 🌯 🫔 🥙 🧆 🥚 🍳 🥘 🍲 🫕 🥣 🥗 🍿 🧈 🧂 🥫 🍱 🍘 🍙 🍚 🍛 🍜 🍝 🍠 🍢 🍣 🍤 🍥 🥮 🍡 🥟 🥠 🥡 🦀 🦞 🦐 🦑 🦪 🍦 🍧 🍨 🍩 🍪 🎂 🍰 🧁 🥧 🍫 🍬 🍭 🍮 🍯 🍼 🥛 ☕ 🫖 🍵 🍶 🍾 🍷 🍸 🍹 🍺 🍻 🥂 🥃 🫗 🥤 🧋 🧃 🧉 🧊", "things": "🥢 🍽️ 🍴 🥄 🫙 🏺 🔇 🔈 🔉 🔊 📢 📣 📯 🔔 🔕 📱 📲 ☎️ 📞 📟 📠 🔋 🪫 🔌 💻 🖥️ 🖨️ ⌨️ 🖱️ 🖲️ 💽 💾 💿 📀 🧮 🎥 🎞️ 📽️ 🎬 📺 📷 📸 📹 📼 🔍 🔎 🕯️ 💡 🔦 🏮 🪔 📔 📕 📖 📗 📘 📙 📚 📓 📒 📃 📜 📄 📰 🗞️ 📑 🔖 🏷️ 💰 🪙 💴 💵 💶 💷 💸 💳 🧾 💹 ✉️ 📧 📨 📩 📤 📥 📦 📫 📪 📬 📭 📮 🗳️ ✏️ ✒️ 🖋️ 🖊️ 🖌️ 🖍️ 📝 💼 📁 📂 🗂️ 📅 📆 🗒️ 🗓️ 📇 📈 📉 📊 📋 📌 📍 📎 🖇️ 📏 📐 ✂️ 🗃️ 🗄️ 🗑️ 🔒 🔓 🔏 🔐 🔑 🗝️ 🔨 🪓 ⛏️ ⚒️ 🛠️ 🪃 🏹 🛡️ 🪚 🔧 🪛 🔩 ⚙️ 🗜️ ⚖️ 🦯 🔗 ⛓️ 🪝 🧰 🧲 🪜 ⚗️ 🧪 🧫 🧬 🔬 🔭 📡 🩹 🩼 🩺 🩻 🚪 🛗 🪞 🪟 🛏️ 🛋️ 🪑 🚽 🪠 🚿 🛁 🪤 🪒 🧴 🧷 🧹 🧺 🧻 🪣 🧼 🫧 🪥 🧽 🧯 🛒 🧿 🪬 🗿 🪧 🪪", "travel": "🌍 🌎 🌏 🌐 🗺️ 🗾 🧭 🏔️ ⛰️ 🌋 🗻 🏕️ 🏖️ 🏜️ 🏝️ 🏞️ 🏟️ 🏛️ 🏗️ 🧱 🪨 🪵 🛖 🏘️ 🏚️ 🏠 🏡 🏢 🏣 🏤 🏥 🏦 🏨 🏩 🏪 🏫 🏬 🏭 🏯 🏰 💒 🗼 🗽 ⛪ 🕌 🛕 🕍 ⛩️ 🕋 ⛲ ⛺ 🌁 🌃 🏙️ 🌄 🌅 🌆 🌇 🌉 ♨️ 🎠 🛝 🎡 🎢 💈 🎪 🚂 🚃 🚄 🚅 🚆 🚇 🚈 🚉 🚊 🚝 🚞 🚋 🚌 🚍 🚎 🚐 🚑 🚒 🚓 🚔 🚕 🚖 🚗 🚘 🚙 🛻 🚚 🚛 🚜 🏎️ 🏍️ 🛵 🦽 🦼 🛺 🚲 🛴 🛹 🛼 🚏 🛣️ 🛤️ 🛢️ ⛽ 🛞 🚨 🚥 🚦 🛑 🚧 ⚓ 🛟 ⛵ 🛶 🚤 🛳️ ⛴️ 🛥️ 🚢 ✈️ 🛩️ 🛫 🛬 🪂 💺 🚁 🚟 🚠 🚡 🛰️ 🚀 🛸 🛎️ 🧳", "sky": "🌑 🌒 🌓 🌔 🌕 🌖 🌗 🌘 🌙 🌚 🌛 🌜 🌡️ ☀️ 🌝 🌞 🪐 ⭐ 🌟 🌠 🌌 ☁️ ⛅ ⛈️ 🌤️ 🌥️ 🌦️ 🌧️ 🌨️ 🌩️ 🌪️ 🌫️ 🌬️ 🌀 🌈 🌂 ☂️ ☔ ⛱️ ⚡ ❄️ ☃️ ⛄ ☄️ 🔥 💧 🌊", "play": "🎃 🎄 🎆 🎇 ✨ 🎈 🎉 🎊 🎋 🎍 🎎 🎏 🎐 🎑 🧧 🎀 🎁 🎗️ 🎟️ 🎫 🎖️ 🏆 🏅 🥇 🥈 🥉 ⚽ ⚾ 🥎 🏀 🏐 🏈 🏉 🎾 🥏 🎳 🏏 🏑 🏒 🥍 🏓 🏸 🥊 🥋 🥅 ⛳ ⛸️ 🎣 🤿 🎽 🎿 🛷 🥌 🎯 🪀 🪁 🎱 🔮 🪄 🎮 🕹️ 🎰 🎲 🧩 🧸 🪅 🪩 🪆 ♠️ ♥️ ♦️ ♣️ ♟️ 🃏 🀄 🎴 🎭 🖼️ 🎨 🧵 🪡 🧶 🪢 🎼 🎵 🎶 🎙️ 🎚️ 🎛️ 🎤 🎧 📻 🎷 🪗 🎸 🎹 🎺 🎻 🪕 🥁 🪘 🪇 🪈", "wardrobe": "👓 🕶️ 🥽 🥼 🦺 👔 👕 👖 🧣 🧤 🧥 🧦 👗 👘 🥻 🩱 🩲 🩳 👙 👚 🪭 👛 👜 👝 🛍️ 🎒 🩴 👞 👟 🥾 🥿 👠 👡 🩰 👢 🪮 👑 👒 🎩 🎓 🧢 🪖 ⛑️ 📿 💄 💍 💎"};
  const titles={
    food:t("Смаколики","Food"),pets:t("Тварини","Animals"),plants:t("Рослини","Plants"),
    travel:t("Подорожі","Travel"),sky:t("Небо","Sky"),play:t("Дозвілля","Play"),
    wardrobe:t("Стиль","Style"),things:t("Речі","Things"),symbols:t("Знаки","Symbols"),gifts:t("Сюрпризи","Surprises")
  };
  const inventory=[], bySign=new Map();
  const clean=s=>s.replaceAll("\ufe0f","").replace(/\s+/gu,"");
  for(const [group,label] of Object.entries(titles)) {
    const cells=(group==="gifts"?items.things:items[group]).split(" ");
    for (const glyph of cells) {
      const wrapped=group==="gifts";
      const sign=(wrapped?"🎁":"")+glyph;
      const item={group,glyph,wrapped,sign,label,index:inventory.length};
      inventory.push(item);
      bySign.set(clean(sign),item);
    }
  }
  // Three different openings. The response determines both acting and the item's fate.
  const routes=[
    ["Лови","Catch",[
      ["Спіймав","Caught it","chase",8],["Назад","Back to you","serve",4],
      ["Сховаю","I'll hide it","hideout",30],["Промах","Missed it","found",45]]],
    ["Для тебе","For you",[
      ["Дякую","Thank you","meet",11],["Це мені","For me","cheer",40],
      ["Ділимось","Let's share","serve",10],["Збережу","I'll keep it","comfort",17]]],
    ["Вгадай що","Guess what",[
      ["Покажи","Show me","found",37],["Сюрприз","Surprise","cheer",2],
      ["Вже бачу","I see it","greet",48],["Дай підказку","Give me a hint","hideout",31]]]
  ];
  // Each language has three exchanges, each with an invitation and four possible answers.
  // Index by meaning so that a reply can switch languages without losing the object.
  const exchanges=new Map();
  const starters=new Map(), answers=routes.map(()=>new Map());
  function register(code,lines) {
    exchanges.set(code,lines);
    lines.forEach(([opening,...options],r)=>{
      starters.set(wordKey(opening),r);
      options.forEach((line,j)=>answers[r].set(wordKey(line),j));
    });
  }
  ["uk","en"].forEach((code,i)=>register(code,routes.map(row=>[row[i],...row[2].map(a=>a[i])])));
  for(const row of `
es|Atrapa|Lo atrapé|Te lo devuelvo|Lo voy a esconder|Se me escapó|Para ti|Gracias|Para mí|Vamos a compartirlo|Me lo quedo|Adivina qué|Enséñamelo|Sorpresa|Ya lo veo|Dame una pista
de|Fang|Gefangen|Zurück zu dir|Ich verstecke es|Daneben|Für dich|Danke|Für mich|Lass uns teilen|Ich behalte es|Rate mal|Zeig es mir|Überraschung|Ich sehe es|Gib mir einen Tipp
fr|Attrape|Je l'ai eu|Je te le renvoie|Je vais le cacher|Je l'ai raté|Pour toi|Merci|Pour moi|On partage|Je le garde|Devine quoi|Montre-moi|Surprise|Je le vois|Donne-moi un indice
pt|Pega|Peguei|De volta pra você|Vou esconder|Deixei escapar|Para você|Obrigado|Pra mim|Vamos dividir|Vou ficar com isso|Adivinha só|Me mostra|Surpresa|Estou vendo|Me dá uma dica
it|Prendi|Preso|Te lo rimando|Lo nascondo|Mi è sfuggito|Per te|Grazie|Per me|Dividiamolo|Lo tengo|Indovina cosa|Fammi vedere|Sorpresa|Lo vedo|Dammi un indizio
pl|Łap|Mam to|Oddaję ci|Schowam to|Nie udało mi się złapać|Dla ciebie|Dziękuję|Dla mnie|Podzielmy się|Zatrzymam to|Zgadnij co|Pokaż mi|Niespodzianka|Widzę to|Daj mi wskazówkę
zh|接住|接到了|还给你|我把它藏起来|没接住|给你|谢谢你|给我的吗|我们一起分享吧|我留着了|猜猜是什么|给我看看|惊喜|我看到了|给我点提示
ja|受け取って|受け取ったよ|返すね|隠しちゃうね|取り損ねた|君にあげる|ありがとう|私に|分けよう|取っておくね|何だと思う|見せて|サプライズ|見えたよ|ヒントをちょうだい
ko|받아|받았어|다시 너한테|숨겨 둘게|놓쳤어|너에게 줄게|고마워|나한테|나눠 갖자|내가 간직할게|뭔지 맞혀 봐|보여 줘|깜짝 선물이야|보여|힌트 좀 줘
hi|पकड़ो|पकड़ लिया|तुम्हें वापस देता हूँ|इसे छिपा दूँगा|छूट गया|तुम्हारे लिए|धन्यवाद|मेरे लिए|चलो बाँट लेते हैं|मैं इसे रख लूँगा|बताओ क्या है|मुझे दिखाओ|अचानक उपहार|मुझे दिख रहा है|एक इशारा दो
ar|التقط|أمسكت به|أعيده إليك|سأخفيه|فاتني|لك|شكرا لك|لي أنا|لنتقاسمه|سأحتفظ به|خمن ما هذا|أرني|مفاجأة|أراه|أعطني تلميحا
he|תפוס|תפסתי|בחזרה אליך|אני אחביא את זה|פספסתי|בשבילך|תודה לך|בשבילי|בוא נתחלק|אשמור את זה|נחש מה|תראה לי|הפתעה|אני רואה את זה|תן לי רמז
fa|بگیر|گرفتمش|پس میدم بهت|قایمش می کنم|از دستم رفت|برای تو|ممنونم|برای من|بیا تقسیمش کنیم|نگهش می دارم|حدس بزن چیه|نشونم بده|غافلگیری|می بینمش|یه راهنمایی کن
ur|پکڑو|پکڑ لیا|تمہیں واپس دیتا ہوں|میں اسے چھپا دوں گا|ہاتھ سے نکل گیا|تمہارے لیے|شکریہ|میرے لیے|آؤ بانٹ لیں|میں اسے رکھوں گا|بوجھو کیا ہے|مجھے دکھاؤ|اچانک تحفہ|مجھے نظر آ رہا ہے|کوئی اشارہ دو
tr|Yakala|Yakaladım|Geri sana atıyorum|Saklayacağım|Kaçırdım|Senin için|Teşekkürler|Benim için mi|Paylaşalım|Bende kalsın|Bil bakalım|Bana göster|Sürpriz|Görüyorum|Bana bir ipucu ver
id|Tangkap|Dapat|Kukembalikan padamu|Akan kusembunyikan|Terlewat|Untukmu|Terima kasih|Untukku|Ayo berbagi|Akan kusimpan|Coba tebak|Tunjukkan padaku|Kejutan|Aku melihatnya|Beri aku petunjuk
vi|Bắt lấy|Bắt được rồi|Trả lại cho bạn|Mình sẽ giấu nó|Bắt hụt rồi|Tặng bạn|Cảm ơn|Cho mình à|Cùng chia nhé|Mình giữ nhé|Đoán xem là gì|Cho mình xem|Bất ngờ chưa|Mình thấy rồi|Gợi ý cho mình đi
ru|Лови|Поймал|Возвращаю тебе|Спрячу это|Не поймал|Для тебя|Спасибо|Мне|Давай поделимся|Оставлю себе|Угадай что|Покажи мне|Сюрприз|Вижу|Дай подсказку
bn|ধরো|ধরেছি|তোমাকে ফেরত দিলাম|লুকিয়ে রাখব|ধরতে পারিনি|তোমার জন্য|ধন্যবাদ|আমার জন্য|চলো ভাগ করে নিই|আমি এটা রেখে দেব|বলো তো কী|আমাকে দেখাও|চমক|দেখতে পাচ্ছি|একটু ইঙ্গিত দাও
nl|Vang|Gevangen|Terug naar jou|Ik ga het verstoppen|Gemist|Voor jou|Dank je|Voor mij|Laten we delen|Ik hou het|Raad eens|Laat zien|Verrassing|Ik zie het|Geef me een hint
sv|Fånga|Jag tog den|Tillbaka till dig|Jag gömmer den|Jag missade|Till dig|Tack|Till mig|Vi delar|Jag behåller den|Gissa vad|Visa mig|Överraskning|Jag ser den|Ge mig en ledtråd
cs|Chytej|Mám to|Vracím ti to|Schovám to|Uteklo mi to|Pro tebe|Děkuju|Pro mě|Rozdělíme se|Nechám si to|Hádej co|Ukaž mi to|Překvapení|Vidím to|Dej mi nápovědu
el|Πιάσε|Το έπιασα|Σου το επιστρέφω|Θα το κρύψω|Το έχασα|Για σένα|Ευχαριστώ|Για μένα|Ας το μοιραστούμε|Θα το κρατήσω|Μάντεψε τι|Δείξε μου|Έκπληξη|Το βλέπω|Δώσε μου ένα στοιχείο
th|รับนะ|รับได้แล้ว|ส่งคืนให้เธอ|จะซ่อนไว้|รับไม่ทัน|ให้เธอ|ขอบคุณ|ให้ฉันเหรอ|แบ่งกันเถอะ|ฉันจะเก็บไว้|ทายสิว่าอะไร|ให้ฉันดูหน่อย|เซอร์ไพรส์|เห็นแล้ว|ขอคำใบ้หน่อย
sw|Daka|Nimeidaka|Nakurudishia|Nitaificha|Imenipita|Kwa ajili yako|Asante|Kwa ajili yangu|Tugawane|Nitaiweka|Bahatisha ni nini|Nionyeshe|Mshangao|Naiona|Nipe kidokezo
ro|Prinde|Am prins|Îți dau înapoi|Îl voi ascunde|L-am ratat|Pentru tine|Mulțumesc|Pentru mine|Hai să împărțim|Îl păstrez|Ghici ce|Arată-mi|Surpriză|Îl văd|Dă-mi un indiciu
hu|Kapd el|Elkaptam|Vissza neked|Elrejtem|Elvétettem|Neked|Köszönöm|Nekem|Osztozzunk rajta|Megtartom|Találd ki|Mutasd meg|Meglepetés|Látom|Adj egy tippet
da|Grib|Jeg greb den|Tilbage til dig|Jeg gemmer den|Jeg missede den|Til dig|Tak|Til mig|Lad os dele|Jeg beholder den|Gæt hvad|Vis mig|Overraskelse|Jeg kan se den|Giv mig et hint
pa|ਫੜੋ|ਫੜ ਲਿਆ|ਤੈਨੂੰ ਵਾਪਸ ਦਿੰਦਾ ਹਾਂ|ਮੈਂ ਇਹ ਲੁਕਾ ਲਵਾਂਗਾ|ਹੱਥੋਂ ਨਿਕਲ ਗਿਆ|ਤੇਰੇ ਲਈ|ਧੰਨਵਾਦ|ਮੇਰੇ ਲਈ|ਆਓ ਵੰਡ ਲਈਏ|ਮੈਂ ਇਹ ਰੱਖ ਲਵਾਂਗਾ|ਬੁੱਝੋ ਕੀ ਹੈ|ਮੈਨੂੰ ਦਿਖਾਓ|ਅਚਾਨਕ ਤੋਹਫ਼ਾ|ਮੈਨੂੰ ਦਿਸ ਰਿਹਾ ਹੈ|ਕੋਈ ਇਸ਼ਾਰਾ ਦਿਓ
mr|पकड|पकडलं|तुला परत देतो|मी ते लपवेन|हुकलं|तुझ्यासाठी|धन्यवाद|माझ्यासाठी|वाटून घेऊया|मी ते ठेवेन|ओळख काय आहे|मला दाखव|अचानक भेट|मला दिसतंय|एखादी खूण सांग
te|పట్టుకో|పట్టుకున్నాను|నీకు తిరిగి ఇస్తున్నాను|దాచి పెడతాను|చేజారింది|నీ కోసం|ధన్యవాదాలు|నా కోసం|పంచుకుందాం|నేను ఉంచుకుంటాను|ఏంటో ఊహించు|నాకు చూపించు|ఆశ్చర్యం|నాకు కనిపిస్తోంది|ఒక సూచన ఇవ్వు
ta|பிடி|பிடித்துவிட்டேன்|உனக்கே திருப்பித் தருகிறேன்|ஒளித்து வைப்பேன்|தவறவிட்டேன்|உனக்காக|நன்றி|எனக்கா|பகிர்ந்து கொள்வோம்|நானே வைத்துக்கொள்கிறேன்|என்னவென்று ஊகி|எனக்குக் காட்டு|ஆச்சரியம்|தெரிகிறது|ஒரு குறிப்பு கொடு
gu|પકડ|પકડી લીધું|તને પાછું આપું છું|હું એને છુપાવીશ|હાથમાંથી છૂટી ગયું|તારા માટે|આભાર|મારા માટે|ચાલ વહેંચી લઈએ|હું એ રાખીશ|ધાર તો શું છે|મને બતાવ|આશ્ચર્ય|મને દેખાય છે|એક સંકેત આપ
kn|ಹಿಡಿ|ಹಿಡಿದೆ|ಮತ್ತೆ ನಿನಗೆ|ನಾನು ಬಚ್ಚಿಡುತ್ತೇನೆ|ತಪ್ಪಿಹೋಯಿತು|ನಿನಗಾಗಿ|ಧನ್ಯವಾದಗಳು|ನನಗಾ|ಹಂಚಿಕೊಳ್ಳೋಣ|ನಾನು ಇಟ್ಟುಕೊಳ್ಳುತ್ತೇನೆ|ಏನೆಂದು ಊಹಿಸು|ತೋರಿಸು|ಅಚ್ಚರಿ|ಕಾಣುತ್ತಿದೆ|ಒಂದು ಸುಳಿವು ಕೊಡು
ml|പിടിക്കൂ|കിട്ടി|തിരിച്ച് നിനക്ക്|ഞാൻ ഒളിപ്പിക്കാം|കൈവിട്ടുപോയി|നിനക്കായി|നന്ദി|എനിക്കോ|പങ്കിടാം|ഞാൻ സൂക്ഷിക്കാം|എന്താണെന്ന് ഊഹിക്കൂ|കാണിക്കൂ|അത്ഭുതം|കാണാം|ഒരു സൂചന തരൂ
ms|Tangkap|Dah tangkap|Kembali kepada awak|Saya akan sembunyikan|Terlepas|Untuk awak|Terima kasih|Untuk saya|Jom kongsi|Saya akan simpan|Cuba teka|Tunjukkan pada saya|Kejutan|Saya nampak|Beri saya petunjuk
tl|Saluhin mo|Nasalo ko|Balik sa iyo|Itatago ko|Hindi ko nasalo|Para sa iyo|Salamat|Para sa akin|Paghatian natin|Akin na lang|Hulaan mo|Patingin|Sorpresa|Kita ko|Bigyan mo ako ng pahiwatig
ps|ونیسه|ومې نیوه|بېرته تا ته|پټوم یې|راڅخه خطا شو|ستا لپاره|مننه|زما لپاره|راځه ووېشو|ساتم یې|اټکل وکړه څه دي|راوښیه|حیرانتیا|وینم یې|یوه نښه راکړه
be|Лаві|Злавіў|Назад табе|Я схаваю|Не злавіў|Для цябе|Дзякуй|Мне|Давай падзелімся|Пакіну сабе|Адгадай што|Пакажы|Сюрпрыз|Бачу|Дай падказку
bg|Хвани|Хванах го|Обратно към теб|Ще го скрия|Изпуснах го|За теб|Благодаря|За мен|Да го разделим|Ще го запазя|Познай какво|Покажи ми|Изненада|Виждам го|Подскажи ми
sk|Chytaj|Chytil som to|Späť k tebe|Schovám to|Ušlo mi to|Pre teba|Ďakujem|Pre mňa|Rozdeľme si to|Nechám si to|Hádaj čo|Ukáž mi|Prekvapenie|Vidím to|Daj mi nápovedu
sl|Ujemi|Ujel sem|Nazaj k tebi|Skril bom|Zgrešil sem|Zate|Hvala|Zame|Razdeliva si|Obdržal bom|Ugani kaj|Pokaži mi|Presenečenje|Vidim|Daj mi namig
hr|Hvataj|Uhvatio sam|Vraćam ti|Sakrit ću|Promašio sam|Za tebe|Hvala|Za mene|Podijelimo|Zadržat ću|Pogodi što|Pokaži mi|Iznenađenje|Vidim|Daj mi neki trag
mk|Фаќај|Го фатив|Ти го враќам|Ќе го скријам|Го испуштив|За тебе|Благодарам|За мене|Да го поделиме|Ќе го задржам|Погоди што|Покажи ми|Изненадување|Го гледам|Дај ми знак
lt|Gaudyk|Pagavau|Atgal tau|Paslėpsiu|Nepagavau|Tau|Ačiū|Man|Pasidalinkime|Pasiliksiu|Spėk kas|Parodyk|Staigmena|Matau|Duok užuominą
lv|Ķer|Noķēru|Atpakaļ tev|Paslēpšu|Nenoķēru|Tev|Paldies|Man|Sadalīsim|Paturēšu|Uzmini kas|Parādi man|Pārsteigums|Redzu|Dod mājienu
et|Püüa|Sain kätte|Tagasi sulle|Peidan ära|Läks mööda|Sulle|Aitäh|Mulle|Jagame|Jätan endale|Arva ära|Näita mulle|Üllatus|Ma näen|Anna vihje
fi|Ota kiinni|Sain kiinni|Takaisin sinulle|Piilotan sen|Meni ohi|Sinulle|Kiitos|Minulle|Jaetaan|Pidän sen|Arvaa mitä|Näytä minulle|Yllätys|Näen sen|Anna vihje
no|Ta imot|Jeg tok den|Tilbake til deg|Jeg gjemmer den|Jeg bommet|Til deg|Takk|Til meg|La oss dele|Jeg beholder den|Gjett hva|Vis meg|Overraskelse|Jeg ser den|Gi meg et hint
is|Gríptu|Ég greip það|Aftur til þín|Ég fel það|Ég missti af því|Fyrir þig|Takk|Fyrir mig|Skiptum því á milli okkar|Ég geymi það|Giskaðu á hvað|Sýndu mér|Óvænt gjöf|Ég sé það|Gefðu mér vísbendingu
fo|Tak ímóti|Eg tók ímóti|Aftur til tín|Eg goymi tað burtur|Eg rakti ikki|Til tín|Takk fyri|Til mín|Lat okkum býta|Eg varðveiti tað|Git hvat|Vís mær|Óvæntað gáva|Eg síggi tað|Gev mær eina ábending
fy|Fang|Ik ha it fongen|Werom nei dy|Ik sil it ferstopje|Ik miste it|Foar dy|Tankewol|Foar my|Lit ús diele|Ik hâld it|Ried ris wat|Lit my sjen|Ferrassing|Ik sjoch it|Jou my in oanwizing
lb|Fänk|Ech hunn et gefaangen|Zréck bei dech|Ech verstoppen et|Ech hunn et verpasst|Fir dech|Merci|Fir mech|Deele mer et|Ech behalen et|Rot mol wat|Weis mir et|Iwwerraschung|Ech gesinn et|Gëff mir en Hiweis
yi|כאַפּ|איך האָב עס געכאַפּט|צוריק צו דיר|איך וועל עס באַהאַלטן|איך האָב עס פֿאַרפֿעלט|פֿאַר דיר|אַ דאַנק|פֿאַר מיר|לאָמיר זיך טיילן|איך וועל עס האַלטן|טרעף וואָס|ווײַז מיר|אַ חידוש|איך זע עס|גיב מיר אַ רמז
ga|Beir air|Rug mé air|Ar ais chugat|Cuirfidh mé i bhfolach é|Chaill mé é|Duitse|Go raibh maith agat|Domsa|Roinnimis é|Coinneoidh mé é|Tomhais céard|Taispeáin dom|Iontas|Feicim é|Tabhair leid dom
cy|Dal hwn|Fe wnes i ei ddal|Nôl atat ti|Bydda i'n ei guddio|Methais i|I ti|Diolch|I mi|Gad inni rannu|Bydda i'n ei gadw|Dyfala beth|Dangos i mi|Syrpreis|Dw i'n ei weld|Rho gliw i mi
gd|Glac e|Ghlac mi e|Air ais thugad|Falaichidh mi e|Chaill mi e|Dhutsa|Tapadh leat|Dhomhsa|Roinnidh sinn e|Cumaidh mi e|Tomhais dè|Seall dhomh|Iongnadh|Chì mi e|Thoir dhomh boillsgeadh
ca|Agafa|Ho he agafat|T'ho torno|Ho amagaré|Se m'ha escapat|Per a tu|Gràcies|Per a mi|Compartim-ho|M'ho quedaré|Endevina què|Ensenya-m'ho|Sorpresa|Ho veig|Dona'm una pista
gl|Colle|Collino|Devolvocho|Vouno agochar|Escapoume|Para ti|Grazas|Para min|Imos compartilo|Quedo con el|Adiviña que|Amósamo|Sorpresa|Véxoo|Dáme unha pista
eu|Hartu|Harrapatu dut|Zuri bueltan|Ezkutatuko dut|Ihes egin dit|Zuretzat|Eskerrik asko|Niretzat|Banatu dezagun|Gorde egingo dut|Asmatu zer|Erakutsi|Ezustekoa|Ikusten dut|Eman pista bat
mt|Aqbad|Qbadtu|Lura għandek|Se naħbih|Ħarabni|Għalik|Grazzi|Għalija|Ejja naqsmuh|Se nżommu|Aqta' xiex|Urini|Sorpriża|Qed narah|Agħtini ħjiel
sq|Kape|E kapa|Përsëri te ti|Do ta fsheh|Më shpëtoi|Për ty|Faleminderit|Për mua|Ta ndajmë|Do ta mbaj|Gjeje çfarë|Ma trego|Surprizë|E shoh|Më jep një shenjë
hy|Բռնիր|Բռնեցի|Հետ եմ տալիս|Կթաքցնեմ|Չբռնեցի|Քեզ համար|Շնորհակալություն|Ինձ համար|Եկ կիսենք|Ինձ կպահեմ|Գուշակիր ինչ|Ցույց տուր|Անակնկալ|Տեսնում եմ|Մի հուշում տուր
ka|დაიჭირე|დავიჭირე|უკან გიბრუნებ|დავმალავ|ვერ დავიჭირე|შენთვის|მადლობა|ჩემთვის|გავიყოთ|შევინახავ|გამოიცანი რა|მაჩვენე|სიურპრიზი|ვხედავ|მინიშნება მომეცი
az|Tut|Tutdum|Sənə qaytarıram|Gizlədəcəyəm|Tuta bilmədim|Sənin üçün|Çox sağ ol|Mənim üçün|Gəl paylaşaq|Saxlayacağam|Tap görüm nədir|Mənə göstər|Sürpriz|Görürəm|Mənə ipucu ver
kk|Қағып ал|Қағып алдым|Саған қайтарамын|Жасырып қоямын|Ұстай алмадым|Саған|Рақмет|Маған|Бөлісейік|Өзіме қалдырамын|Тапшы не екенін|Көрсетші|Тосынсый|Көріп тұрмын|Бір белгі берші
ky|Карма|Кармадым|Кайра сага|Жашырып коём|Кармай албай калдым|Сага|Рахмат|Магабы|Бөлүшөлү|Өзүмө калтырам|Билесиңби эмне|Мага көрсөт|Сюрприз|Көрүп турам|Бир аз кыйытчы
uz|Ushla|Ushladim|Yana senga|Yashirib qoʻyaman|Ushlay olmadim|Senga|Rahmat|Mengami|Boʻlishaylik|Oʻzimga olib qolaman|Topchi nima|Menga koʻrsat|Syurpriz|Koʻryapman|Biroz ishora qil
tg|Бигир|Гирифтам|Боз ба ту|Пинҳон мекунам|Гирифта натавонистам|Барои ту|Ташаккур|Барои ман|Биё тақсим кунем|Барои худ нигоҳ медорам|Тахмин кун чист|Нишонам деҳ|Ғофилгирӣ|Мебинам|Як ишора кун
tk|Tut|Tutdum|Ýene saňa|Gizlärin|Tutabilmedim|Seniň üçin|Sag bol|Maňamy|Paýlaşaly|Özümde saklaryn|Nämedigini bilsene|Maňa görkez|Sowgat|Görýärin|Bir yşarat et
mn|Бариарай|Барилаа|Буцаагаад чамд|Нуучихъя|Алдчихлаа|Чамд|Баярлалаа|Надад уу|Хувааж авъя|Өөртөө үлдээе|Юу болохыг таагаарай|Надад үзүүлээч|Гэнэтийн бэлэг|Харж байна|Жаахан сэжүүр өгөөч
ne|समात|समातेँ|फेरि तिमीलाई|लुकाउँछु|समात्न सकिनँ|तिम्रो लागि|धन्यवाद|मेरो लागि हो|बाँडौँ|म राख्छु|के हो भन त|मलाई देखाऊ|अचम्मको उपहार|देख्दै छु|अलिकति सङ्केत देऊ
si|අල්ලන්න|අල්ලගත්තා|ආපහු ඔයාට|මම හංගන්නම්|අල්ලගන්න බැරි වුණා|ඔයාට|ස්තූතියි|මටද|අපි බෙදා ගමු|මම තියාගන්නම්|මොකක්ද කියලා හිතන්න|මට පෙන්නන්න|පුදුම තෑග්ගක්|මට පේනවා|ඉඟියක් දෙන්න
or|ଧର|ଧରିଲି|ପୁଣି ତୁମକୁ|ମୁଁ ଲୁଚାଇ ଦେବି|ଧରି ପାରିଲିନି|ତୁମ ପାଇଁ|ଧନ୍ୟବାଦ|ମୋ ପାଇଁ|ଚାଲ ବାଣ୍ଟିନେବା|ମୁଁ ରଖିବି|କଣ କୁହ ତ|ମୋତେ ଦେଖାଅ|ଚମତ୍କାର ଉପହାର|ମୁଁ ଦେଖୁଛି|ଟିକେ ସଙ୍କେତ ଦିଅ
as|ধৰা|ধৰিলোঁ|আকৌ তোমালৈ|লুকুৱাই থম|ধৰিব নোৱাৰিলোঁ|তোমাৰ বাবে|ধন্যবাদ|মোৰ বাবে|ভগাই লওঁ আহা|মই ৰাখিম|কি কোৱাচোন|মোক দেখুওৱা|অপ্ৰত্যাশিত উপহাৰ|দেখিছোঁ|অলপ ইংগিত দিয়া
sd|پڪڙ|پڪڙيم|وري توکي|لڪائي ڇڏيندس|پڪڙي نه سگهيس|تنهنجي لاءِ|مهرباني|منهنجي لاءِ|اچ ته ورهايون|مان رکي ڇڏيندس|ٻڌاءِ ته ڇا آهي|مون کي ڏيکار|اوچتو تحفو|ڏسان پيو|ڪو اشارو ڏي
my|ဖမ်းလိုက်|ဖမ်းမိပြီ|မင်းဆီပြန်ပို့မယ်|ဖွက်ထားမယ်|ဖမ်းမမိဘူး|မင်းအတွက်|ကျေးဇူးတင်ပါတယ်|ငါ့အတွက်လား|မျှယူကြမယ်|ငါသိမ်းထားမယ်|ဘာလဲမှန်းကြည့်|ပြပါဦး|အံ့ဩစရာပဲ|မြင်ပြီ|သဲလွန်စလေးပေးပါ
km|ចាប់យក|ចាប់បានហើយ|ឱ្យអ្នកវិញ|ខ្ញុំនឹងលាក់វា|ចាប់មិនបានទេ|សម្រាប់អ្នក|អរគុណ|សម្រាប់ខ្ញុំឬ|តោះចែកគ្នា|ខ្ញុំនឹងទុកវា|ទាយមើលថាជាអ្វី|បង្ហាញខ្ញុំមើល|កាដូភ្ញាក់ផ្អើល|ខ្ញុំឃើញហើយ|ប្រាប់តម្រុយបន្តិច
lo|ຈັບເອົາ|ຈັບໄດ້ແລ້ວ|ສົ່ງຄືນໃຫ້ເຈົ້າ|ຂ້ອຍຈະເຊື່ອງມັນ|ຈັບບໍ່ໄດ້|ສຳລັບເຈົ້າ|ຂອບໃຈ|ສຳລັບຂ້ອຍບໍ|ມາແບ່ງກັນ|ຂ້ອຍຈະເກັບໄວ້|ລອງທາຍເບິ່ງ|ເອົາໃຫ້ຂ້ອຍເບິ່ງ|ຂອງຂວັນພິເສດ|ຂ້ອຍເຫັນແລ້ວ|ບອກໃບ້ແດ່
eo|Kaptu|Mi kaptis ĝin|Ree al vi|Mi kaŝos ĝin|Mi maltrafis|Por vi|Dankon|Por mi|Ni dividu ĝin|Mi konservos ĝin|Divenu kio|Montru al mi|Surprizo|Mi vidas ĝin|Donu al mi indikon
af|Vang|Ek het dit gevang|Terug na jou|Ek sal dit wegsteek|Ek het dit gemis|Vir jou|Dankie|Vir my|Kom ons deel|Ek hou dit|Raai wat|Wys my|Verrassing|Ek sien dit|Gee my 'n leidraad
zu|Bamba|Ngikubambile|Ngikubuyisela kuwe|Ngizokufihla|Ngikuphuthile|Okwakho|Ngiyabonga|Okwami|Asabelane|Ngizokugcina|Qagela ukuthi yini|Ngibonise|Isimanga|Ngiyakubona|Nginike umkhondo
xh|Bamba|Ndikubambile|Ndikubuyisela kuwe|Ndiza kukufihla|Ndikuphosile|Okwakho|Enkosi|Okwam|Masabelane|Ndiza kukugcina|Qikelela ukuba yintoni|Ndibonise|Ummangaliso|Ndiyakubona|Ndinike umkhondo
yo|Gbà|Mo ti mú un|Ó padà sọ́dọ̀ rẹ|Màá fi í pamọ́|Mi ò mú un|Fún ọ|O ṣeun|Fún mi|Jẹ́ ká pín in|Màá pa á mọ́|Gboju ohun tó jẹ́|Fi hàn mí|Ìyàlẹ́nu|Mo rí i|Fún mi ní àmì kan
ig|Jide|Ejidere m ya|Ọ laghachiri gị|Aga m ezo ya|Ejideghị m ya|Maka gị|Ị meela|Maka m|Ka anyị kee ya|Aga m edobe ya|Tụlee ihe ọ bụ|Gosi m|Ihe ịtụnanya|Ahụrụ m ya|Nye m obere nkọwa
ha|Kama|Na kama shi|Ya koma gare ka|Zan ɓoye shi|Na kasa kamawa|Gare ka|Na gode|Gare ni|Mu raba|Zan ajiye shi|Ka yi hasashen menene|Nuna mini|Abin mamaki|Na gan shi|Ba ni ɗan haske
am|ያዝ|ያዝኩት|ወደ አንተ ተመለሰ|እደብቀዋለሁ|አመለጠኝ|ለአንተ|አመሰግናለሁ|ለእኔ|እንካፈል|አስቀምጠዋለሁ|ምን እንደሆነ ገምት|አሳየኝ|ድንገተኛ ስጦታ|አየሁት|ትንሽ ፍንጭ ስጠኝ
so|Qabo|Waan qabtay|Adigaan kuu celinayaa|Waan qarin doonaa|Waan seegay|Adiga kuu gaar ah|Mahadsanid|Aniga miyaa|Aan wadaagno|Waan haysanayaa|Bal qiyaas waxa ay tahay|I tus|Wax lala yaabo|Waan arkaa|Tilmaan yar i sii
mg|Raiso|Azoko|Averiko aminao|Hafeniko|Tsy azoko|Ho anao|Misaotra|Ho ahy ve|Andao hifampizara|Hotehiriziko|Vinavinao hoe inona|Asehoy ahy|Tsy nampoizina|Hitako|Omeo famantarana kely aho
rw|Fata|Nabifashe|Ndabigusubije|Nzabihisha|Byancitse|Ni ibyawe|Murakoze|Ni ibyanjye|Tugabane|Nzabibika|Keka icyo ari cyo|Nyereka|Impano itunguranye|Ndabibona|Mpa akantu kamfasha gukeka
sn|Bata|Ndachibata|Ndochidzorera kwauri|Ndichachiviga|Chandipotsa|Chako|Mazvita|Changu here|Ngatigovane|Ndichachichengeta|Fembera kuti chii|Ndiratidze|Chishamiso|Ndiri kuchiona|Ndipe kakunongedza
ht|Kenbe|M pran l|M voye l tounen ba ou|M ap kache l|M rate l|Pou ou|Mèsi|Pou mwen|Ann pataje l|M ap kenbe l|Devine kisa|Montre m|Sipriz|M wè l|Ban m yon ti endis
mi|Hopukina|Kua mau i ahau|Ka whakahoki atu ki a koe|Ka huna e au|I hapa ahau|Māu|Ngā mihi|Māku rānei|Me tiritiri tāua|Ka puritia e au|Whakapaetia he aha|Whakaaturia mai|He ohorere|Kei te kite au|Hōmai he tīwhiri
haw|E hopu|Ua paʻa iaʻu|Hoʻi hou iā ʻoe|E hūnā ana au|Ua hala iaʻu|Nāu|Mahalo|Naʻu anei|E kaʻana like kāua|E mālama au ia mea|E koho mai he aha|E hōʻike mai|He mea pūʻiwa|ʻIke au ia mea|E hāʻawi mai i kōkua iki
sm|Puʻe|Ua ou maua|Toe foʻi atu ia te oe|O le a ou nanā|Na ou misia|Mo oe|Faʻafetai|Mo aʻu ea|Ta vaelua|O le a ou teuina|Mate mai po o le ā|Faʻaali mai|O se mea e ofo ai|Ua ou vaʻai i ai|Aumai se faʻailo
jv|Tampanen|Wis tak tangkep|Bali menyang kowe|Tak delikake|Ora ketangkep|Kanggo kowe|Matur nuwun|Kanggo aku|Ayo dibagi|Tak simpen|Coba bedheken apa|Tuduhna aku|Kejutan|Aku weruh|Wenehana aku pitunjuk
su|Téwak|Katéwak|Dipulangkeun ka anjeun|Badé disumputkeun|Teu katéwak|Kanggo anjeun|Hatur nuhun|Kanggo abdi|Hayu urang babagi|Badé disimpen|Cik tebak naon|Tingalikeun ka abdi|Kejutan|Katingali ku abdi|Pasihan abdi pituduh
ceb|Dawata|Nadakpan nako|Ibalik nako nimo|Itago nako|Wala nako madakpi|Para nimo|Salamat|Para nako|Magbahin ta|Ako ning tipigan|Tagna unsa ni|Ipakita nako|Sorpresa|Nakita nako|Hatagi ko og timailhan
ku|Bigire|Min girt|Dîsa ji te re|Ez ê veşêrim|Min negirt|Ji te re|Spas|Ji min re|Em parve bikin|Ez ê biparêzim|Texmîn bike çi ye|Nîşanî min bide|Diyariya ji nişka ve|Ez dibînim|Nîşaneyekê bide min
`.trim().split("\n")) {
    const [code,...words]=row.split("|");
    register(code,routes.map((_,r)=>words.slice(5*r,5*r+5)));
  }
  function propScene(item,r,j) {
    const [a,b,action,code]=routes[r][2][j];
    return {id:"gift-"+item.index+"-"+r+"-"+j,uk:a,en:b,a:"box",b:moods[code].b,prop:"box",
      item,action,mood:moods[code],glyph:item.glyph,part:1};
  }
  function propTurn(raw,context) {
    if (context?.intent?.startsWith("item/")) {
      const [,idx,r]=context.intent.split("/");
      const j=answers[r].get(wordKey(raw));
      if(j!==undefined) return result(propScene(inventory[idx],r,j),context);
    }
    const match=raw.trim().match(/^(.{1,60}?)\s+([^\p{L}\s]{1,15})[!?]*$/u);
    if (!match) return;
    const r=starters.get(wordKey(match[1]));
    const item=bySign.get(clean(match[2].replace(/[!?]+$/g,"")));
    if (!item||r===undefined) return;
    return {cue:{id:"box"},intent:"item/"+item.index+"/"+r,item};
  }
  // No raw chat text enters the generated SVG. Glyphs must come from the built-in catalog.
  function token(glyph,wrapped=false) {
    const symbol=wrapped?"🎁":glyph;
    return '<text x="0" y="14" text-anchor="middle" font-size="38" font-family="Apple Color Emoji,Segoe UI Emoji,Noto Color Emoji,sans-serif">'+symbol+'</text>';
  }
  const symbols={"apple": "🍎", "bag": "👜", "banana": "🍌", "bee": "🐝", "bell": "🔔", "bike": "🚲", "blanket": "🛏", "boat": "⛵", "book": "📖", "boot": "🥾", "bread": "🍞", "brush": "🖌", "camera": "📷", "candle": "🕯", "car": "🚗", "carrot": "🥕", "castle": "🏰", "cheese": "🧀", "cherry": "🍒", "chess": "♟", "cloud": "☁", "compass": "🧭", "cookie": "🍪", "croissant": "🥐", "crown": "👑", "dice": "🎲", "drum": "🥁", "duck": "🦆", "egg": "🥚", "fish": "🐟", "flower": "🌷", "gem": "💎", "glasses": "👓", "glove": "🧤", "guitar": "🎸", "hat": "🎩", "key": "🔑", "kite": "🪁", "lamp": "💡", "leaf": "🍃", "lens": "🔍", "letter": "💌", "map": "🗺", "melon": "🍉", "mic": "🎤", "milk": "🥛", "mirror": "🪞", "moon": "🌙", "paint": "🎨", "phone": "📱", "pillow": "🛌", "pizza": "🍕", "plane": "✈", "popcorn": "🍿", "rainbow": "🌈", "ring": "💍", "rocket": "🚀", "scarf": "🧣", "shell": "🐚", "shoe": "👟", "sled": "🛷", "snow": "❄", "soup": "🍲", "tea": "🍵", "ticket": "🎟", "train": "🚂", "umbrella": "☂", "watch": "⌚"};
  const library=[], openings=new Map();
  const equal=(line,word)=>wordKey(line)===wordKey(word);
  const is=(raw,pair)=>equal(raw,pair[0])||equal(raw,pair[1]);
  for (const block of `
@Ранковий сюрприз|Morning surprise|Кава в ліжко?|Coffee in bed?|Вгадай яку|Guess my order|coffee|serve
З корицею|With cinnamon|Ти мене знаєш|You know me|heart|meet|10
Потрійну|Triple shot|Я тепер ракета|I'm a rocket now|rocket|chase|28
З морозивом|With ice cream|Сніг у чашці|Snow in a cup|ice|found|40
З молоком|With milk|А де вуса?|Where's my mustache?|milk|greet|04
Чорну|Black|Тепер я бачу світ|I can see again|sun|cheer|51
З круасаном|With a croissant|Ділимо навпіл|Let's split it|croissant|meet|16
Без кофеїну|Decaf|Тоді ще посплю|Back to sleep then|pillow|hideout|91
Дві чашки|Two cups|Одну тобі|One for you|coffee|serve|13
У термосі|In a flask|Ходімо на світанок|Let's catch sunrise|sun|chase|07
З сердечком|With a heart|Фото на пам'ять|Take a picture|camera|found|17
@Дощ удвох|Rain for two|У нас дощ|It's raining here|Бери парасолю|Grab an umbrella|umbrella|greet
Вона одна|Only got one|Ставай ближче|Come closer|heart|meet|12
Здуло вітром|It blew away|Наздоганяй|Go get it|umbrella|chase|26
Я в чоботях|Got my boots on|В калюжі разом|Jump in together|boot|cheer|04
Ллє як з відра|Pouring down|Сховаймось в кафе|Let's duck into a cafe|coffee|hideout|52
Вже сонце|Sun's out|Шукай веселку|Look for a rainbow|rainbow|found|41
Забув удома|Left it at home|Я винесу свою|I'll bring mine|umbrella|comfort|13
Тут гроза|It's thundering|Чекай у теплі|Stay warm inside|blanket|comfort|58
Люблю дощ|I love rain|Тоді танцюємо|Then let's dance|dance|meet|00
Чуєш краплі?|Hear the drops?|Наче барабани|Like little drums|drum|cheer|31
Вже мокрий|Already soaked|Рушник і чай|Towel and tea|tea|serve|51
@Біля моря|By the sea|Хочу на пляж|I want a beach day|Що беремо?|What do we pack?|sun|greet
М'яч|A ball|Граймо до десяти|First to ten|ball|chase|26
Плед|A blanket|Зустрінемо захід|Sunset together|blanket|meet|53
Фотоапарат|A camera|Лови хвилю|Catch that wave|camera|found|28
Капелюх|A hat|Вітер його вкрав|The wind stole it|hat|chase|40
Совок|A little shovel|Будуємо замок|Let's build a castle|castle|cheer|05
Кавун|Watermelon|Перший шматок тобі|First slice is yours|melon|serve|16
Книжку|A book|Читай мені|Read to me|book|comfort|55
Окуляри|Sunglasses|Мов кінозірки|Like movie stars|star|cheer|22
Кораблик|A toy boat|Пускаймо в плавання|Set sail|boat|chase|09
Порожню коробку|An empty box|Для мушель|For seashells|shell|found|30
@Пропажа|Lost and found|Де мої ключі?|Where are my keys?|Де вже шукав?|Where did you look?|key|greet
В кишені|In my pocket|В іншій глянь|Try the other one|key|found|48
На столі|On the table|Під книжкою|Under the book|book|found|51
На кухні|In the kitchen|Тільки не в торті|Please not in the cake|cake|hideout|01
У машині|In the car|Я перевірю сидіння|I'll check the seat|car|chase|32
Під диваном|Under the couch|Тут лише м'яч|Just a ball here|ball|found|64
Скрізь|Everywhere|А що в руці?|What's in your hand?|key|cheer|47
У рюкзаку|In my bag|Є потайна кишеня|Try the secret pocket|bag|hideout|30
Ще ніде|Nowhere yet|Я вже бачу|I can see them|key|greet|04
Біля кота|By the cat|Міняємо на рибку|Trade for a fish|fish|serve|21
У ліфті|In the elevator|Сусід знайшов|The neighbor found them|key|meet|11
@Домашній кінотеатр|Movie night|Кіно ввечері?|Movie tonight?|Який жанр?|What genre?|ticket|greet
Комедію|Comedy|Сміюсь наперед|Already laughing|popcorn|cheer|01
Жахи|Horror|Дивлюся з-під пледа|I'll watch under a blanket|blanket|hideout|71
Романтику|Romance|Свічки готові|Candles are ready|candle|meet|19
Фантастику|Sci-fi|Летимо на Марс|Off to Mars|rocket|chase|41
Детектив|Mystery|Підозрюю кота|I suspect the cat|lens|found|30
Мультик|Animation|Я за драконів|I vote dragons|fire|cheer|09
Документальне|Documentary|Про океан|About the ocean|fish|greet|37
Мюзикл|Musical|Співатимемо разом|We'll sing along|mic|meet|00
Пригоди|Adventure|Розгортай карту|Unroll the map|map|found|07
Будь-який|Anything|Спочатку попкорн|Popcorn first|popcorn|serve|06
@Пікнік|Picnic|Влаштуємо пікнік?|Picnic together?|Обирай місце|Pick a spot|bag|greet
Під яблунею|Under the apple tree|Десерт зверху|Dessert overhead|apple|found|04
Біля озера|By the lake|Пливуть качки|Here come ducks|duck|meet|12
На даху|On the roof|Почекаймо зірок|Let's wait for stars|star|comfort|38
У дворі|In the yard|Кличемо сусідів|Invite the neighbors|cake|serve|16
На галявині|In a clearing|Сплетемо вінки|Let's make flower crowns|flower|cheer|05
На балконі|On the balcony|Дві чашки чаю|Tea for two|tea|serve|52
Біля річки|By the river|Змагання корабликів|Boat race|boat|chase|26
В саду|In the garden|Бджола на варенні|Bee on the jam|bee|hideout|74
В наметі|In a tent|Вмикай ліхтар|Light the lantern|lamp|comfort|58
На килимі|On the rug|Кіт теж з нами|Cat joins us|fish|meet|01
@Космічна пошта|Space mail|Прийом, Земля|Come in Earth|Чую тебе|I hear you|rocket|greet
Ми на Місяці|On the moon|Залиште прапор|Plant a flag|flag|cheer|08
Бачу комету|I see a comet|Зніми хвіст|Snap the tail|camera|found|41
Летимо додому|Flying home|Чекаю внизу|Waiting below|heart|meet|61
Зник зв'язок|Lost signal|Блимаю світлом|Flashing a light|lamp|greet|73
У нас гості|Visitors here|Пригости тортом|Offer some cake|cake|serve|16
Зірка поруч|Star nearby|Лови сяйво|Catch the glow|star|chase|37
Холодно тут|Cold up here|Висилаю плед|Sending a blanket|blanket|comfort|13
Час обіду|Lunch time|Суп літає|Flying soup|soup|chase|01
Бачу Землю|I see Earth|Махаю тобі|Waving at you|flag|greet|17
Де вихід?|Where's the exit?|За картою праворуч|Map says right|map|found|43
@Маленький сад|Little garden|Щось проросло|Something sprouted|Що це буде?|What's growing?|leaf|found
Соняшник|Sunflower|Дивиться на сонце|Facing the sun|sun|greet|00
Яблуня|Apple tree|Чекаю на пиріг|Can't wait for pie|apple|serve|07
М'ята|Mint|Заварюй чай|Make some tea|tea|serve|55
Кактус|Cactus|Обійми на відстані|Hugs from afar|heart|greet|04
Троянда|Rose|Перша для тебе|First one's yours|flower|meet|19
Гарбуз|Pumpkin|Зробимо ліхтар|Let's carve a lantern|lamp|cheer|05
Дуб|Oak|Колись тут буде тінь|Shade someday|leaf|comfort|24
Помідор|Tomato|Час для піци|Pizza time|pizza|serve|09
Не знаю|No idea|Запитаймо бджолу|Ask the bee|bee|chase|30
Цілий ліс|A whole forest|Шукай стежку|Find the trail|map|found|41
@Ранній потяг|Early train|Їду потягом|I'm on a train|Що за вікном?|What's outside?|train|greet
Гори|Mountains|Упіймай вершину|Capture the peak|camera|found|49
Поля|Fields|Згадав літо|Reminds me of summer|sun|comfort|63
Туман|Fog|Наче в хмарі|Like a cloud|cloud|hideout|59
Море|The sea|Бачиш корабель?|See a ship?|boat|found|30
Ніч|Night|Рахуй зірки|Count the stars|star|comfort|53
Станція|A station|Я на пероні|I'm on the platform|ticket|meet|02
Дощ|Rain|Малюй на склі|Draw on the glass|heart|greet|05
Місто|City lights|Моя вулиця|That's my street|lamp|found|40
Інший потяг|Another train|Хто швидше?|Who's faster?|train|chase|26
Відображення|My reflection|Привіт красунчику|Hello handsome|mirror|greet|46
@Перший сніг|First snow|Випав сніг|It snowed|Вибігай|Come outside|snow|greet
Лови сніжку|Catch this snowball|А тепер моя|Now mine|snow|chase|04
Ліпимо сніговика|Build a snowman|Ніс готовий|Got the nose|carrot|found|01
Хочу тепла|I need warmth|Тримай какао|Here's cocoa|coffee|serve|52
Де рукавиці?|Where are my mittens?|В моїй кишені|In my pocket|glove|found|51
Слизько|It's slippery|Бери за руку|Hold my hand|heart|comfort|14
На санчата|Let's go sledding|Я штовхаю|I'll push|sled|chase|28
Янголи на снігу|Snow angels|Два поруч|Two side by side|snow|meet|10
Видно сліди|I see tracks|До чиєї нори?|Whose burrow?|lens|found|30
Замерз ніс|My nose is freezing|Ось шарф|Here's a scarf|scarf|comfort|13
Сніг тане|It's melting|Фото швидко|Quick photo|camera|chase|36
@День народження|Birthday|Сьогодні мій день|Today's my day|Загадай щось|Wish for something|cake|cheer
Мандрівку|A trip|Обирай країну|Pick a country|map|found|07
Тишу|Quiet|Задму свічки тихо|Quiet candles then|candle|comfort|53
Великий торт|A huge cake|Він за дверима|It's behind the door|cake|hideout|40
Побачитись|To see you|Вже в дорозі|Already on my way|car|chase|19
Нову гітару|A guitar|Перший концерт мій|First show for me|guitar|meet|31
Море квітів|Lots of flowers|Почну з однієї|I'll start with one|flower|serve|17
Пригоди|An adventure|Поглянь під стіл|Check under the table|key|found|30
Канікули|A vacation|Квитки твої|Tickets are yours|ticket|serve|03
Довгий сон|A long nap|Я охороняю|I'll stand guard|pillow|comfort|91
Скажу потім|I'll tell you later|Зберігаю таємницю|Secret safe with me|box|hideout|14
@Вечеря на двох|Dinner for two|Що готуємо?|What shall we cook?|Заглянь у холодильник|Check the fridge|soup|greet
Там яйця|There are eggs|Омлет на двох|Omelet for two|egg|serve|06
Лише сир|Just cheese|Миша вже тут|Mouse got here first|cheese|chase|01
Є молоко|Got milk|Робимо млинці|Let's make pancakes|milk|cheer|09
Риба|Fish|Кіт допоможе|Cat can help|fish|meet|04
Там порожньо|It's empty|Замовлю піцу|I'll order pizza|pizza|serve|51
Є овочі|Some veggies|Суп кипить|Soup's bubbling|soup|serve|52
Купа яблук|Lots of apples|Печемо пиріг|Let's bake a pie|apple|meet|05
Морозиво|Ice cream|Почнімо з десерту|Dessert first|ice|cheer|02
Торт в коробці|Cake in a box|Ось і сюрприз|Surprise revealed|cake|found|40
Гострий перець|Hot pepper|Налий води|Pour some water|fire|chase|76
@За лаштунками|Backstage|Мені на сцену|I'm going on stage|Я в першому ряду|I'm in the front row|mic|greet
Руки тремтять|Hands shaking|Дивись на мене|Look at me|heart|comfort|14
Де мікрофон?|Where's the mic?|Він у тебе|You're holding it|mic|found|47
Забув слова|Forgot my lines|Підкажу тихо|I'll whisper them|book|comfort|51
Я танцюю|I'm dancing|Лови ритм|Catch the beat|drum|cheer|28
Починаю соло|Starting my solo|Зала стихла|Room went quiet|guitar|greet|37
Темно|It's dark|Лови промінь|Follow the spotlight|lamp|found|48
Кличуть на біс|They want an encore|Виходь ще раз|Back out you go|star|chase|08
Квіти летять|Flowers flying|Злови мою|Catch mine|flower|chase|17
Все вийшло|I pulled it off|Стоячи аплодую|Standing ovation|cup|cheer|22
Заходь до мене|Come join me|Дует почався|Duet begins|mic|meet|00
@По скарб|Treasure hunt|Знайшов карту|I found a map|Що там намальовано?|What's marked on it?|map|found
Червоний хрестик|A red cross|Копаймо тут|Dig here|box|cheer|26
Острів|An island|Піднімаємо вітрила|Hoist the sails|boat|chase|27
Вежа|A tower|Шукай ключ|Find the key|key|found|30
Ліс|The woods|Куди веде стежка?|Where's the path going?|leaf|greet|31
Дракон|A dragon|Ховайся тут|Hide here|fire|hideout|74
Два серця|Two hearts|Це ж ми|That's us|heart|meet|10
Три зірки|Three stars|Чекаймо ночі|Wait till night|star|comfort|38
Коло|A circle|Нам потрібна лупа|We need a lens|lens|found|33
Моя кухня|My kitchen|Скарб у духовці|Treasure in the oven|cake|serve|01
Стара станція|An old station|Останній потяг|Last train|train|chase|36
@На зв'язку|Signal check|Ти мене чуєш?|Can you hear me?|Трохи тихо|A little faint|mic|greet
Так краще?|Better now?|Як поруч|Like you're here|heart|meet|10
Це вітер|It's the wind|Зайди в кафе|Step into a cafe|coffee|comfort|13
Перетелефоную|I'll call back|Чекатиму|I'll wait|phone|greet|56
Я шепочу|I'm whispering|Я весь увага|I'm all ears|mic|meet|31
Пишу тоді|I'll text instead|Лови листа|Catch a letter|letter|serve|16
Тут концерт|I'm at a gig|Чую барабани|I hear drums|drum|cheer|09
Я в тунелі|I'm in a tunnel|Світло попереду|Light ahead|lamp|found|51
Кіт на телефоні|Cat on my phone|Дай йому слово|Let him speak|phone|greet|01
Розряджаюсь|Battery low|Зарядка в сумці|Charger in the bag|bag|found|48
Знову зник звук|Sound cut out again|Махаю у камеру|Waving on camera|camera|greet|04
@Солодка справа|Sweet case|Зникло печиво|Cookies are missing|Назви підозрюваних|Name the suspects|lens|greet
Кіт|The cat|На вусах крихти|Crumbs on whiskers|cookie|found|01
Пес|The dog|Біжить із пакетом|Running with the bag|bag|chase|04
Малий брат|Little brother|Ховає під подушку|Under the pillow|pillow|hideout|30
Ти|You|Здаюся|I surrender|flag|greet|47
Може я|Maybe me|Зізнання прийнято|Confession accepted|cookie|serve|57
Невидимка|Invisible thief|Сліди з борошна|Flour footprints|lens|found|48
Сусід|The neighbor|Він приніс ще|He brought more|box|meet|11
Миша|A mouse|Сир теж зник|Cheese is gone too|cheese|chase|40
Вітер|The wind|Усе у дворі|All in the yard|cloud|found|42
Нікого|No one|Спечемо нове|We'll bake more|cookie|comfort|25
@Вихідний|Day off|Завтра вихідний|Day off tomorrow|Чим займемось?|What shall we do?|sun|greet
Виспимося|Sleep in|Ховаю будильник|Hiding the alarm|watch|hideout|91
Прогуляємось|Take a walk|Взувай кеди|Sneakers on|shoe|meet|54
В гори|Go hiking|Я веду|Follow me|compass|chase|21
Почитаємо|Read together|Обирай розділ|Pick a chapter|book|comfort|52
В дорогу|Road trip|Бак повний|Full tank|car|chase|28
Влаштуємо турнір|Host a tournament|Кубок чекає|Trophy awaits|cup|cheer|26
Посадимо дерево|Plant a tree|Є саджанець|Got a sapling|leaf|found|24
Сходимо на ринок|Market run|Купимо черешень|Let's buy cherries|cherry|serve|06
В гості|Visit friends|Торт з мене|Cake's on me|cake|meet|16
Нічого не будемо|Do nothing|Плед уже тут|Blanket ready|blanket|comfort|55
@Затори|Traffic jam|Стою в заторі|Stuck in traffic|Що попереду?|What's ahead?|car|greet
Качки|Ducks|Пропускаємо сім'ю|Let the family cross|duck|comfort|12
Міст|A bridge|Пливе корабель|Boat coming through|boat|found|41
Сотня машин|A hundred cars|Я зачекаю|I'll wait for you|watch|comfort|56
Кав'ярня|Coffee shop|Зроби перерву|Take a break|coffee|serve|13
Світлофор|Traffic light|Зелене нарешті|Green at last|flag|cheer|51
Весілля|A wedding|Махаємо молодим|Wave to the couple|ring|greet|00
Велосипедист|A cyclist|Він уже вдома|He's home already|bike|chase|01
Станція|A train station|Пересідай|Switch to the train|train|chase|48
Гори|Mountains|Хоч вид гарний|At least it's pretty|camera|found|57
Твій будинок|Your house|Виходжу|Coming out|heart|meet|02
@Нічні розмови|Midnight chat|Ще не сплю|Still awake|Про що думаєш?|What's on your mind?|moon|greet
Про тебе|You|Я теж тут|I'm here too|heart|meet|19
Про дитинство|Childhood|Згадай наш двір|Remember our yard|ball|comfort|63
Про роботу|Work|Залиш на ранок|Save it for morning|sun|comfort|51
Про піцу|Pizza|Мені шматочок|Save me a slice|pizza|serve|04
Про завтра|Tomorrow|Зустрінемо світанок|Catch the dawn|sun|meet|24
Про космос|Space|Порахуймо зірки|Count the stars|star|found|59
Про відпустку|Vacation|Вже пакую сумку|Packing a bag|bag|chase|07
Про пісню|A song|Награй мелодію|Play it for me|guitar|greet|31
Про іспит|An exam|Ти впораєшся|You've got this|book|comfort|25
Про сон|Sleep|Лови подушку|Catch a pillow|pillow|serve|91
@Ранкова пробіжка|Morning run|Біжимо зранку?|Run tomorrow morning?|О котрій?|What time?|shoe|greet
О п'ятій|At five|Я ще сплю|Still sleeping then|pillow|hideout|91
На світанку|At dawn|Зустрінемось на мосту|Meet on the bridge|sun|meet|07
Після кави|After coffee|Я заварю|I'll brew it|coffee|serve|09
Коли прокинусь|When I wake up|Тобто ввечері|So tonight then|moon|cheer|01
Через хвилинку|In a minute|Де кросівки?|Where's my shoe?|shoe|found|43
Рівно о сьомій|Seven sharp|Засікаю час|Starting the timer|watch|chase|26
Коли стихне дощ|When rain stops|Під хмарою чекаю|Waiting under a cloud|cloud|comfort|56
Після сніданку|After breakfast|Банан на старті|Banana at the start|banana|serve|06
Можна раніше?|Earlier maybe?|Зміню маршрут|Changing our route|map|found|32
Вже час|Right now|Наздоганяй мене|Catch up|flag|chase|28
@Книжковий клуб|Book club|Знайшла стару книжку|Found an old book|Що між сторінками?|What's between the pages?|book|found
Лист|A letter|Читай уголос|Read it aloud|letter|meet|30
Квітка|A flower|Досі пахне|Still smells sweet|flower|comfort|63
Квиток|A ticket|Це наш концерт|That was our concert|ticket|cheer|17
Карта|A map|Рушаймо|Let's set out|map|chase|09
Стара світлина|An old photo|Оце зачіска|Look at that hair|camera|found|01
Ключ|A key|Де скриня?|Where's the chest?|box|hideout|31
Листок|A leaf|Золота осінь|Golden autumn|leaf|comfort|69
Номер телефону|A phone number|Мій старий|My old number|phone|found|40
Рецепт|A recipe|До кухні|To the kitchen|soup|chase|07
Малюнок|A drawing|Домалюй сонце|Add the sun|paint|serve|05
@Таємний портрет|Secret portrait|Малюю тебе|I'm drawing you|Як я виглядаю?|How do I look?|brush|greet
Наче король|Like a king|Де корона?|Where's my crown?|crown|found|22
Мов сонце|Like sunshine|Аж зашарівся|I'm blushing|sun|meet|46
В окулярах|Wearing glasses|Тепер бачу|Now I can see|glasses|found|48
Догори дриґом|Upside down|Переверни аркуш|Turn the page around|paint|cheer|01
Дуже серйозно|Very serious|Додай усмішку|Draw a smile|brush|serve|04
У капелюсі|In a hat|Сховаю очі|Hiding my eyes|hat|hideout|45
З гітарою|With a guitar|Пора на сцену|Stage time|guitar|chase|09
Як зірка|Like a star|Роздаю автографи|Signing autographs|star|greet|28
На велосипеді|On a bike|Куди їдемо?|Where to?|bike|chase|31
Прекрасно|Beautiful|Оце залишай|Keep that one|heart|meet|12
@На валізах|Packing up|Пакую валізу|Packing my suitcase|Що забув?|What did you forget?|bag|greet
Квитки|Tickets|Перевір пошту|Check your email|letter|found|51
Окуляри|My glasses|Вони на голові|On your head|glasses|found|47
Мене|Me|Бери другу валізу|Grab another suitcase|bag|meet|04
Фотоапарат|My camera|Знімемо телефоном|Use the phone|phone|comfort|25
Купальник|A swimsuit|Купимо там|We'll buy one there|sun|comfort|57
Подушку|My pillow|Є в літаку|One on the plane|plane|serve|52
Перекус|Snacks|Тримай яблуко|Have an apple|apple|serve|13
Зубну щітку|Toothbrush|Біжу в магазин|Off to the store|shoe|chase|36
Карту|The map|Компас зі мною|I've got a compass|compass|greet|20
Нічого|Nothing|Тоді летимо|Then let's fly|plane|cheer|28
@Велопрогулянка|Bike ride|На велосипедах?|Bike ride?|Куди крутимо?|Which way?|bike|meet
До лісу|To the woods|За зеленим листком|Follow the green leaf|leaf|chase|09
До річки|To the river|Хто перший?|Race you|flag|chase|26
За місто|Out of town|Компас готовий|Compass ready|compass|found|07
На вокзал|To the station|Потяг чекає|Train's waiting|train|chase|36
За морозивом|For ice cream|Я пригощаю|My treat|ice|serve|00
До мене|To my place|Дзвоню у дзвінок|Ringing the bell|bell|greet|16
До моря|To the seaside|Там зустрінемо захід|Sunset by the sea|shell|meet|53
Без маршруту|No route|Їдемо за вітром|Follow the wind|kite|chase|54
На стадіон|To the stadium|Обганяй|Pass me|cup|cheer|08
Назад|Back home|Дощ почався|Rain just started|umbrella|hideout|40
@Змій у небі|Kite day|Запускаю змія|Flying my kite|Високо?|How high?|kite|greet
Вище хмар|Above the clouds|Бачу хвіст|I see the tail|cloud|found|41
На рівні очей|Eye level|Крок назад|Step back|shoe|greet|32
На дереві|In a tree|Листя заворушилось|Leaves are shaking|leaf|hideout|43
Біля сонця|Near the sun|Тримай окуляри|Take some shades|glasses|serve|13
Вже в космосі|In space already|Кличу ракету|Sending a rocket|rocket|chase|04
На землі|On the ground|Спробуємо разом|Let's try together|kite|comfort|25
Поряд з птахами|Beside the birds|Нові друзі|New friends|heart|meet|12
Втік|Got away|Біжу за ним|Running after it|kite|chase|36
Над твоїм вікном|Above your window|Махаю у відповідь|Waving back|flag|greet|00
Вище літака|Higher than a plane|Оце рекорд|That's a record|cup|cheer|08
@Ще одна партія|Another round|Пограємо в шахи?|Chess game?|Обирай колір|Pick a color|chess|greet
Білі|White|Твій перший хід|Your move first|chess|serve|20
Чорні|Black|Чекай сюрприз|Expect a surprise|box|hideout|26
Золоті|Gold|Забирай корону|Take the crown|crown|serve|22
Червоні|Red|Будуть шашки|Checkers then|dice|meet|01
Мені будь-який|Either one|Кидай кубик|Roll the dice|dice|found|27
Твій улюблений|Your favorite|Мій хід за тобою|I'll follow your lead|heart|meet|12
Переможні|The winning side|За кубок|For the trophy|cup|cheer|08
Як учора|Same as yesterday|Хочу реванш|I want a rematch|chess|chase|21
Зелені|Green|Шахи на траві|Chess on the grass|leaf|found|04
Сонні|Sleepy ones|Дограємо завтра|Finish tomorrow|pillow|comfort|91
@Посилка|Parcel|Прийшла посилка|Parcel arrived|Від кого?|Who sent it?|box|greet
Від мами|From Mom|Пахне пирогом|Smells like pie|apple|comfort|10
Від тебе|From you|Відкривай швидше|Open it quick|box|found|36
Від мене з минулого|From past me|Капсула часу|Time capsule|watch|found|63
Анонімна|Anonymous|Знайди записку|Look for a note|letter|hideout|30
Від друга|From a friend|Там наші фото|Our pictures inside|camera|meet|17
З моря|From the coast|Послухай мушлю|Listen to the shell|shell|comfort|53
З пекарні|From the bakery|Діставай хліб|Unwrap the bread|bread|serve|52
Від чемпіона|From a champion|Нова медаль|A new medal|cup|cheer|15
Від космонавта|From an astronaut|Зоряний камінь|Space rock|gem|found|49
Для сусіда|For the neighbor|Віднесімо йому|Let's deliver it|box|chase|16
@Невдале селфі|Selfie blooper|Робимо селфі?|Selfie together?|Усміхнись|Smile for me|camera|greet
Я моргнув|I blinked|Знімаю знов|Another take|camera|found|47
Сонце сліпить|Too bright|Ось окуляри|Here's some shades|glasses|serve|13
Хтось позаду|Someone behind us|То качка|It's a duck|duck|found|01
Вітер заважає|Too windy|Тримай капелюх|Hold your hat|hat|chase|40
Зараз чхну|About to sneeze|Рахую до трьох|Counting to three|watch|greet|36
Зроби сердечко|Make a heart|Друга половинка тут|Here's the other half|heart|meet|10
Мало світла|Too dark|Увімкну лампу|Turning on a lamp|lamp|greet|48
Я соромлюсь|I'm shy|Сховайся за квіткою|Hide behind a flower|flower|hideout|46
Я серйозний|Serious face|Тоді корону|Crown for you|crown|serve|04
Вийшло гарно|Great shot|Це в рамку|Frame this one|camera|cheer|22
@Пошук квартири|Dream apartment|Знайшли квартиру|Found an apartment|Яка вона?|What's it like?|key|found
Маленька|Tiny|Зате затишна|Cozy though|blanket|comfort|52
Велика|Huge|Можна в хованки|Great for hide and seek|box|hideout|04
Біля парку|By a park|Щоранку бігатимем|Morning runs then|shoe|chase|29
З терасою|With a terrace|Кава на двох|Coffee for two|coffee|serve|10
Світла|Bright|Квіти полюблять|Plants will love it|flower|cheer|00
Без меблів|Unfurnished|Почнемо з лампи|Start with a lamp|lamp|serve|05
З видом на море|Sea view|Чути хвилі?|Can you hear waves?|shell|meet|37
На горищі|In the attic|Шукай скарби|Look for treasure|gem|found|30
За рогом|Around the corner|Ми сусіди|We're neighbors|bell|greet|02
Як у казці|Like a fairy tale|Покажи замок|Show me the castle|castle|cheer|41
@Ночівля в наметі|Camping out|Йдемо в похід?|Camping trip?|Що несемо?|What do we carry?|bag|meet
Ліхтарик|Flashlight|Світитиму дорогу|I'll light the way|lamp|greet|14
Компас|Compass|Веди на північ|Lead us north|compass|chase|23
Фотоапарат|Camera|Полювання на метеликів|Butterfly hunt|camera|found|30
Гітару|Guitar|Концерт для лісу|Concert for the woods|guitar|cheer|09
Теплі речі|Warm clothes|Плед на двох|One shared blanket|blanket|comfort|52
Провізію|Food|Пригощай яблуком|Share an apple|apple|serve|06
Прапорець|Little flag|На вершину|To the summit|flag|cheer|08
Карту|Map|Короткий шлях тут|Shortcut here|map|found|48
Дощовики|Raincoats|Сховаємось від зливи|Shelter from rain|umbrella|hideout|58
Тільки рюкзак|Just a backpack|Ділимо вантаж|Share the load|bag|meet|13
@Лист у майбутнє|Future letter|Пишу в майбутнє|Writing to the future|Що передати?|What should I say?|letter|greet
Ми щасливі|We're happy|Запечатую серцем|Sealed with a heart|heart|meet|00
Хочу подорожей|I want to travel|Вкладу карту|Map enclosed|map|serve|24
Пам'ятай літо|Remember summer|Додаю мушлю|Adding a shell|shell|comfort|63
Мрій сміливо|Dream big|Намалюю ракету|Drawing a rocket|rocket|cheer|05
До зустрічі|See you there|Поставимо дату|Set a date|watch|meet|38
Все вийде|It'll work out|Сховаю до весни|Save it till spring|flower|hideout|25
Відкрий за рік|Open in a year|Замикаю коробку|Locking the box|key|hideout|07
Збережи цей день|Keep this day|Додаю фото|Photo included|camera|found|17
Бережи себе|Take care|Додам теплий шарф|Adding a warm scarf|scarf|comfort|13
Ми переможемо|We'll win|Побачимось на фініші|See you at the finish|cup|chase|21
@Перший робочий день|First day at work|Перший день на роботі|First day at work|Як команда?|How's the team?|bag|greet
Привітні|Friendly|Знайшов друзів|New friends already|heart|meet|16
Люблять каву|Coffee fans|Ти на місці|You'll fit right in|coffee|serve|01
Мовчать|Quiet|Дай їм час|Give them time|watch|comfort|56
Жартують|Funny|Запиши найкраще|Save the best one|book|found|04
Ще шукаю офіс|Still finding the office|Який поверх?|Which floor?|map|found|43
Дуже швидкі|So fast|Наздоженеш|You'll catch up|shoe|chase|25
Влаштували свято|They threw a party|Торт є?|Is there cake?|cake|cheer|02
Працюють з дому|Remote|Увімкни камеру|Camera on|camera|greet|31
Самі музиканти|All musicians|Готуй барабан|Get the drum|drum|cheer|09
Трохи страшно|A little scary|Напиши в перерві|Text me on your break|phone|comfort|18
@Музика в дорозі|Road playlist|Вмикаю музику|Putting music on|Який настрій?|What's the vibe?|guitar|greet
Для танців|Dance mood|Перший рух твій|You lead|dance|meet|04
Швидкий|Fast|Тримай ритм|Keep up|drum|chase|28
Спокійний|Quiet|Наче море|Like the sea|shell|comfort|53
Затишний|Cozy|Беру плед|Getting a blanket|blanket|serve|52
Романтичний|Romantic|Свічки запалені|Candles lit|candle|meet|19
Рок|Rock|Соло твоє|Take the solo|guitar|cheer|27
Сумний|Blue|Слухаю поруч|Listening with you|heart|comfort|18
Ностальгія|Nostalgic|Наші старі фото|Our old photos|camera|found|63
Караоке|Karaoke|Мікрофон тобі|Mic is yours|mic|serve|23
Сонний|Sleepy|Колискова|Lullaby time|moon|hideout|91
@Втеча з замку|Castle escape|Ми в замку|We're in a castle|Де вихід?|Where's the way out?|castle|greet
За дзеркалом|Behind the mirror|Потаємний хід|Secret passage|mirror|found|48
На вежі|In the tower|Подай сигнал|Wave the flag|flag|greet|74
Під мостом|Under the bridge|Там човен|A boat awaits|boat|chase|26
За троном|Behind the throne|Бачу корону|Found the crown|crown|found|41
У бібліотеці|In the library|Потягни книгу|Pull the book|book|hideout|30
У дворі|In the courtyard|Дракон летить|Dragon incoming|fire|chase|76
Через сад|Through the garden|За трояндами|Follow the roses|flower|meet|54
У підвалі|Downstairs|Візьми свічку|Take a candle|candle|serve|23
За брамою|Past the gate|Ключ підійшов|The key fits|key|cheer|51
Та лишаймось|Let's stay here|Влаштуємо бал|Throw a ball|dance|cheer|09
@На ярмарку|At the fair|Я на ярмарку|I'm at the fair|Що купуєш?|What are you buying?|bag|greet
Мед|Honey|Привіт від бджіл|Bees say hi|bee|greet|04
Сир|Cheese|Хліб з мене|I'll get bread|bread|serve|16
Шапку|A warm hat|Дай приміряти|Let me try it|hat|meet|30
Іграшку|A toy|Це ж ракета|That's a rocket|rocket|cheer|41
Квіти|Flowers|Сховай одну мені|Save one for me|flower|hideout|12
Фрукти|Fruit|Вибери черешні|Pick cherries|cherry|serve|06
Квиток|A ticket|Біжимо на виставу|Run to the show|ticket|chase|36
Антикваріат|Antiques|Старий годинник|A vintage watch|watch|found|37
Подарунок|A present|Я заплющу очі|I'll close my eyes|box|hideout|07
Нічого|Nothing|Просто гуляймо|Let's just stroll|shoe|meet|54
@Перша зірка|First star|Дивись на небо|Look at the sky|Що ти бачиш?|What do you see?|star|greet
Літак|A plane|Він летить до тебе|Flying your way|plane|chase|61
Місяць|The moon|Ми під одним небом|Same sky for us|moon|meet|10
Хмару|A cloud|Схожа на качку|Looks like a duck|duck|found|01
Грозу|A storm|Ходімо в дім|Let's go indoors|umbrella|hideout|58
Рожевий захід|Pink sunset|Хапай фарби|Get the paints|paint|serve|05
Веселку|Rainbow|Покажи мені|Show me|rainbow|cheer|02
Зорепад|Shooting stars|Не встиг загадати|Missed my wish|star|chase|36
Повітряного змія|A kite|То я тримаю|I'm flying it|kite|greet|04
Сузір'я|Constellation|Знайди ведмедя|Find the bear|lens|found|30
Безмежність|Infinity|Помовчимо разом|Quiet together|heart|comfort|49
@Рятуємо сніданок|Breakfast rescue|Сніданок підгорів|Breakfast burned|Що вціліло?|What survived?|fire|greet
Тост|Toast|Хрумкий як треба|Perfectly crispy|bread|cheer|01
Молоко|Milk|Беру пластівці|I'll get cereal|milk|serve|25
Яблуко|Apple|Ріжу навпіл|Splitting it|apple|meet|16
Яєчня|Eggs|Неси тарілки|Bring the plates|egg|serve|06
Кава|Coffee|День врятовано|Day saved|coffee|cheer|51
Банан|Banana|Смузі на двох|Smoothies for two|banana|meet|05
Дим|Smoke|Йдемо на повітря|Let's step outside|cloud|chase|74
Печиво|Cookies|Я бачив під столом|Saw one under the table|cookie|found|30
Кухар|The chef|Це головне|That's what matters|heart|comfort|13
Тільки настрій|Just the mood|Хутко в пекарню|Off to the bakery|croissant|chase|09
@Загублена рукавичка|Lost mitten|Загубила рукавичку|Lost my mitten|Де ти була?|Where have you been?|glove|greet
В парку|At the park|Під лавкою|Under the bench|glove|found|51
В потязі|On a train|Подзвонимо на станцію|Call the station|phone|greet|24
У пекарні|At the bakery|Поряд з хлібом|Beside the bread|bread|found|48
На ковзанці|At the rink|Лови мою|Take mine|glove|serve|13
На святі|At a party|У коробці|Inside a box|box|hideout|30
В магазині|At the store|В пакеті|In the bag|bag|found|40
В кіно|At the movies|Вона в попкорні|It's in the popcorn|popcorn|found|01
Біля річки|By the river|Качка тікає|Duck on the run|duck|chase|42
На побаченні|On a date|Зігрію долоні|I'll warm your hands|heart|meet|10
На схилі|On the hill|Мчить на санчатах|Sledding downhill|sled|chase|04
@Сусід за стіною|Next door|Хтось стукає|Someone's knocking|Це хто?|Who is it?|bell|greet
Кур'єр|Delivery guy|Піца приїхала|Pizza's here|pizza|serve|02
Друг|A friend|Став чайник|Put the kettle on|tea|meet|16
Вітер|The wind|Вікно відкрите|Window's open|cloud|found|51
Ніхто|Nobody|Дивись нижче|Look lower|lens|hideout|30
Песик|A puppy|Приніс м'яч|Brought a ball|ball|chase|04
Сусідка|Our neighbor|Позич чайну ложку|Lend her a spoon|tea|serve|13
Музикант|A musician|Ритм знайомий|Familiar beat|drum|greet|63
Мої батьки|My parents|Обійми від мене|Hugs from me|heart|meet|10
Сніг|Snow|Зима постукала|Winter knocking|snow|found|41
Ти?|Is it you?|Відчиняй|Open up|flower|cheer|07
@Риболовля|Gone fishing|Клює|Got a bite|Тягни|Reel it in|fish|chase
Золота рибка|A goldfish|Три бажання|Three wishes|star|cheer|41
Черевик|A boot|Ще один і пара|One more for a pair|boot|found|01
Гілочка|A twig|Майже дерево|Almost a tree|leaf|greet|04
Порожньо|Empty|Наллю чаю|Tea break|tea|comfort|57
Оце велетень|It's huge|Мерщій фото|Photo quick|camera|chase|42
Маленька рибка|A tiny fish|Відпусти малечу|Let it swim|fish|comfort|10
Коробка|A box|Що в ній?|What's inside it?|box|hideout|30
Ключик|A little key|Шукай замок|Find the lock|key|found|31
Стара монета|An old coin|Роздивимось ближче|Look closer|lens|found|37
Водорості|Seaweed|Схоже на перуку|Looks like a wig|leaf|cheer|01
@Поїздка навмання|Random trip|Обери напрямок|Pick a direction|Кручу глобус|Spinning the globe|map|greet
Північ|North|Бери рукавиці|Pack mittens|glove|serve|13
Південь|South|Там пальми|Palm trees ahead|sun|cheer|28
Схід|East|Назустріч світанку|Chase the dawn|sun|chase|07
Захід|West|Встигнемо до заходу|Catch the sunset|camera|found|24
До тебе|To you|Вже чекаю|Already waiting|heart|meet|19
На Місяць|To the moon|Злітаємо|Liftoff|rocket|chase|09
До бабусі|To Grandma's|Пахне хлібом|Smells like bread|bread|comfort|63
На острів|To an island|Ось наш човен|Found our boat|boat|found|41
Додому|Home|Залізай під плед|Under the blanket|blanket|comfort|52
За горизонт|Beyond the horizon|Тримай компас|Take the compass|compass|serve|23
@Секретний рецепт|Secret recipe|Дай рецепт щастя|Recipe for happiness|Беремо чашку|Take a cup|cup|greet
Додай любові|Add love|Аж через край|Overflowing|heart|meet|19
Трішки дива|Some magic|Ось зоряний пил|Here's stardust|star|serve|41
Більше сну|More sleep|Суміш готова|Mixture ready|pillow|comfort|91
Дві ложки сміху|Two spoons of laughter|Вже діє|Working already|cup|cheer|01
Краплю літа|Drop of summer|Пахне морем|Smells like the sea|shell|found|63
Додай пригод|Add adventure|Ноги самі біжать|Feet are running|shoe|chase|28
Теплий чай|Warm tea|Грій долоні|Warm your hands|tea|comfort|52
Секретний інгредієнт|Secret ingredient|Під кришкою|Under the lid|box|hideout|30
Пару вишень|Two cherries|Одна тобі|One each|cherry|meet|16
Кави|Coffee please|Подвійна порція|Double dose|coffee|serve|06
@Запізнення|Running late|Знову проспав|Overslept again|Де будильник?|Where's the alarm?|watch|greet
Під ліжком|Under the bed|Знайшов утікача|Found the escapee|watch|found|01
У телефоні|On my phone|Він теж спить|It's asleep too|phone|hideout|91
Вимкнув|Turned it off|Без коментарів|No comment|watch|greet|39
Не поставив|Forgot to set it|Подзвоню завтра|I'll call tomorrow|phone|comfort|13
На кухні|In the kitchen|Кава вже холоне|Coffee's going cold|coffee|chase|36
За вікном|Outside the window|Сонце встало|Sun's up|sun|greet|54
Не чую|Can't hear it|Зараз буде барабан|Drum incoming|drum|cheer|04
Валіза дзвенить|Suitcase ringing|Шукай під сорочкою|Under the shirt|bag|found|48
У мене вихідний|It's my day off|Спи далі|Sleep on|pillow|comfort|55
Ти ж будиш|You wake me up|Сніданок готовий|Breakfast ready|croissant|serve|10
@Свято на площі|Town festival|Чуєш музику?|Hear the music?|Біжімо на площу|Run to the square|drum|chase
Там танці|They're dancing|Бери за руку|Take my hand|dance|meet|09
Концерт|A concert|В перший ряд|Front row|mic|chase|26
Оркестр|An orchestra|Знайди барабанщика|Spot the drummer|drum|found|31
Дитячий хор|Kids singing|Аж до сліз|Moved to tears|heart|comfort|17
Парад|A parade|Махай прапорцем|Wave that flag|flag|greet|00
Там чарівник|A magician|Зник капелюх|Hat vanished|hat|hideout|40
Вуличний гурт|Street band|Слухай гітару|Listen to that guitar|guitar|meet|37
Великий торт|Big cake|Шматочок сюди|Slice over here|cake|serve|07
Караоке|Karaoke|Це твій шанс|Your moment|mic|cheer|27
То мій телефон|That's my ringtone|Відповідай|Pick it up|phone|greet|01
@Перший гол|First goal|Я у воротах|I'm in goal|Бити можна?|Can I shoot?|ball|greet
Бий праворуч|Shoot right|А я ліворуч|I'll go left|ball|chase|04
Спершу розминка|Warm up first|Одне коло|One lap|shoe|chase|29
Давай сильно|Kick hard|Відбив|Saved it|glove|cheer|08
Тільки тихо|Softly please|Ледве котиться|Barely rolling|ball|comfort|01
Після свистка|After the whistle|Чекаю сигналу|Awaiting signal|flag|greet|38
Почекай|Wait|Зав'язую шнурки|Tying my shoes|shoe|greet|56
Де м'яч?|Where's the ball?|В кущах|In the bushes|leaf|hideout|43
Бий зараз|Shoot now|М'яч у сітці|In the net|cup|cheer|28
Поміняймось|Let's switch|Тримай рукавиці|Take the gloves|glove|serve|14
Гра закінчилась|Game over|Фото команди|Team photo|camera|meet|22
@Улюблений колір|Favorite color|Обери колір|Pick one color|Я малюватиму|I'll paint|paint|greet
Жовтий|Yellow|Велике сонце|A big sun|sun|cheer|00
Синій|Blue|Човен на хвилях|Boat on the waves|boat|chase|54
Червоний|Red|Серце для тебе|Heart for you|heart|serve|19
Зелений|Green|Листочок розкрився|Leaf unfolds|leaf|found|37
Білий|White|Сліди на снігу|Footprints in snow|snow|hideout|30
Рожевий|Pink|Квіти розцвіли|Flowers blooming|flower|meet|10
Помаранчевий|Orange|Вогнище гріє|Warm campfire|fire|comfort|52
Чорний|Black|Ніч із зірками|Starry night|star|found|59
Золотий|Gold|Твоя корона|Your crown|crown|serve|22
Усі|All of them|Веселка готова|Rainbow complete|rainbow|cheer|02
@Довга дорога|Long road|Вже далеко?|Far away yet?|Подивись на карту|Check the map|map|greet
Ще сто кілометрів|Another hundred kilometers|Зробімо зупинку|Let's take a break|coffee|comfort|90
Два повороти|Two turns away|Вмикаю світло|Turning on the light|lamp|greet|38
За рогом|Around the corner|Виходжу зустрічати|Coming to meet you|heart|meet|02
Ми заблукали|We're lost|Є компас|Got a compass|compass|found|51
Вже в аеропорту|At the airport|Швидше на посадку|Boarding time|plane|chase|36
Половина шляху|Halfway|Час на перекус|Snack time|apple|serve|13
Знову затор|Traffic again|Зачекаю в кафе|I'll wait at the cafe|tea|comfort|56
Я під дверима|At your door|Сюрприз за дверима|Surprise inside|box|hideout|07
Видно фініш|Finish in sight|Піднімаю прапор|Raising the flag|flag|cheer|08
Лишився міст|One bridge left|Бачу твоє авто|I see your car|car|found|41
@Маленька перемога|Small win|Я це зробила|I pulled it off|Що вдалося?|What did you do?|star|greet
Здала іспит|Passed the exam|Твоя медаль|Your medal|cup|cheer|22
Спекла хліб|Baked bread|Скоринку мені|Save me the crust|bread|serve|06
Пробігла кілометр|Ran a kilometer|Наступний разом|Next one together|shoe|chase|29
Дочитала книгу|Finished a book|Розкажи фінал|Tell me the ending|book|meet|31
Знайшла каблучку|Found my ring|От полегшення|What a relief|ring|found|51
Вивчила пісню|Learned a song|Зіграю тобі|I'll play along|guitar|meet|09
Навчилась плавати|Learned to swim|Наввипередки з рибкою|Race the fish|fish|chase|28
Нарешті відпочила|Finally rested|Ти заслужила|You deserve it|blanket|comfort|13
Зібрала подарунок|Wrapped a present|Ховаємо під ліжко|Hide it under the bed|box|hideout|04
Перший продаж|My first sale|Це тільки початок|Just getting started|rocket|cheer|25
@Погляд у вікно|Window watch|Глянь у вікно|Look outside|Бачу рух|Something's moving|lens|found
То я|It's me|Вже відчиняю|Opening up|key|meet|02
Дивись угору|Look up|Зірка падає|Falling star|star|chase|41
Це бджола|It's a bee|Вона на квітці|On the flower|flower|found|37
Бачиш дерево?|See that tree?|Там твій змій|Your kite's up there|kite|hideout|48
Почався сніг|Snow just started|Лови сніжинку|Catch a snowflake|snow|greet|59
Їде таксі|Cab's coming|Беру валізу|Getting my bag|bag|chase|36
То тінь|It's a shadow|Увімкну світло|Turning on a light|lamp|comfort|58
Привезли піцу|Pizza's here|Поділимось|Let's share|pizza|serve|06
Поглянь на дах|Look at the roof|Прапор майорить|Flag waving|flag|cheer|00
Це дощ|That's rain|Чаю?|Tea for you?|tea|serve|52
@Добраніч удвох|Bedtime for two|Пора спати|Bedtime|Що наостанок?|One last thing?|moon|greet
Обійми|Hug me|Підсувайся ближче|Come closer|heart|meet|10
Казку|A bedtime story|Відкриваю книжку|Opening the book|book|comfort|52
Склянку води|Glass of water|Ось твоя чашка|Here's your cup|cup|serve|13
Світло|A little light|Залишу нічник|Night light stays|lamp|comfort|58
Ще хвилинку|One more minute|Час пішов|Timer starts|watch|chase|04
Секрет|A secret|Шепну на вухо|I'll whisper it|letter|hideout|46
Порахуй зорі|Count the stars|Вже загубився|Lost count|star|found|91
Поцілунок|A kiss|Лови повітряний|Blowing you one|heart|serve|19
Побажай удачі|Wish me luck|Завтра твій день|Tomorrow's yours|sun|cheer|25
Зустрінемось уві сні|Meet in a dream|Лечу до тебе|Flying to you|moon|meet|59
`.trim().slice(1).split("\n@")) {
    const [header,...lines]=block.split("\n");
    const [title,name,a,b,c,d,prop,action]=header.split("|");
    const i=library.length;
    const story={name:[title,name],open:[a,b],reply:[c,d],prop,action,index:i,branches:[]};
    for (const line of lines) {
      const [u,e,last,final,p,act,m]=line.split("|");
      story.branches.push({prompt:[u,e],end:[last,final],prop:p,action:act,mood:moods[+m]});
    }
    library.push(story);
    for (const opener of story.open) openings.set(wordKey(opener),story);
  }
  function sceneFor(story,j,part) {
    const branch=story.branches[j];
    const {action,prop}=part===1?story:branch;
    const glyph=symbols[prop], feeling=branch.mood;
    return {id:"tale-"+story.index+"-"+j+"-"+part,part,uk:story.name[0],en:story.name[1],
      a:part===1?"hey":part===2?"find":"magic",b:part===3?feeling.b:part===1?"find":"magic",
      mood:part===3?feeling:null,action,prop:glyph?"box":prop,glyph};
  }
  function result(scene,prior,intent) {
    return {scene,cue:{id:scene.b},depth:prior.depth+1,started:prior.started,intent};
  }
  function reply(raw,prior) {
    if (!prior || /🙄|🤡/.test(raw)) return;
    if(prior.intent?.startsWith("item/")) return propTurn(raw,prior);
    if(!prior.intent?.startsWith("tale/")) return;
    const [,idx,n]=prior.intent.split("/"), story=library[idx];
    const prefix="tale/"+idx+"/";
    if(n==="open" && is(raw,story.reply)) return result(sceneFor(story,0,1),prior,prefix+"choose");
    if(n==="choose") {
      const j=story.branches.findIndex(b=>is(raw,b.prompt));
      if(j>=0) return result(sceneFor(story,j,2),prior,prefix+j);
    }
    if(story.branches[n] && is(raw,story.branches[n].end)) return result(sceneFor(story,+n,3),prior);
  }
  function begin(raw) {
    if (/🙄|🤡/.test(raw)) return;
    const story=openings.get(wordKey(raw));
    if(story) return {cue:{id:"hey"},intent:"tale/"+story.index+"/open"};
    return propTurn(raw);
  }
  function shade(m,level=2) {
    const p=[.52,.76,1,1.16,1.32][level];
    return {...m,level,eyes:1+(m.eyes-1)*p,tilt:m.tilt*p,lift:m.lift*p,brows:m.brows*p,smile:m.smile*p};
  }
  function intensity(raw) {
    if(/!!|😱|🤩|😭/u.test(raw)) return 4;
    if(/[!]$/.test(raw)) return 3;
    if(/…$|\.\.\.$/.test(raw)) return 0;
    return /\.$/.test(raw)?1:2;
  }
  // Body and paw tracks can be played independently. [x, y, yaw, vertical scale percent].
  const steps=[
    [[0,3,0,92],[0,-12,0,106]], [[-6,-2,-9],[5,0,8]], [[0,6,4,90],[0,-3,-3]],
    [[-5,1,-15],[-1,-4,5]], [[6,0,12],[0,2,-7]], [[0,-5,0],[0,5,0,87]],
    [[0,1,-4],[0,-1,9]], [[-1,5,-9],[3,-9,13]], [[4,1,6],[-4,1,-6],[3,1,4]],
    [[-8,0,0],[-10,-3,11]], [[8,0,0],[10,-3,-11]], [[0,-8,11],[0,2,-2,89]],
    [[0,-3,-13],[0,-5,13],[0,-2,-10]], [[0,6,0,83],[0,5,-8,85]], [[0,2,5],[0,4,8],[0,1,-5]],
    [[-6,1,-5],[-5,-6,3],[5,-6,5],[6,1,0]], [[0,0,-8],[5,-5,0],[0,0,8]],
    [[3,0,9],[0,-11,-13],[-3,2,-5,91]], [[0,0,0,107],[0,0,0,94]],
    [[0,5,-15,90],[0,5,15,90]], [[0,-4,-8],[-3,-6,12],[0,-4,-8]],
    [[-1,2,-17],[1,2,-17]], [[0,3,0,90],[0,-7,0],[0,2,0,95],[0,-4,0]],
    [[-4,-2,-12],[0,-9,0],[4,-2,12]], [[0,-1,17],[0,-1,-17]],
    [[0,3,0,94],[0,-2,4,104]], [[-5,-4,-18],[0,2,-5,94],[5,-4,18]],
    [[-2,1,-6],[-6,4,-9,91],[-4,1,6]], [[3,-1,-8],[0,-3,9],[-3,0,-6]],
    [[0,1,0,87],[0,-9,12],[0,-7,-11]], [[3,2,-3],[8,0,3],[3,2,-3]],
    [[0,2,-12],[0,0,-4],[0,2,-12]], [[0,-3,2],[0,-6,-2],[0,-3,2]],
    [[0,-8,-3],[3,-4,13],[0,-2,1]], [[-4,0,6],[0,1,-6],[4,0,6]],
    [[0,4,-4,92],[0,-12,7],[0,3,1,91]], [[5,0,-3],[0,-7,-8],[-5,0,-3]],
    [[0,-2,0],[0,0,11],[0,3,0],[0,0,-11]], [[-2,-2,7],[2,2,7],[-2,-2,-7]],
    [[6,-1,9],[6,1,9],[6,-1,9]]
  ];
  // [left paw x, y, angle, right paw x, y, angle], mirrored rig coordinates.
  const paws=[
    [0,-19,15,0,0,0],[0,0,0,0,-19,15],[0,-24,8,0,-24,8],[8,-7,10,8,-7,10],
    [14,-8,-35,14,-8,-35],[6,-26,12,0,1,0],[0,1,0,6,-26,12],[8,-15,32,8,-15,32],
    [-6,-5,25,-6,-5,25],[0,6,0,0,6,0],[9,1,-25,9,1,-25],[13,-19,-40,0,-7,20],
    [0,-7,20,13,-19,-40],[-7,-20,-30,-7,-20,-30],[12,-12,30,-4,0,-12],
    [-4,0,-12,12,-12,30],[10,-24,5,10,-24,5],[0,-27,0,-6,-4,60],
    [-6,-4,60,0,-27,0],[5,-10,0,5,-10,0],[-3,2,50,9,-7,-50],
    [9,-7,-50,-3,2,50],[3,-22,24,2,-17,-15],[2,-17,-15,3,-22,24],
    [16,-5,-5,16,-5,-5]
  ];
  function motionFrames(step,gesture) {
    const frames=steps[step].map(([x,y,a,s=100])=>`translate(${x}px,${y}px) rotate(${a}deg) scaleY(${s/100})`);
    const pose=paws[gesture%paws.length];
    return [frames,...[0,3].map(k=>{
      const [x,y,a]=pose.slice(k,k+3);
      const peak=`translate(${x}px,${y}px) rotate(${a}deg)`;
      return gesture<paws.length?[peak,peak]:[peak,`translate(${x/2}px,${y/2}px) rotate(${a-20}deg)`,peak];
    })];
  }
  function perform(host,step,gesture) {
    if (closed()||motion.matches||document.hidden) return;
    const seq=motionFrames(step,gesture);
    const duration=720+seq[0].length*90;
    const parts=[host.querySelector(".lw-body"),...host.querySelectorAll(".lw-gesture")];
    for (const [i,frames] of seq.entries()) {
      const n=parts[i];
      if(!n) continue;
      n.getAnimations().filter(a=>a.id==="lw-act").forEach(a=>a.cancel());
      n.style.transformBox="fill-box";
      n.style.transformOrigin="center";
      n.animate(["none",...frames,"none"].map(transform=>({transform})),{duration,id:"lw-act",easing:"ease-in-out"});
    }
  }
  return {inventory,titles,routes,exchanges,propScene,sceneFor,token,library,reply,begin,
    motionFrames,perform,shade,intensity,steps,gestures:paws.length*2};
};

// The actor pair sees only newly committed turns. Keep a small, expiring topic
// in the open chat. Nothing here reads a draft, trains on history or sends text.
window.OrysaConversation = ({wordKey,languages}) => {
  const lexicon=new Map(), exact=new Map(), controls=new Set(["yes","no","later"]);
  function put(map,key,kind) {
    if (!key) return;
    if (!map.has(key)) map.set(key,new Set());
    map.get(key).add(kind);
  }
  function key(s) {
    return wordKey(s.replace(/[ʼ’`]/gu,"'")).replace(/(\p{L})\1{2,}/gu,"$1");
  }
  for(const line of `
hello|привіт|привітки|привітик|привітулі|привітики|привітос|привіточки|привєт|прівєт|привііт|привіііт|привит|здоровенькі були|доброго дня|добрий день|добрий вечір|доброго вечора|ку ку|добридень|хелоу
how|як ти|як ви|як справи|як ся маєш|як маємось|як у тебе справи|як в тебе справи|як там у тебе|як воно|як життя|шо нового|що нового|як у тебе діла|як настрій|як твій день|як минув день|як день пройшов|як пройшов день|як поживаєш|як самопочуття
okay|все добре|усе добре|все ок|усе ок|все окей|всьо ок|все гуд|в мене норм|у мене норм|та норм|та нормально|все чудово|все супер|справи добре|все шляхом|потихеньку|все чотко|все файно|усе гаразд|все гаразд
badDay|день не задався|день не вдався|важкий день|тяжкий день|день був важкий|день був важким|так собі|сьогодні не дуже|день такий собі|день не дуже|сьогодні не мій день|якийсь день невдалий|складний день|настрій ніякий|настрою нема|настрій не дуже|все сьогодні шкереберть|все з рук валиться|сьогодні без настрою|сьогодні якось сумно
support|я поруч|я поряд|я завжди поруч|я з тобою|я із тобою|я тебе слухаю|слухаю тебе|можеш на мене розраховувати|я в тебе вірю|вірю в тебе|ти впораєшся|ти справишся|тримаю за тебе кулачки|тримаю кулачки|я на твоєму боці|можеш мені розказати|можеш виговоритись|я тебе розумію|все вийде|у тебе вийде
tired|я втомився|я втомилась|я втомилася|я стомився|я стомилась|я стомилася|втомився вже|втомилась вже|дуже втомилась|дуже втомився|я без сил|вже без сил|сил нема|очі злипаються|валюсь з ніг|вже устала|я устав|я вимотався|я вимоталась|хочу спати
rest|відпочинь|перепочинь|йди відпочивай|іди відпочивай|треба відпочити|треба перепочити|піди приляж|лягай відпочинь|лягай спати|йди поспи|іди поспи|трохи поспи|ходімо відпочинемо|зроби перерву|видихни трохи|дай собі час|я відпочиваю|трохи полежу|піду відпочину|хочу відпочити
hungry|хочу їсти|їсти хочу|хочу їстоньки|хочеться їсти|щось я зголоднів|щось я зголодніла|я голодний|я голодна|я голоден|зголоднів|зголодніла|зголодніли|хочеш їсти|їсти хочеш|ти голодний|ти голодна|я б щось з'їв|я б щось з'їла|живіт бурчить|хочу перекусити
eat|що їстимемо|шо будем їсти|що будемо їсти|ти їв|ти їла|ти поїв|ти поїла|я поїв|я поїла|я їм|смачного|пішли їсти|ходімо їсти|ходім поїмо|ходімо перекусимо|замовимо піцу|йдемо обідати|повечеряємо разом|що на вечерю|шо на вечерю
coffee|кава|каву|кави|кавусі|кавусю|кавка|кавки|кавку|кавочку|кавочка|кавусик|флет вайт|лате|латте|капучино|капучіно|еспресо|американо|кофе|кавичку
tea|гарячий чай|по чаю|на чай|за чаєм|заварю чай|заварила чай|заварив чай|п'ю чай|пити чай|будеш чай|поп'ємо чаю|хочеш чай|чайку|чаю хочеш|хочу чаю|будеш чаю|зелений чай|чорний чай|чай з лимоном|чайочок
invite|побачимось|побачимося|зустрінемось|зустрінемося|перетнемось|перетнемося|зустрінемось сьогодні|хочу з тобою побачитись|коли тебе побачу|коли побачимось|є плани|які плани|шо по планах|що по планах|шо робиш ввечері|що робиш увечері|вільний сьогодні|вільна сьогодні|проведемо час разом|може кудись сходимо
walk|гуляти підемо|йдем гуляти|ідемо гуляти|ходім гуляти|пішли гуляти|го гуляти|підемо гуляти|го погуляєм|погуляємо|прогуляємось|прогуляємося|пройдемося|вийдемо на вулицю|вийдеш гуляти|вийдеш надвір|пішли в парк|на прогулянку|хочу гуляти|подихаємо повітрям|вийти прогулятись
movie|подивимось кіно|дивлюсь кіно|дивлюся кіно|в кіно|у кіно|кіношку|кіношка|фільм|фільми|фільмець|фільмик|серіал|серіальчик|мультик|мультфільм|подивимось разом|глянемо разом|що подивитися|шо подивитись|глянем фільм
music|слухаю музику|слухаю пісню|яка пісня|що за пісня|шо за трек|що за трек|включи музику|вмикай музику|музон|послухай трек|слухаємо разом|послухаємо разом|улюблена пісня|цю пісню|ця пісня|цей трек|скинь трек|скинь пісню|слухаю радіо|вмикай радіо
game|зіграємо|пограємо|граємо|го грати|го катку|ще одну катку|зайдемо в гру|хочеш пограти|може пограємо|зіграєм разом|йдемо грати|у що граєш|в що граєш|хочу пограти|хочу реванш|як щодо реваншу|твій хід|мій хід|партію в шахи|граєш зі мною
yes|так|так так|тааак|таак|ага|агась|авжеж|звісно|давай|давай давай|да|ок|окей|окі|домовились|домовилися|згоден|згодна|залюбки|я в ділі
no|ні|нє|нєа|нєє|ніт|не сьогодні|цього разу без мене|не хочу|не буду|не треба|не вийде|не можу|я пас|навряд чи|краще ні|не цього разу|я проти|відмовлюсь|передумала|передумав
later|пізніше|згодом|потім|попізніше|трошки пізніше|потім напишу|може пізніше|може завтра|не зараз|трохи згодом|чуть пізніше|іншим разом|поки рано|краще завтра|напишу пізніше|перенесемо|наступного разу|як звільнюся|як звільнюсь|звільнюся згодом
when|коли саме|коли зможеш|коли будеш|коли приїдеш|коли прийдеш|коли вийдеш|коли чекати|коли тебе чекати|о котрій|на котру|в котрій годині|в скільки|во скільки|о якій годині|на яку годину|якого числа|в який день|скільки ще чекати|через скільки|о котрій тобі зручно
soon|скоро|скоро буду|скоро буду вдома|зараз буду|зараз прийду|ще хвилинку|ще хвилина|за хвилину|через хвилину|за п'ять хвилин|за п'ять хвилинок|через п'ять хвилин|за 5 хв|через 5 хв|за 10 хв|через 10 хв|за пів години|за годину|ось ось буду|щас буду
coming|вже їду|уже їду|я їду|їду до тебе|я в дорозі|я у дорозі|вже в дорозі|уже в дорозі|виїжджаю|виїхав|виїхала|вже йду|вже іду|я йду|підходжу|під'їжджаю|я виходжу|вже виходжу|я вийшов|я вийшла
waiting|чекаю на тебе|чекаю тебе|тебе чекаю|я чекаю|вже чекаю|на тебе чекаю|буду чекати|жду тебе|я жду|жду на тебе|почекаю|чекатиму|не поспішай|я зачекаю|я почекаю|чекаю внизу|стою чекаю|чекаю біля входу
arrived|я вже тут|я тут|я на місці|на місці вже|я приїхав|я приїхала|вже приїхав|вже приїхала|я прийшов|я прийшла|вже прийшов|вже прийшла|добрався|добралась|дістався|дісталась|доїхав|доїхала|я внизу|я біля входу
where|де ти|ти де|а ти де|де ви|ви де|ти зараз де|де зараз ти|де тебе шукати|ти ще далеко|далеко ще|куди ти пропав|куди ти пропала|куди зник|куди зникла|де подівся|де поділась|де знаходишся|скинь геолокацію|скинь локацію|ти де зараз
home|я вдома|я дома|вже вдома|уже вдома|вже дома|уже дома|ти вдома|ти дома|повернувся додому|повернулася додому|повернулась додому|прийшла додому|прийшов додому|їду додому|йду додому|хочу додому|нарешті вдома|зараз вдома|вдома вже|дома вже
celebrate|все вийшло|мені вдалося|у мене вийшло|в мене вийшло|я зміг|я змогла|я впорався|я впоралась|я впоралася|ми це зробили|я виграв|я виграла|ми виграли|я переміг|я перемогла|я склав іспит|я склала іспит|мене взяли|ми перемогли|урааа
congrats|вітаю тебе|вітаю вас|мої вітання|приймай вітання|молодець|молодчинка|молодці|красунчик|пишаюсь тобою|пишаюся тобою|я тобою пишаюсь|пишаюся вами|так тримати|радий за тебе|рада за тебе|це круто|от це ти даєш|ти молодець|ти найкраща|ти найкращий
joke|я жартую|це жарт|просто жарт|жартую|пожартував|пожартувала|я прикалуюсь|приколююсь|це прикол|та я жартую|жарт дня|є анекдот|слухай прикол|хочеш прикол|розказати анекдот|я тебе розіграв|я тебе розіграла|та я приколююсь
laugh|ахаха|ахах|ахахах|ахахаха|ахахахаха|хаха|хахаха|ха ха|хі хі|хіхі|регочу|ржу|орууу|я сміюсь|я сміюся|це реально смішно|лол|до сліз смішно|аж до сліз сміюсь|дуже смішно
thanks|дякую|дяки|дяк|дякую тобі|дякую вам|дуже дякую|щиро дякую|красно дякую|велике дякую|величезне спасибі|спасибі|спасибки|спасіба|сенкс|мерсі|вдячна тобі|вдячний тобі|дякуюю|дякуююю|дякую від душі
welcome|нема за що|немає за що|нема за шо|та нема за що|нема за віщо|не за що|будь ласка|будь ласочка|завжди будь ласка|звертайся|радий допомогти|рада допомогти|завжди радий допомогти|завжди рада допомогти|без проблем|мені приємно|на здоров'я|прошу дуже
sorry|вибач|вибачте|вибачай|вибач мене|вибач мені|пробач|пробач мене|пробач мені|перепрошую|прошу вибачення|сорі|соррі|я винен|я винна|це моя провина|я помилився|я помилилась|я помилилася|мені шкода|я був неправий
forgive|вибачаю|пробачаю|я тебе пробачаю|я тебе вибачаю|я тобі пробачаю|не ображаюсь|не ображаюся|я не серджусь|я не злюся|без образ|забули про це|нічого страшного|ми в розрахунку|миримось|помиримось|помиримося|миримося|мир дружба
miss|сумую за тобою|за тобою сумую|скучив за тобою|скучила за тобою|скучаю за тобою|скучив по тобі|скучила по тобі|скучаю по тобі|я скучив|я скучила|я скучаю|я сумую|сумую дуже|дуже сумую|мені тебе бракує|тебе не вистачає|не вистачає тебе|заскучив|заскучила|сумую за вами
hug|обіймаю|обіймашки|обіймемося|обіймемось|обійми мене|обійму тебе|обійняти тебе|можна обійняти|обіймаю тебе|міцно обіймаю|хочу обіймів|хочу обійняти|можна тебе обійняти|лови обійми|обнімаю|обійняв|обійняла|обіймашечки|пригорну тебе|пригорни мене
love|люблю тебе|тебе люблю|кохаю тебе|тебе кохаю|я тебе кохаю|я тебе люблю|я тя люблю|кохаю|люблю вас|люблю тя|обожнюю тебе|ти моє щастя|ти моє кохання|ти моя любов|ти моя радість|я закоханий в тебе|я закохана в тебе|люблю тебе дуже|люблю тебе сильно|ти мені подобаєшся
goodnight|добраніч|надобраніч|на добраніч|солодких снів|спокійної ночі|гарних снів|добрих снів|солоденьких снів|солоденької ночі|доброї ночі|добранічки|на добранічки|надобранічки|споки|на добраніч рідна|на добраніч рідний|сонечко добраніч|приємних снів|спи солодко|спи спокійно
morning|доброго ранку|добрий ранок|доброго раночку|добрий раночок|раночку|з добрим ранком|з добрим раночком|ранок добрий|утречка|доброго ранку сонечко|я вже прокинувся|я вже прокинулась|прокинулась|прокинувся|вже встав|вже встала|прокидайся|гарного ранку|як спалося|як спалось
bye|бувай|бувайте|до зустрічі|до завтра|до зв'язку|до вечора|па па|чао|пока|поки бувай|тоді до завтра|гарного дня|гарного вечора|спишемося|до скорого|до побачення|почуємось|почуємося|спишемось|я побіг
busy|зайнятий|зайнята|я зайнятий|я зайнята|зараз зайнятий|зараз зайнята|я на роботі|на роботі зараз|купу справ|купа справ|маю справи|маю роботу|я працюю|я за кермом|я на зустрічі|я на парі|зараз працюю|я на нараді|передзвоню|зараз ніколи
cold|мені холодно|холодно|змерз|змерзла|замерз|замерзла|мерзну|на вулиці холодно|надворі холодно|на вулиці мороз|прохолодно|руки змерзли|щось зимно|мені зимно|холодина|ну й холод|тут холодно|я змерз|я змерзла|до кісток промерз
rain|йде дощ|іде дощ|падає дощ|дощить|дощик|злива|ливень|у нас дощ|в нас дощ|знову дощ|дощ пішов|пішов дощ|на вулиці дощ|ллє як з відра|дощ ллє|мокрий до нитки|мокра до нитки|намокла|промокла|промок
warm|мені тепло|тут тепло|тепленько|тепло на душі|на душі тепло|на вулиці тепло|надворі тепло|зігрію|зігріти тебе|тримай плед|укрийся пледом|вкрийся ковдрою|одягайся тепло|вдягнись тепліше|зігрійся|потепліло|гріюсь|сиди в теплі|тримай ковдру|дуже тепло
worry|я хвилююсь|я хвилююся|хвилююсь за тебе|я переживаю|переживаю за тебе|трохи нервую|мені тривожно|мені неспокійно|я нервую|я трохи нервую|щось я хвилююсь|дуже переживаю|я трохи хвилююся|дуже хвилююсь|хвилююсь трохи|якось неспокійно|я на нервах|щось тривожно|трохи переживаю|я хвилююся за тебе
relief|мені краще|мені вже краще|стало легше|вже легше|полегшало|мені полегшало|я заспокоївся|я заспокоїлась|я заспокоїлася|я вже спокійна|я вже спокійний|можна видихнути|відлягло від серця|відпустило|нарешті видихнув|нарешті видихнула|тепер спокійно|вже все минуло|наче легше|вже краще
gift|подарунок|подаруночок|подаруночки|я тобі дещо купив|я тобі дещо купила|маю дещо для тебе|це тобі|тримай подарунок|маю для тебе дещо|я тобі дещо приніс|я тобі дещо принесла|хочу тобі подарувати|це для тебе|лови подарунок|дещо для тебе|тримай від мене|я дещо підготував|я дещо підготувала
surprise|сюрприз|сюрпризик|сюрпрайз|от сюрприз|отакої|нічого собі|ого|огоо|огооо|ого нічого собі|вау|вааау|вау вау|ти ба|я в шоці|не очікував|не очікувала|неочікувано|отак несподіванка|як несподівано
curious|цікаво|як цікаво|мені цікаво|ну розказуй|розказуй|розповідай|розкажи|ну й що далі|що там|шо там|а що там|що це|шо це|що всередині|шо всередині|хочу знати|покажи|дай глянути|заінтригував|заінтригувала
hello|hey there|hi there|hello|hey you|hiya|cześć|hejka|siema|witaj|привет|приветик|здравствуй|здорово друг|hola|holaaa|qué onda|buenas buenas|salut|coucou|hello toi|salut toi|hallo|hallöchen|grüß dich|na du|ciao|ehi ciao|salve|ciao bella|olá|oiê|oi gente|e aí
how|how are you|how are u|how's it going|how you doing|how was your day|what's up|hru|jak się masz|jak leci|co tam u ciebie|jak tam dzień|co słychać|как дела|как ты|как у тебя|как день прошёл|как настроение|cómo estás|cómo te va|qué tal|cómo te fue hoy|comment ça va|ça va toi|comment vas tu|ta journée s'est bien passée|wie geht's dir|wie geht es dir|wie läuft's|wie war dein tag|come stai|come va|tutto bene da te|com'è andata oggi|como você tá|como vai|tudo bem contigo|como estás|como foi seu dia
okay|i'm fine|i'm good|doing well|all good here|pretty good|u mnie dobrze|wszystko gra|mam się dobrze|u mnie spoko|у меня всё хорошо|всё нормально|у меня все ок|всё отлично|estoy bien|todo bien por aquí|me va genial|muy bien gracias|je vais bien|ça va bien|tout va bien|ça roule|mir geht's gut|alles bestens|bei mir läuft's|mir geht es gut|sto bene|tutto a posto|va tutto bene|alla grande|estou bem|tô bem|tudo certo por aqui|tudo tranquilo
badDay|rough day|bad day|hard day|today was awful|feeling down|ciężki dzień|mam zły dzień|kiepsko się czuję|jest mi smutno|тяжёлый день|плохой день|мне грустно|день не задался|día difícil|mal día|estoy triste|hoy me fue fatal|journée difficile|mauvaise journée|j'ai le moral à zéro|ça va mal|schlechter tag|harter tag|mir geht's schlecht|bin traurig|giornata difficile|giornata storta|sono triste|oggi è andata male|dia difícil|dia ruim|que dia péssimo|tô triste
support|i'm here for you|i've got your back|i'm with you|you can count on me|jestem przy tobie|jestem z tobą|możesz na mnie liczyć|trzymam za ciebie kciuki|я рядом|я с тобой|можешь на меня рассчитывать|я тебя поддержу|estoy contigo|cuenta conmigo|aquí estoy para ti|te apoyo|je suis là pour toi|je te soutiens|tu peux compter sur moi|je suis avec toi|ich bin für dich da|ich steh hinter dir|du kannst auf mich zählen|ich bin bei dir|sono qui per te|sono con te|puoi contare su di me|ti sono vicino|estou com você|pode contar comigo|tô aqui pra você|estou contigo
tired|i'm tired|so tired|i'm exhausted|worn out|i'm beat|jestem zmęczony|jestem zmęczona|padam z nóg|nie mam już siły|я устал|я устала|валюсь с ног|я вымоталась|сил нет|estoy cansado|estoy cansada|estoy agotado|estoy agotada|je suis fatigué|je suis fatiguée|je suis crevé|je suis crevée|j'en peux plus|bin müde|ich bin erschöpft|bin total platt|ich bin kaputt|sono stanco|sono stanca|sono a pezzi|che stanchezza|tô cansado|tô cansada|estou exausto|estou exausta|sem energia
rest|get some rest|take a break|go rest|rest up|odpocznij|zrób sobie przerwę|połóż się|wyśpij się|отдохни|тебе надо отдохнуть|сделай перерыв|ложись отдохнуть|descansa un poco|tómate un descanso|ve a descansar|a descansar|repose-toi|fais une pause|va te reposer|prends du repos|ruh dich aus|mach eine pause|gönn dir eine pause|leg dich hin|riposati|fai una pausa|vai a riposare|prenditi una pausa|vai descansar|descansa um pouco|faz uma pausa|tira uma folga
hungry|i'm hungry|i'm starving|so hungry|are you hungry|jestem głodny|jestem głodna|chce mi się jeść|głodny jesteś|я голодный|я голодная|хочу есть|ты голоден|ты голодна|tengo hambre|me muero de hambre|tienes hambre|qué hambre|j'ai faim|je meurs de faim|t'as faim|j'ai la dalle|ich hab hunger|ich habe hunger|bist du hungrig|bin hungrig|ho fame|che fame|sto morendo di fame|hai fame|tô com fome|estou com fome|que fome|tá com fome
eat|let's eat|grab a bite|let's get food|let's order pizza|come eat|chodź coś zjeść|zjedzmy coś|zamówmy pizzę|chodź na obiad|давай поедим|пойдём поедим|закажем пиццу|иди кушать|vamos a comer|comemos algo|pedimos pizza|vamos a cenar|on va manger|on se fait une pizza|viens manger|on mange ensemble|lass uns essen|gehen wir essen|pizza bestellen|komm essen|mangiamo qualcosa|andiamo a mangiare|ordiniamo una pizza|vieni a cena|vamos comer|bora comer|vamos pedir pizza|vem jantar
coffee|want coffee|want some coffee|grab a coffee|coffee time|let's get coffee|napijemy się kawy|chcesz kawę|chodź na kawę|czas na kawę|хочешь кофе|давай выпьем кофе|пойдём на кофе|время кофе|quieres café|tomamos un café|vamos por un café|hora del café|on prend un café|tu veux un café|pause café|un petit café|lust auf kaffee|kaffee trinken|zeit für kaffee|willst du einen kaffee|prendiamo un caffè|vuoi un caffè|pausa caffè|andiamo al bar per un caffè|quer café|vamos tomar um café|bora tomar café|hora do café
tea|want some tea|cup of tea|tea time|let's have tea|chcesz herbaty|napijemy się herbaty|chodź na herbatę|zrobię herbatę|хочешь чаю|выпьем чаю|давай чай|пойдём на чай|quieres té|una taza de té|tomamos un té|hora del té|tu veux du thé|une tasse de thé|on prend un thé|heure du thé|eine tasse tee|lust auf tee|trinken wir tee|möchtest du tee|vuoi un tè|prendiamo un tè|una tazza di tè|ora del tè|quer chá|vamos tomar chá|uma xícara de chá|hora do chá
invite|let's meet up|let's hang out|wanna meet|want to meet up|shall we meet|spotkajmy się|widzimy się dziś|może się spotkamy|chcesz się spotkać|давай встретимся|увидимся сегодня|может встретимся|хочешь встретиться|quedamos hoy|nos vemos hoy|te apetece quedar|vamos a vernos|on se voit ce soir|on se retrouve|ça te dit de se voir|on se voit demain|wollen wir uns treffen|lass uns treffen|sehen wir uns heute|hast du lust auf ein treffen|ci vediamo oggi|vediamoci|ti va di vederci|ci troviamo stasera|vamos nos encontrar|bora se ver|a gente se vê hoje|vamos combinar de sair
walk|go for a walk|let's go outside|wanna go out|let's take a walk|idziemy na spacer|chodź na dwór|przejdziemy się|chodźmy na spacer|пойдём гулять|давай прогуляемся|выйдем на улицу|пойдём на прогулку|vamos a pasear|salimos a caminar|damos una vuelta|vamos al parque|on va se balader|on sort un peu|on fait un tour|allons marcher|gehen wir spazieren|lass uns rausgehen|lust auf einen spaziergang|raus an die frische luft|facciamo due passi|andiamo a fare un giro|usciamo un po'|facciamo una passeggiata|vamos passear|bora dar uma volta|vamos caminhar|vamos ao parque
movie|watch a movie|movie night|let's watch something|go to the movies|obejrzymy film|chodźmy do kina|wieczór filmowy|obejrzyjmy coś|посмотрим фильм|пойдём в кино|давай что-нибудь посмотрим|кино вечером|vemos una peli|vamos al cine|noche de películas|ponemos una película|on regarde un film|on va au ciné|soirée cinéma|on se fait un film|film schauen|ins kino gehen|heute filmabend|schauen wir einen film|guardiamo un film|andiamo al cinema|serata film|vediamo qualcosa|vamos ver um filme|bora pro cinema|noite de cinema|vamos assistir a um filme
music|play some music|let's listen to music|put some music on|send me a song|włącz muzykę|posłuchajmy muzyki|puść coś|wyślij mi piosenkę|включи музыку|давай послушаем музыку|ставь музыку|скинь песню|pon música|escuchamos música|mándame una canción|vamos a escuchar música|mets de la musique|on écoute de la musique|envoie une chanson|on met du son|mach musik an|musik hören|spiel ein lied|schick mir einen song|metti un po' di musica|ascoltiamo musica|mandami una canzone|metti una canzone|coloca uma música|vamos ouvir música|manda uma música|bota um som
game|wanna play|let's play|play a game|up for a game|zagramy w coś|chcesz zagrać|zagrajmy|partyjka|давай сыграем|сыграем во что-нибудь|хочешь поиграть|погнали играть|jugamos algo|echamos una partida|quieres jugar|vamos a jugar|on joue ensemble|tu veux jouer|on fait une partie|ça te dit une partie|wollen wir spielen|lass uns spielen|lust auf eine runde|spielen wir was|giochiamo insieme|vuoi giocare|facciamo una partita|ti va di giocare|vamos jogar|bora jogar|quer jogar|uma partida
yes|yes|yeah|yep|sure|absolutely|sounds good|i'm in|count me in|tak|jasne|pewnie|zgoda|wchodzę w to|да|ага|давай|конечно|согласен|согласна|я за|sí|claro|vale|me apunto|de acuerdo|oui|ouais|bien sûr|carrément|ça marche|ja|klar|gerne|na klar|bin dabei|sì|certo|va bene|ci sto|volentieri|sim|claro que sim|bora|com certeza|topo
no|no|nope|no thanks|i don't want to|i'd rather not|nie|nie chcę|nie dzięki|raczej nie|нет|не хочу|нет спасибо|не буду|неа|no gracias|no quiero|prefiero que no|mejor no|non|non merci|pas envie|je préfère pas|nein|nee|nein danke|lieber nicht|will ich nicht|no grazie|non mi va|preferisco di no|non voglio|não|não quero|não obrigado|não obrigada|prefiro não
later|maybe later|some other time|not right now|how about tomorrow|może później|innym razem|nie teraz|może jutro|давай позже|может потом|в другой раз|не сейчас|más tarde|en otro momento|ahora no|mejor mañana|plus tard|une autre fois|pas maintenant|peut-être demain|vielleicht später|ein andermal|nicht jetzt|lieber morgen|più tardi|un'altra volta|non adesso|magari domani|mais tarde|outra hora|agora não|talvez amanhã
when|when exactly|what time|when are we meeting|when works for you|o której|kiedy dokładnie|na którą|kiedy ci pasuje|во сколько|когда именно|когда встретимся|когда тебе удобно|a qué hora|cuándo quedamos|cuándo exactamente|cuándo te viene bien|à quelle heure|quand exactement|on se voit quand|quand ça t'arrange|um wie viel uhr|wann genau|wann treffen wir uns|wann passt es dir|a che ora|quando ci vediamo|quando esattamente|quando ti va|que horas|quando exatamente|quando a gente se vê|quando pode ser
soon|be there soon|in five minutes|in a minute|almost there|za chwilę|za pięć minut|zaraz będę|już blisko|скоро буду|через пять минут|через минуту|почти на месте|en cinco minutos|en un minuto|ya casi llego|llego pronto|dans cinq minutes|dans une minute|j'arrive bientôt|j'y suis presque|in fünf minuten|bin gleich da|in einer minute|fast da|tra cinque minuti|tra un minuto|arrivo subito|ci sono quasi|em cinco minutos|daqui a pouco|já já chego|quase chegando
coming|on my way|i'm coming|heading over|leaving now|już jadę|jestem w drodze|już idę|właśnie wychodzę|уже еду|я в пути|уже иду|я выхожу|ya voy|voy de camino|estoy en camino|ya salgo|j'arrive|je suis en route|je pars maintenant|je viens de partir|bin unterwegs|ich komme|ich fahre los|bin auf dem weg|sto arrivando|sono per strada|sono in viaggio|parto ora|já estou indo|tô a caminho|estou chegando|já vou
waiting|i'm waiting|waiting for you|i'll wait|i can wait|czekam na ciebie|już czekam|poczekam|mogę poczekać|я жду|жду тебя|подожду|я подожду|te espero|estoy esperando|aquí te espero|puedo esperar|je t'attends|je vais attendre|je peux attendre|on t'attend|ich warte|warte auf dich|ich kann warten|wir warten auf dich|ti aspetto|sto aspettando|posso aspettare|ti aspettiamo|tô esperando|te espero aqui|vou esperar|posso esperar
arrived|i've arrived|just got here|i'm here now|made it here|już jestem|dotarłem|dotarłam|jestem na miejscu|я на месте|я приехал|я приехала|уже здесь|ya llegué|estoy aquí|acabo de llegar|ya estoy aquí|je suis arrivé|je suis arrivée|je viens d'arriver|je suis sur place|bin da|bin angekommen|ich bin jetzt hier|gerade angekommen|sono arrivato|sono arrivata|sono qui adesso|appena arrivato|já cheguei|acabei de chegar|tô aqui agora|estou aqui
where|where are you|where are u|where you at|where r u|wya|gdzie jesteś|gdzie ty jesteś|gdzie teraz jesteś|gdzie cię szukać|ты где|где ты|где ты сейчас|где тебя искать|dónde estás|por dónde andas|dónde andas|en dónde estás|t'es où|tu es où|où es-tu|t'es où là|wo bist du|wo steckst du|wo bist du gerade|wo finde ich dich|dove sei|dove ti trovi|dove sei ora|ma dove sei|onde você está|cadê você|onde você tá|onde estás
home|i'm home|back home|are you home|got home|jestem w domu|jesteś w domu|już w domu|wracam do domu|я дома|ты дома|уже дома|вернулся домой|вернулась домой|estoy en casa|estás en casa|ya en casa|llegué a casa|je suis à la maison|t'es chez toi|je suis rentré|je suis rentrée|bin zu hause|bin zuhause|bist du zu hause|wieder daheim|sono a casa|sei a casa|tornato a casa|tornata a casa|tô em casa|estou em casa|você tá em casa|cheguei em casa
celebrate|i did it|we did it|i got the job|i passed|we won|let's celebrate|udało się|zdałem|zdałam|wygraliśmy|świętujmy|у меня получилось|я сдал экзамен|я сдала экзамен|мы выиграли|давай отметим|lo logré|lo conseguimos|hemos ganado|aprobé el examen|vamos a celebrar|j'ai réussi|on a gagné|j'ai eu le poste|on fête ça|ich hab's geschafft|ich habe bestanden|wir haben gewonnen|lass uns feiern|ce l'ho fatta|abbiamo vinto|ho superato l'esame|festeggiamo|eu consegui|a gente conseguiu|ganhamos|vamos comemorar
congrats|congrats|congratulations|well done|proud of you|so happy for you|gratulacje|brawo|jestem z ciebie dumny|jestem z ciebie dumna|świetna robota|поздравляю|молодец|горжусь тобой|рада за тебя|рад за тебя|felicidades|enhorabuena|bien hecho|estoy orgulloso de ti|estoy orgullosa de ti|félicitations|bravo|fier de toi|fière de toi|bien joué|glückwunsch|herzlichen glückwunsch|gut gemacht|stolz auf dich|complimenti|congratulazioni|sono fiero di te|sono fiera di te|bravissimo|bravissima|parabéns|mandou bem|tenho orgulho de você|muito feliz por você
joke|just kidding|i'm joking|only joking|just a joke|i was kidding|żartuję|to tylko żart|tak sobie żartuję|dla żartu|я шучу|это шутка|да я прикалываюсь|просто пошутил|просто пошутила|es broma|estoy bromeando|era una broma|solo bromeaba|je plaisante|je rigole|c'est une blague|je te taquine|nur spaß|war ein witz|ich mache nur spaß|ich scherze|sto scherzando|scherzavo|è uno scherzo|ti prendo in giro|tô brincando|é brincadeira|só de brincadeira|estou zoando
laugh|haha|hahaha|ahaha|lmao|lol|can't stop laughing|that's hilarious|hahahaha|ale śmieszne|umieram ze śmiechu|pękam ze śmiechu|ахаха|ахахах|хахаха|ржу|очень смешно|не могу перестать смеяться|jaja|jajaja|jajajaja|me muero de risa|qué risa|mdr|ptdr|je suis mort de rire|je suis morte de rire|trop drôle|hihi|ich lach mich kaputt|wie lustig|ich kann nicht mehr vor lachen|ahahah|ahahaha|muoio dal ridere|che ridere|troppo divertente|kkkk|kkkkk|rsrs|morri de rir|que engraçado
thanks|thanks|thank you|thanks a lot|thank u|thx|tysm|dzięki|dziękuję|wielkie dzięki|dzięki wielkie|спасибо|спасибки|большое спасибо|спс|благодарю|gracias|muchas gracias|mil gracias|te lo agradezco|merci|merci beaucoup|un grand merci|je te remercie|danke|vielen dank|dankeschön|danke dir|grazie|grazie mille|ti ringrazio|grazie di cuore|obrigado|obrigada|valeu|muito obrigado|muito obrigada
welcome|you're welcome|no problem|my pleasure|happy to help|nie ma za co|cała przyjemność po mojej stronie|bez problemu|drobiazg|не за что|всегда пожалуйста|без проблем|рад помочь|рада помочь|de nada|no hay de qué|con gusto|para eso estamos|de rien|avec plaisir|pas de souci|je t'en prie|gern geschehen|kein problem|nichts zu danken|immer gerne|di niente|figurati|non c'è di che|è un piacere|por nada|não tem de quê|não precisa agradecer|foi um prazer
sorry|i'm sorry|i am sorry|so sorry|my bad|forgive me|przepraszam|wybacz mi|moja wina|bardzo mi przykro|прости|извини|прошу прощения|виноват|виновата|lo siento|perdóname|disculpa|fue mi culpa|désolé|désolée|je suis désolé|pardon|excuse-moi|tut mir leid|entschuldige|verzeih mir|mein fehler|mi dispiace|scusami|perdonami|colpa mia|desculpa|me perdoa|foi mal|sinto muito
forgive|it's okay|no worries|i forgive you|we're good|nic się nie stało|wybaczam ci|już dobrze|nie gniewam się|всё хорошо|всё в порядке|я тебя прощаю|не обижаюсь|ничего страшного|no pasa nada|te perdono|está todo bien|no te preocupes|c'est pas grave|je te pardonne|aucun souci|je ne t'en veux pas|schon gut|ich verzeihe dir|alles gut|nicht schlimm|non fa niente|ti perdono|non preoccuparti|nessun problema|tá tudo bem|eu te perdoo|sem problemas|não tem problema
miss|i miss you|miss u|miss you so much|missing you|wish you were here|tęsknię za tobą|brakuje mi ciebie|już tęsknię|bardzo tęsknię|я скучаю|скучаю по тебе|соскучился|соскучилась|мне тебя не хватает|te extraño|te echo de menos|me haces falta|te extraño mucho|tu me manques|tu me manques beaucoup|tu me manques déjà|tu me manques trop|ich vermisse dich|du fehlst mir|vermisse dich|ich vermiss dich|mi manchi|mi manchi tanto|sento la tua mancanza|già mi manchi|saudades de você|estou com saudade|tô com saudade|sinto sua falta|tenho saudades tuas
hug|sending hugs|big hug|hug me|can i hug you|hugs for you|przytulam|ściskam cię|przytul mnie|mogę cię przytulić|обнимаю|крепко обнимаю|обними меня|можно тебя обнять|un abrazo|te abrazo|abrázame|puedo abrazarte|je te serre dans mes bras|un gros câlin|fais-moi un câlin|je peux te faire un câlin|ich drück dich|fühl dich gedrückt|umarm mich|darf ich dich umarmen|ti abbraccio|un abbraccio|abbracciami|posso abbracciarti|um abraço|te abraço|me abraça|posso te abraçar
love|i love you|i really love you|love u|love you too|luv u|kocham cię|bardzo cię kocham|ja też cię kocham|kocham ciebie|я тебя люблю|люблю тебя|я тоже тебя люблю|обожаю тебя|te amo|te quiero mucho|yo también te amo|te adoro|je t'aime|je t'adore|moi aussi je t'aime|je t'aime fort|ich liebe dich|hab dich lieb|ich liebe dich auch|ich lieb dich|ti amo|ti voglio bene|ti adoro|ti amo anch'io|eu te amo|amo você|também te amo|amo-te
goodnight|good night|goodnight|sweet dreams|sleep well|night night|dobranoc|słodkich snów|śpij dobrze|kolorowych snów|спокойной ночи|сладких снов|спи сладко|доброй ночи|споки|buenas noches|dulces sueños|que descanses|duerme bien|bonne nuit|fais de beaux rêves|dors bien|bonne nuit à toi|gute nacht|schlaf gut|träum süß|süße träume|buonanotte|sogni d'oro|dormi bene|buona notte|boa noite|bons sonhos|dorme bem|durma bem
morning|good morning|morning sunshine|rise and shine|wakey wakey|dzień dobry|dobrego poranka|miłego dnia|wstawaj śpiochu|доброе утро|с добрым утром|доброго утра|хорошего дня|buenos días|buen día|feliz día|arriba dormilón|bonjour|bonne journée|bonjour toi|bien dormi|guten morgen|schönen guten morgen|guten start in den tag|schönen tag|buongiorno|buon giorno|buona giornata|ben svegliato|bom dia|ótimo dia|bom dia pra você|tenha um bom dia
bye|bye|goodbye|see you later|see you soon|talk to you later|pa pa|do zobaczenia|na razie|do jutra|пока|до встречи|до завтра|увидимся позже|adiós|hasta luego|hasta mañana|nos vemos pronto|au revoir|à bientôt|à demain|à plus tard|tschüss|bis später|bis morgen|mach's gut|arrivederci|a dopo|ci vediamo dopo|a domani|tchau|até logo|até amanhã|até mais
busy|i'm busy|are you busy|in a meeting|busy right now|jestem zajęty|jestem zajęta|jesteś teraz zajęty|mam spotkanie|я занят|я занята|ты занят|ты занята|я на совещании|estoy ocupado|estoy ocupada|estás ocupado|estás ocupada|estoy en una reunión|je suis occupé|je suis occupée|t'es occupé|je suis en réunion|bin beschäftigt|hast du gerade viel zu tun|bin im meeting|hab gerade keine zeit|sono occupato|sono occupata|sei impegnato|sei impegnata|sono in riunione|estou ocupado|estou ocupada|tá ocupado|tá ocupada|estou em reunião
cold|i'm cold|i'm freezing|it's so cold|feeling chilly|zimno mi|ale zimno|marznę|strasznie zimno|мне холодно|я замёрз|я замёрзла|очень холодно|tengo frío|qué frío|me estoy congelando|hace mucho frío|j'ai froid|je me gèle|il fait froid|il fait un froid de canard|mir ist kalt|ich friere|es ist kalt|bin am frieren|ho freddo|che freddo|sto gelando|fa molto freddo|tô com frio|estou com frio|que frio|tá muito frio
rain|it's raining|pouring rain|rainy day|it started raining|pada deszcz|leje jak z cebra|zaczęło padać|ale ulewa|идёт дождь|идет дождь|начался дождь|льёт как из ведра|у нас дождь|está lloviendo|qué lluvia|empezó a llover|llueve mucho|il pleut|il se met à pleuvoir|quelle pluie|il tombe des cordes|es regnet|es schüttet|was für ein regen|es fängt an zu regnen|sta piovendo|che pioggia|piove forte|ha iniziato a piovere|tá chovendo|está chovendo|começou a chover|que chuva
warm|i'll warm you up|here's a blanket|keep warm|stay warm|i'll bring a blanket|ogrzeję cię|weź koc|otul się|ubierz się ciepło|я тебя согрею|держи плед|согревайся|оденься теплее|te doy una manta|te voy a abrigar|abrígate|te traigo una manta|je te réchauffe|prends une couverture|couvre-toi|je t'apporte un plaid|ich wärm dich|nimm eine decke|zieh dich warm an|ich bring dir eine decke|ti scaldo io|prendi una coperta|copriti bene|ti porto una coperta|vou te aquecer|pega um cobertor|se agasalha|te levo uma manta
worry|i'm worried|i'm nervous|feeling anxious|i'm scared|martwię się|denerwuję się|trochę się boję|stresuję się|я волнуюсь|я переживаю|мне тревожно|мне страшно|estoy preocupado|estoy preocupada|estoy nervioso|estoy nerviosa|tengo miedo|je m'inquiète|je suis stressé|je suis stressée|j'ai peur|ich mache mir sorgen|ich bin nervös|ich hab angst|bin aufgeregt|sono preoccupato|sono preoccupata|sono nervoso|sono nervosa|ho paura|tô preocupado|tô preocupada|estou nervoso|estou nervosa|tô com medo
relief|i feel better|what a relief|i'm calmer now|feeling better now|już mi lepiej|co za ulga|kamień z serca|już mi lżej|мне уже лучше|мне легче|полегчало|отлегло от сердца|теперь спокойнее|me siento mejor|qué alivio|ya estoy más tranquilo|ya estoy más tranquila|je me sens mieux|quel soulagement|ça va mieux|je suis rassuré|mir geht's besser|was für eine erleichterung|jetzt bin ich beruhigt|bin erleichtert|mi sento meglio|che sollievo|ora sono più tranquillo|ora sono più tranquilla|estou melhor|que alívio|já estou mais calmo|já estou mais calma
gift|a gift for you|i got you something|here's your present|this is for you|mam coś dla ciebie|prezent dla ciebie|mam dla ciebie prezent|to dla ciebie|это тебе|у меня для тебя подарок|подарок для тебя|вот твой подарок|un regalo para ti|tengo algo para ti|te traje un regalo|esto es para ti|un cadeau pour toi|j'ai quelque chose pour toi|je t'ai pris un cadeau|c'est pour toi|ein geschenk für dich|ich hab was für dich|das ist für dich|ich schenke dir|un regalo per te|ho qualcosa per te|ti ho preso un regalo|questo è per te|um presente pra você|tenho algo para você|isso é pra você|trouxe um presente pra você
surprise|i have a surprise|got a surprise for you|it's a surprise|surprise for you|mam niespodziankę|niespodzianka dla ciebie|to niespodzianka|mam dla ciebie niespodziankę|у меня сюрприз|сюрприз для тебя|это сюрприз|у меня для тебя сюрприз|tengo una sorpresa|es una sorpresa|sorpresa para ti|te tengo una sorpresa|j'ai une surprise|c'est une surprise|une surprise pour toi|j'ai une surprise pour toi|ich hab eine überraschung|das ist eine überraschung|überraschung für dich|ich habe eine überraschung für dich|ho una sorpresa|è una sorpresa|sorpresa per te|ho una sorpresa per te|tenho uma surpresa|é uma surpresa|surpresa pra você|tenho uma surpresa para você
curious|what's inside|show me|can i see|give me a hint|tell me more|co jest w środku|pokaż mi|daj wskazówkę|powiedz coś więcej|что внутри|покажи мне|дай подсказку|расскажи подробнее|мне интересно|qué hay dentro|muéstrame|dame una pista|cuéntame más|qu'est-ce qu'il y a dedans|montre-moi|donne-moi un indice|raconte-moi la suite|was ist drin|zeig mal|gib mir einen tipp|erzähl mir mehr|cosa c'è dentro|fammi vedere|dammi un indizio|raccontami di più|o que tem dentro|me mostra|me dá uma dica|conta mais
how|як твої справи|як там справи|як у тебе|як в тебе|як сьогодні настрій|як сьогодні день|як там справи в тебе|як твої діла|як минув твій день|як там ти|як ти там|як ти сьогодні|як діла|шо ти|що ти|як твої діла|як минув день|а ти як|а в тебе як|шо робиш|чим займаєшся|як воно|як справи|як день|ну як там|як пройшов день
okay|норм|нормально|супер|добре у мене|прекрасно|добре дякую|все класно|чудово|норм а в тебе|норм а ти
walk|spacer|на вулицю|погуляти|прогулятись|пройдемось|на прогулянку|підемо гуляти|гуляти підемо|пішли гулять|гуляти підеш|вийдемо подихаємо
movie|кіно|го фільм|глянемо кіно|дивитися кіно|у кіно|в кіно|кіно глянемо|подивимось щось|серіальчик|кіно ввечері|кино вечером|movie night
tea|чай|чайок|чайку|чаю|на чай|по чаю|чай з лимоном|tea together|tea break
coffee|на каву|по каві|кави|кавусі|кавуську|кавусю|випити кави|кафешку
eat|перекусимо|перекусити|піцу|піца|суші|на вечерю|поїмо|бургери|на обід|повечеряємо|снідаємо|замовимо їсти|замовимо щось|піцу замовим|order pizza|grab some food|pizza tonight
hungry|щось їсти хочу|хочу щось зʼїсти|живіт бурчить|хочу їсти|зголоднів|зголодніла
music|підіймай гучність|вмикай|включай|потанцюємо|танцюємо|послухаємо щось|пісню скину|го музику|слухай трек|врубай|улюблений трек|слухаємо разом
invite|зустрінемось|зустрінемося|побачимось|побачимося|які плани|ти вільна|ти вільний|ти вільна сьогодні|є плани|на побачення
when|коли|а коли|о котрій|о якій годині|в скільки|на коли|на яку годину|де зустрінемось|де зустрінемося|коли саме|о якій|в якій годині|what time
soon|буду за|за хвилинку|за пʼять хвилин|ще хвилин|я скоро|через хвилин|через п'ять хвилин
coming|вже виходжу|я вже в дорозі|я в дорозі|я виїжджаю|вже їду|виїжджаю|вже близько|вже йду|їду до тебе|заїду за тобою
waiting|зачекаю|я чекаю|чекаю тебе|чекаю на тебе|я зачекаю|чекаю|жду тебя|i'm waiting
arrived|я тут|вже на місці|я біля входу|я вже тут|приїхав|приїхала|я під будинком|виходь|i'm outside
yes|ага звісно|я згодна|я згоден|класна ідея|давай спробуємо|давай тоді|👍 ок|авжеж|давай|добре|добре давай|з радістю|по руках|по руках тоді|окей|ок|оке|добро|йде|домовились|домовилися|підходить|я за|я в ділі|я з вами|я тільки за|залюбки|погнали|поїхали|го|ага|угу|да|звучить класно|та давай|чом би й ні|sounds good to me|works for me|deal|let's do it|ok|okay|sure thing
no|не сьогодні|не вийде|не вийде сьогодні|не хочу|не зможу|відмовляюсь|мені не підходить|не треба|передумав|передумала|вже не треба|no way|can't make it|not today|nie dam rady
later|іншим разом|не зараз|потім|пізніше|давай іншим разом|давай завтра|може завтра|пока не знаю|подумаю|хз|ще не знаю|не впевнений|не впевнена|maybe|not sure
support|я тебе вислухаю|можеш мені розповісти|мені можеш розказати|я з тобою|я поруч|можеш виговоритися|як я можу допомогти|тримаю за тебе кулаки|все вийде|все буде добре|розповідай|тримайся|слухаю тебе|вірю в тебе|я поряд|дай обійму
badDay|день так собі|день був так собі|день якийсь важкий|день паршивий|настрій на нулі|день не дуже|так собі|важкий день|жахливий день|день був важкий
tired|ледве живий|ледве жива|після зміни без сил|вже з ніг валюсь|втома накрила|сил нема|я без сил|сил нуль|я втомився|я втомилась|я втомилася|я так втомився|я так втомилась|без сил|втомився|втомилась|втомилася
worry|переживаю|мені тривожно|я хвилююсь|мені страшно|страшно якось|хвилююся|нервую|я на нервах
relief|вже легше|полегшало|мені стало легше|все налагодилось|стало краще|мені вже краще
thanks|дякую|спасибі|дуже дякую|дякую тобі|дякую що ти є|спасибки|дякую що вислухав|дякую що вислухала|thank you|thanks
hello|привіт|привітик|доброго дня|вітаю тебе|куку|привітулі|хай|дарова|добрий вечір|привітики
joke|маю прикол|цікавий прикол|хочеш прикол|ти зараз впадеш|оце так прикол
laugh|ахах|ахаха|ахахах|ахахаха|ха ха|хаха|хахах|ржу|смішно|ха ха ха|з мене досить ахаха|лол
celebrate|у мене вийшло|вийшло нарешті|нарешті вийшло|я здав|я здала|іспит склав|я склав|я склала|мене взяли|я отримав роботу|я отримала роботу
congrats|вітаю|горджусь тобою|пишаюся тобою|пишаюсь тобою|ти молодець|молодчинка|так тримати|круто|ти зміг|ти змогла
cold|змерзла|змерз|мерзну|холодно|задубів|промерзла
rain|дощить|злива|дощ іде|дощ пішов|пішов дощ|дощ ллє|дощ на вулиці|ллє як з відра
warm|бери парасольку|тримай парасолю|візьми парасольку|маю парасолю|візьму парасолю|зігрію|зігріти|плед|укутайся|закутайся
sleepy|пора спати|хочу спати|спатки|лягаю спати|іду спати|йду спати
mutual|і тобі|тобі також|тобі теж|навзаєм|і я|я теж|я також|взаємно|і я за тобою|я так само|і я тебе|мені теж|me too|same here|you too|я тоже|ja też|yo también|moi aussi
`.trim().split("\n")) {
    const [kind,...values]=line.split("|");
    for (const value of values) put(lexicon,key(value),kind);
  }
  // Reuse exact localized short turns without treating unrelated words from
  // another language as a cue inside a longer sentence.
  const kinds=["hello","thanks","goodnight","morning","love","miss","mutual","how","okay","badDay","support","sorry","coffee","yes","no"];
  for(const [, ...words] of languages) words.forEach((s,i)=>put(exact,wordKey(s),kinds[i]));
  const gestures=[
    [/👋/u,"hello"],[/😂|🤣|😹/u,"laugh"],[/👏|🥳/u,"congrats"],[/😴|🥱/u,"sleepy"],
    [/🍵|🫖/u,"tea"],[/🍕|🍔|🍣/u,"eat"],[/🎧|🎶/u,"music"],[/🎥|🍿/u,"movie"],
    [/🥶/u,"cold"],[/☔|🌧/u,"rain"],[/🎁/u,"gift"],[/🤗|🫂/u,"hug"],[/🙏/u,"thanks"]
  ];
  const veto=/(?:^| )(?:стоп|досить|припини|годі|відчепись|дай спокій|залиш мене|небезпека|біда|траур|помер\p{L}*|загину\p{L}*|лікарн\p{L}*|похорон\p{L}*|співчуваю|смерть|аварія|дтп|обстріл\p{L}*|ракета|тривога|втрата|суїцид|розійшлися|потрібна допомога|він сказав|вона сказала|він написав|вона написала|ти казав|ти казала|сарказм|умер\p{L}*|болезнь|больнице|отстань|stop|leave me alone|passed away|died|funeral|hospital|emergency|he said|she said|you said|sarcasm|zmarł\p{L}*|pogrzeb)(?: |$)/u;
  const negative=/(?:^| )(?:не|ні|ніколи|нет|нельзя|no|not|never|don t|doesn t|dont|won t|cannot|can t|nie|nigdy|nein|nicht|non|não|nunca)(?: |$)/u;
  const maybe=/(?:^| )(?:але|проте|однак|зате|тільки не|можливо|мабуть|певно|посмотрим|но|but|except|perhaps|ale|aber|pero|mais|mas)(?: |$)/u;
  const timeOfDay=/^(?:(?:давай|тоді|буду|можу|десь|сьогодні|завтра|краще|після роботи|о|об|на|після|в|у|за|через|at|around|in|about|a las|vers) )*(?:[01]?\d|2[0-3]|п ятій|шостій|сьомій|восьмій|дев ятій|десятій|одинадцятій|дванадцятій|першій|другій|третій|четвертій)(?: [0-5]\d)?(?: (?:хв|хвилин|хвилини|години|вечора|вечері|ранку|вечером|pm|am|min|mins|minutes|буду|підійде|норм|ок|як тобі|зручно))?$/u;
  const cues={
    hello:"wave",how:"hmm",okay:"sun",badDay:"rain",support:"hug",tired:"night",rest:"night",sleepy:"night",
    hungry:"cake",eat:"cake",coffee:"coffee",tea:"coffee",invite:"hey",walk:"run",movie:"wow",music:"dance",game:"ball",
    coming:"car",waiting:"find",arrived:"wave",where:"find",home:"sun",celebrate:"cup",congrats:"cup",joke:"hey",
    laugh:"laugh",thanks:"thanks",welcome:"wave",sorry:"hmm",forgive:"hug",miss:"miss",hug:"hug",love:"love",
    goodnight:"night",morning:"sun",bye:"wave",busy:"hmm",cold:"ice",rain:"rain",warm:"sun",worry:"hmm",
    relief:"sun",gift:"magic",surprise:"wow",curious:"find"
  };
  const topics={
    coffee:["toast","☕","Кава","Coffee"],tea:["toast","🍵","Чай","Tea"],eat:["share","🍕","Перекус","A bite together"],
    walk:["promise","🍃","Прогулянка","Walk"],movie:["share","🍿","Кіно","Movie night"],music:["dance","🎵","Музика","Music"],
    invite:["promise","📅","Зустріч","Meet up"],game:["play","🎮","Гра","Game"]
  };
  const presets={
    chat:["greet","","Розмова","Conversation"],
    check:["wonder","","Як справи","Checking in"],bright:["greet","☀️","Добрі новини","Good news"],
    care:["listen","","Підтримка","Support"],relax:["sleep","🌙","Відпочинок","Rest"],
    listen:["listen","","Поруч","Here for you"],relief:["promise","","Стало легше","Feeling better"],
    sleep:["sleep","🌙","Час спати","Bedtime"],agree:["promise","","Домовились","Agreed"],
    time:["wait","⏰","Обирають час","Choosing a time"],clock:["promise","🕒","Звіряють час","Checking the time"],
    road:["wait","🚗","У дорозі","On the way"],wait:["wait","","Чекають","Waiting"],
    meet:["greet","👋","Зустрілись","Meeting up"],laugh:["laugh","","Сміються","Sharing a laugh"],
    happy:["toast","⭐","Святкують","Celebrating"],wish:["share","🎁","Сюрприз","A surprise"],
    share:["share","","Дякують","Thanks"],warm:["share","🧣","Зігріваються","Warming up"],
    shelter:["share","☂️","Під однією парасолею","Sharing an umbrella"],
    cuddle:["cuddle","","Обійми","Hugs"],peace:["promise","","Миряться","Making peace"],
    wave:["greet","","Прощаються","Saying goodbye"],...topics
  };
  // Only meaningful answers continue a topic. Queries, deferrals and
  // replies to an unrelated message must never become acceptance.
  const relations=new Map();
  function rule(before,after,name,next) {
    for (const from of before.split(" ")) for (const to of after.split(" "))
      relations.set(from+"/"+to,[name,next||to]);
  }
  rule("hello","hello","chat");
  rule("hello morning","how","check");
  rule("how","okay relief","bright");
  rule("okay","okay relief","bright");
  rule("home","home arrived","meet");
  rule("music","music","music");
  rule("movie","movie","movie");

  rule("how","busy tired badDay worry","care");
  rule("how","home coming","chat");
  rule("badDay worry tired busy","support","listen","support");
  rule("tired sleepy","rest goodnight","relax","goodnight");
  rule("tired badDay worry miss","hug","cuddle","support");
  rule("support rest","relief okay","relief");
  rule("support","thanks","share","thanks");
  rule("support","badDay worry","listen","worry");
  rule("rest sleepy goodnight","sleepy goodnight mutual","sleep","goodnight");
  rule("morning","morning","bright");
  rule("busy","rest","relax");
  rule("cold","coffee","coffee");
  rule("warm","thanks","share");
  rule("morning","coffee","coffee");
  rule("morning","tea","tea");
  rule("hungry","eat","eat");
  rule("hungry","mutual","eat","hungry");
  rule("eat","hungry eat","eat","eat");
  rule("where waiting","coming soon","road","coming");
  rule("where waiting coming soon","arrived home","meet","arrived");
  rule("coming soon","waiting","wait","waiting");
  rule("coming waiting","soon","wait","coming");
  rule("where coming waiting","when","time","when");
  rule("when","clock soon","clock","clock");
  rule("clock","yes okay","agree","agreed");
  rule("clock agreed","coming soon","road","coming");
  rule("clock agreed","waiting","wait","waiting");
  rule("celebrate","congrats surprise","happy","congrats");
  rule("congrats","thanks","happy","thanks");
  rule("laugh joke","laugh joke","laugh","laugh");
  rule("thanks","welcome","share");
  rule("gift","thanks surprise curious","wish");
  rule("curious","gift surprise","wish");
  rule("surprise","laugh","laugh");
  rule("sorry","forgive okay","peace");
  rule("miss love hug","hug","cuddle");
  rule("miss love","mutual","cuddle");
  rule("rain","warm","shelter");
  rule("cold","warm tea","warm");
  rule("bye","bye","wave");
  for(const topic of Object.keys(topics)) {
    rule(topic,"when","time","when");
    rule(topic,"clock","clock","clock");
    rule(topic,"yes okay",topic,"agreed");
    rule(topic,"coming soon","road","coming");
    rule(topic,"waiting","wait","waiting");
  }
  rule("invite walk","coffee tea movie eat music game walk","agree");
  const affirmative=/^(?:(?:та|ну|ну що|о|ой|ага|звісно|так|давай|да|ок|okay|ok|well|yes|yeah|sure|ну да) )*(?:так|звісно|авжеж|з радістю|із задоволенням|я за|я тільки за|за|ага|давай|домовились|домовилися|згоден|згодна|ок|супер|чудово|добре|підходить|поїхали|погнали|йдемо|підемо|го|чому б і ні|я згодна|я згоден|залюбки|будь ласка|sure|let s go|sounds good|yes|please|of course|i m in|да|конечно|я согласна|я согласен|tak|pewnie|jasne)$/u;
  const priority="badDay worry tired support relief sorry forgive rain cold warm how where when clock waiting arrived soon coming sleepy goodnight celebrate congrats hungry tea coffee eat movie walk music game gift curious surprise invite laugh joke hug love miss mutual thanks welcome bye rest home okay hello morning busy yes".split(" ");
  function read(raw,previous) {
    if (raw.length>300 || /[«»“”"🙄🤡]|https?:|www\.|\|\|/iu.test(raw)) return;
    const phrase=key(raw),words=phrase.split(" ");
    if (veto.test(phrase)||words.length>32 || /(?:^| )(?:люблю|кохаю|love|обожнюю|любиш|кохаєш) (?:каву|кави|футбол|кіно|піцу|шоколад|музику|пиво|coffee|pizza|football|кофе)(?: |$)/u.test(phrase)) return;
    const hits=new Set(exact.get(wordKey(raw)));
    // Bound scanning by phrase length, not by vocabulary size.
    for (let i=0;i<words.length;i++) {
      for (let end=Math.min(i+8,words.length);end>i;end--) {
        const terms=lexicon.get(words.slice(i,end).join(" "));
        if (!terms) continue;
        for(const term of terms) hits.add(term);
        i=end-1;
        break;
      }
    }
    if(hits.has("no") || hits.has("later")) return;
    if(negative.test(phrase) && !["badDay","support","welcome","tired","forgive","worry"].some(k=>lexicon.get(phrase)?.has(k)))return;
    for (const [emoji,kind] of gestures) if(emoji.test(raw))hits.add(kind);
    const thumbs=/^(?:👍|👌|✅)[\u{1F3FB}-\u{1F3FF}]?[!\s]*$/u.test(raw);
    if(thumbs)hits.add("yes");
    if(/^(?:[аaхx][ахахhaхx]{3,}|(?:ha){2,}|(?:ха){2,})$/iu.test(phrase)) hits.add("laugh");
    if(previous && timeOfDay.test(phrase))hits.add("clock");
    if(!hits.size) {
      if(words.length>=2 && words.length<=12 && !/[\d@#<>]/.test(raw) && !maybe.test(phrase))return "plain";
      return;
    }
    const question=/[?？؟]/u.test(raw);
    if(previous?.kind==="how" && /^(?:норм|нормально|добре|чудово|все ок|все добре|супер) (?:а ти|а у тебе|а в тебе|а ти як)$/u.test(phrase))return "okay";
    if(question && ["love","miss","hug","support","celebrate","tired","okay","badDay","worry"].some(k=>hits.has(k)))return;
    if((hits.has("love")||hits.has("miss")) && /(?:^| )(?:його|її|каву|кави|їжу|піцу|музику|футбол|coffee|pizza|him|her|them|it|кофе)(?: |$)/u.test(phrase))return;
    if(hits.has("yes") && (question || maybe.test(phrase) ||
        !(thumbs || exact.get(wordKey(raw))?.has("yes") || lexicon.get(phrase)?.has("yes") || affirmative.test(phrase)) ||
        /(?:^| )(?:завтра|колись|інше|замість|дуже|багато|tomorrow|instead)(?: |$)/u.test(phrase)))hits.delete("yes");
    if(maybe.test(phrase))hits.delete("mutual");
    if(previous && Object.hasOwn(topics,previous.kind) && hits.has("yes") && exact.get(wordKey(raw))?.has("yes"))return "yes";
    if (previous?.kind==="celebrate" && hits.has("congrats"))return "congrats";
    if (previous?.kind==="how" && hits.has("okay") && !hits.has("badDay") && !hits.has("tired"))return "okay";
    // A phrase like “так втомився” describes fatigue, not agreement.
    return priority.find(k=>hits.has(k));
  }
  return function annotate(raw,prior,side,time,turn) {
    if(turn.bridge || turn.local || turn.item || turn.scene?.item ||
       turn.scene?.id.startsWith("tale-")) return turn;
    const last=prior?.thread;
    // One short clarification from the sender may complete a split invitation.
    // Preserve the original time limit and never turn it into a reply to oneself.
    if (last && prior.side===side && !prior.bridged && time>=prior.time && time-prior.time<15000 &&
        Object.hasOwn(topics,last.kind) && !turn.scene && !/[«»“”"🙄🤡]/u.test(raw) &&
        (timeOfDay.test(key(raw)) || /^(?:сьогодні|завтра|зараз|після роботи|після пар|сьогодні ввечері|увечері|ввечері|вечором|після обіду|на вихідних|в суботу|в неділю|today|tonight|after work|this evening|dzisiaj|wieczorem|сегодня вечером)$/u.test(key(raw))))
      return {bridge:true,clarification:true};
    const previous=last && prior.side!==side && time>=prior.time && time-prior.time<60000 &&
      time-last.start<120000 && last.hops<7 ? last : null;
    const kind=read(raw,previous);
    if (previous?.kind==="how" && kind==="okay" && /(?:^| )а (?:ти|ти як|у тебе|в тебе)$/u.test(key(raw)))
      return {cue:{id:"sun"},thread:{kind:"how",start:previous.start,hops:previous.hops+1},
        scene:{id:"life-return",a:prior.id,b:"sun",uk:"А ти як?",en:"How about you?",prop:"star",acting:"greet"},
        started:previous.start,depth:previous.hops+1};
    if(previous && ["acceptCoffee","acceptDance","kickoff","acceptHug"].includes(turn.scene?.id)
       && kind!=="yes" && /(?:^| )(?:так|да|давай|sure|yes|ok|хочу|ага|звісно|згодна|згоден)(?: |$)/u.test(key(raw))
       && !/^(?:хочу|хочу звісно)$/u.test(key(raw))) return {};
    if(!kind)return turn;
    const single={kind,hops:0,start:time};
    const link=previous && relations.get(previous.kind+"/"+kind);
    const thread=link ? {kind:link[1],start:previous.start,hops:previous.hops+1} : single;
    if(turn.scene) return {...turn,thread};
    if(link) {
      const name=link[0];
      const [acting,glyph,uk,en]=presets[name];
      const a=prior.id, b=cues[kind]||"wave";
      const scene={id:"life-"+name,a,b,uk,en,prop:"star",acting,glyph};
      return {cue:{id:b},scene,thread,started:thread.start,depth:thread.hops};
    }
    if(turn.cue)return {...turn,thread};
    if(kind==="plain")return {thread};
    if(controls.has(kind)||!cues[kind])return turn;
    return {cue:{id:cues[kind]},thread};
  };
};
