"""The ``ripples`` kind of picture (feature 052): the notes as wave sources on water, their rings interfering.

**The sources.** Each of the 84 drawn notes has a **place**: its letter's place on a circle in fifths order (C at the top, then
clockwise G, D, A, E, B, F#, C#, G#, D#, A#, F, as Chromatic Decay's ring), centered, of radius 0.3 times the smaller side; every
octave of a letter shares the place (``source_places()``). Each note has a **wavelength** that falls with its pitch, from 0.12 of the
height for the lowest note to an eighth of that for the highest (``wavelengths()``), so the ripples are never wider than a fraction
of the picture nor finer than a few pixels.

**What a source sends out.** The waves spread at one speed, a quarter of the diagonal a second. What a source sent out at the time
``tau`` is at the distance ``speed * (t - tau)`` from it at the time ``t``, so for one frame each source is reduced to a **radial
profile**, its strength by distance (``frame_profiles()``):

* a **steady wave** (the user's answer B): while a note is among the held loudest notes of the frame (*Number of sources*, *Extra
  notes*), it sends out a gentle wave of ``STEADY_WEIGHT`` times its value (the square root of its strength over the largest of the
  file, ``steady_values()``), so a held chord keeps a slowly moving pattern;
* a **ring** for each note start it takes part in (the starts and amounts of the Energy graphs: ``ripple_starts()``): a pulse that
  begins at the start, peaks one wavelength behind its front and dies away, as strong as the start's quasi-decibel amount, the whole
  ring fading as ``(1 - its age / lifetime) ** 2`` so that it is gone at the *Ring lifetime*;
* everything fades with its **age** (its distance over the speed) as ``(1 - age / lifetime) ** 2`` and is gone at the *Ring
  lifetime*; it is also soft within one wavelength of the source.

**Every other crest is a little faster** (revision 2, the user's request: as in real water, the crests move out at different speeds and
the wave interferes with itself). The even crests of a source spread ``FAST_SHARE`` (10%) faster than the odd ones and catch up with the
crest ahead: near the source it is a plain wave, further out the crests bunch into pairs, pass through each other in calm bands and
separate again (``crests()``).

**The water.** At each pixel the ripples of every source are added: ``h = sum(profile(d) * crests(d, wavelength, DRIFT t))``
(the crests drift outward at about ``DRIFT`` wavelengths a second, slower than the rings, so they never strobe). The height picks the
color from the colormap (calm water is its middle color) and a fixed light from the upper left shades the slopes, with highlights
(the user's answer B, a lit water surface; ``shade()``).

**Two drawings of one formula.** The graphics card draws it (``ripple_gpu.RippleRenderer``, about 0.3 ms a frame); without one the
same formula is drawn here with numpy (``wave_field()`` and ``shade()``, about 140 ms a frame), which is also the reference the
tests hold the graphics card to.

Order of operations:
    1. Check the settings - ``check_ripples_settings()`` (called by ``write_ripples_frames()``): Number of sources (1 to 12) and Ring
       lifetime (1 to 8 seconds).
    2. (The job, MEASURE: STARTS) Find the note starts and what each gives each note - ``ripple_starts()`` (``note_onsets.start_moments()``,
       ``note_onsets.note_rises()``, ``recent_notes.start_amounts()``) - a ``RippleStarts``: ``StartTimes`` ``(starts,)`` and
       ``StartAmounts`` ``(starts, 84)``.
    3. The steady strength of each note - ``steady_values()`` (``held_notes.hold_loudest()``) - ``SteadyValues`` ``(frames, 84)``.
    4. The places and wavelengths - ``source_places()`` - ``SourcePlaces`` ``(84, 2)``; ``wavelengths()`` - ``Wavelengths``
       ``(84,)``; the colormap - ``colormaps.lookup_table()`` - ``ColorTable`` ``(256, 3)``.
    5. For each frame, what each source sends out - ``frame_profiles()`` - ``RadialProfiles`` ``(sources, 2048)`` and
       ``SourceNotes`` ``(sources,)``.
    6. Draw each frame - on the graphics card ``ripple_gpu.RippleRenderer.render()``, or with numpy ``wave_field()`` (each source's
       ripples ``crests()``; ``WaveField`` ``(height, width)`` and ``WaveSlopes`` ``(height, width, 2)``) then ``shade()`` -
       ``Pictures`` ``(height, width, 3)``, saved as
       ``frame_<index>.png`` (``write_ripples_frames()``, a few threads for the saving).
"""

