"""The rhythm templates (feature 055): the reading of tempo, beat division, bar and fit, the downbeats and the Rhythmic stretch."""

from pathlib import Path

import numpy as np
import pytest

from app.services.buffer_interval import buffer_step
from app.services.noise_floor import floor_analysis
from app.services.note_analysis import analyze_channels
from app.services.rhythm_templates import HYPOTHESES, RhythmReading, place_downbeats, rhythm_reading, rhythmic_fit
from .synthetic_rhythm import make_audio

RATE = 44100
REFERENCE = Path(__file__).parent / "data" / "rhythm_templates_reference.npz"


def hit(frequency: float, seconds: float = 0.25, loudness: float = 0.3) -> np.ndarray:
    """A short piano-like tone."""
    t = np.arange(int(seconds * RATE)) / RATE
    wave = sum(np.sin(2 * np.pi * frequency * k * t) / k for k in range(1, 5))
    return loudness * wave * np.minimum(t / 0.004, 1.0) * np.exp(-t / 0.08)


def place(times: list[float], total: float, frequencies: tuple[float, ...] = (220.0,), loud: set[int] | None = None) -> np.ndarray:
    """Tones at ``times`` (cycling the frequencies; louder at the indexes of ``loud``) in ``total`` seconds."""
    out = np.zeros(int(total * RATE))
    for i, at in enumerate(times):
        tone = hit(frequencies[i % len(frequencies)], loudness=0.45 if loud and i in loud else 0.25)
        a = int(at * RATE)
        out[a : a + tone.shape[0]] += tone[: out.shape[0] - a]
    return out


def read(mix: np.ndarray) -> RhythmReading:
    rng = np.random.default_rng(3)
    peak = np.abs(mix).max()
    mix = mix / peak * 0.9 if peak > 0 else mix  # a silent file stays silent
    samples = ((mix + rng.normal(0, 0.0005, mix.shape[0])) * 32767).astype(np.int16)
    windows = floor_analysis(analyze_channels(samples, samples, RATE, 4096, step=buffer_step(RATE))).frames
    return rhythm_reading(windows, samples, samples, RATE)


def steady(reading: RhythmReading) -> np.ndarray:
    """The tempos of the moments that are well inside the music (active, after the first 2 s)."""
    return reading.tempos[reading.active & (reading.moments > 2.0)]


def test_there_are_1272_hypotheses():
    assert len(HYPOTHESES) == 1272
    assert HYPOTHESES[0][0] == 60.0 and abs(HYPOTHESES[-1][0] - 180.0) < 1.5


def test_a_pattern_of_quarters_and_eighths_at_120_reads_120():
    # 1 1/2 1/2 1 1 (quarter, two eighths, quarter, quarter) bar after bar; an even stream of notes would be ambiguous (16ths at 60)
    beat = 0.5
    times = [0.25 + (bar * 4 + b) * beat for bar in range(6) for b in (0.0, 1.0, 1.5, 2.0, 3.0)]
    reading = read(place(times, 13.0, (220.0, 330.0, 294.0, 262.0, 247.0), loud=set(range(0, 30, 5))))
    tempos = steady(reading)
    assert np.mean(np.abs(tempos / 120 - 1) < 0.03) > 0.9, np.unique(np.round(tempos))


def test_straight_and_swung_eighths_read_a_beat_divided_in_2():
    beat = 0.6  # 100 beats per minute
    for swing in (0.5, 0.6):
        times = sorted([0.3 + k * beat for k in range(20)] + [0.3 + (k + swing) * beat for k in range(20)])
        reading = read(place(times, 13.0, (220.0, 330.0), loud=set(range(0, 40, 2))))
        meters = reading.meters[reading.active & (reading.moments > 2.0)]
        assert np.mean(meters == 2) > 0.9, (swing, np.unique(meters))


def test_random_starts_fit_worse_than_steady_ones():
    rng = np.random.default_rng(11)
    random_times = sorted(rng.uniform(0.2, 11.5, 30).tolist())
    steady_times = [0.25 + k * 0.4 for k in range(29)]
    random_fit = np.median(read(place(random_times, 12.0)).fits[2:-2])
    steady_fit = np.median(read(place(steady_times, 12.0)).fits[2:-2])
    assert steady_fit > random_fit + 0.4, (steady_fit, random_fit)


def test_silence_reads_nothing():
    samples = np.zeros(5 * RATE, dtype=np.int16)  # digital silence (faint noise alone has flux peaks: the flux is relative to the file)
    windows = floor_analysis(analyze_channels(samples, samples, RATE, 4096, step=buffer_step(RATE))).frames
    reading = rhythm_reading(windows, samples, samples, RATE)
    assert not reading.active.any()
    assert np.all(reading.fits == 0)
    assert reading.downbeats.shape == (0,)
    assert np.all(reading.clean_fits == 0)


