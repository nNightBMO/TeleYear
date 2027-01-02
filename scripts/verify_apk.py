#!/usr/bin/env python3
"""Проверяет, что в APK попали Python-пакеты и pyjnius для всех заявленных ABI.

Flet/serious_python умеет молча проглотить ошибку pip при установке зависимостей
для одной из архитектур и собрать APK, который падает при запуске с
ModuleNotFoundError. Этот скрипт ловит такую сборку до публикации релиза.
"""
from __future__ import annotations

import argparse
import io
import sys
import zipfile


def check_site_packages(data: bytes, abi: str) -> list[str]:
    problems = []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
    except zipfile.BadZipFile:
        return [f"{abi}: libpythonsitepackages.so не является zip-архивом"]
    markers = ("telethon/__init__.py", "flet/__init__.py", "certifi/cacert.pem")
    for marker in markers:
        if marker not in names:
            problems.append(f"{abi}: в site-packages нет {marker}")
    if not any(
        name.startswith("jnius/jnius.") and name.endswith(".so") for name in names
    ):
        problems.append(f"{abi}: в site-packages нет jnius")
    return problems


def check_apk(path: str, abis: list[str]) -> list[str]:
    problems = []
    try:
        with zipfile.ZipFile(path) as apk:
            names = set(apk.namelist())
            for abi in abis:
                for lib in ("libpythonsitepackages.so", "libpyjni.so"):
                    member = f"lib/{abi}/{lib}"
                    if member not in names:
                        problems.append(f"{abi}: в APK нет {member}")
                site = f"lib/{abi}/libpythonsitepackages.so"
                if site in names:
                    problems.extend(check_site_packages(apk.read(site), abi))
            app_zip = "assets/flutter_assets/app/app.zip"
            if app_zip not in names:
                problems.append(f"в APK нет {app_zip}")
            else:
                try:
                    with zipfile.ZipFile(io.BytesIO(apk.read(app_zip))) as zf:
                        app_names = set(zf.namelist())
                        if "main.py" not in app_names:
                            problems.append("в app.zip нет main.py")
                        keys = "teleyear/app_keys.py"
                        if keys not in app_names:
                            problems.append("в app.zip нет teleyear/app_keys.py")
                        else:
                            text = zf.read(keys).decode("utf-8", "replace")
                            if "API_ID = 0" in text or 'API_HASH = ""' in text:
                                problems.append("в app.zip пустые ключи Telegram")
                except zipfile.BadZipFile:
                    problems.append("app.zip повреждён")
    except FileNotFoundError:
        problems.append(f"файл не найден: {path}")
    except zipfile.BadZipFile:
        problems.append(f"{path}: повреждённый APK")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("apk")
    parser.add_argument("--abis", nargs="+", required=True)
    args = parser.parse_args()
    problems = check_apk(args.apk, args.abis)
    if problems:
        print(f"APK не прошёл проверку: {args.apk}", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print(f"APK проверен: {args.apk} ({', '.join(args.abis)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
