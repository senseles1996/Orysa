"""Локальний перший каскад модерації Orysa.

Це не «суддя»: високий ризик лише утримує публічний допис до людини,
нічого не видаляє і не сканує приватні повідомлення. Зовнішні AI-сервіси
можна підключити пізніше лише для сірої зони та за окремим рішенням.
"""
from __future__ import annotations

import re
import unicodedata

_SIGNALS = [
    ("child_safety", 100, [
        r"send (me )?(your )?(photo|pic).{0,30}(teen|kid|child|under ?18)",
        r"(teen|kid|child).{0,30}(send|photo|secret|meet)",
        r"надішли.{0,30}(фото|секрет).{0,30}(підліт|дитин|неповноліт)",
    ]),
    ("scam", 55, [
        r"(free|безкоштовн\w*).{0,25}(money|грош|crypto|крипт|bitcoin|usdt)",
        r"(double|подво\w*).{0,25}(money|грош|crypto|крипт|investment|інвестиц)",
        r"(guaranteed|гарантован\w*).{0,25}(income|дохід|profit|прибуток|return)",
        r"(send|надішли|скинь).{0,25}(password|парол|code|код).{0,25}(verify|підтверд|account|акаунт)",
        r"(crypto|крипт\w*).{0,20}(giveaway|розіграш|airdrop)",
        r"(casino|казино).{0,20}(bonus|бонус|free|безкоштовн)",
    ]),
    ("spam", 25, [
        r"(earn|зароб\w*).{0,20}(\$|€|грн|money|грош).{0,20}(day|день|week|тиждень)",
        r"(click|натисни|перейди).{0,20}(link|посилання).{0,20}(now|зараз|urgent|терміново)",
        r"(telegram|whatsapp|телеграм|ватсап).{0,30}(earn|money|грош|дохід|робот)",
    ]),
    ("self_harm", 60, [
        r"(kill myself|end my life|хочу померти|покінчити з собою|суїцид)",
    ]),
    ("threat", 80, [
        r"(i will|я).{0,15}(kill|вб'?ю|заріжу).{0,20}(you|тебе|вас)",
    ]),
]


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = text.translate(str.maketrans({
        "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t",
        "@": "a", "$": "s",
    }))
    # f.r.e.e / f r e e -> free, але не чіпаємо звичайні слова.
    text = re.sub(r"(?<=\w)[.\-_*](?=\w)", "", text)
    text = re.sub(r"(\w)\s+(?=\w\s+\w\s+\w)", r"\1", text)
    return re.sub(r"\s+", " ", text)


# Кириличні двійники латинських літер: підміна однієї літери в
# англійському слові — класична обфускація спаму/скаму.
_HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x",
    "у": "y", "і": "i", "ѕ": "s", "ԁ": "d", "п": "n",
})
_ZERO_WIDTH = dict.fromkeys(
    [0x200b, 0x200c, 0x200d, 0xfeff, 0x2060], None)


def _second_normalize(text: str) -> str:
    """Жорсткіша нормалізація другого проходу (dir-moderation P0-1):
    прибирає zero-width символи, кириличних двійників і розтягнуті
    повтори літер (freeee → fre), щоб обфускований текст знову
    збігався із сигнальними патернами першого проходу."""
    text = (text or "").translate(_ZERO_WIDTH)
    text = _normalize(text).translate(_HOMOGLYPHS)
    return re.sub(r"(\w)\1{2,}", r"\1", text)


def _score(raw: str, normalized: str) -> dict:
    score = 0
    categories: list[str] = []
    reasons: list[str] = []

    links = len(re.findall(r"https?://|www\.", normalized))
    if links >= 3:
        score += 70; categories.append("spam"); reasons.append("багато посилань")
    elif links == 2:
        score += 18; categories.append("spam"); reasons.append("кілька посилань")

    letters = [c for c in raw if c.isalpha()]
    if len(letters) >= 40:
        caps = sum(c.isupper() for c in letters) / len(letters)
        if caps > 0.75:
            score += 12; categories.append("spam"); reasons.append("суцільний капс")
    if re.search(r"(.)\1{9,}", raw):
        score += 12; categories.append("spam"); reasons.append("повторювані символи")
    words = re.findall(r"\w+", normalized)
    if len(words) >= 12:
        top = max(words.count(w) for w in set(words))
        if top / len(words) > 0.35:
            score += 18; categories.append("spam"); reasons.append("повторюваний текст")

    for category, weight, patterns in _SIGNALS:
        if any(re.search(p, normalized) for p in patterns):
            score += weight
            if category not in categories:
                categories.append(category)
            reasons.append(category)

    score = min(100, score)
    action = "hold" if score >= 70 else "review" if score >= 40 else "allow"
    # Самопошкодження: не карати й не ховати мовчки — людині на перегляд.
    if categories == ["self_harm"]:
        action = "review"
    return {"score": score, "action": action,
            "categories": categories, "reasons": reasons}


def classify_text(text: str) -> dict:
    """Повертає score 0..100, action allow/review/hold і причини.

    Другий прохід (лише локальний, без зовнішніх класифікаторів):
    доки перший прохід не дав hold, той самий текст проганяється
    крізь жорсткішу нормалізацію; вищий бал другого проходу
    перемагає — обфускація не знижує ризик."""
    raw = text or ""
    result = _score(raw, _normalize(raw))
    if result["action"] != "hold":
        second = _score(raw, _second_normalize(raw))
        if second["score"] > result["score"]:
            second["reasons"] = second["reasons"] + ["другий прохід"]
            result = second
    return result
