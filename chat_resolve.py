"""Two-person decisions in a message. The server alone draws the outcome."""
import secrets


NAMES = {"coin": "Монетка", "matches": "Сірники", "rps": "Камінь, ножиці, папір"}


def new(game):
    if game not in NAMES:
        raise ValueError
    state = {"picks": [None, None]}
    if game == "matches":
        # Place the longer match before either person chooses a side.
        state["long"] = secrets.randbelow(2)
    return state


def move(game, state, player, data):
    pick = data.get("pick")
    if (set(data) != {"pick"} or type(pick) is not int
            or not 0 <= pick < (3 if game == "rps" else 2)):
        raise ValueError
    picks = state["picks"]
    if picks[player] is not None or (game != "rps" and picks[1-player] == pick):
        raise LookupError
    picks[player] = pick
    if None in picks:
        return
    if game == "rps":
        # Rock, paper, scissors, in cyclic order.
        winner = {0: None, 1: 0, 2: 1}[(picks[0] - picks[1]) % 3]
    else:
        if game == "coin":
            state["face"] = secrets.randbelow(2)
        winner = picks.index(state["face" if game == "coin" else "long"])
    state.update(done=True, winner=winner)


def view(game, state, me):
    # Never serialize hidden lengths or the other player's hand before reveal.
    if state.get("done"):
        return dict(state)
    result = {"pick": state["picks"][me]}
    if game != "rps":
        result["taken"] = state["picks"][1-me]
    return result
