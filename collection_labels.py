"""English labels scoped to Orysa collection and profile controls."""
import html
import re

from catalogs import GIFT_CATALOG
from model_studio import COATS

RARITY = {"Звичайна": "Common", "Рідкісна": "Rare", "Епічна": "Epic",
          "Легендарна": "Legendary", "Міфічна": "Mythic"}
ITEMS = {
    **{ua: en for _, ua, en, _ in COATS},
    "Коротке": "Short", "Пучок": "Bun", "Довге": "Long", "Без волосся": "Bald",
    "Ірокез": "Mohawk", "Їжачок": "Buzz cut", "Хвіст": "Ponytail",
    "Футболка": "T-shirt", "Сорочка": "Shirt", "Худі": "Hoodie", "Светр": "Sweater",
    "Футболка Orysa Loop": "Orysa Loop T-shirt", "Худі Orysa Pulse": "Orysa Pulse hoodie",
    "Сорочка Orysa Grid": "Orysa Grid shirt",
    "Куртка": "Jacket", "Піджак": "Blazer", "Джинси": "Jeans", "Штани": "Trousers",
    "Шорти": "Shorts", "Спідниця": "Skirt", "Карго": "Cargo pants",
    "Кросівки": "Sneakers", "Сандалі": "Sandals", "Туфлі": "Dress shoes",
    "Черевики": "Boots", "Платформа": "Platforms", "Без аксесуара": "No accessory",
    "Окуляри": "Glasses", "Кепка": "Cap", "Сонцезахисні окуляри": "Sunglasses",
    "Навушники": "Headphones", "Рюкзак": "Backpack", "Годинник": "Watch",
    "Студія": "Studio", "Захід сонця": "Sunset", "Ліс": "Forest",
    "Неонове місто": "Neon city", "Космос": "Space", "Світанкова студія": "Dawn studio",
    "Теплий папір": "Warm paper", "Сливова ніч": "Plum night", "Гардеробна": "Dressing room",
    "Балкон над містом": "City balcony", "Кав'ярня": "Café", "Бібліотека": "Library",
    "Сад на даху": "Rooftop garden", "Пляж на світанку": "Beach at dawn",
    "Гірська тераса": "Mountain terrace", "Українська хата": "Ukrainian cottage",
    "Японський сад": "Japanese garden", "Північне сяйво": "Northern lights",
    "Пустельний оазис": "Desert oasis", "Космічна станція": "Space station",
    "Неоновий Токіо": "Neon Tokyo", "Замок на світанку": "Castle at dawn",
    "Підводний купол": "Underwater dome", "Сцена турніру": "Tournament stage",
    "Кільце світанку": "Dawn ring",
}
POSES = {
    "Спокійна": "Relaxed", "Махає рукою": "Waving", "Танцює": "Dancing",
    "Геройська": "Hero pose", "Стрибає від радості": "Jumping for joy",
    "Вклоняється": "Bowing", "Пульс Orysa (фірмовий)": "Orysa Pulse (signature)",
    "Світанок": "Sunrise", "Гопак": "Hopak", "Хіп-хоп грув": "Hip-hop groove",
    "Шафл": "Shuffle", "Сальса": "Salsa", "K-pop хвиля": "K-pop wave",
    "Брейк": "Breaking", "Балетний оберт": "Ballet turn", "Диско": "Disco",
    "Робот": "Robot", "Танго (парний)": "Tango (duet)", "Вальс (парний)": "Waltz (duet)",
    "Танці світу (серія за культурами)": "Dances around the world",
    "Перемога турніру": "Tournament victory", "Легенда сезону": "Season legend",
}
BADGES = {
    "Перший допис": "First post", "Автор": "Author", "Улюбленець публіки": "Fan favourite",
    "Колекціонер": "Collector", "Легенда гардероба": "Wardrobe legend",
    "Майстер місій": "Mission master", "Зірка сезону": "Season star",
    "Мисливець за ящиками": "Crate hunter", "Засновник спільноти": "Community founder",
    "Душа компанії": "Social butterfly", "Популярний": "Popular", "Бета-тестер": "Beta tester",
}


def plural_headings(markup):
    for singular, plural in (("Звичайна", "Звичайні"), ("Рідкісна", "Рідкісні"),
                             ("Епічна", "Епічні"), ("Легендарна", "Легендарні"),
                             ("Міфічна", "Міфічні")):
        markup = markup.replace(f"<h2>{singular} речі</h2>", f"<h2>{plural} речі</h2>")
    return markup


