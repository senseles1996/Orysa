import io
import os
from unittest import TestCase, mock
from scripts import railway_release as release


class Response(io.BytesIO):
    status = 200


class RailwayReleaseTest(TestCase):
    @mock.patch.dict(os.environ, {}, clear=True)
    @mock.patch.object(release, "urlopen")
    def test_missing_credentials_do_not_touch_service(self, request):
        release.main()
        request.assert_not_called()

    @mock.patch.dict(os.environ, {"RAILWAY_API_TOKEN": "test", "RAILWAY_SERVICE_ID": "service",
                                  "RAILWAY_ENVIRONMENT_ID": "env", "GITHUB_SHA": "abc"}, clear=True)
    @mock.patch.object(release.time, "sleep")
    @mock.patch.object(release, "urlopen")
    @mock.patch.object(release.Path, "read_bytes", return_value=b"abc")
    def test_waits_for_exact_release(self, read, request, sleep):
        healthy = b'{"ok":true}'
        request.side_effect = [Response(data) for data in [
            b'{"data":{"serviceInstanceRedeploy":true}}', healthy, healthy, b"old",
            healthy, healthy, b"abc", b"abc", b"abc", b"abc", b"abc", b"abc", b"abc"]]
        release.main()
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(request.call_args_list[0].args[0].full_url, release.API)
