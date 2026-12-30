"""Real HTTP responses from the feed and both halves of the inbox."""
import unittest

import test_chat_archive as archive


class Previews(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    insert = archive.ChatArchiveTests.insert

    def page(self, path):
        self.db.commit()
        status, _, body = self.a.request("GET", path)
        self.assertEqual(status, 200)
        return body

    def test_preview_uses_three_visible_comments_per_post(self):
        a, b, c = self.ids
        for number in range(2):
            self.assertEqual(self.b.post_json("/posts", {"body": f"Post {number}"})[0], 201)
            post = self.db.execute("SELECT MAX(id) FROM posts WHERE author_id=?", (b,)).fetchone()[0]
            self.db.executemany("INSERT INTO comments(post_id,author_id,body,created_at)"
                                " VALUES (?,?,?,datetime('now'))",
                                [(post, b if i < 5 else c, f"preview-{number}-{i}") for i in range(9)])
            self.db.commit()
        self.db.execute("INSERT INTO blocks VALUES (?,?,datetime('now'))", (c, a))
        body = self.page("/?feed=all")
        for n in range(2):
            for i in (0, 1, 5, 6, 7, 8):
                self.assertNotIn(f"preview-{n}-{i}", body)
            positions = [body.index(f"preview-{n}-{i}") for i in (2, 3, 4)]
            self.assertEqual(positions, sorted(positions))

    def test_hidden_newest_and_cleared_history(self):
        a, b, c = self.ids
        previous = self.insert(body="previous-visible")
        outgoing = self.insert(0, 1, body="outgoing-visible")
        newest = self.insert(body="newest-hidden")
        self.insert(2, 0, body="another-peer")
        self.db.execute("INSERT INTO dm_hides VALUES (?,?)", (a, newest))
        first = self.page("/messages")
        self.assertIn("outgoing-visible", first)
        self.assertNotIn("newest-hidden", first)
        self.assertNotIn("previous-visible", first)
        self.assertLess(first.index("another-peer"), first.index("outgoing-visible"))
        self.db.execute("INSERT INTO dm_hides VALUES (?,?)", (a, outgoing))
        self.assertIn("previous-visible", self.page("/messages"))
        self.db.execute("INSERT INTO dm_inbox(user_id,peer_id,cleared_through) VALUES (?,?,?)",
                        (a, b, previous))
        self.assertNotIn("previous-visible", self.page("/messages"))
        self.db.execute("INSERT INTO blocks VALUES (?,?,datetime('now'))", (a, c))
        self.assertNotIn("another-peer", self.page("/messages"))
