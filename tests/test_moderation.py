import unittest

import moderation


class ModerationTest(unittest.TestCase):
    def test_normal_post_allowed(self):
        result = moderation.classify_text("Мій новий образ на сьогодні, як вам?")
        self.assertEqual(result["action"], "allow")

    def test_scam_with_links_held(self):
        result = moderation.classify_text(
            "FREE crypto giveaway, double your money https://a.example "
            "https://b.example https://c.example")
        self.assertEqual(result["action"], "hold")
        self.assertIn("scam", result["categories"])

    def test_obfuscated_scam_detected(self):
        result = moderation.classify_text(
            "fr33 crypt0 giveaway https://a.example https://b.example "
            "https://c.example")
        self.assertEqual(result["action"], "hold")

    def test_self_harm_review_not_punished(self):
        result = moderation.classify_text("I want to kill myself")
        self.assertEqual(result["action"], "review")


if __name__ == "__main__":
    unittest.main()
