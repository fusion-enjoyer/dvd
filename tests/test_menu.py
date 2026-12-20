from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from dvd.menu.layout import Button, auto_nav, chapter_page_ids, expand
from dvd.probe import Chapter, SourceInfo
from dvd.project.model import Audio, Disc, Menus, Project, Subtitle, Title


def project(chapters: int = 8, audio: int = 2, subs: int = 1, menus: dict | None = None):
    title = Title(
        source="film.mkv",
        audio=[Audio(track=i + 1, lang=("tr", "en")[i % 2], default=i == 1) for i in range(audio)],
        subtitles=[Subtitle(track=10 + i, lang="tr") for i in range(subs)],
    )
    p = Project(disc=Disc(name="Deneme", standard="pal"), titles=[title],
                menus=Menus.model_validate(menus or {}))  # fmt: skip
    marks = [Chapter(i * 400.0, (i + 1) * 400.0) for i in range(chapters)]
    info = SourceInfo(path=Path("film.mkv"), container="matroska", duration=3600.0, size=None,
                      bitrate=None, title=None, chapters=marks)  # fmt: skip
    return p, info


def test_standard_pages_link_to_each_other():
    p, info = project()
    pages = {pg.id: pg for pg in expand(p, info)}
    assert list(pages) == ["main", "chapters", "chapters-2", "languages"]
    main = pages["main"]
    assert [b.label for b in main.buttons] == ["Filmi oynat", "Bölümler", "Dil ayarları"]
    assert main.title == "Deneme"
    first, second = pages["chapters"], pages["chapters-2"]
    assert [b.id for b in first.buttons] == ["ch1", "ch2", "ch3", "ch4", "ch5", "ch6",
                                             "back", "next"]  # fmt: skip
    assert first.buttons[3].action.chapter == 4 and first.buttons[3].thumb == 1200.0
    assert [b.id for b in second.buttons] == ["ch7", "ch8", "prev", "back"]
    assert second.buttons[-2].action.page == "chapters"


def test_languages_follow_disc_stream_order():
    p, info = project()
    langs = next(pg for pg in expand(p, info) if pg.id == "languages")
    labels = {b.id: b.label for b in langs.buttons}
    assert labels["a0"] == "İngilizce  5.1"  # the default track is stream 0 on the disc
    assert labels["a1"] == "Türkçe  5.1"
    assert labels["s-off"] == "Kapalı" and labels["s0"] == "Türkçe"
    off = next(b for b in langs.buttons if b.id == "s-off")
    assert off.action.do == "subtitle" and off.action.stream is None
    assert [h for h, _ in langs.headings] == ["Ses", "Altyazı"]


def test_nothing_to_choose_drops_the_languages_button():
    p, info = project(audio=1, subs=0)
    main = expand(p, info)[0]
    assert [b.label for b in main.buttons] == ["Filmi oynat", "Bölümler"]


def test_auto_nav_moves_along_rows_and_columns():
    p, info = project()
    pages = {pg.id: pg for pg in expand(p, info)}
    nav = {b.id: b.nav for b in pages["chapters"].buttons}
    assert nav["ch1"]["right"] == "ch2" and nav["ch1"]["down"] == "ch4"
    assert nav["ch5"]["up"] == "ch2" and nav["ch4"]["down"] == "back"
    assert "left" not in nav["ch1"] and "up" not in nav["ch1"]  # edges: the highlight stays
    main = {b.id: b.nav for b in pages["main"].buttons}
    assert main["play"]["down"] == "chapters" and main["languages"]["up"] == "chapters"
    langs = {b.id: b.nav for b in pages["languages"].buttons}
    assert langs["a0"]["right"] == "s-off"


def test_hand_set_directions_are_kept():
    from dvd.project.model import MenuAction

    a = Button("a", "A", MenuAction(do="play"), (0.1, 0.1, 0.2, 0.1), {"down": "c"})
    b = Button("b", "B", MenuAction(do="play"), (0.1, 0.3, 0.2, 0.1))
    c = Button("c", "C", MenuAction(do="play"), (0.1, 0.5, 0.2, 0.1))
    auto_nav([a, b, c])
    assert a.nav["down"] == "c" and b.nav["up"] == "a" and c.nav["up"] == "b"


