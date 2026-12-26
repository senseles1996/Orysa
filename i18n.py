"""Локалізація Orysa: архітектура для всіх мов світу.

Кожна локаль — словник рядків інтерфейсу; відсутні ключі падають на
англійську, потім українську. Щоб додати мову: новий запис у LOCALES
(код BCP-47, рідна назва, напрямок письма, переклади ключів CORE_KEYS).
RTL-мови (арабська, іврит, перська, урду) отримують dir="rtl" в <html>.
"""

from __future__ import annotations

CORE_KEYS = (
    "feed", "watch", "people", "communities", "trending", "messages",
    "notifications", "my_profile", "my_avatar", "saved", "collections",
    "missions", "settings", "season", "logout", "login", "register",
    "chats", "profile", "avatar", "language", "publish", "search",
    "skip_to_content", "main_nav", "bottom_nav", "tagline",
    "for_you", "latest", "following_tab", "vertical_feed", "whats_new",
    "post_text", "photo_video", "add_poll", "welcome_to", "create_account",
    "latest_posts", "feed_empty", "people_heading", "communities_heading",
)

# code -> (рідна назва, dir, {ключ: переклад})
LOCALES: dict[str, tuple[str, str, dict[str, str]]] = {
    "uk": ("Українська", "ltr", {
        "feed": "Стрічка", "watch": "Дивитися", "people": "Люди",
        "communities": "Спільноти", "trending": "Тренди",
        "messages": "Повідомлення", "notifications": "Сповіщення",
        "my_profile": "Мій профіль", "my_avatar": "Мій аватар",
        "saved": "Збережене", "collections": "Колекції",
        "missions": "Місії", "settings": "Налаштування", "season": "Сезон",
        "logout": "Вийти", "login": "Увійти", "register": "Зареєструватися",
        "chats": "Чати", "profile": "Профіль", "avatar": "Аватар",
        "language": "Мова", "publish": "Опублікувати", "search": "Знайти",
        "skip_to_content": "Перейти до вмісту",
        "main_nav": "Головна навігація", "bottom_nav": "Основна навігація",
        "tagline": "Твоє життя. Твій образ. Твої люди.",
        "for_you": "Для вас", "latest": "Найновіші",
        "following_tab": "За підписками",
        "vertical_feed": "▶ Вертикальна стрічка",
        "whats_new": "Що у вас нового", "post_text": "Текст допису",
        "photo_video": "📷 Фото/відео", "add_poll": "📊 Додати опитування",
        "welcome_to": "Ласкаво просимо до", "create_account": "Створити акаунт",
        "latest_posts": "Останні дописи",
        "feed_empty": "Поки що тут порожньо. Станьте першим, хто щось опублікує!",
        "people_heading": "Люди", "communities_heading": "Спільноти",
    }),
    "en": ("English", "ltr", {
        "feed": "Feed", "watch": "Watch", "people": "People",
        "communities": "Communities", "trending": "Trending",
        "messages": "Messages", "notifications": "Notifications",
        "my_profile": "My profile", "my_avatar": "My avatar",
        "saved": "Saved", "collections": "Collections",
        "missions": "Missions", "settings": "Settings", "season": "Season",
        "logout": "Log out", "login": "Log in", "register": "Sign up",
        "chats": "Chats", "profile": "Profile", "avatar": "Avatar",
        "language": "Language", "publish": "Publish", "search": "Search",
        "skip_to_content": "Skip to content",
        "main_nav": "Main navigation", "bottom_nav": "Primary navigation",
        "tagline": "Your life. Your look. Your people.",
        "for_you": "For you", "latest": "Latest",
        "following_tab": "Following", "vertical_feed": "▶ Vertical feed",
        "whats_new": "What's new", "post_text": "Post text",
        "photo_video": "📷 Photo/video", "add_poll": "📊 Add a poll",
        "welcome_to": "Welcome to", "create_account": "Create account",
        "latest_posts": "Latest posts",
        "feed_empty": "Nothing here yet. Be the first to post!",
        "people_heading": "People", "communities_heading": "Communities",
    }),
    "es": ("Español", "ltr", {
        "feed": "Inicio", "watch": "Ver", "people": "Personas",
        "communities": "Comunidades", "trending": "Tendencias",
        "messages": "Mensajes", "notifications": "Notificaciones",
        "my_profile": "Mi perfil", "my_avatar": "Mi avatar",
        "saved": "Guardado", "collections": "Colecciones",
        "missions": "Misiones", "settings": "Ajustes", "season": "Temporada",
        "logout": "Cerrar sesión", "login": "Iniciar sesión",
        "register": "Registrarse", "chats": "Chats", "profile": "Perfil",
        "avatar": "Avatar", "language": "Idioma", "publish": "Publicar",
        "search": "Buscar", "skip_to_content": "Saltar al contenido",
        "main_nav": "Navegación principal", "bottom_nav": "Navegación principal",
        "tagline": "Tu vida. Tu estilo. Tu gente.",
    }),
    "de": ("Deutsch", "ltr", {
        "feed": "Feed", "watch": "Ansehen", "people": "Leute",
        "communities": "Communities", "trending": "Trends",
        "messages": "Nachrichten", "notifications": "Benachrichtigungen",
        "my_profile": "Mein Profil", "my_avatar": "Mein Avatar",
        "saved": "Gespeichert", "collections": "Sammlungen",
        "missions": "Missionen", "settings": "Einstellungen",
        "season": "Saison", "logout": "Abmelden", "login": "Anmelden",
        "register": "Registrieren", "chats": "Chats", "profile": "Profil",
        "avatar": "Avatar", "language": "Sprache", "publish": "Veröffentlichen",
        "search": "Suchen", "skip_to_content": "Zum Inhalt springen",
        "main_nav": "Hauptnavigation", "bottom_nav": "Hauptnavigation",
        "tagline": "Dein Leben. Dein Look. Deine Leute.",
    }),
    "fr": ("Français", "ltr", {
        "feed": "Fil", "watch": "Regarder", "people": "Personnes",
        "communities": "Communautés", "trending": "Tendances",
        "messages": "Messages", "notifications": "Notifications",
        "my_profile": "Mon profil", "my_avatar": "Mon avatar",
        "saved": "Enregistrés", "collections": "Collections",
        "missions": "Missions", "settings": "Paramètres", "season": "Saison",
        "logout": "Se déconnecter", "login": "Se connecter",
        "register": "S'inscrire", "chats": "Discussions", "profile": "Profil",
        "avatar": "Avatar", "language": "Langue", "publish": "Publier",
        "search": "Rechercher", "skip_to_content": "Aller au contenu",
        "main_nav": "Navigation principale", "bottom_nav": "Navigation principale",
        "tagline": "Ta vie. Ton style. Tes gens.",
    }),
    "pt": ("Português", "ltr", {
        "feed": "Feed", "watch": "Assistir", "people": "Pessoas",
        "communities": "Comunidades", "trending": "Em alta",
        "messages": "Mensagens", "notifications": "Notificações",
        "my_profile": "Meu perfil", "my_avatar": "Meu avatar",
        "saved": "Salvos", "collections": "Coleções", "missions": "Missões",
        "settings": "Configurações", "season": "Temporada",
        "logout": "Sair", "login": "Entrar", "register": "Cadastrar-se",
        "chats": "Conversas", "profile": "Perfil", "avatar": "Avatar",
        "language": "Idioma", "publish": "Publicar", "search": "Buscar",
        "skip_to_content": "Pular para o conteúdo",
        "main_nav": "Navegação principal", "bottom_nav": "Navegação principal",
        "tagline": "Sua vida. Seu estilo. Sua gente.",
    }),
    "it": ("Italiano", "ltr", {
        "feed": "Feed", "watch": "Guarda", "people": "Persone",
        "communities": "Comunità", "trending": "Tendenze",
        "messages": "Messaggi", "notifications": "Notifiche",
        "my_profile": "Il mio profilo", "my_avatar": "Il mio avatar",
        "saved": "Salvati", "collections": "Collezioni", "missions": "Missioni",
        "settings": "Impostazioni", "season": "Stagione", "logout": "Esci",
        "login": "Accedi", "register": "Registrati", "chats": "Chat",
        "profile": "Profilo", "avatar": "Avatar", "language": "Lingua",
        "publish": "Pubblica", "search": "Cerca",
        "skip_to_content": "Vai al contenuto",
        "main_nav": "Navigazione principale", "bottom_nav": "Navigazione principale",
        "tagline": "La tua vita. Il tuo stile. La tua gente.",
    }),
    "pl": ("Polski", "ltr", {
        "feed": "Aktualności", "watch": "Oglądaj", "people": "Ludzie",
        "communities": "Społeczności", "trending": "Na czasie",
        "messages": "Wiadomości", "notifications": "Powiadomienia",
        "my_profile": "Mój profil", "my_avatar": "Mój awatar",
        "saved": "Zapisane", "collections": "Kolekcje", "missions": "Misje",
        "settings": "Ustawienia", "season": "Sezon", "logout": "Wyloguj",
        "login": "Zaloguj", "register": "Zarejestruj się", "chats": "Czaty",
        "profile": "Profil", "avatar": "Awatar", "language": "Język",
        "publish": "Opublikuj", "search": "Szukaj",
        "skip_to_content": "Przejdź do treści",
        "main_nav": "Nawigacja główna", "bottom_nav": "Nawigacja główna",
        "tagline": "Twoje życie. Twój styl. Twoi ludzie.",
    }),
    "zh": ("中文", "ltr", {
        "feed": "动态", "watch": "观看", "people": "用户",
        "communities": "社区", "trending": "热门", "messages": "消息",
        "notifications": "通知", "my_profile": "我的主页",
        "my_avatar": "我的形象", "saved": "已保存", "collections": "收藏",
        "missions": "任务", "settings": "设置", "season": "赛季",
        "logout": "退出登录", "login": "登录", "register": "注册",
        "chats": "聊天", "profile": "主页", "avatar": "形象",
        "language": "语言", "publish": "发布", "search": "搜索",
        "skip_to_content": "跳到内容", "main_nav": "主导航",
        "bottom_nav": "主导航", "tagline": "你的生活。你的形象。你的人。",
    }),
    "ja": ("日本語", "ltr", {
        "feed": "フィード", "watch": "見る", "people": "ユーザー",
        "communities": "コミュニティ", "trending": "トレンド",
        "messages": "メッセージ", "notifications": "通知",
        "my_profile": "マイプロフィール", "my_avatar": "マイアバター",
        "saved": "保存済み", "collections": "コレクション",
        "missions": "ミッション", "settings": "設定", "season": "シーズン",
        "logout": "ログアウト", "login": "ログイン", "register": "登録",
        "chats": "チャット", "profile": "プロフィール", "avatar": "アバター",
        "language": "言語", "publish": "投稿", "search": "検索",
        "skip_to_content": "コンテンツへスキップ", "main_nav": "メインナビ",
        "bottom_nav": "メインナビ", "tagline": "あなたの人生。あなたの姿。あなたの人々。",
    }),
    "ko": ("한국어", "ltr", {
        "feed": "피드", "watch": "보기", "people": "사용자",
        "communities": "커뮤니티", "trending": "트렌드", "messages": "메시지",
        "notifications": "알림", "my_profile": "내 프로필",
        "my_avatar": "내 아바타", "saved": "저장됨", "collections": "컬렉션",
        "missions": "미션", "settings": "설정", "season": "시즌",
        "logout": "로그아웃", "login": "로그인", "register": "가입하기",
        "chats": "채팅", "profile": "프로필", "avatar": "아바타",
        "language": "언어", "publish": "게시", "search": "검색",
        "skip_to_content": "콘텐츠로 건너뛰기", "main_nav": "기본 탐색",
        "bottom_nav": "기본 탐색", "tagline": "당신의 삶. 당신의 모습. 당신의 사람들.",
    }),
    "hi": ("हिन्दी", "ltr", {
        "feed": "फ़ीड", "watch": "देखें", "people": "लोग",
        "communities": "समुदाय", "trending": "ट्रेंडिंग", "messages": "संदेश",
        "notifications": "सूचनाएँ", "my_profile": "मेरी प्रोफ़ाइल",
        "my_avatar": "मेरा अवतार", "saved": "सहेजा गया",
        "collections": "संग्रह", "missions": "मिशन", "settings": "सेटिंग्स",
        "season": "सीज़न", "logout": "लॉग आउट", "login": "लॉग इन",
        "register": "साइन अप", "chats": "चैट", "profile": "प्रोफ़ाइल",
        "avatar": "अवतार", "language": "भाषा", "publish": "प्रकाशित करें",
        "search": "खोजें", "skip_to_content": "सामग्री पर जाएँ",
        "main_nav": "मुख्य नेविगेशन", "bottom_nav": "मुख्य नेविगेशन",
        "tagline": "आपका जीवन। आपका रूप। आपके लोग।",
    }),
    "ar": ("العربية", "rtl", {
        "feed": "الخلاصة", "watch": "مشاهدة", "people": "الأشخاص",
        "communities": "المجتمعات", "trending": "الرائج", "messages": "الرسائل",
        "notifications": "الإشعارات", "my_profile": "ملفي الشخصي",
        "my_avatar": "صورتي الرمزية", "saved": "المحفوظة",
        "collections": "المجموعات", "missions": "المهام",
        "settings": "الإعدادات", "season": "الموسم", "logout": "تسجيل الخروج",
        "login": "تسجيل الدخول", "register": "إنشاء حساب",
        "chats": "المحادثات", "profile": "الملف الشخصي", "avatar": "الصورة الرمزية",
        "language": "اللغة", "publish": "نشر", "search": "بحث",
        "skip_to_content": "تخطَّ إلى المحتوى", "main_nav": "التنقل الرئيسي",
        "bottom_nav": "التنقل الرئيسي", "tagline": "حياتك. مظهرك. ناسك.",
    }),
    "he": ("עברית", "rtl", {
        "feed": "פיד", "watch": "צפייה", "people": "אנשים",
        "communities": "קהילות", "trending": "מגמות", "messages": "הודעות",
        "notifications": "התראות", "my_profile": "הפרופיל שלי",
        "my_avatar": "האווטאר שלי", "saved": "שמורים", "collections": "אוספים",
        "missions": "משימות", "settings": "הגדרות", "season": "עונה",
        "logout": "התנתקות", "login": "התחברות", "register": "הרשמה",
        "chats": "צ׳אטים", "profile": "פרופיל", "avatar": "אווטאר",
        "language": "שפה", "publish": "פרסום", "search": "חיפוש",
        "skip_to_content": "דילוג לתוכן", "main_nav": "ניווט ראשי",
        "bottom_nav": "ניווט ראשי", "tagline": "החיים שלך. המראה שלך. האנשים שלך.",
    }),
    "fa": ("فارسی", "rtl", {
        "feed": "خوراک", "watch": "تماشا", "people": "مردم",
        "communities": "جوامع", "trending": "داغ", "messages": "پیام‌ها",
        "notifications": "اعلان‌ها", "my_profile": "نمایه من",
        "my_avatar": "آواتار من", "saved": "ذخیره‌شده", "collections": "مجموعه‌ها",
        "missions": "مأموریت‌ها", "settings": "تنظیمات", "season": "فصل",
        "logout": "خروج", "login": "ورود", "register": "ثبت‌نام",
        "chats": "گفتگوها", "profile": "نمایه", "avatar": "آواتار",
        "language": "زبان", "publish": "انتشار", "search": "جستجو",
        "skip_to_content": "پرش به محتوا", "main_nav": "ناوبری اصلی",
        "bottom_nav": "ناوبری اصلی", "tagline": "زندگی تو. ظاهر تو. مردم تو.",
    }),
    "ur": ("اردو", "rtl", {
        "feed": "فیڈ", "watch": "دیکھیں", "people": "لوگ",
        "communities": "کمیونٹیز", "trending": "ٹرینڈنگ", "messages": "پیغامات",
        "notifications": "اطلاعات", "my_profile": "میری پروفائل",
        "my_avatar": "میرا اوتار", "saved": "محفوظ", "collections": "مجموعے",
        "missions": "مشنز", "settings": "ترتیبات", "season": "سیزن",
        "logout": "لاگ آؤٹ", "login": "لاگ ان", "register": "سائن اپ",
        "chats": "چیٹس", "profile": "پروفائل", "avatar": "اوتار",
        "language": "زبان", "publish": "شائع کریں", "search": "تلاش",
        "skip_to_content": "مواد پر جائیں", "main_nav": "مرکزی نیویگیشن",
        "bottom_nav": "مرکزی نیویگیشن", "tagline": "آپ کی زندگی۔ آپ کا انداز۔ آپ کے لوگ۔",
    }),
    "tr": ("Türkçe", "ltr", {
        "feed": "Akış", "watch": "İzle", "people": "Kişiler",
        "communities": "Topluluklar", "trending": "Gündem",
        "messages": "Mesajlar", "notifications": "Bildirimler",
        "my_profile": "Profilim", "my_avatar": "Avatarım",
        "saved": "Kaydedilenler", "collections": "Koleksiyonlar",
        "missions": "Görevler", "settings": "Ayarlar", "season": "Sezon",
        "logout": "Çıkış yap", "login": "Giriş yap", "register": "Kaydol",
        "chats": "Sohbetler", "profile": "Profil", "avatar": "Avatar",
        "language": "Dil", "publish": "Yayınla", "search": "Ara",
        "skip_to_content": "İçeriğe geç", "main_nav": "Ana gezinme",
        "bottom_nav": "Ana gezinme", "tagline": "Hayatın. Tarzın. İnsanların.",
    }),
    "id": ("Bahasa Indonesia", "ltr", {
        "feed": "Beranda", "watch": "Tonton", "people": "Orang",
        "communities": "Komunitas", "trending": "Trending",
        "messages": "Pesan", "notifications": "Notifikasi",
        "my_profile": "Profil saya", "my_avatar": "Avatar saya",
        "saved": "Tersimpan", "collections": "Koleksi", "missions": "Misi",
        "settings": "Pengaturan", "season": "Musim", "logout": "Keluar",
        "login": "Masuk", "register": "Daftar", "chats": "Obrolan",
        "profile": "Profil", "avatar": "Avatar", "language": "Bahasa",
        "publish": "Terbitkan", "search": "Cari",
        "skip_to_content": "Lewati ke konten", "main_nav": "Navigasi utama",
        "bottom_nav": "Navigasi utama", "tagline": "Hidupmu. Gayamu. Orang-orangmu.",
    }),
    "vi": ("Tiếng Việt", "ltr", {
        "feed": "Bảng tin", "watch": "Xem", "people": "Mọi người",
        "communities": "Cộng đồng", "trending": "Xu hướng",
        "messages": "Tin nhắn", "notifications": "Thông báo",
        "my_profile": "Trang cá nhân", "my_avatar": "Avatar của tôi",
        "saved": "Đã lưu", "collections": "Bộ sưu tập", "missions": "Nhiệm vụ",
        "settings": "Cài đặt", "season": "Mùa", "logout": "Đăng xuất",
        "login": "Đăng nhập", "register": "Đăng ký", "chats": "Trò chuyện",
        "profile": "Trang cá nhân", "avatar": "Avatar", "language": "Ngôn ngữ",
        "publish": "Đăng", "search": "Tìm kiếm",
        "skip_to_content": "Chuyển đến nội dung", "main_nav": "Điều hướng chính",
        "bottom_nav": "Điều hướng chính", "tagline": "Cuộc sống của bạn. Phong cách của bạn. Mọi người của bạn.",
    }),
    "ru": ("Русский", "ltr", {
        "feed": "Лента", "watch": "Смотреть", "people": "Люди",
        "communities": "Сообщества", "trending": "Тренды",
        "messages": "Сообщения", "notifications": "Уведомления",
        "my_profile": "Мой профиль", "my_avatar": "Мой аватар",
        "saved": "Сохранённое", "collections": "Коллекции",
        "missions": "Миссии", "settings": "Настройки", "season": "Сезон",
        "logout": "Выйти", "login": "Войти", "register": "Зарегистрироваться",
        "chats": "Чаты", "profile": "Профиль", "avatar": "Аватар",
        "language": "Язык", "publish": "Опубликовать", "search": "Найти",
        "skip_to_content": "Перейти к содержимому",
        "main_nav": "Главная навигация", "bottom_nav": "Основная навигация",
        "tagline": "Твоя жизнь. Твой образ. Твои люди.",
    }),
}

