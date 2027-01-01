"""Private, read-only diagnostics assistant. Never execute model output."""
import json
import os
import threading
import time
import urllib.request

_lock = threading.Lock()
_next = 0.0


def allowed(user):
    return bool(user is not None and "is_admin" in user.keys() and user["is_admin"]
                and not {"api_token_id", "partner_key_id"}.intersection(user.keys())
                and str(user["id"]) == os.getenv("ORYSA_DEVELOPER_USER_ID"))


def chat(handler, connect):
    global _next
    with connect(handler.db_path) as conn:
        user = handler.current_user(conn)
        if not allowed(user):
            handler.close_connection = True
            return handler._send_json({"error": "Доступ закрито"}, 403)
        handler._content_length(32768)
        data = handler._read_body()
        if not handler._check_csrf(user, data):
            return
    messages = data.get("messages")
    if (not isinstance(messages, list) or not 1 <= len(messages) <= 9
            or len(messages) % 2 == 0 or any(
                not isinstance(m, dict) or set(m) != {"role", "content"}
                or m["role"] != ("user", "assistant")[i % 2]
                or not isinstance(m["content"], str)
                or not 1 <= len(m["content"].strip()) <= 2400
                for i, m in enumerate(messages))):
        return handler._send_json({"error": "Перевір повідомлення"}, 400)
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return handler._send_json({"error": "Ключ OpenAI не налаштовано"}, 503)
    with _lock:
        now = time.monotonic()
        if now < _next:
            return handler._send_json({"error": "Повтори через кілька секунд"}, 429)
        _next = now + 5
    payload = dict(model=os.getenv("ORYSA_DEVELOPER_MODEL", "gpt-4.1-mini"),
                   store=False, max_output_tokens=600, input=messages,
                   instructions="Ти технічний помічник власника Orysa. Відповідай українською. "
                   "Аналізуй лише надані дані. Ти не маєш доступу до коду чи керування "
                   "застосунком. Не стверджуй, що виконав дії. Не проси секрети.")
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses", json.dumps(payload).encode(),
        {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=18) as response:
            result = json.load(response)
        reply = "\n".join(part["text"] for item in result["output"]
                          if item["type"] == "message" for part in item["content"]
                          if part["type"] == "output_text").strip()
        if not reply:
            raise ValueError()
    except (OSError, ValueError, KeyError, TypeError):
        return handler._send_json({"error": "OpenAI не відповів. Перевір підключення API."}, 502)
    return handler._send_json({"reply": reply})
