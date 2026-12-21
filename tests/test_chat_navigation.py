"""Unread windows and read receipts in a long direct conversation."""
import json
import unittest

import test_chat_archive as archive


class ChatNavigationTests(unittest.TestCase):
    path = archive.ChatArchiveTests.path
    setUp = archive.ChatArchiveTests.setUp
    insert = archive.ChatArchiveTests.insert
    get = archive.ChatArchiveTests.get

    def unread(self):
        return [row[0] for row in self.db.execute(
            "SELECT id FROM messages WHERE sender_id=? AND recipient_id=? AND read_at IS NULL ORDER BY id",
            (self.ids[1], self.ids[0]))]

    def receipts(self, after):
        return json.loads(self.get(f"/poll?after={after}", client=self.b, path="/messages/archive0"))

    def test_live_receipts_never_cross_an_unopened_window(self):
        with self.db:
            ids = []
            for n in range(231):
                ids.append(self.insert(body=f"Incoming {n}"))
                if n % 17 == 0:
                    self.insert(2, 0, body="Different conversation")
        live = self.get("")
        self.assertIn(f'data-pending-id="{ids[0]}" data-pending-count="131"', live)
        self.assertIn(f'id="msg-{ids[131]}"', live)
        self.assertNotIn(f'id="msg-{ids[130]}"', live)
        self.assertEqual(self.unread(), ids[:131])
        self.get(f"/poll?after={ids[-1]}&revision=0")
        self.assertEqual(self.unread(), ids[:131])
        state = self.receipts(ids[-1])
        self.assertIsNone(state["read_through"])
        self.assertCountEqual(state["read_ids"], ids[-100:])

        older = self.get(f"?unread={ids[0]}")
        self.assertIn(f'data-reading="1" data-pending-id="{ids[100]}" data-pending-count="31"', older)
        self.assertEqual(self.unread(), ids[100:131])
        self.assertEqual(self.receipts(ids[-1])["read_through"], ids[99])
        self.get("")
        self.assertEqual(self.unread(), ids[100:131])
        final = self.get(f"?unread={ids[100]}")
        self.assertIn('data-pending-id="" data-pending-count="0"', final)
        self.assertEqual(self.unread(), [])
        state = self.receipts(ids[-1])
        self.assertEqual(state["read_through"], ids[-1])
        self.assertNotIn("read_ids", state)
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM messages WHERE sender_id=? AND read_at IS NOT NULL", (self.ids[2],)
        ).fetchone()[0], 0)

    def test_browsing_and_invalid_cursors_do_not_acknowledge_messages(self):
        with self.db:
            unrelated = self.insert(2, 0, body="Outside")
            own = self.insert(0, 1, body="Outgoing")
            ids = [self.insert(body=f"Incoming {i}") for i in range(105)]
        for suffix in ("?saved=1", "?gallery=1", "?q=Incoming", f"?around={ids[2]}", f"?before={ids[60]}",
                       f"?unread={ids[0]}&gallery=1"):
            self.get(suffix)
        self.get("/poll?changes_only=1&revision=0")
        for value in (0, -5, "hello", f"{ids[0]}&around=5", f"{ids[0]}&unread={ids[1]}",
                      f"{ids[0]}&before=99", f"{ids[0]}&saved=1"):
            self.get(f"?unread={value}", 400)
        for cursor in (unrelated, own, ids[-1] + 1):
            self.get(f"?unread={cursor}", 404)
        self.assertEqual(self.unread(), ids)
        # Returning from a gallery polls only from the deferred window.
        self.get(f"/poll?after={ids[5] - 1}")
        self.assertEqual(self.unread(), ids[:5] + ids[55:])

    def test_unread_navigation_respects_local_clear_boundary(self):
        with self.db:
            hidden = self.insert(body="Cleared")
            self.db.execute("INSERT INTO dm_inbox(user_id,peer_id,cleared_through) VALUES(?,?,?)",
                            (*self.ids[:2], hidden))
            visible = [self.insert(body=f"New {n}") for n in range(102)]
        self.get(f"?unread={hidden}", 404)
        page = self.get("")
        self.assertIn(f'data-pending-id="{visible[0]}" data-pending-count="2"', page)
        self.get(f"?unread={visible[0]}")
        self.assertEqual(self.unread(), [hidden])
