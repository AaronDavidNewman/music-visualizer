"""The background color the user may pick (feature 050): the check of the setting, its conversion, and the pictures of the
nine image types that have a background (Contour has none and ignores it)."""

import numpy as np
import pytest
from PIL import Image

from app.services import background as bg
from app.services import energy_graphs as eg
from app.services.colormaps import MIDDLE_COLOR_ROW, lookup_table
from app.services.frame_rendering import write_frames
from app.services.key_area import KeyAreaData
from app.services.polychord import PolychordData
from app.services.recent_notes import RecentNoteData
from app.services.rhythm_circles import RhythmData
from app.services.spirograph import SpirographSettings

COLORMAP = "viridis"
PICKED = (13, 201, 97)  # a color that no colormap used here holds, so a pixel of it can only be background
MIDDLE_TYPES = ("decay", "decay-exp", "chromatic-decay", "polar-chords", "rhythm-circles")
BLACK_TYPES = ("chromatic-wireframe", "polychord", "spirograph")
NINE = MIDDLE_TYPES + BLACK_TYPES + ("energy-graphs",)


# ---- the setting --------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("text, normal", [("default", "default"), ("#1a2b3c", "#1a2b3c"), ("#1A2B3C", "#1a2b3c"), ("#FfFfFf", "#ffffff"), ("#000000", "#000000")])
def test_accepted_backgrounds_come_back_in_their_normal_form(text, normal):
    assert bg.check_background(text) == normal


@pytest.mark.parametrize("value", ["", "Default", "DEFAULT", "red", "#fff", "#1a2b3", "#1a2b3c4", "1a2b3c", "#gggggg", " #1a2b3c", "#1a2b3c ", None, 0, ("#000000",)])
def test_other_backgrounds_are_refused_with_the_message(value):
    with pytest.raises(ValueError) as error:
        bg.check_background(value)
    assert str(error.value) == bg.BACKGROUND_MESSAGE


def test_the_message_and_default():
    assert bg.DEFAULT_BACKGROUND == "default"
    assert bg.BACKGROUND_MESSAGE == "The background must be default or a color written as # and six hex digits, such as #1a2b3c."


def test_a_setting_becomes_none_or_its_color():
    assert bg.background_color("default") is None
    assert bg.background_color("#0d1Ae2") == (13, 26, 226)
    assert bg.background_color("#ffffff") == (255, 255, 255)
    with pytest.raises(ValueError):
        bg.background_color("#fff")


def test_the_color_given_to_the_drawing_is_checked():
    assert bg.check_background_color(None) is None
    assert bg.check_background_color((1, 2, 3)) == (1, 2, 3)
    assert bg.check_background_color([0, 255, 128]) == (0, 255, 128)
    for value in ((1, 2), (1, 2, 3, 4), (256, 0, 0), (-1, 0, 0), (1.0, 2, 3), (True, 0, 0), "#000000", 5):
        with pytest.raises(ValueError):
            bg.check_background_color(value)


def test_background_or_keeps_the_types_own_when_none_was_picked():
    assert bg.background_or(None, (32, 32, 32)) == (32, 32, 32)
    assert bg.background_or((1, 2, 3), (32, 32, 32)) == (1, 2, 3)


# ---- the pictures ---------------------------------------------------------------------------------------------------------------------------------


def notes(frames=8):
    """A few loud notes that change from frame to frame, the rest silent."""
    values = np.zeros((frames, 88))
    for f in range(frames):
        for i, n in enumerate((20 + f % 3, 27, 32 + f % 2, 39, 44)):
            values[f, n] = 1.0 - 0.15 * i
    return values


def draw(tmp_path, name, image_type, background=None, values=None):
    values = notes() if values is None else values
    frames = values.shape[0]
    extra = {}
    if image_type == "energy-graphs":
        levels = np.linspace(0.0, 1.0, frames * 84).reshape(frames, 84)
        key = KeyAreaData(np.zeros((frames, 12)), np.zeros((frames, 12)), np.zeros((frames, 12)), np.zeros((frames, 12)))
        extra["energy"] = RecentNoteData(levels.copy(), np.ones(frames), levels, key)
    if image_type == "rhythm-circles":
        extra["rhythm"] = RhythmData(np.cumsum(np.full((frames, 6), 0.02), axis=0))
    if image_type == "polychord":
        extra["polychord"] = PolychordData(np.full(frames, 100.0), 10.0)
    if image_type == "spirograph":
        extra["spirograph_settings"] = SpirographSettings(5, 8)
    directory = tmp_path / name
    write_frames(values, directory, colormap=COLORMAP, image_type=image_type, background=background, **extra)
    return [np.asarray(Image.open(p).convert("RGB")) for p in sorted(directory.glob("frame_*.png"))]


