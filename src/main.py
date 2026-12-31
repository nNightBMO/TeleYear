import asyncio, json, os, webbrowser
from datetime import date
from pathlib import Path

import flet as ft
from telethon import TelegramClient, errors

from teleyear.collector import collect
from teleyear.core import PALETTES, apply_palette, build_report, year_bounds
from teleyear.html_generator import generate, validate

DATA = Path(os.getenv("FLET_APP_STORAGE_DATA") or Path.home() / ".teleyear")
CREDS, SESSION = DATA / "credentials.json", DATA / "session"
TEMPLATE = Path(__file__).parent / "assets" / "Year-Review.html"

def main(page: ft.Page):
    page.title, page.scroll, page.padding = "TeleYear", "auto", 24
    DATA.mkdir(parents=True, exist_ok=True)
    state = {"client": None, "phone": "", "hash": None}
    cancel = asyncio.Event()
    status = ft.Text(selectable=True)

    def show(*controls):
        page.controls = [ft.SafeArea(ft.Column([*controls, status], spacing=14))]
        page.update()

    def say(text):
        status.value = text
        page.update()

    def button(label, action):
        async def click(e):
            e.control.disabled = True
            say("")
            try:
                await action()
            except errors.FloodWaitError as x:
                say(f"Telegram просит подождать {x.seconds} с")
            except asyncio.CancelledError:
                say("Сбор отменён")
            except Exception as x:
                say(f"Ошибка: {type(x).__name__}. {x if isinstance(x, (ValueError, OSError)) else ''}")
            e.control.disabled = False
            page.update()
        return ft.FilledButton(label, on_click=click)

    # --- ключи ---
    def credentials():
        saved = json.loads(CREDS.read_text()) if CREDS.exists() else {}
        api_id = ft.TextField(label="API ID", value=str(saved.get("id", "")))
        api_hash = ft.TextField(label="API Hash", value=saved.get("hash", ""),
                                password=True, can_reveal_password=True)

        async def connect():
            number, key = int(api_id.value), api_hash.value.strip()
            if not key:
                raise ValueError("Введите API Hash")
            client = TelegramClient(str(SESSION), number, key, flood_sleep_threshold=3600)
            await client.connect()
            CREDS.write_text(json.dumps({"id": number, "hash": key}))
            os.chmod(CREDS, 0o600)
            state["client"] = client
            if await client.is_user_authorized():
                settings()
            else:
                phone_step()

        async def forget():
            CREDS.unlink(missing_ok=True)
            credentials()

        show(ft.Text("Подключение Telegram", size=24),
             ft.Text("Получите свои ключи на https://my.telegram.org/apps", selectable=True),
             api_id, api_hash, button("Подключить Telegram", connect),
             button("Удалить сохранённые ключи", forget))

    # --- вход ---
    def phone_step():
        phone = ft.TextField(label="Телефон с кодом страны")

        async def send():
            state["phone"] = phone.value.strip()
            sent = await state["client"].send_code_request(state["phone"])
            state["hash"] = sent.phone_code_hash
            code_step()

        show(phone, button("Получить код", send))

    def code_step():
        code = ft.TextField(label="Код из Telegram")

        async def sign():
            try:
                await state["client"].sign_in(state["phone"], code.value.strip(),
                                              phone_code_hash=state["hash"])
            except errors.SessionPasswordNeededError:
                return password_step()
            settings()

        show(code, button("Войти", sign))

    def password_step():
        password = ft.TextField(label="Облачный пароль (2FA)", password=True)

        async def sign():
            value, password.value = password.value, ""
            await state["client"].sign_in(password=value)
            settings()

        show(password, button("Подтвердить", sign))

    # --- настройки и сбор ---
    def settings():
        year = ft.TextField(label="Год", value=str(date.today().year))
        tz = ft.TextField(label="Часовой пояс", hint_text="Например, Asia/Tashkent")
        anonymous = ft.Switch(label="Скрыть имена", value=True)
        palette = ft.Dropdown(label="Тема", value="auto", options=[
            ft.dropdown.Option(k) for k in ("auto", *PALETTES, "custom")])
        color = ft.TextField(label="Свой цвет (для custom)", hint_text="#8B7CFF")

        async def run():
            y, zone = int(year.value), tz.value.strip()
            year_bounds(y, zone)
            choice = color.value.strip() if palette.value == "custom" else palette.value
            apply_palette({}, choice)  # проверка цвета до долгого сбора
            cancel.clear()

            async def stop():
                cancel.set()

            def progress(kind, i, total, messages):
                label = "Личные чаты" if kind == "private" else "Группы"
                say(f"{label}: {i} из {total}. Сообщений: {messages}")

            client = state["client"]
            show(ft.Text("Собираем итоги…", size=24), ft.ProgressRing(),
                 button("Отменить", stop))
            try:
                stats, groups, cov, me = await collect(client, y, zone, progress, cancel)
                data = build_report(y, zone, stats, groups, cov,
                                    anonymous.value, me.first_name)
                data["theme"] = apply_palette(data["theme"], choice)
                validate(data)
                result(data)
            except BaseException:
                settings()
                raise

        async def logout():
            await state["client"].log_out()
            state["client"] = None
            credentials()

        show(ft.Text("Настройки отчёта", size=24), year, tz, anonymous, palette, color,
             button("Собрать итоги", run), button("Выйти из аккаунта", logout))

    def result(data):
        folder = Path.home() / "Documents" / "TeleYear"
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            folder = DATA / "export"
            folder.mkdir(exist_ok=True)
        if TEMPLATE.exists():
            path = Path(generate(data, TEMPLATE, folder / "Year-Review.html"))
        else:
            path = folder / "report.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        async def open_report():
            webbrowser.open(path.resolve().as_uri())

        async def back():
            settings()

        o = data["overview"]
        partial = data["coverage"]["status"] != "complete"
        show(ft.Text("Готово", size=24),
             ft.Text(f"Отправлено: {o['messages_sent']}\nПолучено: {o['messages_received']}\n"
                     f"Активных дней: {o['active_days']}"),
             ft.Text("Внимание: часть истории не прочитана" if partial else ""),
             ft.Text(f"Файл: {path}", selectable=True),
             button("Открыть отчёт", open_report), button("Новый отчёт", back))

    credentials()

ft.app(target=main)
