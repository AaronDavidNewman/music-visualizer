"""Score tempo methods against the right answers of ``docs/rhythm-truth.json``.

For every section of every recording that has an answer, each 60 ms analysis window is scored:

* **Tempo right:** the method's tempo is within ``TOLERANCE`` (4%) of the section's ``tempo`` or of one of its ``also_accept`` tempos;
  with a ``tempo_range``, anywhere in the range widened by ``RANGE_TOLERANCE`` (2%) at each end (or in that range scaled to an
  ``also_accept`` tempo). Sections without a tempo are not
  scored for it.
* **Meter right:** the method's meter (the beat divided in 2 or 3) equals the section's ``meter``, or is one of its ``meter_accept``.
  Sections with neither are not scored for it.
* **Bar right:** the method's bar length in seconds (its ``bar`` beats at its own tempo) is within ``TOLERANCE`` of the section's
  ``bar`` beats at the section's tempo (or its tempo range). Methods without a bar, and sections without one, are not scored for it.
* **Rhythmic right:** the method's rhythmic level (0 to 1) is above 2/3 where the section is rhythmic, and below 1/3 where it is
  not. Sections whose ``rhythmic`` is null are not scored for it.

A method is a function ``(Recording) -> MethodResult`` with arrays over the windows; a value it does not give is NaN (not scored).

The default method, ``product``, is the app's rhythm reading (``backend/app/services/rhythm_templates.py``, feature 055). The tempo voting it
replaced (``tempo_votes``, methods ``current``, ``average`` and ``music-character``) was removed with feature 055; its last scores are in
``docs/tools/baseline-2026-12-08.txt``. The prototypes ``templates1.py`` to ``templates4.py`` are plug-ins (``--plugin``); ``templates4``'s
``current-flux`` needed the voting and no longer runs.
Each total is the share of all scored windows (so long sections weigh more), and the per-file shares are printed too.

Usage::

    backend/.venv/Scripts/python.exe docs/tools/score_rhythm.py [--methods product] [--files a.wav,b.wav] [--plugin docs/tools/templates4.py]

The audio analysis of each file (windows and starts) is cached in ``--cache`` (default: a folder in the system temp directory).
"""

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BACKEND = REPO / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.buffer_interval import buffer_step  # noqa: E402
from app.services.noise_floor import floor_analysis  # noqa: E402
from app.services.note_analysis import analyze_channels, read_wav  # noqa: E402
from app.services.note_onsets import onset_starts  # noqa: E402

TRUTH = REPO / "docs" / "rhythm-truth.json"
WINDOW = 0.06  # seconds: the analysis windows
TOLERANCE = 0.04  # a tempo within 4% of the answer is right (half the gap between neighbouring metronome markings)
RANGE_TOLERANCE = 0.02  # a tempo range is widened by 2% at each end (the measurement of a moment's tempo is not exact)


@dataclass(frozen=True)
class Recording:
    """One analysed file: its samples, its 60 ms note windows and the note starts of Rhythm Circles."""

    name: str
    rate: int
    left: np.ndarray
    right: np.ndarray
    windows: np.ndarray  # (windows, 84)
    starts: np.ndarray  # (starts,) seconds


@dataclass(frozen=True)
class MethodResult:
    """A method's reading at each window: tempo in bpm, meter 2 or 3, rhythmic level 0-1, and (optionally) beats in a bar (NaN where
    it gives none)."""

    tempo: np.ndarray
    meter: np.ndarray
    rhythmic: np.ndarray
    bar: np.ndarray | None = None


def load(name: str, cache: Path) -> Recording:
    rate, left, right = read_wav(BACKEND / "audio" / name)
    store = cache / f"{name}.npz"
    if store.exists():
        data = np.load(store)
        windows, starts = data["windows"], data["starts"]
    else:
        windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
        starts = onset_starts(windows, left, right, rate)
        np.savez(store, windows=windows, starts=starts)
    return Recording(name, rate, left, right, windows, starts)


def per_window(starts: np.ndarray, values: np.ndarray, count: int) -> np.ndarray:
    """A value given after each start, held until the next start; NaN before the first. Window k stands for (k + 1) x 60 ms."""
    moments = (np.arange(count) + 1) * WINDOW
    latest = np.searchsorted(starts, moments, side="right") - 1
    out = np.full(count, np.nan)
    ok = latest >= 0
    out[ok] = values[latest[ok]]
    return out


# --- the methods ----------------------------------------------------------------------------------------------------------


def method_product(rec: Recording) -> MethodResult:
    """The app's rhythm reading (feature 055, ``rhythm_templates``): its tempo, beat division and bar at each window, and Music
    Character's Rhythmic level at the default Response time (the median fit on the scale of ``music_character.RHYTHMIC_SCALE``)."""
    from app.services.music_character import DEFAULT_RESPONSE, RHYTHMIC_SCALE
    from app.services.rhythm_templates import STEP, rhythm_reading, rhythmic_fit

    n = rec.windows.shape[0]
    reading = rhythm_reading(rec.windows, rec.left, rec.right, rec.rate)
    i = np.clip(np.round((np.arange(n) + 1) * WINDOW / STEP).astype(int), 0, max(len(reading.moments) - 1, 0))
    low, high = RHYTHMIC_SCALE
    level = np.clip((rhythmic_fit(reading, n, DEFAULT_RESPONSE) - low) / (high - low), 0, 1)
    return MethodResult(reading.tempos[i].astype(float), reading.meters[i].astype(float), level, reading.bars[i].astype(float))


