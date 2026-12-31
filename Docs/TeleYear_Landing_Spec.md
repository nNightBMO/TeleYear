# TeleYear — техническое задание на лендинг `Year-Review.html`

**Версия документа:** 1.2 (self-contained data contract)  
**Назначение:** инструкция для разработки визуальной части TeleYear. Этот документ описывает только шаблон персонального годового отчёта и его контракт с Python-приложением.

## 1. Продукт и цель

**Название проекта:** TeleYear  
**Название страницы:** `Year-Review.html`  
**Главный заголовок страницы:** «Твой год в Telegram»  
**Короткое описание:** «Год общения, привычек и маленьких цифровых историй — в одной странице».

TeleYear — локальное приложение, которое анализирует доступную пользователю историю его Telegram-аккаунта через Telethon и генерирует персональный годовой обзор. `Year-Review.html` — автономный HTML-отчёт, а не интерфейс авторизации и не веб-сайт, требующий сервера.

Лендинг должен:
- превращать статистику в последовательную визуальную историю, а не в сухую таблицу;
- корректно показывать только те метрики, для которых приложение передало данные;
- одинаково хорошо работать в современных браузерах Windows, macOS, Linux/Arch и Android;
- открываться локально двойным нажатием на desktop и через системный экспорт/открытие файла на Android;
- не отправлять данные пользователя в интернет и не загружать внешние ресурсы;
- поддерживать автоматическую палитру на основе статистики и ручной выбор оформления;
- позволять пользователю скрыть имена, названия чатов и другую идентифицирующую информацию до публикации/отправки отчёта.

## 2. Формат и технические ограничения

### 2.1 Обязательный результат

Шаблон в исходном проекте должен называться строго `Year-Review.html` и лежать в assets-каталоге Flet app root. При рекомендуемой конфигурации `tool.flet.app.path = "src"` физический путь в репозитории: `src/assets/Year-Review.html`. В документации и коде приложения путь `assets/Year-Review.html` считается относительным к app root.

Python-приложение заполняет этот шаблон данными и сохраняет результат под тем же именем:

```text
TeleYear Report 2026/Year-Review.html
```

Название папки результата может включать год. Имя HTML-файла не менять.

### 2.2 Автономность

Финальный `Year-Review.html` должен содержать всё необходимое внутри одного файла:
- HTML-разметку;
- CSS;
- JavaScript;
- сериализованную статистику;
- SVG-иконки и простые декоративные элементы, если они нужны.

Не использовать:
- внешние CDN;
- внешние JavaScript-библиотеки;
- веб-шрифты;
- удалённые изображения;
- аналитику, пиксели отслеживания и сетевые запросы.

Предпочтительно строить диаграммы на CSS, SVG или Canvas без сторонней библиотеки. Шрифты — системный стек, например `Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`, с нормальным системным fallback. Не полагаться на шрифт, который установлен только на одной ОС.

### 2.3 Встраивание данных

В шаблоне должен быть один очевидный маркер, который заменяет генератор Python:

```html
<script id="year-review-data" type="application/json">
__YEAR_REVIEW_DATA_JSON__
</script>
```

Также можно предусмотреть отдельный маркер для начальной темы, но предпочтительно хранить тему в JSON. Генератор обязан заменить маркер ровно один раз и проверить, что не осталось незаполненных маркеров `__...__`.

JSON следует сериализовать безопасно. Перед вставкой в `<script type="application/json">` экранировать как минимум `<`, `>`, `&`, U+2028 и U+2029, чтобы пользовательские имена и другие строки не могли закрыть тег или нарушить разметку. Не вставлять данные пользователя непосредственно в HTML-шаблон конкатенацией строк.

Лендинг должен читать JSON из `#year-review-data`, валидировать наличие ключевых полей и gracefully отображать состояние «данные отсутствуют» для необязательных разделов.

### 2.4 Кроссплатформенная совместимость HTML-отчёта

`Year-Review.html` — самостоятельный веб-документ. Он не должен зависеть от Flet или особенностей ОС, на которой был создан.

Проверять как минимум:
- Windows: Chrome/Edge и Firefox;
- macOS: Safari и Chrome;
- Linux/Arch: Firefox и Chromium;
- Android: Chrome или системный браузер, экран шириной от 360 CSS px.

