# TeleYear — техническая спецификация Python-приложения

**Версия:** 1.3 (implementation-ready; решения пользователя зафиксированы)  
**Статус:** основное ТЗ для Claude / AI-разработчика.  
**Назначение:** реализация кроссплатформенного приложения TeleYear, которое авторизуется в Telegram-аккаунте пользователя через Telethon, локально собирает статистику за выбранный год и генерирует автономный HTML-отчёт `Year-Review.html`.

> **Инструкция разработчику:** это нормативное техническое задание, а не список вариантов. Следуй выбранной архитектуре и решениям ниже. Не задавай пользователю повторно вопросы, на которые здесь уже дан ответ. Если конкретная техническая деталь зависит от версии Flet/Telethon, проверь документацию установленной зафиксированной версии и реализуй совместимый вариант, не меняя публичный контракт приложения.

## 1. Цель и границы продукта

Создать приложение **TeleYear** для людей, которые не умеют программировать и не должны устанавливать Python или запускать команды в терминале. Приложение получает доступ к собственному Telegram-аккаунту пользователя через официальный пользовательский MTProto API посредством Telethon. Оно само читает доступную аккаунту историю сообщений, рассчитывает метрики и подставляет готовые данные в HTML-шаблон `Year-Review.html`.

Приложение выполняет только локальную аналитику. Оно не является Telegram-клиентом и не должно отправлять сообщения, вступать/выходить из чатов, менять настройки аккаунта, ставить реакции, читать/помечать сообщения или выполнять действия от имени пользователя, кроме авторизации и чтения доступной истории.

Результат — один автономный файл `Year-Review.html`, который пользователь может открыть в обычном браузере без Python, сервера или подключения к Telegram. Сам HTML-шаблон создаёт другой AI-разработчик. Задача этого проекта — реализовать Python-приложение, интерфейс, сбор данных, аналитику, тему, валидацию JSON и безопасную вставку данных в уже готовый HTML-шаблон.

## 2. Зафиксированные решения пользователя — не менять

Эти решения имеют приоритет над любыми предположениями в старых черновиках.

### 2.1. Что входит в общую статистику

**Общая статистика строится только по обычным личным диалогам с людьми один на один.** В `overview`, `activity`, `people`, `media`, `language` и `records` включать только сообщения из таких личных диалогов.

Из общей статистики исключить:
- все сообщения групп и супергрупп;
- все сообщения каналов;
- личные диалоги с ботами;
- «Избранное» / Saved Messages / сообщения самому себе;
- секретные чаты и прочие типы диалогов, историю которых обычный Telethon API не предоставляет в используемом виде.

**Группы не теряются:** для них есть самостоятельный блок `groups` в отчёте. Его метрики нельзя прибавлять к общим числам сообщений, календарю активности, топу личных собеседников или личным рекордам.

**Каналы в версии 1 не анализировать вообще.** Не считать сообщения каналов и не создавать для них отдельный раздел. Broadcast channels исключать на этапе классификации диалогов до обхода истории.

### 2.2. Боты и «Избранное»

Личные чаты с ботами и Saved Messages полностью исключаются из сбора и из всех разделов отчёта. Не включать их ни в общую статистику, ни в отдельный блок групп. Боты, которые являются участниками групп, не меняют правило: счётчик `groups.top_groups[].total_messages` отражает общий трафик группы и может включать сообщения участников-ботов; `user_messages` отражает только исходящие сообщения текущего пользователя.

### 2.3. `api_id` и `api_hash`

**Оба значения вводит сам пользователь в интерфейсе TeleYear.** Не вшивать ключи разработчика в приложение, не получать их с сервера и не просить пользователя присылать их в переписку с разработчиком/AI.

В интерфейсе должны быть два поля: `API ID` и `API Hash`, краткая инструкция о получении собственных значений на `https://my.telegram.org/apps`, кнопка проверки/сохранения и возможность изменить или удалить сохранённые значения. После первого сохранения приложение использует их повторно и не требует вводить их при каждом запуске.

### 2.4. HTML-шаблон разрабатывается отдельно

Файл `Year-Review.html` создаёт другой AI-разработчик по отдельному заданию на дизайн и frontend. Python-разработчик **не должен придумывать дизайн, заменять HTML другим шаблоном или реализовывать лендинг средствами Flet**.

Python-приложение обязано:
1. ожидать шаблон в `assets/Year-Review.html` относительно app root;
2. ожидать ровно один маркер `__YEAR_REVIEW_DATA_JSON__`;
3. формировать JSON по разделу 13 этого документа;
4. валидировать JSON по встроенной схеме;
5. безопасно заменить маркер JSON-данными;
6. сохранить результат как `Year-Review.html` в пользовательскую папку экспорта.

Если шаблон отсутствует или контракт не совпадает, показать понятную ошибку. Не создавать молча упрощённую страницу-заглушку.

### 2.5. Платформы

Целевые платформы: Windows 10/11 x64, macOS, Linux x86_64 (включая Arch Linux) и Android. iOS не входит в проект. Одна Python-кодовая база и единая логика аналитики; для платформ формируются отдельные нативные сборки. Нельзя обещать один исполняемый бинарник сразу для всех ОС.

## 3. Технологический стек и фиксированные технические решения

| Область | Выбор |
|---|---|
| Основной язык | Python 3.12 |
| GUI | Flet |
| Telegram API | Telethon, обычный пользовательский аккаунт, не Bot API |
| Асинхронность | `asyncio`; Telethon и Flet работают без блокировки UI |
| Сериализация | стандартный `json` |
| Валидация контракта | `jsonschema`, Draft 2020-12 |
| Пути приложения | `platformdirs` + отдельный платформенный адаптер |
| Локальные настройки | JSON в приватной директории приложения; секреты не логировать |
| Генерация отчёта | заполнение маркера в заранее подготовленном HTML-файле |
| Сборка | Flet CLI `flet build`, отдельная сборка для каждого target |
| Тесты | `pytest`, `pytest-asyncio` |
| Качество кода | `ruff`; типизация критических интерфейсов |

Python-ядро не должно импортировать Flet. UI вызывает публичные сервисы ядра. Flet не должен напрямую обращаться к Telethon entity/message из экранов.

**Не использовать PyInstaller как основной pipeline**: он не решает Android. Для desktop и Android применять Flet build pipeline. Не использовать `multiprocessing`; долгие сетевые операции выполнять асинхронно. Блокирующие файловые операции при необходимости переносить в `asyncio.to_thread`.

**Android — целевая платформа с обязательным feasibility gate.** Не считать Android готовым только потому, что APK собрался. Перед выпуском обязательно пройти сценарий авторизации, сохранения сессии, чтения сообщений и экспорта HTML на физическом Android-устройстве. Не делать `cryptg` обязательной зависимостью; сначала проверять Telethon без необязательного нативного ускорителя.

## 4. Пользовательский сценарий

1. Пользователь скачивает сборку для своей ОС и запускает её обычным способом.
2. На первом экране вводит собственные `API ID` и `API Hash`, полученные на `my.telegram.org/apps`. Может включить локальное сохранение этих значений.
3. Нажимает «Подключить Telegram».
4. Вводит номер телефона с международным кодом.
5. Вводит код входа, отправленный Telegram.
6. Если включён облачный пароль 2FA, вводит его в отдельном скрытом поле. Пароль не сохранять.
7. После авторизации приложение сохраняет локальную Telethon-сессию и показывает подтверждение подключения. Не отображать номер телефона в HTML.
8. Пользователь выбирает год, часовой пояс, настройки анонимизации и тему.
9. Пользователь нажимает «Собрать итоги».
10. Приложение последовательно обрабатывает личные диалоги с людьми и группы раздельно. Каналы, боты и Saved Messages пропускаются.
11. На экране отображаются этап, число обработанных диалогов, число найденных сообщений и предупреждения о неполной истории/FloodWait. Не показывать выдуманный процент, если общее количество сообщений заранее неизвестно.
12. После сбора рассчитывается статистика, формируется JSON, выполняется валидация и генерируется HTML.
13. Приложение показывает сводку и путь сохранения. На desktop доступны действия «Открыть отчёт» и «Открыть папку»; на Android — «Экспортировать» и «Поделиться».
14. При следующем запуске приложение использует действующую сессию. Повторная авторизация нужна только после отзыва/повреждения сессии или явного выхода пользователя.

## 5. Структура исходного проекта

Использовать модульную структуру ниже. Не создавать один гигантский Python-файл. Не менять публичные имена модулей без необходимости.

