"""Desktop application entry point."""

from __future__ import annotations

import datetime
import faulthandler
import os
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QtMsgType, qInstallMessageHandler
from PySide6.QtWidgets import QApplication

from dvd.gui.i18n import set_language, startup_language, t
from dvd.gui.main_window import MainWindow
from dvd.gui.theme import load_fonts, set_theme, startup_theme


def _below_normal_priority() -> None:
    """Previews and builds decode and encode video on every core; at normal priority that
    makes music and other programs stutter. Below normal they only use idle time, and the
    FFmpeg/HCEnc processes started from here inherit it."""
    if sys.platform == "win32":
        import ctypes

        kernel = ctypes.windll.kernel32
        kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)  # BELOW_NORMAL_PRIORITY_CLASS
    else:
        import os

        os.nice(5)


def log_dir() -> Path:
    if env := os.environ.get("DVD_LOG_DIR"):
        return Path(env)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / ".cache") / "DVD Studyo" / "logs"


_crash_log = None  # kept open for the life of the process: faulthandler writes to it on a crash


def _start_crash_log() -> Path | None:
    """The window has no console, so a crash left no trace. Native crashes (access violations
    inside Qt) get every thread's Python stack, uncaught Python errors their traceback, and Qt
    its warnings, all in logs/dvd-studyo.log (the previous run's in dvd-studyo.1.log)."""
    global _crash_log
    folder = log_dir()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "dvd-studyo.log"
        if path.exists():
            os.replace(path, folder / "dvd-studyo.1.log")
        _crash_log = path.open("a", encoding="utf-8", buffering=1)
    except OSError:
        return None
    from dvd import __version__

    _crash_log.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} DVD Studyo {__version__} "
                     f"started, pid {os.getpid()}\n")  # fmt: skip
    faulthandler.enable(_crash_log, all_threads=True)

    def excepthook(kind, value, tb) -> None:
        _crash_log.write(f"{datetime.datetime.now():%H:%M:%S} uncaught error\n")
        _crash_log.write("".join(traceback.format_exception(kind, value, tb)))
        sys.__excepthook__(kind, value, tb)

    def qt_messages(kind, _context, message) -> None:
        if kind != QtMsgType.QtDebugMsg:
            _crash_log.write(f"{datetime.datetime.now():%H:%M:%S} qt {kind.name}: {message}\n")

    sys.excepthook = excepthook
    qInstallMessageHandler(qt_messages)
    return path


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    _start_crash_log()
    _below_normal_priority()
    set_language(startup_language())
    set_theme(startup_theme())
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName(t("app.title"))
    load_fonts()
    window = MainWindow()
    window.show()
    if len(argv) > 1:
        window.open_path(Path(argv[1]))
    code = app.exec()
    if _crash_log is not None:  # no such line: the process was ended or crashed
        _crash_log.write(f"{datetime.datetime.now():%H:%M:%S} closed normally ({code})\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
