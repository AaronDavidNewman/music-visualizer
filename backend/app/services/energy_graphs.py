"""The ``energy-graphs`` kind of picture (feature 048, replacing the running totals of feature 034): the recent notes as a
keyboard of 84 bars seen in three dimensions, whose colors change from frame to frame, and (feature 049) under it the suspected
key area, two ways, as two sets of 12 bars.

The picture is 600 x 400 pixels on a dark grey background (:data:`BACKGROUND`): 84 boxes, one for each note, in **two rows of
42** - the lower notes (A1 to D5) in the front row and the higher notes (D#5 to G#8) in the back row, each from low to high,
left to right. The boxes never move or change size: they are like piano keys, all of the same width and depth, the white-key
notes of one height and the black-key notes (C#, D#, F#, G#, A#) a little shorter (:data:`BLACK_KEY_HEIGHT`, 75 %). They are
drawn in an oblique projection: each box shows its front, its top and its right side, and the back row is raised and set back
so that the top of every box can be seen.

Only the **colors** change: the top of a box has the color of the colormap at the place of its note (``recent_notes``: how
strongly and how often the note started lately, relative to the peak of its section of the piece, 0 for the first color and 1
for the last); its front is a little darker (:data:`FRONT_SHADE`) and its side darker still (:data:`SIDE_SHADE`). Every face
has a white edge (:data:`EDGE`), so the boxes between two lit ones can be counted. The octave labels name every C.

**The strip** (feature 049, revision 3) at the bottom, centred, drawn the same way: two sets of **12 key boxes**, each box for
a name from C to B (the black-key names 75 % as high) and labelled with it, colored at its votes divided by the largest of its
set (``key_area.key_levels``). Under the heading "Key: signature" the votes of the key signatures (C for C major and A minor),
under "Key: energy" the energy of the pitch names (``key_area``). The quality boxes of revision 2 are deferred. The keyboard is
smaller than in feature 048 to make room; its colors are the same.

This module also keeps :func:`quasi_db`, the quasi-decibel value of feature 034 that ``recent_notes`` adds at each start.

The numbers of all frames are worked out first (``recent_notes.recent_note_data``); drawing is then independent for every
frame: the background (title and octave labels) is drawn once and copied, and the boxes are polygons, back row first, each
row from left to right, so nearer boxes cover farther ones. This module knows nothing about the audio, the job or the page.

Order of operations:
    1. (Before drawing, for ``recent_notes``) turn the strengths into quasi-decibels - ``quasi_db()`` - ``QuasiDecibels``
       ``(windows, 84)``: ``20 log10(amplitude) / (20 log10(loudest amplitude of the file))``, from 0 to 1.
    2. (Drawing, ``write_energy_frames()``) check the data - ``_check_data()`` - the ``ColorLevels`` ``(frames, 84)`` of a
       ``RecentNoteData`` and the two ``KeyLevels`` ``(frames, 12)`` of its key data - and the picture size.
    3. Make the layout and the part of the picture that never changes, once - ``_Layout``, ``_background()`` - the boxes'
       corners, the title, the octave labels, the headings of the two sets and the names under the strip's boxes.
    4. Draw each frame on its own (a few threads) - ``_frame()`` - for each of the 84 + 2 x 12 boxes its side, front and top in
       the colors of its level (``ColorTable`` ``(256, 3)``): a ``Pictures`` ``(height, width, 3)`` picture saved as
       ``frame_<index>.png``.
"""

from __future__ import annotations

import numbers
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .array_types import ArrayLike, ColorLevels, ColorTable, KeyLevels, NoteStrengths, QuasiDecibels
from .background import BackgroundColor, background_or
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
EDGE = (255, 255, 255)  # the edges of every face of every box, so the boxes can be counted (the user's choice: white)
C_COLUMN = 3  # the first C of the 84 notes (C2): column 0 is A1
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
WHITE_HEIGHT = 80.0  # the height of the front of a white-key box (120 before feature 049 made room for the strip)
FRONT_BASE = 280.0  # the bottom of the front row (360 before feature 049)
BACK_SHIFT_X = 10.0  # the back row is this far to the right of the front row ...
BACK_SHIFT_Y = 80.0  # ... and this far up, so the tops of its boxes are above the tops of the front row (110 before feature 049)
LABEL_GAP = 4.0  # between a row and its labels

