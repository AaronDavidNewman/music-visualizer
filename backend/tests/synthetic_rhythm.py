"""A seeded synthetic file for the rhythm-template tests (feature 055): a melody in the rhythm 1 1 1 2 1 3 at 120 in 3 over a bass on every beat."""

import numpy as np

RATE = 44100
SECONDS = 12.0
TEMPO = 120.0
FIGURE = (1, 1, 1, 2, 1, 3)  # eighths of a beat divided in 3: one figure is 9 eighths, 3 beats
MELODY = (440.0, 494.0, 523.0, 587.0, 523.0, 659.0, 587.0, 494.0, 440.0)  # A4 B4 C5 D5 ... cycling
BASS = (110.0, 82.4, 98.0)  # A2 E2 G2, one a beat


def _tone(frequency: float, seconds: float, loudness: float) -> np.ndarray:
    """A piano-like tone: four harmonics, a 5 ms attack and an exponential decay."""
    t = np.arange(int(seconds * RATE)) / RATE
    wave = sum(np.sin(2 * np.pi * frequency * k * t) / k for k in range(1, 5))
    envelope = np.minimum(t / 0.005, 1.0) * np.exp(-t / 0.35)
    return loudness * wave * envelope


def make_audio() -> tuple[int, np.ndarray, np.ndarray]:
    """The file as read: the sample rate and the two int16 channels."""
    rng = np.random.default_rng(55)
    total = int(SECONDS * RATE)
    mix = rng.normal(0.0, 0.002, total)
    beat = 60.0 / TEMPO
    eighth = beat / 3
    t, note = 0.25, 0
    while t < SECONDS - 0.5:
        for length in FIGURE:
            a = int(t * RATE)
            tone = _tone(MELODY[note % len(MELODY)], 0.8, 0.25)
            mix[a : a + len(tone)] += tone[: total - a]
            note += 1
            t += length * eighth
    for k in range(int((SECONDS - 0.5) / beat)):
        a = int((0.25 + k * beat) * RATE)
        tone = _tone(BASS[k % len(BASS)], 0.9, 0.3 if k % 3 == 0 else 0.2)
        mix[a : a + len(tone)] += tone[: total - a]
    mix /= np.abs(mix).max() * 1.1
    left = (mix * 32767).astype(np.int16)
    right = (np.roll(mix, 3) * 32767).astype(np.int16)
    return RATE, left, right
