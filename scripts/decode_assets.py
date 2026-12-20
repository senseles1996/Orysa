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
