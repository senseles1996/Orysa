"""Регіональна драбина цін Orysa (№22, №64 COUNTRY_PRICES.md).

Конфігурація, не код: ціни в USD-еквіваленті за купівельною
спроможністю країни. Реальні платежі не підключено — референс для
тестового режиму й запуску після юридичної особи. Ціни для споживача
з податками включно; однакові для всіх у країні, без персональних цін
за поведінкою; драбина відкрита на /pricing. Економіка 18+.
"""

# Множник до базової ціни USD за країною (ISO-код -> множник), №64 §2.
REGION_MULTIPLIERS = {
    # 1.00 — повна ціна
    "US": 1.0, "GB": 1.0, "DE": 1.0, "FR": 1.0, "CH": 1.0,
    "AU": 1.0, "JP": 1.0, "KR": 1.0, "AE": 1.0, "SA": 1.0,
    # 0.85–0.95
    "CA": 0.87, "IT": 0.9, "ES": 0.85, "NL": 0.95, "SE": 0.95,
    "NO": 0.95, "DK": 0.95,
    # 0.70
    "PL": 0.7, "CZ": 0.7, "PT": 0.7, "GR": 0.7, "CL": 0.7, "MY": 0.7,
    # 0.55–0.60
    "MX": 0.55, "BR": 0.55, "AR": 0.55, "CO": 0.55, "ZA": 0.55,
    "TH": 0.55,
    # 0.45–0.50
    "UA": 0.5, "TR": 0.5, "PH": 0.45, "RO": 0.5, "BG": 0.45,
    # 0.40
    "ID": 0.42, "VN": 0.42, "EG": 0.42, "KE": 0.42, "MA": 0.42,
    # 0.35
    "IN": 0.35, "NG": 0.35, "PK": 0.35, "BD": 0.35,
}
DEFAULT_MULTIPLIER = 0.8

BASE_PRICES_USD = {
    "orysa_plus_month": 4.99,
    "orysa_plus_year": 39.99,  # ≈ −33% проти 12 місяців, чесно поруч
    "season_pass": 7.99,
    "coins_100": 0.99,
    "coins_550": 4.99,
    "coins_1200": 9.99,
}

# Комісії платформи (відкриті, однакові для всіх).
COMMISSIONS = {
    "brand_drop_percent": 15,
    "ugc_drop_percent": 20,
    "resale_platform_percent": 5,
    "resale_royalty_percent": 5,
    "creator_gift_percent": 30,  # автор отримує 70%
}

# Політика №64: податки включно в ціну; країна — за платіжним методом
# і регіоном акаунта, зміна не частіше разу на 6 місяців
# (анти-арбітраж без стеження); множники переглядаються раз на квартал,
# зміни лише вперед; стара ціна показується, лише якщо діяла ≥30 днів.
TAX_INCLUDED = True
COUNTRY_CHANGE_MIN_DAYS = 182
OLD_PRICE_MIN_DAYS = 30

# Представники рівнів драбини для відкритої таблиці на /pricing.
LADDER_EXAMPLES = ("US", "CA", "PL", "MX", "UA", "ID", "IN")


def price_for(product: str, country: str | None = None) -> float:
    """Ціна продукту для країни за драбиною, округлення до .99/.49."""
    base = BASE_PRICES_USD[product]
    multiplier = REGION_MULTIPLIERS.get(
        (country or "").upper(), DEFAULT_MULTIPLIER)
    raw = base * multiplier
    # Округлення до найближчого .49/.99, мінімум 0.49. Жодних
    # фейкових знижок: це кінцева ціна з податками включно.
    whole = int(raw)
    candidates = [whole + 0.49, whole + 0.99, whole + 1.49]
    price = min(candidates, key=lambda c: abs(c - raw))
    return max(0.49, round(price, 2))


def ladder() -> list[dict]:
    """Відкрита драбина: ціни рівнів для сторінки /pricing."""
    return [
        {"country": country,
         "plus_month": price_for("orysa_plus_month", country),
         "plus_year": price_for("orysa_plus_year", country),
         "season_pass": price_for("season_pass", country)}
        for country in LADDER_EXAMPLES
    ]

