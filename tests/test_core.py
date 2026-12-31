from datetime import datetime, timezone
from types import SimpleNamespace as NS
import pytest
from teleyear.core import (PrivateStats, apply_palette, build_report, classify,
                           local_timezone, normalize_timezone, year_bounds)
from teleyear.html_generator import generate, validate

def test_classify():
    User = type("User", (NS,), {})
    Channel = type("Channel", (NS,), {})
    assert classify(User(id=1, is_self=True, bot=False), 1) == "saved"
    assert classify(User(id=2, is_self=False, bot=True), 1) == "bot"
    assert classify(Channel(broadcast=True, megagroup=False), 1) == "channel"

def test_groups_do_not_affect_overview():
    p = PrivateStats("UTC")
    p.add(1, "A", datetime(2024, 3, 1, tzinfo=timezone.utc), True, "hi 🙂")
    r = build_report(2024, "UTC", p, [{"name": "G", "sent": 9, "total": 20}],
                     {"private_dialogs_failed": 0})
    assert r["overview"]["messages_sent"] == 1
    assert r["groups"]["user_messages_total"] == 9
    assert len(r["activity"]["daily"]) == 366

def test_html_escaping(tmp_path):
    t = tmp_path / "t.html"
    t.write_text("<script>__YEAR_REVIEW_DATA_JSON__</script>", encoding="utf-8")
    out = generate({"x": "</script>"}, t, tmp_path / "o.html")
    assert open(out, encoding="utf-8").read().count("</script>") == 1
    t.write_text("none", encoding="utf-8")
    with pytest.raises(ValueError):
        generate({}, t, tmp_path / "o.html")

def test_timezone_validation_and_default():
    assert normalize_timezone(" UTC ") == "UTC"
    assert normalize_timezone("Europe/Moscow") == "Europe/Moscow"
    with pytest.raises(ValueError, match="часовой пояс"):
        normalize_timezone("")
    with pytest.raises(ValueError, match="Неизвестный часовой пояс"):
        normalize_timezone("Неправильный/Пояс")
    assert local_timezone()
    year_bounds(2024, local_timezone())

def test_schema():
    keys = ["private_dialogs_scanned", "private_dialogs_failed", "group_dialogs_scanned",
            "group_dialogs_failed", "private_messages_in_year", "group_messages_in_year"]
    cov = {**dict.fromkeys(keys, 0), "status": "complete", "private_status": "complete",
           "groups_status": "complete", "warnings": []}
    for palette in ("auto", "ocean", "#FF0000"):
        r = build_report(2024, "UTC", PrivateStats("UTC"), [], cov)
        r["theme"] = apply_palette(r["theme"], palette)
        validate(r)
