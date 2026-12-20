"""HTTP and SQLite boundaries for private sync. No real user files or services."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from urllib.parse import quote

import app


def model(change=lambda doc: None):
    """One triangle, one joint and vertex colors."""
    binary = bytearray()
    views, attrs = [], []

    def add(shape, width, data, component=5126):
        code = {5126: "f", 5121: "B", 5123: "H"}[component]
        value = struct.pack("<" + code * len(data), *data)
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(value)))
        binary.extend(value)
        binary.extend(bytes(-len(binary) % 4))
        attrs.append(dict(type=shape, count=len(data)//width, componentType=component,
                          bufferView=len(views)-1))
        return len(attrs)-1

    inverse = add("MAT4", 16, [int(i % 5 == 0) for i in range(16)])
    fields = dict(POSITION=add("VEC3", 3, [-.2, 0, 0, .2, 0, 0, 0, 1.7, 0]),
                  NORMAL=add("VEC3", 3, [0, 0, 1] * 3),
                  WEIGHTS_0=add("VEC4", 4, [1, 0, 0, 0] * 3),
                  JOINTS_0=add("VEC4", 4, [0] * 12, 5121),
                  COLOR_0=add("VEC3", 3, [.4] * 9))
    primitive = dict(attributes=fields, indices=add("SCALAR", 1, [0, 1, 2], 5123), material=0)
    doc = dict(asset={"version": "2.0"}, scene=0, scenes=[dict(nodes=[0, 1])],
               nodes=[{}, dict(mesh=0, skin=0)], materials=[dict(pbrMetallicRoughness={})],
               skins=[dict(skeleton=0, joints=[0], inverseBindMatrices=inverse)],
               buffers=[dict(byteLength=len(binary))], accessors=attrs, bufferViews=views,
               meshes=[dict(primitives=[primitive])])
    change(doc)
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    head = struct.pack("<4sIII4s", b"glTF", 2, 28+len(text)+len(binary), len(text), b"JSON")
    return head + text + struct.pack("<I4s", len(binary), b"BIN\0") + binary


RAW = model()


def config(raw=RAW, **changes):
    active = dict(id=hashlib.sha256(raw).hexdigest(), frame=1, angle=-40,
                  light=2, scene=0, motion=6, look=1)
    active.update(changes)
    return quote(json.dumps(dict(active=active, name="Зразок"), ensure_ascii=False))


class PrivateAvatarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.db = str(Path(folder.name) / "sync.db")
        cls.server = app.make_server("127.0.0.1", 0, cls.db)
        cls.addClassCleanup(cls.server.server_close)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)

    def account(self, age="18+"):
        with app.connect(self.db) as conn:
            uid = conn.execute(
                "INSERT INTO users (username,display_name,password_hash,age_band,created_at)"
                " VALUES (lower(hex(randomblob(8))), 'Test', '', ?, ?)",
                (age, app.now_iso())).lastrowid
            app.grant_items(conn, uid, app.STARTER_ITEMS, "starter")
            token, csrf = app.create_session(conn, uid)
        return {"Cookie": app.SESSION_COOKIE + "=" + token, "X-CSRF-Token": csrf,
                "X-Avatar-Owner": str(uid)}

    def setUp(self):
        self.me = self.account()

    def request(self, method="GET", path="", status=200, *, body=None, account=None,
                revision="none", headers=None):
        h = dict(self.me if account is None else account)
        h["X-Avatar-Revision"] = revision
        if method == "POST" and path != "/clear":
            h["X-Avatar-Config"] = config()
            if path == "":
                h["Content-Type"] = "model/gltf-binary"
                body = RAW if body is None else body
        h.update(headers or {})
        http = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            http.request(method, "/api/personal-avatar" + path, body, h)
            resp = http.getresponse()
            data = resp.read()
            self.assertIn(resp.status, status if isinstance(status, tuple) else (status,), data[:200])
            self.assertIn("no-store", resp.getheader("Cache-Control"))
            if path == "/file" and status == 200:
                self.assertEqual(resp.getheader("Content-Type"), "model/gltf-binary")
                self.assertNotEqual(resp.getheader("Content-Encoding"), "gzip")
                return data
            return json.loads(data)
        finally:
            http.close()

    def test_private_lifecycle_and_atomic_view_update(self):
        empty = self.request()
        self.assertEqual(empty, dict(owner=self.me["X-Avatar-Owner"], active=None, revision=""))
        saved = self.request("POST")
        rev = saved["revision"]
        self.assertEqual(saved, self.request())
        self.assertEqual(saved["name"], "Зразок")
        self.assertEqual(RAW, self.request(path="/file", revision=rev, headers={"Accept-Encoding": "gzip"}))
        self.request("POST", status=409)
        self.request("POST", "/view", 409, revision=rev, headers={"X-Avatar-Config": config(id="0"*64)})
        fit = {"top": "shirt", "top_color": "#aabbCc"}

        def edit(n):
            return self.request("POST", "/view", revision=rev,
                                headers={"X-Avatar-Config": config(look=n, fit=fit)}, status=(200, 409))

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(edit, (2, 3)))
        self.assertEqual(sum("revision" in result for result in responses), 1)
        updated = self.request()
        self.assertIn(updated, responses)
        self.assertEqual(updated["active"]["fit"], fit)
        self.request(path="/file", status=409, revision=rev)
        self.request("POST", "/clear", 409, revision=rev)
        self.assertEqual(self.request(path="/file", revision=updated["revision"]), RAW)
        self.assertEqual(empty, self.request("POST", "/clear", revision=updated["revision"]))
        self.assertEqual(empty, self.request())
        self.request(path="/file", status=409, revision=updated["revision"])
        newer = self.request("POST")
        self.assertNotEqual(newer["revision"], rev)
        self.request("POST", "/clear", 409, revision=rev)

    def test_cookie_csrf_session_and_account_isolation(self):
        rev = self.request("POST")["revision"]
        other = self.account()
        self.request(status=401, account={})
        self.request(status=401, headers={"Authorization": "Bearer token"})
        self.request(status=403, account=self.account("16-17"))
        self.request(status=403, headers={"Sec-Fetch-Site": "cross-site"})
        self.request(status=403, headers={"X-Avatar-Owner": ""})
        self.request("POST", status=403, headers={"X-CSRF-Token": "incorrect"}, revision=rev)
        self.request("POST", "/clear", 403, headers={"X-CSRF-Token": ""}, revision=rev)
        self.assertIsNone(self.request(account=other)["active"])
        self.request(path="/file", account=other, revision=rev, status=409)
        self.request(path="/file", account=other, revision=rev, status=403,
                     headers={"X-Avatar-Owner": self.me["X-Avatar-Owner"]})
        self.request("POST", "/clear", 409, account=other, revision=rev)
        self.assertEqual(self.request(path="/file", revision=rev), RAW)
        uid = self.me["X-Avatar-Owner"]
        with app.connect(self.db) as conn:
            self.assertFalse(conn.execute("SELECT 1 FROM profile_models WHERE user_id=?", (uid,)).fetchone())
            conn.execute("DELETE FROM users WHERE id=?", (uid,))
            for table in ("personal_avatars", "personal_avatar_files"):
                self.assertFalse(conn.execute(f"SELECT 1 FROM {table} WHERE user_id=?", (uid,)).fetchone())
        self.request(path="/file", status=401, revision=rev)

    def test_catalog_motion_roundtrip(self):
        # The account stores the motion number, never the source animation.
        saved = self.request("POST")
        for motion in range(8, 15):
            saved = self.request("POST", "/view", revision=saved["revision"],
                                 headers={"X-Avatar-Config": config(motion=motion)})
            self.assertEqual(self.request()["active"]["motion"], motion)
        self.assertEqual(self.request(path="/file", revision=saved["revision"]), RAW)

    def test_bounded_file_and_metadata(self):
        self.request("POST", status=413, body=b"", headers={"Content-Length": str(8388609)})
        self.request("POST", status=415, headers={"Content-Type": "text/plain"})
        for raw in (RAW[:-1], b"not a model", model(lambda d: d["buffers"][0].update(uri="x.glb")),
                    model(lambda d: d["bufferViews"][0].update(byteOffset=1 << 30))):
            self.request("POST", body=raw, headers={"X-Avatar-Config": config(raw)}, status=400)
        self.request("POST", headers={"X-Avatar-Config": config(id="0"*64)}, status=400)
        rev = self.request("POST")["revision"]
        for bad in (config(motion=5), config(motion=15), config(motion="8"), config(motion=8.5),
                    config(gesture=[]), config(emotes=[]), config(partner="0"*64),
                    config(angle=181), config(frame=False), config(look=8), config(fit={"top": "shirt"}),
                    config(fit={"top": "blazer", "top_color": "#abcdef"}), "%ff", "[]"):
            self.request("POST", "/view", 400, revision=rev, headers={"X-Avatar-Config": bad})
        self.assertEqual(self.request()["revision"], rev)