Использовать `viewport` meta tag, адаптивные CSS layout, системные шрифты, touch-friendly controls и не полагаться на hover как единственный способ взаимодействия. Все карточки и графики должны работать при управлении касанием.

Файл должен открываться без сетевых запросов, включая локальный `file://` режим. На Android способ доступа к локальному HTML зависит от браузера и системного file provider: приложение TeleYear должно экспортировать отчёт в публично выбранное пользователем расположение или передавать файл через системный share sheet. Не предполагать, что браузер всегда сможет прочитать private app path напрямую.

### 2.5 Независимость от формата приложения

Не добавлять в HTML зависимости от Flet, Flutter, Android API или desktop runtime. Python-приложение может использовать Flet на всех платформах, но результирующий отчёт остаётся обычным автономным HTML.

## 3. Общая концепция дизайна

### 3.1 Визуальное направление

Рекомендуемое направление — современный editorial / data-storytelling интерфейс:
- крупные выразительные цифры;
- большие заголовки и короткие подписи;
- карточки с достаточным свободным пространством;
- графики, календарь активности, временная шкала;
- плавные, ненавязчивые переходы между секциями;
- выразительный фон и акцентные градиенты, зависящие от выбранной палитры.

Не копировать интерфейс Spotify Wrapped или официальное оформление Telegram. Можно использовать общую идею последовательного годового рассказа, но визуальный язык TeleYear должен быть самостоятельным.

### 3.2 Базовая тема

По умолчанию использовать тёмную тему с возможностью выбора светлой. Тема должна быть построена на CSS-переменных:

```css
:root {
  --color-bg: #0b1020;
  --color-surface: #141b2e;
  --color-surface-raised: #1b2540;
  --color-text: #f5f7ff;
  --color-muted: #a9b2c7;
  --color-primary: #7c6cff;
  --color-secondary: #36cfc9;
  --color-accent: #ff8c69;
  --color-border: rgba(255, 255, 255, 0.10);
}
```

Это только fallback. Реальные значения должны задаваться темой, переданной приложением.

## 4. Схема цветовых тем

Цвета должны определяться двумя путями: автоматическим и ручным.

### 4.1 Автоматическая палитра

Режим по умолчанию — `auto`. Python рассчитывает профиль активности и передаёт в JSON рассчитанные цвета. JavaScript не должен повторно вычислять тему независимо от Python: источник истины — `theme.colors` в JSON.

Для генерации палитры использовать только агрегированные числовые показатели, а не текст сообщений. Рекомендуемые входные признаки:
- `night_share`: доля сообщений, отправленных с 00:00 до 05:59;
- `media_share`: доля сообщений с медиа среди всех отправленных сообщений;
- `group_share`: доля сообщений пользователя в группах среди всех его сообщений;
- `weekend_share`: доля сообщений пользователя, отправленных в выходные;
- `activity_density`: доля дней года, в которые пользователь был активен.

Рекомендуемая базовая формула (реализацию можно улучшить, но поведение должно оставаться детерминированным):

```text
hue = (205
       + 105 * night_share
       + 85 * media_share
       + 65 * group_share
       + 45 * weekend_share) mod 360

saturation = clamp(48 + 24 * media_share + 12 * night_share, 48, 82)
```

Дальше на основе `hue` и `saturation` создать согласованную палитру: `primary`, `secondary`, `accent`, `background`, `surface`, `surface_raised`, `text`, `muted`, `border`. Дополнительные оттенки можно получать сдвигом hue на 25–45 градусов, а поверхности — изменением lightness. Не менять контраст текста ради визуального эффекта.

`activity_density` можно использовать для выбора более насыщенного или спокойного варианта палитры, но не для уменьшения читаемости.

Обязательные проверки:
- текст и интерактивные элементы должны иметь достаточный контраст;
- не использовать чистый насыщенный цвет как фон больших областей;
- цветом нельзя кодировать единственное различие на графике — дополнительно применять подписи, паттерны или разные формы;
- если данных для одного из признаков нет, использовать нейтральное значение и пометить профиль как неполный.

