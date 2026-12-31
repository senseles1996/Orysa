"""Stage public Orysa artwork for either native build. No network or app changes.

Run scripts/decode_assets.py on a clean checkout before staging. A delta needs
the complete previous pack. Its new manifest replaces the previous index, so
removed URLs disappear and the runtime can discard unreferenced blobs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUDGET = 500_000_000  # decimal bytes, shared target for iOS and Android
ACTORS = ("marta", "solomiia", "denys", "maksym")
# Deliberately enumerate public art. Never recurse through static/ or uploads.
# Keep the distribution notices referenced by ASSETS_LICENSES.md with the art.
NOTICES = tuple(f"portrait-{name}-LICENSE.txt" for name in ("AvatarSDK", "Eva", "Quest"))
PACKS = {
    "entry": ("arrival.webp", "arrival-wide.webp"),
    "rooms": ("world-loft.webp", "dressing.webp", "dressing-wide.webp",
              "penthouse.webp", "penthouse-wide.webp", "riviera.webp", "riviera-wide.webp",
              "aura-room.webp", "aura-on.webp", "aura-off.webp"),
    "pets": ("miso.webp", "miso-amber.webp", "miso-moon.webp", "miso-silver.webp", "dachshund.webp"),
    "portraits": (*NOTICES, *(f"portrait-{n}.webp" for n in (15, 16, 17, 25))),
    "studio": (*NOTICES, *(f"models/{actor}{suffix}.glb"
                            for actor in ACTORS for suffix in ("", "-hair", "-closet"))),
    "companions": ("models/miso-maine-coon.glb", "models/dachshund.glb", "miso-gear.glb"),
    "catalog": tuple(f"{kind}-{n}.webp" for kind in ("faces", "closet") for n in (15, 16, 17, 25)) + NOTICES,
}


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_file(folder: Path, name: str) -> Path:
    p = folder / name
    if p.resolve() != p or not p.is_file() or not p.stat().st_size:
        raise ValueError(f"Missing, empty or linked public asset: {name}")
    with p.open("rb") as f:
        head = f.read(12)
    if p.suffix == ".webp":
        valid = head[:4] == b"RIFF" and head[8:] == b"WEBP"
    elif p.suffix == ".glb":
        valid = head[:8] == b"glTF\x02\0\0\0" and int.from_bytes(head[8:], "little") == p.stat().st_size
    else:
        valid = name in NOTICES and "copyright" in p.read_text("utf-8").lower()
    if not valid:
        raise ValueError(f"Unexpected asset format: {name}")
    return p


def build(root: Path, packs, *, output=None, previous=None, budget=BUDGET, shell_bytes=0):
    if not packs or not set(packs) <= PACKS.keys() or not 0 <= shell_bytes < budget:
        raise ValueError("Select known packs and leave space for assets in the budget")
    folder = root.resolve() / "static"
    files, sources = {}, {}
    for name in sorted({name for pack in packs for name in PACKS[pack]}):
        p = check_file(folder, name)
        sha = digest(p)
        files["/static/" + name] = {"bytes": p.stat().st_size, "sha256": sha}
        sources[sha] = p
    manifest = {"schema": 1, "packs": sorted(set(packs)), "files": files}
    index = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode()
    # The cap applies to all referenced content, including reused files.
    total = shell_bytes + len(index) + sum(p.stat().st_size for p in sources.values())
    if total > budget:
        raise ValueError(f"Full raw footprint {total:,} exceeds budget {budget:,}")
    old = set()
    if previous is not None:
        base = json.loads(previous.read_bytes())
        if base.get("schema") != 1:
            raise ValueError("Unknown previous manifest format")
        old = {item["sha256"] for item in base["files"].values()}
    changed = sources.keys() - old
    if output is not None:
        if output.exists() or output.is_symlink():
            raise ValueError("Use a fresh output path for each build")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            pack = Path(tmp) / "pack"
            (pack / "blobs").mkdir(parents=True)
            for sha in sorted(changed):
                copy = pack / "blobs" / sha
                shutil.copyfile(sources[sha], copy)
                if digest(copy) != sha:
                    raise ValueError("Asset changed while staging")
            (pack / "manifest.json").write_bytes(index)
            pack.rename(output)
    return {"files": len(files), "raw_bytes_including_shell": total,
            "shell_bytes": shell_bytes, "budget_bytes": budget,
            "transfer_bytes": len(index) + sum(sources[h].stat().st_size for h in changed),
            "new_blobs": len(changed), "manifest_sha256": hashlib.sha256(index).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Decoded Orysa source tree")
    parser.add_argument("--packs", choices=tuple(PACKS), nargs="+", default=tuple(PACKS))
    parser.add_argument("--budget", type=int, default=BUDGET, help="Full raw size cap, bytes")
    parser.add_argument("--shell-bytes", type=int, default=0, help="Measured native shell allowance")
    parser.add_argument("--output", type=Path, help="New output directory. Omit for a size check")
    parser.add_argument("--previous", type=Path, help="Previous manifest.json for a delta")
    try:
        print(json.dumps(build(**vars(parser.parse_args())), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
