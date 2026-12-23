"""Temporary practice sessions. Never insert a message, notify a peer or store an image."""
import copy
import math
import secrets
import threading
import time
from typing import NamedTuple

import chat_boards as boards
import chat_cards
import chat_penalty
import chat_pool_drills

SPORTS = ("hockey", "tennis")
TTL = 1800
RNG = secrets.SystemRandom()


def _pool_cuts(balls, targets, cue, free):
    """Yield pocket lines for one striker, penalising blocked paths."""
    x, y = balls[cue]
    for i, ball in enumerate(balls):
        if not ball or i == cue or (targets is not None and i not in targets):
            continue
        u, v = ball
        for px in (0, 240):
            for py in (0, 210, 420):
                dist = max(1., math.hypot(px-u, py-v))
                nx, ny = (px-u)/dist, (py-v)/dist
                dx, dy = u-16*nx-x, v-16*ny-y
                length = max(1., math.hypot(dx, dy))
                alignment = (nx*dx + ny*dy)/length
                cost = length + dist + (1-alignment)*440
                for j, other in enumerate(balls):
                    if not other or j == i or j == cue:
                        continue
                    a, b = other[0]-x, other[1]-y
                    if 0 < a*dx+b*dy < length**2 and abs(a*dy-b*dx)/length < 16:
                        cost += 600
                    if free:
                        a, b = other[0]-u, other[1]-v
                        if 0 < a*nx+b*ny < dist and abs(a*ny-b*nx) < 16:
                            cost += 600
                yield cost, dx, dy, length+dist, cue


def _pool_shot(balls, targets=None, *, free=False):
    """Choose a visible cut toward one of six pockets, with a little inaccuracy."""
    if not free and all(balls):
        return dict(angle=RNG.randint(-12, 12) % 3600, power=89)
    cues = (i for i, ball in enumerate(balls) if ball) if free else (0,)
    _, dx, dy, dist, cue = min(cut for i in cues for cut in _pool_cuts(balls, targets, i, free))
    angle = math.degrees(math.atan2(dx, -dy))
    shot = dict(angle=round(10*angle+RNG.uniform(-11, 11)) % 3600,
                power=min(90, int(30+dist/11)))
    if free:
        shot["cue"] = cue
    return shot


