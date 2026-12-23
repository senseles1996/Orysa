"""Simultaneous, sealed penalty kicks. Coordinates in metres, goal line at z=0."""
from math import hypot

_RADIUS = .11
_HALF = 3.66
_BAR = 2.44
_DISTANCE = 11
_GRAVITY = 9.81


def new(game):
    if game != "penalty":
        raise ValueError
    return dict(shot=0, shooter=0, picks=[None, None], scores=[0, 0],
                last=None, history=[], done=False, winner=None)


def _check(game, player):
    if game != "penalty" or type(player) is not int or player not in (0, 1):
        raise ValueError


def view(game, state, player):
    _check(game, player)
    return dict(pick=state["picks"][player], **{
        key: state[key] for key in ("shot", "shooter", "scores", "last", "history", "done", "winner")
    })


def _kick(aim, dive):
    # Place the ball at the selected height at medium power. At higher
    # speeds gravity acts for less time and the shot travels wider.
    power = aim["power"] / 100
    speed = 17 + 17 * power
    dx = (aim["x"] - 50) * .070
    dy = aim["y"] * .0219
    vx = dx * (1 + .28 * (power - .5)) * speed / _DISTANCE
    vy = (dy + .5 * _GRAVITY * (_DISTANCE / 25.5)**2) * speed / _DISTANCE
    duration = _DISTANCE / speed

    def ball(t):
        return (vx * t, max(_RADIUS, _RADIUS + vy*t - .5*_GRAVITY*t*t))

    # Meet the shot just in front of the line. A faster shot reduces both
    # time to stretch and the margin for error. The dive is committed.
    contact = (_DISTANCE - .45) / speed
    x, y = ball(contact)
    gx, gy = (dive["x"] - 50) * .068, .24 + dive["y"] * .020
    reach = min(1, (1.89 + 3.88 * contact) / max(.01, hypot(gx, gy - 1.10)))
    gx, gy = gx * reach, 1.10 + (gy - 1.10) * reach
    glove = hypot(x - gx, y - gy) <= 1.01 - .41 * power
    body = hypot((x - .70 * gx) / .47, (y - .79 * gy) / .72) <= 1

    end_x, end_y = ball(duration)
    if glove or body:
        result, duration = "save", contact
    elif abs(end_x) + _RADIUS < _HALF and end_y + _RADIUS < _BAR:
        result = "goal"
    elif (abs(end_x) <= _HALF + .12 + _RADIUS and end_y <= _BAR + .12 + _RADIUS):
        result = "post"
    else:
        result = "miss"
    # A compact, deterministic 3-D replay for both clients, independent of frame rate.
    return dict(result=result, velocity=[round(v, 5) for v in (vx, vy, -speed)],
                seconds=round(duration, 6), keeper=[round(gx, 4), round(gy, 4)])


def move(game, state, player, data):
    _check(game, player)
    if state["done"] or state["picks"][player] is not None:
        raise LookupError
    shooter = state["shooter"]
    keys = {"x", "y", "power"} if player == shooter else {"x", "y"}
    if (not isinstance(data, dict) or data.keys() != keys or
            any(type(n) is not int or not 0 <= n <= 100 for n in data.values())):
        raise ValueError
    picks = state["picks"]
    picks[player] = data.copy()
    if None in picks:
        return

    last = _kick(picks[shooter], picks[1 - shooter])
    last["shooter"] = shooter
    goal = last["result"] == "goal"
    scores = state["scores"]
    scores[shooter] += int(goal)
    n = state["shot"] + 1
    state.update(picks=[None, None], last=last, shot=n, shooter=1 - shooter,
                 history=(state["history"] + [goal])[-10:])
    # First five each (including early wins), then equal numbers of kicks.
    remaining = (5 - (n + 1) // 2, 5 - n // 2)
    if n <= 10 or not n % 2:
        for side in (0, 1):
            if scores[side] > scores[1 - side] + max(0, remaining[1 - side]):
                state.update(done=True, winner=side)
                break