Название автоматически выбранного профиля может быть игровым — например, «Ночная орбита», «Социальный ритм», «Медиа-волна», «Спокойный поток». Не выдавать это за психологический портрет пользователя.

### 4.2 Канонические ключи и формат `theme.colors`

`theme.colors` — обязательный объект с **ровно девятью** ключами. Все значения — CSS HEX-цвета `#RRGGBB` или `#RRGGBBAA` (включая alpha для `border`). Не передавать `rgba(...)`, HSL, названия цветов или CSS variables в JSON.

| Ключ | Назначение |
|---|---|
| `background` | Общий фон страницы |
| `surface` | Основной фон карточек и секций |
| `surface_raised` | Приподнятые карточки, hover/focus-поверхности |
| `text` | Основной текст |
| `muted` | Вторичный текст и подписи |
| `primary` | Основной акцент, кнопки, главные графики |
| `secondary` | Вторичный акцент и дополнительные серии графиков |
| `accent` | Точечный контрастный акцент |
| `border` | Границы и разделители, допускается alpha |

Нормативные цвета готовых палитр:

| `palette_id` | background | surface | surface_raised | text | muted | primary | secondary | accent | border |
|---|---|---|---|---|---|---|---|---|---|
| `midnight` | `#0B1020` | `#141B2E` | `#1B2540` | `#F5F7FF` | `#A9B2C7` | `#8B7CFF` | `#42D6CC` | `#FF936F` | `#FFFFFF1A` |
| `ocean` | `#071923` | `#0D2634` | `#13384A` | `#EAFBFF` | `#9CBBC5` | `#36B7D5` | `#58E0C1` | `#70A7FF` | `#FFFFFF1A` |
| `sunset` | `#1D101A` | `#2A1724` | `#3A2030` | `#FFF4F0` | `#D1AEB8` | `#FF806E` | `#F6B65B` | `#D88BFF` | `#FFFFFF1A` |
| `forest` | `#0D1915` | `#14251E` | `#1B3429` | `#EEF8F1` | `#A7C1B0` | `#71C99A` | `#A8D76A` | `#E8B56A` | `#FFFFFF1A` |
| `mono` | `#111111` | `#1B1B1B` | `#292929` | `#F4F4F4` | `#B6B6B6` | `#FFFFFF` | `#BDBDBD` | `#888888` | `#FFFFFF24` |
| `light` | `#F5F7FA` | `#FFFFFF` | `#EDF1F7` | `#172033` | `#647084` | `#5856D6` | `#128C88` | `#E06C4F` | `#18233A1A` |

Для `auto` Python использует описанную в разделе 4.1 формулу и формирует те же девять ключей. Для `custom` выбранный пользователем основной цвет становится `primary`, остальные цвета строятся алгоритмически; контраст `text`/`muted` на `background`/`surface` обязателен. Рендерер HTML только применяет цвета, а не пересчитывает их.

### 4.3 Ручные палитры

В приложении пользователь выбирает одну из готовых тем или свой основной цвет. В готовом отчёте также должен быть небольшой переключатель тем, чтобы человек мог менять внешний вид уже сгенерированной страницы.

Минимальный набор палитр:
1. `auto` — по статистике пользователя;
2. `midnight` — тёмный фиолетово-синий;
3. `ocean` — сине-бирюзовый;
4. `sunset` — коралловый, оранжевый, розовый;
5. `forest` — зелёный, мятный, графитовый;
6. `mono` — монохромный;
7. `light` — светлая нейтральная;
8. `custom` — пользователь задаёт основной цвет через color picker, остальные цвета рассчитываются автоматически с проверкой контраста.

Приоритет темы:
- если пользователь выбрал ручную палитру в приложении, она записывается в JSON и применяется при открытии файла;
- если режим `auto`, применяется автоматически сгенерированная палитра;
- переключатель темы внутри отчёта меняет только отображение текущего HTML, не меняя собранную статистику;
- выбор темы не должен требовать пересборки или повторного обращения к Telegram.

### 4.4 Цветовая доступность