# Добір ключів стрічки/композера для локалей, де їх ще не було, та
# розширені ключі дій і форм (uk/en повністю, решта падають на en).
_EXTRA_STRINGS: dict[str, dict[str, str]] = {
    "es": {"for_you": "Para ti", "latest": "Recientes",
           "following_tab": "Siguiendo", "vertical_feed": "▶ Feed vertical",
           "whats_new": "Qué hay de nuevo", "post_text": "Texto de la publicación",
           "photo_video": "📷 Foto/video", "add_poll": "📊 Añadir encuesta",
           "welcome_to": "Bienvenido a", "create_account": "Crear cuenta",
           "latest_posts": "Publicaciones recientes",
           "feed_empty": "Aún no hay nada. ¡Sé el primero en publicar!",
           "people_heading": "Personas", "communities_heading": "Comunidades"},
    "de": {"for_you": "Für dich", "latest": "Neueste",
           "following_tab": "Abonniert", "vertical_feed": "▶ Vertikaler Feed",
           "whats_new": "Was gibt es Neues", "post_text": "Beitragstext",
           "photo_video": "📷 Foto/Video", "add_poll": "📊 Umfrage hinzufügen",
           "welcome_to": "Willkommen bei", "create_account": "Konto erstellen",
           "latest_posts": "Neueste Beiträge",
           "feed_empty": "Hier ist noch nichts. Sei der Erste!",
           "people_heading": "Leute", "communities_heading": "Communities"},
    "fr": {"for_you": "Pour vous", "latest": "Récents",
           "following_tab": "Abonnements", "vertical_feed": "▶ Fil vertical",
           "whats_new": "Quoi de neuf", "post_text": "Texte de la publication",
           "photo_video": "📷 Photo/vidéo", "add_poll": "📊 Ajouter un sondage",
           "welcome_to": "Bienvenue sur", "create_account": "Créer un compte",
           "latest_posts": "Publications récentes",
           "feed_empty": "Rien pour le moment. Soyez le premier à publier !",
           "people_heading": "Personnes", "communities_heading": "Communautés"},
    "pt": {"for_you": "Para você", "latest": "Recentes",
           "following_tab": "Seguindo", "vertical_feed": "▶ Feed vertical",
           "whats_new": "O que há de novo", "post_text": "Texto da publicação",
           "photo_video": "📷 Foto/vídeo", "add_poll": "📊 Adicionar enquete",
           "welcome_to": "Bem-vindo ao", "create_account": "Criar conta",
           "latest_posts": "Publicações recentes",
           "feed_empty": "Nada por aqui ainda. Seja o primeiro a publicar!",
           "people_heading": "Pessoas", "communities_heading": "Comunidades"},
    "it": {"for_you": "Per te", "latest": "Recenti",
           "following_tab": "Seguiti", "vertical_feed": "▶ Feed verticale",
           "whats_new": "Novità", "post_text": "Testo del post",
           "photo_video": "📷 Foto/video", "add_poll": "📊 Aggiungi sondaggio",
           "welcome_to": "Benvenuto su", "create_account": "Crea account",
           "latest_posts": "Post recenti",
           "feed_empty": "Ancora niente. Sii il primo a pubblicare!",
           "people_heading": "Persone", "communities_heading": "Comunità"},
    "pl": {"for_you": "Dla Ciebie", "latest": "Najnowsze",
           "following_tab": "Obserwowane", "vertical_feed": "▶ Pionowy kanał",
           "whats_new": "Co nowego", "post_text": "Treść wpisu",
           "photo_video": "📷 Zdjęcie/wideo", "add_poll": "📊 Dodaj ankietę",
           "welcome_to": "Witaj w", "create_account": "Utwórz konto",
           "latest_posts": "Najnowsze wpisy",
           "feed_empty": "Na razie pusto. Bądź pierwszy!",
           "people_heading": "Ludzie", "communities_heading": "Społeczności"},
    "zh": {"for_you": "推荐", "latest": "最新", "following_tab": "关注",
           "vertical_feed": "▶ 竖屏动态", "whats_new": "有什么新鲜事",
           "post_text": "帖子内容", "photo_video": "📷 照片/视频",
           "add_poll": "📊 添加投票", "welcome_to": "欢迎来到",
           "create_account": "创建账号", "latest_posts": "最新帖子",
           "feed_empty": "这里还没有内容，来发第一条吧！",
           "people_heading": "用户", "communities_heading": "社区"},
    "ja": {"for_you": "おすすめ", "latest": "最新", "following_tab": "フォロー中",
           "vertical_feed": "▶ 縦型フィード", "whats_new": "いまどうしてる？",
           "post_text": "投稿テキスト", "photo_video": "📷 写真/動画",
           "add_poll": "📊 アンケートを追加", "welcome_to": "ようこそ",
           "create_account": "アカウント作成", "latest_posts": "最新の投稿",
           "feed_empty": "まだ何もありません。最初の投稿をしよう！",
           "people_heading": "ユーザー", "communities_heading": "コミュニティ"},
    "ko": {"for_you": "추천", "latest": "최신", "following_tab": "팔로잉",
           "vertical_feed": "▶ 세로 피드", "whats_new": "무슨 일이 있나요",
           "post_text": "게시물 텍스트", "photo_video": "📷 사진/동영상",
           "add_poll": "📊 설문 추가", "welcome_to": "환영합니다",
           "create_account": "계정 만들기", "latest_posts": "최신 게시물",
           "feed_empty": "아직 아무것도 없어요. 첫 게시물을 올려보세요!",
           "people_heading": "사용자", "communities_heading": "커뮤니티"},
    "hi": {"for_you": "आपके लिए", "latest": "नवीनतम",
           "following_tab": "फ़ॉलो कर रहे हैं", "vertical_feed": "▶ वर्टिकल फ़ीड",
           "whats_new": "क्या नया है", "post_text": "पोस्ट का टेक्स्ट",
           "photo_video": "📷 फ़ोटो/वीडियो", "add_poll": "📊 पोल जोड़ें",
           "welcome_to": "में आपका स्वागत है", "create_account": "खाता बनाएँ",
           "latest_posts": "नवीनतम पोस्ट",
           "feed_empty": "अभी यहाँ कुछ नहीं है। पहले पोस्ट करें!",
           "people_heading": "लोग", "communities_heading": "समुदाय"},
    "ar": {"for_you": "لك", "latest": "الأحدث", "following_tab": "المتابَعون",
           "vertical_feed": "▶ الخلاصة العمودية", "whats_new": "ما الجديد",
           "post_text": "نص المنشور", "photo_video": "📷 صورة/فيديو",
           "add_poll": "📊 إضافة استطلاع", "welcome_to": "مرحبًا بك في",
           "create_account": "إنشاء حساب", "latest_posts": "أحدث المنشورات",
           "feed_empty": "لا شيء هنا بعد. كن أول من ينشر!",
           "people_heading": "الأشخاص", "communities_heading": "المجتمعات"},
    "he": {"for_you": "בשבילך", "latest": "החדשים", "following_tab": "עוקב",
           "vertical_feed": "▶ פיד אנכי", "whats_new": "מה חדש",
           "post_text": "טקסט הפוסט", "photo_video": "📷 תמונה/וידאו",
           "add_poll": "📊 הוספת סקר", "welcome_to": "ברוכים הבאים ל",
           "create_account": "יצירת חשבון", "latest_posts": "פוסטים אחרונים",
           "feed_empty": "עדיין ריק כאן. היו הראשונים לפרסם!",
           "people_heading": "אנשים", "communities_heading": "קהילות"},
    "fa": {"for_you": "برای شما", "latest": "تازه‌ترین", "following_tab": "دنبال‌شده‌ها",
           "vertical_feed": "▶ خوراک عمودی", "whats_new": "چه خبر",
           "post_text": "متن پست", "photo_video": "📷 عکس/ویدیو",
           "add_poll": "📊 افزودن نظرسنجی", "welcome_to": "به خوش آمدید",
           "create_account": "ساخت حساب", "latest_posts": "تازه‌ترین پست‌ها",
           "feed_empty": "هنوز چیزی اینجا نیست. اولین نفر باشید!",
           "people_heading": "مردم", "communities_heading": "جوامع"},
    "ur": {"for_you": "آپ کے لیے", "latest": "تازہ ترین", "following_tab": "فالو کر رہے ہیں",
           "vertical_feed": "▶ عمودی فیڈ", "whats_new": "کیا نیا ہے",
           "post_text": "پوسٹ کا متن", "photo_video": "📷 تصویر/ویڈیو",
           "add_poll": "📊 پول شامل کریں", "welcome_to": "میں خوش آمدید",
           "create_account": "اکاؤنٹ بنائیں", "latest_posts": "تازہ ترین پوسٹس",
           "feed_empty": "ابھی یہاں کچھ نہیں۔ پہلی پوسٹ کریں!",
           "people_heading": "لوگ", "communities_heading": "کمیونٹیز"},
    "tr": {"for_you": "Senin için", "latest": "En yeni",
           "following_tab": "Takip edilenler", "vertical_feed": "▶ Dikey akış",
           "whats_new": "Neler oluyor", "post_text": "Gönderi metni",
           "photo_video": "📷 Fotoğraf/video", "add_poll": "📊 Anket ekle",
           "welcome_to": "Hoş geldin", "create_account": "Hesap oluştur",
           "latest_posts": "En yeni gönderiler",
           "feed_empty": "Henüz bir şey yok. İlk paylaşan sen ol!",
           "people_heading": "Kişiler", "communities_heading": "Topluluklar"},
    "id": {"for_you": "Untuk Anda", "latest": "Terbaru",
           "following_tab": "Mengikuti", "vertical_feed": "▶ Feed vertikal",
           "whats_new": "Ada apa", "post_text": "Teks postingan",
           "photo_video": "📷 Foto/video", "add_poll": "📊 Tambah jajak pendapat",
           "welcome_to": "Selamat datang di", "create_account": "Buat akun",
           "latest_posts": "Postingan terbaru",
           "feed_empty": "Belum ada apa-apa. Jadilah yang pertama!",
           "people_heading": "Orang", "communities_heading": "Komunitas"},
    "vi": {"for_you": "Dành cho bạn", "latest": "Mới nhất",
           "following_tab": "Đang theo dõi", "vertical_feed": "▶ Bảng tin dọc",
           "whats_new": "Có gì mới", "post_text": "Nội dung bài đăng",
           "photo_video": "📷 Ảnh/video", "add_poll": "📊 Thêm thăm dò",
           "welcome_to": "Chào mừng đến", "create_account": "Tạo tài khoản",
           "latest_posts": "Bài đăng mới nhất",
           "feed_empty": "Chưa có gì ở đây. Hãy đăng bài đầu tiên!",
           "people_heading": "Mọi người", "communities_heading": "Cộng đồng"},
    "ru": {"for_you": "Для вас", "latest": "Новейшие",
           "following_tab": "Подписки", "vertical_feed": "▶ Вертикальная лента",
           "whats_new": "Что у вас нового", "post_text": "Текст поста",
           "photo_video": "📷 Фото/видео", "add_poll": "📊 Добавить опрос",
           "welcome_to": "Добро пожаловать в", "create_account": "Создать аккаунт",
           "latest_posts": "Последние посты",
           "feed_empty": "Пока здесь пусто. Станьте первым, кто опубликует!",
           "people_heading": "Люди", "communities_heading": "Сообщества"},
    "uk": {
        "follow": "Підписатися", "following_btn": "Ви підписані",
        "write_comment": "Написати коментар…", "comment_text": "Текст коментаря",
        "send": "Надіслати", "login_to_comment": "Увійдіть, щоб коментувати.",
        "delete_post": "Видалити допис", "delete_comment": "Видалити коментар",
        "confirm_delete_post": "Видалити цей допис?",
        "confirm_delete_comment": "Видалити цей коментар?",
        "save_post": "Зберегти допис", "unsave_post": "Прибрати із збереженого",
        "share": "Поділитися", "share_post": "Поділитися дописом",
        "your_comment": "Ваш коментар", "optional": "необов'язково",
        "what_think": "Що думаєте про це?", "report": "Поскаржитися",
        "report_reason": "Причина скарги", "send_report": "Надіслати скаргу",
        "show_less": "Показувати менше такого", "block": "Заблокувати",
        "unblock": "Розблокувати", "block_author": "Заблокувати автора",
        "post_actions": "Дії з дописом", "original": "Оригінал",
        "original_deleted": "Оригінальний допис видалено.",
        "poll": "Опитування", "username": "Ім'я користувача",
        "username_or_email": "Ім'я користувача або email",
        "password": "Пароль", "display_name_label": "Ім'я, яке бачитимуть інші",
        "email_optional": "необов'язково, для відновлення пароля",
        "have_account": "Вже маєте акаунт?", "no_account": "Ще не з нами?",
        "forgot_password": "Забули пароль?", "sign_in_title": "Вхід",
        "sign_up_title": "Реєстрація", "hero_text":
        "Створіть свій 3D-аватар, спілкуйтеся та знаходьте своїх людей.",
        "image_alt_placeholder": "Опис фото для доступності (необов'язково)",
        "image_alt_label": "Опис фото", "poll_question": "Питання опитування",
        "poll_option": "Варіант", "stories": "Історії",
        "your_story": "Ваша історія", "newer": "← Новіші", "older": "Старіші →",
        "like": "Вподобати", "comments": "Коментарі",
        "author_profile": "Профіль автора", "watch_empty":
        "Тут поки порожньо. Підпишіться на людей або опублікуйте щось своє.",
        "back": "← Назад", "next": "Далі ↓", "shop": "Магазин",
        "live": "Ефіри", "discover": "Відкрити", "analytics": "Аналітика",
        "close_friends": "Близькі друзі", "theme": "Тема оформлення",
    },
    "en": {
        "follow": "Follow", "following_btn": "Following",
        "write_comment": "Write a comment…", "comment_text": "Comment text",
        "send": "Send", "login_to_comment": "Log in to comment.",
        "delete_post": "Delete post", "delete_comment": "Delete comment",
        "confirm_delete_post": "Delete this post?",
        "confirm_delete_comment": "Delete this comment?",
        "save_post": "Save post", "unsave_post": "Remove from saved",
        "share": "Share", "share_post": "Share post",
        "your_comment": "Your comment", "optional": "optional",
        "what_think": "What do you think?", "report": "Report",
        "report_reason": "Reason for report", "send_report": "Send report",
        "show_less": "Show less like this", "block": "Block",
        "unblock": "Unblock", "block_author": "Block author",
        "post_actions": "Post actions", "original": "Original",
        "original_deleted": "The original post was deleted.",
        "poll": "Poll", "username": "Username",
        "username_or_email": "Username or email",
        "password": "Password", "display_name_label": "Name others will see",
        "email_optional": "optional, for password recovery",
        "have_account": "Already have an account?", "no_account": "New here?",
        "forgot_password": "Forgot password?", "sign_in_title": "Log in",
        "sign_up_title": "Sign up", "hero_text":
        "Create your 3D avatar, connect, and find your people.",
        "image_alt_placeholder": "Photo description for accessibility (optional)",
        "image_alt_label": "Photo description", "poll_question": "Poll question",
        "poll_option": "Option", "stories": "Stories",
        "your_story": "Your story", "newer": "← Newer", "older": "Older →",
        "like": "Like", "comments": "Comments",
        "author_profile": "Author profile", "watch_empty":
        "Nothing here yet. Follow people or post something of your own.",
        "back": "← Back", "next": "Next ↓", "shop": "Shop",
        "live": "Live", "discover": "Discover", "analytics": "Analytics",
        "close_friends": "Close friends", "theme": "Theme",
    },
}

