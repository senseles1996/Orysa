"""Англійські відповідники абзаців-описів інтерфейсу (i18n етап описів).

Ключ — точний український абзац із розмітки app.py, значення — en.
Інші мови поки отримують англійську (чесний fallback); вичитка
носіями — перед запуском.
"""

DESCRIPTIONS_EN: dict[str, str] = {
    "Запрошення з подарунками доступні лише дорослим користувачам.":
        "Gift invites are available to adult users only.",
    "Поділися своїм посиланням. Коли друг зареєструється за ним, ви обоє отримаєте однаковий фіксований набір: окуляри й сцену «Захід». Без випадковості, без монет, без таймерів.":
        "Share your link. When a friend signs up through it, you both receive the same fixed set: glasses and the “Sunset” scene. No randomness, no coins, no timers.",
    "Чесно й прозоро: платять за красу, зручність і підтримку авторів — без платного гемблінгу, продажу випадковості та pay-to-win. Гроші не дають бусту у стрічці.":
        "Honest and transparent: people pay for beauty, convenience and supporting creators — no paid gambling, no selling randomness, no pay-to-win. Money never boosts you in the feed.",
    "Платна доріжка косметики за прогрес місій. Увесь вміст видно наперед, прогрес не згорає після сезону — можна доробити пізніше. Жодних випадкових нагород.":
        "A paid cosmetic track for mission progress. Everything is visible upfront, progress never burns after the season — finish it later. No random rewards.",
    "Автор отримує 70% вартості подарунка, платформа — 30%. Курс монет відкритий, облік — у аналітиці автора. Виведення коштів — лише після KYC і податкової інфраструктури.":
        "The creator receives 70% of a gift's value, the platform 30%. The coin rate is open and accounting lives in creator analytics. Payouts only after KYC and tax infrastructure.",
    "Ціна залежить лише від країни, однакова для всіх у ній і вже включає податки. Жодних персональних цін за поведінкою, таймерів і фейкових знижок.":
        "The price depends only on your country, is the same for everyone there, and already includes taxes. No personal prices by behavior, no timers, no fake discounts.",
    "Orysa — простір для творчості, образів і спілкування. Щоб усім було безпечно:":
        "Orysa is a space for creativity, looks and conversation. To keep everyone safe:",
    "Порушення розглядаються пропорційно: попередження → обмеження → тимчасовий бан → остаточний бан. Кожне рішення можна оскаржити через апеляцію в налаштуваннях.":
        "Violations are handled proportionally: warning → restriction → temporary ban → permanent ban. Every decision can be appealed in settings.",
    "Пропустив день — прогрес не згорає, доробляєш будь-коли. Без таймерів тиску.":
        "Missed a day? Progress never burns — finish anytime. No pressure timers.",
    "Ексклюзивні сцени, пози й анімації аватара":
        "Exclusive scenes, poses and avatar animations",
    "Бейдж підписника, розширена аналітика автора":
        "Subscriber badge, extended creator analytics",
    "Ранній доступ до колекцій (без ексклюзиву назавжди)":
        "Early access to collections (never exclusive forever)",
    "Скасування в один дотик, нагадування перед списанням":
        "One-tap cancellation, a reminder before charging",
    "Офіційні сторінки брендів і колекції образів із чесним маркуванням. Реклама — лише контекстна й за окремим публічним рішенням, без поведінкового таргетингу.":
        "Official brand pages and look collections with honest labeling. Ads, if ever, are contextual only and by a separate public decision — no behavioral targeting.",
    "Голос, відео або аватар-режим для всіх учасників. Камера й мікрофон — лише після вашого дотику.":
        "Voice, video or avatar mode for every participant. Camera and microphone turn on only after your tap.",
    "До 8 учасників. Аватар-режим доступний кожному: голос і ваш 3D-образ замість камери. Камера й мікрофон вмикаються лише після вашого дотику, запис не ведеться.":
        "Up to 8 participants. Avatar mode is available to everyone: your voice and 3D look instead of a camera. Camera and microphone turn on only after your tap, and nothing is recorded.",
    "Модератори можуть вимикати мікрофони й видаляти учасників. Блокування та захист неповнолітніх діють і тут.":
        "Moderators can mute microphones and remove participants. Blocking and child-safety rules apply here too.",
    "Групи менші за 5 не розкриваємо (k-поріг). Неповнолітні у поведінкові метрики не потрапляють.":
        "Groups smaller than 5 are not disclosed (k-threshold). Minors never enter behavioral metrics.",
    "Лише грубий канал першої сторони для дорослих; сирі UTM, трекери й джерела неповнолітніх не зберігаються. D7 — осмислена дія у вікні 7–8 днів після реєстрації.":
        "Only a coarse first-party channel for adults; raw UTM values, trackers and minor sources are never stored. D7 is a meaningful action in the 7–8 day window after signup.",
}