Нужны контрастные состояния для обычного текста, подписей, ссылок, кнопок, графиков и фокуса клавиатуры. При `custom`-цвете проверять контраст и при необходимости автоматически подбирать светлый или тёмный цвет текста.

## 5. Структура лендинга: порядок экранов

Отчёт должен читаться как история сверху вниз. Для длинной страницы можно добавить индикатор прогресса и навигацию по секциям, но не перегружать первый экран.

### Экран 1. Обложка

Содержимое:
- бренд `TeleYear`;
- большой заголовок «Твой год в Telegram»;
- выбранный год;
- короткая подводка;
- крупная декоративная графика на CSS/SVG;
- небольшая строка о том, что статистика собрана локально из доступной истории аккаунта.

Не показывать имя пользователя по умолчанию, если включена анонимизация.

### Экран 2. Год в цифрах

Показать 3–5 главных показателей в крупных карточках:
- отправлено сообщений;
- получено сообщений;
- активные дни;
- уникальные собеседники;
- активные диалоги.

Важна точная подпись: «сообщений, найденных в доступной истории за выбранный год». Не утверждать, что это абсолютно вся история аккаунта.

### Экран 3. Карта активности

GitHub-подобная heatmap-сетка на 365/366 дней:
- один квадрат на календарный день;
- интенсивность отражает количество отправленных сообщений;
- tooltip показывает дату и число сообщений;
- дни без данных визуально отличаются от дней с нулевой активностью, если приложение передало признак неполного покрытия;
- легенда интенсивности;
- адаптация под узкий экран.

### Экран 4. Когда ты был активен

Показать:
- активность по месяцам;
- активность по часам суток;
- активность по дням недели;
- самый активный день;
- самый активный час.

Подписи графиков должны указывать, считаются отправленные или все сообщения. Не смешивать эти показатели в одном графике без явного пояснения.

### Экран 5. Люди года

Показать:
- главного собеседника по общему количеству сообщений в диалоге;
- топ-5 собеседников;
- отдельно исходящие и входящие сообщения;
- при наличии данных — самого взаимного собеседника.

Если пользователь включил анонимизацию, показывать псевдонимы `Собеседник 1`, `Собеседник 2` и т. д. Не помещать номера телефонов, username или ID Telegram в отчёт.

### Экран 6. Группы и сообщества

Показать:
- число активных групп;
- группу с наибольшим числом сообщений пользователя;
- топ-5 групп по отправленным пользователем сообщениям;
- при наличии данных — соотношение сообщений пользователя и всех сообщений группы.

Подписи должны явно отличать «твои сообщения» от «всего трафика группы».

### Экран 7. Медиа года

Карточки по доступным типам:
- фото;
- видео;
- голосовые сообщения;
- видеосообщения/кружочки;
- файлы;
- стикеры;
- GIF/анимации.

Показывать только типы, которые приложение смогло достоверно классифицировать. Если длительность голосовых не была собрана, не показывать часы/минуты и не пытаться оценить длительность по количеству сообщений.

### Экран 8. Эмодзи и стикеры

Показать:
- топ-5 эмодзи по использованию в исходящих сообщениях;
- общее число найденных эмодзи;
- топ-3 стикера или наборов, если они распознаны;
- пометку, что подсчёт основан на доступном текстовом содержимом сообщений и метаданных, а не на скрытой семантике.

Не показывать содержимое личных сообщений.

### Экран 9. Рекорды года

Карточки с доступными рекордами:
- самый активный день;
- максимум отправленных сообщений за час;
- самая длинная серия активных дней;
- самое длинное текстовое сообщение (по длине, без публикации текста);
- самый активный месяц;
- самый длинный рассчитанный диалог/сессия — только если алгоритм явно определён.

Не показывать «самый быстрый ответ» или «среднее время ответа», если приложение не вычисляло их по качественно определённым парам входящее-сообщение/ответ.

### Экран 10. Финальная карточка

Финальная фраза, например:
- «Вот каким был твой Telegram в 2026»;
- общее число отправленных сообщений;
- главный собеседник (если разрешено показывать имя);
- текущая палитра;
- кнопка «Наверх».

В браузере должна быть возможность распечатать страницу или сохранить её в PDF через стандартный диалог печати. Специальный экспорт изображения не обязателен для первой версии.

