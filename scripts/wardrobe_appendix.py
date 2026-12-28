"""Exact, offline reconstruction of the shared wardrobe GLBs.

The separately tracked original actor closets remain unchanged. A ZIP of
content-addressed aligned BIN spans and exact final GLB headers avoids
shipping a duplicate of each existing model or of common fabric textures.
Only the Python standard library is required in production.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

ACTORS = ("marta", "solomiia", "denys", "maksym")
DIRECTORY = Path("assets-b64/wardrobe-appendix")
CHUNK_SIZE = 280_000  # multiple of four; connector-safe text request size


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked(data: bytes, expected: str, description: str) -> bytes:
    actual = digest(data)
    if actual != expected:
        raise ValueError(f"{description}: SHA-256 mismatch ({actual} != {expected})")
    return data


def glb_parts(raw: bytes):
    """Return the exact header (through the BIN chunk header), JSON and BIN."""
    if len(raw) < 28:
        raise ValueError("Truncated GLB")
    magic, version, total, n, tag = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, total, tag) != (b"glTF", 2, len(raw), b"JSON") or n % 4:
        raise ValueError("Invalid GLB JSON header")
    offset = 20 + n
    if offset + 8 > len(raw):
        raise ValueError("Truncated GLB BIN header")
    size, tag = struct.unpack_from("<I4s", raw, offset)
    if tag != b"BIN\0" or offset + 8 + size != len(raw) or size % 4:
        raise ValueError("Invalid GLB BIN chunk")
    doc = json.loads(raw[20:offset])
    return raw[:offset + 8], doc, raw[offset + 8:]


def original_bytes(root: Path, actor: str) -> bytes:
    """Read the original *tracked* b64 parts, never a mutable decoded GLB."""
    if actor not in ACTORS:
        raise ValueError(f"Unknown wardrobe actor {actor}")
    prefix = root / "assets-b64/static/models"
    parts = sorted(prefix.glob(f"{actor}-closet.glb.b64.part*"))
    if not parts or any(p.name != f"{actor}-closet.glb.b64.part{i:03}"
                        for i, p in enumerate(parts, 1)):
        raise ValueError(f"Missing or non-contiguous original wardrobe parts: {actor}")
    return base64.b64decode(b"".join(p.read_bytes() for p in parts), validate=True)


class Appendix:
    """Validated collection pack. Reconstruct one or all exact final assets."""

    def __init__(self, root: Path):
        self.root = root
        directory = root / DIRECTORY
        self.manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        m = self.manifest
        if m["format"] != 1 or set(m["actors"]) != set(ACTORS):
            raise ValueError("Unsupported or incomplete wardrobe appendix")
        count = m["chunk_count"]
        paths = sorted(directory.glob("appendix.part*.b64txt"))
        expected = [f"appendix.part{i:03}.b64txt" for i in range(1, count + 1)]
        if [p.name for p in paths] != expected:
            raise ValueError("Missing or extra wardrobe appendix chunks")
        payload = base64.b64decode(b"".join(p.read_bytes() for p in paths), validate=True)
        checked(payload, m["archive_sha256"], "wardrobe appendix archive")
        if len(payload) != m["archive_bytes"]:
            raise ValueError("Wrong wardrobe appendix archive length")
        self.archive = zipfile.ZipFile(io.BytesIO(payload))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.archive.close()

    def reconstruct(self, actor: str, original: bytes | None = None) -> bytes:
        if actor not in ACTORS:
            raise ValueError(f"Unknown wardrobe actor {actor}")
        m = self.manifest["actors"][actor]
        if original is None:
            original = original_bytes(self.root, actor)
        checked(original, m["base_sha256"], f"{actor} original closet")
        _, _, original_bin = glb_parts(original)
        header = checked(self.archive.read(f"headers/{actor}.bin"), m["header_sha256"],
                         f"{actor} wardrobe GLB header")
        tail = bytearray()
        for sha in m["segments"]:
            tail.extend(checked(self.archive.read(f"segments/{sha}"), sha,
                                f"{actor} wardrobe BIN segment"))
        result = header + original_bin + tail
        if len(result) != m["result_bytes"]:
            raise ValueError(f"{actor}: wrong reconstructed GLB length")
        result = checked(result, m["result_sha256"], f"{actor} reconstructed closet")
        glb_parts(result)
        return result


def restore_shared_wardrobe(root: Path):
    """Replace decoded originals with validated extensions; fail closed on mismatch."""
    with Appendix(root) as pack:
        # Rebuild/validate every asset before touching decoded files.
        final = {actor: pack.reconstruct(actor) for actor in ACTORS}
    for actor, raw in final.items():
        target = root / "static/models" / f"{actor}-closet.glb"
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + ".appendix.tmp")
        temporary.write_bytes(raw)
        temporary.replace(target)


def make_pack(root: Path, generated: Path, output: Path):
    """Create the pack from unmodified tracked base parts + exact generated GLBs."""
    entries: dict[str, bytes] = {}
    actors = {}
    for actor in ACTORS:
        original = original_bytes(root, actor)
        result = (generated / f"{actor}-closet.glb").read_bytes()
        _, old_doc, old_bin = glb_parts(original)
        header, doc, bin_data = glb_parts(result)
        if not bin_data.startswith(old_bin):
            raise ValueError(f"{actor}: original BIN is not a prefix of new closet")
        views = doc["bufferViews"][len(old_doc["bufferViews"]):]
        if doc["bufferViews"][:len(old_doc["bufferViews"])] != old_doc["bufferViews"]:
            raise ValueError(f"{actor}: original buffer views changed")
        segments = []
        cursor = len(old_bin)
        # Each new buffer view begins on an aligned offset. Include its exact
        # padding bytes to reconstruct the original generated BIN verbatim.
        for view in views:
            begin = view["byteOffset"]
            end = begin + (view["byteLength"] + 3) // 4 * 4
            if view["buffer"] != 0 or begin != cursor or end > len(bin_data):
                raise ValueError(f"{actor}: unsupported noncontiguous appended BIN spans")
            blob = bin_data[begin:end]
            sha = digest(blob)
            entries.setdefault(f"segments/{sha}", blob)
            segments.append(sha)
            cursor = end
        if cursor != len(bin_data):
            raise ValueError(f"{actor}: unexplained trailing BIN bytes")
        entries[f"headers/{actor}.bin"] = header
        actors[actor] = {
            "base_sha256": digest(original),
            "result_sha256": digest(result),
            "result_bytes": len(result),
            "header_sha256": digest(header),
            "segments": segments,
        }
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, blob in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, blob, compresslevel=9)
    payload = archive.getvalue()
    encoded = base64.b64encode(payload)
    chunks = [encoded[i:i + CHUNK_SIZE] for i in range(0, len(encoded), CHUNK_SIZE)]
    output.mkdir(parents=True, exist_ok=True)
    for old in output.glob("appendix.part*.b64txt"):
        old.unlink()
    for i, chunk in enumerate(chunks, 1):
        (output / f"appendix.part{i:03}.b64txt").write_bytes(chunk)
    manifest = {
        "format": 1,
        "archive_sha256": digest(payload),
        "archive_bytes": len(payload),
        "chunk_count": len(chunks),
        "actors": actors,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(entries)} unique entries, ZIP {len(payload):,} bytes, "
          f"text {len(encoded):,} bytes in {len(chunks)} parts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--generated", type=Path, required=True)
    args = parser.parse_args()
    make_pack(args.root, args.generated, args.root / DIRECTORY)
    with Appendix(args.root) as pack:
        for actor in ACTORS:
            assert pack.reconstruct(actor) == (args.generated / f"{actor}-closet.glb").read_bytes()
    print("All reconstructions byte-identical")


if __name__ == "__main__":
    main()
