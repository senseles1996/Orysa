# Orysa — реєстр ліцензій асетів

Правило: без рядка в цьому реєстрі асет не потрапляє в репозиторій.
CC0 — пріоритет для всього, що користувач може експортувати,
продати на маркетплейсі або токенізувати.

| Асет | Файл | Автор/джерело | URL | Дата | Ліцензія | Експорт/перепродаж |
|---|---|---|---|---|---|---|
| Марта, Соломія, Денис та три портрети | `static/models/{marta,solomiia,denys}.glb`, `static/portrait-{15,16,17}.webp` | Avatar SDK (2024), MetaPerson 4, 2, 1 та карта волосся 5. Orysa адаптувала зовнішність, одяг та анімації | [Вихідні матеріали](https://github.com/avatarsdk/metaperson-unity-rendering-sample/tree/7c0e72b8ec285adc2ea579c40df030ef191f8fbc) | 2026-12-23 | [BSD 3-Clause](static/portrait-AvatarSDK-LICENSE.txt) | Зберігати повідомлення, умови та відмову від гарантій. Ліцензія також вбудована в GLB |
| Остап, Роман, Єва, Емілія, Ярина та Максим | `static/models/{mp03,mp05,mp08,mp09,yaryna,maksym}.glb`, портрети 18, 19, 22–25 | Avatar SDK та адаптації Orysa | [Джерела й версії](tools/runway/metaperson/README.md) | 2026-12-24 | BSD 3-Clause, [Unity](static/portrait-AvatarSDK-LICENSE.txt), [Three.js](static/portrait-Eva-LICENSE.txt), [Quest](static/portrait-Quest-LICENSE.txt) | Зберігати всі три повідомлення разом з матеріалами |
| Злата й Тарас | `static/models/{zlata,taras}.glb` та портрети 26–27 | Orysa, скульптурні варіанти на основі mp03, mp05, mp09 та Соломії | [Походження моделей](tools/runway/metaperson/README.md) | 2026-12-24 | BSD 3-Clause, повідомлення Avatar SDK Unity і Quest | Зберігати повідомлення першоджерел |
| Карти затінення пасом | `static/portrait-card{0,1}-ao.jpg` | Avatar SDK (2024), HairCard0 і HairCard1 з моделей 4 та 5 | [Unity rendering sample](https://github.com/avatarsdk/metaperson-unity-rendering-sample/tree/7c0e72b8ec285adc2ea579c40df030ef191f8fbc) | 2026-12-24 | [BSD-3-Clause](static/portrait-AvatarSDK-LICENSE.txt) | так |
| Змінний одяг та зачіски | `static/models/{marta,denys,solomiia,maksym}-{closet,hair}.glb` | Avatar SDK, моделі Unity 1–5, зразок Three.js, крій, орнамент і посадка Orysa | [Одяг](tools/runway/wardrobe/README.md) і [зачіски](tools/runway/locks/README.md) | 2026-12-24 | BSD 3-Clause для складників Avatar SDK, власні доробки Orysa | Зберігати повідомлення [Unity](static/portrait-AvatarSDK-LICENSE.txt) і [Three.js](static/portrait-Eva-LICENSE.txt) разом із матеріалами |
| Спільна колекція, крій fisherman | `tools/runway/wardrobe/sources/fisherman.obj`, `static/models/{marta,solomiia,denys,maksym}-closet.glb` | MargaretToigo, MakeHuman community; корекція об’єму власних сіток двох типів тіла, нові кишені, планки, коміри та застібки Orysa | [Fisherman sweater](http://www.makehumancommunity.org/node/1187), [реєстр](tools/runway/wardrobe/collection-provenance.json) | 2026-12-27 | CC0 1.0 (вихідний одяг); для інших частин GLB див. Avatar SDK вище | так, відповідно до наявних повідомлень Avatar SDK |
| Спільна колекція, PBR тканини | `static/models/{marta,solomiia,denys,maksym}-closet.glb` | Poly Haven: knitted_fleece, jogging_melange, cotton_jersey, poly_wool_herringbone | [Умови](https://polyhaven.com/license), [джерела та SHA-256](tools/runway/wardrobe/collection-provenance.json) | 2026-12-27 | CC0 1.0 | так |
| Картки гардероба та емоцій | `static/closet-*.webp`, `static/faces-*.webp` | Власні рендери Orysa на основі моделей Avatar SDK з переліку вище | [Збірка](tools/runway/catalogue/README.md) | 2026-12-24 | BSD 3-Clause, ті самі повідомлення, що й для моделей | У складі застосунку |
| Світлі джинси ARPI | `static/models/{marta,solomiia,denys,maksym}-closet.glb` | Avatar SDK (2023), MetaPerson Loader Unity. Orysa відокремила джинси з комплекту й адаптувала їх до чотирьох моделей | [ARPI LOD1](https://github.com/avatarsdk/metaperson-loader-unity/tree/a8d7b2242c5a5efc5c3bc1f4ee2eb9935f36e70b/Samples~/MetaPersonLoaderPointCloudSample/Assets/AvatarSDK/MetaPerson/PointCloudLoadingSample/Models/LOD1/Outfits/ARPILOD1) | 2026-12-24 | [BSD 3-Clause](static/portrait-Quest-LICENSE.txt) | Зберігати повідомлення про авторські права, умови та відмову від відповідальності |
| Оплески, розмова, самба | `static/runway-moves.js` | Adobe Mixamo, Clapping, Talking, Samba Dancing. Рухи адаптовано до скелета Orysa | https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html | 2026-12-24 | У складі застосунку | Без окремого експорту та перепродажу. Оригінальні FBX до проєкту не включено |
| Обкладинки дев’яти відео Watch | `assets-b64/static/*-cover.webp.b64` | Перші кадри з локальних фільмів Orysa Studio, NPS / Neal Herbert, NASA/SDO та NASA Goddard, зменшені до 256 px | [Каталог фільмів і першоджерела](studio_films.py) | 2026-12-31 | Умови відповідних відео без змін | Для перегляду з кредитами оригіналів, поза магазином |
| Перлинна орбіта | `assets-b64/static/pearl-orbit.mp4.b64.part*` | Orysa Studio, процедурний 3D-рендер кінетичної скульптури | Власний рендер без сторонніх матеріалів | 2026-12-22 | Оригінальна анімація для Orysa | Для перегляду, поза магазином |
| Виверження гейзера Сомілл у Єллоустоні | `assets-b64/static/sawmill-geyser.mp4.b64.part*` | NPS / Neal Herbert, Yellowstone National Park, вертикальний фрагмент без звуку | [National Park Service](https://www.nps.gov/media/video/view.htm?id=7D9426C2-155D-451F-67C4F10DB688CCF4) | 2026-12-22 | Public domain за явною позначкою Copyright Info у описі відео | Для перегляду, поза магазином |
| Ніч над гірським озером | `assets-b64/static/midnight-inlet.mp4.b64.part*` | Orysa Studio, процедурна анімація гірського озера | Власний рендер без сторонніх матеріалів | 2026-12-22 | Оригінальна анімація для Orysa | Для перегляду, поза магазином |
| Бізон у снігах Єллоустона | `assets-b64/static/snow-bison.mp4.b64.part*` | NPS / Neal Herbert, Yellowstone National Park, вертикальний фрагмент без звуку | [National Park Service](https://www.nps.gov/media/video/view.htm?id=14E3D80F-155D-451F-676BF3AD738C2247) та [крупний план](https://www.nps.gov/media/video/view.htm?id=15B086E7-155D-451F-67B4E1A5887873A4) | 2026-12-22 | Public domain за явною позначкою Copyright Info у описі відео | Для перегляду, поза магазином |
| Єллоустон на заході сонця | `assets-b64/static/steam-at-dusk.mp4.b64.part*` | NPS / Neal Herbert, Yellowstone National Park, вертикальний фрагмент без звуку | [National Park Service](https://www.nps.gov/media/video/view.htm?id=7FA88D51-155D-451F-679C3AC98129553F) | 2026-12-22 | Public domain за явною позначкою Copyright Info у описі відео | Для перегляду, поза магазином |
| Спалах на Сонці | `assets-b64/static/solar-pulse.mp4.b64.part*` | NASA/SDO, 03.10.2024, SDO_10-03-24_X9_131_4k, вертикальний фрагмент, без звуку | [SVS 14701](https://svs.gsfc.nasa.gov/14701/) | 2026-12-22 | [NASA SVS](https://science.nasa.gov/svs/svs-faq/), public domain | Для перегляду з атрибуцією, поза магазином |
| Зворотний бік Місяця | `assets-b64/static/lunar-passage.mp4.b64.part*` | NASA Goddard, візуалізація Moon_Phases_Near_Far_VERT_Small, перекодовано без звуку | [SVS 14938](https://svs.gsfc.nasa.gov/14938/) | 2026-12-22 | [NASA SVS](https://science.nasa.gov/svs/svs-faq/), public domain | Для перегляду з атрибуцією, поза магазином |
| Звук заставки Orysa | `static/arrival.mp3` | Оригінальний синтез для Orysa, без семплів | — | 2026-12-20 | Власний звук проєкту | У складі застосунку |
| Світанок Orysa | `static/arrival.webp`, `static/arrival-wide.webp` | OpenAI Image, вигадані персонажі | — | 2026-12-20 | Умови використання OpenAI для результатів генерації | У складі застосунку |
| Марко · обличчя та мініатюра | assets-b64/marko-* | OpenAI Image, проєкція на SS27 Raw Edge та рендер Orysa | — | 2026-12-20 | згенерований портрет, умови базової моделі без змін | окремий перепродаж моделі не передбачено |
| SS27 рухи — Idle, Walking In Place, Waving, Waving Gesture, Hip Hop, Salsa | `static/runway-moves.js` | Adobe Mixamo, адаптація до суглобів Orysa | https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html | 2026-12-20 | Mixamo, у складі застосунку | Без експорту кліпів і перепродажу. Вихідні FBX та модель CC3+ не включено. |
| SS27, Міла й Лео | `tools/runway/mila.png`, `tools/runway/leo.png`, `tools/runway/profiles.png`, `static/runway-1.webp`, `static/runway-3.webp`, `assets-b64/static/models/runway-0.glb.b64` | Вигадані дорослі моделі, вихідні ракурси створені в OpenAI ImageGen. Геометрія, UV і рендери створені у Blender | — | 2026-12-18 | Умови використання OpenAI для результатів генерації | Експорт GLB в інструментах розробника |
| SS27, шість образів і каталог | `tools/runway/*.jpg`, `static/runway-*.webp`, `assets-b64/static/models/runway-*.glb.b64` | Ілюстрації створені в OpenAI ImageGen, сітки та рендери в Blender | — | 2026-12-18 | Умови використання OpenAI для результатів генерації | Вітрина Orysa, окремий перепродаж не передбачений |
| Three.js 0.180.0 і GLTFLoader | `static/runway-3d.js` | Three.js Authors | https://github.com/mrdoob/three.js | 2026-12-18 | MIT, див. static/runway-three-LICENSE.txt | Зі збереженням ліцензії |
| MoveNet SinglePose Lightning TFJS v4 | `static/movenet-v4.json`, `assets-b64/static/movenet-v4-*.bin.b64` | Google | https://www.kaggle.com/models/google/movenet/TfJs/singlepose-lightning/4 | 2026-12-16 | Apache-2.0 | Локальне виконання, змінено назви файлів ваг |
| TensorFlow.js 4.22.0, long 4.0.0, seedrandom | `static/pose-worker.js` | Google, long.js, David Bau та інші | https://github.com/tensorflow/tfjs | 2026-12-16 | Apache-2.0, MIT | Локальне виконання, див. static/pose-LICENSE.txt |
| Волосся short02 | `static/models/hair-short.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Футболка | `static/models/top-tshirt.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Джинси | `static/models/bottoms-jeans.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Взуття | `static/models/shoes.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Тіло жіноче/чоловіче, волосся long/ponytail/bob/buzz, одяг hoodie/shirt/jacket/shorts/skirt, черевики | `static/models/body-female.glb`, `body-male.glb`, `hair-*.glb`, `top-*.glb`, `bottoms-*.glb`, `shoes-boots.glb` | MakeHuman system assets (makehuman_system), збірка CharacterCreator | https://github.com/kblood/CharacterCreator | 2026-12-14 | CC0 1.0 (асети; код CharacterCreator не використовується) | так |
| three.js (рендер) | `static/avatar3d.js` (бандл) | three.js authors | https://github.com/mrdoob/three.js | 2026-12-14 | MIT | так, notice нижче |
| Liquid Glass CSS / bloom / зерно | `static/styles.css` | власна реалізація, ідеї pmndrs/postprocessing, Lucide, Radix, Motion | https://github.com/pmndrs/postprocessing | 2026-12-14 | MIT (ідей); чужий код не копіювався | так |
| Starter packs / кастомні фіди | `app.py` | власна реалізація, ідея Bluesky | https://github.com/bluesky-social/atproto | 2026-12-14 | MIT (ідей); AGPL-проєкти — лише ідеї, код не брати | так |
| Talking-avatar lip-sync | `static/calls.js`, аватар | власна реалізація за амплітудою аудіо | — | 2026-12-14 | власний код | так |
| Mercur/Medusa, OpenZeppelin ERC-1155, Seaport | — | кандидати маркетплейсу/блокчейну | — | 2026-12-14 | MIT/Apache — перевірити перед інтеграцією, зараз не використовуються | ні |
| glTF-Transform, Poly Haven CC0, Spark | — | кандидати 3D-пайплайна | — | 2026-12-14 | MIT/CC0 — перед використанням окремий рядок | ні |
| hls.js, coturn, LiveKit, MediaMTX, RNNoise | — | кандидати відео/дзвінків у проді | — | 2026-12-14 | Apache/MIT/BSD — перед використанням окремий рядок і notice | ні |
| Базові 3D-речі: кімната, кросівки, куртка, сукня, цуценя, авто | `static/models/item-*.glb` | Hyper3D Rodin, платний Creator-план Андрія, генерація 2026-12-14, оптимізація `scripts/optimize_glb.py` | https://hyper3d.ai | 2026-12-14 | умови платного плану Hyper3D — перевірити перед продажем/токенізацією; зараз лише вітрина базових речей | ні, до перевірки |
| meshoptimizer (декодер) | `static/avatar3d.js` (бандл) | Arseny Kapoulkine | https://github.com/zeux/meshoptimizer | 2026-12-14 | MIT | так, notice нижче |

Обробка моделей: `~/workspace/tools/avatar-pipeline/optimize.mjs`
(запікання морфів форми, спрощення, WebP-текстури, meshopt).
Оригінальні CC0-асети MakeHuman не містять обмежень на комерційне
використання, модифікацію чи перерозподіл.

## Кандидати й червоний список (дослідження №54, №59–61, 2026-12-14)

| Технологія | Ліцензія | Статус |
|---|---|---|
| MediaPipe Face Landmarker (Google) | Apache-2.0 | ✅ трек зараз: локальний чанк без CDN, обробка на пристрої |
| TRELLIS / TRELLIS.2 (Microsoft) | MIT | ✅ кандидат для речей брендів (не ідентичність людини) |
| SAM 3D Body (Meta) | SAM License, ваги gated | ⚠️ пропорції тіла, лише після перевірки умов і окремої згоди |
| LAM / Spark (Gaussian-портрет) | LICENSE_WEIGHT | ⚠️ преміум-портрет лише після юридичної перевірки LICENSE_WEIGHT |
| SMPL / SMPL-X / FLAME (ваги) / BFM | некомерційна/академічна | ⛔ червоний список: у продукт не брати |
| DECA / EMOCA / MICA / SMIRK | похідні FLAME, некомерційні | ⛔ червоний список |
| Ready Player Me | сервіс закрито 31.01.2026 | ⛔ залежність заборонена |

## MIT notices

### three.js

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions: the above copyright notice and this
permission notice shall be included in all copies or substantial
portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT
WARRANTY OF ANY KIND.

### meshoptimizer

Copyright © 2016-2026 Arseny Kapoulkine

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction. THE
SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.

### Microsoft Rocketbox (етап доказу, якщо використовуватиметься)

Copyright (c) 2020 Microsoft — MIT License.
https://github.com/microsoft/Microsoft-Rocketbox/blob/master/LICENSE.md

### Iris, May, Dan, Lina, Amara, Nika, Alex

Adapted from Digital Reality Lab, [HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original scan identifiers, adaptations and attribution are listed in [the notice distributed with the studio](static/scans-LICENSE.txt). The names in the UI are fictional. The horizon studio background was generated for Orysa.

## Радіо · зовнішні ефіри

Пристрій підключається до вихідного потоку станції після вибору слухача.
У репозиторії зберігаються адреси, назви й кольори. Orysa не записує,
не змінює і не розповсюджує копії музики. Обкладинки малює сам плеєр.

| Станція / автор | Джерело та умови |
|---|---|
| Midnight Radio | [Radio for projects](https://midnightradio.cloud/radio-for-projects.html) |
| Хіт FM Українські хіти | [Офіційний ефір TAVR Media](https://play.tavr.media/hitfm/ukr/) · публічне посилання на MP3. Окремого дозволу на комерційне вбудовування не підтверджено |
| Radio Black | [Офіційний ефір TAVR Media](https://play.tavr.media/radioblack/) · публічне посилання на MP3. Окремого дозволу на комерційне вбудовування не підтверджено |
| SUN FM Плюс | [Умови для провайдерів](https://www.sunfm.ua/provider) та [публічні потоки](https://www.sunfm.ua/public) · станція просить повідомити її про підключення |
| LTBR FM | [Rights & licensing](https://www.ltbr.fm/rights#section-11) |
| Air FM | [AirWave · Embed Air FM](https://airwave.lk/partner-register.php) |
| Radio Sidewinder | [Embed player](https://www.radiosidewinder.com/listen-now/embed-player/) |
| Old Forge Global | [Old Forge Radio](https://oldforge.tech/radio/) |
| ericade.radio | [Додавання до каталогу](https://erik.zalitis.se/amiga/how-to-get-ericade-radio-on-your-web-directory/) |
| Music by MDK – MDK Space Radio | [Оригінальний ефір](https://radio.mdkband.com/) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Music by Wolfgang Ruthner – Sinfonia Technica | [Оригінальний ефір](https://sinfonia-technica.com/) · [Умови](https://sinfonia-technica.com/lizenz/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

### Танці студії

`static/runway-moves.js` містить рухи Adobe Mixamo, адаптовані для скелета Orysa. Hip Hop Dancing (Arm Wave, Running Man, Bboy Variation One) і Swing Dancing (Charleston). Вихідні FBX не входять до проєкту. [Умови Mixamo](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html).