```text
TeleYear/
├── pyproject.toml
├── README.md
├── src/
│   ├── main.py
│   ├── assets/
│   │   └── Year-Review.html          # HTML от отдельного frontend-разработчика
│   └── teleyear/
│       ├── __init__.py
│       ├── app.py                    # запуск Flet и сборка зависимостей
│       ├── config.py                 # модели и загрузка конфигурации
│       ├── models.py                 # dataclasses / enums общего ядра
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── app_shell.py
│       │   ├── state.py
│       │   ├── components.py
│       │   └── screens/
│       │       ├── welcome.py
│       │       ├── credentials.py
│       │       ├── telegram_login.py
│       │       ├── report_settings.py
│       │       ├── collection.py
│       │       └── result.py
│       ├── core/
│       │   ├── telegram/
│       │   │   ├── client_factory.py
│       │   │   ├── auth_service.py
│       │   │   ├── dialog_classifier.py
│       │   │   └── collector.py
│       │   ├── analytics/
│       │   │   ├── aggregator.py
│       │   │   ├── activity.py
│       │   │   ├── people.py
│       │   │   ├── groups.py
│       │   │   ├── media.py
│       │   │   ├── emoji.py
│       │   │   └── records.py
│       │   ├── themes/
│       │   │   ├── palette.py
│       │   │   └── generator.py
│       │   └── report/
│       │       ├── schema.py
│       │       ├── data_builder.py
│       │       └── html_generator.py
│       ├── platform/
│       │   ├── paths.py
│       │   ├── credentials_store.py
│       │   ├── file_export.py
│       │   ├── lifecycle.py
│       │   └── opener.py
│       └── infrastructure/
│           ├── logging.py
│           └── checkpoint.py
├── tests/
│   ├── fixtures/
│   │   ├── messages_private.json
│   │   ├── messages_groups.json
│   │   └── expected_report_minimal.json
│   ├── test_dialog_classifier.py
│   ├── test_collector_scope.py
│   ├── test_analytics.py
│   ├── test_groups.py
│   ├── test_themes.py
│   ├── test_report_contract.py
│   ├── test_html_generator.py
│   └── test_platform_paths.py
└── .github/workflows/
    └── build.yml
```

### 5.1 Ответственность модулей

| Модуль | Обязанности | Запрещённая ответственность |
|---|---|---|
| `main.py` | Flet entrypoint | сбор Telegram-истории |
| `app.py` | создать сервисы, связать UI и ядро | считать метрики |
| `ui/*` | формы, кнопки, прогресс, сообщения об ошибках | обращаться к Telethon напрямую |
| `client_factory.py` | создать/закрыть TelegramClient | анализировать сообщения |
| `auth_service.py` | API credentials, вход по номеру/коду/2FA, logout | формировать HTML |
| `dialog_classifier.py` | определить тип и eligibility каждого диалога | считать сообщения |
| `collector.py` | читать только разрешённые категории диалогов, выдавать нормализованные события и прогресс | формировать визуальный отчёт |
| `analytics/*` | агрегировать нормализованные события в метрики | импортировать Flet/Telethon |
| `themes/*` | построить итоговую палитру | читать Telegram API |
| `report/schema.py` | хранить JSON Schema и валидатор | иметь логику UI |
| `data_builder.py` | собрать объект JSON по контракту | читать Telegram API напрямую |
| `html_generator.py` | проверить шаблон, сериализовать JSON, заменить marker и сохранить файл | придумывать/генерировать дизайн HTML |
| `platform/*` | платформенные пути, экспорт, открытие файлов | считать аналитику |
| `checkpoint.py` | сохранить безопасное состояние сбора | хранить текст переписок/секреты |

## 6. Обязательные модели и интерфейсы между модулями

Определить dataclasses/enums в `models.py`. Имена можно дополнить, но смысл и обязательные поля должны быть сохранены.

```python
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

class DialogKind(StrEnum):
    PRIVATE_HUMAN = "private_human"
    GROUP = "group"
    BOT = "bot"
    SAVED_MESSAGES = "saved_messages"
    CHANNEL = "channel"
    SECRET = "secret"
    UNKNOWN = "unknown"

@dataclass
class DialogDescriptor:
    peer_id: str
    title: str
    kind: DialogKind
    entity: Any                 # объект Telethon; использовать только в telegram layer

@dataclass
class MessageRecord:
    peer_id: str
    message_id: int
    sender_id: str | None
    date_utc: datetime
    outgoing: bool
    text: str | None
    media_type: str | None
    media_duration_seconds: int | None
    media_size_bytes: int | None
    is_service: bool
    is_forwarded: bool
    reply_to_message_id: int | None

@dataclass
class ScanProgress:
    phase: str
    dialogs_completed: int
    dialogs_total: int | None
    messages_processed: int
    current_dialog_label: str | None
    can_cancel: bool = True

@dataclass
class CollectionCoverage:
    private_status: str
    groups_status: str
    private_dialogs_scanned: int = 0
    private_dialogs_failed: int = 0
    group_dialogs_scanned: int = 0
    group_dialogs_failed: int = 0
    private_messages_in_year: int = 0
    group_messages_in_year: int = 0
    warnings: list[str] = field(default_factory=list)
```

### 6.1 Публичные сервисные интерфейсы

Реализовать сервисы с эквивалентными сигнатурами. Не привязывать UI к внутренним функциям Telethon.

```python
class AuthService:
    async def save_api_credentials(self, api_id: int, api_hash: str) -> None: ...
    async def connect(self) -> None: ...
    async def request_login_code(self, phone: str) -> None: ...
    async def submit_login_code(self, code: str) -> str: ...
    async def submit_2fa_password(self, password: str) -> None: ...
    async def get_authorized_user_label(self) -> str: ...
    async def logout_and_delete_session(self) -> None: ...
    async def disconnect(self) -> None: ...

class TelegramCollector:
    async def collect(
        self, year: int, timezone_name: str,
        on_progress, cancel_event
    ) -> "CollectionResult": ...

class AnalyticsEngine:
    def build_report_data(self, collection: "CollectionResult", options: "ReportOptions") -> dict: ...

class ThemeEngine:
    def build_theme(self, mode: str, palette_id: str, custom_primary: str | None,
                    theme_metrics: dict) -> dict: ...

class HtmlReportGenerator:
    def generate(self, data: dict, output_path: str) -> str: ...
```

UI вызывает `await AuthService...` и `await TelegramCollector.collect(...)` из асинхронных обработчиков Flet. Сбор должен передавать прогресс через callback/async iterator. Кнопка отмены выставляет `asyncio.Event`; collector проверяет его между диалогами и периодически во время чтения истории. После отмены клиент корректно закрывается, завершённые агрегаты не теряются.

## 7. GUI: точный состав экранов

Интерфейс на русском языке, адаптивный. Desktop использует центральную колонку/панели, Android — вертикальную компоновку. Все основные действия доступны без терминала.

### Экран 1. Старт

- название `TeleYear`;
- подзаголовок «Твой год в Telegram»;
- короткое объяснение: чтение доступной истории и расчёт статистики происходят локально;
- кнопка «Начать»;
- если настройки и сессия уже сохранены, показать «Продолжить».

### Экран 2. API credentials

Поля:
- `API ID` — числовой ввод;
- `API Hash` — скрываемый текстовый ввод;
- checkbox «Сохранить на этом устройстве» (включён по умолчанию; значения хранятся только локально);
- ссылка «Где получить API ID и API Hash?» на `https://my.telegram.org/apps`;
- кнопка «Сохранить и продолжить».

Валидация: `api_id` — положительное целое число; `api_hash` — ровно 32 шестнадцатеричных символа после trim. В сообщениях об ошибках не повторять значение API Hash. Не логировать его. Кнопка «Изменить API credentials» доступна в настройках. Кнопка «Удалить сохранённые API credentials» очищает локальную запись.

### Экран 3. Авторизация Telegram

- поле телефона с международным кодом;
- кнопка «Отправить код»;
- поле кода подтверждения;
- поле пароля 2FA появляется только после `SessionPasswordNeededError`;
- кнопки «Подтвердить», «Назад»;
- статусы соединения;
- не сохранять 2FA-пароль и код авторизации.

### Экран 4. Настройки отчёта

- год: список доступных календарных лет, по умолчанию предыдущий полностью завершённый год; если текущий год выбран вручную — разрешить его, но показать, что данные неполные;
- часовой пояс: автоматически определённый IANA timezone, пользователь может изменить;
- «Скрыть имена контактов и групп» — включено по умолчанию;
- «Включить анализ частых слов» — выключено по умолчанию; MVP может оставить эту функцию выключенной, если безопасная реализация не готова;
- тема: `Автоматически`, `Midnight`, `Ocean`, `Sunset`, `Forest`, `Mono`, `Light`, `Своя`;
- для `Своя` — color picker основного цвета;
- кнопка «Собрать итоги».

### Экран 5. Сбор статистики

Показывать отдельно этапы:
1. подготовка Telegram-соединения;
2. поиск доступных диалогов;
3. сбор личных диалогов с людьми;
4. сбор групп для отдельного блока;
5. расчёт статистики;
6. генерация и проверка HTML.

Отображать `dialogs_completed / dialogs_total`, если total известен, а также счётчик обработанных сообщений. Для приватности текущий чат можно показывать локально в UI, но не сохранять его название в логах. Не включать в список прогресса каналы, ботов и Saved Messages.

### Экран 6. Результат

