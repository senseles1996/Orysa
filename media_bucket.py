"""Optional private S3 storage. SQLite and the small object index stay on the volume."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import closing
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

SOURCE = re.compile(r"[a-f0-9]{32}\.(?:mp4|webm)")
JOB_KIND = "video_bucket"


def enabled_for_new():
    return os.environ.get("ORYSA_VIDEO_BUCKET") == "1"


def bucket_name():
    return os.environ["ORYSA_S3_BUCKET"]


@lru_cache(maxsize=1)
def client():
    # No automatic AWS credential discovery, including in dev and CI.
    from boto3.session import Session
    from botocore.config import Config
    endpoint = os.environ["ORYSA_S3_ENDPOINT"].rstrip("/")
    parts = urlsplit(endpoint)
    if (parts.scheme != "https" or not parts.hostname or parts.username or
            parts.password or parts.path or parts.query or parts.fragment):
        raise ValueError("Invalid storage endpoint")
    access = os.environ["ORYSA_S3_ACCESS_KEY_ID"]
    secret = os.environ["ORYSA_S3_SECRET_ACCESS_KEY"]
    if not (bucket_name() and access and secret):
        raise ValueError("Incomplete private storage settings")
    return Session().client(
        "s3", endpoint_url=endpoint, region_name=os.environ["ORYSA_S3_REGION"],
        aws_access_key_id=access, aws_secret_access_key=secret,
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"},
                      connect_timeout=4, read_timeout=20, retries={"total_max_attempts": 2},
                      request_checksum_calculation="when_required",
                      response_checksum_validation="when_required"))


def digest(stream):
    check = hashlib.sha256()
    for chunk in iter(lambda: stream.read(256 * 1024), b""):
        check.update(chunk)
    return check.hexdigest()


def put_verified(s3, bucket, key, path, content_type, expected_sha256=None):
    """Verify the actual bytes, including on services without checksum headers."""
    with path.open("rb") as src:
        sha = digest(src)
        size = src.tell()
        if expected_sha256 is not None and sha != expected_sha256:
            raise ValueError("Source changed")
        src.seek(0)
        s3.put_object(Bucket=bucket, Key=key, Body=src, ContentLength=size,
                      ContentType=content_type)
    response = s3.get_object(Bucket=bucket, Key=key)
    with closing(response["Body"]) as body:
        if response["ContentLength"] != size or digest(body) != sha:
            raise IOError("Storage verification failed")
    return sha


def key_for(stem, name):
    # Constrain reads and cleanup to a single video. The masters prefix is disjoint.
    if (not re.fullmatch("[a-f0-9]{32}", stem) or not name.startswith(stem)
            or not re.fullmatch(r"[a-z0-9.-]+(?:/[a-z0-9.-]+)?", name)
            or ".." in name or "/." in name):
        raise ValueError("Invalid media object")
    return f"video/v1/{stem}/{name}"


def marker(root, stem):
    return root / ".bucket" / (stem + ".json")


def write_index(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


@dataclass(frozen=True)
class StoredVideo:
    bucket: str
    key: str
    size: int

    def open_slice(self, start, length):
        if bucket_name() != self.bucket:
            raise ValueError("Storage configuration changed")
        end = start + length - 1
        result = client().get_object(Bucket=self.bucket, Key=self.key,
                                     Range=f"bytes={start}-{end}")
        if (result["ContentLength"] != length or
                result.get("ContentRange") != f"bytes {start}-{end}/{self.size}"):
            result["Body"].close()
            raise IOError("Unexpected storage range")
        return result["Body"]


def lookup(path):
    """Local lookup only. Called after access checks for playback, also for quota."""
    root = path.parent.parent if path.parent.name.endswith("-hls") else path.parent
    name = path.relative_to(root).as_posix()
    stem = name[:32]
    if not re.fullmatch("[a-f0-9]{32}", stem):
        return None
    try:
        record = json.loads(marker(root, stem).read_text())
        size = record["files"][name]
        bucket = record["bucket"]
        if (record["ready"] is True and type(size) is int and size > 0
                and isinstance(bucket, str) and bucket):
            return StoredVideo(bucket, key_for(stem, name), size)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None
