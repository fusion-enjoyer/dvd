from pathlib import Path

import pytest
from test_project import bluray_info

from dvd.project import new_project
from dvd.project.edit import (
    add_subtitle_file,
    guess_language,
    remove_subtitle_file,
    set_audio_included,
    set_default_audio,
    set_default_subtitle,
    set_subtitle_included,
)


@pytest.fixture
def setup(tmp_path: Path):
    info = bluray_info(tmp_path / "x.mkv")
    return new_project(info, tmp_path).titles[0], info, tmp_path


def test_remove_and_re_add_audio_keeps_source_order(setup):
    title, info, _ = setup
    set_audio_included(title, info, 1, False)
    assert [a.track for a in title.audio] == [2]
    set_audio_included(title, info, 1, True)
    assert [a.track for a in title.audio] == [1, 2]
    assert title.audio[0].channels == "5.1" and title.audio[0].bitrate == 448


def test_removing_the_default_audio_moves_default(setup):
    title, info, _ = setup
    set_default_audio(title, 2)
    set_audio_included(title, info, 2, False)
    assert title.audio[0].default


def test_subtitle_include_and_default(setup):
    title, _, _ = setup
    set_subtitle_included(title, 3, "tur", False)
    assert [s.track for s in title.subtitles] == [4]  # the PGS track stays
    set_subtitle_included(title, 4, "eng", False)
    assert title.subtitles == []
    set_subtitle_included(title, 3, "tur", True)
    set_default_subtitle(title, 3)
    assert title.subtitles[0].lang == "tr" and title.subtitles[0].default
    set_default_subtitle(title, None)
    assert not title.subtitles[0].default


@pytest.mark.parametrize(
    ("name", "lang"),
    [("Film.tr.srt", "tr"), ("film_eng.srt", "en"), ("Film Türkçe.srt", "tr"),
     ("film.German.srt", "de"), ("altyazi.srt", "tr")],
)  # fmt: skip
def test_guess_language(name, lang):
    assert guess_language(Path(name)) == lang


def test_add_and_remove_srt_file(setup):
    title, _, project_dir = setup
    sub = add_subtitle_file(title, project_dir / "alt" / "film.en.srt", project_dir)
    assert sub.file == "alt/film.en.srt" and sub.lang == "en"
    set_default_subtitle(title, "alt/film.en.srt")
    assert sub.default
    remove_subtitle_file(title, "alt/film.en.srt")
    assert all(s.file is None for s in title.subtitles)


def test_default_audio_with_a_stereo_copy_marks_one_track(setup):
    """The 5.1 track and its stereo copy share a source stream; only the first is the
    default, and the project still saves and loads."""
    from dvd.profiles import resolve
    from dvd.project import load, save
    from dvd.project.edit import apply_audio_profile
    from dvd.project.model import Profiles

    title, info, tmp_path = setup
    set_default_audio(title, 1)  # the 5.1 track
    apply_audio_profile(title, info, resolve(Profiles(audio="hepsi")))
    assert [(a.track, a.channels) for a in title.audio] == [(1, "5.1"), (1, "2.0"), (2, "2.0")]
    set_default_audio(title, 2)
    set_default_audio(title, 1)
    assert [a.default for a in title.audio] == [True, False, False]
    project = new_project(info, tmp_path)
    project.titles[0] = title
    save(project, tmp_path / "kopya.dvd.yaml")
    assert load(tmp_path / "kopya.dvd.yaml").titles[0].audio[0].default


def test_an_invalid_project_is_not_saved(setup):
    from dvd.project import ProjectError, load, new_project, save

    title, info, tmp_path = setup
    project = new_project(info, tmp_path)
    path = tmp_path / "gecerli.dvd.yaml"
    save(project, path)
    for a in project.titles[0].audio:
        a.default = True  # what the old default-audio edit did with a stereo copy
    with pytest.raises(ProjectError, match="only one audio track"):
        save(project, path)
    load(path)  # the file on disk is still the valid one
