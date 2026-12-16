"""Verify the optional TURN launcher and ICE options, without contacting a relay."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from direct_pair import check
from group_reconnect import check_recovery
from test_app import Client


def run():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = {**os.environ, "HOST": "127.0.0.1", "PORT": str(port), "WORKERS": "1",
               "DATABASE_PATH": str(Path(tmp) / "test.db"), "UPLOAD_DIR": str(Path(tmp) / "uploads"),
               "TURN_URL": "turn:relay.invalid:3478", "TURN_SHARED_SECRET": "test-only-" * 4}
        server = subprocess.Popen([sys.executable, "turn_server.py"], env=env,
                                  cwd=Path(__file__).resolve().parents[1])
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Test server exited")
                try:
                    if Client(port).request("GET", "/health")[0] == 200:
                        break
                except ConnectionError:
                    pass
                time.sleep(.1)
            else:
                raise TimeoutError("Test server not ready")
            check(port, expect_turn=True)
            check_recovery(port, expect_turn=True)
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    run()
