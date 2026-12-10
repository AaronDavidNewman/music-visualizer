"""The ``polycurve`` kind of picture: Polychord's figure drawn as one smooth curve through the corners of its links instead
of straight links.

**The figure.** Everything about where the figure goes is Polychord's (``polychord``): the loudest notes of a frame,
loudest first, each a link of ``polychord.link_length()`` that turns 22.5 degrees for every step of a fifth from the link
before it; the copies turned 30 degrees, as many as the beat says; the rotation; one color from the current tempo; the
squeeze to 2/3 of the width and 1/2 of the height; the width falling from the center outward; the glow and the trail. The
corners where two links meet (and the center and the far end) are the **knots** the curve goes through.

**The curve.** Each link becomes a cubic Bezier curve from its first knot to its second. At every knot the curve runs
along the **average of the old and the new angle** (the direction of the link that arrives and of the link that leaves;
at the center only the first link's, at the far end only the last link's), so it passes the knot without a corner. The
two control points of a knot lie on the line through the knot at that average angle, one behind it (for the curve that
arrives) and one ahead of it (for the curve that leaves): they are on a line perpendicular to the line that halves the
corner. The **distance between the two control points** of a knot is ``CONTROL_FACTOR`` times the width of the figure at
the knot (``polychord.figure_width()``), so the curve is round near the thick center and tighter where the figure thins
(``knot_handles``). Each curve is cut into ``PIECES_PER_CURVE`` short pieces whose widths step down along the figure, as
Polychord's links are (``curve_segments``).

This module knows nothing about the audio, the job or the page: it is Polychord with another shape for the links, and it
takes Polychord's settings (``polychord.PolychordSettings``) and data (``polychord.PolychordData``).

Order of operations:
    1. Check the inputs and the four settings - ``write_polycurve_frames()``, which hands everything to
       ``polychord.write_polychord_frames()`` with ``curve_segments()`` for the shape: ``NoteStrengths`` ``(frames, 88)``,
       ``BeatPositions`` ``(frames,)`` or ``None``, ``FrameTempos`` ``(frames,)``.
    2. The letters, the turns, the copies, the starting angles and the colors of every frame, as Polychord's steps 2 to 6
       (``polychord.loudest_letters()``, ``link_turns()``, ``copy_counts()``, ``start_angles()``, ``tempo_colors()``).
    3. For each frame, the knots and the control points of every copy - ``knot_handles()`` - ``KnotAngles``
       ``(copies, links + 1)`` (the average angle at each knot) and ``HandleLengths`` ``(links + 1,)`` (half the distance
       between the two control points of each knot) - then the pieces of the curves - ``curve_segments()`` -
       ``LinkSegments`` ``(segments, 2, 2)`` and ``LinkWidths`` ``(segments,)``.
    4. Draw each frame as Polychord does - ``polychord._frame()`` (one ``LineCollection``, or a ``LineLayer`` for the glow
       and the trail) - ``Pictures`` ``(height, width, 3)``, saved as ``frame_<index>.png``.
"""

import math
import numbers
from pathlib import Path

import numpy as np

from .array_types import ArrayLike, HandleLengths, KnotAngles, LinkSegments, LinkTurns, LinkWidths
from .background import BackgroundColor
from .glow_trails import NO_GLOW_TRAILS, GlowTrails
from .polychord import (
    COPY_TURN,
    MAX_COPIES,
    MIN_COPIES,
    X_SCALE,
    Y_SCALE,
    PolychordSettings,
    _check_size,
    _whole_number,
    check_polychord_notes,
    figure_width,
    link_length,
    write_polychord_frames,
)

PIECES_PER_CURVE = 12  # a curve is cut into this many pieces, each with its own width (more than a straight link needs)
CONTROL_FACTOR = 10.0  # the two control points of a knot are this many times the figure's width there apart


def knot_handles(turns: LinkTurns, start_angle: float, copies: int, height: int, links: int) -> tuple[KnotAngles, HandleLengths]:
    """The direction of the curve at every knot of every copy, and how far each knot's control points are from it.

    Link ``i`` points at ``start_angle + 30 k + the sum of the turns up to i`` (Polychord's angle; ``k`` is the copy).
    Knot 0 is the center, knot ``i`` the end of link ``i - 1``. The angle at knot 0 is link 0's, at knot ``links`` the last
    link's, and between them the average of the link that arrives and the link that leaves (the old angle plus half the
    turn). The handle of knot ``i`` is half of ``CONTROL_FACTOR`` times ``polychord.figure_width(i / links)``.

    Arrays:
        ``turns``: ``LinkTurns`` ``(links,)`` - the turn in degrees of each sounding link of the frame from the one before.

    Returns:
        A tuple of ``KnotAngles`` ``(copies, links + 1)`` (degrees clockwise from straight up, not wrapped) and
        ``HandleLengths`` ``(links + 1,)`` (pixels, before the squeeze).
    """
    angles = start_angle + np.cumsum(np.asarray(turns, dtype=np.float64))[None, :] + COPY_TURN * np.arange(copies)[:, None]
    knots = np.concatenate([angles[:, :1], (angles[:, :-1] + angles[:, 1:]) / 2, angles[:, -1:]], axis=1)
    handles = np.array([CONTROL_FACTOR * figure_width(i / links, height) / 2 for i in range(links + 1)])
    return knots, handles


