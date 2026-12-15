#!/usr/bin/env python3
"""Аудит локалізацій Orysa перед вичиткою носіями мови.

Не перекладає і нічого не змінює в коді: знаходить місця, куди носій
має подивитися першими, і готує аркуші вичитки (CSV) по мовах.

Використання:
  python3 scripts/i18n_audit.py                 # короткий підсумок
  python3 scripts/i18n_audit.py --json          # повний звіт JSON
  python3 scripts/i18n_audit.py --csv /tmp/i18n # аркуші вичитки по мовах

Перевірки: відсутні/порожні ключі, значення, ідентичні англійській
(підозра на непереклад), розбіжність емодзі-префіксів і плейсхолдерів,
підозріла довжина відносно англійської, напрямок письма, конфлікти й
неперекладені фрази у словниках phrases_*_en.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import i18n  # noqa: E402
from phrases_desc_en import DESCRIPTIONS_EN  # noqa: E402
from phrases_en import PHRASES_EN  # noqa: E402
from phrases_labels_en import LABELS_EN  # noqa: E402

RTL_CODES = {"ar", "he", "fa", "ur", "ps"}
# Значення, яким законно збігатися з англійською (бренд, короткі слова).
SAME_OK = {"Orysa", "OK", "API", "3D", "AR", "AI", "ШІ"}
_PLACEHOLDER = re.compile(r"\{[^}]+\}|%[sd]|:\w+")
_EMOJI_PREFIX = re.compile(r"^([\U0001F300-\U0001FAFF☀-➿️]+)\s")


def _issues_for(code: str, key: str, value: str, english: str) -> list[str]:
    issues = []
    if not value.strip():
        return ["empty"]
    if code not in ("en", "uk") and value == english \
            and value not in SAME_OK and len(value) > 2:
        issues.append("same_as_english")
    if _PLACEHOLDER.findall(value) != _PLACEHOLDER.findall(english):
        issues.append("placeholder_mismatch")
    en_emoji = _EMOJI_PREFIX.match(english)
    val_emoji = _EMOJI_PREFIX.match(value)
    if bool(en_emoji) != bool(val_emoji):
        issues.append("emoji_prefix_mismatch")
    if english and len(value) > max(40, len(english) * 2.4):
        issues.append("suspiciously_long")
    if english and len(english) > 30 and len(value) < len(english) * 0.3:
        issues.append("suspiciously_short")
    return issues


def audit() -> dict:
    english = i18n.LOCALES["en"][2]
    all_keys = sorted(set().union(
        *(table.keys() for _, _, table in i18n.LOCALES.values())))
    locales = {}
    for code, (name, direction, table) in sorted(i18n.LOCALES.items()):
        rows = {}
        for key in all_keys:
            value = table.get(key, "")
            found = _issues_for(code, key, value, english.get(key, ""))
            if key not in table:
                found = ["missing"]
            if found:
                rows[key] = found
        locales[code] = {
            "name": name, "direction": direction, "keys": len(table),
            "direction_ok": (direction == "rtl") == (code in RTL_CODES),
            "issues": rows,
            "issue_count": sum(len(v) for v in rows.values()),
        }

    phrase_dicts = {"phrases": PHRASES_EN, "labels": LABELS_EN,
                    "descriptions": DESCRIPTIONS_EN}
    conflicts = {}
    names = list(phrase_dicts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for key in set(phrase_dicts[a]) & set(phrase_dicts[b]):
                if phrase_dicts[a][key] != phrase_dicts[b][key]:
                    conflicts[key] = {a: phrase_dicts[a][key],
                                      b: phrase_dicts[b][key]}
    untranslated = {
        name: sorted(k for k, v in table.items() if k.strip() == v.strip())
        for name, table in phrase_dicts.items()}
    return {
        "locale_count": len(i18n.LOCALES),
        "key_count": len(all_keys),
        "locales": locales,
        "phrase_dict_sizes": {n: len(t) for n, t in phrase_dicts.items()},
        "phrase_conflicts": conflicts,
        "phrase_untranslated": untranslated,
        "total_issues": sum(v["issue_count"] for v in locales.values())
        + len(conflicts)
        + sum(len(v) for v in untranslated.values()),
    }


def write_csv(report: dict, out_dir: Path) -> list[Path]:
    """Аркуш вичитки на мову: ключ, англійська, поточний переклад,
    проблеми й порожня колонка для правки носія."""
    out_dir.mkdir(parents=True, exist_ok=True)
    english = i18n.LOCALES["en"][2]
    written = []
    for code, info in report["locales"].items():
        if code == "en":
            continue
        table = i18n.LOCALES[code][2]
        path = out_dir / f"proofread-{code}.csv"
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["key", "english", "current", "issues",
                             "corrected_by_native_speaker", "note"])
            for key in sorted(set(english) | set(table)):
                writer.writerow([
                    key, english.get(key, ""), table.get(key, ""),
                    ";".join(info["issues"].get(key, [])), "", ""])
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--csv", metavar="DIR",
                        help="каталог аркушів вичитки по мовах")
    args = parser.parse_args(argv)
    report = audit()
    if args.csv:
        for path in write_csv(report, Path(args.csv)):
            print(path)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    print(f"Локалей: {report['locale_count']}, ключів: "
          f"{report['key_count']}, проблем усього: {report['total_issues']}")
    for code, info in sorted(report["locales"].items(),
                             key=lambda kv: -kv[1]["issue_count"]):
        flag = "" if info["direction_ok"] else "  ⚠ напрямок письма"
        print(f"  {code:3} {info['name']:<16} ключів {info['keys']:3} "
              f"проблем {info['issue_count']:3}{flag}")
    print("Словники фраз uk→en:", report["phrase_dict_sizes"])
    print("Конфліктів між словниками:", len(report["phrase_conflicts"]))
    print("Неперекладених фраз:",
          {k: len(v) for k, v in report["phrase_untranslated"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
