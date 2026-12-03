"""The Membrane picture (feature 053), drawn with numpy: the settings, the mirror images of the edges, the trains of crests (a steady middle,
a steady fade, the crest spacing, the softening of crests that would flicker), the reflected waves, and the writer."""

import math

import numpy as np
import pytest
from PIL import Image

from app.services import membrane as mb
from app.services import ripples as rp
from app.services.colormaps import MIDDLE_COLOR_ROW, lookup_table

W, H = 600, 400
NONE = rp.RippleStarts(np.zeros(0), np.zeros((0, 84)))


def one_start(note: int, time: float = 0.0, amount: float = 1.0) -> rp.RippleStarts:
    amounts = np.zeros((1, 84))
    amounts[0, note] = amount
    return rp.RippleStarts(np.array([time]), amounts)


def train(time: float, note: int, frame_rate: float = 30, lifetime: float = 3.0, spread: float = 0.1, start: float = 0.0):
    """The two components of one note's train at ``time`` (empty when nothing is drawn)."""
    profiles, notes = mb.frame_profiles(time, frame_rate, np.zeros((200, 84)), one_start(note, start), lifetime, spread, W, H)
    if not len(notes):
        return None
    assert list(notes) == [note]
    return profiles[0].astype(np.float64)


def distances(lifetime: float = 3.0) -> np.ndarray:
    return np.linspace(0.0, rp.wave_speed(W, H) * lifetime, rp.PROFILE_SAMPLES)


# --- settings ------------------------------------------------------------------------------------------------------------


def test_the_defaults():
    assert mb.DEFAULT_MEMBRANE_SETTINGS == mb.MembraneSettings(6, 3.0, 0.1)


@pytest.mark.parametrize("value", [0, 13, 2.5, True, "6", float("nan"), float("inf"), None])
def test_bad_numbers_of_sources_are_refused(value):
    with pytest.raises(ValueError, match="Membrane number of sources"):
        mb.check_membrane_sources(value)


@pytest.mark.parametrize("value", [0.99, 8.01, False, "3", float("nan")])
def test_bad_lifetimes_are_refused(value):
    with pytest.raises(ValueError, match="Membrane ring lifetime"):
        mb.check_membrane_lifetime(value)


@pytest.mark.parametrize("value", [0.0199, 0.3001, True, "0.1", float("inf"), -0.1])
def test_bad_spreads_are_refused(value):
    with pytest.raises(ValueError, match="Membrane spread"):
        mb.check_membrane_spread(value)


def test_good_settings_are_returned_as_int_and_floats():
    checked = mb.check_membrane_settings(mb.MembraneSettings(np.int64(12), 8, 0.02))
    assert checked == mb.MembraneSettings(12, 8.0, 0.02) and type(checked.sources) is int and type(checked.lifetime) is float
    with pytest.raises(ValueError):
        mb.check_membrane_settings(rp.RipplesSettings())


# --- the edges ---------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("width, height", [(W, H), (300, 500), (257, 211)])
def test_each_source_has_eight_mirror_images_across_the_edges_and_corners(width, height):
    images = mb.image_sources(width, height)
    places = rp.source_places(width, height)
    assert images.shape == (12, 9, 3) and images.dtype == np.float32
    for letter in range(12):
        x, y = places[letter]
        expected = {
            (round(ix, 2), round(iy, 2), sign)
            for ix, xs in ((x, 0), (-x, 1), (2 * width - x, 1))
            for iy, ys in ((y, 0), (-y, 1), (2 * height - y, 1))
            for sign in [(-1.0) ** (xs + ys)]
        }
        got = {(round(float(ix), 2), round(float(iy), 2), float(sign)) for ix, iy, sign in images[letter]}
        assert got == expected
        assert tuple(images[letter, 0]) == pytest.approx((x, y, 1.0))  # the source itself first


def test_the_first_reflection_comes_back_to_the_source_after_twice_the_distance_to_the_nearest_edge():
    """SC-007: the nearest image of a source is its mirror across the nearest edge, twice that distance away."""
    images = mb.image_sources(W, H)
    places = rp.source_places(W, H)
    for letter in range(12):
        x, y = places[letter]
        nearest_edge = min(x, W - x, y, H - y)
        distances = np.hypot(images[letter, 1:, 0] - x, images[letter, 1:, 1] - y)
        assert distances.min() == pytest.approx(2 * nearest_edge, abs=1e-3)
        assert images[letter, 1 + distances.argmin(), 2] == -1.0  # it comes back upside down


