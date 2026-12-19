"""Signup, mutual follows, chat recovery and audio calls on an isolated Orysa instance."""
import os
from pathlib import Path
import secrets
from shutil import which
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import Client, social_app
from relay_peer import assert_relay, install_peer, wait_for_media
from direct_pair import check_lightweight_stage


def check_invited_call(base, owner, guest, *, relay=False):
    # No call or media access until both participants have opted in.
    guest.locator(".chat-call").click()
    expect(guest.locator("[data-call-mode]")).to_have_count(0)
    guest.locator('main a[href="/profile/demo_owner"]').first.click()

    def follow(page, username):
        button = page.locator(f'[data-follow="{username}"]').first
        expect(button).to_have_attribute("data-following", "0")
        button.click()
        expect(button).to_have_attribute("data-following", "1")
        page.locator(f'main a[href="/messages/{username}"]').first.click()
        expect(page.locator("#reply-box")).to_be_visible()

    follow(guest, "demo_owner")
    guest.locator(".chat-call").click()
    expect(guest.locator("[data-call-mode]")).to_have_count(0)
    guest.goto(base + "/messages/demo_owner")
    owner.goto(base + "/messages/new_member")
    owner.locator(".conversation-head .author-name").click()
    follow(owner, "new_member")

    draft = guest.locator("#reply-box")
    draft.fill("Привіт після реєстрації")
    guest.context.set_offline(True)
    try:
        expect(guest.locator(".chat-status")).to_contain_text("Немає мережі")
        phone = guest.locator(".chat-call")
        expect(phone).to_have_attribute("aria-disabled", "true")
        expect(phone).to_have_accessible_name("Дзвінок недоступний без мережі")
        assert phone.get_attribute("href") is None
        phone.evaluate("link => link.click()")
        expect(guest).to_have_url(base + "/messages/demo_owner")
        draft.press("Enter")
        expect(draft).to_have_value("Привіт після реєстрації")
    finally:
        guest.context.set_offline(False)
    expect(guest.locator(".chat-status")).to_be_empty(timeout=10000)
    expect(phone).to_have_attribute("href", "/calls/demo_owner")
    expect(phone).to_have_accessible_name("Дзвінок")
    expect(draft).to_have_value("Привіт після реєстрації")
    draft.press("Enter")
    expect(owner.locator(".bubble-row")).to_have_count(1, timeout=12000)
    expect(owner.locator(".bubble-row")).to_contain_text("Привіт після реєстрації")
    owner.locator("#reply-box").fill("Можна дзвонити")
    owner.locator("#reply-box").press("Enter")
    expect(guest.locator(".bubble-row")).to_have_count(2, timeout=12000)
    expect(guest.locator(".bubble-row").last).to_contain_text("Можна дзвонити")

    drafts = [(guest, "demo_owner", "Після дзвінка"), (owner, "new_member", "Зустрінемось завтра")]
    for page, _, text in drafts:
        page.locator("#reply-box").fill(text)
    guest.reload()
    original = guest.locator(".bubble-row").last
    original.locator("summary").click()
    original.locator("a[href^='?reply=']").click()
    expect(guest.locator(".chat-reply")).to_contain_text("Можна дзвонити")
    guest.locator(".chat-call").click()
    expect(guest.locator(".call-return-chat")).to_be_visible()
    guest.locator('[data-call-mode="audio"]').click()
    expect(guest.locator(".call-return-chat")).to_be_hidden()
    owner.locator(".incoming-call a").click(timeout=15000)
    expect(owner.locator(".call-return-chat")).to_be_hidden()
    owner.get_by_role("button", name="Прийняти").click()
    for page in (guest, owner):
        page.wait_for_function("() => !!window.peerUnderTest?.remoteDescription", timeout=15000)
        expect(page.locator(".call-return-chat")).to_be_hidden()
        assert page.evaluate("""() => {
          const tracks = peerUnderTest.getSenders().map(s => s.track).filter(Boolean);
          return tracks.length === 1 && tracks[0].kind === 'audio' && tracks[0].enabled;
        }""")
        if relay or os.getenv("ORYSA_REQUIRE_RTP") == "1":
            wait_for_media(page, """async () => {
              const stats = await peerUnderTest.getStats();
              return [...stats.values()].some(s => s.type === "inbound-rtp" &&
                s.kind === "audio" && s.bytesReceived > 0 && s.totalAudioEnergy > 0);
            }""", timeout=20000)
            check_lightweight_stage(page)
            if relay:
                assert_relay(page, 1, relay)
    # Stop capture immediately even when the end request cannot leave the
    # phone. Resuming twice must send only one end for the original call.
    ends = []
    guest.on("request", lambda r: ends.append(r.url)
             if r.method == "POST" and r.url.endswith("/end") else None)
    guest.evaluate("window.micBeforeLoss = peerUnderTest.getSenders()[0].track")
    guest.context.set_offline(True)
    try:
        guest.wait_for_function("!navigator.onLine")
        guest.locator("#call-hangup").click()
        expect(guest.locator("#call-hangup")).to_be_hidden()
        assert guest.evaluate("micBeforeLoss.readyState === 'ended' && peerUnderTest.connectionState === 'closed'")
        assert not ends
    finally:
        guest.context.set_offline(False)
    guest.wait_for_function("navigator.onLine")
    guest.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
    for page in (guest, owner):
        expect(page.locator("#call-hangup")).to_be_hidden(timeout=10000)
    assert len(ends) == 1
    for page, partner, text in drafts:
        back = page.locator(".call-return-chat")
        expect(back).to_have_attribute("href", "/messages/" + partner)
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 44
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        back.click()
        expect(page.locator("#reply-box")).to_have_value(text)
        expect(page.locator(".bubble-row")).to_have_count(2)
    expect(owner.locator(".chat-reply")).to_be_hidden()
    preview = guest.locator(".chat-reply")
    expect(preview).to_contain_text("Можна дзвонити")
    expect(guest.locator("[name=reply_to]")).to_have_value(original.get_attribute("id")[4:])
    # A search result can omit the original. Viewing it does not edit the draft.
    guest.goto(base + "/messages/demo_owner?q=Привіт")
    expect(preview).to_be_hidden()
    guest.goto(base + "/messages/demo_owner")
    expect(preview).to_contain_text("Можна дзвонити")
    preview.locator("button").click()
    guest.goto(base + "/messages/demo_owner")
    expect(preview).to_be_hidden()
    expect(guest.locator("#reply-box")).to_have_value("Після дзвінка")