def test_custom_pages_and_validation():
    menus = {"pages": ["main", {"id": "extra", "title": "Ekstralar", "buttons": [
        {"id": "making", "label": "Kamera arkası", "action": {"do": "play", "chapter": 3}},
        {"id": "home", "label": "Geri", "action": {"do": "page", "page": "main"}},
    ]}]}  # fmt: skip
    p, info = project(menus=menus)
    pages = {pg.id: pg for pg in expand(p, info)}
    assert [b.label for b in pages["main"].buttons] == ["Filmi oynat"]  # extra is custom
    assert pages["extra"].buttons[0].nav["down"] == "home"
    with pytest.raises(ValidationError, match="unknown page"):
        Menus.model_validate({"pages": [{"id": "x", "buttons": [
            {"id": "b", "label": "B", "action": {"do": "page", "page": "nowhere"}}]}],
            "first": "x"})  # fmt: skip
    with pytest.raises(ValidationError, match="not a standard page"):
        Menus.model_validate({"pages": ["bilinmeyen"]})
    assert chapter_page_ids("chapters", 13) == ["chapters", "chapters-2", "chapters-3"]


@pytest.mark.parametrize("name", ["minimal", "sinematik", "2000ler", "dizi"])
@pytest.mark.parametrize(("standard_h", "aspect"), [(576, (16, 9)), (480, (4, 3))])
def test_rendered_pages_fit_dvd_limits(standard_h, aspect, name):
    from fractions import Fraction

    from dvd.menu.render import render_page
    from dvd.menu.templates import template

    p, info = project(menus={"template": name})
    for page in expand(p, info):
        r = render_page(page, (720, standard_h, Fraction(*aspect)), None, None, template(name))
        assert (r.background.width(), r.background.height()) == (720, standard_h)
        boxes = []
        for overlay in (r.highlight, r.select):
            assert overlay.shape == (standard_h, 720, 4)
            assert len({tuple(c) for c in overlay.reshape(-1, 4)}) <= 4
        for b, (x0, y0, x1, y1) in r.buttons:
            assert all(v % 2 == 0 for v in (x0, y0, x1, y1))
            assert 0 <= x0 < x1 <= 720 and 0 <= y0 < y1 <= standard_h
            assert r.highlight[y0:y1, x0:x1, 3].any(), b.id  # every button lights up
            boxes.append((x0, y0, x1, y1))
        for i, a in enumerate(boxes):  # button areas never overlap
            for c in boxes[i + 1 :]:
                assert a[2] <= c[0] or c[2] <= a[0] or a[3] <= c[1] or c[3] <= a[1]
        inside = np.zeros((standard_h, 720), bool)
        for x0, y0, x1, y1 in boxes:
            inside[y0:y1, x0:x1] = True
        assert not r.highlight[~inside, 3].any()  # nothing lights up outside the buttons


def test_background_picture_covers_the_frame(tmp_path):
    from fractions import Fraction

    from PySide6.QtGui import QColor, QImage

    from dvd.menu.pictures import background_image
    from dvd.menu.render import render_page
    from dvd.project.model import MenuBackground

    p, info = project()
    img = QImage(400, 300, QImage.Format.Format_RGB32)
    img.fill(QColor(200, 30, 30))
    img.save(str(tmp_path / "bg.png"))
    bg = background_image(MenuBackground(image="bg.png"), Path("x"), info, tmp_path, (1024, 576))
    r = render_page(expand(p, info)[0], (720, 576, Fraction(16, 9)), bg)
    right = r.background.pixelColor(700, 300)  # far from the shaded text column
    assert right.red() > 100 and right.green() < 60
    plain = background_image(MenuBackground(color="#204060"), Path("x"), info, tmp_path,
                             (64, 36))  # fmt: skip
    assert plain.pixelColor(5, 5) == QColor("#204060")


