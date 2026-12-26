
"""Route registry for Orysa.

Extracted from the giant _route method in app.py.
Register routes here (or via the registration function in app.py)
so new endpoints are easier to add and audit.
"""

from __future__ import annotations
import re
from typing import Callable, Any

Handler = Callable[..., None]

class Router:
    """Simple exact + regex router.

    Exact matches are O(1). Patterns are checked in registration order.
    """

    def __init__(self) -> None:
        self.exact: dict[tuple[str, str], Handler] = {}
        self.patterns: list[tuple[str, re.Pattern[str], Handler]] = []

    def add(self, method: str, path: str, handler: Handler) -> None:
        """Register an exact path match."""
        self.exact[(method.upper(), path)] = handler

    def add_pattern(self, method: str, pattern: str, handler: Handler) -> None:
        """Register a regex. Captured groups are passed as positional args."""
        self.patterns.append((method.upper(), re.compile(pattern), handler))

    def match(self, method: str, path: str, handler_self: Any) -> bool:
        """Try to dispatch. Returns True if a route matched."""
        method = method.upper()
        key = (method, path)
        if key in self.exact:
            self.exact[key](handler_self)
            return True
        for mth, regex, h in self.patterns:
            if mth == method and (m := regex.fullmatch(path)):
                h(handler_self, *m.groups())
                return True
        return False



    def list_routes(self) -> list[tuple[str, str]]:
        """Return list of (method, path) for all exact routes."""
        return sorted(self.exact.keys())

    def has_conflicts(self) -> list[str]:
        """Check for potential issues (placeholder for future)."""
        return []

    def summary(self) -> str:
        """Return a human-readable summary of registered routes."""
        exact, patterns = self.count()
        return f"Router: {exact} exact, {patterns} patterns"

    def count(self) -> tuple[int, int]:
        """Return (exact_count, pattern_count)."""
        return len(self.exact), len(self.patterns)

# Global instance used by SocialHandler
router = Router()
