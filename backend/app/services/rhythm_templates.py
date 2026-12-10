"""The ``rhythm_templates``: the tempo, the beat division, the bar and how rhythmic the music is, read by matching the note starts against
rhythmic grids (feature 055; it replaces the tempo voting of feature 047).

A listener hears a pattern and knows the tempo from it: 1 1 1 2 1 3 is a tune in 3 at 120 with eighth notes, not 90 with sixteenths. So
instead of voting on the times between starts, every **hypothesis** of a tempo, a beat division and a bar is scored by how the starts of
the voices (``voice_starts``) fall on its grid, at moments every :data:`STEP` seconds, and the best path through the moments keeps an
established reading until the music contradicts it. Prototyped and tuned in ``docs/tools/templates1.py`` to ``templates4.py`` and scored
against the right answers of ``docs/rhythm-truth.json`` (``docs/tools/score_rhythm.py``): tempo right 93.1% (the voting 85.2%), beat
division right 99.2% (91.5%), bar right 58.8%, rhythmic right 86.5% (Music Character's beat fit 57.0%) - research of
``specs/055-rhythm-templates``.

* **Hypotheses** (:data:`HYPOTHESES`, 1272): a tempo of ``60 x 2^(0.015 k)`` beats per minute up to 180 (:data:`TEMPOS`), a feel
  (:data:`FEELS`: the beat divided in 2 with the second eighth at 0.5, 0.58 or 0.63 of the beat - swing is a spacing, not a meter - or
  divided in 3) and a bar of 2, 3 or 4 beats (:data:`BARS`).
* **The grid of a beat** (:func:`slot_table`): straight, the beat, its 16ths and its 8th (values :data:`BEAT`, :data:`SUBSUB`,
  :data:`SUB`); swung, the beat and the late 8th only; in 3, the beat, its thirds and sixths. A start within the tolerance of a slot earns
  the slot's value, any other start :data:`OFF`; what a randomly placed start would earn is subtracted, so a denser grid gains nothing from
  spread-out starts. Each start counts by its voice (:data:`VOICE_WEIGHTS`, the bass most), its accent, :data:`REPEAT_BONUS` when it
  repeats a note, and a triangle of :data:`HALF` seconds around the moment (the weights are **banded**: a start reaches 13 moments).
  A beat with no start of any voice costs :data:`EMPTY`; a beat holding starts near a third and two thirds of it (the 1 1 1 figure)
  counts :data:`TRIPLET_FIGURE` for the beat divided in 3 and against a swung beat; an accented start on the downbeat earns
  :data:`DOWN_BONUS` (the phase within the beat and the beat of the downbeat are the best for each hypothesis). The total over the
  weights, less a preference for tempos near :data:`PRIOR_CENTER` and for straight duple time, is the hypothesis' score.
* **The bar repeats** (:func:`repetition`): the pattern of note rises of the windows is compared with itself a lag later; a hypothesis
  whose bar and its multiples (1 to 4 bars, up to :data:`REPEAT_MAX`) are lags where the pattern recurs more than at the lags around them
  gains :data:`REPEAT_GAIN` times that contrast (the user's "repeating pitches").
* **The path** (:func:`best_path`): the Viterbi path through the moments, a change of tempo, swing, beat division or bar costing
  :data:`TEMPO_COST` per octave plus :data:`SWITCH_COST`, :data:`SWING_COST`, :data:`METER_COST`, :data:`BAR_COST`: an established
  reading is kept until the music contradicts it (the user's listening principle).
* **The downbeats** (:func:`place_downbeats`): each moment with starts near it proposes the downbeat of its reading nearest to it; the
  proposals are merged, kept at least half a bar apart, and a long gap (a silence) is filled at the bar length before it.
* **The fit**: the score of the path's hypothesis at each moment. **The clean fit** (revision 1, 2026-12-09): the score of the same
  hypothesis with the clean starts of ``voice_starts.start_sets`` (no flux starts added in the bass, only sharp ones in the middle and
  top; only the hypotheses on the path are scored again); :func:`rhythmic_fit` gives its median over twice the Response time either
  side, for Music Character's Rhythmic bar. The added flux starts of sustained low brass are noise that dilutes the fit (Thunderer.wav's
  Rhythmic level fell at 72-100 s while the bass quarters went on); with the clean fit and the scale 0.52-0.67 the Rhythmic level is
  right in 93.9% of the moments (86.4% before; Thunderer 52.8% to 99.5%, almost2 46.4% to 82.5%), the reading unchanged
  (``docs/tools/added_starts_variants.py``, ``docs/tools/tune_rhythmic_scale.py``).

Order of operations:
    1. Find the trills and the rise of each note - ``trills.find_trills()`` (``TrillSpans`` ``(spans, 3)``) and ``note_onsets.note_rises()``
       (``NoteRises`` ``(windows, 84)``), from ``NoteStrengths`` ``(windows, 88)`` and the ``RawSamples`` ``(samples,)`` of the two channels.
    2. Find the starts of the voices - ``voice_starts.start_sets()`` - two ``VoiceStarts`` (``StartTimes``, ``StartAccents``,
       ``StartRepeats``, ``StartNotes``, each ``(starts,)``, for the bass, middle and top): all the starts, and the clean starts.
    3. Measure the recurrence of the rise pattern - ``repetition()`` - ``RepeatContrast`` ``(moments, lags)``, and its contrast at the
       bars of each hypothesis - ``_contrast_at()``.
    4. Score every hypothesis at every moment - ``template_scores()`` - ``TemplateScores`` ``(moments, 1272)``, ``TemplatePhases``
       ``(moments, 1272, 2)`` (the winning phase and downbeat offset), ``MomentFlags`` ``(moments,)`` (where a start is near) and
       ``Moments`` ``(moments,)``.
    5. Choose the path - ``best_path()`` - ``Indices`` ``(moments,)``: the hypothesis at each moment.
    6. Place the downbeats - ``place_downbeats()`` - ``DownbeatTimes`` ``(downbeats,)``.
    7. Score the path's hypotheses with the clean starts - ``template_scores(..., wanted)`` - and take the clean fit, ``ReadingFits``
       ``(moments,)``; steps 1 to 7 are ``rhythm_reading()``, which returns a ``RhythmReading`` (``ReadingTempos``, ``ReadingMeters``,
       ``ReadingSwings``, ``ReadingBars``, ``ReadingFits``, ``MomentFlags``, each ``(moments,)``, the ``DownbeatTimes`` and the clean
       ``ReadingFits``).
    8. (Music Character) the median of the clean fits over twice the Response time either side, at the 60 ms windows - ``rhythmic_fit()``
       - ``BeatFit`` ``(windows,)``.
"""

