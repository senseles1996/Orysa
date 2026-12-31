"""Decode base64 assets (GLB/PNG) shipped as text for GitHub push.

Large assets are split into ``<name>.b64.partNNN`` chunks (the push
channel rejects multi-megabyte request bodies); the parts are joined
in name order before decoding, exactly like one whole ``.b64`` file.
"""
import base64, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
src = root / "assets-b64"
if src.exists():
    for f in src.rglob("*.b64"):
        if f == src / "static" / "room-places.webp.b64":
            # Retain the retired scene atlas in git, outside the public site.
            continue
        out = root / f.relative_to(src).with_suffix("")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(f.read_bytes()))
    parts = {}
    for f in src.rglob("*.b64.part*"):
        base = re.sub(r"\.part\d+$", "", f.name)
        parts.setdefault(f.parent / base, []).append(f)
    for base, chunks in parts.items():
        out = root / base.relative_to(src).with_suffix("")
        out.parent.mkdir(parents=True, exist_ok=True)
        blob = b"".join(c.read_bytes() for c in sorted(chunks))
        out.write_bytes(base64.b64decode(blob))

# The four original closet files above retain their existing Git objects.
# Reconstruct the shared extension offline from the SHA-verified, deduplicated
# appendix. Its .b64txt chunks are intentionally not generic asset inputs.
from wardrobe_appendix import DIRECTORY, restore_shared_wardrobe
if (root / DIRECTORY).exists():
    restore_shared_wardrobe(root)


# Replace the third SS27 portrait without duplicating the entire rig.
import json,struct

def bind(file,texture):
    raw=file.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    buf=raw[28+n:]
    image=doc['images'][2]
    view=doc['bufferViews'][image['bufferView']]
    start=view['byteOffset']
    assert (start+view['byteLength']+3)//4==len(buf)//4
    buf=buf[:start]+texture
    view['byteLength']=len(texture)
    image['name']='Marko UV'
    doc['buffers'][0]['byteLength']=len(buf)
    buf+=bytes(-len(buf)%4)
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(buf),len(meta),b'JSON')+meta+struct.pack('<I4s',len(buf),b'BIN\0')+buf)

atlas = root / "marko-atlas.jpg"
if atlas.is_file():
    bind(root / "static/models/runway-0.glb", atlas.read_bytes())
    (root / "marko-poster.webp").replace(root / "static/runway-3.webp")
    atlas.unlink()

# HSRD portraits keep the same IDs, base animations and scan atlas.
if (root / "static/face-atlas.json").exists():
    from scan_rig import extend_scan
    refs = json.loads((root / "static/face-atlas.json").read_text())["refs"]
    for number in (8,10,13,14):
        path = root / f"static/models/runway-{number-5}.glb"
        if path.is_file():
            extend_scan(path, number, refs[number-1])

# Build the large WASM encodings once, outside the publicly served directory.
# The key matches serve_static's ETag, including after a module upgrade.
import gzip
import hashlib

for module in (root / "static").glob("*.wasm"):
    if module.stat().st_size <= 1024 * 1024:
        continue
    raw = module.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:32]
    target = root / ".asset-gzip" / (digest + ".gz")
    target.parent.mkdir(exist_ok=True)
    packed = gzip.compress(raw, compresslevel=4, mtime=0)
    if gzip.decompress(packed) != raw:
        raise RuntimeError(f"Could not verify {module.name}")
    target.write_bytes(packed)
