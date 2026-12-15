"""Ціни за країнами №64: драбина, річна Orysa+, чесність."""
import unittest

import pricing


class PricingTest(unittest.TestCase):
    def test_ladder_matches_document(self):
        self.assertEqual(pricing.price_for("orysa_plus_month", "US"), 4.99)
        self.assertEqual(pricing.price_for("orysa_plus_month", "UA"), 2.49)
        self.assertEqual(pricing.price_for("orysa_plus_month", "IN"), 1.99)
        self.assertEqual(pricing.price_for("season_pass", "UA"), 3.99)
        self.assertEqual(pricing.price_for("season_pass", "IN"), 2.99)
        self.assertEqual(pricing.price_for("season_pass", "PL"), 5.49)

    def test_annual_plus_cheaper_than_monthly(self):
        for country in pricing.LADDER_EXAMPLES:
            self.assertLess(
                pricing.price_for("orysa_plus_year", country),
                pricing.price_for("orysa_plus_month", country) * 12)

    def test_unknown_country_default_and_case(self):
        self.assertEqual(pricing.price_for("orysa_plus_month", "ua"),
                         pricing.price_for("orysa_plus_month", "UA"))
        self.assertEqual(pricing.price_for("orysa_plus_month", "ZZ"), 3.99)
        self.assertEqual(pricing.price_for("orysa_plus_month", None), 3.99)

    def test_ladder_open_and_policy(self):
        rows = pricing.ladder()
        self.assertEqual([r["country"] for r in rows],
                         list(pricing.LADDER_EXAMPLES))
        self.assertTrue(pricing.TAX_INCLUDED)
        self.assertGreaterEqual(pricing.COUNTRY_CHANGE_MIN_DAYS, 180)
        self.assertEqual(pricing.OLD_PRICE_MIN_DAYS, 30)
        # Монотонність: бідніша країна не платить більше за багатшу.
        months = [r["plus_month"] for r in rows]
        self.assertEqual(months, sorted(months, reverse=True))


if __name__ == "__main__":
    unittest.main()
