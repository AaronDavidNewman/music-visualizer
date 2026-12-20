"""The ``key_area``: which key the music suggests now, two ways, for the Energy graphs (feature 049, revision 3).

Two rows of 12 bars, each voted on its own and each fading at the **key half-life** (the Key half-life setting, 1 to 60 s,
default 16 s):

* **Signature** (the "theory" key). At every note start (the starts of ``recent_notes``: those of Rhythm Circles, trills left
  out) each note that took part (``recent_notes.start_amounts`` above 0: it rose at least half as much as the note that rose
  most and is not weaker than either semitone neighbour) gives **one vote to every key whose key signature holds it**: the 7
  major keys whose scale has its pitch (:data:`MAJOR_SCALE`; an F votes for every key but G, D, A, E, B and F#, the keys with
  an F# in their signature). A key signature is shared by a major key and its relative minor, so bar ``k`` stands for both
  (C for C major and A minor). Every note counts once, whatever its loudness; octaves of the same pitch in one start are
  separate notes (:func:`pitch_counts`, :func:`signature_points`). Music on the white keys of a piano favours C.
* **Energy** (the tonal centre). In every 60 ms analysis window the :data:`ENERGY_NOTES` loudest notes (of those at least as
  strong as both notes a semitone away, which leaves out the leakage around a loud note) each add their strength, as a share
  of the loudest note of the file, times the 60 ms the window stands for, to their pitch name (:func:`energy_notes`,
  :func:`pitch_energy`). Louder and longer notes give more; there is no scale, so a piece in D dorian, or a jazz tune that
  wanders through keys but keeps coming back to one, shows its centre.
* **The votes.** Each row's totals halve every key half-life seconds and grow at each start (signature) or each window (energy)
  (:func:`fade_votes`). A frame takes the totals after the last event at or before its middle (``(f + 0.5) / frame rate``
  seconds), faded to that moment, so the frame rate changes nothing (:func:`frame_votes`).
* **The colors.** A bar is at ``votes / largest votes of its row`` in the colormap (:func:`key_levels`): the leader of each
  row has the last color.

The major/minor quality of revision 2 is deferred (the user's decision, 2026-11-29); its code is kept in
``specs/049-key-area-quality/deferred/``.

This module knows nothing about the audio or the picture: it takes the start times, what each start adds to each note, and
the note strengths of the windows.

Order of operations:
    1. Check the key half-life - ``check_key_half_life()`` (called by ``key_area_data()``).
    2. Signature: count the notes of each pitch name that took part in each start - ``pitch_counts()`` - ``PitchCounts``
       ``(starts, 12)``, from the ``StartAmounts`` ``(starts, 84)`` of ``recent_notes``; the votes of each start for each key -
       ``signature_points()`` - ``KeyVotes`` ``(starts, 12)``.
    3. Energy: the notes of each window that add energy - ``energy_notes()`` - ``EnergyNotes`` ``(windows, 84)``; what each
       window adds to each pitch name - ``pitch_energy()`` - ``PitchEnergy`` ``(windows, 12)``.
    4. Add up and fade each row, event by event - ``fade_votes()`` - ``KeyVotes`` ``(events, 12)``.
    5. Sample them at the frames - ``frame_votes()`` - ``KeyVotes`` ``(frames, 12)``.
    6. The places of the bars in the colormap - ``key_levels()`` - ``KeyLevels`` ``(frames, 12)``; all in a ``KeyAreaData``
       (``key_area_data()``, which ``recent_notes.recent_note_data()`` calls).
"""

import math
import numbers
from dataclasses import dataclass

import numpy as np

from .array_types import ArrayLike, EnergyNotes, KeyLevels, KeyVotes, Moments, NoteStrengths, PitchCounts, PitchEnergy, StartAmounts, StartTimes
from .buffer_interval import BUFFER_INTERVAL_MS

