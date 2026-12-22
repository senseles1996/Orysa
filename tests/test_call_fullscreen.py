"""Повноекранний екран дзвінка без проміжної сторінки: виклик
стартує одразу з точки входу (чат/профіль/історія), без 3D-панелі,
без плиток режимів; відео на весь екран, згортання у плаваюче
вікно або нативний PiP."""

import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class CallFullscreenPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def mutual_pair(self, a_name, b_name):
        a = self.register(a_name)
        b = self.register(b_name)
        self.assertEqual(a.post_json(f"/users/{b_name}/follow", {})[0], 200)
        self.assertEqual(b.post_json(f"/users/{a_name}/follow", {})[0], 200)
        return a

    def test_call_page_autostarts_without_mode_tiles(self):
        anna = self.mutual_pair("fs_anna", "fs_boris")
        status, _, body = anna.request("GET", "/calls/fs_boris")
        self.assertEqual(status, 200)
        # Повноекранний режим вмикається класом сторінки й своїми ассетами.
        self.assertIn('class="call-page"', body)
        self.assertIn("call-fullscreen.css", body)
        self.assertIn("call-fullscreen.js", body)
        # Замість 3D-моделі — портрет з ініціалами; канва лишається в DOM
        # лише для аватар-режиму.
        self.assertIn("call-portrait", body)
        self.assertIn("avatar-3d", body)
        # Жодних кнопок вибору режиму: виклик стартує сам (calls.js),
        # а єдина кнопка старту — прихований запасний шлях.
        self.assertNotIn("data-call-mode=", body)
        self.assertIn('id="call-start"', body)
        self.assertIn('data-mode="audio"', body)
        # Жодної проміжної підказки про «режими» й наступні етапи.
        self.assertNotIn("наступний етап", body)
        self.assertNotIn("лише після початку дзвінка", body)
        self.assertIn("З'єднуємо…", body)
        # Іконки кнопок пристроїв беруться з прихованих шаблонів, а не
        # з видалених кнопок режимів.
        self.assertIn('data-call-icon="audio"', body)
        self.assertIn('data-call-icon="video"', body)

    def test_call_page_entry_mode_comes_from_chat_entry(self):
        anna = self.mutual_pair("fs2_anna", "fs2_boris")
        status, _, body = anna.request("GET", "/calls/fs2_boris?mode=video")
        self.assertEqual(status, 200)
        # Точка входу з чату обрала відео — сторінка одразу в цьому
        # режимі, без вибору на місці.
        self.assertNotIn("data-call-mode=", body)
        self.assertIn('data-mode="video"', body)
        self.assertIn("Відеодзвінок", body)

    def test_call_page_avatar_entry_mode_is_kept(self):
        anna = self.mutual_pair("fs3_anna", "fs3_boris")
        status, _, body = anna.request("GET", "/calls/fs3_boris?mode=avatar")
        self.assertEqual(status, 200)
        # Аватар-режим не видалено з функціоналу: це режим точки
        # входу, а не окремий крок перед дзвінком.
        self.assertIn('data-mode="avatar"', body)
        self.assertNotIn("data-call-mode=", body)


class CallFullscreenSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (ROOT / "static" / "call-fullscreen.css").read_text(
            encoding="utf-8")
        cls.ui_js = (ROOT / "static" / "call-fullscreen.js").read_text(
            encoding="utf-8")
        cls.calls_js = (ROOT / "static" / "calls.js").read_text(
            encoding="utf-8")

    def test_css_hides_app_chrome_and_fills_viewport(self):
        self.assertIn("body.call-page .bottom-nav", self.css)
        self.assertIn("body.call-page .topbar", self.css)
        self.assertIn("100dvh", self.css)

    def test_css_video_fullscreen_and_local_corner(self):
        self.assertIn('[data-remote-video] #call-remote', self.css)
        self.assertIn("object-fit: cover", self.css)
        self.assertIn("#call-local", self.css)

    def test_css_model_only_in_active_avatar_mode(self):
        self.assertIn('canvas.avatar-3d { display: none; }', self.css)
        self.assertIn('[data-mode="avatar"][data-busy]', self.css)

    def test_css_hides_3d_poster_panel_outside_avatar_call(self):
        # Постер «Orysa 3D» від app.js не має права показуватись на
        # екрані дзвінка поза живою аватар-розмовою.
        self.assertIn(".call-stage .avatar-stage { display: none; }",
                      self.css)
        self.assertIn('[data-mode="avatar"][data-busy] .call-stage '
                      '.avatar-stage', self.css)

    def test_controls_auto_hide_after_idle(self):
        self.assertIn("controls-idle", self.css)
        self.assertIn("controls-idle", self.ui_js)
        self.assertIn("3500", self.ui_js)
        # Автоприховування — лише під час відеорозмови.
        self.assertIn('hasAttribute("data-remote-video")', self.ui_js)

    def test_calls_js_syncs_mode_and_offers_video_upgrade(self):
        # CSS аватар-режиму спирається на data-mode картки.
        self.assertGreaterEqual(
            self.calls_js.count('card.setAttribute("data-mode", mode)'), 2)
        # Одна кнопка камери під час голосового дзвінка: додати трек і
        # перепогодити offer, не завершуючи дзвінок.
        self.assertIn("call-upgrade", self.calls_js)
        self.assertRegex(self.calls_js, r"connection\.addTrack\(track,\s*stream\)")
        self.assertIn('signal("offer"', self.calls_js)

    def test_calls_js_autostarts_from_entry_point(self):
        # Автостарт: один шлях startCall, виклик при завантаженні в
        # режимі точки входу; вхідні автостарту не мають.
        self.assertIn("function startCall(chosenMode)", self.calls_js)
        self.assertIn("startCall(entryMode)", self.calls_js)
        self.assertIn("if (!incoming)", self.calls_js)
        self.assertIn("autoStartPending", self.calls_js)
        # Запасна кнопка старту лишається в розмітці прихованою.
        self.assertIn('getElementById("call-start")', self.calls_js)

    def test_calls_js_minimize_pip_and_floating_window(self):
        # Нативний PiP — для виходу із застосунку; плаваюче вікно —
        # чесний фолбек усередині застосунку.
        self.assertIn("requestPictureInPicture", self.calls_js)
        self.assertIn("webkitSetPresentationMode", self.calls_js)
        self.assertIn("setFloating(true)", self.calls_js)
        self.assertIn('setAttribute("data-floating", "")', self.calls_js)
        self.assertIn("[data-floating] .call-stage", self.css)
        self.assertIn("dialog.call-thread .call-stage", self.css)
        self.assertIn("#call-expand", self.css)


if __name__ == "__main__":
    unittest.main()
