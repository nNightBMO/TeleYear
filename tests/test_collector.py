import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace as NS

from telethon import errors

from teleyear import collector
from teleyear.collector import collect


class User(NS):
    pass


class Channel(NS):
    pass


class Message(NS):
    pass


class Dialog(NS):
    pass


def message(mid, day, out=False):
    return Message(
        id=mid,
        date=datetime(2024, 6, day, 12, tzinfo=timezone.utc),
        action=None,
        out=out,
        raw_text="hello",
        voice=None,
        sticker=None,
        gif=None,
        video_note=None,
        photo=None,
        video=None,
        document=None,
    )


class FakeClient:
    def __init__(self, dialogs, messages, flood=None):
        self.dialogs = dialogs
        self.messages = messages
        self.flood = flood  # (chat_id, after_n, seconds)
        self.flood_fired = False
        self.offsets = []

    async def get_me(self):
        return User(id=1, is_self=False, bot=False, first_name="Me")

    def iter_dialogs(self):
        items = list(self.dialogs)

        class It:
            def __init__(self):
                self.i = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self.i >= len(items):
                    raise StopAsyncIteration
                item = items[self.i]
                self.i += 1
                return item

        return It()

    def iter_messages(self, entity, offset_date=None, offset_id=0):
        self.offsets.append((entity.id, offset_id))
        items = [m for m in self.messages[entity.id] if not offset_id or m.id < offset_id]
        client = self
        items = list(reversed(items))

        class It:
            def __init__(self):
                self.i = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                if (client.flood and not client.flood_fired
                        and entity.id == client.flood[0]
                        and self.i == client.flood[1]):
                    client.flood_fired = True
                    raise errors.FloodWaitError(request=None, capture=client.flood[2])
                if self.i >= len(items):
                    raise StopAsyncIteration
                item = items[self.i]
                self.i += 1
                return item

        return It()


def test_collect_handles_flood_wait_and_resumes_dialog(monkeypatch):
    private = User(id=10, is_self=False, bot=False)
    group = Channel(id=20, broadcast=False, megagroup=True)
    dialogs = [
        Dialog(id=10, name="Аня", entity=private),
        Dialog(id=20, name="Группа", entity=group),
    ]
    chat_messages = {
        10: [message(i, i, out=(i <= 3)) for i in range(1, 6)],
        20: [message(i, i, out=(i == 1)) for i in range(1, 4)],
    }
    client = FakeClient(dialogs, chat_messages, flood=(10, 2, 7))
    events = []
    waits = []

    async def fake_flood_wait(seconds, cancel, on_tick):
        waits.append(seconds)
        on_tick(seconds)

    monkeypatch.setattr(collector, "_flood_wait", fake_flood_wait)
    cancel = asyncio.Event()

    def progress(kind, i, total, messages, note=None):
        events.append((kind, i, total, messages, note))

    stats, groups, cov, me = asyncio.run(
        collect(client, 2024, "UTC", progress, cancel)
    )

    assert waits == [7]
    assert any(note and "7 с" in note for _, _, _, _, note in events)
    # После паузы диалог продолжился с последнего прочитанного сообщения.
    assert client.offsets[:2] == [(10, 0), (10, 4)]
    assert cov["status"] == "complete"
    assert cov["private_messages_in_year"] == 5
    assert cov["group_messages_in_year"] == 3
    assert groups == [{"name": "Группа", "sent": 1, "total": 3}]
    assert sum(stats.sent.values()) == 3
    assert sum(stats.received.values()) == 2


def test_collect_reports_progress_inside_large_dialog(monkeypatch):
    group = Channel(id=20, broadcast=False, megagroup=True)
    dialogs = [Dialog(id=20, name="Большая группа", entity=group)]
    chat_messages = {20: [message(i, 1 + (i % 28), out=True) for i in range(1, 121)]}
    client = FakeClient(dialogs, chat_messages)
    monkeypatch.setattr(collector, "PROGRESS_INTERVAL", 0)
    events = []
    cancel = asyncio.Event()

    def progress(kind, i, total, messages, note=None):
        events.append((kind, i, total, messages, note))

    _, groups, cov, _ = asyncio.run(collect(client, 2024, "UTC", progress, cancel))

    assert cov["group_messages_in_year"] == 120
    assert groups == [{"name": "Большая группа", "sent": 120, "total": 120}]
    group_events = [m for kind, _, _, m, _ in events if kind == "group"]
    assert group_events[0] == 0
    assert max(group_events) == 120
    assert len(set(group_events)) > 2


def test_flood_wait_can_be_cancelled():
    async def scenario():
        cancel = asyncio.Event()
        ticks = []

        def on_tick(remaining):
            ticks.append(remaining)
            cancel.set()

        try:
            await collector._flood_wait(60, cancel, on_tick)
        except asyncio.CancelledError:
            return ticks
        raise AssertionError("ожидание не было отменено")

    ticks = asyncio.run(scenario())
    assert ticks and ticks[0] <= 60


def test_collect_retries_after_network_timeout(monkeypatch):
    class FlakyClient(FakeClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.timeout_left = 1

        def iter_messages(self, entity, offset_date=None, offset_id=0):
            if self.timeout_left:
                self.timeout_left -= 1

                class FailIt:
                    def __aiter__(self):
                        return self

                    async def __anext__(self):
                        raise asyncio.TimeoutError

                return FailIt()
            return super().iter_messages(
                entity, offset_date=offset_date, offset_id=offset_id
            )

    private = User(id=10, is_self=False, bot=False)
    client = FlakyClient(
        [Dialog(id=10, name="Аня", entity=private)],
        {10: [message(1, 1, out=True), message(2, 2, out=False)]},
    )
    monkeypatch.setattr(collector, "RETRY_DELAY", 0)
    events = []
    cancel = asyncio.Event()

    def progress(kind, i, total, messages, note=None):
        events.append((kind, i, total, messages, note))

    _, _, cov, _ = asyncio.run(collect(client, 2024, "UTC", progress, cancel))

    assert cov["status"] == "complete"
    assert cov["private_messages_in_year"] == 2
    assert any(note and "Сеть не отвечает" in note for *_, note in events)
