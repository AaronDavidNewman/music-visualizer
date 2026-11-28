"""The pictures of the ``energy-graphs`` image type (feature 048): 84 fixed piano-key boxes in two rows, colored by their levels."""

import time

import numpy as np
import pytest
from PIL import Image

from app.services import energy_graphs as eg
from app.services.colormaps import COLORMAPS, lookup_table
from app.services.recent_notes import RecentNoteData

from .frame_size import HEIGHT, WIDTH


def data_of(levels):
    levels = np.asarray(levels, dtype=np.float64)
    return RecentNoteData(levels.copy(), np.ones(levels.shape[0]), levels)


def draw(tmp_path, data, colormap="viridis", size=(WIDTH, HEIGHT), name="frames"):
    directory = tmp_path / name
    eg.write_energy_frames(data, colormap, directory, *size)
    return [np.asarray(Image.open(p).convert("RGB")) for p in sorted(directory.glob("frame_*.png"))]


def color(colormap, level):
    return lookup_table(colormap)[int(round(level * 255))].tolist()


def spread():
    """A level for each note, all different: 0 for A1 up to 1 for G#8."""
    return np.linspace(0.0, 1.0, 84)


def at(picture, pixel):
    x, y = pixel
    return picture[y, x].tolist()


def test_one_png_per_frame_in_rgb_of_the_usual_size(tmp_path):
    pictures = draw(tmp_path, data_of(np.zeros((3, 84))))
    assert len(pictures) == 3 and all(p.shape == (HEIGHT, WIDTH, 3) for p in pictures)
    assert sorted(p.name for p in (tmp_path / "frames").iterdir()) == ["frame_000000.png", "frame_000001.png", "frame_000002.png"]


def test_the_background_is_dark_grey_whatever_the_colormap(tmp_path):
    for colormap in ("viridis", "hot", "coolwarm"):
        picture = draw(tmp_path, data_of(np.zeros((1, 84))), colormap, name=colormap)[0]
        assert picture[2, WIDTH - 3].tolist() == list(eg.BACKGROUND) and picture[HEIGHT - 3, 2].tolist() == list(eg.BACKGROUND)


def test_the_top_of_every_box_shows_the_color_of_its_own_level_so_no_top_is_hidden(tmp_path):
    layout = eg._Layout(WIDTH, HEIGHT)
    picture = draw(tmp_path, data_of([spread()]))[0]
    for note, level in enumerate(spread()):
        assert at(picture, layout.top_center(note)) == color("viridis", level), note


def test_the_front_is_a_little_darker_than_the_top(tmp_path):
    layout = eg._Layout(WIDTH, HEIGHT)
    levels = np.full(84, 0.9)
    picture = draw(tmp_path, data_of([levels]), "hot")[0]
    top = color("hot", 0.9)
    for note in (0, 3, 20, 41):  # the front row: nothing stands in front of it
        assert at(picture, layout.front_center(note)) == [int(round(c * eg.FRONT_SHADE)) for c in top]


def test_a_level_of_0_is_the_first_color_and_1_the_last(tmp_path):
    layout = eg._Layout(WIDTH, HEIGHT)
    levels = np.zeros(84)
    levels[10] = 1.0
    picture = draw(tmp_path, data_of([levels]), "coolwarm")[0]
    assert at(picture, layout.top_center(10)) == color("coolwarm", 1.0)
    assert at(picture, layout.top_center(11)) == color("coolwarm", 0.0) and at(picture, layout.top_center(70)) == color("coolwarm", 0.0)


def test_the_boxes_stand_in_the_same_place_in_every_frame_and_only_their_colors_change(tmp_path):
    levels = np.array([np.full(84, 0.3), spread(), np.full(84, 0.95)])
    pictures = draw(tmp_path, data_of(levels))
    background = np.array(eg.BACKGROUND)
    title_rows = slice(0, 30)  # the title is the same in every frame
    masks = [(p != background).any(axis=2) for p in pictures]
    assert all(np.array_equal(masks[0][30:], m[30:]) for m in masks[1:])
    assert all(np.array_equal(pictures[0][title_rows], p[title_rows]) for p in pictures[1:])
    assert not np.array_equal(pictures[0], pictures[2])


