"""A shared drawing, one stroke per turn, bounded for message polling."""

def new(game):
    return {"lines": [], "turn": None}


def view(game, state, player):
    return state


def move(game, state, player, data):
    points = data.get("points")
    if state["turn"] not in (None, player) or state.get("done"):
        raise ValueError
    if not isinstance(points, list) or not 2 <= len(points) <= 128 or len(points) % 2:
        raise ValueError
    if any(type(n) is not int or not 0 <= n <= 255 for n in points):
        raise ValueError
    state["lines"].append([player, points])
    state["turn"] = 1 - player
    state["done"] = len(state["lines"]) >= 24
