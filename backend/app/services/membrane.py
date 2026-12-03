"""The ``membrane`` kind of picture (feature 053): the notes as wave sources on a struck drumhead whose edges are the picture's.

**What it shares with Ripples** (feature 052, ``ripples``): the sources (each note at its letter's place on the circle of fifths), the
wavelength of each note, the note starts and their amounts, the steady wave of the held loudest notes, the lit surface colored by the
colormap and the drifting crests. Only two things differ.

**A start sends out a train of crests** (dispersion; the prototype the user said "looks more like a vibrating membrane"). For a start
at ``t0`` of amount ``m``, at the time ``t`` (``tau = t - t0``, the front ``F = speed * tau``), the train is a group around ``F``:

* its envelope ``m exp(-((d - F) / sigma)^2 / 2) sqrt(wavelength / sigma)``, with ``sigma = sqrt((spread F)^2 + wavelength^2)``, so its
  middle moves at the wave speed and it widens in proportion to the distance (*Spread*);
* its phase ``psi = -k F^2 / dd + 2 k F - k d`` (``k = 2 pi / wavelength``, ``dd = d`` clipped to ``F/2 .. 2F``) on top of Ripples'
  crest phase: the crest spacing is ``wavelength (d / F)^2``, the wavelength in the middle, wider ahead and finer behind (long
  crests lead, as in deep water);
* it fades as ``(1 - tau / lifetime)^4`` (the start's age, and the age of what was sent out, counted at the middle) and rises over
  its first wavelength of travel;
* where its crests would move more than a third of their spacing between two frames at 30 frames a second, be finer than 3 pixels,
  or be too fine for the profile's samples, it is softened (``train_limit()``).

Because the phase changes along a train, each source is two radial profiles: one multiplies the sine of the crest phase, the other
its cosine (``TrainProfiles``).

**The edges reflect** (the user's answer B, a rim that reflects; the drumhead fills the whole picture, the user's revision). A wave
that reaches an edge of the picture comes back upside down, as on a drumhead fixed at its edge. A flat edge reflects exactly like a
mirror: what comes back off it is the wave of the source's mirror image across that edge, with the opposite sign. Each source is drawn
with nine images (``image_sources()``): itself, its four mirror images across the four edges (upside down) and its four mirror images
across the corners (twice reflected, the right way up). On an edge the direct wave and the image across it cancel exactly. Later
bounces (three or more reflections) are not drawn: they have travelled at least two widths of the picture and faded.

**Two drawings of one formula**, as Ripples: the graphics card (``membrane_gpu.MembraneRenderer``) or numpy (``wave_field()`` and
``ripples.shade()``), which is also the reference the tests hold the graphics card to.

Order of operations:
    1. Check the settings - ``check_membrane_settings()`` (called by ``write_membrane_frames()``): Number of sources (1 to 12), Ring
       lifetime (1 to 8 seconds), Spread (0.02 to 0.3).
    2. (The job, MEASURE: STARTS) The note starts - ``ripples.ripple_starts()`` - a ``RippleStarts``: ``StartTimes`` ``(starts,)``
       and ``StartAmounts`` ``(starts, 84)``.
    3. The steady strength of each note - ``ripples.steady_values()`` - ``SteadyValues`` ``(frames, 84)``; the colormap -
       ``colormaps.lookup_table()`` - ``ColorTable`` ``(256, 3)``.
    4. The mirror images of each letter's source - ``image_sources()`` - ``ImageSources`` ``(12, 9, 3)``.
    5. For each frame, what each source sends out - ``frame_profiles()`` (the trains: ``train_limit()``) - ``TrainProfiles``
       ``(sources, 2, 2048)`` and ``SourceNotes`` ``(sources,)``.
    6. Draw each frame - on the graphics card ``membrane_gpu.MembraneRenderer.render()``, or with numpy ``wave_field()`` (each
       source's nine images; ``WaveField`` ``(height, width)`` and ``WaveSlopes`` ``(height, width, 2)``) then ``ripples.shade()`` -
       ``Pictures`` ``(height, width, 3)``, saved as ``frame_<index>.png`` (``write_membrane_frames()``).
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
    ImageSources,
    Pictures,
    ProfileDistances,
    SourceNotes,
    SteadyValues,
    TrainProfiles,
    WaveField,
    WaveSlopes,
)
from .colormaps import check_colormap, lookup_table
from .frame_saving import SAVE_WORKERS
from .held_notes import MAX_EXTRA_NOTES
from .ripples import (
    DRIFT,
    EPSILON,
    LETTERS,
    MAX_SOURCES,
    MIN_STRENGTH,
    NOTE_COLUMNS,
    PROFILE_SAMPLES,
    REFERENCE_NOTE,
    RENDERERS,
    STEADY_WEIGHT,
    RippleStarts,
    _check_size,
    _check_values,
    drift_phase,
    shade,
    source_places,
    steady_values,
    wave_speed,
    wavelengths,
)

log = logging.getLogger(__name__)

MIN_SOURCES = 1
MAX_SOURCES_SETTING = 12
DEFAULT_SOURCES = 6
MIN_LIFETIME = 1.0  # seconds
MAX_LIFETIME = 8.0
DEFAULT_LIFETIME = 3.0
MIN_SPREAD = 0.02  # a train's width over its distance
MAX_SPREAD = 0.3
DEFAULT_SPREAD = 0.1  # the prototype the user approved
IMAGES = 9  # each source and its mirror images: itself, across the four edges, across the four corners
LIMIT_FPS = 30.0  # the frame rate the crest-motion limit is counted at (fixed: the pictures do not depend on the job's)
MAX_TURN = 1.0 / 3.0  # the most a crest may move between two frames, as a share of its spacing
LIMIT_START = 0.4  # the softening starts at this share of the limit (0.75 cut the inner edge of a fine train within a frame's travel)
MIN_SPACING = 3.0  # pixels: crests finer than this are not drawn (fully drawn from FULL_SPACING)
FULL_SPACING = 4.0
MIN_PERIOD_SAMPLES = 4.0  # the fewest profile samples a period of the two components may have (fully drawn from FULL_PERIOD_SAMPLES)
FULL_PERIOD_SAMPLES = 6.0

SOURCES_MESSAGE = f"The Membrane number of sources must be a whole number from {MIN_SOURCES} to {MAX_SOURCES_SETTING}."
LIFETIME_MESSAGE = f"The Membrane ring lifetime must be a number of seconds from {MIN_LIFETIME:g} to {MAX_LIFETIME:g}."
SPREAD_MESSAGE = f"The Membrane spread must be a number from {MIN_SPREAD:g} to {MAX_SPREAD:g}."


@dataclass(frozen=True)
class MembraneSettings:
    """The three settings of the Membrane picture.

    Attributes:
        ``sources``: the Number of sources, a whole number from 1 to 12: how many of the loudest notes of each frame keep a
            steady wave.
        ``lifetime``: the Ring lifetime, a number of seconds from 1 to 8: how long a train (and what a steady wave sent out) lives.
        ``spread``: the Spread, from 0.02 to 0.3: how fast a train widens, its width over the distance it has travelled.
    """

    sources: int = DEFAULT_SOURCES
    lifetime: float = DEFAULT_LIFETIME
    spread: float = DEFAULT_SPREAD


DEFAULT_MEMBRANE_SETTINGS = MembraneSettings(DEFAULT_SOURCES, DEFAULT_LIFETIME, DEFAULT_SPREAD)


def _is_real(value: object) -> bool:
    """Whether ``value`` is a finite real number and not a bool."""
    return not isinstance(value, (bool, np.bool_)) and isinstance(value, numbers.Real) and math.isfinite(value)


def check_membrane_sources(value: object) -> int:
    """The Number of sources as an ``int``: a whole number from 1 to 12 (a bool, a string, a fraction or a non-finite number is refused)."""
    if not _is_real(value) or int(value) != value or not MIN_SOURCES <= value <= MAX_SOURCES_SETTING:
        raise ValueError(SOURCES_MESSAGE)
    return int(value)


def check_membrane_lifetime(value: object) -> float:
    """The Ring lifetime as a ``float``: a number of seconds from 1 to 8 (a bool, a string or a non-finite number is refused)."""
    if not _is_real(value) or not MIN_LIFETIME <= value <= MAX_LIFETIME:
        raise ValueError(LIFETIME_MESSAGE)
    return float(value)


def check_membrane_spread(value: object) -> float:
    """The Spread as a ``float``: a number from 0.02 to 0.3 (a bool, a string or a non-finite number is refused)."""
    if not _is_real(value) or not MIN_SPREAD <= value <= MAX_SPREAD:
        raise ValueError(SPREAD_MESSAGE)
    return float(value)


def check_membrane_settings(value: object) -> MembraneSettings:
    """``value`` with its three settings checked when it is a :class:`MembraneSettings`; anything else is refused."""
    if not isinstance(value, MembraneSettings):
        raise ValueError("The Membrane settings must be a MembraneSettings.")
    return MembraneSettings(
        check_membrane_sources(value.sources), check_membrane_lifetime(value.lifetime), check_membrane_spread(value.spread)
    )


def image_sources(width: int, height: int) -> ImageSources:
    """Each letter's source and its eight mirror images across the edges of the picture, with the sign of what comes back.

    For a source at ``(x, y)`` the images are at ``(ix, iy)`` with ``ix`` one of ``x``, ``-x`` (across the left edge) and ``2 width - x``
    (across the right edge) and ``iy`` one of ``y``, ``-y`` and ``2 height - y``; an image across one edge is upside down (-1), across a
    corner (two reflections) the right way up (+1). The source itself is first. In float32 (the values the shader works out).

    Returns:
        ``ImageSources`` ``(12, 9, 3)``.
    """
    width, height = _check_size(width, height)
    places = source_places(width, height)[:LETTERS].astype(np.float32)
    w, h = np.float32(width), np.float32(height)
    images = np.empty((LETTERS, IMAGES, 3), dtype=np.float32)
    k = 0
    for xi in range(3):
        for yi in range(3):
            x = (places[:, 0], -places[:, 0], np.float32(2) * w - places[:, 0])[xi]
            y = (places[:, 1], -places[:, 1], np.float32(2) * h - places[:, 1])[yi]
            images[:, k, 0] = x
            images[:, k, 1] = y
            images[:, k, 2] = -1.0 if (xi > 0) != (yi > 0) else 1.0
            k += 1
    return images


def _smoothstep(x: ProfileDistances) -> ProfileDistances:
    """``3x^2 - 2x^3`` of ``x`` clipped to 0..1.

    Arrays:
        ``x``: ``ProfileDistances`` ``(2048,)`` - any values along the profile.

    Returns:
        ``ProfileDistances`` ``(2048,)`` - from 0 to 1.
    """
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def train_limit(distances: ArrayLike, front: float, wavelength: float, speed: float, step: float) -> ProfileDistances:
    """The softening of one train where its crests would flicker or be too fine (research Decision 2, fix 3): the product of three
    smoothsteps, each 1 where nothing is wrong.

    With ``Phi = -k F^2 / dd + 2 k F + 2 pi (d / wavelength - DRIFT t)`` the full phase of the train (``k = 2 pi / wavelength``, ``F`` the
    ``front``, ``dd`` the distance clipped to ``F/2 .. 2F``):

    * the crests' motion: ``|dPhi/dt|`` against ``2 pi MAX_TURN LIMIT_FPS`` (a third of a turn a frame at 30 frames a second is a third of
      the local spacing), softened from ``LIMIT_START`` of it to all of it;
    * the crest spacing ``2 pi / (dPhi/dd)``, softened from ``FULL_SPACING`` down to ``MIN_SPACING`` pixels;
    * the period of the two components ``2 pi / |dPhi/dd - k|`` in profile samples, softened from ``FULL_PERIOD_SAMPLES`` down to
      ``MIN_PERIOD_SAMPLES``.

    Arrays:
        ``distances``: ``ArrayLike`` ``(2048,)`` - the profile's distances in pixels (``ProfileDistances``).

    Returns:
        ``ProfileDistances`` ``(2048,)`` - from 0 to 1.
    """
    d = np.asarray(distances, dtype=np.float64)
    k = 2 * math.pi / wavelength
    inside = (d >= 0.5 * front) & (d <= 2.0 * front)
    dd = np.clip(d, 0.5 * front, 2.0 * front)
    along = np.where(inside, k * front * front / (dd * dd), 0.0)  # dPhi/dd
    # dPhi/dt: d/dt of (2 k F - k F^2 / dd), less the drift of the crests
    term = np.where(inside, 2 * k * front * speed / dd, np.where(d < 0.5 * front, 2 * k * speed, 0.5 * k * speed))
    rate = np.abs(2 * k * speed - term - 2 * math.pi * DRIFT)
    limit = 2 * math.pi * MAX_TURN * LIMIT_FPS
    motion = 1.0 - _smoothstep((rate - LIMIT_START * limit) / ((1.0 - LIMIT_START) * limit))
    with np.errstate(divide="ignore"):
        spacing = np.where(along > 0, 2 * math.pi / np.maximum(along, 1e-12), np.inf)
        period = 2 * math.pi / np.maximum(np.abs(along - k), 1e-12) / step
    fine = _smoothstep((spacing - MIN_SPACING) / (FULL_SPACING - MIN_SPACING))
    sampled = _smoothstep((period - MIN_PERIOD_SAMPLES) / (FULL_PERIOD_SAMPLES - MIN_PERIOD_SAMPLES))
    return motion * fine * sampled


def frame_profiles(
    time: float,
    frame_rate: float,
    steady: ArrayLike,
    starts: RippleStarts,
    lifetime: float,
    spread: float,
    width: int,
    height: int,
) -> tuple[TrainProfiles, SourceNotes]:
    """What each source sends out, by distance, in the picture at ``time`` seconds, as two components.

    The distances are ``PROFILE_SAMPLES`` from 0 to ``speed * lifetime``:

    * the steady wave as in Ripples (``ripples.frame_profiles``): ``STEADY_WEIGHT`` times the note's steady value at ``time - d / speed``
      (linear between the middles of the frames), times ``(1 - age / lifetime) ** 2``, in component 0;
    * each train (a start ``t0`` the note takes part in, ``time - lifetime < t0 < time``): the envelope, phase and limit of the
      module text, times ``(1 - tau / lifetime) ** 4`` and the rise ``smoothstep(F / wavelength)``; ``env cos psi`` in component 0 and
      ``env sin psi`` in component 1;
    * everything times ``smoothstep(d / wavelength)`` (soft at the source).

    The sources are the notes whose profile reaches ``MIN_STRENGTH`` (the largest ``hypot`` of the two components), at most
    ``MAX_SOURCES`` (the largest), in note order.

    Arrays:
        ``steady``: ``ArrayLike`` ``(frames, 84)`` - the steady strength of each note in each frame (``SteadyValues``).

    Returns:
        ``TrainProfiles`` ``(sources, 2, 2048)`` float32 and ``SourceNotes`` ``(sources,)``, both with no rows in silence.
    """
    width, height = _check_size(width, height)
    lifetime = check_membrane_lifetime(lifetime)
    spread = check_membrane_spread(spread)
    if not _is_real(frame_rate) or not frame_rate > 0:
        raise ValueError("The frame rate must be a number above 0.")
    values: SteadyValues = np.asarray(steady, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] != NOTE_COLUMNS:
        raise ValueError(f"The steady values must be a (frames, {NOTE_COLUMNS}) array.")
    speed = wave_speed(width, height)
    waves = wavelengths(height)
    distances: ProfileDistances = np.linspace(0.0, speed * lifetime, PROFILE_SAMPLES)
    step = speed * lifetime / (PROFILE_SAMPLES - 1)
    ages = distances / speed
    emitted = time - ages
    sine: dict[int, ProfileDistances] = {}
    cosine: dict[int, ProfileDistances] = {}

    frames = values.shape[0]
    if frames:
        middles = (np.arange(frames) + 0.5) / frame_rate
        first = max(0, int(math.floor((time - lifetime) * frame_rate)) - 1)
        last = min(frames, int(math.ceil(time * frame_rate)) + 2)
        if first < last:
            fade = (1.0 - ages / lifetime) ** 2
            for note in np.flatnonzero(values[first:last].any(axis=0)):
                strength = np.interp(emitted, middles, values[:, note], left=values[0, note], right=0.0)
                strength[(emitted < 0) | (emitted > middles[-1])] = 0.0
                if strength.any():
                    sine[int(note)] = STEADY_WEIGHT * strength * fade

    times = np.asarray(starts.times, dtype=np.float64)
    amounts = np.asarray(starts.amounts, dtype=np.float64)
    if times.size:
        for index in np.flatnonzero((times < time) & (times > time - lifetime)):
            start = float(times[index])
            tau = time - start
            front = speed * tau
            fade = (1.0 - tau / lifetime) ** 4
            offset = (2 * math.pi * DRIFT * start) % (2 * math.pi)
            dd = np.clip(distances, 0.5 * front, 2.0 * front)
            for note in np.flatnonzero(amounts[index] > 0):
                wave = float(waves[note])
                k = 2 * math.pi / wave
                sigma = math.sqrt((spread * front) ** 2 + wave * wave)
                rise = float(_smoothstep(np.array(front / wave)))
                envelope = (
                    amounts[index, note] * fade * rise * math.sqrt(wave / sigma) * np.exp(-0.5 * ((distances - front) / sigma) ** 2)
                )
                envelope = envelope * train_limit(distances, front, wave, speed, step)
                psi = -k * front * front / dd + 2 * k * front - k * distances + offset
                sine[int(note)] = sine.get(int(note), 0.0) + envelope * np.cos(psi)
                cosine[int(note)] = cosine.get(int(note), 0.0) + envelope * np.sin(psi)

    rows = []  # (peak, note, component 0, component 1)
    zero = np.zeros(PROFILE_SAMPLES)
    for note in set(sine) | set(cosine):
        near = _smoothstep(distances / waves[note])
        a = np.broadcast_to(sine.get(note, zero), distances.shape) * near
        b = np.broadcast_to(cosine.get(note, zero), distances.shape) * near
        peak = float(np.hypot(a, b).max())
        if peak >= MIN_STRENGTH:
            rows.append((peak, note, a, b))
    rows.sort(key=lambda row: (-row[0], row[1]))
    kept = sorted(rows[:MAX_SOURCES], key=lambda row: row[1])
    notes: SourceNotes = np.array([row[1] for row in kept], dtype=np.int64)
    result: TrainProfiles = np.zeros((len(kept), 2, PROFILE_SAMPLES), dtype=np.float32)
    for n, row in enumerate(kept):
        result[n, 0] = row[2]
        result[n, 1] = row[3]
    return result, notes


def _read(row: ArrayLike, position: WaveField) -> WaveField:
    """One profile read at ``position`` (in samples) by linear interpolation between its two nearest samples, 0 beyond the last.

    Arrays:
        ``row``: ``ArrayLike`` ``(2048,)`` - one component of one source's profile (a row of ``TrainProfiles``).
        ``position``: ``WaveField`` ``(height, width)`` - the distance of each pixel in samples.

    Returns:
        ``WaveField`` ``(height, width)``.
    """
    samples = np.asarray(row, dtype=np.float32)
    low = np.floor(position)
    weight = position - low
    index = low.astype(np.int64)
    inside = index < PROFILE_SAMPLES - 1
    index = np.clip(index, 0, PROFILE_SAMPLES - 2)
    return np.where(inside, samples[index] * (np.float32(1) - weight) + samples[index + 1] * weight, np.float32(0))


def wave_field(
    profiles: ArrayLike, notes: ArrayLike, time: float, width: int, height: int, lifetime: float
) -> tuple[WaveField, WaveSlopes]:
    """The height and the shading slope of the drumhead at the center of every pixel (the numpy drawing; the shader of
    ``membrane_gpu`` is the same formula).

    For each source, its nine images (``image_sources``) with their signs: at the distance ``d`` of the pixel center from the image, the
    two components read from the profile, ``h += sign (A sin c + B cos c)`` and the slope ``+= sign (A cos c - B sin c) (2 pi /
    wavelength of REFERENCE_NOTE) (p - image) / max(d, EPSILON)``, ``c = 2 pi (d / wavelength - drift)``. An image whose nearest
    distance from the picture is beyond the profile (``speed * lifetime``) is skipped. In float32.

    Arrays:
        ``profiles``: ``ArrayLike`` ``(sources, 2, 2048)`` - what each source sends out by distance (``TrainProfiles``).
        ``notes``: ``ArrayLike`` ``(sources,)`` - the note of each source (``SourceNotes``).

    Returns:
        ``WaveField`` ``(height, width)`` and ``WaveSlopes`` ``(height, width, 2)``, float32.
    """
    width, height = _check_size(width, height)
    rows: TrainProfiles = np.asarray(profiles, dtype=np.float32)
    which: SourceNotes = np.asarray(notes, dtype=np.int64)
    if rows.ndim != 3 or rows.shape[1:] != (2, PROFILE_SAMPLES) or which.shape != (rows.shape[0],):
        raise ValueError(f"The profiles must be (sources, 2, {PROFILE_SAMPLES}) with one note for each.")
    waves = wavelengths(height).astype(np.float32)
    step = np.float32(wave_speed(width, height) * check_membrane_lifetime(lifetime) / (PROFILE_SAMPLES - 1))
    reference = np.float32(2 * math.pi) / waves[REFERENCE_NOTE]
    drift = np.float32(drift_phase(time))
    two_pi = np.float32(2 * math.pi)
    xs = np.arange(width, dtype=np.float32) + np.float32(0.5)
    ys = np.arange(height, dtype=np.float32) + np.float32(0.5)
    field = np.zeros((height, width), dtype=np.float32)
    slopes = np.zeros((height, width, 2), dtype=np.float32)
    images = image_sources(width, height)
    reach = np.float32(step * (PROFILE_SAMPLES - 1))
    for row, note in zip(rows, which):
        wave = waves[note]
        for ix, iy, sign in images[int(note) % LETTERS]:
            nearest_x = max(np.float32(0), -ix, ix - np.float32(width))
            nearest_y = max(np.float32(0), -iy, iy - np.float32(height))
            if math.hypot(float(nearest_x), float(nearest_y)) >= float(reach):
                continue  # nothing it sends reaches the picture
            dx = xs[None, :] - ix
            dy = ys[:, None] - iy
            d = np.sqrt(dx * dx + dy * dy)
            position = d / step
            a, b = _read(row[0], position), _read(row[1], position)
            c = two_pi * (d / wave - drift)
            field += sign * (a * np.sin(c) + b * np.cos(c))
            change = sign * (a * np.cos(c) - b * np.sin(c)) * reference / np.maximum(d, np.float32(EPSILON))
            slopes[..., 0] += change * dx
            slopes[..., 1] += change * dy
    return field, slopes


def draw_cpu(
    profiles: ArrayLike, notes: ArrayLike, time: float, width: int, height: int, lifetime: float, colors: ArrayLike
) -> Pictures:
    """One picture drawn with numpy: ``shade(wave_field(...))``.

    Arrays:
        ``profiles``: ``ArrayLike`` ``(sources, 2, 2048)`` - what each source sends out by distance (``TrainProfiles``).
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


