from pathlib import Path

from teleyear.storage import open_saved_report, save_report


def test_desktop_saves_to_downloads(tmp_path):
    src = tmp_path / "src.html"
    src.write_text("<html>ok</html>", encoding="utf-8")
    downloads = tmp_path / "Downloads"
    data_dir = tmp_path / "data"

    saved = save_report(src, android=False, downloads_root=downloads, data_dir=data_dir)

    target = downloads / "TeleYear" / "src.html"
    assert not saved.fallback
    assert saved.local_path == target.resolve()
    assert saved.display_path == str(target.resolve())
    assert target.read_text(encoding="utf-8") == "<html>ok</html>"


def test_desktop_fallback_when_downloads_unavailable(tmp_path):
    src = tmp_path / "Year-Review.html"
    src.write_text("<html>report</html>", encoding="utf-8")
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory", encoding="utf-8")
    data_dir = tmp_path / "data"

    saved = save_report(
        src, android=False, downloads_root=blocked / "Downloads", data_dir=data_dir
    )

    assert saved.fallback
    assert saved.local_path == (data_dir / "export" / "Year-Review.html").resolve()
    assert saved.local_path.read_text(encoding="utf-8") == "<html>report</html>"


def test_android_fallback_keeps_report_in_app_storage(tmp_path):
    src = tmp_path / "export" / "Year-Review.html"
    src.parent.mkdir()
    src.write_text("<html>android</html>", encoding="utf-8")
    data_dir = tmp_path / "data"

    saved = save_report(src, android=True, data_dir=data_dir)

    assert saved.fallback
    assert saved.android_uri is None
    assert saved.local_path == (data_dir / "export" / "Year-Review.html").resolve()
    assert saved.local_path.read_text(encoding="utf-8") == "<html>android</html>"


def test_open_desktop_uses_browser_uri(tmp_path, monkeypatch):
    src = tmp_path / "Year-Review.html"
    src.write_text("ok", encoding="utf-8")
    saved = save_report(
        src, android=False, downloads_root=tmp_path / "Downloads", data_dir=tmp_path
    )
    opened = []
    monkeypatch.setattr("teleyear.storage.webbrowser.open", opened.append)
    monkeypatch.delenv("FLET_PLATFORM", raising=False)

    open_saved_report(saved)

    assert opened == [saved.local_path.resolve().as_uri()]