Показывать:
- «Отчёт готов»;
- число личных сообщений, вошедших в общую статистику;
- количество активных личных диалогов;
- количество групп, попавших в отдельный раздел;
- статус полноты: полный/частичный;
- путь сохранения;
- кнопку «Открыть Year-Review.html»;
- desktop: «Открыть папку»;
- Android: «Экспортировать» / «Поделиться»;
- «Создать ещё один отчёт»;
- «Выйти из Telegram и удалить сессию» в настройках.

## 8. API ID / API Hash, авторизация и локальная сессия

### 8.1. Источник API credentials — ввод пользователя

Не использовать общие credentials разработчика. Пользователь сам создаёт Telegram application на `https://my.telegram.org/apps` и вводит `api_id` и `api_hash` в приложение. Приложение проверяет формат, затем создаёт Telethon `TelegramClient`.

Сохранение:
- хранить `api_id` и `api_hash` в `config.json` в приватной директории TeleYear только при включённом «Сохранить на этом устройстве»;
- на POSIX выставить разрешения файла `0600` и каталога `0700`, где поддерживается;
- на Windows использовать пользовательскую app-data директорию с ACL текущего пользователя;
- на Android хранить только в приватной директории приложения;
- не включать credentials в HTML, JSON отчёта, логи, crash dump или архивы;
- не отправлять credentials на сервер;
- при отключённом сохранении держать их только в памяти до закрытия приложения.

`api_hash` — не Telegram session и не пароль аккаунта, но это чувствительная конфигурация приложения. Не путать её с кодом входа и 2FA.

### 8.2. Авторизация

Создавать `TelegramClient(session_path, api_id, api_hash)` с асинхронным режимом. Последовательность:
1. `connect()`;
2. проверить `is_user_authorized()`;
3. если сессия авторизована — перейти к экрану выбора отчёта;
4. иначе запросить телефон;
5. `send_code_request(phone)`;
6. `sign_in(phone=..., code=..., phone_code_hash=...)`;
7. при `SessionPasswordNeededError` показать поле 2FA и вызвать `sign_in(password=...)`;
8. получить `get_me()` и сохранить безопасную метку пользователя только в локальном UI состоянии.

Хранить `phone_code_hash` только в памяти на время входа. Не сохранять код подтверждения и пароль 2FA. После успешного входа не выводить секреты в лог.

### 8.3. Сессионный файл

Сессия хранится в постоянной пользовательской директории приложения, отдельно от бинарника и HTML. Использовать обычную локальную SQLite session Telethon. Не использовать `StringSession` в JSON/HTML/конфиге.

Пути:
- Windows: app data пользователя, например `%LOCALAPPDATA%/TeleYear/`;
- macOS: `~/Library/Application Support/TeleYear/`;
- Linux/Arch: `$XDG_DATA_HOME/TeleYear/`, иначе `~/.local/share/TeleYear/`;
- Android: private app-specific storage.

Реализовать это в `platform/paths.py` через `platformdirs` на desktop и подтверждённый Flet/platform storage provider на Android. Нельзя хранить `.session` в `assets/`, рядом с exe/app, в каталоге сборки или во временной папке `onefile`.

Session-файл является секретом, фактически позволяющим повторно подключиться к аккаунту. Не экспортировать и не передавать его. Добавить кнопку полного logout: `client.log_out()` при доступности, disconnect, удаление session file и локальных checkpoints. 2FA-пароль не хранить. Объяснить пользователю, что session-файл нельзя передавать третьим лицам.

### 8.4. Ошибки Telethon

Отдельно обрабатывать:
- `PhoneNumberInvalidError`;
- `PhoneCodeInvalidError`;
- `PhoneCodeExpiredError`;
- `SessionPasswordNeededError`;
- `PasswordHashInvalidError`;
- `AuthKeyUnregisteredError`;
- `FloodWaitError`;
- сетевые таймауты и отключения.

При FloodWait не обходить лимиты и не выполнять повторные запросы раньше указанного времени. Показать пользователю длительность ожидания; разрешить отменить сбор. Не делать бесконечные retry.

## 9. Классификация диалогов и строгие правила включения

Классификация выполняется один раз в `dialog_classifier.py` до чтения истории. Сырые Telethon objects не передавать в analytics слой.

| Telethon-сущность / смысл | `DialogKind` | Сбор истории | Входит в `overview` | В отчёте |
|---|---|---:|---:|---|
| Личный User, `bot=False`, не self | `PRIVATE_HUMAN` | Да | Да | Общая статистика и People |
| Личный User с `bot=True` | `BOT` | Нет | Нет | Нет |
| Saved Messages / self dialog | `SAVED_MESSAGES` | Нет | Нет | Нет |
| Обычная группа Chat | `GROUP` | Да | Нет | Отдельный Groups блок |
| Супергруппа / megagroup | `GROUP` | Да | Нет | Отдельный Groups блок |
| Broadcast channel (`broadcast=True`) | `CHANNEL` | Нет | Нет | Нет |
| Secret chat | `SECRET` | Нет | Нет | Нет |
| неизвестный тип | `UNKNOWN` | Нет | Нет | Нет; добавить предупреждение |

Правила определения:
- текущий пользователь определяется через `get_me()`;
- Saved Messages определять как self dialog (Telethon self peer / entity с self-флагом / user id текущего пользователя с подтверждением self), а не по отображаемой строке «Избранное»;
- личный User с `bot=True` исключать до сбора;
- `Chat` считать группой;
- `Channel` считать группой только если `megagroup=True` и это не broadcast channel;
- `Channel` с `broadcast=True` исключать как канал;
- если тип не определён однозначно, пропустить, а не включать в личную статистику.

**Критически важно:** аналитика общей статистики принимает только `MessageRecord` из `PRIVATE_HUMAN`. Аналитика групп принимает только `MessageRecord` из `GROUP`. Не делать единый счётчик сообщений с последующим вычитанием групп/ботов — это источник ошибок.

## 10. Алгоритм сбора данных

### 10.1. Границы года и timezone

Telegram timestamps приходят в UTC. Сначала определить IANA timezone пользователя (например, `Asia/Samarkand`) и построить локальные границы:
- start = `YYYY-01-01 00:00:00` в выбранной timezone;
- end = `YYYY+1-01-01 00:00:00` в выбранной timezone.

Преобразовать start/end в UTC для сравнения с `message.date`. Границы: start включительно, end исключительно. После фильтрации преобразовывать дату сообщения в локальную timezone для дневных/часовых агрегатов. Учитывать високосный год.

### 10.2. Порядок обхода

1. Получить `me = await client.get_me()`.
2. Получить доступные диалоги через `client.iter_dialogs()`.
3. Классифицировать каждый диалог.
4. Создать два списка: `private_human_dialogs` и `group_dialogs`. Не добавлять в списки ботов, Saved Messages, каналы, секретные и неизвестные типы.
5. Сначала обработать личные диалоги, затем группы. Это позволяет получить приватную общую статистику даже при сбое группового обхода.
6. Для каждого разрешённого диалога читать историю через `client.iter_messages(...)` с фильтром по годовому диапазону. Использовать streaming iterator; не загружать все сообщения аккаунта в память.
7. Для каждого сообщения проверить год, наличие `id`, исключить service action (`message.action is not None`) из счётчиков обычных сообщений, нормализовать тип медиа и нужные поля.
8. Дедупликация внутри одного прохода — по `(peer_id, message_id)` при необходимости; не объединять сообщения разных чатов по одному message id.
9. Передавать нормализованное событие в правильный агрегатор: private или group.
10. После каждого обработанного диалога записывать checkpoint без текстов сообщений и секретов.
11. Ошибка в одном диалоге увеличивает `*_dialogs_failed`, добавляет обезличенное предупреждение и не прерывает весь сбор, если ошибка не означает потерю авторизации/сети для всего клиента.
12. После завершения сформировать coverage statuses.

Не использовать «число участников группы» или глобальный participant scrape — для MVP это не требуется. Не скачивать сами фото, видео, документы, аудио и стикеры; использовать метаданные Telegram message/media. Не пытаться получить историю удалённых чатов и удалённых сообщений.

### 10.3. Что сохранять в нормализованном событии

Минимальные поля:

```python
{
    "peer_id": "<stable peer id>",
    "chat_kind": "private_human" | "group",
    "message_id": 12345,
    "sender_id": "<id or null>",
    "date_utc": "2026-05-12T10:30:00+00:00",
    "outgoing": True,
    "text": "текст только в памяти процесса или null",
    "media_type": "photo" | "video" | "voice" | "video_note" | "file" | "sticker" | "gif" | null,
    "media_duration_seconds": None,
    "media_size_bytes": None,
    "is_service": False,
    "is_forwarded": False,
    "reply_to_message_id": None
}
```

Это внутренняя структура TeleYear, не формат Telethon. `text` нужен только для подсчёта символов/эмодзи и должен оставаться в памяти. Не писать тексты сообщений в файлы, checkpoints, логи или HTML. Если текстовая аналитика отключена, не хранить `text` дольше обработки соответствующего сообщения.