KEYS = 12  # the pitch names and the keys, C (0) to B (11)
NOTES = 84  # the notes of the start amounts and of the energy
PITCH_OF_COLUMN_0 = 9  # analysis column 0 is A1: pitch A, 9 semitones above C
MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)  # the semitones above the tonic of the notes of a major scale (its key signature)
ENERGY_NOTES = 5  # the loudest notes of each window that add energy (as many as Decay's loudest notes)
WINDOW_SECONDS = BUFFER_INTERVAL_MS / 1000  # the time a window stands for: the analysis windows are this far apart

MIN_KEY_HALF_LIFE = 1.0  # seconds
MAX_KEY_HALF_LIFE = 60.0
KEY_HALF_LIFE_STEP = 1.0
DEFAULT_KEY_HALF_LIFE = 16.0  # measured with the point table of revision 1 (research Decision 4); kept for both rows
KEY_HALF_LIFE_MESSAGE = f"The key half-life must be a whole number of seconds from {MIN_KEY_HALF_LIFE:g} to {MAX_KEY_HALF_LIFE:g}."


@dataclass(frozen=True)
class KeyAreaData:
    """The two key areas at every frame.

    Attributes:
        ``signature_votes``: ``KeyVotes`` ``(frames, 12)`` - the signature votes of each key (C major/A minor first) at the
            middle of each frame.
        ``energy_votes``: ``KeyVotes`` ``(frames, 12)`` - the energy of each pitch name (C first) at the middle of each frame.
        ``signature_levels``: ``KeyLevels`` ``(frames, 12)`` - the place of each signature bar in the colormap, 0 to 1.
        ``energy_levels``: ``KeyLevels`` ``(frames, 12)`` - the place of each energy bar in the colormap, 0 to 1.
    """

    signature_votes: KeyVotes
    energy_votes: KeyVotes
    signature_levels: KeyLevels
    energy_levels: KeyLevels

    @property
    def frame_count(self) -> int:
        """The number of frames: the length of axis 0 of ``signature_levels``."""
        return int(self.signature_levels.shape[0])


