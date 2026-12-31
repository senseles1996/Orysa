"""Якість: UX-простота, доступність, продуктивність рендеру."""

import http.client
import os
import re
import sys
import tempfile
import threading
import pathlib
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")


class QualityCssTest(unittest.TestCase):
    def test_touch_targets_at_least_44px(self):
        # Аудит: swatch був 34px, poll-option ~40px, чекбокси дрібні.
        for marker in (".swatch { width: 44px; height: 44px",
                       ".poll-option { min-height: 44px",
                       ".like-btn { min-width: 44px; min-height: 44px",
                       ".checkbox-row { min-height: 44px",
                       'input[type="radio"] { width: 24px; height: 24px'):
            self.assertIn(marker, CSS)

    def test_link_contrast_aa_both_themes(self):
        # Аудит новими очима: світла тема давала посиланням 2.96:1.
        def lum(hex_color):
            channels = [int(hex_color[i:i + 2], 16) / 255
                        for i in (1, 3, 5)]
            channels = [c / 12.92 if c <= 0.03928
                        else ((c + 0.055) / 1.055) ** 2.4
                        for c in channels]
            return (0.2126 * channels[0] + 0.7152 * channels[1]
                    + 0.0722 * channels[2])

        def ratio(a, b):
            hi, lo = sorted((lum(a), lum(b)), reverse=True)
            return (hi + 0.05) / (lo + 0.05)

        links = re.findall(r"--link: (#[0-9A-Fa-f]{6})", CSS)
        self.assertEqual(len(links), 3)  # dark, light, system-light
        self.assertGreaterEqual(ratio(links[0], "#12101A"), 4.5)
        for light_link in links[1:]:
            self.assertGreaterEqual(ratio(light_link, "#FAF6F0"), 4.5)
            self.assertGreaterEqual(ratio(light_link, "#FFFFFF"), 4.5)
        self.assertIn("a { color: var(--link)", CSS)
        self.assertIn("main p a, main li a { text-decoration: underline",
                      CSS)

    def test_no_undefined_css_tokens(self):
        # Аудит №104: --iris/--sp-5 тощо використовувались без визначення.
        defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", CSS))
        used = set(re.findall(r"var\((--[a-z0-9-]+)", CSS))
        runtime = {"--hue", "--swatch"}  # ставляться CSSOM за даними
        self.assertEqual(sorted(used - defined - runtime), [])

    def test_eternal_motion_is_an_event_not_noise(self):
        # Аудит №104: кожна картка сітки блимала float+shine+glow одразу.
        self.assertIn("animation-play-state: paused", CSS)
        self.assertIn(".rarity-border-legendary .item-icon", CSS)
        self.assertIn("body { background-attachment: scroll; }", CSS)

    def test_focus_not_obscured_and_forced_colors(self):
        self.assertIn("scroll-padding-top", CSS)
        self.assertIn("scroll-padding-bottom", CSS)
        self.assertIn("@media (forced-colors: active)", CSS)
        self.assertIn("HighlightText", CSS)
        self.assertIn("@media (prefers-contrast: more)", CSS)

    def test_inputs_no_ios_zoom_and_tabular_numbers(self):
        self.assertIn("font-size: max(16px, 1rem)", CSS)
        self.assertIn("font-variant-numeric: tabular-nums", CSS)
        self.assertIn("text-size-adjust: 100%", CSS)

    def test_long_feeds_skip_offscreen_rendering(self):
        self.assertIn("min-height: min(320px, 60vw)", CSS)
        self.assertIn("content-visibility: auto", CSS)
        self.assertIn("contain-intrinsic-size", CSS)
        self.assertIn("touch-action: manipulation", CSS)
        self.assertIn("text-wrap: balance", CSS)


class QualityPagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.db")
        self.server = social_app.make_server("127.0.0.1", 0, self.db)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def request(self, method, path, body=None, cookie=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if cookie:
            headers["Cookie"] = cookie
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        text = resp.read().decode("utf-8", "replace")
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, hdrs, text

    def test_share_meta_present_and_generic(self):
        # Аудит: без description/OG посилання на Orysa ділилися голими.
        # Мета загальна (слоган), без даних користувачів.
        status, _, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        for marker in ('name="description"', 'property="og:title"',
                       'property="og:description"',
                       'name="twitter:card"',
                       'name="mobile-web-app-capable"'):
            self.assertIn(marker, body)
        self.assertIn("Твоє життя. Твій образ. Твої люди.", body)

    def test_mission_progress_is_announced(self):
        from urllib.parse import urlencode
        status, headers, _ = self.request(
            "POST", "/register",
            urlencode({"username": "qualityuser", "display_name": "Якість",
                       "password": "quality-pass-1",
                       "date_of_birth": "1990-01-01",
                       "rules_accepted": "1"}))
        self.assertIn(status, (200, 303))
        cookie = headers.get("set-cookie", "").split(";")[0]
        if not cookie:
            status, headers, _ = self.request(
                "POST", "/login",
                urlencode({"username": "qualityuser",
                           "password": "quality-pass-1"}))
            cookie = headers.get("set-cookie", "").split(";")[0]
        status, _, body = self.request("GET", "/missions", cookie=cookie)
        self.assertEqual(status, 200)
        bars = re.findall(r'role="progressbar"[^>]*>', body)
        self.assertTrue(bars, "місії мають оголошувати прогрес")
        for bar in bars:
            self.assertIn("aria-valuenow", bar)
            self.assertIn("aria-label", bar)


    def test_no_inline_styles_blocked_by_csp(self):
        # CSP style-src 'self' блокує style="...": динамічні значення
        # йдуть через data-* і застосовуються в app.js.
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn('style="', source)
        app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        for marker in ("[data-hue]", "[data-pct]", "[data-depth]",
                       "[data-swatch]"):
            self.assertIn(marker, app_js)

    def test_mobile_keyboard_hints(self):
        status, _, body = self.request("GET", "/login")
        self.assertEqual(status, 200)
        self.assertIn('autocapitalize="none"', body)
        status, _, body = self.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('enterkeyhint="search"', body)

    def test_home_does_not_load_avatar_chunks(self):
        status, _, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertNotIn("/static/face-morphs.js", body)
        self.assertNotIn("/static/avatar3d.js", body)
        self.assertIn('content="#12101A"', body)  # фірмова сливова ніч
        app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('loadScript(versioned("/static/face-morphs.js"))', app_js)
        self.assertIn("Promise.all", app_js)


class AvatarRenderTest(unittest.TestCase):
    def test_adaptive_shadow_and_dust(self):
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(
            encoding="utf-8", errors="replace")
        for marker in ("smallScreen", "shadowSize = smallScreen ? 1536 : 2048",
                       "stencil: false", "pmrem.dispose()",
                       "dustCount = smallScreen ? 55 : 110",
                       "gazePointerAt", "погляд рухається саккадами",
                       "fixation", "Нахил цікавості",
                       "breathPhase", "Дихання не чиста синусоїда",
                       "blinkCurve", "Кліпання асиметричне",
                       "fingerBones", "hairBones",
                       "Волосся теж: без базової ротації"):
            self.assertIn(marker, entry)
        self.assertIn("high-performance", bundle)

    def test_avatar_animation_clock_and_battery(self):
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        # Накопичений час замість THREE.Clock: без стрибка після фону.
        self.assertIn("animT += dt", entry)
        self.assertNotIn("clock.elapsedTime", entry)
        # Reduced-motion не рендерить 60 кадрів/с статичну сцену.
        self.assertIn("now - lastRenderAt < 200", entry)
        # Drag не залипає після скасування дотику.
        self.assertIn("pointercancel", entry)
        # Resize коалесціюється в один перерахунок на кадр.
        self.assertIn("resizeQueued", entry)
        # Адаптивний DPR із гістерезисом; тротлінги не знижують якість.
        self.assertIn("goodWindows >= 3", entry)
        self.assertIn("if (reduced || saveData) goodWindows = 0;", entry)

    def test_target_and_details_css(self):
        css = (ROOT / "static" / "styles.css").read_text()
        self.assertIn(":target", css)
        self.assertIn("details > summary", css)

    def test_save_data_avatar_and_css(self):
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text()
        self.assertIn("saveData", entry)
        self.assertIn("frameSkip", entry)
        css = (ROOT / "static" / "styles.css").read_text()
        self.assertIn("prefers-reduced-data", css)
        # Скло без blur для слабких GPU і браузерів без підтримки.
        self.assertIn("backdrop-filter: none !important", css)
        self.assertIn("@supports not ((backdrop-filter: blur(1px))", css)

    def test_pwa_manifest_brand_and_sw_cache_bounds(self):
        # Аудит: маніфест тримав старий колір #0b0e17 замість фірмової
        # сливової ночі; SW кешував важкі моделі без меж.
        import json
        manifest = json.loads(
            (ROOT / "static" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["theme_color"], "#12101A")
        self.assertEqual(manifest["background_color"], "#12101A")
        self.assertEqual(manifest["id"], "/")
        sw = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
        self.assertIn('"/static/models/"', sw)
        self.assertIn('"/static/avatar3d.js"', sw)
        self.assertIn("clients.matchAll", sw)
        self.assertIn("win.focus()", sw)
        # Версіонована статика cache-first зі збиранням старих версій;
        # install не падає від одного файла; офлайн є завжди.
        self.assertIn('url.searchParams.has("v")', sw)
        self.assertIn("cache.delete(key)", sw)
        self.assertNotIn("cache.addAll", sw)
        self.assertIn("Orysa офлайн", sw)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("@media (hover: hover)", css)

    def test_avatar_webgl_context_recovery(self):
        # Аудит: без webglcontextlost+preventDefault скидання GPU на
        # телефоні лишало аватар порожнім прямокутником назавжди.
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(
            encoding="utf-8", errors="replace")
        for marker in ("webglcontextlost", "webglcontextrestored",
                       "contextLost", "m.needsUpdate = true"):
            self.assertIn(marker, entry)
        self.assertIn("webglcontextlost", bundle)

    def test_avatar_atomic_swap_and_disposal(self):
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(
            encoding="utf-8", errors="replace")
        # Збій однієї моделі не лишає напівпереодягнену людину й не
        # отруює кеш завантажень назавжди.
        self.assertIn("Promise.all(changes.map", entry)
        self.assertIn("if (token === swapToken) cfg = prevCfg;", entry)
        self.assertIn("cache.delete(name)", entry)
        # Аксесуари звільняють GPU-ресурси при кожній перебудові.
        self.assertIn("geos.forEach(g => g.dispose())", entry)
        self.assertIn("mats.forEach(m => m.dispose())", entry)
        # Дотик/клавіші забирають керування в інтро й spin; поворот
        # клавішами не душить reduced-motion тротлінг.
        self.assertIn("spinMs = 0; targetY = group.rotation.y;", entry)
        self.assertIn("now - keyTurnAt > 350", entry)
        self.assertIn("blink_right !== undefined", entry)
        self.assertRegex(bundle, r"\.catch\(\(\)=>\{[^}]*\.delete\(")

    def test_design_perf_audit_css(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        # Таблиці не розтягують мобільну сторінку.
        self.assertIn("table { display: block; max-width: 100%;", css)
        self.assertIn("overflow-x: auto;", css)
        # Blur лише на плавучих панелях, не на десятках карток.
        self.assertIn(".item-card, .rail-btn { backdrop-filter: none;", css)
        # Safe-area з боків (landscape-чубчик) і для вхідного дзвінка.
        self.assertIn("env(safe-area-inset-left)", css)
        self.assertIn("env(safe-area-inset-right)", css)
        self.assertIn("calc(88px + env(safe-area-inset-bottom))", css)
        # Fixed-фон не смикає скрол на дотикових екранах; watch
        # у низькому landscape не вищий за екран.
        self.assertIn("@media (pointer: coarse)", css)
        self.assertIn("background-attachment: scroll;", css)
        self.assertIn("min-height: min(480px, 72dvh);", css)
        # Анімації подарунків поза екраном не рендеряться.
        self.assertIn(".gift-card { content-visibility: auto;", css)

    def test_incoming_call_poll_pauses_when_hidden(self):
        # Аудит: полінг вхідних дзвінків кожні 5 с ішов і в прихованій
        # вкладці — батарея й зайве навантаження на сервер.
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        poll = js.split("/api/poll")[0].rsplit("const poll", 1)[1]
        self.assertIn("document.hidden", poll)
        self.assertIn('addEventListener("visibilitychange"', js)
        # Backoff офлайн/помилок і скасування застарілих підказок пошуку.
        self.assertIn("navigator.onLine", js)
        self.assertIn("pollDelay = Math.min(pollDelay * 2, 60000)", js)
        self.assertIn("pending.abort()", js)
        self.assertIn("signal: pending.signal", js)


if __name__ == "__main__":
    unittest.main()

class DesignV11Test(unittest.TestCase):
    def test_view_transitions_and_type_scale(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("@view-transition", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("scale(.98)", css)

class DesignV12MarketTest(unittest.TestCase):
    def test_market_cards_rarity_icons_price(self):
        # Аудит скриншотів v9: крапка рідкості була сірою (без класу),
        # пітомець — сердечко, авто — блискавка, кнопка ламалася на
        # два рядки, ціна губилася в абзаці метаданих.
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn('"pets": "paw", "cars": "car"', app)
        self.assertIn('"paw":', app)
        self.assertIn('"car":', app)
        self.assertIn('rarity-tag rarity-{ITEM_RARITY.get(e["field"]', app)
        self.assertIn('rarity-tag rarity-{ITEM_RARITY.get(l["field"]', app)
        self.assertIn('class="market-price"', app)
        self.assertIn(".market-buy .btn { width: 100%; min-height: 44px;"
                      " white-space: nowrap;", css)
        # Монета — SVG-іконка, не емодзі (ідентичність: емодзі не іконки).
        self.assertNotIn("🪙", app)
        self.assertIn(".coin-inline", css)

class DesignV12ProfileTest(unittest.TestCase):
    def test_hint_fades_and_headings_have_no_emoji_icons(self):
        # Аудит №73: підказка «перетягніть» висіла вічно, емодзі були
        # іконками заголовків усупереч ідентичності.
        import i18n
        self.assertEqual(i18n.phrase("Гаманець", "uk"), "Гаманець")
        self.assertEqual(i18n.phrase("Гаманець", "en"), "Wallet")
        self.assertEqual(i18n.phrase("Стрічка", "uk"), "Стрічка")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('classList.add("hint-gone")', js)
        self.assertIn(".avatar-hint.hint-gone { opacity: 0; }", css)
        self.assertIn("mask-image: linear-gradient(90deg", css)
        self.assertIn('"building":', app)
        self.assertIn('"cap":', app)
        # Меню «Ще» й заголовки: SVG-іконки, не емодзі (дизайн).
        self.assertNotIn("_p('👥", app)
        self.assertNotIn("_p('🎁", app)
        self.assertIn("icon('wallet')", app)
        self.assertIn(".more-grid a .icon", css)

class PosterQualityTest(unittest.TestCase):
    def test_poster_signature_and_queue_cap(self):
        # Аудит: підпис постера ігнорував форму обличчя (після фото→3D
        # міні-аватар лишався старим), черга рендерів була необмежена.
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('"face_width", "face_length", "jaw_width"', js)
        self.assertNotIn('"face_shape"', js)
        self.assertIn("posterQueue.length < 24", js)

class DesignV12DiscoverTest(unittest.TestCase):
    def test_discover_and_live_poster(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        # Власна картка у Discover безглузда; пошук себе лишається.
        # Discover now hides followed users as well, but an explicit search
        # still permits both them and the viewer.
        self.assertIn("(? <> '' OR (u.id <> ? AND NOT EXISTS(", app)
        self.assertIn("WHERE f.follower_id = ? AND f.following_id = u.id", app)
        self.assertIn('placeholder="Імʼя або @username"', app)
        # Live/Discover картка: кешоване обличчя одразу, не літера.
        self.assertIn('posterCacheGet(posterSig(job.cfg, "face"))', js)

class CrateVisualTest(unittest.TestCase):
    def test_crate_is_svg_not_emoji(self):
        # Аудит: скриня була емодзі-коробкою з трьома шарами анімації
        # (shake поверх breathe поверх breathe) — legacy CSS.
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn('class="crate-visual"', app)
        self.assertNotIn("crate-emoji", app + js + css)
        self.assertNotIn("shake", css)
        self.assertEqual(css.count("@keyframes crate-breathe"), 1)
        self.assertNotIn("--primary-dark", css)
        self.assertNotIn("--shadow-float", css)

class NoLiteralPlaceholdersTest(unittest.TestCase):
    def test_no_icon_or_phrase_placeholders_in_plain_strings(self):
        # Аудит: "<h1>{self._p(...)}</h1>" у звичайному рядку показувався
        # користувачу літералом (2FA, QR-коди, API-токен).
        import ast
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        bad = [n.lineno for n in ast.walk(tree)
               if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and ("{icon(" in n.value or "{self._p(" in n.value)]
        self.assertEqual(bad, [])

class ViewTransitionTest(unittest.TestCase):
    def test_cross_document_view_transitions(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("@view-transition { navigation: auto; }", css)
        self.assertIn("::view-transition-new(root)", css)

class EmojiIconsGoneTest(unittest.TestCase):
    def test_badges_and_headings_use_svg_icons(self):
        # Досконалий дизайн: бейджі й заголовки — власна SVG-іконографія,
        # емодзі лишаються лише контентом (реакції, подарунки).
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        for emoji in ("✍️", "📚", "👗", "🌟", "🎯", "📦", "🦋", "📊",
                      "🔁", "📍", "🎓", "📞", "🧪", "🔒", "🤖"):
            self.assertNotIn(emoji, app, emoji)
        self.assertIn('icon(b["icon"], "icon badge-icon")', app)
        for name in ('"pen"', '"star"', '"flame"'):
            self.assertIn(name + ":", app)

class DesignPolishV13Test(unittest.TestCase):
    def test_touch_target_and_solid_primary(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.comment-form \.btn-send \{\s*width: 44px; height: 44px; min-width: 44px;")
        # Градієнт — подія (кільце), головна кнопка суцільна за ідентичністю.
        self.assertNotIn("linear-gradient(135deg, #8B5CF6", css)
        self.assertIn("line-height: 1.15", css)

class AvatarShadowThrottleTest(unittest.TestCase):
    def test_shadow_map_not_every_frame(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(encoding="utf-8")
        self.assertIn("renderer.shadowMap.autoUpdate = false", src)
        self.assertIn("shadowTick % 4 === 0", src)
        self.assertIn("now - lastRenderAt < 33", src)
        self.assertIn("autoUpdate=!1", bundle)

class EmptyStatePolishTest(unittest.TestCase):
    def test_dead_skeleton_css_gone_empty_cards_quiet(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn("skeleton-shimmer", css)
        self.assertIn(".card.empty { border-style: dashed;", css)

class EmojiIconSweepTest(unittest.TestCase):
    def test_remaining_ui_emoji_replaced_by_svg(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        for emoji in ("🎬", "📴", "💚", "🎟", "📷", "📅", "🔖", "👕", "🔴"):
            self.assertNotIn(emoji, app, emoji)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".live-dot {", css)
        self.assertIn("prefers-reduced-motion: reduce) { .live-dot", css)

class HotPathPerfTest(unittest.TestCase):
    def test_versioned_avatar_bundle_and_throttled_writes(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"avatar3d.js", "face-morphs.js"', app)
        self.assertIn("last_used_at IS NULL OR last_used_at < ?", app)
        self.assertIn("SELECT 1 FROM posts WHERE status = 'scheduled'", app)
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('versioned("/static/avatar3d.js")', js)
        self.assertNotIn('src = "/static/avatar3d.js"', js)

class AvatarLifecycleTest(unittest.TestCase):
    def test_stop_releases_listeners_and_gpu(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(encoding="utf-8")
        self.assertIn("new AbortController()", src)
        self.assertIn("lifecycle.abort(); io.disconnect();", src)
        self.assertIn("scene.environment?.dispose?.()", src)
        self.assertIn("AbortController", bundle)

class UnreadCountsTest(unittest.TestCase):
    def test_header_badges_one_query(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _header_state", app)
        self.assertIn("time_reminder_minutes FROM user_prefs", app)
        self.assertNotIn("_unread_message_count", app)

class GradientTextContrastTest(unittest.TestCase):
    def test_no_white_text_on_gradient(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        # Білий на персиковому кінці градієнта — 2.01:1; текст лише
        # на суцільному accent-strong (≥4.98:1), градієнт — подія.
        self.assertNotIn("background: var(--gradient); color: #fff", css)
        self.assertIn(".bubble-mine { background: var(--accent-strong);", css)

class DesignAuditV13Test(unittest.TestCase):
    def test_system_light_safe_area_touch_targets(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(':root[data-theme="system"] {\n    --accent: #6D4BD8;', css)
        self.assertIn("--rarity-rare: #0F766E;", css)
        self.assertIn(".live-badge { background: #D81F47; }", css)
        self.assertIn("calc(100dvh - 98px - env(safe-area-inset-bottom))", css)
        self.assertIn(".discover-grid:has(> :only-child)", css)
        self.assertEqual(css.count("@view-transition"), 1)
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('media="(prefers-color-scheme: light)"', app)
        self.assertNotIn("gift-emoji", app)
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn('fly.textContent = "🎁"', js)

class DesignV14DiscoverLiveTest(unittest.TestCase):
    def test_body_poster_not_idle_and_single_card_centered(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".discover-grid:has(> :only-child) { justify-content: center; }", css)
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('posterQueue.some((job) => job.framing === "body")', js)
        self.assertIn("queueMicrotask(() => drainPosterQueue())", js)
        self.assertIn("Math.round(r * 0.82)", js)
        self.assertIn("ctx.fillText(initials.toUpperCase(), cx, cy + r * 0.04, r * 1.55)", js)

class DesignV14MarketTest(unittest.TestCase):
    def test_market_stage_rarity_glow_and_title_clamp(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        for rarity in ("rare", "epic", "legendary", "mythic"):
            self.assertIn(f".market-stage:has(.rarity-{rarity})", css)
        self.assertIn(".market-stage .item-icon { width: 76px;", css)
        self.assertIn("-webkit-line-clamp: 2;", css)

class DesignV14WorldTabsTest(unittest.TestCase):
    def test_active_tab_visible_and_world_compact(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".world-tabs a.chip.chip-active::after", css)
        self.assertIn(".world-tabs a.chip { background: none;", css)
        self.assertIn("width: min(300px, 78vw)", css)
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('chip-active" aria-current="true"', app)
        self.assertIn("aria-current='page'", app)

class DeadCssTest(unittest.TestCase):
    def test_dead_selectors_removed(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        for dead in (".nav-button", ".avatar-sm", ".sr-only",
                     ".coin-balance", ".gift-emoji", ".ring-brand",
                     ".help-list", ".option-grid"):
            self.assertNotIn(dead, css)

class PosterCacheVersionTest(unittest.TestCase):
    def test_poster_cache_versioned_v2(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('const POSTER_CACHE = "orysa-poster-v3:";', js)
        self.assertNotIn("orysa-poster-v1", js)


class AccessibleLabelsTest(unittest.TestCase):
    def test_like_and_reactions_have_labels(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('aria-label="{self._tr("like", viewer)}"', src)
        self.assertIn('aria-label="{self._p("Реакції")}"', src)
        self.assertNotIn('aria-label="Реакції"', src)


class DesignV15Test(unittest.TestCase):
    def test_depth_and_active_states(self):
        for marker in ("Дизайн v15", "@media (hover: hover) and (pointer: fine)",
                       '.bottom-nav a[aria-current="page"] .bn-icon',
                       '.chip[aria-pressed="true"]'):
            self.assertIn(marker, CSS)


class NeonContrastTest(unittest.TestCase):
    def test_light_neon_aa(self):
        # Аудит: #7C4DFF на теплому папері давав 4.47:1 (< AA 4.5).
        self.assertNotIn("--neon: #7C4DFF", CSS)
        self.assertIn("--neon: #6D3DF5", CSS)

class DesignV16EmojiSweepTest(unittest.TestCase):
    def test_last_ui_emoji_icons_are_svg(self):
        # Дизайн v16: модерація, дзвінки, бейджі, образ дня, чернетки —
        # власна SVG-іконографія; емодзі лишаються реакціями/контентом.
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        app = re.sub(r"CHAT_REACTIONS = [^}]+}", "", app)
        for emoji in ("💃", "🔇", "⛔", "🎉", "🛑", "🌅", "👑", "🎙",
                      "🧍", "🕐", "📝", "🏷️", "🏢", "💬", "✨", "✅", "❌"):
            self.assertNotIn(emoji, app, emoji)
        for name in ('"crown"', '"clock"', '"sunrise"', '"mute"', '"ban"',
                     '"warn"'):
            self.assertIn(name + ":", app)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".icon.liked { color: var(--dawn); fill: currentColor; }",
                      css)

class TournamentVoteA11yTest(unittest.TestCase):
    def test_vote_button_has_pressed_state_and_label(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("aria-pressed=\"{\"true\" if entry[\"i_voted\"]", app)
        self.assertIn("Голос за образ", app)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("h2 { font-size: var(--fs-title);", css)

class LightDawnContrastTest(unittest.TestCase):
    def test_light_dawn_meets_aa_on_paper(self):
        # Стан «подобається» текстом/іконкою на теплому папері: AA >= 4.5.
        def lum(hexv):
            c = [int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
                 for x in c]
            return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("--dawn: #B2431F", css)
        ratio = (lum("FAF6F0") + .05) / (lum("B2431F") + .05)
        self.assertGreaterEqual(ratio, 4.5)

class AaPairsContrastTest(unittest.TestCase):
    def test_danger_live_and_light_tokens_meet_aa(self):
        # Аудит новими очима: білий на кнопці небезпеки й LIVE-бейджі,
        # світлі --dawn/--danger на surface-2 — усі >= 4.5.
        def lum(hexv):
            c = [int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
                 for x in c]
            return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
        def ratio(a, b):
            hi, lo = sorted((lum(a), lum(b)), reverse=True)
            return (hi + .05) / (lo + .05)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".btn-danger { background: #C23333;", css)
        self.assertIn("background: #D81B45; color: #fff;", css)
        self.assertGreaterEqual(ratio("FFFFFF", "C23333"), 4.5)
        self.assertGreaterEqual(ratio("FFFFFF", "D81B45"), 4.5)
        self.assertGreaterEqual(ratio("B2431F", "F3EDE3"), 4.5)
        self.assertGreaterEqual(ratio("C81E42", "F3EDE3"), 4.5)
        self.assertGreaterEqual(ratio("FFFFFF", "B2431F"), 4.5)
        self.assertNotIn("#BE4B28", css)
        self.assertNotIn("#D92D4B", css)

class ExplicitButtonTypeTest(unittest.TestCase):
    def test_every_button_has_explicit_type(self):
        # Кнопка без type у формі мовчки сабмітить; тип має бути явним.
        import re
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        bad = [t for t in re.findall(r"<button\b[^>]*>", app)
               if "type=" not in t]
        self.assertEqual(bad, [])

class AriaLabelI18nTest(unittest.TestCase):
    def test_aria_label_literals_have_english(self):
        # aria-label українською без перекладу лишається українським
        # для всіх 40 мов — скринрідер чує чужу мову.
        import glob
        import re
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        labels = set()
        for attr in ("aria-label", "placeholder", "title"):
            labels |= set(re.findall(
                attr + r'="([А-Яа-яЇїІіЄєҐґ][^"{]*)"', app))
        labels = {l for l in labels if "'" not in l}
        dicts = "".join(
            pathlib.Path(f).read_text(encoding="utf-8")
            for f in glob.glob(str(ROOT / "phrases*.py")))
        missing = [l for l in labels if f'"{l}"' not in dicts]
        self.assertEqual(missing, [])

class PollReadOnlyTest(unittest.TestCase):
    def test_incoming_poll_scoped_and_language_memoized(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("WHERE callee_id = ? AND status = 'ringing'", app)
        self.assertNotIn(
            '" WHERE status = \'ringing\' AND created_at < ?"', app)
        self.assertIn("_lang_memo", app)
        self.assertIn(
            '"SELECT language FROM user_prefs WHERE user_id = ?"', app)

class LazyMediaTest(unittest.TestCase):
    def test_video_and_mini_posters_lazy(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('preload="none"', app)
        self.assertIn("pendingMiniJobs", js)
        self.assertIn('rootMargin: "300px"', js)

class DeadViewerTest(unittest.TestCase):
    def test_primitive_viewer_removed(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("AvatarViewer", js)
        self.assertIn("makeAvatarPoster(canvas, cfg)", js)

class SmallTextContrastTest(unittest.TestCase):
    def test_no_faded_small_text(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".bubble-time { font-size: 0.8rem; opacity: 0.88; }", css)
        self.assertNotIn("opacity: 0.55; color: var(--text)", css)

class DesignAuditFreshTest(unittest.TestCase):
    def test_keyboard_focus_rtl_contrast(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn('.story-add input[type="file"] { display: none; }', css)
        self.assertIn(".story-add:focus-within", css)
        self.assertNotIn("rgba(124, 92, 246, 0.55)", css)
        self.assertIn('input[type="email"], input[type="number"]', css)
        self.assertIn(".chip.locked { opacity: 1;", css)
        self.assertIn("inset-inline-end: 0.7rem", css)
        self.assertIn("animation-delay: 0ms !important", css)
        self.assertIn("scroll-snap-type: y proximity", css)

class DesignV17Test(unittest.TestCase):
    def test_watch_rtl_and_no_cyan_poll(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("inset-inline-start: var(--sp-4); inset-inline-end: 92px", css)
        self.assertIn('[dir="rtl"] .poll-option .poll-bar', css)
        tail = css.split("Дизайн v17", 1)[1]
        self.assertNotIn("34, 211, 238", tail)

class AvatarDawnPulseTest(unittest.TestCase):
    def test_rim_light_breathes_with_person(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        self.assertIn("rim.intensity = 1.9 * (1 + breathWave * 0.06 - 0.03)", src)

class NumericKeyboardTest(unittest.TestCase):
    def test_number_inputs_get_numeric_keyboard(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('input[type="number"]:not([inputmode])', js)
        self.assertIn('"decimal" : "numeric"', js)

class SafeAreaTopTest(unittest.TestCase):
    def test_topbar_respects_notch(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("padding-top: calc(0.7rem + env(safe-area-inset-top))", css)
        self.assertIn("scroll-padding-top: calc(5.5rem + env(safe-area-inset-top))", css)

class AvatarResizeObserverTest(unittest.TestCase):
    def test_canvas_tracks_container_size(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        self.assertIn("new ResizeObserver(queueResize)", src)
        self.assertIn("ro.observe(canvas)", src)
        self.assertIn("if (ro) ro.disconnect()", src)

class MediaPerfTest(unittest.TestCase):
    def test_only_first_story_autoplays(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("if story_index == 0", app)
        self.assertNotIn('preload="metadata" src="/media/{post["duet_image_name"]}"', app)

class ThemeColorTest(unittest.TestCase):
    def test_explicit_theme_wins_over_os(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('if theme == "light":', app)
        self.assertIn("theme_color_meta", app)

class MediaRevealTest(unittest.TestCase):
    def test_lazy_media_fades_in_without_hiding_alt(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("img.media-reveal.media-loaded { opacity: 1; }", css)
        self.assertIn('img[loading="lazy"]', js)
        self.assertIn('addEventListener("error", done', js)

class IntentPrefetchTest(unittest.TestCase):
    def test_prefetch_only_same_origin_and_not_save_data(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('link.rel = "prefetch"', js)
        self.assertIn("conn.saveData", js)
        self.assertIn("u.origin !== location.origin", js)

class AvatarBatteryTest(unittest.TestCase):
    def test_low_battery_halves_render_rate(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        self.assertIn("lowBattery = !b.charging && b.level <= 0.2", src)
        self.assertIn("if (saveData || lowBattery)", src)

class ShowcasePerfTest(unittest.TestCase):
    def test_showcase_cards_skip_offscreen_render(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".discover-card, .market-card, .item-card", css)
        self.assertIn("content-visibility: auto", css)

class NoCyanTest(unittest.TestCase):
    def test_cyan_legacy_purged_from_styles(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        for cyan in ("#4CC3FF", "#0369a1", "34,211,238", "34, 211, 238"):
            self.assertNotIn(cyan, css)
        self.assertIn(".rarity-tag.rarity-rare { color: var(--rarity-rare); }", css)

class UnreadA11yTest(unittest.TestCase):
    def test_unread_counts_announced_and_tabs_current(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('tab("/messages", "comment", t("chats"), chats_label, badge)', app)
        self.assertIn('aria-label="{aria}"', app)
        self.assertIn('aria-label="{notif_label}"', app)
        self.assertIn("current = ' aria-current=\"page\"' if feed_mode == value", app)
        self.assertIn("current = ' aria-current=\"page\"' if tab == value", app)

class SpeedQaTest(unittest.TestCase):
    def test_backslash_path_and_methods_and_bidi(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("lambda m: f'<a href=\"{esc(current_path)}\"", app)
        self.assertIn("def do_PUT(self)", app)
        self.assertIn("def do_DELETE(self)", app)
        self.assertIn("do_PATCH = do_OPTIONS = do_TRACE", app)
        self.assertIn("def strip_bidi", app)
        import importlib.util
        spec = importlib.util.spec_from_file_location("orysa_app", ROOT / "app.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        self.assertEqual(mod.strip_bidi("‮gnp.exe"), "gnp.exe")

class Design74Test(unittest.TestCase):
    def test_feed_author_preview_and_hires_and_stage_variants(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        # Feed cards now render the author's miniature. Full 3D is opt-in.
        self.assertIn("{self._mini_avatar(post)}", app)
        self.assertIn('collect("canvas[data-avatar-mini]", "face")', js)
        self.assertIn("data-initials=", app)
        self.assertIn("stage-v{sum(", app)
        self.assertIn("out.width = 720; out.height = 840", js)
        self.assertIn("orysa-poster-v3:", js)

class DropWaitlistTest(unittest.TestCase):
    def test_waitlist_toggle_and_button(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS drop_waitlist", app)
        self.assertIn("def action_drop_waitlist", app)
        self.assertIn("Нагадати про дроп", app)

class WatchGesturesTest(unittest.TestCase):
    def test_watch_gestures(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('watchFeed.addEventListener("dblclick"', js)
        self.assertIn("video.playbackRate = 2", js)
        self.assertIn("x < 0.3 ? -10 : 10", js)

class SafetyVisibilityTest(unittest.TestCase):
    def test_people_visibility_and_live_and_dm(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _people_visibility", app)
        self.assertGreaterEqual(app.count("vis_sql, vis_params"), 4)
        self.assertIn("Вести ефіри можуть лише дорослі", app)
        self.assertIn("Дорослий і неповнолітній спілкуються лише", app)

class GameAgeSeparationTest(unittest.TestCase):
    def test_games_use_people_visibility(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        games = app[app.index("def page_games"):app.index("def page_tryon")]
        self.assertGreaterEqual(games.count("_people_visibility"), 2)
        self.assertIn("FROM blocks b", games)

class BuyLookTest(unittest.TestCase):
    def test_buy_look_bundle_and_gate(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _buy_look", app)
        self.assertIn(r're.fullmatch(r"/looks/\d+/buy", path)', app)
        self.assertIn("subtotal - subtotal // 10", app)
        self.assertIn('data-testid="look-buy"', app)
        self.assertIn('name="look_quote"', app)
        self.assertIn("{button} · {labels} · {total} OC", app)

class PinMessageTest(unittest.TestCase):
    def test_pin_message_participants_only(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def action_pin_message", app)
        self.assertIn("idx_messages_pinned", app)
        self.assertIn("pinned-banner", app)

class MessagePollTest(unittest.TestCase):
    def test_poll_endpoint_and_client(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("def api_message_poll", app)
        self.assertIn("data-poll-user", app)
        self.assertIn('readOnly ? "changes_only=1" : "after=" + last', js)
        self.assertIn('fetch(path + "/poll?" + cursor + "&revision="', js)
        start = js.index("function makeRow(m, batch)")
        row = js[start:js.index("function receive(data)", start)]
        self.assertIn("p.textContent = m.body", row)
        self.assertIn("name.textContent = m.forwarded", row)
        self.assertIn("m.original_author", row)
        quote = js[js.index("function quoteCard("):js.index("function linkQuote(")]
        self.assertIn("name.textContent = author", quote)
        self.assertIn("block.textContent = label", quote)
        self.assertNotRegex(row + quote, r"\.innerHTML\s*=\s*(?:m\.|author\b|label\b)")

class StoriesApiSafetyTest(unittest.TestCase):
    def test_stories_and_api_visibility(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("історії дітей ніколи не публічні", app)
        api = app[app.index("def api_v1_like"):app.index("def api_v1_follow")]
        self.assertGreaterEqual(api.count("_post_visible"), 3)

class EscrowLedgerTest(unittest.TestCase):
    def test_buy_refunds_offers_and_ledger(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        buy = app[app.index("def action_buy_listing"):
                  app.index("def action_cancel_listing")]
        self.assertIn("offer_refund", buy)
        self.assertGreaterEqual(app.count("_ledger_platform("), 4)

class ChatPerfTest(unittest.TestCase):
    def test_group_indexes_and_typing_scope(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        for idx in ("idx_chat_group_messages_chat",
                    "idx_chat_group_members_user", "idx_typing_updated"):
            self.assertIn(idx, app)
        self.assertIn('.message-form[action^="/messages/"]', js)


class MotionEverywhereTest(unittest.TestCase):
    def test_items_room_person_move(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        for marker in ("item-float", "item-shine", "glow-pulse",
                       "ring-spin", "breathe", "dust-rise", "live-pulse",
                       "card-in", "prefers-reduced-motion"):
            self.assertIn(marker, css)
        self.assertIn("motion-dust", js)
        self.assertIn("perspective(700px)", js)

class MotionV2Test(unittest.TestCase):
    def test_legendary_gift_story_nav_move(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        for marker in ("rarity-flow", "gift-bob", "story-spin", "nav-pop",
                       "hero-aurora", "conic-gradient"):
            self.assertIn(marker, css)

class MotionV3Test(unittest.TestCase):
    def test_daily_actions_move_no_typing_reload(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        for marker in ("badge-pop", "bubble-in", "typing-bounce", "busy-spin"):
            self.assertIn(marker, css)
        self.assertIn("typing-dots", js)
        self.assertNotIn("if (data.typing && !t) location.reload()", js)

class BearerAllowlistTest(unittest.TestCase):
    def test_token_scope_and_xff(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("Bearer allowlist (audit-sec5 P1)", app)
        self.assertIn('forwarded.split(",")[-1]', app)

class MotionV5Test(unittest.TestCase):
    def test_countup_stats_calm(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("data-countup", app)
        self.assertIn("[data-countup]", js)
        self.assertIn("prefers-reduced-motion", js)

class MotionV6Test(unittest.TestCase):
    def test_bubble_only_new_and_nav_pill(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn(".bubble-row.bubble-new", css)
        self.assertNotIn(".bubble-row { animation: bubble-in", css)
        self.assertIn("bubble-new", js)
        self.assertIn("view-transition-name: nav-pill", css)
        self.assertIn("tabular-nums", css)

class Sec7Test(unittest.TestCase):
    def test_private_group_and_age_boundary(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("audit-sec7 P0", app)
        self.assertIn("mention не обходить вікову межу", app)
        self.assertGreaterEqual(app.count("gg.privacy = 'public'"), 4)

class MaxQaTest(unittest.TestCase):
    def test_race_toggles_and_reserved(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("INSERT OR IGNORE INTO likes", app)
        self.assertIn("INSERT OR IGNORE INTO bookmarks", app)
        for name in ('"api"', '"login"', '"settings"', '"billing"'):
            self.assertIn(name, app)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("motion-v6", css)

class LiveCommentTest(unittest.TestCase):
    def test_comment_without_reload(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('closest(".comment-form")', js)
        self.assertIn("comment-new", js)
        self.assertIn("text.textContent = data.body", js)
        self.assertIn(".comment-new", css)
        self.assertIn('"display_name": user["display_name"]', app)

class AgeTransitionTest(unittest.TestCase):
    def test_band_only_up_password_audit(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def action_confirm_age", app)
        self.assertIn("order[band] <= order[user[\"age_band\"]]", app)
        self.assertIn("'age_band_up'", app)
        self.assertIn("/settings/age", app)

class LiveJoinTest(unittest.TestCase):
    def test_join_leave_without_reload(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("joinRequested", js)
        self.assertIn(r"/\/(join|leave)$/", js)

class Max2SecTest(unittest.TestCase):
    def test_age_matrix_coins_rail_privacy(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('row["age_band"] != "18+" or row["is_ai"]', app)
        self.assertIn('"13-15" in {partner["age_band"], user["age_band"]}', app)
        self.assertIn("o.age_band = ?", app)
        self.assertIn('name="privacy"', app)
        self.assertIn('decision in ("accept", "counter")', app)
