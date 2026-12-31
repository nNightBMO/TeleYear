"""Классификация диалогов и потоковая аналитика (без Telethon и UI)."""
import colorsys
import os
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import emoji

MEDIA = ("photos", "videos", "voice_messages", "video_messages", "files", "stickers", "gifs")

def classify(entity, me_id):
    name = type(entity).__name__
    if name == "User":
        if entity.is_self or entity.id == me_id:
            return "saved"
        return "bot" if entity.bot else "private"
    if name == "Chat":
        return "group"
    if name == "Channel":
        if entity.broadcast:
            return "channel"
        return "group" if entity.megagroup else "unknown"
    return "unknown"

def normalize_timezone(tz):
    key = (tz or "").strip()
    if not key:
        raise ValueError("Не указан часовой пояс. Например: Europe/Moscow, Asia/Tashkent или UTC")
    try:
        ZoneInfo(key)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError(
            f"Неизвестный часовой пояс «{key}». Пример: Europe/Moscow, Asia/Tashkent или UTC"
        ) from None
    return key

def local_timezone():
    candidates = []
    env_tz = (os.environ.get("TZ") or "").strip().lstrip(":")
    if env_tz:
        candidates.append(env_tz)
    try:
        resolved = Path("/etc/localtime").resolve()
        parts = resolved.parts
        if "zoneinfo" in parts:
            idx = parts.index("zoneinfo")
            if idx + 1 < len(parts):
                candidates.append("/".join(parts[idx + 1:]))
    except OSError:
        pass
    local = datetime.now().astimezone().tzinfo
    key = getattr(local, "key", None)
    if key:
        candidates.append(key)
    for candidate in candidates:
        try:
            return normalize_timezone(candidate)
        except ValueError:
            continue
    return "UTC"

def year_bounds(year, tz):
    z = ZoneInfo(normalize_timezone(tz))
    return datetime(year, 1, 1, tzinfo=z), datetime(year + 1, 1, 1, tzinfo=z)

class PrivateStats:
    def __init__(self, tz):
        self.tz = ZoneInfo(normalize_timezone(tz))
        self.sent, self.received = Counter(), Counter()  # по датам
        self.hours, self.emojis, self.media = Counter(), Counter(), Counter()
        self.people = {}  # peer -> [name, sent, received]
        self.times, self.chars, self.longest, self.night = [], 0, 0, 0

    def add(self, peer, name, when, out, text="", media=None, duration=None):
        local = when.astimezone(self.tz)
        person = self.people.setdefault(peer, [name, 0, 0])
        person[1 if out else 2] += 1
        (self.sent if out else self.received)[local.date()] += 1
        if not out:
            return
        self.hours[local.hour] += 1
        self.night += local.hour < 6
        self.times.append(when.timestamp())
        self.chars += len(text)
        self.longest = max(self.longest, len(text))
        self.emojis.update(e["emoji"] for e in emoji.emoji_list(text))
        if media:
            self.media[media] += 1
            if media == "voice_messages":
                self.media["voice_known"] += duration is not None
                self.media["voice_seconds"] += duration or 0

    def burst(self):
        times, left, best = sorted(self.times), 0, 0
        for right, t in enumerate(times):
            while t - times[left] >= 3600:
                left += 1
            best = max(best, right - left + 1)
        return best

def theme(p, group_sent, days_in_year):
    sent = sum(p.sent.values())
    share = lambda n: n / sent if sent else 0
    night = share(p.night)
    media = share(sum(p.media[k] for k in MEDIA))
    weekend = share(sum(n for d, n in p.sent.items() if d.isoweekday() > 5))
    groups = group_sent / (sent + group_sent) if sent + group_sent else 0
    h = (205 + 105 * night + 85 * media + 65 * groups + 45 * weekend) % 360
    s = min(max(48 + 24 * media + 12 * night, 48), 82)

    def hx(hue, sat, light):
        rgb = colorsys.hls_to_rgb((hue % 360) / 360, light / 100, sat / 100)
        return "#" + "".join(f"{round(c * 255):02X}" for c in rgb)

    return {"mode": "auto", "palette_id": "auto", "label": "Авто", "colors": {
        "background": hx(h, 28, 8), "surface": hx(h, 28, 12),
        "surface_raised": hx(h, 30, 17), "text": hx(h, 18, 96),
        "muted": hx(h, 14, 72), "primary": hx(h, s, 68),
        "secondary": hx(h + 32, max(s - 8, 40), 65),
        "accent": hx(h + 68, s, 70), "border": "#FFFFFF1A"}}

