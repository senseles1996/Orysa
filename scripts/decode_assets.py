"""Decode base64 assets (GLB/PNG) shipped as text for GitHub push."""
import base64, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = root / "assets-b64"
if src.exists():
    for f in src.rglob("*.b64"):
        out = root / f.relative_to(src).with_suffix("")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(f.read_bytes()))