def test_on_an_edge_a_single_wave_and_its_mirror_cancel():
    """A source sending the same wave at every distance: on the left edge (x = 0), the direct wave and the image across it cancel."""
    profiles = np.zeros((1, 2, rp.PROFILE_SAMPLES), np.float32)
    profiles[0, 0] = 1.0
    images = mb.image_sources(W, H)[30 % 12]
    ys = np.arange(H) + 0.5
    wave, drift = rp.wavelengths(H)[30], rp.drift_phase(0.7)
    total = np.zeros(H)
    for ix, iy, sign in images[[0, 3]]:  # the source and its mirror across the left edge
        d = np.hypot(0.0 - ix, ys - iy)
        total += sign * np.sin(2 * np.pi * (d / wave - drift))
    assert np.abs(total).max() < 1e-4


# --- the trains --------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("note", [10, 41, 70])
def test_the_middle_of_a_train_moves_the_same_distance_every_frame(note):
    """SC-001: within a pixel, over the whole time it is drawn once it has grown in (two wavelengths from its source)."""
    speed, d = rp.wave_speed(W, H), distances()
    middles = []
    first = math.ceil(2 * rp.wavelengths(H)[note] / speed * 30)
    for f in range(max(first, 3), 75):
        profile = train(f / 30, note)
        if profile is None:
            break
        middles.append(d[np.hypot(profile[0], profile[1]).argmax()])
    steps = np.diff(middles)
    assert len(steps) > 40
    assert np.abs(steps - speed / 30).max() < 1.0


@pytest.mark.parametrize("frame_rate", [10, 30, 60])
def test_a_train_grows_fainter_every_frame_and_is_gone_at_the_lifetime(frame_rate):
    """SC-002: after its rise, never stronger than the frame before (1% allowed), and nothing at the lifetime."""
    note, lifetime = 30, 3.0
    rise = rp.wavelengths(H)[note] / rp.wave_speed(W, H)
    peaks = []
    for f in range(1, int(lifetime * frame_rate) + 3):
        t = f / frame_rate
        profile = train(t, note, frame_rate, lifetime)
        if t >= lifetime:
            assert profile is None
            continue
        if t > rise and profile is not None:
            peaks.append(np.hypot(profile[0], profile[1]).max())
    assert all(b <= a * 1.01 for a, b in zip(peaks, peaks[1:]))
    assert peaks[-1] < 0.01 * peaks[0]


def test_nothing_is_sent_before_the_start_and_a_train_grows_in():
    assert train(0.5, 40, start=0.5) is None and train(0.4, 40, start=0.5) is None
    first, later = train(0.5 + 1 / 120, 40, start=0.5), train(0.5 + 6 / 30, 40, start=0.5)
    assert np.hypot(*first).max() < 0.5 * np.hypot(*later).max()


@pytest.mark.parametrize("note", [10, 41])
def test_the_crest_spacing_is_the_wavelength_in_the_middle_and_grows_outward(note):
    """US2: the middle has Ripples' wavelength; the outer crests are wider apart and the inner ones finer."""
    time = 1.2
    d = distances()
    profile = train(time, note)
    wave = rp.wavelengths(H)[note]
    phase = np.unwrap(np.arctan2(profile[1], profile[0])) + 2 * math.pi * d / wave
    number = np.gradient(phase, d)  # the full phase's change along the distance: 2 pi over the local spacing
    front = rp.wave_speed(W, H) * time
    sigma = math.hypot(0.1 * front, wave)
    at = lambda distance: number[np.abs(d - distance).argmin()]  # noqa: E731
    assert 2 * math.pi / at(front) == pytest.approx(wave, rel=0.02)
    assert 2 * math.pi / at(front + sigma) > wave * 1.05 > wave / 1.05 > 2 * math.pi / at(front - sigma)


def test_a_wider_spread_makes_a_wider_train():
    d = distances()

    def width(spread: float) -> float:
        strength = np.hypot(*train(1.5, 20, spread=spread))
        return float(np.sum(strength > 0.5 * strength.max()) * (d[1] - d[0]))

    assert width(0.3) > 1.5 * width(0.1) and width(0.1) > 1.2 * width(0.02)


