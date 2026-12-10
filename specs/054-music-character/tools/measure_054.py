"""The success criteria SC-001 to SC-007 of feature 054 on the real module (``music_character``), at the default response time.

    backend/.venv/Scripts/python.exe specs/054-music-character/tools/measure_054.py

Each recording is read as a job reads it (two channels, the 60 ms windows with a window of 4096 samples, the noise floor), the
three levels are made at the windows (``character_levels``), and the frames where the music sounds (the window's spectrum energy
within 40 dB of the file's 95th percentile) are counted: "low" is a level below 1/3, "high" above 2/3. The output is also written to
``measure-output.txt`` next to this file.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "backend"
sys.path.insert(0, str(ROOT))

from app.services.buffer_interval import buffer_step  # noqa: E402
from app.services.music_character import (  # noqa: E402
    DEFAULT_RESPONSE,
    WINDOW_SECONDS,
    beat_fit,
    burst_energy,
    character_levels,
    character_shares,
    held_energy,
    percussive_mask,
    power_spectra,
)
from app.services.noise_floor import floor_analysis  # noqa: E402
from app.services.note_analysis import analyze_channels, read_wav  # noqa: E402
from app.services.note_onsets import onset_starts  # noqa: E402

COLUMNS = {"T": 0, "P": 1, "R": 2}
CASES = [
    # label, file, seconds, repeat, measure, side, need, skip seconds, also an upper bound ("high" share at most)
    ("SC-001 female-voice Tonal low", "audio/female-voice.wav", None, None, "T", "low", 0.90, 0),
    ("SC-002 fotr 60 s Tonal high", "audio/fotr-intro1-echo.wav", 60, None, "T", "high", 0.75, 0),
    ("SC-002 fotr 60 s Rhythmic low", "audio/fotr-intro1-echo.wav", 60, None, "R", "low", 0.90, 0),
    ("SC-003 turnyourlove Percussive high", "audio/turnyourlove.wav", None, None, "P", "high", 0.95, 0),
    ("SC-003 WMTS Percussive high", "audio/WMTS.wav", None, None, "P", "high", 0.95, 0),
    ("SC-003 Thunderer Percussive high", "audio/Thunderer.wav", None, None, "P", "high", 0.75, 0),
    ("SC-004 cymbal x3 Percussive high", "samples/percussion/cymbalcrash.wav", None, 3, "P", "high", 0.80, 0),
    ("SC-004 cymbal x3 Tonal low", "samples/percussion/cymbalcrash.wav", None, 3, "T", "low", 0.80, 0),
    ("SC-004 snare-roll x3 Percussive high", "samples/percussion/snare-roll.wav", None, 3, "P", "high", 0.80, 0),
    ("SC-004 snare-roll x3 Tonal low", "samples/percussion/snare-roll.wav", None, 3, "T", "low", 0.80, 0),
    ("SC-005 sonata Tonal high", "audio/sonata.wav", None, None, "T", "high", 0.75, 0),
    ("SC-005 sonata Percussive low", "audio/sonata.wav", None, None, "P", "low", 0.75, 0),
    ("SC-005 sonata Percussive high at most 10%", "audio/sonata.wav", None, None, "P", "high<=", 0.10, 0),
    ("SC-006 piano-108bpm Rhythmic high", "audio/piano-108bpm.wav", None, None, "R", "high", 0.80, 5),
    ("SC-006 piano-120bpm Rhythmic high", "audio/piano-120bpm.wav", None, None, "R", "high", 0.80, 5),
    ("SC-007 white noise Tonal low", "samples/noise/white-noise.wav", None, 5, "T", "low", 0.90, 0),
    ("SC-007 white noise Percussive low", "samples/noise/white-noise.wav", None, 5, "P", "low", 0.90, 0),
    ("SC-007 white noise Rhythmic low", "samples/noise/white-noise.wav", None, 5, "R", "low", 0.90, 0),
    ("(info) female-voice Percussive high", "audio/female-voice.wav", None, None, "P", "info", 0.0, 0),
    ("(info) female-voice Rhythmic low", "audio/female-voice.wav", None, None, "R", "info-low", 0.0, 0),
]


def measure(name: str, seconds: float | None, repeat: int | None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rate, left, right = read_wav(ROOT / name)
    if repeat:
        left, right = np.tile(left, repeat), np.tile(right, repeat)
    if seconds:
        left, right = left[: int(seconds * rate)], right[: int(seconds * rate)]
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    count = windows.shape[0]
    spectra, times = power_spectra(left, right, rate)
    bursts = burst_energy(spectra, percussive_mask(spectra), times, count)
    fit = beat_fit(onset_starts(windows, left, right, rate), count, DEFAULT_RESPONSE)
    shares = character_shares(held_energy(windows), bursts, fit, DEFAULT_RESPONSE)
    level = 10 * np.log10(bursts[:, 1] + 1e-30)
    sounding = level > np.percentile(level, 95) - 40
    return shares, character_levels(shares), sounding


def main() -> int:
    lines, cache, failed = [], {}, 0
    for label, name, seconds, repeat, which, side, need, skip in CASES:
        key = (name, seconds, repeat)
        if key not in cache:
            cache[key] = measure(name, seconds, repeat)
        shares, levels, sounding = cache[key]
        chosen = sounding.copy()
        chosen[: int(skip / WINDOW_SECONDS)] = False
        values = levels[chosen, COLUMNS[which]]
        low, high = float(np.mean(values < 1 / 3)), float(np.mean(values > 2 / 3))
        if side == "low":
            share, ok = low, low >= need
        elif side == "high":
            share, ok = high, high >= need
        elif side == "high<=":
            share, ok = high, high <= need
        else:
            share, ok = (high if side == "info" else low), True
        verdict = "info" if side.startswith("info") else ("PASS" if ok else "FAIL")
        failed += verdict == "FAIL"
        raw = " ".join(f"{p:.3f}" for p in np.percentile(shares[chosen, COLUMNS[which]], [10, 20, 50, 80, 90]))
        lines.append(f"{label:42s} {share * 100:5.1f}% (target {need * 100:.0f}%) {verdict}   share p10/20/50/80/90 {raw}")
        print(lines[-1], flush=True)
    (HERE / "measure-output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