def localize_controls(markup):
    if 'data-avatar-field="' in markup:
        def option(match):
            labels = POSES if match[1].startswith('data-avatar-field="pose"') else ITEMS
            label = labels.get(html.unescape(match[2]))
            if not label:
                return match[0]
            return match[1] + html.escape(label) + (" (locked)" if match[3] else "") + "</button>"

        markup = re.sub(r'(data-avatar-field="(?:top|bottoms|shoes|accessory|hair_style|scene|pose)"[^>]*>)'
                        r'([^<]+?)( \(замкнено\))?</button>', option, markup)
        for ua, en in RARITY.items():
            markup = markup.replace(f'title="{ua} річ"', f'title="{en} item"')
            markup = markup.replace(f'title="{ua} річ — ще не у вашій колекції"',
                                    f'title="{en} item — not in your collection yet"')
    if 'class="slide-meta"' in markup:
        units = {"хв": "min", "год": "h", "дн": "d"}
        markup = re.sub(r'(<span class="slide-meta">@[^<]+ · \d+ )(хв|год|дн)</span>',
                        lambda m: m[1] + units[m[2]] + "</span>", markup)
    if 'class="muted">/' in markup:
        markup = re.sub(r'<span class="muted">/([a-zA-Z0-9_-]+) ·\s*'
                        r'(\d+) (?:учасник|учасники|учасників) ·\s*'
                        r'(\d+) (?:дописів|дописи|допис)(\s*· ви учасник)?',
                        group_counts, markup)
    if 'class="item-card market-card"' in markup:
        markup = re.sub(r'(<span class="muted market-meta">)Тираж (\d+/\d+) · роялті (\d+%)',
                        r'\1Edition \2 · royalties \3', markup)
        markup = markup.replace('<span class="muted market-meta">від @',
                                '<span class="muted market-meta">by @')
        markup = markup.replace('>Нагадати про дроп · ', '>Remind me · ')
        markup = markup.replace('>Ви у списку · ', '>On the list · ')
    if 'class="item-rail"' in markup or 'class="item-card market-card"' in markup:
        for ua, en in RARITY.items():
            markup = markup.replace(f"<h2>{ua} речі</h2>", f"<h2>{en} items</h2>")
        markup = re.sub(r'(<span class="rarity-tag rarity-[a-z]+">)([^<]+)</span>',
                        lambda m: m[1] + RARITY.get(m[2], m[2]) + "</span>", markup)
        markup = re.sub(r'(<span class="item-icon">.*?</span>\s*<strong>)([^<]+)</strong>',
                        lambda m: m[1] + ITEMS.get(html.unescape(m[2]), m[2]) + "</strong>", markup)
        markup = re.sub(r'<strong>(\d+) з (\d+)</strong> речей зібрано \((\d+)%\)',
                        r'<strong>\1 of \2</strong> items collected (\3%)', markup)
    if 'class="screen-head world-head"' in markup:
        markup = re.sub(r'(<div class="item-card"><strong>)([^<]+)(</strong><span class="muted">[^<]+ · )',
                        lambda m: m[1] + ITEMS.get(html.unescape(m[2]), m[2]) + m[3], markup)
        markup = re.sub(r'(<h2>Бейджі <span class="muted">)\((\d+) з (\d+)\)',
                        r'\1(\2 of \3)', markup)
        markup = re.sub(r'(<span class="balance-pill"><svg[^>]*>.*?</svg>)([^<]+)</span>',
                        lambda m: m[1] + ITEMS.get(html.unescape(m[2]), m[2]) + "</span>", markup)
        markup = re.sub(r'(<p class="muted">@[^<]+ · )з нами з (\d{2}\.\d{2}\.\d{4})</p>',
                        r'\1member since \2</p>', markup)
        markup = re.sub(r'(class="icon badge-icon"[^>]*>.*?</svg> )([^<]+?)(?= ?<)',
                        lambda m: m[1] + BADGES.get(m[2], m[2]), markup)
    if '<select name="gift_key">' in markup:
        markup = markup.replace('<span class="muted">(ваш баланс:', '<span class="muted">(your balance:')
        for ua, en in RARITY.items():
            markup = markup.replace(f'<optgroup label="{ua}">', f'<optgroup label="{en}">')
        for key, gift in GIFT_CATALOG.items():
            old = f'<option value="{key}">{gift["emoji"]} {html.escape(gift["label"])} — {gift["price"]} (автору '
            new = f'<option value="{key}">{gift["emoji"]} {html.escape(gift["label_en"])} — {gift["price"]} (creator gets '
            markup = markup.replace(old, new)
    return markup


def group_counts(match):
    slug, members, posts, joined = match.groups()
    return (f'<span class="muted">/{slug} · {members} '
            + ('member' if members == '1' else 'members')
            + f' · {posts} ' + ('post' if posts == '1' else 'posts')
            + (' · Joined' if joined else ''))
