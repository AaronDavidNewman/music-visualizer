"""Feature 054: the measures and the bars of Music Character (``music_character``)."""

import numpy as np
import pytest

from app.services import music_character as mc
from app.services.colormaps import lookup_table

RATE = 44100


def _strengths(windows: int) -> np.ndarray:
    return np.zeros((windows, 88))


def _tone(strengths: np.ndarray, note: int, begin: int, end: int, value: float = 1.0) -> None:
    strengths[begin:end, note] = value


# --- the setting ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", [1, 4, 15, 7.0])
def test_response_time_accepts_whole_seconds_from_1_to_15(value: float) -> None:
    assert mc.check_response_time(value) == float(value)


@pytest.mark.parametrize("value", [0, 16, 2.5, "4", True, float("nan"), float("inf"), None])
def test_response_time_refuses_anything_else(value: object) -> None:
    with pytest.raises(ValueError, match="The Music Character response time must be a whole number of seconds from 1 to 15."):
        mc.check_response_time(value)


def test_the_default_response_time_is_4() -> None:
    assert mc.DEFAULT_RESPONSE == 4.0


# --- held notes ----------------------------------------------------------------------------------------------------


def test_a_note_held_half_a_second_counts_from_its_first_window() -> None:
    strengths = _strengths(30)
    _tone(strengths, 40, 10, 19)  # 9 windows = 540 ms, rising from silence
    held = mc.held_energy(strengths)
    assert np.allclose(held[10:19, 0], 1.0)
    assert np.allclose(held[:, 0], held[:, 1])


def test_a_note_held_200_ms_does_not_count() -> None:
    strengths = _strengths(30)
    _tone(strengths, 40, 10, 13)  # 3 windows = 180 ms
    held = mc.held_energy(strengths)
    assert held[:, 0].sum() == 0
    assert held[10:13, 1].sum() == pytest.approx(3.0)


def test_a_gliding_tone_does_not_count() -> None:
    strengths = _strengths(30)
    for k in range(20):
        strengths[k, 30 + k // 2] = 1.0  # a semitone every 2 windows
    assert mc.held_energy(strengths)[:, 0].sum() == 0


def test_a_tone_without_a_clear_start_does_not_count() -> None:
    strengths = _strengths(30)
    strengths[:, 40] = 1.0  # sounding all along ...
    strengths[:10, 41] = 2.0  # ... hidden by a louder neighbour until window 10, so its run starts there without a rise
    held = mc.held_energy(strengths)
    assert held[10:, 0].sum() == 0
    assert held[:10, 0].sum() == pytest.approx(40.0)  # the neighbour itself was held (rising from silence)


def test_a_note_too_faint_beside_the_loudest_is_not_a_peak() -> None:
    strengths = _strengths(30)
    _tone(strengths, 40, 5, 25, 1.0)
    _tone(strengths, 60, 5, 25, 0.05)  # under a tenth of the loudest
    held = mc.held_energy(strengths)
    assert held[10, 0] == pytest.approx(1.0)
    assert held[10, 1] == pytest.approx(1.0 + 0.05**2)


def test_held_energy_of_silence_is_zero_and_refuses_bad_input() -> None:
    assert not mc.held_energy(_strengths(10)).any()
    assert mc.held_energy(_strengths(0)).shape == (0, 2)
    with pytest.raises(ValueError):
        mc.held_energy(np.full((5, 88), -1.0))
    with pytest.raises(ValueError):
        mc.held_energy(np.zeros((5, 10)))


# --- percussive bursts -----------------------------------------------------------------------------------------------


def _burst_share(samples: np.ndarray, windows: int) -> float:
    spectra, times = mc.power_spectra(samples, samples, RATE)
    bursts = mc.burst_energy(spectra, mc.percussive_mask(spectra), times, windows)
    return float(bursts[:, 0].sum() / bursts[:, 1].sum())


def test_steady_white_noise_has_no_bursts() -> None:
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.1, 5 * RATE)
    assert _burst_share(noise, 84) < 0.01


def test_a_steady_sine_has_no_bursts() -> None:
    t = np.arange(5 * RATE) / RATE
    assert _burst_share(0.3 * np.sin(2 * np.pi * 440 * t), 84) < 0.01


