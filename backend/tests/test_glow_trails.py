"""Glow and trails (feature 051): the checks, the fade, the composition, the glow, the writer and the two image types."""

import math
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.services import glow_trails as gt
from app.services import polychord as pc
from app.services import spirograph as sp
from app.services.frame_rendering import write_frames
from app.services.glow_trails import NO_GLOW_TRAILS, GlowTrails


def read(directory: Path, index: int) -> np.ndarray:
    return np.asarray(Image.open(directory / f"frame_{index:06d}.png").convert("RGB")).astype(int)


def files(directory: Path) -> list[bytes]:
    return [path.read_bytes() for path in sorted(directory.glob("frame_*.png"))]


# --- the settings ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", [0, 0.0, 12.5, 50, 100])
def test_a_glow_from_0_to_100_is_accepted(value):
    assert gt.check_glow(value) == float(value)


@pytest.mark.parametrize("value", [-0.1, 100.01, math.nan, math.inf, True, "50", None])
def test_any_other_glow_is_refused(value):
    with pytest.raises(ValueError, match="glow"):
        gt.check_glow(value)


@pytest.mark.parametrize("value", [0, 0.1, 1, 4])
def test_a_trail_from_0_to_4_seconds_is_accepted(value):
    assert gt.check_trail(value) == float(value)


@pytest.mark.parametrize("value", [-1, 4.01, math.nan, -math.inf, False, "1", None])
def test_any_other_trail_is_refused(value):
    with pytest.raises(ValueError, match="trail"):
        gt.check_trail(value)


def test_the_settings_must_be_a_glow_trails():
    assert gt.check_glow_trails(GlowTrails(50, 1)) == GlowTrails(50.0, 1.0)
    with pytest.raises(ValueError):
        gt.check_glow_trails((50, 1))
    with pytest.raises(ValueError):
        gt.check_glow_trails(GlowTrails(150, 1))


def test_the_defaults_are_on_for_the_page_and_off_for_python():
    assert gt.DEFAULT_GLOW_TRAILS == GlowTrails(50.0, 1.0) and not gt.DEFAULT_GLOW_TRAILS.off
    assert NO_GLOW_TRAILS.off and GlowTrails(0, 0.5).off is False and GlowTrails(1, 0).off is False


# --- the fade ---------------------------------------------------------------------------------------------------------


def test_the_keep_factor_halves_six_times_over_the_trail():
    assert gt.keep_factor(1.0, 30.0) ** 30 == pytest.approx(1 / 64)
    assert gt.keep_factor(2.0, 10.0) ** 20 == pytest.approx(1 / 64)


@pytest.mark.parametrize("trail, frame_rate", [(0.0, 30.0), (1.0, 0.0), (1.0, -5.0), (1.0, math.nan), (1.0, True)])
def test_a_keep_factor_needs_a_trail_and_a_frame_rate(trail, frame_rate):
    with pytest.raises(ValueError):
        gt.keep_factor(trail, frame_rate)


@pytest.mark.parametrize("frame_rate", [10.0, 30.0, 60.0])
@pytest.mark.parametrize("trail", [0.5, 1.0, 4.0])
def test_the_brightest_offset_reaches_the_background_at_the_trail_length_at_any_frame_rate(frame_rate, trail):
    keep = gt.keep_factor(trail, frame_rate)
    frames = round(frame_rate * trail)
    offsets = np.full((2, 2, 3), 255.0, dtype=np.float32)
    offsets[1] = -255.0  # a line darker than a light background fades the same way
    history = []
    for _ in range(frames + 1):
        offsets = gt.fade(offsets, keep)
        history.append(float(np.abs(offsets).max()))
    assert history[int(0.9 * frames) - 1] >= 0.5  # still visible at 90 percent of the trail
    assert history[frames - 2] > 0  # not yet exactly the background two frames before the end
    assert history[frames - 1] < 1e-3 and history[frames] == 0  # gone at the trail length, within a frame (SC-001)
    assert all(a >= b for a, b in zip(history, history[1:]))  # it only fades


