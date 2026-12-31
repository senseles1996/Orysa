"""HTTP coverage for optional voice-note peaks and their visibility."""
import json
import unittest
from unittest.mock import patch

import test_chat_archive as archive
from test_app import social_app


class VoiceWaveTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    get = archive.ChatArchiveTests.get
    path = "/messages/archive1"
    reverse = "/messages/archive0"
    peaks = "0123456789abcdef" * 3
    audio = b"RIFF" + bytes(4) + b"WAVE" + bytes(32) + b"--"

    def send(self, status=201, **fields):
        code, _, raw = self.a.post_multipart(
            self.path + "/voice", fields={"seconds": "6", **fields},
            file_field="voice", filename="voice.wav", file_type="audio/wav", file_bytes=self.audio)
        self.assertEqual(code, status, raw)
        self.assertNotIn(self.peaks, raw)
        return json.loads(raw)

    def test_voice_peaks_stay_with_the_original_message(self):
        key = "voice-peaks-1"
        mid = self.send(voice_wave=self.peaks, client_message_id=key)["id"]
        retry = self.send(200, voice_wave="0" * 48, client_message_id=key)
        self.assertTrue(retry["replayed"])
        self.assertEqual(retry["id"], mid)
        # A trailing pair of dashes belongs to the audio, not the multipart delimiter.
        self.assertEqual(self.b.request("GET", f"/voice/{mid}")[2].encode(), self.audio)
        for client, path in ((self.a, self.path), (self.b, self.reverse)):
            html = self.get("", client=client, path=path)
            self.assertRegex(html, f'<audio [^>]*data-wave="{self.peaks}"[^>]*src="/voice/{mid}"')
            self.assertEqual(html.count(self.peaks), 1)
            message, = json.loads(self.get("/poll", client=client, path=path))["messages"]
            self.assertEqual((message["id"], message["wave"], message["seconds"]), (mid, self.peaks, 6))
        for suffix in ("", "/poll"):
            self.assertNotIn(self.peaks, self.get(suffix, client=self.c))
        self.assertNotIn(self.peaks, self.get("/media?kind=voice"))
        self.assertNotIn(self.peaks, self.get("", path="/messages"))

        self.assertEqual(self.b.post_json(f"{self.reverse}/{mid}/delete", {"scope": "me"})[0], 200)
        for suffix in ("", "/poll?revision=0"):
            self.assertNotIn(self.peaks, self.get(suffix, client=self.b, path=self.reverse))
        self.assertIn(self.peaks, self.get(""))
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete", {"scope": "both"})[0], 200)
        self.assertNotIn(self.peaks, self.get("/poll?revision=0"))
        self.assertIsNone(self.db.execute("SELECT voice_wave FROM messages WHERE id=?", (mid,)).fetchone())

    def test_invalid_or_missing_peaks_and_music_preserve_native_audio(self):
        self.send()
        for bad in (self.peaks[1:], self.peaks + "a", self.peaks.upper(), self.peaks + "\n", self.peaks + "--",
                    self.peaks[:-1] + '"', "0" * 47 + "g"):
            with self.subTest(value=bad):
                self.send(voice_wave=bad)
        with patch.object(social_app.listening, "prepare", return_value=(self.audio, "wav", 6000)):
            self.send(music_title="Track", voice_wave=self.peaks)
        self.assertEqual(self.db.execute("SELECT count(voice_wave) FROM messages").fetchone()[0], 0)
        html = self.get("")
        self.assertIn('data-music="Track"', html)
        self.assertNotIn("data-wave=", html)
        for message in json.loads(self.get("/poll"))["messages"]:
            self.assertTrue(message["voice"])
            self.assertNotIn("wave", message)

    def test_legacy_database_upgrades_without_backfill(self):
        mid = self.send()["id"]
        database = self.db.execute("PRAGMA database_list").fetchone()[2]
        with self.db:
            self.db.execute("ALTER TABLE messages DROP COLUMN voice_wave")
        social_app.init_db(database)
        self.send(voice_wave=self.peaks)
        social_app.init_db(database)
        old, new = json.loads(self.get("/poll"))["messages"]
        self.assertEqual(old["id"], mid)
        self.assertNotIn("wave", old)
        self.assertEqual(new["wave"], self.peaks)
