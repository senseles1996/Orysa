"""Offline tests, including hostile PR metadata and truncated responses."""
import os
import unittest
from unittest.mock import patch

from scripts import qa_overview as qa


def pr(number):
    return {"number": number, "head": {"ref": "branch"}}


class OverviewTests(unittest.TestCase):
    def test_groups_links_renames_and_untrusted_markdown(self):
        injection = "](https://bad.invalid)\n## impostor <img> @everyone"
        first = dict(pr(5), title=injection+" AND-89", body="and-89 AND-3",
                     head={"ref": "feature/and-11_test"})
        a = [{"filename": p} for p in ("app.py", "static/chat-pool.js",
                                        "migrations/baseline.py", "static/"+injection)]
        b = [{"filename": "new.py", "previous_filename": "app.py"}, *a[1:]]

        def fetch(path):
            if "state=open" in path:
                return [first, pr(6)], False
            return (a if "/5/" in path else b), False

        report = qa.overview("org/project", "qa-team", fetch)
        for token in ("impostor", "bad.invalid", "<img>", "@everyone"):
            self.assertNotIn(token, report)
        for token in ("AND-3", "AND-11", "AND-89"):
            self.assertIn(f"[{token}](https://linear.app/qa-team/issue/{token})", report)
        self.assertIn("Немає AND", report)
        self.assertIn("https://github.com/org/project/pull/5", report)
        self.assertIn("Міграції | 1", report)
        self.assertIn("`app.py` | 1", report)
        self.assertIn("`static/*` | 2", report)
        self.assertIn("Ігри", report)
        self.assertNotIn("Неповний", report)
        for workspace in ("", "evil)/\n# secret"):
            plain = qa.overview("org/project", workspace, fetch)
            self.assertNotIn("linear.app", plain)
            self.assertIn("AND-11", plain)

    def test_pages_and_limits(self):
        paths = []
        def fetch(path):
            paths.append(path)
            if "state=open" in path:
                return [pr(len(paths))], len(paths)==1
            return [{"filename": "app.py"}], True
        result = qa.overview("org/project", fetch=fetch)
        self.assertEqual(len(paths), 6)
        self.assertIn("/2/files?per_page=100&page=2", paths[-1])
        self.assertIn("Неповний", result)
        self.assertIn("†", result)
        self.assertIn("`app.py` | 1", result)
        paths.clear()
        with patch.object(qa, "MAX_CALLS", 3):
            self.assertIn("Неповний", qa.overview("org/project", fetch=fetch))
        self.assertEqual(len(paths), 3)

    def test_api_failure_and_bad_input(self):
        def denied(path):
            raise OSError("secret-token")
        report = qa.overview("org/project", fetch=denied)
        self.assertNotIn("secret-token", report)
        self.assertIn("Неповний", report)
        with self.assertRaises(ValueError):
            qa.overview("org/project](bad)", fetch=denied)
        self.assertNotIn("Неповний", qa.overview("org/proj", fetch=lambda _: ([], False)))
        self.assertEqual(qa.issues({"title": "BAND-17 AND-22a _AND-4_ AND-0"}), [4])

    @patch.dict(os.environ, {"GITHUB_TOKEN": "mock"})
    @patch("scripts.qa_overview.http.client.HTTPSConnection")
    def test_read_only_no_redirect(self, connection):
        conn = connection.return_value
        conn.getresponse.return_value.status = 302
        self.assertIn("Неповний", qa.overview("org/project"))
        connection.assert_called_once_with("api.github.com", timeout=8)
        conn.request.assert_called_once()
        self.assertEqual(conn.request.call_args.args[0], "GET")
        conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