def test_no_chapter_page_for_a_film_without_chapters():
    p, info = project(chapters=0)
    pages = expand(p, info)
    assert [pg.id for pg in pages] == ["main", "languages"]
    assert [b.label for b in pages[0].buttons] == ["Filmi oynat", "Dil ayarları"]


def test_languages_page_only_shows_columns_with_a_choice():
    p, info = project(audio=2, subs=0)
    langs = next(pg for pg in expand(p, info) if pg.id == "languages")
    assert [h for h, _ in langs.headings] == ["Ses"]
    p, info = project(audio=1, subs=2)
    langs = next(pg for pg in expand(p, info) if pg.id == "languages")
    assert [h for h, _ in langs.headings] == ["Altyazı"]


def test_simulator_walks_the_menus_with_the_disc_commands():
    from dvd.menu.simulator import Simulator

    p, info = project(chapters=8, audio=2, subs=1)
    sim = Simulator(expand(p, info), "main", subtitles_on=False)
    assert sim.page.id == "main" and sim.button.id == "play"
    sim.move("down")
    sim.press()
    assert sim.page.id == "chapters" and sim.button.id == "ch1"
    sim.move("down")  # ch4
    sim.move("down")  # bottom row: Ana menü
    sim.move("right")  # Sonraki ›
    sim.press()
    assert sim.page.id == "chapters-2"
    sim.press()  # ch7 is the first button there
    assert sim.state.playing == (1, 7)

    sim.menu_key()
    assert sim.page.id == "main" and sim.state.playing is None
    sim.move("down")
    sim.move("down")
    sim.press()
    assert sim.page.id == "languages"
    sim.move("down")  # a1: Türkçe
    sim.press()
    assert sim.state.audio == 1 and sim.button.id == "a1"  # cursor stays on the choice
    sim.move("right")  # nearest in the subtitle column
    while sim.button.id != "s0":
        sim.move("down")
    sim.press()
    assert sim.state.subtitle == 0 and sim.button.id == "s0"
    sim.move("up")
    sim.press()
    assert sim.state.subtitle is None and sim.button.id == "s-off"


def test_simulator_rejects_unknown_commands():
    from dvd.menu.simulator import Simulator, SimulatorError

    p, info = project()
    sim = Simulator(expand(p, info), "main")
    with pytest.raises(SimulatorError):
        sim.run("g3 += 1;")
    with pytest.raises(SimulatorError):
        sim.run("jump menu 9;")


def test_templates_place_the_main_buttons():
    p, info = project(menus={"template": "sinematik"})
    main = expand(p, info)[0]
    ys = {round(b.rect[1], 3) for b in main.buttons}
    assert len(ys) == 1  # one row
    xs = [b.rect[0] + b.rect[2] / 2 for b in main.buttons]
    assert sum(xs) / len(xs) == pytest.approx(0.5)  # centred
    assert main.buttons[0].nav["right"] == "chapters" and "down" not in main.buttons[0].nav
    p, info = project(menus={"template": "2000ler"})
    main = expand(p, info)[0]
    assert all(b.rect[0] + b.rect[2] / 2 == pytest.approx(0.5) for b in main.buttons)
    with pytest.raises(ValidationError):
        Menus.model_validate({"template": "../yok"})  # user names, but no paths


def test_uppercase_labels_keep_turkish_letters():
    from dvd.menu.render import _case
    from dvd.menu.templates import template

    assert _case("Dil ayarları", template("sinematik")) == "DİL AYARLARI"
    assert _case("Dil ayarları", template("minimal")) == "Dil ayarları"