def test_clicks_that_die_away_are_bursts() -> None:
    rng = np.random.default_rng(2)
    samples = np.zeros(5 * RATE)
    decay = np.exp(-np.arange(int(0.08 * RATE)) / (0.015 * RATE))
    for start in range(0, 5 * RATE - decay.size, RATE // 2):
        samples[start : start + decay.size] += rng.normal(0, 0.5, decay.size) * decay
    assert _burst_share(samples, 84) > 0.3


def test_burst_energy_puts_each_hop_in_its_window_and_the_late_ones_in_the_last() -> None:
    spectra = np.ones((3, 4), dtype=np.float32)
    mask = np.zeros((3, 4), dtype=np.float32)
    times = np.array([0.01, 0.07, 0.13, 0.50])
    bursts = mc.burst_energy(spectra, mask, times, 3)
    assert bursts[:, 1].tolist() == [3.0, 3.0, 6.0]
    assert not bursts[:, 0].any()


def test_a_file_shorter_than_one_spectrum_has_no_hops() -> None:
    spectra, times = mc.power_spectra(np.zeros(100), np.zeros(100), RATE)
    assert spectra.shape[1] == 0 and times.shape == (0,)
    assert mc.percussive_mask(spectra).shape == spectra.shape
    assert not mc.burst_energy(spectra, mc.percussive_mask(spectra), times, 2).any()


def test_integer_channels_are_read_at_full_scale() -> None:
    t = np.arange(RATE) / RATE
    wave = 0.5 * np.sin(2 * np.pi * 1000 * t)
    as_int = (wave * np.iinfo(np.int16).max).astype(np.int16)
    floats, _ = mc.power_spectra(wave, wave, RATE)
    ints, _ = mc.power_spectra(as_int, as_int, RATE)
    assert np.allclose(floats.sum(), ints.sum(), rtol=1e-3)


def test_the_percussive_mask_is_a_share_with_no_nan() -> None:
    mask = mc.percussive_mask(np.zeros((40, 30), dtype=np.float32))
    assert not np.isnan(mask).any() and not mask.any()
    rng = np.random.default_rng(3)
    mask = mc.percussive_mask(rng.random((40, 30)).astype(np.float32))
    assert mask.min() >= 0 and mask.max() <= 1


# --- the Rhythmic measure (feature 055: the median fit of the rhythm reading) -----------------------------------------


def _hits(times: list[float], seconds: float) -> np.ndarray:
    """Short piano-like tones at ``times`` in ``seconds`` of int16 audio (cycling three pitches)."""
    out = np.zeros(int(seconds * RATE))
    t = np.arange(int(0.25 * RATE)) / RATE
    for k, at in enumerate(times):
        f = (220.0, 330.0, 262.0)[k % 3]
        tone = 0.3 * sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 5)) * np.minimum(t / 0.004, 1) * np.exp(-t / 0.08)
        a = int(at * RATE)
        out[a : a + tone.shape[0]] += tone[: out.shape[0] - a]
    return (out / np.abs(out).max() * 0.9 * 32767).astype(np.int16)


def _levels(samples: np.ndarray, response: float = 4.0) -> np.ndarray:
    from app.services.buffer_interval import buffer_step
    from app.services.noise_floor import floor_analysis
    from app.services.note_analysis import analyze_channels

    windows = floor_analysis(analyze_channels(samples, samples, RATE, 4096, step=buffer_step(RATE))).frames
    frames = int(samples.shape[0] / RATE * 10)
    return mc.music_character_data(windows, samples, samples, RATE, 10, frames, response).levels


def test_the_rhythmic_scale_is_the_tuned_one() -> None:
    assert mc.RHYTHMIC_SCALE == (0.52, 0.67)  # feature 055 revision 1: tuned on the clean fit


def test_the_rhythmic_measure_uses_the_clean_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import rhythm_templates as rt

    def reading(windows, left, right, rate):  # the fit of all the starts is low, the clean fit high
        moments = np.arange(0, windows.shape[0] * 0.06 + 1e-9, 0.5)
        n = moments.shape[0]
        return rt.RhythmReading(moments, np.full(n, 120.0), np.full(n, 2), np.full(n, 0.5), np.full(n, 4), np.full(n, 0.2), np.ones(n, bool), np.zeros(0), np.full(n, 1.0))

    monkeypatch.setattr(mc, "rhythm_reading", reading)
    samples = np.zeros(10 * RATE, dtype=np.int16)
    levels = mc.music_character_data(np.zeros((166, 88)), samples, samples, RATE, 10, 100, 4.0).levels[:, 2]
    assert np.all(levels == 1.0)


