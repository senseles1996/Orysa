#!/usr/bin/env python3
"""Валідація стор-асетів Orysa (№38): ліміти полів, іконки, план кадрів.

Використання: python3 scripts/store_assets.py [--check | --submission]
Нічого не публікує; лише перевіряє store/metadata.json і наявні файли.
"""

from __future__ import annotations

import argparse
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


def check(*, submission: bool = False) -> list[str]:
    problems: list[str] = []
    meta = json.loads((ROOT / "store" / "metadata.json")
                      .read_text(encoding="utf-8"))
    for locale in ("uk", "en"):
        if locale not in meta["locales"]:
            problems.append(f"{locale}: немає метаданих")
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
    for name, size in (("icon-1024.png", (1024, 1024)),
                       ("feature-graphic-1024x500.png", (1024, 500))):
        image = ROOT / "store" / name
        if submission or image.exists():
            actual = png_size(image)
            if actual != size:
                problems.append(f"{name}: {actual}, треба {size}")
    plan = meta.get("screenshot_plan", [])
    expected = {f"{entry['n']:02d}-{entry['screen']}.png" for entry in plan}
    if len(expected) != len(plan):
        problems.append("screenshot_plan: повторюються назви файлів")
    for locale in ("uk", "en"):
        shots = sorted((ROOT / "store" / "screenshots" / locale).glob("*.png"))
        if not shots and not submission:
            continue
        names = {shot.name for shot in shots}
        for name in sorted(expected - names):
            problems.append(f"{locale}/{name}: немає кадру")
        for name in sorted(names - expected):
            problems.append(f"{locale}/{name}: кадр поза планом")
        for shot in shots:
            if png_size(shot) != (1290, 2796):
                problems.append(f"{locale}/{shot.name}: треба 1290×2796")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Метадані та наявні файли")
    mode.add_argument("--submission", action="store_true", help="Вимагати всі 16 кадрів, іконки та банер")
    args = parser.parse_args()
    problems = check(submission=args.submission)
    if problems:
        print("Стор-асети: проблеми:")
        for problem in problems:
            print(" -", problem)
        return 1
    if args.submission:
        print("Перевірено назви й розміри 16 кадрів, іконок та банера.")
        print("До подання потрібні демоакаунт і перевірка на реальній збірці.")
    else:
        print("Перевірено метадані й наявні файли. Для повного комплекту запустіть --submission.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