def own_background(image_type):
    if image_type in MIDDLE_TYPES:
        return tuple(int(c) for c in lookup_table(COLORMAP)[MIDDLE_COLOR_ROW])
    if image_type == "energy-graphs":
        return eg.BACKGROUND
    return (0, 0, 0)


def mask(picture, colour):
    return (picture == np.array(colour, dtype=np.uint8)).all(axis=2)


@pytest.mark.parametrize("image_type", NINE)
def test_a_picked_color_is_the_background_of_every_type_that_has_one(tmp_path, image_type):
    own = own_background(image_type)
    default = draw(tmp_path, "default", image_type)
    picked = draw(tmp_path, "picked", image_type, PICKED)
    assert len(default) == len(picked) == 8
    for before, after in zip(default, picked):
        assert tuple(before[0, 0]) == own and tuple(after[0, 0]) == PICKED  # the corner is empty in every type
        was, now = mask(before, own), mask(after, PICKED)
        assert now.mean() > 0.2  # most of the picture is background
        assert not (now & ~was).any()  # the picked color is only where the own background was
        assert not mask(after, own).all()


@pytest.mark.parametrize("image_type", NINE)
def test_none_is_the_types_own_background(tmp_path, image_type):
    pictures = draw(tmp_path, "none", image_type, None)
    assert all(tuple(p[0, 0]) == own_background(image_type) for p in pictures)


def test_the_drawn_colors_do_not_change_with_the_background(tmp_path):
    """Away from the background (a pixel of a drawn color, not blended), Energy graphs and Polar chords are the same."""
    for image_type in ("energy-graphs", "polar-chords"):
        own = own_background(image_type)
        before = draw(tmp_path, f"{image_type}-default", image_type)[3].astype(int)
        after = draw(tmp_path, f"{image_type}-picked", image_type, PICKED)[3].astype(int)
        far = (np.abs(before - np.array(own)).sum(axis=2) > 0) & (np.abs(after - np.array(PICKED)).sum(axis=2) > 0)
        same = (before == after).all(axis=2)
        assert same[far].mean() > 0.6, image_type  # drawn pixels stay; only blended edges move toward the new color


def test_energy_graphs_keep_their_ink_and_white_edges_on_a_picked_background(tmp_path):
    picture = draw(tmp_path, "energy", "energy-graphs", (255, 255, 0))[0]
    assert mask(picture, eg.INK).any()
    assert mask(picture, eg.EDGE).any()


def test_the_wireframe_hides_its_lines_with_the_picked_color(tmp_path):
    default = draw(tmp_path, "default", "chromatic-wireframe")
    picked = draw(tmp_path, "picked", "chromatic-wireframe", PICKED)
    for before, after in zip(default, picked):
        assert np.array_equal(mask(before, (0, 0, 0)), mask(after, PICKED))  # the canvas and every fill below a line


@pytest.mark.parametrize("image_type", ["contour"])
def test_contour_ignores_the_background(tmp_path, image_type):
    values = notes()
    plain = tmp_path / "plain"
    picked = tmp_path / "picked"
    write_frames(values, plain, colormap=COLORMAP, image_type=image_type)
    write_frames(values, picked, colormap=COLORMAP, image_type=image_type, background=PICKED)
    assert [p.read_bytes() for p in sorted(plain.glob("*.png"))] == [p.read_bytes() for p in sorted(picked.glob("*.png"))]


def test_write_frames_refuses_a_color_that_is_not_allowed_before_writing(tmp_path):
    for value in ((300, 0, 0), "#ffffff", (1, 2)):
        with pytest.raises(ValueError):
            write_frames(notes(), tmp_path / "x", image_type="decay", background=value)
    assert not (tmp_path / "x").exists()
