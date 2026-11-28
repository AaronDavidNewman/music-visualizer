"""The ``energy-graphs`` kind of picture (feature 048, replacing the running totals of feature 034): the recent notes as a
keyboard of 84 bars seen in three dimensions, whose colors change from frame to frame.

The picture is 600 x 400 pixels on a dark grey background (:data:`BACKGROUND`): 84 boxes, one for each note, in **two rows of
42** - the lower notes (A1 to D5) in the front row and the higher notes (D#5 to G#8) in the back row, each from low to high,
left to right. The boxes never move or change size: they are like piano keys, all of the same width and depth, the white-key
notes of one height and the black-key notes (C#, D#, F#, G#, A#) a little shorter (:data:`BLACK_KEY_HEIGHT`, 75 %). They are
drawn in an oblique projection: each box shows its front, its top and its right side, and the back row is raised and set back
so that the top of every box can be seen.

Only the **colors** change: the top of a box has the color of the colormap at the place of its note (``recent_notes``: how
strongly and how often the note started lately, relative to the peak of its section of the piece, 0 for the first color and 1
for the last); its front is a little darker (:data:`FRONT_SHADE`) and its side darker still (:data:`SIDE_SHADE`).

This module also keeps :func:`quasi_db`, the quasi-decibel value of feature 034 that ``recent_notes`` adds at each start.

The numbers of all frames are worked out first (``recent_notes.recent_note_data``); drawing is then independent for every
frame: the background (title and octave labels) is drawn once and copied, and the boxes are polygons, back row first, each
row from left to right, so nearer boxes cover farther ones. This module knows nothing about the audio, the job or the page.

Order of operations:
    1. (Before drawing, for ``recent_notes``) turn the strengths into quasi-decibels - ``quasi_db()`` - ``QuasiDecibels``
       ``(windows, 84)``: ``20 log10(amplitude) / (20 log10(loudest amplitude of the file))``, from 0 to 1.
    2. (Drawing, ``write_energy_frames()``) check the data - ``_check_data()`` - the ``ColorLevels`` ``(frames, 84)`` of a
       ``RecentNoteData`` - and the picture size.
    3. Make the layout and the part of the picture that never changes, once - ``_Layout``, ``_background()`` - the boxes'
       corners, the title and the octave labels.
    4. Draw each frame on its own (a few threads) - ``_frame()`` - for each box its side, front and top in the colors of its
       level (``ColorTable`` ``(256, 3)``): a ``Pictures`` ``(height, width, 3)`` picture saved as ``frame_<index>.png``.
"""

from __future__ import annotations

import numbers
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .array_types import ArrayLike, ColorLevels, ColorTable, NoteStrengths, QuasiDecibels
from .colormaps import COLORMAP_STEPS, check_colormap, lookup_table
from .frame_saving import SAVE_WORKERS

if TYPE_CHECKING:  # recent_notes imports this module (for quasi_db)
    from .recent_notes import RecentNoteData

NOTES = 84  # the boxes: the 84 piano notes (the first 84 of the 88 note values)
ROW_NOTES = 42  # the boxes in a row: the front row has the lower 42 notes, the back row the higher 42
BLACK_KEYS = frozenset({1, 4, 6, 9, 11})  # the black-key notes counted from A (A#, C#, D#, F#, G#); column 0 is A1
BLACK_KEY_HEIGHT = 0.75  # the height of a black-key box, as a share of a white-key box
FRONT_SHADE = 0.8  # the front of a box: its color times this
SIDE_SHADE = 0.6  # the right side of a box
BACKGROUND = (32, 32, 32)  # dark grey: every colormap color shows on it
INK = (220, 220, 220)  # the title and the labels
TITLE = "Recent notes"

# The layout of the 600 x 400 picture, in pixels from the top left. Another size scales it and centers it.
REFERENCE_WIDTH = 600
REFERENCE_HEIGHT = 400
TITLE_X = 10
TITLE_Y = 10
FONT_SIZE = 13
BAR_WIDTH = 11.0  # the width of the front of a box
BAR_GAP = 1.5  # between two boxes of a row
DEPTH_X = 7.0  # the depth of a box seen in the oblique projection: to the right ...
DEPTH_Y = 7.0  # ... and up
WHITE_HEIGHT = 120.0  # the height of the front of a white-key box
FRONT_BASE = 360.0  # the bottom of the front row
BACK_SHIFT_X = 10.0  # the back row is this far to the right of the front row ...
BACK_SHIFT_Y = 110.0  # ... and this far up, so the tops of its boxes are above the tops of the front row
LABEL_GAP = 4.0  # between a row and its labels


