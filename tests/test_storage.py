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


def test_android_fallback_reports_error_reason(tmp_path, monkeypatch):
    src = tmp_path / "Year-Review.html"
    src.write_text("<html>report</html>", encoding="utf-8")
    data_dir = tmp_path / "data"

    def fail_media_store(_source):
        raise OSError("media boom")

    def fail_direct(_source):
        raise OSError("direct boom")

    monkeypatch.setattr("teleyear.storage._save_android", fail_media_store)
    monkeypatch.setattr("teleyear.storage._save_android_direct", fail_direct)

    saved = save_report(src, android=True, data_dir=data_dir)

    assert saved.fallback
    assert saved.local_path == (data_dir / "export" / "Year-Review.html").resolve()
    assert "media boom" in saved.error
    assert "direct boom" in saved.error


def test_android_open_falls_back_to_local_server(tmp_path, monkeypatch):
    from teleyear.storage import SavedReport

    src = tmp_path / "Year-Review.html"
    src.write_text("<html>ok</html>", encoding="utf-8")
    saved = SavedReport(
        display_path="Downloads/TeleYear/Year-Review.html",
        local_path=src,
        android_uri=object(),
    )
    opened = []

    def fail_uri(*args, **kwargs):
        raise OSError("viewer failed")

    monkeypatch.setattr("teleyear.storage._android_start_view", fail_uri)
    monkeypatch.setattr(
        "teleyear.storage._serve_local_report",
        lambda path: "http://127.0.0.1:9999/report",
    )

    open_saved_report(saved, android_launcher=opened.append)

    assert opened == ["http://127.0.0.1:9999/report"]


def test_local_server_serves_only_secret_report_url(tmp_path):
    import urllib.error
    import urllib.request

    from teleyear.storage import _ANDROID_VIEW_SERVERS, _serve_local_report

    src = tmp_path / "Year-Review.html"
    src.write_text("<html>secret</html>", encoding="utf-8")
    url = _serve_local_report(src)
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            assert response.status == 200
            assert response.read() == b"<html>secret</html>"
        bad = url.rsplit("/", 1)[0] + "/wrong"
        try:
            urllib.request.urlopen(bad, timeout=5)
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("посторонний URL должен возвращать 404")
    finally:
        for server in list(_ANDROID_VIEW_SERVERS):
            server.shutdown()
            server.server_close()
        _ANDROID_VIEW_SERVERS.clear()
