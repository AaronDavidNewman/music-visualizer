"""The pictures of the ``energy-graphs`` image type (feature 048): 84 fixed piano-key boxes in two rows, colored by their levels;
and (feature 049, revision 3) the strip of two sets of 12 key boxes under them, the signature set and the energy set."""

import time

import numpy as np
import pytest
from PIL import Image

from app.services import energy_graphs as eg
from app.services.colormaps import COLORMAPS, lookup_table
from app.services.key_area import KeyAreaData
from app.services.recent_notes import RecentNoteData

from .frame_size import HEIGHT, WIDTH


def key_of(frames, signature=None, energy=None):
    signature = np.zeros((frames, 12)) if signature is None else np.asarray(signature, dtype=np.float64)
    energy = np.zeros((frames, 12)) if energy is None else np.asarray(energy, dtype=np.float64)
    return KeyAreaData(signature.copy(), energy.copy(), signature, energy)


def data_of(levels, signature=None, energy=None):
    levels = np.asarray(levels, dtype=np.float64)
    return RecentNoteData(levels.copy(), np.ones(levels.shape[0]), levels, key_of(levels.shape[0], signature, energy))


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

    assert top_row(4) > top_row(3) + 15 and top_row(4) > top_row(5) + 15  # C#2 between C2 and D2 (front row): 25 % of 80 is 20 pixels


def test_the_title_and_the_octave_labels_are_drawn(tmp_path):
    picture = draw(tmp_path, data_of(np.zeros((1, 84))))[0]
    background = np.array(eg.BACKGROUND)
    assert (picture[5:25, 5:120] != background).any()  # the title
    assert (picture[285:297, :] != background).any()  # the labels under the front row (feature 049: the keyboard is higher)


def test_the_octave_labels_are_under_every_c_and_not_under_the_as(tmp_path):
    picture = draw(tmp_path, data_of(np.zeros((1, 84))))[0]
    background = np.array(eg.BACKGROUND)
    layout = eg._Layout(WIDTH, HEIGHT)
    below = layout.y(eg.FRONT_BASE + eg.LABEL_GAP)
    for note, labelled in ((3, True), (15, True), (39, True), (0, False), (12, False)):  # C2, C3, C5 are labelled; A1 and A2 are not
        x, _, _ = layout.corner(note)
        middle = layout.x(x + eg.BAR_WIDTH / 2)
        assert (picture[below : below + 12, middle - 2 : middle + 3] != background).any() == labelled, note
    assert eg.KEY_NAMES == ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def test_every_box_has_a_white_edge(tmp_path):
    picture = draw(tmp_path, data_of(np.zeros((1, 84))))[0]
    layout = eg._Layout(WIDTH, HEIGHT)
    for note in (0, 1, 41):
        side, front, upper = layout.faces[note]
        left, top = front[0]
        assert tuple(int(v) for v in picture[top + 5, left]) == eg.EDGE, note  # the left edge of the front
    side, front, upper = layout.key_faces[13]
    assert tuple(int(v) for v in picture[front[0][1] + 5, front[0][0]]) == eg.EDGE  # and the boxes of the strip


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
        eg.write_energy_frames(RecentNoteData(np.zeros((1, 84)), np.ones(1), levels, key_of(1)), "viridis", tmp_path / "x", WIDTH, HEIGHT)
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


# --- feature 049 (revision 3): the strip of the two key areas ------------------------------------------------------------------


def test_the_two_sets_of_key_boxes_show_the_colors_of_their_levels(tmp_path):
    layout = eg._Layout(WIDTH, HEIGHT)
    signature = np.linspace(0.0, 1.0, 12)
    energy = np.linspace(1.0, 0.0, 12)
    picture = draw(tmp_path, data_of([spread()], [signature], [energy]), "coolwarm")[0]
    for key in range(12):
        assert at(picture, layout.key_top_center(key, 0)) == color("coolwarm", signature[key]), key
        assert at(picture, layout.key_top_center(key, 1)) == color("coolwarm", energy[key]), key
    for note in (0, 41, 42, 83):  # the keyboard keeps its own colors
        assert at(picture, layout.top_center(note)) == color("coolwarm", spread()[note])


