"""Свіжий прохід координатора 7 (coord-fresh7, лише нові знахідки):
1) /drafts: запит чернеток без LIMIT, кожна — generic .card із двома
   формами й без content-visibility. Карткам дано власний клас
   .draft-card (загальний .card не чіпано, як .mod-card раніше);
   LIMIT свідомо не додано — ховати чернетки власника не можна.
2) Пропозиції ціни маркетплейсу: до 30 однорідних .offer-row із ≤3
   формами дій — content-visibility, як .call-history-row/.mod-card.
3) Доступність: єдині <video> без aria-label, що лишалися, —
   #call-remote/#call-local, плитка групового дзвінка в
   group-calls.js і #look-video-preview; підписи додано (EN —
   phrases_labels_en і T-словник group-calls.js).
Свідомо не чіпано: studio-export-source preload="metadata"
(studio-export.js читає duration), .live-chat-item (скрол-контейнер),
таблицю гаманця (<tr> + content-visibility ненадійно).
"""

import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class SourceAndCssTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = (ROOT / "app.py").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "styles.css").read_text(
            encoding="utf-8")
        cls.gc = (ROOT / "static" / "group-calls.js").read_text(
            encoding="utf-8")

    def test_draft_cards_have_own_content_visibility_class(self):
        self.assertIn('<article class="card draft-card">', self.src)
        self.assertIn(".draft-card {\n  content-visibility: auto;",
                      self.css)

    def test_offer_rows_skip_offscreen_rendering(self):
        self.assertIn(".offer-row {\n  content-visibility: auto;",
                      self.css)

    def test_call_videos_have_aria_labels(self):
        self.assertIn("aria-label=\"{self._p('Відео співрозмовника')}\"",
                      self.src)
        self.assertIn("aria-label=\"{self._p('Ваше відео')}\"", self.src)
        self.assertIn("aria-label=\"{self._p('Відео образу')}\"",
                      self.src)

    def test_group_call_tile_video_labelled_by_participant(self):
        self.assertIn('videoOf: "Відео учасника: "', self.gc)
        self.assertIn('videoOf: "Participant video: "', self.gc)
        self.assertIn('"aria-label", T.videoOf + person.name', self.gc)

    def test_new_labels_have_english_counterparts(self):
        labels = (ROOT / "phrases_labels_en.py").read_text(
            encoding="utf-8")
        self.assertIn('"Відео співрозмовника": "Call partner\'s video"',
                      labels)
        self.assertIn('"Ваше відео": "Your video"', labels)


class DraftsPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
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

    def test_drafts_page_uses_draft_card_class(self):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": "drafter", "display_name": "Draft",
            "password": "secret-password-1",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = client.post_json("/posts", {
            "body": "Чернетка про світанок", "status": "draft"})
        self.assertEqual(status, 201, body)
        _, _, page = client.request("GET", "/drafts")
        self.assertIn('class="card draft-card"', page)
        self.assertIn("Чернетка про світанок", page)


if __name__ == "__main__":
    unittest.main()