### 10.4. Раздельные потоки агрегирования

`PrivateAnalyticsAccumulator` принимает только личные диалоги с людьми. `GroupAnalyticsAccumulator` принимает только группы.

У них отдельные счётчики, календарные серии и топы. Не суммировать их перед созданием `overview`.

## 11. Точный состав метрик MVP и формулы

### 11.1. Общая статистика (`overview`) — только личные диалоги с людьми

- `messages_sent`: количество исходящих обычных сообщений пользователя во всех `PRIVATE_HUMAN` чатах выбранного года;
- `messages_received`: количество входящих обычных сообщений в тех же чатах;
- `active_days`: число календарных дат, на которых было хотя бы одно исходящее личное сообщение пользователя;
- `active_private_chats`: число личных человеческих диалогов, в которых в выбранном году было хотя бы одно исходящее или входящее сообщение;
- `unique_private_contacts`: число уникальных человеческих собеседников с активностью за год; не включать ботов и self;
- `total_characters_sent`: суммарная длина текста исходящих личных сообщений пользователя, `len(text)` после нормализации `None` в пустую строку.

`messages_sent + messages_received` — общий объём личной переписки. Сообщения групп, каналов, ботов и Saved Messages не прибавляются. Сервисные события Telegram не считаются обычными сообщениями.

### 11.2. Временная статистика (`activity`) — только личные диалоги с людьми

- `daily`: по одному элементу на каждый день выбранного года, `sent` и `received` из личных диалогов; `covered` отражает полноту личного сканирования;
- `monthly`: 12 элементов, локальная календарная группировка;
- `by_hour`: 24 элемента, `sent` по локальному часу;
- `by_weekday`: 7 элементов ISO weekday (понедельник=1 … воскресенье=7), `sent`;
- `most_active_day`: локальная дата с максимальным `sent`; при равенстве выбирать более раннюю дату;
- `most_active_hour`: час с максимальным `sent`; при равенстве выбирать меньший час;
- `longest_active_streak_days`: максимальная серия календарных дней подряд с хотя бы одним исходящим личным сообщением.

Все массивы фиксированной длины: daily — 365/366, monthly — 12, by_hour — 24, by_weekday — 7. Отсутствие сообщений = 0. Неполное сканирование не маскировать нулями: `covered=false`.

Если хотя бы один личный диалог не удалось обработать, `private_status=partial`, а `covered=false` для всех дат, полнота которых не может быть подтверждена. В MVP допустимо консервативное правило: при любом failed private dialog выставить `covered=false` для всех дней года. Не объявлять такие нули достоверным отсутствием сообщений.

### 11.3. Люди (`people`) — только личные диалоги с людьми

Для каждого диалога считать `sent`, `received`, `total=sent+received`. `top_contacts` — максимум 10 по убыванию `total`, при равенстве сортировать по label.

При включённой анонимизации метки строго `Собеседник 1`, `Собеседник 2`, ... в порядке рейтинга. При выключенной — использовать видимое имя Telegram, но не username, телефон или numeric Telegram ID. Не добавлять аватары и ссылки на профили в JSON.

### 11.4. Группы (`groups`) — самостоятельный блок, не часть общей статистики

Группы включают обычные группы и супергруппы/megagroups. Каналы сюда не входят.

- `active_count`: число групп, в которых пользователь отправил хотя бы одно обычное сообщение в выбранном году;
- `user_messages_total`: сумма исходящих обычных сообщений текущего пользователя во всех группах за год;
- `top_groups`: максимум 10 групп по `user_messages`, по убыванию; при равенстве сортировать по label;
- `top_groups[].user_messages`: сообщения, отправленные пользователем в данной группе;
- `top_groups[].total_messages`: все обычные сообщения, найденные в этой группе за год (от всех участников); значение `null`, если полный групповой проход не завершён или полноту подтвердить нельзя.

Ни один из этих счётчиков не прибавлять к `overview.messages_sent`, `overview.messages_received`, `activity`, `people`, `media`, `language` или `records`. В UI и отчёте визуально отделить блок групп от общей личной статистики.

### 11.5. Медиа (`media`) — исходящие сообщения в личных человеческих диалогах

Считать только отправленные пользователем media messages из `PRIVATE_HUMAN`:
- photos;
- videos;
- voice_messages;
- video_messages (кружочки);
- files/documents;
- stickers;
- gifs/animations;
- `voice_duration_seconds` — сумма duration только когда атрибут надёжен для всех учтённых voice messages; иначе `null`.

Не включать медиа из групп в этот блок. Не скачивать media bytes. Использовать устойчивый приоритет классификации, чтобы одно сообщение не попадало в несколько взаимоисключающих категорий: sticker → GIF/animation → video_note → voice → photo → video → generic file. Если тип определить нельзя, не угадывать; не включать в перечисленные категории.

### 11.6. Эмодзи (`language`) — исходящие личные текстовые сообщения

`top_emojis`: максимум 10 часто использованных emoji из исходящих текстовых сообщений в `PRIVATE_HUMAN`. Использовать библиотеку/Unicode-совместимую сегментацию emoji grapheme clusters; не считать модификаторы кожи/ZWJ-последовательности самостоятельными emoji, если они являются частью одного grapheme. Сортировка по убыванию количества, затем лексикографически.

Текстовый word analysis выключен по умолчанию и не обязателен для MVP. Сырой текст никогда не попадает в JSON.

### 11.7. Рекорды (`records`) — только личные диалоги с людьми

- `longest_message_characters`: максимальная длина одного исходящего личного текстового сообщения;
- `max_sent_messages_in_hour`: максимум исходящих личных сообщений в скользящем 60-минутном окне; считать как sliding window по timestamp, не как фиксированный календарный час;
- `longest_conversation_session_messages`: `null` в MVP. Не реализовывать session segmentation без отдельного алгоритма и тестов.

Групповые сообщения, каналы, боты и Saved Messages не участвуют в этих рекордах.

## 12. Цветовая тема и автоматическая палитра

Режим по умолчанию — `auto`. Пользователь может выбрать готовую палитру или свой основной цвет. Python формирует окончательные HEX-цвета; HTML только применяет переданные значения и не пересчитывает палитру.

### 12.1. Метрики для автоматической палитры

Считать признаки на основе собранной статистики:
- `night_share`: доля исходящих сообщений из личных чатов с 00:00 до 05:59;
- `media_share`: доля исходящих медиа-сообщений среди исходящих сообщений в личных чатах;
- `group_share`: число исходящих сообщений пользователя в группах / (исходящие личные + исходящие групповые сообщения). Этот показатель используется только для цвета и **не** меняет общие статистические числа;
- `weekend_share`: доля исходящих личных сообщений в субботу и воскресенье;
- `activity_density`: `active_days / days_in_year` для личной активности.

Каждый показатель привести к `0..1`. При нулевом знаменателе использовать 0. Значения округлять только на финальном этапе преобразования цвета.

### 12.2. Детерминированный алгоритм

```text
hue = (205
       + 105 * night_share
       + 85 * media_share
       + 65 * group_share
       + 45 * weekend_share) mod 360

saturation = clamp(48 + 24 * media_share + 12 * night_share, 48, 82)
```

Создать HSL цвета и преобразовать в HEX `#RRGGBB` обычным HSL→RGB с округлением каждого RGB-канала до ближайшего целого:

| `theme.colors` key | H | S | L |
|---|---:|---:|---:|
| `background` | hue | 28% | 8% |
| `surface` | hue | 28% | 12% |
| `surface_raised` | hue | 30% | 17% |
| `text` | hue | 18% | 96% |
| `muted` | hue | 14% | 72% |
| `primary` | hue | saturation | 68% |
| `secondary` | `(hue + 32) mod 360` | `clamp(saturation - 8, 40, 82)` | 65% |
| `accent` | `(hue + 68) mod 360` | `clamp(saturation, 48, 82)` | 70% |
| `border` | — | — | `#FFFFFF1A` |

Проверить контраст `text` и `muted` на `background`, `surface`, `surface_raised`. Если контраст основного текста ниже WCAG AA 4.5:1, скорректировать L текста до достижения порога. Не менять фон на яркую заливку.

### 12.3. Готовые палитры