# The strip of feature 049 (revision 3): the two key areas, centred under the keyboard.
KEYS = 12  # the key boxes of a set, C to B
KEY_SETS = 2  # the signature set (left) and the energy set (right)
KEY_NAMES = ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")  # the names of the key signatures (the user's choice: flats but F#)
BLACK_PITCHES = frozenset({1, 3, 6, 8, 10})  # C#, D#, F#, G#, A# counted from C
STRIP_BASE = 376.0  # the bottom of the strip's boxes
KEY_WIDTH = 18.0  # (22 in revision 2, with one set)
KEY_GAP = 2.0
STRIP_HEIGHT = 50.0  # the height of a white-key key box
SET_GAP = 30.0  # between the last box of the signature set and the first of the energy set
KEY_HEADINGS = ("Key: signature", "Key: energy")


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


def _check_levels(levels: ArrayLike, columns: int, frames: int | None, what: str) -> None:
    """Refuse ``levels`` that are not a ``(frames, columns)`` array of finite numbers from 0 to 1 (any number of frames when
    ``frames`` is ``None``).

    Arrays:
        ``levels``: ``ArrayLike`` ``(frames, columns)`` - places in the colormap (``ColorLevels`` or ``KeyLevels``).
    """
    array = np.asarray(levels)
    if array.ndim != 2 or array.shape[1] != columns or array.dtype.kind not in "iuf" or (frames is not None and array.shape[0] != frames):
        raise ValueError(f"The {what} must be a (frames, {columns}) array of numbers, one row for each frame.")
    if array.size and (not np.isfinite(array.astype(np.float64)).all() or array.min() < 0 or array.max() > 1):
        raise ValueError(f"The {what} must be finite numbers from 0 to 1.")


def _check_data(data: RecentNoteData) -> None:
    """Refuse data whose ``levels`` are not a ``ColorLevels`` ``(frames, 84)`` array of numbers from 0 to 1, or whose key data
    has not the same frames with two ``KeyLevels`` ``(frames, 12)`` from 0 to 1."""
    _check_levels(data.levels, NOTES, None, "color levels")
    frames = np.asarray(data.levels).shape[0]
    _check_levels(data.key.signature_levels, KEYS, frames, "signature levels")
    _check_levels(data.key.energy_levels, KEYS, frames, "energy levels")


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
        self.set_width = KEYS * KEY_WIDTH + (KEYS - 1) * KEY_GAP
        strip_width = KEY_SETS * self.set_width + (KEY_SETS - 1) * SET_GAP + DEPTH_X
        self.strip_left = (REFERENCE_WIDTH - strip_width) / 2  # the strip is centered too
        # the faces of each box, in reference units, then in pixels: (side, front, top) polygons
        self.faces: list[tuple[Polygon, Polygon, Polygon]] = [self._box(*self.corner(note), BAR_WIDTH) for note in range(NOTES)]
        self.key_faces: list[tuple[Polygon, Polygon, Polygon]] = [  # the signature set, then the energy set
            self._box(*self.key_corner(key, chosen), KEY_WIDTH) for chosen in range(KEY_SETS) for key in range(KEYS)
        ]

    def corner(self, note: int) -> tuple[float, float, float]:
        """The left edge, the bottom and the height of the front of the box of a note, in reference units."""
        row, place = divmod(note, ROW_NOTES)
        x = self.left + place * (BAR_WIDTH + BAR_GAP) + row * BACK_SHIFT_X
        base = FRONT_BASE - row * BACK_SHIFT_Y
        return x, base, WHITE_HEIGHT * (BLACK_KEY_HEIGHT if is_black_key(note) else 1.0)

    def key_corner(self, key: int, chosen: int = 0) -> tuple[float, float, float]:
        """The left edge, the bottom and the height of the front of the box of a key (0 = C ... 11 = B) of a set (0 = signature,
        1 = energy), in reference units."""
        x = self.strip_left + chosen * (self.set_width + SET_GAP) + key * (KEY_WIDTH + KEY_GAP)
        return x, STRIP_BASE, STRIP_HEIGHT * (BLACK_KEY_HEIGHT if key in BLACK_PITCHES else 1.0)

    def _box(self, x: float, base: float, tall: float, wide: float) -> tuple[Polygon, Polygon, Polygon]:
        """The side, front and top polygons, in pixels, of a box whose front has its left edge at ``x``, its bottom at ``base``,
        the height ``tall`` and the width ``wide`` (reference units)."""
        top = base - tall
        p = lambda u, v: (self.x(u), self.y(v))
        side = [p(x + wide, top), p(x + wide + DEPTH_X, top - DEPTH_Y), p(x + wide + DEPTH_X, base - DEPTH_Y), p(x + wide, base)]
        front = [p(x, top), p(x + wide, top), p(x + wide, base), p(x, base)]
        upper = [p(x, top), p(x + wide, top), p(x + wide + DEPTH_X, top - DEPTH_Y), p(x + DEPTH_X, top - DEPTH_Y)]
        return side, front, upper

    def key_top_center(self, key: int, chosen: int = 0) -> tuple[int, int]:
        """A pixel in the left part of the top of the box of a key of a set (0 = signature, 1 = energy)."""
        x, base, tall = self.key_corner(key, chosen)
        return self.x(x + KEY_WIDTH * 0.3 + DEPTH_X / 2), self.y(base - tall - DEPTH_Y / 2)

    def top_center(self, note: int) -> tuple[int, int]:
        """A pixel in the left part of the top of the box of a note, which no other box covers."""
        x, base, tall = self.corner(note)
        return self.x(x + BAR_WIDTH * 0.3 + DEPTH_X / 2), self.y(base - tall - DEPTH_Y / 2)

    def front_center(self, note: int) -> tuple[int, int]:
        """A pixel in the middle of the lower part of the front of the box of a note in the front row (``note`` below 42)."""
        x, base, tall = self.corner(note)
        return self.x(x + BAR_WIDTH * 0.4), self.y(base - tall * 0.3)


