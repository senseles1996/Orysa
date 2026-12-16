"""Loopback Orysa item studio. Never expose this service through a proxy."""
import argparse
import base64
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
from threading import Lock

from item import load_model, reconstruct, verify
from worker import check_host, remote_job

HERE = Path(__file__).resolve().parent
FILES = {
    "/": (HERE / "studio.html", "text/html; charset=utf-8"),
    "/studio.css": (HERE / "studio.css", "text/css"),
    "/face-morphs.js": (HERE.parents[1] / "static/face-morphs.js", "text/javascript"),
    "/studio.js": (HERE / "studio.js", "text/javascript"),
    "/item-cutout.js": (HERE.parents[1] / "static/item-cutout.js", "text/javascript"),
    "/avatar3d.js": (HERE.parents[1] / "static/avatar3d.js", "text/javascript"),
}
# Serve only the packaged wardrobe meshes. Never resolve paths supplied by glTF.
for name in ("body-male", "body-female", "top-tshirt", "top-jacket", "bottoms-jeans",
             "bottoms-skirt", "bottoms-shorts", "shoes", "shoes-boots", "hair-bob",
             "hair-buzz", "hair-long", "hair-short", "hair-ponytail"):
    FILES[f"/static/models/{name}.glb"] = (
        HERE.parents[1] / f"assets-b64/static/models/{name}.glb.b64", "model/gltf-binary")
MAX_SIZE = 10 * 1024 * 1024


class StudioServer(ThreadingHTTPServer):
    def server_close(self):
        super().server_close()
        if hasattr(self, "loader"):
            self.loader.cache_clear()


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
        if not path.is_file():
            return self.reply(404)
        data = path.read_bytes()
        if path.suffix == ".b64":
            data = base64.b64decode(data)
        if self.path == "/" and self.server.worker:
            data = data.replace(b'<html lang="uk">', f'<html lang="uk" data-private="{self.server.worker}">'.encode())
        self.reply(200, data, mime)

    def do_POST(self):
        if (self.path not in ("/convert", "/sample") or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host
                or self.headers.get("X-Orysa-Item") != "approved"):
            return self.reply(403)
        sample = self.path == "/sample"
        if (sample or self.server.worker) and self.headers.get("X-Orysa-Transfer") != ("sample" if sample else "private"):
            return self.reply(403)
        if not sample and self.headers.get_content_type() not in {"image/jpeg", "image/png", "image/webp"}:
            return self.reply(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.reply(400)
        if sample:
            if size or self.headers.get("Transfer-Encoding"):
                return self.reply(400)
        elif not 0 < size <= MAX_SIZE:
            return self.reply(413)
        if not self.server.busy.acquire(blocking=False):
            return self.reply(409)
        try:
            status, data = self.convert(sample, size)
        except RuntimeError:
            status, data = (502 if self.server.worker else 500), b""
        except (ValueError, OSError):
            status, data = 422, b""
        except Exception as error:
            print("Conversion failed:", type(error).__name__, flush=True)
            status, data = 500, b""
        finally:
            # Once a response is visible the client can immediately retry.
            self.server.busy.release()
        self.reply(status, data, "model/gltf-binary" if status == 200 else "text/plain")

    def convert(self, sample, size):
        self.connection.settimeout(30)
        if sample:
            # Fixed application fixture. No browser-supplied paths or image data.
            fixture = HERE.parents[1] / "assets-b64/static/source-jacket.png.b64"
            raw = base64.b64decode(fixture.read_bytes())
        else:
            raw = self.rfile.read(size)
            if len(raw) != size:
                return 400, b""
        solid = sample or self.headers.get("X-Solid") == "1"
        if self.server.worker:
            data = remote_job(self.server.worker, raw, solid)
        else:
            with BytesIO(raw) as source:
                data, _, _ = reconstruct(source, self.server.weights, 96,
                                         self.server.device, solid, loader=self.server.loader)
        return 200, data


def make_server(weights, worker=None, device="cpu"):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    if worker is not None:
        check_host(worker)
    if device not in ("cpu", "cuda") or (worker and device != "cpu"):
        raise ValueError("Select the remote device on the SSH worker")
    if device == "cuda":
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable. Check the NVIDIA driver and PyTorch or select --device cpu.")
    server = StudioServer(("127.0.0.1", 0), Studio)
    # Only weights and the device key are shared across serialized jobs.
    server.loader = lru_cache(maxsize=1)(load_model)
    server.device = device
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
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu",
                        help="Local inference device. Configure SSH devices on the worker.")
    args = parser.parse_args()
    if args.weights:
        verify(args.weights)
    try:
        studio = make_server(args.weights, args.ssh_worker, args.device)
    except (ValueError, RuntimeError) as error:
        parser.error(str(error))
    with studio as server:
        print(f"http://{server.host}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
