"""Run the actual signed-out Orysa routes with a disposable local database."""
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
print("Loading Orysa backend")
import app

if __name__ == "__main__":
    state = Path(sys.argv[1])
    print("Creating temporary SQLite database")
    server = app.make_server("127.0.0.1", 18761, str(state / "smoke.db"))
    handler = server.RequestHandlerClass

    class Trace(handler):
        def send_response(self, code, message=None):
            if self.command == "GET":
                route = urlsplit(self.path).path
                if route == "/messages" and code in (302, 303, 307, 308):
                    print("Guest /messages redirected")
                    (state / "redirect").touch()
                if route == "/login" and code == 200 and (state / "redirect").exists():
                    print("Guest /login returned 200")
                    (state / "form").touch()
            super().send_response(code, message)

    server.RequestHandlerClass = Trace
    (state / "ready").touch()
    server.serve_forever()
