"""The ``music-character`` kind of picture (feature 054): how **tonal**, **percussive** and **rhythmic** the music is at each
moment, as three bars colored by the colormap (its start: not at all; its end: strongly).

The three measures are made once per job on the 60 ms analysis windows (so they do not depend on the frame rate), each a share
that fixed scales turn into a level from 0 to 1, the same scales for every file (research Decisions 1 to 3 of
``specs/054-music-character``, tuned on the reference recordings named by the user):

* **Tonal** - the share of the recent note energy that is in **held notes**: a note that is a peak (stronger than both of its
  semitone neighbours and at least a tenth of the strongest note of its window) for at least 5 windows in a row (300 ms),
  whose run began with a rise (the "clear start"). Speech glides from semitone to semitone, so it holds nothing; noise and drums
  make no lasting peaks.
* **Percussive** - the share of the recent spectrum energy (40 Hz to 16 kHz) that is in **percussive bursts that die away**: a
  short-time spectrum is split by median filtering into the part held in time (harmonic) and the part spread across frequency
  (percussive); a burst is the percussive level above 1.5 times its floor over 1.5 s, so steady noise (under its floor) does not
  count and a hit that dies away does. Speech reads percussive too (its consonants are noisy bursts; a known limitation).
* **Rhythmic** - how well the music fits its **rhythm reading** (``rhythm_templates``, feature 055, as Rhythm Circles): the score of
  the reading's tempo, beat division and bar at each moment (the starts of the voices on its grid, less what randomly placed starts
  would earn, plus the bar's repetition), its **median** over twice the Response time either side of the moment. Since revision 1
  of feature 055 (2026-12-09) the score is the reading's **clean fit**: the same hypothesis scored with the clean starts (no flux
  starts added in the bass, only sharp ones in the middle and top), because the added flux starts of sustained low brass are noise
  that dilutes the fit (Thunderer's Rhythmic fell at 72-100 s while the bass quarters went on). Free time and speech fit about 0.4,
  music with a steady beat 0.75 to 2. Until feature 055 it was how well the starts landed on the grid of the voted tempo (right in 57%
  of the reference moments; the reading 86.4%, the clean fit 93.9%).

The one setting, **Response time** (1 to 15 s, default 4), is the span over which the recent windows are summed with weights
that fall linearly from 1 (the newest) to 0, and half the stretch (either side) of the Rhythmic median (the user's answer B of
feature 055: the default of 4 gives the tuned 8 s).

Order of operations:
    1. Find the held notes - ``held_energy()`` - from ``NoteStrengths`` ``(windows, 88)``: ``HeldEnergy`` ``(windows, 2)``, the
       energy of the held notes and of all 84 notes in each window.
    2. Make the short-time spectra of the mean of the two channels - ``power_spectra()`` - ``PowerSpectra`` ``(bins, hops)`` and
       ``HopTimes`` ``(hops,)``.
    3. Split them - ``percussive_mask()`` - ``PercussiveMask`` ``(bins, hops)``: the percussive share of each bin.
    4. Find the bursts - ``burst_energy()`` - ``BurstEnergy`` ``(windows, 2)``: the burst energy and all the energy of the hops
       of each window.
    5. Read the rhythm and take its clean fit - ``rhythm_templates.rhythm_reading()`` (a ``RhythmReading``: the clean
       ``ReadingFits`` ``(moments,)`` and the rest), then ``rhythm_templates.rhythmic_fit()`` - ``BeatFit`` ``(windows,)``: the median
       clean fit over twice the Response time either side.
    6. Sum over the response time - ``character_shares()`` - ``CharacterShares`` ``(windows, 3)``: the held share, the burst
       share, the median fit (clipped to 0 to 1).
    7. Scale - ``character_levels()`` - ``CharacterLevels`` ``(windows, 3)``: Tonal, Percussive, Rhythmic from 0 to 1.
    8. Sample at the frames - ``frame_levels()`` - ``CharacterLevels`` ``(frames, 3)`` at the middle of each frame; steps 1 to 8
       are ``music_character_data()``, which returns a ``MusicCharacterData``.
    9. (Drawing, ``write_music_character_frames()``) the layout and the labels once, then ``draw_bars()`` for each frame: three
       bars in the colormap's colors at the three levels, over the background - ``Pictures`` ``(height, width, 3)``, saved as
       ``frame_<index>.png``.
"""