def test_crests_never_move_more_than_a_third_of_their_spacing_between_frames():
    """SC-003, for the finest notes: where a train is drawn, its full phase turns at most a third of a turn a frame at 30 fps."""
    d = distances()
    for note in (60, 83):
        wave = rp.wavelengths(H)[note]
        for f in range(2, 60, 3):
            t0, t1 = f / 30, (f + 1) / 30
            a, b = train(t0, note), train(t1, note)
            if a is None or b is None:
                continue
            strength, later = np.hypot(*a), np.hypot(*b)
            shown = (strength > 0.02 * strength.max()) & (later > 0.02 * later.max())  # drawn in both frames
            phase0 = np.arctan2(a[1], a[0]) + 2 * math.pi * (d / wave - rp.drift_phase(t0))
            phase1 = np.arctan2(b[1], b[0]) + 2 * math.pi * (d / wave - rp.drift_phase(t1))
            turn = np.abs(np.angle(np.exp(1j * (phase1 - phase0)))) / (2 * math.pi)
            assert turn[shown].max() <= 1 / 3 + 0.02, (note, f)


def test_the_limit_is_one_where_nothing_is_wrong_and_zero_where_crests_race():
    d = distances()
    speed, step = rp.wave_speed(W, H), d[1] - d[0]
    low = mb.train_limit(d, 200.0, 48.0, speed, step)
    assert low[np.abs(d - 200).argmin()] == 1.0
    high = mb.train_limit(d, 200.0, 6.0, speed, step)
    assert high[np.abs(d - 200).argmin()] == 1.0 and high[np.abs(d - 260).argmin()] == 0.0


def test_silence_sends_nothing_and_a_held_note_keeps_a_steady_wave_in_the_first_component():
    profiles, notes = mb.frame_profiles(1.0, 30, np.zeros((60, 84)), NONE, 3.0, 0.1, W, H)
    assert profiles.shape == (0, 2, rp.PROFILE_SAMPLES) and notes.shape == (0,)
    steady = np.zeros((60, 84))
    steady[:, 40] = 1.0
    profiles, notes = mb.frame_profiles(1.0, 30, steady, NONE, 3.0, 0.1, W, H)
    ripple, _ = rp.frame_profiles(1.0, 30, steady, NONE, 3.0, W, H)
    assert list(notes) == [40] and not profiles[0, 1].any()
    assert np.allclose(profiles[0, 0], ripple[0], atol=1e-6)  # exactly Ripples' steady wave


def test_at_most_32_sources():
    profiles, notes = mb.frame_profiles(0.5, 30, np.zeros((60, 84)), rp.RippleStarts(np.array([0.1]), np.full((1, 84), 0.5)), 3.0, 0.1, W, H)
    assert len(notes) == 32 == profiles.shape[0]


# --- the field ---------------------------------------------------------------------------------------------------------------