def test_editor_changes_override_the_generated_buttons():
    menus = {"pages": [{"id": "main", "kind": "main", "edits": {
        "play": {"rect": [0.6, 0.7, 0.3, 0.06], "label": "Başlat"},
        "languages": {"up": "play"},
    }}, "chapters", "languages"]}  # fmt: skip
    p, info = project(menus=menus)
    main = expand(p, info)[0]
    play = main.buttons[0]
    assert play.label == "Başlat" and play.rect == (0.6, 0.7, 0.3, 0.06)
    langs = next(b for b in main.buttons if b.id == "languages")
    assert langs.nav["up"] == "play"  # hand-set, although "chapters" is nearer
    with pytest.raises(ValidationError, match="inside the frame"):
        outside = {"play": {"rect": [0.9, 0.5, 0.3, 0.1]}}
        Menus.model_validate({"pages": [{"id": "main", "kind": "main", "edits": outside}]})


def series_project(episodes: int = 8):
    from dvd.project.model import SeriesDisc

    audio = [Audio(track=1, lang="tr", default=True)]
    titles = [Title(source=f"e{i}.mkv", name=f"{i + 5}. bölüm", audio=audio)
              for i in range(episodes)]  # fmt: skip
    menus = Menus.model_validate({"pages": ["main", "chapters", "episodes", "languages"]})
    p = Project(disc=Disc(name="Dizi S01 - Disk 2", standard="pal"), titles=titles, menus=menus,
                series=SeriesDisc(name="Dizi S01", disc=2, discs=3))  # fmt: skip
    infos = [SourceInfo(path=Path(f"e{i}.mkv"), container="matroska", duration=2400.0,
                        size=None, bitrate=None, title=None) for i in range(episodes)]  # fmt: skip
    return p, infos


def test_series_disc_menus_list_episodes_and_play_all():
    p, infos = series_project()
    pages = {pg.id: pg for pg in expand(p, infos)}
    assert list(pages) == ["main", "episodes", "episodes-2"]  # no chapters, one language
    main = pages["main"]
    assert main.title == "Dizi S01" and main.subtitle == "Disk 2 / 3"
    assert [b.label for b in main.buttons] == ["Hepsini oynat", "Bölümler"]
    assert main.buttons[0].action.all
    first = pages["episodes"].buttons[0]
    assert first.label == "5. bölüm" and first.action.title == 1 and not first.action.all
    seventh = pages["episodes-2"].buttons[0]
    assert (seventh.action.title, seventh.thumb_title, seventh.thumb) == (7, 6, 240.0)


def test_play_all_and_single_episode_commands():
    from dvd.author.dvdauthor import AuthorMenu, AuthorTitle, dvdauthor_xml
    from dvd.menu.author import commands
    from dvd.menu.simulator import Simulator

    p, infos = series_project(3)
    pages = expand(p, infos)
    cmds = commands(pages)
    assert dict(cmds["main"])["play"] == "g1 = 1; jump title 1;"
    assert dict(cmds["episodes"])["ep2"] == "g1 = 0; jump title 2;"
    titles = [AuthorTitle(f"t{i}.mpg", "16:9", ["tr"]) for i in (1, 2, 3)]
    xml = dvdauthor_xml(titles, "pal", menus=[AuthorMenu("m.mpg", cmds["main"], "root")])
    assert (
        xml.count("<post>if (g1 == 1) jump title") == 2
        and "<post>call menu entry root;</post>" in xml
    )
    sim = Simulator(pages, "main")
    sim.press()
    assert sim.state.registers[1] == 1 and sim.state.playing == (1, 1)


def test_chapter_buttons_carry_picture_choices():
    p, info = project(chapters=3)
    p.titles[0].thumbs = {"0:06:40.000": "0:07:30.000"}
    buttons = {b.id: b for b in expand(p, info)[1].buttons}
    assert buttons["ch1"].thumb == 0.0 and buttons["ch1"].thumb_choices == (0.0, 1.0, 2.5, 5.0)
    assert buttons["ch2"].thumb == 400.0 and buttons["ch2"].thumb_choices == (450.0,)  # by hand
    with pytest.raises(ValidationError):
        Title(source="a.mkv", thumbs={"0:01:00": "bir dakika"})


