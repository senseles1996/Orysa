"""One private, opt-in 3D portrait per account. No public profile or asset URLs."""

import hashlib
import json
import re
import secrets
import struct
from urllib.parse import unquote


MAX_BYTES = 8 * 1024 * 1024
DYES = {"top": "top_color", "bottoms": "bottom_color", "shoes": "shoe_color"}
RANGES = {"frame": (0, 2), "angle": (-180, 180), "light": (0, 2),
          "scene": (0, 2), "motion": (0, 14)}


def _check(ok):
    if not ok:
        raise ValueError("invalid personal avatar")


def settings(header, owned):
    """Allow only a solo view. Video samples and face landmarks stay local."""
    _check(header and len(header) <= 4096 and header.isascii())
    config = json.loads(unquote(header, errors="strict"))
    _check(isinstance(config, dict) and config.keys() == {"name", "active"})
    name, active = config["name"], config["active"]
    _check(isinstance(name, str) and name.strip() and len(name.encode("utf-16-le")) <= 160
           and not re.search(r"[<>\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", name))
    _check(isinstance(active, dict) and active.keys() <= RANGES.keys() | {"id", "look", "fit"})
    _check(isinstance(active.get("id"), str) and re.fullmatch("[a-f0-9]{64}", active["id"]))
    for field, (low, high) in RANGES.items():
        _check(type(active.get(field)) is int and low <= active[field] <= high)
    _check(active["motion"] != 5)
    look = active.get("look", 0)
    _check(type(look) is int and 0 <= look <= 3)
    if "fit" in active:
        fit = active["fit"]
        _check(isinstance(fit, dict) and fit and fit.keys() <= DYES.keys() | set(DYES.values()))
        for field, dye in DYES.items():
            if field in fit or dye in fit:
                _check(isinstance(fit.get(field), str) and (field, fit[field]) in owned)
                _check(isinstance(fit.get(dye), str) and re.fullmatch("#[a-fA-F0-9]{6}", fit[dye]))
    return config


def _local_object(obj):
    _check(not (obj.keys() & {"uri", "extensions", "extensionsUsed", "extensionsRequired"}))
    return obj


def _at(values, index):
    _check(type(index) is int and 0 <= index < len(values))
    return values[index]


def _array(values, limit):
    _check(isinstance(values, list) and 1 <= len(values) <= limit)
    return values


def validate_file(raw, expected_id):
    """Check the GLB envelope and bounded layout without decoding untrusted pixels.
    The renderer separately validates vertex data, JPEGs and tracks before use.
    """
    _check(28 < len(raw) <= MAX_BYTES and hashlib.sha256(raw).hexdigest() == expected_id)
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", raw)
    _check((magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON"))
    _check(n <= 131072 and not n % 4 and 28 + n < size)
    length, kind = struct.unpack_from("<I4s", raw, 20 + n)
    _check(kind == b"BIN\0" and not length % 4 and length + n + 28 == size)
    doc = json.loads(raw[20:20+n].decode("utf-8"), object_hook=_local_object)
    _check(doc["asset"]["version"] == "2.0")
    _check(_array(doc["buffers"], 1)[0]["byteLength"] == length)
    views = _array(doc["bufferViews"], 256)
    for view in views:
        start, count = view.get("byteOffset", 0), view["byteLength"]
        _check(view["buffer"] == 0 and not view.get("byteStride"))
        _check(type(start) is int and not start % 4 and start >= 0)
        _check(type(count) is int and 0 < count <= length - start)
    accessors = _array(doc["accessors"], 256)

    def attribute(index, shape, component=5126, count=None):
        a = _at(accessors, index)
        _check(a["type"] == shape and a["componentType"] == component and
               not a.get("sparse") and not a.get("normalized") and not a.get("byteOffset"))
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[shape]
        stride = width * {5121: 1, 5123: 2, 5126: 4}[component]
        size = a["count"]
        _check(type(size) is int and 0 < size <= (750000 if shape == "SCALAR" else 65535))
        _check(count is None or size == count)
        _check(_at(views, a["bufferView"])["byteLength"] == size * stride)
        return size

    skin = _array(doc["skins"], 1)[0]
    joints = len(_array(skin["joints"], 62))
    _check(skin["skeleton"] == 0 and skin["joints"] == list(range(joints)))
    nodes = _array(doc["nodes"], joints + 1)
    _check(len(nodes) == joints + 1 and nodes[-1]["skin"] == 0 and nodes[-1]["mesh"] == 0)
    _check(_array(doc["scenes"], 1)[0]["nodes"] in ([0, joints], [joints, 0]))
    attribute(skin["inverseBindMatrices"], "MAT4", count=joints)
    images = doc.get("images", [])
    textures = doc.get("textures", [])
    _check(isinstance(images, list) and len(images) <= 12)
    _check(isinstance(textures, list) and len(textures) <= 12)
    for image in images:
        view = _at(views, image["bufferView"])
        start = 28 + n + view.get("byteOffset", 0)
        end = start + view["byteLength"]
        _check(image["mimeType"] == "image/jpeg" and raw[start:start+2] == b"\xff\xd8"
               and raw[end-2:end] == b"\xff\xd9")
    materials = _array(doc["materials"], 20)
    mesh = _array(doc["meshes"], 1)[0]
    vertices = indices = 0
    for primitive in _array(mesh["primitives"], 20):
        _check(primitive.get("mode", 4) == 4 and "targets" not in primitive)
        attrs = primitive["attributes"]
        count = attribute(attrs["POSITION"], "VEC3")
        vertices += count
        indices += attribute(primitive["indices"], "SCALAR", 5123)
        _check(vertices <= 130000 and indices <= 750000 and indices % 3 == 0)
        attribute(attrs["NORMAL"], "VEC3", count=count)
        attribute(attrs["JOINTS_0"], "VEC4", 5121, count)
        attribute(attrs["WEIGHTS_0"], "VEC4", count=count)
        material = _at(materials, primitive["material"])
        tex = material["pbrMetallicRoughness"].get("baseColorTexture")
        if tex is None:
            attribute(attrs["COLOR_0"], "VEC3", count=count)
        else:
            _at(images, _at(textures, tex["index"])["source"])
            attribute(attrs["TEXCOORD_0"], "VEC2", count=count)


def metadata(conn, user_id):
    row = conn.execute("SELECT revision, settings FROM personal_avatars WHERE user_id = ?",
                       (user_id,)).fetchone()
    if not row:
        return {"owner": str(user_id), "revision": "", "active": None}
    return {"owner": str(user_id), "revision": row[0], **json.loads(row[1])}


def save(conn, user_id, expected, config, raw):
    """Called inside BEGIN IMMEDIATE. Never overwrite a newer device's view."""
    current = metadata(conn, user_id)
    if (current["revision"] or "none") != expected:
        return None
    if config is None:
        conn.execute("DELETE FROM personal_avatars WHERE user_id = ?", (user_id,))
    else:
        if raw is None and (not current["active"] or current["active"]["id"] != config["active"]["id"]):
            return None
        conn.execute("INSERT INTO personal_avatars (user_id, revision, settings) VALUES (?,?,?)"
                     " ON CONFLICT(user_id) DO UPDATE SET revision=excluded.revision,"
                     " settings=excluded.settings", (user_id, secrets.token_hex(16), json.dumps(config)))
        if raw is not None:
            conn.execute("INSERT INTO personal_avatar_files (user_id, model) VALUES (?,?)"
                         " ON CONFLICT(user_id) DO UPDATE SET model=excluded.model", (user_id, raw))
    return metadata(conn, user_id)
