"""Spec 054 evaluation: the three measures as planned, and the success criteria."""
import sys, time
from pathlib import Path
import numpy as np
from scipy.signal import stft
from scipy.ndimage import median_filter, minimum_filter1d
sys.path.insert(0, "d:/github/music-visualizer/backend")
from app.services.buffer_interval import buffer_step
from app.services.note_analysis import analyze_channels, read_wav
from app.services.noise_floor import floor_analysis
from app.services.note_onsets import onset_starts
from app.services.tempo_votes import leading_tempos, average_tempos
ROOT = Path("d:/github/music-visualizer/backend")
STEP = 0.06

TL, PL, RL = (0.25, 0.60), (0.06, 0.105), (0.35, 0.65)


def weighted(a, n):
    """sum over the last n windows with linearly falling weights (newest 1)"""
    w = np.arange(n, 0, -1, dtype=float) / n
    out = np.zeros(len(a))
    for k in range(n):
        out[k:] += w[k] * a[:len(a) - k]
    return out


def held_energy(S, rel=0.1, run_min=5, rise=None):
    S = S[:, :84]; W = S.shape[0]
    l = np.pad(S, ((0, 0), (1, 0)))[:, :-1]; r = np.pad(S, ((0, 0), (0, 1)))[:, 1:]
    peak = (S > l) & (S >= r) & (S > rel * (S.max(axis=1, keepdims=True) + 1e-12))
    run = np.zeros(S.shape, np.int32)
    for w in range(W):
        run[w] = np.where(peak[w], (run[w - 1] + 1) if w else 1, 0)
    fin = run.copy()
    for w in range(W - 2, -1, -1):
        fin[w] = np.where(peak[w] & peak[w + 1], fin[w + 1], fin[w])
    ok = fin >= run_min
    if rise is not None:
        before = np.pad(S, ((2, 0), (0, 0)))[:-2]
        good_start = peak & (run == 1) & (S >= rise * before)
        verdict = np.zeros(S.shape, bool)
        for w in range(W):
            verdict[w] = np.where(run[w] == 1, good_start[w], verdict[w - 1] if w else False) & peak[w]
        ok &= verdict
    e = S ** 2
    return (e * ok).sum(axis=1), e.sum(axis=1)


def burst_energy(x, rate, W, k=1.5, floor_s=1.5):
    nper = int(round(2048 * rate / 44100)); hop = nper // 4
    f, t, Z = stft(x, fs=rate, nperseg=nper, noverlap=nper - hop, boundary=None, padded=False)
    band = (f >= 40) & (f < 16000); P = np.abs(Z[band]) ** 2
    H = median_filter(P, size=(1, 17)); Pp = median_filter(P, size=(17, 1))
    with np.errstate(invalid="ignore", divide="ignore"):
        mp = np.nan_to_num(Pp ** 2 / (H ** 2 + Pp ** 2))
    pe = (P * mp).sum(axis=0); tot = P.sum(axis=0)
    fr = rate / hop
    burst = np.maximum(0, pe - k * minimum_filter1d(pe, size=int(floor_s * fr)))
    centers = (np.arange(len(t)) * hop + nper / 2) / rate
    idx = np.minimum((centers / STEP).astype(int), W - 1)
    return np.bincount(idx, burst, W), np.bincount(idx, tot, W)


def grid_fit(starts, W, T):
    out = np.zeros(W)
    if len(starts) < 4:
        return out
    mt = leading_tempos(starts, 0.04, 40); avg = average_tempos(mt[:, 0])
    for k in range(W):
        t = (k + 1) * STEP
        i = np.searchsorted(starts, t, side="right") - 1
        if i < 3:
            continue
        m = (starts <= t) & (starts > t - T)
        s = starts[m]
        if len(s) < 4:
            continue
        q = 60.0 / avg[i] / mt[i, 1]
        w = 1 - (t - s) / T
        r2 = abs(np.sum(w * np.exp(2j * np.pi * s / q))) ** 2 / np.sum(w) ** 2
        neff = np.sum(w) ** 2 / np.sum(w ** 2)
        out[k] = np.sqrt(max(0.0, (neff * r2 - 1) / (neff - 1)))  # bias-corrected: random starts give about 0
    return out


def ramp(v, lo, hi):
    return np.clip((v - lo) / (hi - lo), 0, 1)