def write_membrane_frames(
    values: ArrayLike,
    starts: RippleStarts,
    settings: MembraneSettings,
    colormap: str,
    directory: Path,
    width: int,
    height: int,
    frame_rate: float,
    extra_notes: int = 0,
    renderer: str = "auto",
) -> None:
    """Save one Membrane PNG of ``width`` x ``height`` for each row of ``values`` as ``frame_000000.png`` and up.

    Everything is checked before anything is written. The steady values are made once; then for each frame, at the time of its middle
    ``(f + 0.5) / frame_rate``, the profiles (``frame_profiles()``) and the picture. ``renderer`` as Ripples: ``"auto"`` draws on the
    graphics card when a context can be made and with numpy otherwise (with a warning in the log), ``"gpu"`` refuses with
    ``RuntimeError`` without one, ``"cpu"`` always draws with numpy.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 84 or more)`` - the strength of each note in each frame (``NoteStrengths``).

    ``extra_notes`` is the Extra notes setting k, 0 to the smaller of the Number of sources and 8.
    """
    settings = check_membrane_settings(settings)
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
            raise RuntimeError("Membrane cannot be drawn on the graphics card here: no OpenGL 3.3 context could be made.")
        if not use_gpu:
            log.warning("Membrane: no graphics card context; drawing the frames with numpy (much slower).")
    directory.mkdir(parents=True, exist_ok=True)
    count = strengths.shape[0]

    def profiles_of(index: int) -> tuple[TrainProfiles, SourceNotes]:
        time = (index + 0.5) / frame_rate
        return frame_profiles(time, frame_rate, steady, starts, settings.lifetime, settings.spread, width, height)

    with ThreadPoolExecutor(max_workers=SAVE_WORKERS) as pool:
        pending: deque[Future[None]] = deque()
        if use_gpu:
            from .membrane_gpu import MembraneRenderer

            with MembraneRenderer(width, height, colors, settings.lifetime) as gpu:
                for index in range(count):
                    profiles, notes = profiles_of(index)
                    picture = gpu.render(profiles, notes, (index + 0.5) / frame_rate)
                    pending.append(pool.submit(_save, picture, directory, index))
                    while len(pending) > 4 * SAVE_WORKERS:
                        pending.popleft().result()
        else:

            def draw_and_save(index: int) -> None:
                profiles, notes = profiles_of(index)
                time = (index + 0.5) / frame_rate
                _save(draw_cpu(profiles, notes, time, width, height, settings.lifetime, colors), directory, index)

            for index in range(count):
                pending.append(pool.submit(draw_and_save, index))
                while len(pending) > 4 * SAVE_WORKERS:
                    pending.popleft().result()
        while pending:
            pending.popleft().result()
