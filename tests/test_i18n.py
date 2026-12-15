"""Тести i18n-архітектури: локалі, RTL, переговори мови."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import i18n  # noqa: E402


class I18nTest(unittest.TestCase):
    def test_all_locales_cover_core_keys(self):
        self.assertGreaterEqual(len(i18n.LOCALES), 18)
        for code, (name, direction, strings) in i18n.LOCALES.items():
            self.assertTrue(name, code)
            self.assertIn(direction, ("ltr", "rtl"), code)
            # Навігаційний мінімум — усіма мовами; решта може падати
            # на англійську, доки переклад не додано.
            for key in i18n.CORE_KEYS[:27]:
                self.assertTrue(strings.get(key), f"{code}:{key}")
            if code in ("uk", "en"):
                for key in i18n.CORE_KEYS:
                    self.assertTrue(strings.get(key), f"{code}:{key}")

    def test_rtl_languages(self):
        for code in ("ar", "he", "fa", "ur"):
            self.assertEqual(i18n.direction(code), "rtl", code)
        self.assertEqual(i18n.direction("uk"), "ltr")
        self.assertEqual(i18n.direction("en-US"), "ltr")

    def test_translate_and_fallback(self):
        self.assertEqual(i18n.translate("feed", "uk"), "Стрічка")
        self.assertEqual(i18n.translate("feed", "en"), "Feed")
        self.assertEqual(i18n.translate("feed", "xx"), "Стрічка")
        self.assertEqual(i18n.translate("no_such_key", "en"), "no_such_key")

    def test_phrase_localizes_errors(self):
        self.assertEqual(i18n.phrase("Допис не знайдено.", "uk"),
                         "Допис не знайдено.")
        self.assertEqual(i18n.phrase("Допис не знайдено.", "en"),
                         "Post not found.")
        # Інші мови — англійський fallback, не українська.
        self.assertEqual(i18n.phrase("Допис не знайдено.", "de"),
                         "Post not found.")
        # Складене повідомлення: префікс перекладено, хвіст збережено.
        self.assertTrue(i18n.phrase("Допис: від 1 до 500 символів.", "en")
                        .startswith("Post: from 1 to "))
        # Невідома фраза повертається як є.
        self.assertEqual(i18n.phrase("Щось нове", "en"), "Щось нове")

    def test_error_phrase_coverage(self):
        import re
        from phrases_en import PHRASES_EN
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        msgs = re.findall(r'_error\(\s*"([^"\n]+)"', src)
        hit = sum(1 for m in msgs if m in PHRASES_EN)
        self.assertGreaterEqual(hit / len(msgs), 0.95,
                                f"{hit}/{len(msgs)} помилок без перекладу")

    def test_screen_labels_localized(self):
        self.assertEqual(i18n.phrase("Надіслати", "en"), "Send")
        self.assertEqual(i18n.phrase("Надіслати", "uk"), "Надіслати")
        self.assertEqual(i18n.phrase("Мій аватар", "de"), "My avatar")
        # Підписи в розмітці йдуть через _p, а не хардкодом.
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count("self._p("), 200)
        html = '<input placeholder="Пошук дописів…" aria-label="Магазин">'
        out = i18n.localize_attrs(html, "en")
        self.assertIn('placeholder="Search posts…"', out)
        self.assertIn('aria-label="Shop"', out)
        self.assertEqual(i18n.localize_attrs(html, "uk"), html)

    def test_negotiate_accept_language(self):
        self.assertEqual(i18n.negotiate("de-DE,de;q=0.9,en;q=0.8"), "de")
        self.assertEqual(i18n.negotiate("fr;q=0.5,es;q=0.9"), "es")
        self.assertEqual(i18n.negotiate("xx-YY"), "uk")
        self.assertEqual(i18n.negotiate(None), "uk")
        self.assertEqual(i18n.normalize("pt-BR"), "pt")


if __name__ == "__main__":
    unittest.main()


class NewScreensI18nTest(unittest.TestCase):
    def test_every_p_literal_has_english_fallback(self):
        import ast
        from phrases_desc_en import DESCRIPTIONS_EN
        from phrases_en import PHRASES_EN
        from phrases_labels_en import LABELS_EN
        from phrases_text_en import TEXT_EN
        known = (set(PHRASES_EN) | set(LABELS_EN) | set(DESCRIPTIONS_EN)
                 | set(TEXT_EN))
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        missing = []
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "_p" and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value not in known):
                missing.append((node.lineno, node.args[0].value))
        self.assertEqual(missing, [])

    def test_group_calls_and_cac_dashboard_localized(self):
        self.assertEqual(i18n.phrase("Груповий дзвінок", "en"),
                         "Group call")
        self.assertEqual(i18n.phrase("Груповий дзвінок", "de"),
                         "Group call")
        self.assertEqual(i18n.phrase("Записати витрати", "en"),
                         "Record spend")
        self.assertEqual(
            i18n.phrase("масштаб хвилями: CAC і D7 у межах", "en"),
            "scale in waves: CAC and D7 are within limits")
        self.assertEqual(
            i18n.phrase("Неповнолітні можуть бути у дзвінку лише з "
                        "взаємними підписниками.", "en"),
            "Minors can join a call only with mutual followers.")
        for name in ("group-calls.js", "calls.js"):
            src = (ROOT / "static" / name).read_text(encoding="utf-8")
            self.assertIn('document.documentElement.lang === "uk"', src)
            self.assertIn("Call error", src)