import math
import numbers
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import median_filter, minimum_filter1d
from scipy.signal import stft

from .array_types import (
    ArrayLike,
    BeatFit,
    BurstEnergy,
    CharacterLevels,
    CharacterShares,
    ColorTable,
    HeldEnergy,
    HopTimes,
    NoteStrengths,
    PercussiveMask,
    Pictures,
    PowerSpectra,
    RawSamples,
)
from .background import BackgroundColor, background_or
from .buffer_interval import BUFFER_INTERVAL_MS
from .colormaps import COLORMAP_STEPS, check_colormap, lookup_table
from .frame_saving import SAVE_WORKERS
from .rhythm_templates import rhythm_reading, rhythmic_fit

MIN_RESPONSE = 1.0  # seconds
MAX_RESPONSE = 15.0
DEFAULT_RESPONSE = 4.0  # the user's Q1 = C
RESPONSE_MESSAGE = f"The Music Character response time must be a whole number of seconds from {MIN_RESPONSE:g} to {MAX_RESPONSE:g}."

WINDOW_SECONDS = BUFFER_INTERVAL_MS / 1000  # the analysis windows are this far apart; window k stands for the time (k + 1) x this
NOTES = 84  # the first columns of the note strengths that are notes
PEAK_SHARE = 0.1  # a peak is at least this share of the strongest note of its window
HELD_WINDOWS = 5  # a held note stays a peak this many windows in a row (300 ms)
START_RISE = 1.1  # a held run's first window is at least this times the note's strength two windows before (the clear start)
START_LAG = 2  # windows: how far back the clear start compares
SPECTRUM_SECONDS = 2048 / 44100  # the length of one short-time spectrum (46 ms, 2048 samples at 44.1 kHz)
HOPS_PER_SPECTRUM = 4  # the hop is a quarter of a spectrum (about 11.6 ms)
LOW_HZ = 40.0  # the bins that count: from here (Thunderer's bass drum is below 150 Hz) ...
HIGH_HZ = 16000.0  # ... to here
MEDIAN_HOPS = 17  # the harmonic median runs over this many hops in time
MEDIAN_BINS = 17  # the percussive median runs over this many bins in frequency
FLOOR_SECONDS = 1.5  # the span (centred) of the percussive level's floor
FLOOR_FACTOR = 1.5  # a burst is the percussive level above this times its floor
TONAL_SCALE = (0.25, 0.60)  # the held share at level 0 and at level 1
PERCUSSIVE_SCALE = (0.06, 0.108)  # the burst share at level 0 and at level 1
# the median clean fit at level 0 and at level 1 (feature 055, revision 1): below 1/3 under a fit of 0.57, above 2/3 over 0.62, tuned on
# the reference recordings with rhythmic and not-rhythmic moments weighed equally, as wide as before (rhythmic 94.2%, not rhythmic 91.7%;
# the best scale of each file left out in turn is 0.57-0.62 for 10 of the 13; docs/tools/tune_rhythmic_scale.py)
RHYTHMIC_SCALE = (0.52, 0.67)
MEASURES = 3  # Tonal, Percussive, Rhythmic
NAMES = ("Tonal", "Percussive", "Rhythmic")  # the labels of the bars, in order
OWN_BACKGROUND = (0, 0, 0)  # the background when the default is chosen
BAR_TOP = 0.10  # the bars run from this share of the height ...
BAR_BOTTOM = 0.85  # ... to this one
LABEL_Y = 0.91  # the middle of the labels, as a share of the height
FONT_SHARE = 0.06  # the label font, as a share of the height
MIN_FONT = 10  # pixels


