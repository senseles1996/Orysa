"""Bounded, in-process wakeups. Only authenticated HTTP reads carry content."""
from __future__ import annotations

from contextlib import contextmanager
import os
import selectors
import socket
import threading
import time

try:
    from websockets.frames import Opcode
    from websockets.protocol import State
    from websockets.server import ServerProtocol
except ImportError:  # Standalone installs still support polling.
    ServerProtocol = None


class Wakeups:
    def __init__(self, limit=64):
        self.enabled = (ServerProtocol is not None and os.getenv("WORKERS", "1") == "1"
                        and os.getenv("ORYSA_REALTIME", "1") == "1")
        self.limit = limit
        self.lock = threading.Lock()
        self.listeners = {}
        self.count = 0

    @contextmanager
    def listen(self, user_id):
        with _channel() as (reader, writer):
            with self.lock:
                admitted = self.count < self.limit and len(self.listeners.get(user_id, ())) < 4
                if admitted:
                    self.listeners.setdefault(user_id, set()).add(writer)
                    self.count += 1
            try:
                yield reader if admitted else None
            finally:
                if admitted:
                    with self.lock:
                        group = self.listeners[user_id]
                        group.remove(writer)
                        if not group:
                            del self.listeners[user_id]
                        self.count -= 1

    def notify(self, user_id, kind):
        # Never block a write transaction or fail an acknowledgement when
        # a tab disappears. The HTTP fallback also covers lost wakeups.
        with self.lock:
            for writer in self.listeners.get(user_id, ()):
                try:
                    writer.send(kind)
                except OSError:
                    pass


@contextmanager
def _channel():
    reader, writer = socket.socketpair()
    with reader, writer:
        writer.setblocking(False)
        yield reader, writer


@contextmanager
def _readers(*streams):
    # select() cannot watch fd >= 1024 on Linux, even with only two sockets.
    with selectors.DefaultSelector() as selector:
        for stream in streams:
            selector.register(stream, selectors.EVENT_READ)
        yield lambda timeout: {key.fileobj for key, _ in selector.select(timeout)}


def serve(handler, reader, origin, authorized):
    """Use the library's opening handshake, frame parser and control frames."""
    ws = ServerProtocol(origins=[origin], max_size=256)
    allowed = {"host", "upgrade", "connection", "origin", "sec-websocket-key", "sec-websocket-version"}
    headers = b"".join(f"{key}: {value}\r\n".encode("latin-1")
                       for key, value in handler.headers.raw_items() if key.lower() in allowed)
    ws.receive_data(handler.raw_requestline + headers + b"\r\n")
    events = ws.events_received()
    if not events:
        return handler.send_error(400)
    response = ws.accept(events[0])
    if response.status_code != 101:
        return handler.send_error(400)
    handler.close_connection = True
    sock = handler.connection
    sock.settimeout(4)

    def flush():
        for chunk in ws.data_to_send():
            if chunk:
                sock.sendall(chunk)

    handler.server.transfer_slot()
    ws.send_response(response)
    flush()
    with _readers(sock, reader) as wait:
        _pump(ws, sock, reader, authorized, flush, wait)


def _pump(ws, sock, reader, authorized, flush, wait):
    ping_at = time.monotonic() + 20
    waiting = False
    while ws.state is State.OPEN:
        readable = wait(max(0, ping_at - time.monotonic()))
        if sock in readable:
            data = sock.recv(2048)
            if not data:
                return
            ws.receive_data(data)
            for frame in ws.events_received():
                if frame.opcode is Opcode.PONG:
                    waiting = False
                elif frame.opcode in (Opcode.TEXT, Opcode.BINARY, Opcode.CONT) and ws.state is State.OPEN:
                    ws.send_close(1008, "Receive only")
            flush()
            if ws.state is not State.OPEN:
                return
        due = time.monotonic() >= ping_at
        if due and waiting:
            return
        if reader in readable or due:
            if not authorized():
                ws.send_close(1008, "Session expired")
                flush()
                return
            if due:
                ws.send_ping(b"")
                waiting = True
                ping_at = time.monotonic() + 20
            if reader in readable:
                # Combine bursts of ICE candidates and typing events.
                batch = reader.recv(4096)
                for kind in (b"message", b"ring", b"call", b"signal"):
                    if kind[:1] in batch:
                        ws.send_text(kind)
            flush()
