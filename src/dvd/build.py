"""Phase 1 build: project file -> VIDEO_TS (no menus, no subtitles yet)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

import vapoursynth as vs

from dvd.audio.ac3 import can_copy, encode_ac3
from dvd.author import psmux
from dvd.author.dvdauthor import AuthorTitle, author, dvdauthor_xml, mux, timecode
from dvd.author.own import author_xml
from dvd.author.pscheck import check as check_mux
from dvd.author.uops import NO_SKIP, restrict
from dvd.budget.planner import Plan, plan
from dvd.budget.space import gb
from dvd.budget.space import needs as disk_needs
from dvd.output.iso import write_iso
from dvd.output.layerbreak import LayerBreak, split_point, write_dvd_file
from dvd.output.layerbreak import choose as choose_layer_break
from dvd.probe import SourceInfo, probe
from dvd.profiles import resolve as resolve_profiles
from dvd.project import load, source_path
from dvd.project.edit import disc_audio, disc_subtitles
from dvd.project.model import (
    MAX_CHAPTERS,
    ChapterEvery,
    Project,
    Subtitle,
    Title,
    Video,
    parse_timecode,
)
from dvd.qa.disc_check import check_disc
from dvd.qa.validate import validate as validate_disc
from dvd.subs.dvbsub import extract_dvbsub, to_video
from dvd.subs.extract import extract_text_track
from dvd.subs.pgs import BitmapCue, extract_pgs, parse_sup
from dvd.subs.render import Placement
from dvd.subs.spumux import add_subtitle_stream
from dvd.subs.srt import Cue, read_srt, retime
from dvd.subs.styles import StyleError, for_viewing, load_style
from dvd.subs.vobsub import extract_vobsub
from dvd.video import encoders, stream
from dvd.video.compliance import check as check_video
from dvd.video.crop import detect_crop
from dvd.video.hcenc import EncodeSettings
from dvd.video.pipeline import (
    Target,
    UnsupportedSource,
    build_clip,
    check_supported,
    open_source,
    plan_target,
)
from dvd.video.preprocess import resolve as resolve_preprocess

Progress = Callable[[str, float], None]


class BuildError(Exception):
    pass


@dataclass
class BuildResult:
    video_ts: Path
    plan: Plan
    warnings: list[str] = field(default_factory=list)
    iso: Path | None = None
    layer_break: LayerBreak | None = None  # DVD-9 image larger than one layer
    reused: list[str] = field(default_factory=list)  # stages taken from the last build


@dataclass
class _Prepared:
    title: Title
    source: Path
    info: SourceInfo
    target: Target
    frames: int

    @property
    def duration(self) -> float:
        return self.frames / float(self.target.fps)


# Raise when the encode path changes in a way the inputs below do not show.
CACHE_VERSION = 1


def _key(**inputs) -> str:
    """Everything an encoded file depends on, as one comparable text."""
    from dvd import __version__

    return json.dumps({"cache": CACHE_VERSION, "app": __version__, **inputs}, sort_keys=True,
                      default=str)  # fmt: skip


def _stamp(path: Path) -> dict:
    st = path.stat()
    return {"path": str(path.resolve()), "size": st.st_size, "mtime": st.st_mtime_ns}


def _reusable(out: Path, key: str) -> bool:
    """`out` was made from exactly these inputs by an earlier build (and finished)."""
    mark = out.with_name(out.name + ".key")
    try:
        return out.is_file() and mark.read_text(encoding="utf-8") == key
    except OSError:
        return False


def _forget(out: Path) -> None:
    out.with_name(out.name + ".key").unlink(missing_ok=True)


def _remember(out: Path, key: str) -> None:
    out.with_name(out.name + ".key").write_text(key, encoding="utf-8")


def default_work_dir(project_file: Path, name: str) -> Path:
    """The work folder of a disc: in the folder chosen in the settings, else next to the
    project."""
    from dvd.settings import work_folder

    base = work_folder() or Path(project_file).parent / "build"
    return base / name


def use_threads() -> None:
    """The processor threads the settings allow, for the frame server (encoders get theirs
    on their command line)."""
    import os

    from dvd.settings import threads

    vs.core.num_threads = threads() or os.cpu_count() or 1


def safe_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return cleaned or "disc"


def chapter_frames(title: Title, info: SourceInfo, target: Target, frames: int) -> list[int]:
    """Frame numbers where chapters start. Source times are moved to the disc's clock (PAL
    speedup, 30 -> 29.97) and counted in disc frames (two source frames per interlaced one)."""
    chapters = title.chapters

    def frame(seconds: float) -> int:
        return round(Fraction(seconds) / target.speedup * target.fps)

    if chapters == "none":
        starts = [0]
    elif chapters == "from-source":
        starts = [frame(c.start) for c in info.chapters]
    elif isinstance(chapters, ChapterEvery):
        step = max(1, round(chapters.every * 60 * target.fps))
        starts = list(range(0, frames, step))
    else:
        starts = [frame(parse_timecode(t)) for t in chapters]
    return sorted({0, *(f for f in starts if 0 <= f < frames)})[:MAX_CHAPTERS]


def placement(target: Target) -> Placement:
    c = target.crop
    return Placement((c.left, c.right, c.top, c.bottom), (target.active_width,
                     target.active_height), (target.pad_left, target.pad_top),
                     (target.width, target.height))  # fmt: skip


def _subtitle_cues(
    sub: Subtitle, p: _Prepared, project_file: Path, srt_out: Path
) -> list[Cue | BitmapCue]:
    v = p.info.main_video
    if sub.file is not None:
        path = Path(sub.file)
        path = path if path.is_absolute() else project_file.parent / path
        suffix = path.suffix.lower()
        if suffix == ".srt":
            return read_srt(path)
        if suffix == ".sup":
            return parse_sup(path.read_bytes())
        if suffix in (".idx", ".sub"):  # VobSub pair: ffmpeg opens the .idx
            return extract_vobsub(path.with_suffix(".idx"), 0, (v.width, v.height))
        return read_srt(extract_text_track(path, 0, srt_out))  # ASS, SSA, WebVTT: text only
    track = next((s for s in p.info.subtitles if s.index == sub.track), None)
    if track is None:
        raise BuildError(f"{p.source.name} has no subtitle stream {sub.track}")
    if track.codec == "hdmv_pgs_subtitle":
        cues = extract_pgs(p.source, sub.track, srt_out.with_suffix(".sup"))
        if not cues:
            raise BuildError(f"PGS stream {sub.track} has no captions")
        return cues
    if track.codec == "dvd_subtitle":
        cues = extract_vobsub(p.source, sub.track, (v.width, v.height), v.start_time)
        if not cues:
            raise BuildError(f"DVD subtitle stream {sub.track} has no captions")
        return cues
    if track.codec == "dvb_subtitle":
        cues = to_video(extract_dvbsub(p.source, sub.track, v.start_time), (v.width, v.height))
        if not cues:
            raise BuildError(f"DVB subtitle stream {sub.track} has no captions")
        return cues
    if track.kind != "text":
        raise BuildError(f"subtitle stream {sub.track} is {track.codec}, which is not supported")
    return read_srt(extract_text_track(p.source, sub.track, srt_out))


def estimate(project: Project, infos: list[SourceInfo]) -> Plan:
    """Bitrate plan from container durations, without decoding: for the live budget bar."""
    total = audio = 0.0
    for title, info in zip(project.titles, infos, strict=True):
        speedup = 1.0
        if info.main_video is not None:
            try:
                target = plan_target(info.main_video, project.disc.standard, title.video)
                speedup = float(target.speedup)
            except UnsupportedSource:
                pass
        duration = (info.duration or 0) / speedup
        total += duration
        audio += duration * sum(a.bitrate for a in title.audio)
    return plan(
        project.disc.media,
        max(total, 1.0),
        [round(audio / total) if total else 0],
        subtitle_tracks=max(len(t.subtitles) for t in project.titles),
        peak_kbps=resolve_profiles(project.disc.profiles)["peak_kbps"],
    )


def prepare_title(
    project: Project,
    project_file: Path,
    n: int,
    warnings: list[str] | None = None,
    report: Progress | None = None,
) -> _Prepared:
    """Probe title `n` (1-based), detect its bars and plan its DVD frame."""
    title = project.titles[n - 1]
    source = source_path(project_file, title)
    info = probe(source)
    if info.main_video is None:
        raise BuildError(f"{source.name} has no video track")
    # A constant rate progressive source is read straight through (no index); others are
    # indexed by BestSource the first time (minutes for a large Blu-ray; cached after), and
    # crop detection then reads from that index too.
    if report is not None:
        report(f"title {n} index", 0.0)
    check_supported(info.main_video)
    clip = open_source(source, info.main_video, info.duration)
    indexed = clip.num_frames and not stream.suitable(info.main_video, info.duration)
    detected = None
    if title.video.crop == "auto":
        detected = detect_crop(source, info.main_video,
                               duration=None if indexed else info.duration)  # fmt: skip
        if detected is None and warnings is not None:
            warnings.append(f"title {n}: black bars could not be detected; full frame used")
    target = plan_target(info.main_video, project.disc.standard, title.video, detected)
    # Frame count from the decoder is exact; container duration is not.
    frames = build_clip(source, info.main_video, target, title.video,
                        duration=info.duration).num_frames  # fmt: skip
    return _Prepared(title, source, info, target, frames)


def disc_clip(project: Project, p: _Prepared) -> vs.VideoNode:
    """The exact picture that is encoded for a title: the reference for quality metrics."""
    pre = resolve_preprocess(project.disc.profiles, p.title.video.overrides)
    return build_clip(p.source, p.info.main_video, p.target, p.title.video, pre,
                      duration=p.info.duration)  # fmt: skip


def _prepare(project: Project, project_file: Path, warnings: list[str],
             report: Progress | None = None) -> list[_Prepared]:  # fmt: skip
    return [prepare_title(project, project_file, n, warnings, report)
            for n in range(1, len(project.titles) + 1)]  # fmt: skip


def _menus(project: Project, prepared: list[_Prepared], project_dir: Path, work_dir: Path,
           warnings: list[str]) -> list:  # fmt: skip
    """Render the menu pages (the first title sets the picture size) and author them."""
    from dvd.menu.author import author_menus
    from dvd.menu.layout import expand, overlapping
    from dvd.menu.pictures import background_image, button_pictures, layer_images, logo_image
    from dvd.menu.render import render_page
    from dvd.menu.templates import template

    p = prepared[0]
    frame = (p.target.width, p.target.height, p.target.dar)
    display = (round(p.target.height * p.target.dar), p.target.height)
    pages = expand(project, [q.info for q in prepared])
    for page in pages:
        for a, b in overlapping({btn.id: btn.rect for btn in page.buttons}):
            warnings.append(f"menu page {page.id}: buttons {a} and {b} overlap")
    try:
        backdrop = background_image(project.menus.background, p.source, p.info, project_dir,
                                    display)  # fmt: skip
    except ValueError as exc:
        raise BuildError(str(exc)) from None
    thumbs = button_pictures(pages, [q.source for q in prepared], [q.info for q in prepared],
                             display)  # fmt: skip
    tpl = template(project.menus.template)
    try:
        logo = logo_image(project.menus.logo, project_dir)
        pictures = layer_images(pages, project_dir)
    except ValueError as exc:
        raise BuildError(str(exc)) from None
    rendered = {page.id: render_page(page, frame, backdrop, thumbs, tpl, logo, pictures)
                for page in pages}  # fmt: skip
    videos, intros = {}, {}
    bg = project.menus.background
    if bg.motion and bg.frame:
        from dvd.menu.motion import motion_mpg

        first = next(page for page in pages if page.id == project.menus.first)
        over = render_page(first, frame, None, thumbs, tpl, logo, pictures, transparent=True)
        wanted = resolve_profiles(project.disc.profiles)["encoder"]
        start = parse_timecode(bg.frame)
        if bg.intro:
            intros[first.id] = motion_mpg(
                p.source,
                p.info,
                start,
                bg.intro,
                project.disc.standard,
                p.target.dar,
                over.background,
                work_dir / "motion",
                "intro",
                wanted,
                p.target.crop,
                intro=True,
            )
            start += bg.intro
        mpg = motion_mpg(p.source, p.info, start, bg.motion, project.disc.standard, p.target.dar,
                         over.background, work_dir / "motion", "menu", wanted,
                         p.target.crop)  # fmt: skip
        videos[first.id] = (mpg, bg.motion / float(p.target.speedup))
    if project.menus.music and project.menus.first not in videos:
        from dvd.menu.author import MUSIC_MAX, music_mpg

        music = Path(project.menus.music)
        music = music if music.is_absolute() else project_dir / music
        try:
            length = probe(music).duration or 0.0
        except Exception as exc:  # noqa: BLE001 (any unreadable file: say which)
            raise BuildError(f"menu music {music.name} cannot be read: {exc}") from None
        if length < 2:
            raise BuildError(f"menu music {music.name} is too short")
        seconds = min(length, MUSIC_MAX)
        first = project.menus.first
        (work_dir / "motion").mkdir(parents=True, exist_ok=True)
        mpg = music_mpg(rendered[first].background, music, seconds, project.disc.standard,
                        p.target.dar, work_dir / "motion" / "music.mpg")  # fmt: skip
        videos[first] = (mpg, seconds)
    if project.menus.moving_thumbs:
        from dvd.menu.motion import thumb_rects, thumbs_mpg

        wanted = resolve_profiles(project.disc.profiles)["encoder"]
        for page in pages:
            shots = [b for b in page.buttons if b.thumb is not None]
            if not shots or page.id in videos:
                continue
            clips = []
            for b in shots:
                q = prepared[b.thumb_title]
                start = b.thumb_choices[0] if len(b.thumb_choices) == 1 else b.thumb + 1.0
                clips.append((q.source, q.info, start, q.target.crop))
            seconds = project.menus.moving_thumbs
            mpg = thumbs_mpg(rendered[page.id].background, clips, thumb_rects(page, frame),
                             seconds, project.disc.standard, p.target.dar, work_dir / "motion",
                             f"thumbs-{page.id}", wanted)  # fmt: skip
            videos[page.id] = (mpg, float(seconds))
    return author_menus(pages, rendered, project.menus.first, project.disc.standard,
                        p.target.dar, work_dir, len(project.titles),
                        project.menus.timeout, videos, intros,
                        project.menus.transition)  # fmt: skip


def _intro_path(project_file: Path, intro) -> Path:
    path = Path(intro.file)
    return path if path.is_absolute() else project_file.parent / path


def _mux(project: Project, m2v: Path, audio: list[Path], out: Path) -> Path:
    """FFmpeg's DVD muxer, or ours with our own authoring (a VOBU per GOP, so chapters land
    on their frame)."""
    if project.disc.authoring == "own":
        try:
            return psmux.mux(m2v, audio, out)
        except psmux.MuxError as exc:
            raise BuildError(f"mux: {exc}") from None
    return mux(m2v, audio, out)


def _intro_vob(project: Project, info: SourceInfo, film: _Prepared, budget: Plan,
               work_dir: Path, k: int, report: Progress,
               kind: str = "intro") -> AuthorTitle:  # fmt: skip
    """An intro (or hidden) clip as a disc title: no crop, the film's aspect, first audio
    track as stereo AC-3."""
    v = info.main_video
    if v is None:
        raise BuildError(f"{kind} {info.path.name} has no video track")
    video = Video(crop="none", aspect=film.target.aspect)
    try:
        target = plan_target(v, project.disc.standard, video)
    except UnsupportedSource as exc:
        raise BuildError(f"{kind} {info.path.name}: {exc}") from None
    tag = f"{kind[0]}{k:02}"
    report(f"{kind} {k}", 0.0)
    clip = build_clip(info.path, v, target, video, duration=info.duration)
    settings = EncodeSettings(
        bitrate=budget.video_kbps, maxrate=budget.peak_kbps, aspect=target.aspect,
        standard=project.disc.standard, pulldown=target.pulldown, interlaced=target.interlaced,
    )  # fmt: skip
    wanted = resolve_profiles(project.disc.profiles)["encoder"]
    encoder, _note = encoders.choose(wanted)
    m2v = encoders.encode(encoder, clip, work_dir / f"{tag}.m2v", settings,
                          work_dir / f"{tag}_{encoder}")  # fmt: skip
    compliance = check_video(m2v, project.disc.standard)
    if not compliance.ok:
        raise BuildError(f"{kind} {k} video is not DVD compliant: "
                         + "; ".join(compliance.errors))  # fmt: skip
    audio = []
    if info.audio:
        a = info.audio[0]
        offset = (a.start_time - v.start_time) * 1000
        out = work_dir / f"{tag}_a0.ac3"
        audio.append(encode_ac3(info.path, a.index, out, "2.0", 192, target.speedup,
                                delay_ms=offset, source_channels=a.channels))  # fmt: skip
    mpg = _mux(project, m2v, audio, work_dir / f"{tag}.mpg")
    return AuthorTitle(vob=mpg.name, aspect=target.aspect)


def build(
    project_file: Path,
    out_dir: Path | None = None,
    work_dir: Path | None = None,
    progress: Progress | None = None,
    make_iso: bool = True,
    authoring: str | None = None,
    fresh: bool = False,
) -> BuildResult:
    """`authoring`: "dvdauthor" or "own", in place of the project's choice. Encoded video
    and audio whose inputs have not changed since the last build are used again (a menu
    change does not encode the film again); `fresh` encodes everything anew."""
    project_file = Path(project_file).resolve()
    project = load(project_file)
    if authoring is not None:
        project.disc.authoring = authoring
    name = safe_name(project.disc.name)
    out_dir = out_dir or project_file.parent / name
    work_dir = work_dir or default_work_dir(project_file, name)
    use_threads()
    work_dir.mkdir(parents=True, exist_ok=True)

    def report(stage: str, fraction: float) -> None:
        if progress:
            progress(stage, fraction)

    warnings = []

    prepared = _prepare(project, project_file, warnings, report)
    intro_infos = [probe(_intro_path(project_file, i)) for i in project.first_play]
    clips = project.menus.hidden_clips() if project.menus is not None else []
    hidden_infos = [probe(_intro_path(project_file, h)) for h in clips]
    # Intros and hidden clips are short; they share the films' bit rate, so the plan counts
    # their time too.
    total = sum(p.duration for p in prepared) + sum(
        i.duration or 0 for i in [*intro_infos, *hidden_infos]
    )
    audio_avg = sum(p.duration * sum(a.bitrate for a in p.title.audio) for p in prepared) / total
    budget = plan(
        project.disc.media,
        total,
        [round(audio_avg)],
        subtitle_tracks=max(len(t.subtitles) for t in project.titles),
        peak_kbps=resolve_profiles(project.disc.profiles)["peak_kbps"],
    )
    warnings += budget.warnings
    if not budget.fits or budget.video_kbps <= 0:
        raise BuildError(f"the titles do not fit on {project.disc.media.upper()}")
    iso_path = out_dir / f"{name}.iso" if make_iso else None
    for need in disk_needs(budget.estimated_bytes, work_dir, out_dir, iso_path):
        if not need.enough:
            raise BuildError(f"not enough free space on {need.drive}: the build needs about "
                             f"{gb(need.needed)}, {gb(need.free)} is free")  # fmt: skip

    disc_settings = resolve_profiles(project.disc.profiles)

    def sub_style(name: str):
        try:
            base = load_style(name)
        except StyleError as exc:
            raise BuildError(str(exc)) from None
        return for_viewing(base, disc_settings["subtitle_size"], disc_settings["safe_area"])

    author_titles = []
    reused: list[str] = []
    for n, p in enumerate(prepared, start=1):
        tag = f"t{n:02}"
        tracks = disc_audio(p.title)
        audio_files = []
        night = disc_settings["audio_night"]
        for i, a in enumerate(tracks):
            report(f"title {n} audio {i + 1}", 0.0)
            source_track = next(t for t in p.info.audio if t.index == a.track)
            # Disc audio and video both start at 0; keep the file's own offset between them.
            offset = (source_track.start_time - p.info.main_video.start_time) * 1000
            delay = a.delay + offset
            copy = can_copy(source_track, a.channels, p.target.speedup, delay, night)
            out = work_dir / f"{tag}_a{i}.ac3"
            key = _key(source=_stamp(p.source), track=a.track, channels=a.channels,
                       bitrate=a.bitrate, speedup=p.target.speedup,
                       pitch=disc_settings["audio_pitch"], delay=delay, night=night,
                       source_channels=source_track.channels, copy=copy)  # fmt: skip
            if not fresh and _reusable(out, key):
                reused.append(f"title {n} audio {i + 1}")
                audio_files.append(out)
                continue
            _forget(out)
            audio_files.append(
                encode_ac3(
                    p.source,
                    a.track,
                    out,
                    a.channels,
                    a.bitrate,
                    p.target.speedup,
                    disc_settings["audio_pitch"],
                    delay_ms=delay,
                    night=night,
                    source_channels=source_track.channels,
                    copy=copy,
                )  # fmt: skip
            )
            _remember(out, key)
        chapters = chapter_frames(p.title, p.info, p.target, p.frames)
        settings = EncodeSettings(
            bitrate=budget.video_kbps,
            maxrate=budget.peak_kbps,
            aspect=p.target.aspect,
            standard=project.disc.standard,
            pulldown=p.target.pulldown,
            interlaced=p.target.interlaced,
            chapters=chapters,
        )
        title_settings = resolve_profiles(project.disc.profiles, p.title.video.overrides)
        encoder, note = encoders.choose(title_settings["encoder"])
        if note:
            warnings.append(f"title {n}: {note}")
        m2v = work_dir / f"{tag}.m2v"
        key = _key(source=_stamp(p.source), video=p.title.video.model_dump(mode="json"),
                   profiles=project.disc.profiles.model_dump(mode="json"),
                   settings=title_settings, target=p.target, frames=p.frames,
                   encode=settings, encoder=encoder)  # fmt: skip
        if not fresh and _reusable(m2v, key):
            reused.append(f"title {n} video")
            report(f"title {n} video", 1.0)
        else:
            _forget(m2v)
            m2v = encoders.encode(
                encoder,
                disc_clip(project, p),
                m2v,
                settings,
                work_dir / f"{tag}_{encoder}",
                progress=lambda f, n=n: report(f"title {n} video", f),
            )
            _remember(m2v, key)
        report(f"title {n} check", 0.0)
        compliance = check_video(m2v, project.disc.standard)
        if not compliance.ok:
            raise BuildError(
                f"title {n} video is not DVD compliant: " + "; ".join(compliance.errors)
            )
        warnings += [f"title {n}: {w}" for w in compliance.warnings]
        report(f"title {n} mux", 0.0)
        mpg = _mux(project, m2v, audio_files, work_dir / f"{tag}.mpg")
        subs = disc_subtitles(p.title)
        for i, sub in enumerate(subs):
            cues = retime(_subtitle_cues(sub, p, project_file, work_dir / f"{tag}_s{i}.srt"),
                          float(p.target.speedup))  # fmt: skip
            before = mpg
            mpg = add_subtitle_stream(
                mpg,
                work_dir / f"{tag}_s{i}.mpg",
                cues,
                i,
                (p.target.width, p.target.height, p.target.dar),
                project.disc.standard,
                work_dir / f"{tag}_subs",
                forced=sub.forced,
                style=sub_style(sub.style),
                progress=lambda f, n=n, i=i: report(f"title {n} subtitles {i + 1}", f),
                placement=placement(p.target),
                band=sub.band,
                keep_colour=sub.keep_colour,
            )
            if before != mpg:
                before.unlink(missing_ok=True)  # only the last stream of the chain is needed
        muxed = check_mux(mpg)
        if not muxed.ok:
            raise BuildError(f"title {n} program stream is not DVD compliant: "
                             + "; ".join(muxed.errors))  # fmt: skip
        author_titles.append(
            AuthorTitle(
                vob=mpg.name,
                aspect=p.target.aspect,
                audio_langs=[a.lang for a in tracks],
                chapters=[timecode(f / Fraction(p.target.fps)) for f in chapters],
                subtitle_langs=[s.lang for s in subs],
                subtitles_on=bool(subs) and subs[0].default,
            )
        )
    menus = None
    if project.menus is not None:
        report("menus", 0.0)
        menus = _menus(project, prepared, project_file.parent, work_dir, warnings)
    intros = [
        _intro_vob(project, info, prepared[0], budget, work_dir, k, report)
        for k, info in enumerate(intro_infos, start=1)
    ]
    hidden = [
        _intro_vob(project, info, prepared[0], budget, work_dir, k, report, "hidden")
        for k, info in enumerate(hidden_infos, start=1)
    ]
    if intros or hidden:
        from PySide6.QtGui import QColor, QImage

        from dvd.author.dvdauthor import VMGM_STILL
        from dvd.menu.author import still_mpg
        from dvd.subs.render import _qt

        _qt()
        t = prepared[0].target
        black = QImage(t.width, t.height, QImage.Format.Format_RGB888)
        black.fill(QColor(16, 16, 16))
        still_mpg(black, project.disc.standard, t.dar, work_dir / VMGM_STILL)
    report("authoring", 0.0)
    locked = {k: NO_SKIP for k, intro in enumerate(project.first_play, start=1)
              if not intro.skippable}  # fmt: skip

    def author_disc() -> Path:
        if project.disc.authoring == "own":
            xml = work_dir / "dvdauthor.xml"  # the same description dvdauthor would get
            xml.write_text(dvdauthor_xml(author_titles, project.disc.standard, menus=menus,
                                         intros=intros, at_end=project.at_end, hidden=hidden),
                           encoding="utf-8")  # fmt: skip
            # Intros are titleset 2 (titleset 1 holds the film), one PGC each.
            return author_xml(xml, out_dir, uops={(2, k): m for k, m in locked.items()})
        video_ts = author(author_titles, project.disc.standard, work_dir, out_dir, menus=menus,
                          intros=intros, at_end=project.at_end, hidden=hidden)  # fmt: skip
        if locked:  # dvdauthor writes no UOP masks: patch them in
            restrict(video_ts, 2, locked)
        return video_ts

    video_ts = author_disc()
    brk, why = (None, "")
    if project.disc.media == "dvd9":
        brk, why = choose_layer_break(video_ts)
        for _attempt in range(3):  # a new cell can grow the IFO and move the VOBs a little
            if brk is not None or not why or "larger than two layers" in why:
                break
            point = split_point(video_ts)
            if point is None or not 1 <= point[0] <= len(author_titles):
                break
            report("layer break", 0.0)
            t = author_titles[point[0] - 1]
            author_titles[point[0] - 1] = replace(t, cells=[*t.cells, timecode(point[1])])
            video_ts = author_disc()
            brk, why = choose_layer_break(video_ts)
    expected = [(len(t.chapters or [0]), q.duration) for t, q in zip(author_titles, prepared,
                                                                     strict=True)]  # fmt: skip
    warnings += check_disc(video_ts, expected, len(intros) + len(hidden), menus is not None,
                           project.at_end, locked)  # fmt: skip
    warnings += [f"disc rules: {f}" for f in validate_disc(video_ts)]
    iso = None
    if make_iso:
        iso = write_iso(
            video_ts,
            out_dir / f"{name}.iso",
            project.disc.name,
            progress=lambda f: report("iso", f),
        )
    if iso is not None and brk is not None:
        write_dvd_file(iso, brk)
    elif iso is not None and why:
        warnings.append(f"layer break: {why}; choose it in the burning program")
    report("done", 1.0)
    return BuildResult(video_ts, budget, warnings, iso, brk, reused)
