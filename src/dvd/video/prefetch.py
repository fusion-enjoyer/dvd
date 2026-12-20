"""Frames for an encoder that asks for them one by one, prepared ahead in parallel.

HCEnc asks for frame n, waits for it, then asks for n + 1. Fetching each frame only when it
was asked for left VapourSynth one frame of work at a time: on a 4-core machine the source
chain (1080p HEVC decode, scaling) used 1.4 cores and HCEnc 0.5, both mostly waiting. While
requests run in order, the next frames are now requested before they are needed, so
VapourSynth works on several at once. The frames themselves are the same.
"""

from __future__ import annotations

from concurrent.futures import Future

import vapoursynth as vs


def frame_bytes(frame: vs.VideoFrame) -> bytes:
    """Y, U and V planes of a YUV420P8 frame, rows packed without padding."""
    return b"".join(memoryview(frame[plane]).tobytes() for plane in range(3))


def default_depth() -> int:
    return max(4, 2 * vs.core.num_threads)


class Prefetcher:
    """One per reader: `get(n)` returns frame n's bytes, and while reads go forward keeps the
    following `depth` frames in progress. A jump (another pass starting at 0, a probe) drops
    the window and starts a new one there."""

    def __init__(self, clip: vs.VideoNode, depth: int | None = None) -> None:
        self.clip = clip
        self.depth = depth if depth is not None else default_depth()
        self.pending: dict[int, Future] = {}
        self.last = -2

    def _ask(self, start: int) -> None:
        for k in range(start, min(start + self.depth, self.clip.num_frames)):
            if k not in self.pending:
                self.pending[k] = self.clip.get_frame_async(k)

    def get(self, n: int) -> bytes:
        n = max(0, min(n, self.clip.num_frames - 1))
        if n != self.last + 1 and n != self.last:
            self.pending = {k: f for k, f in self.pending.items() if n <= k < n + self.depth}
        if self.depth > 0:
            self._ask(n)
        future = self.pending.get(n)
        if future is None:
            data = frame_bytes(self.clip.get_frame(n))
        else:
            with future.result() as frame:
                data = frame_bytes(frame)
        for k in [k for k in self.pending if k <= n]:
            del self.pending[k]
        self.last = n
        return data