import logging
import math
import numbers
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .array_types import (
    ArrayLike,
    ColorTable,
    NoteStrengths,
    Pictures,
    RadialProfiles,
    SourceNotes,
    SourcePlaces,
    StartAmounts,
    StartTimes,
    SteadyValues,
    WaveField,
    WaveSlopes,
    Wavelengths,
)
from .chromatic_decay import ring_position
from .colormaps import check_colormap, lookup_table
from .frame_saving import SAVE_WORKERS
from .held_notes import MAX_EXTRA_NOTES, hold_loudest
from .note_onsets import note_rises, start_moments
from .recent_notes import start_amounts

log = logging.getLogger(__name__)

NOTE_COLUMNS = 84  # the drawn notes: the first 84 columns of the note values (12 letters x 7 octaves, from A)
LETTERS = 12
MIN_SOURCES = 1
MAX_SOURCES_SETTING = 12
DEFAULT_SOURCES = 6
MIN_LIFETIME = 1.0  # seconds
MAX_LIFETIME = 8.0
DEFAULT_LIFETIME = 3.0
SOURCE_RING = 0.3  # the circle of the sources: this share of the smaller side as its radius
LONGEST_WAVE = 0.12  # the wavelength of the lowest note as a share of the height
WAVE_RANGE = 8.0  # the lowest note's wavelength over the highest's (7 octaves: about 0.74 an octave)
REFERENCE_NOTE = 41  # the note whose wavelength the shading counts every source's ripples with (the middle of the range)
SPEED = 0.25  # how fast the waves spread: diagonals a second
DRIFT = 1.5  # how fast the crests move outward: wavelengths a second, the same for every note (never strobes at 6 fps or more)
STEADY_WEIGHT = 0.35  # the strength of a held note's steady wave for a value of 1 (a start ring of amount 1 peaks at 1)
MAX_SOURCES = 32  # the most sources drawn in one frame: the strongest
PROFILE_SAMPLES = 2048  # the distances of a radial profile, from 0 to speed x lifetime
MIN_STRENGTH = 1e-4  # a source whose profile never reaches this is not drawn (far below a step of the colors; and a ring at its lifetime is 0 up to rounding)
# the water: the height's color, the slope's light (research Decision 3, tuned by eye)
HEIGHT_GAIN = 0.6  # level = 0.5 + 0.5 tanh(HEIGHT_GAIN h); 1.2 gave hard bands of the colormap's ends
SLOPE_GAIN = 6.0  # the normal is (-SLOPE_GAIN slope, 1), normalized; 2 left the light invisible (a flat colormap picture)
AMBIENT = 0.35
DIFFUSE = 0.65
SPECULAR = 0.7
SHININESS = 24.0
LIGHT = (-0.5, -0.6, 0.8)  # toward the light, in picture axes (x right, y down, z toward the viewer): from the upper left
EPSILON = 1e-3  # pixels: the distance under which a pixel counts as on its source for the slope
# every other crest spreads a little faster (revision 2): the even crests of a source have a wavelength FAST_SHARE longer than the
# odd ones (the same beat, so they move FAST_SHARE faster), and catch up with the crest ahead of them
FAST_SHARE = 0.1  # the even crests' extra speed: they have moved half a crest gap ahead (one wave) at a distance of 1 / FAST_SHARE wavelengths
PAIR_WEIGHT = 0.6  # the strength of the half-rate wave that tells the even crests from the odd ones (0 would leave a plain beat)
FAST_WEIGHT = 0.5  # the even (faster) crests' strength against the odd ones' (revision 3: 1 gave calm bands deep enough to look like a speed-up)
RENDERERS = ("auto", "gpu", "cpu")

SOURCES_MESSAGE = f"The number of sources must be a whole number from {MIN_SOURCES} to {MAX_SOURCES_SETTING}."
LIFETIME_MESSAGE = f"The ring lifetime must be a number of seconds from {MIN_LIFETIME:g} to {MAX_LIFETIME:g}."
VALUES_MESSAGE = f"The note values must be a (frames, 88) array of numbers from 0 up, with at least {NOTE_COLUMNS} columns."
SIZE_MESSAGE = "The picture size must be two whole numbers of at least 1."


