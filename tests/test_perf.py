"""Продуктивність етап 2: прагми SQLite, кеш статики, ETag/304."""

import gzip
import hashlib
import http.client
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class PerfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.db")
        self.server = social_app.make_server("127.0.0.1", 0, self.db)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get(self, path, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request("GET", path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read()
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, hdrs, body

    def test_sqlite_pragmas(self):
        with social_app.connect(self.db) as conn:
            self.assertEqual(
                conn.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            self.assertEqual(
                conn.execute("PRAGMA synchronous").fetchone()[0], 1)  # NORMAL
            self.assertEqual(
                conn.execute("PRAGMA temp_store").fetchone()[0], 2)  # MEMORY
            self.assertLess(
                conn.execute("PRAGMA cache_size").fetchone()[0], 0)

    def test_versioned_static_urls(self):
        status, _, body = self.get("/")
        self.assertEqual(status, 200)
        text = body.decode("utf-8", "replace")
        version = social_app.static_version()
        self.assertIn(f"/static/arrival.css?v={version}", text)
        self.assertIn(f"/static/arrival.js?v={version}", text)
        status, _, body = self.get("/?feed=all")
        self.assertEqual(status, 200)
        text = body.decode("utf-8", "replace")
        self.assertIn(f"/static/styles.css?v={version}", text)
        self.assertIn(f"/static/app.js?v={version}", text)
        self.assertIn('rel="preload" as="script"', text)
        # Версіонований URL віддається як звичайна статика.
        status, _, _ = self.get(f"/static/app.js?v={version}")
        self.assertEqual(status, 200)

    def test_static_cache_and_304(self):
        status, headers, body = self.get("/static/styles.css")
        self.assertEqual(status, 200)
        self.assertIn("stale-while-revalidate", headers["cache-control"])
        etag = headers["etag"]
        # Другий запит — з кешу в пам'яті, той самий ETag і тіло.
        status2, headers2, body2 = self.get("/static/styles.css")
        self.assertEqual((status2, headers2["etag"], body2),
                         (200, etag, body))
        self.assertTrue(social_app.SocialHandler._static_cache)
        status3, _, body3 = self.get("/static/styles.css",
                                     {"If-None-Match": etag})
        self.assertEqual(status3, 304)
        self.assertEqual(body3, b"")
        # ETag gzip-варіанта теж валідний для умовного запиту.
        status4, _, _ = self.get(
            "/static/styles.css",
            {"If-None-Match": etag[:-1] + '-gz"'})
        self.assertEqual(status4, 304)

    def test_versioned_static_immutable_and_csp(self):
        version = social_app.static_version()
        status, headers, _ = self.get(f"/static/app.js?v={version}")
        self.assertEqual(status, 200)
        self.assertIn("immutable", headers["cache-control"])
        self.assertIn("max-age=31536000", headers["cache-control"])
        # Чужа версія не отримує immutable: вміст міг змінитися.
        _, headers2, _ = self.get("/static/app.js?v=deadbeef")
        self.assertNotIn("immutable", headers2["cache-control"])
        csp = headers["content-security-policy"]
        self.assertIn("object-src 'none'", csp)
        self.assertIn("frame-src 'none'", csp)


if __name__ == "__main__":
    unittest.main()

class GlbGzipTest(unittest.TestCase):
    def test_glb_in_gzip_types(self):
        src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
        self.assertIn('"model/gltf-binary"', src)

class GzipKeyTest(unittest.TestCase):
    def test_static_gzip_uses_etag_key_and_variant(self):
        # Аудит: кеш gzip хешував усе тіло бандла на кожен запит,
        # а ETag стисненого й identity варіантів збігався.
        app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
        self.assertIn("gzip_key=etag", app)
        self.assertIn("key = gzip_key or hashlib.blake2b(", app)
        self.assertIn("'-gz\"'", app)


class GzipNegotiationTest(PerfTest):
    def test_wasm_transfer_and_variant_revalidation(self):
        # Tracked module is available even without decoding the vision models.
        path = "/static/tfjs-backend-wasm.wasm"
        status, plain, data = self.get(path, {"Accept-Encoding": "gzip;q=0"})
        self.assertEqual(status, 200)
        self.assertEqual(data[:4], b"\0asm")
        self.assertNotIn("content-encoding", plain)
        status, zipped, payload = self.get(path, {"Accept-Encoding": "gzip"})
        self.assertEqual(status, 200)
        self.assertEqual(zipped["content-type"], "application/wasm")
        self.assertEqual(zipped.get("content-encoding"), "gzip")
        self.assertLess(len(payload), len(data))
        self.assertEqual(gzip.decompress(payload), data)
        self.assertNotEqual(plain["etag"], zipped["etag"])
        for encoding, selected, other in (("gzip", zipped, plain),
                                           ("identity", plain, zipped)):
            self.assertEqual(selected["vary"], "Accept-Encoding")
            status, headers, body = self.get(path, {
                "Accept-Encoding": encoding, "If-None-Match": selected["etag"]})
            self.assertEqual((status, body), (304, b""))
            self.assertEqual(headers["etag"], selected["etag"])
            self.assertEqual(headers["vary"], "Accept-Encoding")
            status, headers, body = self.get(path, {
                "Accept-Encoding": encoding, "If-None-Match": other["etag"]})
            self.assertEqual((status, headers["etag"]), (200, selected["etag"]))
            self.assertEqual(body, payload if encoding == "gzip" else data)

    def test_large_wasm_prefers_matching_build_artifact(self):
        # A synthetic file keeps the test independent of decoded camera assets.
        root = Path(self.tmp.name)
        (root / ".asset-gzip").mkdir()
        module = root / "test.wasm"
        data = b"\0asm" + b"A" * (1024 * 1024)
        module.write_bytes(data)
        tag = hashlib.sha256(data).hexdigest()[:32]
        built = gzip.compress(data, compresslevel=4, mtime=0)
        (root / ".asset-gzip" / (tag + ".gz")).write_bytes(built)
        accept = {"Accept-Encoding": "gzip"}
        with patch.object(social_app, "BASE_DIR", root), patch.object(social_app, "STATIC_DIR", root):
            with patch.object(social_app.gzip, "compress", side_effect=AssertionError("cold CPU")):
                status, headers, body = self.get("/static/test.wasm", accept)
                self.assertEqual((status, headers.get("content-encoding"), body), (200, "gzip", built))
            # A replacement must never return the prior encoding.
            module.write_bytes(data + b"B")
            status, updated, body = self.get("/static/test.wasm", accept)
            self.assertEqual(status, 200)
            self.assertNotEqual(updated["etag"], headers["etag"])
            self.assertEqual(gzip.decompress(body), data + b"B")

    def test_gzip_q_zero_is_refusal(self):
        # Аудит: "gzip;q=0" раніше все одно отримував gzip.
        _, hdrs, _ = self.get("/static/styles.css",
                              {"Accept-Encoding": "gzip;q=0"})
        self.assertNotEqual(hdrs.get("content-encoding"), "gzip")
        _, hdrs, _ = self.get("/static/styles.css",
                              {"Accept-Encoding": "br, gzip;q=0.5"})
        self.assertEqual(hdrs.get("content-encoding"), "gzip")
        _, hdrs, _ = self.get("/static/styles.css",
                              {"Accept-Encoding": "*;q=0, gzip"})
        self.assertEqual(hdrs.get("content-encoding"), "gzip")

class StaticVersionCacheTest(unittest.TestCase):
    def test_version_cached_within_second(self):
        first = social_app.static_version()
        stamp, cached = social_app._static_version_cache
        self.assertEqual(cached, first)
        self.assertGreater(stamp, 0)
        self.assertEqual(social_app.static_version(), first)

class RecoBatchTest(unittest.TestCase):
    def test_impressions_and_interests_batched(self):
        app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
        self.assertIn('conn.executemany(\n                    "INSERT INTO post_impressions"', app)
        self.assertIn('conn.executemany(\n            "INSERT INTO user_interests', app)


class PerfAudit2Test(unittest.TestCase):
    def test_signals_index_and_search_tabs(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("idx_webrtc_recipient", app)
        self.assertIn("idx_users_followers", app)
        self.assertIn("conn.executemany(", app)
        self.assertIn('if tab in ("all", "posts"):', app)
        self.assertIn('if tab == "style":', app)
        self.assertIn("tag_prefix = escape_like(", app)
