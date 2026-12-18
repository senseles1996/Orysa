"""Convert one artist-reviewed local film for the two fixed Orysa player slots."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

SLOTS = {"feed": "sofia-feed.mp4", "show": "ss27-motion.mp4"}
STATIC = Path(__file__).resolve().parents[2] / "static"


def encode(slot, src, folder, fps=24):
    target = folder / SLOTS[slot]
    if target.exists():
        raise FileExistsError(f"Preserving existing clip {target}")
    src = src.resolve(strict=True)
    if src.is_dir():
        # One contiguous numbered PNG sequence exported by Movie Render Queue.
        frames = sorted(src.glob("*.png"))
        if not frames or len(frames)>fps*60 or any(not f.stem.isdigit() for f in frames):
            raise ValueError("Use a single numbered PNG sequence up to 60 seconds")
        first, width = int(frames[0].stem), len(frames[0].stem)
        if any(f.stem != f"{first+i:0{width}}" for i,f in enumerate(frames)):
            raise ValueError("Missing or inconsistent frame number")
        source = ["-framerate", str(fps), "-start_number", str(first),
                  "-i", str(src / f"%0{width}d.png")]
    else:
        if src.suffix.lower() not in {".mp4", ".mov", ".webm"}:
            raise ValueError("Use MP4, MOV, WebM or a folder of numbered PNG frames")
        source = ["-i", str(src)]
    resize = ("scale=720:1440:force_original_aspect_ratio=increase,crop=720:1440"
              if slot=="feed" else
              "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2")
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        film = Path(tmp)/"review.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
                        *source, "-t", "60", "-map", "0:v:0", "-an", "-sn", "-dn",
                        "-map_metadata", "-1", "-map_chapters", "-1", "-vf", resize+",setsar=1",
                        "-c:v", "libx264", "-threads", "4", "-pix_fmt", "yuv420p", "-crf", "19",
                        "-movflags", "+faststart", str(film)], check=True)
        if not 1024 <= film.stat().st_size <= 24 * 1024 * 1024:
            raise ValueError("Check clip size and duration")
        with film.open("rb") as source, target.open("xb") as out:
            shutil.copyfileobj(source, out)
    return target


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("slot", choices=tuple(SLOTS))
    cli.add_argument("source", type=Path)
    cli.add_argument("--fps", type=int, choices=(24,25,30,48,50,60), default=24)
    cli.add_argument("--reviewed", action="store_true", help="Put the reviewed film in the local app")
    args = cli.parse_args()
    folder = STATIC if args.reviewed else Path("media-review")
    print(encode(args.slot, args.source, folder, args.fps))
