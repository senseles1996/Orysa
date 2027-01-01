import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import managed_turn
from scripts.media_worker import reclaim_idle_wal
from scripts.humanoit_inspect import inspect_glb
from scripts.humanoit_rig import transfer_expression
from turn_server import issue_turn


class RelayMediaTests(unittest.TestCase):
    @patch.dict(os.environ, {"CF_TURN_KEY_ID": "examplekey", "CF_TURN_API_TOKEN": "fake-test-token-only"}, clear=True)
    @patch("managed_turn.http.client.HTTPSConnection")
    def test_managed(self, https):
        conn = https.return_value
        response = conn.getresponse.return_value
        response.status = 201
        route = "turns:turn.cloudflare.com:443?transport=tcp"
        response.read.return_value = json.dumps({"iceServers": [
            {"urls":["stun:stun.cloudflare.com:3478"]},
            {"urls":[route, "turn:unknown.invalid:80"], "username":"user","credential":"session"}]}).encode()
        self.assertEqual(issue_turn(), {"urls":[route],"username":"user","credential":"session"})
        self.assertEqual(conn.request.call_args.kwargs["body"], b'{"ttl":3600}')
        conn.close.assert_called_once()
        for bad in (b"{}", b"bad", b"[]" , b"x"*16385):
            response.read.return_value = bad
            self.assertIsNone(issue_turn())
        response.status = 302
        self.assertIsNone(issue_turn())
        conn.request.side_effect = TimeoutError
        self.assertIsNone(issue_turn())
        with patch.dict(os.environ, {"TURN_URL":"turn:relay.invalid", "TURN_SHARED_SECRET":"local"*10}):
            self.assertEqual(issue_turn()["urls"], ["turn:relay.invalid"])

    def test_idle_wal(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"test.db"
            a = sqlite3.connect(db)
            b = sqlite3.connect(db)
            try:
                a.execute("pragma journal_mode=wal")
                a.execute("pragma wal_autocheckpoint=0")
                a.execute("create table samples(value blob)")
                b.execute("begin")
                b.execute("select * from samples").fetchall()
                a.execute("insert into samples values(zeroblob(3000000))")
                a.commit()
                reclaim_idle_wal(a, db)
                self.assertEqual(b.execute("select count(*) from samples").fetchone()[0], 0)
                b.rollback()
                reclaim_idle_wal(a, db)
                self.assertEqual(Path(str(db)+"-wal").stat().st_size, 0)
                self.assertEqual(a.execute("pragma busy_timeout").fetchone()[0], 5000)
                self.assertEqual(b.execute("select length(value) from samples").fetchone()[0], 3000000)
                self.assertEqual(a.execute("pragma integrity_check").fetchone()[0], "ok")
            finally:
                a.close()
                b.close()

    def test_expression(self):
        root = Path(__file__).resolve().parents[1]/"static"/"models"
        a,b = [inspect_glb(root/(name+".glb"),rig=True)["rig"] for name in ("marta","denys")]
        weights = [0.0]*36
        for n in ("mouthSmileLeft","mouthPucker","jawOpen"):
            weights[a["face_controls"][n]["target"]] = .7
        output = transfer_expression(a,b,weights)
        self.assertEqual(output["unsupported_active"], ["mouthPucker"])
        self.assertIn({**b["face_controls"]["mouthSmileLeft"], "weight":.7},output["channels"])
        self.assertEqual(len(output["channels"]),23)
        for bad in ([float("nan")]*36, [], [1.1]*36):
            with self.assertRaises(ValueError):
                transfer_expression(a,b,bad)

    def test_temporal_transfer(self):
        from scripts.humanoit_rig import transfer_sequence
        root = Path(__file__).resolve().parents[1]/"static"/"models"
        a,b = [inspect_glb(root/(name+".glb"),rig=True)["rig"] for name in ("marta","denys")]
        neutral, active = [0.0]*36, [1.0]*36
        def sample(times):
            frames = [(0, neutral)] + [(t,active) for t in times]
            result = list(transfer_sequence(a,b,frames))[-1]
            return {c["target"]:c["weight"] for c in result["channels"]}
        single, double = sample([32]), sample([16,32])
        for index in single:
            self.assertAlmostEqual(single[index], double[index])
        self.assertGreater(single[b["face_controls"]["eyeBlinkLeft"]["target"]],
                           single[b["face_controls"]["browInnerUp"]["target"]])
        self.assertEqual(set(sample([300]).values()), {1.0})
        with self.assertRaises(ValueError):
            sample([40,35])

    def test_turn_check_is_offline_by_default(self):
        from scripts import turn_check
        with patch.dict(os.environ, {}, clear=True), patch("builtins.print") as out, \
                patch.object(turn_check, "issue_turn") as issue:
            self.assertEqual(turn_check.check(), 2)
            os.environ.update(CF_TURN_KEY_ID="examplekey", CF_TURN_API_TOKEN="fake-test-token-only")
            self.assertEqual(turn_check.check(), 0)
            issue.assert_not_called()
            issue.return_value = None
            self.assertEqual(turn_check.check(True), 1)
            issue.return_value = {"credential":"private-credential"}
            self.assertEqual(turn_check.check(True), 0)
            self.assertNotIn("private-credential", str(out.call_args_list))
            self.assertNotIn("fake-test-token-only", str(out.call_args_list))