import math
import numbers
from dataclasses import dataclass

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import sparse

from .array_types import (
    ArrayLike,
    BeatFit,
    DownbeatTimes,
    Indices,
    MomentFlags,
    Moments,
    NoteRises,
    NoteStrengths,
    RawSamples,
    ReadingBars,
    ReadingFits,
    ReadingMeters,
    ReadingSwings,
    ReadingTempos,
    RepeatContrast,
    StartTimes,
    TemplatePhases,
    TemplateScores,
)
from .buffer_interval import BUFFER_INTERVAL_MS
from .note_onsets import note_rises
from .trills import find_trills
from .voice_starts import VoiceStarts, start_sets

WINDOW_SECONDS = BUFFER_INTERVAL_MS / 1000  # the analysis windows are this far apart; window k stands for (k + 1) x this
VOICE_WEIGHTS = {"bass": 1.5, "middle": 1.0, "top": 0.75}  # low instruments carry the beat (the user)
REPEAT_BONUS = 1.5  # a start that repeats a recent note of its voice counts this much more
MERGE = 0.03  # seconds: starts of different voices this close are one start when the empty beats are judged
TEMPOS = 60 * 2 ** np.arange(0, np.log2(3) + 1e-9, 0.015)  # beats per minute: 60 to 180 in steps of 1.5% of an octave (106)
# (meter, swing): the beat divided in 2 with the second eighth at this share of the beat, or divided in 3 (None); a swing of 0.67 cannot be
# told from a beat divided in 3 by the start times
FEELS = [(2, 0.5), (2, 0.58), (2, 0.63), (3, None)]
BARS = (2, 3, 4)  # beats in a bar
HYPOTHESES = [(float(tempo), meter, swing, bar) for tempo in TEMPOS for (meter, swing) in FEELS for bar in BARS]  # tempo-major
STEP = 0.5  # seconds between two moments
HALF = 3.0  # seconds: a start counts for the moments within this, by a triangle falling to 0
BEAT, SUB, SUBSUB = 2.0, 1.0, 0.25  # the values of a start on the beat, on its 8th (or third), on its 16th (or sixth)
OFF = -1.0  # the value of a start on no slot
EMPTY = 1.0  # what a beat with no start costs, in mean weights of a start
DOWN_BONUS = 1.0  # the weight of the accent contrast of the starts on the downbeat
PHASES_PER_SUBSUB = 4  # phases tried within one 16th (one sixth in 3)
TOL = 0.035  # seconds: a start this near a slot is on it (less when the slots are close)
PRIOR_CENTER, PRIOR = 110.0, 0.3  # the tempo preference: PRIOR x log2(tempo / PRIOR_CENTER) squared
TRIPLE_COST = 0.15  # the preference for duple time
SWUNG_COST = 0.05  # and for straight 8ths
TRIPLET_FIGURE = 2.0  # per beat holding the 1 1 1 figure, in mean weights: + for the beat divided in 3, - for a swung beat
REPEAT_GAIN = 1.5  # the weight of the bar repetition
REPEAT_MAX = 8.5  # seconds: the longest lag compared
REPEAT_NEAR = 0.06  # the lags "around" a bar lag: +-6% (at least 2 windows)
TEMPO_COST, SWITCH_COST = 10.0, 0.5  # a change of tempo: per octave, and once for any change of more than one step
METER_COST, SWING_COST, BAR_COST = 3.0, 1.0, 6.0  # a change of beat division, of swing (same division), of bar
RHYTHMIC_REACH = 2.0  # the Rhythmic stretch reaches this times the Response time either side (the user's answer B)
DOWNBEAT_CLUSTER = 0.25  # bars: proposed downbeats this close are one
DOWNBEAT_MIN_GAP = 0.5  # bars: a downbeat closer than this to the one before is dropped
DOWNBEAT_FILL = 1.5  # bars: a longer gap is filled with downbeats at the bar length before it
QUIET = 1e-9  # a moment whose start weights sum to less than this has no starts near it


