"""A private station library on two phones, with local audio and no upstream requests."""
from contextlib import closing
from pathlib import Path
from shutil import which
import sqlite3
import subprocess
import tempfile
import threading
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from live_radio import playing
from radio_stations import STATIONS
from radio_tuning import tuned


def tab(sheet, key):
    sheet.locator(f'.radio-tab[data-tab="{key}"]').tap()
    assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth + 1")


def run(port, db_path):
    base = f"http://127.0.0.1:{port}"
    owner, other = [register(port, name) for name in ("mix_owner", "mix_other")]
    mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=frequency=330:duration=90", "-f", "mp3", "pipe:1"])
    stations = {value["stream"]: key for key, value in STATIONS.items()}
    mix, renamed = "У дорогу", "Нічна дорога"
    proposal = "Радіо для подорожей"
    proposal_url = "https://radio.example.org/live.mp3"
    errors, streams = [], []

    def intercept(route):
        req = route.request
        if req.url.startswith(base + "/"):
            if req.url.startswith(base + "/api/radio?now=custom_"):
                errors.append("Unexpected track lookup for a community station")
            return route.continue_()
        if req.url not in stations or "referer" in req.headers or "cookie" in req.headers:
            errors.append("Unexpected external request or identifying headers")
            return route.abort()
        streams.append(stations[req.url])
        return route.fulfill(content_type="audio/mpeg", body=mp3)

    with sync_playwright() as pw, patch("urllib.request.OpenerDirector.open", side_effect=AssertionError) as upstream, \
            patch("radio_directory.now_playing", side_effect=lambda code: {"title": "On air " + code}) as now:
        # A preconnect hint can bypass request interception. Prevent external DNS as well.
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])

        def phone(user, width):
            page = browser.new_page(viewport={"width": width, "height": 660}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(10000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.route("**/*", intercept)
            page.goto(base + "/")
            page.locator(".radio-launch").tap()
            sheet = page.locator(".radio-sheet")
            expect(sheet).to_be_visible()
            expect(sheet.locator(".radio-favorite")).to_be_enabled()
            return page, sheet

        page, sheet = phone(owner, 320)
        favorite = sheet.locator(".radio-favorite")
        pick = sheet.locator('.radio-pick[data-station="midnight"]')
        quick = sheet.locator(".radio-quick")
        hint = page.locator('head link[rel="preconnect"]')
        expect(quick).not_to_be_checked()
        expect(hint).to_have_count(0)
        tab(sheet, "all")
        expect(sheet.locator(".radio-pick")).to_have_count(len(STATIONS))
        ukrainian = [key for key, station in STATIONS.items() if station.get("country") == "UA"]
        assert ukrainian
        assert sheet.locator(".radio-pick").evaluate_all(
            "rows => rows.map(row => row.dataset.station)")[:len(ukrainian)] == ukrainian
        favorite.tap()
        expect(favorite).to_have_attribute("aria-pressed", "true")
        tab(sheet, "favorites")
        expect(sheet.locator(".radio-pick")).to_have_count(1)
        assert not streams and not now.called
        pick.tap()
        tuned(page, "midnight")
        expect(sheet.locator(".radio-next")).to_be_disabled()
        quick.check()
        expect(hint).to_have_count(0)
        quick.uncheck()
        sheet.locator(".radio-toggle").tap()
        expect(page.locator(".radio-audio")).to_have_count(0)

        sheet.locator(".radio-add").tap()
        editor = sheet.locator(".radio-editor")
        expect(editor).to_be_visible()
        expect(editor.locator('.radio-choice[data-station="midnight"]')).to_have_attribute("aria-pressed", "true")
        presets = editor.locator(".radio-presets")
        presets.get_by_text("Україна", exact=True).tap()
        assert editor.locator('.radio-choice[aria-pressed="true"]').evaluate_all(
            "rows => rows.map(row => row.dataset.station)") == ukrainian
        presets.get_by_text("Очистити", exact=True).tap()
        expect(editor.locator(".radio-save")).to_be_disabled()
        presets.get_by_text("Улюблені", exact=True).tap()
        expect(editor.locator('.radio-choice[data-station="midnight"]')).to_have_attribute("aria-pressed", "true")
        editor.locator(".radio-mix-name").fill(mix)
        # Skip the adjacent station in the global list so a global Next is detectable.
        editor.locator('.radio-choice[data-station="airfm"]').tap()
        editor.locator(".radio-save").tap()
        expect(editor).to_be_hidden()
        tab(sheet, "mixes")
        expect(sheet.locator(".radio-mix-play")).to_contain_text(mix)
        sheet.locator(".radio-mix-play").tap()
        tuned(page, "midnight")
        expect(hint).to_have_count(0)
        quick.check()
        expect(hint).to_have_attribute("href", "https://" + urlsplit(STATIONS["airfm"]["stream"]).netloc + "/")
        expect(page.locator(".radio-audio")).to_have_count(1)
        assert streams == ["midnight", "midnight"]
        sheet.locator(".radio-next").tap()
        tuned(page, "airfm")
        expect(hint).to_have_attribute("href", "https://" + urlsplit(STATIONS["midnight"]["stream"]).netloc + "/")
        quick.uncheck()
        expect(hint).to_have_count(0)
        sheet.locator(".radio-next").tap()
        tuned(page, "midnight")
        sheet.locator(".radio-toggle").tap()
        expect(page.locator(".radio-audio")).to_have_count(0)
        assert streams == ["midnight", "midnight", "airfm", "midnight"], streams
        print("Favorite, one-tap playback, private mix and opt-in preconnect verified", flush=True)

        tab(sheet, "mixes")
        sheet.locator(".radio-mix-edit").tap()
        expect(editor.locator(".radio-mix-name")).to_have_value(mix)
        editor.locator(".radio-mix-name").fill(renamed)
        editor.locator(".radio-save").tap()
        expect(editor).to_be_hidden()
        tab(sheet, "mixes")
        expect(sheet).to_contain_text(renamed)
        sheet.locator(".radio-add").tap()
        sheet.locator(".radio-suggest-open").tap()
        form = sheet.locator(".radio-suggestion")
        form.locator(".radio-proposal-name").fill(proposal)
        form.locator(".radio-proposal-url").fill(proposal_url + "?style=radio")
        form.locator(".radio-submit-url").tap()
        expect(form.locator(".radio-lib-status")).to_contain_text("Перевір адресу")
        expect(form).to_be_visible()
        form.locator(".radio-proposal-url").fill(proposal_url)
        form.locator(".radio-submit-url").tap()
        expect(form).to_be_hidden()
        tab(sheet, "mixes")
        expect(sheet).to_contain_text(proposal)
        expect(sheet.locator(".radio-withdraw")).to_have_count(1)
        expect(sheet.locator(".radio-mix a, .radio-mix audio")).to_have_count(0)
        expect(page.locator(".radio-audio")).to_have_count(0)
        page.reload()
        page.locator(".radio-launch").tap()
        tab(sheet, "favorites")
        expect(pick).to_have_count(1)
        tab(sheet, "mixes")
        expect(sheet).to_contain_text(renamed)
        expect(sheet).to_contain_text(proposal)

        reviewer, private = phone(other, 390)
        tab(private, "favorites")
        expect(private.locator(".radio-pick")).to_have_count(0)
        tab(private, "mixes")
        expect(private.locator(".radio-mix-play, .radio-withdraw")).to_have_count(0)
        expect(private).not_to_contain_text(renamed)
        expect(private).not_to_contain_text(proposal)
        print("Edits, private HTTPS proposal, reload and account isolation verified", flush=True)

        sheet.locator(".radio-withdraw").tap()
        expect(sheet.locator(".radio-withdraw")).to_have_count(0)
        delete = sheet.locator(".radio-mix-delete")
        delete.tap()
        expect(delete).to_be_visible()
        delete.tap()
        expect(sheet.locator(".radio-mix-play")).to_have_count(0)
        tab(sheet, "favorites")
        favorite.tap()
        expect(favorite).to_have_attribute("aria-pressed", "false")
        expect(pick).to_have_count(0)
        index = sheet.locator(".radio-index")
        count = sheet.locator('[data-tab="favorites"] .radio-tab-count')
        expect(index).to_have_text("00 / 00")
        expect(count).to_have_text("0")
        expect(sheet.locator(".radio-next")).to_be_disabled()
        tab(sheet, "all")
        sheet.locator('.radio-star[data-id="airfm"]').tap()
        expect(count).to_have_text("1")
        tab(sheet, "favorites")
        expect(index).to_have_text("00 / 01")
        sheet.locator(".radio-next").tap()
        expect(index).to_have_text("01 / 01")
        expect(sheet.locator(".radio-next")).to_be_disabled()
        sheet.locator('.radio-unfavorite[data-id="airfm"]').tap()
        expect(index).to_have_text("00 / 00")
        tab(sheet, "all")
        pick.locator("..").locator(".radio-hide-station").tap()
        expect(pick).to_have_count(0)
        expect(sheet.locator('[data-tab="all"] .radio-tab-count')).to_have_text(str(len(STATIONS)-1))
        # Simulate switching accounts on the same device.
        saved = page.evaluate("Object.entries(localStorage).filter(([k])=>k.startsWith('orysa:radio:hidden:'))")
        assert len(saved) == 1
        reviewer.evaluate("pairs=>pairs.forEach(([k,v])=>localStorage.setItem(k,v))", saved)
        reviewer.reload()
        reviewer.locator(".radio-launch").tap()
        tab(private, "all")
        expect(private.locator('.radio-pick[data-station="midnight"]')).to_have_count(1)
        page.reload()
        page.locator(".radio-launch").tap()
        tab(sheet, "all")
        expect(pick).to_have_count(0)
        expect(sheet.locator(".radio-source")).not_to_contain_text("Midnight Radio")
        sheet.locator(".radio-hidden summary").tap()
        sheet.locator('.radio-restore-station[data-station="midnight"]').tap()
        expect(pick).to_have_count(1)
        tab(sheet, "favorites")
        expect(pick).to_have_count(0)
        tab(sheet, "mixes")
        expect(sheet.locator(".radio-mix-play, .radio-withdraw")).to_have_count(0)
        assert len(streams) == 4
        print("Withdraw, confirmed mix deletion and favorite removal verified", flush=True)

        # Only the disposable SQLite fixture contains a test moderator.
        with closing(sqlite3.connect(db_path)) as db, db:
            assert db.execute("UPDATE users SET is_admin=1 WHERE username='mix_other'").rowcount == 1
        demo = "https://station.example.org/second.mp3"
        name = "Вечірній ефір"
        assert owner.post_json("/api/radio/library", {"action": "suggest", "url": demo, "name": name})[0] == 200
        custom = sheet.locator('.radio-pick[data-station^="custom_"]')

        def refresh():
            response = page.reload()
            page.locator(".radio-launch").tap()
            expect(favorite).to_be_enabled()
            tab(sheet, "all")
            return response.headers["content-security-policy"]

        assert demo not in refresh()
        expect(custom).to_have_count(0)
        reviewer.goto(base + "/moderation")
        approval = reviewer.locator('form[action="/moderation/radio/approve"]')
        expect(approval.locator("..").locator("code")).to_have_text(demo)
        checkbox = approval.locator('input[name="reviewed"]')
        expect(checkbox).not_to_be_checked()
        assert checkbox.evaluate("el => el.required && !el.validity.valid")
        checkbox.check()
        with reviewer.expect_navigation():
            approval.locator("button[type=submit]").tap()
        expect(approval).to_have_count(0)
        assert demo in refresh()
        expect(custom.locator("strong")).to_have_text(name)
        expect(custom.locator("small")).to_have_text("Від спільноти")
        key = custom.get_attribute("data-station")
        assert len(streams) == 4
        stations[demo] = key
        lookups = now.call_count
        custom.tap()
        playing(page)
        expect(page.locator(".radio-audio")).to_have_attribute("src", demo)
        expect(sheet.locator(".radio-source")).to_have_text(name)
        expect(sheet.locator(".radio-source[href]")).to_have_count(0)
        assert streams[4:] == [key] and now.call_count == lookups
        sheet.locator(".radio-toggle").tap()
        expect(page.locator(".radio-audio")).to_have_count(0)
        assert other.post_json("/moderation/radio/remove", {"id": key})[0] == 303
        assert demo not in refresh()
        expect(custom).to_have_count(0)
        assert streams[4:] == [key] and now.call_count == lookups
        # Public directory supplies metadata only; the server grants this
        # selected source to this account and the reload applies its CSP.
        uuid = "01234567-89ab-cdef-0123-456789abcdef"
        key = "personal_" + uuid.replace("-", "")
        direct = "https://station.example.org/private.mp3"
        stations[direct] = key
        with patch("radio_directory.directory",return_value={"stations":[
                {"id":uuid,"name":"Тестова хвиля","tags":"pop","playable":True}],"stale":False}), \
             patch("radio_directory.private_candidate",return_value={"name":"Тестова хвиля","url":direct}):
            sheet.locator(".radio-browse").tap()
            result = sheet.get_by_role("button",name="Тестова хвиля · Зберегти й слухати")
            expect(result).to_be_visible()
            with page.expect_navigation():
                result.tap()
            expect(sheet).to_be_visible()
            expect(sheet.locator('.radio-tab[data-tab="favorites"]')).to_have_attribute("aria-pressed","true")
            expect(sheet.locator(f'.radio-pick[data-station="{key}"]')).to_be_visible()
            page.wait_for_function("""() => {
                const a=document.querySelector('.radio-audio');
                return (a && !a.paused && a.currentTime>0.1) ||
                    document.querySelector('.radio-toggle')?.getAttribute('aria-pressed')==='false';
            }""")
            if sheet.locator(".radio-toggle").get_attribute("aria-pressed")=="false":
                sheet.locator(".radio-toggle").tap()
            playing(page)
            expect(page.locator(".radio-audio")).to_have_attribute("src",direct)
            reviewer.goto(base + "/")
            reviewer.locator(".radio-launch").tap()
            tab(private,"favorites")
            expect(private.locator(f'.radio-pick[data-station="{key}"]')).to_have_count(0)
            print("Personal directory stream saved and playable; second account isolated",flush=True)
        upstream.assert_not_called()
        assert not errors, errors
        browser.close()
        print("Explicit approval, local community audio, no metadata requests and catalog removal verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "chat.db")
        server = social_app.make_server("127.0.0.1", 0, db_path, str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port, db_path)
        finally:
            server.shutdown()
            server.server_close()