def _check_note_values(values: ArrayLike) -> NoteStrengths:
    """The note values as a float64 array with at least 84 columns, finite and not negative; anything else is refused.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 84 or more)`` - the strength of each note in each analysis window.

    Returns:
        ``NoteStrengths`` ``(windows, columns)`` - the same numbers as float64.
    """
    try:
        array = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError):
        raise ValueError("The note values must be numbers.") from None
    if array.ndim != 2 or array.shape[1] < NOTES:
        raise ValueError(f"The note values must be a (windows, {NOTES} or more) array.")
    if array.size and (not np.isfinite(array).all() or array.min() < 0):
        raise ValueError("The note values must be finite numbers that are not negative.")
    return array


def quasi_db(values: ArrayLike, peak: float | None = None) -> QuasiDecibels:
    """The quasi-decibel value of each of the 84 notes in each window: a ``float64`` array ``(windows, 84)``,
    ``20 log10(amp) / (20 log10(peak))``.

    ``peak`` is the largest amplitude of any note of any window (by default the largest of the 84 columns of
    ``values``). The loudest note of the file gets 1 and every fainter note less. A note with no strength gets 0; a
    negative result (an amplitude under 1) is clamped to 0; with a ``peak`` of 1 or less (the ratio of logarithms is not
    defined, or turned upside down) everything is 0. Columns after the 84th are left out; the input is not changed.

    Arrays:
        ``values``: ``ArrayLike`` ``(windows, 84 or more)`` - the strength (amplitude) of each note in each analysis
            window (``NoteStrengths``).

    Returns:
        ``QuasiDecibels`` ``(windows, 84)`` - the quasi-decibel value of each note in each window: 1 for the loudest note
        of the file, less for fainter notes, never below 0.
    """
    drawn = _check_note_values(values)[:, :NOTES]
    if peak is None:
        peak = float(drawn.max()) if drawn.size else 0.0
    elif isinstance(peak, (bool, np.bool_)) or not isinstance(peak, numbers.Real) or not np.isfinite(peak) or peak < 0:
        raise ValueError("The peak must be a finite number that is not negative.")
    out = np.zeros(drawn.shape, dtype=np.float64)
    if peak <= 1.0:
        return out
    sounding = drawn > 0
    out[sounding] = 20.0 * np.log10(drawn[sounding]) / (20.0 * np.log10(peak))
    return np.maximum(out, 0.0)


def is_black_key(note: int) -> bool:
    """Whether the note (0 for A1, counting semitones up) is a black key of a piano: C#, D#, F#, G# or A#."""
    return int(note) % 12 in BLACK_KEYS


def _check_data(data: RecentNoteData) -> None:
    """Refuse data whose ``levels`` are not a ``ColorLevels`` ``(frames, 84)`` array of numbers from 0 to 1."""
    levels = np.asarray(data.levels)
    if levels.ndim != 2 or levels.shape[1] != NOTES or levels.dtype.kind not in "iuf":
        raise ValueError(f"The color levels must be a (frames, {NOTES}) array of numbers.")
    if levels.size and (not np.isfinite(levels.astype(np.float64)).all() or levels.min() < 0 or levels.max() > 1):
        raise ValueError("The color levels must be finite numbers from 0 to 1.")


Polygon = list[tuple[int, int]]


class _Layout:
    """The corners of every box for a frame size: the 600 x 400 layout scaled by the smaller ratio and centered."""

    def __init__(self, width: int, height: int) -> None:
        scale = min(width / REFERENCE_WIDTH, height / REFERENCE_HEIGHT)
        dx = (width - REFERENCE_WIDTH * scale) / 2
        dy = (height - REFERENCE_HEIGHT * scale) / 2
        self.width, self.height, self.scale = width, height, scale
        self.x = lambda v: int(round(dx + v * scale))
        self.y = lambda v: int(round(dy + v * scale))
        self.font_size = max(6, int(round(FONT_SIZE * scale)))
        row_width = ROW_NOTES * BAR_WIDTH + (ROW_NOTES - 1) * BAR_GAP + BACK_SHIFT_X + DEPTH_X
        self.left = (REFERENCE_WIDTH - row_width) / 2  # the front row starts here: the whole keyboard is centered
        # the faces of each box, in reference units, then in pixels: (side, front, top) polygons
        self.faces: list[tuple[Polygon, Polygon, Polygon]] = [self._box(note) for note in range(NOTES)]

    def corner(self, note: int) -> tuple[float, float, float]:
        """The left edge, the bottom and the height of the front of the box of a note, in reference units."""
        row, place = divmod(note, ROW_NOTES)
        x = self.left + place * (BAR_WIDTH + BAR_GAP) + row * BACK_SHIFT_X
        base = FRONT_BASE - row * BACK_SHIFT_Y
        return x, base, WHITE_HEIGHT * (BLACK_KEY_HEIGHT if is_black_key(note) else 1.0)

    def _box(self, note: int) -> tuple[Polygon, Polygon, Polygon]:
        x, base, tall = self.corner(note)
        top = base - tall
        p = lambda u, v: (self.x(u), self.y(v))
        side = [p(x + BAR_WIDTH, top), p(x + BAR_WIDTH + DEPTH_X, top - DEPTH_Y), p(x + BAR_WIDTH + DEPTH_X, base - DEPTH_Y), p(x + BAR_WIDTH, base)]
        front = [p(x, top), p(x + BAR_WIDTH, top), p(x + BAR_WIDTH, base), p(x, base)]
        upper = [p(x, top), p(x + BAR_WIDTH, top), p(x + BAR_WIDTH + DEPTH_X, top - DEPTH_Y), p(x + DEPTH_X, top - DEPTH_Y)]
        return side, front, upper

    def top_center(self, note: int) -> tuple[int, int]:
        """A pixel in the left part of the top of the box of a note, which no other box covers."""
        x, base, tall = self.corner(note)
        return self.x(x + BAR_WIDTH * 0.3 + DEPTH_X / 2), self.y(base - tall - DEPTH_Y / 2)

    def front_center(self, note: int) -> tuple[int, int]:
        """A pixel in the middle of the lower part of the front of the box of a note in the front row (``note`` below 42)."""
        x, base, tall = self.corner(note)
        return self.x(x + BAR_WIDTH * 0.4), self.y(base - tall * 0.3)