@dataclass(frozen=True)
class RhythmReading:
    """The reading of a whole file at moments every :data:`STEP` seconds.

    Attributes:
        ``moments``: ``Moments`` ``(moments,)`` - the seconds of each moment: 0, 0.5, 1 ... up to the end of the windows.
        ``tempos``: ``ReadingTempos`` ``(moments,)`` - beats per minute on the path, 60 to 180.
        ``meters``: ``ReadingMeters`` ``(moments,)`` - the beat divided in 2 or 3.
        ``swings``: ``ReadingSwings`` ``(moments,)`` - the share of the beat at which the second eighth falls (0.5, 0.58, 0.63), 0 in 3.
        ``bars``: ``ReadingBars`` ``(moments,)`` - beats in a bar, 2, 3 or 4.
        ``fits``: ``ReadingFits`` ``(moments,)`` - the score of the path's hypothesis; 0 where no start is near.
        ``active``: ``MomentFlags`` ``(moments,)`` - true where a start is within :data:`HALF` seconds.
        ``downbeats``: ``DownbeatTimes`` ``(downbeats,)`` - the seconds of the downbeats, strictly increasing.
        ``clean_fits``: ``ReadingFits`` ``(moments,)`` - the score of the path's hypothesis with the clean starts (revision 1); 0 where no
            clean start is near. Music Character's Rhythmic bar is made from it.
    """

    moments: Moments
    tempos: ReadingTempos
    meters: ReadingMeters
    swings: ReadingSwings
    bars: ReadingBars
    fits: ReadingFits
    active: MomentFlags
    downbeats: DownbeatTimes
    clean_fits: ReadingFits