## 6. Правила отображения неполных данных

Сбор статистики не может гарантировать полноту удалённых, недоступных или старых сообщений. Поэтому:
- если приложение передало `coverage.status = "partial"`, на обложке или в нижнем блоке показать нейтральную заметку «Отчёт построен по истории, доступной этому аккаунту на момент сбора»;
- если отдельный раздел пустой, скрывать его, а не показывать нули как будто данных точно нет;
- ноль и отсутствие данных — разные состояния;
- не выводить выдуманные значения, имена, даты и рекорды;
- не строить выводы о личности, настроении, отношениях или здоровье на основании статистики.

## 7. Анонимизация и приватность

В приложении должен быть выбор:
- `anonymize_names = true` — рекомендуемое значение по умолчанию;
- `anonymize_names = false` — пользователь осознанно разрешает показывать отображаемые имена чатов/контактов.

Независимо от режима, в HTML нельзя помещать:
- номер телефона пользователя или собеседников;
- Telegram user ID / chat ID;
- текстовые тела личных сообщений;
- содержимое файлов и медиа;
- `.session`, `StringSession`, `api_hash` или другие секреты;
- полные ссылки на приватные сообщения.

Перед генерацией нужен экран предпросмотра настроек приватности. В отчёте не должно быть кнопки, которая отправляет статистику на сервер.

## 8. Состояния и ошибки

Реализовать понятные состояния:
- корректный отчёт;
- выбранный год без найденных сообщений;
- частично собранная история;
- отсутствуют данные для конкретного раздела;
- неподдерживаемая/неполная версия схемы JSON;
- ошибка чтения встроенного JSON.

Если JSON некорректен, показывать аккуратный экран ошибки на русском языке вместо пустой страницы или необработанного JavaScript-исключения.

## 9. Адаптивность и доступность

- Mobile-first: ширина 360 px и выше.
- На мобильном — одна колонка, крупные цифры и горизонтальные списки только там, где это действительно удобно.
- На планшете и десктопе — сетки 2–4 колонки.
- На Android интерактивные зоны должны быть удобны для касания; не требовать hover, drag precision или клавиатуры.
- Поддержать клавиатурную навигацию, видимый focus state, `prefers-reduced-motion`.
- Анимации короткие и необязательные; все данные должны быть доступны без анимации.
- Не использовать цвет как единственный способ различить категории.
- Проверить страницу в Chromium/Chrome, Firefox и Safari, если доступны.

## 10. Контракт данных с Python-приложением

Шаблон должен поддерживать JSON следующей версии: `schema_version = "1.0"`.

Пример минимальной структуры (значения демонстрационные, их нельзя хардкодить в итоговом приложении):

```json
{
  "schema_version": "1.0",
  "app": {
    "name": "TeleYear",
    "year": 2026,
    "generated_at": "2026-12-31T12:00:00+05:00",
    "timezone": "Asia/Samarkand"
  },
  "profile": {
    "display_name": null,
    "anonymized": true
  },
  "coverage": {
    "status": "complete",
    "dialogs_scanned": 25,
    "messages_scanned": 12000,
    "messages_in_year": 9500,
    "warnings": []
  },
  "overview": {
    "messages_sent": 6000,
    "messages_received": 3500,
    "active_days": 250,
    "active_private_chats": 18,
    "active_groups": 7,
    "unique_private_contacts": 22,
    "total_characters_sent": 180000
  },
  "activity": {
    "daily": [{"date": "2026-01-01", "sent": 12, "received": 8, "covered": true}],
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
    "top_groups": [
      {"label": "Группа 1", "user_messages": 500, "total_messages": null}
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
  "language": {
    "top_emojis": [{"emoji": "🙂", "count": 120}]
  },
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
      "background": "#0b1020",
      "surface": "#141b2e",
      "surface_raised": "#1b2540",
      "text": "#f5f7ff",
      "muted": "#a9b2c7",
      "primary": "#8B7CFF",
      "secondary": "#42D6CC",
      "accent": "#FF936F",
      "border": "#FFFFFF1A"
    }
  }
}
```

