import threading
import time

import numpy as np
import vapoursynth as vs

from dvd.video.prefetch import Prefetcher, frame_bytes

core = vs.core


def numbered_clip(frames: int = 40, delay: float = 0.0):
    """Each frame's luma is its number; `delay` makes every frame slow to produce, and the
    clip records how many frames were being made at the same time."""
    base = core.std.BlankClip(format=vs.YUV420P8, width=64, height=48, length=frames)
    state = {"now": 0, "most": 0}
    lock = threading.Lock()

    def draw(n: int, f: vs.VideoFrame) -> vs.VideoFrame:
        with lock:
            state["now"] += 1
            state["most"] = max(state["most"], state["now"])
        time.sleep(delay)
        out = f.copy()
        np.asarray(out[0])[:] = n % 256
        with lock:
            state["now"] -= 1
        return out

    return core.std.ModifyFrame(base, base, draw), state


def test_frames_are_the_same_in_any_order():
    clip, _ = numbered_clip()
    frames = Prefetcher(clip, depth=6)
    order = [0, 1, 2, 3, 0, 1, 39, 39, 10, 11, 12, 5, 50, -3]  # passes, probes, past the end
    for n in order:
        expect = max(0, min(n, clip.num_frames - 1))
        assert frames.get(n) == frame_bytes(clip.get_frame(expect)), n
    assert all(k > 0 for k in frames.pending)  # nothing kept from before the last request


def test_reading_in_order_asks_for_the_next_frames_ahead():
    clip, _ = numbered_clip(frames=24)
    frames = Prefetcher(clip, depth=8)
    frames.get(0)
    assert sorted(frames.pending) == list(range(1, 8))  # already being made, in parallel
    frames.get(1)
    assert sorted(frames.pending) == list(range(2, 9))
    frames.get(20)  # a jump: the window moves, and stops at the end of the clip
    assert sorted(frames.pending) == [21, 22, 23]


def test_read_ahead_is_faster_on_a_slow_chain():
    """A chain heavy enough to keep a core busy per frame, as decoding and scaling are."""
    base = core.std.BlankClip(format=vs.YUV420P16, width=1920, height=1080, length=24)
    slow = base
    for _ in range(6):
        slow = core.std.Convolution(slow, matrix=[1] * 25)
    slow = core.resize.Point(core.resize.Bicubic(slow, 720, 576), format=vs.YUV420P8)

    def seconds(depth: int) -> float:
        frames = Prefetcher(slow, depth=depth)
        start = time.perf_counter()
        for n in range(slow.num_frames):
            frames.get(n)
        return time.perf_counter() - start

    seconds(0)  # warm up
    one_by_one, ahead = seconds(0), seconds(8)
    if core.num_threads >= 2:
        assert ahead < one_by_one * 0.8, (one_by_one, ahead)


def test_depth_zero_reads_one_frame_at_a_time():
    clip, state = numbered_clip(frames=8, delay=0.01)
    frames = Prefetcher(clip, depth=0)
    for n in range(clip.num_frames):
        frames.get(n)
    assert state["most"] == 1 and not frames.pending