def slot_table(meter: int, swing: float | None) -> tuple[ArrayLike, ArrayLike]:
    """The slots of one beat: their places as shares of the beat, and their values.

    Returns:
        A tuple of two ``ArrayLike`` ``(slots,)``: the place of each slot (0 to 1) and its value.
    """
    if meter == 2 and swing == 0.5:
        return np.array([0, 0.25, 0.5, 0.75]), np.array([BEAT, SUBSUB, SUB, SUBSUB])
    if meter == 2:  # swung: two notes a beat, long then short; no 16ths
        return np.array([0, float(swing)]), np.array([BEAT, SUB])
    return np.arange(6) / 6, np.array([BEAT, SUBSUB, SUB, SUBSUB, SUB, SUBSUB])


def _band(moments: Moments, times: ArrayLike) -> sparse.csr_matrix:
    """The triangle weights ``max(0, 1 - |moment - time| / HALF)`` as a banded sparse ``(moments, times)`` matrix.

    Arrays:
        ``moments``: ``Moments`` ``(moments,)`` - the moments, :data:`STEP` apart from 0.
        ``times``: ``ArrayLike`` ``(times,)`` - any times in seconds (starts, beats, windows).

    Returns:
        ``sparse.csr_matrix`` ``(moments, times)`` - the weights, at most ``2 HALF / STEP + 1`` non-zero in each column.
    """
    points = np.asarray(times, dtype=np.float64)
    reach = int(math.ceil(HALF / STEP)) + 1
    rows, cols, values = [], [], []
    base = np.floor(points / STEP).astype(np.int64)
    for shift in range(-reach, reach + 1):
        row = base + shift
        ok = (row >= 0) & (row < moments.shape[0])
        weight = np.clip(1 - np.abs(moments[np.clip(row, 0, moments.shape[0] - 1)] - points) / HALF, 0, None)
        ok &= weight > 0
        rows.append(row[ok])
        cols.append(np.flatnonzero(ok))
        values.append(weight[ok])
    return sparse.csr_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))), shape=(moments.shape[0], points.shape[0]))


def repetition(rises: NoteRises, moments: Moments) -> RepeatContrast:
    """How alike the pattern of note rises is to itself a lag later, around each moment (step 3).

    The rises are square-rooted; for each lag of 1 to ``REPEAT_MAX (1 + 2 REPEAT_NEAR) / 60 ms + 3`` windows, the dot product of each
    window with the window a lag later and the product of their sizes are counted at the window in the middle of the pair, summed over
    each moment's triangle, and divided: the cosine of the two patterns around the moment.

    Arrays:
        ``rises``: ``NoteRises`` ``(windows, 84)`` - the rise of each note in each window.
        ``moments``: ``Moments`` ``(moments,)`` - the moments.

    Returns:
        ``RepeatContrast`` ``(moments, lags + 1)`` - the cosine at each moment for each lag in windows (column 0 unused, 0).
    """
    pattern = np.sqrt(np.clip(np.asarray(rises, dtype=np.float64), 0, None))
    count = pattern.shape[0]
    size = np.linalg.norm(pattern, axis=1)
    top = int(REPEAT_MAX * (1 + 2 * REPEAT_NEAR) / WINDOW_SECONDS) + 3
    band = _band(moments, (np.arange(count) + 1) * WINDOW_SECONDS)
    dots = np.zeros((count, top + 1))
    sizes = np.zeros((count, top + 1))
    for lag in range(1, top + 1):
        if lag >= count:
            break
        shift = lag // 2  # the pair counts at its middle
        dots[shift : shift + count - lag, lag] = (pattern[:-lag] * pattern[lag:]).sum(axis=1)
        sizes[shift : shift + count - lag, lag] = size[:-lag] * size[lag:]
    return (band @ dots) / np.maximum(band @ sizes, 1e-9)


