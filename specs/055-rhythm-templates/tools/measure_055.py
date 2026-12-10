"""SC-009 and SC-007 of feature 055 on the reference recordings (task T015).

* SC-009: for each recording of ``docs/rhythm-truth.json``, the bar circle's angle (Rhythm Circles column 2) is a whole number of turns,
  within 1/16 of a turn, at every downbeat of the reading; and at 30 frames a second no frame-to-frame step of the bar circle is larger
  than its largest speed allows (``max speed / 60 / 30`` turns, plus rounding).
* SC-007: the time of ``rhythm_reading`` and of Music Character's measures on WMTS.wav (6 min 22 s), against the times measured before
  the change (research Decision 2: ``onset_starts`` 2.8 s, the whole of ``music_character_data`` 12.6 s; the voting itself is
  milliseconds). The limit is 60 s more than before.

    backend/.venv/Scripts/python.exe specs/055-rhythm-templates/tools/measure_055.py [--cache DIR]

The analysis of each file is cached as ``docs/tools/score_rhythm.py`` caches it.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "docs" / "tools"))
sys.path.insert(0, str(REPO / "backend"))

from score_rhythm import load  # noqa: E402

from app.services.music_character import music_character_data  # noqa: E402
from app.services.rhythm_circles import BAR_DEFAULTS, bar_series, circle_angles  # noqa: E402
from app.services.rhythm_templates import rhythm_reading  # noqa: E402

FPS = 30
BEFORE_ONSETS = 2.8  # seconds: onset_starts on WMTS.wav before the change (research Decision 2)
BEFORE_MUSIC_CHARACTER = 12.6  # seconds: music_character_data on WMTS.wav before the change
ALLOWED = 60.0  # SC-007: no more than this many seconds longer


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", default=str(Path(tempfile.gettempdir()) / "rhythm-score-cache"))
    args = parser.parse_args()
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    truth = json.loads((REPO / "docs" / "rhythm-truth.json").read_text(encoding="utf-8"))["recordings"]
    ok = True
    print("SC-009: the bar circle at the downbeats and between frames")
    for entry in truth:
        rec = load(entry["file"], cache)
        reading = rhythm_reading(rec.windows, rec.left, rec.right, rec.rate)
        times, series = bar_series(reading.downbeats)
        at = circle_angles(times, series, reading.downbeats, BAR_DEFAULTS)[:, 0] if reading.downbeats.size else np.zeros(0)
        worst = float(np.abs(at - np.round(at)).max()) if at.size else 0.0
        frames = int(rec.windows.shape[0] * 0.06 * FPS)
        moments = (np.arange(frames) + 0.5) / FPS
        angles = circle_angles(times, series, moments, BAR_DEFAULTS)[:, 0]
        largest = float(np.abs(series[:, 0]).max()) if series.size else BAR_DEFAULTS[0]
        step = float(np.abs(np.diff(angles)).max()) if frames > 1 else 0.0
        passed = worst <= 1 / 16 and step <= largest / 60 / FPS + 1e-9
        ok &= passed
        print(f"  {entry['file']:22} downbeats {reading.downbeats.size:4}  worst off a whole turn {worst:.2e}  largest step {step:.3f} (allowed {largest / 60 / FPS:.3f})  {'PASS' if passed else 'FAIL'}")
    print("SC-007: speed on WMTS.wav")
    rec = load("WMTS.wav", cache)
    start = time.perf_counter()
    rhythm_reading(rec.windows, rec.left, rec.right, rec.rate)
    reading_time = time.perf_counter() - start
    start = time.perf_counter()
    music_character_data(rec.windows, rec.left, rec.right, rec.rate, 30.0, int(rec.windows.shape[0] * 0.06 * 30), 4.0)
    music_time = time.perf_counter() - start
    rhythm_ok = reading_time - BEFORE_ONSETS <= ALLOWED
    music_ok = music_time - BEFORE_MUSIC_CHARACTER <= ALLOWED
    ok &= rhythm_ok and music_ok
    print(f"  Rhythm Circles' reading {reading_time:.1f} s (before: starts {BEFORE_ONSETS} s): {reading_time - BEFORE_ONSETS:+.1f} s  {'PASS' if rhythm_ok else 'FAIL'}")
    print(f"  Music Character's measures {music_time:.1f} s (before {BEFORE_MUSIC_CHARACTER} s): {music_time - BEFORE_MUSIC_CHARACTER:+.1f} s  {'PASS' if music_ok else 'FAIL'}")
    print("ALL PASS" if ok else "SOME FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
