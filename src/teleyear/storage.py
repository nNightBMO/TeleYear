"""Сохранение и открытие итогового отчёта в общедоступной папке «Загрузки»."""
from __future__ import annotations

import os
import secrets
import shutil
import sys
import threading
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

REPORT_NAME = "Year-Review.html"
ANDROID_RELATIVE_PATH = "Download/TeleYear/"
ANDROID_DISPLAY_DIR = "Downloads/TeleYear"


@dataclass(frozen=True)
class SavedReport:
    display_path: str
    local_path: Path | None = None
    android_uri: object | None = None
    fallback: bool = False
    error: str | None = None

    @property
    def is_android(self) -> bool:
        return self.android_uri is not None


def is_android() -> bool:
    return os.getenv("FLET_PLATFORM") == "android" or sys.platform == "android"


def _error_text(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}".strip()
    first = text.splitlines()[0] if text else type(exc).__name__
    return first[:300]


def _copy_atomic(source: Path, target: Path) -> None:
    tmp = target.with_name(target.name + ".tmp")
    try:
        shutil.copyfile(source, tmp)
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _fallback(source: Path, data_dir: Path | None, error: str | None = None) -> SavedReport:
    base = Path(data_dir) if data_dir is not None else Path(
        os.getenv("FLET_APP_STORAGE_DATA") or Path.home() / ".teleyear"
    )
    folder = base / "export"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / source.name
    if source.resolve() != target.resolve():
        _copy_atomic(source, target)
    target = target.resolve()
    return SavedReport(
        display_path=str(target), local_path=target, fallback=True, error=error
    )


def save_report(
    source: str | os.PathLike[str],
    *,
    android: bool | None = None,
    downloads_root: str | os.PathLike[str] | None = None,
    data_dir: str | os.PathLike[str] | None = None,
) -> SavedReport:
    """Копирует готовый отчёт в Downloads (на Android — через MediaStore).

    Если сохранить в публичную папку не удалось, файл остаётся во внутренней
    папке приложения (``data_dir/export``), чтобы пользователь не потерял отчёт.
    """
    source = Path(source)
    use_android = is_android() if android is None else android

    if use_android:
        errors = []
        try:
            return _save_android(source)
        except Exception as exc:
            errors.append(_error_text(exc))
        try:
            return _save_android_direct(source)
        except Exception as exc:
            errors.append(_error_text(exc))
        return _fallback(
            source,
            Path(data_dir) if data_dir is not None else None,
            error="; ".join(dict.fromkeys(errors)),
        )

    root = (
        Path(downloads_root)
        if downloads_root is not None
        else Path.home() / "Downloads"
    )
    folder = root / "TeleYear"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / source.name
        _copy_atomic(source, target)
        target = target.resolve()
        return SavedReport(
            display_path=str(target), local_path=target, fallback=False
        )
    except OSError as exc:
        return _fallback(
            source,
            Path(data_dir) if data_dir is not None else None,
            error=_error_text(exc),
        )


def _android_activity():
    from jnius import autoclass

    host = os.getenv("MAIN_ACTIVITY_HOST_CLASS_NAME")
    if not host:
        raise RuntimeError("Android activity is not available")
    activity = autoclass(host).mActivity
    if activity is None:
        raise RuntimeError("Android activity is not ready")
    return activity


def _insert_and_write(resolver, collection, Columns, ContentValues, Integer,
                      source: Path, relative_path: str | None, pending: bool):
    values = ContentValues()
    values.put(Columns.DISPLAY_NAME, source.name)
    values.put(Columns.MIME_TYPE, "text/html")
    if relative_path:
        values.put(Columns.RELATIVE_PATH, relative_path)
    if pending:
        # is_pending имеет тип Integer, а у ContentValues.put много числовых
        # перегрузок — передаём явно упакованный Integer, чтобы не было
        # неоднозначности при выборе метода pyjnius.
        values.put(Columns.IS_PENDING, Integer(1))

    uri = resolver.insert(collection, values)
    if uri is None:
        raise OSError("MediaStore не создал файл отчёта")

    try:
        try:
            stream = resolver.openOutputStream(uri, "w")
        except Exception:
            stream = resolver.openOutputStream(uri)
        if stream is None:
            raise OSError("Не удалось открыть файл отчёта для записи")
        try:
            stream.write(source.read_bytes())
            stream.flush()
        finally:
            stream.close()

        if pending:
            done = ContentValues()
            done.put(Columns.IS_PENDING, Integer(0))
            resolver.update(uri, done, None, None)
    except BaseException:
        try:
            resolver.delete(uri, None, None)
        except Exception:
            pass
        raise
    return uri


def _android_display_name(resolver, uri, fallback: str) -> str:
    try:
        cursor = resolver.query(uri, None, None, None, None)
        if cursor is not None:
            try:
                if cursor.moveToFirst():
                    index = cursor.getColumnIndex("_display_name")
                    if index >= 0:
                        actual = cursor.getString(index)
                        if actual:
                            return str(actual)
            finally:
                cursor.close()
    except Exception:
        pass
    return fallback


