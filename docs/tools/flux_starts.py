"""Starts the 60 ms rise misses: peaks of the spectral flux of the waveform at a fine step (prototype, step 4 of the templates).

The starts of Rhythm Circles (``note_onsets``) are peaks of the rise of the 60 ms windows: a start must be the largest rise within 2
windows either side, and two starts closer than 120 ms are one, so notes 167 ms apart (8ths at 120 in a beat divided in 3) lose their
middle note, and a note struck again while it rings rises little. The flux is measured on the waveform itself:

* frames of FRAME samples every HOP (2048 and 256 at 44.1 kHz: 46 ms frames every 5.8 ms), Hann window;
* the magnitude of each frequency, log-compressed (log(1 + GAMMA x magnitude / the file's largest magnitude));
* the flux of a frame: the sum, over the frequencies of a band, of how much each rose since the frame before (never below 0);
* a peak: the largest within PEAK_REACH either side, above LOCAL_FACTOR x the median within LOCAL_REACH either side, and at least
  RELATIVE of the largest within LOCAL_REACH.

``added_starts`` keeps the peaks that are more than NEAR from every start already found, each moved by the median offset between the
peaks and the starts they match (so the added starts follow the timing of the others), and not inside a trill.
"""

from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

FRAME, HOP = 2048, 256
GAMMA = 1000.0
PEAK_REACH = 0.05  # seconds
LOCAL_REACH = 1.0  # seconds
LOCAL_FACTOR = 1.5
RELATIVE = 0.1
NEAR = 0.05  # seconds: a peak this close to a start already found is that start
CACHE = Path(__file__).resolve().parent / ".voice-cache"


BANDS = {"all": (30.0, 8000.0), "bass": (52.0, 155.0), "middle": (155.0, 605.0), "top": (605.0, 8000.0)}  # the voices' columns 0-17, 18-41, 42-83


def band_fluxes(rec) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """The flux of each band of BANDS per frame, and the frame times (computed in chunks, cached)."""
    store = CACHE / f"{rec.name}.flux.npz"
    if store.exists():
        data = np.load(store)
        return {b: data[b] for b in BANDS}, data["times"]
    x = (rec.left.astype(np.float64) + rec.right.astype(np.float64)) / 2
    frames = sliding_window_view(x, FRAME)[::HOP]
    window = np.hanning(FRAME)
    freqs = np.fft.rfftfreq(FRAME, 1.0 / rec.rate)
    keeps = {b: (freqs >= lo) & (freqs < hi) for b, (lo, hi) in BANDS.items()}
    chunk = 4096
    top = 0.0
    for a in range(0, len(frames), chunk):  # the file's largest magnitude first
        top = max(top, float(np.abs(np.fft.rfft(frames[a:a + chunk] * window, axis=1)).max()))
    out = {b: np.zeros(len(frames) - 1) for b in BANDS}
    prev = None
    for a in range(0, len(frames), chunk):
        mags = np.log1p(GAMMA * np.abs(np.fft.rfft(frames[a:a + chunk] * window, axis=1)) / max(top, 1e-12))
        joined = mags if prev is None else np.vstack([prev, mags])
        rise = np.maximum(np.diff(joined, axis=0), 0)
        at = a - 1 if prev is not None else 0
        for b, keep in keeps.items():
            out[b][at:at + len(rise)] = rise[:, keep].sum(axis=1)
        prev = mags[-1:]
    times = (np.arange(1, len(frames)) * HOP + FRAME / 2) / rec.rate
    CACHE.mkdir(exist_ok=True)
    np.savez(store, times=times, **out)
    return out, times


def flux_peaks(flux: np.ndarray, times: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The peak times and their flux, divided by the largest flux within LOCAL_REACH (0-1)."""
    step = times[1] - times[0] if len(times) > 1 else 1.0
    r = max(int(round(PEAK_REACH / step)), 1)
    big = max(int(round(LOCAL_REACH / step)), 1)
    near_max = sliding_window_view(np.pad(flux, r), 2 * r + 1).max(axis=1)
    padded = np.pad(flux, big, mode="edge")
    local = sliding_window_view(padded, 2 * big + 1)
    local_max = local.max(axis=1)
    local_med = np.median(local[:, ::4], axis=1)  # every 4th frame: the median of a 2 s stretch
    pk = np.flatnonzero((flux > 0) & (flux >= near_max) & (flux > LOCAL_FACTOR * local_med) & (flux >= RELATIVE * local_max))
    return times[pk], flux[pk] / np.maximum(local_max[pk], 1e-12)


def added_starts(found: np.ndarray, peaks: np.ndarray, strength: np.ndarray, trills: list[tuple[float, float]] = ()) -> tuple[np.ndarray, np.ndarray]:
    """The peaks more than NEAR from every start of ``found``, moved by the median offset of the matched ones, outside the trills."""
    if not peaks.size:
        return np.zeros(0), np.zeros(0)
    if found.size:
        idx = np.clip(np.searchsorted(found, peaks), 1, len(found)) - 1
        nxt = np.clip(idx + 1, 0, len(found) - 1)
        d_lo, d_hi = found[idx] - peaks, found[nxt] - peaks
        d = np.where(np.abs(d_lo) <= np.abs(d_hi), d_lo, d_hi)
        matched = np.abs(d) <= NEAR
        offset = float(np.median(d[matched])) if matched.sum() >= 5 else 0.0
        new = ~matched
    else:
        offset, new = 0.0, np.ones(len(peaks), bool)
    for a, b in trills:
        new &= ~((peaks >= a) & (peaks <= b))
    return peaks[new] + offset, strength[new]