def _background(layout: _Layout, color: tuple[int, int, int] = BACKGROUND) -> Image.Image:
    """The part of the picture that never changes: the background color, the title and the octave labels (the name of
    every C, C2 to C8, under the front row and above the back row). ``color`` is the background: dark grey, or the one the
    user picked (feature 050); the title and the labels keep the ink color whatever it is."""
    picture = Image.new("RGB", (layout.width, layout.height), color)
    draw = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=layout.font_size)
    draw.text((layout.x(TITLE_X), layout.y(TITLE_Y)), TITLE, fill=INK, font=font, anchor="lt")
    for note in range(C_COLUMN, NOTES, 12):  # every C: C2 is column 3
        x, base, tall = layout.corner(note)
        middle = layout.x(x + BAR_WIDTH / 2)
        name = f"C{(note + 9) // 12 + 1}"
        if note < ROW_NOTES:
            draw.text((middle, layout.y(base + LABEL_GAP)), name, fill=INK, font=font, anchor="mt")
        else:
            draw.text((middle + layout.x(DEPTH_X) - layout.x(0), layout.y(base - tall - DEPTH_Y - LABEL_GAP)), name, fill=INK, font=font, anchor="mb")
    heading_y = layout.y(STRIP_BASE - STRIP_HEIGHT - DEPTH_Y - LABEL_GAP)  # above the tallest boxes of the strip
    for chosen in range(KEY_SETS):  # the strip: a name under each box, a heading over each set
        for key in range(KEYS):
            x, base, _ = layout.key_corner(key, chosen)
            draw.text((layout.x(x + KEY_WIDTH / 2), layout.y(base + LABEL_GAP)), KEY_NAMES[key], fill=INK, font=font, anchor="mt")
        draw.text((layout.x(layout.key_corner(0, chosen)[0]), heading_y), KEY_HEADINGS[chosen], fill=INK, font=font, anchor="lb")
    return picture


def _shade(color: tuple[int, int, int], share: float) -> tuple[int, int, int]:
    """The color darkened to ``share`` of its brightness (each channel rounded)."""
    return (int(round(color[0] * share)), int(round(color[1] * share)), int(round(color[2] * share)))


