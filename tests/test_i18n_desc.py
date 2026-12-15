"""i18n абзаци-описи: phrase() знаходить DESCRIPTIONS_EN."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import i18n  # noqa: E402
from phrases_desc_en import DESCRIPTIONS_EN  # noqa: E402


class DescriptionsTest(unittest.TestCase):
    def test_all_descriptions_translate(self):
        for uk, en in DESCRIPTIONS_EN.items():
            self.assertEqual(i18n.phrase(uk, "en"), en)
            self.assertEqual(i18n.phrase(uk, "uk"), uk)
            # Інші мови — англійський fallback, не українська.
            self.assertEqual(i18n.phrase(uk, "de"), en)


if __name__ == "__main__":
    unittest.main()
