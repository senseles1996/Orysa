"""Sky Patrol. Two simultaneous launches against a shared, erodible heightfield."""
import math
import secrets

RNG = secrets.SystemRandom()
WIDTH, CELL, RATE = 800, 4, 100
GRAVITY, ROUNDS = 350, 12
# Charge speed, blast radius, peak damage, impulse, excavation depth.
CHARGES = ((580, 83, 64, 110, 92), (505, 108, 39, 257, 42), (620, 74, 76, 142, 67))


def _ground(field, x):
    return field[min(200, max(0, round(x/CELL)))] if 0 <= x <= WIDTH else 540


def new(game):
    # Generate in pairs so wind and aim are the only asymmetric variables.
    world = RNG.randrange(3)
    offset = RNG.uniform(0, math.tau)
    field = []
    for i in range(101):
        x = i*CELL
        y = 315 + 32*math.cos(.020*x+offset) + 14*math.sin(.047*x+offset)
        if world == 1:
            y += 63*math.sin(.014*x+.3)
        if world == 2:
            y -= 90*math.exp(-((x-202)/53)**2)
        if (world != 1 and x >= 356) or (world == 1 and 230 <= x <= 258) or x < 20:
            y = 520
        field.append(round(y))
    field += field[-2::-1]
    pilots = []
    for x in (74, 175, 303, 726, 625, 497):
        ground = _ground(field, x)
        for i in range(round(x/CELL)-4, round(x/CELL)+5):
            field[i] = ground
        pilots.append([x, ground-14, 100])
    return dict(field=field, pilots=pilots, world=world, wind=RNG.randint(-42, 42),
                water=460, round=0, scores=[300, 300], done=False, winner=None,
                picks=[None, None], last=None)


def _flight(state, shot):
    pilot, charge, angle, power = shot
    top = CHARGES[charge][0]
    x, y, _ = state["pilots"][pilot]
    y -= 12
    speed = top*(.22+.78*power/100)
    angle = math.radians(angle)
    vx, vy = math.cos(angle)*speed, -math.sin(angle)*speed
    path, skipped = [[x, y]], False
    for step in range(1, 401):
        vx += state["wind"]/RATE
        vy += GRAVITY/RATE
        x, y = x+vx/RATE, y+vy/RATE
        hit = any(i != pilot and hp and (x-u)**2+(y-v)**2 < 17**2
                  for i, (u, v, hp) in enumerate(state["pilots"]))
        surface = _ground(state["field"], x)
        if x < 0 or x > WIDTH or y >= state["water"]:
            impact = False
        elif y >= surface-4 and not hit and not skipped and charge == 2 and vy > 0:
            vx *= .82
            vy = -max(83, vy*.66)
            y = surface-6
            skipped = True
            # Keep the exact bounce in the sparse replay, even between samples.
            if step % 5:
                path.append([round(x), round(y)])
            impact = None
        elif y >= surface-4 or hit:
            impact = True
        else:
            impact = None
        if step % 5 == 0 or impact is not None:
            path.append([round(x), round(y)])
        if impact is not None:
            break
    return dict(path=path, impact=bool(impact), kind=charge, pilot=pilot, skip=skipped)


def _resolve(state):
    flights = [_flight(state, shot) for shot in state["picks"]]
    # Both arcs see exactly the same cover. Combine impulses before settling
    # anyone, so the order of HTTP requests cannot confer an advantage.
    field, pilots = state["field"], state["pilots"]
    state["last"] = dict(field=field[:], pilots=[p[:] for p in pilots], water=state["water"],
                         flights=flights, wind=state["wind"])
    impulses = [[0., 0.] for _ in pilots]
    for flight in flights:
        if not flight["impact"]:
            continue
        x, y = flight["path"][-1]
        _, radius, damage, push, depth = CHARGES[flight["kind"]]
        for i, level in enumerate(field):
            d = abs(i*CELL-x)
            if d < radius:
                floor = y+depth*math.sqrt(1-(d/radius)**2)
                field[i] = max(level, min(520, round(floor)))
        for i, p in enumerate(pilots):
            dx, dy = p[0]-x, p[1]-y
            scale = max(0., 1-math.hypot(dx, dy)/radius)
            if not scale or not p[2]:
                continue
            p[2] = max(0, p[2]-round(damage*scale))
            side = (1 if flight["pilot"] < 3 else -1) if abs(dx) < 5 else math.copysign(1, dx)
            impulses[i][0] += push*side*scale
            impulses[i][1] -= (105+push*.42)*scale

    state["round"] += 1
    state["water"] = 460-max(0, state["round"]-5)*22
    falls = []
    for i, p in enumerate(pilots):
        x, y, hp = p
        vx, vy = impulses[i]
        path = [[x, y]]
        if hp:
            for frame in range(100):
                vy += 600/50
                x, y = x+vx/50, y+vy/50
                floor = _ground(field, x)-14
                lost = y+5 >= state["water"] or x < 0 or x > WIDTH
                if lost:
                    hp = 0
                elif y >= floor:
                    y = floor
                    hp = max(0, hp-max(0, round((vy-325)/6)))
                if lost or y >= floor:
                    break
                if frame % 4 == 3:
                    path.append([round(x), round(y)])
            p[:] = [round(x), round(y), hp]
            path.append(p[:2])
        falls.append(path)
    state["last"]["falls"] = falls
    scores = [sum(p[2] for p in team) for team in (pilots[:3], pilots[3:])]
    state.update(scores=scores, picks=[None, None], wind=RNG.randint(-48, 48))
    if 0 in scores or state["round"] >= ROUNDS:
        state.update(done=True, winner=None if scores[0] == scores[1] else int(scores[1] > scores[0]))


def bot(state):
    """Estimate a ballistic arc from the public map without reading the human's aim."""
    units = state["pilots"]
    source = RNG.choice([i for i in range(3, 6) if units[i][2]])
    x, y, _ = units[source]
    tx, ty, _ = RNG.choice([p for p in units[:3] if p[2]])
    charge = RNG.choice([0, 0, 1])
    duration = RNG.uniform(1.3, 2.08)
    vx = (tx-x)/duration - state["wind"]*duration/2
    vy = (y-12-ty)/duration + GRAVITY*duration/2
    power = (math.hypot(vx, vy)/CHARGES[charge][0]-.22)/.0078
    angle = math.degrees(math.atan2(vy, vx))
    return dict(pilot=source, charge=charge, angle=round(angle)+RNG.randint(-3, 3),
                power=max(1, min(100, round(power)+RNG.randint(-4, 4))))


def move(game, state, player, data):
    if state["done"] or state["picks"][player] is not None:
        raise LookupError
    if set(data) != {"pilot", "charge", "angle", "power"} or any(type(v) is not int for v in data.values()):
        raise ValueError
    pilot, charge, angle, power = (data[k] for k in ("pilot", "charge", "angle", "power"))
    if not (3*player <= pilot < 3*player+3 and 0 <= charge < 3 and -45 <= angle <= 225 and 1 <= power <= 100):
        raise ValueError
    if not state["pilots"][pilot][2]:
        raise LookupError
    state["picks"][player] = [pilot, charge, angle, power]
    if all(state["picks"]):
        _resolve(state)


def view(game, state, player):
    return {**{key: value for key, value in state.items() if key != "picks"},
            "pick": state["picks"][player]}