# Тарифи бізнес-сторінок і API (№69): дані, не код. Реальні платежі
# не підключено; ціни USD/міс, податки включно.
BUSINESS_PLANS = {
    "free": {"name": "Free", "price_usd_month": 0,
             "features": ("сторінка бренду", "базова аналітика")},
    "pro": {"name": "Pro", "price_usd_month": 49,
            "features": ("аналітика дропів", "календар дропів",
                         "3D-конвеєр речей")},
    "studio": {"name": "Studio", "price_usd_month": 199,
               "features": ("усе з Pro", "пріоритетна перевірка 3D",
                            "командний доступ")},
}
API_PLANS = {
    "free": {"name": "Free", "price_usd_month": 0,
             "requests_month": 10_000, "webhooks": False},
    "growth": {"name": "Growth", "price_usd_month": 99,
               "requests_month": 500_000, "webhooks": True},
    "scale": {"name": "Scale", "price_usd_month": None,
              "requests_month": None, "webhooks": True},
}
COMMISSIONS.update({
    "community_channel_percent": 10,  # власник спільноти отримує 90%
    "event_ticket_percent": 10,       # організатор отримує 90%
})

# Потоки доходу для дашборда власника: причина ledger -> потік.
# Комісія платформи рахується лише з явних комісійних записів.
REVENUE_STREAMS = {
    "plus": "Orysa+",
    "season_pass": "Сезонний пропуск",
    "shop": "Косметика напряму",
    "gift_platform": "Подарунки (комісія 30%)",
    "edition_platform": "Брендові дропи (15%)",
    "ugc_platform": "UGC-дизайнери (20%)",
    "resale_platform": "Перепродаж (5%)",
    "community_channel_platform": "Канали спільнот (10%)",
    "event_ticket_platform": "Квитки подій (10%)",
    "business_plan": "Бізнес-сторінки",
    "api_plan": "API",
}

# Залучення (№71): лише грубий канал першої сторони, без трекерів,
# UTM-рядків і профілювання неповнолітніх. LTV — модельна оцінка з
# finance/UNIT_ECONOMICS.md, не обіцянка доходу.
ACQUISITION_CHANNELS = {
    "organic": "Органіка",
    "creator": "Творці й дуети",
    "import": "Імпорт аудиторій",
    "brand": "Бренди й phygital",
    "aso": "Стори / ASO",
    "beta": "Закрита бета",
    "microblogger": "Мікроблогери",
    "paid_social_ua_pl": "Платна реклама UA/PL",
    "paid_social_latam_sea": "Платна реклама LatAm/SEA",
    "paid_social_us_eu": "Платна реклама US/EU",
    "unknown": "Невідомо",
}
ACQUISITION_ALIASES = {
    "tiktok_ua": "paid_social_ua_pl",
    "meta_ua": "paid_social_ua_pl",
    "tiktok_pl": "paid_social_ua_pl",
    "meta_pl": "paid_social_ua_pl",
    "tiktok_latam": "paid_social_latam_sea",
    "meta_latam": "paid_social_latam_sea",
    "tiktok_us": "paid_social_us_eu",
    "meta_us": "paid_social_us_eu",
    "instagram": "import",
    "telegram": "import",
    "discord": "import",
    "app_store": "aso",
    "google_play": "aso",
    "invite": "beta",
}
PAID_CHANNELS = {
    "microblogger", "paid_social_ua_pl", "paid_social_latam_sea",
    "paid_social_us_eu",
}
LTV_MODEL = {
    "arpu_month_usd": 0.48,          # сценарій 1 млн MAU
    "lifetime_months": 9,
    "revenue_usd": 4.32,
    "contribution_usd": 1.60,
    "cac_ceiling_usd": 1.50,
    "d7_scale_percent": 20,
    "paid_d7_scale_percent": 15,
}


def normalize_acquisition_source(value: object) -> str:
    """Грубий канал із source/utm_source; сирий UTM не зберігаємо."""
    key = str(value or "").strip().lower().replace("-", "_")[:60]
    if key in ACQUISITION_CHANNELS:
        return key
    return ACQUISITION_ALIASES.get(key, "unknown")


def acquisition_decision(cac_usd: float | None,
                         d7_percent: float | None,
                         paid_d7_percent: float | None) -> str:
    """Поріг реклами №71: спочатку утримання, потім масштаб."""
    if d7_percent is None:
        return "тест: ще немає зрілої когорти D7"
    if d7_percent < LTV_MODEL["d7_scale_percent"]:
        return "стоп: D7 нижче 20%, чинимо продукт"
    if cac_usd is None:
        return "тест $500: виміряти CAC"
    if cac_usd > LTV_MODEL["cac_ceiling_usd"]:
        return "стоп: CAC вище $1.50"
    if paid_d7_percent is None or \
            paid_d7_percent < LTV_MODEL["paid_d7_scale_percent"]:
        return "тест: платний D7 ще не довів 15%"
    return "масштаб хвилями: CAC і D7 у межах"
