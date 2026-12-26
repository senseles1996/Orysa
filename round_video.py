"""Bounded conversion for private camera notes. No public media derivatives."""
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import tempfile
import threading

_slots = threading.BoundedSemaphore(2)
_SIZE = 480


@lru_cache(maxsize=1)
def _mask():
    # YUV420 mask for all three planes. Discard even the corners hidden by CSS.
    def plane(size):
        rows = []
        for y in range(size):
            chord = (size - 2) ** 2 - (2 * y + 1 - size) ** 2
            half = math.isqrt(max(0, chord)) // 2
            edge = bytes([255]) * (size // 2 - half)
            rows.append(edge + bytes(2 * half) + edge)
        return b"".join(rows)
    return plane(_SIZE) + 2 * plane(_SIZE // 2)


def container_for(payload):
    """Select only the demuxer. Encoding and track checks decide acceptance.

    Fragmented camera MP4 can use iso6, QuickTime or other ftyp brands.
    The name and MIME type supplied by the device can disagree with the bytes.
    """
    if payload.startswith(b"\x1aE\xdf\xa3") and b"webm" in payload[:256]:
        return "webm"
    if len(payload) >= 16 and payload[4:8] == b"ftyp":
        size = int.from_bytes(payload[:4], "big")
        if 16 <= size <= len(payload):
            return "mp4"
    return None


def encode(payload, container, limit):
    """Return only a newly encoded MP4 with one video and one audio track."""
    if len(payload) < 1024:
        return None
    if not _slots.acquire(blocking=False):
        raise BlockingIOError("Video encoders busy")
    try:
        with tempfile.TemporaryDirectory(prefix="orysa-note-") as directory:
            source, mask, target = (Path(directory) / n for n in ("input", "mask", "note.mp4"))
            source.write_bytes(payload)
            mask.write_bytes(_mask())
            size = f"{_SIZE}x{_SIZE}"
            filters = (
                f"[0:v:0]setpts=PTS-STARTPTS,fps=24,crop=min(iw\\,ih):min(iw\\,ih),scale={_SIZE}:{_SIZE},"
                "setsar=1,format=yuv420p,split[frame][base];"
                "[base]drawbox=color=black:t=fill[black];[frame][black][1:v]maskedmerge[v]"
            )
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-max_alloc", "67108864",
                "-filter_complex_threads", "1", "-protocol_whitelist", "file",
                "-f", "mov" if container == "mp4" else "matroska", "-threads", "2",
                "-i", str(source), "-f", "rawvideo", "-pixel_format", "yuv420p",
                "-video_size", size, "-i", str(mask), "-filter_complex", filters,
                "-map", "[v]", "-map", "0:a:0", "-af", "asetpts=PTS-STARTPTS", "-map_metadata", "-1", "-map_chapters", "-1",
                "-t", "60", "-threads", "2", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "24", "-maxrate", "900k", "-bufsize", "1800k",
                "-c:a", "aac", "-ac", "1", "-ar", "48000", "-b:a", "64k",
                "-movflags", "+faststart", str(target)
            ], timeout=35, check=True, stderr=subprocess.DEVNULL)
            if not 0 < target.stat().st_size <= limit:
                return None
            metadata = subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
                "-of", "json", str(target)
            ], timeout=4, stderr=subprocess.DEVNULL)
            durations = {s["codec_type"]: float(s["duration"]) for s in json.loads(metadata)["streams"]}
            if set(durations) != {"audio", "video"} or not all(.2 <= n <= 60.1 for n in durations.values()):
                return None
            return target.read_bytes(), max(1, round(max(durations.values())))
    except (subprocess.CalledProcessError, KeyError, ValueError):
        return None
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError from exc
    finally:
        _slots.release()
