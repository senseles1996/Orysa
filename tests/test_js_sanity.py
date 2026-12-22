"""Санітар клієнтського JS: ловить помилки, які серверні тести не бачать.

Регресія 2026-12-14: у calls.js і group-calls.js словник T для
української мови містив ``error: T.error`` — посилання на самого себе
під час визначення. Для uk (мова за замовчуванням) це TypeError і
повністю мертвий екран дзвінка, хоча всі серверні тести були зелені.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# avatar3d.js — зібраний бандл three.js, його синтаксис перевіряє esbuild.
JS_FILES = sorted(
    p for p in (ROOT / "static").glob("*.js") if p.name != "avatar3d.js"
)


def dictionary_keys(source, branch_start):
    """Ключі об'єктного літерала від позиції branch_start до закривної }."""
    depth = 0
    keys = []
    i = branch_start
    while i < len(source):
        char = source[i]
        if char in "\"'`":
            # Рядок пропускаємо цілком: двокрапки всередині — не ключі.
            i += 1
            while i < len(source) and source[i] != char:
                i += 2 if source[i] == "\\" else 1
            i += 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                break
        elif depth == 1 and (char.isalpha() or char == "_"):
            match = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*:", source[i:])
            if match:
                keys.append(match.group(1))
                i += match.end()
                continue
        i += 1
    return keys


