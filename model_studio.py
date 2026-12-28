"""Server-side settings for an optional animated cover. Clothes are separate inventory."""
import json

COATS = (
    ("sofia_biker", "Шкіряна косуха", "Biker jacket", "#22252a"),
    ("sofia_bomber", "Графітовий бомбер", "Graphite bomber", "#444550"),
    ("sofia_lilac", "Лавандова куртка", "Lilac jacket", "#aa93cd"),
    ("sofia_trench", "Молочний тренч", "Ivory trench", "#e7dac6"),
)

# Never reuse an ID. Remap in memory only so an archived selection, its
# controls, garment entitlements and revision survive a catalogue change.
MARTA, SOLOMIIA, DENYS, MAKSYM = ACTIVE_MODELS = (15, 16, 17, 25)
OSTAP, ROMAN, EVA, EMILIA, YARYNA, ZLATA, TARAS = (18, 19, 22, 23, 24, 26, 27)
RETIRED_MODELS = {
    **dict.fromkeys((1, 5, 7, 8, 11, 12, EMILIA, ZLATA), MARTA),
    **dict.fromkeys((9, 13, EVA, YARYNA), SOLOMIIA),
    **dict.fromkeys((2, 3, 4, 6, 10, 14, 20, 21, ROMAN, TARAS), DENYS),
    OSTAP: MAKSYM,
}
# Previously open clients may still submit a draft from the previous roster.
# Keep old vest/base flags as bounded data. The new rigs wear their own outfits.
PREVIOUS_MODELS = (8, 9, 10, 13, 14)
FITTED_MODELS = (*ACTIVE_MODELS, 8, 10, 13, 14)
# Slots 0–2 retain each avatar's original clothes. Shared tops use 3–7 on
# every current rig. Keep these IDs stable for previously saved profiles.
MAX_TOP_STYLE = 7

# Explicit integer ranges prevent URLs, face images and arbitrary user strings
# from entering public profile markup. Dyes and scenes are local assets.
RANGES = {
    "model": (1, max(ACTIVE_MODELS)), "light": (0, 2), "motion": (0, 23),
    "scene": (0, 2), "frame": (0, 2), "angle": (-180, 180),
    "body": (-10, 10), "jaw": (-10, 10), "face": (-10, 10),
    "tone": (0, 6), "hair": (0, 4), "active": (0, 1),
}
DEFAULT = dict.fromkeys(RANGES, 0)
DEFAULT.update(model=MARTA, light=1, frame=0)


def initial(cfg):
    """A first draft comes from the owner's avatar, never a campaign bookmark."""
    draft = dict(DEFAULT, model=MARTA if cfg["body"] == "female" else DENYS)
    for key, field, scale in (("face","face_width",60),("jaw","jaw_width",60),("body","build",100)):
        draft[key] = min(10, max(-10, round((cfg[field]-1) * scale)))
    for index, (item, *_) in enumerate(COATS, 1):
        if cfg["top"] == item:
            # A garment can suggest a dye, never another person's identity.
            draft["tone"] = index
            break
    return draft


def is_model(value):
    if not isinstance(value, dict) or value.get("model") not in ACTIVE_MODELS + PREVIOUS_MODELS:
        return False
    if value.get("motion") in (12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23) and value["model"] not in ACTIVE_MODELS:
        return False
    # Optional keys preserve compatibility with profiles saved before modular outfits.
    choices = {"emotion": 20}
    if value["model"] in (MARTA, DENYS, SOLOMIIA, MAKSYM):
        choices.update(hairStyle=3, topStyle=MAX_TOP_STYLE, bottomStyle=3, shoeStyle=2)
    if any(type(value[k]) is not int or not 0 <= value[k] <= choices[k]
           for k in choices.keys() & value.keys()):
        return False
    value = {k:v for k,v in value.items() if k not in choices}
    # Only bounded, editable parameters may appear in profile markup.
    # Never accept a photo, personal texture or landmark array.
    for name, maximum in (("upper",3), ("lower",3), ("vest",2), ("base",1)):
        if name in value and (value.get("model") not in FITTED_MODELS or
                              type(value[name]) is not int or not 0 <= value[name] <= maximum):
            return False
    value = {k:v for k,v in value.items() if k not in ("upper","lower","vest","base")}
    extra = {"features":8}
    # Compact shape controls only. The same ownership and age gates as the
    # original scan apply because detail is invalid without features.
    if "contour" in value:
        if "features" not in value:
            return False
        extra["contour"] = 6
    if value.get("motion")==5:
        if "gesture" not in value:
            return False
        extra.update(gesture=96,emotes=144)
    for name, size in extra.items():
        if name not in value:
            continue
        data=value[name]
        limit=10 if name in ("features", "contour") else 100
        if (not isinstance(data,list) or len(data)!=size or
                any(type(n) is not int or abs(n)>limit or (name=="emotes" and n<0) for n in data)):
            return False
    value={key:v for key,v in value.items() if key not in extra}
    return (value.keys() == RANGES.keys()
            and all(type(value[k]) is int and lo <= value[k] <= hi
                    for k, (lo, hi) in RANGES.items()))


def read_settings(raw):
    """Resolve stored IDs consistently on profile pages and discovery cards."""
    try:
        settings = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if isinstance(settings, dict) and type(settings.get("model")) is int:
        number = settings["model"]
        settings["model"] = RETIRED_MODELS.get(number, number)
    return settings if is_model(settings) else None


def load(conn, user_id):
    row = conn.execute("SELECT settings, revision FROM profile_models WHERE user_id=?",
                       (user_id,)).fetchone()
    if not row:
        return DEFAULT.copy(), 0
    return read_settings(row["settings"]) or DEFAULT.copy(), row["revision"]


def save(conn, user_id, revision, settings):
    """Called in an immediate transaction. Reject a save from an older tab."""
    if not is_model(settings) or load(conn, user_id)[1] != revision:
        return False
    conn.execute(
        "INSERT INTO profile_models(user_id, settings, revision) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET settings=excluded.settings, "
        "revision=excluded.revision", (user_id, json.dumps(settings), revision + 1))
    return True