| `palette_id` | background | surface | surface_raised | text | muted | primary | secondary | accent | border |
|---|---|---|---|---|---|---|---|---|---|
| `midnight` | `#0B1020` | `#141B2E` | `#1B2540` | `#F5F7FF` | `#A9B2C7` | `#8B7CFF` | `#42D6CC` | `#FF936F` | `#FFFFFF1A` |
| `ocean` | `#071923` | `#0D2634` | `#13384A` | `#EAFBFF` | `#9CBBC5` | `#36B7D5` | `#58E0C1` | `#70A7FF` | `#FFFFFF1A` |
| `sunset` | `#1D101A` | `#2A1724` | `#3A2030` | `#FFF4F0` | `#D1AEB8` | `#FF806E` | `#F6B65B` | `#D88BFF` | `#FFFFFF1A` |
| `forest` | `#0D1915` | `#14251E` | `#1B3429` | `#EEF8F1` | `#A7C1B0` | `#71C99A` | `#A8D76A` | `#E8B56A` | `#FFFFFF1A` |
| `mono` | `#111111` | `#1B1B1B` | `#292929` | `#F4F4F4` | `#B6B6B6` | `#FFFFFF` | `#BDBDBD` | `#888888` | `#FFFFFF24` |
| `light` | `#F5F7FA` | `#FFFFFF` | `#EDF1F7` | `#172033` | `#647084` | `#5856D6` | `#128C88` | `#E06C4F` | `#18233A1A` |

### 12.4. Custom palette

Пользователь выбирает `primary` через color picker. Генератор строит остальные восемь цветов детерминированными hue/lightness сдвигами, затем проверяет контраст. Для custom palette обязательно записывать все 9 финальных цветов в JSON. Не заставлять HTML строить цвета самостоятельно.

## 13. JSON-контракт между Python-приложением и `Year-Review.html`

**Эта спецификация является источником истины по data contract для Python-разработчика.** Внешний документ дизайна не нужен, чтобы реализовать структуру данных, аналитику или HTML injection.

Из-за уточнённого правила об отдельных группах версия контракта обновлена до **`schema_version = "1.1"`**. В v1.1 из `overview` удалено поле `active_groups`; групповые счётчики находятся только в `groups`. Coverage также разделён на приватные диалоги и группы, чтобы частичный сбор одной категории не скрывал полноту другой.

### 13.1. Канонические верхнеуровневые ключи

`schema_version`, `app`, `profile`, `coverage`, `overview`, `activity`, `people`, `groups`, `media`, `language`, `records`, `theme`.

Все ключи обязательны. Не добавлять дополнительные поля при `schema_version = "1.1"`. Для неизвестной метрики использовать `null`, если схема это разрешает; достоверное отсутствие — `0`; отсутствующий список — `[]`.

### 13.2. Полная JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://teleyear.local/schemas/year-review-1.1.schema.json",
  "title": "TeleYear Year Review Data v1.1",
  "description": "Canonical data contract. Overall statistics cover eligible human private dialogs only; groups are a separate section; bots, Saved Messages and channels are excluded.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "app",
    "profile",
    "coverage",
    "overview",
    "activity",
    "people",
    "groups",
    "media",
    "language",
    "records",
    "theme"
  ],
  "properties": {
    "schema_version": {
      "const": "1.1"
    },
    "app": {
      "$ref": "#/$defs/app"
    },
    "profile": {
      "$ref": "#/$defs/profile"
    },
    "coverage": {
      "$ref": "#/$defs/coverage"
    },
    "overview": {
      "$ref": "#/$defs/overview"
    },
    "activity": {
      "$ref": "#/$defs/activity"
    },
    "people": {
      "$ref": "#/$defs/people"
    },
    "groups": {
      "$ref": "#/$defs/groups"
    },
    "media": {
      "$ref": "#/$defs/media"
    },
    "language": {
      "$ref": "#/$defs/language"
    },
    "records": {
      "$ref": "#/$defs/records"
    },
    "theme": {
      "$ref": "#/$defs/theme"
    }
  },
  "$defs": {
    "nonNegativeInteger": {
      "type": "integer",
      "minimum": 0
    },
    "nullableNonNegativeInteger": {
      "anyOf": [
        {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        {
          "type": "null"
        }
      ]
    },
    "date": {
      "type": "string",
      "format": "date"
    },
    "color": {
      "type": "string",
      "pattern": "^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$"
    },
    "app": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "name",
        "year",
        "generated_at",
        "timezone"
      ],
      "properties": {
        "name": {
          "const": "TeleYear"
        },
        "year": {
          "type": "integer",
          "minimum": 2000,
          "maximum": 2100
        },
        "generated_at": {
          "type": "string",
          "format": "date-time"
        },
        "timezone": {
          "type": "string",
          "minLength": 1
        }
      }
    },
    "profile": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "display_name",
        "anonymized"
      ],
      "properties": {
        "display_name": {
          "type": [
            "string",
            "null"
          ]
        },
        "anonymized": {
          "type": "boolean"
        }
      }
    },
    "coverage": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "status",
        "private_status",
        "groups_status",
        "private_dialogs_scanned",
        "private_dialogs_failed",
        "group_dialogs_scanned",
        "group_dialogs_failed",
        "private_messages_in_year",
        "group_messages_in_year",
        "warnings"
      ],
      "properties": {
        "status": {
          "enum": [
            "complete",
            "partial",
            "unknown"
          ]
        },
        "private_status": {
          "enum": [
            "complete",
            "partial",
            "unknown"
          ]
        },
        "groups_status": {
          "enum": [
            "complete",
            "partial",
            "unknown"
          ]
        },
        "private_dialogs_scanned": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "private_dialogs_failed": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "group_dialogs_scanned": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "group_dialogs_failed": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "private_messages_in_year": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "group_messages_in_year": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "warnings": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      }
    },
    "overview": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "messages_sent",
        "messages_received",
        "active_days",
        "active_private_chats",
        "unique_private_contacts",
        "total_characters_sent"
      ],
      "properties": {
        "messages_sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "messages_received": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "active_days": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "active_private_chats": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "unique_private_contacts": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "total_characters_sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "dailyActivity": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "date",
        "sent",
        "received",
        "covered"
      ],
      "properties": {
        "date": {
          "$ref": "#/$defs/date"
        },
        "sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "received": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "covered": {
          "type": "boolean"
        }
      }
    },
    "monthlyActivity": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "month",
        "sent",
        "received"
      ],
      "properties": {
        "month": {
          "type": "string",
          "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])$"
        },
        "sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "received": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "hourActivity": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "hour",
        "sent"
      ],
      "properties": {
        "hour": {
          "type": "integer",
          "minimum": 0,
          "maximum": 23
        },
        "sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "weekdayActivity": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "weekday",
        "sent"
      ],
      "properties": {
        "weekday": {
          "type": "integer",
          "minimum": 1,
          "maximum": 7
        },
        "sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "activityRecords": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "most_active_day",
        "most_active_hour",
        "longest_active_streak_days"
      ],
      "properties": {
        "most_active_day": {
          "anyOf": [
            {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "date",
                "sent"
              ],
              "properties": {
                "date": {
                  "$ref": "#/$defs/date"
                },
                "sent": {
                  "$ref": "#/$defs/nonNegativeInteger"
                }
              }
            },
            {
              "type": "null"
            }
          ]
        },
        "most_active_hour": {
          "anyOf": [
            {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "hour",
                "sent"
              ],
              "properties": {
                "hour": {
                  "type": "integer",
                  "minimum": 0,
                  "maximum": 23
                },
                "sent": {
                  "$ref": "#/$defs/nonNegativeInteger"
                }
              }
            },
            {
              "type": "null"
            }
          ]
        },
        "longest_active_streak_days": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "activity": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "daily",
        "monthly",
        "by_hour",
        "by_weekday",
        "records"
      ],
      "properties": {
        "daily": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/dailyActivity"
          }
        },
        "monthly": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/monthlyActivity"
          }
        },
        "by_hour": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/hourActivity"
          }
        },
        "by_weekday": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/weekdayActivity"
          }
        },
        "records": {
          "$ref": "#/$defs/activityRecords"
        }
      }
    },
    "contact": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "label",
        "sent",
        "received",
        "total"
      ],
      "properties": {
        "label": {
          "type": "string",
          "minLength": 1
        },
        "sent": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "received": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "total": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "people": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "top_contacts"
      ],
      "properties": {
        "top_contacts": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/contact"
          },
          "maxItems": 10
        }
      }
    },
    "group": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "label",
        "user_messages",
        "total_messages"
      ],
      "properties": {
        "label": {
          "type": "string",
          "minLength": 1
        },
        "user_messages": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "total_messages": {
          "$ref": "#/$defs/nullableNonNegativeInteger"
        }
      }
    },
    "groups": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "active_count",
        "user_messages_total",
        "top_groups"
      ],
      "properties": {
        "active_count": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "top_groups": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/group"
          },
          "maxItems": 10
        },
        "user_messages_total": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "media": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "photos",
        "videos",
        "voice_messages",
        "video_messages",
        "files",
        "stickers",
        "gifs",
        "voice_duration_seconds"
      ],
      "properties": {
        "photos": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "videos": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "voice_messages": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "video_messages": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "files": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "stickers": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "gifs": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "voice_duration_seconds": {
          "$ref": "#/$defs/nullableNonNegativeInteger"
        }
      }
    },
    "emoji": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "emoji",
        "count"
      ],
      "properties": {
        "emoji": {
          "type": "string",
          "minLength": 1
        },
        "count": {
          "$ref": "#/$defs/nonNegativeInteger"
        }
      }
    },
    "language": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "top_emojis"
      ],
      "properties": {
        "top_emojis": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/emoji"
          },
          "maxItems": 10
        }
      }
    },
    "records": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "longest_message_characters",
        "max_sent_messages_in_hour",
        "longest_conversation_session_messages"
      ],
      "properties": {
        "longest_message_characters": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "max_sent_messages_in_hour": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "longest_conversation_session_messages": {
          "$ref": "#/$defs/nullableNonNegativeInteger"
        }
      }
    },
    "themeColors": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "background",
        "surface",
        "surface_raised",
        "text",
        "muted",
        "primary",
        "secondary",
        "accent",
        "border"
      ],
      "properties": {
        "background": {
          "$ref": "#/$defs/color"
        },
        "surface": {
          "$ref": "#/$defs/color"
        },
        "surface_raised": {
          "$ref": "#/$defs/color"
        },
        "text": {
          "$ref": "#/$defs/color"
        },
        "muted": {
          "$ref": "#/$defs/color"
        },
        "primary": {
          "$ref": "#/$defs/color"
        },
        "secondary": {
          "$ref": "#/$defs/color"
        },
        "accent": {
          "$ref": "#/$defs/color"
        },
        "border": {
          "$ref": "#/$defs/color"
        }
      }
    },
    "theme": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "mode",
        "palette_id",
        "label",
        "colors"
      ],
      "properties": {
        "mode": {
          "enum": [
            "auto",
            "preset",
            "custom"
          ]
        },
        "palette_id": {
          "enum": [
            "auto",
            "midnight",
            "ocean",
            "sunset",
            "forest",
            "mono",
            "light",
            "custom"
          ]
        },
        "label": {
          "type": "string",
          "minLength": 1
        },
        "colors": {
          "$ref": "#/$defs/themeColors"
        }
      }
    }
  }
}
```

### 13.3. Семантика полей и массивов

- `overview`, `activity`, `people`, `media`, `language`, `records` — исключительно личные человеческие диалоги.
- `groups` — исключительно группы и супергруппы. Их сообщения не входят в `overview` или личные графики.
- каналы, личные боты и Saved Messages не отражаются ни в одном счётчике.
- `coverage.private_status` и `coverage.groups_status` независимы; `coverage.status` равен `complete`, только если оба статуса `complete`; `partial`, если хотя бы один `partial`; `unknown`, если полноту невозможно установить.
- `private_dialogs_scanned` и `group_dialogs_scanned` — количество успешно завершённых диалогов соответствующей категории; failed — количество диалогов, которые пытались обработать, но не смогли.
- `private_messages_in_year` — число обычных сообщений, обработанных в личных диалогах за год; `group_messages_in_year` — число обычных сообщений, обработанных в группах за год. Эти два значения никогда не суммировать в `overview`.
- `activity.daily` содержит один элемент на каждый календарный день выбранного года (365 или 366). `covered=true` означает подтверждённое полное покрытие личных диалогов за день. При failed private dialogs консервативно выставлять `covered=false` для всех дней, если нельзя точно доказать полноту дня.
- `activity.monthly` содержит ровно 12 элементов; `by_hour` — 24 (0–23); `by_weekday` — 7 (ISO: Monday=1 … Sunday=7).
- `people.top_contacts` отсортирован по `total = sent + received` по убыванию, максимум 10.
- `groups.active_count` — группы, в которых пользователь отправил хотя бы одно сообщение; `user_messages_total` — сумма его исходящих сообщений во всех группах; `top_groups` отсортирован по `user_messages` по убыванию, максимум 10.
- `groups.top_groups[].total_messages` — весь обычный трафик конкретной группы за год; `null`, если полноту групповой истории подтвердить нельзя.
- `media` — только исходящие медиа-сообщения личных человеческих диалогов. Групповые медиа не прибавляются.
- `language.top_emojis` — только исходящие личные текстовые сообщения.
- `records` — только исходящие/входящие сообщения личных человеческих диалогов согласно описанию раздела 11.
- `profile.display_name` должен быть `null`, когда анонимизация включена. При выключенной анонимизации допустимо имя профиля без username/phone/user ID.
- `theme.colors` всегда содержит ровно 9 ключей с HEX-цветами `#RRGGBB` или `#RRGGBBAA`; alpha разрешён только там, где это нужно, например для `border`.
- `app.generated_at` — ISO 8601 с timezone offset; `app.timezone` — IANA timezone name.

