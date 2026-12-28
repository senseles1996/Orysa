import os
import unittest
from unittest.mock import Mock, patch

import diagnostics as d


class Diagnostics(unittest.TestCase):
    @patch.dict(os.environ, {"SENTRY_DSN": ""})
    def test_off_by_default(self):
        d.configure("test")
        self.assertFalse(d.enabled())

    @patch.object(d, "_sdk")
    def test_anonymous(self, sdk):
        try:
            raise ValueError("private message")
        except Exception as exc:
            d.server_error(exc)
        event = sdk.capture_event.call_args.args[0]
        event.update(request={"url": "/messages/private"}, user={"id": 42},
                     contexts={"device": "private"})
        clean = d._minimal(event, None)
        self.assertNotIn("private", str(clean))
        self.assertIn("ValueError", str(clean))
        self.assertNotIn("user", clean)
        sdk.capture_event.reset_mock()
        for bad in ["private", -1, 2.5, True, [], 100001]:
            d.client_error({"file":"meet.js", "line":bad})
        d.client_error({"file":"meet.js?private", "line":9})
        sdk.capture_event.assert_not_called()
        d.client_error({"file":"meet.js", "line":9, "msg":"private"})
        sdk.capture_event.assert_called_once()
        self.assertNotIn("private", str(sdk.capture_event.call_args))

    def test_sdk_with_offline_transport(self):
        try:
            import sentry_sdk
        except ImportError:
            self.skipTest("Sentry SDK not installed")
        events = []
        with patch.dict(os.environ, {"SENTRY_DSN": "https://abc@example.invalid/1"}), \
             patch.object(sentry_sdk, "init", wraps=sentry_sdk.init) as setup:
            original = sentry_sdk.init._mock_wraps
            setup.side_effect = lambda **options: original(transport=events.append, **options)
            d.configure("1.1.1")
            try:
                self.assertTrue(d.enabled())
                d.client_error({"file":"app.js", "line":7})
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["release"], "orysa@1.1.1")
                self.assertNotIn("request", events[0])
            finally:
                d._sdk = None
                sentry_sdk.get_client().close()