def check_response_time(value: object) -> float:
    """Return ``value`` as a ``float`` when it is a whole number of seconds from 1 to 15 (a bool, a string, a non-finite number
    or a fraction is refused with :data:`RESPONSE_MESSAGE`)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or not MIN_RESPONSE <= value <= MAX_RESPONSE
        or value % 1 != 0
    ):
        raise ValueError(RESPONSE_MESSAGE)
    return float(value)


@dataclass(frozen=True)
class MusicCharacterData:
    """The three levels of every frame.

    Attributes:
        ``levels``: ``CharacterLevels`` ``(frames, 3)`` - Tonal, Percussive and Rhythmic at the middle of each frame, each from 0
            (not at all) to 1 (strongly), on the fixed scales.
    """

    levels: CharacterLevels

    @property
    def frame_count(self) -> int:
        """The number of frames: the length of axis 0 of ``levels``."""
        return int(self.levels.shape[0])


def _check_windows(windows: ArrayLike) -> NoteStrengths:
    """The note strengths as float64 ``(windows, 88)``; refused when they are not finite numbers of 0 or more in two dimensions
    with at least 84 columns.

    Arrays:
        ``windows``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window.

    Returns:
        ``NoteStrengths`` ``(windows, 88)`` - the same values as float64.
    """
    try:
        array = np.asarray(windows, dtype=np.float64)
    except (TypeError, ValueError):
        raise ValueError("The note strengths must be numbers.") from None
    if array.ndim != 2 or array.shape[1] < NOTES or not np.isfinite(array).all() or (array < 0).any():
        raise ValueError(f"The note strengths must have one row for each analysis window and at least {NOTES} columns of numbers of 0 or more.")
    return array


def held_energy(windows: ArrayLike) -> HeldEnergy:
    """The energy of the held notes and of all the notes in each window (research Decision 1).

    A note is a **peak** in a window when it is stronger than its lower neighbour, at least as strong as its upper one, and at
    least :data:`PEAK_SHARE` of the window's strongest note. A run of windows in which it stays a peak is **held** when it lasts at
    least :data:`HELD_WINDOWS` windows (300 ms) and its first window is at least :data:`START_RISE` times the note's strength
    :data:`START_LAG` windows before (the clear start); every window of a held run counts, from its first (the length of a run is
    known from the whole run). The energy is the sum of the squared strengths.

    Arrays:
        ``windows``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window
            (``NoteStrengths``); only the first 84 columns (the notes) are read.

    Returns:
        ``HeldEnergy`` ``(windows, 2)`` - column 0 the energy of the held notes, column 1 that of all 84 notes, in each window.
    """
    strengths = _check_windows(windows)[:, :NOTES]
    count = strengths.shape[0]
    result: HeldEnergy = np.zeros((count, 2))
    if count == 0:
        return result
    lower = np.pad(strengths, ((0, 0), (1, 0)))[:, :-1]
    upper = np.pad(strengths, ((0, 0), (0, 1)))[:, 1:]
    loudest = strengths.max(axis=1, keepdims=True)
    peak = (strengths > lower) & (strengths >= upper) & (strengths >= PEAK_SHARE * loudest) & (loudest > 0)
    before = np.pad(strengths, ((START_LAG, 0), (0, 0)))[:-START_LAG]
    held = np.zeros_like(peak)
    for note in range(NOTES):
        column = peak[:, note]
        edges = np.diff(np.concatenate([[0], column.astype(np.int8), [0]]))
        for begin, end in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            if end - begin >= HELD_WINDOWS and strengths[begin, note] >= START_RISE * before[begin, note]:
                held[begin:end, note] = True
    energy = strengths**2
    result[:, 0] = (energy * held).sum(axis=1)
    result[:, 1] = energy.sum(axis=1)
    return result


def _check_channels(left: ArrayLike, right: ArrayLike, sample_rate: float) -> tuple[RawSamples, float]:
    """The mean of the two channels at full scale 1 (integer samples divided by their type's largest value) and the sample rate.

    Arrays:
        ``left``, ``right``: ``ArrayLike`` ``(samples,)`` - the two channels as read (``RawSamples``), of the same length.

    Returns:
        ``RawSamples`` ``(samples,)`` - the mean of the two channels as float64, full scale 1; and the sample rate as a float.
    """
    if isinstance(sample_rate, (bool, np.bool_)) or not isinstance(sample_rate, numbers.Real) or not math.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("The sample rate must be a positive number.")
    first, second = np.asarray(left), np.asarray(right)
    if first.ndim != 1 or first.shape != second.shape:
        raise ValueError("The two channels must be 1-D arrays of the same length.")
    full = float(np.iinfo(first.dtype).max) if first.dtype.kind in "iu" else 1.0
    mean = (first.astype(np.float64) + second.astype(np.float64)) / (2.0 * full)
    if not np.isfinite(mean).all():
        raise ValueError("The channels must be finite numbers.")
    return mean, float(sample_rate)


def power_spectra(left: ArrayLike, right: ArrayLike, sample_rate: float) -> tuple[PowerSpectra, HopTimes]:
    """The short-time power spectra of the mean of the two channels, from 40 Hz to 16 kHz (research Decision 3).

    Each spectrum is :data:`SPECTRUM_SECONDS` long (2048 samples at 44.1 kHz, Hann window), one every quarter of that; a file
    shorter than one spectrum has none.

    Arrays:
        ``left``, ``right``: ``ArrayLike`` ``(samples,)`` - the two channels as read (``RawSamples``), of the same length.

    Returns:
        ``PowerSpectra`` ``(bins, hops)`` float32 - the power of each bin from :data:`LOW_HZ` to :data:`HIGH_HZ` at each hop; and
        ``HopTimes`` ``(hops,)`` - the time in seconds of the middle of each hop's spectrum.
    """
    mean, rate = _check_channels(left, right, sample_rate)
    length = max(16, int(round(SPECTRUM_SECONDS * rate)))
    hop = max(1, length // HOPS_PER_SPECTRUM)
    if mean.shape[0] < length:
        bins = int(np.count_nonzero((np.fft.rfftfreq(length, 1.0 / rate) >= LOW_HZ) & (np.fft.rfftfreq(length, 1.0 / rate) < HIGH_HZ)))
        return np.zeros((bins, 0), dtype=np.float32), np.zeros(0)
    frequencies, _, spectra = stft(mean, fs=rate, window="hann", nperseg=length, noverlap=length - hop, boundary=None, padded=False)
    band = (frequencies >= LOW_HZ) & (frequencies < HIGH_HZ)
    power: PowerSpectra = (np.abs(spectra[band]) ** 2).astype(np.float32)
    times: HopTimes = (np.arange(power.shape[1]) * hop + length / 2) / rate
    return power, times


def percussive_mask(spectra: ArrayLike) -> PercussiveMask:
    """The percussive share of each bin: ``Pp² / (H² + Pp²)``, with ``H`` the median over :data:`MEDIAN_HOPS` hops in time and
    ``Pp`` the median over :data:`MEDIAN_BINS` bins in frequency (harmonic/percussive separation by median filtering); 0 where
    both are 0.

    Arrays:
        ``spectra``: ``ArrayLike`` ``(bins, hops)`` - the power spectra (``PowerSpectra``).

    Returns:
        ``PercussiveMask`` ``(bins, hops)`` float32 - from 0 (all harmonic) to 1 (all percussive).
    """
    power = np.asarray(spectra, dtype=np.float32)
    if power.ndim != 2:
        raise ValueError("The spectra must be a (bins, hops) array.")
    if power.size == 0:
        return np.zeros(power.shape, dtype=np.float32)
    harmonic = median_filter(power, size=(1, MEDIAN_HOPS), mode="reflect").astype(np.float64)
    percussive = median_filter(power, size=(MEDIAN_BINS, 1), mode="reflect").astype(np.float64)
    total = harmonic**2 + percussive**2
    share = np.divide(percussive**2, total, out=np.zeros_like(total), where=total > 0)
    return share.astype(np.float32)


def burst_energy(spectra: ArrayLike, mask: ArrayLike, times: ArrayLike, windows: int) -> BurstEnergy:
    """The percussive burst energy and all the spectrum energy of each analysis window (research Decision 3).

    The percussive level of a hop is its masked power summed over the bins; its **burst** is what it has above
    :data:`FLOOR_FACTOR` times its minimum over :data:`FLOOR_SECONDS` around it (centred). A hop belongs to the window in which its
    middle falls (window ``k`` covers ``k`` to ``k + 1`` times 60 ms); hops past the last window go to the last one.

    Arrays:
        ``spectra``: ``ArrayLike`` ``(bins, hops)`` - the power spectra (``PowerSpectra``).
        ``mask``: ``ArrayLike`` ``(bins, hops)`` - the percussive share of each bin (``PercussiveMask``).
        ``times``: ``ArrayLike`` ``(hops,)`` - the middle of each hop in seconds (``HopTimes``).

    Returns:
        ``BurstEnergy`` ``(windows, 2)`` - column 0 the burst energy, column 1 all the power of the hops of each window.
    """
    if isinstance(windows, (bool, np.bool_)) or not isinstance(windows, numbers.Integral) or windows < 0:
        raise ValueError("The number of windows must be a whole number of at least 0.")
    power = np.asarray(spectra, dtype=np.float64)
    share = np.asarray(mask, dtype=np.float64)
    middles = np.asarray(times, dtype=np.float64)
    if power.ndim != 2 or share.shape != power.shape or middles.shape != (power.shape[1],):
        raise ValueError("The spectra, the mask and the times must agree: (bins, hops), (bins, hops) and (hops,).")
    result: BurstEnergy = np.zeros((int(windows), 2))
    if windows == 0 or power.shape[1] == 0:
        return result
    level = (power * share).sum(axis=0)
    step = middles[1] - middles[0] if middles.shape[0] > 1 else WINDOW_SECONDS
    span = max(1, int(round(FLOOR_SECONDS / step)))
    floor = minimum_filter1d(level, size=span, mode="nearest")
    bursts = np.maximum(0.0, level - FLOOR_FACTOR * floor)
    owner = np.clip((middles / WINDOW_SECONDS).astype(np.int64), 0, int(windows) - 1)
    result[:, 0] = np.bincount(owner, bursts, int(windows))
    result[:, 1] = np.bincount(owner, power.sum(axis=0), int(windows))
    return result


def _check_response(response: float) -> float:
    """The response time in seconds, refused unless it is a positive finite number (the job passes a checked setting)."""
    if isinstance(response, (bool, np.bool_)) or not isinstance(response, numbers.Real) or not math.isfinite(response) or response <= 0:
        raise ValueError("The response time must be a positive number of seconds.")
    return float(response)


def _recent(values: ArrayLike, count: int) -> ArrayLike:
    """The sum of each entry and the ``count - 1`` before it, weighted ``1`` (itself) down to ``1 / count`` (the oldest), along
    axis 0.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, ...)`` - any amounts per window.

    Returns:
        ``ArrayLike`` ``(windows, ...)`` - the weighted sums, float64, of the same shape.
    """
    array = np.asarray(values, dtype=np.float64)
    result = np.zeros_like(array)
    for age in range(min(count, array.shape[0])):
        result[age:] += (count - age) / count * array[: array.shape[0] - age]
    return result


def character_shares(held: ArrayLike, bursts: ArrayLike, fit: ArrayLike, response: float) -> CharacterShares:
    """The three raw measures of each window, before the scales (research Decision 4).

    The held share is the held energy over all the note energy, and the burst share the burst energy over all the spectrum
    energy, each summed over the last ``round(response / 60 ms)`` windows with weights falling linearly from 1 (the window itself)
    to ``1 / count`` (the oldest); a span with no energy gives 0. The median fit is passed on as it is (it already takes its stretch),
    clipped to 0 to 1 with the others.

    Arrays:
        ``held``: ``ArrayLike`` ``(windows, 2)`` - the held and all the note energy (``HeldEnergy``).
        ``bursts``: ``ArrayLike`` ``(windows, 2)`` - the burst and all the spectrum energy (``BurstEnergy``).
        ``fit``: ``ArrayLike`` ``(windows,)`` - the median fit of the rhythm reading (``BeatFit``).

    Returns:
        ``CharacterShares`` ``(windows, 3)`` - the held share, the burst share and the median fit, each from 0 to 1.
    """
    span = _check_response(response)
    notes, spectrum, beat = (np.asarray(a, dtype=np.float64) for a in (held, bursts, fit))
    if notes.ndim != 2 or notes.shape[1] != 2 or spectrum.shape != notes.shape or beat.shape != (notes.shape[0],):
        raise ValueError("The held energy, the burst energy and the beat fit must be (windows, 2), (windows, 2) and (windows,).")
    count = max(1, int(round(span / WINDOW_SECONDS)))
    shares: CharacterShares = np.zeros((notes.shape[0], MEASURES))
    for column, energy in enumerate((notes, spectrum)):
        recent = _recent(energy, count)
        np.divide(recent[:, 0], recent[:, 1], out=shares[:, column], where=recent[:, 1] > 0)
    shares[:, 2] = beat
    return np.clip(shares, 0.0, 1.0)


def character_levels(shares: ArrayLike) -> CharacterLevels:
    """Tonal, Percussive and Rhythmic from 0 to 1: each share on its fixed scale (:data:`TONAL_SCALE`,
    :data:`PERCUSSIVE_SCALE`, :data:`RHYTHMIC_SCALE`), a straight line from its level-0 share to its level-1 share, clipped.

    Arrays:
        ``shares``: ``ArrayLike`` ``(windows, 3)`` - the raw measures (``CharacterShares``).

    Returns:
        ``CharacterLevels`` ``(windows, 3)`` - the three levels of each window.
    """
    array = np.asarray(shares, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != MEASURES or not np.isfinite(array).all():
        raise ValueError("The shares must be a (windows, 3) array of finite numbers.")
    low = np.array([scale[0] for scale in (TONAL_SCALE, PERCUSSIVE_SCALE, RHYTHMIC_SCALE)])
    high = np.array([scale[1] for scale in (TONAL_SCALE, PERCUSSIVE_SCALE, RHYTHMIC_SCALE)])
    return np.clip((array - low) / (high - low), 0.0, 1.0)


def frame_levels(levels: ArrayLike, frame_rate: float, frames: int) -> CharacterLevels:
    """The levels at the middle of each frame, ``(f + 0.5) / frame_rate`` seconds: window ``k`` stands for the time
    ``(k + 1) x 60 ms``, and the levels are linearly interpolated between windows and held beyond the first and the last (research
    Decision 5); with no windows, every level is 0.

    Arrays:
        ``levels``: ``ArrayLike`` ``(windows, 3)`` - the levels of each window (``CharacterLevels``).

    Returns:
        ``CharacterLevels`` ``(frames, 3)`` - the levels of each frame.
    """
    if isinstance(frame_rate, (bool, np.bool_)) or not isinstance(frame_rate, numbers.Real) or not math.isfinite(frame_rate) or frame_rate <= 0:
        raise ValueError("The frame rate must be a positive number.")
    if isinstance(frames, (bool, np.bool_)) or not isinstance(frames, numbers.Integral) or frames < 0:
        raise ValueError("The number of frames must be a whole number of at least 0.")
    array = np.asarray(levels, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != MEASURES:
        raise ValueError("The levels must be a (windows, 3) array.")
    result: CharacterLevels = np.zeros((int(frames), MEASURES))
    if array.shape[0] == 0 or frames == 0:
        return result
    moments = (np.arange(int(frames)) + 0.5) / float(frame_rate)
    stands = (np.arange(array.shape[0]) + 1) * WINDOW_SECONDS
    for column in range(MEASURES):
        result[:, column] = np.interp(moments, stands, array[:, column])
    return result


def music_character_data(
    windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float, frame_rate: float, frames: int, response: float
) -> MusicCharacterData:
    """The three levels of each of ``frames`` frames of ``frame_rate`` frames a second, from the note strengths of the 60 ms
    analysis windows and the two channels of the file (steps 1 to 8 of the order of operations).

    Arrays:
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window
            (``AnalysisResult.frames``, after the noise floor).
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read, of the same length.

    Returns:
        ``MusicCharacterData`` - its ``levels`` ``CharacterLevels`` ``(frames, 3)``.
    """
    span = check_response_time(response)
    strengths = _check_windows(windows)
    count = strengths.shape[0]
    held = held_energy(strengths)
    spectra, times = power_spectra(left, right, sample_rate)
    bursts = burst_energy(spectra, percussive_mask(spectra), times, count)
    fit = rhythmic_fit(rhythm_reading(strengths, left, right, sample_rate), count, span)
    levels = character_levels(character_shares(held, bursts, fit, span))
    return MusicCharacterData(frame_levels(levels, frame_rate, frames))


def _ink(background: tuple[int, int, int]) -> tuple[int, int, int]:
    """White on a dark background, black on a light one (the luminance ``0.2126 R + 0.7152 G + 0.0722 B`` below or above half)."""
    red, green, blue = background
    return (255, 255, 255) if (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255 < 0.5 else (0, 0, 0)


def _bar_spans(width: int) -> list[tuple[int, int]]:
    """The left and right pixel columns (right excluded) of the three bars: each a fifth of the width, the margins and the gaps a
    tenth each."""
    return [(int(round(width * (0.1 + 0.3 * index))), int(round(width * (0.3 + 0.3 * index)))) for index in range(MEASURES)]


def _base_picture(background: tuple[int, int, int], width: int, height: int) -> Pictures:
    """The picture without the bars: the background and the three labels under the places of the bars.

    Returns:
        ``Pictures`` ``(height, width, 3)`` - the background with the labels.
    """
    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=max(MIN_FONT, int(round(FONT_SHARE * height))))
    for (left, right), name in zip(_bar_spans(width), NAMES):
        draw.text(((left + right) / 2, LABEL_Y * height), name, fill=_ink(background), font=font, anchor="mm")
    return np.asarray(image, dtype=np.uint8).copy()


def draw_bars(levels: ArrayLike, colors: ColorTable, base: Pictures) -> Pictures:
    """One picture: the three bars over ``base`` (the background and the labels, from ``_base_picture``), each filled with the
    color of row ``rint(level x 255)`` of the colormap.

    Arrays:
        ``levels``: ``ArrayLike`` ``(3,)`` - Tonal, Percussive and Rhythmic of the frame, from 0 to 1 (a row of
            ``CharacterLevels``).
        ``colors``: ``ColorTable`` ``(256, 3)`` - the colormap.
        ``base``: ``Pictures`` ``(height, width, 3)`` - the background with the labels; not changed.

    Returns:
        ``Pictures`` ``(height, width, 3)`` - the picture of the frame.
    """
    values = np.clip(np.asarray(levels, dtype=np.float64), 0.0, 1.0)
    if values.shape != (MEASURES,):
        raise ValueError("The levels of a frame must be 3 numbers.")
    picture: Pictures = np.array(base, dtype=np.uint8, copy=True)
    height, width = picture.shape[:2]
    top, bottom = int(round(BAR_TOP * height)), int(round(BAR_BOTTOM * height))
    for (left, right), value in zip(_bar_spans(width), values):
        picture[top:bottom, left:right] = colors[int(np.rint(value * (COLORMAP_STEPS - 1)))]
    return picture


def write_music_character_frames(
    data: MusicCharacterData, colormap: str, directory: Path, width: int, height: int, background: BackgroundColor = None
) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame of ``data`` as ``frame_000000.png`` and up. Everything is checked
    before anything is written.

    ``background`` (feature 050) is the picked background color as (red, green, blue) from 0 to 255, or ``None`` (the default)
    for the type's own black; the labels are white on a dark background and black on a light one.
    """
    colormap = check_colormap(colormap)
    levels = np.asarray(data.levels, dtype=np.float64)
    if levels.ndim != 2 or levels.shape[1] != MEASURES or not np.isfinite(levels).all():
        raise ValueError("The levels must be a (frames, 3) array of finite numbers.")
    for size in (width, height):
        if isinstance(size, (bool, np.bool_)) or not isinstance(size, numbers.Integral) or size < 1:
            raise ValueError("The picture size must be two whole numbers of at least 1.")
    width, height = int(width), int(height)
    table = lookup_table(colormap)
    base = _base_picture(background_or(background, OWN_BACKGROUND), width, height)
    directory.mkdir(parents=True, exist_ok=True)

    def write(frame: int) -> None:
        Image.fromarray(draw_bars(levels[frame], table, base), "RGB").save(directory / f"frame_{frame:06d}.png", compress_level=1)

    with ThreadPoolExecutor(max_workers=SAVE_WORKERS) as pool:
        for future in [pool.submit(write, i) for i in range(levels.shape[0])]:
            future.result()  # raises the first error of a worker, if there was one
