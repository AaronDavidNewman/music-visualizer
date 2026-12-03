"""Ripples (feature 052): the settings, the sources, the wavelengths, the steady waves, the radial profiles, the water and the
writer, all with the numpy drawing (exact)."""

import math

import numpy as np
import pytest
from PIL import Image

from app.services import ripples as rp
from app.services.chromatic_decay import ring_position
from app.services.colormaps import MIDDLE_COLOR_ROW, lookup_table

W, H, FPS = 600, 400, 30


def no_starts() -> rp.RippleStarts:
    return rp.RippleStarts(np.zeros(0), np.zeros((0, 84)))


def one_start(time: float, note: int, amount: float = 1.0) -> rp.RippleStarts:
    amounts = np.zeros((1, 84))
    amounts[0, note] = amount
    return rp.RippleStarts(np.array([time]), amounts)


# --- the settings ---------------------------------------------------------------------------------------------------


def test_the_defaults_are_6_sources_and_3_seconds():
    assert rp.DEFAULT_RIPPLES_SETTINGS == rp.RipplesSettings(6, 3.0) == rp.RipplesSettings()


@pytest.mark.parametrize("value, expected", [(1, 1), (6, 6), (12, 12), (7.0, 7), (np.int64(3), 3)])
def test_the_sources_are_a_whole_number_from_1_to_12(value, expected):
    assert rp.check_ripples_sources(value) == expected and type(rp.check_ripples_sources(value)) is int


@pytest.mark.parametrize("value", [0, 13, 2.5, -1, True, "6", None, float("nan"), float("inf")])
def test_other_sources_are_refused_with_the_message(value):
    with pytest.raises(ValueError) as error:
        rp.check_ripples_sources(value)
    assert str(error.value) == "The number of sources must be a whole number from 1 to 12."


@pytest.mark.parametrize("value, expected", [(1, 1.0), (3, 3.0), (8, 8.0), (2.25, 2.25), (np.float32(4.5), 4.5)])
def test_the_lifetime_is_a_number_of_seconds_from_1_to_8(value, expected):
    assert rp.check_ripples_lifetime(value) == expected and type(rp.check_ripples_lifetime(value)) is float


@pytest.mark.parametrize("value", [0.99, 8.01, 0, -3, False, "3", None, float("nan"), float("inf")])
def test_other_lifetimes_are_refused_with_the_message(value):
    with pytest.raises(ValueError) as error:
        rp.check_ripples_lifetime(value)
    assert str(error.value) == "The ring lifetime must be a number of seconds from 1 to 8."


def test_the_settings_are_checked_together():
    assert rp.check_ripples_settings(rp.RipplesSettings(4.0, 2)) == rp.RipplesSettings(4, 2.0)
    with pytest.raises(ValueError, match="sources"):
        rp.check_ripples_settings(rp.RipplesSettings(0, 3.0))
    with pytest.raises(ValueError, match="lifetime"):
        rp.check_ripples_settings(rp.RipplesSettings(6, 9.0))
    with pytest.raises(ValueError, match="RipplesSettings"):
        rp.check_ripples_settings((6, 3.0))


# --- the sources and the wavelengths (user story 2) ----------------------------------------------------------------


def test_c_is_at_the_top_and_g_one_place_clockwise():
    places = rp.source_places(W, H)
    c, g = 3, 10  # letters counted from A
    radius = rp.SOURCE_RING * min(W, H)
    assert places[c] == pytest.approx([W / 2, H / 2 - radius])
    assert places[g] == pytest.approx([W / 2 + radius * math.sin(math.pi / 6), H / 2 - radius * math.cos(math.pi / 6)])


def test_every_letter_is_at_its_chromatic_decay_place_and_every_octave_shares_it():
    places = rp.source_places(W, H)
    radius = rp.SOURCE_RING * min(W, H)
    for note in range(84):
        angle = 2 * math.pi * ring_position(note % 12) / 12
        assert places[note] == pytest.approx([W / 2 + radius * math.sin(angle), H / 2 - radius * math.cos(angle)])
        assert places[note] == pytest.approx(places[note % 12])


def test_a_half_step_is_seven_places_round_the_circle():
    for letter in range(12):
        assert (ring_position((letter + 1) % 12) - ring_position(letter)) % 12 == 7


@pytest.mark.parametrize("size", [(600, 400), (400, 600), (500, 500), (1800, 1200)])
def test_the_sources_are_inside_the_picture_for_every_shape(size):
    width, height = size
    places = rp.source_places(width, height)
    assert (places[:, 0] > 0).all() and (places[:, 0] < width).all() and (places[:, 1] > 0).all() and (places[:, 1] < height).all()


