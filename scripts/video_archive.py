"""Single-host outbox for private video copies. No credentials in SQLite or logs."""
import json
import shutil
import tempfile
import time
from pathlib import Path

import media_bucket as storage

MIME = {".mp4": "video/mp4", ".webm": "video/webm", ".jpg": "image/jpeg",
        ".ts": "video/mp2t", ".m3u8": "application/vnd.apple.mpegurl"}


def process_job(conn, root, job, transcode, ffmpeg, ffprobe):
    src = root / job["source_name"]
    if not storage.SOURCE.fullmatch(job["source_name"]):
        raise ValueError("Unexpected upload name")
    path = storage.marker(root, src.stem)
    bucket = storage.bucket_name()
    old = json.loads(path.read_text()) if path.exists() else {}
    if old and (old["bucket"] != bucket or old["source"] != src.name):
        raise ValueError("Storage configuration changed")
    if old.get("ready"):
        # Recover a crash between publishing the verified index and committing status.
        src.unlink(missing_ok=True)
        return "done"

    s3 = storage.client()
    # Keep temporary renditions off /data. Preserve the submitted file on any failure.
    with tempfile.TemporaryDirectory(prefix="orysa-media-") as tmp:
        stage = Path(tmp)
        shutil.copyfile(src, stage / src.name)
        complete = False
        if ffmpeg:
            complete = transcode(conn, job, ffmpeg, ffprobe, uploads=stage) == "done"
        if not complete:
            # Discard partial renditions. A codec failure must not fill the SQLite volume.
            conn.execute("UPDATE media_jobs SET detail=? WHERE id=?",
                         (json.dumps({"renditions": "unavailable"}), job["id"]))
        conn.commit()
        # The verified source doubles as the original in quarantine. Keep moderation frames.
        files = {src.name: stage / src.name}
        if complete:
            # Players request the submitted file or HLS. The intermediate MP4
            # ladder contains the same streams as HLS and stays in scratch.
            for name in (src.stem + ".poster.jpg", src.stem + "-av1.webm"):
                if (stage / name).is_file():
                    files[name] = stage / name
            for item in (stage / (src.stem + "-hls")).glob("*"):
                if item.is_file() and item.suffix in {".ts", ".m3u8"}:
                    files[item.relative_to(stage).as_posix()] = item
            for frame in (stage / "quarantine" / "frames").glob("*.jpg"):
                files[frame.name] = frame
        sizes = {name: p.stat().st_size for name, p in files.items()}
        index = dict(source=src.name, bucket=bucket, ready=False,
                     files={**old.get("files", {}), **sizes})
        storage.write_index(path, index)
        for name, p in files.items():
            storage.put_verified(s3, bucket, storage.key_for(src.stem, name), p,
                                 MIME[p.suffix])
        for unused in index["files"].keys() - sizes.keys():
            s3.delete_object(Bucket=bucket, Key=storage.key_for(src.stem, unused))
        if not conn.execute("SELECT 1 FROM posts WHERE id=? AND image_name=?",
                            (job["post_id"], src.name)).fetchone():
            return "skipped"
        index.update(ready=True, files=sizes)
        storage.write_index(path, index)
        src.unlink(missing_ok=True)
        return "done"


def collect(conn, root):
    # Only delete objects indexed on this volume. Never enumerate a shared bucket.
    directory = root / ".bucket"
    if not directory.exists():
        return
    live = {row[0][:32] for row in conn.execute(
        "SELECT image_name FROM posts WHERE image_name IS NOT NULL "
        "UNION SELECT media_name FROM moderation_evidence "
        "WHERE media_name IS NOT NULL AND datetime(created_at) >= datetime('now','-90 days')")}
    failures = 0
    for path in directory.glob("*.json"):
        if path.stem in live:
            continue
        try:
            record = json.loads(path.read_text())
            src = record["source"]
            if (not storage.SOURCE.fullmatch(src) or src[:32] != path.stem
                    or record["bucket"] != storage.bucket_name()):
                continue
            for name in record["files"]:
                storage.client().delete_object(
                    Bucket=record["bucket"], Key=storage.key_for(path.stem, name))
            path.unlink()
            path.with_suffix(".retry").unlink(missing_ok=True)
        except Exception as exc:
            print("Private media cleanup deferred", type(exc).__name__)
            failures += 1
            if failures >= 5:
                break


def drain(conn, root, transcode, ffmpeg, ffprobe):
    if not storage.enabled_for_new() and not (root / ".bucket").is_dir():
        return
    # Single volume, one writer even while containers overlap during a rollout.
    import fcntl
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".bucket.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if storage.enabled_for_new():
            jobs = conn.execute(
                "SELECT * FROM media_jobs WHERE kind=? AND status='queued' ORDER BY id",
                (storage.JOB_KIND,)).fetchall()
            attempted = 0
            for job in jobs:
                if not storage.SOURCE.fullmatch(job["source_name"]):
                    continue
                retry = storage.marker(root, job["source_name"][:32]).with_suffix(".retry")
                if retry.exists() and time.time() - retry.stat().st_mtime < 900:
                    continue
                attempted += 1
                try:
                    state = process_job(conn, root, job, transcode, ffmpeg, ffprobe)
                    conn.execute("UPDATE media_jobs SET status=? WHERE id=?", (state, job["id"]))
                    conn.commit()
                    retry.unlink(missing_ok=True)
                except Exception as exc:
                    conn.rollback()
                    retry.parent.mkdir(mode=0o700, exist_ok=True)
                    retry.touch()
                    print("Private media retry deferred", job["id"], type(exc).__name__)
                if attempted >= 3:
                    break
        collect(conn, root)
