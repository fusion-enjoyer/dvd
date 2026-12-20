"""Pictures for menus taken from the film: chapter frames and the background frame."""

from __future__ import annotations

import hashlib
import os
import threading
from collections import OrderedDict
from contextlib import suppress
from pathlib import Path

from PySide6.QtGui import QColor, QImage

from dvd.probe import SourceInfo
from dvd.project.model import MenuBackground, parse_timecode


def to_qimage(rgb, n: int) -> QImage:
    """Frame `n` of an RGB24 VapourSynth clip as a QImage."""
    import numpy as np

    with rgb.get_frame(n) as f:
        pixels = np.ascontiguousarray(np.dstack([np.asarray(f[i]) for i in range(3)]))
    h, w, _ = pixels.shape
    return QImage(pixels.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()


# Frames already decoded, newest last. The menu preview is redrawn on every change and asks
# for the same chapter frames each time; decoding them again from a 1080p HEVC file took
# minutes. Keyed by the file's identity (path, size, change time), so an edited or replaced
# file is decoded afresh. Kept in memory and, as PNG files, on disk (DVD_FRAME_CACHE, else
# %LOCALAPPDATA%\DVD Studyo\frames), so a reopened project shows its menus at once.
_FRAMES: OrderedDict[tuple, QImage] = OrderedDict()
_FRAMES_BUDGET = 192 * 1024 * 1024  # bytes of pixels kept in memory
_DISK_BUDGET = 512 * 1024 * 1024  # bytes of PNG files kept on disk
_frames_bytes = 0
_frames_lock = threading.Lock()  # previews render on worker threads


def frame_cache_dir() -> Path:
    if env := os.environ.get("DVD_FRAME_CACHE"):
        return Path(env)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / ".cache") / "DVD Studyo" / "frames"


def _disk_path(key: tuple) -> Path:
    digest = hashlib.sha256(repr(key).encode("utf-8")).hexdigest()[:32]
    return frame_cache_dir() / f"{digest}.png"


def _remember(key: tuple, image: QImage) -> None:
    global _frames_bytes
    if key in _FRAMES:
        return
    _FRAMES[key] = image
    _frames_bytes += image.sizeInBytes()
    while _frames_bytes > _FRAMES_BUDGET and len(_FRAMES) > 1:
        _key, old = _FRAMES.popitem(last=False)
        _frames_bytes -= old.sizeInBytes()


def _cached(key: tuple) -> QImage | None:
    with _frames_lock:
        image = _FRAMES.get(key)
        if image is not None:
            _FRAMES.move_to_end(key)
            return image
    path = _disk_path(key)
    if not path.is_file():
        return None
    image = QImage(str(path))
    if image.isNull():
        return None
    with suppress(OSError):
        os.utime(path)  # recently used: kept when the folder is trimmed
    with _frames_lock:
        _remember(key, image)
    return image


def _store(key: tuple, image: QImage) -> None:
    with _frames_lock:
        _remember(key, image)
    folder = frame_cache_dir()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = _disk_path(key)
        tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
        if image.save(str(tmp), "PNG"):
            os.replace(tmp, path)
        _trim_disk(folder)
    except OSError:
        pass  # the cache is a convenience; a read-only or full disk only makes it slower


def _trim_disk(folder: Path) -> None:
    files = [(f.stat().st_mtime, f.stat().st_size, f) for f in folder.glob("*.png")]
    total = sum(size for _m, size, _f in files)
    for _mtime, size, f in sorted(files):
        if total <= _DISK_BUDGET:
            break
        with suppress(OSError):
            f.unlink()
            total -= size


def clear_frame_cache(disk: bool = False) -> None:
    global _frames_bytes
    with _frames_lock:
        _FRAMES.clear()
        _frames_bytes = 0
    if disk:
        for f in frame_cache_dir().glob("*.png"):
            with suppress(OSError):
                f.unlink()


def _frame_key(source: Path, info: SourceInfo, size: tuple[int, int], at: float) -> tuple | None:
    try:
        st = Path(source).stat()
    except OSError:
        return None
    ident = (str(Path(source).resolve()), st.st_size, st.st_mtime_ns, info.main_video.index)
    return (*ident, size[0], size[1], round(at, 3))