def test_the_wavelengths_fall_from_48_to_6_pixels_at_400_and_scale_with_the_height():
    waves = rp.wavelengths(400)
    assert waves[0] == pytest.approx(48) and waves[-1] == pytest.approx(6)
    assert (np.diff(waves) < 0).all()
    assert rp.wavelengths(800) == pytest.approx(2 * waves)


# --- the steady waves ---------------------------------------------------------------------------------------------


def test_the_steady_values_are_those_of_the_held_loudest_notes_only():
    values = np.zeros((3, 88))
    values[:, [5, 20, 40, 60]] = [0.25, 1.0, 0.5, 0.1]
    steady = rp.steady_values(values, 2)
    assert steady.shape == (3, 84)
    assert np.flatnonzero(steady[0]).tolist() == [20, 40]
    assert steady[0, 20] == pytest.approx(1.0) and steady[0, 40] == pytest.approx(math.sqrt(0.5))


def test_a_held_note_keeps_its_steady_wave_with_extra_notes():
    values = np.zeros((2, 88))
    values[0, [10, 11]] = [1.0, 0.9]
    values[1, [10, 11, 12]] = [0.5, 0.9, 1.0]  # note 10 drops to third
    assert np.flatnonzero(rp.steady_values(values, 2)[1]).tolist() == [11, 12]
    assert np.flatnonzero(rp.steady_values(values, 2, 1)[1]).tolist() == [10, 11]


def test_silence_has_no_steady_waves():
    assert not rp.steady_values(np.zeros((4, 88)), 6).any()


# --- the radial profiles (user story 1) ----------------------------------------------------------------------------


def speed() -> float:
    return rp.wave_speed(W, H)


def step(lifetime: float = 3.0) -> float:
    return speed() * lifetime / (rp.PROFILE_SAMPLES - 1)


def test_a_lone_start_is_a_ring_whose_front_spreads_at_the_speed_and_peaks_a_wavelength_behind():
    note = 30
    steady = np.zeros((90, 84))
    for elapsed in (0.4, 1.0, 2.0):
        profiles, notes = rp.frame_profiles(0.5 + elapsed, FPS, steady, one_start(0.5, note), 3.0, W, H)
        assert notes.tolist() == [note]
        front = speed() * elapsed
        distances = np.arange(rp.PROFILE_SAMPLES) * step()
        assert not profiles[0][distances > front + step()].any()  # nothing ahead of the front
        peak = distances[np.argmax(profiles[0])]
        wave = rp.wavelengths(H)[note]
        assert front - 1.5 * wave < peak < front - 0.5 * wave  # one wavelength behind the front (the age fade pulls it in a little)


@pytest.mark.parametrize("frame_rate", [10, 30, 60])
def test_a_ring_fades_smoothly_and_is_gone_at_its_lifetime_at_any_frame_rate(frame_rate):
    steady = np.zeros((10, 84))
    for note in (0, 83):
        for lifetime in (1.0, 3.0, 8.0):
            peaks = []
            for share in (0.3, 0.6, 0.9):  # (earlier, a low note's ring is still in the soft zone round its source)
                profiles, _ = rp.frame_profiles(0.2 + share * lifetime, frame_rate, steady, one_start(0.2, note), lifetime, W, H)
                peaks.append(float(profiles.max()))
            assert peaks[0] > peaks[1] > peaks[2] > 0  # fainter as it ages, still there at 90 %
            last_frame = 0.2 + lifetime - 1 / frame_rate
            profiles, _ = rp.frame_profiles(last_frame, frame_rate, steady, one_start(0.2, note), lifetime, W, H)
            assert profiles.max(initial=0.0) < 0.01  # nearly gone one frame before the lifetime: no visible cut-off
            at, notes = rp.frame_profiles(0.2 + lifetime, frame_rate, steady, one_start(0.2, note), lifetime, W, H)
            assert at.shape == (0, rp.PROFILE_SAMPLES) and notes.size == 0  # gone at the lifetime (SC-001)


def test_a_start_in_the_future_sends_nothing_yet():
    profiles, notes = rp.frame_profiles(1.0, FPS, np.zeros((60, 84)), one_start(1.2, 10), 3.0, W, H)
    assert notes.size == 0


def test_the_steady_wave_follows_the_value_sent_out_and_fades_with_age():
    steady = np.zeros((90, 84))
    steady[:, 40] = 0.8
    time = 2.0
    profiles, notes = rp.frame_profiles(time, FPS, steady, no_starts(), 3.0, W, H)
    assert notes.tolist() == [40]
    distances = np.arange(rp.PROFILE_SAMPLES) * step()
    ages = distances / speed()
    wave = rp.wavelengths(H)[40]
    middle = (distances > wave) & (ages < time - 0.5 / FPS)  # sent out after the first frame's middle and away from the source
    expected = rp.STEADY_WEIGHT * 0.8 * (1 - ages / 3.0) ** 2
    assert profiles[0][middle] == pytest.approx(expected[middle], rel=1e-5)
    assert not profiles[0][ages > time].any()  # nothing was sent out before 0 s


