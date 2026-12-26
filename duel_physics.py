"""Authoritative replay for the three two-player reefs in static/pet-bay.js.

Each input is [milliradians] or [milliradians, elapsed flight ticks, target x].
The replay accepts only controls. Score, remaining pearls, contacts and the
shell's position are derived on the server. Nothing here grants XP or coins.
"""
from math import cos, floor, sin, sqrt

_DT = 1 / 120
_LIMIT = 1200
_REEFS = {
    # Preserve object order. The jellyfish phase depends on the object index.
    0: (
        ((180, 132), (65, 240), (295, 240)),
        ((74, 95), (286, 95), (126, 184), (234, 184), (180, 252), (98, 318), (262, 318)),
        (),
    ),
    1: (
        ((103, 118), (257, 118), (180, 226), (75, 320)),
        ((47, 155), (180, 134), (313, 155), (118, 212), (242, 212), (160, 307), (280, 298)),
        ((67, 244, 0), (293, 244, 0)),
    ),
    4: (
        ((85, 115), (275, 115), (41, 229), (319, 229), (141, 310), (219, 310)),
        ((180, 104), (88, 191), (272, 191), (180, 250), (65, 319), (295, 319)),
        ((157, 177, 27), (225, 211, 22)),
    ),
}


def _precise(n):
    # Match JavaScript's rounding of trigonometric results, including ties.
    return floor(n * 1e6 + .5) / 1e6


def _validate(reef, shots):
    if type(reef) is not int or reef not in _REEFS or type(shots) is not list or len(shots) > 6:
        raise ValueError("Invalid duel")
    for shot in shots:
        if (type(shot) is not list or len(shot) not in (1, 3)
                or any(type(n) is not int for n in shot)
                or not -1320 <= shot[0] <= 1320):
            raise ValueError("Invalid launch")
        if len(shot) == 3 and not (10 <= shot[1] < _LIMIT and 0 <= shot[2] <= 360):
            raise ValueError("Invalid nudge")


def _flight(reef, shot, objects, removed, clock):
    angle = shot[0] / 1000
    nudge = shot[1] if len(shot) == 3 else None
    x, y = 180., 32.
    vx, vy = _precise(455 * sin(angle)), _precise(455 * cos(angle))
    banks = hits = score = 0
    springs = set()
    for tick in range(_LIMIT):
        if tick == nudge:
            direction = max(-1, min(1, (shot[2] - x) / 100))
            vx, vy = 320 * direction, -365 + 100 * abs(direction)
            nudge = None
        clock += 1
        time = clock * _DT
        vy += 585 * _DT
        x += vx * _DT
        y += vy * _DT
        if x < 9 or x > 351:
            x = 18 - x if x < 9 else 702 - x
            vx *= -.93
            banks += 1
        if y < 9:
            y, vy = 18 - y, abs(vy) * .8
        for index, (kind, distance, ox, oy, swing) in enumerate(objects):
            if index in removed or index in springs:
                continue
            if swing:
                ox = _precise(ox + swing * sin(time * 1.8 + index))
            dx, dy = x - ox, y - oy
            squared = dx * dx + dy * dy
            if squared > distance * distance:
                continue
            if kind == "pearl":
                removed.add(index)
                hits += 1
                score += 50 * hits + min(banks, 5) * 10
                continue
            d = sqrt(squared) or 1
            nx, ny = dx / d, dy / d
            x += nx * (distance - d + .04)
            y += ny * (distance - d + .04)
            speed = _precise(swing * 1.8 * cos(time * 1.8 + index)) if swing else 0
            approach = (vx - speed) * nx + vy * ny
            if approach >= 0:
                continue
            if kind == "spring":
                impulse = max(345 - approach, -approach * 2.03)
                springs.add(index)
            else:
                impulse = -approach * 1.77
                removed.add(index)
                score += 5
            vx += nx * impulse
            vy += ny * impulse
            limit = max(1, sqrt(vx * vx + vy * vy) / 720)
            vx /= limit
            vy /= limit
            banks += 1
        if y >= 405:
            break
    if nudge is not None:
        raise ValueError("Nudge after landing")
    shell = _precise(180 + 132 * sin(clock * _DT * (1.35 + reef * .11)))
    if abs(x - shell) <= 43:
        score += 30
    return score, hits, clock


def replay(reef, shots, *, breakdown=None):
    """Rebuild a valid prefix of a six-shot match, or raise ValueError."""
    _validate(reef, shots)
    targets, pins, springs = _REEFS[reef]
    # Collision distances include the moving ball's radius of 9.
    objects = ([("pearl", 25, x, y, 0) for x, y in targets]
               + [("pin", 22, x, y, 0) for x, y in pins]
               + [("spring", 28, x, y, swing) for x, y, swing in springs])
    removed = set()
    score = pearls = clock = 0
    for shot in shots:
        if pearls == len(targets):
            raise ValueError("Shot after clearing reef")
        gain, hits, clock = _flight(reef, shot, objects, removed, clock)
        if breakdown is not None:
            breakdown.append((gain, hits))
        score += gain
        pearls += hits
    if pearls == len(targets):
        score += (6 - len(shots)) * 50
    return dict(score=score, pearls=pearls, used=len(shots), done=pearls == len(targets) or len(shots) == 6)
