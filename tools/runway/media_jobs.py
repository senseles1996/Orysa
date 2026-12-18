"""Offline SS27 media generation. Never called by the app, CI, or site visitors."""
import argparse
import importlib
import json
import os
from pathlib import Path
import struct
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

STATIC = Path(__file__).resolve().parents[2] / "static"
TRELLIS = "fal-ai/trellis-2"
KLING = "kling-video/v3.0/std/image-to-video"
HOSTS = {"fal": ("fal.media",), "higgsfield": ("higgsfield.ai", "higgsfield.io", "higgsfield.cloud")}
LIMIT = 64 * 1024 * 1024
PROMPT = (
    "Natural winter fashion portrait of the same adult woman on the mountain. "
    "She exhales in the cold air, blinks once, then turns her chin slightly toward "
    "the sun and back, smiling. The breeze gently lifts individual curls. "
    "Subtle natural movement of shoulders and scarf. Preserve the exact face, "
    "silver jacket and mountains. Locked camera, no zoom, no lettering or cuts."
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def plan(provider, look):
    if provider == "fal":
        return (TRELLIS, STATIC / f"runway-{look}.webp", {"resolution": 1024, "decimation_target": 50000},
                f"candidate-{look}.glb")
    if look != 7:
        raise ValueError("The Higgsfield portrait is for Sofia only")
    return (KLING, STATIC / "sofia-feed.webp",
            {"prompt": PROMPT, "sound": "off", "duration": 5, "multi_shots": False},
            "sofia-feed-candidate.mp4")


def check_glb(data):
    if len(data) < 20 or len(data) > LIMIT:
        raise ValueError("Unexpected GLB size")
    magic, version, size, length, chunk = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, chunk) != (b"glTF", 2, len(data), b"JSON") or 20 + length > size:
        raise ValueError("Malformed GLB header")
    doc = json.loads(data[20:20+length])
    if not doc.get("meshes") or not doc.get("buffers"):
        raise ValueError("Empty 3D candidate")
    if any("uri" in x for x in doc["buffers"] + doc.get("images", [])):
        raise ValueError("Only self-contained GLB files are accepted")


def download(provider, url, output):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.port not in (443, None) or parts.username is not None
            or not any(parts.hostname == h or (parts.hostname or "").endswith("." + h)
                       for h in HOSTS[provider])):
        raise ValueError("Review this result directly in the provider dashboard")
    with build_opener(NoRedirect()).open(url, timeout=120) as response:
        binary = response.read(LIMIT + 1)
    if len(binary) > LIMIT:
        raise ValueError("Media exceeded the 64 MiB download limit")
    if provider == "fal":
        check_glb(binary)
    elif binary[4:8] != b"ftyp":
        raise ValueError("Expected an MP4 result")
    with output.open("xb") as file:
        file.write(binary)


def run(provider, look, folder, paid=False, resume=False):
    model, photo, args, name = plan(provider, look)
    if not photo.is_file():
        raise ValueError("Missing local campaign image")
    if not paid and not resume:
        print("Dry run. No network requests or charges.", photo.name, model, args, name)
        return
    if not os.getenv("FAL_KEY" if provider == "fal" else "HF_KEY"):
        raise ValueError("Connect the provider in the build environment first")
    module = importlib.import_module(provider + "_client")
    output = folder / name
    if output.exists():
        raise ValueError("Review the existing result before making a new one")
    job = output.with_suffix(".request")
    if resume:
        request_id = job.read_text().strip()
        if not request_id:
            raise ValueError("Unconfirmed request. Check provider history before retrying.")
    else:
        folder.mkdir(parents=True, exist_ok=True)
        # Create an exclusive receipt before any network call. A crash can't cause
        # a second submission just because the first download did not finish.
        with job.open("x") as receipt:
            args["image_url"] = module.upload_file(str(photo))
            if provider == "higgsfield":
                args["last_image_url"] = args["image_url"]
            request_id = module.submit(model, arguments=args).request_id
            receipt.write(request_id)
    result = (module.result(model, request_id) if provider == "fal"
              else module.result(request_id=request_id))
    field = "model_glb" if provider == "fal" else "video"
    download(provider, result[field]["url"], output)
    print("Ready for review:", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=tuple(HOSTS))
    parser.add_argument("--look", choices=range(1,8), type=int, default=7)
    parser.add_argument("--output", type=Path, default=Path("media-review"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--submit-paid-job", action="store_true")
    mode.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        run(args.provider, args.look, args.output, args.submit_paid_job, args.resume)
    except (ValueError, FileExistsError, FileNotFoundError) as exc:
        parser.error(str(exc))
    except Exception as exc:
        # Provider exceptions can contain temporary media URLs.
        parser.error(f"{type(exc).__name__}. Check the job history before resuming.")


if __name__ == "__main__":
    main()
