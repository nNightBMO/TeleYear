# TeleYear (ядро, версия для разработки)

    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -e ".[dev]"
    pytest
    python src/main.py

Сборка: `flet build windows` (также `macos`, `linux`, `apk`) на подходящей ОС.
Шаблон положить в `src/assets/Year-Review.html`; без него сохраняется report.json.
Сессию и ключи никому не передавайте.

Не сделано: checkpoint, проверка контраста, «Поделиться» на Android,
«Открыть папку», полный набор тестов, структура модулей из раздела 5,
проверка сборок на устройствах.
