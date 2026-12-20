"""Track edits shared by the UI and tests: include/exclude, default, external subtitle files."""

from __future__ import annotations

import os
import re
from pathlib import Path

from dvd.lang import to_dvd_code
from dvd.probe import AudioTrack, SourceInfo
from dvd.project.model import (
    MAX_AUDIO_TRACKS,
    MAX_CHAPTERS,
    MAX_SUBTITLE_TRACKS,
    Audio,
    ChapterEvery,
    Subtitle,
    Title,
    parse_timecode,
)

_LANG_WORDS = {
    "turkce": "tr", "türkçe": "tr", "turkish": "tr", "english": "en", "ingilizce": "en",
    "german": "de", "almanca": "de", "french": "fr", "fransizca": "fr", "fransızca": "fr",
}  # fmt: skip


def audio_from_source(track: AudioTrack, layout: str = "5.1", bitrate: int = 448) -> Audio:
    """A disc track for a source track; `layout`/`bitrate` come from the audio profile and
    only apply to surround sources (stereo and mono stay 2.0 at 192k)."""
    surround = track.channels >= 6 and layout == "5.1"
    return Audio(
        track=track.index,
        lang=to_dvd_code(track.language) or "en",
        channels="5.1" if surround else "2.0",
        bitrate=bitrate if surround else 192,
    )


def apply_audio_profile(title: Title, info: SourceInfo, settings) -> None:
    """Re-shape the chosen tracks for an audio profile: layout, bit rate and the optional
    stereo copy of the main track. Track choice, languages and the default are kept."""
    by_index = {a.index: a for a in info.audio}
    seen, shaped = set(), []
    for a in title.audio:
        if a.track in seen or a.track not in by_index:
            continue  # drop earlier stereo copies; they are re-added below if wanted
        seen.add(a.track)
        new = audio_from_source(by_index[a.track], settings["audio_channels"],
                                settings["audio_bitrate"])  # fmt: skip
        new.lang, new.default = a.lang, a.default
        shaped.append(new)
    main = next((a for a in shaped if a.default), shaped[0] if shaped else None)
    wants_copy = settings["audio_extra_stereo"] and main is not None and main.channels == "5.1"
    if wants_copy and len(shaped) < MAX_AUDIO_TRACKS:
        copy = Audio(track=main.track, lang=main.lang, channels="2.0", bitrate=192)
        shaped.insert(shaped.index(main) + 1, copy)
    title.audio = shaped


def _ensure_one_default(items: list) -> None:
    if items and not any(i.default for i in items):
        items[0].default = True


def set_audio_included(title: Title, info: SourceInfo, index: int, included: bool) -> None:
    current = [a for a in title.audio if a.track != index]
    if included:
        if len(current) >= MAX_AUDIO_TRACKS:
            raise ValueError(f"a DVD title holds at most {MAX_AUDIO_TRACKS} audio tracks")
        source = next(a for a in info.audio if a.index == index)
        current.append(audio_from_source(source))
        order = {a.index: n for n, a in enumerate(info.audio)}
        current.sort(key=lambda a: order.get(a.track, 99))
    _ensure_one_default(current)
    title.audio = current


def set_default_audio(title: Title, index: int) -> None:
    """The first disc track made from source stream `index` becomes the default. A stream
    can give two disc tracks (5.1 and its stereo copy); marking both made the title invalid
    and every later edit of the project was refused."""
    found = False
    for a in title.audio:
        a.default = a.track == index and not found
        found = found or a.default


def set_subtitle_included(title: Title, index: int, lang: str | None, included: bool) -> None:
    current = [s for s in title.subtitles if s.track != index]
    if included:
        if len(current) >= MAX_SUBTITLE_TRACKS:
            raise ValueError(f"a DVD title holds at most {MAX_SUBTITLE_TRACKS} subtitle tracks")
        current.append(Subtitle(track=index, lang=to_dvd_code(lang) or "tr"))
    title.subtitles = current


def set_default_subtitle(title: Title, key: int | str | None) -> None:
    """`key` is a stream index, a file path as stored, or None for subtitles off."""
    for s in title.subtitles:
        s.default = key is not None and (s.track == key or s.file == key)