Правила контракта:
- Python — источник истины для вычисленных метрик и цветов.
- Все числовые значения должны быть числами JSON, а не строками с разделителями тысяч.
- Для неизвестного/недоступного значения использовать `null`, а не фиктивный `0`.
- Массивы могут быть пустыми.
- Даты — ISO 8601 или `YYYY-MM-DD` в зависимости от поля.
- `weekday`: договориться об одной нумерации; рекомендуется ISO: понедельник `1`, воскресенье `7`.
- Временные метрики должны быть рассчитаны в часовом поясе `app.timezone`.
- При изменении схемы повышать `schema_version` и сохранять совместимость, насколько это возможно.

### 10.1 Каноническая JSON Schema (Draft 2020-12)

Эта схема повторяет контракт приложения из `TeleYear_Project_Spec.md`. Она включена сюда полностью, чтобы разработчик лендинга мог работать только с этим файлом и не запрашивать второй документ. И Python-приложение, и HTML должны проверяться по одной и той же схеме.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://teleyear.local/schemas/year-review-1.0.schema.json",
  "title": "TeleYear Year Review Data",
  "description": "Canonical data contract between the TeleYear Python application and Year-Review.html.",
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
      "const": "1.0"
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
        "dialogs_scanned",
        "messages_scanned",
        "messages_in_year",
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
        "dialogs_scanned": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "messages_scanned": {
          "$ref": "#/$defs/nonNegativeInteger"
        },
        "messages_in_year": {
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
        "active_groups",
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
        "active_groups": {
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

### 10.2 Нормативные правила полей

- `theme.colors` содержит ровно девять обязательных HEX-значений: `background`, `surface`, `surface_raised`, `text`, `muted`, `primary`, `secondary`, `accent`, `border`. Допускается `#RRGGBB` или `#RRGGBBAA`; остальные форматы запрещены.
- `activity.daily` содержит по одной записи на каждый день выбранного года. `covered=true` — день обработан полностью; `covered=false` — данные за день частичные, поэтому счётчики нельзя трактовать как полный итог.
- `activity.monthly` — 12 элементов; `by_hour` — 24 элемента с часами 0–23; `by_weekday` — 7 элементов с ISO-нумерацией (понедельник=1, воскресенье=7).
- `people.top_contacts` отсортирован по `total` по убыванию; `groups.top_groups` — по `user_messages` по убыванию. Максимум 10 строк в каждом списке.
- `null` означает, что значение неизвестно/недоступно; `0` означает достоверно измеренный ноль; `[]` означает отсутствие элементов в списке.
- `theme.colors` уже рассчитан Python-приложением. HTML не вычисляет автоматическую палитру заново, а только применяет переданные значения.
- Тема внутри HTML может переключаться между встроенными палитрами, но исходная статистика при этом не изменяется.

## 11. Технические критерии готовности лендинга

Лендинг считается готовым, когда:
1. `Year-Review.html` работает как один файл без сервера и интернет-соединения.
2. В него можно безопасно встроить JSON из Python-приложения.
3. Все разделы читают данные из JSON; демонстрационные значения не остаются в production.
4. Отсутствующие данные не превращаются в ложные нули.
5. Автоматическая тема и все ручные палитры работают.
6. На узком экране нет горизонтального переполнения.
7. Анонимизация соблюдается.
8. В HTML отсутствуют секреты, сообщения, телефоны и Telegram ID.
9. `window.print()` обеспечивает приемлемую печатную/PDF-версию.
10. Ошибочный JSON приводит к понятному сообщению, а не к сломанной странице.
11. HTML проверен в Chrome/Edge, Firefox, Safari и Android Chrome (или актуальном системном браузере).
12. Файл сохраняет работоспособность в локальном file:// режиме и не зависит от контейнера, из которого он был экспортирован.

## 12. Что не входит в задачу лендинга

- Авторизация Telegram.
- Сбор сообщений и запросы к Telegram API.
- Хранение `.session`.
- Расчёт исходной статистики.
- Серверная часть, база данных или пользовательские аккаунты.
- Отправка отчёта или статистики разработчику.

Эти задачи относятся к Python-приложению и описаны в отдельном документе `TeleYear_Project_Spec.md`.