def build_report(year, tz, p, groups, cov, anonymize=True, my_name=None):
    days = [date(year, 1, 1) + timedelta(i)
            for i in range((date(year + 1, 1, 1) - date(year, 1, 1)).days)]
    today = datetime.now(p.tz).date()
    ok = not cov["private_dialogs_failed"]
    daily = [{"date": d.isoformat(), "sent": p.sent[d], "received": p.received[d],
              "covered": ok and d <= today} for d in days]
    monthly = [{"month": f"{year}-{m:02}",
                "sent": sum(n for d, n in p.sent.items() if d.month == m),
                "received": sum(n for d, n in p.received.items() if d.month == m)}
               for m in range(1, 13)]
    active = [d for d in days if p.sent[d]]
    streak = best = 0
    for d in days:
        streak = streak + 1 if p.sent[d] else 0
        best = max(best, streak)
    top_day = max(active, key=p.sent.__getitem__, default=None)
    top_hour = max(range(24), key=p.hours.__getitem__) if active else None

    ranked = sorted(p.people.values(), key=lambda x: (-x[1] - x[2], x[0]))[:10]
    top_groups = sorted((g for g in groups if g["sent"]),
                        key=lambda g: (-g["sent"], g["name"]))
    group_sent = sum(g["sent"] for g in top_groups)
    voice_ok = p.media["voice_messages"] == p.media["voice_known"]

    return {
        "schema_version": "1.1",
        "app": {"name": "TeleYear", "year": year, "timezone": tz,
                "generated_at": datetime.now(p.tz).isoformat(timespec="seconds")},
        "profile": {"display_name": None if anonymize else my_name,
                    "anonymized": anonymize},
        "coverage": cov,
        "overview": {
            "messages_sent": sum(p.sent.values()),
            "messages_received": sum(p.received.values()),
            "active_days": len(active),
            "active_private_chats": len(p.people),
            "unique_private_contacts": len(p.people),
            "total_characters_sent": p.chars},
        "activity": {
            "daily": daily, "monthly": monthly,
            "by_hour": [{"hour": h, "sent": p.hours[h]} for h in range(24)],
            "by_weekday": [{"weekday": w, "sent": sum(
                n for d, n in p.sent.items() if d.isoweekday() == w)}
                for w in range(1, 8)],
            "records": {
                "most_active_day": top_day and {
                    "date": top_day.isoformat(), "sent": p.sent[top_day]},
                "most_active_hour": None if top_hour is None else {
                    "hour": top_hour, "sent": p.hours[top_hour]},
                "longest_active_streak_days": best}},
        "people": {"top_contacts": [
            {"label": f"Собеседник {i}" if anonymize else n,
             "sent": s, "received": r, "total": s + r}
            for i, (n, s, r) in enumerate(ranked, 1)]},
        "groups": {
            "active_count": len(top_groups), "user_messages_total": group_sent,
            "top_groups": [
                {"label": f"Группа {i}" if anonymize else g["name"],
                 "user_messages": g["sent"], "total_messages": g["total"]}
                for i, g in enumerate(top_groups[:10], 1)]},
        "media": {**{k: p.media[k] for k in MEDIA},
                  "voice_duration_seconds": p.media["voice_seconds"] if voice_ok else None},
        "language": {"top_emojis": [
            {"emoji": e, "count": n} for e, n in
            sorted(p.emojis.items(), key=lambda x: (-x[1], x[0]))[:10]]},
        "records": {"longest_message_characters": p.longest,
                    "max_sent_messages_in_hour": p.burst(),
                    "longest_conversation_session_messages": None},
        "theme": theme(p, group_sent, len(days)),
    }

KEYS = ("background", "surface", "surface_raised", "text", "muted",
        "primary", "secondary", "accent", "border")
PALETTES = {
    "midnight": "0B1020 141B2E 1B2540 F5F7FF A9B2C7 8B7CFF 42D6CC FF936F FFFFFF1A",
    "ocean": "071923 0D2634 13384A EAFBFF 9CBBC5 36B7D5 58E0C1 70A7FF FFFFFF1A",
    "sunset": "1D101A 2A1724 3A2030 FFF4F0 D1AEB8 FF806E F6B65B D88BFF FFFFFF1A",
    "forest": "0D1915 14251E 1B3429 EEF8F1 A7C1B0 71C99A A8D76A E8B56A FFFFFF1A",
    "mono": "111111 1B1B1B 292929 F4F4F4 B6B6B6 FFFFFF BDBDBD 888888 FFFFFF24",
    "light": "F5F7FA FFFFFF EDF1F7 172033 647084 5856D6 128C88 E06C4F 18233A1A"}

def apply_palette(auto, choice):
    """choice: "auto", имя палитры или свой цвет #RRGGBB."""
    if choice == "auto":
        return auto
    if choice in PALETTES:
        colors = dict(zip(KEYS, ("#" + c for c in PALETTES[choice].split())))
        return {"mode": "preset", "palette_id": choice,
                "label": choice.title(), "colors": colors}
    if len(choice) != 7 or choice[0] != "#":
        raise ValueError("Цвет нужен в формате #RRGGBB")
    hue = colorsys.rgb_to_hls(*(int(choice[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0]

    def hx(shift, sat, light):
        rgb = colorsys.hls_to_rgb((hue + shift / 360) % 1, light, sat)
        return "#" + "".join(f"{round(c * 255):02X}" for c in rgb)

    values = (hx(0, .28, .08), hx(0, .28, .12), hx(0, .30, .17), hx(0, .18, .96),
              hx(0, .14, .72), choice.upper(), hx(32, .60, .65), hx(68, .65, .70),
              "#FFFFFF1A")
    return {"mode": "custom", "palette_id": "custom", "label": "Свой цвет",
            "colors": dict(zip(KEYS, values))}
