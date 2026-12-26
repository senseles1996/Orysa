"""The amount shown before confirmation must equal the server's OC debit."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from test_app import social_app
import runway


class RunwayCartTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_every_runway_basket(self):
        prices = {key: social_app.SHOP_PRICES[social_app.ITEM_RARITY[slot][key]]
                  for slot, key in runway.PIECES}
        source = (Path(__file__).resolve().parents[1] / "static/runway.js").read_text("utf-8")
        quote = source[source.index("function bill("):source.index("function openBag(")]
        script = """
            const {looks, prices} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
            const keys = Object.keys(prices);
            const quotes = [];
            for (let n = 1; n < 2 ** keys.length; n++) {
                const order = new Map();
                keys.forEach((key, i) => {
                    if (n & (1 << i)) order.set(key, {price:prices[key]});
                });
                quotes.push([[...order.keys()], bill(order)]);
            }
            console.log(JSON.stringify(quotes));
        """
        data = dict(looks=[dict(items=look[2]) for look in runway.LOOKS], prices=prices)
        output = subprocess.run(["node", "-e", quote + script], input=json.dumps(data),
                                text=True, capture_output=True, check=True, timeout=10)
        quotes = json.loads(output.stdout)
        self.assertEqual(len(quotes), 2**len(prices) - 1)
        for keys, result in quotes:
            _, due = runway.price_cart(keys, prices)
            self.assertEqual(result["due"], due, keys)
            self.assertEqual(result["discount"], sum(prices[key] for key in keys) - due, keys)