# Нові мови світу: повний CORE_KEYS, решта ключів — через fallback.
_NEW_LOCALES: dict[str, tuple[str, str, dict[str, str]]] = {
    "bn": ("বাংলা", "ltr", {
        "feed": "ফিড", "watch": "দেখুন", "people": "মানুষ",
        "communities": "কমিউনিটি", "trending": "ট্রেন্ডিং", "messages": "বার্তা",
        "notifications": "বিজ্ঞপ্তি", "my_profile": "আমার প্রোফাইল",
        "my_avatar": "আমার অবতার", "saved": "সংরক্ষিত", "collections": "সংগ্রহ",
        "missions": "মিশন", "settings": "সেটিংস", "season": "সিজন",
        "logout": "লগ আউট", "login": "লগ ইন", "register": "নিবন্ধন",
        "chats": "চ্যাট", "profile": "প্রোফাইল", "avatar": "অবতার",
        "language": "ভাষা", "publish": "প্রকাশ করুন", "search": "খুঁজুন",
        "skip_to_content": "বিষয়বস্তুতে যান", "main_nav": "প্রধান নেভিগেশন",
        "bottom_nav": "প্রধান নেভিগেশন", "tagline": "আপনার জীবন। আপনার রূপ। আপনার মানুষ।",
        "for_you": "আপনার জন্য", "latest": "সর্বশেষ", "following_tab": "অনুসরণ",
        "vertical_feed": "▶ উল্লম্ব ফিড", "whats_new": "কী নতুন",
        "post_text": "পোস্টের লেখা", "photo_video": "📷 ছবি/ভিডিও",
        "add_poll": "📊 পোল যোগ করুন", "welcome_to": "স্বাগতম",
        "create_account": "অ্যাকাউন্ট তৈরি করুন", "latest_posts": "সর্বশেষ পোস্ট",
        "feed_empty": "এখানে এখনও কিছু নেই। প্রথম পোস্ট করুন!",
        "people_heading": "মানুষ", "communities_heading": "কমিউনিটি"}),
    "nl": ("Nederlands", "ltr", {
        "feed": "Feed", "watch": "Kijken", "people": "Mensen",
        "communities": "Community's", "trending": "Trending",
        "messages": "Berichten", "notifications": "Meldingen",
        "my_profile": "Mijn profiel", "my_avatar": "Mijn avatar",
        "saved": "Opgeslagen", "collections": "Collecties",
        "missions": "Missies", "settings": "Instellingen", "season": "Seizoen",
        "logout": "Uitloggen", "login": "Inloggen", "register": "Registreren",
        "chats": "Chats", "profile": "Profiel", "avatar": "Avatar",
        "language": "Taal", "publish": "Publiceren", "search": "Zoeken",
        "skip_to_content": "Naar inhoud", "main_nav": "Hoofdnavigatie",
        "bottom_nav": "Hoofdnavigatie", "tagline": "Jouw leven. Jouw look. Jouw mensen.",
        "for_you": "Voor jou", "latest": "Nieuwste", "following_tab": "Volgend",
        "vertical_feed": "▶ Verticale feed", "whats_new": "Wat is er nieuw",
        "post_text": "Berichttekst", "photo_video": "📷 Foto/video",
        "add_poll": "📊 Poll toevoegen", "welcome_to": "Welkom bij",
        "create_account": "Account maken", "latest_posts": "Nieuwste berichten",
        "feed_empty": "Nog niets hier. Plaats als eerste iets!",
        "people_heading": "Mensen", "communities_heading": "Community's"}),
    "sv": ("Svenska", "ltr", {
        "feed": "Flöde", "watch": "Titta", "people": "Personer",
        "communities": "Communities", "trending": "Trendande",
        "messages": "Meddelanden", "notifications": "Aviseringar",
        "my_profile": "Min profil", "my_avatar": "Min avatar",
        "saved": "Sparat", "collections": "Samlingar", "missions": "Uppdrag",
        "settings": "Inställningar", "season": "Säsong", "logout": "Logga ut",
        "login": "Logga in", "register": "Registrera dig", "chats": "Chattar",
        "profile": "Profil", "avatar": "Avatar", "language": "Språk",
        "publish": "Publicera", "search": "Sök",
        "skip_to_content": "Hoppa till innehåll", "main_nav": "Huvudnavigering",
        "bottom_nav": "Huvudnavigering", "tagline": "Ditt liv. Din stil. Dina människor.",
        "for_you": "För dig", "latest": "Senaste", "following_tab": "Följer",
        "vertical_feed": "▶ Vertikalt flöde", "whats_new": "Vad är nytt",
        "post_text": "Inläggstext", "photo_video": "📷 Foto/video",
        "add_poll": "📊 Lägg till omröstning", "welcome_to": "Välkommen till",
        "create_account": "Skapa konto", "latest_posts": "Senaste inläggen",
        "feed_empty": "Inget här ännu. Bli först med att publicera!",
        "people_heading": "Personer", "communities_heading": "Communities"}),
    "cs": ("Čeština", "ltr", {
        "feed": "Kanál", "watch": "Sledovat", "people": "Lidé",
        "communities": "Komunity", "trending": "Trendy", "messages": "Zprávy",
        "notifications": "Oznámení", "my_profile": "Můj profil",
        "my_avatar": "Můj avatar", "saved": "Uložené", "collections": "Sbírky",
        "missions": "Mise", "settings": "Nastavení", "season": "Sezóna",
        "logout": "Odhlásit se", "login": "Přihlásit se", "register": "Registrovat",
        "chats": "Chaty", "profile": "Profil", "avatar": "Avatar",
        "language": "Jazyk", "publish": "Publikovat", "search": "Hledat",
        "skip_to_content": "Přejít na obsah", "main_nav": "Hlavní navigace",
        "bottom_nav": "Hlavní navigace", "tagline": "Tvůj život. Tvůj styl. Tvoji lidé.",
        "for_you": "Pro vás", "latest": "Nejnovější", "following_tab": "Sleduji",
        "vertical_feed": "▶ Svislý kanál", "whats_new": "Co je nového",
        "post_text": "Text příspěvku", "photo_video": "📷 Foto/video",
        "add_poll": "📊 Přidat anketu", "welcome_to": "Vítejte v",
        "create_account": "Vytvořit účet", "latest_posts": "Nejnovější příspěvky",
        "feed_empty": "Zatím tu nic není. Publikujte jako první!",
        "people_heading": "Lidé", "communities_heading": "Komunity"}),
    "el": ("Ελληνικά", "ltr", {
        "feed": "Ροή", "watch": "Παρακολούθηση", "people": "Άνθρωποι",
        "communities": "Κοινότητες", "trending": "Τάσεις", "messages": "Μηνύματα",
        "notifications": "Ειδοποιήσεις", "my_profile": "Το προφίλ μου",
        "my_avatar": "Το avatar μου", "saved": "Αποθηκευμένα",
        "collections": "Συλλογές", "missions": "Αποστολές", "settings": "Ρυθμίσεις",
        "season": "Σεζόν", "logout": "Αποσύνδεση", "login": "Σύνδεση",
        "register": "Εγγραφή", "chats": "Συνομιλίες", "profile": "Προφίλ",
        "avatar": "Avatar", "language": "Γλώσσα", "publish": "Δημοσίευση",
        "search": "Αναζήτηση", "skip_to_content": "Μετάβαση στο περιεχόμενο",
        "main_nav": "Κύρια πλοήγηση", "bottom_nav": "Κύρια πλοήγηση",
        "tagline": "Η ζωή σου. Το στυλ σου. Οι άνθρωποι σου.",
        "for_you": "Για εσάς", "latest": "Πρόσφατα", "following_tab": "Ακολουθείτε",
        "vertical_feed": "▶ Κάθετη ροή", "whats_new": "Τι νέο υπάρχει",
        "post_text": "Κείμενο δημοσίευσης", "photo_video": "📷 Φωτογραφία/βίντεο",
        "add_poll": "📊 Προσθήκη δημοσκόπησης", "welcome_to": "Καλώς ήρθατε στο",
        "create_account": "Δημιουργία λογαριασμού",
        "latest_posts": "Πρόσφατες δημοσιεύσεις",
        "feed_empty": "Τίποτα εδώ ακόμα. Δημοσιεύστε πρώτοι!",
        "people_heading": "Άνθρωποι", "communities_heading": "Κοινότητες"}),
    "th": ("ไทย", "ltr", {
        "feed": "ฟีด", "watch": "ดู", "people": "ผู้คน",
        "communities": "ชุมชน", "trending": "กำลังมาแรง", "messages": "ข้อความ",
        "notifications": "การแจ้งเตือน", "my_profile": "โปรไฟล์ของฉัน",
        "my_avatar": "อวาตาร์ของฉัน", "saved": "บันทึกแล้ว", "collections": "คอลเลกชัน",
        "missions": "ภารกิจ", "settings": "การตั้งค่า", "season": "ฤดูกาล",
        "logout": "ออกจากระบบ", "login": "เข้าสู่ระบบ", "register": "สมัครสมาชิก",
        "chats": "แชท", "profile": "โปรไฟล์", "avatar": "อวาตาร์",
        "language": "ภาษา", "publish": "เผยแพร่", "search": "ค้นหา",
        "skip_to_content": "ข้ามไปที่เนื้อหา", "main_nav": "เมนูหลัก",
        "bottom_nav": "เมนูหลัก", "tagline": "ชีวิตของคุณ ลุคของคุณ ผู้คนของคุณ",
        "for_you": "สำหรับคุณ", "latest": "ล่าสุด", "following_tab": "กำลังติดตาม",
        "vertical_feed": "▶ ฟีดแนวตั้ง", "whats_new": "มีอะไรใหม่",
        "post_text": "ข้อความโพสต์", "photo_video": "📷 รูป/วิดีโอ",
        "add_poll": "📊 เพิ่มโพล", "welcome_to": "ยินดีต้อนรับสู่",
        "create_account": "สร้างบัญชี", "latest_posts": "โพสต์ล่าสุด",
        "feed_empty": "ยังไม่มีอะไรที่นี่ โพสต์เป็นคนแรกเลย!",
        "people_heading": "ผู้คน", "communities_heading": "ชุมชน"}),
    "sw": ("Kiswahili", "ltr", {
        "feed": "Mlisho", "watch": "Tazama", "people": "Watu",
        "communities": "Jamii", "trending": "Inayovuma", "messages": "Ujumbe",
        "notifications": "Arifa", "my_profile": "Wasifu wangu",
        "my_avatar": "Avatar yangu", "saved": "Imehifadhiwa",
        "collections": "Mikusanyiko", "missions": "Dhamira",
        "settings": "Mipangilio", "season": "Msimu", "logout": "Toka",
        "login": "Ingia", "register": "Jisajili", "chats": "Mazungumzo",
        "profile": "Wasifu", "avatar": "Avatar", "language": "Lugha",
        "publish": "Chapisha", "search": "Tafuta",
        "skip_to_content": "Ruka hadi maudhui", "main_nav": "Urambazaji mkuu",
        "bottom_nav": "Urambazaji mkuu", "tagline": "Maisha yako. Mtindo wako. Watu wako.",
        "for_you": "Kwa ajili yako", "latest": "Mpya zaidi",
        "following_tab": "Unaofuata", "vertical_feed": "▶ Mlisho wima",
        "whats_new": "Kuna jipya gani", "post_text": "Maandishi ya chapisho",
        "photo_video": "📷 Picha/video", "add_poll": "📊 Ongeza kura",
        "welcome_to": "Karibu", "create_account": "Fungua akaunti",
        "latest_posts": "Machapisho mapya",
        "feed_empty": "Hakuna chochote bado. Kuwa wa kwanza kuchapisha!",
        "people_heading": "Watu", "communities_heading": "Jamii"}),
    "ro": ("Română", "ltr", {
        "feed": "Flux", "watch": "Urmărește", "people": "Oameni",
        "communities": "Comunități", "trending": "În tendințe",
        "messages": "Mesaje", "notifications": "Notificări",
        "my_profile": "Profilul meu", "my_avatar": "Avatarul meu",
        "saved": "Salvate", "collections": "Colecții", "missions": "Misiuni",
        "settings": "Setări", "season": "Sezon", "logout": "Deconectare",
        "login": "Conectare", "register": "Înregistrare", "chats": "Conversații",
        "profile": "Profil", "avatar": "Avatar", "language": "Limbă",
        "publish": "Publică", "search": "Caută",
        "skip_to_content": "Sari la conținut", "main_nav": "Navigare principală",
        "bottom_nav": "Navigare principală", "tagline": "Viața ta. Stilul tău. Oamenii tăi.",
        "for_you": "Pentru tine", "latest": "Cele mai noi",
        "following_tab": "Urmărești", "vertical_feed": "▶ Flux vertical",
        "whats_new": "Ce e nou", "post_text": "Textul postării",
        "photo_video": "📷 Foto/video", "add_poll": "📊 Adaugă sondaj",
        "welcome_to": "Bine ai venit la", "create_account": "Creează cont",
        "latest_posts": "Postări recente",
        "feed_empty": "Nimic aici încă. Fii primul care publică!",
        "people_heading": "Oameni", "communities_heading": "Comunități"}),
    "hu": ("Magyar", "ltr", {
        "feed": "Hírfolyam", "watch": "Nézés", "people": "Emberek",
        "communities": "Közösségek", "trending": "Felkapott",
        "messages": "Üzenetek", "notifications": "Értesítések",
        "my_profile": "Profilom", "my_avatar": "Avatárom", "saved": "Mentett",
        "collections": "Gyűjtemények", "missions": "Küldetések",
        "settings": "Beállítások", "season": "Évad", "logout": "Kijelentkezés",
        "login": "Bejelentkezés", "register": "Regisztráció", "chats": "Csevegések",
        "profile": "Profil", "avatar": "Avatár", "language": "Nyelv",
        "publish": "Közzététel", "search": "Keresés",
        "skip_to_content": "Ugrás a tartalomhoz", "main_nav": "Fő navigáció",
        "bottom_nav": "Fő navigáció", "tagline": "Az életed. A stílusod. Az embereid.",
        "for_you": "Neked", "latest": "Legújabb", "following_tab": "Követed",
        "vertical_feed": "▶ Függőleges hírfolyam", "whats_new": "Mi újság",
        "post_text": "Bejegyzés szövege", "photo_video": "📷 Fotó/videó",
        "add_poll": "📊 Szavazás hozzáadása", "welcome_to": "Üdvözlünk itt:",
        "create_account": "Fiók létrehozása", "latest_posts": "Legújabb bejegyzések",
        "feed_empty": "Még nincs itt semmi. Posztolj elsőként!",
        "people_heading": "Emberek", "communities_heading": "Közösségek"}),
    "da": ("Dansk", "ltr", {
        "feed": "Feed", "watch": "Se", "people": "Personer",
        "communities": "Fællesskaber", "trending": "Trending",
        "messages": "Beskeder", "notifications": "Notifikationer",
        "my_profile": "Min profil", "my_avatar": "Min avatar",
        "saved": "Gemt", "collections": "Samlinger", "missions": "Missioner",
        "settings": "Indstillinger", "season": "Sæson", "logout": "Log ud",
        "login": "Log ind", "register": "Opret konto", "chats": "Chats",
        "profile": "Profil", "avatar": "Avatar", "language": "Sprog",
        "publish": "Publicer", "search": "Søg",
        "skip_to_content": "Spring til indhold", "main_nav": "Hovednavigation",
        "bottom_nav": "Hovednavigation", "tagline": "Dit liv. Dit look. Dine mennesker.",
        "for_you": "Til dig", "latest": "Seneste", "following_tab": "Følger",
        "vertical_feed": "▶ Lodret feed", "whats_new": "Hvad er nyt",
        "post_text": "Opslagstekst", "photo_video": "📷 Foto/video",
        "add_poll": "📊 Tilføj afstemning", "welcome_to": "Velkommen til",
        "create_account": "Opret konto", "latest_posts": "Seneste opslag",
        "feed_empty": "Intet her endnu. Vær den første til at poste!",
        "people_heading": "Personer", "communities_heading": "Fællesskaber"}),
}