def frame_images(source: Path, info: SourceInfo, times: list[float], size: tuple[int, int],
                 cached_only: bool = False) -> dict[float, QImage]:  # fmt: skip
    """Frames at source times, scaled to `size` (square pixels), tone mapped like the disc.
    Each is taken by seeking, so no index of the whole file is needed. Frames decoded before
    are reused; with `cached_only` nothing is decoded and missing frames are left out."""
    import vapoursynth as vs

    from dvd.video.frames import grab
    from dvd.video.pipeline import scale_to_sd

    v = info.main_video
    w, h = size
    out = {}
    for at in times:
        key = _frame_key(source, info, size, at)
        cached = _cached(key) if key is not None else None
        if cached is not None:
            out[at] = cached
            continue
        if cached_only:
            continue
        small = scale_to_sd(grab(source, v, at), v, w, h, "bicubic", "709", vs.YUV444P16)
        out[at] = to_qimage(vs.core.resize.Point(small, format=vs.RGB24, matrix_in_s="709"), 0)
        if key is not None:
            _store(key, out[at])
    return out


def lively(image: QImage) -> float:
    """How usable a frame is as a button picture: its contrast, near zero for a black, white
    or flat frame (fades, titles cards on black count low too)."""
    import numpy as np

    gray = image.convertToFormat(QImage.Format.Format_Grayscale8)
    view = np.frombuffer(gray.constBits(), np.uint8).reshape(gray.height(), gray.bytesPerLine())
    luma = view[:, : gray.width()].astype(np.float32)
    mean = float(luma.mean())
    spread = float(luma.std())
    return spread if 28 <= mean <= 230 else spread * 0.25


GOOD_ENOUGH = 18.0  # `lively` score at which the first candidate is taken


def pick_frames(source: Path, info: SourceInfo, wanted: dict[float, tuple[float, ...]],
                size: tuple[int, int],
                cached_only: bool = False) -> dict[float, QImage]:  # fmt: skip
    """For each key time, the first candidate frame that is lively enough, else the liveliest
    one. Keys without candidates show their own time. With `cached_only` nothing is decoded:
    keys whose choice needs a frame not decoded before are left out."""
    out = {}
    for key, choices in wanted.items():
        scored = []
        for at in choices or (key,):  # decoded one by one: the first lively one ends the search
            got = frame_images(source, info, [at], size, cached_only)
            if at not in got:
                break  # cached_only, and this candidate was never decoded
            image = got[at]
            score = lively(image)
            if score >= GOOD_ENOUGH:
                out[key] = image
                break
            scored.append((score, image))
        else:
            out[key] = max(scored, key=lambda s: s[0])[1]
    return out


def background_image(bg: MenuBackground, source: Path, info: SourceInfo, project_dir: Path,
                     size: tuple[int, int]) -> QImage:  # fmt: skip
    """The page backdrop: a film frame, a picture file, or the plain colour."""
    if bg.frame is not None and info.main_video is not None:
        at = parse_timecode(bg.frame)
        return frame_images(source, info, [at], size)[at]
    if bg.image is not None:
        path = Path(bg.image)
        image = QImage(str(path if path.is_absolute() else project_dir / path))
        if image.isNull():
            raise ValueError(f"cannot read menu background {bg.image}")
        return image
    image = QImage(*size, QImage.Format.Format_RGB32)
    image.fill(QColor(bg.color))
    return image


def logo_image(path: str | None, project_dir: Path) -> QImage | None:
    """The menu logo picture (PNG with transparency, usually from TMDB), if one is set."""
    if not path:
        return None
    p = Path(path)
    image = QImage(str(p if p.is_absolute() else project_dir / p))
    if image.isNull():
        raise ValueError(f"cannot read menu logo {path}")
    return image


def layer_images(pages: list, project_dir: Path) -> dict[str, QImage]:
    """The pictures of the pages' image layers, by the path written in the project."""
    out = {}
    for page in pages:
        for layer in page.layers:
            if layer.kind == "image" and layer.image not in out:
                path = Path(layer.image)
                image = QImage(str(path if path.is_absolute() else project_dir / path))
                if image.isNull():
                    raise ValueError(f"cannot read menu picture {layer.image}")
                out[layer.image] = image
    return out


def button_pictures(pages: list, sources: list[Path], infos: list[SourceInfo],
                    display: tuple[int, int],
                    cached_only: bool = False) -> dict[tuple[int, float], QImage]:  # fmt: skip
    """The frames the chapter and episode buttons show, keyed by (title index, time). With
    `cached_only`, only those that need no decoding."""
    wanted: dict[int, dict[float, tuple[float, ...]]] = {}
    for page in pages:
        for b in page.buttons:
            if b.thumb is not None:
                wanted.setdefault(b.thumb_title, {})[b.thumb] = b.thumb_choices
    width = round(0.22 * display[0])
    size = (width, round(width * 9 / 16))
    out = {}
    for k, times in wanted.items():
        images = pick_frames(sources[k], infos[k], times, size, cached_only)
        out.update({(k, t): image for t, image in images.items()})
    return out