def test_automatic_chapter_picture_skips_a_black_opening(tmp_path: Path):
    import subprocess

    from dvd import toolchain
    from dvd.menu.pictures import lively, pick_frames
    from dvd.probe import probe

    ffmpeg = toolchain.find_executable(["ffmpeg.exe", "ffmpeg"], toolchain.tool_dirs())
    if ffmpeg is None:
        pytest.skip("ffmpeg not installed")
    src = tmp_path / "karanlik.mkv"
    subprocess.run(
        [str(ffmpeg), "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=black:size=640x360:rate=25:duration=2",
         "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=6",
         "-filter_complex", "[0][1]concat=n=2:v=1", "-c:v", "libx264", "-preset", "ultrafast",
         str(src)],
        check=True,
    )  # fmt: skip
    info = probe(src)
    picked = pick_frames(src, info, {0.0: (0.0, 1.0, 2.5, 5.0), 3.0: ()}, (160, 90))
    assert lively(picked[0.0]) >= 18  # the black start was passed over for 2.5 s
    assert set(picked) == {0.0, 3.0}
    dull = pick_frames(src, info, {0.5: (0.5, 1.0)}, (160, 90))  # every candidate is black
    assert lively(dull[0.5]) < 18 and not dull[0.5].isNull()


def test_menu_frames_are_decoded_once_and_only_as_needed(tmp_path: Path, monkeypatch):
    """The preview redraws on every change; the chapter frames must not be decoded again, and
    candidates after the first lively one are not decoded at all."""
    import subprocess

    from dvd import toolchain
    from dvd.menu import pictures
    from dvd.probe import probe
    from dvd.video import frames

    ffmpeg = toolchain.find_executable(["ffmpeg.exe", "ffmpeg"], toolchain.tool_dirs())
    if ffmpeg is None:
        pytest.skip("ffmpeg not installed")
    src = tmp_path / "canli.mkv"
    subprocess.run(
        [str(ffmpeg), "-v", "error", "-y", "-f", "lavfi",
         "-i", "testsrc2=size=640x360:rate=25:duration=6", "-c:v", "libx264", "-preset",
         "ultrafast", str(src)],
        check=True,
    )  # fmt: skip
    info = probe(src)
    pictures.clear_frame_cache()
    seeks: list[float] = []
    real_grab = frames.grab

    def counting_grab(source, v, at, count=1):
        seeks.append(at)
        return real_grab(source, v, at, count)

    monkeypatch.setattr(frames, "grab", counting_grab)
    wanted = {0.0: (0.0, 1.0, 2.5, 5.0), 3.0: (3.0, 4.0)}
    first = pictures.pick_frames(src, info, wanted, (160, 90))
    assert seeks == [0.0, 3.0]  # the first candidates are lively: the rest are never decoded
    again = pictures.pick_frames(src, info, wanted, (160, 90))
    assert seeks == [0.0, 3.0]  # nothing decoded the second time
    assert again[0.0] == first[0.0]
    pictures.frame_images(src, info, [0.0], (320, 180))
    assert seeks == [0.0, 3.0, 0.0]  # another size is another picture
    assert pictures.frame_images(src, info, [1.0], (160, 90), cached_only=True) == {}
    pictures.clear_frame_cache()  # as when the program is opened again: the disk copy is used
    reopened = pictures.pick_frames(src, info, wanted, (160, 90), cached_only=True)
    assert set(reopened) == {0.0, 3.0} and seeks == [0.0, 3.0, 0.0]
    assert reopened[0.0].size() == first[0.0].size()
    pictures.clear_frame_cache(disk=True)
    assert pictures.pick_frames(src, info, wanted, (160, 90), cached_only=True) == {}


