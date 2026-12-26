"""Two bounded, authenticated WebSocket clients per live table.

Inputs are just paddle positions. The server uses one monotonic clock per table,
and sessions only persist the scores at a point boundary. No background threads.
"""
from contextlib import contextmanager
import json
import math
import select
import threading
import time


import realtime

FRAME = 1/30


def target(value):
    if (not isinstance(value, list) or len(value) != 2 or
            any(type(n) not in (int, float) or not math.isfinite(n) for n in value)
            or not -1 <= value[0] <= 1 or not 0 <= value[1] <= 1):
        raise ValueError
    return value


class Table:
    def __init__(self, game, scores, solo, *, level="club", long_set=False):
        self.lock = threading.Lock()
        import chat_live_physics as physics
        self.physics = physics
        self.state = physics.new(game, level=level, long_set=long_set)
        self.state["scores"] = list(scores)
        self.saved = tuple(scores)
        self.solo = solo
        self.players = [None, None]
        self.targets = [None, None]
        self.seen = [0., 0.]
        self.active = False
        self.last = self.touched = time.monotonic()

    def join(self, seat, key):
        with self.lock:
            self.active = False
            self.players[seat] = key
            self.targets[seat] = None
            self.seen[seat] = self.touched = time.monotonic()

    def leave(self, seat, key):
        with self.lock:
            if self.players[seat] == key:
                self.players[seat] = None
                self.active = False
                self.touched = time.monotonic()

    def frame(self, seat, key, heartbeat, position, save):
        with self.lock:
            if self.players[seat] != key:
                return None
            now = self.touched = time.monotonic()
            if heartbeat:
                self.seen[seat] = now
            if position is not None:
                self.targets[seat] = position
            active = all(self.players[i] and now-self.seen[i] < 1.65
                         for i in range(1 if self.solo else 2))
            if active and not self.active:
                self.state["countdown"] = 1.2
                self.last = now
            self.active = active
            elapsed = now-self.last
            if active and not self.state["done"] and elapsed >= 1/120:
                self.physics.step(self.state, min(.085, elapsed), self.targets, bot=1 if self.solo else None)
                self.last = now
            scores = tuple(self.state["scores"])
            if scores != self.saved:
                if not self.solo:
                    save(scores, self.state["done"], self.state["winner"])
                self.saved = scores
            return {"active": active, "frame": self.physics.view(self.state)}


class Tables:
    def __init__(self):
        self.lock = threading.Lock()
        self.rooms = {}
        self.counts = {}

    @contextmanager
    def reserve(self, uid):
        with self.lock:
            count = self.counts.get(uid, 0)
            granted = count < 3 and sum(self.counts.values()) < 64
            if granted:
                self.counts[uid] = count+1
        try:
            yield granted
        finally:
            if granted:
                with self.lock:
                    self.counts[uid] -= 1
                    if not self.counts[uid]:
                        del self.counts[uid]

    def enter(self, room, game, scores, solo, seat, key):
        with self.lock:
            # Evict only abandoned tables. Keep the exact ball and paddle
            # velocities for reconnects, including a whole minute offline.
            now = time.monotonic()
            self.rooms = {k: v for k, v in self.rooms.items()
                          if any(v.players) or now-v.touched < 1800}
            if room not in self.rooms:
                if len(self.rooms) >= 256:
                    idle = [(v.touched, k) for k,v in self.rooms.items() if not any(v.players)]
                    if not idle:
                        raise LookupError
                    del self.rooms[min(idle)[1]]
                # Only the authenticated practice record can select these rules.
                # The client cannot override a table at join or reconnect.
                if solo:
                    self.rooms[room] = Table(game.game, scores, True, level=game.level, long_set=game.long_set)
                else:
                    self.rooms[room] = Table(game, scores, False)
            table = self.rooms[room]
            table.join(seat, key)
            return table


def serve(handler, origin, uid, authenticate, save):
    ws = realtime.ServerProtocol(origins=[origin], max_size=512)
    allowed = {"host", "upgrade", "connection", "origin", "sec-websocket-key", "sec-websocket-version"}
    headers = b"".join(f"{k}: {v}\r\n".encode("latin-1")
                       for k, v in handler.headers.raw_items() if k.lower() in allowed)
    ws.receive_data(handler.raw_requestline + headers + b"\r\n")
    events = ws.events_received()
    if not events:
        return handler.send_error(400)
    response = ws.accept(events[0])
    if response.status_code != 101:
        return handler.send_error(400)
    sock = handler.connection
    handler.close_connection = True
    sock.settimeout(2)

    def flush():
        for chunk in ws.data_to_send():
            if chunk:
                sock.sendall(chunk)

    def end(code):
        if ws.state is realtime.State.OPEN:
            ws.send_close(code)
        flush()

    handler.server.transfer_slot()
    ws.send_response(response)
    flush()
    key, table, position = object(), None, None
    now = epoch = time.monotonic()
    check = now+2
    due = now+4
    packets, heartbeat = 0, False
    try:
        while ws.state is realtime.State.OPEN:
            now = time.monotonic()
            if now-epoch >= 1:
                epoch, packets = now, 0
            if now >= due:
                if table is None or now-table.seen[seat] > 7:
                    return end(4001)
                if now >= check:
                    authenticate(hello)
                    check = now+2
                result = table.frame(seat, key, heartbeat, position, save)
                if result is None:
                    return end(4009)
                heartbeat, position = False, None
                ws.send_text(json.dumps(result, separators=(",", ":"), allow_nan=False).encode())
                flush()
                if result["frame"]["done"]:
                    return end(1000)
                due = now + (FRAME if result["active"] else .14)
            ready, _, _ = select.select([sock], [], [], max(0., due-time.monotonic()))
            if not ready:
                continue
            data = sock.recv(4096)
            if not data:
                return
            ws.receive_data(data)
            for frame in ws.events_received():
                packets += 1
                if packets > 120:
                    return end(1008)
                if frame.opcode in (realtime.Opcode.CLOSE, realtime.Opcode.PONG, realtime.Opcode.PING):
                    continue
                if frame.opcode is not realtime.Opcode.TEXT or not frame.fin:
                    return end(1008)
                value = json.loads(frame.data.decode("utf-8"))
                if table is None:
                    hello = value
                    room, game, scores, seat, solo = authenticate(hello)
                    table = handler.server.tables.enter(room, game, scores, solo, seat, key)
                    due = time.monotonic()
                elif value is not None:
                    position = target(value)
                heartbeat = True
            flush()
    except (ValueError, LookupError, OverflowError):
        end(1008)
    finally:
        if table:
            table.leave(seat, key)
