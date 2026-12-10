"""Prototype step 4: the templates of step 3 on starts that include the notes the 60 ms rise misses (a plug-in for score_rhythm.py).

Each voice keeps its starts of step 2 (the rise of its register, placed on the waveform) and gains the peaks of the spectral flux of
its band (``flux_starts``) that are more than ``flux_starts.NEAR`` from all of them: quick notes (the middle of piano-120's 1 1 1
figure, 167 ms apart) and notes struck again while they ring. An added start's note is the strongest note of the voice's register in
the window after it; its accent is its flux against the voice's median peak; within a trill nothing is added to a voice that reaches the
trill's notes. ``current-flux`` is today's Rhythm Circles (tempo_votes.leading_tempos) on its starts plus the flux peaks of the whole mix,
to see whether the starts help the method in the app too.

An added start never counts as a repeated note (its note is the one sounding, so a spurious start next to a held note would always look
like a repeat): with the repeat bonus Thunderer reads 86%, without it 91%.

Measured 2026-12-08 (templates4-2026-12-08.txt): tempo 93.1% (step 3 90.7%), meter 99.2% (97.7%): piano-120's meter 0% -> 100%, its
1 1 1 figure found. The voting of today's Rhythm Circles gets worse with the added starts (85.2% -> 50.1%): it helps on the clean
pianos (piano-120 meter 85% -> 100%, piano-108 tempo 79% -> 95%) but spurious starts in dense music spoil the votes, so the app's starts
were left alone.

Tried: the band's peaks only where the whole mix peaks too (FC=1): piano-120's meter back to 0%. A higher threshold for the added
starts (FR 0.25, 0.4): piano-120's meter 0%, the rest about the same. Environment overrides: FC, FR (0.1), FN (0).
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flux_starts as fs  # noqa: E402
import templates3 as t3  # noqa: E402
from score_rhythm import WINDOW, MethodResult, Recording, per_window  # noqa: E402

_step2_voices = t3.voice_starts
import os  # noqa: E402
CONFIRM = os.environ.get("FC", "0") == "1"
CONFIRM_NEAR = 0.02
ADD_RELATIVE = float(os.environ.get("FR", 0.1))  # an added start: at least this share of the band's largest flux within 1 s
ADDED_REPEAT = os.environ.get("FN", "0") == "1"  # whether an added start can count as a repeated note


def trill_seconds(rec: Recording) -> np.ndarray:
    """The trills as (first second, last second, lowest note), cached."""
    store = fs.CACHE / f"{rec.name}.trills.npy"
    if store.exists():
        return np.load(store)
    spans = t3.find_trills(rec.left, rec.right, rec.rate, rec.windows.shape[0])
    out = np.array([(a * WINDOW, (b + 1) * WINDOW + 0.05, low) for a, b, low in np.asarray(spans).reshape(-1, 3)]).reshape(-1, 3)
    fs.CACHE.mkdir(exist_ok=True)
    np.save(store, out)
    return out


def voice_starts(rec: Recording) -> dict[str, dict[str, np.ndarray]]:
    voices = _step2_voices(rec)
    fluxes, times = fs.band_fluxes(rec)
    trills = trill_seconds(rec)
    out = {}
    for voice, (a, b) in t3.VOICES.items():
        d = voices[voice]
        peaks, strength = fs.flux_peaks(fluxes[voice], times)
        if CONFIRM:  # keep only the band's peaks that the whole mix also peaks at (within CONFIRM_NEAR)
            whole, _ = fs.flux_peaks(fluxes["all"], times)
            if whole.size and peaks.size:
                k = np.clip(np.searchsorted(whole, peaks), 1, len(whole) - 1)
                gap = np.minimum(np.abs(whole[k - 1] - peaks), np.abs(whole[k] - peaks))
                peaks, strength = peaks[gap <= CONFIRM_NEAR], strength[gap <= CONFIRM_NEAR]
        keep = strength >= ADD_RELATIVE
        peaks, strength = peaks[keep], strength[keep]
        spans = [(s, e) for s, e, low in trills if b > low - 1]
        new, power = fs.added_starts(d["times"], peaks, strength, spans)
        if not new.size:
            out[voice] = d
            continue
        win = np.clip((new / WINDOW).astype(int) + 1, 0, rec.windows.shape[0] - 1)
        note = a + np.argmax(rec.windows[win, a:b], axis=1)
        med = np.median(strength) if strength.size else 1.0
        accent = np.sqrt(np.clip(power / max(med, 1e-9), 0, 4))
        t = np.concatenate([d["times"], new])
        order = np.argsort(t, kind="stable")
        t = t[order]
        notes = np.concatenate([d["note"], note])[order]
        acc = np.concatenate([d["accent"], accent])[order]
        added = np.concatenate([np.zeros(len(d["times"]), bool), np.ones(len(new), bool)])[order]
        repeat = np.zeros(len(t), bool)
        for i in range(len(t)):
            j = np.searchsorted(t, t[i] - t3.REPEAT_SECONDS)
            repeat[i] = notes[i] >= 0 and bool((notes[j:i] == notes[i]).any()) and (ADDED_REPEAT or not added[i])
        out[voice] = {"times": t, "accent": acc, "repeat": repeat, "note": notes}
    return out


t3.voice_starts = voice_starts  # emissions() looks the name up in templates3


RHYTHM_SPAN = 8.0  # seconds either side: the rhythmic level is the median fit of the chosen path over this stretch
RHYTHM_LOW, RHYTHM_HIGH = 0.40, 0.55  # level 0 at or below, 1 at or above: below 1/3 under a fit of 0.45, above 2/3 over 0.50


def rhythmic_level(fit: np.ndarray) -> np.ndarray:
    """The rhythmic level (0-1) at each moment from the path's fit (the score of the chosen hypothesis): its median over RHYTHM_SPAN
    either side, scaled from RHYTHM_LOW to RHYTHM_HIGH. Tuned 2026-12-08 on the rhythmic answers, balancing rhythmic and not rhythmic
    windows: rhythmic 86%, not rhythmic 97% (leaving each file out of the tuning in turn: 87% and 94%)."""
    k = int(round(RHYTHM_SPAN / t3.STEP))
    padded = np.pad(fit, k, mode="edge")
    median = np.median(np.lib.stride_tricks.sliding_window_view(padded, 2 * k + 1), axis=1)
    return np.clip((median - RHYTHM_LOW) / (RHYTHM_HIGH - RHYTHM_LOW), 0, 1)


def method_templates4(rec: Recording) -> MethodResult:
    moments, hyps, score, norm = t3.emissions(rec)
    path = t3.viterbi(score, hyps)
    chosen = np.array([(hyps[p][0], hyps[p][1], hyps[p][3]) for p in path], dtype=float)
    n = rec.windows.shape[0]
    i = np.clip(np.round((np.arange(n) + 1) * WINDOW / t3.STEP).astype(int), 0, len(moments) - 1)
    level = rhythmic_level(score[np.arange(len(path)), path])
    return MethodResult(chosen[i, 0], chosen[i, 1], level[i], chosen[i, 2])


def flux_pooled(rec: Recording) -> np.ndarray:
    fluxes, times = fs.band_fluxes(rec)
    peaks, strength = fs.flux_peaks(fluxes["all"], times)
    spans = [(s, e) for s, e, low in trill_seconds(rec)]
    new, _ = fs.added_starts(rec.starts, peaks, strength, spans)
    return np.unique(np.concatenate([rec.starts, new]))


def method_current_flux(rec: Recording) -> MethodResult:
    from app.services.tempo_votes import DEFAULT_VOTE_LIMIT, leading_tempos

    starts = flux_pooled(rec)
    n = rec.windows.shape[0]
    lead = leading_tempos(starts, 0.04, DEFAULT_VOTE_LIMIT)
    return MethodResult(per_window(starts, lead[:, 0], n), per_window(starts, lead[:, 1], n), np.full(n, np.nan))


METHODS = {"templates4": method_templates4, "current-flux": method_current_flux}
