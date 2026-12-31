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

## Ключ приложения (один раз, только разработчик)
Впишите свои API_ID и API_HASH в `src/teleyear/app_keys.py` до запуска или сборки.
Пользователь входит по номеру телефона, коду и паролю 2FA.
Это заменяет пункт 2.3 ТЗ.
