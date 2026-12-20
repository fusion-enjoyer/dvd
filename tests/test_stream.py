import subprocess
from pathlib import Path

import pytest
import vapoursynth as vs

from dvd import toolchain
from dvd.probe import probe
from dvd.video import stream
from dvd.video.pipeline import open_source

core = vs.core
FFMPEG = toolchain.find_executable(["ffmpeg.exe", "ffmpeg"], toolchain.tool_dirs())
pytestmark = pytest.mark.skipif(FFMPEG is None, reason="ffmpeg not installed")


def make(path: Path, codec: list[str], seconds: int = 4, size: str = "320x240",
         rate: str = "24000/1001") -> Path:  # fmt: skip
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-f", "lavfi",
         "-i", f"testsrc2=size={size}:rate={rate}:duration={seconds}", *codec, str(path)],
        check=True,
    )  # fmt: skip
    return path


def planes(clip, n):
    with clip.get_frame(n) as f:
        return [bytes(memoryview(f[i]).tobytes()) for i in range(f.format.num_planes)]


@pytest.mark.parametrize(
    "name, codec",
    [
        ("h264.mkv", ["-c:v", "libx264", "-preset", "ultrafast", "-bf", "3"]),
        ("hevc10.mkv", ["-c:v", "libx265", "-preset", "ultrafast", "-pix_fmt", "yuv420p10le",
                        "-x265-params", "log-level=none:bframes=4"]),
    ],
)  # fmt: skip
def test_read_in_order_gives_bestsource_frames(tmp_path: Path, name, codec):
    src = make(tmp_path / name, codec)
    info = probe(src)
    v = info.main_video
    assert stream.suitable(v, info.duration)
    ours = open_source(src, v, info.duration)
    indexed = core.bs.VideoSource(str(src), track=v.index)
    assert ours.num_frames == indexed.num_frames
    assert ours.format.id == indexed.format.id
    for n in range(ours.num_frames):  # two passes in order, as HCEnc reads
        assert planes(ours, n) == planes(indexed, n), n
    for n in (0, 1, 2, ours.num_frames - 1, 5):  # a new pass, a probe, a jump back
        assert planes(ours, n) == planes(indexed, n), n


def test_reader_restarts_only_when_asked_behind_its_window(tmp_path: Path):
    src = make(tmp_path / "pencere.mkv", ["-c:v", "libx264", "-preset", "ultrafast"], 6)
    info = probe(src)
    reader = stream._Reader(src, info.main_video, stream.frame_count(src, info.main_video))
    for n in range(0, 100):
        reader.get(n)
    reader.get(90)  # inside the window: no new decoder
    assert reader.restarts == 1
    reader.get(0)  # the second pass
    assert reader.restarts == 2
    reader.close()


def test_variable_or_rotated_sources_keep_bestsource(tmp_path: Path):
    src = make(tmp_path / "sabit.mkv", ["-c:v", "libx264", "-preset", "ultrafast"])
    info = probe(src)
    v = info.main_video
    assert stream.suitable(v, info.duration)
    assert not stream.suitable(v, None)
    from dataclasses import replace

    assert not stream.suitable(replace(v, rotation=90), info.duration)
    assert not stream.suitable(replace(v, field_order="tt"), info.duration)


def test_read_ahead_through_the_stream_keeps_frames_in_place(tmp_path: Path):
    """The frame server asks for several frames at once; the decoder still reads in order
    and every frame lands in its place."""
    from dvd.video.prefetch import Prefetcher, frame_bytes

    src = make(tmp_path / "ileri.mkv", ["-c:v", "libx264", "-preset", "ultrafast"], 5)
    info = probe(src)
    ours = core.resize.Point(open_source(src, info.main_video, info.duration),
                             format=vs.YUV420P8)  # fmt: skip
    indexed = core.resize.Point(core.bs.VideoSource(str(src)), format=vs.YUV420P8)
    frames = Prefetcher(ours, depth=16)
    for _pass in range(2):
        for n in range(ours.num_frames):
            assert frames.get(n) == frame_bytes(indexed.get_frame(n)), n
