#!/usr/bin/env python3
"""Исправляет передачу списка ABI из Flet CLI в `serious_python package`.

Flet 0.28.3 передаёт архитектуры как `--arch arm64-v8a armeabi-v7a x86_64`,
а Dart-парсер serious_python принимает только одно значение после `--arch`
(несколько значений можно передать через запятую). В итоге site-packages
устанавливались только для первой архитектуры, а остальные APK падали при
запуске с ModuleNotFoundError.

Скрипт точечно меняет вызов в установленном `flet_cli.commands.build`:
`["--arch"] + list` -> `["--arch", ",".join(list)]`.
"""
from __future__ import annotations

import sys
from pathlib import Path


OLD = '["--arch"] + self.template_data["options"]["target_arch"]'
NEW = '["--arch", ",".join(self.template_data["options"]["target_arch"])]'


def patch_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if NEW in text:
        return False
    if OLD not in text:
        raise RuntimeError(
            f"Не найден ожидаемый вызов сборки --arch в {path}; "
            "проверьте совместимость scripts/patch_flet_arch.py с версией flet-cli"
        )
    path.write_text(text.replace(OLD, NEW), encoding="utf-8")
    return True


def main() -> int:
    try:
        import flet_cli.commands.build as build
    except ImportError as exc:
        print(f"flet-cli не установлен: {exc}", file=sys.stderr)
        return 1
    path = Path(build.__file__)
    try:
        changed = patch_file(path)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        f"Flet CLI исправлен: {path}" if changed else f"Flet CLI уже исправлен: {path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