def measures(path, seconds=None, repeat=None, T=4.0, rise=None):
    rate, left, right = read_wav(path)
    if repeat:
        left = np.tile(left, repeat); right = np.tile(right, repeat)
    if seconds:
        left = left[:int(seconds * rate)]; right = right[:int(seconds * rate)]
    S = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    W = S.shape[0]; n = int(round(T / STEP))
    he, te = held_energy(S, rise=rise)
    full = float(np.iinfo(left.dtype).max) if left.dtype.kind == "i" else 1.0
    x = (left.astype(np.float64) + right.astype(np.float64)) / 2 / full
    be, bt = burst_energy(x, rate, W)
    starts = onset_starts(S, left, right, rate)
    g = grid_fit(starts, W, T)
    tonal_raw = weighted(he, n) / (weighted(te, n) + 1e-30)
    perc_raw = weighted(be, n) / (weighted(bt, n) + 1e-30)
    lv = 10 * np.log10(bt + 1e-30); snd = lv > np.percentile(lv, 95) - 40
    return tonal_raw, perc_raw, g, snd


CASES = [
    ("SC-001 female tonal low", "audio/female-voice.wav", {}, "T", "low", 0.9, 0),
    ("SC-002 fotr60 tonal high", "audio/fotr-intro1-echo.wav", {"seconds": 60}, "T", "high", 0.75, 0),
    ("SC-002 fotr60 rhythm low", "audio/fotr-intro1-echo.wav", {"seconds": 60}, "R", "low", 0.9, 0),
    ("SC-003 turnyourlove perc high", "audio/turnyourlove.wav", {}, "P", "high", 0.8, 0),
    ("SC-003 WMTS perc high", "audio/WMTS.wav", {}, "P", "high", 0.8, 0),
    ("SC-003 Thunderer perc high", "audio/Thunderer.wav", {}, "P", "high", 0.8, 0),
    ("SC-004 cymbal x3 perc high", "samples/percussion/cymbalcrash.wav", {"repeat": 3}, "P", "high", 0.8, 0),
    ("SC-004 cymbal x3 tonal low", "samples/percussion/cymbalcrash.wav", {"repeat": 3}, "T", "low", 0.8, 0),
    ("SC-004 snare-roll x3 perc high", "samples/percussion/snare-roll.wav", {"repeat": 3}, "P", "high", 0.8, 0),
    ("SC-004 snare-roll x3 tonal low", "samples/percussion/snare-roll.wav", {"repeat": 3}, "T", "low", 0.8, 0),
    ("SC-005 sonata tonal high", "audio/sonata.wav", {}, "T", "high", 0.75, 0),
    ("SC-005 sonata perc low", "audio/sonata.wav", {}, "P", "low", 0.9, 0),
    ("SC-006 piano108 rhythm high", "audio/piano-108bpm.wav", {}, "R", "high", 0.8, 5),
    ("SC-006 piano120 rhythm high", "audio/piano-120bpm.wav", {}, "R", "high", 0.8, 5),
    ("SC-007 white low (T)", "samples/noise/white-noise.wav", {"repeat": 5}, "T", "low", 0.9, 0),
    ("SC-007 white low (P)", "samples/noise/white-noise.wav", {"repeat": 5}, "P", "low", 0.9, 0),
    ("SC-007 white low (R)", "samples/noise/white-noise.wav", {"repeat": 5}, "R", "low", 0.9, 0),
    ("info female perc high", "audio/female-voice.wav", {}, "P", "high", 0.0, 0),
    ("info female rhythm low", "audio/female-voice.wav", {}, "R", "low", 0.0, 0),
]


def main(rise=None):
    cache = {}
    for label, f, kw, which, side, need, skip in CASES:
        key = (f, tuple(sorted(kw.items())))
        if key not in cache:
            t0 = time.time(); cache[key] = measures(ROOT / f, rise=rise, **kw) + (time.time() - t0,)
        Tr, Pr, Rr, snd, secs = cache[key]
        v = {"T": ramp(Tr, *TL), "P": ramp(Pr, *PL), "R": ramp(Rr, *RL)}[which]
        m = snd.copy(); m[:int(skip / STEP)] = False
        share = np.mean(v[m] < 1 / 3) if side == "low" else np.mean(v[m] > 2 / 3)
        raw = {"T": Tr, "P": Pr, "R": Rr}[which][m]
        pct = " ".join(f"{p:.3f}" for p in np.percentile(raw, [10, 20, 50, 80, 90]))
        print(f"{label:32s} {share * 100:5.1f}% (need {need * 100:.0f}%) {'PASS' if share >= need else 'FAIL'}  raw p10/20/50/80/90 {pct}", flush=True)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else None)
