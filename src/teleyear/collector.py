import asyncio
from datetime import timezone

from telethon import errors

from .core import PrivateStats, classify, year_bounds

def media_of(m):
    for attr, key in (("sticker", "stickers"), ("gif", "gifs"),
                      ("video_note", "video_messages"), ("voice", "voice_messages"),
                      ("photo", "photos"), ("video", "videos"), ("document", "files")):
        if getattr(m, attr):
            return key

async def collect(client, year, tz, on_progress, cancel):
    me = await client.get_me()
    start, end = year_bounds(year, tz)
    stats, groups, warnings = PrivateStats(tz), [], []
    dialogs = {"private": [], "group": []}
    async for d in client.iter_dialogs():
        kind = classify(d.entity, me.id)
        if kind in dialogs:
            dialogs[kind].append(d)
        elif kind == "unknown":
            warnings.append("Пропущен диалог неизвестного типа")
    done = {"private": 0, "group": 0}
    failed = {"private": 0, "group": 0}
    count = {"private": 0, "group": 0}
    for kind in ("private", "group"):  # сначала личные
        for i, d in enumerate(dialogs[kind], 1):
            on_progress(kind, i, len(dialogs[kind]), sum(count.values()))
            sent = total = 0
            try:
                async for m in client.iter_messages(d.entity, offset_date=end.astimezone(timezone.utc)):
                    if cancel.is_set():
                        raise asyncio.CancelledError
                    if m.date < start:
                        break
                    if m.action or m.date >= end:
                        continue
                    total += 1
                    sent += bool(m.out)
                    if kind == "private":
                        stats.add(d.id, d.name, m.date, m.out, m.raw_text or "",
                                  media_of(m), m.file.duration if m.voice else None)
                done[kind] += 1
                ok = True
            except (ConnectionError, errors.UnauthorizedError):
                raise
            except (errors.RPCError, ValueError):
                failed[kind] += 1
                warnings.append("Один из диалогов прочитан не полностью")
                ok = False
            count[kind] += total
            if kind == "group":
                groups.append({"name": d.name, "sent": sent, "total": total if ok else None})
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

