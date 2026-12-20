"""The ``recent_notes``: which notes started recently and how strongly, for the Energy graphs picture (feature 048).

The Energy graphs show only what happened lately. Each of the 84 notes keeps a **recent value**:

* **The starts.** The note starts are those Rhythm Circles used until feature 055 (``note_onsets.start_moments``: the peaks of the rise of the 60 ms
  analysis windows without the notes of trills, placed on the waveform). A note **takes part** in a start when its own rise in
  the start's window (``note_onsets.note_rises``) is above 0 and at least half (:data:`FOLLOW_SHARE`) of the largest rise of any
  note in that window: about 2 or 3 notes for a piano note (the note and its strongest partial), 5 to 7 for a band's chord.
  It must also be at least as strong in that window as both notes a semitone away (the **neighbour rule**,
  :func:`neighbour_peaks`): a played note leaks into its neighbours, which used to light a C#4 beside every C4.
* **What a start adds.** A note that takes part adds its **quasi-decibel** value in that window (``energy_graphs.quasi_db``:
  ``log10(strength) / log10(loudest strength of the file)``, 0 to 1), the user's "quasi-amplitude" (:func:`start_amounts`).
* **The decay.** Between starts each value halves every **half-life** seconds (the Decay half-life setting, 0.25 to 10 s,
  default 2.5 s): each note on its own, nothing passed to another note. So a note started often in a short time climbs
  further than a note started once (:func:`note_values`). Seconds, not frames: the frame rate changes nothing.
* **The sections.** The piece is cut into sections of similar overall **harmonic energy** (the sum of the strengths of the 84
  notes of a window, :func:`window_energy`), on the scale of seconds: a boundary is where the level (decibels of the 3 s moving
  average) 2 s after differs from the level 2 s before by 6 dB or more (the largest such change nearby), and a section is at
  least 4 s long (:func:`section_bounds`, :func:`frame_sections`).
* **The reference.** The value drawn in the last color of the colormap. A **peak** of some frames is the 90th percentile
  (:data:`PEAK_PERCENTILE`) of their largest values (the single highest value is an outlier that left nearly every bar dark).
  In each section the reference is the geometric mean (:data:`BOOST`) of the section's peak and the file's peak, never above the
  file's peak, so soft sections are boosted but stay dimmer than loud ones and the loudest section uses the file's peak; it
  changes smoothly over 1 s (:data:`RAMP`) at the boundaries (:func:`peak_reference`). The place of a bar in the colormap is
  ``min(value / reference, 1)`` (:func:`color_levels`).

All the defaults were measured on the nine sample files (``specs/048-recent-notes-histogram/research.md``). The values of every
frame are kept (``RecentNoteData.values``). Since feature 049 the same starts and amounts, and the strengths of the windows,
also vote for the two **key areas** (``key_area.key_area_data``, with its own Key half-life: revision 3's signature and energy
rows), kept in ``RecentNoteData.key``; the keyboard's numbers do not depend on them.

Order of operations:
    1. Check the half-life - ``check_half_life()`` (called by ``recent_note_data()``).
    2. Find the starts and the trills - ``note_onsets.start_moments()`` - ``StartTimes`` ``(starts,)``, ``StartWindows``
       ``(picked,)``, ``StartOwners`` ``(picked,)``, ``TrillSpans`` ``(spans, 3)``; then the rise of each note -
       ``note_onsets.note_rises()`` - ``NoteRises`` ``(windows, 84)``, from ``NoteStrengths`` ``(windows, 88)``.
    3. What each start adds to each note - ``start_amounts()`` (with ``neighbour_peaks()``: ``NeighbourPeaks``
       ``(picked, 84)``, and ``energy_graphs.quasi_db()``: ``QuasiDecibels`` ``(windows, 84)``) - ``StartAmounts``
       ``(starts, 84)``.
    4. The recent value of each note at the middle of each frame - ``note_values()`` - ``RecentValues`` ``(frames, 84)``.
    5. The harmonic energy of each window - ``window_energy()`` - ``WindowEnergy`` ``(windows,)``; the section boundaries -
       ``section_bounds()`` - ``SectionBounds`` ``(bounds,)``; the section of each frame - ``frame_sections()`` -
       ``SectionIndex`` ``(frames,)``.
    6. The reference of each frame - ``peak_reference()`` - ``PeakReference`` ``(frames,)``.
    7. The place of each bar in the colormap - ``color_levels()`` - ``ColorLevels`` ``(frames, 84)``.
    8. The two key areas from the same starts and amounts and from the windows - ``key_area.key_area_data()`` - a
       ``KeyAreaData`` (``KeyVotes`` ``(frames, 12)`` and ``KeyLevels`` ``(frames, 12)`` for the signature row and for the
       energy row); everything in a ``RecentNoteData`` (``recent_note_data()``, which the job calls once for an Energy graphs
       job). ``key_areas()`` makes only steps 2, 3 and 8, with a half-life of its own for each row (the Harmonograph).
"""

