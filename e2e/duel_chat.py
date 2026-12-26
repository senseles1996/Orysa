"""A real chat match, loss of the first acknowledgement, reload and rematch."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    a, b = (register(port, name) for name in ("player_one", "player_two"))
    errors, intercepted = [], []

    def state(client, **payload):
        peer = "player_two" if client is a else "player_one"
        status, _, raw = client.post_json(f"/messages/{peer}/duel", {"action": "open", **payload})
        assert status == 200, raw
        return json.loads(raw)["state"]

    def lose_ack(route):
        if not intercepted and route.request.post_data_json.get("action") == "shot":
            response = route.fetch()
            assert response.ok
            intercepted.append(response.json()["state"])
            route.abort()
        else:
            route.continue_()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])

        def open_chat(client, peer, width):
            page = browser.new_page(viewport={"width": width, "height": 720}, has_touch=True,
                                    locale="uk-UA", is_mobile=True, service_workers="block",
                                    reduced_motion="reduce")
            page.set_default_timeout(15000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.goto(base + "/messages/" + peer)
            return page

        p = open_chat(a, "player_two", 320)
        q = open_chat(b, "player_one", 390)
        p.bring_to_front()
        p.route("**/duel", lose_ack)
        p.locator(".attach-plus").tap()
        p.locator(".duel-option").tap()
        p.locator('.together-hub [data-activity="duel"]').tap()
        expect(p.locator(".duel-primary")).to_have_text("Надіслати виклик")
        assert state(a) is None
        p.locator(".duel-primary").tap()
        for page in (p, q):
            expect(page.locator(".duel-card")).to_have_count(1, timeout=12000)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        start = state(b)
        assert state(a)["reef"] == start["reef"]

        def launch():
            p.locator(".duel-card").tap()
            p.locator(".duel-primary").tap()
            expect(p.locator(".pearl-match")).to_have_attribute("data-phase", "run", timeout=12000)

        launch()
        p.locator(".pearl-sound").tap()
        expect(p.locator(".pearl-sound")).to_have_attribute("aria-pressed", "true")
        p.locator(".pearl-field").tap()
        expect(p.locator(".pearl-action")).to_have_text("Постріл")
        assert not state(a)["shots"]
        p.locator(".pearl-action").tap()
        p.locator('.pearl-match[data-phase="retry"] .pearl-primary').tap()
        expect(p.locator(".pearl-match")).to_have_attribute("data-phase", "run")
        assert state(a)["shots"] == intercepted[0]["shots"] and len(intercepted[0]["shots"]) == 1
        p.locator(".pearl-pause").tap()
        p.locator(".pearl-leave").tap()
        p.reload()
        expect(p.locator(".duel-card")).to_contain_text("Продовжити")
        launch()
        for index in range(1, 6):
            with p.expect_response(lambda r: r.url.endswith("/duel") and r.request.post_data_json.get("action") == "shot") as req:
                p.locator(".pearl-field").press("Enter")
            mine = req.value.json()["state"]["mine"]
            assert mine["used"] == index + 1
            if mine["done"]:
                break
            expect(p.locator(".pearl-match")).to_have_attribute("data-phase", "run")
        p.locator('.pearl-match[data-phase="done"] .pearl-primary').tap()
        assert state(b)["other"] == {"done": True}
        expect(q.locator(".duel-card")).to_contain_text("уже зіграв", timeout=12000)
        expect(q.locator(".duel-score")).to_have_count(0)
        q.bring_to_front()
        q.goto(base + "/messages")
        games = q.locator('.inbox-filters [data-filter="games"]')
        dialog = q.locator('a.dialog[href="/messages/player_one"]')
        expect(q.locator(".inbox-filters")).to_be_visible()
        expect(games).to_have_count(0)
        expect(q.locator(".inbox-match, a.dialog[data-match-id]")).to_have_count(0)
        expect(dialog).to_be_visible()
        for index in range(6):
            other = state(b, action="shot", index=index, shot=[100], id=start["id"])
            if other["mine"]["done"]:
                break
        expect(p.locator(".duel-card")).to_have_attribute("data-status", "complete", timeout=12000)
        # An ordinary message forces a live refresh without reviving game alerts.
        assert a.post_json("/messages/player_two", {"body":"Привіт після гри"})[0] == 201
        expect(dialog.locator(".dialog-preview")).to_have_text("Привіт після гри", timeout=15000)
        expect(dialog.locator(".badge")).to_have_text("1")
        expect(q.locator(".inbox-match")).to_have_count(0)
        expect(games).to_have_count(0)
        expect(dialog).to_be_visible()
        q.reload()
        expect(q.locator(".inbox-filters")).to_be_visible()
        expect(q.locator(".inbox-match, a.dialog[data-match-id]")).to_have_count(0)
        expect(games).to_have_count(0)
        dialog.tap()
        q.locator('.duel-card[data-status="complete"]').tap()
        scores = [str(other[k]["score"]) for k in ("mine", "other")]
        expect(q.locator(".duel-compare b")).to_have_text(scores)
        q.locator(".duel-replay").last.tap()
        replay = q.locator(".pearl-match[data-replay]")
        expect(replay).to_be_visible()
        replay.locator(".pearl-speed").tap()
        expect(replay).to_have_attribute("data-phase", "done", timeout=25000)
        replay.locator(".pearl-leave").tap()
        expect(q.locator(".duel-compare b")).to_have_text(scores)
        assert state(b, id=start["id"])["revision"] == other["revision"]
        q.locator(".duel-primary").tap()
        expect(q.locator(".duel-card")).to_have_count(2, timeout=12000)
        assert state(a)["reef"] != start["reef"]
        p.bring_to_front()
        p.locator('.duel-card[data-status="active"]').tap()
        p.locator(".duel-cancel").tap()
        p.locator(".confirm-sheet .btn-primary").tap()
        expect(q.locator(".duel-card").last).to_have_attribute("data-status", "closed", timeout=12000)
        assert state(a) is None
        p.goto(base + "/messages#ricochet")
        expect(p.locator(".chat-picker")).to_be_visible()
        p.locator('.duel-person[href="/messages/player_two#ricochet"]').tap()
        expect(p.locator(".duel-primary")).to_have_text("Надіслати виклик")
        assert state(a) is None
        p.goto(base + "/messages/orysa_assistant")
        expect(p.locator(".duel-option")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "match.db"), str(Path(tmp) / "media"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
