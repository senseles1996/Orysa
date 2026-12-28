"""Opt-in Sentry. Construct anonymous, bounded events instead of exporting exceptions."""
import os
import re
import sys
from pathlib import Path

_sdk = None
_JS = {"app.js", "orysa-ui.js", "meet.js", "calls.js", "video-notes.js",
       "radio.js", "chat-together.js", "feed-video.js", "phone-video.js",
       "fluid-boot.js", "clear-nav.js", "chat-inbox.js", "world-profile.js"}


def _minimal(event, hint):
    # Discard SDK scope, trace context, server identity, breadcrumbs and request data.
    return {k: event[k] for k in ("event_id", "platform", "timestamp", "release",
            "level", "environment", "exception", "fingerprint") if k in event}


def configure(version):
    global _sdk
    _sdk = None
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if not dsn:
        return
    try:
        if not dsn.startswith("https://"):
            raise ValueError
        import sentry_sdk
        sentry_sdk.init(dsn=dsn, release="orysa@" + version,
                        environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
                        default_integrations=False, send_default_pii=False,
                        max_breadcrumbs=0, include_local_variables=False,
                        include_source_context=False, auto_session_tracking=False,
                        send_client_reports=False, before_send=_minimal)
        _sdk = sentry_sdk
    except Exception:
        print("Sentry unavailable; error reporting disabled", file=sys.stderr)


def enabled():
    return _sdk is not None


def _send(platform, kind, frames):
    last = frames[-1] if frames else {}
    _sdk.capture_event({
        "level": "error", "platform": platform,
        "fingerprint": [platform, kind, last.get("filename", "unknown"),
                        str(last.get("lineno", 0))],
        "exception": {"values": [{"type": kind, "value": "Orysa",
                                  "stacktrace": {"frames": frames}}]},
    })


def server_error(exc):
    if not enabled():
        return
    try:
        frames = []
        tb = exc.__traceback__
        while tb:
            code = tb.tb_frame.f_code
            filename = Path(code.co_filename).name
            if re.fullmatch(r"[a-zA-Z0-9_]+\.py", filename):
                frames.append({"filename": filename, "function": code.co_name,
                               "lineno": tb.tb_lineno})
            tb = tb.tb_next
        _send("python", type(exc).__name__, frames[-24:])
    except Exception:
        pass  # Never interrupt the normal HTTP error handler.


def client_error(data):
    if not enabled():
        return
    name, line = data.get("file"), data.get("line")
    if isinstance(name, str) and name in _JS and type(line) is int and 0 < line <= 100000:
        try:
            _send("javascript", "BrowserError", [{"filename": name, "lineno": line}])
        except Exception:
            pass
