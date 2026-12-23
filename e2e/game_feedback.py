"""Real pointer events, repeated inputs, spoiler-free penalties and Web Audio."""
from pathlib import Path
from shutil import which
import threading
import tempfile

from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app


def check(page, base):
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("""{
      const original=AudioBufferSourceNode.prototype.start;
      window.heard=[];
      AudioBufferSourceNode.prototype.start=function(...args){
        const signal=this.buffer.getChannelData(0);
        window.heard.push({length:signal.length,peak:signal.reduce((p,x)=>Math.max(p,Math.abs(x)),0)});
        return original.apply(this,args);
      };
    }""")
    page.goto(base + "/games")
    node = page.locator
    expect(node('[data-testid="quiz-submit"]')).to_be_disabled()
    node('form[action="/games/quiz"] label').nth(1).tap()
    expect(node('[data-testid="quiz-submit"]')).to_be_enabled()
    keys = node('[data-dance-move]')
    for i in range(8):
        keys.nth(i % 4).tap()
    btn = keys.first.bounding_box()
    page.touchscreen.tap(btn["x"]+15, btn["y"]+15)
    expect(node("#dance-moves")).to_have_value("01230123")
    node("#dance-form").get_by_text("Назад", exact=True).tap()
    expect(node('[data-testid="dance-submit"]')).to_be_disabled()
    keys.nth(2).tap()
    node("#dance-form").get_by_text("Показати", exact=True).tap()
    expect(node("#dance-progress")).to_contain_text("1 / 8")
    expect(node("#dance-progress")).to_contain_text("8 / 8",timeout=6500)
    expect(node("#dance-moves")).to_have_value("01230122")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    expect(node('[data-testid="dance-submit"]')).to_be_enabled()
    page.goto(base + "/play")
    node('[data-activity="penalty"]').tap()
    node(".ob-solo").tap()
    expect(node(".op-confirm")).to_be_enabled()
    assert page.evaluate("heard.length") == 0
    node(".arena-audio").tap()
    expect(node(".arena-audio")).to_have_attribute("aria-pressed", "true")
    node(".op-confirm").tap()
    expect(node(".op-flight")).to_have_count(1)
    expect(node(".arena-score")).to_have_text("0 : 0")
    expect(node(".arena-status")).to_have_text("М’яч у польоті")
    expect(node(".op-flight")).to_have_count(0)
    expect(node(".arena-status")).not_to_have_text("М’яч у польоті")
    heard = page.evaluate("heard")
    assert len(heard)>=3 and len({tone["length"] for tone in heard})>=3, heard
    assert all(.005 < tone["peak"] <= 1 for tone in heard), heard
    node(".arena-audio").tap()
    expect(node(".arena-audio")).to_have_attribute("aria-pressed","false")
    node(".arena-stage").evaluate("s=>s.sound('post')")
    assert page.evaluate("heard") == heard
    assert not errors, errors
    print("Daily controls, penalty reveal, audibility and mute passed", heard)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1",0,str(Path(folder)/"games.db"),str(Path(folder)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            client = register(server.server_port, "clubtester")
            browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
            page = browser.new_page(viewport={"width":320,"height":658},locale="uk-UA",
                                    is_mobile=True, has_touch=True, service_workers="block")
            page.context.add_cookies([dict(name=k,value=v,url=base) for k,v in client.cookies.items()])
            check(page, base)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