@dataclass(frozen=True)
class RipplesSettings:
    """The two settings of the Ripples picture.

    Attributes:
        ``sources``: the Number of sources, a whole number from 1 to 12: how many of the loudest notes of each frame keep a
            steady wave.
        ``lifetime``: the Ring lifetime, a number of seconds from 1 to 8: how long a ring (and what a steady wave sent out) lives.
    """

    sources: int = DEFAULT_SOURCES
    lifetime: float = DEFAULT_LIFETIME


DEFAULT_RIPPLES_SETTINGS = RipplesSettings(DEFAULT_SOURCES, DEFAULT_LIFETIME)


@dataclass(frozen=True)
class RippleStarts:
    """The note starts of a file and what each gives each note, for the rings of Ripples.

    Attributes:
        ``times``: ``StartTimes`` ``(starts,)`` - the seconds at which notes begin, strictly increasing.
        ``amounts``: ``StartAmounts`` ``(starts, 84)`` - the quasi-decibel value (0 to 1) each start gives each note, 0 for a
            note that did not take part.
    """

    times: StartTimes
    amounts: StartAmounts


def check_ripples_sources(value: object) -> int:
    """The Number of sources as an ``int``: a whole number from 1 to 12 (a bool, a string, a fraction or a non-finite number is refused)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or int(value) != value
        or not MIN_SOURCES <= value <= MAX_SOURCES_SETTING
    ):
        raise ValueError(SOURCES_MESSAGE)
    return int(value)


def check_ripples_lifetime(value: object) -> float:
    """The Ring lifetime as a ``float``: a number of seconds from 1 to 8 (a bool, a string or a non-finite number is refused)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or not MIN_LIFETIME <= value <= MAX_LIFETIME
    ):
        raise ValueError(LIFETIME_MESSAGE)
    return float(value)


def check_ripples_settings(value: object) -> RipplesSettings:
    """``value`` with its two settings checked (``int`` and ``float``) when it is a :class:`RipplesSettings`; anything else is refused."""
    if not isinstance(value, RipplesSettings):
        raise ValueError("The Ripples settings must be a RipplesSettings.")
    return RipplesSettings(check_ripples_sources(value.sources), check_ripples_lifetime(value.lifetime))


def ripple_starts(values: ArrayLike, left: ArrayLike, right: ArrayLike, sample_rate: float) -> RippleStarts:
    """The note starts of a file and what each start gives each note: the starts of Rhythm Circles and the Energy graphs.

    ``note_onsets.start_moments()`` finds the starts (the rise of the 60 ms windows without the notes of trills, placed on the waveform);
    ``recent_notes.start_amounts()`` gives each note that takes part (its rise at least half of the window's largest, and the neighbour
    rule) its quasi-decibel value in the start's window. The inputs are not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 88)`` - the strength of each note in each 60 ms analysis window (``NoteStrengths``).
        ``left``, ``right``: ``ArrayLike`` ``(samples,)`` - the two channels of the file as read (``RawSamples``).

    Returns:
        A :class:`RippleStarts`: ``StartTimes`` ``(starts,)`` and ``StartAmounts`` ``(starts, 84)``.
    """
    windows: NoteStrengths = np.asarray(values, dtype=np.float64)
    times, picks, owners, spans = start_moments(windows, left, right, sample_rate)
    amounts = start_amounts(windows, note_rises(windows, spans), picks, owners, times.shape[0])
    return RippleStarts(times, amounts)


def _check_size(width: object, height: object) -> tuple[int, int]:
    """The picture size as two ``int`` of at least 1; anything else is refused."""
    for size in (width, height):
        if isinstance(size, (bool, np.bool_)) or not isinstance(size, numbers.Integral) or size < 1:
            raise ValueError(SIZE_MESSAGE)
    return int(width), int(height)


def source_places(width: int, height: int) -> SourcePlaces:
    """The pixel of each note's source: its letter's place on the circle of fifths (``chromatic_decay.ring_position``: C at the top,
    clockwise G, D, ...), 30 degrees apart, on a circle of radius ``SOURCE_RING`` times the smaller side around the center.

    Returns:
        ``SourcePlaces`` ``(84, 2)`` - the x (from the left) and y (from the top) of each note's source; every octave of a letter has
        the same place.
    """
    width, height = _check_size(width, height)
    radius = SOURCE_RING * min(width, height)
    angles = np.array([2 * math.pi * ring_position(letter) / LETTERS for letter in range(LETTERS)])
    letters = np.arange(NOTE_COLUMNS) % LETTERS
    places = np.empty((NOTE_COLUMNS, 2))
    places[:, 0] = width / 2 + radius * np.sin(angles[letters])
    places[:, 1] = height / 2 - radius * np.cos(angles[letters])
    return places


