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
    "model": (1, 7), "light": (0, 2), "motion": (0, 5),
    "scene": (0, 2), "frame": (0, 2), "angle": (-180, 180),
    "body": (-10, 10), "jaw": (-10, 10), "face": (-10, 10),
    "tone": (0, 6), "hair": (0, 4), "active": (0, 1),
}
DEFAULT = dict.fromkeys(RANGES, 0)
DEFAULT.update(model=7, light=1, frame=1)


def initial(cfg):
    """A first draft comes from the owner's avatar, never a campaign bookmark."""
    draft = dict(DEFAULT, model=7 if cfg["body"] == "female" else 3)
    for key, field, scale in (("face","face_width",60),("jaw","jaw_width",60),("body","build",100)):
        draft[key] = min(10, max(-10, round((cfg[field]-1) * scale)))
    for index, (item, *_) in enumerate(COATS, 1):
        if cfg["top"] == item:
            draft["tone"] = index
            break
    return draft


def is_model(value):
    if not isinstance(value, dict):
        return False
    # A 3s clip contains 24 sets of four normalized angles. Reject images,
    # landmark arrays, floats and unbounded data even on private profiles.
    if value.get("motion") == 5:
        clip = value.get("gesture")
        if (not isinstance(clip, list) or len(clip) != 96
                or any(type(v) is not int or not -100 <= v <= 100 for v in clip)):
            return False
        value = {k:v for k,v in value.items() if k != "gesture"}
    return (value.keys() == RANGES.keys()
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
