"""Authoritative 120 Hz table sports. No clock, I/O or client-supplied impulses.

The positive Z end belongs to player 0. Players send targets in *their own*
camera view, with X from -1 to 1 and Z from 0 (forward) to 1 (back).
All distances including collision radii use the 3D court's world units.
"""
from math import cos, hypot, isfinite, sin, sqrt

HZ = 120
_DT = 1 / HZ
_WIDTH, _END = 3., 5.4
_PUCK, _BAT = .237, .515
_BALL, _GRAVITY = .147, 24.
# Left/right extent, near/far edges and maximum paddle speed.
_BOUNDS = {'tennis': (2.74, 3.55, 5.21, 16.), 'hockey': (2.475, .54, 4.86, 18.)}
# Ticks between decisions and maximum bat speed. Skill changes only the
# opponent's own inputs. Even the fastest bot stays below both player caps.
_BOTS = {'rookie': (22, 4.0), 'club': (12, 6.15), 'master': (7, 8.3)}
_BANK_LEAD = {'rookie': .15, 'club': .32, 'master': .48}


def _clamp(value, low, high):
    return max(low, min(high, value))


def _sign(player):
    return 1 - 2 * player


def _event(s, kind, who=None):
    b = s['ball']
    s['event'] = dict(tick=s['tick'], kind=kind, by=who, x=round(b['x'], 3),
                      z=round(b['z'], 3), y=round(b['y'], 3))


def new(game, *, level='club', long_set=False):
    if game not in ('hockey', 'tennis'):
        raise ValueError('unknown live sport')
    if not isinstance(level, str) or level not in _BOTS:
        raise ValueError('unknown opponent level')
    if type(long_set) is not bool or (long_set and game != 'tennis'):
        raise ValueError('invalid set format')
    state = dict(game=game, tick=0, carry=0., scores=[0, 0], done=False,
                 level=level, limit=11 if long_set else 5,
                 winner=None, serve=0, event=None, ai=None,
                 players=[dict(x=0., z=4.56*i, vx=0., vz=0.) for i in (1, -1)])
    _ready(state)
    return state


def _ready(s):
    s.update(countdown=1.2, launch=True, rally=0, slow=0, landed=False,
             first_bounce=False, hitter=s['serve'], ai=None, topspin=0.)
    s['ball'] = dict(x=0., z=0., y=.176, vx=0., vz=0., vy=0., spin=0., angle=0.)
    if s['game'] == 'tennis':
        _toss(s)


def _toss(s):
    p = s['players'][s['serve']]
    side = _sign(s['serve'])
    # Hold the ball clear of the blade, then drop it to the striking height.
    lift = min(1., s['countdown']/.21)
    launch_z = _clamp(side*p['z']-.26, 4.08, 4.64)
    z = launch_z + (side*p['z']-.43-launch_z)*lift
    s['ball'].update(x=p['x']*.92, z=side*z, y=1.04+.89*lift)