def wavelengths(height: int) -> Wavelengths:
    """The wavelength of each note in pixels: ``height * LONGEST_WAVE * (1 / WAVE_RANGE) ** (index / 83)``.

    Returns:
        ``Wavelengths`` ``(84,)`` - from 0.12 of the height (the lowest note) down to an eighth of that (the highest), strictly falling.
    """
    _, height = _check_size(1, height)
    return height * LONGEST_WAVE * (1.0 / WAVE_RANGE) ** (np.arange(NOTE_COLUMNS) / (NOTE_COLUMNS - 1))


def _check_values(values: ArrayLike) -> NoteStrengths:
    """The note values as a float64 ``(frames, columns)`` array of finite numbers from 0 up with at least 84 columns; anything else is refused.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 84 or more)`` - the strength of each note in each frame.

    Returns:
        ``NoteStrengths`` ``(frames, columns)`` - the same values as float64.
    """
    try:
        array = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError):
        raise ValueError(VALUES_MESSAGE) from None
    if array.ndim != 2 or array.shape[1] < NOTE_COLUMNS or not np.isfinite(array).all() or (array < 0).any():
        raise ValueError(VALUES_MESSAGE)
    return array


def steady_values(values: ArrayLike, sources: int, extra: int = 0) -> SteadyValues:
    """The strength of each note's steady wave in each frame: its value while it is among the held loudest ``sources`` notes.

    The notes are the held notes of the first 84 columns (``held_notes.hold_loudest()``, with ``extra`` the Extra notes setting k); a held
    note that sounds has its value, the square root of its strength over the largest strength of all the columns of the whole file (as
    Spirograph); every other note is 0. The input is not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 84 or more)`` - the strength of each note in each frame (``NoteStrengths``).

    Returns:
        ``SteadyValues`` ``(frames, 84)`` - from 0 to 1.
    """
    strengths = _check_values(values)
    sources = check_ripples_sources(sources)
    notes = strengths[:, :NOTE_COLUMNS]
    steady = np.zeros(notes.shape)
    peak = float(strengths.max()) if strengths.size else 0.0
    if not notes.shape[0] or peak <= 0:
        return steady
    held = hold_loudest(notes, sources, extra)
    rows = np.arange(notes.shape[0])[:, None]
    chosen = notes[rows, held]
    steady[rows, held] = np.sqrt(chosen / peak) * (chosen > 0)
    return steady


def wave_speed(width: int, height: int) -> float:
    """How fast the waves spread, in pixels a second: ``SPEED`` diagonals a second."""
    width, height = _check_size(width, height)
    return SPEED * math.hypot(width, height)


