"""Loopback-only impairment for the isolated coturn UDP test."""
import heapq
import selectors
import socket
import threading
import time
from contextlib import contextmanager, ExitStack


@contextmanager
def mobile_link():
    """Forward each local TURN client via a separate socket, preserving allocations."""
    impaired = threading.Event()
    stop = threading.Event()
    with ExitStack() as resources:
        events = resources.enter_context(selectors.DefaultSelector())

        def channel():
            return resources.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))

        listener = channel()
        listener.bind(("127.0.0.1", 3478))
        events.register(listener, selectors.EVENT_READ)
        channels = {}
        queue = []

        def forward():
            index = 0
            while not stop.is_set():
                now = time.monotonic()
                while queue and queue[0][0] <= now:
                    _, _, upstream, payload = heapq.heappop(queue)
                    upstream.send(payload)
                for key, _ in events.select(.005):
                    if key.fileobj is not listener:
                        listener.sendto(key.fileobj.recv(65535), key.data)
                        continue
                    payload, client = listener.recvfrom(65535)
                    if client not in channels:
                        stream = channels[client] = channel()
                        stream.connect(("127.0.0.1", 3479))
                        events.register(stream, selectors.EVENT_READ, client)
                    stream = channels[client]
                    if not impaired.is_set():
                        stream.send(payload)
                        continue
                    # Both uplinks add 240 ms. Drop every 16th datagram.
                    index += 1
                    if index % 16:
                        heapq.heappush(queue, (time.monotonic() + .240, index, stream, payload))

        worker = threading.Thread(target=forward, daemon=True)
        worker.start()
        try:
            yield impaired
        finally:
            stop.set()
            worker.join()