for _code, _extra in _EXTRA_STRINGS.items():
    if _code in LOCALES:
        LOCALES[_code][2].update(_extra)
LOCALES.update(_NEW_LOCALES)

# Інтеграція матеріалів помічника №2 (2026-12-14): розширені ключі для
# 18 мов і ще 10 нових мов світу (разом 40). setdefault-захист: наявні
# переклади головної сесії ніколи не перезаписуються.
from extended_translations import EXTENDED_TRANSLATIONS  # noqa: E402
from extended_translations_2 import EXTENDED_TRANSLATIONS_2  # noqa: E402
from new_locales import NEW_LOCALES as _HELPER_LOCALES  # noqa: E402

for _code, _strings in EXTENDED_TRANSLATIONS.items():
    if _code in LOCALES:
        for _key, _value in _strings.items():
            LOCALES[_code][2].setdefault(_key, _value)
for _code, _locale in _HELPER_LOCALES.items():
    LOCALES.setdefault(_code, _locale)
for _code, _strings in EXTENDED_TRANSLATIONS_2.items():
    if _code in LOCALES:
        for _key, _value in _strings.items():
            LOCALES[_code][2].setdefault(_key, _value)

DEFAULT_LANGUAGE = "uk"
FALLBACK_LANGUAGE = "en"


