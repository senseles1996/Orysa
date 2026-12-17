# Orysa — реєстр ліцензій асетів

Правило: без рядка в цьому реєстрі асет не потрапляє в репозиторій.
CC0 — пріоритет для всього, що користувач може експортувати,
продати на маркетплейсі або токенізувати.

| Асет | Файл | Автор/джерело | URL | Дата | Ліцензія | Експорт/перепродаж |
|---|---|---|---|---|---|---|
| MoveNet SinglePose Lightning TFJS v4 | `static/movenet-v4.json`, `assets-b64/static/movenet-v4-*.bin.b64` | Google | https://www.kaggle.com/models/google/movenet/TfJs/singlepose-lightning/4 | 2026-12-16 | Apache-2.0 | Локальне виконання, змінено назви файлів ваг |
| TensorFlow.js 4.22.0, long 4.0.0, seedrandom | `static/pose-worker.js` | Google, long.js, David Bau та інші | https://github.com/tensorflow/tfjs | 2026-12-16 | Apache-2.0, MIT | Локальне виконання, див. static/pose-LICENSE.txt |
| Волосся short02 | `static/models/hair-short.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Футболка | `static/models/top-tshirt.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Джинси | `static/models/bottoms-jeans.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Взуття | `static/models/shoes.glb` | MakeHuman system assets | http://www.makehumancommunity.org | 2026-12-14 | CC0 1.0 | так |
| Тіло жіноче/чоловіче, волосся long/ponytail/bob/buzz, одяг hoodie/shirt/jacket/shorts/skirt, черевики | `static/models/body-female.glb`, `body-male.glb`, `hair-*.glb`, `top-*.glb`, `bottoms-*.glb`, `shoes-boots.glb` | MakeHuman system assets (makehuman_system), збірка CharacterCreator | https://github.com/kblood/CharacterCreator | 2026-12-14 | CC0 1.0 (асети; код CharacterCreator не використовується) | так |
| three.js r187 (рендер) | `static/avatar3d.js` (бандл) | three.js authors | https://github.com/mrdoob/three.js | 2026-12-14 | MIT | так, notice нижче |
| Liquid Glass CSS / bloom / зерно | `static/styles.css` | власна реалізація, ідеї pmndrs/postprocessing, Lucide, Radix, Motion | https://github.com/pmndrs/postprocessing | 2026-12-14 | MIT (ідей); чужий код не копіювався | так |
| Starter packs / кастомні фіди | `app.py` | власна реалізація, ідея Bluesky | https://github.com/bluesky-social/atproto | 2026-12-14 | MIT (ідей); AGPL-проєкти — лише ідеї, код не брати | так |
| Talking-avatar lip-sync | `static/calls.js`, аватар | власна реалізація за амплітудою аудіо | — | 2026-12-14 | власний код | так |
| Mercur/Medusa, OpenZeppelin ERC-1155, Seaport | — | кандидати маркетплейсу/блокчейну | — | 2026-12-14 | MIT/Apache — перевірити перед інтеграцією, зараз не використовуються | ні |
| glTF-Transform, Poly Haven CC0, Spark | — | кандидати 3D-пайплайна | — | 2026-12-14 | MIT/CC0 — перед використанням окремий рядок | ні |
| hls.js, coturn, LiveKit, MediaMTX, RNNoise | — | кандидати відео/дзвінків у проді | — | 2026-12-14 | Apache/MIT/BSD — перед використанням окремий рядок і notice | ні |
| Базові 3D-речі: кімната, кросівки, куртка, сукня, цуценя, авто | `static/models/item-*.glb` | Hyper3D Rodin, платний Creator-план Андрія, генерація 2026-12-14, оптимізація `scripts/optimize_glb.py` | https://hyper3d.ai | 2026-12-14 | умови платного плану Hyper3D — перевірити перед продажем/токенізацією; зараз лише вітрина базових речей | ні, до перевірки |
| meshoptimizer 1.1 (декодер із three.js r187) | `static/avatar3d.js` (бандл) | Arseny Kapoulkine | https://github.com/zeux/meshoptimizer | 2026-12-14 | MIT | так, notice нижче |

Обробка моделей: `~/workspace/tools/avatar-pipeline/optimize.mjs`
(запікання морфів форми, спрощення, WebP-текстури, meshopt).
Оригінальні CC0-асети MakeHuman не містять обмежень на комерційне
використання, модифікацію чи перерозподіл.

## Походження моделей і варіанти гардероба

Перевірено 17 грудня 2026 року. [Базові асети MakeHuman](https://www.makehumancommunity.org/about/license.html)
поширюються за CC0. Для коду MakeHuman діє AGPL, для MPFB діє GPL.
[Реєстр CharacterCreator](https://github.com/kblood/CharacterCreator/blob/master/LICENSE-NOTES.md)
окремо описує згенеровані моделі, морфи й анімації CC0 та код GPL-3.0-or-later.
Для нових моделей перевіряти походження кожної складової, включно з текстурами.

У [рендері](tools/avatar3d-entry.js) кілька варіантів гардероба мають спільну
базову геометрію. [Оформлення поверхні](tools/garment-print.js) залежить від
вибраного варіанта. Для cargo додатково створюються [кишені](tools/cargo-pockets.js).

| Конфігурація | Спільна модель у `static/models/` |
|---|---|
| `hoodie`, `sweater` | `top-hoodie.glb` |
| `jacket`, `blazer` | `top-jacket.glb` з нижнім шаром `top-tshirt.glb` |
| `jeans`, `trousers`, `cargo` | `bottoms-jeans.glb` |
| `sneakers`, `shoes`, `sandals` | `shoes.glb` |
| `boots`, `platform` | `shoes-boots.glb` |
| `mohawk`, `buzz` | `hair-buzz.glb` |
| `bun` | `hair-bob.glb` |

Окрема назва або мініатюра не гарантує унікального силуету. Вітринна куртка
`item-jacket.glb` не має прив’язки до скелета. Модель для примірки
`top-jacket.glb` прив’язана до скелета з 53 суглобами. Права на одну модель не поширюються автоматично на іншу.

## Кандидати й червоний список (дослідження №54, №59–61, оновлено 17 грудня 2026 року)

| Технологія | Ліцензія | Статус |
|---|---|---|
| [MediaPipe Face Landmarker](https://huggingface.co/litert-community/MediaPipe-FaceLandmarker/blob/cfb66f449dc5cb9f8dada3d52174d4cdae1c9ef1/README.md) | Apache-2.0 за карткою моделі | Чернетки [#195](https://github.com/senseles1996/Orysa/pull/195) та [#223](https://github.com/senseles1996/Orysa/pull/223). [Контрольні суми й склад WASM](https://github.com/senseles1996/Orysa/blob/ebdb63772d4c2b927509ac14a5df665e29d2a8d6/docs/face-landmarker/README.md). Перед випуском завершити перевірку компонентів. |
| TRELLIS / TRELLIS.2 (Microsoft) | MIT | ✅ кандидат для речей брендів (не ідентичність людини) |
| SAM 3D Body (Meta) | SAM License, ваги gated | ⚠️ пропорції тіла, лише після перевірки умов і окремої згоди |
| LAM / Spark (Gaussian-портрет) | LICENSE_WEIGHT | ⚠️ преміум-портрет лише після юридичної перевірки LICENSE_WEIGHT |
| [FLAME 2023 Open](https://flame.is.tue.mpg.de/modellicense.html) (`flame2023_Open.pkl`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) для цієї моделі | Кандидат для окремої перевірки. Комерційне використання передбачено за умовами правовласника. Файл у збірку не додано. |
| [FLAME 2017, 2019, 2020 і звичайна 2023](https://flame.is.tue.mpg.de/modellicense.html) | Академічна некомерційна ліцензія | Не застосовувати у комерційній збірці без окремих прав. |
| [Текстурна модель FLAME](https://flame.is.tue.mpg.de/texturelicense.html) | CC BY-NC-SA 4.0 | Для комерційного застосунку потрібні власні текстури або інше дозволене джерело. |
| SMPL / SMPL-X / BFM | Академічні умови перевіряти за конкретним файлом | У продукт без окремої перевірки прав не додавати. |
| DECA / EMOCA / MICA / SMIRK | Окремі умови коду, ваг і залежностей | Ліцензія FLAME 2023 Open не надає прав на ці компоненти. Не додавати без перевірки цих прав. |
| Ready Player Me | сервіс закрито 31.01.2026 | ⛔ залежність заборонена |

Перед використанням [FLAME 2023 Open](https://flame.is.tue.mpg.de/) вказати авторство,
посилання на ліцензію та зміни. Перевірити сумісність умов поширення й обмежень
використання, які правовласник перелічує в розділі Open Model License.
При публікації результатів послатися на статтю FLAME. Походження фотографій,
текстур, коду підгонки та ваг перевіряти окремо.

## MIT notices

Для розповсюдження `static/avatar3d.js` разом із кодом передавати обидва тексти нижче.
Під час оновлення [точки входу](tools/avatar3d-entry.js) звірити версії з фактичною збіркою.

### three.js

[Оригінал для r187](https://github.com/mrdoob/three.js/blob/r187/LICENSE)

```text
The MIT License

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

### meshoptimizer

[Оригінал для 1.1](https://github.com/zeux/meshoptimizer/blob/v1.1/LICENSE.md) · [декодер у three.js r187](https://github.com/mrdoob/three.js/blob/r187/examples/jsm/libs/meshopt_decoder.module.js)

```text
MIT License

Copyright (c) 2016-2026 Arseny Kapoulkine

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Microsoft Rocketbox (етап доказу, якщо використовуватиметься)

Copyright (c) 2020 Microsoft — MIT License.
https://github.com/microsoft/Microsoft-Rocketbox/blob/master/LICENSE.md
