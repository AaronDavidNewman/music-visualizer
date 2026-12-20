"""The ``harmonograph`` kind of picture: a curve drawn by two pendulums for each axis, tuned by the key the music is in.

It grew out of the sandbox (the user's code of 2026-12-17). A harmonograph is a pen moved by swinging pendulums: here the
x of the pen is the sum of two sines and so is the y.

* **The frequencies.** Each sine has the frequency of a pitch name, ``BASE_FREQUENCY x 2 ** (pitch / 12)`` hertz (pitch 0 to
  11, C first). The **tone** pendulums take the two leading pitch names of the energy row of the key area (the tonal centre,
  ``key_area``), and the **key** pendulums the two leading keys of the signature row. x is tone 1 plus half of key 1, y is
  tone 2 plus half of key 2. A sine of ``f`` hertz is ``sin(f / (2 pi) x t)``: as the user wrote it, a slow swing.
* **The drift.** A pendulum does not jump to a new pitch: each frame it moves toward it by a step of ``round(votes / 2) + 1``
  hertz, where ``votes`` are the votes of the pitch it moves to (stronger votes, faster moves). Within one step of the pitch it
  takes the largest whole step that does not reach it, so within 1 Hz it stays where it is (:func:`drift_toward`). The first
  frequency is taken as it is. Nothing is drawn until the tone pendulums have a frequency.
* **The curve.** Each frame draws the time from the frame's start to ``buffers`` frames later, at one point for each column of
  the picture, around the centre. Its size is ``height / 10 x (2 + beat)``: it swells with the local peak. It is drawn
  ``buffers`` times, each copy 0.9 the size of the one before and with a pen one pixel thinner (the first is ``buffers`` pixels
  wide).
* **The trail.** There are ``buffers`` (the Trail buffers setting, 4 to 8) pictures of numbers, used in turn: a frame draws into
  one, every other one fades to 0.9 of itself, and the frame shows the one it drew into. A pixel the curve passes takes
  ``256 / buffers`` plus 0.9 times what the other buffers hold there, so where the curve keeps returning it grows brighter,
  and what a buffer held before fades away over the frames: the fading tail and the continuity of the picture.
* **The colors.** A pixel below 1 is the background (black, or the picked Background); above, the colormap at that number (at
  most 255). The colormap is turned around when its first color is brighter than its last, so that a fading tail grows darker.

The settings are the Trail buffers, the Key half-life (the signature votes) and the Tone half-life (the energy votes), with the
Minimum distance of the local peaks (the beat), the colormap and the background.

Order of operations:
    1. Check the inputs - ``write_frames_harmonograph()`` - the colormap, the number of buffers, ``NoteStrengths``
       ``(frames, 88)`` for the frame count, and a ``HarmonographData`` with one row for each frame (``KeyAreaData``,
       ``BeatPositions`` ``(frames,)``).
    2. The colormap as a table (darkest first) and the background color, once - ``ColorTable`` ``(256, 3)``; the buffers -
       ``TrailBuffers`` ``(buffers, height, width)``, all 0.
    3. For each frame, in order (each frame needs the buffers of the one before):
       a. The curve of the frame - ``curve_points()`` - two ``PixelCoordinates`` ``(copies, width)`` (x and y), from the four
          frequencies and the beat.
       b. Paint it into the frame's buffer - ``Harmonograph.paint()`` - from ``PaintMask`` ``(height, width)``; fade the other
          buffers.
       c. The picture of that buffer - ``Harmonograph.picture()`` - ``Pictures`` ``(height, width, 3)``, saved as
          ``frame_<index>.png``.
       d. Move the four frequencies toward the leading pitches of the frame - ``Harmonograph.retune()`` with
          ``drift_toward()``; the next frame uses them.
"""

import math
import numbers
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .array_types import ArrayLike, BeatPositions, ColorTable, NoteStrengths, PaintMask, Pictures, PixelCoordinates, TrailBuffers
from .background import BackgroundColor, background_or
from .colormaps import check_colormap, lookup_table
from .key_area import DEFAULT_KEY_HALF_LIFE, KeyAreaData