def frame_profiles(
    time: float, frame_rate: float, steady: ArrayLike, starts: RippleStarts, lifetime: float, width: int, height: int
) -> tuple[RadialProfiles, SourceNotes]:
    """What each source sends out, by distance, in the picture at ``time`` seconds.

    The distances are ``PROFILE_SAMPLES`` from 0 to ``speed * lifetime``; at the distance ``d`` is what the source sent out at
    ``tau = time - d / speed``, of age ``d / speed``:

    * the steady wave: ``STEADY_WEIGHT`` times the note's steady value at ``tau``, interpolated linearly between the middles of the frames
      (``(f + 0.5) / frame_rate``; the first frame's value from 0 s, nothing before 0 s or after the last middle);
    * each ring: for each start ``t0`` the note takes part in, no later than ``time`` and less than ``lifetime`` before it,
      ``amount * u * exp(1 - u) * (1 - (time - t0) / lifetime) ** 2`` with ``u = (tau - t0) / sigma`` for ``tau`` at or after ``t0``
      (0 before: nothing is ahead of the ring's front), ``sigma`` the wavelength over the speed, so the pulse peaks one wavelength
      behind its front and the whole ring has faded to 0 when its start is ``lifetime`` old;
    * the sum times ``(1 - age / lifetime) ** 2`` and times ``smoothstep(0, wavelength, d)``.

    The sources are the notes whose profile reaches ``MIN_STRENGTH``, at most ``MAX_SOURCES`` (those with the largest peaks), in note order.

    Arrays:
        ``steady``: ``ArrayLike`` ``(frames, 84)`` - the steady strength of each note in each frame (``SteadyValues``).

    Returns:
        ``RadialProfiles`` ``(sources, 2048)`` float32 and ``SourceNotes`` ``(sources,)``, both with no rows in silence.
    """
    width, height = _check_size(width, height)
    lifetime = check_ripples_lifetime(lifetime)
    if isinstance(frame_rate, bool) or not isinstance(frame_rate, numbers.Real) or not frame_rate > 0 or not math.isfinite(frame_rate):
        raise ValueError("The frame rate must be a number above 0.")
    values: SteadyValues = np.asarray(steady, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] != NOTE_COLUMNS:
        raise ValueError(f"The steady values must be a (frames, {NOTE_COLUMNS}) array.")
    speed = wave_speed(width, height)
    waves = wavelengths(height)
    distances = np.linspace(0.0, speed * lifetime, PROFILE_SAMPLES)
    ages = distances / speed
    emitted = time - ages  # tau of each distance
    fade = (1.0 - ages / lifetime) ** 2
    profiles = {}  # note -> its unshaped profile (float64, one value for each distance)

    frames = values.shape[0]
    if frames:
        middles = (np.arange(frames) + 0.5) / frame_rate
        first = max(0, int(math.floor((time - lifetime) * frame_rate)) - 1)
        last = min(frames, int(math.ceil(time * frame_rate)) + 2)
        if first < last:
            for note in np.flatnonzero(values[first:last].any(axis=0)):
                strength = np.interp(emitted, middles, values[:, note], left=values[0, note], right=0.0)
                strength[(emitted < 0) | (emitted > middles[-1])] = 0.0
                if strength.any():
                    profiles[int(note)] = STEADY_WEIGHT * strength

    times = np.asarray(starts.times, dtype=np.float64)
    amounts = np.asarray(starts.amounts, dtype=np.float64)
    if times.size:
        sigmas = waves / speed
        for index in np.flatnonzero((times <= time) & (times > time - lifetime)):
            ring_fade = (1.0 - (time - times[index]) / lifetime) ** 2  # the whole ring is gone when its start is lifetime old
            for note in np.flatnonzero(amounts[index] > 0):
                u = (emitted - times[index]) / sigmas[note]
                pulse = np.where(u >= 0, u * np.exp(1.0 - np.maximum(u, 0.0)), 0.0) * amounts[index, note] * ring_fade
                profiles[int(note)] = profiles.get(int(note), 0.0) + pulse

    rows = []  # (peak, note, shaped profile) for each note that sends anything out
    for note, profile in profiles.items():
        near = np.clip(distances / waves[note], 0.0, 1.0)
        shaped = profile * fade * near * near * (3.0 - 2.0 * near)
        peak = float(np.abs(shaped).max())
        if peak >= MIN_STRENGTH:
            rows.append((peak, note, shaped))
    rows.sort(key=lambda row: (-row[0], row[1]))
    kept = sorted(rows[:MAX_SOURCES], key=lambda row: row[1])
    notes: SourceNotes = np.array([row[1] for row in kept], dtype=np.int64)
    result: RadialProfiles = np.zeros((len(kept), PROFILE_SAMPLES), dtype=np.float32)
    for k, row in enumerate(kept):
        result[k] = row[2]
    return result, notes


def drift_phase(time: float) -> float:
    """How many crest gaps the crests have drifted outward by ``time``: ``DRIFT * time`` modulo 2 (two gaps: the even and odd crests
    differ, revision 2; worked out in float64, so the drawing's float32 never loses the phase on a long file)."""
    return float((DRIFT * time) % 2.0)


