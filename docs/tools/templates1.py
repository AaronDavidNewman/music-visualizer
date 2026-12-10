"""Prototype step 1: metrical-template matching on the combined starts, with a best path over time (a plug-in for score_rhythm.py).

Hypotheses: tempo (60-180 bpm, ~1% steps) x meter (beat divided in 2 or 3) x bar (2, 3, 4 beats). Each bar is a grid of slots:
the beat divided in ``meter``, each part halved again. A start near a slot earns that slot's level value (downbeat, beat,
subdivision, sub-subdivision); a start near no slot costs OFF; a beat with no start near it costs EMPTY. Starts are weighted by
their loudness (the rise of their window) and by a triangle centred on the moment scored. The phase is the best of SLOT_PHASES
per sub-subdivision. A Viterbi path through all moments chooses one hypothesis per moment, with costs for changing.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "d:/github/music-visualizer/backend")
from score_rhythm import WINDOW, MethodResult, Recording  # noqa: E402
from app.services.note_onsets import onset_rises  # noqa: E402

TEMPOS = 60 * 2 ** np.arange(0, np.log2(3) + 1e-9, 0.015)
METERS = (2, 3)
BARS = (2, 3, 4)
STEP = 0.5  # seconds between scored moments
HALF = 3.0  # seconds: half the width of the triangle of starts scored at a moment
VALUES = {"beat": 2.0, "sub": 1.0, "subsub": 0.25}
DOWN_BONUS = 1.0  # a start on a downbeat earns this times how much louder it is than the mean start nearby (accent - mean)
TRIPLE_COST = 0.15  # per moment: the beat divided in 3 must win by this much (duple division is the default a listener assumes)
OFF = -1.0
EMPTY = 1.0  # cost of a beat with no start, in units of the mean weight of a start
SLOT_PHASES = 4
TOL = 0.035  # seconds: a start this near a slot is on it (at most 0.4 of the sub-subdivision)
PRIOR_CENTER, PRIOR = 110.0, 0.3  # cost PRIOR * log2(T / center)^2 per moment
TEMPO_COST = 10.0  # per octave of tempo change between moments (4 let the tempo slide 1% at a time)
SWITCH_COST = 0.5  # any change of tempo bin by more than one step
METER_COST, BAR_COST = 3.0, 1.0


def accents(rec: Recording) -> np.ndarray:
    rises = onset_rises(rec.windows)
    k = np.clip(np.round(rec.starts / WINDOW).astype(int), 0, len(rises) - 1)
    near = np.maximum.reduce([rises[np.clip(k + d, 0, len(rises) - 1)] for d in (-1, 0, 1)])
    near = near / (np.median(near[near > 0]) if (near > 0).any() else 1.0)
    return np.sqrt(np.clip(near, 0, 4))  # soften: a loud start counts up to twice a typical one


def emissions(rec: Recording):
    starts, acc = rec.starts, accents(rec)
    end = rec.windows.shape[0] * WINDOW
    moments = np.arange(0, end + 1e-9, STEP)
    w = np.clip(1 - np.abs(moments[:, None] - starts[None, :]) / HALF, 0, None)  # (moments, starts)
    wa = w * acc[None, :]
    norm = wa.sum(axis=1)  # the weight of the starts at each moment
    mean_acc = np.where(w.sum(1) > 0, norm / np.maximum(w.sum(1), 1e-9), 1.0)
    hyps = [(t, m, b) for t in TEMPOS for m in METERS for b in BARS]
    score = np.full((len(moments), len(hyps)), -np.inf)
    for h, (tempo, meter, bar) in enumerate(hyps):
        beat = 60.0 / tempo
        per_beat = meter * 2
        dt = beat / per_beat
        slots = bar * per_beat
        tol = min(TOL, 0.4 * dt)
        level = np.full(slots, VALUES["subsub"])
        level[::2] = VALUES["sub"]
        level[::per_beat] = VALUES["beat"]
        phases = np.arange(slots * SLOT_PHASES) / SLOT_PHASES  # in slots
        pos = starts[:, None] / dt - phases[None, :]  # (starts, phases)
        k = np.round(pos)
        dist = np.abs(pos - k) * dt
        on = dist <= tol
        val = np.where(on, level[(k.astype(int)) % slots], OFF)  # (starts, phases)
        gain = wa @ val  # (moments, phases)
        down = (on & ((k.astype(int)) % slots == 0)).astype(float)  # (starts, phases): on a downbeat
        contrast = w * (acc[None, :] - mean_acc[:, None])  # (moments, starts): louder than the mean nearby
        gain = gain + DOWN_BONUS * (contrast @ down)
        # empty beats: for every beat (in each phase) whether a start is within tol
        nb = int(end / beat) + 2
        beat_times = (np.arange(nb)[:, None] * per_beat + (phases % per_beat)[None, :]) * dt  # (beats, phases): within one beat
        idx = np.searchsorted(starts, beat_times)
        lo = np.abs(beat_times - starts[np.clip(idx - 1, 0, len(starts) - 1)])
        hi = np.abs(starts[np.clip(idx, 0, len(starts) - 1)] - beat_times)
        empty = (np.minimum(lo, hi) > tol).astype(float)
        wb = np.clip(1 - np.abs(moments[:, None] - beat_times[:, 0][None, :]) / HALF, 0, None)  # beats of phase 0 (shift < 1 beat)
        lost = (wb @ empty) * mean_acc[:, None] * EMPTY
        best = (gain - lost).max(axis=1)
        score[:, h] = best / np.maximum(norm, 1e-9) - PRIOR * np.log2(tempo / PRIOR_CENTER) ** 2 - TRIPLE_COST * (meter == 3)
    score[norm < 1e-9] = 0.0  # no starts: no evidence
    return moments, hyps, score, norm


def viterbi(score: np.ndarray, hyps) -> np.ndarray:
    t = np.log2(np.array([h[0] for h in hyps]))
    m = np.array([h[1] for h in hyps])
    b = np.array([h[2] for h in hyps])
    jump = np.abs(t[:, None] - t[None, :])
    cost = TEMPO_COST * jump + SWITCH_COST * (jump > 0.016) + METER_COST * (m[:, None] != m[None, :]) + BAR_COST * (b[:, None] != b[None, :])
    n, s = score.shape
    best = score[0].copy()
    back = np.zeros((n, s), dtype=np.int32)
    for i in range(1, n):
        cand = best[:, None] - cost  # (from, to)
        back[i] = np.argmax(cand, axis=0)
        best = cand[back[i], np.arange(s)] + score[i]
    path = np.zeros(n, dtype=np.int32)
    path[-1] = int(np.argmax(best))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def method_templates(rec: Recording) -> MethodResult:
    moments, hyps, score, norm = emissions(rec)
    path = viterbi(score, hyps)
    chosen = np.array([hyps[p] for p in path], dtype=float)
    n = rec.windows.shape[0]
    at = (np.arange(n) + 1) * WINDOW
    i = np.clip(np.round(at / STEP).astype(int), 0, len(moments) - 1)
    fit = score[np.arange(len(path)), path]
    rhythmic = np.clip((fit - 0.6) / 0.8, 0, 1)  # placeholder scale, to tune
    return MethodResult(chosen[i, 0], chosen[i, 1], rhythmic[i])


METHODS = {"templates1": method_templates}
