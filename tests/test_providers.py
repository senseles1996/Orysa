import os, unittest
from unittest import mock
import providers

class ProvidersTest(unittest.TestCase):
    def test_local_by_default_no_secrets(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            st = providers.provider_status()
        self.assertEqual(st["video"]["delivery"], "local")
        self.assertEqual(st["live"]["transport"], "mesh")
        self.assertEqual(st["database"]["engine"], "sqlite")
        self.assertNotIn("secret", str(st).lower())

    def test_ready_with_env(self):
        env = {"BUNNY_STREAM_LIBRARY_ID": "1", "BUNNY_STREAM_API_KEY": "x",
               "R2_ACCOUNT_ID": "a", "R2_ACCESS_KEY_ID": "b",
               "R2_SECRET_ACCESS_KEY": "c", "LIVEKIT_URL": "wss://x",
               "LIVEKIT_API_KEY": "k", "LIVEKIT_API_SECRET": "s",
               "DATABASE_URL": "postgresql://x"}
        with mock.patch.dict(os.environ, env, clear=True):
            st = providers.provider_status()
        self.assertTrue(st["video"]["ready"])
        self.assertTrue(st["live"]["ready"])
        self.assertEqual(st["database"]["engine"], "postgres")