def crests(d: ArrayLike, wavelength: float, drift: float) -> tuple[WaveField, WaveField]:
    """The ripples of one source at the distances ``d``, for a strength of 1, with every other crest a little faster (revision 2).

    Two waves of the same beat: the odd crests ``fa = 2 pi (d / wavelength - drift)`` and the even crests
    ``fb = 2 pi (d / (wavelength (1 + FAST_SHARE)) - drift)``, which spread ``FAST_SHARE`` faster and are ``FAST_WEIGHT`` as strong
    (revision 3). The ripples are ``(sin fa + p sin(fa / 2) + F (sin fb - p sin(fb / 2))) / (1 + F)`` with ``p`` the ``PAIR_WEIGHT``
    and ``F`` the ``FAST_WEIGHT``: the odd crests and the weaker even crests between them. Further out the even crests move up on the
    crest ahead (the water is calmer, not still, at ``1 / (2 FAST_SHARE)`` wavelengths, where crests pass each other, and the crests pair
    up around ``1 / FAST_SHARE``), and so on outward. The second result is the change of the ripples for a change of ``fa`` (each wave's
    own phase counted as ``fa``), for the shading: the same with ``cos`` and the half-rate terms halved. In float32.

    Arrays:
        ``d``: ``ArrayLike`` ``(height, width)`` - the distances from the source in pixels.

    Returns:
        ``WaveField`` ``(height, width)`` twice: the ripples, then their change for the shading.
    """
    distance = np.asarray(d, dtype=np.float32)
    two_pi = np.float32(2 * math.pi)
    half = np.float32(0.5)
    pair = np.float32(PAIR_WEIGHT)
    fa = two_pi * (distance / np.float32(wavelength) - np.float32(drift))
    fb = two_pi * (distance / (np.float32(wavelength) * np.float32(1.0 + FAST_SHARE)) - np.float32(drift))
    fast = np.float32(FAST_WEIGHT)
    scale = np.float32(1.0 / (1.0 + FAST_WEIGHT))
    height = scale * ((np.sin(fa) + pair * np.sin(half * fa)) + fast * (np.sin(fb) - pair * np.sin(half * fb)))
    change = scale * ((np.cos(fa) + half * pair * np.cos(half * fa)) + fast * (np.cos(fb) - half * pair * np.cos(half * fb)))
    return height, change


def wave_field(profiles: ArrayLike, notes: ArrayLike, time: float, width: int, height: int, lifetime: float) -> tuple[WaveField, WaveSlopes]:
    """The height and the shading slope of the water at the center of every pixel (the numpy drawing; the shader of ``ripple_gpu`` is
    the same formula).

    For each source, at the distance ``d`` of the pixel center from its place: the profile read by linear interpolation between its two
    nearest samples (0 beyond the last), the ripples and their change ``crests(d, wavelength, drift)``, ``h += a ripples`` and the slope
    ``+= a change (2 pi / wavelength of REFERENCE_NOTE) (x - sx, y - sy) / max(d, EPSILON)``. In float32.

    Arrays:
        ``profiles``: ``ArrayLike`` ``(sources, 2048)`` - what each source sends out by distance (``RadialProfiles``).
        ``notes``: ``ArrayLike`` ``(sources,)`` - the note of each source (``SourceNotes``).

    Returns:
        ``WaveField`` ``(height, width)`` and ``WaveSlopes`` ``(height, width, 2)``, float32.
    """
    width, height = _check_size(width, height)
    rows: RadialProfiles = np.asarray(profiles, dtype=np.float32)
    which: SourceNotes = np.asarray(notes, dtype=np.int64)
    if rows.ndim != 2 or rows.shape[1] != PROFILE_SAMPLES or which.shape != (rows.shape[0],):
        raise ValueError(f"The profiles must be (sources, {PROFILE_SAMPLES}) with one note for each.")
    places = source_places(width, height).astype(np.float32)
    waves = wavelengths(height).astype(np.float32)
    step = np.float32(wave_speed(width, height) * check_ripples_lifetime(lifetime) / (PROFILE_SAMPLES - 1))
    reference = np.float32(2 * math.pi) / waves[REFERENCE_NOTE]
    drift = np.float32(drift_phase(time))
    xs = np.arange(width, dtype=np.float32) + np.float32(0.5)
    ys = np.arange(height, dtype=np.float32) + np.float32(0.5)
    field = np.zeros((height, width), dtype=np.float32)
    slopes = np.zeros((height, width, 2), dtype=np.float32)
    for row, note in zip(rows, which):
        dx = xs[None, :] - places[note, 0]
        dy = ys[:, None] - places[note, 1]
        d = np.sqrt(dx * dx + dy * dy)
        position = d / step
        low = np.floor(position)
        weight = position - low
        index = low.astype(np.int64)
        inside = index < PROFILE_SAMPLES - 1
        index = np.minimum(index, PROFILE_SAMPLES - 2)
        a = np.where(inside, row[index] * (np.float32(1) - weight) + row[index + 1] * weight, np.float32(0))
        ripple, change = crests(d, float(waves[note]), float(drift))
        field += a * ripple
        c = a * change * reference / np.maximum(d, np.float32(EPSILON))
        slopes[..., 0] += c * dx
        slopes[..., 1] += c * dy
    return field, slopes


