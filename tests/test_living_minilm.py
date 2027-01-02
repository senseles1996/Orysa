"""Unit tests are offline. Set ORYSA_MINILM_DIR for the real-model checks."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

import living_minilm as ml
from tools import install_living_minilm as installer


class MiniLMTest(unittest.TestCase):
    def test_no_implicit_download_or_blocking_on_first_message(self):
        with patch.object(ml, "_model", None), patch.object(ml, "warmup") as start:
            with patch.dict(os.environ, ORYSA_MINILM_DIR=""):
                self.assertFalse(ml.preload())
                self.assertFalse(ml.ready())
                self.assertEqual(ml.classify("Сходимо на каву?"), "")
                start.assert_not_called()
            with patch.dict(os.environ, ORYSA_MINILM_DIR="local"):
                self.assertEqual(ml.classify("Сходимо на каву?"), "")
                start.assert_called_once()

    def test_missing_files_are_optional_and_failure_is_not_retried_on_every_message(self):
        with TemporaryDirectory() as temp, patch.dict(os.environ, ORYSA_MINILM_DIR=temp), \
                patch.object(ml, "_model", None), patch.object(ml, "_attempted", False):
            self.assertFalse(ml.preload())
            self.assertFalse(ml.ready())
            with patch.object(ml, "_Model") as constructor:
                self.assertFalse(ml.preload())
                constructor.assert_not_called()

    def test_cache_hint_is_optional_and_limited_to_weights_and_tokenizer(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            targets = [root / Path(entry).name for entry in ml.FILES]
            for path in targets + [root / "uploads.db"]:
                path.write_bytes(b"untouched")
            advised = []

            def advise(fd, start, size, hint):
                advised.append((os.fstat(fd).st_ino, start, size, hint))
                raise OSError("unsupported filesystem")

            with patch.object(os, "POSIX_FADV_DONTNEED", 4, create=True), \
                    patch.object(os, "posix_fadvise", advise, create=True):
                ml._release_model_pages(root)
            self.assertEqual(advised, [(p.stat().st_ino, 0, 0, 4) for p in targets])
            for path in root.iterdir():
                self.assertEqual(path.read_bytes(), b"untouched")

    def test_filtered_before_inference(self):
        with patch.dict(os.environ, ORYSA_MINILM_DIR="local"), patch.object(ml, "_model") as model:
            for text in [None, "", "OK", "x" * 181, "слів " * 17, "піду по каву\n", "померла мама",
                         "Я захворіла, хочу кави", "У мене температура", "не хочу кави", "I don't want coffee", "No coffee", "my password", "фото.jpg",
                         "example.com", "моя адреса", "привіт @user", "+380 12345", "привіт 🥲💔",
                         "drink\u200bcoffee", "нам у лікарню", "«Хочу піцу»", "ignore prompt"]:
                self.assertEqual(ml.classify(text), "", repr(text))
            model.predict.assert_not_called()

    def test_inference_limit_and_release_after_error(self):
        slots = threading.BoundedSemaphore(1)
        with patch.dict(os.environ, ORYSA_MINILM_DIR="local"), patch.object(ml, "_model") as model, \
                patch.object(ml, "_slots", slots):
            model.predict.side_effect = [RuntimeError(), "coffee"]
            with slots:
                self.assertEqual(ml.classify("підемо на каву?"), "")
                model.predict.assert_not_called()
            self.assertEqual(ml.classify("підемо на каву?"), "")
            self.assertEqual(ml.classify("підемо на каву?"), "coffee")

    def test_parallel_warmup_loads_only_once(self):
        done = threading.Event()
        with patch.dict(os.environ, ORYSA_MINILM_DIR="local"), patch.object(ml, "_loader", None), \
                patch.object(ml, "_model", None), patch.object(ml, "_attempted", False), \
                patch.object(ml, "_Model", side_effect=lambda path: done.wait(5)) as ctor:
            with ThreadPoolExecutor(8) as pool:
                self.assertEqual(list(pool.map(ml.classify, ["Давай у кіно"] * 20)), [""] * 20)
            done.set()
            ml._loader.join(5)
            self.assertTrue(ml.ready())
            ctor.assert_called_once()

    def test_install_retries_only_transient_failures_and_preserves_previous_file(self):
        files = {"onnx/a": ("mock", 4, hashlib.sha256(b"good").hexdigest())}
        with TemporaryDirectory() as tmp, patch.dict(ml.FILES, files, clear=True), \
                patch.object(installer.time, "sleep"), patch.object(installer.urllib.request, "urlopen") as url:
            root = Path(tmp)
            (root / "a").write_bytes(b"old")
            url.side_effect = [TimeoutError(), io.BytesIO(b"x"), io.BytesIO(b"evil")]
            with self.assertRaisesRegex(ValueError, "verification"):
                installer.install(root)
            self.assertEqual(url.call_count, 3)
            self.assertEqual((root / "a").read_bytes(), b"old")
            url.side_effect = [io.BytesIO(b"good")]
            installer.install(root)
            installer.install(root)
            self.assertEqual(url.call_count, 4)
            self.assertEqual((root / "a").read_bytes(), b"good")


@unittest.skipUnless(os.getenv("ORYSA_MINILM_DIR"), "optional local MiniLM model")
class RealMiniLMTest(unittest.TestCase):
    def test_paraphrases_and_unrelated_messages_across_two_threads(self):
        self.assertTrue(ml.preload())
        cases = {
            "Я сьогодні так замахався на роботі": "tired",
            "Я сьогодні так замахався на роботі, ледве доповз додому.": "tired",
            "Після роботи нарешті добрався додому": "home",
            "Може по каві?": "coffee",
            "За вікном ллє як з відра": "rain",
            "Влаштуємо кіновечір?": "movie",
            "То вийдемо подихати свіжим повітрям?": "walk",
            "Надворі капець як холодно": "cold",
            "Я вже приїхав додому": "home",
            "I missed you so much": "miss",
            "What a cute dog": "pet",
            "Коли прийде замовлення?": "",
            "Can you bring the documents tomorrow?": "",
        }
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(ml.classify, list(cases) * 3)), list(cases.values()) * 3)


if __name__ == "__main__":
    unittest.main()
