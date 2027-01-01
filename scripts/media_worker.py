#!/usr/bin/env python3
"""Воркер media_jobs, відео етап 2 (помічник №28).

Для кожного відео:
1. Карантин оригіналу: копія в uploads/quarantine/ (не віддається
   через /media — serve_media приймає лише згенеровані імена в корені).
2. Кадри для модерації: початок/середина/кінець у quarantine/frames/,
   їхні SHA-256 у media_jobs.detail — гачок для хеш-матчингу
   (PhotoDNA/Safer) перед публічним запуском.
3. Драбина якостей H.264: 270p/480p/720p без апскейлу + HLS master
   плейлист із варіантами; постер.
4. AV1 (libsvtav1) лише для хітів: like_count >= AV1_MIN_LIKES
   (типово 1000) — AV1 дорогий в енкоді, дешевий у трафіку.
Без ffmpeg завдання позначається skipped — оригінал віддається як є.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import video_archive
import media_bucket
import studio_films

DB = os.environ.get("DATABASE_PATH", "orysa.db")
UPLOADS = Path(os.environ.get("UPLOAD_DIR", "uploads"))
AV1_MIN_LIKES = int(os.environ.get("AV1_MIN_LIKES", "1000"))
LADDER = (270, 480, 720)


def plan_ladder(source_height: int | None) -> list[int]:
    """Якості без апскейлу; невідома висота — лише 480p."""
    if not source_height:
        return [480]
    heights = [h for h in LADDER if h <= source_height]
    return heights or [source_height]


def frame_times(duration: float | None) -> list[float]:
    if not duration or duration <= 0:
        return [0.0]
    return [round(duration * f, 2) for f in (0.05, 0.5, 0.95)]


def probe(ffprobe: str, src: Path) -> tuple[int | None, float | None]:
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=height:format=duration",
             "-of", "json", str(src)],
            capture_output=True, text=True, timeout=60).stdout
        data = json.loads(out)
        height = data["streams"][0].get("height")
        duration = float(data["format"]["duration"])
        return height, duration
    except Exception:
        return None, None


def run(ffmpeg: str, args: list[str]) -> bool:
    # $5 сервер: один потік і таймаут, щоб ffmpeg не забирав весь vCPU
    # і не вішав воркер назавжди на битому файлі.
    try:
        return subprocess.run(
            [ffmpeg, "-threads", "1", *args],
            capture_output=True, timeout=600).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def process(conn, job, ffmpeg: str, ffprobe: str | None, *, uploads=None) -> str:
    src = (uploads or UPLOADS) / job["source_name"]
    if not src.exists():
        return "skipped"
    stem = src.stem
    detail: dict = {}

    # 1. Карантин оригіналу.
    quarantine = src.parent / "quarantine"
    quarantine.mkdir(exist_ok=True)
    q_copy = quarantine / src.name
    if not q_copy.exists():
        shutil.copy2(src, q_copy)
    detail["quarantine"] = q_copy.name

    height, duration = (probe(ffprobe, src) if ffprobe else (None, None))
    detail["source_height"] = height
    detail["duration"] = duration

    # 2. Кадри для модерації + хеші.
    frames_dir = quarantine / "frames"
    frames_dir.mkdir(exist_ok=True)
    frame_hashes = []
    for index, at in enumerate(frame_times(duration)):
        frame = frames_dir / f"{stem}-f{index}.jpg"
        if run(ffmpeg, ["-y", "-ss", str(at), "-i", str(src),
                        "-frames:v", "1", "-q:v", "5", str(frame)]) \
                and frame.exists():
            frame_hashes.append(
                hashlib.sha256(frame.read_bytes()).hexdigest())
    detail["frame_hashes"] = frame_hashes

    # 3. Постер + драбина + HLS варіанти й master.
    ok = run(ffmpeg, ["-y", "-i", str(src), "-frames:v", "1",
                      "-q:v", "4", str(src.with_suffix(".poster.jpg"))])
    hls_dir = src.with_name(stem + "-hls")
    hls_dir.mkdir(exist_ok=True)
    variants = []
    for target in plan_ladder(height):
        small = src.with_name(f"{stem}-{target}p.mp4")
        # Encode once per quality. Remux that stream for HLS with aligned keyframes.
        if not run(ffmpeg, ["-y", "-i", str(src), "-vf", f"scale=-2:{target}",
                            "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p",
                            "-force_key_frames", "expr:gte(t,n_forced*4)",
                            "-preset", "veryfast", "-c:a", "aac",
                            "-movflags", "+faststart", str(small)]):
            ok = False
            continue
        playlist = hls_dir / f"{target}p.m3u8"
        if run(ffmpeg, ["-y", "-i", str(small), "-c", "copy",
                        "-hls_time", "4", "-hls_playlist_type", "vod",
                        "-hls_segment_filename", str(hls_dir / f"seg{target}-%03d.ts"),
                        str(playlist)]) and playlist.is_file():
            variants.append(target)
        else:
            ok = False
    if variants:
        master = ["#EXTM3U", "#EXT-X-VERSION:3"]
        bandwidth = {270: 400_000, 480: 900_000, 720: 1_800_000}
        for target in variants:
            # RESOLUTION is optional. A fixed 16:9 declaration breaks portrait clips.
            master.append(f"#EXT-X-STREAM-INF:BANDWIDTH={bandwidth.get(target, 900_000)}")
            master.append(f"{target}p.m3u8")
        (hls_dir / "master.m3u8").write_text("\n".join(master) + "\n")
        # Сумісність зі старим шляхом index.m3u8.
        shutil.copy2(hls_dir / f"{variants[len(variants) // 2]}p.m3u8",
                     hls_dir / "index.m3u8")
    detail["ladder"] = variants

    # 4. AV1 лише для хітів.
    likes = 0
    if job["post_id"]:
        row = conn.execute(
            "SELECT like_count FROM posts WHERE id = ?",
            (job["post_id"],)).fetchone()
        likes = row[0] if row else 0
    detail["like_count"] = likes
    if likes >= AV1_MIN_LIKES:
        av1 = src.with_name(f"{stem}-av1.webm")
        if run(ffmpeg, ["-y", "-i", str(src), "-vf", "scale=-2:720",
                        "-c:v", "libsvtav1", "-preset", "8",
                        "-c:a", "libopus", str(av1)]):
            detail["av1"] = av1.name

    conn.execute(
        "UPDATE media_jobs SET detail = ? WHERE id = ?",
        (json.dumps(detail), job["id"]))
    return "done" if ok else "failed"


def reclaim_idle_wal(conn, db):
    """Only checkpoint an oversized WAL when SQLite can do so without waiting."""
    wal = Path(str(db) + "-wal")
    if conn.in_transaction:
        return
    try:
        before = wal.stat().st_size
        if before <= 2 * 1024 * 1024:
            return
        previous = int(conn.execute("PRAGMA busy_timeout").fetchone()[0])
        try:
            conn.execute("PRAGMA busy_timeout=0")
            busy, _, _ = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        finally:
            conn.execute(f"PRAGMA busy_timeout={previous}")
        if not busy:
            print("SQLite WAL reclaimed bytes", max(0, before - wal.stat().st_size))
    except (sqlite3.Error, OSError):
        return


def main() -> int:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    # detail може бути відсутня в старій базі — додаємо обережно.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(media_jobs)")}
    if columns and "detail" not in columns:
        conn.execute(
            "ALTER TABLE media_jobs ADD COLUMN detail TEXT NOT NULL DEFAULT ''")
    jobs = conn.execute(
        "SELECT * FROM media_jobs WHERE status='queued' AND kind != ? ORDER BY id LIMIT 20",
        (media_bucket.JOB_KIND,)
    ).fetchall()
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    for job in jobs:
        if not ffmpeg:
            status = "skipped"
        else:
            conn.execute(
                "UPDATE media_jobs SET status='processing' WHERE id=?",
                (job["id"],))
            conn.commit()
            try:
                status = process(conn, job, ffmpeg, ffprobe)
            except Exception:
                status = "failed"
        conn.execute("UPDATE media_jobs SET status=? WHERE id=?",
                     (status, job["id"]))
    conn.commit()
    video_archive.drain(conn, UPLOADS, process, ffmpeg, ffprobe)
    reclaim_idle_wal(conn, DB)
    conn.close()
    studio_films.sync_archive(UPLOADS)
    print(f"оброблено завдань: {len(jobs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