class JsSanityTest(unittest.TestCase):
    def test_no_self_reference_in_translation_dict(self):
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn(
                "error: T.error", source,
                f"{path.name}: словник T посилається сам на себе")

    def test_translation_dicts_have_same_keys(self):
        checked = 0
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            for match in re.finditer(
                    r"\bT = (?:uk|\(?document\.documentElement[^\n]*\n?"
                    r"[^\n]*?) \? \{", source):
                uk_at = match.start()
                en_match = re.search(r"\}\s*:\s*\{", source[uk_at:])
                en_at = uk_at + en_match.start()
                uk_keys = dictionary_keys(source, source.index("{", uk_at))
                en_keys = dictionary_keys(source, source.index("{", en_at))
                self.assertEqual(
                    uk_keys, en_keys,
                    f"{path.name}: ключі uk/en словників T розійшлися")
                checked += 1
        # app, calls, group-calls, games, passkeys, photo3d, studio-export.
        self.assertGreaterEqual(checked, 7)

    def test_calls_client_robustness(self):
        source = (ROOT / "static" / "calls.js").read_text(encoding="utf-8")
        # ICE до remote description не губиться, а чекає в черзі.
        self.assertIn("pendingIce.push(s.payload)", source)
        self.assertIn("flushIce()", source)
        # Таймер очікування відповіді зупиняється разом із дзвінком.
        self.assertIn("clearInterval(waitTimer)", source)
        # Подвійний дотик не створює два дзвінки; полінги не складаються.
        self.assertIn("if (busy) return;", source)
        self.assertIn("pollInFlight", source)
        # Закриття вкладки одразу завершує дзвінок на сервері.
        self.assertIn('sendBeacon("/calls/" + callId + "/end"', source)

    def test_group_calls_client_robustness(self):
        source = (ROOT / "static" / "group-calls.js").read_text(
            encoding="utf-8")
        # ICE до remote description чекає в черзі по учаснику.
        self.assertIn("pendingIce[s.from]", source)
        self.assertIn("flushIce(s.from)", source)
        # Полінг ланцюжком setTimeout із backoff, без setInterval-складання.
        self.assertNotIn("setInterval", source)
        self.assertIn("scheduleState", source)
        self.assertIn("stateDelay = Math.min(15000", source)
        # Кнопки модерації не перебудовуються без змін (фокус клавіатури).
        self.assertIn("tile.dataset.modSig", source)
        # Подвійний дотик приєднання — один медіапотік.
        self.assertIn("if (joined || joining) return;", source)

    def test_app_client_double_tap_guards(self):
        source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        # Check each protected action, including chat favorites, independently.
        for action in ("button.dataset.like", "button.dataset.reaction",
                       "button.dataset.bookmark", "button.dataset.requested",
                       'postJson("/messages/favorites/set"'):
            with self.subTest(action=action):
                self.assertRegex(source, r"guarded\(button, async \(\) => \{[^}]{0,300}" + re.escape(action))
        self.assertIn('button.setAttribute("aria-disabled", "true")', source)
        # Голосовий запис і push не стартують двічі.
        self.assertIn("if (starting || stopping) return;", source)
        self.assertIn("if (pushBusy) return;", source)
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn('[aria-disabled="true"]', css)

    def test_app_client_audit_fixes(self):
        source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        # AR-цикл не крутиться без камери; подвійний старт — одна камера.
        self.assertIn("raf = stream ? requestAnimationFrame(loop) : 0", source)
        self.assertIn("if (starting || stream) return;", source)
        self.assertIn("URL.revokeObjectURL(objectUrl)", source)
        # HLS без плейлиста падає назад на MP4, не чорний плеєр.
        self.assertIn("video.src = fallback", source)
        # Push: серверна 500 не показується як успіх.
        self.assertIn("if (!r.ok) throw new Error(T.pushOff)", source)
        self.assertIn("return sub.unsubscribe().then", source)
        # Голосовий запис має межу; полінг дзвінків не складається.
        self.assertIn("}, 120000);", source)
        self.assertIn("pollInFlight", source)
        # Автоплей: одне найвидиміше відео, ручна пауза поважається.
        self.assertIn("userPausedVisible", source)
        self.assertIn("video.dataset.userPaused", source)

    def test_app_client_resilience_audit(self):
        source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        # Повернення у вкладку не позначає відео ручною паузою глядача
        # і відновлює найвидиміше; ручна пауза далі поважається.
        self.assertIn('video.dataset.autoPaused = "1";\n          video.pause();',
                      source)
        self.assertIn('document.addEventListener("visibilitychange", syncPlayback)', source)
        self.assertIn("if (best?.paused && !manual)", source)
        self.assertIn("best.play().catch", source)
        # Превʼю фото звільняє object URL при заміні й помилці.
        self.assertIn("let previewUrl = null;", source)
        self.assertIn("preview.onerror", source)
        # Невдалий 3D-чанк не кешується назавжди; форма обличчя
        # застосовується після асинхронної заміни частини тіла.
        self.assertIn("heroChunk = null;", source)
        self.assertIn("Promise.resolve(origSet(next))", source)
        # Мікрофон закривається при помилці запису й переході зі сторінки;
        # швидкий дотик під час зупинки не відкриває другий потік.
        self.assertIn("rec.onerror", source)
        self.assertIn("if (starting || stopping) return;", source)
        # Пошук скасовує застарілий запит одразу, не через debounce.
        self.assertIn("clearTimeout(timer);\n    if (pending) pending.abort();",
                      source)
        # Помилка форми не затирає наявні aria-describedby й не позначає
        # порожні необовʼязкові поля невалідними.
        self.assertIn('described.includes("form-error")', source)
        self.assertIn("field.required && !field.value", source)

    def test_calls_disconnect_grace(self):
        calls = (ROOT / "static" / "calls.js").read_text(encoding="utf-8")
        group = (ROOT / "static" / "group-calls.js").read_text(
            encoding="utf-8")
        # disconnected — не миттєва смерть дзвінка: 6 с на відновлення.
        self.assertIn("disconnectTimer = setTimeout", calls)
        self.assertIn("disconnectTimers[person.username] = setTimeout", group)
        self.assertIn("clearTimeout(disconnectTimer)", calls)
        # Режим дзвінка з URL/кнопки — лише whitelist.
        self.assertEqual(
            calls.count('["audio", "video", "avatar"].indexOf(mode)'), 2)

    def test_js_syntax_with_node_when_available(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node недоступний у цьому середовищі")
        for path in JS_FILES:
            result = subprocess.run(
                [node, "--check", str(path)],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(
                result.returncode, 0,
                f"{path.name}: {result.stderr.strip()[:400]}")


if __name__ == "__main__":
    unittest.main()
