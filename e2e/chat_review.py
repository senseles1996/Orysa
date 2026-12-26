"""Check tab-local drafts, search, live group selection and safe attachment retries."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import quote

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from test_chat_attach import PNG_1PX, PDF_BYTES


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "chat_owner")
    peer = register(port, "chat_friend")
    direct = "/messages/chat_friend"
    for user, partner in ((owner,"chat_friend"),(peer,"chat_owner")):
        assert user.post_json("/users/" + partner + "/follow", {})[0] == 200
    status, _, data = peer.post_json("/chats", {"title":"Вечір у Львові","usernames":"chat_owner"})
    assert status == 201
    group = "/chats/" + str(json.loads(data)["id"])
    for dest in ("/messages/chat_owner", group + "/messages"):
        for body in ("Море [2] о 18:00", "||Море [2]||", "**Море [2]** завтра"):
            assert peer.post_json(dest, {"body":body})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":320,"height":568}, is_mobile=True, has_touch=True,
                                locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(6000)
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in owner.cookies.items()])
        errors, uploads = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: uploads.append(r.url) if r.method=="POST" and r.url.endswith("/attach") else None)
        field = page.locator(".message-form textarea[name=body]")
        for dest in (direct,group):
            page.goto(base + dest)
            field.fill("Ранкова чернетка " + dest)
        page.goto(base+"/messages")
        drafts = page.locator('[data-filter=drafts]')
        expect(drafts).to_have_text("Чернетки · 2")
        drafts.tap()
        expect(page.locator("a.dialog:visible")).to_have_count(2)
        expect(page.locator(".inbox-draft:visible")).to_have_count(2)
        assert "Ранкова" not in page.locator("main").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for dest in (direct,group):
            page.goto(base+dest+"?q="+quote("море [2]"))
            bar = page.locator(".chat-results")
            expect(bar).to_be_in_viewport()
            expect(page.locator(".chat-match")).to_have_count(2)
            expect(bar.locator(".chat-position")).to_have_text("3 / 3")
            expect(field).to_have_value("Ранкова чернетка " + dest)
            bar.locator(".chat-term").tap()
            expect(page.locator(".chat-search input[name=q]")).to_be_focused()
            page.locator("dialog[open] .sheet-head button").tap()
            bar.locator(".chat-step").first.tap()
            expect(page.locator(".match-current .msg-spoiler")).to_have_attribute("aria-expanded","false")
            bar.locator(".chat-step").last.tap()
            expect(page.locator(".match-current mark")).to_contain_text("Море")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            bar.locator(".chat-results-close").tap()
            page.wait_for_url(base+dest)
            expect(field).to_have_value("Ранкова чернетка " + dest)
        page.locator(".bubble > p").last.tap()
        page.locator('.dm-more').tap()
        page.locator('[data-command="select"]').tap()
        expect(page.locator(".msg-selected")).to_have_count(1)
        assert peer.post_json(group+"/messages", {"body":"Наступне повідомлення"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(page.locator(".bubble-row").last).to_contain_text("Наступне")
        expect(page.locator(".msg-selected")).to_contain_text("завтра")
        expect(page.locator(".msg-select-bar button").last).to_be_in_viewport()
        page.locator(".bubble-row").last.tap()
        expect(page.locator(".msg-selected")).to_have_count(2)
        page.locator(".msg-select-bar [data-act=forward]").tap()
        destination = page.locator(".dm-contact",has_text="chat_friend")
        page.evaluate("""() => {
            let drop = true;
            const fetcher = window.fetch;
            window.fetch = async (url, opts) => {
                const res = await fetcher(url,opts);
                if (String(url).endsWith('/messages/chat_friend') && drop && res.status === 201) {
                    drop = false;
                    throw new TypeError("reply lost");
                }
                return res;
            };
        }""")
        for code in (201,200):
            destination.tap()
            with page.expect_response(lambda r:r.url == base+direct and r.request.method == "POST") as result:
                page.locator(".confirm-sheet .btn-primary").tap()
            assert result.value.status == code
        expect(field).to_be_visible()
        expect(page.locator(".msg-select-bar")).to_have_count(0)
        messages = json.loads(peer.request("GET", "/messages/chat_owner/poll?after=0")[2])["messages"]
        assert len([m for m in messages if m["body"].endswith("Наступне повідомлення")]) == 1
        page.goto(base+direct)
        picker = page.locator(".attach-input").first
        review = page.locator(".attachment-review")
        send = review.locator("button").last
        image = {"name":"Вечір.png","mimeType":"image/png","buffer":PNG_1PX}
        picker.set_input_files(image)
        expect(review.locator("img")).to_have_js_property("naturalWidth",1)
        expect(review.locator("h2")).to_contain_text("chat_friend")
        review.locator("button").first.tap()
        expect(review).to_be_hidden()
        picker.set_input_files(image)
        page.context.set_offline(True)
        expect(send).to_be_disabled()
        page.context.set_offline(False)
        expect(send).to_be_enabled()
        assert not uploads
        page.evaluate("""() => {
            const fetcher = window.fetch;
            let first = true;
            window.fetch = async (url, opts) => {
                const res = await fetcher(url,opts);
                if (String(url).endsWith('/attach') && first && res.status === 201) {
                    first = false;
                    throw new TypeError('lost acknowledgement');
                }
                return res;
            };
        }""")
        # Exercise manual retry while automatic delivery checks are also offline.
        page.route(base + direct + "/receipt", lambda route: route.abort("failed"))
        send.tap()
        expect(send).to_have_text("Повторити")
        with page.expect_response(lambda r:r.url.endswith("/attach")) as response:
            send.tap()
        assert response.value.json()["replayed"]
        page.unroute(base + direct + "/receipt")
        expect(review).to_be_hidden()
        expect(page.locator(".chat-photo")).to_have_count(1,timeout=12000)
        expect(field).to_have_value("Ранкова чернетка " + direct)
        assert len(uploads)==2 and not errors, errors
        page.reload()
        expect(page.locator(".chat-photo")).to_have_count(1)
        page.locator(".attach-input").nth(1).set_input_files({
            "name":"Звіт.pdf","mimeType":"application/pdf","buffer":PDF_BYTES})
        expect(review.locator("img")).to_be_hidden()
        expect(review.locator("strong")).to_have_text("Звіт.pdf")
        send.tap()
        expect(page.locator(".chat-file")).to_contain_text("Звіт.pdf",timeout=12000)
        expect(field).to_have_value("Ранкова чернетка " + direct)
        field.fill("")
        page.goto(base+"/messages")
        expect(page.locator(f'a[href="{direct}"] .dialog-preview')).to_contain_text("Файл")
        assert not errors, errors
        expect(drafts).to_have_text("Чернетки · 1")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"review.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