def _table_rows(levels: ArrayLike) -> ArrayLike:
    """The row of the color table of each level: a whole number from 0 to 255 for each entry.

    Arrays:
        ``levels``: ``ArrayLike`` ``(boxes,)`` - places in the colormap, 0 to 1 (a row of ``ColorLevels`` or ``KeyLevels``).

    Returns:
        ``ArrayLike`` ``(boxes,)`` - the rows of the ``ColorTable``, whole numbers.
    """
    return np.rint(np.asarray(levels, dtype=np.float64) * (COLORMAP_STEPS - 1)).astype(int)


def _frame(levels: ColorLevels, signature: KeyLevels, energy: KeyLevels, base: Image.Image, layout: _Layout, table: ColorTable) -> Image.Image:
    """One picture: the 84 keyboard boxes and the two sets of 12 key boxes in the colors of their levels over the background.

    Arrays:
        ``levels``: ``ColorLevels`` ``(84,)`` - the place of each note's box in the colormap in this frame, 0 to 1.
        ``signature``: ``KeyLevels`` ``(12,)`` - the place of each signature box (C to B) in this frame, 0 to 1.
        ``energy``: ``KeyLevels`` ``(12,)`` - the place of each energy box (C to B) in this frame, 0 to 1.
        ``table``: ``ColorTable`` ``(256, 3)`` - the colors of the colormap.
    """
    picture = base.copy()
    draw = ImageDraw.Draw(picture)

    edge = max(1, int(round(layout.scale)))  # one pixel at 600 x 400, thicker in a larger picture

    def box(faces: tuple[Polygon, Polygon, Polygon], row: int) -> None:
        color = tuple(int(c) for c in table[row])
        side, front, upper = faces
        draw.polygon(side, fill=_shade(color, SIDE_SHADE), outline=EDGE, width=edge)
        draw.polygon(front, fill=_shade(color, FRONT_SHADE), outline=EDGE, width=edge)
        draw.polygon(upper, fill=color, outline=EDGE, width=edge)

    rows = _table_rows(levels)
    order = list(range(ROW_NOTES, NOTES)) + list(range(ROW_NOTES))  # the back row first, then the front row; each row left to right
    for note in order:
        box(layout.faces[note], int(rows[note]))
    strip_rows = list(_table_rows(signature)) + list(_table_rows(energy))
    for faces, row in zip(layout.key_faces, strip_rows):  # the strip, left to right: nothing stands in front of it
        box(faces, int(row))
    return picture


def write_energy_frames(data: RecentNoteData, colormap: str, directory: Path, width: int, height: int, background: BackgroundColor = None) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame of ``data`` as ``frame_000000.png`` and up. Everything is
    checked before anything is written.

    ``background`` (feature 050) is the picked background color as (red, green, blue) from 0 to 255, or ``None`` (the
    default) for the type's own background (dark grey, ``BACKGROUND``); it replaces that one color and nothing else.
    The ink of the title and labels and the white edges of the boxes do not change.
    """
    colormap = check_colormap(colormap)
    _check_data(data)
    if isinstance(width, bool) or isinstance(height, bool) or not isinstance(width, numbers.Integral) or not isinstance(height, numbers.Integral) or width < 1 or height < 1:
        raise ValueError("The picture size must be two whole numbers of at least 1.")
    table = lookup_table(colormap)
    layout = _Layout(int(width), int(height))
    base = _background(layout, background_or(background, BACKGROUND))
    levels = np.asarray(data.levels, dtype=np.float64)
    signature = np.asarray(data.key.signature_levels, dtype=np.float64)
    energy = np.asarray(data.key.energy_levels, dtype=np.float64)
    directory.mkdir(parents=True, exist_ok=True)

    def write(index: int) -> None:
        _frame(levels[index], signature[index], energy[index], base, layout, table).save(directory / f"frame_{index:06d}.png", compress_level=1)

    with ThreadPoolExecutor(max_workers=SAVE_WORKERS) as pool:
        for future in [pool.submit(write, i) for i in range(data.frame_count)]:
            future.result()  # raises the first error of a worker, if there was one
