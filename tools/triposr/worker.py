"""One private TripoSR job over stdio. No listener, image paths or public API."""
import argparse
from contextlib import redirect_stdout
from io import BytesIO
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

from item import reconstruct

MAX_INPUT = 5 * 1024 * 1024
MAX_OUTPUT = 8 * 1024 * 1024


def check_png(data):
    if (not 33 <= len(data) <= MAX_INPUT or data[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
            or not all(0 < n <= 1024 for n in struct.unpack(">II", data[16:24]))):
        raise ValueError("Expected a PNG up to 1024 px")


def run_job(stream, weights, device):
    mode = stream.read(1)
    if mode not in (b"0", b"1"):
        raise ValueError("Missing mode")
    raw = stream.read(MAX_INPUT + 1)
    check_png(raw)
    with BytesIO(raw) as source, redirect_stdout(sys.stderr):
        data, _, _ = reconstruct(source, weights, 96, device, mode == b"1")
    if len(data) > MAX_OUTPUT:
        raise ValueError("GLB too large")
    return data


def check_host(host):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", host):
        raise ValueError("Expected an SSH config alias")
    return host


def remote_job(host, raw, solid):
    check_host(host)
    check_png(raw)
    command = ["ssh", "-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
               "-oClearAllForwardings=yes", "-oForwardAgent=no", "-oConnectTimeout=10",
               host, "orysa-triposr"]
    try:
        result = subprocess.run(command, input=(b"1" if solid else b"0") + raw,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=240, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("Private worker unavailable") from exc
    data = result.stdout
    if (not 20 <= len(data) <= MAX_OUTPUT or data[:8] != b"glTF\x02\0\0\0"
            or int.from_bytes(data[8:12], "little") != len(data)):
        raise RuntimeError("Invalid worker response")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.stdout.buffer.write(run_job(sys.stdin.buffer, args.weights, args.device))