OWN_BACKGROUND = (0, 0, 0)  # the background when the default is chosen

MIN_BUFFERS = 4
MAX_BUFFERS = 8
DEFAULT_BUFFERS = 6  # the sandbox's HISTORY_COUNT
BUFFERS_MESSAGE = f"The Harmonograph trail buffers must be a whole number from {MIN_BUFFERS} to {MAX_BUFFERS}."
DEFAULT_TONE_HALF_LIFE = DEFAULT_KEY_HALF_LIFE  # the sandbox faded both rows at the Key half-life
TONE_HALF_LIFE_MESSAGE = "The tone half-life must be a whole number of seconds from 1 to 60."  # the range of the Key half-life

BASE_FREQUENCY = 64.0  # hertz of pitch 0 (C); each pitch name above is a semitone higher
SECOND_PENDULUM = 0.5  # the key pendulum swings half as far as the tone pendulum of its axis
SIZE_SHARE = 0.1  # the swing is this share of the height times (REST_SIZE + beat)
REST_SIZE = 2.0
COPY_SHRINK = 0.9  # each copy of the curve is this share of the size of the one before
FADE = 0.9  # each frame the buffers that are not drawn into keep this share of their numbers
CARRY = 0.9  # a painted pixel adds this share of what the other buffers hold there
VISIBLE = 1.0  # a number below this is the background


@dataclass(frozen=True)
class HarmonographData:
    """What the job measures for the Harmonograph, one row per frame.

    Attributes:
        ``key``: ``KeyAreaData`` - the two key areas of every frame (``recent_notes.key_areas()``): the signature votes fade at
            the Key half-life and the energy votes at the Tone half-life.
        ``beat``: ``BeatPositions`` ``(frames,)`` - the place of the middle of each frame in the local energy peak, 0 (bottom)
            to 1 (top) (``LocalPeaks.frame_positions()``, with the Minimum distance).
        ``frame_rate``: frames a second; frame ``f`` covers ``f / frame_rate`` to ``(f + 1) / frame_rate`` seconds.
    """

    key: KeyAreaData
    beat: BeatPositions
    frame_rate: float

    @property
    def frame_count(self) -> int:
        """The number of frames: the length of ``beat``."""
        return int(np.asarray(self.beat).shape[0])


def check_harmonograph_buffers(value: object) -> int:
    """Return ``value`` as an ``int`` when it is a whole number from 4 to 8 (a bool, a string, a fraction or a non-finite
    number is refused with :data:`BUFFERS_MESSAGE`)."""
    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or value != int(value)
        or not MIN_BUFFERS <= value <= MAX_BUFFERS
    ):
        raise ValueError(BUFFERS_MESSAGE)
    return int(value)


def pitch_frequency(pitch: int) -> float:
    """The frequency in hertz of a pendulum on pitch name ``pitch`` (0 for C to 11 for B)."""
    return BASE_FREQUENCY * 2.0 ** (pitch / 12.0)


def drift_toward(current: float, target: float, step: float) -> float:
    """The frequency after one frame of moving from ``current`` toward ``target`` by at most ``step`` hertz.

    A frequency of 0 (none yet) becomes ``target``. Farther than ``step`` away, it moves by ``step``. Otherwise it moves by the
    largest whole number of hertz, below ``step``, that is less than the distance, so a distance of 1 Hz or less stays (the
    user's stepping down from ``step`` one hertz at a time).
    """
    if current == 0.0:
        return float(target)
    gap = target - current
    if abs(gap) > step:
        return current + math.copysign(step, gap)
    move = min(step - 1.0, math.ceil(abs(gap)) - 1.0)
    return current + math.copysign(move, gap) if move >= 1.0 else current


