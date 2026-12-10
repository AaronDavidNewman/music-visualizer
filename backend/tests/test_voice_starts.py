"""The starts of the voices (feature 055): rise starts per register plus the quick notes the spectral flux finds."""

from pathlib import Path

import numpy as np
import pytest

from app.services.buffer_interval import buffer_step
from app.services.noise_floor import floor_analysis
from app.services.note_analysis import analyze_channels
from app.services.note_onsets import note_rises
from app.services.trills import find_trills
from app.services.voice_starts import (
    CLEAN_FACTOR,
    LOCAL_FACTOR,
    Voice,
    _merge_voice,
    _repeats,
    _rise_voice,
    added_starts,
    band_flux,
    flux_peaks,
    start_sets,
    voice_starts,
)
from .synthetic_rhythm import make_audio

RATE = 44100
REFERENCE = Path(__file__).parent / "data" / "rhythm_templates_reference.npz"


def tone(frequency: float, start: float, seconds: float, total: float, loudness: float = 0.3) -> np.ndarray:
    """A piano-like tone (four harmonics, a 5 ms attack, an exponential decay) placed at ``start`` in ``total`` seconds of silence."""
    out = np.zeros(int(total * RATE))
    t = np.arange(int(seconds * RATE)) / RATE
    wave = sum(np.sin(2 * np.pi * frequency * k * t) / k for k in range(1, 5)) * np.minimum(t / 0.005, 1.0) * np.exp(-t / 0.35)
    a = int(start * RATE)
    out[a : a + t.shape[0]] += loudness * wave[: out.shape[0] - a]
    return out


