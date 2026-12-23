#!/usr/bin/env python3
"""Plan or verify a private GLB archive, one finished file at a time.

    python3 scripts/archive_glb_master.py avatar.glb
    python3 scripts/archive_glb_master.py avatar.glb --upload
    python3 scripts/archive_glb_master.py furniture.glb --prop

Only --upload contacts storage. Keep the source and the JSON receipt.
This tool neither publishes a model nor changes a user's selected avatar.
"""

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_glb_master import inspect_glb


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("master", type=Path)
    parser.add_argument("--prop", action="store_true", help="Allow an item without a skeleton")
    parser.add_argument("--upload", action="store_true",
                        help="Write one object and verify the downloaded bytes")
    args = parser.parse_args(argv)
    if not args.master.is_file():
        parser.error("Expected a local GLB file")
    try:
        report = inspect_glb(args.master, require_rig=not args.prop)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    digest = report["sha256"]
    key = f"masters/v1/{digest}.glb"
    if args.upload:
        try:
            from media_bucket import bucket_name, client, put_verified

            actual = put_verified(client(), bucket_name(), key, args.master,
                                  "model/gltf-binary", expected_sha256=digest)
            if actual != digest:
                raise ValueError("Unexpected verification digest")
        except Exception as exc:
            # SDK exception messages may include private endpoints or credentials.
            print(f"Archive not verified ({type(exc).__name__}). Keep the local master.",
                  file=sys.stderr)
            return 1
    print(json.dumps(dict(report, key=key, status="verified" if args.upload else "planned"),
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
