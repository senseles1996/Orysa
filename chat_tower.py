"""Beacon House. Alternating crane releases build a shared lightweight tower.

Every module has unit mass and a square support footprint. Test the centre of
mass of each overhang against the contact patch under it, from top to bottom.
"""
import math
import secrets

SIDE = 2.4
FALL = math.sqrt(2 * 1.52 / 9.81)
ROUNDS = 12


def new(game):
    return dict(turn=1, scores=[0, 0], seed=secrets.randbelow(4096), levels=[],
                count=0, done=False, winner=None, last=None)


def dual():
    lanes = [new("tower"), new("tower")]
    for i, lane in enumerate(lanes):
        lane.update(seed=lanes[0]["seed"], turn=i, quick=True)
    return dict(lanes=lanes, done=False, scores=[0, 0], winner=None)


def view(game, state, player):
    if "lanes" not in state:
        return state
    return dict(state["lanes"][player], parallel=True, scores=state["scores"],
                other=state["lanes"][1-player]["count"], winner=state["winner"])


def support(levels):
    """Return the first unsupported floor index, plus the tightest safety margin."""
    momentum = [0., 0.]
    margin = SIDE / 2
    for i in reversed(range(len(levels))):
        floor = levels[i]
        below = levels[i-1] if i else (0., 0.)
        for axis in (0, 1):
            momentum[axis] += floor[axis]
            center = momentum[axis] / (len(levels) - i)
            lo = max(floor[axis], below[axis]) - SIDE / 2
            hi = min(floor[axis], below[axis]) + SIDE / 2
            margin = min(margin, center - lo, hi - center)
        if margin < .025:
            return i, margin
    return len(levels), margin


def move(game, state, player, data):
    if game != "tower" or type(player) is not int or player not in (0,1):
        raise ValueError
    if "lanes" in state:
        lane = state["lanes"][player]
        if not isinstance(data, dict) or type(data.get("index")) is not int:
            raise ValueError
        if lane["count"] != data["index"]:
            raise LookupError
        move(game, lane, player, data)
        lane["turn"] = player
        state["scores"][player] = lane["scores"][player]
        if all(row["done"] for row in state["lanes"]):
            a, b = state["scores"]
            state.update(done=True, winner=0 if a>b else 1 if b>a else None)
        return
    if state["done"] or state["turn"] != player:
        raise LookupError
    phase = data.get("phase") if isinstance(data, dict) else None
    if type(phase) is not int or not 0 <= phase < 4096:
        raise ValueError
    nudge = data.get("nudge", 0)
    if type(nudge) is not int or abs(nudge) > 100 or (nudge and not state.get("quick")):
        raise ValueError
    levels = state["levels"]
    axis = (state["count"] // 2 + state["seed"]) % 2
    base = levels[-1][:2] if levels else [0., 0.]
    a = math.tau * phase / 4096
    rate = (2.24 + .17 * (state["count"] // 2) if state.get("quick") else
            1.30 + .11 * (state["count"] // 2))
    # Guide wheels damp lateral momentum at release. The same drop equation
    # drives the crane and the replay on both phones.
    center = base[:]
    delta = 1.81 * (math.sin(a) + .09 * rate * math.cos(a) * FALL)
    delta += nudge*.007*FALL
    if abs(delta) < .085:
        delta = 0.
    center[axis] = round(center[axis] + delta, 4)
    levels.append([*center, player])
    safe, margin = support(levels)
    lost = levels[safe:]
    del levels[safe:]
    points = 0 if lost else 3 if not delta else 2 if abs(delta) <= .49 else 1
    state["scores"][player] += points
    state["last"] = dict(phase=phase, axis=axis, player=player, lost=lost,
                         points=points, margin=round(margin, 3))
    if nudge:
        state["last"]["nudge"] = nudge
    state["count"] += 1
    state["turn"] = 1 - player
    if state["count"] == ROUNDS:
        state["done"] = True
        a, b = state["scores"]
        state["winner"] = 0 if a > b else 1 if b > a else None
