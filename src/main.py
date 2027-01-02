import asyncio, json, os
from datetime import date
from pathlib import Path

import flet as ft
from telethon import TelegramClient, errors

from teleyear.app_keys import API_HASH, API_ID
from teleyear.collector import collect
from teleyear.core import PALETTES, apply_palette, build_report, local_timezone, year_bounds
from teleyear.html_generator import generate, validate
from teleyear.storage import REPORT_NAME, open_saved_report, save_report

DATA = Path(os.getenv("FLET_APP_STORAGE_DATA") or Path.home() / ".teleyear")
SESSION = DATA / "session"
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
            except errors.FloodError as x:
                say(f"Telegram просит подождать {x.seconds} с")
            except asyncio.CancelledError:
                say("Сбор отменён")
            except Exception as x:
                say(f"Ошибка: {type(x).__name__}. {x if isinstance(x, (ValueError, OSError)) else ''}")
            e.control.disabled = False
            page.update()
        return ft.FilledButton(label, on_click=click)

    # --- старт ---
    def welcome():
        async def start():
            if not API_ID or not API_HASH:
                raise ValueError("Сборка без ключа приложения, обратитесь к разработчику")
            # FloodWait обрабатываем сами в collector.py: с обратным отсчётом,
            # обновлением прогресса, отменой и докачкой диалога с места паузы.
            client = TelegramClient(str(SESSION), API_ID, API_HASH,
                                    flood_sleep_threshold=0)
            await client.connect()
            state["client"] = client
            if await client.is_user_authorized():
                settings()
            else:
                phone_step()

        show(ft.Text("TeleYear", size=28),
             ft.Text("Ваши итоги года в Telegram. Всё считается на вашем устройстве."),
             button("Войти по номеру телефона", start))

    # --- вход ---
    def phone_step():
        phone = ft.TextField(label="Номер телефона", hint_text="+998 90 123 45 67")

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
        tz = ft.TextField(label="Часовой пояс", value=local_timezone(),
                          hint_text="Например, Europe/Moscow")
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

            def progress(kind, i, total, messages, note=None):
                if kind == "list":
                    text = note or "Загружаем список чатов…"
                else:
                    label = "Личные чаты" if kind == "private" else "Группы"
                    shown = f"{messages:,}".replace(",", " ")
                    text = f"{label}: {i} из {total}. Сообщений: {shown}"
                    if note:
                        text += f"\n{note}"
                say(text)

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
            welcome()

        show(ft.Text("Настройки отчёта", size=24), year, tz, anonymous, palette, color,
             button("Собрать итоги", run), button("Выйти из аккаунта", logout))

    def result(data):
        staging_dir = DATA / "export"
        staging_dir.mkdir(parents=True, exist_ok=True)
        if TEMPLATE.exists():
            staging = Path(generate(data, TEMPLATE, staging_dir / REPORT_NAME))
        else:
            staging = staging_dir / "report.json"
            staging.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        saved = save_report(staging, data_dir=DATA)
        if saved.local_path is None or saved.local_path.resolve() != staging.resolve():
            try:
                staging.unlink()
            except OSError:
                pass

        async def open_report():
            open_saved_report(saved, android_launcher=page.launch_url)

        async def back():
            settings()

        o = data["overview"]
        partial = data["coverage"]["status"] != "complete"
        label = ("Не удалось сохранить в Загрузки. Файл сохранён в:"
                 if saved.fallback else "Файл сохранён в Загрузки:")
        if saved.fallback and saved.error:
            label += f"\nПричина: {saved.error}"
        show(ft.Text("Готово", size=24),
             ft.Text(f"Отправлено: {o['messages_sent']}\nПолучено: {o['messages_received']}\n"
                     f"Активных дней: {o['active_days']}"),
             ft.Text("Внимание: часть истории не прочитана" if partial else ""),
             ft.Text(f"{label}\n{saved.display_path}", selectable=True),
             button("Открыть отчёт", open_report), button("Новый отчёт", back))

    welcome()

ft.app(target=main)