def _contrast_at(cosines: RepeatContrast, seconds: float) -> ReadingFits:
    """The recurrence contrast at a lag of ``seconds``: the cosine there (between whole windows, linearly) less the mean cosine at
    ``REPEAT_NEAR`` of the lag (at least 2 windows) before and after it; 0 beyond the lags measured.

    Arrays:
        ``cosines``: ``RepeatContrast`` ``(moments, lags + 1)`` - from :func:`repetition`.

    Returns:
        ``ReadingFits`` ``(moments,)`` - the contrast at each moment.
    """
    top = cosines.shape[1] - 1
    x = seconds / WINDOW_SECONDS
    if x + 2 > top:
        return np.zeros(cosines.shape[0])

    def at(y: float) -> ReadingFits:
        k = int(y)
        return cosines[:, k] * (1 - (y - k)) + cosines[:, k + 1] * (y - k)

    span = max(2.0, REPEAT_NEAR * x)
    around = [at(y) for y in (x - span, x + span) if 1 <= y and y + 1 <= top]
    return at(x) - np.mean(around, axis=0) if around else np.zeros(cosines.shape[0])


def _grouping(cosines: RepeatContrast) -> dict[tuple[float, int], ReadingFits]:
    """The bar repetition of each tempo and bar: ``REPEAT_GAIN x 2 x`` the mean contrast at 1, 2, 3 and 4 bars (those up to
    :data:`REPEAT_MAX`), 0 when even one bar is longer.

    Arrays:
        ``cosines``: ``RepeatContrast`` ``(moments, lags + 1)`` - from :func:`repetition`.

    Returns:
        A dict from ``(tempo, bar)`` to ``ReadingFits`` ``(moments,)``.
    """
    result = {}
    for tempo in TEMPOS:
        for bar in BARS:
            lags = [k * bar * 60.0 / tempo for k in (1, 2, 3, 4) if k * bar * 60.0 / tempo <= REPEAT_MAX]
            mean = np.mean([_contrast_at(cosines, lag) for lag in lags], axis=0) * 2 if lags else np.zeros(cosines.shape[0])
            result[(float(tempo), bar)] = REPEAT_GAIN * mean
    return result


def _nearest_distance(pooled: StartTimes, at: ArrayLike) -> ArrayLike:
    """The distance from each time of ``at`` to the nearest pooled start.

    Arrays:
        ``pooled``: ``StartTimes`` ``(pooled,)`` - the pooled starts, increasing, at least one.
        ``at``: ``ArrayLike`` ``(...)`` - any times in seconds.

    Returns:
        ``ArrayLike`` ``(...)`` - seconds, the shape of ``at``.
    """
    index = np.searchsorted(pooled, at)
    before = np.abs(at - pooled[np.clip(index - 1, 0, pooled.shape[0] - 1)])
    after = np.abs(pooled[np.clip(index, 0, pooled.shape[0] - 1)] - at)
    return np.minimum(before, after)