def test_layers_are_drawn_into_the_page_picture(tmp_path: Path):
    from fractions import Fraction

    from PySide6.QtGui import QColor, QImage

    from dvd.menu.pictures import layer_images
    from dvd.menu.render import render_page
    from dvd.project.model import MenuLayer

    green = QImage(40, 40, QImage.Format.Format_RGB32)
    green.fill(QColor(0, 200, 0))
    green.save(str(tmp_path / "logo.png"))
    layers = [
        {"kind": "shape", "rect": (0.0, 0.0, 0.5, 0.1), "color": "#ff0000"},
        {"kind": "text", "rect": (0.5, 0.0, 0.5, 0.1), "text": "Merhaba", "color": "#ffff00"},
        {"kind": "image", "rect": (0.7, 0.3, 0.2, 0.2), "image": "logo.png"},
    ]
    p, info = project(menus={"pages": [{"id": "main", "kind": "main", "layers": layers}]})
    page = expand(p, info)[0]
    assert [layer.kind for layer in page.layers] == ["shape", "text", "image"]
    pictures = layer_images([page], tmp_path)
    out = render_page(page, (720, 576, Fraction(16, 9)), layer_images=pictures).background
    w = out.width()
    assert out.pixelColor(20, 20).red() > 200 and out.pixelColor(20, 20).green() < 60
    assert out.pixelColor(round(0.8 * w), round(0.4 * 576)).green() > 150
    yellow = [out.pixelColor(x, y) for x in range(w // 2, w) for y in range(5, 55, 3)]
    assert any(c.red() > 200 and c.green() > 200 and c.blue() < 80 for c in yellow)
    with pytest.raises(ValidationError):
        MenuLayer(kind="text", rect=(0.1, 0.1, 0.2, 0.1))  # no text
    with pytest.raises(ValidationError):
        MenuLayer(kind="shape", rect=(0.9, 0.1, 0.2, 0.1))  # outside the frame
    page.layers = [MenuLayer(kind="image", rect=(0.1, 0.1, 0.2, 0.1), image="yok.png")]
    with pytest.raises(ValueError, match="yok.png"):
        layer_images([page], tmp_path)


def test_language_page_opens_on_the_current_choice():
    from dvd.menu.author import pre_commands
    from dvd.menu.simulator import Simulator

    p, info = project(chapters=0, audio=2, subs=1)
    pages = expand(p, info)
    pre = pre_commands(pages)
    assert pre["languages"] == ("if (g2 == 0) { if (audio == 0) button = 1024; "
                                "if (audio == 1) button = 2048; } g2 = 0;")  # fmt: skip
    sim = Simulator(pages, "main")
    sim.move("down")
    sim.press()
    assert sim.page.id == "languages" and sim.button.id == "a0"
    sim.move("down")
    sim.press()  # Türkçe: the cursor stays on it, not sent back by the page's pre
    assert sim.state.audio == 1 and sim.button.id == "a1"
    while sim.button.id != "s0":
        sim.move("right") if sim.button.id.startswith("a") else sim.move("down")
    sim.press()
    assert sim.button.id == "s0" and sim.state.subtitle == 0
    sim.menu_key()
    sim.move("down")
    sim.press()  # back on the page later: the cursor shows the audio playing now
    assert sim.page.id == "languages" and sim.button.id == "a1"

    p, info = project(chapters=0, audio=1, subs=2)  # subtitles only
    sim = Simulator(expand(p, info), "main", subtitles_on=True)
    sim.move("down")
    sim.press()
    assert sim.button.id == "s0"


def test_resume_random_and_timeout():
    from dvd.menu.author import commands, timeout_command
    from dvd.menu.simulator import Simulator

    p, info = project(chapters=0, audio=1, subs=0, menus={"resume": True, "timeout": 30})
    pages = expand(p, info)
    assert [b.id for b in pages[0].buttons] == ["play", "resume"]  # one title: no random
    sim = Simulator(pages, "main", titles=1, timeout=30)
    sim.move("down")
    sim.press()  # nothing was stopped yet: resume does nothing
    assert sim.state.playing is None
    sim.wait()
    assert sim.state.playing == (1, 1) and sim.state.registers[1] == 0
    sim.menu_key()
    sim.move("down")
    sim.press()
    assert sim.state.playing == (1, 1) and sim.state.log[-1] == "resume"
    assert timeout_command(3) == "g1 = 1; jump title 1;"

    p, info = project(chapters=0, audio=1, subs=0, menus={"shuffle": True})
    p.titles = [p.titles[0].model_copy() for _ in range(3)]
    pages = expand(p, [info] * 3)
    assert [b.id for b in pages[0].buttons] == ["play", "random"]
    random_cmd = dict(commands(pages, 3)["main"])["random"]
    assert random_cmd.startswith("g1 = 0; g3 = random(3); if (g3 == 1) jump title 1;")
    sim = Simulator(pages, "main", titles=3)
    sim.move("down")
    sim.press()
    assert sim.state.playing[0] in (1, 2, 3) and sim.state.registers[1] == 0


def test_hidden_clip_spot_is_reached_only_from_its_button():
    from fractions import Fraction

    from dvd.menu.author import commands
    from dvd.menu.render import render_page
    from dvd.menu.simulator import Simulator

    hidden = [{"file": "gizli.mkv", "after": "play", "direction": "right"}]
    p, info = project(chapters=8, audio=2, subs=0,
                      menus={"pages": [{"id": "main", "kind": "main", "hidden": hidden},
                                       "chapters", "languages"]})  # fmt: skip
    pages = expand(p, info)
    main = pages[0]
    egg = main.buttons[-1]
    assert egg.id == "egg1" and egg.hidden and egg.label == ""
    play = main.buttons[0]
    assert play.nav["right"] == "egg1" and set(egg.nav.values()) == {"play"}
    others = [b for b in main.buttons if b is not play and b is not egg]
    assert all("egg1" not in b.nav.values() for b in others)  # never reached by accident
    assert dict(commands(pages)["main"])["egg1"] == "g4 = 1; jump vmgm menu entry title;"
    sim = Simulator(pages, "main")
    sim.move("right")
    assert sim.button.id == "egg1"
    sim.press()
    assert sim.state.playing == (0, 1) and sim.state.registers[4] == 0
    r = render_page(main, (720, 576, Fraction(16, 9)))
    x, y, w, h = egg.rect
    rows, cols = r.highlight.shape[:2]
    cy, cx = round((y + h / 2) * rows), round((x + w / 2) * cols)
    assert r.highlight[cy, cx, 3] > 0 and r.select[cy, cx, 3] > 0  # a dot when lit
    corner = r.highlight[round(y * rows) + 1, round(x * cols) + 1]
    assert corner[3] == 0  # only a dot, not the whole spot


def test_user_templates_save_export_and_import(tmp_path: Path, monkeypatch):
    from dataclasses import replace

    from dvd.menu.templates import (
        TEMPLATES,
        TemplateError,
        export_template,
        import_template,
        list_templates,
        load_template,
        save_template,
        template,
    )

    monkeypatch.setenv("DVD_TEMPLATE_DIR", str(tmp_path / "tpl"))
    mine = replace(TEMPLATES["sinematik"], highlight=(255, 0, 0), uppercase=False)
    path = save_template("Kırmızı sinema", mine, "sinematik")
    text = path.read_text(encoding="utf-8")
    assert text.startswith("base: sinematik") and "uppercase: false" in text
    assert "marker" not in text  # only what differs from the base is written
    loaded = load_template("Kırmızı sinema")
    assert loaded.highlight == (255, 0, 0) and loaded.main == "row-bottom"
    assert list_templates()[-1] == "Kırmızı sinema"
    with pytest.raises(TemplateError):
        save_template("minimal", mine)
    shared = export_template("Kırmızı sinema", tmp_path / "paylas.yaml")
    assert import_template(shared) == "Kırmızı sinema 2"  # the name was taken
    assert load_template("Kırmızı sinema 2").highlight == (255, 0, 0)
    (tmp_path / "bozuk.yaml").write_text("base: yok\n", encoding="utf-8")
    with pytest.raises(TemplateError):
        import_template(tmp_path / "bozuk.yaml")
    (tmp_path / "bozuk.yaml").write_text("marker: daire\n", encoding="utf-8")
    with pytest.raises(TemplateError, match="marker"):
        import_template(tmp_path / "bozuk.yaml")
    assert template("silinmis") is TEMPLATES["minimal"]  # a project naming a missing one
    p, info = project(menus={"template": "Kırmızı sinema"})
    assert [b.rect[1] for b in expand(p, info)[0].buttons][0] > 0.7  # its row-bottom layout


def test_disc_map_follows_the_disc_commands():
    from dvd.menu.discmap import columns, disc_map
    from dvd.project.model import HiddenClip, Intro

    p, info = project(chapters=8, audio=2, subs=1, menus={"timeout": 30, "resume": True})
    p.first_play = [Intro(file="logo.mkv"), Intro(file="dir/uyari.mkv", skippable=False)]
    p.menus.pages[0].hidden = [HiddenClip(file="gizli.mkv", after="play")]
    m = disc_map(p, info)
    assert [[n.id for n in col] for col in columns(m)] == [
        ["start"], ["intro1", "intro2"],
        ["page:main", "page:chapters", "page:chapters-2", "page:languages"],
        ["title1", "hidden1"],
    ]  # fmt: skip
    assert m.node("intro2").note == "uyari.mkv · atlanamaz"
    edges = {(e.src, e.dst, e.style): e for e in m.edges}
    assert ("start", "intro1", "solid") in edges and ("intro2", "page:main", "solid") in edges
    assert edges[("page:chapters", "title1", "solid")].text == "bölüm 1–6"
    assert edges[("page:main", "title1", "dashed")].text == "Kaldığın yerden, 30 sn beklenince"
    assert edges[("page:main", "hidden1", "solid")].text == "gizli nokta"
    assert edges[("title1", "page:main", "dashed")].text == "bitince"
    p.menus, p.at_end = None, "stop"
    m = disc_map(p, info)
    assert {(e.src, e.dst) for e in m.edges} >= {("intro2", "title1"), ("title1", "end")}


def test_links_and_pages_change_from_the_disc_map():
    from dvd.menu.discmap import disc_map
    from dvd.menu.mapedit import MapEditError, add_link, add_page, links, remove_link, remove_page
    from dvd.project.model import HiddenClip

    p, info = project()
    made = [(b.id, b.rect) for b in expand(p, info)[0].buttons]
    assert links(p, info, "main") == ["title1", "page:chapters", "page:languages"]
    new = add_page(p, info, "main")
    assert new == "sayfa1"
    main = next(pg for pg in expand(p, info) if pg.id == "main")
    assert [(b.id, b.rect) for b in main.buttons][:3] == made  # the made-up buttons stayed put
    last = made[-1][1]
    assert main.buttons[-1].label == "Yeni sayfa" and main.buttons[-1].rect[1] > last[1]
    add_link(p, info, "sayfa1", "title1")
    edges = {(e.src, e.dst): e.text for e in disc_map(p, info).edges}
    assert edges[("page:main", "page:sayfa1")] == "Yeni sayfa"
    assert edges[("page:sayfa1", "page:main")] == "Geri"
    assert edges[("page:sayfa1", "title1")] == "Başlık 1"
    assert remove_link(p, info, "main", "page:languages") == 1
    assert ("page:main", "page:languages") not in {(e.src, e.dst) for e in disc_map(p, info).edges}
    with pytest.raises(MapEditError, match="chapters page"):
        add_link(p, info, "chapters", "title1")
    p.menus.pages[0].hidden = [HiddenClip(file="gizli.mkv", after="play")]
    with pytest.raises(MapEditError, match="hidden clip"):
        remove_link(p, info, "main", "title1")
    remove_page(p, info, "sayfa1")
    assert [pg.id for pg in p.menus.pages] == ["main", "chapters", "languages"]
    assert links(p, info, "main") == ["title1", "page:chapters"]
