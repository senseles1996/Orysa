"""A private gravity game. Callers authorize the pair and serialize writes."""
from datetime import datetime, timezone
import time


SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_four (
    message_id INTEGER PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
    low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    first_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    moves TEXT NOT NULL DEFAULT '' CHECK(length(moves)<=42 AND moves NOT GLOB '*[^0-6]*'),
    expires INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed','complete','expired')),
    CHECK(low_id < high_id AND first_id IN (low_id,high_id))
);
CREATE INDEX IF NOT EXISTS idx_four_recent ON chat_four(low_id, high_id, message_id DESC);
CREATE UNIQUE INDEX IF NOT EXISTS idx_four_live ON chat_four(low_id, high_id) WHERE status='active';
"""
TTL = 86400
TITLE = "Чотири в ряд · Запрошення на гру"


def _line(moves):
    """Return indices of winning discs in top-to-bottom row order."""
    board = [0] * 42
    next_row = [5] * 7
    for index, col in enumerate(map(int, moves)):
        row = next_row[col]
        if row < 0:
            raise LookupError
        next_row[col] -= 1
        player = 1 + index % 2
        board[row * 7 + col] = player
    if len(moves) < 7:
        return []
    # Only a line through the final piece can have changed.
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        run = [row * 7 + col]
        for direction in (-1, 1):
            y, x = row + direction * dy, col + direction * dx
            while 0 <= y < 6 and 0 <= x < 7 and board[y * 7 + x] == player:
                run.append(y * 7 + x)
                y, x = y + direction * dy, x + direction * dx
        if len(run) >= 4:
            return sorted(run)
    return []


def _describe(row, uid, now):
    if row is None:
        return None
    moves, status = row["moves"], row["status"]
    first = row["first_id"] == uid
    my_turn = first == (len(moves) % 2 == 0)
    win, result = [], None
    if status == "active" and row["expires"] <= now:
        status = "expired"
    if status == "complete":
        win = _line(moves)
        result = ("lost" if my_turn else "won") if win else "draw"
    return dict(id=row["message_id"], status=status, moves=moves, first=first, now=now,
                expires=row["expires"], sent=uid == row["sender_id"], win=win, result=result,
                turn=status == "active" and my_turn, revision=len(moves) + (status != "active"))


_QUERY = """SELECT g.*, m.sender_id FROM chat_four g JOIN messages m ON m.id=g.message_id
    WHERE g.low_id=? AND g.high_id=? AND g.message_id>?"""
_VISIBLE = _QUERY + " AND NOT EXISTS (SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=m.id)"


def _mid(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError
    return value


def _find(conn, uid, pid, floor, mid):
    row = conn.execute(_VISIBLE + " AND g.message_id=?",
                       (*sorted((uid, pid)), floor, uid, _mid(mid))).fetchone()
    if not row:
        raise LookupError
    return row


def snapshot(conn, uid, pid, floor):
    row = conn.execute(_VISIBLE + " ORDER BY g.message_id DESC LIMIT 1",
                       (*sorted((uid, pid)), floor, uid)).fetchone()
    return _describe(row, uid, int(time.time()))


def cards(conn, uid, pid, ids, floor):
    if not ids:
        return []
    now = int(time.time())
    query = _VISIBLE + " AND g.message_id IN (" + ",".join("?" * len(ids)) + ")"
    return [_describe(row, uid, now) for row in conn.execute(query, (*sorted((uid, pid)), floor, uid, *ids))]


def close_pair(conn, uid, pid):
    conn.execute("UPDATE chat_four SET status='closed' WHERE low_id=? AND high_id=? AND status='active'",
                 sorted((uid, pid)))


def change(conn, uid, pid, floor, data):
    """Mutate in the caller's BEGIN IMMEDIATE transaction. The invite owns all moves."""
    if uid == pid:
        raise ValueError
    action = data.get("action")
    now = int(time.time())
    if action == "open" and "id" not in data:
        return snapshot(conn, uid, pid, floor)
    if action == "invite":
        first = pid
        if data.get("rematch") is not None:
            past = _find(conn, uid, pid, floor, data["rematch"])
            if past["status"] != "complete":
                raise LookupError
            first = uid if past["first_id"] == pid else pid
        pair = sorted((uid, pid))
        existing = conn.execute(_QUERY + " AND g.status='active'", (*pair, 0)).fetchone()
        if existing:
            if existing["expires"] > now and existing["message_id"] > floor:
                return _describe(_find(conn, uid, pid, floor, existing["message_id"]), uid, now)
            conn.execute("UPDATE chat_four SET status=? WHERE message_id=?",
                         ("expired" if existing["expires"] <= now else "closed", existing["message_id"]))
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        mid = conn.execute("INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",
                           (uid, pid, TITLE, created)).lastrowid
        conn.execute("INSERT INTO chat_four(message_id,low_id,high_id,first_id,expires) VALUES(?,?,?,?,?)",
                     (mid, *pair, first, now + TTL))
        return {**snapshot(conn, uid, pid, floor), "created": True}
    if action not in ("open", "move", "close"):
        raise ValueError
    row = _find(conn, uid, pid, floor, data.get("id"))
    state = _describe(row, uid, now)
    if action == "open":
        return state
    rev, moves = data.get("revision"), row["moves"]
    if type(rev) is not int or not 0 <= rev < 42:
        raise ValueError
    if action == "move":
        column = data.get("column")
        if type(column) is not int or not 0 <= column < 7:
            raise ValueError
        # Lost ACK: only an exact duplicate by the original player can succeed.
        if rev < len(moves) and state["first"] == (rev % 2 == 0) and moves[rev] == str(column):
            return state
    if rev != len(moves) or state["status"] != "active":
        raise LookupError
    if action == "close":
        close_pair(conn, uid, pid)
    else:
        if not state["turn"] or moves.count(str(column)) >= 6:
            raise LookupError
        moves += str(column)
        status = "complete" if _line(moves) or len(moves) == 42 else "active"
        conn.execute("UPDATE chat_four SET moves=?, expires=?, status=? WHERE message_id=?",
                     (moves, now + TTL, status, row["message_id"]))
    return _describe(_find(conn, uid, pid, floor, row["message_id"]), uid, now)