def _background(layout: _Layout) -> Image.Image:
    """The part of the picture that never changes: the background color, the title and the octave labels (the name of
    every A under the front row and above the back row)."""
    picture = Image.new("RGB", (layout.width, layout.height), BACKGROUND)
    draw = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=layout.font_size)
    draw.text((layout.x(TITLE_X), layout.y(TITLE_Y)), TITLE, fill=INK, font=font, anchor="lt")
    for note in range(0, NOTES, 12):  # every A: A1 is column 0
        x, base, tall = layout.corner(note)
        middle = layout.x(x + BAR_WIDTH / 2)
        name = f"A{note // 12 + 1}"
        if note < ROW_NOTES:
            draw.text((middle, layout.y(base + LABEL_GAP)), name, fill=INK, font=font, anchor="mt")
        else:
            draw.text((middle + layout.x(DEPTH_X) - layout.x(0), layout.y(base - tall - DEPTH_Y - LABEL_GAP)), name, fill=INK, font=font, anchor="mb")
    return picture


def _shade(color: tuple[int, int, int], share: float) -> tuple[int, int, int]:
    """The color darkened to ``share`` of its brightness (each channel rounded)."""
    return (int(round(color[0] * share)), int(round(color[1] * share)), int(round(color[2] * share)))


def _frame(levels: ColorLevels, base: Image.Image, layout: _Layout, table: ColorTable) -> Image.Image:
    """One picture: the 84 boxes in the colors of their levels over the background.

    Arrays:
        ``levels``: ``ColorLevels`` ``(84,)`` - the place of each note's box in the colormap in this frame, 0 to 1.
        ``table``: ``ColorTable`` ``(256, 3)`` - the colors of the colormap.
    """
    picture = base.copy()
    draw = ImageDraw.Draw(picture)
    rows = np.rint(np.asarray(levels, dtype=np.float64) * (COLORMAP_STEPS - 1)).astype(int)
    order = list(range(ROW_NOTES, NOTES)) + list(range(ROW_NOTES))  # the back row first, then the front row; each row left to right
    for note in order:
        color = tuple(int(c) for c in table[rows[note]])
        side, front, upper = layout.faces[note]
        draw.polygon(side, fill=_shade(color, SIDE_SHADE))
        draw.polygon(front, fill=_shade(color, FRONT_SHADE))
        draw.polygon(upper, fill=color)
    return picture


def write_energy_frames(data: RecentNoteData, colormap: str, directory: Path, width: int, height: int) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame of ``data`` as ``frame_000000.png`` and up. Everything is
    checked before anything is written."""
    colormap = check_colormap(colormap)
    _check_data(data)
    if isinstance(width, bool) or isinstance(height, bool) or not isinstance(width, numbers.Integral) or not isinstance(height, numbers.Integral) or width < 1 or height < 1:
        raise ValueError("The picture size must be two whole numbers of at least 1.")
    table = lookup_table(colormap)
    layout = _Layout(int(width), int(height))
    base = _background(layout)
    levels = np.asarray(data.levels, dtype=np.float64)
    directory.mkdir(parents=True, exist_ok=True)

    def write(index: int) -> None:
        _frame(levels[index], base, layout, table).save(directory / f"frame_{index:06d}.png", compress_level=1)

    with ThreadPoolExecutor(max_workers=SAVE_WORKERS) as pool:
        for future in [pool.submit(write, i) for i in range(data.frame_count)]:
            future.result()  # raises the first error of a worker, if there was one
