"""Install the pinned multilingual MiniLM ONNX files outside the web root."""
import argparse
import http.client
from pathlib import Path
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from living_minilm import FILES, valid_file


def _download(entry, target):
    revision, size, _ = FILES[entry]
    url = f"https://huggingface.co/{revision}/{entry}"
    # Keep previous files intact on a timeout, truncated transfer or bad digest.
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        temp = Path(scratch) / target.name
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=90) as response, temp.open("wb") as out:
                    remaining = size
                    while chunk := response.read(1024 * 1024):
                        remaining -= len(chunk)
                        if remaining < 0:
                            raise ValueError(f"Oversized MiniLM file: {entry}")
                        out.write(chunk)
                if remaining:
                    raise http.client.IncompleteRead(b"", remaining)
                break
            except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as exc:
                if attempt == 2 or (isinstance(exc, urllib.error.HTTPError) and
                                    exc.code < 500 and exc.code not in {408, 429}):
                    raise
                time.sleep(2 ** attempt)
        if not valid_file(temp, entry):
            raise ValueError(f"MiniLM verification failed: {entry}")
        temp.replace(target)


def install(root):
    root.mkdir(parents=True, exist_ok=True)
    for entry, (_, size, _) in FILES.items():
        target = root / Path(entry).name
        if not valid_file(target, entry):
            _download(entry, target)
        print(f"Verified {entry} ({size} bytes)")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Dedicated local folder for ORYSA_MINILM_DIR")
    install(cli.parse_args().directory)