### 13.4. Минимальный пример структуры отчёта

Production отчёт обязан содержать полный daily array на 365/366 дней и все фиксированные месячные/часовые/недельные buckets. Ниже — иллюстрация семантики; массив `daily` сокращён для читаемости.

```json
{
  "schema_version": "1.1",
  "app": {
    "name": "TeleYear",
    "year": 2026,
    "generated_at": "2026-12-31T12:00:00+05:00",
    "timezone": "Asia/Samarkand"
  },
  "profile": {"display_name": null, "anonymized": true},
  "coverage": {
    "status": "complete",
    "private_status": "complete",
    "groups_status": "complete",
    "private_dialogs_scanned": 18,
    "private_dialogs_failed": 0,
    "group_dialogs_scanned": 7,
    "group_dialogs_failed": 0,
    "private_messages_in_year": 9500,
    "group_messages_in_year": 2100,
    "warnings": []
  },
  "overview": {
    "messages_sent": 6000,
    "messages_received": 3500,
    "active_days": 250,
    "active_private_chats": 18,
    "unique_private_contacts": 18,
    "total_characters_sent": 180000
  },
  "activity": {
    "daily": [
      {"date": "2026-01-01", "sent": 12, "received": 8, "covered": true}
    ],
    "monthly": [{"month": "2026-01", "sent": 120, "received": 100}],
    "by_hour": [{"hour": 15, "sent": 45}],
    "by_weekday": [{"weekday": 1, "sent": 80}],
    "records": {
      "most_active_day": {"date": "2026-05-12", "sent": 180},
      "most_active_hour": {"hour": 21, "sent": 45},
      "longest_active_streak_days": 14
    }
  },
  "people": {
    "top_contacts": [
      {"label": "Собеседник 1", "sent": 1000, "received": 1200, "total": 2200}
    ]
  },
  "groups": {
    "active_count": 7,
    "user_messages_total": 500,
    "top_groups": [
      {"label": "Группа 1", "user_messages": 300, "total_messages": 2100}
    ]
  },
  "media": {
    "photos": 40,
    "videos": 5,
    "voice_messages": 12,
    "video_messages": 3,
    "files": 8,
    "stickers": 90,
    "gifs": 4,
    "voice_duration_seconds": null
  },
  "language": {"top_emojis": [{"emoji": "🙂", "count": 120}]},
  "records": {
    "longest_message_characters": 2400,
    "max_sent_messages_in_hour": 45,
    "longest_conversation_session_messages": null
  },
  "theme": {
    "mode": "auto",
    "palette_id": "auto",
    "label": "Ночная орбита",
    "colors": {
      "background": "#0B1020",
      "surface": "#141B2E",
      "surface_raised": "#1B2540",
      "text": "#F5F7FF",
      "muted": "#A9B2C7",
      "primary": "#8B7CFF",
      "secondary": "#42D6CC",
      "accent": "#FF936F",
      "border": "#FFFFFF1A"
    }
  }
}
```

## 14. Генерация HTML — строго по контракту

### 14.1. Ожидаемый шаблон

Путь в исходном проекте: `src/assets/Year-Review.html`. При `tool.flet.app.path = "src"` путь `assets/Year-Review.html` является относительным app root. Считать шаблон packaged asset только для чтения.

В нём должен быть один и только один marker:

```html
<script id="year-review-data" type="application/json">
__YEAR_REVIEW_DATA_JSON__
</script>
```

HTML-разработчик отвечает за визуальный дизайн, адаптивность, CSS/JS и чтение этого JSON из элемента `#year-review-data`. Python-разработчик не меняет HTML-дизайн и не переписывает frontend.

### 14.2. Генератор

`html_generator.py` должен:
1. найти packaged template;
2. проверить, что marker `__YEAR_REVIEW_DATA_JSON__` встречается ровно один раз;
3. валидировать объект Python по JSON Schema из раздела 13;
4. применить анонимизацию до сериализации;
5. сериализовать `ensure_ascii=False`, без потери Unicode/emoji;
6. безопасно экранировать символы `<`, `>`, `&`, U+2028 и U+2029 (например, `\u003c`, `\u003e`, `\u0026`, `\u2028`, `\u2029`), чтобы текст не мог закрыть script tag;
7. заменить marker единожды;
8. проверить, что в итоговом HTML не осталось `__YEAR_REVIEW_DATA_JSON__` или других обязательных незаполненных marker-ов, если таковые определены в шаблоне;
9. атомарно записать временный файл, затем переименовать в `Year-Review.html`;
10. вернуть абсолютный путь результата.

Не сохранять результат внутрь `assets/` или каталога Flet build/temp. Результат сохраняется в пользовательской папке экспорта.