def test_the_fade_keeps_the_sign_and_never_crosses_the_background():
    offsets = np.array([[[200.0, -200.0, 3.0]]], dtype=np.float32)
    keep = gt.keep_factor(1.0, 10.0)
    for _ in range(12):
        faded = gt.fade(offsets, keep)
        assert (np.sign(faded) * np.sign(offsets) >= 0).all()
        assert (np.abs(faded) <= np.abs(offsets)).all()
        offsets = faded
    assert not offsets.any()


# --- the composition ------------------------------------------------------------------------------------------------


def test_a_covered_pixel_keeps_the_line_color_and_an_empty_one_shows_what_is_under_it():
    layer = np.zeros((1, 3, 4), dtype=np.float32)
    layer[0, 0] = (10, 200, 30, 1.0)  # covered
    layer[0, 1] = (10, 200, 30, 0.5)  # an edge
    under = np.full((1, 3, 3), 90.0, dtype=np.float32)
    background = (20, 20, 20)
    offsets = gt.compose(layer, background, under)
    assert offsets[0, 0] == pytest.approx([-10, 180, 10])  # the line color minus the background
    assert offsets[0, 1] == pytest.approx([40, 135, 50])  # half way between the line and what lies under it
    assert offsets[0, 2] == pytest.approx([90, 90, 90])  # nothing drawn: the trail shows


def test_the_composition_refuses_mismatched_shapes():
    with pytest.raises(ValueError):
        gt.compose(np.zeros((2, 2, 3)), (0, 0, 0), np.zeros((2, 2, 3)))
    with pytest.raises(ValueError):
        gt.compose(np.zeros((2, 2, 4)), (0, 0, 0), np.zeros((3, 2, 3)))


def test_a_transparent_buffer_becomes_a_layer_with_coverage_from_0_to_1():
    buffer = np.zeros((2, 3, 4), dtype=np.uint8)
    buffer[0, 0] = (255, 128, 0, 255)
    buffer[1, 2] = (10, 20, 30, 51)
    layer = gt.line_layer(buffer, 3, 2, "bad")
    assert layer.dtype == np.float32 and layer.shape == (2, 3, 4)
    assert list(layer[0, 0]) == [255, 128, 0, 1.0] and layer[1, 2, 3] == pytest.approx(0.2)
    with pytest.raises(ValueError, match="bad"):
        gt.line_layer(buffer, 2, 3, "bad")


# --- the glow ---------------------------------------------------------------------------------------------------------


def vertical_line(height: int, width: int, color: tuple[int, int, int] = (255, 120, 40)) -> tuple[np.ndarray, np.ndarray]:
    """The offsets and the coverage of a 2-pixel-wide vertical line down the middle, on black."""
    offsets = np.zeros((height, width, 3), dtype=np.float32)
    coverage = np.zeros((height, width), dtype=np.float32)
    middle = width // 2
    offsets[:, middle - 1 : middle + 1] = color
    coverage[:, middle - 1 : middle + 1] = 1.0
    return offsets, coverage


def test_no_strength_is_no_glow():
    offsets, coverage = vertical_line(40, 60)
    assert np.array_equal(gt.glow(offsets, coverage, 0.0, 40), offsets)


def test_the_glow_tints_the_background_next_to_a_line_in_its_color_and_leaves_the_line_alone():
    offsets, coverage = vertical_line(100, 150)
    glowing = gt.glow(offsets, coverage, 0.5, 100)
    assert np.array_equal(glowing[coverage == 1], offsets[coverage == 1])  # the line keeps its color
    beside = glowing[50, 75 + 4]
    assert (beside > 0).all() and beside[0] > beside[1] > beside[2]  # the halo has the line's hue
    far = glowing[50, 75 + 40]
    assert beside[0] > far[0]  # it fades with distance


def test_a_stronger_glow_is_brighter():
    offsets, coverage = vertical_line(100, 150)
    weak = gt.glow(offsets, coverage, 0.2, 100)[50, 80]
    strong = gt.glow(offsets, coverage, 1.0, 100)[50, 80]
    assert (strong > weak).all()