def test_the_reflections_come_back_upside_down():
    """A source sending the same wave at every distance: the field is the sum over its nine images, each with its sign."""
    profiles = np.zeros((1, 2, rp.PROFILE_SAMPLES), np.float32)
    profiles[0, 0] = 1.0
    time, note = 0.7, 30
    field, _ = mb.wave_field(profiles, np.array([note]), time, W, H, 3.0)
    wave = rp.wavelengths(H)[note]
    drift = rp.drift_phase(time)
    reach = rp.wave_speed(W, H) * 3.0
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    expected = np.zeros((H, W))
    usable = np.ones((H, W), bool)
    for ix, iy, sign in mb.image_sources(W, H)[note % 12]:
        d = np.hypot(xs - ix, ys - iy)
        expected += np.where(d < reach, sign * np.sin(2 * np.pi * (d / wave - drift)), 0.0)
        usable &= np.abs(d - reach) > 2  # away from the end of the profile
        usable &= d > 2
    assert np.abs(field - expected)[usable].max() < 3e-3
    assert np.abs(field[:, 0]).mean() < np.abs(field[:, W // 2]).mean()  # calmer at the edge, where the waves turn round


def test_two_sources_add_up():
    steady = np.zeros((60, 84))
    steady[:, [20, 47]] = 1.0
    profiles, notes = mb.frame_profiles(1.0, 30, steady, NONE, 3.0, 0.1, W, H)
    both, _ = mb.wave_field(profiles, notes, 1.0, W, H, 3.0)
    first, _ = mb.wave_field(profiles[:1], notes[:1], 1.0, W, H, 3.0)
    second, _ = mb.wave_field(profiles[1:], notes[1:], 1.0, W, H, 3.0)
    assert np.allclose(both, first + second, atol=1e-5)


def test_a_calm_drumhead_is_the_middle_color_everywhere():
    colors = lookup_table("coolwarm")
    picture = mb.draw_cpu(np.zeros((0, 2, rp.PROFILE_SAMPLES), np.float32), np.zeros(0, np.int64), 1.0, W, H, 3.0, colors)
    assert (picture == colors[MIDDLE_COLOR_ROW]).all()


def test_the_waves_fill_the_whole_picture_up_to_its_corners():
    colors = lookup_table("viridis")
    steady = np.zeros((90, 84))
    steady[:, [0, 30, 66]] = 1.0
    profiles, notes = mb.frame_profiles(2.0, 30, steady, NONE, 3.0, 0.1, W, H)
    picture = mb.draw_cpu(profiles, notes, 2.0, W, H, 3.0, colors)
    middle = colors[MIDDLE_COLOR_ROW]
    for corner in (picture[:20, :20], picture[:20, -20:], picture[-20:, :20], picture[-20:, -20:]):
        assert (corner != middle).any(axis=2).mean() > 0.5


def test_a_held_c_makes_waves_in_the_top_half():
    """US2: the source is at its letter's place (C at the top of the circle), as in Ripples."""
    colors = lookup_table("Greys")
    steady = np.zeros((90, 84))
    steady[:, 3] = 1.0
    profiles, notes = mb.frame_profiles(0.25, 30, steady, NONE, 3.0, 0.1, W, H)  # before the wave reaches an edge
    picture = mb.draw_cpu(profiles, notes, 0.25, W, H, 3.0, colors).astype(int)
    change = np.abs(picture - colors[MIDDLE_COLOR_ROW].astype(int)).sum(axis=2)
    assert change[: H // 2].sum() > 3 * change[H // 2 :].sum()


# --- the writer --------------------------------------------------------------------------------------------------------------


def music() -> np.ndarray:
    values = np.zeros((12, 88))
    values[:, 40] = 1.0
    values[5:, 47] = 0.5
    return values


def starts() -> rp.RippleStarts:
    return rp.RippleStarts(np.array([0.3]), np.eye(84)[[47]] * 0.8)


def test_the_writer_saves_one_picture_for_each_frame(tmp_path):
    mb.write_membrane_frames(music(), starts(), mb.MembraneSettings(), "viridis", tmp_path, 120, 80, 10, renderer="cpu")
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == [f"frame_{i:06d}.png" for i in range(12)]
    with Image.open(tmp_path / names[5]) as image:
        assert image.size == (120, 80) and image.mode == "RGB"


def test_the_writer_gives_the_same_pictures_with_one_thread_or_several(tmp_path, monkeypatch):
    mb.write_membrane_frames(music(), starts(), mb.MembraneSettings(), "viridis", tmp_path / "many", 120, 80, 10, renderer="cpu")
    monkeypatch.setattr(mb, "SAVE_WORKERS", 1)
    mb.write_membrane_frames(music(), starts(), mb.MembraneSettings(), "viridis", tmp_path / "one", 120, 80, 10, renderer="cpu")
    for i in range(12):
        name = f"frame_{i:06d}.png"
        assert (tmp_path / "many" / name).read_bytes() == (tmp_path / "one" / name).read_bytes()


@pytest.mark.parametrize(
    "keywords, message",
    [({"renderer": "metal"}, "renderer"), ({"extra_notes": 7}, "extra notes"), ({"colormap": "nope"}, "colormap")],
)
def test_the_writer_checks_everything_before_writing(tmp_path, keywords, message):
    arguments = {"renderer": "cpu", "colormap": "viridis", **keywords}
    colormap = arguments.pop("colormap")
    with pytest.raises(ValueError, match=message):
        mb.write_membrane_frames(music(), starts(), mb.MembraneSettings(), colormap, tmp_path / "out", 120, 80, 10, **arguments)
    assert not (tmp_path / "out").exists()


def test_write_frames_draws_membrane_and_needs_the_starts_and_the_frame_rate(tmp_path):
    from app.services.frame_rendering import write_frames

    with pytest.raises(ValueError, match="starts"):
        write_frames(music(), tmp_path / "a", image_type="membrane", frame_rate=10)
    with pytest.raises(ValueError, match="frame rate"):
        write_frames(music(), tmp_path / "b", image_type="membrane", membrane=starts())
    write_frames(music(), tmp_path / "c", image_type="membrane", membrane=starts(), frame_rate=10)
    assert len(list((tmp_path / "c").glob("frame_*.png"))) == 12
