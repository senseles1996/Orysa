#!/usr/bin/env python3
"""Build an offline, read-only glTF inventory for Orysa. See docs/ASSET_LIBRARY.md."""
import argparse
import base64
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path
from urllib.parse import unquote

if __package__:
    from .check_glb_master import _check, _inventory, _ref
else:
    from check_glb_master import _check, _inventory, _ref

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 256 << 20
MAX_JSON = 32 << 20
PACK = re.compile(r"(.+\.gl(?:b|tf))\.b64(?:\.part.*)?$", re.I)
MESHOPT = "EXT_meshopt_compression"
INDEX_TYPES = {5121: "B", 5123: "H", 5125: "I"}
COMPONENT = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
ELEMENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def number(n, minimum=0):
    _check(type(n) is int and n >= minimum, "invalid byte offset, length or count")
    return n


def read(root, path, limit=MAX_BYTES):
    _check(path.resolve().is_relative_to(root) and not path.is_symlink() and path.is_file(),
           f"missing or unsafe file {path.name}")
    _check(path.stat().st_size <= limit, f"file too large: {path.name}")
    return path.read_bytes()


def unpack(root, files):
    # decode_assets.py joins parts before decoding. A boundary may split
    # an individual base64 quartet. Fail on gaps instead of silently joining.
    files = sorted(files)
    _check(files, "missing base64 package")
    if len(files) != 1 or not files[0].name.endswith(".b64"):
        # Runway packages start at 000; older brand and figure exports
        # start at 001. Keep the decoder's lexical order for both formats.
        first = None
        for i, path in enumerate(files):
            match = re.search(r"\.b64\.part(\d+)$", path.name)
            _check(match, f"invalid or conflicting base64 part: {path.name}")
            part = int(match[1])
            if first is None:
                _check(part in (0, 1), f"missing initial base64 part: {path.name}")
                first = part
            _check(part == first+i, f"missing or conflicting base64 part {first+i}")
    packed = bytearray()
    for path in files:
        packed.extend(read(root, path, MAX_BYTES - len(packed)))
    raw = base64.b64decode(packed.translate(None, b" \t\n\r"), validate=True)
    _check(raw, "empty base64")
    return raw


def sources(root, folders):
    result = {}
    for location in folders:
        folder = root / location
        _check(folder.resolve().is_relative_to(root), "folder outside root")
        for path in sorted(folder.rglob("*")):
            relative = path.relative_to(root)
            packed = PACK.fullmatch(relative.as_posix())
            if packed:
                logical = packed[1].removeprefix("assets-b64/")
            elif path.suffix.lower() in (".gltf", ".glb"):
                logical = relative.as_posix()
            else:
                continue
            entry = result.setdefault(logical, {"packed": [], "file": None})
            if packed:
                if path not in entry["packed"]:
                    entry["packed"].append(path)
            else:
                entry["file"] = path
    return result