def test_with_no_votes_the_twenty_four_boxes_have_the_first_color(tmp_path):
    layout = eg._Layout(WIDTH, HEIGHT)
    picture = draw(tmp_path, data_of([spread()]), "hot")[0]
    first = color("hot", 0.0)
    assert all(at(picture, layout.key_top_center(k, chosen)) == first for k in range(12) for chosen in (0, 1))


def test_the_black_key_pitches_of_the_strip_are_shorter_and_no_box_overlaps_another():
    layout = eg._Layout(WIDTH, HEIGHT)
    for chosen in (0, 1):
        tall = [layout.key_corner(k, chosen)[2] for k in range(12)]
        assert [k for k in range(12) if tall[k] < tall[0]] == [1, 3, 6, 8, 10]  # C#, D#, F#, G#, A#
    boxes = []  # every box as (left, top, right, bottom) in reference units, its depth included
    for note in range(84):
        x, base, height = layout.corner(note)
        boxes.append((x, base - height - eg.DEPTH_Y, x + eg.BAR_WIDTH + eg.DEPTH_X, base))
    strip = []
    for chosen in (0, 1):
        for k in range(12):
            x, base, height = layout.key_corner(k, chosen)
            strip.append((x, base - height - eg.DEPTH_Y, x + eg.KEY_WIDTH + eg.DEPTH_X, base))
    keyboard_bottom = max(b[3] for b in boxes)
    assert all(s[1] > keyboard_bottom + 15 for s in strip)  # the strip is below the keyboard (and its labels)
    for a, b in zip(strip, strip[1:]):  # left to right, the fronts do not overlap
        assert a[2] - eg.DEPTH_X <= b[0]
    assert strip[12][0] - (strip[11][2] - eg.DEPTH_X) >= eg.SET_GAP - 1e-9  # the two sets are apart
    assert min(s[0] for s in strip) >= 0 and max(s[2] for s in strip) <= eg.REFERENCE_WIDTH and max(s[3] for s in strip) < eg.REFERENCE_HEIGHT - 12


def test_the_strip_has_its_headings_and_names(tmp_path):
    picture = draw(tmp_path, data_of(np.zeros((1, 84))))[0]
    background = np.array(eg.BACKGROUND)
    layout = eg._Layout(WIDTH, HEIGHT)
    for chosen in (0, 1):  # the names under each set and its heading above it
        left = layout.x(layout.key_corner(0, chosen)[0])
        right = layout.x(layout.key_corner(11, chosen)[0] + eg.KEY_WIDTH)
        assert (picture[380:396, left:right] != background).any()
        assert (picture[300:316, left:right] != background).any()
    assert eg.KEY_HEADINGS == ("Key: signature", "Key: energy")
    ink = np.array(eg.INK)
    assert (np.abs(picture[380:396].astype(int) - ink).sum(axis=2) < 60).any()  # drawn in the ink color


def test_key_levels_that_are_not_allowed_are_refused(tmp_path):
    for signature, energy in ((np.full((1, 12), 1.5), None), (None, np.full((1, 12), -0.1)), (np.zeros((2, 12)), None), (None, np.zeros((1, 11)))):
        data = RecentNoteData(np.zeros((1, 84)), np.ones(1), np.zeros((1, 84)), KeyAreaData(
            np.zeros((1, 12)), np.zeros((1, 12)),
            np.zeros((1, 12)) if signature is None else signature, np.zeros((1, 12)) if energy is None else energy))
        with pytest.raises(ValueError):
            eg.write_energy_frames(data, "viridis", tmp_path / "x", WIDTH, HEIGHT)
    assert not (tmp_path / "x").exists()


def test_the_strip_scales_to_another_size(tmp_path):
    signature = np.linspace(1.0, 0.0, 12)
    energy = np.linspace(0.0, 1.0, 12)
    picture = draw(tmp_path, data_of([spread()], [signature], [energy]), size=(1200, 800))[0]
    layout = eg._Layout(1200, 800)
    for key in (0, 5, 11):
        assert at(picture, layout.key_top_center(key, 0)) == color("viridis", signature[key])
        assert at(picture, layout.key_top_center(key, 1)) == color("viridis", energy[key])