def _point(s, player):
    _event(s, 'goal', player)
    s['scores'][player] += 1
    long_set = s['game'] == 'tennis' and s['limit'] == 11
    lead = s['scores'][player] - s['scores'][1-player]
    if s['scores'][player] >= s['limit'] and lead >= (2 if long_set else 1):
        s.update(done=True, winner=player, countdown=0.)
        return
    if s['game'] == 'hockey':
        s['serve'] = 1-player
    else:
        # After ten pairs of serves (10–10), player zero serves once.
        # At every subsequent tie, the same player serves again.
        total = sum(s['scores'])
        s['serve'] = total % 2 if long_set and total >= 20 else (total // 2) % 2
    _ready(s)


def _start(s):
    ball, server = s['ball'], s['serve']
    side = _sign(server)
    index = sum(s['scores'])
    s['launch'] = False
    if s['game'] == 'hockey':
        ball.update(vx=1.46*cos(index*2.35+.16), vz=5.45*side)
    else:
        # A serve starts downwards and must bounce on both halves.
        _toss(s)
        p = s['players'][server]
        target = 1.08*cos(index*2.19+.16) - .32*p['x']
        speed = 8.38
        duration = (abs(ball['z'])+4.5)/speed
        twist = _clamp(.41*p['vx'], -4., 4.)
        ball.update(vz=-side*speed, vx=(target-ball['x'])/duration-.5*twist*duration,
                    vy=(_BALL-ball['y'])/.15 + .075*_GRAVITY, spin=twist)
        s['first_bounce'] = True
    _event(s, 'strike', server)


def _read_bank(x, vx, vz, spin, lead):
    """Estimate one side-rail bounce in the opponent's local frame.

    Reuse the same collision law on an isolated puck. Free flight here is
    linear, so the player can still wrong-foot the bot with spin or two rails.
    """
    rail = (_WIDTH-_PUCK) * (1 if vx > 0 else -1)
    if not vx or abs(x + lead*vx) <= _WIDTH-_PUCK:
        return x + lead*vx, vx, vz
    t = (rail-x)/vx
    b = dict(x=rail, y=.176, z=0., vx=vx, vz=vz, spin=spin)
    _impact(dict(ball=b, tick=0), -1. if vx > 0 else 1., 0.)
    remaining = _clamp((lead-t)*vz/max(.65, b['vz']), 0., .48)
    return rail + remaining*b['vx'], b['vx'], b['vz']


def _ai_target(s, player):
    """A fallible opponent: limited reaction rate, imperfect lead and reach."""
    if s['ai'] and s['tick'] < s['ai'][0]:
        return s['ai'][1:]
    side = _sign(player)
    x, z = s['ball']['x']*side, s['ball']['z']*side
    vx, vz = s['ball']['vx']*side, s['ball']['vz']*side
    phase = s['tick']*.022 + sum(s['scores'])*1.36
    level = s.get('level', 'club')
    guard = s['players'][1-player]['x']*side
    if s['game'] == 'tennis':
        if level == 'master' and s['launch'] and s['serve'] == player:
            # Alternate wings within a service pair. Sweep on the toss so
            # the usual serve calculation picks up the actual bat speed.
            wing = 1 if sum(s['scores']) % 2 else -1
            aim, depth = (1.27 if s['countdown'] > .1 else -.36)*wing, .6
        elif vz > 0 and level == 'rookie':
            # A new player follows the ball late and misses lateral spin.
            aim = x + vx*_clamp((4.3-z)/vz, 0., .17) + .61*sin(phase)
            depth = .55
        elif vz > 0 and level == 'master':
            # Read sidespin and aim away from the opponent with a small
            # off-centre contact. Step in just before contact for topspin.
            lead = _clamp((4.02-z)/vz, 0., .49)
            intercept = x + vx*lead + .5*side*s['ball']['spin']*lead*lead
            # Reserve space for the final lateral stroke. Aiming for the
            # sideline before the brush gives away the return down the line.
            lane = -.64 if guard >= 0 else .64
            offset = _clamp((lane+.52*intercept)/3.70, -.45, .45)
            aim = intercept - offset + .08*sin(phase)
            depth = .59 if z < 3.12 else .16
            if abs(intercept) > 2.32:
                # Step up and block a wide ball before it leaves the table.
                depth = .01
                aim = intercept - .19*offset
            elif z >= 3.28 and abs(intercept) < 1.8:
                aim += .31 if lane > 0 else -.31
        elif vz > 0:
            lead = _clamp((4.25-z)/vz, 0., .38)
            aim = x + vx*lead + .5*side*s['ball']['spin']*lead*lead + .39*sin(phase)
            depth = .63 if z < 2.8 else .38
        else:
            aim, depth = .45*cos(phase*.48), .72
    elif vz > .65:
        # Guard a little in front of goal, react late to a bank shot.
        # Aim where the FRONT of the bat intercepts the puck. A fast
        # diagonal shot can otherwise move past the edge of the striker.
        lane_z = .54+4.32*.66
        lead = _clamp((lane_z-_BAT-_PUCK-z)/vz, 0., _BANK_LEAD[level])
        intercept, dx, dz = x+lead*vx, vx, vz
        if level == 'master':
            intercept, dx, dz = _read_bank(x, vx, vz, s['ball']['spin'], lead)
        # Bisect the incoming and desired directions at the striking face.
        # Keep a bounded positioning error, larger at full puck speed.
        lane = -.68 if guard >= 0 else .68
        incoming = dx/hypot(dx, dz)
        outgoing = (lane-intercept)/hypot(lane-intercept, z+lead*vz+_END)
        offset = _clamp((incoming-outgoing)*.5, -.42, .42)*(_BAT+_PUCK)
        error = (.10+.01*min(16., hypot(vx, vz)))*sin(phase)
        if level == 'rookie':
            error *= 2.0
            offset *= .4
        elif level == 'master':
            error *= .52
        aim = _clamp(intercept+offset, -1.85, 1.85) + error
        depth = .81 if z < .45 else .66
        # Commit to a through stroke on a slow return. Keep defending
        # against fast bank shots instead of chasing them up the table.
        attack = 5.5 if level == 'rookie' else 8.
        if vz < attack and z+vz*.16 > lane_z-_BAT-_PUCK and z < lane_z:
            depth = .39
    elif z > .1 and vz > -2.2:
        aim, depth = x + .22*sin(phase), (z-.7)/4.32
    else:
        aim, depth = x*.23, .79
    target = [_clamp(aim/_BOUNDS[s['game']][0], -1., 1.), _clamp(depth, 0., 1.)]
    s['ai'] = [s['tick']+_BOTS[level][0], *target]
    return target


def _move(s, i, target, bot):
    p = s['players'][i]
    if target is None:
        p.update(vx=0., vz=0.)
        return (0., 0.)
    width, front, back, speed = _BOUNDS[s['game']]
    if bot:
        speed = _BOTS[s.get('level', 'club')][1]
    dx = _sign(i)*target[0]*width - p['x']
    dz = _sign(i)*(front+target[1]*(back-front)) - p['z']
    # Displacement per simulation step is bounded even if a client teleports
    # its pointer mid-shot or delivers a batch of targets after a stall.
    scale = min(1., speed*_DT/max(1.e-9, hypot(dx, dz)))
    # Targets arrive less often than simulation ticks. Preserve a short,
    # bounded swing through contact, including the ticks between samples.
    # Reversing direction immediately cancels the previous stroke.
    def swing(delta, old):
        velocity = delta*scale*HZ
        if velocity*old < 0 or abs(velocity) >= abs(old):
            return velocity
        carry = old*.68 + velocity*.32
        return carry if abs(carry) > .05 else 0.

    vx, vz = swing(dx, p['vx']), swing(dz, p['vz'])
    limit = min(1., speed/max(1.e-9, hypot(vx, vz)))
    p.update(x=p['x']+dx*scale, z=p['z']+dz*scale, vx=vx*limit, vz=vz*limit)
    return (dx*scale, dz*scale)


def _impact(s, nx, nz, vx=0., vz=0., who=None):
    """Resolve a puck in the contact's moving frame, including surface slip."""
    b = s['ball']
    normal = (b['vx']-vx)*nx+(b['vz']-vz)*nz
    if normal >= 0:
        return
    slip = (b['vz']-vz)*nx-(b['vx']-vx)*nz-b['spin']*_PUCK
    impulse = -normal*(1.92 if who is None else 1.86)
    # Tangential friction cannot exceed a fraction of the normal impulse.
    # A feather-light graze must not brake a fast puck like a full hit.
    friction = min(1.55, .19*impulse)
    drag = _clamp(slip*.117, -friction, friction)
    b['vx'] += impulse*nx + drag*nz
    b['vz'] += impulse*nz - drag*nx
    b['spin'] = _clamp(b['spin']+drag*2/_PUCK, -34., 34.)
    speed = hypot(b['vx'], b['vz'])
    if speed > 17.2:
        b['vx'] *= 17.2/speed
        b['vz'] *= 17.2/speed
    if who is not None:
        s['rally'] += 1
        if normal < -.52:
            _event(s, 'strike', who)
    elif normal < -1.2:
        _event(s, 'bump')


def _bank(s, axis, sign, limit):
    """Spend the rest of the tick on the reflected path, including side slip."""
    b = s["ball"]
    speed = b["v"+axis]*sign
    # A squeeze can start inside the cushion. Rewind at most one tick.
    back = min(_DT, (b[axis]*sign-limit)/speed) if speed > 0 else 0.
    tangent = "z" if axis == "x" else "x"
    b[axis] = sign*limit
    b[tangent] -= b["v"+tangent]*back
    _impact(s, -sign if axis == "x" else 0., -sign if axis == "z" else 0.)
    b["x"] += b["vx"]*back
    b["z"] += b["vz"]*back


def _post_contact(s, side, start):
    """Find the first crossing of the expanded round post, including grazes."""
    b = s['ball']
    px = 1.225 if b['x'] >= 0 else -1.225
    pz = 5.43*side
    r = _PUCK+.14
    x, z = start[0]-px, start[1]-pz
    dx, dz = b['x']-start[0], b['z']-start[1]
    norm2 = dx*dx+dz*dz
    towards = -(x*dx+z*dz)
    outside = x*x+z*z-r*r
    if outside > 0:
        if towards <= 0:
            return
        det = towards*towards-norm2*outside
        if det <= 0:
            return
        # Smaller quadratic root in a form stable near a grazing contact.
        u = outside/(towards+sqrt(det))
        if u > 1:
            return
        x += dx*u
        z += dz*u
        # The outer flank of the post is partly hidden behind the end rail.
        # Let the flat bank handle a puck that reached that rail first.
        if x*px > 0 and (pz+z)*side > _END-_PUCK:
            return
    elif (x+dx)**2+(z+dz)**2 >= r*r and towards <= 0:
        return
    dist = hypot(x, z)
    nx, nz = (x/dist, z/dist) if dist else (0., -side)
    b['x'], b['z'] = px+nx*r, pz+nz*r
    _impact(s, nx, nz)


def _hockey(s, travel=((0., 0.), (0., 0.))):
    b = s['ball']
    # Rolling drag is small. A slight curve survives a glancing blow.
    spin = b['spin']*.006*_DT
    b['vx'], b['vz'] = (.9991*b['vx'] - spin*b['vz'], .9991*b['vz'] + spin*b['vx'])
    b['spin'] *= .988
    start = b['x'], b['z']
    b['x'] += b['vx']*_DT
    b['z'] += b['vz']*_DT
    for i, p in enumerate(s['players']):
        x, z = b['x']-p['x'], b['z']-p['z']
        radius = _BAT+_PUCK
        # Swept circle contact. The bat can travel farther than the puck
        # in a single tick. Its actual displacement differs from swing speed.
        dx = b['vx']*_DT-travel[i][0]
        dz = b['vz']*_DT-travel[i][1]
        if abs(x)>radius+abs(dx) or abs(z)>radius+abs(dz):
            continue
        dot = x*dx+z*dz
        distance2 = dx*dx+dz*dz
        gap = radius*radius-x*x-z*z
        disc = dot*dot+gap*distance2
        back = (dot+sqrt(disc))/distance2 if distance2 and disc >= 0 else -1.
        if 0. <= back <= 1.:
            # Rewind to the incoming contact, even if a glancing swipe
            # has already separated both discs by the end of this tick.
            nx, nz = (x-dx*back)/radius, (z-dz*back)/radius
            b['x'] -= b['vx']*_DT*back
            b['z'] -= b['vz']*_DT*back
        elif gap > 0:
            # Initial overlap after a squeeze against the rail.
            back = 0.
            dist = hypot(x,z)
            nx, nz = (x/dist, z/dist) if dist else (0., -_sign(i))
        else:
            continue
        _impact(s, nx, nz, p['vx'], p['vz'], i)
        b['x'] += b['vx']*_DT*back
        b['z'] += b['vz']*_DT*back
        # A speed-limited puck cannot always outrun a full-speed striker.
        penetration = radius-(b['x']-p['x'])*nx-(b['z']-p['z'])*nz
        if penetration > 0:
            b['x'] += penetration*nx
            b['z'] += penetration*nz
    # Two banks in one tick must be resolved in time order. Near a corner
    # the end rail can be first, changing the side-rail approach angle.
    if abs(b['x']) > _WIDTH-_PUCK and abs(b['z']) > _END-_PUCK:
        dx, dz = b['x']-start[0], b['z']-start[1]
        if ((abs(b['z'])-_END+_PUCK)*abs(dx) >
                (abs(b['x'])-_WIDTH+_PUCK)*abs(dz)):
            _bank(s, 'z', 1 if b['z'] > 0 else -1, _END-_PUCK)
    if abs(b['x']) > _WIDTH-_PUCK:
        sign = 1 if b['x'] > 0 else -1
        _bank(s, 'x', sign, _WIDTH-_PUCK)
    # The posts protrude beyond the flat rail. Test their full front arc.
    if abs(b['z']) > 5.43-(_PUCK+.14):
        sign = 1 if b['z'] > 0 else -1
        _post_contact(s, sign, start)
        if abs(b['x']) >= 1.12 and abs(b['z']) > _END-_PUCK:
            _bank(s, 'z', sign, _END-_PUCK)
        elif abs(b['z']) > 5.56:
            _point(s, int(sign > 0))
            return
    # A tangential squeeze or nearly stopped puck must not deadlock a match.
    s['slow'] = s['slow']+1 if abs(b['vz']) < .63 or hypot(b['vx'],b['vz']) < 1.35 else 0
    if s['slow'] >= 2*HZ:
        b['vz'] = -3.9 if b['z'] > 0 else 3.9
        b['vx'] += .8*cos(s['tick'])
        s['slow'] = 0


def _return_ball(s, i, contact):
    b, p = s['ball'], s['players'][i]
    side = _sign(i)
    # Relative forward motion controls pace. A lateral cut both turns the
    # shot and curves it in flight. Contact near the rim increases the risk.
    drive = _clamp(-side*p['vz'], -5., 11.)
    # Brushing forward gives a low, kicking rebound. A retreating blade
    # checks the ball. Keep this separate from the lateral cut.
    topspin = drive/(11. if drive > 0 else 5.)
    # A passive block retains some incoming pace and lateral slip. An
    # off-centre hit loses energy to the blade instead of gaining free speed.
    edge = min(1., (contact/(.59+_BALL))**2)
    carry = .125*(_clamp(abs(b['vz']), 6., 13.)-9.)
    speed = _clamp(8.72 + .12*s['rally'] + .32*drive + carry - .65*edge, 7.6, 12.8)
    depth = 2.05 + .055*drive
    duration = (abs(b['z']) + depth)/speed
    twist = _clamp(p['vx']*.65 + contact*4. + .16*b['spin'], -9., 9.)
    impact_x = b['x']-contact
    target = -.52*impact_x + contact*3.18 + .17*p['vx'] + .045*_clamp(b['vx'], -6., 6.)
    # Aim at the far baseline, with the first bounce at the chosen depth.
    flight = (abs(b['z'])+4.6)/speed
    b.update(vx=(target-b['x'])/flight-.5*twist*flight, vz=-side*speed, spin=twist,
             vy=(_BALL-b['y'])/duration+.5*_GRAVITY*duration)
    s.update(landed=False, hitter=i, rally=s['rally']+1, topspin=topspin)
    _event(s, 'strike', i)


def _flight(b, dt):
    b['x'] += (b['vx']+.5*b['spin']*dt)*dt
    b['vx'] += b['spin']*dt
    b['z'] += b['vz']*dt
    b['y'] += (b['vy']-.5*_GRAVITY*dt)*dt
    b['vy'] -= _GRAVITY*dt


def _blade_entry(b, player, side, travel, window=1.):
    """Earliest blade contact within one step (as a fraction back from now).

    Intersect the depth window with the swept disc on the vertical plane.
    Deviation from the chord under gravity is below 0.00021 court units.
    Only the paddle displacement, not its swing carry, moves the rim.
    """
    along = (player['z']-b['z'])*side
    depth = (b['vz']*_DT-travel[1])*side
    lo, hi = 0., window
    if abs(depth) < 1.e-10:
        if not -.12 <= along <= .255:
            return None
    else:
        a, z = (-.12-along)/depth, (.255-along)/depth
        lo, hi = max(0., min(a,z)), min(window, max(a,z))
        if lo > hi:
            return None
    x, y = b['x']-player['x'], b['y']-.87
    dx = travel[0] - (b['vx']-.5*b['spin']*_DT)*_DT
    dy = -(b['vy']+.5*_GRAVITY*_DT)*_DT
    length = dx*dx+dy*dy
    radius = .59+_BALL
    if length < 1.e-15:
        return hi if x*x+y*y < radius*radius else None
    dot = x*dx+y*dy
    disc = dot*dot + length*(radius*radius-x*x-y*y)
    if disc <= 0:
        return None
    entry = min(hi, (-dot+sqrt(disc))/length)
    return entry if entry >= max(lo, (-dot-sqrt(disc))/length) else None


def _receive(s, other, travel, window=1.):
    """Resolve the first legal hit, including a short post-bounce window."""
    b, p = s['ball'], s['players'][other]
    back = _blade_entry(b, p, _sign(other), travel, window)
    if back is None:
        return False
    dt = back*_DT
    # A low scoop after a second bounce or a rescue after going out cannot
    # steal a point. Test the physical contact before rewinding the state.
    if (b['y']-dt*(b['vy']+.5*_GRAVITY*dt) < _BALL-1e-9
            or abs(b['x']-dt*(b['vx']-.5*b['spin']*dt)) > _WIDTH+_BALL
            or abs(b['z']-dt*b['vz']) > _END+_BALL):
        return False
    _flight(b, -dt)
    _return_ball(s, other, b['x']-(p['x']-back*travel[0]))
    _flight(b, dt)
    return True


def _tennis(s, travel=((0., 0.), (0., 0.))):
    b = s['ball']
    landed = s['landed']
    old_z = b['z']
    _flight(b, _DT)
    hitter = s['hitter']
    other = 1-hitter
    # Evaluate the parabola at the net, not at the end of the tick.
    since_net = b['z']/b['vz'] if b['vz'] else 0.
    net_height = b['y'] - since_net*(b['vy']+.5*_GRAVITY*since_net)
    if old_z*b['z'] <= 0 and net_height <= .64+_BALL:
        _flight(b, -since_net)
        _point(s, other)
        return
    # A return can precede the second bounce or the ball leaving the court
    # in the same tick. Judge the order by physical time, not by frame end.
    if landed and _receive(s, other, travel[other]):
        return
    if abs(b['x']) > _WIDTH+_BALL or abs(b['z']) > _END+_BALL:
        _point(s, hitter if s['landed'] else other)
        return
    if b['y'] <= _BALL and b['vy'] < 0:
        # Solve for the instant of contact. An edge shot can land in and
        # leave the table again before the end of the same simulation tick.
        depth = _BALL-b['y']
        hit_speed = sqrt(max(0., b['vy']**2-2*_GRAVITY*depth))
        remaining = min(_DT, 2*depth/(hit_speed-b['vy']))
        _flight(b, -remaining)
        b['y'] = _BALL
        own = b['z']*_sign(hitter) >= 0
        if s['landed']:
            _point(s, hitter)
            return
        if own != s['first_bounce'] or abs(b['x']) > _WIDTH or abs(b['z']) > _END:
            _point(s, other)
            return
        s['landed'] = not own
        s['first_bounce'] = False
        spin = s.get('topspin', 0.)
        b['vy'] = min(7.25, -b['vy']*(.91 if own else .79-.065*spin))
        b['vx'] += b['spin']*.043
        b['spin'] *= .74
        b['vz'] *= .985 + .055*spin
        s['topspin'] = 0.
        _event(s, 'bump')
        _flight(b, remaining)
        if s['landed']:
            _receive(s, other, travel[other], remaining/_DT)


def _number(value):
    return type(value) in (int, float) and -1.e6 < value < 1.e6 and isfinite(value)


def step(state, seconds, targets, bot=None):
    """Advance in place using trusted elapsed seconds and two local targets.

    Pauses are handled by the session owner. Restoring countdown to 1.2 on
    resume holds the existing ball in place without resetting its velocity.
    """
    if (not _number(seconds) or seconds < 0 or not isinstance(targets, (tuple, list))
            or len(targets) != 2 or bot is not None and (type(bot) is not int or bot not in (0, 1))):
        raise ValueError('invalid live frame')
    for target in targets:
        if target is not None and (not isinstance(target, (tuple, list)) or len(target) != 2
                or not all(_number(v) for v in target)
                or not (-1 <= target[0] <= 1 and 0 <= target[1] <= 1)):
            raise ValueError('invalid paddle target')
    if state['done']:
        return
    accumulated = state['carry'] + min(seconds, 1.)*HZ
    count = int(accumulated+1.e-10)
    state['carry'] = max(0., accumulated-count)
    hockey = state['game']=='hockey'
    for _ in range(count):
        state['tick'] += 1
        travel = []
        for i in (0,1):
            travel.append(_move(state, i, _ai_target(state, i) if bot == i else targets[i], bot == i))
        if state['countdown'] > 0:
            state['countdown'] = max(0., round(state['countdown']*HZ-1)/HZ)
            if state['launch'] and not hockey:
                _toss(state)
            continue
        if state['launch']:
            _start(state)
        b = state['ball']
        b['angle'] = (b['angle'] + _DT*b['spin']) % 6.28318530718
        if hockey:
            _hockey(state, travel)
        else:
            _tennis(state, travel)
        if state['done']:
            break


def view(state):
    """Small detached snapshot for either camera. The transport owns identity."""
    snapshot = {key: state[key] for key in ('game','tick','winner','done','limit','serve','rally')}
    snapshot['level'] = state.get('level', 'club')
    snapshot['scores'] = state['scores'][:]
    snapshot['countdown'] = round(state['countdown'],3)
    snapshot['event'] = dict(state['event']) if state['event'] else None
    snapshot['ball'] = {key: round(value, 4) for key,value in state['ball'].items()}
    snapshot['players'] = [{k:round(v,4) for k,v in p.items()} for p in state['players']]
    return snapshot
