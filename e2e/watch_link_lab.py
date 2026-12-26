"""Opt-in, process-local invitation codes for loopback browser tests only."""

from ipaddress import ip_address
import secrets
from threading import Lock
import time


TTL_SECONDS = 30 * 60
MAX_PER_OWNER = 16
MAX_CODES = 512


def _valid_ids(owner, post):
    return all(type(value) is int and 0 < value < 2**63 for value in (owner, post))


class _Registry:
    def __init__(self, clock):
        self._clock = clock
        self._lock = Lock()
        self._codes = {}

    def create(self, owner: int, post: int) -> str:
        if not _valid_ids(owner, post):
            raise ValueError("Invalid invitation identifiers")
        with self._lock:
            now = self._clock()
            key = (owner, post)
            token = secrets.token_urlsafe(24)
            # Insertion order gives oldest-first eviction, even with a frozen clock.
            self._codes.pop(key, None)
            for pair, (_, expires) in list(self._codes.items()):
                if expires <= now:
                    del self._codes[pair]
            owned = [pair for pair in self._codes if pair[0] == owner]
            if len(owned) >= MAX_PER_OWNER:
                del self._codes[owned[0]]
            if len(self._codes) >= MAX_CODES:
                del self._codes[next(iter(self._codes))]
            self._codes[key] = (token, now + TTL_SECONDS)
            return token

    def revoke(self, owner: int, post: int) -> None:
        if _valid_ids(owner, post):
            with self._lock:
                self._codes.pop((owner, post), None)

    def valid(self, owner: int, post: int, token) -> bool:
        if (not _valid_ids(owner, post) or type(token) is not str
                or len(token) != 32 or not token.isascii()):
            return False
        with self._lock:
            key = (owner, post)
            item = self._codes.get(key)
            if item is None:
                return False
            expected, expires = item
            if self._clock() >= expires:
                del self._codes[key]
                return False
            return secrets.compare_digest(expected, token)


def enable(server, clock=time.monotonic):
    """Attach a fresh registry only to an explicitly selected local test server."""
    if not ip_address(server.server_address[0]).is_loopback:
        raise ValueError("Loopback server required")
    if not callable(clock):
        raise TypeError("Clock must be callable")
    server.watch_link_lab = _Registry(clock)
    return server.watch_link_lab