METHODS: dict[str, Callable[[Recording], MethodResult]] = {
    "product": method_product,
}


# --- scoring ----------------------------------------------------------------------------------------------------------------


def score(result: MethodResult, sections: list[dict], count: int) -> dict[str, list[int]]:
    """Right and scored window counts for tempo, meter and rhythmic, over the sections of one file."""
    tally = {"tempo": [0, 0], "meter": [0, 0], "rhythmic": [0, 0], "bar": [0, 0]}
    for sec in sections:
        a, b = int(sec["from"] / WINDOW), min(int(sec["to"] / WINDOW), count)
        if b <= a:
            continue
        if sec.get("tempo"):
            got = result.tempo[a:b]
            ok = ~np.isnan(got)
            right = np.zeros(b - a, bool)
            low, high = sec.get("tempo_range") or (sec["tempo"], sec["tempo"])
            for t in [sec["tempo"], *sec.get("also_accept", [])]:
                scale = t / sec["tempo"]  # an accepted octave of a range is the range scaled
                if sec.get("tempo_range"):
                    right |= (got >= low * scale * (1 - RANGE_TOLERANCE)) & (got <= high * scale * (1 + RANGE_TOLERANCE))
                else:
                    right |= np.abs(got - t) <= TOLERANCE * t
            tally["tempo"][0] += int((right & ok).sum())
            tally["tempo"][1] += int(ok.sum())
        accept = [sec["meter"]] if sec.get("meter") else sec.get("meter_accept") or []
        if accept:
            got = result.meter[a:b]
            ok = ~np.isnan(got)
            tally["meter"][0] += int((np.isin(got, accept) & ok).sum())
            tally["meter"][1] += int(ok.sum())
        if sec.get("bar") and sec.get("tempo") and result.bar is not None:
            seconds = result.bar[a:b] * 60.0 / result.tempo[a:b]
            ok = ~np.isnan(seconds)
            low, high = sec.get("tempo_range") or (sec["tempo"], sec["tempo"])
            longest, shortest = sec["bar"] * 60.0 / low, sec["bar"] * 60.0 / high
            right = (seconds >= shortest * (1 - TOLERANCE)) & (seconds <= longest * (1 + TOLERANCE))
            tally["bar"][0] += int((right & ok).sum())
            tally["bar"][1] += int(ok.sum())
        if sec.get("rhythmic") is not None:
            got = result.rhythmic[a:b]
            ok = ~np.isnan(got)
            right = got > 2 / 3 if sec["rhythmic"] else got < 1 / 3
            tally["rhythmic"][0] += int((right & ok).sum())
            tally["rhythmic"][1] += int(ok.sum())
    return tally


def share(pair: list[int]) -> str:
    return f"{pair[0] / pair[1]:6.1%}" if pair[1] else "     -"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--methods", default=",".join(METHODS))
    parser.add_argument("--files", default="")
    parser.add_argument("--cache", default=str(Path(tempfile.gettempdir()) / "rhythm-score-cache"))
    parser.add_argument("--plugin", default="", help="a .py file whose METHODS dict adds methods (each takes a Recording)")
    args = parser.parse_args()
    if args.plugin:
        import importlib.util

        spec = importlib.util.spec_from_file_location("rhythm_plugin", args.plugin)
        module = importlib.util.module_from_spec(spec)
        sys.modules["rhythm_plugin"] = module
        spec.loader.exec_module(module)
        METHODS.update(module.METHODS)
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))["recordings"]
    if args.files:
        wanted = set(args.files.split(","))
        truth = [r for r in truth if r["file"] in wanted]
    methods = [m for m in args.methods.split(",") if m]
    totals = {m: {"tempo": [0, 0], "meter": [0, 0], "rhythmic": [0, 0], "bar": [0, 0]} for m in methods}
    print(f"{'file':22} {'method':16} {'tempo':>7} {'meter':>7} {'rhythmic':>9} {'bar':>7}")
    for entry in truth:
        rec = load(entry["file"], cache)
        for m in methods:
            t = score(METHODS[m](rec), entry["sections"], rec.windows.shape[0])
            for key in t:
                totals[m][key][0] += t[key][0]
                totals[m][key][1] += t[key][1]
            print(f"{entry['file']:22} {m:16} {share(t['tempo']):>7} {share(t['meter']):>7} {share(t['rhythmic']):>9} {share(t['bar']):>7}")
    print()
    for m in methods:
        print(f"{'ALL':22} {m:16} {share(totals[m]['tempo']):>7} {share(totals[m]['meter']):>7} {share(totals[m]['rhythmic']):>9} {share(totals[m]['bar']):>7}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
