"""The film as a clip read straight through by FFmpeg: no index of the whole file first.

BestSource gives exact random access, but only after decoding the whole file once to index
it: on a 2-hour 1080p HEVC film that took about 20 minutes before encoding could start, and
the encode then decoded the film twice more. The encoder reads frames in order (two passes
from the start), so this source decodes with FFmpeg on every core, front to back, and keeps
a short window of decoded frames for the encoder's read-ahead. A request behind the window
(the second pass starting again) restarts the decoder.

Used only where reading in order gives the same frames as BestSource: constant frame rate,
progressive, not rotated, and a packet count that matches the duration. Everything else, and
any doubt, keeps BestSource.
"""

from __future__ import annotations

import subprocess
import threading
from collections import OrderedDict
from fractions import Fraction
from pathlib import Path

import numpy as np
import vapoursynth as vs

from dvd import toolchain
from dvd.probe import VideoTrack
from dvd.video.frames import _layout

core = vs.core
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WINDOW = 96  # decoded frames kept: well beyond the encoder's read-ahead


class StreamError(RuntimeError):
    pass


def _ffmpeg(name: str) -> Path:
    exe = toolchain.find_executable([f"{name}.exe", name], toolchain.tool_dirs())
    if exe is None:
        raise StreamError(f"{name} not found; run `dvd doctor`")
    return exe


_counts: dict[tuple, int] = {}


def frame_count(source: Path, v: VideoTrack) -> int:
    """Video packets in the stream: one per frame for progressive video. Reads the container
    only (seconds), not the pictures; remembered per file while it is unchanged."""
    st = Path(source).stat()
    key = (str(Path(source).resolve()), st.st_size, st.st_mtime_ns, v.index)
    if key not in _counts:
        _counts[key] = _count_packets(source, v)
    return _counts[key]


def _count_packets(source: Path, v: VideoTrack) -> int:
    out = subprocess.run(
        [str(_ffmpeg("ffprobe")), "-v", "error", "-select_streams", str(v.index),
         "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0",
         str(source)],
        capture_output=True, text=True, creationflags=_NO_WINDOW,
    )  # fmt: skip
    try:
        return int(out.stdout.strip().split(",")[0])
    except ValueError:
        raise StreamError(out.stderr.strip() or "no packet count") from None


def suitable(v: VideoTrack, duration: float | None) -> bool:
    """Whether reading in order is known to match BestSource for this track."""
    return (
        v.fps is not None
        and not v.maybe_vfr
        and not v.interlaced
        and not v.rotation
        and v.playback_fps == v.fps
        and bool(duration)
    )


class _Reader:
    """One FFmpeg decoding the stream front to back, shared by the clip's frame requests."""

    def __init__(self, source: Path, v: VideoTrack, count: int) -> None:
        self.source, self.v, self.count = source, v, count
        pix, self.format, size = _layout(v)
        self.pix = pix
        w, h = v.width, v.height
        self.planes = [(w, h)] + [(w >> self.format.subsampling_w,
                                   h >> self.format.subsampling_h)] * 2  # fmt: skip
        self.size = size
        self.frame_bytes = sum(pw * ph for pw, ph in self.planes) * size
        self.dtype = np.uint8 if size == 1 else np.dtype("<u2")
        self.lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.next = 0  # number of the frame the decoder gives next
        self.window: OrderedDict[int, bytes] = OrderedDict()
        self.restarts = 0

    def _start(self) -> None:
        self.close()
        self.proc = subprocess.Popen(
            [str(_ffmpeg("ffmpeg")), "-v", "error", "-nostdin", "-i", str(self.source),
             "-map", f"0:{self.v.index}", "-an", "-sn", "-dn", "-fps_mode", "passthrough",
             "-f", "rawvideo", "-pix_fmt", self.pix, "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=self.frame_bytes * 4,
            creationflags=_NO_WINDOW,
        )  # fmt: skip
        self.next = 0
        self.restarts += 1

    def close(self) -> None:
        if self.proc is not None:
            self.proc.kill()
            self.proc.wait()
            self.proc = None

    def _read_one(self) -> bytes | None:
        assert self.proc is not None and self.proc.stdout is not None
        data = self.proc.stdout.read(self.frame_bytes)
        return data if len(data) == self.frame_bytes else None

    def get(self, n: int) -> bytes:
        with self.lock:
            if n in self.window:
                return self.window[n]
            oldest = next(iter(self.window), self.next)
            if self.proc is None or n < oldest:
                self._start()
                self.window.clear()
            last = None
            while self.next <= n:
                data = self._read_one()
                if data is None:  # the stream ended early: repeat its last frame
                    if not self.window:
                        raise StreamError(f"{self.source.name}: no frame {n} decoded")
                    return next(reversed(self.window.values()))
                self.window[self.next] = data
                self.next += 1
                last = data
                while len(self.window) > WINDOW:
                    self.window.popitem(last=False)
            return last if last is not None else self.window[n]

    def planes_of(self, data: bytes) -> list[np.ndarray]:
        arrays, pos = [], 0
        for pw, ph in self.planes:
            n = pw * ph * self.size
            arrays.append(np.frombuffer(data, self.dtype, pw * ph, pos).reshape(ph, pw))
            pos += n
        return arrays


def open_stream(source: Path, v: VideoTrack) -> vs.VideoNode:
    """The whole track as a clip at its own rate, frames decoded in order on request."""
    count = frame_count(source, v)
    if count <= 0:
        raise StreamError(f"{source.name}: no video frames")
    reader = _Reader(source, v, count)
    rate = v.fps or Fraction(25)
    blank = core.std.BlankClip(width=v.width, height=v.height, format=reader.format.id,
                               length=count, fpsnum=rate.numerator,
                               fpsden=rate.denominator, keep=True)  # fmt: skip

    def fill(n: int, f: vs.VideoFrame) -> vs.VideoFrame:
        out = f.copy()
        for i, plane in enumerate(reader.planes_of(reader.get(n))):
            np.asarray(out[i])[:] = plane
        return out

    return core.std.ModifyFrame(blank, blank, fill)
