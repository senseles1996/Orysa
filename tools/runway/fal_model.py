"""Original fal-model CLI kept for SS27 artists. Use media_jobs.py for both providers."""
import argparse
from pathlib import Path
from media_jobs import run


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("look", type=int, choices=range(1, 8))
    parser.add_argument("--submit-paid-job", action="store_true")
    args = parser.parse_args()
    run("fal", args.look, Path("media-review"), paid=args.submit_paid_job)