def curve_points(
    frame: int, frame_rate: float, buffers: int, beat: float, tones: tuple[float, float], keys: tuple[float, float], width: int, height: int
) -> tuple[PixelCoordinates, PixelCoordinates]:
    """The pixels of the ``buffers`` copies of the curve of frame ``frame``: the time from the frame's start to ``buffers``
    frames later, one point for each column, around the centre of the picture; each copy 0.9 the size of the one before.

    Returns:
        Two ``PixelCoordinates`` ``(buffers, width)`` - the column (x) and the row (y) of each point of each copy, from the
        largest copy to the smallest; whole numbers, which may lie outside the picture.
    """
    times = np.linspace(frame / frame_rate, (frame + buffers) / frame_rate, width)
    swing_x = np.sin(tones[0] / (2 * np.pi) * times) + SECOND_PENDULUM * np.sin(keys[0] / (2 * np.pi) * times)
    swing_y = np.sin(tones[1] / (2 * np.pi) * times) + SECOND_PENDULUM * np.sin(keys[1] / (2 * np.pi) * times)
    sizes = height * SIZE_SHARE * (REST_SIZE + beat) * COPY_SHRINK ** np.arange(buffers)
    # truncated toward 0, as the sandbox did
    xs = width // 2 + (sizes[:, None] * swing_x[None, :]).astype(np.int32)
    ys = height // 2 + (sizes[:, None] * swing_y[None, :]).astype(np.int32)
    return xs, ys


class Harmonograph:
    """The pendulums and the trail buffers of one picture, carried from frame to frame.

    Attributes:
        ``buffers``: ``TrailBuffers`` ``(count, height, width)`` - the numbers of each buffer; the frame's color comes from them.
        ``colors``: ``ColorTable`` ``(256, 3)`` - the colormap, darkest first.
        ``tones``, ``keys``: the frequencies in hertz of the two tone pendulums and the two key pendulums (0: none yet).
    """

    def __init__(self, count: int, width: int, height: int, colors: ColorTable, background: tuple[int, int, int]) -> None:
        """``count`` empty buffers of ``height`` x ``width`` and no pendulum frequency yet.

        Arrays:
            ``colors``: ``ColorTable`` ``(256, 3)`` - the colormap, 0 to 255 (turned around here when its first color is the
                brighter).
        """
        self.count = count
        self.width = width
        self.height = height
        # turned around when the first color is the brighter, so that a fading tail grows darker
        self.colors: ColorTable = colors[::-1] if int(colors[0].sum()) > int(colors[-1].sum()) else colors
        self.background = np.asarray(background, dtype=np.uint8)
        self.buffers: TrailBuffers = np.zeros((count, height, width), dtype=np.float32)
        self.current = 0
        self.ink = float(round(self.colors.shape[0] / count))  # what a pixel the curve passes starts with
        self.top = float(self.colors.shape[0] - 1)
        self.tones = [0.0, 0.0]
        self.keys = [0.0, 0.0]

    def mask(self, xs: PixelCoordinates, ys: PixelCoordinates) -> PaintMask:
        """The pixels painted by the copies of the curve: copy ``z`` with a square pen of ``count - z`` pixels, reaching right
        and down from each point; a point left of or above the picture paints nothing, a pen square is cut at the right and
        bottom edges.

        Arrays:
            ``xs``, ``ys``: ``PixelCoordinates`` ``(copies, width)`` - the column and the row of each point of each copy.

        Returns:
            ``PaintMask`` ``(height, width)`` - True where the curve paints.
        """
        painted: PaintMask = np.zeros((self.height, self.width), dtype=bool)
        for z in range(xs.shape[0]):
            pen = self.count - z
            inside = (xs[z] >= 0) & (ys[z] >= 0)
            x0, y0 = xs[z][inside], ys[z][inside]
            offsets = np.arange(pen)
            cols = (x0[:, None, None] + offsets[None, None, :]).repeat(pen, axis=1)
            rows = (y0[:, None, None] + offsets[None, :, None]).repeat(pen, axis=2)
            keep = (cols < self.width) & (rows < self.height)
            painted[rows[keep], cols[keep]] = True
        return painted

    def paint(self, painted: PaintMask) -> None:
        """Paint the pixels into the current buffer (``ink`` plus 0.9 of what the other buffers hold there, at most 255), then
        fade every other buffer to 0.9 of itself.

        Arrays:
            ``painted``: ``PaintMask`` ``(height, width)`` - True where the curve paints.
        """
        buffer = self.buffers[self.current]
        if painted.any():
            others = self.buffers[:, painted].sum(axis=0) - buffer[painted]
            buffer[painted] = np.minimum(self.ink + CARRY * others, self.top)
        for index in range(self.count):
            if index != self.current:
                self.buffers[index] *= FADE

    def picture(self) -> Pictures:
        """The picture of the current buffer: the background below 1, else the color at the number (at most 255).

        Returns:
            ``Pictures`` ``(height, width, 3)`` - 0 to 255.
        """
        buffer = self.buffers[self.current]
        image: Pictures = self.colors[np.minimum(buffer, self.top).astype(np.uint8)]
        image[buffer < VISIBLE] = self.background
        return image

    def retune(self, key: KeyAreaData, frame: int) -> None:
        """Move the four pendulums toward the two leading pitch names of the energy row (tone) and the two leading keys of the
        signature row (key) of frame ``frame``, each by ``round(votes / 2) + 1`` hertz at most (:func:`drift_toward`)."""
        tone_order = np.argsort(key.energy_levels[frame])[::-1]
        key_order = np.argsort(key.signature_levels[frame])[::-1]
        for i in range(2):
            tone = int(tone_order[i])
            self.tones[i] = drift_toward(self.tones[i], pitch_frequency(tone), float(np.round(key.energy_votes[frame, tone] / 2) + 1))
            sign = int(key_order[i])
            self.keys[i] = drift_toward(self.keys[i], pitch_frequency(sign), float(np.round(key.signature_votes[frame, sign] / 2) + 1))

    def advance(self) -> None:
        """The next frame draws into the next buffer."""
        self.current = (self.current + 1) % self.count


