"""The ``voice_starts``: when the notes of each voice (the low, middle and high register) begin, for the rhythm templates (feature 055).

The tempo of Rhythm Circles and the Rhythmic bar of Music Character come from matching the note starts against rhythmic grids
(``rhythm_templates``). A listener follows the voices: a bass on every beat, repeated notes in a part, a quick figure in the melody. So
the starts are found per **voice**, from the 84 notes of the 60 ms analysis windows split into three registers (:data:`VOICES`): bass
(analysis columns 0 to 17, A1 to D3), middle (18 to 41, D#3 to D5) and top (42 to 83, D#5 upward).

* **The rise starts** (as ``note_onsets`` finds the starts of the whole mix, feature 047 rounds 4 to 6, but per register): the rise of
  each note over its larger strength in the 2 windows before (``note_onsets.note_rises``, the notes of a trill and above it left out,
  ``trills.find_trills``) is summed over the register and peak-picked (``note_onsets.pick_onsets``), and each start is placed on the
  waveform filtered to the notes that rose (``note_onsets.band_notes`` and ``note_onsets._refine``). A start's **note** is the register's
  note that rose most and its **accent** how much the register rose, over the register's median, clipped to 4, square-rooted.
* **The flux starts** (feature 055): the rise of the 60 ms windows cannot keep two starts closer than 120 ms (8ths at 120 in a beat
  divided in 3 are 167 ms apart, so the middle note of a 1 1 1 figure is lost). The spectral flux of the mix at a fine step (frames of
  :data:`FLUX_FRAME` samples every :data:`FLUX_HOP`, 46 ms every 5.8 ms at 44.1 kHz) is measured in four bands (:data:`FLUX_BANDS`); a
  peak of a voice's band more than :data:`ADD_NEAR` from all the voice's rise starts is **added** (outside the trills that reach the
  voice), moved by the median offset between the band's peaks and the starts they match. An added start's note is the register's
  strongest note in the window after it, and its accent its flux against the band's median peak.
* **Repeats**: a start whose note was heard in the same voice within :data:`REPEAT_SECONDS` repeats (a pedal bass, repeated quarter
  notes); an added start never repeats (its note is the one sounding, so a stray start next to a held note would always look like one).
* **The clean starts** (revision 1, 2026-12-09): the same voices with fewer added starts - none in the bass, and in the middle and top
  only the peaks above :data:`CLEAN_FACTOR` times the local median (:data:`CLEAN_VOICES`). They are for Music Character's Rhythmic fit
  only. In sustained low brass (Thunderer.wav) the bass band's flux peaks come 6 to 9 a second and land on the beat grid at chance (20
  to 30%, chance 29%), and most of the middle band's too; they are noise that dilutes the fit, so the Rhythmic level fell at 72-100 s
  while the quarter notes went on. The reading itself (tempo, beat division, bar) keeps all the starts: piano-120bpm.wav's beat divided
  in 3 needs them, and with the clean starts no setting of the triplet cue reads both it and invention.wav and sonata.wav right.

The starts of ``note_onsets`` (Rhythm Circles until feature 055, and the Energy graphs) are not changed. Measured in
``specs/055-rhythm-templates`` (research Decision 1): with the flux starts the templates read the meter of piano-120bpm.wav right in 100%
of the moments (0% without them); today's voting gets worse with them (85% to 50% tempo), so only the templates use them.

Order of operations:
    1. Find the trills - ``trills.find_trills()`` - ``TrillSpans`` ``(spans, 3)``, from the ``RawSamples`` ``(samples,)`` of the two channels.
    2. Measure the rise of each note - ``note_onsets.note_rises()`` - ``NoteRises`` ``(windows, 84)``, from ``NoteStrengths``
       ``(windows, 88)``, 0 for the notes of the trills.
    3. For each voice, pick the peaks of its register's summed rise - ``note_onsets.pick_onsets()`` - ``StartTimes`` ``(picked,)``; place
       them on the waveform filtered to the notes that rose - ``note_onsets.band_notes()`` (``BandNotes`` ``(picked, 84)``) and
       ``note_onsets._refine()`` - ``StartTimes`` ``(starts,)`` and ``StartOwners`` ``(picked,)``; give each start its note
       (``StartNotes``) and accent (``StartAccents``) - ``_rise_voice()``.
    4. Measure the flux of the four bands - ``band_flux()`` - ``BandFlux`` ``(flux_frames, 4)`` and ``FluxTimes`` ``(flux_frames,)``.
    5. Pick the peaks of each voice's band - ``flux_peaks()`` - ``StartTimes`` ``(peaks,)`` and their strengths ``StartAccents``
       ``(peaks,)``; keep those away from the voice's starts and the trills - ``added_starts()``.
    6. Merge them into the voice and mark the repeats - ``_merge_voice()`` - ``StartRepeats`` ``(starts,)``; steps 1 to 6 are
       ``voice_starts()`` (or ``starts_from_rises()`` when steps 1 and 2 are done by the caller), which returns a ``VoiceStarts``.
    7. (revision 1) The clean starts from the same rise starts and flux: ``start_sets()`` returns both ``VoiceStarts``, all and clean.
"""