def check(port, *, relay=False):
    base = f"http://127.0.0.1:{port}"
    admin = Client(port)
    data = {"username":"demo_owner", "display_name":"Owner", "password":"temporary123",
            "date_of_birth":"1990-01-01", "rules_accepted":"1",
            "invite_code":os.environ["BOOTSTRAP_SECRET"]}
    assert admin.request("POST", "/register", data=data)[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                  "--autoplay-policy=no-user-gesture-required"])
        owner, friend = [browser.new_page(viewport={"width":320,"height":700},
                         service_workers="block", locale="uk-UA") for _ in range(2)]
        owner.context.add_cookies([{"name": k, "value": v, "url": base}
                                   for k, v in admin.cookies.items()])
        owner.goto(base + "/messages")
        owner.locator(".invite-friend").click(timeout=7000)
        sheet = owner.locator(".friend-sheet")
        existing = sheet.locator("input").input_value()
        assert existing == base + "/login#chat=demo_owner"
        sheet.locator(".btn-secondary").first.click(timeout=6000)
        expect(sheet.locator(".btn-secondary").first).to_be_hidden()
        url = sheet.locator("input").input_value()
        assert url.startswith(base + "/register#chat=demo_owner&invite=ORYSA-")
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth")
        code = url.split("invite=")[1]
        requests = []
        friend.on("request", lambda req: requests.append(req.url))
        friend.goto(url)
        assert friend.url == base + "/register"
        assert friend.locator("[name=invite_code]").input_value() == code
        for name, value in dict(username="demo_friend", display_name="Friend",
                                password="temporary123", date_of_birth="1990-01-01").items():
            friend.locator(f"[name={name}]").fill(value)
        friend.locator("[name=rules_accepted]").check()
        invite_start = len(requests)
        friend.locator("[data-testid=auth-submit]").click()
        open_chat = friend.locator(".friend-open")
        expect(open_chat).to_have_attribute("href", "/messages/demo_owner")
        assert code not in friend.url and not any(code in u for u in requests)
        # First contact must work before the optional 3D tour starts.
        expect(friend.locator(".invite-tour")).to_have_attribute("href", "/welcome")
        expect(friend.locator(".welcome-step canvas")).to_have_count(0)
        assert not any("/static/avatar3d.js" in url for url in requests[invite_start:])
        assert Client(port).request("POST", "/register", data={
            **data, "username":"other_friend", "invite_code":code})[0] != 303
        expect(friend.locator(".friend-actions .btn-secondary")).to_have_attribute(
            "href", "/profile/demo_owner")
        open_chat.click()
        expect(friend.locator("#reply-box")).to_be_visible()
        friend.goto(base + "/messages")
        with friend.expect_response(base + "/beta"):
            friend.locator(".invite-friend").click()
        expect(friend.locator(".friend-sheet .btn-secondary").first).to_be_hidden()
        friend.locator(".friend-sheet .btn-secondary").last.click()
        expect(friend.locator(".friend-sheet input")).to_have_value(base + "/beta")
        friend.locator(".friend-sheet .btn-secondary").last.click()
        expect(friend.locator(".friend-sheet input")).to_have_value(base + "/login#chat=demo_friend")
        friend.goto(existing)
        expect(open_chat).to_have_attribute("href", "/messages/demo_owner")
        friend.goto(base + "/#chat=..%2Fadmin")
        expect(open_chat).to_have_count(0)
        returning = browser.new_page(service_workers="block")
        returning.goto(existing)
        returning.locator("[name=username]").fill("demo_friend")
        returning.locator("[name=password]").fill("temporary123")
        returning.locator("[data-testid=auth-submit]").click()
        expect(returning.locator(".friend-open")).to_have_attribute("href", "/messages/demo_owner")
        with patch.dict(os.environ, {"REGISTRATION_MODE":"open"}):
            owner.goto(base + "/messages")
            owner.locator(".invite-friend").click()
            public_link = base + "/register#chat=demo_owner"
            expect(sheet.locator("input")).to_have_value(public_link)
            guest = browser.new_page(service_workers="block", viewport={"width":390,"height":844},
                                     locale="uk-UA")
            for page in (guest, owner):
                install_peer(page, relay)
            guest.goto(public_link)
            expect(guest.locator("[name=invite_code]")).to_have_count(0)
            guest.locator('.auth-card a[href^="/login"]').click()
            guest.locator('.auth-card a[href^="/register"]').click()
            guest.locator("[name=username]").fill("new_member")
            guest.locator("[name=display_name]").fill("New")
            guest.locator("[name=password]").fill("temporary123")
            guest.locator("[name=date_of_birth]").fill("1990-01-01")
            guest.locator("[name=rules_accepted]").check()
            guest.locator("[data-testid=auth-submit]").click()
            expect(guest.locator(".friend-actions small")).to_contain_text("одне на одного")
            guest.locator(".friend-open").click(timeout=7000)
            expect(guest.locator("#reply-box")).to_be_visible()
            check_invited_call(base, owner, guest, relay=relay)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
        "REGISTRATION_MODE":"invite", "BOOTSTRAP_SECRET":secrets.token_hex(24)
    }):
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