def template_scores(
    starts: VoiceStarts, rises: NoteRises, end: float, wanted: ArrayLike | None = None
) -> tuple[Moments, TemplateScores, TemplatePhases, MomentFlags]:
    """The score of every hypothesis at every moment from 0 to ``end`` seconds, with its winning phase and downbeat offset (step 4).

    Arrays:
        ``rises``: ``NoteRises`` ``(windows, 84)`` - the rise of each note in each window (for the bar repetition).
        ``wanted``: ``ArrayLike`` ``(1272,)`` of bools, or None for all - the hypotheses to score; a tempo and feel none of whose bars is
            wanted is skipped and its scores are -inf (step 7 scores only the path's hypotheses again).

    Returns:
        ``Moments`` ``(moments,)``; ``TemplateScores`` ``(moments, 1272)`` - the scores (0 for every hypothesis at a moment with no
        start near it); ``TemplatePhases`` ``(moments, 1272, 2)`` - the phase within the beat (a share of a beat) and the downbeat offset
        (whole beats) of each score; ``MomentFlags`` ``(moments,)`` - true where a start is near.
    """
    want = np.ones(len(HYPOTHESES), dtype=bool) if wanted is None else np.asarray(wanted, dtype=bool)
    moments: Moments = np.arange(0, end + 1e-9, STEP)
    grouping = _grouping(repetition(rises, moments))
    parts = []
    for name, voice in starts.items():
        weight = VOICE_WEIGHTS[name] * voice.accents * np.where(voice.repeats, REPEAT_BONUS, 1.0)
        band = _band(moments, voice.times)
        parts.append((voice.times, band.multiply(weight[None, :]).tocsr(), band, weight))
    norm = np.zeros(moments.shape[0])
    count = np.zeros(moments.shape[0])
    for _, weighted, band, _ in parts:
        norm += np.asarray(weighted.sum(axis=1)).ravel()
        count += np.asarray(band.sum(axis=1)).ravel()
    mean_weight = np.where(count > 0, norm / np.maximum(count, 1e-9), 1.0)
    pooled = np.unique(np.concatenate([part[0] for part in parts]))
    if pooled.size:
        pooled = pooled[np.concatenate([[True], np.diff(pooled) > MERGE])]
    index = {hypothesis: i for i, hypothesis in enumerate(HYPOTHESES)}
    scores: TemplateScores = np.full((moments.shape[0], len(HYPOTHESES)), -np.inf)
    phases: TemplatePhases = np.zeros((moments.shape[0], len(HYPOTHESES), 2))
    for tempo in TEMPOS:
        tempo = float(tempo)
        beat = 60.0 / tempo
        beat_count = int(end / beat) + 2
        beat_band = _band(moments, np.arange(beat_count) * beat)
        for meter, swing in FEELS:
            if not any(want[index[(tempo, meter, swing, bar)]] for bar in BARS):
                continue
            fractions, levels = slot_table(meter, swing)
            gaps = np.diff(np.append(fractions, 1.0)).min() * beat
            tol = min(TOL, 0.4 * gaps)
            cover = 2 * tol / beat
            chance = cover * levels.sum() + (1 - cover * len(levels)) * OFF  # what a randomly placed start earns
            grid = np.arange(2 * meter * PHASES_PER_SUBSUB) / (2 * meter * PHASES_PER_SUBSUB)  # phases within one beat, in beats
            gain = np.zeros((moments.shape[0], grid.shape[0]))
            downs = {(bar, offset): np.zeros((moments.shape[0], grid.shape[0])) for bar in BARS for offset in range(bar)}
            for times, weighted, band, weight in parts:
                if not times.size:
                    continue
                position = times[:, None] / beat - grid[None, :]  # (starts, phases) in beats
                whole = np.floor(position)
                distance = np.abs((position - whole)[:, :, None] - np.append(fractions, 1.0)[None, None, :])
                nearest = np.argmin(distance, axis=2)
                off_by = np.take_along_axis(distance, nearest[:, :, None], axis=2)[:, :, 0] * beat
                on = off_by <= tol
                slot = nearest % len(fractions)
                beat_index = (whole + (nearest == len(fractions))).astype(np.int64)
                gain += weighted @ (np.where(on, levels[slot], OFF) - chance)
                first = on & (slot == 0)
                for bar in BARS:
                    for offset in range(bar):
                        hits = (first & ((beat_index - offset) % bar == 0)).astype(np.float64)
                        # the accent contrast w x (weight - mean weight) of the starts on the downbeat
                        downs[(bar, offset)] += weighted @ hits - mean_weight[:, None] * (band @ hits)
            beat_times = (np.arange(beat_count)[:, None] + grid[None, :]) * beat
            empty = (_nearest_distance(pooled, beat_times) > tol).astype(np.float64) if pooled.size else np.ones_like(beat_times)
            base = gain - (beat_band @ empty) * mean_weight[:, None] * EMPTY
            if (meter == 3 or (swing is not None and swing > 0.5)) and pooled.size:
                tol3 = min(TOL, 0.4 * beat / 6)
                near = [_nearest_distance(pooled, beat_times + third * beat) <= tol3 for third in (1 / 3, 2 / 3)]
                figure = (beat_band @ (near[0] & near[1]).astype(np.float64)) * mean_weight[:, None] * TRIPLET_FIGURE
                base = base + figure if meter == 3 else base - figure
            prior = PRIOR * np.log2(tempo / PRIOR_CENTER) ** 2 + TRIPLE_COST * (meter == 3) + SWUNG_COST * (swing is not None and swing > 0.5)
            for bar in BARS:
                stack = np.stack([base + DOWN_BONUS * downs[(bar, offset)] for offset in range(bar)])  # (offsets, moments, phases)
                flat = stack.transpose(1, 0, 2).reshape(moments.shape[0], -1)
                winner = np.argmax(flat, axis=1)
                column = index[(tempo, meter, swing, bar)]
                scores[:, column] = flat[np.arange(moments.shape[0]), winner] / np.maximum(norm, 1e-9) - prior + grouping[(tempo, bar)]
                phases[:, column, 0] = grid[winner % grid.shape[0]]
                phases[:, column, 1] = winner // grid.shape[0]
    active: MomentFlags = norm >= QUIET
    scores[~active] = 0.0
    return moments, scores, phases, active


