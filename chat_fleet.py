"""Two private, automatically deployed fleets. A hit grants another shot."""
import secrets


SIZE = 6
HULLS = (3, 2, 2, 1)


def _around(ship):
    return {row * SIZE + col for cell in ship
            for row in range(max(0, cell // SIZE - 1), min(SIZE, cell // SIZE + 2))
            for col in range(max(0, cell % SIZE - 1), min(SIZE, cell % SIZE + 2))}


def _place(index=0, blocked=frozenset()):
    """Try legal placements in random order. Ships cannot touch, even diagonally."""
    if index == len(HULLS):
        return []
    length = HULLS[index]
    choices = []
    for row in range(SIZE):
        for col in range(SIZE):
            start = row * SIZE + col
            if col + length <= SIZE:
                choices.append(list(range(start, start + length)))
            if length > 1 and row + length <= SIZE:
                choices.append([start + n * SIZE for n in range(length)])
    secrets.SystemRandom().shuffle(choices)
    for ship in choices:
        if blocked.isdisjoint(ship):
            rest = _place(index + 1, blocked | _around(ship))
            if rest is not None:
                return [ship, *rest]
    return None


def new(game):
    return dict(fleets=[_place(), _place()], shots=[[], []], turn=1, last=None, done=False)


def _grid(state, owner, reveal):
    """Only spent shots and the perimeter around sunk ships are public."""
    fired = set(state["shots"][1 - owner])
    grid = ["-"] * (SIZE * SIZE)
    for cell in fired:
        grid[cell] = "o"
    remaining = len(HULLS)
    for ship in state["fleets"][owner]:
        sunk = fired.issuperset(ship)
        if sunk:
            remaining -= 1
            for cell in _around(ship) - fired:
                grid[cell] = "."
        for cell in ship:
            if cell in fired:
                grid[cell] = "x" if sunk else "h"
            elif reveal:
                grid[cell] = "s"
    return "".join(grid), remaining


def move(game, state, player, data):
    cell = data.get("cell")
    if type(cell) is not int or not 0 <= cell < SIZE * SIZE:
        raise ValueError
    enemy = 1 - player
    if state["done"] or state["turn"] != player or _grid(state, enemy, False)[0][cell] != "-":
        raise LookupError
    state["shots"][player].append(cell)
    state["last"] = [player, cell]
    grid, remaining = _grid(state, enemy, False)
    if grid[cell] == "o":
        state["turn"] = enemy
    state["done"] = remaining == 0


def view(game, state, player):
    mine, own_left = _grid(state, player, True)
    target, enemy_left = _grid(state, 1 - player, False)
    return dict(mine=mine, target=target, ownLeft=own_left, enemyLeft=enemy_left,
                last=state["last"], turn=not state["done"] and state["turn"] == player,
                winner=state["turn"] if state["done"] else None)