def as_file(mix: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The windows and the two int16 channels of a mono mix (a little noise so the floor is defined)."""
    rng = np.random.default_rng(7)
    mix = mix + rng.normal(0, 0.001, mix.shape[0])
    samples = (mix / max(np.abs(mix).max(), 1e-9) * 0.9 * 32767).astype(np.int16)
    windows = floor_analysis(analyze_channels(samples, samples, RATE, 4096, step=buffer_step(RATE))).frames
    return windows, samples, samples


def near(times: np.ndarray, at: float, within: float = 0.05) -> bool:
    return bool((np.abs(times - at) <= within).any())


def test_a_bass_tone_starts_in_the_bass_and_a_high_tone_in_the_top():
    windows, left, right = as_file(tone(98.0, 1.0, 1.5, 4.0) + tone(1318.5, 2.5, 1.0, 4.0))
    voices = voice_starts(windows, left, right, RATE)
    assert near(voices.bass.times, 1.0)
    assert near(voices.top.times, 2.5)
    assert not near(voices.top.times, 1.0, 0.03)


def test_three_quick_notes_are_three_starts():
    # 167 ms apart (8ths at 120 in 3): the rise of the 60 ms windows keeps at most one start in 120 ms either side
    mix = sum(tone(f, 1.0 + i / 6, 0.6, 3.0) for i, f in enumerate((261.6, 293.7, 329.6)))
    windows, left, right = as_file(mix)
    middle = voice_starts(windows, left, right, RATE).middle.times
    for i in range(3):
        assert near(middle, 1.0 + i / 6, 0.04), (i, middle)


def test_a_note_heard_again_within_two_and_a_half_seconds_repeats():
    times = np.array([1.0, 2.0, 5.5])
    notes = np.array([20, 20, 20])
    repeats = _repeats(times, notes, np.zeros(3, dtype=bool))
    assert repeats.tolist() == [False, True, False]


def test_an_added_start_never_repeats():
    voice = Voice(np.array([1.0, 2.0]), np.ones(2), np.array([False, True]), np.array([30, 30]))
    windows = np.zeros((60, 88))
    windows[:, 30] = 1.0  # the note sounding is the voice's note
    merged = _merge_voice(voice, np.array([1.5, 2.5]), np.array([0.5, 0.5]), 18, 42, windows, [])
    assert merged.times.tolist() == [1.0, 1.5, 2.0, 2.5]
    assert merged.repeats.tolist() == [False, False, True, False]
    assert merged.notes.tolist() == [30, 30, 30, 30]


def test_flux_peaks_near_a_start_are_not_added_and_trills_keep_them_out():
    found = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    peaks = np.array([0.99, 1.99, 2.5, 2.99, 3.99, 4.99, 5.99, 7.0])
    new, power = added_starts(found, peaks, np.ones(8), [(6.5, 7.5)])
    assert np.allclose(new, [2.51])  # moved by the median offset +0.01; 7.0 is in the trill
    assert power.tolist() == [1.0]


def test_the_flux_of_a_click_peaks_at_the_click():
    mix = np.zeros(2 * RATE)
    mix[RATE : RATE + 200] = np.hanning(200)
    flux, times = band_flux(mix, mix, RATE)
    assert flux.shape == (times.shape[0], 4)
    peaks, strengths = flux_peaks(flux[:, 0], times)
    assert near(peaks, 1.0, 0.03)
    assert strengths.max() <= 1.0


def test_silence_gives_empty_voices():
    samples = np.zeros(3 * RATE, dtype=np.int16)
    windows = np.zeros((50, 88))
    voices = voice_starts(windows, samples, samples, RATE)
    for _, voice in voices.items():
        assert voice.times.shape == (0,)
        assert voice.repeats.dtype == bool


def test_the_same_input_gives_the_same_starts():
    windows, left, right = as_file(tone(220.0, 0.5, 1.0, 2.0) + tone(440.0, 1.2, 0.6, 2.0))
    first, second = voice_starts(windows, left, right, RATE), voice_starts(windows, left, right, RATE)
    for (_, a), (_, b) in zip(first.items(), second.items()):
        assert np.array_equal(a.times, b.times) and np.array_equal(a.accents, b.accents)


def test_the_clean_factor_keeps_only_sharp_peaks():
    # clicks over a quiet floor are sharp (above 3x the local median flux); over a loud floor they pass only the looser factor
    for floor, sharp in ((0.001, True), (0.02, False)):
        rng = np.random.default_rng(5)
        mix = rng.normal(0, floor, 3 * RATE)
        for at in (0.5, 1.3, 2.1):
            mix[int(at * RATE) : int(at * RATE) + 300] += np.hanning(300)
        flux, times = band_flux(mix, mix, RATE)
        loose, _ = flux_peaks(flux[:, 0], times, LOCAL_FACTOR)
        strict, _ = flux_peaks(flux[:, 0], times, CLEAN_FACTOR)
        assert set(strict.tolist()) <= set(loose.tolist())
        for at in (0.5, 1.3, 2.1):
            assert near(loose, at, 0.03)
            assert near(strict, at, 0.03) == sharp, (floor, at, strict)


def test_the_clean_starts_add_nothing_to_the_bass_and_no_more_elsewhere():
    # revision 1: the clean starts are for Music Character's Rhythmic fit (the bass band's flux peaks of sustained low brass are noise)
    rate, left, right = make_audio()
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    spans = find_trills(left, right, rate, windows.shape[0])
    rises = note_rises(windows, spans)
    every, clean = start_sets(windows, rises, spans, left, right, rate)
    plain = voice_starts(windows, left, right, rate)
    for (_, a), (_, b) in zip(every.items(), plain.items()):
        assert np.array_equal(a.times, b.times)
    rise_bass = _rise_voice(rises, 0, 18, left, right, rate)
    assert np.array_equal(clean.bass.times, rise_bass.times)
    assert every.bass.times.size > rise_bass.times.size  # the synthetic file's bass does get added starts among all the starts
    assert clean.middle.times.size <= every.middle.times.size and clean.top.times.size <= every.top.times.size


@pytest.mark.skipif(not REFERENCE.exists(), reason="no frozen reference")
def test_the_synthetic_file_gives_the_prototype_starts():
    reference = np.load(REFERENCE)
    rate, left, right = make_audio()
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    voices = voice_starts(windows, left, right, rate)
    for name, voice in voices.items():
        assert voice.times.shape == reference[name].shape, name
        assert np.allclose(voice.times, reference[name], atol=1e-3), name
