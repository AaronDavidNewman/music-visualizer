"""Prototype step 2: metrical templates matched on the starts of each voice (bass, middle, top), with swing (a plug-in for score_rhythm.py).

Changes from step 1 (templates1.py):

* **Voices.** The note rises of the 60 ms windows (trills left out) are split into three registers: bass (analysis columns 0-17,
  A1 to D3), middle (18-41) and top (42-83). Each register's rise is peak-picked and placed on the waveform filtered to that register,
  so each voice has its own starts. A start that repeats the note of a start of the same voice within REPEAT_SECONDS counts
  REPEAT_BONUS times more (a pedal bass, repeated quarter notes). Each voice's starts are scored against the same hypothesis and phase,
  and weighted by VOICE_WEIGHTS: the bass most.
* **Swing.** Duple hypotheses come with the "and" at 0.5, 0.58 or 0.63 of the beat; all are meter 2. Swing is the spacing of the
  8ths, not a meter (user, 2026-12-08). Straight (0.5) has 16ths; a swung beat has only its two 8ths, so triplets (a start at a third
  of the beat) still fit only the beat divided in 3.
* **Bar and phase split.** The phase within the beat and which beat is the downbeat are separate, so the bars share the per-beat work.

Empty beats are judged on all voices together (a beat is empty when no voice starts near it).

Step 3 (templates3.py) adds **repetition at the bar**: music repeats its figures bar by bar (the user's "repeating pitches" cue).
The note rises of the windows (84 notes, trills left out) are compared with themselves a lag later: the cosine of the two
patterns, summed over the moment's neighbourhood. A hypothesis whose bar (bar x beat) and two bars are lags where the pattern
recurs more than at the lags just around them gains REPEAT_GAIN x that contrast. Short lags (a beat) are not used: they show
the figure's own shape (invention's D E F D E repeats at 3 sixteenths) more than its grouping. A lag of two bars is also a
fine measure of the tempo: 3% off at 105 bpm in 4/4 moves it by 2 windows.

The contrast is averaged over 1, 2, 3 and 4 bars (as far as REPEAT_MAX), so a hypothesis whose bar is a phrase of two real bars
(sonata's 77 bpm in 4 = two bars of 116 in 3) does not win on the phrase alone: its own bar lag must recur too. A change of bar costs
BAR_COST = 6 (1 in step 2): a grouping, once heard, is kept until contradicted.

Tried and dropped (2026-12-08):
* exact matches of 3-note shapes in each voice's starts: almost none (missed starts, wrong notes);
* single-pitch repetition: shows the figure's inside (invention: D E F D E at 3 sixteenths), not its grouping;
* the bar + two bars only (RM=pair): sonata reads 77 bpm in 4 at gain 3 (77.1%);
* the contrast minus its mean over the bars of one tempo (RM=bars): no fine-tempo help, fotr 0%.

Environment overrides for sweeps: RG (gain, 1.5), RM (comb | pair | bars), BC (bar cost, 6).
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from score_rhythm import WINDOW, MethodResult, Recording  # noqa: E402
from app.services.note_onsets import _refine, band_notes, note_rises, pick_onsets  # noqa: E402
from app.services.trills import find_trills  # noqa: E402

import os
REPEAT_GAIN = float(os.environ.get("RG", 1.5))
REPEAT_MODE = os.environ.get("RM", "comb")  # pair: bar + 2 bars; comb: mean over 1-4 bars; bars: pair minus its mean over the bars of one tempo
REPEAT_MAX = 8.5  # seconds: the longest lag compared
REPEAT_NEAR = 0.06  # the lags "just around" a bar lag: +-6% (at least 2 windows)

VOICES = {"bass": (0, 18), "middle": (18, 42), "top": (42, 84)}
VOICE_WEIGHTS = {"bass": 1.5, "middle": 1.0, "top": 0.75}
REPEAT_SECONDS = 2.5
REPEAT_BONUS = 1.5
KEYS = ("times", "accent", "repeat", "note")
MERGE = 0.03  # seconds: starts of different voices this close are one start when judging empty beats

TEMPOS = 60 * 2 ** np.arange(0, np.log2(3) + 1e-9, 0.015)
FEELS = [(2, 0.5), (2, 0.58), (2, 0.63), (3, None)]  # (meter, swing); 0.67 (triplet swing) cannot be told from a beat divided in 3 by start times
BARS = (2, 3, 4)
STEP = 0.5
HALF = 3.0
BEAT, SUB, SUBSUB = 2.0, 1.0, 0.25
OFF = -1.0
EMPTY = 1.0
DOWN_BONUS = 1.0
PHASES_PER_SUBSUB = 4
TOL = 0.035
PRIOR_CENTER, PRIOR = 110.0, 0.3
TRIPLE_COST = 0.15
SWUNG_COST = 0.05  # per moment: straight 8ths are the default
TRIPLET_FIGURE = 2.0  # per beat holding the triplet figure, in units of the mean weight of a start: + for triple, - for swung
TEMPO_COST, SWITCH_COST = 10.0, 0.5
METER_COST, SWING_COST = 3.0, 1.0
BAR_COST = float(os.environ.get("BC", 6.0))  # a grouping, once heard, is kept (user); 1 in step 2


def slot_table(meter: int, swing: float | None) -> tuple[np.ndarray, np.ndarray]:
    """The slots of one beat: their place as a fraction of the beat, and their level values."""
    if meter == 2 and swing == 0.5:
        return np.array([0, 0.25, 0.5, 0.75]), np.array([BEAT, SUBSUB, SUB, SUBSUB])
    if meter == 2:  # swung: two notes a beat, long then short; no 16ths (a start at a third of the beat is off the grid)
        return np.array([0, swing]), np.array([BEAT, SUB])
    return np.arange(6) / 6, np.array([BEAT, SUBSUB, SUB, SUBSUB, SUB, SUBSUB])


def voice_starts(rec: Recording) -> dict[str, dict[str, np.ndarray]]:
    """The starts of each voice: times, accents (softened, 1 = the voice's median) and whether each repeats a recent note."""
    store = Path(__file__).resolve().parent / ".voice-cache" / f"{rec.name}.v3.npz"
    if store.exists():
        data = np.load(store)
        return {v: {k: data[f"{v}_{k}"] for k in KEYS} for v in VOICES}
    spans = find_trills(rec.left, rec.right, rec.rate, rec.windows.shape[0])
    rises = note_rises(rec.windows, spans)
    out: dict[str, dict[str, np.ndarray]] = {}
    for voice, (a, b) in VOICES.items():
        part = np.zeros_like(rises)
        part[:, a:b] = rises[:, a:b]
        total = part.sum(axis=1)
        picked = pick_onsets(total)
        if not picked.size:
            out[voice] = {"times": np.zeros(0), "accent": np.zeros(0), "repeat": np.zeros(0, bool), "note": np.zeros(0, int)}
            continue
        picks = np.clip(np.rint(picked / WINDOW - 0.5).astype(int), 0, len(total) - 1)
        times, owners = _refine(picked, rec.left, rec.right, rec.rate, band_notes(part[picks]))
        accent = np.zeros(len(times))
        note = np.full(len(times), -1)
        for pick, owner in enumerate(owners):
            if total[picks[pick]] > accent[owner]:
                accent[owner] = total[picks[pick]]
                note[owner] = int(np.argmax(part[picks[pick]]))
        repeat = np.zeros(len(times), bool)
        for i in range(len(times)):
            j = np.searchsorted(times, times[i] - REPEAT_SECONDS)
            repeat[i] = bool((note[j:i] == note[i]).any())
        med = np.median(accent[accent > 0]) if (accent > 0).any() else 1.0
        out[voice] = {"times": times, "accent": np.sqrt(np.clip(accent / med, 0, 4)), "repeat": repeat, "note": note}
    store.parent.mkdir(exist_ok=True)
    np.savez(store, **{f"{v}_{k}": out[v][k] for v in VOICES for k in KEYS})
    return out


def rises_of(rec: Recording) -> np.ndarray:
    store = Path(__file__).resolve().parent / ".voice-cache" / f"{rec.name}.rises.npy"
    if store.exists():
        return np.load(store)
    r = note_rises(rec.windows, find_trills(rec.left, rec.right, rec.rate, rec.windows.shape[0]))
    store.parent.mkdir(exist_ok=True)
    np.save(store, r)
    return r


def repetition(rec: Recording, moments: np.ndarray):
    """A function (lag in seconds) -> the contrast of the pattern's recurrence at that lag, at each moment (the cosine at the lag
    minus the mean cosine at the lags REPEAT_NEAR around it). The pair of windows (t, t + lag) counts for the moment at its middle."""
    f = np.sqrt(np.clip(rises_of(rec), 0, None))
    n = len(f)
    size = np.linalg.norm(f, axis=1)
    top = int(REPEAT_MAX * (1 + 2 * REPEAT_NEAR) / WINDOW) + 3
    centres = (np.arange(n) + 1) * WINDOW
    tri = np.clip(1 - np.abs(moments[:, None] - centres[None, :]) / HALF, 0, None)  # (moments, windows)
    cos = np.zeros((len(moments), top + 1))
    for lag in range(1, top + 1):
        if lag >= n:
            break
        dot = (f[:-lag] * f[lag:]).sum(axis=1)
        nn = size[:-lag] * size[lag:]
        shift = lag // 2  # the pair counts at its middle
        d = np.zeros(n)
        q = np.zeros(n)
        d[shift:shift + n - lag] = dot
        q[shift:shift + n - lag] = nn
        cos[:, lag] = (tri @ d) / np.maximum(tri @ q, 1e-9)

    def at(seconds: float) -> np.ndarray:
        x = seconds / WINDOW
        if x + 2 > top:
            return np.zeros(len(moments))
        lo = int(x)
        frac = x - lo
        here = cos[:, lo] * (1 - frac) + cos[:, lo + 1] * frac
        span = max(2.0, REPEAT_NEAR * x)
        around = []
        for y in (x - span, x + span):
            if y < 1 or y + 1 > top:
                continue
            k = int(y)
            around.append(cos[:, k] * (1 - (y - k)) + cos[:, k + 1] * (y - k))
        return here - np.mean(around, axis=0) if around else np.zeros(len(moments))

    return at


def emissions(rec: Recording):
    voices = voice_starts(rec)
    end = rec.windows.shape[0] * WINDOW
    moments = np.arange(0, end + 1e-9, STEP)
    tri = lambda t: np.clip(1 - np.abs(moments[:, None] - t[None, :]) / HALF, 0, None)  # noqa: E731
    parts = []
    for voice, data in voices.items():
        weight = VOICE_WEIGHTS[voice] * data["accent"] * np.where(data["repeat"], REPEAT_BONUS, 1.0)
        w = tri(data["times"])
        parts.append((data["times"], w * weight[None, :], w, weight))
    norm = sum(p[1].sum(axis=1) for p in parts)
    count = sum(p[2].sum(axis=1) for p in parts)
    mean_weight = np.where(count > 0, norm / np.maximum(count, 1e-9), 1.0)
    pooled = np.unique(np.concatenate([p[0] for p in parts]))
    if pooled.size:
        keep = np.concatenate([[True], np.diff(pooled) > MERGE])
        pooled = pooled[keep]
    again = repetition(rec, moments)
    if REPEAT_MODE == "comb":
        def g(t, b):
            ks = [k for k in (1, 2, 3, 4) if k * b * 60.0 / t <= REPEAT_MAX]
            return np.mean([again(k * b * 60.0 / t) for k in ks], axis=0) * 2 if ks else np.zeros(len(moments))
        grouping = {(t, b): REPEAT_GAIN * g(t, b) for t in TEMPOS for b in BARS}
    else:
        grouping = {(t, b): REPEAT_GAIN * (again(b * 60.0 / t) + again(2 * b * 60.0 / t)) for t in TEMPOS for b in BARS}
        if REPEAT_MODE == "bars":
            for t in TEMPOS:
                mean = np.mean([grouping[(t, b)] for b in BARS], axis=0)
                for b in BARS:
                    grouping[(t, b)] = grouping[(t, b)] - mean
    hyps = [(t, m, s, b) for t in TEMPOS for (m, s) in FEELS for b in BARS]
    index = {h: i for i, h in enumerate(hyps)}
    score = np.full((len(moments), len(hyps)), -np.inf)
    for tempo in TEMPOS:
        beat = 60.0 / tempo
        for meter, swing in FEELS:
            fractions, levels = slot_table(meter, swing)
            gaps = np.diff(np.append(fractions, 1.0)).min() * beat
            tol = min(TOL, 0.4 * gaps)
            # what a randomly placed start earns on this grid: each slot covers 2 tol of the beat, the rest is off the grid;
            # subtracting it makes random starts score about 0 on every grid, so a denser grid gains nothing from spread starts
            cover = 2 * tol / beat
            chance = cover * levels.sum() + (1 - cover * len(levels)) * OFF
            phases = np.arange(2 * meter * PHASES_PER_SUBSUB) / (2 * meter * PHASES_PER_SUBSUB)  # in beats, within one beat
            gain = np.zeros((len(moments), len(phases)))
            downs = {(b, o): np.zeros((len(moments), len(phases))) for b in BARS for o in range(b)}
            for times, wa, w, weight in parts:
                if not times.size:
                    continue
                pos = times[:, None] / beat - phases[None, :]  # (starts, phases) in beats
                bi = np.floor(pos)
                f = pos - bi
                d = np.abs(f[:, :, None] - np.append(fractions, 1.0)[None, None, :])
                j = np.argmin(d, axis=2)
                dist = np.take_along_axis(d, j[:, :, None], axis=2)[:, :, 0] * beat
                on = dist <= tol
                slot = j % len(fractions)
                beat_index = (bi + (j == len(fractions))).astype(int)
                val = np.where(on, levels[slot], OFF) - chance
                gain += wa @ val
                first = on & (slot == 0)
                contrast = w * (weight[None, :] - mean_weight[:, None])
                for b in BARS:
                    for o in range(b):
                        downs[(b, o)] += contrast @ (first & ((beat_index - o) % b == 0)).astype(float)
            # empty beats, on all voices together
            nb = int(end / beat) + 2
            beat_times = (np.arange(nb)[:, None] + phases[None, :]) * beat
            if pooled.size:
                idx = np.searchsorted(pooled, beat_times)
                lo = np.abs(beat_times - pooled[np.clip(idx - 1, 0, len(pooled) - 1)])
                hi = np.abs(pooled[np.clip(idx, 0, len(pooled) - 1)] - beat_times)
                empty = (np.minimum(lo, hi) > tol).astype(float)
            else:
                empty = np.ones_like(beat_times)
            wb = np.clip(1 - np.abs(moments[:, None] - beat_times[:, 0][None, :]) / HALF, 0, None)
            base = gain - (wb @ empty) * mean_weight[:, None] * EMPTY
            if (meter == 3 or (swing is not None and swing > 0.5)) and pooled.size:
                # the triplet figure (1 1 1): a beat with starts near both a third and two thirds of it (any voice) is explained only
                # by the beat divided in 3; it counts for triple and against a swung duple beat (long-short is a triplet missing its middle)
                tol3 = min(TOL, 0.4 * beat / 6)
                near = []
                for third in (1 / 3, 2 / 3):
                    at = beat_times + third * beat
                    idx = np.searchsorted(pooled, at)
                    lo = np.abs(at - pooled[np.clip(idx - 1, 0, len(pooled) - 1)])
                    hi = np.abs(pooled[np.clip(idx, 0, len(pooled) - 1)] - at)
                    near.append(np.minimum(lo, hi) <= tol3)
                figure = (wb @ (near[0] & near[1]).astype(float)) * mean_weight[:, None] * TRIPLET_FIGURE
                base = base + figure if meter == 3 else base - figure
            prior = PRIOR * np.log2(tempo / PRIOR_CENTER) ** 2 + TRIPLE_COST * (meter == 3) + SWUNG_COST * (swing is not None and swing > 0.5)
            for b in BARS:
                best = np.max([base + DOWN_BONUS * downs[(b, o)] for o in range(b)], axis=0).max(axis=1)
                score[:, index[(tempo, meter, swing, b)]] = best / np.maximum(norm, 1e-9) - prior + grouping[(tempo, b)]
    score[norm < 1e-9] = 0.0
    return moments, hyps, score, norm


def viterbi(score: np.ndarray, hyps) -> np.ndarray:
    t = np.log2(np.array([h[0] for h in hyps]))
    m = np.array([h[1] for h in hyps])
    s = np.array([-1.0 if h[2] is None else h[2] for h in hyps])
    b = np.array([h[3] for h in hyps])
    jump = np.abs(t[:, None] - t[None, :])
    cost = (TEMPO_COST * jump + SWITCH_COST * (jump > 0.016) + METER_COST * (m[:, None] != m[None, :])
            + SWING_COST * ((s[:, None] != s[None, :]) & (m[:, None] == m[None, :])) + BAR_COST * (b[:, None] != b[None, :]))
    n, k = score.shape
    best = score[0].copy()
    back = np.zeros((n, k), dtype=np.int32)
    for i in range(1, n):
        cand = best[:, None] - cost
        back[i] = np.argmax(cand, axis=0)
        best = cand[back[i], np.arange(k)] + score[i]
    path = np.zeros(n, dtype=np.int32)
    path[-1] = int(np.argmax(best))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def method_templates3(rec: Recording) -> MethodResult:
    moments, hyps, score, norm = emissions(rec)
    path = viterbi(score, hyps)
    chosen = np.array([(hyps[p][0], hyps[p][1], hyps[p][3]) for p in path], dtype=float)
    n = rec.windows.shape[0]
    i = np.clip(np.round((np.arange(n) + 1) * WINDOW / STEP).astype(int), 0, len(moments) - 1)
    fit = score[np.arange(len(path)), path]
    rhythmic = np.clip((fit - 0.6) / 0.8, 0, 1)  # placeholder scale, to tune
    return MethodResult(chosen[i, 0], chosen[i, 1], rhythmic[i], chosen[i, 2])


METHODS = {"templates3": method_templates3}
