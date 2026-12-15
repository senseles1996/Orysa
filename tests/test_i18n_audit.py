"""Аудит локалізацій перед вичиткою носіями: структура й аркуші."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import i18n_audit  # noqa: E402


class I18nAuditTest(unittest.TestCase):
    def test_report_covers_all_locales(self):
        report = i18n_audit.audit()
        self.assertEqual(report["locale_count"], 40)
        self.assertEqual(report["key_count"], 100)
        for code, info in report["locales"].items():
            self.assertEqual(info["keys"], 100, code)
            self.assertTrue(info["direction_ok"], code)
            self.assertNotIn("missing",
                             [i for v in info["issues"].values() for i in v],
                             code)

    def test_phrase_dicts_clean(self):
        report = i18n_audit.audit()
        self.assertEqual(report["phrase_conflicts"], {})
        for name, rows in report["phrase_untranslated"].items():
            self.assertEqual(rows, [], name)

    def test_issue_detection(self):
        issues = i18n_audit._issues_for
        self.assertEqual(issues("de", "k", "", "Feed"), ["empty"])
        self.assertIn("same_as_english",
                      issues("de", "k", "Communities", "Communities"))
        self.assertNotIn("same_as_english",
                         issues("uk", "k", "Communities", "Communities"))
        self.assertIn("placeholder_mismatch",
                      issues("de", "k", "Hallo", "Hello {name}"))
        self.assertIn("emoji_prefix_mismatch",
                      issues("de", "k", "Foto", "📷 Photo"))

    def test_csv_sheets_for_native_speakers(self):
        report = i18n_audit.audit()
        with tempfile.TemporaryDirectory() as tmp:
            written = i18n_audit.write_csv(report, Path(tmp))
            self.assertEqual(len(written), 39)  # усі, крім en
            sheet = Path(tmp) / "proofread-de.csv"
            rows = list(csv.DictReader(sheet.open(encoding="utf-8")))
            self.assertEqual(len(rows), 100)
            self.assertIn("corrected_by_native_speaker", rows[0])


if __name__ == "__main__":
    unittest.main()