def test_the_clean_fit_scores_only_the_path_again():
    # revision 1: template_scores(..., wanted) skips a tempo and feel none of whose bars is wanted; the wanted columns are unchanged
    from app.services.note_onsets import note_rises
    from app.services.rhythm_templates import template_scores
    from app.services.trills import find_trills
    from app.services.voice_starts import start_sets

    rate, left, right = make_audio()
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    spans = find_trills(left, right, rate, windows.shape[0])
    rises = note_rises(windows, spans)
    _, clean = start_sets(windows, rises, spans, left, right, rate)
    end = windows.shape[0] * 0.06
    _, every, _, _ = template_scores(clean, rises, end)
    wanted = np.zeros(len(HYPOTHESES), dtype=bool)
    wanted[[5, 700]] = True
    _, some, _, _ = template_scores(clean, rises, end, wanted)
    assert np.allclose(some[:, wanted], every[:, wanted])
    tempo_feel = [(h[0], h[1], h[2]) for h in HYPOTHESES]
    kept = np.array([tf in {tempo_feel[5], tempo_feel[700]} for tf in tempo_feel])
    assert np.all(np.isneginf(some[:, ~kept][np.abs(some[:, ~kept]) > 0]))
    reading = rhythm_reading(windows, left, right, rate)
    path = [HYPOTHESES.index((t, m, None if m == 3 else s, b)) for t, m, s, b in zip(reading.tempos, reading.meters, reading.swings, reading.bars)]
    assert np.allclose(reading.clean_fits, every[np.arange(len(path)), path])


def test_the_downbeats_increase_are_half_a_bar_apart_and_fill_a_silence():
    beat = 0.5
    times = [0.25 + k * beat for k in range(8)] + [10.25 + k * beat for k in range(8)]
    reading = read(place(times, 15.0, (220.0, 165.0), loud=set(range(0, 16, 4))))
    downbeats = reading.downbeats
    assert downbeats.size >= 4
    assert (np.diff(downbeats) > 0).all()
    bar = 60.0 / reading.tempos * reading.bars
    assert (np.diff(downbeats) >= 0.5 * bar.min() - 1e-9).all()
    assert ((downbeats > 5.0) & (downbeats < 9.0)).any(), downbeats  # the silence from about 4 s to 10 s is filled


def test_place_downbeats_merges_close_proposals():
    moments = np.arange(0, 4.01, 0.5)
    nearest = min((h for h in HYPOTHESES if h[1:] == (2, 0.5, 4)), key=lambda h: abs(h[0] - 120.0))
    path = np.full(moments.shape[0], HYPOTHESES.index(nearest))
    phases = np.zeros((moments.shape[0], len(HYPOTHESES), 2))
    downbeats = place_downbeats(moments, path, phases, np.ones(moments.shape[0], dtype=bool))
    bar = 4 * 60.0 / nearest[0]  # about 2 s
    assert np.allclose(downbeats, np.arange(downbeats.shape[0]) * bar)
    assert downbeats.shape[0] == int(4.25 / bar) + 1


def make_reading(fits: np.ndarray) -> RhythmReading:
    n = fits.shape[0]
    return RhythmReading(np.arange(n) * 0.5, np.full(n, 120.0), np.full(n, 2), np.full(n, 0.5), np.full(n, 4), np.zeros(n), np.ones(n, bool), np.zeros(0), fits)


def test_the_rhythmic_fit_is_the_median_of_the_clean_fit_over_twice_the_response_time():
    fits = np.where(np.arange(81) < 40, 0.2, 1.0)  # a step at 20 s in the clean fit (the fit of all the starts is 0: not used)
    for response in (1.0, 4.0):
        fit = rhythmic_fit(make_reading(fits), 600, response)  # 600 windows: 36 s
        reach = 2 * response
        window = lambda seconds: int(round(seconds / 0.06)) - 1  # noqa: E731
        assert fit[window(20.0 - reach - 1.0)] == pytest.approx(0.2)
        assert fit[window(20.0 + 1.0)] == pytest.approx(1.0)
    assert rhythmic_fit(make_reading(fits), 0, 4.0).shape == (0,)
    with pytest.raises(ValueError):
        rhythmic_fit(make_reading(fits), 10, 0)


@pytest.mark.skipif(not REFERENCE.exists(), reason="no frozen reference")
def test_the_synthetic_file_reads_as_the_prototype():
    reference = np.load(REFERENCE)
    rate, left, right = make_audio()
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    reading = rhythm_reading(windows, left, right, rate)
    assert np.allclose(reading.moments, reference["moments"])
    assert np.allclose(reading.tempos, reference["tempos"])
    assert reading.meters.tolist() == reference["meters"].tolist()
    assert reading.bars.tolist() == reference["bars"].tolist()
    assert np.allclose(reading.swings, reference["swings"])
    assert np.allclose(reading.fits, reference["fits"], atol=1e-6)
    # musically: 1 1 1 2 1 3 at 120 is three beats a figure
    assert np.all(np.abs(reading.tempos / 120 - 1) < 0.03)
    assert np.all(reading.bars == 3)