def test_a_black_key_box_is_shorter_than_the_white_key_box_next_to_it(tmp_path):
    levels = np.zeros(84)
    levels[:42] = 1.0  # the front row in the last color, the back row in the first
    picture = draw(tmp_path, data_of([levels]))[0]
    layout = eg._Layout(WIDTH, HEIGHT)
    front = [int(round(c * eg.FRONT_SHADE)) for c in color("viridis", 1.0)]

    def top_row(note):  # the first row (from the top) of the front of the box, at the middle of its front
        x = layout.front_center(note)[0]
        return [y for y in range(HEIGHT) if picture[y, x].tolist() == front][0]

    assert top_row(4) > top_row(3) + 20 and top_row(4) > top_row(5) + 20  # C#2 between C2 and D2 (front row)


def test_the_title_and_the_octave_labels_are_drawn(tmp_path):
    picture = draw(tmp_path, data_of(np.zeros((1, 84))))[0]
    background = np.array(eg.BACKGROUND)
    assert (picture[5:25, 5:120] != background).any()  # the title
    assert (picture[362:380, :] != background).any()  # the labels under the front row


def test_the_same_data_draws_the_same_bytes_and_the_directory_is_made(tmp_path):
    data = data_of([spread(), spread()[::-1]])
    draw(tmp_path, data, name="a/b")
    draw(tmp_path, data, name="c")
    for name in ("frame_000000.png", "frame_000001.png"):
        assert (tmp_path / "a/b" / name).read_bytes() == (tmp_path / "c" / name).read_bytes()


@pytest.mark.parametrize(
    "levels",
    [np.zeros((2, 83)), np.full((1, 84), 1.5), np.full((1, 84), -0.1), np.full((1, 84), np.nan), np.zeros(84)],
)
def test_bad_levels_are_refused_before_anything_is_written(tmp_path, levels):
    with pytest.raises(ValueError):
        eg.write_energy_frames(RecentNoteData(np.zeros((1, 84)), np.ones(1), levels), "viridis", tmp_path / "x", WIDTH, HEIGHT)
    assert not (tmp_path / "x").exists()


def test_a_bad_colormap_or_size_is_refused_before_anything_is_written(tmp_path):
    data = data_of(np.zeros((1, 84)))
    for colormap, size in (("nope", (WIDTH, HEIGHT)), ("viridis", (0, HEIGHT)), ("viridis", (WIDTH, True)), ("viridis", (10.5, 10))):
        with pytest.raises(ValueError):
            eg.write_energy_frames(data, colormap, tmp_path / "x", *size)
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize("colormap", COLORMAPS)
def test_every_colormap_gives_the_colors_of_its_own_table(tmp_path, colormap):
    layout = eg._Layout(WIDTH, HEIGHT)
    picture = draw(tmp_path, data_of([spread()]), colormap)[0]
    for note in (0, 30, 50, 83):
        assert at(picture, layout.top_center(note)) == color(colormap, spread()[note])


def test_the_picture_scales_to_another_size(tmp_path):
    picture = draw(tmp_path, data_of([spread()]), size=(1200, 800))[0]
    layout = eg._Layout(1200, 800)
    assert picture.shape == (800, 1200, 3)
    for note in (0, 41, 42, 83):
        assert at(picture, layout.top_center(note)) == color("viridis", spread()[note])


def test_a_hundred_frames_draw_in_a_few_seconds(tmp_path):
    levels = np.random.default_rng(3).random((100, 84))
    begin = time.perf_counter()
    draw(tmp_path, data_of(levels))
    assert time.perf_counter() - begin < 10
