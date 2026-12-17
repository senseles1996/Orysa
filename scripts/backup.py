#!/usr/bin/env python3
"""Резервні копії Orysa: SQLite-база + завантажені фото.

Використання:
  python3 scripts/backup.py backup  [--db social.db] [--uploads uploads]
                                    [--out backups]
  python3 scripts/backup.py restore --archive backups/orysa-....zip
                                    [--db social.db] [--uploads uploads]
                                    [--force]
  python3 scripts/backup.py verify  --archive backups/orysa-....zip

Копія бази робиться через SQLite Backup API — безпечно навіть під час
роботи сервера (WAL). Перед ротацією перевіряємо вміст архіву за
SHA-256 у manifest.json. Команда verify розпаковує на диск тільки базу.
Відновлення перевіряє хеші та цілісність бази й не перезаписує
наявну базу без --force.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_integrity(db_path: Path) -> None:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tables = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'"
        ).fetchone()[0]
    finally:
        conn.close()
    if result != "ok":
        raise SystemExit(f"База пошкоджена: integrity_check = {result}")
    if tables == 0:
        raise SystemExit("У базі немає таблиць — це не база Orysa.")


def cmd_backup(args: argparse.Namespace) -> int:
    db_path = Path(args.db).expanduser()
    if not db_path.exists():
        raise SystemExit(f"Базу не знайдено: {db_path}")
    uploads = Path(args.uploads).expanduser()
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    archive = out_dir / f"orysa-backup-{stamp}.zip"

    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "social.db"
        source = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            target = sqlite3.connect(snapshot)
            try:
                source.backup(target)
            finally:
                target.close()
        finally:
            source.close()
        check_integrity(snapshot)

        files: dict[str, Path] = {"social.db": snapshot}
        if uploads.is_dir():
            # Рекурсивно: quarantine/, *-hls/ та інші підпапки теж дані.
            for item in sorted(uploads.rglob("*")):
                if item.is_file():
                    rel = item.relative_to(uploads).as_posix()
                    files[f"uploads/{rel}"] = item
        manifest = {
            "app": "Orysa",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": {name: {"sha256": sha256(path), "size": path.stat().st_size}
                      for name, path in files.items()},
        }
        # Окрема тека на тому самому диску для атомарного перейменування.
        # При помилці запису (зокрема ENOSPC) звільняємо зайняте місце.
        with tempfile.TemporaryDirectory(dir=out_dir, prefix=".orysa-") as stage:
            partial = Path(stage) / archive.name
            with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("manifest.json",
                            json.dumps(manifest, ensure_ascii=False, indent=2))
                for name, path in files.items():
                    zf.write(path, name)
            # Медіа могли змінитися між обчисленням хешу і записом.
            with zipfile.ZipFile(partial) as zf:
                _verify_files(zf, _read_manifest(zf))
            partial.replace(archive)
    # Ротація: тримаємо останні N копій, інакше том бети заповниться.
    keep = max(1, args.keep)
    old = sorted(out_dir.glob("orysa-backup-*.zip"))[:-keep]
    for stale in old:
        stale.unlink(missing_ok=True)
    print(f"Резервну копію створено: {archive} "
          f"({archive.stat().st_size} байт, файлів: {len(files)})")
    return 0


def _read_manifest(zf: zipfile.ZipFile) -> dict:
    try:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    except (KeyError, ValueError) as exc:
        raise SystemExit("Архів без коректного manifest.json — не копія Orysa.") from exc
    if "social.db" not in manifest.get("files", {}):
        raise SystemExit("В архіві немає social.db — не повна копія Orysa.")
    return manifest


def _verify_files(zf: zipfile.ZipFile, manifest: dict) -> None:
    """Перевірити вміст без другої копії каталогу завантажень на диску."""
    for name, meta in manifest["files"].items():
        with zf.open(name) as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != meta["sha256"]:
                raise SystemExit(f"Хеш не збігається: {name}")


def cmd_verify(args: argparse.Namespace) -> int:
    archive = Path(args.archive).expanduser()
    with zipfile.ZipFile(archive) as zf:
        manifest = _read_manifest(zf)
        bad = zf.testzip()
        if bad:
            raise SystemExit(f"Пошкоджений запис в архіві: {bad}")
        _verify_files(zf, manifest)
        with tempfile.TemporaryDirectory() as tmp:
            check_integrity(Path(zf.extract("social.db", tmp)))
    print(f"Архів справний: {archive} "
          f"(файлів: {len(manifest['files'])}, "
          f"створено: {manifest.get('created_at')})")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    archive = Path(args.archive).expanduser()
    db_path = Path(args.db).expanduser()
    uploads = Path(args.uploads).expanduser()
    if db_path.exists() and not args.force:
        raise SystemExit(
            f"{db_path} вже існує. Додайте --force, щоб перезаписати "
            "(спочатку зробіть свіжу копію!).")
    with zipfile.ZipFile(archive) as zf:
        manifest = _read_manifest(zf)
        with tempfile.TemporaryDirectory() as tmp:
            staged: dict[str, Path] = {}
            for name, meta in manifest["files"].items():
                if name != "social.db" and not name.startswith("uploads/"):
                    raise SystemExit(f"Несподіваний файл в архіві: {name}")
                if ".." in Path(name).parts:
                    raise SystemExit(f"Небезпечний шлях в архіві: {name}")
                extracted = Path(zf.extract(name, tmp))
                if sha256(extracted) != meta["sha256"]:
                    raise SystemExit(f"Хеш не збігається: {name}")
                staged[name] = extracted
            check_integrity(staged["social.db"])
            db_path.parent.mkdir(parents=True, exist_ok=True)
            if db_path.exists():
                # Страхувальна копія перед перезаписом (--force).
                stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
                safety = db_path.with_name(
                    f"{db_path.name}.pre-restore-{stamp}")
                shutil.copyfile(db_path, safety)
                print(f"Попередню базу збережено: {safety}")
            shutil.copyfile(staged["social.db"], db_path)
            # Прибираємо WAL/SHM від старої бази, щоб не змішати стани.
            for suffix in ("-wal", "-shm"):
                sidecar = db_path.with_name(db_path.name + suffix)
                if sidecar.exists():
                    sidecar.unlink()
            restored_uploads = 0
            for name, path in staged.items():
                if name.startswith("uploads/"):
                    # Зберігаємо підпапки (quarantine/, *-hls/).
                    target = uploads / Path(name).relative_to("uploads")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, target)
                    restored_uploads += 1
    print(f"Відновлено: {db_path} (+ фото: {restored_uploads})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_backup = sub.add_parser("backup", help="створити резервну копію")
    p_backup.add_argument("--db", default=os.environ.get(
        "DATABASE_PATH", str(ROOT / "social.db")))
    p_backup.add_argument("--uploads", default=os.environ.get(
        "UPLOAD_DIR", str(ROOT / "uploads")))
    p_backup.add_argument("--out", default=os.environ.get(
        "BACKUP_DIR", str(ROOT / "backups")))
    p_backup.add_argument("--keep", type=int,
                          default=int(os.environ.get("BACKUP_KEEP", "14")),
                          help="скільки останніх копій тримати")
    p_backup.set_defaults(func=cmd_backup)

    p_verify = sub.add_parser("verify", help="перевірити архів копії")
    p_verify.add_argument("--archive", required=True)
    p_verify.set_defaults(func=cmd_verify)

    p_restore = sub.add_parser("restore", help="відновити з копії")
    p_restore.add_argument("--archive", required=True)
    p_restore.add_argument("--db", default=os.environ.get(
        "DATABASE_PATH", str(ROOT / "social.db")))
    p_restore.add_argument("--uploads", default=os.environ.get(
        "UPLOAD_DIR", str(ROOT / "uploads")))
    p_restore.add_argument("--force", action="store_true",
                           help="перезаписати наявну базу")
    p_restore.set_defaults(func=cmd_restore)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
