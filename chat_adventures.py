"""Hidden simultaneous choices for two inline games. Only view() leaves the server."""
from random import SystemRandom


_rng = SystemRandom()
_LAPS = 6
_STEPS = 3


def _case_step(step):
    """Each binary clue fits two rows. Only their intersection identifies one."""
    rows = []
    labels = _rng.sample(range(6), 4)
    badges = _rng.sample(range(10, 100, 2), 4) if step == 0 else []
    for left, right in ((0, 0), (0, 1), (1, 0), (1, 1)):
        if step == 0:  # Courier, umbrella colour, even/odd badge.
            row = [labels.pop(), left, badges.pop() + right]
        elif step == 1:  # Building, wing, lower/upper floor.
            row = [labels.pop(), left, _rng.randint(1, 4) + 4 * right]
        else:  # First vs last digit, even/odd middle digit.
            a, c = sorted(_rng.sample(range(1, 10), 2), reverse=bool(left))
            row = [a, _rng.randrange(0, 10, 2) + right, c]
        rows.append(row)
    _rng.shuffle(rows)
    # Pick the answer *after* constructing the public list, independently.
    return dict(rows=rows, answer=_rng.randrange(4), first_clue=_rng.randrange(2))


def new(game):
    state = dict(picks=[None, None], last=None, done=False)
    if game == "race":
        # Two stretches favour each of the three manoeuvres.
        state.update(track=_rng.sample([0, 1, 2] * 2, _LAPS), scores=[0, 0], lap=0)
    elif game == "detective":
        state.update(case=_rng.randrange(3), trail=[], lives=3, **_case_step(0))
    else:
        raise ValueError
    return state


def _race(state, picks):
    favourite = state["track"][state["lap"]]
    gain = []
    for i, pick in enumerate(picks):
        beats_other = (pick - picks[1 - i]) % 3 == 1
        gain.append(2 + 2 * beats_other + (pick == favourite))
        state["scores"][i] += gain[i]
    state["last"] = dict(picks=picks, gain=gain)
    state["lap"] += 1
    state["done"] = state["lap"] == _LAPS


def _detective(state, picks):
    if picks == [state["answer"]] * 2:
        state["trail"].append(state["rows"][state["answer"]])
        state["last"] = None
        if len(state["trail"]) == _STEPS:
            state["done"] = True
        else:
            state.update(_case_step(len(state["trail"])))
    else:
        state["lives"] -= 1
        state["last"] = dict(picks=picks)
        state["done"] = not state["lives"]


def move(game, state, player, data):
    if game not in ("race", "detective") or type(player) is not int or player not in (0, 1):
        raise ValueError
    pick = data.get("pick") if isinstance(data, dict) else None
    if type(pick) is not int or not 0 <= pick < (3 if game == "race" else 4):
        raise ValueError
    picks = state["picks"]
    if state["done"] or picks[player] is not None:
        raise LookupError
    picks[player] = pick
    if None not in picks:
        (_race if game == "race" else _detective)(state, picks)
        state["picks"] = [None, None]


def view(game, state, player):
    result = dict(pick=state["picks"][player], last=state["last"])
    if game == "race":
        return dict(result, lap=state["lap"], track=state["track"], scores=state["scores"])
    if game != "detective":
        raise ValueError
    step = len(state["trail"])
    result.update(case=state["case"], trail=state["trail"], lives=state["lives"])
    if step < _STEPS:
        rows = state["rows"]
        a, b, c = rows[state["answer"]]
        clues = ((b, c % 2), (b, int(c > 4)), (int(a > c), b % 2))[step]
        kind = player ^ state["first_clue"]
        result.update(rows=rows, clue=[kind, clues[kind]])
        if state["done"]:  # Out of attempts, show the missed answer.
            result["answer"] = state["answer"]
    return result
