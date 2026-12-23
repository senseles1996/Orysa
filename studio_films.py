"""Approved Watch shorts. Playback uses packaged files, private copies verify storage."""
from dataclasses import dataclass
import json
from pathlib import Path
import time

import media_bucket


@dataclass(frozen=True)
class Film:
    uk: str
    en: str
    author: str = "Orysa Studio"
    source: str = ""
    sha256: str = ""


NPS = "https://www.nps.gov/media/video/view.htm?id="
CREDIT = "NPS / Neal Herbert"
FILMS = {
    "pearl-orbit": Film("Перлинна орбіта", "Pearl orbit",
                        sha256="2ffd436e9c1fc7679697b3013fea12750e7492a8abb648292bfaef227f6d2533"),
    "sawmill-geyser": Film("Виверження гейзера Сомілл у Єллоустоні", "Sawmill Geyser erupts in Yellowstone",
                           CREDIT, NPS + "7D9426C2-155D-451F-67C4F10DB688CCF4",
                           "ee6a29a8f4be351d88cb72daff1e72c434798b00ace2f3c39b47509b2b0c36d8"),
    "midnight-inlet": Film("Ніч над гірським озером", "Midnight on the mountain lake",
                           sha256="de5cdc7dec9bf806aa924a019b8ee4fafae57720246a9ea94f71e807d68519c3"),
    "snow-bison": Film("Бізон у снігах Єллоустона", "Bison in the Yellowstone snow",
                       CREDIT, NPS + "14E3D80F-155D-451F-676BF3AD738C2247",
                       "feeb6536772bdee090aeffd49fe439623e58ddf74178e4d6be73e0ffec935b6f"),
    "solar-pulse": Film("Спалах на Сонці", "Solar flare", "NASA/SDO", "https://svs.gsfc.nasa.gov/14701/"),
    "steam-at-dusk": Film("Єллоустон на заході сонця", "Yellowstone at sunset",
                          CREDIT, NPS + "7FA88D51-155D-451F-679C3AC98129553F",
                          "5356c2104264a6c2e26814e1f4d6fcada0222a9f89acf5de080efef4155e9d12"),
    "northern-lights": Film("Північне сяйво", "Northern Lights"),
    "lunar-passage": Film("Зворотний бік Місяця", "Far side of the Moon",
                          "NASA Goddard", "https://svs.gsfc.nasa.gov/14938/"),
    "sofia-feed": Film("Силует у русі", "Silhouette in motion"),
}

ARCHIVE = {slug: film.sha256 for slug, film in FILMS.items() if film.sha256}
STATIC = Path(__file__).resolve().parent / "static"


def _receipt(root):
    try:
        receipt = json.loads((Path(root) / ".studio-verified.json").read_text())
        if (isinstance(receipt, dict) and receipt.get("bucket") == media_bucket.bucket_name()
                and isinstance(receipt.get("files"), dict)
                and isinstance(receipt.get("checked"), (int, float))):
            return receipt
    except (OSError, ValueError, KeyError):
        pass
    return {"files": {}, "checked": 0}


def recently_verified(root):
    if not root or not media_bucket.enabled_for_new():
        return False
    receipt = _receipt(root)
    return receipt["files"] == ARCHIVE and 0 <= time.time() - receipt["checked"] < 7200


def sync_archive(root):
    """Inside the media worker only. No S3 calls on /ready or on studio playback."""
    if not media_bucket.enabled_for_new():
        return
    root = Path(root)
    receipt = _receipt(root)
    if receipt["files"] == ARCHIVE and 0 <= time.time() - receipt["checked"] < 3600:
        return
    retry = root / ".studio-retry"
    if retry.exists() and time.time() - retry.stat().st_mtime < 300:
        return
    try:
        bucket = media_bucket.bucket_name()
        s3 = media_bucket.client()
        files = dict(receipt["files"])
        index = root / ".studio-verified.json"
        for slug, sha in ARCHIVE.items():
            path = STATIC / (slug + ".mp4")
            key = f"studio/v1/{slug}/{sha}.mp4"
            # Use the post playback range path. Repair only confirmed missing objects.
            stored = media_bucket.StoredVideo(bucket, key, path.stat().st_size)
            body = None
            if files.get(slug) == sha:
                try:
                    body = stored.open_slice(4, 4)
                except Exception as exc:
                    code = getattr(exc, "response", {}).get("Error", {}).get("Code")
                    if code not in ("NoSuchKey", "NotFound", "404"):
                        raise
            fresh = body is None
            if fresh:
                media_bucket.put_verified(s3, bucket, key, path, "video/mp4", expected_sha256=sha)
                body = stored.open_slice(4, 4)
            try:
                if body.read() != b"ftyp":
                    raise IOError("Unexpected MP4 header")
            finally:
                body.close()
            if fresh:
                files[slug] = sha
                media_bucket.write_index(index, dict(bucket=bucket, files=files, checked=0))
        media_bucket.write_index(index, dict(bucket=bucket, files=ARCHIVE, checked=int(time.time())))
        retry.unlink(missing_ok=True)
        print("Verified private studio videos", len(ARCHIVE))
    except Exception as exc:
        retry.touch()
        print("Studio archive verification deferred", type(exc).__name__)