@pytest.mark.parametrize("background", [(0, 0, 0), (128, 128, 128), (250, 250, 250)])
def test_the_glow_never_goes_past_white_or_black(background):
    rng = np.random.default_rng(51)
    height, width = 60, 90
    colors = rng.integers(0, 256, (height, width, 3)).astype(np.float32)
    coverage = (rng.random((height, width)) < 0.3).astype(np.float32)
    offsets = coverage[..., None] * (colors - np.array(background, dtype=np.float32))
    glowing = gt.glow(offsets, coverage, 1.0, height, background)
    picture = glowing + np.array(background, dtype=np.float32)
    assert picture.min() >= -1e-3 and picture.max() <= 255 + 1e-3


def test_the_halo_is_the_same_size_relative_to_the_picture_at_any_size():
    def reach(height: int) -> float:
        offsets, coverage = vertical_line(height, height * 3 // 2)
        row = gt.glow(offsets, coverage, 0.5, height)[height // 2, :, 0]
        middle = height * 3 // 4
        lit = np.flatnonzero(row[middle:] > 0.1 * row[middle + 1])
        return float(lit.max()) / height

    small, large = reach(200), reach(800)
    assert abs(small - large) / large < 0.1  # SC-002


# --- the writer -----------------------------------------------------------------------------------------------------


def moving_dot_layers(count: int, height: int = 20, width: int = 30) -> list[np.ndarray]:
    """One fully covered white dot that moves 4 pixels right each frame."""
    layers = []
    for index in range(count):
        layer = np.zeros((height, width, 4), dtype=np.float32)
        layer[8:12, 2 + 4 * index : 6 + 4 * index] = (255, 255, 255, 1.0)
        layers.append(layer)
    return layers


def run_writer(tmp_path: Path, name: str, settings: GlowTrails, background=(0, 0, 0), frame_rate=10.0, workers=4, count=6) -> Path:
    layers = moving_dot_layers(count)
    directory = tmp_path / name
    directory.mkdir()
    gt.write_glow_frames(
        lambda index: np.full((20, 30, 3), 7, dtype=np.uint8), lambda index: layers[index], count, directory, background, settings, frame_rate, workers
    )
    return directory


def test_with_both_off_the_old_drawing_is_saved_as_it_is(tmp_path):
    directory = run_writer(tmp_path, "off", NO_GLOW_TRAILS)
    assert len(files(directory)) == 6
    assert (read(directory, 3) == 7).all()


def test_a_trail_keeps_dimmer_copies_of_the_earlier_frames(tmp_path):
    directory = run_writer(tmp_path, "trail", GlowTrails(0, 1.0))
    first = read(directory, 0)
    assert (first[8:12, 2:6] == 255).all() and first[:, 6:].max() == 0  # frame 0: only its own dot, no trail
    frame = read(directory, 3)
    assert (frame[8:12, 14:18] == 255).all()  # the frame's own dot, full strength
    older = [int(frame[10, 3 + 4 * k, 0]) for k in range(3)]  # where frames 0, 1 and 2 put theirs
    assert 0 < older[0] < older[1] < older[2] < 255  # the older the dimmer


def test_a_trail_fades_into_a_picked_background(tmp_path):
    background = (200, 220, 240)
    directory = run_writer(tmp_path, "light", GlowTrails(0, 1.0), background=background, count=12)
    frame = read(directory, 11)
    assert list(frame[0, 0]) == list(background)  # never drawn on: the background
    trace = frame[10, 3]  # frame 0's dot, eleven frames later, almost gone: near the background, not black
    assert np.abs(trace - np.array(background)).max() < 20


def test_the_trail_is_gone_after_its_length(tmp_path):
    directory = run_writer(tmp_path, "gone", GlowTrails(0, 0.5), frame_rate=10.0, count=7)  # 5 frames of trail
    assert read(directory, 4)[10, 3, 0] > 0
    assert read(directory, 6)[10, 3, 0] == 0


def test_one_worker_and_several_give_the_same_pictures(tmp_path):
    settings = GlowTrails(60, 1.0)
    one = run_writer(tmp_path, "one", settings, workers=1, count=11)
    several = run_writer(tmp_path, "several", settings, workers=3, count=11)
    assert files(one) == files(several)


def test_a_trail_needs_the_frame_rate(tmp_path):
    with pytest.raises(ValueError, match="frame rate"):
        run_writer(tmp_path, "none", GlowTrails(0, 1.0), frame_rate=None)
    run_writer(tmp_path, "glow-only", GlowTrails(50, 0), frame_rate=None)  # a glow alone does not


# --- the two image types --------------------------------------------------------------------------------------------


def synthetic(frames: int = 12, seed: int = 51) -> np.ndarray:
    rng = np.random.default_rng(seed)
    notes = rng.random((frames, 88)) ** 4
    notes[rng.random((frames, 88)) < 0.6] = 0.0
    notes[:, 27] += np.sin(np.linspace(0, 6, frames)) ** 2
    return notes


def spirograph(tmp_path: Path, name: str, **keywords) -> Path:
    sp.write_spirograph_frames(synthetic(), sp.SpirographSettings(5, 6), "inferno", tmp_path / name, 300, 200, **keywords)
    return tmp_path / name


def polychord(tmp_path: Path, name: str, **keywords) -> Path:
    values = synthetic()
    pc.write_polychord_frames(values, None, np.full(len(values), 120.0), pc.PolychordSettings(6, 3, 12, 90.0), 10.0, "inferno", tmp_path / name, 300, 200, **keywords)
    return tmp_path / name


@pytest.mark.parametrize("draw", [spirograph, polychord])
def test_both_off_is_the_old_picture(tmp_path, draw):
    keywords = {"frame_rate": 10.0} if draw is spirograph else {}
    assert files(draw(tmp_path, "default")) == files(draw(tmp_path, "off", glow_trails=NO_GLOW_TRAILS, **keywords))


@pytest.mark.parametrize("draw", [spirograph, polychord])
def test_the_first_frame_with_only_a_trail_matches_the_old_one(tmp_path, draw):
    keywords = {"frame_rate": 10.0} if draw is spirograph else {}
    old = read(draw(tmp_path, "old"), 0)
    trail = read(draw(tmp_path, "trail", glow_trails=GlowTrails(0, 1.0), **keywords), 0)
    assert np.abs(old - trail).max() <= 2  # the same lines, composed by coverage instead of by matplotlib


@pytest.mark.parametrize("draw", [spirograph, polychord])
def test_glow_and_trail_change_the_pictures_and_keep_them_in_range(tmp_path, draw):
    keywords = {"frame_rate": 10.0} if draw is spirograph else {}
    old = [read(draw(tmp_path, "old"), i) for i in range(12)]
    new = [read(draw(tmp_path, "new", glow_trails=GlowTrails(50, 1.0), **keywords), i) for i in range(12)]
    assert any((a != b).any() for a, b in zip(old, new))
    lit_old = sum(int(a.any(axis=2).sum()) for a in old)
    lit_new = sum(int(b.any(axis=2).sum()) for b in new)
    assert lit_new > lit_old  # the halo and the trail light more of the background


def test_a_picked_background_is_kept_with_glow_and_trail(tmp_path):
    directory = polychord(tmp_path, "navy", background=(10, 20, 60), glow_trails=GlowTrails(50, 1.0))
    assert list(read(directory, 5)[0, 0]) == [10, 20, 60]


def test_spirograph_needs_the_frame_rate_for_a_trail(tmp_path):
    with pytest.raises(ValueError, match="frame rate"):
        spirograph(tmp_path, "x", glow_trails=GlowTrails(0, 1.0))
    assert not (tmp_path / "x").exists()  # refused before anything was written


def test_write_frames_passes_the_settings_to_the_two_types_only(tmp_path):
    values = synthetic()
    settings = GlowTrails(50, 1.0)
    write_frames(values, tmp_path / "spiro-off", image_type="spirograph")
    write_frames(values, tmp_path / "spiro-on", image_type="spirograph", frame_rate=10.0, glow_trails=settings)
    assert files(tmp_path / "spiro-off") != files(tmp_path / "spiro-on")
    write_frames(values, tmp_path / "decay-off", image_type="decay")
    write_frames(values, tmp_path / "decay-on", image_type="decay", frame_rate=10.0, glow_trails=settings)
    assert files(tmp_path / "decay-off") == files(tmp_path / "decay-on")
    with pytest.raises(ValueError):
        write_frames(values, tmp_path / "bad", image_type="spirograph", glow_trails=(50, 1))
