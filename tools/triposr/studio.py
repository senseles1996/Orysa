"""Loopback Orysa item studio. Never expose this service through a proxy."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
from threading import Lock

from item import reconstruct, verify
from worker import check_host, remote_job

HERE = Path(__file__).resolve().parent
FILES = {
    "/": (HERE / "studio.html", "text/html; charset=utf-8"),
    "/studio.css": (HERE / "studio.css", "text/css"),
    "/studio.js": (HERE / "studio.js", "text/javascript"),
    "/item-cutout.js": (HERE.parents[1] / "static/item-cutout.js", "text/javascript"),
    "/avatar3d.js": (HERE.parents[1] / "static/avatar3d.js", "text/javascript"),
}
MAX_SIZE = 10 * 1024 * 1024


class Studio(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; "
                         "img-src blob:; connect-src 'self' blob:; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.reply(403)
        if self.path not in FILES:
            return self.reply(404)
        path, mime = FILES[self.path]
        data = path.read_bytes()
        if self.path == "/" and self.server.worker:
            data = data.replace(b'<html lang="uk">', f'<html lang="uk" data-private="{self.server.worker}">'.encode())
        self.reply(200, data, mime)

    def do_POST(self):
        if (self.path != "/convert" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host
                or self.headers.get("X-Orysa-Item") != "approved"):
            return self.reply(403)
        if self.server.worker and self.headers.get("X-Orysa-Transfer") != "private":
            return self.reply(403)
        if self.headers.get_content_type() not in {"image/jpeg", "image/png", "image/webp"}:
            return self.reply(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.reply(400)
        if not 0 < size <= MAX_SIZE:
            return self.reply(413)
        if not self.server.busy.acquire(blocking=False):
            return self.reply(409)
        try:
            self.connection.settimeout(30)
            raw = self.rfile.read(size)
            if len(raw) != size:
                return self.reply(400)
            solid = self.headers.get("X-Solid") == "1"
            if self.server.worker:
                data = remote_job(self.server.worker, raw, solid)
            else:
                with BytesIO(raw) as source:
                    data, _, _ = reconstruct(source, self.server.weights, 96, "cpu", solid)
        except RuntimeError:
            return self.reply(502 if self.server.worker else 500)
        except (ValueError, OSError):
            return self.reply(422)
        except Exception as error:
            print("Conversion failed:", type(error).__name__, flush=True)
            return self.reply(500)
        finally:
            self.server.busy.release()
        self.reply(200, data, "model/gltf-binary")


def make_server(weights, worker=None):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    if worker is not None:
        check_host(worker)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Studio)
    server.host = f"127.0.0.1:{server.server_port}"
    server.worker = worker
    server.weights = weights
    server.busy = Lock()
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--weights", type=Path)
    mode.add_argument("--ssh-worker", type=check_host, help="Trusted host alias configured in SSH")
    args = parser.parse_args()
    if args.weights:
        verify(args.weights)
    with make_server(args.weights, args.ssh_worker) as server:
        print(f"http://{server.host}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