def lighting() -> tuple[tuple[float, float, float], tuple[float, float, float], float, float]:
    """The light direction, the half vector of the light and the viewer, and the calm water's diffuse and specular terms, each
    rounded to float32 (the values the shader gets), so calm water has a shade of exactly 1 and no highlight."""
    light = np.array(LIGHT, dtype=np.float32)
    light /= np.linalg.norm(light)
    half = light + np.array([0, 0, 1], dtype=np.float32)
    half /= np.linalg.norm(half)
    calm_diffuse = float(np.float32(AMBIENT) + np.float32(DIFFUSE) * light[2])
    calm_specular = float(np.float32(half[2]) ** np.float32(SHININESS))
    return (float(light[0]), float(light[1]), float(light[2])), (float(half[0]), float(half[1]), float(half[2])), calm_diffuse, calm_specular


def shade(field: ArrayLike, slopes: ArrayLike, colors: ArrayLike) -> Pictures:
    """The picture of the water: the height's color in the colormap, lit by a fixed light from the upper left.

    ``level = 0.5 + 0.5 tanh(HEIGHT_GAIN h)`` picks row ``floor(255 level + 0.5)`` of the colormap (calm water: row 128, the middle);
    the normal ``(-SLOPE_GAIN slope, 1)`` normalized gives a diffuse shade ``(AMBIENT + DIFFUSE max(n.L, 0)) / calm`` (1 for calm water)
    and a highlight ``SPECULAR max(0, max(n.H, 0) ** SHININESS - calm)``; the color times the shade, clipped to 0..1, is screened toward
    white by the highlight and rounded. In float32, in the shader's order.

    Arrays:
        ``field``: ``ArrayLike`` ``(height, width)`` - the height of the water (``WaveField``).
        ``slopes``: ``ArrayLike`` ``(height, width, 2)`` - its shading slope (``WaveSlopes``).
        ``colors``: ``ArrayLike`` ``(256, 3)`` - the colormap (``ColorTable``).

    Returns:
        ``Pictures`` ``(height, width, 3)`` - uint8.
    """
    h: WaveField = np.asarray(field, dtype=np.float32)
    slope: WaveSlopes = np.asarray(slopes, dtype=np.float32)
    table: ColorTable = np.asarray(colors)
    if h.ndim != 2 or slope.shape != h.shape + (2,) or table.shape != (256, 3):
        raise ValueError("The field must be (height, width), the slopes (height, width, 2) and the colors (256, 3).")
    light_tuple, half_tuple, calm_diffuse, calm_specular = lighting()
    light = np.array(light_tuple, dtype=np.float32)
    half = np.array(half_tuple, dtype=np.float32)
    level = np.float32(0.5) + np.float32(0.5) * np.tanh(np.float32(HEIGHT_GAIN) * h)
    index = np.clip(np.floor(np.float32(255) * level + np.float32(0.5)), 0, 255).astype(np.int64)
    base = table[index].astype(np.float32) / np.float32(255)
    nx = -np.float32(SLOPE_GAIN) * slope[..., 0]
    ny = -np.float32(SLOPE_GAIN) * slope[..., 1]
    norm = np.sqrt(nx * nx + ny * ny + np.float32(1))
    nx, ny, nz = nx / norm, ny / norm, np.float32(1) / norm
    facing = nx * light[0] + ny * light[1] + nz * light[2]
    diffuse = (np.float32(AMBIENT) + np.float32(DIFFUSE) * np.maximum(facing, np.float32(0))) / np.float32(calm_diffuse)
    toward = np.maximum(nx * half[0] + ny * half[1] + nz * half[2], np.float32(0))
    highlight = np.clip(np.float32(SPECULAR) * np.maximum(toward ** np.float32(SHININESS) - np.float32(calm_specular), np.float32(0)), 0, 1)
    rgb = np.clip(base * diffuse[..., None], 0, 1)
    rgb = rgb + highlight[..., None] * (np.float32(1) - rgb)
    return np.floor(rgb * np.float32(255) + np.float32(0.5)).astype(np.uint8)


