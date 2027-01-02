"""Сохранение и открытие итогового отчёта в общедоступной папке «Загрузки»."""
from __future__ import annotations

import os
import shutil
import sys
import webbrowser
from dataclasses import dataclass
from pathlib import Path

REPORT_NAME = "Year-Review.html"
ANDROID_RELATIVE_PATH = "Download/TeleYear/"
ANDROID_DISPLAY_DIR = "Downloads/TeleYear"


@dataclass(frozen=True)
class SavedReport:
    display_path: str
    local_path: Path | None = None
    android_uri: object | None = None
    fallback: bool = False

    @property
    def is_android(self) -> bool:
        return self.android_uri is not None


def is_android() -> bool:
    return os.getenv("FLET_PLATFORM") == "android" or sys.platform == "android"


def _copy_atomic(source: Path, target: Path) -> None:
    tmp = target.with_name(target.name + ".tmp")
    try:
        shutil.copyfile(source, tmp)
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _fallback(source: Path, data_dir: Path | None) -> SavedReport:
    base = Path(data_dir) if data_dir is not None else Path(
        os.getenv("FLET_APP_STORAGE_DATA") or Path.home() / ".teleyear"
    )
    folder = base / "export"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / source.name
    if source.resolve() != target.resolve():
        _copy_atomic(source, target)
    target = target.resolve()
    return SavedReport(display_path=str(target), local_path=target, fallback=True)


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
        try:
            return _save_android(source)
        except Exception:
            return _fallback(source, Path(data_dir) if data_dir is not None else None)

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
    except OSError:
        return _fallback(source, Path(data_dir) if data_dir is not None else None)


def _android_activity():
    from jnius import autoclass

    host = os.getenv("MAIN_ACTIVITY_HOST_CLASS_NAME")
    if not host:
        raise RuntimeError("Android activity is not available")
    activity = autoclass(host).mActivity
    if activity is None:
        raise RuntimeError("Android activity is not ready")
    return activity


def _save_android(source: Path) -> SavedReport:
    from jnius import autoclass

    sdk = int(autoclass("android.os.Build$VERSION").SDK_INT)
    if sdk < 29:
        raise OSError("Для сохранения в Загрузки нужен Android 10 или новее")

    activity = _android_activity()
    resolver = activity.getContentResolver()
    Downloads = autoclass("android.provider.MediaStore$Downloads")
    Columns = autoclass("android.provider.MediaStore$MediaColumns")
    ContentValues = autoclass("android.content.ContentValues")
    Integer = autoclass("java.lang.Integer")

    values = ContentValues()
    values.put(Columns.DISPLAY_NAME, source.name)
    values.put(Columns.MIME_TYPE, "text/html")
    values.put(Columns.RELATIVE_PATH, ANDROID_RELATIVE_PATH)
    # is_pending имеет тип Integer, а у ContentValues.put много числовых
    # перегрузок — передаём явно упакованный Integer, чтобы не было
    # неоднозначности при выборе метода pyjnius.
    values.put(Columns.IS_PENDING, Integer(1))

    collection = Downloads.EXTERNAL_CONTENT_URI
    uri = resolver.insert(collection, values)
    if uri is None:
        raise OSError("MediaStore не создал файл отчёта")

    try:
        stream = resolver.openOutputStream(uri, "w")
        if stream is None:
            raise OSError("Не удалось открыть файл отчёта для записи")
        try:
            stream.write(source.read_bytes())
            stream.flush()
        finally:
            stream.close()

        done = ContentValues()
        done.put(Columns.IS_PENDING, Integer(0))
        resolver.update(uri, done, None, None)
    except BaseException:
        try:
            resolver.delete(uri, None, None)
        except Exception:
            pass
        raise

    name = source.name
    try:
        cursor = resolver.query(uri, ["_display_name"], None, None, None)
        if cursor is not None:
            try:
                if cursor.moveToFirst():
                    actual = cursor.getString(0)
                    if actual:
                        name = str(actual)
            finally:
                cursor.close()
    except Exception:
        pass

    return SavedReport(
        display_path=f"{ANDROID_DISPLAY_DIR}/{name}",
        android_uri=uri,
    )


def open_saved_report(saved: SavedReport) -> None:
    """Открывает сохранённый отчёт в браузере/просмотрщике по умолчанию."""
    if saved.android_uri is not None:
        try:
            from jnius import autoclass

            activity = _android_activity()
            Intent = autoclass("android.content.Intent")
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(saved.android_uri, "text/html")
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            activity.startActivity(intent)
            return
        except Exception as exc:
            raise OSError(f"Не удалось открыть отчёт на Android: {exc}") from exc

    if saved.local_path is None:
        raise OSError("Файл отчёта не найден")
    if is_android():
        raise OSError("Не удалось сохранить отчёт в Загрузки, поэтому его нельзя открыть из приложения")
    try:
        webbrowser.open(saved.local_path.resolve().as_uri())
    except Exception as exc:
        raise OSError(f"Не удалось открыть отчёт: {exc}") from exc