def guess_language(path: Path) -> str:
    name = path.stem.lower()
    for word, code in _LANG_WORDS.items():
        if word in name:
            return code
    for token in reversed(re.split(r"[._\- ]+", name)):
        code = to_dvd_code(token) if len(token) in (2, 3) else None
        if code:
            return code
    return "tr"


def add_subtitle_file(title: Title, path: Path, project_dir: Path) -> Subtitle:
    if len(title.subtitles) >= MAX_SUBTITLE_TRACKS:
        raise ValueError(f"a DVD title holds at most {MAX_SUBTITLE_TRACKS} subtitle tracks")
    try:
        stored = Path(os.path.relpath(path.resolve(), project_dir.resolve()))
        stored_text = stored.as_posix() if not str(stored).startswith("..") else path.as_posix()
    except ValueError:  # another drive
        stored_text = path.resolve().as_posix()
    sub = Subtitle(file=stored_text, lang=guess_language(path))
    title.subtitles = [*title.subtitles, sub]
    return sub


def remove_subtitle_file(title: Title, stored: str) -> None:
    title.subtitles = [s for s in title.subtitles if s.file != stored]


def chapter_times(title: Title, info: SourceInfo, speedup: float = 1.0) -> list[float]:
    """Chapter starts in source seconds, whatever way the title sets them. "Every N minutes"
    counts disc minutes, so with PAL speedup the source step is `speedup` times longer."""
    chapters = title.chapters
    if chapters == "none":
        return [0.0]
    if chapters == "from-source":
        return sorted({0.0, *(c.start for c in info.chapters)})
    if isinstance(chapters, ChapterEvery):
        step = chapters.every * 60 * speedup
        end = info.duration or 0.0
        return [i * step for i in range(max(1, int(end // step) + 1)) if i * step < end] or [0.0]
    return sorted({0.0, *(parse_timecode(t) for t in chapters)})


def format_time(seconds: float) -> str:
    """Seconds as the project's chapter timecode, 'h:mm:ss.mmm'."""
    ms = round(seconds * 1000)
    return f"{ms // 3_600_000}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


# Where an automatic chapter picture is looked for, after the chapter start (seconds): the
# start itself first, so a chapter on a clean cut keeps its first frame.
THUMB_OFFSETS = (0.0, 1.0, 2.5, 5.0)


def chapter_thumbs(title: Title, info: SourceInfo, speedup: float = 1.0
                   ) -> list[tuple[float, tuple[float, ...]]]:  # fmt: skip
    """For each chapter: its start and the source times its menu picture may come from. A
    frame chosen by hand is the only candidate; otherwise a few moments after the start,
    inside the chapter (see `menu.pictures.pick_frames`)."""
    times = chapter_times(title, info, speedup)
    ends = [*times[1:], info.duration or times[-1] + max(THUMB_OFFSETS) + 1]
    out = []
    for start, end in zip(times, ends, strict=True):
        chosen = title.thumbs.get(format_time(start))
        if chosen is not None:
            out.append((start, (parse_timecode(chosen),)))
        else:
            inside = (o for o in THUMB_OFFSETS if o == 0 or start + o < end - 0.5)
            out.append((start, tuple(start + o for o in inside)))
    return out


def set_chapter_thumb(title: Title, start: float, frame: float | None) -> None:
    """Choose the menu picture of the chapter starting at `start`; None goes back to auto."""
    thumbs = dict(title.thumbs)
    key = format_time(start)
    if frame is None:
        thumbs.pop(key, None)
    else:
        thumbs[key] = format_time(max(0.0, frame))
    title.thumbs = thumbs


def set_manual_chapters(title: Title, seconds: list[float]) -> None:
    """Store chapter starts as a manual list (sorted, without repeats, 0 always first)."""
    times = sorted({round(s, 3) for s in seconds if s >= 0} | {0.0})[:MAX_CHAPTERS]
    title.chapters = [format_time(s) for s in times]


def disc_audio(title: Title) -> list[Audio]:
    """Audio tracks in disc stream order. DVD has no default-track flag; players start with
    the first stream unless their language setting says otherwise, so the default goes first."""
    return sorted(title.audio, key=lambda a: not a.default)


def disc_subtitles(title: Title) -> list[Subtitle]:
    """Subtitle tracks in disc stream order, the default first."""
    return sorted(title.subtitles, key=lambda s: not s.default)