### 14.3. Шаблон отсутствует или несовместим

Показать конкретную ошибку: «Не найден HTML-шаблон Year-Review.html. Переустановите сборку или обратитесь к разработчику». При отсутствии/дублировании marker — «HTML-шаблон несовместим с версией TeleYear». Не создавать случайный fallback HTML.

## 15. Хранение, приватность и безопасность

- Сбор и расчёты выполняются локально.
- Не отправлять Telegram-историю, агрегаты, API credentials, session, HTML или logs на сторонние серверы.
- Не добавлять telemetry/analytics SDK.
- Не сохранять сырые тексты сообщений на диск.
- Не записывать code, 2FA password, api_hash, session content или полный Telegram ID в логи.
- В HTML никогда не добавлять номер телефона, Telegram ID, username, код авторизации, 2FA, API credentials, session data или исходный текст переписки.
- Анонимизация имён собеседников и групп включена по умолчанию. При выключении можно включить display names, но не username/phone/ID.
- В checkpoints хранить только служебные счётчики, категории, peer keys, завершённые диалоги и агрегаты, необходимые для возобновления. Не хранить message text и медиа.
- Checkpoint и конфиг хранятся в приватной папке приложения; после успешной генерации временный checkpoint удалять (либо оставить только если явно включено «Сохранить кэш для возобновления»; по умолчанию выключено).
- Дать кнопку «Выйти и удалить локальную сессию» и отдельную кнопку «Удалить сохранённые API credentials».
- Перед генерацией показать пользователю напоминание, что неанонимизированный HTML может содержать видимые имена контактов/групп.

## 16. Платформенные директории и экспорт

Реализовать весь доступ к путям через `platform/paths.py`. Core не должен самостоятельно собирать OS-specific пути.

| Платформа | App data / session | Отчёт |
|---|---|---|
| Windows | `%LOCALAPPDATA%/TeleYear/` | `Documents/TeleYear/<year>/Year-Review.html` или путь из Save dialog |
| macOS | `~/Library/Application Support/TeleYear/` | `Documents/TeleYear/<year>/Year-Review.html` или Save dialog |
| Linux / Arch | `$XDG_DATA_HOME/TeleYear/` либо `~/.local/share/TeleYear/` | `~/Documents/TeleYear/<year>/Year-Review.html` или Save dialog |
| Android | private app-specific storage | сначала private app storage, затем системный export/share picker в Downloads/Files или другое место |

Desktop:
- создать каталог назначения, если отсутствует;
- спросить разрешение на перезапись, если `Year-Review.html` уже существует;
- «Открыть отчёт» открывает файл системным браузером;
- «Открыть папку» открывает директорию системным файловым менеджером.

Android:
- не просить широкое разрешение на доступ ко всем файлам, если достаточно системного save/share picker;
- session остается в private app storage;
- HTML сначала генерируется в private app storage, затем копируется/передаётся через SAF/save dialog/share sheet;
- не показывать и не экспортировать session/config/checkpoint.

## 17. Кроссплатформенная сборка

Основной инструмент — Flet CLI `flet build`. Все платформы используют одну кодовую базу, но отдельные артефакты.

| Target | Команда | Ожидаемый результат |
|---|---|---|
| Windows x64 | `flet build windows` | Windows app/package |
| macOS | `flet build macos` | `.app`/пакет приложения |
| Linux x86_64 | `flet build linux` | Linux bundle |
| Android | `flet build apk` | APK |

Фактические параметры упаковки сверять с документацией зафиксированной версии Flet. Не пытаться кросс-собирать macOS из Linux или Windows; использовать подходящий runner/хост. `build.yml` должен иметь отдельные jobs для Windows, macOS, Linux и Android.

### 17.1. `pyproject.toml`

- указать Python 3.12;
- зафиксировать совместимые версии Flet, Telethon и зависимостей;
- задать Flet app path так, чтобы `src/main.py` и `src/assets/Year-Review.html` попадали в packaged app;
- добавить только необходимые зависимости;
- не делать `cryptg` обязательным для Android;
- `Year-Review.html` включать как read-only asset.

Рекомендуемые runtime dependencies: `flet`, `telethon`, `jsonschema`, `platformdirs`, `tzdata`, `regex` (для корректного подсчёта emoji, если стандартных средств недостаточно). Версии выбрать совместимые и зафиксировать lock file. `pytest`, `pytest-asyncio`, `ruff` — dev dependencies.

### 17.2. Windows

Собрать на Windows runner. Проверить установку/запуск без Python, авторизацию, повторное открытие сессии, сбор, генерацию и открытие HTML. Учитывать Defender/SmartScreen и подпись для публичного распространения; не обещать отсутствие предупреждений без code signing.

### 17.3. macOS

Собрать на macOS runner. Проверить архитектуру (Apple Silicon; Intel только если заявлена поддержка), доступ к app-data, сохранение сессии и открытие/экспорт HTML. Для публичного распространения предусмотреть signing/notarization как release task.

### 17.4. Linux / Arch Linux

Arch Linux — обязательная тестовая платформа, не необязательный бонус. Проверить Flet Linux bundle на реальном Arch x86_64, права доступа, GTK/GLib/runtime dependencies и пользовательские пути. Не обещать один самодостаточный ELF, если фактический bundle зависит от системных библиотек. В релизе указать формат архива/пакета и системные зависимости.

### 17.5. Android feasibility gate

Перед объявлением Android поддержанным на физическом устройстве пройти всё:
1. APK устанавливается и стартует;
2. есть INTERNET permission;
3. ввод API ID/hash работает;
4. авторизация по телефону, коду и 2FA работает;
5. session создаётся и повторно открывается после полного завершения приложения;
6. Telethon читает историю без блокировки UI;
7. отмена/сворачивание/возврат приложения не повреждает состояние; checkpoint позволяет возобновить сбор;
8. HTML экспортируется через системный интерфейс;
9. session/config не выдаются наружу;
10. проверено на реальном устройстве, а не только в эмуляторе.

На Android не обещать гарантированную долгую работу в фоне. Долгий сбор выполняется в foreground; регулярно сохранять checkpoint и объяснять, если ОС остановила приложение.

## 18. Обработка неполной истории и ошибок

Обрабатывать:
- нет сети / DNS / timeout;
- недействительные API ID/hash;
- неверный телефон, код, просроченный код, неверный 2FA;
- FloodWait;
- logout/revoked session;
- недоступный диалог;
- ошибка чтения отдельного чата;
- ноль сообщений в выбранном году;
- частичная история;
- отсутствующие media attributes;
- не найден HTML template;
- ноль или несколько JSON markers;
- ошибка JSON validation;
- недостаточно места на диске;
- отказ системного Save/Share picker;
- отмена пользователем.

Сбой в одном private dialog не должен автоматически уничтожать уже собранные данные других диалогов. Аналогично для группы. Если сессия стала неавторизованной или соединение потеряно глобально, приостановить сбор, сохранить checkpoint и показать повторное подключение.

В UI показывать понятный короткий текст на русском. Локальный лог — только техническая причина и категория диалога; не писать имя/ID/текст переписки и секреты.

## 19. Checkpoint и возобновление

Реализовать простой механизм возобновления:
- после завершения каждого диалога атомарно сохранять checkpoint;
- checkpoint содержит выбранный год/timezone, завершённые opaque peer keys, частичные агрегаты, coverage counters и версию структуры checkpoint;
- не хранить тексты сообщений, media bytes, API credentials, session content и 2FA;
- при старте сверять год, timezone, app/schema version; несовместимый checkpoint предлагать удалить и начать заново;
- при успешной генерации отчёта checkpoint удалять;
- кнопка «Начать заново» удаляет checkpoint после подтверждения.

Не пытаться восстанавливать progress путём повторного суммирования уже обработанных сообщений. Завершённый диалог либо полностью включён из checkpoint, либо повторно обрабатывается после сброса его агрегата — исключить double counting.

## 20. Тестирование — обязательные сценарии

### 20.1. Классификация и фильтры

Подготовить fake dialog fixtures для:
- личного человека;
- личного бота;
- Saved Messages / self;
- обычной группы;
- супергруппы (`megagroup`);
- broadcast channel;
- неизвестного типа.

Тест обязателен: private-human включается в private collector; group включается только в group collector; bot/Saved Messages/channel не передаются ни одному из агрегаторов; channel iterator не вызывается вовсе.

### 20.2. Метрики

Synthetic fixture должен содержать:
- личные входящие и исходящие сообщения;
- сообщения одного пользователя в двух приватных чатах;
- группу с исходящими сообщениями пользователя и сообщениями других участников;
- broadcast channel;
- личный бот;
- Saved Messages;
- сервисные события;
- сообщения на границе 31 декабря/1 января;
- timezone Asia/Samarkand и UTC;
- високосный год;
- media-only messages;
- stickers/GIF/video_note/voice;
- Unicode, emoji, ZWJ emoji;
- дубли и пустой текст.

