"""Англійські відповідники українських фраз інтерфейсу (помилки, дії).

Ключ — точний український текст із app.py; значення — англійський.
Для інших мов це чесний fallback замість української; носії вичитають
перед запуском, а ключі поступово переїдуть у CORE_KEYS усіх локалей.
"""

PHRASES_EN: dict[str, str] = {
    "Ігри наживо тимчасово недоступні.": "Live games are temporarily unavailable.",
    "Перевірте хід.": "Check your move.",
    "Почніть нову партію.": "Start a new game.",
    "Грати самому": "Play solo",
    "Новий допис": "New post",
    "Відеостудія": "Video studio",
    'Джерела 3D-сканів і ліцензія CC BY 4.0': '3D scan credits and CC BY 4.0 license',
    'Для обох можна видалити лише своє повідомлення.': 'You can only delete your own messages for both people.',
    'Додати для всіх': 'Add for everyone',
    'Прибрати з каталогу': 'Remove from catalog',
    'Запропоновані радіостанції': 'Suggested radio stations',
    'Радіо від спільноти': 'Community radio',
    'Увімкни JavaScript, щоб підтвердити доступ.': 'Enable JavaScript to confirm access.',
    'Перевір назву, пряме HTTPS-посилання, дублікати та ліміт станцій.': 'Check the name, direct HTTPS link, duplicates and station limit.',
    'Перевірте вибір чату.': 'Check the selected chat.',
    'Перевірте дію та доступні речі.': 'Check the action and available items.',
    'Перевірте запрошення або дію.': 'Check the invitation or action.',
    'Спільна дія недоступна.': 'This shared activity is unavailable.',
    'Стан змінився. Спробуйте ще раз.': 'Something changed. Try again.',
    'Максимум 50 збережених образів: видаліть старий.': 'You can save up to 50 looks. Remove an older look first.',
    'Оновіть гардероб і повторіть спробу.': 'Refresh your wardrobe and try again.',
    'Створення образу зі сканування доступне з 18 років.': 'You must be 18 or older to create a look from a scan.',
    'Не вдалося обробити відео. Повторіть надсилання трохи пізніше.': 'Could not process the video. Try sending it again later.',
    'Потрібне відео зі звуком у форматі MP4 або WebM.': 'Choose an MP4 or WebM video with audio.',
    "Музика": "Music",
    "Перевірте трек і позицію.": "Check the track and position.",
    "Стан програвача змінився.": "Playback has changed.",
    "Додайте назву треку.": "Add a track title.",
    "Оберіть MP3, M4A (AAC) або WAV до 10 хвилин і 10 МБ.": "Choose an MP3, M4A (AAC) or WAV up to 10 minutes and 10 MB.",
    "Спробуйте ще раз трохи пізніше.": "Try again in a moment.",
    "Секретні чати": "Secret chats",
    "Секретний чат": "Secret chat",
    "Теми та боти": "Topics and bots",
    "Канал": "Channel",
    "Група": "Group",
    "Бот": "Bot",
    "Формат": "Type",
    "Закрити": "Close",
    "Тему закрито": "Topic closed",
    "Публікує лише власник": "Only the owner can publish",
    "Повідомлень ще немає": "No messages yet",
    "Публікує лише власник. Читачів можна додати пізніше.": "Only the owner can publish. Add readers later.",
    "Перевірте назву, команду або ліміт.": "Check the name, command or limit.",
    "Збережені": "Saved",
    "Нічого не знайдено": "No results found",
    "Немає збережених повідомлень.": "No saved messages.",
    "У цьому чаті ще немає збережених повідомлень.": "There are no saved messages in this chat yet.",
    "Виберіть майбутній час у межах року.": "Choose a future time within one year.",
    "Черга повідомлень заповнена.": "The message queue is full.",
    "змінено": "edited",
    "Перевірте довжину повідомлення.": "Check the message length.",
    "Можна змінювати лише власний текст.": "You can only change your own text.",
    "Некоректний ідентифікатор повідомлення.": "Invalid message ID.",
    "Цей ідентифікатор уже використано.": "This message ID has already been used.",
    "Публічні дописи з коментарями інших людей за 7 днів —": "Public posts with comments from other people in the last 7 days —",
    ". Кожен допис враховано один раз, окремо від WMEU.": ". Each post is counted once, separately from WMEU.",
    "D7 — частка людей з осмисленою дією на восьму добу після реєстрації. Враховуємо лише повні доби.": "D7 measures the percentage of people with a meaningful action on the eighth day after registration. Only complete days are included.",
    "Дорослий і неповнолітній спілкуються лише за взаємної підписки.": "Adults and minors can only chat when they follow each other.",
    "Цих учасників не можна зібрати в один чат.": "These members cannot join the same chat.",
    "Оновіть сторінку.": "Refresh the page.",
    "Спільноти неповнолітніх можуть бути лише приватними.": "Communities for minors must be private.",
    "Офлайн-зустрічі доступні лише повнолітнім учасникам.": "In-person meetups are only available to adults.",
    "Оновіть сторінку й перевірте склад та ціну образу.": "Refresh the page and check the items and price of this look.",
    "Зображення недоступне": "Image unavailable",
    "Увійдіть, щоб переглянути медіа спільноти": "Sign in to see community photos and videos",
    "Перевірте параметри моделі.": "Check your model settings.",
    "Модель змінилася в іншій вкладці. Оновіть сторінку.": "Your model changed in another tab. Reload this page.",
    "Цієї речі немає у каталозі.": "This item is not in the catalogue.",
    "Некоректний вибір.": "Invalid selection.",
    "Некоректний кошик.": "Invalid shopping bag.",
    "Ціна змінилася. Оновіть сторінку.": "The price has changed. Refresh the page.",
    "Не вистачає монет або річ уже куплено.": "Insufficient coins or item already owned.",
    "Невірний пароль.": "Incorrect password.",
    "Невірна дата народження.": "Invalid date of birth.",
    "Вікова смуга не змінюється за цією датою.": "Your age band does not change with this date.",
    "Підписка недоступна за віком.": "Following is unavailable due to age.",
    "Акаунт тимчасово обмежено модерацією.": "Your account is temporarily restricted by moderation.",
    "Чат недоступний.": "Chat unavailable.",
    "Картку світу можна надіслати лише людині.": "You can only send a world card to a person.",
    "Сигнал недоступний.": "Signal unavailable.",
    "Не знайдено.": "Not found.",
    "Непідтримуваний URL.": "Unsupported URL.",
    "Канал недоступний.": "Channel unavailable.",
    "Некоректний push endpoint.": "Invalid push endpoint.",
    "Приватне спілкування дорослого з дитиною 13–15 років недоступне.": "Private contact between an adult and a child aged 13–15 is unavailable.",
    "Дзвінки дорослого дитині 13–15 років недоступні.": "Calls between an adult and a child aged 13–15 are unavailable.",
    "Спільнота неповнолітніх недоступна дорослим.": "A community of minors is not available to adults.",
    "Спільноти дорослих і неповнолітніх розділені.": "Adult and minor communities are separate.",
    "Канал доступний лише учасникам спільноти.": "This channel is for community members only.",
    "Недоступно.": "Unavailable.",
    "Повідомлення не знайдено.": "Message not found.",
    "Закріпити повідомлення": "Pin message",
    "Закріпити": "Pin",
    "Відкріпити": "Unpin",
    "Усі речі образу вже у вашій колекції — просто приміряйте.": "You already own every item in this look — just try it on.",
    "Не вистачає монет або речі вже куплено.": "Not enough coins, or the items were already bought.",
    "Образ коштує": "This look costs",
    "Не можна пропонувати ціну за власну річ.": "You cannot make an offer on your own item.",
    "Пропозиція недоступна.": "This offer is unavailable.",
    "Забагато відкритих пропозицій (максимум 10).": "Too many open offers (maximum 10).",
    "Пропозицію не знайдено.": "Offer not found.",
    "Лістинг уже продано або не вистачає монет на різницю.": "The listing is already sold or you lack coins for the difference.",
    "У вас уже є відкрита пропозиція на цю річ або не вистачає монет.": "You already have an open offer on this item or lack coins.",
    "Зустрічна ціна має бути між пропозицією покупця і ціною лістингу.": "The counter price must be between the buyer's offer and the listing price.",
    "Активний лот не знайдено.": "Active listing not found.",
    "Купівля недоступна.": "Purchase unavailable.",
    "Люди та їхні образи — знайомтеся.": "People and their looks — say hello.",
    "Нікого не знайдено за цим запитом.": "Nobody found for this search.",
    "Дзвінок": "Call",
    "Усі повідомлення": "All messages",
    "Голосове": "Voice",
    "Аудіофайл": "Audio file",
    "Поки що немає діалогів.": "No conversations yet.",
    "Знайдіть своїх людей і напишіть першим.": "Find your people and say hello first.",
    "Знайти людей": "Find people",
    "Відео образу": "Look video",
    "Відео з камери для AR-примірки": "Camera video for AR try-on",
    "Груповий чат": "Group chat",
    "Групові чати": "Group chats",
    "Особисті": "Direct",
    "Дуєт": "Duet",
    "Комісії та правила": "Fees and rules",
    "Лімітовані речі брендів із номером екземпляра. Тираж і роялті прозорі.":
        "Limited brand pieces with a serial number. Edition size and royalties are transparent.",
    "Маркетплейс": "Marketplace",
    "Подарувати": "Send a gift",
    "Постер": "Poster",
    "Приміряти": "Try on",
    "Речі для вашого образу. Монети — лише за активність, жодного pay-to-win.":
        "Pieces for your look. Coins come only from activity, no pay-to-win.",
    "Як заробляти монети": "How to earn coins",
    "Як це працює": "How it works",
    "Перші лімітовані речі ще в дорозі.": "The first limited pieces are on their way.",
    "Загляньте до магазину — там уже є образи.": "Visit the shop — looks are already there.",
    "До магазину": "Go to the shop",
    "Створено за допомогою ШІ": "Created with AI",
    "Співавтора можна запросити лише до опублікованого допису.": "A co-author can be invited only to a published post.",
    "Співавтором може бути лише взаємний підписник.": "Only a mutual follower can be a co-author.",
    "Максимум троє співавторів одного допису.": "At most three co-authors per post.",
    "Цю людину вже запрошено або вона вже співавтор.": "This person is already invited or already a co-author.",
    "Запрошення не знайдено.": "Invitation not found.",
    "Запрошення вже опрацьовано.": "Invitation already handled.",
    "Ви не співавтор цього допису.": "You are not a co-author of this post.",
    "Співавтора не знайдено.": "Co-author not found.",
    "Помилка": "Error",
    "До стрічки": "Back to feed",
    "Допис не знайдено.": "Post not found.",
    "Користувача не знайдено.": "User not found.",
    "Запит завеликий.": "Request too large.",
    "Файл не знайдено.": "File not found.",
    "Запит завеликий або некоректний.": "Request too large or invalid.",
    "Спільноту не знайдено.": "Community not found.",
    "Річ не знайдено.": "Item not found.",
    "Доступ лише для модераторів.": "Moderators only.",
    "Ваш акаунт тимчасово обмежено за порушення правил.":
        "Your account is temporarily restricted for breaking the rules.",
    "Чат не знайдено.": "Chat not found.",
    "Подію не знайдено.": "Event not found.",
    "Мову не підтримуємо.": "Language not supported.",
    "Спілкування з цим користувачем недоступне.":
        "You cannot message this user.",
    "Неповнолітнім можуть писати лише взаємні підписники.":
        "Only mutual followers can message minors.",
    "Неповнолітніх у чат додають лише взаємні підписники.":
        "Only mutual followers can add minors to a chat.",
    "Некоректна відповідь автентифікатора.": "Invalid authenticator response.",
    "Origin не збігається.": "Origin mismatch.",
    "Challenge застарів. Спробуйте ще раз.": "Challenge expired. Try again.",
    "Автентифікатор не підтвердив особу.": "Authenticator did not verify you.",
    "Посилання недійсне або застаріле.": "Link is invalid or expired.",
    "Поточний пароль невірний.": "Current password is incorrect.",
    "Цей email уже використовується іншим акаунтом.":
        "This email is already used by another account.",
    "Пароль невірний.": "Incorrect password.",
    "Запит не знайдено.": "Request not found.",
    "Заявку не знайдено.": "Application not found.",
    "Не можна дарувати собі.": "You cannot gift yourself.",
    "Подарунок цьому користувачу недоступний.":
        "Gifting this user is unavailable.",
    "Не вдалося прочитати JSON архіву.": "Could not read the archive JSON.",
    "Картку не знайдено.": "Card not found.",
    "Допис для репосту не знайдено.": "Post to repost not found.",
    "Відео для дуєту не знайдено.": "Video for duet not found.",
    "Коментар для відповіді не знайдено.": "Comment to reply to not found.",
    "Невірний пароль.": "Incorrect password.",
    "Некоректні параметри видання.": "Invalid edition parameters.",
    "Видання не знайдено.": "Edition not found.",
    "Продукт не знайдено.": "Product not found.",
    "Кабінет бренду — для бізнес-сторінок.":
        "Brand cabinet is for business pages.",
    "Некоректні параметри речі.": "Invalid item parameters.",
    "Некоректний запит.": "Invalid request.",
    "Забагато спроб. Зачекайте трохи й спробуйте ще раз.":
        "Too many attempts. Wait a bit and try again.",
    "Сесія застаріла. Оновіть сторінку й спробуйте ще раз.":
        "Session expired. Refresh the page and try again.",
    "Потрібно увійти.": "Please sign in.",
    "Не вистачає монет.": "Not enough coins.",
    "Не вистачає монет або річ уже куплено.":
        "Not enough coins or the item is already bought.",
    "Фінансові механіки доступні з 18 років.":
        "Financial features are available from age 18.",
    "2FA вже увімкнено.": "2FA is already enabled.",
    "Потрібен код 2FA.": "2FA code required.",
    "Потрібен дійсний код 2FA або резервний.":
        "A valid 2FA or backup code is required.",
    "Невірний код. Перевірте час на пристрої.":
        "Invalid code. Check your device time.",
    "Спочатку почніть налаштування 2FA.": "Start 2FA setup first.",
    "Passkey не знайдено.": "Passkey not found.",
    "Цей passkey уже додано.": "This passkey is already added.",
    "Максимум 10 passkey на акаунт.": "Maximum 10 passkeys per account.",
    "AI-персонаж не має passkey.": "AI characters have no passkey.",
    "API-токени створюють лише з вебсесії.":
        "API tokens are created from a web session only.",
    "Вебхуки створюють лише з вебсесії.":
        "Webhooks are created from a web session only.",
    "Вебхук не знайдено.": "Webhook not found.",
    "Максимум 5 активних вебхуків.": "Maximum 5 active webhooks.",
    "Максимум 10 активних токенів.": "Maximum 10 active tokens.",
    "Токен не знайдено.": "Token not found.",
    "Refresh-токен недійсний.": "Invalid refresh token.",
    "Refresh-токен уже використано; сесію пристрою відкликано.":
        "Refresh token already used; device session revoked.",
    "Orysa+ уже активна.": "Orysa+ is already active.",
    "Сезонний пропуск уже ваш.": "Season pass is already yours.",
    "Акаунт тимчасово заблоковано.": "Account temporarily blocked.",
    "Акаунт тимчасово обмежено.": "Account temporarily restricted.",
    "Невірні облікові дані.": "Invalid credentials.",
    "Перевірте адресу email.": "Check your email address.",
    "Це вже ваш поточний email.": "This is already your current email.",
    "Це ім'я користувача вже зайняте.": "This username is already taken.",
    "Некоректне або зарезервоване ім'я користувача.":
        "Invalid or reserved username.",
    "Введіть ваше ім'я користувача точно для підтвердження.":
        "Type your username exactly to confirm.",
    "Історію не знайдено.": "Story not found.",
    "Історії недоступні.": "Stories unavailable.",
    "Додайте фото або відео до історії.": "Add a photo or video to the story.",
    "Можна видаляти лише власні історії.": "You can delete only your stories.",
    "Можна видаляти лише власні дописи.": "You can delete only your posts.",
    "Можна видаляти лише власні коментарі.":
        "You can delete only your comments.",
    "Коментар не знайдено.": "Comment not found.",
    "Коментування недоступне.": "Commenting unavailable.",
    "Цей допис недоступний.": "This post is unavailable.",
    "Цей допис недоступний для репосту.": "This post cannot be reposted.",
    "Ви вже ділилися цим дописом.": "You already shared this post.",
    "Допис уже опубліковано.": "Post already published.",
    "Закріпити можна лише опублікований допис.":
        "Only a published post can be pinned.",
    "Автор заборонив дуети з цим відео.":
        "The author disabled duets with this video.",
    "Дуєт можливий лише з відеодописом.": "Duets need a video post.",
    "Це відео недоступне для дуєту.": "This video cannot be duetted.",
    "Для дуєту додайте власне відео поруч з оригіналом.":
        "Add your own video next to the original for a duet.",
    "Відео завелике.": "Video too large.",
    "Зображення завелике.": "Image too large.",
    "Фото завелике.": "Photo too large.",
    "Голосове завелике (максимум 10 МБ).": "Voice message too large (max 10 MB).",
    "Додайте голосове повідомлення.": "Add a voice message.",
    "Повідомлення порожнє.": "Message is empty.",
    "Повідомлення порожнє або завелике.": "Message is empty or too large.",
    "Повідомлення — від 1 до 280 символів.": "Message: 1 to 280 characters.",
    "Не можна писати самому собі.": "You cannot message yourself.",
    "Не можна заблокувати себе.": "You cannot block yourself.",
    "Не можна підписатися на себе.": "You cannot follow yourself.",
    "Не можна скаржитися на себе.": "You cannot report yourself.",
    "Не можна скаржитися на власний допис.":
        "You cannot report your own post.",
    "Не можна скаржитися на власний вміст.":
        "You cannot report your own content.",
    "Об'єкт скарги не знайдено.": "Report target not found.",
    "Апеляцію має розглянути інший модератор.":
        "An appeal must be reviewed by another moderator.",
    "Шаблон не знайдено.": "Template not found.",
    "Образ не знайдено.": "Look not found.",
    "Дайте образу назву.": "Give the look a name.",
    "Вести ефіри можуть лише дорослі.": "Only adults can host live streams.",
    "Чат ефіру недоступний за віком.":
        "Live chat is unavailable for your age band.",
    "Підписка на цього користувача недоступна.":
        "Following this user is unavailable.",
    "Отримувача не знайдено.": "Recipient not found.",
    "Чат недоступний.": "Chat unavailable.",
    "Канал не знайдено.": "Channel not found.",
    "Канал недоступний.": "Channel unavailable.",
    "Канали створюють власник і модератори.":
        "Only the owner and moderators create channels.",
    "Вкажіть назву й тип каналу.": "Enter channel name and type.",
    "Оголошення пишуть власник і модератори.":
        "Only the owner and moderators post announcements.",
    "Назва й 1–49 учасників групового чату.":
        "Group chat needs a name and 1–49 members.",
    "У чаті максимум 50 учасників.": "Chat holds at most 50 members.",
    "Додавати учасників може власник чату.":
        "Only the chat owner adds members.",
    "Додати цього учасника недоступно.": "Cannot add this member.",
    "Учасника не знайдено.": "Member not found.",
    "Ролі призначає власник.": "Only the owner assigns roles.",
    "Спільнота з такою адресою вже існує.":
        "A community with this address already exists.",
    "Долучитися до цієї спільноти недоступно.":
        "Joining this community is unavailable.",
    "Публікувати у спільноті можуть лише її учасники.":
        "Only members can post in the community.",
    "Брати участь можуть лише учасники спільноти.":
        "Only community members can take part.",
    "Голосувати можуть лише учасники спільноти.":
        "Only community members can vote.",
    "Запити розглядають власник і модератори.":
        "Owner and moderators review requests.",
    "Налаштування спільноти — лише власник.":
        "Community settings are owner-only.",
    "Видалити спільноту може лише власник.":
        "Only the owner can delete the community.",
    "Невідомий код мови спільноти.": "Unknown community language code.",
    "Адреса спільноти: 3–40 символів, латиниця, цифри й дефіси.":
        "Community address: 3–40 characters, letters, digits, hyphens.",
    "Дроп спільноти створює її власник або модератор.":
        "Community drops are created by its owner or moderator.",
    "Цей дроп — лише для учасників спільноти.":
        "This drop is for community members only.",
    "Частка спільноти: 0–50%.": "Community share: 0–50%.",
    "Подія недоступна.": "Event unavailable.",
    "Подія має бути в майбутньому.": "Event must be in the future.",
    "Дата події має бути в майбутньому.": "Event date must be in the future.",
    "Вкажіть дату й час події.": "Enter event date and time.",
    "Вкажіть коректну дату й час події.": "Enter a valid event date and time.",
    "Заповніть місто, назву й місце.": "Fill in city, name and place.",
    "Назва події — до 80 символів, опис — до 300.":
        "Event name up to 80 characters, description up to 300.",
    "Опис події неприйнятний.": "Event description is not acceptable.",
    "Назва міста неприйнятна.": "City name is not acceptable.",
    "Офлайн-події лише для дорослих.": "Offline events are adults-only.",
    "Офлайн-події створюють лише дорослі.":
        "Only adults create offline events.",
    "Події можуть створювати лише учасники спільноти.":
        "Only community members can create events.",
    "Дедлайн має бути після початку події.":
        "Deadline must be after the event start.",
    "Кінець має бути після початку.": "End must be after start.",
    "Турнір уже завершено.": "Tournament already finished.",
    "Турнір уже завершено: голосування закрито.":
        "Tournament finished: voting closed.",
    "Це не турнір образів.": "This is not a look tournament.",
    "Некоректний дедлайн турніру.": "Invalid tournament deadline.",
    "Голосування недоступне.": "Voting unavailable.",
    "Голосувати можна лише за чужий образ дня.":
        "Vote only for someone else's look of the day.",
    "За власний образ голосувати не можна.":
        "You cannot vote for your own look.",
    "Місію не знайдено.": "Mission not found.",
    "Місію ще не виконано.": "Mission not completed yet.",
    "Нагороду за цю місію вже отримано.":
        "Mission reward already claimed.",
    "Сезонний челендж ще не виконано.": "Season challenge not completed yet.",
    "Сезонну нагороду вже отримано.": "Season reward already claimed.",
    "У вас немає невідкритих ящиків.": "You have no unopened crates.",
    "Цей ящик уже відкрито.": "This crate is already opened.",
    "Колекцію зібрано повністю — ящик лишиться на майбутні речі.":
        "Collection complete — the crate stays for future items.",
    "Подарунок не знайдено в каталозі.": "Gift not found in the catalog.",
    "Дарувати можна лише рідкісні, епічні або легендарні речі.":
        "Only rare, epic or legendary items can be gifted.",
    "Річ уже передано або отримувач її має.":
        "Item already transferred or recipient owns it.",
    "У цього користувача вже є така річ.": "This user already owns this item.",
    "Ця річ уже у вашій колекції.": "This item is already in your collection.",
    "Цієї речі немає у вашій колекції.": "This item is not in your collection.",
    "Цю річ не продають у магазині.": "This item is not sold in the shop.",
    "Річ уже виставлено на продаж.": "Item already listed for sale.",
    "Лістинг не знайдено.": "Listing not found.",
    "Лістинг уже продано або не вистачає монет.":
        "Listing sold or not enough coins.",
    "Не можна купити власну річ.": "You cannot buy your own item.",
    "Не можна купити власне видання.": "You cannot buy your own edition.",
    "Тираж вичерпано або не вистачає монет.":
        "Edition sold out or not enough coins.",
    "Ліміт на руки в цьому дропі вичерпано.":
        "Per-person limit in this drop reached.",
    "Ціна: 1–10 000 000 монет.": "Price: 1–10,000,000 coins.",
    "Код недійсний або вже використаний.": "Code invalid or already used.",
    "Код уже використано або тираж вичерпано.":
        "Code used or edition exhausted.",
    "Кодів не може бути більше, ніж залишок тиражу.":
        "Codes cannot exceed the remaining edition.",
    "Кількість кодів: 1–1000.": "Number of codes: 1–1000.",
    "Творець не може погасити власний код.":
        "Creator cannot redeem their own code.",
    "Некоректні параметри продукту.": "Invalid product parameters.",
    "Оберіть слот посадки й назву продукту.":
        "Choose a fit slot and product name.",
    "Назва речі неприйнятна.": "Item name is not acceptable.",
    "Така річ уже подана іншим дизайнером.":
        "Another designer already submitted this item.",
    "Підтвердьте, що це ваша власна робота.":
        "Confirm this is your own work.",
    "Підтвердьте права на дизайн і товарний знак продукту.":
        "Confirm rights to the product design and trademark.",
    "Ревʼю продуктів — лише модерація.": "Product review is moderation-only.",
    "Лише модератори каталогу.": "Catalog moderators only.",
    "Превʼю доступне бренду й модерації.":
        "Preview is available to the brand and moderation.",
    "Вкажіть причину відхилення.": "Enter the rejection reason.",
    "Посадка поза межами шаблону слота або некоректний тираж/ціна.":
        "Fit outside slot template or invalid edition/price.",
    "Фото продукту: лише PNG/JPEG/GIF/WebP за сигнатурою.":
        "Product photo: PNG/JPEG/GIF/WebP by signature only.",
    "Підтримуються зображення PNG/JPEG/GIF/WebP або відео MP4/WebM.":
        "Supported: PNG/JPEG/GIF/WebP images or MP4/WebM video.",
    "Підтримуються аудіо WebM/Ogg/WAV/M4A/MP3.":
        "Supported audio: WebM/Ogg/WAV/M4A/MP3.",
    "Невідома аудиторія допису.": "Unknown post audience.",
    "Невідома аудиторія історії.": "Unknown story audience.",
    "Невідома категорія скарги.": "Unknown report category.",
    "Невідомий тип скарги.": "Unknown report type.",
    "Об'єкт скарги не знайдено.": "Reported object not found.",
    "Скаргу не знайдено.": "Report not found.",
    "Апеляцію не знайдено.": "Appeal not found.",
    "Опишіть апеляцію (від 10 символів).":
        "Describe the appeal (at least 10 characters).",
    "Некоректний страйк.": "Invalid strike.",
    "Страйк не знайдено.": "Strike not found.",
    "Невідома тема.": "Unknown topic.",
    "Невідома реакція.": "Unknown reaction.",
    "Реакція недоступна.": "Reaction unavailable.",
    "Варіант не знайдено.": "Option not found.",
    "Опитування або варіант не знайдено.": "Poll or option not found.",
    "Це опитування недоступне.": "This poll is unavailable.",
    "Відповідь недоступна.": "Reply unavailable.",
    "Дія недоступна.": "Action unavailable.",
    "Ефір недоступний.": "Stream unavailable.",
    "Ефір уже завершено.": "Stream already ended.",
    "Немає активного ефіру для сигналізації.":
        "No active stream for signalling.",
    "Сигнал завеликий.": "Signal too large.",
    "Сигнал недоступний.": "Signal unavailable.",
    "Пропозицію вже змінено.": "The offer has already changed.",
    "Некоректний сигнал.": "Invalid signal.",
    "Некоректна частка перегляду.": "Invalid watch fraction.",
    "Субтитри не знайдено.": "Captions not found.",
    "Статтю не знайдено.": "Article not found.",
    "Заповніть тему й повідомлення.": "Fill in subject and message.",
    "Шаблон або допис не знайдено.": "Template or post not found.",
    "Вкажіть час запланованої публікації.":
        "Enter the scheduled publish time.",
    "Час публікації: у майбутньому, щонайбільше за 30 днів.":
        "Publish time: in the future, at most 30 days ahead.",
    "Некоректна дата дропу.": "Invalid drop date.",
    "Колір — у форматі #rrggbb.": "Color in #rrggbb format.",
    "Недозволена зачіска.": "Hairstyle not allowed.",
    "Недозволене значення образу.": "Look value not allowed.",
    "Недозволені значення аватара.": "Avatar values not allowed.",
    "Створення образу з фото доступне лише повнолітнім.":
        "Creating a look from a photo is adults-only.",
    "Потрібна явна згода й підтвердження, що фото ваше.":
        "Explicit consent and confirmation the photo is yours are required.",
    "ШІ-персонажа не знайдено.": "AI character not found.",
    "ШІ-персонажа вимкнено власником.": "AI character disabled by owner.",
    "ШІ-персонажі не беруть участі в економіці.":
        "AI characters do not take part in the economy.",
    "ШІ-персонажі не ведуть приватних розмов.":
        "AI characters do not hold private conversations.",
    "ШІ-персонажів створюють лише дорослі люди.":
        "Only adult humans create AI characters.",
    "Щонайбільше 3 ШІ-персонажі на власника.":
        "At most 3 AI characters per owner.",
    "Дашборд власника — лише для оператора.":
        "Owner dashboard is operator-only.",
    "Фінанси власника — лише для оператора.":
        "Owner finances are operator-only.",
    "Підпис не підтверджено.": "Signature not verified.",
    "Приватність: public або private.": "Privacy: public or private.",
    "Невідомий статус допису.": "Unknown post status.",
    "Некоректний push endpoint.": "Invalid push endpoint.",
    "Підтвердьте, що це ваш архів (до 200 КБ).":
        "Confirm this is your archive (up to 200 KB).",
    "Passkey відхилено з міркувань безпеки.":
        "Passkey rejected for security reasons.",
    "API-токену недоступні економіка й налаштування":
        "Economy and settings are unavailable to API tokens",
    "scope: read або write.": "scope: read or write.",
    "decision: approve або reject.": "decision: approve or reject.",
    "Назва й scope (read/write) токена.": "Token name and scope (read/write).",
    "Підтримуються зображення PNG, JPEG, GIF, WebP ":
        "Supported images: PNG, JPEG, GIF, WebP ",
    "Продукти подають бізнес-сторінки: увімкніть бізнес-профіль":
        "Products are submitted by business pages: enable a business profile",
    "Видаляти учасників можуть власник":
        "Members can be removed by the owner",
    "Опитування: питання до 200 символів і 2–4 різні ":
        "Poll: question up to 200 characters and 2–4 distinct ",
    "Вебхук: https URL і події з edition.sale, gift.received, ":
        "Webhook: https URL and events from edition.sale, gift.received, ",
    "Власник не може покинути власну спільноту; ":
        "Owner cannot leave their own community; ",
    "Допис: від 1 до ": "Post: from 1 to ",
    "Фото не надсилається на сервер: аналіз відбувається ":
        "Photo is not sent to the server: analysis happens ",
    "Потрібні ім'я, розкриття 10–300 символів і підтвердження, ":
        "Name, disclosure of 10–300 characters and confirmation required, ",
    "Інвайти створює лише оператор.": "Only the operator creates invites.",
    "Інвайти відкликає лише оператор.": "Only the operator revokes invites.",
    "Заявки обробляє лише оператор.": "Only the operator handles applications.",
    "Некоректний статус заявки.": "Invalid application status.",
    "Заявку не знайдено або вже оброблено.":
        "Application not found or already handled.",
    "Інвайт не знайдено або вже відкликано.":
        "Invite not found or already revoked.",
    "Перший акаунт власника: потрібен код bootstrap із середовища сервера.":
        "Owner's first account: the bootstrap code from the server"
        " environment is required.",
    "Абонента не знайдено.": "Person not found.",
    "Вкажіть ім'я й погодьтеся з правилами бети.":
        "Enter your name and agree to the beta rules.",
    "Власник уже має доступ до свого каналу.":
        "The owner already has access to their channel.",
    "Дзвонити можна лише взаємним підписникам.":
        "You can only call mutual followers.",
    "Дзвінок не знайдено.": "Call not found.",
    "Дзвінок недоступний.": "Call unavailable.",
    "Дія з дзвінком недоступна.": "Call action unavailable.",
    "Експерименти — лише для оператора.": "Experiments are operator-only.",
    "Забагато дзвінків. Зачекайте трохи.": "Too many calls. Please wait.",
    "Код запрошення вже вичерпаний.": "Invite code already used up.",
    "Код запрошення недійсний або вичерпаний.":
        "Invite code is invalid or used up.",
    "Лінія зайнята.": "Line is busy.",
    "Напишіть повідомлення фідбеку.": "Write a feedback message.",
    "Не вистачає монет або доступ уже куплено.":
        "Not enough coins or access already bought.",
    "Не вистачає монет або квиток уже куплено.":
        "Not enough coins or ticket already bought.",
    "Некоректний сигнал дзвінка.": "Invalid call signal.",
    "Некоректні параметри інвайта.": "Invalid invite parameters.",
    "Організатор не купує квиток на власну подію.":
        "Organizers do not buy tickets to their own event.",
    "Платний канал не знайдено.": "Paid channel not found.",
    "Платну подію не знайдено.": "Paid event not found.",
    "Платні канали створюють лише дорослі.":
        "Only adults create paid channels.",
    "Подія платна: спочатку купіть квиток.":
        "This event is paid: buy a ticket first.",
    "Потрібна університетська пошта (домен .edu / .ac).":
        "A university email is required (.edu / .ac domain).",
    "Спочатку купіть доступ до каналу.": "Buy channel access first.",
    "ШІ-персонажі не є тестерами.": "AI characters are not beta testers.",
    "Дзвінки каналу доступні учасникам спільноти.": "Channel calls are available to community members.",
    "Спочатку відкрийте доступ до платного каналу.": "Unlock the paid channel first.",
    "ШІ-персонажі не беруть участі у дзвінках.": "AI characters do not join calls.",
    "Модератор видалив вас із цього дзвінка.": "A moderator removed you from this call.",
    "Кімната заповнена (максимум 8 учасників).": "The room is full (maximum 8 participants).",
    "Дзвінок недоступний через блокування.": "The call is unavailable because of blocking.",
    "Неповнолітні можуть бути у дзвінку лише з взаємними підписниками.": "Minors can join a call only with mutual followers.",
    "Забагато групових дзвінків. Зачекайте трохи.": "Too many group calls. Please wait.",
    "Дзвінок уже завершено.": "The call has already ended.",
    "Ви не у цьому дзвінку.": "You are not in this call.",
    "Модерація дзвінка недоступна.": "Call moderation is unavailable.",
    "Дія модерації недоступна.": "Moderation action unavailable.",
    "Завершити дзвінок може ведучий або модератор.": "Only the host or a moderator can end the call.",
    "Витрати записує лише оператор.": "Only the operator records spend.",
    "Перевірте суму й дати періоду.": "Check the amount and period dates.",
    "Перевірте канал, суму й період.": "Check the channel, amount and period.",
    "Подарунок не знайдено.": "Gift not found.",
    "Подарунок уже недоступний.": "This gift is no longer available.",
    "Близькі друзі недоступні.": "Close friends are unavailable.",
    "Офлайн-зустрічі доступні лише дорослим.":
        "Offline meetups are for adults only.",
    "Тиражні речі передаються лише через маркетплейс, щоб серійник не дублювався.":
        "Limited-edition items move only through the marketplace, so serials never duplicate.",
    'ШІ-акаунти не змінюють нік.': 'AI accounts cannot change their nickname.',
    'Нік: 3–30 символів, лише латинські літери, цифри або _.': 'Nickname: 3-30 characters, Latin letters, digits or _ only.',
    'Це ваш поточний нік.': 'That is your current nickname.',
    'Цей нік зарезервовано.': 'This nickname is reserved.',
    'Цей нік уже зайнятий.': 'This nickname is already taken.',
    'ШІ-помічнику можна писати лише текстом.': 'You can only text the AI assistant.',
    'Додайте файл вкладення.': 'Add an attachment file.',
    'Файл завеликий (максимум 10 МБ).': 'The file is too large (maximum 10 MB).',
    'Фото завелике (максимум 5 МБ).': 'The photo is too large (maximum 5 MB).',
    'Файл не схожий на фото PNG/JPEG/GIF/WebP.': 'The file does not look like a PNG/JPEG/GIF/WebP photo.',
    'Підтримуються фото PNG/JPEG/GIF/WebP і документи: ': 'Supported: photos PNG/JPEG/GIF/WebP and documents: ',
    'Приватне спілкування дорослого з дитиною 13–15 років': 'Private messaging between an adult and a child aged 13-15',
}
