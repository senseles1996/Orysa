"""Entry point for the single, separate Orysa QA deployment. No production fallback."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

from qa_host import Access
from qa_server import create_lab, sandbox


def require_lab():
    ids = [os.getenv("RAILWAY_" + s + "_ID", "") for s in ("PROJECT", "ENVIRONMENT", "SERVICE")]
    if (hashlib.sha256(":".join(ids).encode()).hexdigest() != "2f58d8b23582cdeab1e6bd1ee1ffeef96652e70b993aaf05992f46738d00e7e4" or
            os.getenv("ORYSA_LAB_ONLY") != "1" or os.getenv("RAILWAY_SERVICE_NAME") != "orysa-lab" or
            os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != "/lab-data"):
        raise SystemExit("Wrong deployment target, service or volume")


def run(directory, access, port, bind="127.0.0.1"):
    sandbox()
    server, _ = create_lab(directory / "qa", port, access=access, bind=bind)
    server.ready = None

    class Handler(server.RequestHandlerClass):
        def _dispatch(self, method):
            if self.path == "/health" and method == "GET":
                body = json.dumps({"lab": True, "storage": server.ready or "starting"}).encode()
                self.send_response(200 if server.ready else 503)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
            super()._dispatch(method)

    server.RequestHandlerClass = Handler
    with server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            stamp = directory / ".canary-confirmed"
            if not stamp.is_file():
                result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--check"],
                    input=json.dumps([server.server_port, access.host, access.key]),
                    capture_output=True, text=True, timeout=60)
                state = result.stdout.strip()
                if result.returncode or state not in ("created", "restored"):
                    raise RuntimeError("Lab startup check failed")
                if state == "restored":
                    stamp.write_text("v1\n")
            else:
                # Testers can freely erase or edit the initial message after
                # the restart check. Do not recreate it or lock them out.
                state = "initialized"
            server.ready = state
            print("Orysa Lab health ready, storage", state, flush=True)
            thread.join()
        finally:
            server.shutdown()


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        from qa_canary import verify
        port, host, key = json.load(sys.stdin)
        print(verify(port, Access(host, key)))
    else:
        require_lab()
        domain = os.getenv("RAILWAY_PUBLIC_DOMAIN") or "unrouted-lab.up.railway.app"
        run(Path("/lab-data"), Access(domain, os.getenv("ORYSA_LAB_KEY", "")),
            int(os.getenv("PORT", "8000")), "0.0.0.0")