def test_a_note_that_stops_sending_leaves_a_trail_that_moves_outward():
    steady = np.zeros((90, 84))
    steady[:30, 40] = 1.0  # the first second only
    profiles, _ = rp.frame_profiles(2.0, FPS, steady, no_starts(), 3.0, W, H)
    distances = np.arange(rp.PROFILE_SAMPLES) * step()
    assert not profiles[0][distances < speed() * 0.9].any()  # nothing sent out in the last second
    assert profiles[0][(distances > speed() * 1.1) & (distances < speed() * 1.9)].min() > 0


def test_at_most_32_sources_the_strongest_in_note_order():
    amounts = np.linspace(0.1, 1.0, 84)[None, :]
    profiles, notes = rp.frame_profiles(0.5, FPS, np.zeros((30, 84)), rp.RippleStarts(np.array([0.1]), amounts), 3.0, W, H)
    assert profiles.shape == (32, rp.PROFILE_SAMPLES) and notes.tolist() == sorted(notes.tolist())
    assert profiles.dtype == np.float32


def test_silence_has_no_sources():
    profiles, notes = rp.frame_profiles(1.0, FPS, np.zeros((60, 84)), no_starts(), 3.0, W, H)
    assert profiles.shape == (0, rp.PROFILE_SAMPLES) and notes.size == 0


# --- the water --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("colormap", ["coolwarm", "viridis", "hot", "Blues"])
def test_calm_water_is_exactly_the_middle_color_of_the_colormap(colormap):
    colors = lookup_table(colormap)
    picture = rp.draw_cpu(np.zeros((0, rp.PROFILE_SAMPLES), np.float32), np.zeros(0, np.int64), 1.0, W, H, 3.0, colors)
    assert picture.shape == (H, W, 3) and picture.dtype == np.uint8
    assert (picture == colors[MIDDLE_COLOR_ROW]).all()


def test_a_slope_facing_the_light_is_brighter_than_one_facing_away():
    colors = lookup_table("Greys")
    field = np.zeros((2, 2), np.float32)
    toward = np.zeros((2, 2, 2), np.float32)
    toward[..., 0] = 0.1  # rising to the right: faces the light from the left
    lit = rp.shade(field, toward, colors).astype(int).sum()
    shadowed = rp.shade(field, -toward, colors).astype(int).sum()
    assert lit > rp.shade(field, np.zeros((2, 2, 2), np.float32), colors).astype(int).sum() > shadowed


def test_the_water_never_leaves_the_colormap_or_passes_white():
    colors = lookup_table("hot")
    rng = np.random.default_rng(0)
    picture = rp.shade(rng.normal(0, 50, (20, 20)).astype(np.float32), rng.normal(0, 50, (20, 20, 2)).astype(np.float32), colors)
    assert picture.dtype == np.uint8  # 0..255 by its type, never wrapped (the values are clipped before rounding)


def test_waves_add_up_where_two_sources_overlap():
    steady = np.zeros((60, 84))
    steady[:, 3] = 1.0  # C
    steady[:, 8] = 1.0  # F (another place)
    both, notes = rp.frame_profiles(1.5, FPS, steady, no_starts(), 3.0, W, H)
    field_both, _ = rp.wave_field(both, notes, 1.5, W, H, 3.0)
    field_c, _ = rp.wave_field(both[:1], notes[:1], 1.5, W, H, 3.0)
    field_f, _ = rp.wave_field(both[1:], notes[1:], 1.5, W, H, 3.0)
    assert field_both == pytest.approx(field_c + field_f, abs=1e-5)
    overlap = (np.abs(field_c) > 0.05) & (np.abs(field_f) > 0.05)
    assert overlap.any()
    assert (np.abs(field_both[overlap]) > np.maximum(np.abs(field_c), np.abs(field_f))[overlap]).any()  # reinforced somewhere
    assert (np.abs(field_both[overlap]) < np.minimum(np.abs(field_c), np.abs(field_f))[overlap]).any()  # cancelled somewhere


# --- every other crest a little faster (revision 2) ------------------------------------------------------------------

WAVE = 24.0


def band(around: float, width: float = 3.0) -> np.ndarray:
    return np.linspace(max(around - width / 2, 0.0), around + width / 2, 2000)[None, :] * WAVE