def draw_cpu(profiles: ArrayLike, notes: ArrayLike, time: float, width: int, height: int, lifetime: float, colors: ArrayLike) -> Pictures:
    """One picture drawn with numpy: ``shade(wave_field(...))``.

    Arrays:
        ``profiles``: ``ArrayLike`` ``(sources, 2048)`` - what each source sends out by distance (``RadialProfiles``).
        ``notes``: ``ArrayLike`` ``(sources,)`` - the note of each source (``SourceNotes``).
        ``colors``: ``ArrayLike`` ``(256, 3)`` - the colormap (``ColorTable``).

    Returns:
        ``Pictures`` ``(height, width, 3)``.
    """
    field, slopes = wave_field(profiles, notes, time, width, height, lifetime)
    return shade(field, slopes, colors)


def _save(picture: Pictures, directory: Path, index: int) -> None:
    """Write one picture as ``frame_<index>.png`` (6 digits).

    Arrays:
        ``picture``: ``Pictures`` ``(height, width, 3)`` - the frame.
    """
    Image.fromarray(picture).save(directory / f"frame_{index:06d}.png")


def write_ripples_frames(
    values: ArrayLike,
    starts: RippleStarts,
    settings: RipplesSettings,
    colormap: str,
    directory: Path,
    width: int,
    height: int,
    frame_rate: float,
    extra_notes: int = 0,
    renderer: str = "auto",
) -> None:
    """Save one Ripples PNG of ``width`` x ``height`` for each row of ``values`` as ``frame_000000.png`` and up.

    Everything is checked before anything is written. The steady values are made once; then for each frame, at the time of its middle
    ``(f + 0.5) / frame_rate``, the profiles (``frame_profiles()``) and the picture. ``renderer``: ``"auto"`` draws on the graphics card
    when a context can be made (``ripple_gpu.gpu_available()``) and with numpy otherwise (with a warning in the log); ``"gpu"`` refuses
    with ``RuntimeError`` without one; ``"cpu"`` always draws with numpy. On the graphics card the frames are drawn in order on this
    thread and saved by a few threads; with numpy the threads draw and save.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 84 or more)`` - the strength of each note in each frame (``NoteStrengths``).

    ``extra_notes`` is the Extra notes setting k, 0 to the smaller of the Number of sources and 8.
    """
    settings = check_ripples_settings(settings)
    colormap = check_colormap(colormap)
    width, height = _check_size(width, height)
    if renderer not in RENDERERS:
        raise ValueError(f"The renderer must be one of {', '.join(RENDERERS)}.")
    if not isinstance(starts, RippleStarts):
        raise ValueError("The starts must be a RippleStarts.")
    strengths = _check_values(values)
    limit = min(settings.sources, MAX_EXTRA_NOTES)
    if isinstance(extra_notes, bool) or not isinstance(extra_notes, numbers.Integral) or not 0 <= extra_notes <= limit:
        raise ValueError(f"The extra notes must be a whole number from 0 to {limit}.")
    steady = steady_values(strengths, settings.sources, int(extra_notes))
    colors = lookup_table(colormap)
    use_gpu = False
    if renderer != "cpu":
        from .ripple_gpu import gpu_available

        use_gpu = gpu_available()
        if not use_gpu and renderer == "gpu":
            raise RuntimeError("Ripples cannot be drawn on the graphics card here: no OpenGL 3.3 context could be made.")
        if not use_gpu:
            log.warning("Ripples: no graphics card context; drawing the frames with numpy (much slower).")
    directory.mkdir(parents=True, exist_ok=True)
    count = strengths.shape[0]

    def time_of(index: int) -> float:
        return (index + 0.5) / frame_rate

    with ThreadPoolExecutor(max_workers=SAVE_WORKERS) as pool:
        pending: deque[Future[None]] = deque()
        if use_gpu:
            from .ripple_gpu import RippleRenderer

            with RippleRenderer(width, height, colors, settings.lifetime) as gpu:
                for index in range(count):
                    profiles, notes = frame_profiles(time_of(index), frame_rate, steady, starts, settings.lifetime, width, height)
                    picture = gpu.render(profiles, notes, time_of(index))
                    pending.append(pool.submit(_save, picture, directory, index))
                    while len(pending) > 4 * SAVE_WORKERS:
                        pending.popleft().result()
        else:

            def draw_and_save(index: int) -> None:
                profiles, notes = frame_profiles(time_of(index), frame_rate, steady, starts, settings.lifetime, width, height)
                _save(draw_cpu(profiles, notes, time_of(index), width, height, settings.lifetime, colors), directory, index)

            for index in range(count):
                pending.append(pool.submit(draw_and_save, index))
                while len(pending) > 4 * SAVE_WORKERS:
                    pending.popleft().result()
        while pending:
            pending.popleft().result()
