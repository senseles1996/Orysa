"""Read-only QA summary. Pipe stdout to GITHUB_STEP_SUMMARY.

Needs pull-requests: read. Set LINEAR_WORKSPACE only if its slug may be
published. Neither arbitrary PR text nor file names are written to Markdown.
"""
from collections import Counter, defaultdict
import http.client
import json
import os
import re
import time

MAX_CALLS = 60
SIZE = 100
ISSUE = re.compile(r"(?<![a-z0-9])AND-([1-9][0-9]{0,8})(?![a-z0-9])", re.I | re.ASCII)
KNOWN = {"app.py", "requirements.txt", "Dockerfile", "static/chat-boards.js",
         "templates/index.html", "static/chat-arena.js", "static/chat-boards.css"}


def get(path):
    """The token goes only to the fixed API host. Never follow redirects."""
    conn = http.client.HTTPSConnection("api.github.com", timeout=8)
    try:
        conn.request("GET", path, headers={
            "User-Agent": "Orysa-QA", "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("GitHub REST")
        # Large patches need not exhaust the runner's memory.
        data = json.loads(response.read(12 * 1024 * 1024))
        if not isinstance(data, list):
            raise ValueError("Expected an array")
        return data, 'rel="next"' in response.getheader("Link", "")
    finally:
        conn.close()


def issues(pr):
    text = (pr.get("title"), pr.get("body"), (pr.get("head") or {}).get("ref"))
    return sorted({int(n) for value in text if isinstance(value, str)
                   for n in ISSUE.findall(value)})


def area(path):
    p = path.lower()
    if p.startswith(("migrations/", "alembic/", "db/migrations/")) or p.endswith(".sql"):
        return "Міграції"
    if p.startswith(("static/pet", "templates/pet", "pet_", "world_", "static/world")):
        return "Мій світ"
    if p.startswith(("static/models/", "assets3d/", "assets-b64/")) or p.endswith(".glb"):
        return "3D"
    if re.match(r"(?:static/)?chat[-_](?:pool|tower|rally|sky|penalty|boards|arena|live|play|cards|fleet|solo|puzzle|practice|adventures|sketch|table|catapult)", p):
        return "Ігри"
    if p.startswith(("chat", "static/chat", "templates/chat")):
        return "Чат"
    if p.startswith(("tests/", "e2e/", "scripts/", ".github/")):
        return "QA та CI"
    if p.startswith(("static/", "templates/")):
        return "Інтерфейс"
    if p.endswith(".py"):
        return "Сервер"
    return "Інше"


def label(path):
    if path in KNOWN:
        return "`"+path+"`"
    if area(path) == "Міграції":
        return "Міграції"
    for prefix in ("static/", "templates/", ".github/", "tests/", "scripts/"):
        if path.startswith(prefix):
            return "`"+prefix+"*`"
    return area(path)


def overview(repo, workspace="", fetch=get):
    if not re.fullmatch(r"[\w-]{1,100}/[\w-][\w.-]{0,99}", repo, re.ASCII):
        raise ValueError("Invalid repository")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", workspace):
        workspace = ""
    base = "/repos/"+repo+"/pulls"
    calls, deadline = 0, time.monotonic()+50
    pulls, files, complete = {}, defaultdict(set), set()
    more = True

    def request(path):
        nonlocal calls
        if calls >= MAX_CALLS or time.monotonic() >= deadline:
            raise OSError("Budget exhausted")
        calls += 1
        return fetch(path)

    try:
        for page in range(1, 4):
            batch, more = request(f"{base}?state=open&sort=created&direction=asc&per_page={SIZE}&page={page}")
            for pr in batch:
                n = pr["number"]
                if type(n) is not int or not 0 < n < 10**10:
                    raise ValueError("Invalid PR")
                pulls[n] = issues(pr)
            if not more:
                break
        # Cover as many PRs as possible before fetching a second page.
        pending = list(pulls)
        for page in (1, 2):
            again = []
            for n in pending:
                rows, extra = request(f"{base}/{n}/files?per_page={SIZE}&page={page}")
                for row in rows:
                    for path in (row["filename"], row.get("previous_filename")):
                        if isinstance(path, str) and path:
                            files[n].add(path)
                if extra:
                    again.append(n)
                else:
                    complete.add(n)
            pending = again
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
        more = True

    def link(n):
        return f"[#{n}](https://github.com/{repo}/pull/{n})"

    def ticket(n):
        key = f"AND-{n}"
        return f"[{key}](https://linear.app/{workspace}/issue/{key})" if workspace else key

    out = ["## Orysa · Черга QA", "",
           f"Відкритих PR у звіті — {len(pulls)}. Повні списки файлів — {len(complete)}. Запитів — {calls}.", ""]
    if more or len(complete) != len(pulls):
        out.extend(["**Неповний звіт.** Досягнуто ліміту або GitHub не надав усі дані. "
                    "Деякі PR чи перетини можуть бути відсутні. Позначка † означає неповний список файлів.", ""])
    if not pulls:
        return "\n".join(out)

    owners, groups = defaultdict(set), defaultdict(list)
    for n in pulls:
        for path in files[n]:
            owners[path].add(n)
        counts = Counter(area(p) for p in files[n])
        primary = min(counts, key=lambda a: (-counts[a], a), default="Не визначено")
        groups[primary].append(n)
    shared = Counter((label(path), tuple(sorted(nums))) for path, nums in owners.items() if len(nums)>1)
    out.extend(["### Спершу перевірити спільні файли", "",
                "Збіг шляху потребує спільної перевірки. Він не доводить конфлікту злиття.", ""])
    if not shared:
        out.append("У доступних списках збігів немає.")
    else:
        out.extend(["| Файли | Кількість | PR |", "|---|---:|---|"])
        ordered = sorted(shared, key=lambda k: (k[0] != "`app.py`", k[0] != "Міграції", -len(k[1]), k))
        for key, nums in ordered[:40]:
            out.append(f"| {key} | {shared[key, nums]} | "+", ".join(map(link, nums))+" |")
        if len(ordered)>40:
            out.append(f"\nПоказано 40 із {len(ordered)} груп перетинів.")
    for group, nums in sorted(groups.items()):
        out.extend(["", "### "+group, "", "| PR | Linear | Інші сфери |", "|---|---|---|"])
        for n in nums:
            other = sorted({area(p) for p in files[n]}-{group})
            refs = ", ".join(map(ticket, pulls[n][:5])) or "Немає AND"
            if len(pulls[n])>5:
                refs += f" (+{len(pulls[n])-5})"
            mark = "" if n in complete else " †"
            out.append(f"| {link(n)}{mark} | {refs} | {', '.join(other) or '—'} |")
    return "\n".join(out)


if __name__ == "__main__":
    print(overview(os.environ["GITHUB_REPOSITORY"], os.getenv("LINEAR_WORKSPACE", "")))
