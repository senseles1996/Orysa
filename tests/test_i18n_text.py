"""i18n абзаци: текстові вузли розмітки локалізуються, покриття повне."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import i18n  # noqa: E402
from phrases_desc_en import DESCRIPTIONS_EN  # noqa: E402
from phrases_en import PHRASES_EN  # noqa: E402
from phrases_labels_en import LABELS_EN  # noqa: E402
from phrases_text_en import TEXT_EN  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Фрагменти, які сканер бачить через конкатенацію в коді, а не як вузол.
SCANNER_ARTIFACTS = ("esc(viewer[", "esc(host[")


class TextNodesTest(unittest.TestCase):
    def test_every_markup_text_node_has_translation(self):
        known = {**PHRASES_EN, **DESCRIPTIONS_EN, **TEXT_EN, **LABELS_EN}
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        missing = []
        for line in source.splitlines():
            for match in re.finditer(r">([^<>{}]{3,})<", line):
                text = match.group(1).strip()
                if not re.search(r"[а-яіїєґА-ЯІЇЄҐ]", text):
                    continue
                if any(a in text for a in SCANNER_ARTIFACTS):
                    continue
                if text not in known:
                    missing.append(text)
        self.assertEqual(missing, [])

    def test_multiline_paragraphs_have_translation(self):
        known = {**PHRASES_EN, **DESCRIPTIONS_EN, **TEXT_EN, **LABELS_EN}
        normalized = {" ".join(k.split()) for k in known}
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        missing = []
        for match in re.finditer(r">([^<>{}]{25,})<", source, re.S):
            text = " ".join(match.group(1).split())
            if not re.search(r"[а-яіїєґА-ЯІЇЄҐ]", text):
                continue
            if any(c in text for c in "\"'()[];=\\"):
                continue
            if text not in normalized and text not in missing:
                missing.append(text)
        self.assertEqual(missing, [])

    def test_localize_text_nodes(self):
        html = ("<p>Коментарів ще немає.</p>"
                "<p dir=\"auto\">Мій власний допис про світанок</p>"
                "<a href=\"/trust\"> Довіра </a>")
        en = i18n.localize_text_nodes(html, "en")
        self.assertIn("<p>No comments yet.</p>", en)
        self.assertIn("Мій власний допис про світанок", en)
        self.assertIn("> Trust <", en)
        # Українська — без змін; інші мови — англійський fallback.
        self.assertEqual(i18n.localize_text_nodes(html, "uk"), html)
        self.assertIn("No comments yet.",
                      i18n.localize_text_nodes(html, "de"))

    def test_fragment_templates_with_substitutions(self):
        html = ("<a>Показати всі коментарі (12)</a>"
                "<h2>Тема дня: Світанок</h2>"
                "<p>Показати всі коментарі — мій власний текст</p>")
        en = i18n.localize_text_nodes(html, "en")
        self.assertIn("Show all comments (12)", en)
        self.assertIn("Theme of the day: Світанок", en)
        # Не повний збіг шаблону — контент користувача не чіпаємо.
        self.assertIn("Показати всі коментарі — мій власний текст", en)

    def test_phrase_knows_text_dict(self):
        for uk, en in list(TEXT_EN.items())[:20]:
            # Провідне емодзі-значок не показуємо (ідентичність Orysa).
            self.assertEqual(i18n.phrase(uk, "en"),
                             i18n._strip_leading_emoji(en))
            self.assertEqual(i18n.phrase(uk, "uk"),
                             i18n._strip_leading_emoji(uk))


if __name__ == "__main__":
    unittest.main()


class TaggedParagraphsTest(unittest.TestCase):
    def test_segments_inside_tags_localize(self):
        html = ("<p>Коротко й людською мовою: повага, безпека дітей, "
                "приватність, чесність, жодного платного гемблінгу. "
                "Повний текст — <a href=\"/rules\">правила спільноти</a>"
                ". Рішення модерації можна оскаржити; апеляцію розглядає "
                "інша людина.</p><p>Отримано подарунків: <strong>3</strong>, "
                "ваша частка (70%): <strong>70</strong> з 100 монет "
                "вартості.</p>")
        out = i18n.localize_text_nodes(html, "en")
        self.assertIn("community rules", out)
        self.assertIn("Gifts received:", out)
        self.assertIn("your share (70%)", out)
        self.assertIn("of 100 coins in value.", out)
        self.assertNotIn("правила спільноти", out)
