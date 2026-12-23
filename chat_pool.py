"""Seven-ball pool. One server-simulated shot and one compact shared replay."""
import math

WIDTH, LENGTH, RADIUS = 240, 420, 8
POCKET = 14
HZ, MAX_STEPS = 144, 576
DRAG = 157 / HZ
BOUNCE, CONTACT = .82, .965
HOME = (WIDTH // 2, 315)
GOAL = 4


def new(game):
    if game != "pool":
        raise ValueError
    # Keep a hair of daylight between balls so the first contact is stable.
    balls = [list(HOME), [120, 124], [111.9, 110], [128.1, 110],
             [103.8, 96], [120, 96], [136.2, 96], [120, 79.8]]
    return dict(balls=balls, scores=[0, 0], turn=1, done=False,
                winner=None, last=None)


def view(game, state, player):
    # All geometry is public to the two participants.
    return state


def _respot(balls):
    for y in (315, 336, 294, 357, 273):
        for offset in (0, -21, 21, -42, 42, -63, 63):
            x = HOME[0] + offset
            if all(not p or (x-p[0])**2 + (y-p[1])**2 > (2*RADIUS+.2)**2
                   for p in balls[1:]):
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


def _simulate(balls, angle, power):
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
            if dx*dx + dy*dy <= POCKET**2:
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
    balls, potted, frames = _simulate(state["balls"], angle, power)
    scratch = 0 in potted
    colors = [i for i in potted if i]
    beneficiary = 1-player if scratch else player
    state["scores"][beneficiary] += len(colors)
    state["balls"] = balls
    state["last"] = dict(player=player, angle=angle, power=power,
                         scratch=scratch, potted=colors, frames=frames)
    state["turn"] = player if colors and not scratch else 1-player
    if state["scores"][beneficiary] >= GOAL:
        state.update(done=True, winner=beneficiary)