def is_supported(code: str | None) -> bool:
    if not code:
        return False
    primary = code.strip().lower().replace("_", "-").split("-")[0]
    return primary in LOCALES


def normalize(code: str | None) -> str:
    """'en-US' -> 'en'; непідтримувана мова -> типова."""
    if not code:
        return DEFAULT_LANGUAGE
    primary = code.strip().lower().replace("_", "-").split("-")[0]
    return primary if primary in LOCALES else DEFAULT_LANGUAGE


def direction(code: str) -> str:
    return LOCALES.get(normalize(code), LOCALES[DEFAULT_LANGUAGE])[1]


def native_name(code: str) -> str:
    return LOCALES[normalize(code)][0]


def translate(key: str, code: str) -> str:
    lang = normalize(code)
    for candidate in (lang, FALLBACK_LANGUAGE, DEFAULT_LANGUAGE):
        value = LOCALES[candidate][2].get(key)
        if value:
            return value
    return key


def _strip_leading_emoji(text: str) -> str:
    """Емодзі — не іконки (ідентичність Orysa): провідний емодзі-значок
    підпису/заголовка не показуємо, словники перекладів не чіпаємо."""
    while text and (ord(text[0]) >= 0x1F000
                    or 0x2600 <= ord(text[0]) <= 0x27BF
                    or text[0] in "️⃣"):
        text = text[1:].lstrip()
    return text


