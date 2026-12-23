"""Quick pool, club eight-ball and fixed-cue pyramid. One server-simulated shot and one compact shared replay."""
import math

WIDTH, LENGTH, RADIUS = 240, 420, 8
POCKET = 14
HZ, MAX_STEPS = 144, 576
DRAG = 157 / HZ
BOUNCE, CONTACT = .82, .965
HOME = (WIDTH // 2, 315)
GOAL = 4


def new(game, mode="quick"):
    if game != "pool" or mode not in ("quick", "eight", "nine", "pyramid"):
        raise ValueError
    # Keep a hair of daylight between balls so the first contact is stable.
    balls = [list(HOME), [120, 124], [111.9, 110], [128.1, 110],
             [103.8, 96], [120, 96], [136.2, 96], [120, 79.8]]
    if mode == "nine":
        rack = [1, 2, 3, 4, 9, 5, 6, 7, 8]
        balls = [list(HOME)] + [None]*9
        for row, width in enumerate((1, 2, 3, 2, 1)):
            for col in range(width):
                balls[rack.pop(0)] = [round(120+(col-(width-1)/2)*16.2, 2), 138-14*row]
    elif mode != "quick":
        # Black in the centre and opposite groups in the far corners.
        rack = [1, 9, 2, 10, 8, 3, 4, 11, 5, 12, 6, 13, 7, 14, 15]
        balls = [list(HOME)] + [None]*15
        for row in range(5):
            for col in range(row+1):
                balls[rack.pop(0)] = [round(120+(col-row/2)*16.2, 2), 138-14*row]
    return dict(mode=mode, balls=balls, scores=[0, 0], turn=1, done=False,
                winner=None, last=None)


def view(game, state, player):
    # All geometry is public to the two participants.
    return state


def _respot(balls, object_ball=False):
    for y in ((110, 89, 131, 68, 152) if object_ball else (315, 336, 294, 357, 273)):
        for offset in (0, -21, 21, -42, 42, -63, 63):
            x = HOME[0] + offset
            if all(not p or (x-p[0])**2 + (y-p[1])**2 > (2*RADIUS+.2)**2
                   for p in balls[0 if object_ball else 1:]):
                return [x, y]
    raise ValueError("No free spot")


def _contact(a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    square = dx*dx + dy*dy
    if square >= (2*RADIUS)**2:
        return False
    # Rewind to first contact within this tick. Using the overlapping
    # centres as the collision normal would skew angled cut shots.
    vx, vy = a[2]-b[2], a[3]-b[3]
    dot = vx*dx + vy*dy
    gap = (2*RADIUS)**2 - square
    rewind = gap / (math.sqrt(dot*dot + (vx*vx + vy*vy)*gap) + dot) if dot > 0 else 0.
    if 0 < rewind <= 1/HZ:
        nx, ny = (dx+vx*rewind)/(2*RADIUS), (dy+vy*rewind)/(2*RADIUS)
    else:
        # A rail or simultaneous contact can also push two balls together.
        rewind = 0.
        dist = math.sqrt(square)
        nx, ny = (dx/dist, dy/dist) if dist else (1., 0.)
        correction = (2*RADIUS-dist)*.5
        a[0] -= correction*nx
        a[1] -= correction*ny
        b[0] += correction*nx
        b[1] += correction*ny
    approach = vx*nx + vy*ny
    if approach <= 0:
        return False
    impulse = approach*(1+CONTACT)*.5
    for axis, normal in enumerate((nx, ny)):
        delta = impulse*normal
        a[axis+2] -= delta
        b[axis+2] += delta
        # Apply the new velocities over the rest of the tick.
        a[axis] -= delta*rewind
        b[axis] += delta*rewind
    return True


def _wall(p):
    reflected = False
    for axis, limit in ((0, WIDTH), (1, LENGTH)):
        if p[axis] < RADIUS:
            p[axis] = RADIUS
            if p[axis+2] < 0:
                p[axis+2] *= -BOUNCE
                reflected = True
        elif p[axis] > limit-RADIUS:
            p[axis] = limit-RADIUS
            if p[axis+2] > 0:
                p[axis+2] *= -BOUNCE
                reflected = True
    return reflected


def _simulate(balls, angle, power, pocket=POCKET, contacts=None):
    # The fastest ball moves less than one radius per step. No client
    # timestamps, coordinates, pocket counts or velocities are accepted.
    p = [list(xy)+[0., 0.] if xy else None for xy in balls]
    direction = math.radians(angle/10)
    speed = 45 + 5.75*power
    p[0][2:] = [speed*math.sin(direction), -speed*math.cos(direction)]
    potted, frames = [], []
    previous = [None]*len(p)

    def sample(step):
        # Sparse keyframes in tenths of a unit. Stationary balls cost nothing
        # after the first frame. A negative coordinate means a pocket.
        frame = [step]
        for i, ball in enumerate(p):
            xy = (round(ball[0]*10), round(ball[1]*10)) if ball else (-1, -1)
            if previous[i] != xy:
                frame.extend((i, *xy))
                previous[i] = xy
        if len(frame) > 1:
            frames.append(frame)

    sample(0)
    for step in range(1, MAX_STEPS+1):
        changed = False
        for i, ball in enumerate(p):
            if not ball or not (ball[2] or ball[3]):
                continue
            ball[0] += ball[2]/HZ
            ball[1] += ball[3]/HZ
            dx = min(ball[0], WIDTH-ball[0])
            dy = min(ball[1], abs(ball[1]-LENGTH/2), LENGTH-ball[1])
            if dx*dx + dy*dy <= pocket**2:
                p[i] = None
                potted.append(i)
                changed = True
                continue
            if _wall(ball):
                changed = True
        for i, a in enumerate(p):
            if not a:
                continue
            for j in range(i+1, len(p)):
                b = p[j]
                if b and _contact(a, b):
                    if i == 0 and contacts is not None and not contacts:
                        contacts.append(j)
                    changed = True
        moving = False
        for ball in p:
            if not ball:
                continue
            _wall(ball)
            v = math.hypot(ball[2], ball[3])
            if v <= DRAG:
                ball[2] = ball[3] = 0.
            else:
                ball[2] *= 1-DRAG/v
                ball[3] *= 1-DRAG/v
                moving = True
        if changed or step % 13 == 0 or not moving or step == MAX_STEPS:
            sample(step)
        if not moving:
            break
    final = [[round(a[0], 3), round(a[1], 3)] if a else None for a in p]
    if not final[0]:
        final[0] = _respot(final)
    return final, potted, frames


def move(game, state, player, data):
    if state["done"] or type(player) is not int or player != state["turn"]:
        raise LookupError
    if game != "pool" or not isinstance(data, dict) or set(data) != {"angle", "power"}:
        raise ValueError
    angle, power = data["angle"], data["power"]
    if type(angle) is not int or not 0 <= angle < 3600:
        raise ValueError
    if type(power) is not int or not 1 <= power <= 100:
        raise ValueError
    mode = state.get("mode", "quick")
    contacts = []
    target = next((i for i, p in enumerate(state["balls"]) if i and p), None)
    balls, potted, frames = _simulate(state["balls"], angle, power,
                                      12.5 if mode == "pyramid" else POCKET, contacts)
    scratch = 0 in potted
    colors = [i for i in potted if i]
    beneficiary = 1-player if scratch else player
    state["balls"] = balls
    state["last"] = dict(player=player, angle=angle, power=power,
                         scratch=scratch, potted=colors, frames=frames)
    if mode == "nine":
        foul = scratch or contacts != [target]
        state.setdefault("fouls", [0, 0])[player] += int(foul)
        state["last"].update(foul=foul, target=target, first=contacts[0] if contacts else None)
        state["turn"] = player if colors and not foul else 1-player
        if 9 in colors:
            if foul:
                balls[9] = _respot(balls, object_ball=True)
            else:
                state["scores"][player] = 1
                state.update(done=True, winner=player)
        return
    if mode == "eight":
        # Groups are fixed by seat. The black needs a separate, clean shot.
        cleared = state["scores"][player] == 7
        own = False
        for number in colors:
            if number == 8:
                continue
            group = int(number > 8)
            state["scores"][group] += 1
            own |= group == player
        if 8 in colors:
            winner = player if cleared and not scratch else 1-player
            state.update(done=True, winner=winner, turn=winner)
            state["scores"][winner] += 1
        else:
            state["turn"] = player if own and not scratch else 1-player
        return
    state["scores"][beneficiary] += len(colors)
    state["turn"] = player if colors and not scratch else 1-player
    if state["scores"][beneficiary] >= (8 if mode == "pyramid" else GOAL):
        state.update(done=True, winner=beneficiary)