import math
import numbers
from dataclasses import dataclass

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .array_types import (
    ArrayLike,
    BandFlux,
    FluxTimes,
    NoteRises,
    NoteStrengths,
    RawSamples,
    StartAccents,
    StartNotes,
    StartRepeats,
    StartTimes,
    TrillSpans,
)
from .buffer_interval import BUFFER_INTERVAL_MS
from .note_onsets import _refine, band_notes, note_rises, pick_onsets
from .trills import find_trills

WINDOW_SECONDS = BUFFER_INTERVAL_MS / 1000  # the analysis windows are this far apart
VOICES = {"bass": (0, 18), "middle": (18, 42), "top": (42, 84)}  # the analysis columns of each register (the end excluded)
REPEAT_SECONDS = 2.5  # a note heard again in the same voice within this many seconds is a repeat
MAX_ACCENT = 4.0  # an accent is the rise over the voice's median, clipped to this, then square-rooted
FLUX_FRAME = 2048  # samples of one flux frame (Hann window)
FLUX_HOP = 256  # samples from one flux frame to the next
FLUX_GAMMA = 1000.0  # the magnitudes are compressed as log(1 + FLUX_GAMMA x magnitude / the file's largest magnitude)
FLUX_CHUNK = 4096  # flux frames transformed at once (the whole spectrum is never held)
# the bands of the flux, in hertz (low edge included, high excluded): the whole mix and the three voices' registers
FLUX_BANDS = {"all": (30.0, 8000.0), "bass": (52.0, 155.0), "middle": (155.0, 605.0), "top": (605.0, 8000.0)}
PEAK_REACH = 0.05  # seconds: a flux peak is the largest within this either side
LOCAL_REACH = 1.0  # seconds: the median and the largest it is compared with are taken within this either side
LOCAL_FACTOR = 1.5  # a peak is above this times the local median
ADD_RELATIVE = 0.1  # and at least this share of the local largest
ADD_NEAR = 0.05  # seconds: a flux peak this close to a start of the voice is that start
MIN_MATCHED = 5  # fewer matched peaks than this give no timing offset
TRILL_TAIL = 0.05  # seconds added after the last window of a trill when flux peaks are kept out of it
CLEAN_VOICES = ("middle", "top")  # the voices that get added starts among the clean starts (revision 1: not the bass)
CLEAN_FACTOR = 3.0  # an added clean start's flux peak is above this times the local median


@dataclass(frozen=True)
class Voice:
    """The starts of one voice.

    Attributes:
        ``times``: ``StartTimes`` ``(starts,)`` - the seconds at which the voice's notes begin, strictly increasing.
        ``accents``: ``StartAccents`` ``(starts,)`` - how strongly each start begins, 0 to 2.
        ``repeats``: ``StartRepeats`` ``(starts,)`` - true where the start's note was heard in the voice within 2.5 s.
        ``notes``: ``StartNotes`` ``(starts,)`` - the analysis column of each start's note, or -1.
    """

    times: StartTimes
    accents: StartAccents
    repeats: StartRepeats
    notes: StartNotes