def phrase(text: str, code: str) -> str:
    """Українська фраза інтерфейсу мовою користувача.

    Точний збіг у phrases_en; для складених повідомлень — найдовший
    префікс-ключ. Українська повертається як є; інші мови поки
    отримують англійську (чесний fallback замість української).
    """
    lang = normalize(code)
    if lang == DEFAULT_LANGUAGE or not text:
        return _strip_leading_emoji(text)
    from phrases_desc_en import DESCRIPTIONS_EN
    from phrases_en import PHRASES_EN
    from phrases_labels_en import LABELS_EN
    from phrases_text_en import TEXT_EN

    exact = (LABELS_EN.get(text) or DESCRIPTIONS_EN.get(text)
             or TEXT_EN.get(text) or PHRASES_EN.get(text))
    if exact:
        return _strip_leading_emoji(exact)
    best = ""
    for key in PHRASES_EN:
        if text.startswith(key) and len(key) > len(best):
            best = key
    if best:
        return _strip_leading_emoji(PHRASES_EN[best] + text[len(best):])
    return _strip_leading_emoji(text)


def localize_attrs(html: str, code: str) -> str:
    """Плейсхолдери/aria-label/title із відомими підписами — мовою глядача.

    Лише точні збіги значень атрибутів зі словником підписів: контент
    користувачів у атрибутах екранований і точним підписом не стане.
    """
    lang = normalize(code)
    if lang == DEFAULT_LANGUAGE:
        return html
    import html as _html
    import re as _re

    from phrases_labels_en import LABELS_EN
    from phrases_text_en import TEXT_EN

    def repl(m: "_re.Match[str]") -> str:
        label = _html.unescape(m.group(2))
        translated = LABELS_EN.get(label) or TEXT_EN.get(label)
        if not translated:
            return m.group(0)
        return f'{m.group(1)}="{_html.escape(translated, quote=True)}"'

    return _re.sub(r'(placeholder|aria-label|title)="([^"]*)"', repl, html)


