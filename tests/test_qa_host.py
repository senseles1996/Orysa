"""Exercise the ingress rules over loopback, without Railway credentials or a public listener."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch

from test_app import Client
from scripts.qa_host import Access, create_lab, main


class HostTest(unittest.TestCase):
    def test_no_production_bootstrap(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                main()
        for host in ["orysa-production.up.railway.app", "", "other.example", "127.0.0.1"]:
            with self.assertRaises(ValueError):
                Access(host, secrets.token_urlsafe(32))
        with self.assertRaises(ValueError):
            Access("example-lab.up.railway.app", "short")
        with self.assertRaises(ValueError):
            create_lab(None, 0, bind="0.0.0.0")

    def test_anonymous_and_cross_site_requests_are_rejected(self):
        host = "example-lab.up.railway.app"
        key = secrets.token_urlsafe(32)
        proper = {"Host": host, "Origin": "https://" + host, "X-Forwarded-Proto": "https"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            server, info = create_lab(Path(tmp), 0, access=Access(host, key))
            self.assertIsNone(info)
            with server, ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(server.serve_forever, .05)
                try:
                    browser = Client(server.server_port)
                    def get(path, headers=proper):
                        return browser.request("GET", path, headers=headers)
                    self.assertEqual(get("/health", {})[0], 200)
                    self.assertEqual(get("/lab", {})[0], 403)
                    self.assertEqual(get("/lab")[0], 200)
                    for path in ["/", "/messages", "/play", "/api/v1/me", "/qa-start/" + "x"*43]:
                        self.assertEqual(get(path)[0], 403)
                    def login(headers=proper, value=key):
                        return browser.request("POST", "/lab", {"key": value, "who": "b"}, headers=headers)
                    self.assertEqual(login(value="wrong")[0], 403)
                    self.assertEqual(login(dict(proper, Origin="https://example.invalid"))[0], 403)
                    self.assertEqual(login(dict(proper, Host="other"))[0], 403)
                    self.assertEqual(login(dict(proper, **{"X-Forwarded-Proto": "http"}))[0], 403)
                    status, headers, _ = login()
                    self.assertEqual(status, 303)
                    self.assertIn("Secure", headers["set-cookie"][0])
                    self.assertIn("HttpOnly", headers["set-cookie"][0])
                    self.assertIn("lab_b", get("/api/v1/me")[2])
                    self.assertEqual(get("/play")[0], 200)
                finally:
                    server.shutdown()
