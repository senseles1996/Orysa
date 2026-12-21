"""Friendly, asynchronous Ricochet matches. One chat card owns both runs.

The caller checks DM access and serializes writes. Neither the accepted input
log nor a player's unfinished score is sent to their opponent.
"""
import json
import secrets

SCHEMA = """
CREATE TABLE IF NOT EXISTS pearl_duels (
    message_id INTEGER PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
    low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    inviter INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reef INTEGER NOT NULL CHECK(reef IN (0,1,4)),
    expires INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','complete','closed','expired')),
    revision INTEGER NOT NULL DEFAULT 0,
    low_run TEXT, high_run TEXT,
    CHECK(low_id < high_id AND inviter IN (low_id,high_id))
);
CREATE INDEX IF NOT EXISTS idx_duel_recent ON pearl_duels(low_id, high_id, message_id DESC);
CREATE UNIQUE INDEX IF NOT EXISTS idx_duel_live ON pearl_duels(low_id, high_id) WHERE status='active';
"""
LIFETIME = 86400
TITLE = "Перлинний рикошет · Виклик"


class Refusal(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def _run(value):
    return json.loads(value) if value else dict(score=0, pearls=0, used=0, done=False, shots=[])


def status(row, now):
    if row["status"] == "active" and row["expires"] <= now:
        return "expired"
    return row["status"]


def describe(row, uid, now, *, full=False):
    mine, other = _run(row["low_run"]), _run(row["high_run"])
    if uid == row["high_id"]:
        mine, other = other, mine
    own_log = mine.pop("shots")
    other.pop("shots")
    state = status(row, now)
    result = dict(id=row["message_id"], reef=row["reef"], sent=uid == row["inviter"],
                  status=state, expires=row["expires"], now=now, revision=row["revision"],
                  mine=mine, other=other if state == "complete" else {"done": other["done"]})
    if full:
        result.update(shots=own_log, viewer=uid)
    return result


def inbox_state(row, now):
    """A shortcut lasts until the original deadline, even if both finished early."""
    if not row["match_id"] or row["match_expires"] <= now:
        return None
    if row["match_status"] == "complete":
        return "result"
    if row["match_status"] != "active":
        return None
    mine = _run(row["match_run"])
    return "waiting" if mine["done"] else "continue" if mine["used"] else "ready"


def highlight(row, uid, mine):
    """Return just enough input to reconstruct one highlight, never a live run."""
    if not isinstance(mine, bool):
        raise Refusal("Виберіть гравця.")
    if row["status"] != "complete":
        raise Refusal("Повтор доступний після обох спроб.", 409)
    from duel_physics import replay
    column = "low_run" if (row["low_id"] == uid) == mine else "high_run"
    shots = _run(row[column])["shots"]
    gains = []
    replay(row["reef"], shots, breakdown=gains)
    # Compare shot points first, then pearls. Keep the earliest equal shot.
    index = max(range(len(gains)), key=gains.__getitem__)
    gain, hits = gains[index]
    return dict(id=row["message_id"], reef=row["reef"], mine=mine, index=index,
                shots=shots[:index+1], gain=gain, hits=hits)


def cards(conn, uid, pid, ids, now):
    if not ids:
        return []
    return [describe(row, uid, now) for row in conn.execute(
        "SELECT * FROM pearl_duels WHERE low_id=? AND high_id=? AND message_id IN ("
        + ",".join("?" * len(ids)) + ")", (*sorted((uid, pid)), *ids))]


def find(conn, uid, pid, mid):
    if type(mid) is not int or not 0 < mid < 2**63:
        raise Refusal("Перевірте номер матчу.")
    row = conn.execute("SELECT * FROM pearl_duels WHERE low_id=? AND high_id=? AND message_id=?",
                       (*sorted((uid, pid)), mid)).fetchone()
    if row is None:
        raise Refusal("Матч недоступний.", 404)
    return row


def current(conn, uid, pid, now):
    return conn.execute("SELECT * FROM pearl_duels WHERE low_id=? AND high_id=?"
                        " AND status='active' AND expires>?", (*sorted((uid, pid)), now)).fetchone()


def invite(conn, uid, pid, now, created, previous):
    pair = sorted((uid, pid))
    choices = [0, 1, 4]
    if previous is not None:
        old = find(conn, uid, pid, previous)
        if status(old, now) != "complete":
            raise Refusal("Реванш доступний після завершення обох спроб.", 409)
        choices.remove(old["reef"])
    conn.execute("UPDATE pearl_duels SET status='expired', revision=revision+1"
                 " WHERE low_id=? AND high_id=? AND status='active' AND expires<=?", (*pair, now))
    mid = conn.execute("INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",
                       (uid, pid, TITLE, created)).lastrowid
    conn.execute("INSERT INTO pearl_duels(message_id,low_id,high_id,inviter,reef,expires)"
                 " VALUES(?,?,?,?,?,?)", (mid, *pair, uid, secrets.choice(choices), now + LIFETIME))
    return mid


def close_pair(conn, uid, pid):
    conn.execute("UPDATE pearl_duels SET status='closed', revision=revision+1"
                 " WHERE low_id=? AND high_id=? AND status='active'", sorted((uid, pid)))


def take_shot(conn, row, uid, data, now):
    # Same index after a lost reply returns the already committed run, even
    # if a different tab has moved on. Never append or replace past inputs.
    column, opponent = ("low_run", "high_run") if uid == row["low_id"] else ("high_run", "low_run")
    log = _run(row[column])
    index = data.get("index")
    if type(index) is not int or not 0 <= index < 6:
        raise Refusal("Некоректний постріл.")
    if index < log["used"]:
        return False
    if status(row, now) != "active" or log["done"]:
        raise Refusal("Спробу завершено.", 409)
    if index != log["used"]:
        raise Refusal("Оновіть матч перед наступним пострілом.", 409)
    shots = log["shots"] + [data.get("shot")]
    from duel_physics import replay
    try:
        verified = replay(row["reef"], shots)
    except ValueError:
        raise Refusal("Некоректний постріл.") from None
    verified["shots"] = shots
    complete = verified["done"] and _run(row[opponent])["done"]
    conn.execute(f"UPDATE pearl_duels SET {column}=?, status=?, revision=revision+1 WHERE message_id=?",
                 (json.dumps(verified, separators=(",", ":")), "complete" if complete else "active", row["message_id"]))
    return True