_TEXT_NODE_MAP: dict[str, str] | None = None
_FRAGMENT_RES: list | None = None


def localize_text_nodes(html: str, code: str) -> str:
    """Текстові вузли розмітки з відомими підписами — мовою глядача.

    Лише точні збіги цілого вузла (після обрізання пробілів) зі
    словниками фраз: абзаци й підписи, які не обгорнуті в _p у
    розмітці, більше не лишаються українськими на чужих мовах.
    Контент користувачів чіпається, лише якщо цілком збігається з
    підписом інтерфейсу. Пробіли навколо вузла зберігаються.
    """
    global _TEXT_NODE_MAP
    lang = normalize(code)
    if lang == DEFAULT_LANGUAGE or not html:
        if html and 'class="item-rail"' in html:
            from collection_labels import plural_headings
            return plural_headings(html)
        return html
    import html as _html
    import re as _re

    if lang == "en":
        from collection_labels import localize_controls
        html = localize_controls(html)

    protected_studio = "protected-studio-label"
    html = html.replace("<p>Студія</p>", f"<p>{protected_studio}</p>")

    if _TEXT_NODE_MAP is None:
        from phrases_desc_en import DESCRIPTIONS_EN
        from phrases_labels_en import LABELS_EN
        from phrases_text_en import TEXT_EN

        # Ключі нормалізуємо за пробілами: багаторядкові абзаци розмітки
        # збігаються з однорядковим ключем словника.
        _TEXT_NODE_MAP = {
            " ".join(k.split()): v
            for k, v in {**DESCRIPTIONS_EN, **TEXT_EN, **LABELS_EN}.items()}
    mapping = _TEXT_NODE_MAP

    def repl(m: "_re.Match[str]") -> str:
        raw = m.group(1)
        stripped = raw.strip()
        if not stripped:
            return m.group(0)
        plain = " ".join(_html.unescape(stripped).split())
        translated = mapping.get(plain)
        if not translated:
            # Шаблони з підстановками: повний збіг вузла, захоплення
            # переносяться як є (імена/числа), текст — англійською.
            global _FRAGMENT_RES
            if _FRAGMENT_RES is None:
                from phrases_text_en import FRAGMENTS_EN
                _FRAGMENT_RES = [
                    (_re.compile("^" + _re.escape(pat).replace(
                        r"\{\}", "(.+?)") + "$"), rep)
                    for pat, rep in FRAGMENTS_EN]
            for regex, rep in _FRAGMENT_RES:
                hit = regex.match(plain)
                if hit:
                    translated = rep
                    for group in hit.groups():
                        translated = translated.replace("{}", group, 1)
                    break
        if not translated:
            return m.group(0)
        lead = raw[:len(raw) - len(raw.lstrip())]
        trail = raw[len(raw.rstrip()):]
        return f">{lead}{_html.escape(translated)}{trail}<"

    html = _re.sub(r">([^<>]+)<", repl, html)
    return html.replace(f"<p>{protected_studio}</p>", "<p>Студія</p>")


def negotiate(accept_language: str | None) -> str:
    """Найкраща підтримувана мова з заголовка Accept-Language."""
    if not accept_language:
        return DEFAULT_LANGUAGE
    best: tuple[float, str] | None = None
    for part in accept_language.split(","):
        bits = part.strip().split(";")
        code = bits[0].strip().lower().split("-")[0]
        if code not in LOCALES:
            continue
        quality = 1.0
        for param in bits[1:]:
            if param.strip().startswith("q="):
                try:
                    quality = float(param.strip()[2:])
                except ValueError:
                    quality = 0.0
        if quality <= 0:
            continue  # q=0 означає «цю мову не приймаю»
        if best is None or quality > best[0]:
            best = (quality, code)
    return best[1] if best else DEFAULT_LANGUAGE


# --- Плюральні правила CLDR (cardinal) для всіх 40 локалей -------------
# Категорії: zero/one/two/few/many/other. Правила спрощено до цілих чисел
# (лічильники інтерфейсу цілі); дробові значення — "other", крім мов,
# де CLDR явно виділяє їх у few/many (cs, pl тощо не потребують тут).

def plural_category(code: str, count: int | float) -> str:
    lang = normalize(code)
    n = abs(count)
    i = int(n)
    if n != i:
        return "other"
    if lang in ("ja", "ko", "zh", "th", "vi", "id", "ms"):
        return "other"
    if lang == "ar":
        if n == 0:
            return "zero"
        if n == 1:
            return "one"
        if n == 2:
            return "two"
        if 3 <= n % 100 <= 10:
            return "few"
        if 11 <= n % 100 <= 99:
            return "many"
        return "other"
    if lang in ("uk", "ru"):
        if i % 10 == 1 and i % 100 != 11:
            return "one"
        if 2 <= i % 10 <= 4 and not 12 <= i % 100 <= 14:
            return "few"
        return "many"
    if lang == "pl":
        if n == 1:
            return "one"
        if 2 <= i % 10 <= 4 and not 12 <= i % 100 <= 14:
            return "few"
        return "many"
    if lang == "cs":
        if n == 1:
            return "one"
        if 2 <= n <= 4:
            return "few"
        return "other"
    if lang == "ro":
        if n == 1:
            return "one"
        if n == 0 or 1 <= i % 100 <= 19:
            return "few"
        return "other"
    if lang in ("fr", "pt"):
        return "one" if n in (0, 1) else "other"
    if lang in ("hi", "bn", "gu", "kn", "ml", "mr", "pa", "ta", "te",
                "fa", "ps", "ur", "tl"):
        return "one" if n in (0, 1) else "other"
    if lang == "he":
        if n == 1:
            return "one"
        if n == 2:
            return "two"
        return "other"
    if lang == "hu":
        return "one" if n == 1 else "other"
    # en, de, es, it, nl, sv, da, el, tr, sw та решта
    return "one" if n == 1 else "other"


