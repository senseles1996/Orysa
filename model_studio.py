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
    "model": (1, 12), "light": (0, 2), "motion": (0, 11),
    "scene": (0, 2), "frame": (0, 2), "angle": (-180, 180),
    "body": (-10, 10), "jaw": (-10, 10), "face": (-10, 10),
    "tone": (0, 6), "hair": (0, 4), "active": (0, 1),
}
DEFAULT = dict.fromkeys(RANGES, 0)
DEFAULT.update(model=8, light=1, frame=0)


def initial(cfg):
    """A first draft comes from the owner's avatar, never a campaign bookmark."""
    draft = dict(DEFAULT, model=8 if cfg["body"] == "female" else 10)
    for key, field, scale in (("face","face_width",60),("jaw","jaw_width",60),("body","build",100)):
        draft[key] = min(10, max(-10, round((cfg[field]-1) * scale)))
    for index, (item, *_) in enumerate(COATS, 1):
        if cfg["top"] == item:
            # A garment can suggest a dye, never another person's identity.
            draft["tone"] = index
            break
    return draft


def is_model(value):
    if not isinstance(value, dict):
        return False
    # Only bounded, editable parameters may appear in profile markup.
    # Never accept a photo, personal texture or landmark array.
    for name, maximum in (("upper",3), ("lower",3), ("vest",2), ("base",1)):
        if name in value and (value.get("model") not in (8, 10) or
                              type(value[name]) is not int or not 0 <= value[name] <= maximum):
            return False
    value = {k:v for k,v in value.items() if k not in ("upper","lower","vest","base")}
    extra = {"features":8}
    if value.get("motion")==5:
        if "gesture" not in value:
            return False
        extra.update(gesture=96,emotes=144)
    for name, size in extra.items():
        if name not in value:
            continue
        data=value[name]
        limit=10 if name=="features" else 100
        if (not isinstance(data,list) or len(data)!=size or
                any(type(n) is not int or abs(n)>limit or (name=="emotes" and n<0) for n in data)):
            return False
    value={key:v for key,v in value.items() if key not in extra}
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
    if not is_model(settings):
        settings = DEFAULT.copy()
    elif settings["model"] in {1, 5, 7, 11, 12}:
        # Existing saves keep their controls and revision without a database rewrite.
        settings["model"] = 8
    return settings, row["revision"]


def save(conn, user_id, revision, settings):
    """Called in an immediate transaction. Reject a save from an older tab."""
    if load(conn, user_id)[1] != revision:
        return False
    conn.execute(
        "INSERT INTO profile_models(user_id, settings, revision) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET settings=excluded.settings, "
        "revision=excluded.revision", (user_id, json.dumps(settings), revision + 1))
    return True