def curve_segments(
    turns_row: ArrayLike, letters_row: ArrayLike, start_angle: float, copies: int, width: int, height: int, notes: int
) -> tuple[LinkSegments, LinkWidths]:
    """The pieces of line of every copy of the curved figure of one frame, and their widths; it takes the same arguments
    and gives the same kind of result as ``polychord.figure_segments()``, so Polychord's drawing can use it.

    The knots are Polychord's corners (``n`` sounding links make ``n + 1`` knots, the first at the center). Link ``i``
    is the cubic Bezier curve from knot ``i`` through the control points ``knot i + h_i d_i`` and
    ``knot i+1 - h_(i+1) d_(i+1)`` to knot ``i + 1``, where ``d`` is the direction at the knot and ``h`` its handle
    (``knot_handles()``). The curve is worked out before the squeeze and then squeezed to ``X_SCALE`` of its width and
    ``Y_SCALE`` of its height around the center (a Bezier curve squeezed is the curve of its squeezed points). Each curve
    is cut into ``PIECES_PER_CURVE`` pieces of equal steps of its parameter, each as wide as the figure is at the middle
    of the piece (``polychord.figure_width()``, along the ``n`` links). The pieces of copy 0 come first.

    Arrays:
        ``turns_row``: ``ArrayLike`` ``(notes,)`` - the turn in degrees of each link of the frame (``LinkTurns`` of one
            frame).
        ``letters_row``: ``ArrayLike`` ``(notes,)`` - the letter of each link of the frame (``LoudLetters`` of one
            frame), -1 for a missing link.

    Returns:
        A tuple of ``LinkSegments`` ``(segments, 2, 2)`` (the two end points, ``(x, y)`` in pixels from the top left, of
        each piece; ``segments`` is ``copies x n x 12``) and ``LinkWidths`` ``(segments,)`` (the width in pixels of each
        piece).
    """
    width, height = _check_size(width, height)
    notes = check_polychord_notes(notes)
    copies = _whole_number(copies, MIN_COPIES, MAX_COPIES, f"The number of copies must be a whole number from {MIN_COPIES} to {MAX_COPIES}.")
    if isinstance(start_angle, (bool, np.bool_)) or not isinstance(start_angle, numbers.Real) or not math.isfinite(start_angle):
        raise ValueError("The starting angle must be a finite number of degrees.")
    letters = np.asarray(letters_row)
    turns = np.asarray(turns_row, dtype=np.float64)
    if letters.shape != (notes,) or turns.shape != (notes,) or letters.dtype.kind not in "iu" or not np.isfinite(turns).all():
        raise ValueError(f"The turns and the letters must be {notes} numbers each (one for every link).")
    length = link_length(width, height, notes)
    missing = letters < 0
    links = int(np.argmax(missing)) if missing.any() else notes  # the letters are packed: the missing ones come last
    if links == 0:
        return np.zeros((0, 2, 2)), np.zeros(0)
    knot_angles, handles = knot_handles(turns[:links], float(start_angle), copies, height, links)
    link_angles = np.radians(start_angle + np.cumsum(turns[:links])[None, :] + COPY_TURN * np.arange(copies)[:, None])  # (copies, links)
    steps = length * np.stack([np.sin(link_angles), -np.cos(link_angles)], axis=-1)  # (copies, links, 2), unsqueezed
    knots = np.concatenate([np.zeros((copies, 1, 2)), np.cumsum(steps, axis=1)], axis=1)  # (copies, links + 1, 2)
    radians = np.radians(knot_angles)
    directions = np.stack([np.sin(radians), -np.cos(radians)], axis=-1) * handles[None, :, None]  # (copies, links + 1, 2)
    p0, p3 = knots[:, :-1], knots[:, 1:]
    p1, p2 = p0 + directions[:, :-1], p3 - directions[:, 1:]
    t = (np.arange(PIECES_PER_CURVE + 1) / PIECES_PER_CURVE)[None, None, :, None]
    points = (1 - t) ** 3 * p0[:, :, None] + 3 * (1 - t) ** 2 * t * p1[:, :, None] + 3 * (1 - t) * t**2 * p2[:, :, None] + t**3 * p3[:, :, None]
    points = np.array([width / 2, height / 2]) + points * np.array([X_SCALE, Y_SCALE])  # (copies, links, 13, 2)
    segments = np.stack([points[:, :, :-1], points[:, :, 1:]], axis=3).reshape(-1, 2, 2)
    middles = (np.arange(links)[:, None] + (np.arange(PIECES_PER_CURVE)[None, :] + 0.5) / PIECES_PER_CURVE) / links
    widths = np.array([figure_width(float(f), height) for f in middles.reshape(-1)])
    return segments, np.tile(widths, copies)


def write_polycurve_frames(
    values: ArrayLike,
    beat: ArrayLike | None,
    tempos: ArrayLike,
    settings: PolychordSettings,
    frame_rate: float,
    colormap: str,
    directory: Path,
    width: int,
    height: int,
    extra_notes: int = 0,
    background: BackgroundColor = None,
    glow_trails: GlowTrails = NO_GLOW_TRAILS,
) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame as ``frame_000000.png`` and up: Polychord's pictures
    (``polychord.write_polychord_frames()``, with all its checks, arguments and defaults) with every link drawn as a
    curve (``curve_segments()``).

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 84 or more)`` - the strength of each note in each frame
            (``NoteStrengths``).
        ``beat``: ``BeatPositions`` ``(frames,)`` or ``None`` - the place of each frame in the local energy peak, 0 to
            1; ``None`` gives every frame the minimum number of copies.
        ``tempos``: ``ArrayLike`` ``(frames,)`` - the current tempo of each frame in beats per minute
            (``FrameTempos``).
    """
    write_polychord_frames(
        values, beat, tempos, settings, frame_rate, colormap, directory, width, height, extra_notes, background, glow_trails, curve_segments
    )