import math
import numbers
from dataclasses import dataclass

import numpy as np

from .array_types import (
    ArrayLike,
    ColorLevels,
    Moments,
    NeighbourPeaks,
    NoteRises,
    NoteStrengths,
    PeakReference,
    RecentValues,
    SectionBounds,
    SectionIndex,
    StartAmounts,
    StartOwners,
    StartTimes,
    StartWindows,
    WindowEnergy,
)
from .buffer_interval import BUFFER_INTERVAL_MS
from .energy_graphs import quasi_db
from .key_area import DEFAULT_KEY_HALF_LIFE, KeyAreaData, check_key_half_life, key_area_data
from .note_onsets import note_rises, start_moments

NOTES = 84  # the notes that have a bar
FOLLOW_SHARE = 0.5  # a note takes part in a start when its rise is at least this share of the largest rise in the start's window

MIN_HALF_LIFE = 0.25  # seconds
MAX_HALF_LIFE = 10.0
HALF_LIFE_STEP = 0.25
DEFAULT_HALF_LIFE = 2.5  # measured: the best contrast on the sample files (research Decision 3)
HALF_LIFE_MESSAGE = (
    f"The decay half-life must be a number of seconds from {MIN_HALF_LIFE:g} to {MAX_HALF_LIFE:g} in steps of {HALF_LIFE_STEP:g}."
)

SECTION_SMOOTH = 3.0  # seconds: the moving average of the window energy
SECTION_LOOK = 2.0  # seconds: the level after and before a window are compared this far from it
SECTION_JUMP_DB = 6.0  # the smallest change of level, in decibels, that makes a boundary
MIN_SECTION = 4.0  # seconds: the shortest section
PEAK_PERCENTILE = 90.0  # the peak of some frames: this percentile of their largest values
BOOST = 0.5  # the weight of the section's peak in the reference (0.5: the geometric mean with the file's peak)
RAMP = 1.0  # seconds: the reference is smoothed (in logarithms) over this time


@dataclass(frozen=True)
class RecentNoteData:
    """What the Energy graphs draw, one row per frame.

    Attributes:
        ``values``: ``RecentValues`` ``(frames, 84)`` - the recent value of each note at the middle of each frame (kept for later
            work on the key or the mode).
        ``reference``: ``PeakReference`` ``(frames,)`` - the value drawn in the last color of the colormap in each frame.
        ``levels``: ``ColorLevels`` ``(frames, 84)`` - the place of each bar in the colormap, 0 to 1.
        ``key``: ``KeyAreaData`` - the two key areas at each frame (feature 049, revision 3): ``KeyVotes`` ``(frames, 12)``
            and ``KeyLevels`` ``(frames, 12)`` for the signature row and for the energy row.
    """

    values: RecentValues
    reference: PeakReference
    levels: ColorLevels
    key: KeyAreaData

    @property
    def frame_count(self) -> int:
        """The number of frames: the length of axis 0 of ``levels``."""
        return int(self.levels.shape[0])