def _save_android(source: Path) -> SavedReport:
    try:
        from jnius import autoclass
    except Exception as exc:
        raise OSError(f"pyjnius недоступен ({_error_text(exc)})") from exc

    sdk = int(autoclass("android.os.Build$VERSION").SDK_INT)
    if sdk < 29:
        raise OSError("Для сохранения в Загрузки нужен Android 10 или новее")

    activity = _android_activity()
    resolver = activity.getContentResolver()
    Downloads = autoclass("android.provider.MediaStore$Downloads")
    Columns = autoclass("android.provider.MediaStore$MediaColumns")
    ContentValues = autoclass("android.content.ContentValues")
    Integer = autoclass("java.lang.Integer")

    collections = []
    try:
        primary = Downloads.getContentUri("external_primary")
        if primary is not None:
            collections.append(primary)
    except Exception:
        pass
    try:
        external = Downloads.EXTERNAL_CONTENT_URI
        if external is not None:
            collections.append(external)
    except Exception:
        pass
    if not collections:
        raise OSError("MediaStore.Downloads недоступен")

    attempts = []
    for collection in collections:
        for relative_path in (ANDROID_RELATIVE_PATH, "Download/", None):
            for pending in (True, False):
                try:
                    uri = _insert_and_write(
                        resolver, collection, Columns, ContentValues, Integer,
                        source, relative_path, pending,
                    )
                except Exception as exc:
                    attempts.append(_error_text(exc))
                    continue
                name = _android_display_name(resolver, uri, source.name)
                return SavedReport(
                    display_path=f"{ANDROID_DISPLAY_DIR}/{name}",
                    local_path=source.resolve(),
                    android_uri=uri,
                )

    unique = list(dict.fromkeys(attempts))[:4]
    raise OSError(
        "MediaStore не смог записать файл"
        + (": " + "; ".join(unique) if unique else "")
    )


def _unique_path(folder: Path, name: str) -> Path:
    target = folder / name
    stem, suffix = target.stem, target.suffix
    counter = 1
    while target.exists():
        target = folder / f"{stem} ({counter}){suffix}"
        counter += 1
    return target


def _save_android_direct(source: Path) -> SavedReport:
    """Запасной вариант: прямая запись в /storage/emulated/0/Download."""
    errors = []
    for root in (Path("/storage/emulated/0/Download"), Path("/sdcard/Download")):
        if not root.is_dir():
            continue
        try:
            folder = root / "TeleYear"
            folder.mkdir(parents=True, exist_ok=True)
            target = _unique_path(folder, source.name)
            target.write_bytes(source.read_bytes())
            return SavedReport(
                display_path=f"{ANDROID_DISPLAY_DIR}/{target.name}",
                local_path=target.resolve(),
            )
        except Exception as exc:
            errors.append(_error_text(exc))
    raise OSError(
        "Папка Загрузки недоступна для прямой записи"
        + (": " + "; ".join(dict.fromkeys(errors)) if errors else "")
    )


_ANDROID_VIEW_SERVERS = []


def _serve_local_report(path: Path) -> str:
    """Поднимает одноразовый HTTP-сервер на localhost для открытия файла."""
    import http.server

    data = path.read_bytes()
    token = secrets.token_urlsafe(12)
    expected = f"/{token}/{quote(path.name)}"

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?", 1)[0] != expected:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_HEAD(self):
            if self.path.split("?", 1)[0] != expected:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()

        def log_message(self, format, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _ANDROID_VIEW_SERVERS.append(server)
    while len(_ANDROID_VIEW_SERVERS) > 2:
        old = _ANDROID_VIEW_SERVERS.pop(0)
        try:
            old.shutdown()
            old.server_close()
        except Exception:
            pass
    return f"http://127.0.0.1:{server.server_port}{expected}"


def _android_start_view(uri=None, url: str | None = None) -> None:
    from jnius import autoclass

    activity = _android_activity()
    Intent = autoclass("android.content.Intent")
    intent = Intent(Intent.ACTION_VIEW)
    if url is not None:
        Uri = autoclass("android.net.Uri")
        intent.setData(Uri.parse(url))
    else:
        intent.setDataAndType(uri, "text/html")
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    activity.startActivity(intent)


def open_saved_report(saved: SavedReport, android_launcher=None) -> None:
    """Открывает сохранённый отчёт в браузере/просмотрщике по умолчанию."""
    if is_android() or saved.android_uri is not None:
        errors = []
        if saved.android_uri is not None:
            try:
                _android_start_view(uri=saved.android_uri)
                return
            except Exception as exc:
                errors.append(_error_text(exc))
        local = saved.local_path
        if local is not None and Path(local).is_file():
            try:
                url = _serve_local_report(Path(local))
                if android_launcher is not None:
                    android_launcher(url)
                else:
                    _android_start_view(url=url)
                return
            except Exception as exc:
                errors.append(_error_text(exc))
        raise OSError(
            "Не удалось открыть отчёт"
            + (": " + "; ".join(dict.fromkeys(errors)) if errors else "")
        )

    if saved.local_path is None:
        raise OSError("Файл отчёта не найден")
    try:
        webbrowser.open(saved.local_path.resolve().as_uri())
    except Exception as exc:
        raise OSError(f"Не удалось открыть отчёт: {exc}") from exc
