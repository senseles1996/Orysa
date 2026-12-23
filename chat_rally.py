"""Short, asynchronous air-hockey and table-tennis rallies.

The client supplies a direction, a stroke and a meter reading, never a
trajectory, a score or a clock. The two players can take turns offline.
"""
from copy import deepcopy

_LIMIT = 3
_PRESSURE = 5
_GAMES = ('hockey', 'tennis')


def _check(game, player):
    if game not in _GAMES or type(player) is not int or player not in (0, 1):
        raise ValueError


def new(game):
    _check(game, 1)
    return dict(turn=1, scores=[0, 0], winner=None, done=False, last=None,
                at=0, contact=50, window=27, pressure=[0, 0], rally=0)


def _trajectory(game, shot):
    """Coordinates in the hitter's frame. X spans ±100 and +Z faces them.

    Each sample is [time in thousandths, X, Z, height above surface].
    Keep the exact contact with a side rail or a bounce in the samples.
    """
    start, end, spin = shot['start'], shot['end'], shot['spin']
    point = shot['result'] != 'return'
    if game == 'hockey':
        # Unfold the chosen side wall. Puck centres contact it one radius
        # inside the lip. Stop at the defender, unless the puck gets past.
        wall = spin * 92
        far = 2 * wall - end if spin else end
        finish = -184 if point else -136
        ratio = (136 - finish) / 320
        path = [[0, start, 136, 0]]
        if spin:
            bounce = (wall - start) / (far - start)
            path.append([round(bounce * 1000 / ratio), wall, round(136 - 320 * bounce), 0])
        x = start + (far - start) * ratio
        path.append([1000, round(2 * wall - x if spin else x), finish, 0])
        return path

    # A serve lands on each half. A return clears the net, lands once
    # and rises to the other racket. Spin bends the ball across the table.
    last = 28 if point else 24
    path = []
    for step in range(last + 1):
        t = step / 24
        if t >= .75:
            u = (t - .75) * 2
            y = 88 * u * (1 - u)
        elif shot['serve']:
            u = (t - .25) * 2
            y = 22 * (1 - (4 * t)**2) if t < .25 else 128 * u * (1 - u)
        else:
            u = t / .75
            y = (1 - u) * (22 + 92 * u)
        x = start + (end - start) * t + 56 * spin * t * (1 - t)
        path.append([round(step * 1000 / last), round(x), 168 - 14 * step, round(y)])
    return path


def view(game, state, player):
    _check(game, player)
    result = deepcopy(state)
    result['limit'] = _LIMIT
    result['target'] = _PRESSURE
    if result['last']:
        result['last']['path'] = _trajectory(game, result['last'])
    return result


def move(game, state, player, data):
    _check(game, player)
    if state['done'] or state['turn'] != player:
        raise LookupError
    if not isinstance(data, dict) or set(data) != {'aim', 'power', 'spin'}:
        raise ValueError
    aim, power, spin = data['aim'], data['power'], data['spin']
    if (any(type(v) is not int for v in (aim, power, spin))
            or not (-100 <= aim <= 100 and 0 <= power <= 100 and -1 <= spin <= 1)):
        raise ValueError

    other = 1 - player
    margin = state['window'] - 3 * abs(spin) - abs(aim) // 25
    error = abs(state['contact'] - power)
    serve = state['rally'] == 0
    scorer = None
    if not serve and error > margin:
        # The last shot keeps moving past the missed paddle.
        state['last']['result'] = 'miss'
        scorer = other
    else:
        # The opening serve always starts the rally. A precise angled
        # shot builds pressure faster but has a smaller timing window.
        angled = spin != 0 or abs(aim) >= 75
        gain = 1 + int(error * 3 <= margin) + int(error <= margin and angled)
        state['pressure'][player] += gain
        end = round(aim * (28 if game == 'hockey' else 77) / 100)
        shot = dict(by=player, start=state['at'], end=end, spin=spin, serve=serve,
                    gain=gain, result='return')
        state['last'] = shot
        state['rally'] += 1
        if state['pressure'][player] >= _PRESSURE:
            shot['result'] = 'finish'
            scorer = player
        else:
            # The receiver sees the table rotated 180 degrees.
            state['at'] = -_trajectory(game, shot)[-1][1]
            state['turn'] = other
            state['contact'] = 50 + max(-24, min(24, state['at'] // 4 + spin * 9))
            state['window'] = max(15, 29 - state['rally'] - 2 * gain - abs(spin))
    if scorer is not None:
        state['scores'][scorer] += 1
        state.update(turn=1 - scorer, at=0, contact=50, window=27, rally=0, pressure=[0, 0])
        if state['scores'][scorer] == _LIMIT:
            state.update(done=True, winner=scorer)