def check_half_life(value: object) -> float:
    """Return ``value`` as a ``float`` when it is a number of seconds from 0.25 to 10 in steps of 0.25 (a bool, a string, a
    non-finite number or a number between two steps is refused with :data:`HALF_LIFE_MESSAGE`)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or not MIN_HALF_LIFE <= value <= MAX_HALF_LIFE
        or value % HALF_LIFE_STEP != 0
    ):
        raise ValueError(HALF_LIFE_MESSAGE)
    return float(value)


def _float_array(values: ArrayLike, what: str, ndim: int) -> ArrayLike:
    """``values`` as a float64 array of ``ndim`` dimensions of finite numbers that are not negative; else a ``ValueError`` naming
    ``what``. The return is typed with the widest honest type because it serves several kinds; in practice it is a float64 numpy
    array of the same shape, and each caller annotates it with its own alias.

    Arrays:
        ``values``: ``ArrayLike`` - any of the arrays of this module (its shape is checked by the caller).

    Returns:
        ``ArrayLike`` - the same numbers as a float64 array of the same shape.
    """
    try:
        array = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError):
        raise ValueError(f"The {what} must be numbers.") from None
    if array.ndim != ndim or (array.size and (not np.isfinite(array).all() or array.min() < 0)):
        raise ValueError(f"The {what} must be a {ndim}-D array of finite numbers that are not negative.")
    return array


def neighbour_peaks(values: ArrayLike) -> NeighbourPeaks:
    """Which of the 84 notes are at least as strong as both notes a semitone away, in each window: a bool array ``(windows, 84)``.

    A note leaks into the bins next to it, so a played note also gives its neighbours some strength; only a note at least as
    strong as both neighbours can be a played note (the neighbour rule). The lowest note has no neighbour below; the note above
    the 84th is the 85th of the 88 (none when only 84 are given). Equal strengths count as peaks, so silence (all 0) is all
    ``True`` (the rise rule removes it).

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in some 60 ms windows (``NoteStrengths``; 84
            columns or more).

    Returns:
        ``NeighbourPeaks`` ``(windows, 84)`` - ``True`` where a note is not weaker than either neighbour.
    """
    strengths: NoteStrengths = _float_array(values, "note strengths", 2)
    if strengths.shape[1] < NOTES:
        raise ValueError(f"The note strengths must be a (windows, {NOTES} or more) array.")
    own = strengths[:, :NOTES]
    peaks = np.ones(own.shape, dtype=bool)
    peaks[:, 1:] &= own[:, 1:] >= own[:, :-1]
    peaks[:, :-1] &= own[:, :-1] >= own[:, 1:]
    if strengths.shape[1] > NOTES:
        peaks[:, -1] &= own[:, -1] >= strengths[:, NOTES]
    return peaks


def start_amounts(values: ArrayLike, rises: ArrayLike, windows: ArrayLike, owners: ArrayLike, starts: int) -> StartAmounts:
    """What each start adds to each note: a float64 array ``(starts, 84)``.

    For each pick ``k`` (window ``windows[k]``, which became start ``owners[k]``) a note takes part when its rise in that window
    is above 0 and at least :data:`FOLLOW_SHARE` of the largest rise of the window, and its strength in that window is at least
    that of both notes a semitone away (:func:`neighbour_peaks`); it adds its quasi-decibel value in that window
    (``quasi_db`` with the loudest of the 84 notes of the whole file as the peak). Picks that became the same start add up. The
    inputs are not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms window (``NoteStrengths``).
        ``rises``: ``ArrayLike`` ``(windows, 84)`` - the rise of each note in each window (``NoteRises``).
        ``windows``: ``ArrayLike`` ``(picked,)`` - the window of each pick (``StartWindows``).
        ``owners``: ``ArrayLike`` ``(picked,)`` - the start each pick became (``StartOwners``), each below ``starts``.

    Returns:
        ``StartAmounts`` ``(starts, 84)`` - the quasi-decibel value each start adds to each note, 0 for a note that did not take part.
    """
    strengths: NoteStrengths = _float_array(values, "note strengths", 2)
    rise: NoteRises = _float_array(rises, "rises", 2)
    picks: StartWindows = np.asarray(windows)
    became: StartOwners = np.asarray(owners)
    count = int(starts)
    if strengths.shape[1] < NOTES or rise.shape != (strengths.shape[0], NOTES):
        raise ValueError(f"The note strengths must be (windows, {NOTES} or more) and the rises (windows, {NOTES}) for the same windows.")
    for name, array, top in (("windows", picks, strengths.shape[0]), ("owners", became, count)):
        if array.ndim != 1 or (array.size and (array.dtype.kind not in "iu" or array.min() < 0 or array.max() >= top)):
            raise ValueError(f"The {name} must be a 1-D array of whole numbers from 0 to {top - 1}.")
    if picks.shape != became.shape:
        raise ValueError("There must be one owner for each window.")
    amounts = np.zeros((count, NOTES))
    if not picks.size:
        return amounts
    quasi = quasi_db(strengths)[picks]
    at = rise[picks]
    largest = at.max(axis=1, keepdims=True)
    taking = (at > 0) & (at >= FOLLOW_SHARE * largest) & neighbour_peaks(strengths[picks])
    np.add.at(amounts, became, np.where(taking, quasi, 0.0))
    return amounts


def note_values(times: ArrayLike, amounts: ArrayLike, moments: ArrayLike, half_life: float) -> RecentValues:
    """The recent value of each note at each moment: a float64 array ``(moments, 84)``.

    The value of a note at moment ``m`` is the sum, over the starts at or before ``m``, of ``amount * 2 ** (-(m - time) /
    half_life)``: each start's amount halves every ``half_life`` seconds, each note on its own. The inputs are not changed.

    Arrays:
        ``times``: ``ArrayLike`` ``(starts,)`` - the seconds of the starts, not decreasing (``StartTimes``).
        ``amounts``: ``ArrayLike`` ``(starts, 84)`` - what each start adds to each note (``StartAmounts``).
        ``moments``: ``ArrayLike`` ``(frames,)`` - the seconds at which the values are wanted, not decreasing (``Moments``).

    Returns:
        ``RecentValues`` ``(frames, 84)`` - the recent value of each note at each moment, 0 or more.
    """
    life = check_half_life(half_life)
    start_times: StartTimes = _float_array(times, "start times", 1)
    adds: StartAmounts = _float_array(amounts, "amounts", 2) if np.size(amounts) else np.zeros((start_times.shape[0], NOTES))
    at: Moments = _float_array(moments, "moments", 1)
    if adds.shape != (start_times.shape[0], NOTES):
        raise ValueError(f"The amounts must be (starts, {NOTES}): one row for each start.")
    if (np.diff(start_times) < 0).any() or (np.diff(at) < 0).any():
        raise ValueError("The start times and the moments must not decrease.")
    rate = math.log(2.0) / life
    out = np.zeros((at.shape[0], NOTES))
    state = np.zeros(NOTES)
    last = 0.0
    edges = np.searchsorted(at, start_times, side="left")  # start j adds to the moments from edges[j] on
    for j in range(start_times.shape[0]):
        stop = edges[j]
        # the moments before this start (and after the one before) see the state of the start before, decayed
        begin = edges[j - 1] if j else stop
        if stop > begin:
            out[begin:stop] = state * np.exp(-rate * (at[begin:stop] - last))[:, None]
        state = state * math.exp(-rate * (start_times[j] - last)) + adds[j]
        last = float(start_times[j])
    begin = edges[-1] if start_times.shape[0] else at.shape[0]
    if begin < at.shape[0]:
        out[begin:] = state * np.exp(-rate * (at[begin:] - last))[:, None]
    return out


def window_energy(values: ArrayLike) -> WindowEnergy:
    """The harmonic energy of each analysis window: the sum of the strengths of its 84 notes, a float64 array ``(windows,)``.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms window (``NoteStrengths``).

    Returns:
        ``WindowEnergy`` ``(windows,)`` - the sum of the strengths of the 84 notes of each window, 0 or more.
    """
    strengths: NoteStrengths = _float_array(values, "note strengths", 2)
    if strengths.shape[1] < NOTES:
        raise ValueError(f"The note strengths must be a (windows, {NOTES} or more) array.")
    return strengths[:, :NOTES].sum(axis=1)


def section_bounds(energy: ArrayLike) -> SectionBounds:
    """The seconds at which a new section begins: a float64 array ``(bounds,)``, strictly increasing.

    The level of a window is ``20 log10`` of the average energy of the windows within :data:`SECTION_SMOOTH` seconds around it
    (only the windows of the file are averaged). A window is a candidate when the level :data:`SECTION_LOOK` seconds after it
    differs from the level that far before it by at least :data:`SECTION_JUMP_DB`, and by at least as much as at the windows next
    to it. From the start of the file, a candidate is a boundary when it is at least :data:`MIN_SECTION` seconds after the
    boundary before (the start of the file being the first) and before it from the end of the file. A boundary is the time of the
    beginning of its window. Silence (all 0) has no boundary.

    Arrays:
        ``energy``: ``ArrayLike`` ``(windows,)`` - the harmonic energy of each 60 ms window (``WindowEnergy``).

    Returns:
        ``SectionBounds`` ``(bounds,)`` - the seconds of the beginning of each section after the first.
    """
    level_of: WindowEnergy = _float_array(energy, "window energies", 1)
    count = level_of.shape[0]
    step = BUFFER_INTERVAL_MS / 1000
    if not count or level_of.max() <= 0:
        return np.zeros(0)
    half = int(round(SECTION_SMOOTH / step / 2))
    kernel = np.ones(2 * half + 1)
    average = np.convolve(level_of, kernel, mode="same") / np.convolve(np.ones(count), kernel, mode="same")
    level = 20.0 * np.log10(np.maximum(average, average.max() * 1e-9))
    look = int(round(SECTION_LOOK / step))
    shortest = int(round(MIN_SECTION / step))
    change = np.zeros(count)
    if count > 2 * look:
        change[look : count - look] = np.abs(level[2 * look :] - level[: count - 2 * look])
    bounds = [0]
    for window in range(1, count - 1):
        if change[window] < SECTION_JUMP_DB or change[window] < change[window - 1] or change[window] < change[window + 1]:
            continue
        if window - bounds[-1] >= shortest and count - window >= shortest:
            bounds.append(window)
    return np.asarray(bounds[1:], dtype=np.float64) * step


def frame_sections(bounds: ArrayLike, moments: ArrayLike) -> SectionIndex:
    """The section of each moment: an int64 array ``(frames,)``, 0 before the first boundary and one more after each.

    Arrays:
        ``bounds``: ``ArrayLike`` ``(bounds,)`` - the seconds at which the sections after the first begin (``SectionBounds``).
        ``moments``: ``ArrayLike`` ``(frames,)`` - the middle of each frame in seconds (``Moments``).

    Returns:
        ``SectionIndex`` ``(frames,)`` - the section of each frame.
    """
    edges: SectionBounds = _float_array(bounds, "section bounds", 1)
    at: Moments = _float_array(moments, "moments", 1)
    return np.searchsorted(edges, at, side="right").astype(np.int64)


def _peak(largest: ArrayLike) -> float:
    """The peak of some frames: the :data:`PEAK_PERCENTILE` percentile of their largest values (0 for no frame).

    Arrays:
        ``largest``: ``ArrayLike`` ``(frames,)`` - the largest recent value of each frame (the maximum over the notes of each row of
            ``RecentValues``).
    """
    array = np.asarray(largest, dtype=np.float64)
    return float(np.percentile(array, PEAK_PERCENTILE)) if array.size else 0.0


def peak_reference(recent: ArrayLike, sections: ArrayLike, frame_rate: float) -> PeakReference:
    """The value drawn in the last color of the colormap in each frame: a float64 array ``(frames,)``, above 0.

    The file's peak and each section's peak are the :data:`PEAK_PERCENTILE` percentile of the largest values of their frames. The
    reference of a section is ``file_peak ** (1 - BOOST) * section_peak ** BOOST``, never above the file's peak (so the loudest
    sections get the file's peak); then its logarithm is averaged over :data:`RAMP` seconds of frames (``frame_rate`` frames a
    second), so it changes smoothly at a boundary. With no value above 0 in the file it is 1 everywhere.

    Arrays:
        ``recent``: ``ArrayLike`` ``(frames, 84)`` - the recent value of each note in each frame (``RecentValues``).
        ``sections``: ``ArrayLike`` ``(frames,)`` - the section of each frame (``SectionIndex``).

    Returns:
        ``PeakReference`` ``(frames,)`` - the reference of each frame, above 0.
    """
    values: RecentValues = _float_array(recent, "recent values", 2)
    index: SectionIndex = np.asarray(sections)
    if isinstance(frame_rate, (bool, np.bool_)) or not isinstance(frame_rate, numbers.Real) or not math.isfinite(frame_rate) or frame_rate <= 0:
        raise ValueError("The frame rate must be a positive number.")
    if index.shape != (values.shape[0],) or (index.size and (index.dtype.kind not in "iu" or index.min() < 0)):
        raise ValueError("The sections must be one whole number of 0 or more for each frame.")
    frames = values.shape[0]
    if not frames:
        return np.zeros(0)
    largest = values.max(axis=1) if values.shape[1] else np.zeros(frames)
    file_peak = _peak(largest)
    if file_peak <= 0:
        return np.ones(frames)
    floor = file_peak * 1e-6  # a silent section: any reference above 0 draws it in the first color
    by_section = np.full(int(index.max()) + 1, file_peak)
    for section in np.unique(index):
        own = max(_peak(largest[index == section]), floor)
        by_section[section] = min(file_peak ** (1.0 - BOOST) * own**BOOST, file_peak)
    logs = np.log(by_section[index])
    width = max(1, int(round(RAMP * float(frame_rate))))
    padded = np.pad(logs, (width // 2, width - 1 - width // 2), mode="edge")
    return np.exp(np.convolve(padded, np.ones(width) / width, mode="valid"))


def color_levels(recent: ArrayLike, reference: ArrayLike) -> ColorLevels:
    """The place of each bar in the colormap: ``min(value / reference, 1)``, a float64 array ``(frames, 84)`` from 0 to 1.

    Arrays:
        ``recent``: ``ArrayLike`` ``(frames, 84)`` - the recent value of each note in each frame (``RecentValues``).
        ``reference``: ``ArrayLike`` ``(frames,)`` - the reference of each frame, above 0 (``PeakReference``).

    Returns:
        ``ColorLevels`` ``(frames, 84)`` - 0 for the first color of the colormap, 1 for the last.
    """
    values: RecentValues = _float_array(recent, "recent values", 2)
    peak: PeakReference = _float_array(reference, "references", 1)
    if peak.shape != (values.shape[0],) or (peak.size and peak.min() <= 0):
        raise ValueError("The references must be one number above 0 for each frame.")
    return np.minimum(values / peak[:, None], 1.0)


def recent_note_data(
    values: ArrayLike,
    left: ArrayLike,
    right: ArrayLike,
    sample_rate: float,
    frame_rate: float,
    frames: int,
    half_life: float,
    key_half_life: float = DEFAULT_KEY_HALF_LIFE,
) -> RecentNoteData:
    """Everything the Energy graphs draw, for ``frames`` frames of ``frame_rate`` a second, from the analysis of a file.

    The middle of frame ``f`` is at ``(f + 0.5) / frame_rate`` seconds. The steps are those of the module's order of operations;
    ``key_half_life`` is the Key half-life of the key votes (feature 049) and changes nothing of ``values``, ``reference`` and
    ``levels``.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms window after the noise floor
            (``NoteStrengths``).
        ``left``, ``right``: ``ArrayLike`` ``(samples,)`` - the two channels of the file as read (``RawSamples``).

    Returns:
        A ``RecentNoteData`` with ``RecentValues`` ``(frames, 84)``, ``PeakReference`` ``(frames,)``, ``ColorLevels``
        ``(frames, 84)`` and the ``KeyAreaData`` of the key area.
    """
    life = check_half_life(half_life)
    key_life = check_key_half_life(key_half_life)
    count = _frame_count(frame_rate, frames)
    times, picks, owners, spans = start_moments(values, left, right, sample_rate)
    amounts = start_amounts(values, note_rises(values, spans), picks, owners, times.shape[0])
    moments = (np.arange(count) + 0.5) / float(frame_rate)
    recent = note_values(times, amounts, moments, life)
    sections = frame_sections(section_bounds(window_energy(values)), moments)
    reference = peak_reference(recent, sections, frame_rate)
    return RecentNoteData(recent, reference, color_levels(recent, reference), key_area_data(times, amounts, values, moments, key_life))


def _frame_count(frame_rate: float, frames: int) -> int:
    """``frames`` as a whole number, once the frame rate is checked to be a positive number and ``frames`` not negative."""
    if isinstance(frame_rate, (bool, np.bool_)) or not isinstance(frame_rate, numbers.Real) or not math.isfinite(frame_rate) or frame_rate <= 0:
        raise ValueError("The frame rate must be a positive number.")
    count = int(frames)
    if count < 0:
        raise ValueError("The number of frames must not be negative.")
    return count


def key_areas(
    values: ArrayLike,
    left: ArrayLike,
    right: ArrayLike,
    sample_rate: float,
    frame_rate: float,
    frames: int,
    key_half_life: float = DEFAULT_KEY_HALF_LIFE,
    tone_half_life: float | None = None,
) -> KeyAreaData:
    """Only the two key areas of :func:`recent_note_data` (steps 2, 3 and 8 of the module's order of operations), for a picture
    that needs nothing else: the recent values, the sections and the reference are not made.

    ``key_half_life`` is the half-life of the signature votes and ``tone_half_life`` that of the energy votes (the tonal centre);
    without ``tone_half_life`` both rows fade at ``key_half_life``, as in :func:`recent_note_data`.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms window after the noise floor
            (``NoteStrengths``).
        ``left``, ``right``: ``ArrayLike`` ``(samples,)`` - the two channels of the file as read (``RawSamples``).

    Returns:
        A ``KeyAreaData`` with ``KeyVotes`` ``(frames, 12)`` and ``KeyLevels`` ``(frames, 12)`` for both rows.
    """
    key_life = check_key_half_life(key_half_life)
    tone_life = key_life if tone_half_life is None else check_key_half_life(tone_half_life)
    count = _frame_count(frame_rate, frames)
    times, picks, owners, spans = start_moments(values, left, right, sample_rate)
    amounts = start_amounts(values, note_rises(values, spans), picks, owners, times.shape[0])
    moments = (np.arange(count) + 0.5) / float(frame_rate)
    return key_area_data(times, amounts, values, moments, key_life, tone_life)