def test_a_steady_pattern_reads_rhythmic_and_silence_does_not() -> None:
    # (a few clean tones at random times are not a test of "not rhythmic": the best of 1272 grids fits them about 0.9, above the
    # scale's top; real free-time music has many overlapping starts and fits about 0.3, which is what the scale is tuned on)
    steady = [0.25 + (bar * 4 + b) * 0.5 for bar in range(10) for b in (0.0, 1.0, 1.5, 2.0, 3.0)]
    assert np.median(_levels(_hits(steady, 21.0))[60:150, 2]) > 2 / 3
    assert not _levels(np.zeros(5 * RATE, dtype=np.int16))[:, 2].any()


def test_the_rhythmic_measure_takes_twice_the_response_time_either_side(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import rhythm_templates as rt

    def reading(windows, left, right, rate):  # fits that step from 0.2 to 1.0 at 10 s
        moments = np.arange(0, windows.shape[0] * 0.06 + 1e-9, 0.5)
        n = moments.shape[0]
        fits = np.where(moments < 10.0, 0.2, 1.0)
        return rt.RhythmReading(moments, np.full(n, 120.0), np.full(n, 2), np.full(n, 0.5), np.full(n, 4), fits, np.ones(n, bool), np.zeros(0), fits)

    monkeypatch.setattr(mc, "rhythm_reading", reading)
    samples = np.zeros(20 * RATE, dtype=np.int16)
    windows = np.zeros((333, 88))
    for response, early in ((1.0, 7.5), (4.0, 1.5)):  # the step shows from 10 - 2 x response on (the median turns at the middle)
        levels = mc.music_character_data(windows, samples, samples, RATE, 10, 200, response).levels[:, 2]
        assert levels[int(early * 10)] == 0.0 and levels[int(10.5 * 10)] == 1.0


def test_tonal_and_percussive_do_not_depend_on_the_rhythm_reading(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import rhythm_templates as rt

    rng = np.random.default_rng(6)
    left = (rng.normal(0, 0.1, 3 * RATE) * np.iinfo(np.int16).max).astype(np.int16)
    windows = rng.random((50, 88))
    plain = mc.music_character_data(windows, left, left, RATE, 30, 90, 4).levels
    real = rt.rhythm_reading

    def shifted(*args):
        r = real(*args)
        return rt.RhythmReading(r.moments, r.tempos, r.meters, r.swings, r.bars, r.fits - 5.0, r.active, r.downbeats, r.clean_fits - 5.0)

    monkeypatch.setattr(mc, "rhythm_reading", shifted)
    other = mc.music_character_data(windows, left, left, RATE, 30, 90, 4).levels
    assert np.array_equal(plain[:, :2], other[:, :2])
    assert not np.array_equal(plain[:, 2], other[:, 2])


# --- shares, levels and frames ----------------------------------------------------------------------------------------


def test_silence_gives_shares_of_zero_with_no_nan() -> None:
    shares = mc.character_shares(np.zeros((50, 2)), np.zeros((50, 2)), np.zeros(50), 4.0)
    assert shares.shape == (50, 3) and not np.isnan(shares).any() and not shares.any()


def test_the_shares_weigh_recent_windows_most() -> None:
    held = np.zeros((100, 2))
    held[:, 1] = 1.0
    held[:50, 0] = 1.0  # held notes in the first half only
    shares = mc.character_shares(held, np.zeros((100, 2)), np.zeros(100), 1.2)  # 20 windows
    assert shares[49, 0] == pytest.approx(1.0)
    assert shares[58, 0] == pytest.approx(66 / 210)  # 9 windows later the held windows weigh 11 + 10 + ... + 1 of 20 + 19 + ... + 1
    assert shares[70, 0] == 0.0  # beyond the span


def test_the_scales_hold_at_their_ends_and_clip() -> None:
    low = [mc.TONAL_SCALE[0], mc.PERCUSSIVE_SCALE[0], mc.RHYTHMIC_SCALE[0]]
    high = [mc.TONAL_SCALE[1], mc.PERCUSSIVE_SCALE[1], mc.RHYTHMIC_SCALE[1]]
    levels = mc.character_levels(np.array([low, high, [0, 0, 0], [1, 1, 1]]))
    assert np.allclose(levels, [[0, 0, 0], [1, 1, 1], [0, 0, 0], [1, 1, 1]])


def test_frame_levels_interpolate_between_windows_and_hold_at_the_ends() -> None:
    levels = np.array([[0.0, 0.0, 0.0], [1.0, 0.5, 0.2]])  # at 0.06 s and 0.12 s
    frames = mc.frame_levels(levels, 1 / 0.06, 4)  # middles at 0.03, 0.09, 0.15, 0.21 s
    assert np.allclose(frames[:, 0], [0.0, 0.5, 1.0, 1.0])
    assert np.allclose(frames[1], [0.5, 0.25, 0.1])
    assert mc.frame_levels(np.zeros((0, 3)), 30, 5).shape == (5, 3)


def test_a_longer_response_gives_smoother_levels() -> None:
    rng = np.random.default_rng(5)
    held = np.column_stack([rng.random(500), np.ones(500)])
    smooth = [np.abs(np.diff(mc.character_shares(held, np.zeros((500, 2)), np.zeros(500), r)[100:, 0])).mean() for r in (1.0, 8.0)]
    assert smooth[1] < smooth[0] / 3


def test_the_whole_measurement_is_deterministic_and_in_range() -> None:
    rng = np.random.default_rng(6)
    left = (rng.normal(0, 0.1, 3 * RATE) * np.iinfo(np.int16).max).astype(np.int16)
    windows = rng.random((50, 88))
    first = mc.music_character_data(windows, left, left, RATE, 30, 90, 4)
    second = mc.music_character_data(windows, left, left, RATE, 30, 90, 4)
    assert first.frame_count == 90
    assert np.array_equal(first.levels, second.levels)
    assert first.levels.min() >= 0 and first.levels.max() <= 1


# --- the bars ------------------------------------------------------------------------------------------------------


def test_the_bars_take_their_colors_from_the_colormap_by_level() -> None:
    table = lookup_table("viridis")
    base = mc._base_picture((0, 0, 0), 600, 400)
    picture = mc.draw_bars(np.array([0.0, 0.5, 1.0]), table, base)
    middle_row = 200
    assert picture[middle_row, 150].tolist() == table[0].tolist()  # the first bar, from 60 to 180
    assert picture[middle_row, 300].tolist() == table[128].tolist()  # rint(0.5 x 255) = 128
    assert picture[middle_row, 450].tolist() == table[255].tolist()
    assert picture[middle_row, 30].tolist() == [0, 0, 0]  # the margin is the background
    assert picture[10, 300].tolist() == [0, 0, 0]  # above the bars


def test_the_labels_contrast_with_the_background() -> None:
    dark = mc._base_picture((0, 0, 0), 600, 400)
    light = mc._base_picture((250, 250, 250), 600, 400)
    strip = slice(int(0.86 * 400), 400)
    assert dark[strip].max() == 255  # white ink on black
    assert light[strip].min() == 0  # black ink on a light background
    assert mc._ink((20, 30, 40)) == (255, 255, 255) and mc._ink((200, 220, 210)) == (0, 0, 0)


def test_the_writer_saves_one_png_per_frame_with_the_picked_background(tmp_path) -> None:
    from PIL import Image

    data = mc.MusicCharacterData(np.array([[0.0, 0.5, 1.0], [1.0, 1.0, 1.0]]))
    mc.write_music_character_frames(data, "viridis", tmp_path, 600, 400, background=(10, 20, 30))
    names = sorted(p.name for p in tmp_path.glob("frame_*.png"))
    assert names == ["frame_000000.png", "frame_000001.png"]
    picture = np.asarray(Image.open(tmp_path / "frame_000001.png"))
    assert picture.shape == (400, 600, 3)
    assert picture[200, 30].tolist() == [10, 20, 30]
    assert picture[200, 300].tolist() == lookup_table("viridis")[255].tolist()


def test_the_writer_refuses_bad_levels_before_writing(tmp_path) -> None:
    with pytest.raises(ValueError):
        mc.write_music_character_frames(mc.MusicCharacterData(np.zeros((2, 2))), "viridis", tmp_path, 600, 400)
    assert not list(tmp_path.iterdir())
