"""The ``sandbox`` kind of picture: a place to try out graphs and play with the numbers, tied to no other feature.

The job hands this type everything the other types measure: the note values of every frame (the AVERAGE step), the
recent-note data of Energy graphs (``recent_notes.recent_note_data()``), the local peaks (``local_peaks.measure_local_peaks()``)
with the beat made from them (``LocalPeaks.frame_positions()``), and the angles of the six Rhythm Circles
(``rhythm_circles.rhythm_angles()``). There is no drawing yet: every frame is the plain background until ``draw_frame()``
is filled in. Nothing else in the application reads this module, so it can be changed freely; its settings are the
colormap and the background (the Decay half-life, the Key half-life and the Minimum distance the job uses to make the data
are sent with every request but are not shown on the page for this type).

Order of operations:
    1. Check the inputs - ``write_frames_sandbox()`` - ``NoteStrengths`` ``(frames, 88)`` and a ``SandboxData`` with one row
       for each frame (``RecentNoteData``, ``BeatPositions`` ``(frames,)``, ``CircleAngles`` ``(frames, 6)``) and the
       ``LocalPeaks`` of the file.
    2. The colormap as a table and the background color, once - ``ColorTable`` ``(256, 3)``.
    3. For each frame, in order (one at a time, so pyplot or any other drawing can be used), draw the picture -
       ``draw_frame()`` - ``Pictures`` ``(height, width, 3)``, and save it as ``frame_<index>.png``.
"""

import numbers
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .array_types import ArrayLike, BeatPositions, ColorTable, NoteStrengths, Pictures
from .background import BackgroundColor, background_or
from .colormaps import check_colormap, lookup_table
from .local_peaks import LocalPeaks
from .recent_notes import RecentNoteData
from .rhythm_circles import RhythmData

OWN_BACKGROUND = (0, 0, 0)  # the background when the default is chosen
hspaces: np.ndarray = np.int32(np.linspace(0, 83, 600))

@dataclass(frozen=True)
class SandboxData:
    """Everything the job measures for the sandbox, one row per frame where it is per frame.

    Attributes:
        ``energy``: ``RecentNoteData`` - the recent value of each note, its color level, the peak reference and the two key
            areas of every frame (``recent_notes.recent_note_data()``, with the Decay half-life and the Key half-life).
        ``peaks``: ``LocalPeaks`` - the local peaks of the overall energy of the whole file (``local_peaks.measure_local_peaks()``,
            with the Minimum distance); it can be asked for the energy and the rate at any sample.
        ``beat``: ``BeatPositions`` ``(frames,)`` - the place of the middle of each frame in the local energy peak, 0 (bottom)
            to 1 (top) (``peaks.frame_positions()``).
        ``rhythm``: ``RhythmData`` - the angles of the six Rhythm Circles at the middle of each frame, in turns, clockwise,
            not wrapped (``rhythm_circles.rhythm_angles()``): tempo, its rate, bar, its rate, peak, its rate.
        ``frame_rate``: frames a second; frame ``f`` covers ``f / frame_rate`` to ``(f + 1) / frame_rate`` seconds.
    """

    energy: RecentNoteData
    peaks: LocalPeaks
    beat: BeatPositions
    rhythm: RhythmData
    frame_rate: float

    @property
    def frame_count(self) -> int:
        """The number of frames: the length of ``beat``."""
        return int(np.asarray(self.beat).shape[0])


def draw_frame(
    frame: int, values: NoteStrengths, data: SandboxData, colors: ColorTable, background: tuple[int, int, int], width: int, height: int
) -> Pictures:
    """The picture of frame ``frame``. Not implemented: it is the plain background, a place to try things out.

    The numbers of the frame are ``values[frame]`` (the 88 note strengths), ``data.energy.values[frame]`` and
    ``data.energy.levels[frame]`` (84 each), ``data.beat[frame]``, ``data.rhythm.angles[frame]`` (6) and the time of its middle,
    ``(frame + 0.5) / data.frame_rate`` seconds; ``values.max()`` is the loudest note of the file.

    Arrays:
        ``values``: ``NoteStrengths`` ``(frames, 88)`` - the strength of each note in each frame.
        ``colors``: ``ColorTable`` ``(256, 3)`` - the colormap, 0 to 255.

    Returns:
        ``Pictures`` ``(height, width, 3)`` - the picture of the frame, 0 to 255.
    """
    picture: Pictures = np.empty((height, width, 3), dtype=np.uint8)
    binix = data.energy.levels[frame]*values[frame, :84]
    cols = colors[np.uint8(np.interp(hspaces, np.arange(len(binix)), binix))]
    for row in range(height):
      picture[row] = cols
    return picture


def write_frames_sandbox(
    values: ArrayLike, data: SandboxData, colormap: str, directory: Path, width: int, height: int, background: BackgroundColor = None
) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame as ``frame_000000.png`` and up, each drawn by ``draw_frame()``.
    Everything is checked before anything is written.

    ``background`` (feature 050) is the picked color as (red, green, blue) from 0 to 255, or ``None`` (the default) for black.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 88)`` - the strength of each note in each frame (``NoteStrengths``).
    """
    colormap = check_colormap(colormap)
    strengths = np.asarray(values, dtype=np.float64)
    if strengths.ndim != 2 or not np.isfinite(strengths).all():
        raise ValueError("The note values must be a (frames, notes) array of finite numbers.")
    if data.frame_count != strengths.shape[0] or data.energy.frame_count != strengths.shape[0] or data.rhythm.frame_count != strengths.shape[0]:
        raise ValueError(f"The sandbox data must have one row for each of the {strengths.shape[0]} frames.")
    for size in (width, height):
        if isinstance(size, (bool, np.bool_)) or not isinstance(size, numbers.Integral) or size < 1:
            raise ValueError("The picture size must be two whole numbers of at least 1.")
    width, height = int(width), int(height)
    colors = lookup_table(colormap)
    own = background_or(background, OWN_BACKGROUND)
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(strengths.shape[0]):
        picture = draw_frame(frame, strengths, data, colors, own, width, height)
        Image.fromarray(picture, "RGB").save(directory / f"frame_{frame:06d}.png", compress_level=1)
