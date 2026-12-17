"""Адаптивний бітрейт дзвінків (static/call-extras.js): логіка драбини якості."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = """
const x = require(process.argv[1]);
const out = {};
let s = {tier: 0, good: 0};
// погана мережа: падаємо на крок за вимір, нижче дна не йдемо
const bad = {loss: 8, rtt: 100};
const steps = [];
for (let i = 0; i < 6; i++) { s = x.nextTier(s, bad); steps.push(s.tier); }
out.down = steps;
// хороша мережа: підйом лише після 4 хороших вимірів поспіль
const good = {loss: 0, rtt: 50};
const ups = [];
for (let i = 0; i < 8; i++) { s = x.nextTier(s, good); ups.push(s.tier); }
out.up = ups;
// сіра зона не накопичує «хороші» виміри
let g = {tier: 2, good: 3};
g = x.nextTier(g, {loss: 2, rtt: 250}); out.gray = g;
// високий RTT без втрат теж знижує
out.rtt = x.nextTier({tier: 0, good: 0}, {loss: 0, rtt: 450}).tier;
// звіт статистики
const report = new Map([
  ["a", {type: "remote-inbound-rtp", kind: "video", fractionLost: 0.04, roundTripTime: 0.12}],
  ["b", {type: "remote-inbound-rtp", kind: "audio", fractionLost: 0.5, roundTripTime: 9}],
]);
out.sample = x.readSample(report);
out.empty = x.readSample(new Map());
out.tiers = x.TIERS.map(t => t.maxBitrate);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node не встановлено")
class CallExtrasTest(unittest.TestCase):
    def test_tier_logic(self):
        res = subprocess.run(
            ["node", "-e", SCRIPT, str(ROOT / "static" / "call-extras.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout)
        self.assertEqual(out["down"], [1, 2, 3, 3, 3, 3])
        self.assertEqual(out["up"], [3, 3, 3, 2, 2, 2, 2, 1])
        self.assertEqual(out["gray"], {"tier": 2, "good": 0})
        self.assertEqual(out["rtt"], 1)
        self.assertEqual(out["sample"], {"loss": 4, "rtt": 120})
        self.assertIsNone(out["empty"])
        self.assertEqual(out["tiers"], sorted(out["tiers"], reverse=True))

    def test_wired_into_call_page(self):
        calls = (ROOT / "static" / "calls.js").read_text(encoding="utf-8")
        self.assertIn("orysaCallExtras.bind", calls)
        self.assertIn("orysaCallExtras.unbind()", calls)
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertLess(app.index("/static/call-extras.js"),
                        app.index("/static/calls.js"))


if __name__ == "__main__":
    unittest.main()
