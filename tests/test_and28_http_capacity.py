"""Short admission grace, sustained overload and recovery on a single accept loop."""
import unittest
from unittest.mock import Mock, call, patch
from http.server import ThreadingHTTPServer

from test_app import social_app


class HttpCapacity(unittest.TestCase):
    def setUp(self):
        self.server = social_app.BoundedThreadingHTTPServer(
            ("127.0.0.1", 0), social_app.SocialHandler, max_connections=1)
        self.addCleanup(self.server.server_close)

    def test_timeout_once_then_fast_rejection_and_recovery(self):
        server = self.server
        server.request_slots = Mock()
        server.request_slots.acquire.side_effect = [False, False, True, True]
        with patch.object(server, "shutdown_request") as shutdown, \
                patch.object(ThreadingHTTPServer, "process_request") as start:
            clients = [Mock() for _ in range(4)]
            for client in clients:
                server.process_request(client, None)
            self.assertEqual(server.request_slots.acquire.call_args_list, [
                call(timeout=0.35), call(timeout=0.0), call(timeout=0.0), call(timeout=0.35)])
            self.assertEqual(start.call_args_list, [call(c, None) for c in clients[2:]])
            self.assertEqual(shutdown.call_args_list, [call(c) for c in clients[:2]])
            for client in clients[:2]:
                reply = client.sendall.call_args.args[0]
                self.assertTrue(reply.startswith(b"HTTP/1.1 503"))
                self.assertIn(b"\r\nRetry-After: 1\r\n", reply)

    def test_short_burst_reuses_one_slot(self):
        from threading import Timer
        server = self.server
        self.assertTrue(server.request_slots.acquire(blocking=False))
        with patch.object(ThreadingHTTPServer, "process_request") as start:
            timer = Timer(0.02, server.request_slots.release)
            timer.start()
            try:
                request = Mock()
                server.process_request(request, None)
                start.assert_called_once_with(request, None)
                self.assertFalse(server.request_slots.acquire(blocking=False))
            finally:
                timer.join()
