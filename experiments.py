"""Реєстр чесних A/B-експериментів Orysa (помічник №66).

Правила: гіпотеза й MDE фіксуються до старту; мінімум 7 днів;
анти-метрики зупиняють експеримент навіть за зростання основної;
неповнолітні поза економічними експериментами; North Star — WMEU,
не час у застосунку. Обидва варіанти однаково чесні й повнофункціональні.
"""

import math

# key: (гіпотеза, основна метрика, MDE у відсоткових пунктах, хвиля,
#       лише дорослі)
REGISTRY = {
    "guest_feed_first": ("Гість одразу бачить стрічку, а не стіну реєстрації",
                         "активація в 1-й сесії", 5.0, 1, False),
    "look_cards_3": ("Перший образ із 3 готових карток простіший за конструктор",
                     "частка новачків із образом", 8.0, 1, False),
    "rare_choice_3": ("Вибір рідкісної речі з трьох без випадковості",
                      "завершення онбордингу", 4.0, 1, False),
    "why_this_post": ("«Чому я це бачу» підвищує довіру до стрічки",
                      "задоволеність стрічкою", 3.0, 1, False),
    "honest_feed_end": ("Чесний кінець стрічки не шкодить утриманню",
                        "D7", 1.0, 3, False),
    "watch_four_actions": ("Одна головна дія на екрані watch (max 4)",
                           "змістовні дії на перегляд", 5.0, 2, False),
    "gift_two_taps": ("Подарунок у 2 дотики з видимою часткою автора",
                      "завершені подарунки", 10.0, 2, True),
    "tryon_first": ("Примірка речі на аватарі перед купівлею",
                    "купівлі без повернення за 7 днів", 5.0, 2, True),
    "transparent_edition": ("Прозорий тираж і серійний номер дропу",
                            "конверсія дропу", 5.0, 2, True),
    "pass_no_burn": ("Сезонний пропуск без згорання прогресу",
                     "D28 власників пропуску", 4.0, 2, True),
    "plus_one_tap_cancel": ("Orysa+ зі скасуванням у 1 дотик",
                            "конверсія в підписку", 2.0, 2, True),
    "notif_bundling": ("Сповіщення пачками «і ще N людей»",
                       "вимкнення push", 15.0, 3, False),
    "push_daily_cap": ("Ліміт ~10 push/день за замовчуванням",
                       "D7", 1.0, 3, False),
    "first_reaction_24h": ("Перша людська реакція новачкові ≤24 год",
                           "частка новачків із реакцією ≤24 год", 15.0, 1, False),
    "style_search": ("Пошук за стилем образу",
                     "успішні пошуки", 8.0, 2, False),
    "newcomer_league": ("Турнір образів із лігою новачків",
                        "участь новачків", 10.0, 2, False),
    "ai_share_slider": ("AI-контент із бейджем і перемикачем частки",
                        "скарги на обман", 30.0, 3, False),
    "captions_default": ("Субтитри й переклад відео за замовчуванням",
                         "додивляння зі змістовною дією", 5.0, 2, False),
    "outfit_card_share": ("Картка образу для поширення назовні",
                          "активація запрошених", 10.0, 2, False),
    "time_reminder": ("М'яке нагадування про час із пропозицією паузи",
                      "задоволеність", 3.0, 3, False),
    "pricing_layout": ("Зрозумілість сторінки цін (ціни ідентичні)",
                       "завершені підписки без скарг", 2.0, 2, True),
    "following_closeness": (
        "У підписках близький друг вище за просто новіший допис",
        "осмислені дії після відкриття підписок", 3.0, 3, False),
}

# Ключі, чиї варіанти реально змінюють порядок стрічки.
LIVE_FEED_KEYS = ("following_closeness",)
# Решта зареєстрована, але A і B поки бачать одне й те саме.
FEED_KEYS = ("why_this_post", "honest_feed_end", "watch_four_actions",
             "captions_default", "following_closeness")

MIN_DAYS = 7
# Пороги негайної зупинки: відносне зростання скарг/блокувань.
STOP_REPORTS_RELATIVE = 0.10
ANTI_LIMITS = {"reports": 0.05, "blocks": 0.05, "cancels": 0.03,
               "returns": 0.03}


def decide(key: str, days: float, n_a: int, conv_a: int,
           n_b: int, conv_b: int,
           anti_relative: dict | None = None) -> dict:
    """Рішення за порогами №66: впровадити B / залишити A / ще рано / стоп.

    Ефект — різниця часток у відсоткових пунктах, 95% інтервал
    нормальної апроксимації. Анти-метрики важливіші за основну.
    """
    anti_relative = anti_relative or {}
    for name, change in anti_relative.items():
        limit = STOP_REPORTS_RELATIVE if name in ("reports", "blocks") \
            else ANTI_LIMITS.get(name, 0.05)
        if change > limit:
            return {"decision": "stop", "reason": f"анти-метрика {name} "
                    f"+{change:.0%} понад поріг {limit:.0%}"}
    if days < MIN_DAYS or n_a <= 0 or n_b <= 0:
        return {"decision": "wait",
                "reason": f"мінімум {MIN_DAYS} днів і вибірка в обох варіантах"}
    p_a, p_b = conv_a / n_a, conv_b / n_b
    effect_pp = (p_b - p_a) * 100
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b) * 100
    low, high = effect_pp - 1.96 * se, effect_pp + 1.96 * se
    mde = REGISTRY.get(key, ("", "", 0.0, 0, False))[2]
    if effect_pp >= mde and low > 0:
        decision, reason = "ship_b", "ефект ≥ MDE, інтервал без нуля"
    else:
        decision, reason = "keep_a", "ефект < MDE або інтервал містить нуль"
    return {"decision": decision, "reason": reason,
            "effect_pp": round(effect_pp, 2),
            "ci95_pp": [round(low, 2), round(high, 2)], "mde_pp": mde}
