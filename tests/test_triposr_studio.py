"""Local studio protocol tests without a model download or GPU."""
import base64
from http.client import HTTPConnection
from pathlib import Path
import sys
from threading import Thread
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/triposr"))
import studio
sys.path.pop(0)


class LocalStudioTest(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ"):
            self.server = studio.make_server(None)
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, path="/convert", body=b"example", **headers):
        conn = HTTPConnection(self.server.host, timeout=4)
        self.addCleanup(conn.close)
        default = {"Origin": "http://" + self.server.host, "X-Orysa-Item": "approved",
                   "Content-Type": "image/png"}
        conn.request("POST", path, body, default | headers)
        return conn.getresponse()

    def test_only_packaged_avatar_parts(self):
        for name, status in [("body-female.glb", 200), ("top-jacket.glb", 200),
                             ("item-car.glb", 404), ("../studio.py", 404)]:
            conn = HTTPConnection(self.server.host, timeout=4)
            self.addCleanup(conn.close)
            conn.request("GET", "/static/models/" + name)
            response = conn.getresponse()
            self.assertEqual(response.status, status)
            if status == 200:
                self.assertEqual(response.read()[:4], b"glTF")

    @patch.object(studio, "reconstruct")
    def test_reject_before_conversion(self, convert):
        for headers, code in [
            ({"Origin": "https://example.org"}, 403),
            ({"Host": "example.org"}, 403),
            ({"X-Orysa-Item": ""}, 403),
            ({"Content-Type": "text/plain"}, 415),
            ({"Content-Length": str(studio.MAX_SIZE + 1)}, 413),
        ]:
            self.assertEqual(self.post(**headers).status, code)
        with self.server.busy:
            self.assertEqual(self.post().status, 409)
        convert.assert_not_called()

    @patch.object(studio, "reconstruct")
    def test_release_after_failure_and_no_cache(self, convert):
        convert.side_effect = [ValueError("bad image"), (b"glTF", 1, 1)]
        self.assertEqual(self.post().status, 422)
        response = self.post()
        self.assertEqual(response.status, 200)
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertEqual(response.getheader("Content-Type"), "model/gltf-binary")
        self.assertEqual(response.read(), b"glTF")
        self.assertTrue(convert.call_args.args[0].closed)
        self.assertEqual(convert.call_args.args[3], "cpu")
        self.assertIs(convert.call_args.kwargs["loader"], self.server.loader)

    @patch.object(studio, "remote_job")
    def test_private_consent_and_failure(self, send):
        self.server.worker = "private-studio"
        self.assertEqual(self.post().status, 403)
        send.assert_not_called()
        consent = {"X-Orysa-Transfer": "private"}
        send.side_effect = [RuntimeError(), b"glTF"]
        self.assertEqual(self.post(**consent).status, 502)
        self.assertEqual(self.post(**consent).read(), b"glTF")
        send.assert_called_with("private-studio", b"example", False)

    @patch.object(studio, "load_model")
    def test_per_server_model_reuse_and_release(self, load):
        weights = Path("local")
        model = object()
        load.side_effect = [RuntimeError("initial load failed"), model, object()]
        with patch.dict("os.environ"), studio.make_server(weights) as server:
            with self.assertRaises(RuntimeError):
                server.loader(weights, "cpu")
            self.assertIs(server.loader(weights, "cpu"), model)
            self.assertIs(server.loader(weights, "cpu"), model)
            self.assertEqual(load.call_count, 2)
            with studio.make_server(weights) as other:
                self.assertIsNot(other.loader(weights, "cpu"), model)
        self.assertEqual(server.loader.cache_info().currsize, 0)

    @patch.dict("os.environ")
    def test_cuda_requires_local_device(self):
        from unittest.mock import Mock
        torch = Mock()
        with patch.dict(sys.modules, torch=torch):
            torch.cuda.is_available.return_value = False
            with self.assertRaisesRegex(RuntimeError, "CUDA unavailable"):
                studio.make_server(None, device="cuda")
            with self.assertRaises(ValueError):
                studio.make_server(None, worker="private", device="cuda")
            torch.cuda.is_available.return_value = True
            with studio.make_server(None, device="cuda") as server:
                self.assertEqual(server.device, "cuda")

    @patch.object(studio, "remote_job")
    def test_sample_cannot_forward_user_bytes_or_authorize_other_jobs(self, send):
        self.server.worker = "private-studio"
        sample = {"X-Orysa-Transfer": "sample"}
        self.assertEqual(self.post("/sample", b"").status, 403)
        self.assertEqual(self.post("/sample", b"", **{"X-Orysa-Transfer": "private"}).status, 403)
        self.assertEqual(self.post("/sample", b"not a fixture", **sample).status, 400)
        self.assertEqual(self.post("/sample", b"", Origin="https://example.org", **sample).status, 403)
        self.assertEqual(self.post(**sample).status, 403)
        with self.server.busy:
            self.assertEqual(self.post("/sample", b"", **sample).status, 409)
        send.assert_not_called()
        send.return_value = b"glTF"
        self.assertEqual(self.post("/sample", b"", **sample).read(), b"glTF")
        fixture = Path(__file__).resolve().parents[1] / "assets-b64/static/source-jacket.png.b64"
        send.assert_called_once_with("private-studio", base64.b64decode(fixture.read_bytes()), True)
        self.assertEqual(self.post().status, 403)
        send.assert_called_once()

    @patch.object(studio, "reconstruct")
    def test_local_sample_uses_ordinary_inference(self, convert):
        convert.return_value = b"glTF", 1, 1
        self.assertEqual(self.post("/sample", b"", **{"X-Orysa-Transfer": "sample"}).read(), b"glTF")
        self.assertEqual(convert.call_args.args[1:], (None, 96, "cpu", True))
        self.assertTrue(convert.call_args.args[0].closed)

    @patch.object(studio, "reconstruct")
    def test_worker_is_free_before_sending_error_or_success(self, convert):
        convert.side_effect = [ValueError(), RuntimeError(), (b"glTF", 1, 1)]
        reply = studio.Studio.reply
        observed = []

        def record(handler, status, *args):
            observed.append((status, handler.server.busy.locked()))
            return reply(handler, status, *args)

        with patch.object(studio.Studio, "reply", record):
            for expected in (422, 500, 200):
                self.assertEqual(self.post().status, expected)
        self.assertEqual(observed, [(422, False), (500, False), (200, False)])