@dataclass(frozen=True)
class VoiceStarts:
    """The starts of the three voices of a file, in the order of :data:`VOICES`: ``bass``, ``middle`` and ``top``.

    Attributes:
        ``bass``, ``middle``, ``top``: ``Voice`` - each with ``StartTimes`` ``(starts,)``, ``StartAccents`` ``(starts,)``,
            ``StartRepeats`` ``(starts,)`` and ``StartNotes`` ``(starts,)``.
    """

    bass: Voice
    middle: Voice
    top: Voice

    def items(self) -> list[tuple[str, Voice]]:
        """The voices with their names, in the order of :data:`VOICES`."""
        return [("bass", self.bass), ("middle", self.middle), ("top", self.top)]


def _empty_voice() -> Voice:
    """A voice with no starts."""
    return Voice(np.zeros(0), np.zeros(0), np.zeros(0, dtype=bool), np.zeros(0, dtype=np.int64))


def _check_rate(value: float) -> float:
    """The sample rate as a float, refused unless it is a positive finite number."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real) or not math.isfinite(value) or value <= 0:
        raise ValueError("The sample rate must be a positive number.")
    return float(value)


def _repeats(times: StartTimes, notes: StartNotes, never: StartRepeats) -> StartRepeats:
    """Whether each start's note was heard in the voice within :data:`REPEAT_SECONDS` before it (never where ``never`` is true, nor
    for a start with no note).

    Arrays:
        ``times``: ``StartTimes`` ``(starts,)`` - the voice's starts, increasing.
        ``notes``: ``StartNotes`` ``(starts,)`` - the note of each start, or -1.
        ``never``: ``StartRepeats`` ``(starts,)`` - true for the starts that may not repeat (the added ones).

    Returns:
        ``StartRepeats`` ``(starts,)`` - true for the repeats.
    """
    repeat = np.zeros(times.shape[0], dtype=bool)
    for i in range(times.shape[0]):
        j = int(np.searchsorted(times, times[i] - REPEAT_SECONDS))
        repeat[i] = bool(notes[i] >= 0 and not never[i] and (notes[j:i] == notes[i]).any())
    return repeat


def _rise_voice(rises: NoteRises, low: int, high: int, left: RawSamples, right: RawSamples, sample_rate: float) -> Voice:
    """The rise starts of the register from column ``low`` to ``high`` (excluded): picked from its summed rise, placed on the waveform
    filtered to the notes that rose, each with its note, its accent and whether it repeats (step 3).

    Arrays:
        ``rises``: ``NoteRises`` ``(windows, 84)`` - the rise of each note in each window.
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read.

    Returns:
        ``Voice`` - the voice's starts.
    """
    part = np.zeros_like(rises)
    part[:, low:high] = rises[:, low:high]
    total = part.sum(axis=1)
    picked = pick_onsets(total)
    if not picked.size:
        return _empty_voice()
    picks = np.clip(np.rint(picked / WINDOW_SECONDS - 0.5).astype(np.int64), 0, total.shape[0] - 1)
    times, owners = _refine(picked, left, right, sample_rate, band_notes(part[picks]))
    accent = np.zeros(times.shape[0])
    notes = np.full(times.shape[0], -1, dtype=np.int64)
    for pick, owner in enumerate(owners):
        if total[picks[pick]] > accent[owner]:
            accent[owner] = total[picks[pick]]
            notes[owner] = int(np.argmax(part[picks[pick]]))
    median = float(np.median(accent[accent > 0])) if (accent > 0).any() else 1.0
    accents = np.sqrt(np.clip(accent / median, 0.0, MAX_ACCENT))
    return Voice(times, accents, _repeats(times, notes, np.zeros(times.shape[0], dtype=bool)), notes)


def band_flux(left: RawSamples, right: RawSamples, sample_rate: float) -> tuple[BandFlux, FluxTimes]:
    """The spectral flux of the mix in the four bands of :data:`FLUX_BANDS`, at every flux frame (step 4).

    The mix ``(left + right) / 2`` is cut into frames of :data:`FLUX_FRAME` samples every :data:`FLUX_HOP` (Hann window); the magnitude
    of each frequency is compressed as ``log(1 + FLUX_GAMMA x magnitude / the largest magnitude of the file)``; the flux of a frame in a
    band is the sum over the band's frequencies of how much each rose since the frame before, never below 0. The frames are transformed
    :data:`FLUX_CHUNK` at a time. A file shorter than two frames has no flux.

    Arrays:
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read, of the same length.

    Returns:
        ``BandFlux`` ``(flux_frames, 4)`` - the flux of the bands all, bass, middle and top at each frame after the first; and
        ``FluxTimes`` ``(flux_frames,)`` - the middle of each of those frames in seconds.
    """
    rate = _check_rate(sample_rate)
    mix = (np.asarray(left, dtype=np.float64) + np.asarray(right, dtype=np.float64)) / 2
    if mix.shape[0] < FLUX_FRAME + FLUX_HOP:
        return np.zeros((0, len(FLUX_BANDS))), np.zeros(0)
    frames = sliding_window_view(mix, FLUX_FRAME)[::FLUX_HOP]
    window = np.hanning(FLUX_FRAME)
    frequencies = np.fft.rfftfreq(FLUX_FRAME, 1.0 / rate)
    keeps = [(frequencies >= low) & (frequencies < high) for low, high in FLUX_BANDS.values()]
    largest = 0.0
    for a in range(0, frames.shape[0], FLUX_CHUNK):  # the file's largest magnitude first
        largest = max(largest, float(np.abs(np.fft.rfft(frames[a : a + FLUX_CHUNK] * window, axis=1)).max()))
    flux: BandFlux = np.zeros((frames.shape[0] - 1, len(FLUX_BANDS)))
    previous = None
    for a in range(0, frames.shape[0], FLUX_CHUNK):
        magnitudes = np.log1p(FLUX_GAMMA * np.abs(np.fft.rfft(frames[a : a + FLUX_CHUNK] * window, axis=1)) / max(largest, 1e-12))
        joined = magnitudes if previous is None else np.vstack([previous, magnitudes])
        rise = np.maximum(np.diff(joined, axis=0), 0.0)
        at = a - 1 if previous is not None else 0
        for column, keep in enumerate(keeps):
            flux[at : at + rise.shape[0], column] = rise[:, keep].sum(axis=1)
        previous = magnitudes[-1:]
    times: FluxTimes = (np.arange(1, frames.shape[0]) * FLUX_HOP + FLUX_FRAME / 2) / rate
    return flux, times


def flux_peaks(flux: ArrayLike, times: ArrayLike, factor: float = LOCAL_FACTOR) -> tuple[StartTimes, StartAccents]:
    """The peaks of one band's flux and their strengths (step 5).

    A frame is a peak when its flux is above 0, the largest within :data:`PEAK_REACH` either side, above ``factor`` (:data:`LOCAL_FACTOR`,
    or :data:`CLEAN_FACTOR` for the clean starts) times the median within :data:`LOCAL_REACH` either side (the median of every 4th frame)
    and at least :data:`ADD_RELATIVE` of the largest within :data:`LOCAL_REACH`. The strength of a peak is its flux over that largest (0.1
    to 1).

    Arrays:
        ``flux``: ``ArrayLike`` ``(flux_frames,)`` - one column of ``BandFlux``.
        ``times``: ``ArrayLike`` ``(flux_frames,)`` - the ``FluxTimes``.

    Returns:
        ``StartTimes`` ``(peaks,)`` - the seconds of the peaks, increasing; and ``StartAccents`` ``(peaks,)`` - their strengths.
    """
    values = np.asarray(flux, dtype=np.float64)
    moments = np.asarray(times, dtype=np.float64)
    if values.shape[0] == 0:
        return np.zeros(0), np.zeros(0)
    step = moments[1] - moments[0] if moments.shape[0] > 1 else 1.0
    reach = max(int(round(PEAK_REACH / step)), 1)
    wide = max(int(round(LOCAL_REACH / step)), 1)
    near_largest = sliding_window_view(np.pad(values, reach), 2 * reach + 1).max(axis=1)
    local = sliding_window_view(np.pad(values, wide, mode="edge"), 2 * wide + 1)
    local_largest = local.max(axis=1)
    local_median = np.median(local[:, ::4], axis=1)
    peaks = np.flatnonzero(
        (values > 0) & (values >= near_largest) & (values > factor * local_median) & (values >= ADD_RELATIVE * local_largest)
    )
    return moments[peaks], values[peaks] / np.maximum(local_largest[peaks], 1e-12)


def added_starts(found: ArrayLike, peaks: ArrayLike, strengths: ArrayLike, spans: list[tuple[float, float]]) -> tuple[StartTimes, StartAccents]:
    """The flux peaks that are new starts: more than :data:`ADD_NEAR` from every start of ``found``, not inside a span of ``spans``,
    each moved by the median of the offsets ``start - peak`` of the matched peaks (0 with fewer than :data:`MIN_MATCHED`), so the added
    starts follow the timing of the others (step 5).

    Arrays:
        ``found``: ``ArrayLike`` ``(starts,)`` - the voice's rise starts in seconds, increasing (``StartTimes``).
        ``peaks``: ``ArrayLike`` ``(peaks,)`` - the band's flux peaks in seconds, increasing (``StartTimes``).
        ``strengths``: ``ArrayLike`` ``(peaks,)`` - their strengths (``StartAccents``).

    Returns:
        ``StartTimes`` ``(added,)`` - the added starts in seconds, increasing; and ``StartAccents`` ``(added,)`` - their strengths.
    """
    starts = np.asarray(found, dtype=np.float64)
    times = np.asarray(peaks, dtype=np.float64)
    power = np.asarray(strengths, dtype=np.float64)
    if not times.size:
        return np.zeros(0), np.zeros(0)
    offset = 0.0
    new = np.ones(times.shape[0], dtype=bool)
    if starts.size:
        before = np.clip(np.searchsorted(starts, times), 1, starts.shape[0]) - 1
        after = np.clip(before + 1, 0, starts.shape[0] - 1)
        to_before, to_after = starts[before] - times, starts[after] - times
        nearest = np.where(np.abs(to_before) <= np.abs(to_after), to_before, to_after)
        matched = np.abs(nearest) <= ADD_NEAR
        if matched.sum() >= MIN_MATCHED:
            offset = float(np.median(nearest[matched]))
        new = ~matched
    for first, last in spans:
        new &= ~((times >= first) & (times <= last))
    return times[new] + offset, power[new]


def _merge_voice(voice: Voice, peaks: StartTimes, strengths: StartAccents, low: int, high: int, windows: NoteStrengths, spans: list[tuple[float, float]]) -> Voice:
    """The voice with its added flux starts, in time order, the repeats marked again (added starts never repeat) (step 6).

    Arrays:
        ``peaks``: ``StartTimes`` ``(peaks,)`` - the voice's band peaks; ``strengths``: ``StartAccents`` ``(peaks,)`` - their strengths.
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the note strengths, for the note of each added start.

    Returns:
        ``Voice`` - the merged voice.
    """
    new, power = added_starts(voice.times, peaks, strengths, spans)
    if not new.size:
        return voice
    window = np.clip((new / WINDOW_SECONDS).astype(np.int64) + 1, 0, windows.shape[0] - 1)
    notes = low + np.argmax(windows[window, low:high], axis=1)
    median = float(np.median(strengths)) if strengths.size else 1.0
    accents = np.sqrt(np.clip(power / max(median, 1e-9), 0.0, MAX_ACCENT))
    times = np.concatenate([voice.times, new])
    order = np.argsort(times, kind="stable")
    times = times[order]
    all_notes = np.concatenate([voice.notes, notes]).astype(np.int64)[order]
    added = np.concatenate([np.zeros(voice.times.shape[0], dtype=bool), np.ones(new.shape[0], dtype=bool)])[order]
    return Voice(times, np.concatenate([voice.accents, accents])[order], _repeats(times, all_notes, added), all_notes)


def starts_from_rises(windows: NoteStrengths, rises: NoteRises, spans: TrillSpans, left: RawSamples, right: RawSamples, sample_rate: float) -> VoiceStarts:
    """Steps 3 to 6, for a caller that has found the trills and the rises (``rhythm_templates`` needs the rises too).

    Arrays:
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window.
        ``rises``: ``NoteRises`` ``(windows, 84)`` - the rise of each note, the trills left out (``note_onsets.note_rises``).
        ``spans``: ``TrillSpans`` ``(spans, 3)`` - the trills (``trills.find_trills``).
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read.

    Returns:
        ``VoiceStarts`` - the three voices.
    """
    return start_sets(windows, rises, spans, left, right, sample_rate)[0]


def start_sets(windows: NoteStrengths, rises: NoteRises, spans: TrillSpans, left: RawSamples, right: RawSamples, sample_rate: float) -> tuple[VoiceStarts, VoiceStarts]:
    """Steps 3 to 7: the starts of the voices with all their added flux starts (as :func:`starts_from_rises`), and the **clean** starts
    (revision 1): the same rise starts, with added starts only in :data:`CLEAN_VOICES` and only from flux peaks above :data:`CLEAN_FACTOR`
    times the local median. The rise starts and the flux are measured once.

    Arrays:
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window.
        ``rises``: ``NoteRises`` ``(windows, 84)`` - the rise of each note, the trills left out (``note_onsets.note_rises``).
        ``spans``: ``TrillSpans`` ``(spans, 3)`` - the trills (``trills.find_trills``).
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read.

    Returns:
        Two ``VoiceStarts``: all the starts (for the reading) and the clean starts (for Music Character's Rhythmic fit).
    """
    rate = _check_rate(sample_rate)
    strengths = np.asarray(windows, dtype=np.float64)
    flux, times = band_flux(left, right, rate)
    trills = [(float(first) * WINDOW_SECONDS, (float(last) + 1) * WINDOW_SECONDS + TRILL_TAIL, int(lowest)) for first, last, lowest in np.asarray(spans).reshape(-1, 3)]
    columns = list(FLUX_BANDS)
    voices, clean = {}, {}
    for name, (low, high) in VOICES.items():
        voice = _rise_voice(rises, low, high, left, right, rate)
        reaching = [(first, last) for first, last, lowest in trills if high > lowest - 1]
        merged = {}
        for factor in (LOCAL_FACTOR, CLEAN_FACTOR):
            if factor == CLEAN_FACTOR and name not in CLEAN_VOICES:
                merged[factor] = voice
                continue
            peaks, strengths_of_peaks = flux_peaks(flux[:, columns.index(name)], times, factor) if flux.shape[0] else (np.zeros(0), np.zeros(0))
            keep = strengths_of_peaks >= ADD_RELATIVE
            merged[factor] = _merge_voice(voice, peaks[keep], strengths_of_peaks[keep], low, high, strengths, reaching)
        voices[name], clean[name] = merged[LOCAL_FACTOR], merged[CLEAN_FACTOR]
    return VoiceStarts(voices["bass"], voices["middle"], voices["top"]), VoiceStarts(clean["bass"], clean["middle"], clean["top"])


def voice_starts(windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float) -> VoiceStarts:
    """When the notes of each voice begin (steps 1 to 6): the trills, the rises, then :func:`starts_from_rises`.

    Arrays:
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window.
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read, of the same length.

    Returns:
        ``VoiceStarts`` - the three voices.
    """
    strengths = np.asarray(windows, dtype=np.float64)
    if strengths.ndim != 2 or strengths.shape[1] < 84:
        raise ValueError("The note strengths must be a (windows, 88) array.")
    spans = find_trills(left, right, sample_rate, strengths.shape[0])
    return starts_from_rises(strengths, note_rises(strengths, spans), spans, left, right, sample_rate)