# Лічильники інтерфейсу: форми за категоріями CLDR (uk/en повністю,
# інші мови падають на англійську форму своєї категорії).
COUNTER_FORMS: dict[str, dict[str, dict[str, str]]] = {
    "posts": {
        "uk": {"one": "допис", "few": "дописи", "many": "дописів",
               "other": "дописів"},
        "en": {"one": "post", "other": "posts"},
    },
    "followers": {
        "uk": {"one": "підписник", "few": "підписники",
               "many": "підписників", "other": "підписників"},
        "en": {"one": "follower", "other": "followers"},
    },
    "members": {
        "uk": {"one": "учасник", "few": "учасники", "many": "учасників",
               "other": "учасників"},
        "en": {"one": "member", "other": "members"},
    },
    "likes": {
        "uk": {"one": "лайк", "few": "лайки", "many": "лайків",
               "other": "лайків"},
        "en": {"one": "like", "other": "likes"},
    },
    "comments": {
        "uk": {"one": "коментар", "few": "коментарі",
               "many": "коментарів", "other": "коментарів"},
        "en": {"one": "comment", "other": "comments"},
    },
    "coins": {
        "uk": {"one": "монета", "few": "монети", "many": "монет",
               "other": "монет"},
        "en": {"one": "coin", "other": "coins"},
    },
    "people": {
        "uk": {"one": "людина", "few": "люди", "many": "людей",
               "other": "людей"},
        "en": {"one": "person", "other": "people"},
    },
}


def plural_word(code: str, count: int, kind: str) -> str:
    """Слово лічильника у правильній формі для мови користувача."""
    lang = normalize(code)
    forms = COUNTER_FORMS.get(kind, {})
    category = plural_category(lang, count)
    for candidate in (lang, FALLBACK_LANGUAGE, DEFAULT_LANGUAGE):
        table = forms.get(candidate, {})
        if category in table:
            return table[category]
        if "other" in table:
            return table["other"]
    return kind

# Two short lines keep the artwork and the entry actions visible together.
# The final two labels describe the optional sound and the device language.
ARRIVAL = {
    "uk": ("Твій світ.", "Твої люди.", "Дивитися без входу", "Звук заставки", "Мова пристрою"),
    "en": ("Your world.", "Your people.", "Explore as a guest", "Intro sound", "Device language"),
    "pl": ("Twój świat.", "Twoi ludzie.", "Przeglądaj bez logowania", "Dźwięk powitania", "Język urządzenia"),
    "es": ("Tu mundo.", "Tu gente.", "Explorar sin cuenta", "Sonido de inicio", "Idioma del dispositivo"),
    "de": ("Deine Welt.", "Deine Leute.", "Als Gast entdecken", "Startton", "Gerätesprache"),
    "fr": ("Ton monde.", "Tes proches.", "Explorer sans compte", "Son d’accueil", "Langue de l’appareil"),
    "it": ("Il tuo mondo.", "La tua gente.", "Esplora senza account", "Suono iniziale", "Lingua del dispositivo"),
    "pt": ("Seu mundo.", "Sua gente.", "Explorar sem conta", "Som inicial", "Idioma do dispositivo"),
    "ru": ("Твой мир.", "Твои люди.", "Смотреть без входа", "Звук заставки", "Язык устройства"),
    "zh": ("你的世界。", "你的伙伴。", "以访客身份浏览", "开场音效", "设备语言"),
    "ja": ("あなたの世界。", "あなたの仲間。", "ゲストとして見る", "起動音", "端末の言語"),
    "ko": ("나의 세상.", "나의 사람들.", "로그인 없이 둘러보기", "시작음", "기기 언어"),
    "hi": ("आपकी दुनिया।", "आपके लोग।", "बिना लॉग इन किए देखें", "शुरुआती ध्वनि", "डिवाइस की भाषा"),
    "ar": ("عالمك.", "ناسك.", "تصفّح كضيف", "صوت الترحيب", "لغة الجهاز"),
    "he": ("העולם שלך.", "האנשים שלך.", "לצפות כאורח", "צליל פתיחה", "שפת המכשיר"),
    "fa": ("دنیای تو.", "آدم‌های تو.", "مشاهده به‌عنوان مهمان", "صدای آغازین", "زبان دستگاه"),
    "ur": ("آپ کی دنیا۔", "آپ کے لوگ۔", "بطور مہمان دیکھیں", "آغاز کی آواز", "آلے کی زبان"),
    "tr": ("Senin dünyan.", "Senin çevren.", "Misafir olarak keşfet", "Açılış sesi", "Cihaz dili"),
    "id": ("Duniamu.", "Temanmu.", "Jelajahi sebagai tamu", "Suara pembuka", "Bahasa perangkat"),
    "vi": ("Thế giới của bạn.", "Bạn bè của bạn.", "Xem với tư cách khách", "Âm thanh mở đầu", "Ngôn ngữ thiết bị"),
    "bn": ("আপনার জগৎ।", "আপনার মানুষ।", "অতিথি হিসেবে দেখুন", "সূচনা সুর", "ডিভাইসের ভাষা"),
    "nl": ("Jouw wereld.", "Jouw mensen.", "Verkennen als gast", "Startgeluid", "Apparaattaal"),
    "sv": ("Din värld.", "Dina vänner.", "Utforska som gäst", "Startljud", "Enhetens språk"),
    "cs": ("Tvůj svět.", "Tvoji lidé.", "Prohlížet jako host", "Úvodní zvuk", "Jazyk zařízení"),
    "el": ("Ο κόσμος σου.", "Οι δικοί σου.", "Περιήγηση ως επισκέπτης", "Ήχος έναρξης", "Γλώσσα συσκευής"),
    "th": ("โลกของคุณ", "เพื่อนของคุณ", "ดูโดยไม่เข้าสู่ระบบ", "เสียงเปิดแอป", "ภาษาของอุปกรณ์"),
    "sw": ("Dunia yako.", "Watu wako.", "Vinjari kama mgeni", "Sauti ya kuanza", "Lugha ya kifaa"),
    "ro": ("Lumea ta.", "Oamenii tăi.", "Explorează fără cont", "Sunet de pornire", "Limba dispozitivului"),
    "hu": ("A te világod.", "A te barátaid.", "Böngészés vendégként", "Nyitóhang", "Eszköz nyelve"),
    "da": ("Din verden.", "Dine venner.", "Udforsk som gæst", "Startlyd", "Enhedens sprog"),
    "pa": ("ਤੁਹਾਡੀ ਦੁਨੀਆ।", "ਤੁਹਾਡੇ ਲੋਕ।", "ਮਹਿਮਾਨ ਵਜੋਂ ਵੇਖੋ", "ਸ਼ੁਰੂਆਤੀ ਆਵਾਜ਼", "ਡਿਵਾਈਸ ਦੀ ਭਾਸ਼ਾ"),
    "mr": ("तुमचं जग.", "तुमची माणसं.", "पाहुणे म्हणून पाहा", "सुरुवातीचा ध्वनी", "डिव्हाइसची भाषा"),
    "te": ("మీ ప్రపంచం.", "మీ వాళ్లు.", "అతిథిగా చూడండి", "ప్రారంభ ధ్వని", "పరికర భాష"),
    "ta": ("உங்கள் உலகம்.", "உங்கள் மக்கள்.", "விருந்தினராகப் பார்க்க", "தொடக்க ஒலி", "சாதன மொழி"),
    "gu": ("તમારી દુનિયા.", "તમારા લોકો.", "મહેમાન તરીકે જુઓ", "શરૂઆતનો અવાજ", "ઉપકરણની ભાષા"),
    "kn": ("ನಿಮ್ಮ ಜಗತ್ತು.", "ನಿಮ್ಮ ಜನರು.", "ಅತಿಥಿಯಾಗಿ ನೋಡಿ", "ಆರಂಭದ ಧ್ವನಿ", "ಸಾಧನದ ಭಾಷೆ"),
    "ml": ("നിങ്ങളുടെ ലോകം.", "നിങ്ങളുടെ ആളുകൾ.", "അതിഥിയായി കാണുക", "ആരംഭ ശബ്‌ദം", "ഉപകരണ ഭാഷ"),
    "ms": ("Dunia anda.", "Rakan anda.", "Teroka sebagai tetamu", "Bunyi pembukaan", "Bahasa peranti"),
    "tl": ("Mundo mo.", "Mga tao mo.", "Tumingin bilang bisita", "Tunog sa simula", "Wika ng device"),
    "ps": ("ستاسو نړۍ.", "ستاسو خلک.", "د مېلمه په توګه وګورئ", "د پیل غږ", "د وسیلې ژبه"),
}
