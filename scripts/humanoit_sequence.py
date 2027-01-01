"""Local head-motion transfer. Read JSON lines with time_ms and weights on stdin."""
import argparse
import json
from pathlib import Path
import sys

if __package__:
    from .humanoit_inspect import inspect_glb
    from .humanoit_rig import transfer_sequence
else:
    from humanoit_inspect import inspect_glb
    from humanoit_rig import transfer_sequence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    source, target = [inspect_glb(p, rig=True)["rig"] for p in (args.source, args.target)]
    def frames():
        for line in sys.stdin:
            data = json.loads(line)
            yield data["time_ms"], data["weights"]
    for result in transfer_sequence(source, target, frames()):
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError):
        sys.exit("Unable to transfer sequence. Check rig, timestamps and normalized weights.")
