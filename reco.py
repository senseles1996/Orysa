"""Рекомендаційний скоринг Orysa (етап 1, дизайн помічника №8).

Чисті функції без БД. Оптимізуємо задоволеність (осмислені дії),
не час у застосунку. Принципи: log-насичення лічильників, якість =
дії/покази з байєсівським згладжуванням, affinity за тегами й стилем образу,
exploration для нових авторів, MMR-різноманіття, пояснення з компонентів.

№83: бачене демотується штрафом (не фільтром — стрічка не порожніє),
а style/gifts/velocity — окремі компоненти скору в ``parts``, а не
розчинені в affinity/quality: видно в поясненнях і аудиті, кожен сигнал
має власну стелю. Поля необов'язкові: відсутнє/нульове = нейтрально.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

# Ваги компонентів (стартова точка для A/B, не догма).
W_AFFINITY = 3.0
W_AUTHOR = 1.5  # bounded below topical affinity, even after many interactions
W_STYLE = 1.2  # стиль образу: окремо від тегів, щоб не тонув у tanh(tag+style)
W_QUALITY = 2.5
W_GIFTS = 0.8  # стеля: подарунки платні, гроші не купують ранг
W_SOCIAL = 1.0
W_FRESH = 1.0
W_EXPLORE = 1.2
W_VELOCITY = 2.0  # штраф за підозру на накрутку, не лише знижка якості
W_SEEN = 3.5  # перший показ; повтори додають, але зі стелею (див. seen_signal)
MMR_LAMBDA = 0.7  # 1 = лише скор, 0 = лише різноманіття
AUTHOR_CAP_PER_10 = 2

# Classify visible video descriptions, never the viewer.
MOODS = {
    "calm": re.compile(r"\b(?:природ|спок|релакс|океан|море|ліс|гори|карпат|дощ|подорож|сяйв|тиша|calm|relax|nature|ocean|sea\b|forest|mountain|rain|sunset|travel|ambient|asmr)", re.I),
    "energy": re.compile(r"\b(?:драйв|енергі|музик|танц|танок|концерт|спорт|футбол|тренуван|спалах|energy|dance|music|concert|sport|football|workout|festival|beat|rock\b)", re.I),
    "curious": re.compile(r"\b(?:цікав|наук|космо|історі|відкритт|місяц|експеримент|технолог|чому|дослід|curious|science|space|history|discovery|moon|experiment|tech|why\b|how\b|nasa)", re.I),
    "inspired": re.compile(r"\b(?:натхнен|мистецтв|стиль|силует|культур|дизайн|малю|мода|творч|кіно|архітектур|inspir|art\b|artist|style|culture|design|draw|fashion|creativ|cinema|architect)", re.I),
}


def mood_match(mood: str, caption: str) -> bool:
    pattern = MOODS.get(mood)
    return bool(pattern and pattern.search(caption or ""))


@dataclass
class Post:
    id: int
    author_id: int
    age_hours: float
    tags: set[str] = field(default_factory=set)
    style: str = ""  # стиль образу аватара автора (ключ як у style_weights)
    likes: int = 0
    comments: int = 0
    saves: int = 0
    gifts: int = 0  # подарунки, віднесені до допису (або автора за вікно)
    impressions: int = 0
    completion: float = 0.0  # середня частка додивлення відео 0..1
    author_followers: int = 0
    velocity_anomaly: float = 0.0  # 0..1, підозра на накрутку
    seen_count: int = 0  # скільки разів глядач уже бачив; або seen_ids у rank()


@dataclass
class UserProfile:
    tag_weights: dict[str, float] = field(default_factory=dict)
    style_weights: dict[str, float] = field(default_factory=dict)
    followed_authors: set[int] = field(default_factory=set)
    close_friends: set[int] = field(default_factory=set)
    less_authors: set[int] = field(default_factory=set)
    less_tags: set[str] = field(default_factory=set)
    less_styles: set[str] = field(default_factory=set)
    author_weights: dict[int, float] = field(default_factory=dict)


def decay(weight: float, days: float, half_life_days: float = 30.0) -> float:
    """Затухання інтересу: смак змінюється, профіль не цементується."""
    return weight * 0.5 ** (days / half_life_days)


def _clamp01(value: float) -> float:
    return min(1.0, max(0.0, value or 0.0))


def _norm_style(style: object) -> str:
    return str(style or "").strip().lower()


def affinity(user: UserProfile, post: Post) -> float:
    """Лише теги; стиль — окремий компонент (style_affinity)."""
    tag = sum(user.tag_weights.get(t, 0.0) for t in post.tags)
    return math.tanh(tag)  # -1..1, насичення


def style_affinity(user: UserProfile, post: Post) -> float:
    """Стиль образу автора проти смаку глядача: -1..1, 0 без сигналу.

    Ключ нормалізується (trim/lower) з обох боків, тож ``Hoodie`` у
    дописі й ``hoodie`` у профілі — один стиль.
    """
    style = _norm_style(getattr(post, "style", ""))
    if not style or not user.style_weights:
        return 0.0
    weight = user.style_weights.get(style)
    if weight is None:  # профіль міг зберегти ключ без нормалізації
        weight = next(
            (w for k, w in user.style_weights.items()
             if _norm_style(k) == style),
            0.0,
        )
    return math.tanh(weight)


def gift_signal(post: Post) -> float:
    """Подарунки як осмислена дія: 0..1, насичення й поправка на покази.

    Той самий десяток подарунків на 100 показів важить більше, ніж на
    100 тисяч. Стеля компонента — W_GIFTS: платний сигнал підсилює,
    але не перебиває affinity/quality.
    """
    gifts = max(0, getattr(post, "gifts", 0) or 0)
    if not gifts:
        return 0.0
    impressions = max(0, getattr(post, "impressions", 0) or 0)
    effective = gifts * 100.0 / (impressions + 100.0)
    return math.tanh(math.log1p(effective) / 1.5)


def velocity_penalty(post: Post) -> float:
    """Підозра на накрутку: 0..1 (штраф у score — ``-W_VELOCITY * це``).

    Окремий штраф, а не знижка якості: аномальний допис не має
    виїжджати на fresh/explore/affinity, коли якість і так низька.
    """
    return _clamp01(getattr(post, "velocity_anomaly", 0.0))


def seen_signal(seen_count: int) -> float:
    """Множник штрафу за бачене: 0 якщо не бачив, 1 за перший показ,
    далі повільне зростання зі стелею ~1.7 (повтори гірші, але не
    нескінченно: допис не ховається назавжди)."""
    count = max(0, int(seen_count or 0))
    if not count:
        return 0.0
    return min(1.7, 1.0 + 0.35 * math.log1p(count - 1))


def quality(post: Post) -> float:
    """Дії на показ із байєсівським згладжуванням, а не сирі лічильники.

    Gifts і velocity сюди більше не входять — вони окремі компоненти
    (gift_signal/velocity_penalty), без подвійного рахунку.
    """
    actions = post.saves * 3 + post.comments + post.likes * 0.5
    prior_rate, prior_n = 0.02, 50  # апріорна якість середнього поста
    rate = (actions + prior_rate * prior_n) / (post.impressions + prior_n)
    completion_bonus = 0.5 * _clamp01(post.completion)
    return math.log1p(rate * 100) + completion_bonus


def social(user: UserProfile, post: Post) -> float:
    if post.author_id in user.close_friends:
        return 1.0
    if post.author_id in user.followed_authors:
        return 0.7
    return 0.0


def freshness(post: Post) -> float:
    return math.exp(-post.age_hours / 36.0)  # піврозпад ~25 год


def exploration(post: Post) -> float:
    """Шанс новому автору й посту без історії показів."""
    new_author = 1.0 if post.author_followers < 100 else 0.0
    unseen = 1.0 if post.impressions < 300 else 0.0
    return 0.5 * new_author + 0.5 * unseen


def score(user: UserProfile, post: Post,
          seen_count: int | None = None) -> tuple[float, dict[str, float]]:
    """Скор і розкладка по компонентах (``parts`` сумуються в скор).

    ``seen_count=None`` — узяти ``post.seen_count``; явне значення
    (зокрема 0) перекриває поле допису.
    """
    if seen_count is None:
        seen_count = getattr(post, "seen_count", 0) or 0
    parts = {
        "affinity": W_AFFINITY * affinity(user, post),
        "author": W_AUTHOR * math.tanh(user.author_weights.get(post.author_id, 0.0)),
        "style": W_STYLE * style_affinity(user, post),
        "quality": W_QUALITY * quality(post),
        "gifts": W_GIFTS * gift_signal(post),
        "social": W_SOCIAL * social(user, post),
        "fresh": W_FRESH * freshness(post),
        "explore": W_EXPLORE * exploration(post),
        "velocity": -W_VELOCITY * velocity_penalty(post),
        "seen": -W_SEEN * seen_signal(seen_count),
    }
    return sum(parts.values()), parts


REASONS = {
    "affinity": "Схоже на теми, які тебе цікавлять",
    "author": "Ти вже цікавився дописами цього автора",
    "style": "Образ у стилі, який тобі подобається",
    "quality": "Люди зберігають і додивляються це",
    "gifts": "Автору дарують подарунки за такі дописи",
    "social": "Автор, на якого ти підписаний",
    "fresh": "Свіжий допис",
    "explore": "Новий автор — даємо шанс",
    # Штрафи не пояснюють показ (explain бере лише позитивні), але ключі
    # тут, щоб розкладка parts була самодокументованою для аудиту.
    "velocity": "Штраф: підозріла швидкість набору реакцій",
    "seen": "Штраф: ти вже бачив цей допис",
}


def explain(parts: dict[str, float]) -> list[str]:
    """Пояснення «чому я це бачу» = топ-2 позитивні компоненти скору."""
    top = sorted(parts.items(), key=lambda kv: -kv[1])[:2]
    return [REASONS[k] for k, v in top if v > 0.05 and k in REASONS]


def _similarity(a: Post, b: Post) -> float:
    sim = 0.0
    if a.author_id == b.author_id:
        sim += 0.6
    if a.tags and b.tags:
        sim += 0.3 * len(a.tags & b.tags) / len(a.tags | b.tags)
    style_a = _norm_style(getattr(a, "style", ""))
    if style_a and style_a == _norm_style(getattr(b, "style", "")):
        sim += 0.2
    return min(sim, 1.0)


def rank(user: UserProfile, posts: list[Post], limit: int = 20,
         seen_ids: Collection[int] | Mapping[int, int] | None = None,
         preferred: Collection[int] = (),
         ) -> list[tuple[Post, float, list[str]]]:
    """Фільтри контролю користувача -> скоринг -> MMR-різноманіття.

    ``seen_ids`` — що глядач уже бачив: множина id (кожен = 1 показ)
    або словник ``{post_id: кількість показів}``. Бачене демотується
    штрафом W_SEEN, а не ховається: якщо всі кандидати бачені,
    стрічка все одно повертається. Якщо задано і
    ``seen_ids``, і ``post.seen_count`` — береться максимум, не сума
    (це ті самі покази з двох джерел, не різні).
    """
    less_styles = {_norm_style(s) for s in user.less_styles}
    candidates = [
        p for p in posts
        if p.author_id not in user.less_authors
        and not (p.tags & user.less_tags)
        and _norm_style(getattr(p, "style", "")) not in less_styles
    ]

    def effective_seen(post: Post) -> int:
        own = max(0, getattr(post, "seen_count", 0) or 0)
        if seen_ids is None:
            return own
        if isinstance(seen_ids, Mapping):
            return max(own, max(0, int(seen_ids.get(post.id, 0) or 0)))
        return max(own, 1 if post.id in seen_ids else 0)

    scored = [(p, *score(user, p, seen_count=effective_seen(p)))
              for p in candidates]  # (post, total, parts)
    selected: list[tuple[Post, float, dict]] = []
    # Keep the best match against *any* earlier selection incrementally.
    # Each pair is compared once, even deep into a page of candidates.
    redundancy: dict[int, float] = {}
    # Partition instead of deleting from the middle: the first maximum stays
    # the winner by using the original slot as the final tie-breaker.
    slots = list(range(len(scored)))
    picked = 0
    while picked < len(slots) and len(selected) < limit:
        recent = [scored[slots[i]][0].author_id
                  for i in range(max(0, picked - 9), picked)]
        previous = scored[slots[picked - 1]][0] if picked else None

        def priority(slot: int):
            post, total, parts = scored[slot]
            overlap = redundancy.get(post.id, 0.0)
            if previous:
                overlap = max(overlap, _similarity(post, previous))
                redundancy[post.id] = overlap
            # Prefer fresh choices before falling back to repeats. Apply
            # the author cap to each rolling ten and relax it for tiny feeds.
            return (
                post.id in preferred and recent.count(post.author_id) < AUTHOR_CAP_PER_10,
                parts["seen"] == 0,
                recent.count(post.author_id) < AUTHOR_CAP_PER_10,
                not previous or previous.author_id != post.author_id,
                MMR_LAMBDA * total - (1 - MMR_LAMBDA) * overlap * 5,
                -slot,
            )

        best_at = picked
        best_key = priority(slots[picked])
        for at in range(picked + 1, len(slots)):
            key = priority(slots[at])
            if key > best_key:
                best_key = key
                best_at = at
        slots[picked], slots[best_at] = slots[best_at], slots[picked]
        selected.append(scored[slots[picked]])
        picked += 1
    return [(p, total, explain(parts)) for p, total, parts in selected]


def rank_following(posts: list[Post], *, close_ids: Collection[int] = (),
                   author_weights: Mapping[int, float] | None = None,
                   seen_ids: Mapping[int, int] | None = None,
                   limit: int = 20) -> list[tuple[Post, str]]:
    """Підписки: час головний, близькість і відгук лише піднімають своїх.

    Чужих авторів ця функція не додає. Інтереси за тегами, стиль,
    подарунки й «шанс новому» сюди не входять.
    """
    if limit <= 0:
        return []
    weights = author_weights or {}
    seen = seen_ids or {}
    close = set(close_ids)
    scored: list[tuple[float, Post, str]] = []
    for post in posts:
        fresh = freshness(post)
        is_close = post.author_id in close
        care = math.tanh(max(0.0, weights.get(post.author_id, 0.0)))
        q = quality(post)
        penalty = seen_signal(seen.get(post.id, 0))
        total = 2.4 * fresh + (1.6 if is_close else 0.0) + 1.1 * care + 0.5 * q - 1.5 * penalty
        if is_close and fresh < 0.85:
            reason = "Близький друг"
        elif care > 0.15:
            reason = "Ви часто відгукуєтесь цьому автору"
        elif q > 1.8 and fresh < 0.6:
            reason = "Люди зберігають і додивляються це"
        else:
            reason = "Свіжий допис"
        scored.append((total, post, reason))
    scored.sort(key=lambda item: (item[0], -item[1].age_hours, item[1].id), reverse=True)
    selected: list[tuple[float, Post, str]] = []
    deferred: list[tuple[float, Post, str]] = []
    recent: list[int] = []
    for item in scored:
        author = item[1].author_id
        if recent[-9:].count(author) >= AUTHOR_CAP_PER_10:
            deferred.append(item)
            continue
        selected.append(item)
        recent.append(author)
        if len(selected) >= limit:
            break
    if len(selected) < limit:
        selected.extend(deferred[:limit - len(selected)])
    return [(post, reason) for _, post, reason in selected]
