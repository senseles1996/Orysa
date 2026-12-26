"""One-shot pool lessons. Only server contacts and final positions earn stars."""
import math

import chat_pool

# Each row is a title pair, cue, 1-ball, pocket, bonus circle (x, y, radius)
# and optional extra balls. Coordinates use the normal pool table, even on
# rotated screens. The catalogue contains no shot inputs.
_LEVELS = (
    # Straight pots
    ("Перший удар", "First shot", (164,210), (76,210), (0,210), (92,210,16)),
    ("Тонка поправка", "Fine adjustment", (72,216), (173,212), (240,210), (157,212,16)),
    ("У кут", "Corner pocket", (165,220), (64,85), (0,0), (74,98,15)),
    ("Через стіл", "Across the table", (32,310), (171,103), (240,0), (162,116,14)),
    ("Довга діагональ", "Long diagonal", (209,72), (53,332), (0,420), (61,318,14)),
    # Cut shots
    ("Перша різка", "First cut", (210,249), (124,212), (0,210), (140,145,30)),
    ("Зворотний кут", "Reverse angle", (47,155), (128,196), (240,210), (105,280,28)),
    ("Зміщення", "Offset", (131,283), (90,125), (0,0), (155,95,25)),
    ("Гострий кут", "Sharp angle", (159,316), (138,123), (240,0), (54,30,23)),
    ("Дальня різка", "Long cut", (156,108), (125,307), (0,420), (155,330,22)),
    # Cue control. The pot is the basic objective. The zone rewards spin.
    ("Накат", "Follow", (47,210), (150,210), (240,210), (180,210,20)),
    ("Відтяжка", "Draw", (170,198), (100,111), (0,0), (140,145,18)),
    ("Накат на різці", "Follow on a cut", (80,275), (130,125), (240,0), (85,65,20)),
    ("Повернення", "Draw on a cut", (175,89), (97,264), (0,420), (145,235,18)),
    ("Правий гвинт", "Right spin", (190,175), (113,215), (0,210), (94,345,16)),
    # Kick shots. The 2-ball obstructs a straight shot.
    ("Обхід", "Around the blocker", (79,187), (129,89), (240,0), (122,105,14), (105,139)),
    ("Дальній вихід", "Long escape", (155,74), (138,254), (0,420), (148,242,14), (145,162)),
    ("Короткий борт", "Short rail", (38,67), (157,175), (240,210), (105,245,24), (92,123)),
    ("Вузький прохід", "Narrow lane", (188,312), (95,255), (0,210), (175,130,20), (143,280)),
    ("Між кулями", "Through the gap", (112,263), (80,75), (0,0), (90,88,14), (96,171)),
    # Bank shots
    ("Перший дуплет", "First bank", (49,50), (138,98), (0,210), (115,130,20), (75,149)),
    ("Дуплет у середню", "Side pocket bank", (210,370), (104,306), (240,210), (130,260,18), (161,266)),
    ("По діагоналі", "Cross bank", (198,175), (88,236), (240,420), (103,231,14), (119,274)),
    ("Дуплет у кут", "Corner bank", (84,155), (179,255), (0,420), (130,320,18), (80,350)),
    ("Рикошет", "Rebound", (175,205), (130,114), (0,210), (124,132,14), (64,163)),
    # Combinations
    ("Естафета", "Relay", (193,210), (57,210), (0,210), (132,210,14), (116,210)),
    ("Передача", "Pass", (51,161), (176,207), (240,210), (110,370,22), (118,207)),
    ("Подвійна різка", "Double cut", (91,229), (167,108), (240,0), (60,125,20), (128,140)),
    ("Точний дотик", "Feather touch", (161,193), (67,73), (0,0), (99,128,14), (96,112)),
    ("Ланцюг із трьох", "Chain of three", (72,90), (179,330), (240,420), (40,275,18), (154,298), (114,240)),
)
COUNT = len(_LEVELS)
_OBJECTIVES = (
    ("Забий 1 у позначену лузу.", "Pot the 1 in the marked pocket."),
    ("Зріж 1 у позначену лузу.", "Cut the 1 into the marked pocket."),
    ("Забий 1. Гвинт допоможе зупинити биток у колі.", "Pot the 1. Use spin to stop the cue ball in the circle."),
    ("Спершу биток у борт, потім у 1. Забий 1.", "Kick off a rail before hitting the 1. Pot the 1."),
    ("Забий 1 від борту в позначену лузу.", "Bank the 1 into the marked pocket."),
    ("Влуч у 2, щоб забити нею 1.", "Hit the 2 to pot the 1."),
)


def new(level):
    if type(level) is not int or not 1 <= level <= COUNT:
        raise ValueError
    uk, en, cue, one, pocket, zone, *others = _LEVELS[level-1]
    chapter = (level-1)//5 + 1
    objective = _OBJECTIVES[chapter-1]
    if level == 30:
        objective = ("Ланцюг 3 → 2 → 1. Забий 1.", "Chain 3 → 2 → 1. Pot the 1.")
    drill = dict(level=level, chapter=chapter, title=[uk, en], objective=list(objective),
                 stars=0, ball=1, pocket=list(pocket), zone=list(zone))
    return dict(mode="drill", drill=drill, turn=0, scores=[0, 0], done=False,
                winner=None, last=None, balls=[list(p) for p in (cue, one, *others)])


def _miss(drill, last):
    if last["scratch"]:
        return ["Биток у лузі", "Cue ball scratched"]
    events = last["events"]
    pot = ["pot", 1, *drill["pocket"]]
    if 1 in last["potted"] and pot not in events:
        return ["Інша луза", "Wrong pocket"]
    # Stop at the target pot. A late rebound must never qualify a kick.
    before = events[:events.index(pot)] if pot in events else events
    hits = [event for event in before if event[0] == "hit"]
    first = hits[0] if hits else None
    chapter = drill["chapter"]
    if chapter == 4 and (first != ["hit", 0, 1] or ["rail", 0] not in before[:before.index(first)]):
        return ["Спершу биток має торкнутися борту", "Kick off a rail first"]
    if chapter == 5 and (first != ["hit", 0, 1] or ["rail", 1] not in before):
        return ["Куля 1 має відскочити від борту", "Bank the 1 off a rail"]
    if chapter == 6:
        # The collision solver always reports the smaller index first.
        chain = [["hit", 0, 2], ["hit", 1, 2]]
        if drill["level"] == 30:
            chain = [["hit", 0, 3], ["hit", 2, 3], ["hit", 1, 2]]
        if hits[:len(chain)] != chain:
            return ["Зміни порядок контактів", "Check the contact order"]
    if pot not in events:
        return ["Куля 1 залишилась на столі", "The 1 stayed on the table"]
    return None


def move(state, data):
    if state.get("mode") != "drill":
        raise ValueError
    # The normal shot validator owns angle, power, spin, and replay data.
    chat_pool.move("pool", state, 0, data)
    drill = state["drill"]
    miss = _miss(drill, state["last"])
    stars = 0
    if miss is None:
        x, y, radius = drill["zone"]
        error = math.dist(state["balls"][0], (x, y))
        stars = 1 + (error <= radius) + (error <= radius/2)
    result = (miss, ["Кулю забито", "Target potted"], ["Биток у колі", "Cue ball in zone"],
              ["Точно в центр", "Bullseye"])[stars]
    drill.update(stars=stars, result=result)
    state.update(done=True, turn=0, winner=0 if stars else 1, scores=[stars, 0])