def best_path(scores: TemplateScores) -> Indices:
    """The Viterbi path through the moments: the hypotheses that maximise the sum of the scores less the costs of the changes (step 5).

    Arrays:
        ``scores``: ``TemplateScores`` ``(moments, 1272)`` - from :func:`template_scores`.

    Returns:
        ``Indices`` ``(moments,)`` - the index into :data:`HYPOTHESES` at each moment.
    """
    array = np.asarray(scores, dtype=np.float64)
    if array.shape[0] == 0:
        return np.zeros(0, dtype=np.intp)
    log_tempo = np.log2(np.array([h[0] for h in HYPOTHESES]))
    meter = np.array([h[1] for h in HYPOTHESES])
    swing = np.array([-1.0 if h[2] is None else h[2] for h in HYPOTHESES])
    bar = np.array([h[3] for h in HYPOTHESES])
    jump = np.abs(log_tempo[:, None] - log_tempo[None, :])
    cost = (
        TEMPO_COST * jump
        + SWITCH_COST * (jump > 0.016)
        + METER_COST * (meter[:, None] != meter[None, :])
        + SWING_COST * ((swing[:, None] != swing[None, :]) & (meter[:, None] == meter[None, :]))
        + BAR_COST * (bar[:, None] != bar[None, :])
    )
    count, hypotheses = array.shape
    best = array[0].copy()
    back = np.zeros((count, hypotheses), dtype=np.int32)
    for i in range(1, count):
        candidates = best[:, None] - cost
        back[i] = np.argmax(candidates, axis=0)
        best = candidates[back[i], np.arange(hypotheses)] + array[i]
    path: Indices = np.zeros(count, dtype=np.intp)
    path[-1] = int(np.argmax(best))
    for i in range(count - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def place_downbeats(moments: Moments, path: Indices, phases: TemplatePhases, active: MomentFlags) -> DownbeatTimes:
    """The downbeats of the path (step 6, research Decision 3).

    Each active moment proposes the downbeat of its hypothesis nearest to it: ``(phase + offset + k x bar) x beat``. The proposals, in
    time order, closer than :data:`DOWNBEAT_CLUSTER` of a bar to the first of a group are averaged into one; a downbeat closer than
    :data:`DOWNBEAT_MIN_GAP` of a bar to the one before is dropped; a gap of more than :data:`DOWNBEAT_FILL` bars is filled with downbeats
    at the bar length before it, the last at least half a bar before the next.

    Arrays:
        ``moments``: ``Moments`` ``(moments,)``; ``path``: ``Indices`` ``(moments,)``; ``phases``: ``TemplatePhases``
        ``(moments, 1272, 2)``; ``active``: ``MomentFlags`` ``(moments,)``.

    Returns:
        ``DownbeatTimes`` ``(downbeats,)`` - seconds, strictly increasing.
    """
    proposals = []
    for i in np.flatnonzero(active):
        tempo, _, _, bar = HYPOTHESES[int(path[i])]
        beat = 60.0 / tempo
        length = bar * beat
        origin = (phases[i, path[i], 0] + phases[i, path[i], 1]) * beat
        proposals.append((origin + round((moments[i] - origin) / length) * length, length))
    proposals.sort()
    merged: list[tuple[float, float]] = []
    group: list[tuple[float, float]] = []
    for time, length in proposals:
        if group and time - group[0][0] > DOWNBEAT_CLUSTER * group[0][1]:
            merged.append((float(np.mean([g[0] for g in group])), group[-1][1]))
            group = []
        group.append((time, length))
    if group:
        merged.append((float(np.mean([g[0] for g in group])), group[-1][1]))
    kept: list[tuple[float, float]] = []
    for time, length in merged:
        if kept and time - kept[-1][0] < DOWNBEAT_MIN_GAP * length:
            continue
        kept.append((time, length))
    downbeats: list[float] = []
    for j, (time, length) in enumerate(kept):
        downbeats.append(time)
        if j + 1 < len(kept) and kept[j + 1][0] - time > DOWNBEAT_FILL * length:
            filled = time + length
            while filled <= kept[j + 1][0] - DOWNBEAT_MIN_GAP * length:
                downbeats.append(filled)
                filled += length
    return np.asarray([t for t in downbeats if t >= 0], dtype=np.float64)


def _check_rate(value: float) -> float:
    """The sample rate as a float, refused unless it is a positive finite number."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real) or not math.isfinite(value) or value <= 0:
        raise ValueError("The sample rate must be a positive number.")
    return float(value)


def rhythm_reading(windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float) -> RhythmReading:
    """The reading of a file (steps 1 to 6): the starts of the voices, the scores, the path and the downbeats.

    Arrays:
        ``windows``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window (after the noise floor).
        ``left``, ``right``: ``RawSamples`` ``(samples,)`` - the two channels of the file as read, of the same length.

    Returns:
        ``RhythmReading`` - the reading at every moment and the downbeats.
    """
    rate = _check_rate(sample_rate)
    strengths = np.asarray(windows, dtype=np.float64)
    if strengths.ndim != 2 or strengths.shape[1] < 84:
        raise ValueError("The note strengths must be a (windows, 88) array.")
    spans = find_trills(left, right, rate, strengths.shape[0])
    rises = note_rises(strengths, spans)
    starts, clean = start_sets(strengths, rises, spans, left, right, rate)
    end = strengths.shape[0] * WINDOW_SECONDS
    moments, scores, phases, active = template_scores(starts, rises, end)
    path = best_path(scores)
    chosen = [HYPOTHESES[int(p)] for p in path]
    wanted = np.zeros(len(HYPOTHESES), dtype=bool)
    wanted[path] = True
    _, clean_scores, _, _ = template_scores(clean, rises, end, wanted)
    rows = np.arange(path.shape[0])
    return RhythmReading(
        moments=moments,
        tempos=np.array([h[0] for h in chosen], dtype=np.float64),
        meters=np.array([h[1] for h in chosen], dtype=np.int64),
        swings=np.array([0.0 if h[2] is None else h[2] for h in chosen], dtype=np.float64),
        bars=np.array([h[3] for h in chosen], dtype=np.int64),
        fits=scores[rows, path] if path.shape[0] else np.zeros(0),
        active=active,
        downbeats=place_downbeats(moments, path, phases, active),
        clean_fits=clean_scores[rows, path] if path.shape[0] else np.zeros(0),
    )


def rhythmic_fit(reading: RhythmReading, windows: int, response: float) -> BeatFit:
    """The median of the reading's clean fit over ``RHYTHMIC_REACH x response`` seconds either side of each moment (the ends padded with
    the end values), at each 60 ms window (window ``k`` stands for ``(k + 1) x 60 ms``, linearly interpolated between moments and held at
    the ends) (step 8).

    Returns:
        ``BeatFit`` ``(windows,)`` - the median clean fit at each window (any number; Music Character scales it from 0.52 to 0.67).
    """
    if isinstance(windows, (bool, np.bool_)) or not isinstance(windows, numbers.Integral) or windows < 0:
        raise ValueError("The number of windows must be a whole number of at least 0.")
    if isinstance(response, (bool, np.bool_)) or not isinstance(response, numbers.Real) or not math.isfinite(response) or response <= 0:
        raise ValueError("The response time must be a positive number of seconds.")
    if reading.clean_fits.shape[0] == 0 or windows == 0:
        return np.zeros(int(windows))
    reach = int(round(RHYTHMIC_REACH * float(response) / STEP))
    padded = np.pad(reading.clean_fits, reach, mode="edge")
    median = np.median(sliding_window_view(padded, 2 * reach + 1), axis=1)
    return np.interp((np.arange(int(windows)) + 1) * WINDOW_SECONDS, reading.moments, median)
