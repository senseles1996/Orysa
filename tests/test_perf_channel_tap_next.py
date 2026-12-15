"""Свіжий прохід координатора 10 (coord-fresh10, лише нові знахідки):
1) Канал спільноти: запит повідомлень був ORDER BY id ASC LIMIT 100 —
   після 100-го повідомлення канал назавжди показував першу сотню, а
   нові повідомлення не зʼявлялися. DM і групові чати в тому ж коді
   беруть найновіші 100 (DESC-підзапит + ASC назовні / [::-1]);
   канал тепер робить так само. Функціональний тест нижче: 105
   повідомлень — видно останнє, перше випало, порядок хронологічний.
2) Заявки на вступ до спільноти (секція персоналу, по 2 форми на
   заявку) не мали LIMIT — тепер LIMIT 100, як апеляції у fresh9;
   порядок за created_at — найстаріші перші, черга дренується.
3) Учасники конкурсів спільноти не мали стелі (по 20 подіях, кожен —
   canvas + форма): стеля 50 на подію за голосами, як LIMIT 50
   «Битви образів» у page_games.
4) Цілі дотику: .swatch — справжня кнопка гардероба, каскад давав
   36px; .reaction-btn — кнопка реакцій ~38–40px. Тепер 44px за
   стандартом проєкту.
Свідомо не чіпано: .switch (у розмітці вживання класу не знайдено),
чернетки без LIMIT (рішення fresh7), таблицю гаманця, експорт даних.
"""

import json
import os
import re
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
SRC = (ROOT / "app.py").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")


class ChannelLatestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_channel_shows_latest_100_not_first_100(self):
        owner = Client(self.port)
        status, _, body = owner.request(
            "POST", "/register",
            data={"username": "chan10_owner", "display_name": "Власник",
                  "password": "correct horse battery",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = owner.post_json("/groups", {"name": "Канал 10"})
        slug = json.loads(body)["slug"]
        owner.request(
            "POST", f"/groups/{slug}/channels",
            {"csrf_token": owner.csrf(), "name": "загальний",
             "kind": "chat"})
        _, _, body = owner.request("GET", f"/groups/{slug}")
        channel_id = re.search(
            rf"/groups/{slug}/channels/(\d+)", body).group(1)
        for i in range(1, 106):
            status, _, _ = owner.request(
                "POST", f"/groups/{slug}/channels/{channel_id}/messages",
                {"csrf_token": owner.csrf(), "body": f"Повідомлення {i}"})
            self.assertIn(status, (200, 302, 303))
        _, _, body = owner.request(
            "GET", f"/groups/{slug}/channels/{channel_id}")
        self.assertIn("Повідомлення 105", body)
        self.assertIn("Повідомлення 6", body)
        self.assertNotIn("Повідомлення 5<", body)
        self.assertNotIn(">Повідомлення 1<", body)
        self.assertLess(body.index("Повідомлення 6"),
                        body.index("Повідомлення 105"))


class SourceCapsTest(unittest.TestCase):
    def test_join_requests_capped(self):
        self.assertIn(
            '" WHERE r.group_id = ? ORDER BY r.created_at LIMIT 100"',
            SRC)

    def test_contest_entries_capped_per_event(self):
        self.assertIn("if len(bucket) < 50:", SRC)

    def test_channel_query_uses_desc_subquery(self):
        self.assertIn(
            '" FROM (SELECT * FROM channel_messages"', SRC)
        self.assertNotIn(
            '" WHERE cm.channel_id = ? ORDER BY cm.id ASC LIMIT 100"',
            SRC)


class TapTargetsNextTest(unittest.TestCase):
    def test_swatch_is_44px(self):
        self.assertIn(".swatch { width: 44px; height: 44px; }", CSS)
        self.assertNotIn(".swatch { width: 36px; height: 36px; }", CSS)

    def test_reaction_btn_is_44px(self):
        start = CSS.index(".reaction-btn {")
        self.assertIn("min-height: 44px", CSS[start:start + 300])
        self.assertIn("min-width: 44px", CSS[start:start + 300])


if __name__ == "__main__":
    unittest.main()