def _bot(game, state):
    if game == "pool":
        targets = None
        if state.get("mode") == "nine":
            targets = {next(i for i, ball in enumerate(state["balls"]) if i and ball)}
        elif state.get("mode") == "eight":
            targets = {i for i in range(9, 16) if state["balls"][i]} or {8}
        free = state.get("mode") == "free" and state["last"] is not None
        return _pool_shot(state["balls"], targets, free=free)
    # Use the bot's public view only, including the same fog of war as a human.
    view = boards.RULES[game].view(game, state, 1)
    if game == "fleet":
        grid = view["target"]
        empty = [i for i, mark in enumerate(grid) if mark == "-"]
        near = [i for i in empty if any(mark == "h" and
                abs(i//6-j//6)+abs(i%6-j%6) == 1 for j, mark in enumerate(grid))]
        return dict(cell=RNG.choice(near or [i for i in empty if (i//6+i%6)%2 == 0] or empty))
    cards = [card for card in view["legal"] if len(card) == 2]
    if not cards:
        return dict(play=view["legal"][0])
    def worth(c):
        trump = c[1] == view["trump"]
        ranks = chat_cards.RANKS if game == "durak" else list(chat_cards.TRUMP if trump else chat_cards.PLAIN)
        return (trump, ranks.index(c[0]))
    if game == "deberts" and view["table"]:
        lead = view["table"][0]
        order = list(chat_cards.TRUMP if lead[1] == view["trump"] else chat_cards.PLAIN)
        winning = [c for c in cards if chat_cards._beats(c, lead, view["trump"], order)]
        cards = winning or cards
    return dict(play=min(cards, key=worth))


def _move(game, state, move):
    if game == "pool" and state.get("mode") == "drill":
        chat_pool_drills.move(state, move)
        return
    if game == "puzzle":
        boards._swap(state, 0, move)
        return
    if game in SPORTS:
        raise ValueError
    engine = boards.RULES[game]
    if game == "sky":
        engine.move(game, state, 1, engine.bot(state))
    if game in ("penalty", "race", "detective"):
        # Commit before the human choice is applied. In detective both clues
        # are available to the single player, who supplies the solution.
        pick = (chat_penalty.bot(state, 1) if game == "penalty" else
                {"pick": RNG.randrange(3)} if game == "race" else move)
        engine.move(game, state, 1, pick)
    engine.move(game, state, 0, move)
    if game in ("sketch", "tower"):
        state["turn"] = 0


class SoloSport(NamedTuple):
    """Server-selected rules carried by the authenticated practice ticket."""
    game: str
    level: str
    long_set: bool


class Practice:
    def __init__(self):
        self.lock = threading.Lock()
        self.items = {}

    def action(self, conn, uid, pid, floor, data):
        now = time.monotonic()
        action = data["action"]
        owner = (uid, pid)
        if action == "solo":
            game, opts = data.get("game"), data.get("options", {})
            if (not isinstance(game, str) or game not in boards.NAMES or
                    not isinstance(opts, dict)):
                raise ValueError
            if game == "puzzle":
                state, photo = boards._puzzle(conn, uid, pid, floor, opts, solo=True)
                if photo:
                    state["photo"] = photo
            elif game == "pool" and opts.get("mode") == "drill":
                if set(opts) != {"mode", "level"}:
                    raise ValueError
                state = chat_pool_drills.new(opts["level"])
            elif game in SPORTS:
                level = opts.get("level", "club")
                long_set = opts.get("longSet", False)
                if (set(opts) - {"live", "level", "longSet"} or opts.get("live", True) is not True
                        or level not in ("rookie", "club", "master") or type(long_set) is not bool
                        or (long_set and game != "tennis")):
                    raise ValueError
                state = dict(boards.live_card(), level=level, limit=11 if long_set else 5)
            else:
                state = (boards.chat_pool.new(game, opts.get("mode", "quick")) if game == "pool"
                         else boards.RULES[game].new(game))
                if game in ("fleet", "pool", "sketch", "tower"):
                    state["turn"] = 0
                if game == "tower":
                    state["quick"] = True
            mid, revision = -1-secrets.randbits(51), 0
            previous = None
        else:
            mid = boards._number(data.get("id"), -(2**52), 0)
            with self.lock:
                previous = self.items.get(mid)
            if not previous or previous[0] != owner or now-previous[1] >= TTL:
                raise LookupError
            _, _, revision, game, state = previous
            if action != "solo-open":
                if state.get("done") or boards._number(data.get("revision"), 0) != revision:
                    raise LookupError
                state = copy.deepcopy(state)
                if action == "solo-bot" and game in ("durak", "deberts", "fleet", "pool") and state["turn"] == 1:
                    boards.RULES[game].move(game, state, 1, _bot(game, state))
                elif action == "solo-move" and isinstance(data.get("move"), dict):
                    _move(game, state, data["move"])
                else:
                    raise ValueError
                revision += 1
        if game == "puzzle" and "photo" in state and action != "solo":
            photo = state["photo"]
            if not conn.execute("""SELECT 1 FROM messages m WHERE m.id=? AND m.id>? AND sender_id=?
                    AND recipient_id=? AND attach_kind='image' AND NOT EXISTS(
                    SELECT 1 FROM dm_hides WHERE user_id=? AND message_id=m.id)""",
                                (photo, floor, uid, pid, uid)).fetchone():
                raise LookupError
        with self.lock:
            if self.items.get(mid) is not previous:
                raise LookupError
            if not previous:
                self.items = {k: v for k, v in self.items.items() if now-v[1] < TTL}
                own = sorted((v[1], k) for k, v in self.items.items() if v[0][0] == uid)
                if len(own) >= 12:
                    del self.items[own[0][1]]
                if len(self.items) >= 512:
                    raise LookupError
            self.items[mid] = (owner, now, revision, game, state)
        board = state if game in SPORTS or game == "puzzle" else boards.RULES[game].view(game, state, 0)
        if game == "detective" and not state["done"]:
            board["extra"] = boards.RULES[game].view(game, state, 1)["clue"]
        return dict(solo=True, id=mid, revision=revision, game=game, me=0,
                    status="complete" if state.get("done") else "active",
                    bot=not state.get("done") and state.get("turn") == 1,
                    board=board, remaining=TTL)

    def sport(self, uid, pid, mid):
        with self.lock:
            item = self.items.get(mid)
            now = time.monotonic()
            if not item or item[0] != (uid, pid) or item[3] not in SPORTS or now-item[1] >= TTL:
                raise LookupError
            self.items[mid] = (item[0], now, *item[2:])
            return SoloSport(item[3], item[4]["level"], item[4]["limit"] == 11)