def draw_frame(frame: int, data: HarmonographData, state: Harmonograph) -> Pictures:
    """The picture of frame ``frame`` (step 3 of the module's order of operations); ``state`` carries the pendulums and the
    buffers to the next frame.

    Returns:
        ``Pictures`` ``(height, width, 3)`` - the picture of the frame, 0 to 255.
    """
    if state.tones[0] != 0.0:  # nothing to draw before the first frequency
        xs, ys = curve_points(
            frame, data.frame_rate, state.count, float(data.beat[frame]), tuple(state.tones), tuple(state.keys), state.width, state.height
        )
        state.paint(state.mask(xs, ys))
    else:
        state.paint(np.zeros((state.height, state.width), dtype=bool))
    image = state.picture()
    state.advance()
    state.retune(data.key, frame)
    return image


def write_frames_harmonograph(
    values: ArrayLike,
    data: HarmonographData,
    colormap: str,
    directory: Path,
    width: int,
    height: int,
    buffers: int = DEFAULT_BUFFERS,
    background: BackgroundColor = None,
) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame as ``frame_000000.png`` and up. Everything is checked before
    anything is written.

    ``background`` (feature 050) is the picked color as (red, green, blue) from 0 to 255, or ``None`` (the default) for black.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 88)`` - the strength of each note in each frame (``NoteStrengths``); only their
            number is used.
    """
    colormap = check_colormap(colormap)
    count = check_harmonograph_buffers(buffers)
    strengths: NoteStrengths = np.asarray(values, dtype=np.float64)
    if strengths.ndim != 2 or not np.isfinite(strengths).all():
        raise ValueError("The note values must be a (frames, notes) array of finite numbers.")
    frames = strengths.shape[0]
    if data.frame_count != frames or data.key.frame_count != frames:
        raise ValueError(f"The harmonograph data must have one row for each of the {frames} frames.")
    for size in (width, height):
        if isinstance(size, (bool, np.bool_)) or not isinstance(size, numbers.Integral) or size < 1:
            raise ValueError("The picture size must be two whole numbers of at least 1.")
    state = Harmonograph(count, int(width), int(height), lookup_table(colormap), background_or(background, OWN_BACKGROUND))
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(frames):
        Image.fromarray(draw_frame(frame, data, state), "RGB").save(directory / f"frame_{frame:06d}.png", compress_level=1)
