import ast
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from scripts import railway_release as release
from scripts.wardrobe_appendix import ACTORS, Appendix, digest, original_bytes


class Response(io.BytesIO):
    status = 200


class RailwayReleaseTest(TestCase):
    def test_game_release_tracks_the_full_live_catalog(self):
        root = Path(__file__).resolve().parents[1]
        module = ast.parse((root / "app.py").read_text(encoding="utf-8"))
        groups = [ast.literal_eval(stmt.value) for stmt in module.body
                  if isinstance(stmt, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "_CHAT_EXTRAS" for t in stmt.targets)]
        self.assertEqual(len(groups), 1)
        expected = {f"{name}.{ext}" for name in groups[0] for ext in ("js", "css")}
        self.assertCountEqual(release.GAME_FILES, expected)
        for name in expected:
            self.assertEqual(release.CLIENT_FILES.count(name), 1)
            self.assertTrue((root / "static" / name).is_file(), name)

    @mock.patch.dict(os.environ, {"GITHUB_SHA": "abc"})
    @mock.patch.object(release, "client_bytes", return_value=b"new")
    def test_mixed_game_release_is_rejected(self, read):
        for name in ("sports-core.js", "chat-pool.js", "chat-rally.css", "chat-play.js"):
            def respond(url, timeout):
                if "/static/" in url:
                    return Response(b"old" if url.endswith("/" + name + "?release=abc") else b"new")
                return Response(b'{"ok":true,"commit":"abc","disk_free_mb":2048}')
            with self.subTest(name=name), mock.patch.object(release, "urlopen", side_effect=respond):
                self.assertFalse(release.current())

    def test_shared_closets_match_exact_docker_reconstruction(self):
        with Appendix(Path(".")) as pack:
            for actor in ACTORS:
                with self.subTest(actor=actor):
                    path = f"static/models/{actor}-closet.glb"
                    expected = pack.manifest["actors"][actor]
                    self.assertEqual(digest(release.client_bytes(path)), expected["result_sha256"])
                    self.assertNotEqual(digest(release.client_bytes(path)), expected["base_sha256"])

    def test_original_closet_cannot_pass_release_verification(self):
        actor = "marta"
        name = f"models/{actor}-closet.glb"
        with Appendix(Path(".")) as pack:
            rebuilt = pack.reconstruct(actor)
        original = original_bytes(Path("."), actor)

        def response(clothing):
            def public(url, timeout):
                if "/static/" in url:
                    return Response(clothing)
                return Response(b'{"ok":true,"commit":"abc","disk_free_mb":2048}')
            return public

        with mock.patch.dict(os.environ, {"GITHUB_SHA": "abc"}), \
                mock.patch.object(release, "CLIENT_FILES", (name,)), \
                mock.patch.object(release, "urlopen", side_effect=response(original)):
            self.assertFalse(release.current())
        with mock.patch.dict(os.environ, {"GITHUB_SHA": "abc"}), \
                mock.patch.object(release, "CLIENT_FILES", (name,)), \
                mock.patch.object(release, "urlopen", side_effect=response(rebuilt)):
            self.assertTrue(release.current())

    def test_split_release_file_matches_docker(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            parts = base / "assets-b64/static"
            parts.mkdir(parents=True)
            (parts / "example.glb.b64.part002").write_bytes(b"sbG8=")
            first = parts / "example.glb.b64.part001"
            first.write_bytes(b"aGV")
            with mock.patch.object(release, "Path", return_value=base / "assets-b64"):
                self.assertEqual(release.client_bytes("static/example.glb"), b"hello")
                first.unlink()
                with self.assertRaises(ValueError):
                    release.client_bytes("static/example.glb")

    @mock.patch.dict(os.environ, {}, clear=True)
    @mock.patch.object(release, "urlopen")
    def test_missing_credentials_do_not_touch_service(self, request):
        release.main()
        request.assert_not_called()

    @mock.patch.dict(os.environ, {"RAILWAY_API_TOKEN": "test", "RAILWAY_SERVICE_ID": "service",
                                  "RAILWAY_ENVIRONMENT_ID": "env", "GITHUB_SHA": "abc"}, clear=True)
    @mock.patch.object(release.time, "sleep")
    @mock.patch.object(release, "urlopen")
    @mock.patch.object(release, "client_bytes", return_value=b"abc")
    def test_waits_for_exact_release(self, read, request, sleep):
        healthy = b'{"ok":true,"commit":"abc"}'
        version = b'{"commit":"abc"}'
        low = b'{"ok":true,"checks":{"disk":"ok"},"disk_free_mb":310}'
        request.side_effect = [Response(data) for data in [
            b'{"data":{"serviceInstanceRedeploy":true}}', healthy, low, version, b"old",
            healthy, low, version, *([b"abc"] * len(release.CLIENT_FILES))]]
        with mock.patch("builtins.print") as log:
            release.main()
        warnings = [call.args[0] for call in log.call_args_list if call.args[0].startswith("::warning::")]
        self.assertEqual(len(warnings), 1)
        self.assertIn("310 МБ", warnings[0])
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(request.call_args_list[0].args[0].full_url, release.API)

    @mock.patch.dict(os.environ, {"GITHUB_SHA": "abc"})
    @mock.patch.object(release, "urlopen")
    @mock.patch.object(release, "client_bytes", return_value=b"new")
    def test_stale_showroom_blocks_release(self, read, request):
        def public_file(url, timeout):
            if url == release.BASE + "/static/showroom.js?release=abc":
                return Response(b"old")
            if "/static/" in url:
                return Response(b"new")
            return Response(b'{"ok":true,"commit":"abc","disk_free_mb":2048}')

        request.side_effect = public_file
        self.assertFalse(release.current())
        request.assert_any_call(release.BASE + "/static/showroom.js?release=abc", timeout=10)

    def test_stale_radio_or_shared_player_blocks_release(self):
        for stale in ("radio.js", "radio-player.js", "radio-library.js", "radio-navigation.js", "radio-room.js", "radio.css", "chat-together.js", "chat-together.css",
                      "together-music.js", "together-video.js"):
            def respond(url, timeout):
                if "/static/" in url:
                    return Response(b"old" if url.endswith("/" + stale + "?release=abc") else b"new")
                return Response(b'{"ok":true,"commit":"abc","disk_free_mb":2048}')
            with self.subTest(stale=stale), mock.patch.dict(os.environ, {"GITHUB_SHA":"abc"}), \
                    mock.patch.object(release, "client_bytes", return_value=b"new"), \
                    mock.patch.object(release, "urlopen", side_effect=respond):
                self.assertFalse(release.current())

    @mock.patch.dict(os.environ, {"GITHUB_SHA": "abcdef0" + "1" * 33})
    @mock.patch.object(release, "urlopen")
    def test_requires_exact_server_revision(self, request):
        for commit in ("unknown", "abcdef0" + "2" * 33):
            request.side_effect = [Response(b'{"ok":true,"commit":"abcdef0"}'),
                                   Response(b'{"ok":true}'),
                                   Response(('{"commit":"' + commit + '"}').encode())]
            self.assertFalse(release.current())
        request.side_effect = [Response(b'{"ok":true,"commit":"unknown"}')]
        self.assertFalse(release.current())

    @mock.patch.object(release, "urlopen")
    def test_project_token_only_after_explicit_auth_rejection(self, request):
        for denied in (self.denied(403), self.denied(401),
                       Response(b'{"errors":[{"extensions":{"code":"UNAUTHENTICATED"}}]}')):
            request.reset_mock()
            request.side_effect = [denied, Response(b'{"data":{"serviceInstanceRedeploy":true}}')]
            release.redeploy("test-token", "service", "env")
            first, second = [call.args[0] for call in request.call_args_list]
            self.assertEqual(first.get_header("Authorization"), "Bearer test-token")
            self.assertFalse(first.has_header("Project-access-token"))
            self.assertEqual(second.get_header("Project-access-token"), "test-token")
            self.assertFalse(second.has_header("Authorization"))
            self.assertEqual(first.data, second.data)
            self.assertEqual(second.full_url, release.API)

    @staticmethod
    def denied(code):
        return release.HTTPError(release.API, code, "test-token", {}, Response(b"test-token"))

    @mock.patch.object(release, "urlopen")
    def test_rejections_never_echo_response_data(self, request):
        request.side_effect = [self.denied(401), self.denied(403)]
        with self.assertRaises(SystemExit) as error:
            release.redeploy("test-token", "service", "env")
        self.assertEqual(request.call_count, 2)
        self.assertNotIn("test-token", str(error.exception))
        self.assertIn("HTTP 403", str(error.exception))

    @mock.patch.object(release, "urlopen")
    def test_no_duplicate_mutation_after_uncertain_result(self, request):
        cases = [self.denied(429), self.denied(500), TimeoutError("test-token"),
                 Response(b"invalid test-token"), Response(b'{"data": null}'),
                 Response(b'{"errors":[{"message":"test-token"}]}'),
                 Response(b'{"data":{"serviceInstanceRedeploy":true},'
                          b'"errors":[{"extensions":{"code":"UNAUTHENTICATED"}}]}')]
        for failed in cases:
            request.reset_mock()
            request.side_effect = [failed]
            with self.assertRaises(SystemExit) as error:
                release.redeploy("test-token", "service", "env")
            self.assertNotIn("test-token", str(error.exception))
            request.assert_called_once()

    def test_redirect_cannot_forward_project_token(self):
        self.assertIsNone(release.NoRedirect().redirect_request(
            None, None, 302, "redirect", {}, "https://example.invalid/"))
