#!/usr/bin/env python3
"""Валідація стор-асетів Orysa (№38): ліміти полів, іконки, план кадрів.

Використання: python3 scripts/store_assets.py [--check]
Нічого не публікує; лише перевіряє store/metadata.json і наявні файли.
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMITS = {"name": 30, "subtitle": 30, "short_description": 80,
          "promotional_text": 170, "keywords": 100, "description": 4000}
FORBIDDEN = ("tiktok", "pubg", "instagram", "snapchat", "roblox",
             "fortnite", "№1", "найкращ", "best app")


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:24]
    except OSError:
        return None
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def check() -> list[str]:
    problems: list[str] = []
    meta = json.loads((ROOT / "store" / "metadata.json")
                      .read_text(encoding="utf-8"))
    for locale, fields in meta["locales"].items():
        for field, limit in LIMITS.items():
            value = fields.get(field, "")
            if not value:
                problems.append(f"{locale}.{field}: порожнє")
            elif len(value) > limit:
                problems.append(
                    f"{locale}.{field}: {len(value)} > ліміт {limit}")
            lowered = value.lower()
            for word in FORBIDDEN:
                if word in lowered:
                    problems.append(f"{locale}.{field}: заборонене «{word}»")
        keywords = fields.get("keywords", "")
        if ", " in keywords:
            problems.append(f"{locale}.keywords: пробіли після ком")
    if len(meta.get("screenshot_plan", [])) != 8:
        problems.append("screenshot_plan: має бути 8 кадрів")
    icon = png_size(ROOT / "static" / "icon-512.png")
    if icon != (512, 512):
        problems.append(f"icon-512.png: {icon}, треба (512, 512) для Play")
    icon1024 = ROOT / "store" / "icon-1024.png"
    if icon1024.exists() and png_size(icon1024) != (1024, 1024):
        problems.append(f"icon-1024.png: {png_size(icon1024)}, треба (1024, 1024)")
    for locale in ("uk", "en"):
        shots = sorted(
            (ROOT / "store" / "screenshots" / locale).glob("*.png"))
        if shots:
            if len(shots) != 8:
                problems.append(
                    f"скриншотів {locale}: {len(shots)}, треба 8")
            for shot in shots:
                if png_size(shot) != (1290, 2796):
                    problems.append(f"{locale}/{shot.name}: "
                                    f"{png_size(shot)}, треба (1290, 2796) "
                                    "App Store 6.7\"")
    return problems


def main() -> int:
    problems = check()
    if problems:
        print("Стор-асети: проблеми:")
        for problem in problems:
            print(" -", problem)
        return 1
    print("Стор-асети OK: ліміти полів, ключі, план 8 кадрів, іконки,")
    print("скриншоти 1290×2796 (uk/en) — store/shots.js перегенеровує з UI.")
    print("Перед поданням ще треба: демо-акаунт,")
    print("перевірка кадрів на реальному білді перед публікацією.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
