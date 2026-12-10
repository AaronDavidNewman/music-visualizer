"""Freeze the prototype's numbers on a seeded synthetic file, for the port's tests (task T002 of feature 055).

The file: 12 s of stereo at 44.1 kHz, int16. A piano-like melody plays the rhythm 1 1 1 2 1 3 (in eighths of a beat divided in 3) at
120 beats per minute, so one figure is 3 beats; a bass note sounds on every beat; a soft noise floor. ``make_audio`` is imported by
``backend/tests/test_rhythm_templates.py`` through ``synthetic_rhythm`` (a copy of the function lives in the test helper so the tests do not
import this tool).

    backend/.venv/Scripts/python.exe specs/055-rhythm-templates/tools/freeze_prototype.py

writes ``backend/tests/data/rhythm_templates_reference.npz``: the voice start times, the moments, the scores of every hypothesis, the path's
tempo, meter, swing and bar, and the fit, as ``docs/tools/templates4.py`` computes them.
"""

import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "docs" / "tools"))
sys.path.insert(0, str(REPO / "backend"))
sys.path.insert(0, str(REPO / "backend" / "tests"))

from synthetic_rhythm import make_audio  # noqa: E402

from app.services.buffer_interval import buffer_step  # noqa: E402
from app.services.noise_floor import floor_analysis  # noqa: E402
from app.services.note_analysis import analyze_channels  # noqa: E402
from app.services.note_onsets import onset_starts  # noqa: E402

import flux_starts as fs  # noqa: E402
import score_rhythm  # noqa: E402

OUT = REPO / "backend" / "tests" / "data" / "rhythm_templates_reference.npz"


def main() -> int:
    rate, left, right = make_audio()
    windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    starts = onset_starts(windows, left, right, rate)
    name = "synthetic-055-freeze.wav"
    for stale in fs.CACHE.glob(f"{name}*"):
        stale.unlink()
    rec = score_rhythm.Recording(name, rate, left, right, windows, starts)
    import templates4  # noqa: F401  (patches templates3's voices)
    import templates3 as t3

    voices = t3.voice_starts(rec)
    moments, hyps, score, norm = t3.emissions(rec)
    path = t3.viterbi(score, hyps)
    chosen = [hyps[p] for p in path]
    OUT.parent.mkdir(exist_ok=True)
    np.savez(
        OUT,
        bass=voices["bass"]["times"],
        middle=voices["middle"]["times"],
        top=voices["top"]["times"],
        moments=moments,
        scores=score,
        path=path,
        tempos=np.array([h[0] for h in chosen]),
        meters=np.array([h[1] for h in chosen]),
        swings=np.array([0.0 if h[2] is None else h[2] for h in chosen]),
        bars=np.array([h[3] for h in chosen]),
        fits=score[np.arange(len(path)), path],
    )
    for stale in fs.CACHE.glob(f"{name}*"):
        stale.unlink()
    print(f"wrote {OUT}: {len(moments)} moments; voices " + ", ".join(f"{v} {len(d['times'])}" for v, d in voices.items()))
    print("tempos", sorted(set(np.round([h[0] for h in chosen], 1))), "meters", sorted(set(h[1] for h in chosen)), "bars", sorted(set(h[3] for h in chosen)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
