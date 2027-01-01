import io
import os
import unittest
from unittest.mock import patch, MagicMock

import owner_console as console


@patch.dict(os.environ, {"ORYSA_DEVELOPER_USER_ID": "7"}, clear=True)
class OwnerTest(unittest.TestCase):
    def test_permissions(self):
        for u in [None, dict(id=8, is_admin=1), dict(id=7, is_admin=0),
                  dict(id=7, is_admin=1, api_token_id=2),
                  dict(id=7, is_admin=1, partner_key_id=2)]:
            self.assertFalse(console.allowed(u))
        self.assertTrue(console.allowed(dict(id=7, is_admin=1)))

    @patch("owner_console.urllib.request.urlopen")
    @patch("owner_console._next", 0)
    def test_chat(self, post):
        h = MagicMock()
        h.current_user.return_value = dict(id=7, is_admin=1)
        h._check_csrf.return_value = False
        console.chat(h, MagicMock())
        h._send_json.assert_not_called()
        h._check_csrf.return_value = True
        h._read_body.return_value = {"messages": [{"role": "system", "content": "bad"}]}
        console.chat(h, MagicMock())
        self.assertEqual(h._send_json.call_args.args[-1], 400)
        h._read_body.return_value = {"messages": [{"role": "user", "content": "hi"}]}
        console.chat(h, MagicMock())
        self.assertEqual(h._send_json.call_args.args[-1], 503)
        post.assert_not_called()
        os.environ["OPENAI_API_KEY"] = "test"
        post.return_value.__enter__.return_value = io.BytesIO(
            b'{"output":[{"type":"message","content":[{"type":"output_text","text":"ok"}]}]}')
        console.chat(h, MagicMock())
        h._send_json.assert_called_with({"reply": "ok"})
        console.chat(h, MagicMock())
        self.assertEqual(h._send_json.call_args.args[-1], 429)
        post.assert_called_once()

    def test_owner_binding(self):
        import sqlite3
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE audit_log(user_id, action, detail)")
        owner = dict(id=7, is_admin=1)
        os.environ["ORYSA_DEVELOPER_USER_ID"] = "bootstrap"
        os.environ["ORYSA_BOOTSTRAP_OWNER"] = "1"
        self.assertFalse(console.allowed(owner, db))
        grant = "INSERT INTO audit_log VALUES (?, 'admin_grant', 'operator:bootstrap-no-admin')"
        db.execute(grant, (7,))
        self.assertTrue(console.allowed(owner, db))
        self.assertFalse(console.allowed(dict(id=8, is_admin=1), db))
        db.execute(grant, (8,))
        self.assertFalse(console.allowed(owner, db))

    @patch("owner_console.urllib.request.urlopen")
    def test_provider_errors(self, post):
        os.environ["OPENAI_API_KEY"] = "test"
        h = MagicMock()
        h.current_user.return_value = dict(id=7, is_admin=1)
        h._read_body.return_value = {"messages": [{"role": "user", "content": "hi"}]}
        for status, code, fragment in [(429, "insufficient_quota", "квоту"),
                                       (429, "rate_limit_exceeded", "Забагато"),
                                       (401, "invalid_api_key", "ключ"),
                                       (403, "forbidden", "доступі")]:
            body = console.json.dumps({"error": {"code": code, "message": "private"}})
            post.side_effect = console.urllib.error.HTTPError(
                "https://api.openai.com/v1/responses", status, "private", {}, io.BytesIO(body.encode()))
            with patch("owner_console._next", 0):
                console.chat(h, MagicMock())
            message = h._send_json.call_args.args[0]["error"]
            self.assertIn(fragment, message)
            self.assertNotIn("private", message)