Проверить инварианты:
- `overview.messages_sent` и `messages_received` не меняются при добавлении/удалении group/channel/bot/Saved Messages messages;
- `overview` равен только сумме personal-human messages;
- `groups.user_messages_total` меняется при group messages, но не влияет на overview;
- channel/bot/Saved messages не отображаются нигде;
- `daily` совпадает с private aggregates;
- timezone boundaries корректны;
- no double counting.

### 20.3. JSON и HTML generator

- JSON проходит встроенную Draft 2020-12 schema;
- `schema_version` ровно `1.1`;
- обязательные ключи присутствуют, неизвестные ключи отклоняются;
- `overview` не содержит `active_groups`;
- `groups` содержит отдельные `active_count`, `user_messages_total`, `top_groups`;
- HTML marker находится ровно один раз;
- вводы с кавычками, `<script>`, `</script>`, `&`, Unicode и emoji безопасно сериализуются;
- на выходе filename ровно `Year-Review.html`;
- итоговый файл открывается локально без сети;
- ни API hash, ни session data, ни phone/username/ID, ни сырой текст сообщений не попадают в HTML.

### 20.4. Авторизация и платформы

- ввод и сохранение API credentials;
- отключённое сохранение credentials;
- повторное использование действующей session;
- 2FA;
- logout/delete session;
- FloodWait;
- cancel;
- partial chat failure;
- Windows/macOS/Linux/Arch: запуск без установленного Python;
- Android: реальное устройство, session persistence и export.

## 21. План реализации — выполнять именно в этом порядке

### Этап 1. Каркас и конфигурация

1. Создать репозиторий и структуру из раздела 5.
2. Создать `pyproject.toml`, lock file и зависимости.
3. Реализовать `platform/paths.py`, `config.py`, `credentials_store.py`.
4. Создать Flet shell с переходами между экранами, пока без Telegram.
5. Проверить запуск desktop dev mode.

**Готовность:** приложение стартует, сохраняет/читает API ID/hash локально, пути не захардкожены.

### Этап 2. Авторизация Telethon

1. Реализовать client factory.
2. Реализовать ввод API credentials, phone, code, 2FA.
3. Реализовать session persistence.
4. Реализовать logout/delete session.
5. Добавить обработку auth errors.

**Готовность:** можно авторизоваться в тестовом Telegram аккаунте, закрыть приложение, открыть его снова и использовать сессию.

### Этап 3. Классификатор и сборщик

1. Получить `get_me()`.
2. Реализовать DialogClassifier по таблице раздела 9.
3. Написать unit tests для классификации.
4. Реализовать private collector отдельно от group collector.
5. Реализовать границы года/timezone.
6. Добавить progress, cancellation, per-dialog errors и checkpoint.

**Готовность:** тест подтверждает, что группы не попадают в private collector, а каналы/боты/Saved Messages вообще не обходятся.

### Этап 4. Аналитика

1. Реализовать `PrivateAnalyticsAccumulator`.
2. Реализовать `GroupAnalyticsAccumulator`.
3. Реализовать отдельные модули activity, people, groups, media, emoji, records.
4. Проверить формулы по synthetic fixtures.
5. Сформировать coverage statuses.

**Готовность:** контрольные суммы совпадают с тестами; group counters не влияют на overview.

### Этап 5. Тема и JSON-контракт

1. Реализовать preset palettes.
2. Реализовать auto palette по разделу 12.2.
3. Реализовать custom primary color.
4. Собрать JSON `schema_version=1.1`.
5. Валидировать через `jsonschema` Draft 2020-12.
6. Сохранить golden fixture `expected_report_minimal.json`.

**Готовность:** все темы дают девять валидных HEX цветов; JSON проходит schema validation.

### Этап 6. HTML injection

1. Получить от frontend-разработчика финальный `src/assets/Year-Review.html`.
2. Проверить наличие единственного marker.
3. Реализовать generator без изменения дизайна шаблона.
4. Добавить XSS-safe JSON serialization.
5. Записать и открыть автономный HTML.
6. Выполнить contract test на одном fixture JSON, который использует frontend.

**Готовность:** `Year-Review.html` открывается локально, визуальные данные соответствуют JSON, offline работает.

### Этап 7. Desktop GUI и сборки

1. Завершить все экраны Flet.
2. Добавить прогресс и сообщения частичной полноты.
3. Добавить open/save/export.
4. Собрать Windows, macOS, Linux.
5. Протестировать каждую сборку на целевой ОС, включая Arch Linux.

**Готовность:** пользователь без Python может пройти путь от запуска до HTML отчёта.

### Этап 8. Android

1. Собрать минимальный APK с Telethon без `cryptg`.
2. Проверить credentials/login/2FA/session на реальном устройстве.
3. Проверить сбор и lifecycle.
4. Реализовать export/share.
5. Только после прохождения всех проверок включать Android в список поддержанных релизных платформ.

## 22. Критерии готовности MVP

MVP считается готовым, когда:
1. Пользователь без Python запускает нативное приложение на Windows, macOS или Linux/Arch.
2. Пользователь самостоятельно вводит `api_id` и `api_hash` внутри GUI.
3. Работают телефон, code и 2FA.
4. Сессия сохраняется локально и используется повторно.
5. Выбран год и timezone.
6. Личные диалоги людей обрабатываются отдельно от групп.
7. Боты, Saved Messages и каналы исключены.
8. Сообщения групп не входят в `overview` и личные графики.
9. В отчёте есть отдельный `groups` block.
10. Основные метрики воспроизводимы на тестовых fixtures.
11. Auto/preset/custom темы формируют валидный `theme.colors`.
12. JSON проходит schema version 1.1.
13. Python генерирует `Year-Review.html` из готового шаблона, не проектируя HTML.
14. Итоговый HTML автономен и открывается без сети.
15. По умолчанию имена анонимизированы.
16. Session, API credentials, 2FA и сырые тексты не попадают в отчёт/логи.
17. Частичный сбор не обозначается как полный.
18. Android прошёл отдельный тест на физическом устройстве до заявления о поддержке.

## 23. Что не входит в MVP

Не реализовывать в первой версии:
- поддержку каналов или статистику чтения каналов;
- личные переписки с ботами;
- Saved Messages;
- секретные чаты;
- веб-сервер, аккаунты на сайте или облачную синхронизацию;
- автоматическую публикацию отчёта;
- загрузку всех медиафайлов;
- AI-анализ содержания, sentiment analysis или психологические выводы;
- подсчёт прочитанных сообщений;
- историю изменений реакций;
- звонки/истории без подтверждённого источника данных;
- метрики времени ответа и сегментации беседы до реализации отдельного алгоритма;
- собственный HTML-дизайн из Python/Flet.

## 24. Источники технической документации

Использовать документацию совместимых версий библиотек; при изменениях API обновлять реализацию и тесты, не меняя продуктовые правила:

- Telethon client API: https://docs.telethon.dev/en/stable/modules/client.html
- Telethon sessions: https://docs.telethon.dev/en/stable/concepts/sessions.html
- Telethon installation: https://docs.telethon.dev/en/stable/basic/installation.html
- Flet publishing/build: https://flet.dev/docs/publish/
- Flet Android: https://flet.dev/docs/publish/android/
- Flet installation: https://flet.dev/docs/getting-started/installation/
- Flet async apps: https://flet.dev/docs/cookbook/async-apps/
- JSON Schema Draft 2020-12: https://json-schema.org/draft/2020-12

## 25. Финальные инструкции AI-разработчику

- Не задавай повторно вопросы из раздела 2.
- Не проси пользователя присылать `api_id`, `api_hash`, телефон, коды, пароль 2FA или session.
- Не заменяй выбранную архитектуру на Tkinter, PyInstaller или локальный веб-сервер без объективной несовместимости, подтверждённой тестом.
- Не объединяй private и group messages в общих totals.
- Не включай bots, Saved Messages и channels.
- Не реализуй HTML-дизайн — используй `src/assets/Year-Review.html`, созданный отдельным frontend-разработчиком.
- Не меняй JSON contract v1.1 без синхронного изменения frontend и fixtures.
- Если старый `TeleYear_Landing_Spec.md` или заметки frontend-разработчика содержат `schema_version = "1.0"`, считать их устаревшими в части JSON-контракта. Для интеграции использовать v1.1 из раздела 13 этого документа; не останавливать разработку Python-приложения в ожидании отдельного дизайн-ТЗ. Frontend должен быть синхронизирован с v1.1 до общего contract test.
- Не подменяй недостающие данные нулями, если схема позволяет `null` или `covered=false`.
- Не объявляй Android поддержанным до теста на физическом устройстве.
- Сначала реализуй Этапы 1–5 и тесты. Затем интегрируй HTML и платформенные сборки.

**Ожидаемый результат работы:** полный исходный репозиторий TeleYear, запускаемый в dev mode, тесты, `Year-Review.html` подключён как внешний asset, а также отдельные сборки Windows/macOS/Linux и Android APK после прохождения соответствующих платформенных тестов.
