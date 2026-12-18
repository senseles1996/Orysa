"""Server-side settings for an optional animated cover. Clothes are separate inventory."""
import json

COATS = (
    ("sofia_biker", "Шкіряна косуха", "Biker jacket", "#22252a"),
    ("sofia_bomber", "Графітовий бомбер", "Graphite bomber", "#444550"),
    ("sofia_lilac", "Лавандова куртка", "Lilac jacket", "#aa93cd"),
    ("sofia_trench", "Молочний тренч", "Ivory trench", "#e7dac6"),
)

# Explicit integer ranges prevent URLs, face images and arbitrary user strings
# from entering public profile markup. Dyes and scenes are local assets.
RANGES = {
    "model": (1, 7), "light": (0, 2), "motion": (0, 2),
    "scene": (0, 2), "frame": (0, 2), "angle": (-180, 180),
    "body": (-10, 10), "jaw": (-10, 10), "face": (-10, 10),
    "tone": (0, 6), "hair": (0, 4), "active": (0, 1),
}
DEFAULT = dict.fromkeys(RANGES, 0)
DEFAULT.update(model=7, light=1, frame=1)


def is_model(value):
    return (isinstance(value, dict) and value.keys() == RANGES.keys()
            and all(type(value[k]) is int and lo <= value[k] <= hi
                    for k, (lo, hi) in RANGES.items()))


def load(conn, user_id):
    row = conn.execute("SELECT settings, revision FROM profile_models WHERE user_id=?",
                       (user_id,)).fetchone()
    if not row:
        return DEFAULT.copy(), 0
    try:
        settings = json.loads(row["settings"])
    except (TypeError, ValueError):
        settings = None
    return (settings if is_model(settings) else DEFAULT.copy()), row["revision"]


def save(conn, user_id, revision, settings):
    """Called in an immediate transaction. Reject a save from an older tab."""
    if load(conn, user_id)[1] != revision:
        return False
    conn.execute(
        "INSERT INTO profile_models(user_id, settings, revision) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET settings=excluded.settings, "
        "revision=excluded.revision", (user_id, json.dumps(settings), revision + 1))
    return True