def invalid_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def parse(raw, binary):
    chunk = None
    if binary:
        _check(len(raw) >= 20, "truncated GLB header")
        magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
        _check((magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON"),
               "invalid GLB header or size")
        end = 20 + length
        _check(length % 4 == 0 and length <= MAX_JSON and end <= size, "invalid GLB JSON length")
        if end != size:
            _check(end + 8 <= size, "truncated BIN header")
            size_bin, kind = struct.unpack_from("<I4s", raw, end)
            _check(kind == b"BIN\0" and size_bin and end + 8 + size_bin == size,
                   "invalid BIN size or extra chunks")
            chunk = memoryview(raw)[end+8:]
        raw = raw[20:end]
    _check(len(raw) <= MAX_JSON, "oversized metadata")
    doc = json.loads(raw.decode("utf-8-sig"), parse_constant=invalid_constant)
    _check(doc["asset"]["version"] == "2.0", "expected glTF 2.0")
    return doc, chunk


def dependencies(root, path, files):
    """Resolve only inline data and local sidecars under this model directory."""
    cache = {}
    budget = MAX_BYTES

    def resolve(uri):
        nonlocal budget
        if uri in cache:
            return cache[uri]
        if uri.startswith("data:"):
            header, data = uri.split(",", 1)
            _check(header.endswith(";base64"), "expected a base64 data URI")
            raw = base64.b64decode(data, validate=True)
        else:
            name = unquote(uri)
            _check(name and not name.startswith("/") and ".." not in Path(name).parts
                   and not re.search(r"[:?#\\\x00-\x1f]", name), "unsafe or remote URI")
            target = root / path.parent / name
            _check(target.resolve().is_relative_to((root / path.parent).resolve()),
                   "unsafe sidecar location")
            if target.exists():
                raw = read(root, target, budget)
            else:
                packed = root / "assets-b64" / path.parent / (name + ".b64")
                parts = [packed] if packed.exists() else sorted(
                    f for f in packed.parent.iterdir() if f.name.startswith(packed.name + ".part"))
                _check(parts, f"missing sidecar {name}")
                raw = unpack(root, parts)
            files.append(dict(path=target.relative_to(root).as_posix(), size_bytes=len(raw),
                              sha256=digest(raw)))
        budget -= len(raw)
        _check(raw and budget >= 0, "empty or oversized dependency")
        cache[uri] = raw
        return raw
    return resolve


def buffers_and_views(doc, chunk, resolve):
    buffers, views = [], []
    for i, item in enumerate(doc["buffers"]):
        size = number(item["byteLength"], 1)
        if "uri" in item:
            data = resolve(item["uri"])
            _check(len(data) >= size, "short external buffer")
        elif i == 0 and chunk is not None:
            _check(0 <= len(chunk) - size <= 3, "BIN length mismatch")
            data = chunk
        else:
            _check(item.get("extensions", {}).get(MESHOPT, {}).get("fallback") is True,
                   "missing buffer data")
            data = None
        buffers.append(memoryview(data) if data is not None else None)
    _check(chunk is None or "uri" not in doc["buffers"][0], "unused BIN chunk")

    def span(view):
        i = view["buffer"]
        size = _ref(doc["buffers"], i)["byteLength"]
        start = number(view.get("byteOffset", 0))
        end = start + number(view["byteLength"], 1)
        _check(end <= size, "buffer view out of bounds")
        return buffers[i][start:end] if buffers[i] is not None else None

    for view in doc["bufferViews"]:
        data = span(view)
        meshopt = view.get("extensions", {}).get(MESHOPT)
        if meshopt:
            _check(span(meshopt) is not None, "missing meshopt data")
            _check(number(meshopt["count"], 1) * number(meshopt["byteStride"], 1)
                   == view["byteLength"], "meshopt size mismatch")
        else:
            _check(data is not None, "empty buffer view")
        views.append(data)
    return views


def geometry(doc, views):
    """Bound every accessor's last element, including interleaving and sparse patches."""
    def fits(item, count, width):
        view = _ref(doc["bufferViews"], item["bufferView"])
        stride = number(view.get("byteStride", width), width)
        start = number(item.get("byteOffset", 0))
        _check(start + (count - 1)*stride + width <= view["byteLength"],
               "accessor exceeds buffer view")

    for accessor in doc["accessors"]:
        count = number(accessor["count"], 1)
        unit = COMPONENT[accessor["componentType"]]
        shape = accessor["type"]
        if shape in ("MAT2", "MAT3", "MAT4"):
            n = int(shape[-1])
            width = n * ((n*unit + 3) // 4 * 4)
        else:
            width = ELEMENTS[shape] * unit
        if "bufferView" in accessor:
            fits(accessor, count, width)
        if "sparse" in accessor:
            sparse = accessor["sparse"]
            patches = number(sparse["count"], 1)
            idx = sparse["indices"]
            _check(patches <= count and idx["componentType"] in INDEX_TYPES,
                   "invalid sparse accessor")
            fits(idx, patches, COMPONENT[idx["componentType"]])
            fits(sparse["values"], patches, width)

    for scene in doc.get("scenes", []):
        for node in scene.get("nodes", []):
            _ref(doc["nodes"], node)
    if "scene" in doc:
        _ref(doc["scenes"], doc["scene"])
    for node in doc["nodes"]:
        if "mesh" in node:
            _ref(doc["meshes"], node["mesh"])
        for child in node.get("children", []):
            _ref(doc["nodes"], child)
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            draco = part.get("extensions", {}).get("KHR_draco_mesh_compression")
            if draco:
                _ref(views, draco["bufferView"])
            attrs = part["attributes"]
            n = _ref(doc["accessors"], attrs["POSITION"])["count"]
            for index in attrs.values():
                _check(_ref(doc["accessors"], index)["count"] == n, "vertex count mismatch")
            if "material" in part:
                _ref(doc["materials"], part["material"])
            _check(number(part.get("mode", 4)) <= 6, "invalid primitive mode")
            if "indices" in part:
                acc = _ref(doc["accessors"], part["indices"])
                kind = acc["componentType"]
                _check(kind in INDEX_TYPES and acc["type"] == "SCALAR", "invalid mesh indices")
                if "bufferView" in acc:
                    view = _ref(views, acc["bufferView"])
                    if view is not None and "sparse" not in acc:
                        start = acc.get("byteOffset", 0)
                        end = start + acc["count"]*COMPONENT[kind]
                        values = struct.iter_unpack("<"+INDEX_TYPES[kind], view[start:end])
                        _check(max(values)[0] < n, "index outside vertex array")


def image_info(data):
    """Read encoded dimensions only. No pixel data is copied into the report."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return "image/png", *struct.unpack_from(">II", data, 16)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        _check(struct.unpack_from("<I", data, 4)[0] + 8 <= len(data), "truncated WebP")
        if data[12:16] == b"VP8X":
            _check(len(data) >= 30, "short WebP header")
            return "image/webp", int.from_bytes(data[24:27], "little")+1, int.from_bytes(data[27:30], "little")+1
        if data[12:16] == b"VP8L":
            bits = struct.unpack_from("<I", data, 21)[0]
            return "image/webp", (bits & 16383)+1, ((bits >> 14) & 16383)+1
        if data[12:16] == b"VP8 ":
            w, h = struct.unpack_from("<HH", data, 26)
            return "image/webp", w & 16383, h & 16383
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 4 < len(data) and data[i] == 255:
            if data[i+1] == 255:
                i += 1
                continue
            if data[i+1] in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                h, w = struct.unpack_from(">HH", data, i + 5)
                return "image/jpeg", w, h
            i += 2 + struct.unpack_from(">H", data, i+2)[0]
    if data[:12] == b"\xabKTX 20\xbb\r\n\x1a\n":
        return "image/ktx2", *struct.unpack_from("<II", data, 20)
    raise ValueError("invalid or unsupported image header")


def textures(doc, views, resolve):
    images = []
    for item in doc.get("images", []):
        _check(("uri" in item) != ("bufferView" in item), "image must have one source")
        data = resolve(item["uri"]) if "uri" in item else _ref(views, item["bufferView"])
        mime, w, h = image_info(data)
        _check(w and h and item.get("mimeType", mime) == mime, "invalid image type or dimensions")
        images.append(dict(name=item.get("name"), type=mime, width=w, height=h, size_bytes=len(data)))
    for texture in doc.get("textures", []):
        if "sampler" in texture:
            _ref(doc["samplers"], texture["sampler"])
        choices = [texture, *texture.get("extensions", {}).values()]
        sources = [t["source"] for t in choices if "source" in t]
        _check(sources, "missing texture image")
        for index in sources:
            _ref(images, index)
    for material in doc.get("materials", []):
        for layer in (material, material.get("pbrMetallicRoughness", {})):
            for prop, value in layer.items():
                if prop.endswith("Texture"):
                    _ref(doc["textures"], value["index"])
    return images


def clips(doc):
    results = []
    for clip in doc.get("animations", []):
        times = []
        _check(clip["channels"] and clip["samplers"], "empty animation")
        for channel in clip["channels"]:
            sampler = _ref(clip["samplers"], channel["sampler"])
            target = channel["target"]
            if "node" in target:
                _ref(doc["nodes"], target["node"])
            timeline = _ref(doc["accessors"], sampler["input"])
            output = _ref(doc["accessors"], sampler["output"])
            _check(timeline["type"] == "SCALAR" and timeline["componentType"] == 5126,
                   "invalid animation timeline")
            factor = 3 if sampler.get("interpolation") == "CUBICSPLINE" else 1
            expected = timeline["count"] * factor
            if target["path"] == "weights":
                _check(output["count"] % expected == 0, "incomplete weight animation")
            else:
                _check(output["count"] == expected, "incomplete animation")
            if "max" in timeline:
                t = timeline["max"][0]
                _check(math.isfinite(t) and t >= 0, "invalid animation end time")
                times.append(t)
        results.append(dict(name=clip.get("name"), channels=len(clip["channels"]),
                            end_seconds=round(max(times), 4) if len(times) == len(clip["channels"]) else None))
    return results


def inspect(root, name, raw):
    files, warnings = [], []
    doc, chunk = parse(raw, name.lower().endswith(".glb"))
    if chunk is not None and len(chunk) % 4:
        warnings.append("unaligned_BIN_chunk")
    resolve = dependencies(root, Path(name), files)
    views = buffers_and_views(doc, chunk, resolve)
    geometry(doc, views)
    # Share vertex counting, triangle modes, skin pairs and morph checks
    # with Orysa's master-transfer tool. No codec or renderer required.
    stats = _inventory(doc, require_rig=False)
    info = doc["asset"]
    details = info.get("extras", {})
    if not isinstance(details, dict):
        details = {}
    images = textures(doc, views, resolve)
    if stats["joint_weight_pairs"] and not stats["skinned_meshes"]:
        warnings.append("external_rig_needed")
    return dict(**stats, sha256=digest(raw), size_bytes=len(raw), warnings=warnings,
                image_info=images, texture_bytes=sum(i["size_bytes"] for i in images),
                materials=len(doc.get("materials", [])), clips=clips(doc), sidecars=files,
                generator=info.get("generator"), copyright=info.get("copyright"),
                metadata={k: details[k] for k in ("id", "nameUk", "creator", "category", "version",
                          "license", "units", "upAxis", "bounds", "lod") if k in details})


def catalogue(root, folders=("static", "assets-b64", "assets3d"), manifest=None, require_listed=False):
    root = Path(root).resolve()
    manifest = manifest or root / "assets3d/manifest.json"
    info = json.loads(manifest.read_text("utf8")) if manifest.exists() else {}
    _check(not info or info["schema"] == 1, "unsupported asset manifest")
    labels = info.get("models", {})
    entries = sources(root, folders)
    models, errors = [], []
    for name, entry in sorted(entries.items()):
        try:
            packed = entry["packed"]
            raw = unpack(root, packed) if packed else None
            if entry["file"]:
                direct = read(root, entry["file"])
                if packed and raw != direct:
                    inspect(root, name, raw)  # Validate the source as well as the runtime rig.
                data = inspect(root, name, direct)
            else:
                data = inspect(root, name, raw)
            data["storage"] = "file" if entry["file"] else "base64"
            if packed:
                data["package"] = dict(files=[p.relative_to(root).as_posix() for p in packed],
                                       sha256=digest(raw), size_bytes=len(raw))
                if data["package"]["sha256"] != data["sha256"]:
                    data["warnings"].append("runtime_differs_from_package")
            label = labels.get(name, {})
            source = info["sources"][label["source"]] if "source" in label else {}
            meta = data["metadata"]
            license_id = source.get("license", meta.get("license"))
            _check(license_id is None or isinstance(license_id, str), "invalid license identifier")
            if not license_id:
                data["warnings"].append("license_unconfirmed")
            if label.get("sourceId") and label["sourceId"] not in (data["copyright"] or ""):
                data["warnings"].append("verify_scan_credit")
            model = dict(path=name, name=label.get("nameUk") or meta.get("nameUk") or Path(name).stem,
                         category=label.get("category") or meta.get("category") or "Інші",
                         license=license_id, source={**source, "sourceId": label.get("sourceId")},
                         **data)
            _check(all(isinstance(model[key], str) for key in ("name", "category")),
                   "model name and category must be text")
            json.dumps(model, allow_nan=False, ensure_ascii=False).encode("utf8")
            models.append(model)
        except (OSError, ValueError, TypeError, IndexError, KeyError, AttributeError,
                struct.error, OverflowError, RecursionError, RuntimeError) as exc:
            errors.append(dict(path=name, error=f"{type(exc).__name__}: {exc}"))
    missing = sorted(set(labels) - set(entries))
    if require_listed:
        errors.extend(dict(path=p, error="missing listed model") for p in missing)
    if not entries:
        errors.append(dict(path=".", error="no GLB or glTF assets found"))
    summary = dict(models=len(models), errors=len(errors), rigged=sum(bool(m["skinned_meshes"]) for m in models),
                   animated=sum(bool(m["animations"]) for m in models),
                   unconfirmed=sum(not m["license"] for m in models),
                   **{k: sum(m[k] for m in models) for k in ("triangles", "size_bytes", "texture_bytes")})
    return dict(schema=1, summary=summary, models=models, errors=errors, missing=missing)


def report_html(report):
    """Standalone report. Never interpolate model names or paths into executable code."""
    payload = json.dumps(report, ensure_ascii=True, allow_nan=False).replace("<", r"\u003c")
    return HTML.replace("{{PAYLOAD}}", payload)


HTML = r"""<!doctype html>
<html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline'">
<title>Orysa · Бібліотека моделей</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f4f0;color:#192925;font:15px/1.5 system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:clamp(14px,4vw,50px)}
header{padding:clamp(20px,4vw,42px);border-radius:22px;color:#f7fff6;background:#123c38}
h1{font-size:clamp(26px,5vw,48px);line-height:1.15;letter-spacing:-.04em;margin:14px 0 24px}
header strong{color:#bfe9bf;letter-spacing:.16em;font-size:13px}
#stats{display:flex;gap:16px 30px;flex-wrap:wrap;color:#cde5da;font-size:13px}
#stats b{display:block;color:white;font-size:22px;font-weight:550;font-variant-numeric:tabular-nums}
#controls{display:flex;gap:10px;flex-wrap:wrap;margin-top:24px}
input,select{font:inherit;color:inherit;min-width:0;max-width:100%;border:1px solid #c4cfca;background:white;
border-radius:12px;padding:12px}input{flex:2 1 240px}select{flex:1 1 160px}
:focus-visible{outline:3px solid #198473;outline-offset:2px}
details{background:#fff;border:1px solid #dde3df;border-radius:15px;margin-bottom:10px;overflow-wrap:anywhere}
summary{cursor:pointer;padding:17px;display:grid;grid-template-columns:minmax(200px,2fr) repeat(3,minmax(90px,1fr)) 22px;align-items:center;gap:8px}
summary::-webkit-details-marker{display:none}summary:after{content:"＋";font-size:20px;color:#377164}
details[open] summary:after{content:"−"}details[open] summary{border-bottom:1px solid #e1e9e5}
summary:hover{background:#f8fbf9}summary b{display:block;font-size:16px;color:#1b4941}
small,#count,dt{font-size:13px;color:#576c65}em{font-size:12px;font-style:normal;color:#834612}
dl{padding:4px 18px 10px;display:grid;grid-template-columns:145px 1fr;gap:8px 15px}dd{margin:0;white-space:pre-line}
code{font-size:13px}#issues p{background:#ffebda;color:#713811;padding:14px;border-radius:10px;overflow-wrap:anywhere}
@media(max-width:700px){summary{grid-template-columns:repeat(3,1fr) 16px;font-size:13px}
summary>div:first-child{grid-column:1/-1}summary b{font-size:14px}dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:8px}
#controls input{flex-basis:100%}select{flex-basis:130px}#stats{display:grid;grid-template-columns:1fr 1fr}}
</style></head><body><main>
<header><strong>ORYSA &nbsp;/&nbsp; 3D</strong><h1>Бібліотека моделей</h1><div id="stats"></div></header>
<section id="issues" aria-label="Перевірка файлів"></section>
<div id="controls">
<input type="search" id="query" aria-label="Пошук" placeholder="Назва, автор, анімація, SHA-256">
<select id="category" aria-label="Категорія"><option value="">Усі категорії</option></select>
<select id="filter" aria-label="Параметр моделі"><option value="">Усі моделі</option>
<option value="rig">З ригом</option><option value="motion">З анімацією</option>
<option value="texture">З текстурами</option><option value="lod">З рівнем деталізації</option>
<option value="license">Ліцензію уточнити</option><option value="warning">З примітками</option></select>
<select id="sort" aria-label="Сортування"><option value="name">За назвою</option>
<option value="triangles">Більше трикутників</option><option value="size_bytes">Більші файли</option></select>
</div><p id="count" aria-live="polite"></p><section id="results" aria-label="Моделі"></section>
<noscript>Для пошуку й перегляду характеристик увімкніть JavaScript у браузері.</noscript></main>
<script type="application/json" id="data">{{PAYLOAD}}</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
const {models,summary,errors,missing}=JSON.parse($('data').textContent);
const num=n=>n.toLocaleString('uk-UA');
const size=n=>n<1048576?num(Math.ceil(n/1024))+' КіБ':num(+(n/1048576).toFixed(2))+' МіБ';
function add(parent,tag,value=''){const e=document.createElement(tag);e.textContent=value;parent.append(e);return e}
for(const [value,label] of [[summary.models,'моделей'],[summary.rigged,'з ригом'],[summary.animated,'з анімацією'],
 [size(summary.size_bytes),'файли моделей'],[summary.unconfirmed,'ліцензію уточнити']]){
 const item=add($('stats'),'div');add(item,'b',value);item.append(label);
}
for(const e of errors)add($('issues'),'p',e.path+' · '+e.error);
if(missing.length)add($('issues'),'p','Не знайдено в цій копії проєкту · '+missing.join(', '));
for(const name of [...new Set(models.map(m=>m.category))].sort())add($('category'),'option',name).value=name;
const notes={unaligned_BIN_chunk:'У BIN відсутнє кінцеве вирівнювання',
 license_unconfirmed:'Уточніть ліцензію',external_rig_needed:'Ваги є, прив’язаного скелета немає',
 verify_scan_credit:'Перевірте ідентифікатор скану',runtime_differs_from_package:'Файл у збірці відрізняється від оригіналу'};
function row(m){
 const card=document.createElement('details'), head=add(card,'summary'), info=add(head,'div'), meta=m.metadata;
 add(info,'small',m.category+(meta.lod!=null?' · LOD '+meta.lod:''));
 add(info,'b',m.name);add(info,'small',m.path);
 for(const [value,label] of [[num(m.triangles),'трикутники'],[size(m.size_bytes),'файл'],
   [m.license||'Уточнити','ліцензія']]){
  const metric=add(head,'div');add(metric,'small',label);add(metric,'b',value);
 }
 const dl=add(card,'dl');
 function field(title,value){if(value!=null&&value!==''){add(dl,'dt',title);add(dl,'dd',value)}}
 field('Геометрія',num(m.vertices)+' вершин · '+m.meshes+' сіток · '+m.primitives+' примітивів · '+m.materials+' матеріалів');
 field('Риг',m.joints+' суглобів · '+m.skinned_meshes+' сіток зі скелетом · '+m.morph_targets+' морфів');
 field('Морфи',m.morph_names.join(' · '));
 field('Анімації',m.clips.map((c,i)=>(c.name||'#'+(i+1))+' · '+c.channels+' каналів'+(c.end_seconds!=null?' · до '+c.end_seconds+' с':'')).join('\n'));
 field('Текстури',m.textures+' текстур · '+m.images+' зображень · '+size(m.texture_bytes));
 field('Формати',m.image_info.map(i=>[i.name,i.type,i.width+' × '+i.height,size(i.size_bytes)].filter(Boolean).join(' · ')).join('\n'));
 field('Розширення',m.extensions.join(' · '));field('Генератор',m.generator);
 field('Походження',[m.source.origin||meta.creator,m.source.sourceId,m.source.url].filter(Boolean).join(' · '));
 field('Права',m.copyright);field('Примітка',m.source.note);field('Атрибуція',[m.source.notice,m.source.license_url].filter(Boolean).join(' · '));
 field('SHA-256',m.sha256);field('Паковання',m.package?.files.join('\n'));
 if(m.package&&m.package.sha256!==m.sha256)field('SHA-256 джерела',m.package.sha256);
 field('Залежності',m.sidecars.map(f=>f.path+' · '+size(f.size_bytes)).join('\n'));
 field('Перевірка',m.warnings.map(w=>notes[w]||w).join(' · '));
 return card;
}
const records=models.map(m=>({m,card:row(m),index:JSON.stringify(m).toLowerCase()}));
function render(){
 const q=$('query').value.toLowerCase().trim(),category=$('category').value,key=$('sort').value;
 const filtered=records.filter(({m,index})=>(!category||m.category===category)&&index.includes(q)&&
 ({'':true,rig:m.skinned_meshes,motion:m.animations,texture:m.textures,lod:m.metadata.lod!=null,
 license:!m.license,warning:m.warnings.length}[$('filter').value]));
 filtered.sort(({m:a},{m:b})=>key==='name'?a.name.localeCompare(b.name,'uk'):b[key]-a[key]);
 $('count').textContent=filtered.length?'Показано '+filtered.length+' із '+models.length+' · Відкрийте модель, щоб переглянути деталі.':'Збігів немає. Змініть запит чи фільтри.';
 $('results').replaceChildren(...filtered.map(r=>r.card));
}
$('controls').addEventListener('input',render);render();
</script></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--folder", action="append", help="Relative folder to scan (repeatable)")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--require-listed", action="store_true", help="Fail if a listed model is missing")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--html", type=Path)
    args = parser.parse_args(argv)
    if args.manifest and not args.manifest.is_file():
        parser.error("manifest not found")
    try:
        manifest = args.manifest or args.root / "assets3d/manifest.json"
        _check(not args.json or args.json.resolve() != manifest.resolve(),
               "choose an output path separate from the source manifest")
        report = catalogue(args.root, args.folder or ("static", "assets-b64", "assets3d"),
                           args.manifest, args.require_listed)
        data = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)
        for path, ext in ((args.json, ".json"), (args.html, ".html")):
            if path:
                _check(path.suffix.lower() == ext and not path.is_symlink(), f"expected {ext} output")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text((data if ext == ".json" else report_html(report))+"\n", encoding="utf8")
        if not args.html and not args.json:
            print(data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report["summary"]), file=sys.stderr)
    for error in report["errors"]:
        print(error["path"], error["error"], file=sys.stderr)
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
