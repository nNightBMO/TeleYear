import asyncio
import contextlib
import math
from datetime import timezone

from telethon import errors

from .core import PrivateStats, classify, year_bounds

# Сколько ждём ответа Telegram на один запрос, прежде чем переподключиться.
REQUEST_TIMEOUT = 60
# Сколько подряд таймаутов сети считаем фатальной ошибкой.
MAX_TIMEOUTS = 3
RETRY_DELAY = 1.0
# Как часто обновлять прогресс внутри одного большого диалога.
PROGRESS_INTERVAL = 0.4


def media_of(m):
    for attr, key in (("sticker", "stickers"), ("gif", "gifs"),
                      ("video_note", "video_messages"), ("voice", "voice_messages"),
                      ("photo", "photos"), ("video", "videos"), ("document", "files")):
        if getattr(m, attr):
            return key


async def _next_or_cancel(iterator, cancel, timeout):
    """Получает следующий элемент, реагируя на отмену и зависшую сеть."""
    next_task = asyncio.ensure_future(iterator.__anext__())
    cancel_task = asyncio.ensure_future(cancel.wait())
    try:
        done, _ = await asyncio.wait(
            (next_task, cancel_task),
            timeout=timeout,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if cancel_task in done and cancel.is_set():
            next_task.cancel()
            with contextlib.suppress(BaseException):
                await next_task
            raise asyncio.CancelledError
        if next_task not in done:
            next_task.cancel()
            with contextlib.suppress(BaseException):
                await next_task
            raise asyncio.TimeoutError
        return next_task.result()
    finally:
        if not cancel_task.done():
            cancel_task.cancel()
            with contextlib.suppress(BaseException):
                await cancel_task


async def _sleep_cancelable(seconds, cancel, on_tick=None):
    """Спит, но позволяет отменить ожидание и обновляет обратный отсчёт."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + max(float(seconds), 1.0)
    while True:
        if cancel.is_set():
            raise asyncio.CancelledError
        remaining = deadline - loop.time()
        if remaining <= 0:
            return
        if on_tick is not None:
            on_tick(max(1, math.ceil(remaining)))
        try:
            await asyncio.wait_for(cancel.wait(), timeout=min(remaining, 1.0))
            raise asyncio.CancelledError
        except asyncio.TimeoutError:
            pass


async def _flood_wait(seconds, cancel, on_tick):
    await _sleep_cancelable(seconds, cancel, on_tick)


async def _load_dialogs(client, me, cancel, on_note):
    dialogs = {"private": [], "group": []}
    warnings = []
    seen = set()
    timeouts = 0
    while True:
        if cancel.is_set():
            raise asyncio.CancelledError
        iterator = client.iter_dialogs().__aiter__()
        try:
            while True:
                try:
                    d = await _next_or_cancel(iterator, cancel, REQUEST_TIMEOUT)
                except StopAsyncIteration:
                    return dialogs, warnings
                except asyncio.TimeoutError:
                    timeouts += 1
                    if timeouts >= MAX_TIMEOUTS:
                        raise ConnectionError(
                            "Telegram не отвечает. Проверьте интернет и попробуйте снова."
                        )
                    on_note("Сеть не отвечает, пробуем ещё раз…")
                    await _sleep_cancelable(RETRY_DELAY, cancel)
                    break
                timeouts = 0
                key = (type(d.entity).__name__, getattr(d, "id", None))
                if key[1] is not None:
                    if key in seen:
                        continue
                    seen.add(key)
                kind = classify(d.entity, me.id)
                if kind in dialogs:
                    dialogs[kind].append(d)
                elif kind == "unknown":
                    warnings.append("Пропущен диалог неизвестного типа")
            continue
        except errors.FloodError as e:
            seconds = max(int(getattr(e, "seconds", 0) or 1), 1)

            def tick(remaining):
                on_note(f"Telegram просит подождать: {remaining} с…")

            await _flood_wait(seconds, cancel, tick)
            on_note("Загружаем список чатов…")
            continue


async def _scan_dialog(client, d, kind, start, end, stats, cancel, report):
    """Читает один диалог с докачкой и корректной обработкой FloodWait.

    report(processed, note=None) вызывается по мере чтения сообщений.
    """
    sent = total = 0
    last_id = 0
    timeouts = 0
    loop = asyncio.get_running_loop()
    last_report = 0.0
    while True:
        if cancel.is_set():
            raise asyncio.CancelledError
        if last_id:
            iterator = client.iter_messages(d.entity, offset_id=last_id).__aiter__()
        else:
            iterator = client.iter_messages(
                d.entity, offset_date=end.astimezone(timezone.utc)
            ).__aiter__()
        try:
            while True:
                if cancel.is_set():
                    raise asyncio.CancelledError
                try:
                    m = await _next_or_cancel(iterator, cancel, REQUEST_TIMEOUT)
                except StopAsyncIteration:
                    return sent, total, True
                except asyncio.TimeoutError:
                    timeouts += 1
                    if timeouts >= MAX_TIMEOUTS:
                        raise ConnectionError(
                            "Telegram не отвечает. Проверьте интернет и попробуйте снова."
                        )
                    report(total, "Сеть не отвечает, пробуем ещё раз…")
                    await _sleep_cancelable(RETRY_DELAY, cancel)
                    break
                timeouts = 0
                # Защита от повторной выдачи последнего сообщения при докачке.
                if last_id and m.id >= last_id:
                    continue
                last_id = m.id
                if m.date < start:
                    return sent, total, True
                if m.action or m.date >= end:
                    continue
                total += 1
                sent += bool(m.out)
                if kind == "private":
                    stats.add(d.id, d.name, m.date, m.out, m.raw_text or "",
                              media_of(m), m.file.duration if m.voice else None)
                now = loop.time()
                if total % 50 == 0 or now - last_report >= PROGRESS_INTERVAL:
                    last_report = now
                    report(total)
            # Таймаут сети — пересоздаём итератор с последнего прочитанного id.
            continue
        except errors.FloodError as e:
            seconds = max(int(getattr(e, "seconds", 0) or 1), 1)

            def tick(remaining):
                report(total, f"Telegram просит подождать: {remaining} с…")

            await _flood_wait(seconds, cancel, tick)
            report(total, "Продолжаем сбор…")
            continue
        except (asyncio.CancelledError, ConnectionError, errors.UnauthorizedError):
            raise
        except (errors.RPCError, ValueError):
            return sent, total, False


async def collect(client, year, tz, on_progress, cancel):
    me = await client.get_me()
    start, end = year_bounds(year, tz)
    stats, groups, warnings = PrivateStats(tz), [], []

    def note_for_list(text):
        on_progress("list", 0, 0, 0, text)

    note_for_list("Загружаем список чатов…")
    dialogs, dialog_warnings = await _load_dialogs(client, me, cancel, note_for_list)
    warnings.extend(dialog_warnings)

    done = {"private": 0, "group": 0}
    failed = {"private": 0, "group": 0}
    count = {"private": 0, "group": 0}
    for kind in ("private", "group"):  # сначала личные
        total_dialogs = len(dialogs[kind])
        for i, d in enumerate(dialogs[kind], 1):
            base = sum(count.values())

            def report(processed, note=None, _kind=kind, _i=i,
                       _total=total_dialogs, _base=base):
                on_progress(_kind, _i, _total, _base + processed, note)

            report(0)
            sent, total, ok = await _scan_dialog(
                client, d, kind, start, end, stats, cancel, report
            )
            if not ok:
                failed[kind] += 1
                warnings.append("Один из диалогов прочитан не полностью")
            done[kind] += 1
            count[kind] += total
            if kind == "group":
                groups.append({"name": d.name, "sent": sent,
                               "total": total if ok else None})
    status = {k: "partial" if failed[k] else "complete" for k in failed}
    cov = {"status": "partial" if any(failed.values()) else "complete",
           "private_status": status["private"], "groups_status": status["group"],
           "private_dialogs_scanned": done["private"],
           "private_dialogs_failed": failed["private"],
           "group_dialogs_scanned": done["group"],
           "group_dialogs_failed": failed["group"],
           "private_messages_in_year": count["private"],
           "group_messages_in_year": count["group"], "warnings": warnings}
    return stats, groups, cov, me
