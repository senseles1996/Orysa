"""Private, inline game messages. No player receives the other player's hidden state."""
from datetime import datetime, timezone
import json
import secrets
import time

import chat_adventures
import chat_cards
import chat_fleet
import chat_sketch
import chat_sky
import chat_penalty
import chat_pool
import chat_rally
import chat_resolve
import chat_tower

SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_boards (
    message_id INTEGER PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
    low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    game TEXT NOT NULL,
    data TEXT NOT NULL,
    photo_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
    revision INTEGER NOT NULL DEFAULT 0,
    expires INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed','complete','expired')),
    CHECK(low_id < high_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_board_active ON chat_boards(low_id, high_id, game)
    WHERE status='active';
CREATE INDEX IF NOT EXISTS idx_board_photo ON chat_boards(photo_id) WHERE photo_id IS NOT NULL;
"""
TTL = 86400
NAMES = {"sketch": "Домалюй", "puzzle": "Пазл", "fleet": "Морський бій", "durak": "Дурень", "deberts": "Деберц",
         "race": "Мініперегони", "detective": "Детектив", "pool": "Більярд", "hockey": "Аерохокей",
         "tennis": "Настільний теніс", "tower": "Вежа маяка", "penalty": "Пенальті", "sky": "Хмарна варта"}
# The solo practice engine uses NAMES. Decisions always require a real peer.
PAIR_NAMES = {**NAMES, **chat_resolve.NAMES}
RULES = {**dict.fromkeys(chat_resolve.NAMES, chat_resolve),
         "sketch": chat_sketch, "fleet": chat_fleet, "durak": chat_cards, "deberts": chat_cards,
         "race": chat_adventures, "detective": chat_adventures, "pool": chat_pool, "hockey": chat_rally,
         "tennis": chat_rally, "tower": chat_tower, "penalty": chat_penalty, "sky": chat_sky}


def _number(value, start=1, stop=2**63):
    if type(value) is not int or not start <= value < stop:
        raise ValueError
    return value


def _puzzle(conn, uid, pid, floor, options, *, solo=False):
    image = options.get("image", "journey")
    if image not in ("journey", "loft", "moon", "photo") and not (solo and image == "local"):
        raise ValueError
    size = _number(options.get("size", 3))
    wide = options.get("wide", False)
    if size not in (3, 4, 30, 40, 50) or type(wide) is not bool:
        raise ValueError
    if image == "local" and set(options) - {"image", "size", "wide"}:
        raise ValueError
    photo = None
    if image == "photo":
        photo = _number(options.get("photo"))
        # Reference only an existing, accessible picture sent by the initiator.
        if not conn.execute("""SELECT 1 FROM messages m WHERE m.id=? AND m.id>?
                AND sender_id=? AND recipient_id=? AND attach_name IS NOT NULL AND attach_kind='image'
                AND NOT EXISTS(SELECT 1 FROM dm_hides WHERE user_id=? AND message_id=m.id)""",
                (photo, floor, uid, pid, uid)).fetchone():
            raise LookupError
    # Existing 3 and 4 are side lengths. The new sizes denote piece counts.
    tiles = list(range(size if size >= 30 else size * size))
    rng = secrets.SystemRandom()
    while any(i == v for i, v in enumerate(tiles)):
        rng.shuffle(tiles)
    state = {"tiles": tiles, "image": image, "size": size, "scores": [0, 0]}
    if size >= 30:
        state.update(cols=size//5 if wide else 5, rows=5 if wide else size//5)
    return state, photo


def _swap(state, player, data):
    tiles = state["tiles"]
    a, b = (_number(data.get(key), 0, len(tiles)) for key in ("a", "b"))
    if "expect" in data and len(tiles) >= 30:
        expected = data["expect"]
        if not isinstance(expected, list) or len(expected) != 2:
            raise ValueError
        if [_number(piece, 0, len(tiles)) for piece in expected] != [tiles[a], tiles[b]]:
            raise LookupError
    if a == b or tiles[a] == a or tiles[b] == b:
        raise LookupError
    tiles[a], tiles[b] = tiles[b], tiles[a]
    state["scores"][player] += (tiles[a] == a) + (tiles[b] == b)
    state["last"] = [a, b]
    state["done"] = sum(state["scores"]) == len(tiles)


def live_card():
    return dict(live=True, scores=[0, 0], limit=5, winner=None, done=False)


def _describe(row, uid, now):
    game, status = row["game"], row["status"]
    me = int(uid != row["sender_id"])
    if status == "active" and now >= row["expires"]:
        status = "expired"
    board = None
    if status in ("active", "complete"):
        state = json.loads(row["data"])
        if state.get("live"):
            board = state
        elif game == "puzzle":
            board = state
            if state["image"] == "photo":
                if row["visible_photo"]:
                    board["photo"] = row["visible_photo"]
                else:
                    board["image"] = "journey"
        else:
            board = RULES[game].view(game, state, me)
    return dict(id=row["message_id"], game=game, revision=row["revision"], status=status,
                me=me, board=board, remaining=max(0, row["expires"] - now))


# Recheck image visibility for the viewer independently of the game invitation.
_SELECT = """SELECT g.*, m.sender_id, CASE WHEN g.photo_id>? AND NOT EXISTS (
        SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=g.photo_id)
        THEN g.photo_id END AS visible_photo
    FROM chat_boards g JOIN messages m ON m.id=g.message_id
    WHERE g.low_id=? AND g.high_id=? AND g.message_id>?
      AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=g.message_id)"""


def cards(conn, uid, pid, ids, floor):
    if not ids:
        return []
    query = _SELECT + " AND g.message_id IN (" + ",".join("?" * len(ids)) + ")"
    now = int(time.time())
    return [_describe(row, uid, now) for row in conn.execute(
        query, (floor, uid, *sorted((uid, pid)), floor, uid, *ids))]


def close_pair(conn, uid, pid):
    conn.execute("""UPDATE chat_boards SET status='closed', revision=revision+1
                    WHERE low_id=? AND high_id=? AND status='active'""", sorted((uid, pid)))


def change(conn, uid, pid, floor, data):
    """The caller checks contact/lock/CSRF and holds BEGIN IMMEDIATE."""
    action, now = data.get("action"), int(time.time())
    if uid == pid or action not in ("invite", "open", "close", "move"):
        raise ValueError
    pair = sorted((uid, pid))
    created = False
    if action == "invite":
        game, options = data.get("game"), data.get("options", {})
        if not isinstance(game, str) or game not in PAIR_NAMES or not isinstance(options, dict):
            raise ValueError
        existing = conn.execute("""SELECT message_id,expires FROM chat_boards
            WHERE low_id=? AND high_id=? AND game=? AND status='active'""", (*pair, game)).fetchone()
        if existing and existing["expires"] > now and existing["message_id"] > floor:
            mid = existing["message_id"]
        else:
            if existing:
                conn.execute("UPDATE chat_boards SET status='expired' WHERE message_id=?", (existing["message_id"],))
            state, photo = (_puzzle(conn, uid, pid, floor, options) if game == "puzzle"
                            else (chat_pool.new(game, options.get("mode", "quick")), None) if game == "pool"
                            else (RULES[game].new(game), None))
            if game in ("tennis", "hockey") and options.get("live") is True:
                state = live_card()
            elif game == "tower" and options.get("quick") is True:
                state = chat_tower.dual()
            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            mid = conn.execute("INSERT INTO messages(sender_id, recipient_id, body, created_at) VALUES(?,?,?,?)",
                               (uid, pid, PAIR_NAMES[game] + " · Гра в чаті", stamp)).lastrowid
            conn.execute("""INSERT INTO chat_boards(message_id,low_id,high_id,game,data,photo_id,expires)
                            VALUES(?,?,?,?,?,?,?)""", (mid, *pair, game, json.dumps(state), photo, now + TTL))
            created = True
    else:
        mid = _number(data.get("id"))
    row = conn.execute(_SELECT + " AND g.message_id=?", (floor, uid, *pair, floor, uid, mid)).fetchone()
    if not row:
        raise LookupError
    if action in ("open", "invite"):
        return {**_describe(row, uid, now), "created": created}
    revision = _number(data.get("revision"), 0)
    if row["status"] != "active" or row["expires"] <= now:
        raise LookupError
    game, state, status = row["game"], json.loads(row["data"]), "closed"
    player = int(uid != row["sender_id"])
    # Two private choices in the same round may cross on the wire.
    simultaneous = (game in ("race", "detective", "penalty", "sky", *chat_resolve.NAMES) and action == "move" and
                    revision + 1 == row["revision"] and state["picks"][player] is None and
                    state["picks"][1-player] is not None)
    if (game == "puzzle" and action == "move" and len(state["tiles"]) >= 30
            and revision + 1 == row["revision"]):
        # Concurrent drags commute only on disjoint slots. _swap also verifies
        # the identity of both pieces before applying a crossed request.
        drag = data.get("move")
        simultaneous = (isinstance(drag, dict) and "expect" in drag and
                        all(drag.get(key) not in state["last"] for key in ("a", "b")))
    if game == "tower" and "lanes" in state and action == "move":
        # Drops on independent towers can cross. The lane index is checked in move().
        simultaneous = revision < row["revision"]
    if row["revision"] != revision and not simultaneous:
        raise LookupError
    if action == "move":
        move = data.get("move")
        if not isinstance(move, dict) or state.get("live"):
            raise ValueError
        if game == "puzzle":
            _swap(state, player, move)
        else:
            RULES[game].move(game, state, player, move)
        status = "complete" if state.get("done") else "active"
    conn.execute("""UPDATE chat_boards SET data=?,status=?,revision=revision+1,expires=?
                    WHERE message_id=?""", (json.dumps(state), status, now + TTL, mid))
    return cards(conn, uid, pid, [mid], floor)[0]