def check_key_half_life(value: object) -> float:
    """Return ``value`` as a ``float`` when it is a whole number of seconds from 1 to 60 (a bool, a string, a non-finite number
    or a fraction is refused with :data:`KEY_HALF_LIFE_MESSAGE`)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or not MIN_KEY_HALF_LIFE <= value <= MAX_KEY_HALF_LIFE
        or value % KEY_HALF_LIFE_STEP != 0
    ):
        raise ValueError(KEY_HALF_LIFE_MESSAGE)
    return float(value)


def _float_array(values: ArrayLike, what: str, ndim: int, columns: int | None = None) -> ArrayLike:
    """``values`` as a float64 array of ``ndim`` dimensions (and ``columns`` columns, when given) of finite numbers that are not
    negative; else a ``ValueError`` naming ``what``. The return is typed with the widest honest type because it serves several
    kinds; in practice it is a float64 numpy array of the same shape, and each caller annotates it with its own alias.

    Arrays:
        ``values``: ``ArrayLike`` - any of the arrays of this module (its shape is checked here and by the caller).

    Returns:
        ``ArrayLike`` - the same numbers as a float64 array of the same shape.
    """
    try:
        array = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError):
        raise ValueError(f"The {what} must be numbers.") from None
    if array.ndim != ndim or (array.size and (not np.isfinite(array).all() or array.min() < 0)):
        raise ValueError(f"The {what} must be a {ndim}-D array of finite numbers that are not negative.")
    if columns is not None and array.shape[1] < columns:
        raise ValueError(f"The {what} must have {columns} columns.")
    return array


def _times(times: ArrayLike, what: str) -> StartTimes:
    """Times in seconds as a float64 array ``(n,)``, finite, 0 or more and not decreasing; else a ``ValueError``.

    Arrays:
        ``times``: ``ArrayLike`` ``(n,)`` - the start times (``StartTimes``), the window times or the frame moments (``Moments``).

    Returns:
        ``StartTimes`` ``(n,)`` - the same times as float64 (for moments, the same kind of numbers).
    """
    array: StartTimes = _float_array(times, what, 1)
    if (np.diff(array) < 0).any():
        raise ValueError(f"The {what} must not decrease.")
    return array


def _pitches() -> ArrayLike:
    """The pitch name of each of the 84 notes: analysis column ``c`` (0 = A1) is pitch ``(c + 9) % 12``, counted from C.

    Returns:
        ``ArrayLike`` ``(84,)`` - whole numbers from 0 (C) to 11 (B).
    """
    return (np.arange(NOTES) + PITCH_OF_COLUMN_0) % KEYS


def _by_pitch(values: ArrayLike) -> ArrayLike:
    """The columns of ``values`` (one for each of the 84 notes) summed by pitch name: a float64 array ``(rows, 12)``. The return
    is typed with the widest honest type because it serves two kinds (``PitchCounts``, ``PitchEnergy``); each caller annotates it.

    Arrays:
        ``values``: ``ArrayLike`` ``(rows, 84)`` - a number for each note in each row.

    Returns:
        ``ArrayLike`` ``(rows, 12)`` - the sums over the octaves, C first.
    """
    pitches = _pitches()
    out = np.zeros((values.shape[0], KEYS))
    for pitch in range(KEYS):
        out[:, pitch] = values[:, pitches == pitch].sum(axis=1)
    return out


def pitch_counts(amounts: ArrayLike) -> PitchCounts:
    """How many notes of each pitch name took part in each start: a float64 array ``(starts, 12)`` of whole numbers. A note took
    part when its amount is above 0. The input is not changed.

    Arrays:
        ``amounts``: ``ArrayLike`` ``(starts, 84)`` - what each start adds to each note (``StartAmounts``), 0 or more.

    Returns:
        ``PitchCounts`` ``(starts, 12)`` - the number of notes of each pitch name in each start, C first.
    """
    adds: StartAmounts = _float_array(amounts, "amounts", 2, NOTES)
    counts: PitchCounts = _by_pitch((adds[:, :NOTES] > 0).astype(np.float64))
    return counts


def _signature_matrix() -> ArrayLike:
    """Which keys a note of each pitch votes for: a float64 array ``(12, 12)``, row = pitch, column = key (its major tonic), 1
    when ``(pitch - key) % 12`` is in :data:`MAJOR_SCALE`, else 0. Every row and every column has 7 ones.

    Returns:
        ``ArrayLike`` ``(12, 12)`` - the matrix (rows are pitches C to B, columns keys C to B).
    """
    pitch = np.arange(KEYS)[:, None]
    key = np.arange(KEYS)[None, :]
    return np.isin((pitch - key) % KEYS, MAJOR_SCALE).astype(np.float64)


def signature_points(counts: ArrayLike) -> KeyVotes:
    """The votes each start gives each key: one for every note whose pitch is in the key's signature, a float64 array
    ``(starts, 12)``. The input is not changed.

    Arrays:
        ``counts``: ``ArrayLike`` ``(starts, 12)`` - the notes of each pitch name in each start (``PitchCounts``).

    Returns:
        ``KeyVotes`` ``(starts, 12)`` - the votes of each start for each key (C major/A minor first).
    """
    notes: PitchCounts = _float_array(counts, "pitch counts", 2, KEYS)
    return notes[:, :KEYS] @ _signature_matrix()


def energy_notes(values: ArrayLike) -> EnergyNotes:
    """The notes of each window that add energy: a boolean array ``(windows, 84)``.

    Of the 84 notes of a window, those above 0 and at least as strong as both notes a semitone away (the top note is compared
    with the 85th column when there is one) are candidates, and the :data:`ENERGY_NOTES` strongest candidates are chosen (ties
    go to the lower note). The input is not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 84 or more)`` - the strength of each note in each window (``NoteStrengths``).

    Returns:
        ``EnergyNotes`` ``(windows, 84)`` - true for the notes that add energy.
    """
    strengths: NoteStrengths = _float_array(values, "note strengths", 2, NOTES)
    own = strengths[:, :NOTES]
    candidate = own > 0
    candidate[:, 1:] &= own[:, 1:] >= own[:, :-1]
    candidate[:, :-1] &= own[:, :-1] >= own[:, 1:]
    if strengths.shape[1] > NOTES:
        candidate[:, -1] &= own[:, -1] >= strengths[:, NOTES]
    ranked = np.where(candidate, own, -1.0)
    order = np.argsort(-ranked, axis=1, kind="stable")[:, :ENERGY_NOTES]  # strongest first, the lower note first on a tie
    chosen = np.zeros(own.shape, dtype=bool)
    rows = np.arange(own.shape[0])[:, None]
    chosen[rows, order] = True
    return chosen & candidate


def pitch_energy(values: ArrayLike) -> PitchEnergy:
    """What each window adds to each pitch name: the strengths of its :func:`energy_notes`, as shares of the loudest of the 84
    notes of the whole file, times :data:`WINDOW_SECONDS`, summed by pitch name; a float64 array ``(windows, 12)``, all 0 for a
    silent file. The input is not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 84 or more)`` - the strength of each note in each window (``NoteStrengths``).

    Returns:
        ``PitchEnergy`` ``(windows, 12)`` - the energy each window adds to each pitch name, C first.
    """
    strengths: NoteStrengths = _float_array(values, "note strengths", 2, NOTES)
    own = strengths[:, :NOTES]
    peak = float(own.max()) if own.size else 0.0
    if peak <= 0:
        return np.zeros((own.shape[0], KEYS))
    adds = np.where(energy_notes(strengths), own / peak * WINDOW_SECONDS, 0.0)
    energy: PitchEnergy = _by_pitch(adds)
    return energy


def fade_votes(times: ArrayLike, points: ArrayLike, half_life: float) -> KeyVotes:
    """The totals of a row just after each event: at each event, in order, every total fades by
    ``2 ** (-(seconds since the event before) / half_life)`` and grows by the event's points. The inputs are not changed.

    Arrays:
        ``times``: ``ArrayLike`` ``(events,)`` - the seconds of the events (starts or windows), not decreasing (``StartTimes``).
        ``points``: ``ArrayLike`` ``(events, 12)`` - what each event adds to each key (``KeyVotes`` or ``PitchEnergy``).

    Returns:
        ``KeyVotes`` ``(events, 12)`` - the totals just after each event.
    """
    life = check_key_half_life(half_life)
    at = _times(times, "event times")
    adds = _float_array(points, "points", 2, KEYS) if np.size(points) else np.zeros((at.shape[0], KEYS))
    if adds.shape[0] != at.shape[0]:
        raise ValueError("There must be one row of points for each event.")
    rate = math.log(2.0) / life
    out = np.zeros((at.shape[0], KEYS))
    totals = np.zeros(KEYS)
    for j in range(at.shape[0]):  # each total depends on the one before
        totals = totals * (math.exp(-rate * (at[j] - at[j - 1])) if j else 1.0) + adds[j, :KEYS]
        out[j] = totals
    return out


def frame_votes(times: ArrayLike, votes: ArrayLike, moments: ArrayLike, half_life: float) -> KeyVotes:
    """The totals at each frame: those just after the last event at or before the frame, faded to its moment; 0 before the
    first event. Between two events every total fades by the same factor, so the ranking is decided at the events. The inputs
    are not changed.

    Arrays:
        ``times``: ``ArrayLike`` ``(events,)`` - the seconds of the events, not decreasing (``StartTimes``).
        ``votes``: ``ArrayLike`` ``(events, 12)`` - the totals just after each event (``KeyVotes``).
        ``moments``: ``ArrayLike`` ``(frames,)`` - the middle of each frame in seconds, not decreasing (``Moments``).

    Returns:
        ``KeyVotes`` ``(frames, 12)`` - the totals at each frame.
    """
    life = check_key_half_life(half_life)
    at_events = _times(times, "event times")
    at: Moments = _times(moments, "moments")
    after: KeyVotes = _float_array(votes, "votes", 2, KEYS) if np.size(votes) else np.zeros((at_events.shape[0], KEYS))
    if after.shape[0] != at_events.shape[0]:
        raise ValueError("There must be one row of votes for each event.")
    last = np.searchsorted(at_events, at, side="right") - 1  # the last event at or before each moment, -1 for none
    out = np.zeros((at.shape[0], KEYS))
    seen = last >= 0
    if seen.any():
        rate = math.log(2.0) / life
        out[seen] = after[last[seen], :KEYS] * np.exp(-rate * (at[seen] - at_events[last[seen]]))[:, None]
    return out


def key_levels(votes: ArrayLike) -> KeyLevels:
    """The place of each bar of a row in the colormap: ``votes / largest votes of the row`` in each frame, 0 to 1; all 0 in a
    frame without votes. The input is not changed.

    Arrays:
        ``votes``: ``ArrayLike`` ``(frames, 12)`` - the totals at each frame (``KeyVotes``).

    Returns:
        ``KeyLevels`` ``(frames, 12)`` - 0 for the first color of the colormap, 1 for the last.
    """
    totals: KeyVotes = _float_array(votes, "key votes", 2, KEYS)
    totals = totals[:, :KEYS]
    best = totals.max(axis=1, keepdims=True) if totals.shape[0] else np.zeros((0, 1))
    return np.divide(totals, best, out=np.zeros_like(totals), where=best > 0)


def key_area_data(
    times: ArrayLike, amounts: ArrayLike, values: ArrayLike, moments: ArrayLike, half_life: float, energy_half_life: float | None = None
) -> KeyAreaData:
    """The two key areas at every frame (the module's order of operations). Window ``w`` of ``values`` stands for the moment
    ``(w + 0.5) * WINDOW_SECONDS``, the middle of its 60 ms.

    ``half_life`` is the Key half-life of both rows; ``energy_half_life``, when given, is a half-life of its own for the energy
    row (the Tone half-life of the Harmonograph), checked the same way.

    Arrays:
        ``times``: ``ArrayLike`` ``(starts,)`` - the seconds of the starts, not decreasing (``StartTimes``).
        ``amounts``: ``ArrayLike`` ``(starts, 84)`` - what each start adds to each note (``StartAmounts``).
        ``values``: ``ArrayLike`` ``(windows, 84 or more)`` - the strength of each note in each window (``NoteStrengths``).
        ``moments``: ``ArrayLike`` ``(frames,)`` - the middle of each frame in seconds, not decreasing (``Moments``).

    Returns:
        A ``KeyAreaData`` with the ``KeyVotes`` ``(frames, 12)`` and ``KeyLevels`` ``(frames, 12)`` of both rows.
    """
    life = check_key_half_life(half_life)
    energy_life = life if energy_half_life is None else check_key_half_life(energy_half_life)
    start_times = _times(times, "start times")
    adds = _float_array(amounts, "amounts", 2, NOTES) if np.size(amounts) else np.zeros((start_times.shape[0], NOTES))
    if adds.shape[0] != start_times.shape[0]:
        raise ValueError("There must be one row of amounts for each start.")
    strengths: NoteStrengths = _float_array(values, "note strengths", 2, NOTES) if np.size(values) else np.zeros((0, NOTES))
    window_times = (np.arange(strengths.shape[0]) + 0.5) * WINDOW_SECONDS
    signature = frame_votes(start_times, fade_votes(start_times, signature_points(pitch_counts(adds)), life), moments, life)
    energy = frame_votes(window_times, fade_votes(window_times, pitch_energy(strengths), energy_life), moments, energy_life)
    return KeyAreaData(signature, energy, key_levels(signature), key_levels(energy))
