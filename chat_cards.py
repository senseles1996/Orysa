"""Two-player, one-deal card games. Only view() leaves the server."""
from secrets import SystemRandom

SUITS = "CDHS"
RANKS = "6789TJQKA"
# Weakest to strongest, with trick values.
PLAIN = dict(zip("789JQKTA", (0, 0, 0, 2, 3, 4, 10, 11)))
TRUMP = dict(zip("78QKTA9J", (0, 0, 3, 4, 10, 11, 14, 20)))


def new(game):
    if game not in ("durak", "deberts"):
        raise ValueError
    ranks = RANKS if game == "durak" else RANKS[1:]
    deck = [rank + suit for suit in SUITS for rank in ranks]
    SystemRandom().shuffle(deck)
    count = 6 if game == "durak" else 9
    hands = [deck[:count], deck[count:2 * count]]
    trump = deck[-1][1]
    state = dict(hands=hands, trump=trump, table=[], turn=1, done=False)
    if game == "durak":
        trumps = [(RANKS.index(card[0]), player) for player, hand in enumerate(hands)
                  for card in hand if card[1] == trump]
        first = min(trumps)[1] if trumps else 1
        state.update(stock=deck[12:], turn=first, attacker=first, taking=False, covered=0, limit=6)
    else:
        state.update(score=[0, 0], last=[])
    return state


def _beats(card, lead, trump, order):
    if card[1] != lead[1]:
        return card[1] == trump
    return order.index(card[0]) > order.index(lead[0])


def _durak_choices(state):
    hand = state["hands"][state["turn"]]
    table = state["table"]
    if not table:
        return list(hand)
    if state["turn"] != state["attacker"]:
        return [c for c in hand if _beats(c, table[-1], state["trump"], RANKS)] + ["take"]
    ranks = {c[0] for c in table}
    return [c for c in hand if c[0] in ranks] + ["pass"]


def _finish_attack(state):
    attacker = state["attacker"]
    defender = 1 - attacker
    hands, stock = state["hands"], state["stock"]
    if state["taking"]:
        hands[defender].extend(state["table"])
    else:
        state["attacker"] = defender
    # Replenish in attack order. The upcard is always drawn last.
    for player in (attacker, defender):
        while stock and len(hands[player]) < 6:
            hands[player].append(stock.pop(0))
    state.update(table=[], taking=False, covered=0, turn=state["attacker"],
                 limit=min(6, len(hands[1 - state["attacker"]])))
    if not all(hands):
        winner = None if not any(hands) else (1 if hands[0] else 0)
        state.update(done=True, winner=winner)


def _durak_play(state, player, play):
    if play == "pass":
        _finish_attack(state)
        return
    if play == "take":
        state["taking"] = True
    else:
        state["hands"][player].remove(play)
        state["table"].append(play)
    if player == state["attacker"] and not state["taking"]:
        state["turn"] = 1 - player
        return
    state["turn"] = state["attacker"]
    # Finish automatically only when publicly forced. Checking for a matching
    # rank here would disclose information about the attacker's private hand.
    if not state["taking"]:
        state["covered"] += 1
    attacks = len(state["table"]) - state["covered"]
    if attacks >= state["limit"] or not state["hands"][state["attacker"]]:
        _finish_attack(state)


def _deberts_choices(state):
    hand = state["hands"][state["turn"]]
    if not state["table"]:
        return list(hand)
    lead, trump = state["table"][0], state["trump"]
    follow = [c for c in hand if c[1] == lead[1]]
    trumps = [c for c in hand if c[1] == trump]
    if lead[1] == trump:
        higher = [c for c in trumps if _beats(c, lead, trump, list(TRUMP))]
        if higher:
            return higher
    return follow or trumps or list(hand)


def _deberts_play(state, player, play):
    state["hands"][player].remove(play)
    if not state["table"]:
        state.update(turn=1 - player, table=[play])
        return
    lead, trump = state["table"][0], state["trump"]
    winner = player if _beats(play, lead, trump, list(TRUMP if lead[1] == trump else PLAIN)) else 1 - player
    cards = [lead, play]
    points = sum((TRUMP if card[1] == trump else PLAIN)[card[0]] for card in cards)
    if not any(state["hands"]):
        points += 10
        state["done"] = True
    scores = state["score"]
    scores[winner] += points
    state.update(turn=winner, table=[], last=cards, last_points=points)
    if state["done"]:
        state["winner"] = None if scores[0] == scores[1] else scores.index(max(scores))


def _legal(game, state, player):
    if state["done"] or player != state["turn"]:
        return []
    return _durak_choices(state) if game == "durak" else _deberts_choices(state)


def move(game, state, player, data):
    play = data.get("play")
    if not isinstance(play, str) or not (play in ("take", "pass") or
                                         len(play) == 2 and play[0] in RANKS and play[1] in SUITS):
        raise ValueError
    if play not in _legal(game, state, player):
        raise LookupError
    if game == "durak":
        _durak_play(state, player, play)
    else:
        _deberts_play(state, player, play)


def view(game, state, player):
    trump = state["trump"]

    def order(card):
        ranks = RANKS if game == "durak" else list(TRUMP if card[1] == trump else PLAIN)
        return card[1] == trump, SUITS.index(card[1]), ranks.index(card[0])

    public = dict(hand=sorted(state["hands"][player], key=order),
                  count=len(state["hands"][1 - player]), legal=_legal(game, state, player),
                  table=state["table"][:], turn=state["turn"], trump=trump)
    if state["done"]:
        public["winner"] = state["winner"]
    if game == "durak":
        stock = state["stock"]
        public.update(stock=len(stock), up=stock[-1] if stock else None, attacker=state["attacker"],
                      taking=state["taking"], covered=state["covered"])
    else:
        public.update(score=state["score"][:], last=state["last"][:], points=state.get("last_points", 0))
    return public