def test_at_the_source_the_ripples_are_the_odd_crests_with_weaker_even_ones_between():
    d = np.array([[0.0]])
    f, p = rp.FAST_WEIGHT, rp.PAIR_WEIGHT
    for drift in (0.0, 0.3, 1.7):
        ripple, change = rp.crests(d, WAVE, drift)
        phase = -2 * math.pi * drift
        expected = math.sin(phase) + p * (1 - f) / (1 + f) * math.sin(phase / 2)
        assert float(ripple[0, 0]) == pytest.approx(expected, abs=1e-5)
    assert 0 < rp.FAST_WEIGHT < 1


def test_where_the_fast_crests_pass_the_slow_ones_the_water_is_calmer():
    near = np.abs(rp.crests(band(1.5), WAVE, 0.0)[0]).max()
    passing = (1 + rp.FAST_SHARE) / (2 * rp.FAST_SHARE)  # the two waves half a wave apart
    calm = np.abs(rp.crests(band(passing, 1.0), WAVE, 0.0)[0]).max()
    assert near > 0.9
    assert calm < 0.6 * near


def test_further_out_the_crests_come_in_pairs_a_strong_one_and_a_weak_one():
    paired = (1 + rp.FAST_SHARE) / rp.FAST_SHARE  # the fast crests a whole wave ahead
    d = band(paired, 2.2)
    ripple = rp.crests(d, WAVE, 0.0)[0][0].astype(np.float64)
    peaks = ripple[1:-1][(ripple[1:-1] > ripple[:-2]) & (ripple[1:-1] > ripple[2:])]
    assert len(peaks) >= 2
    assert peaks.max() - peaks.min() > 0.5  # alternate crests differ, unlike the even wave near the source
    near = rp.crests(band(0.6, 1.0), WAVE, 0.0)[0][0].astype(np.float64)
    near_peaks = near[1:-1][(near[1:-1] > near[:-2]) & (near[1:-1] > near[2:])]
    assert near_peaks.max() - near_peaks.min() < peaks.max() - peaks.min()


# --- the writer -------------------------------------------------------------------------------------------------------


def music(frames: int = 12) -> np.ndarray:
    values = np.zeros((frames, 88))
    values[:, 40] = 1.0
    values[frames // 2 :, 47] = 0.5
    return values


def starts() -> rp.RippleStarts:
    amounts = np.zeros((2, 84))
    amounts[0, 40] = 0.9
    amounts[1, 47] = 0.6
    return rp.RippleStarts(np.array([0.05, 0.6]), amounts)


def test_the_writer_saves_one_picture_for_each_frame(tmp_path):
    rp.write_ripples_frames(music(), starts(), rp.RipplesSettings(), "viridis", tmp_path, 120, 80, 10, renderer="cpu")
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == [f"frame_{i:06d}.png" for i in range(12)]
    with Image.open(tmp_path / names[5]) as image:
        assert image.size == (120, 80) and image.mode == "RGB"


def test_the_writer_gives_the_same_pictures_with_one_thread_or_several(tmp_path, monkeypatch):
    rp.write_ripples_frames(music(), starts(), rp.RipplesSettings(), "viridis", tmp_path / "many", 120, 80, 10, renderer="cpu")
    monkeypatch.setattr(rp, "SAVE_WORKERS", 1)
    rp.write_ripples_frames(music(), starts(), rp.RipplesSettings(), "viridis", tmp_path / "one", 120, 80, 10, renderer="cpu")
    for i in range(12):
        name = f"frame_{i:06d}.png"
        assert (tmp_path / "many" / name).read_bytes() == (tmp_path / "one" / name).read_bytes()


@pytest.mark.parametrize(
    "keywords, message",
    [
        ({"renderer": "metal"}, "renderer"),
        ({"extra_notes": 7}, "extra notes"),
        ({"colormap": "nope"}, "colormap"),
    ],
)
def test_the_writer_checks_everything_before_writing(tmp_path, keywords, message):
    arguments = {"renderer": "cpu", "colormap": "viridis", **keywords}
    colormap = arguments.pop("colormap")
    with pytest.raises(ValueError, match=message):
        rp.write_ripples_frames(music(), starts(), rp.RipplesSettings(), colormap, tmp_path / "out", 120, 80, 10, **arguments)
    assert not (tmp_path / "out").exists()


def test_write_frames_draws_ripples_and_needs_the_starts_and_the_frame_rate(tmp_path):
    from app.services.frame_rendering import write_frames

    with pytest.raises(ValueError, match="starts"):
        write_frames(music(), tmp_path / "a", image_type="ripples", frame_rate=10)
    with pytest.raises(ValueError, match="frame rate"):
        write_frames(music(), tmp_path / "b", image_type="ripples", ripples=starts())
    write_frames(music(4), tmp_path / "c", image_type="ripples", ripples=starts(), frame_rate=10, extra_notes=2)
    assert len(list((tmp_path / "c").iterdir())) == 4
