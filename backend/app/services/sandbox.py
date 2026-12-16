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
import random

import numpy as np
from PIL import Image

from .array_types import ArrayLike, BeatPositions, ColorTable, NoteStrengths, Pictures
from .background import BackgroundColor, background_or
from .colormaps import check_colormap, lookup_table
from .local_peaks import LocalPeaks
from .recent_notes import RecentNoteData
from .rhythm_circles import RhythmData

OWN_BACKGROUND = (0, 0, 0)  # the background when the default is chosen
NOTE_HISTORY = 5
NOTE_COUNT = 2
SAMPLE_SIZE = 4096
hspaces: np.ndarray = np.int32(np.linspace(0, 83, 600))
normstep = np.linspace(0, 1, 600)
previousNotes: np.ndarray = np.zeros((NOTE_HISTORY, 600))
previousArgs: np.ndarray = np.zeros((NOTE_HISTORY, 600))

class SandboxState:
  HISTORY_COUNT = 5
  def __init__(self, sample_rate: float, sample_size: float, background: BackgroundColor):
    self.picture_buffer = []
    self.freqUpper = [440, 660]
    self.freqLower = [256, 440]
    self.history_index = 0
    self.sample_rate = sample_rate
    self.sample_size = sample_size
    self.drift_rate = 2
    height = 400
    width = 600
    self.sample_time = self.sample_size / self.sample_rate
    for i in range(SandboxState.HISTORY_COUNT):
      buf = np.empty((height, width, 3), dtype=np.uint8)
      buf[:] = background
      self.picture_buffer.append(buf)
    
  def buffer(self):
    if self.history_index >= len(self.picture_buffer) or self.history_index < 0:
      print('error in thing')
    return self.picture_buffer[self.history_index].copy()
  def bufferReduce(self, hindex: int):
    self.picture_buffer[hindex] = 2 * (self.picture_buffer[hindex] // 3)

  def advance_history(self):
    self.history_index = (self.history_index + 1) % SandboxState.HISTORY_COUNT
  
  def drift_frequency(self):
    for i in range(len(self.freqUpper)):
      self.freqUpper[i] += random.randrange(-1, 1, 1)
    for i in range(len(self.freqLower)):
      self.freqLower[i] += random.randrange(-1, 1, 1)
  def drift_towards_uppers(self, index, frequency, drift):
    if frequency > self.freqUpper[index] + drift:
      self.freqUpper[index] += drift
    elif frequency < self.freqUpper[index] - drift:
      self.freqUpper[index] -= drift
    elif frequency != self.freqUpper[index] and drift > 1:
      self.drift_towards_uppers(index, frequency, 1)
  def drift_towards_lowers(self, index, frequency, drift):
    if frequency > self.freqLower[index] + drift:
      self.freqLower[index] += drift
    elif frequency < self.freqLower[index] - drift:
      self.freqLower[index] -= drift
    elif frequency != self.freqLower[index] and drift > 1:
      self.drift_towards_lowers(index, frequency, 1)

  def add_colors(self, c1, c2):
    rv = [0,0,0]
    for i in range(3):
      rv[i] = np.uint8(min(255, np.uint32(c1[i]) + np.uint32(c2[i])))
    return tuple(rv)

    return tuple(min(255,(c1[i] + c2[i])) for i in range(3))
  def check(self, y, x, iy, ix):
    if y + iy >= 400 or y < 0 or x + ix >= 600 or x < 0:
      return False
    return True
  def write_color(self, y, x, color, buf, size):
    for ix in range(size):
      for iy in range(size):
        if self.check(y, x, iy, ix):
          buf[y + iy, x + ix] = color

  def frame_to_time(self, frame, frame_rate):
    return frame / frame_rate
  def add_buffers(self, y, x, size):
    for ix in range(size):
      for iy in range(size):
        if self.check(y, x, iy, ix):
          color = self.picture_buffer[self.history_index][y + iy,x + ix]
          for i in range(SandboxState.HISTORY_COUNT):
            if i != self.history_index:
                color = self.add_colors(self.picture_buffer[i][y + iy, x + ix],color)
          self.picture_buffer[self.history_index][y + iy,x + ix] = color
  def upperAngle(self, index):
    return self.freqUpper[index] / (2 * np.pi)
  def lowerAngle(self, index):
    return self.freqLower[index] / (2 * np.pi)
  def compute(self, amp: np.float32, frame: int, frame_rate: int, colors: ColorTable):
    index = self.history_index
    buf = self.picture_buffer[index]
    tim = np.linspace(self.frame_to_time(frame, frame_rate), 
      self.frame_to_time(frame + 5, frame_rate), 600)
    beatampx = 60 + 30 * amp
    beatampy = 60 + 30 * amp
    for t in tim:
      x = 300 + np.int32(beatampx * np.sin(self.upperAngle(0) * t) + 
        0.5*beatampx * np.sin(self.lowerAngle(0) * t))
      y = 200 + np.int32(beatampy * np.sin(self.upperAngle(1) * t) + 
        0.5*beatampy * np.sin(self.lowerAngle(1) * t))
      # x = 300 + np.int32(beatampx * np.sin(self.upperAngle(0) * t))
      # y = 200 + np.int32(beatampy * np.sin(self.upperAngle(1) * t))
      x = max(min(x, 599), 0)
      y = max(min(y, 399), 0)
      color = self.add_colors(buf[y,x], colors[128])
      self.write_color(y, x, color, buf, 3)
      self.add_buffers(y, x, 3)
    return buf

  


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
    frame: int, values: NoteStrengths, data: SandboxData, state: SandboxState, colors: ColorTable, 
      background: tuple[int, int, int], width: int, height: int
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
    maxArgs = np.argsort(binix)[::-1]
    if binix[maxArgs[0]] == 0:
      return state.buffer()
    binix = binix / binix[maxArgs[0]]
    cols = colors[np.uint8(np.interp(hspaces, np.arange(len(binix)), binix))]
    for hcount in range(SandboxState.HISTORY_COUNT):
      hidx = (state.history_index + hcount) % SandboxState.HISTORY_COUNT
      if hcount == 0:
        state.compute(data.peaks.position_at_time((frame + 0.5) / data.frame_rate), frame, data.frame_rate, colors)
      else:
        state.bufferReduce(hidx)

    def drift_from_frame_energy(data: SandboxData, frame: int, key: int):
      return np.round(data.energy.key.energy_votes[frame,key] / 2) + 1
    def drift_from_frame_key(data: SandboxData, frame: int, key: int):
      return np.round(data.energy.key.signature_votes[frame,key] / 2) + 1
    # cols = colors[np.uint8(np.interp(hspaces, np.arange(len(binix)), binix))]
    rv = state.buffer()
    state.advance_history()
    args = np.argsort(data.energy.key.energy_levels[frame])[::-1]
    args2 = np.argsort(data.energy.key.signature_levels[frame])[::-1]
    f1 = 256 * np.power(np.power(2, 1/12), args[0])
    f2 = 256 * np.power(np.power(2, 1/12), args[1])

    l1 = 256 * np.power(np.power(2, 1/12), args2[0])
    l2 = 256 * np.power(np.power(2, 1/12), args2[1])
    
    state.drift_towards_uppers(0, f1, 
       drift_from_frame_energy(data, frame, args[0]))
    state.drift_towards_uppers(1, f2,
      drift_from_frame_energy(data, frame, args[1]))
    state.drift_towards_lowers(0, l1,
      drift_from_frame_key(data, frame, args2[0]))
    state.drift_towards_lowers(1, l2,
      drift_from_frame_key(data, frame, args2[1]))
    # for row in range(height):    
    #  picture[row] = cols
    return rv


def write_frames_sandbox(
    values: ArrayLike, data: SandboxData, colormap: str, directory: Path, width: int, height: int, background: BackgroundColor = None
) -> None:
    """Save one PNG of ``width`` x ``height`` pixels per frame as ``frame_000000.png`` and up, each drawn by ``draw_frame()``.
    Everything is checked before anything is written.

    ``background`` (feature 050) is the picked color as (red, green, blue) from 0 to 255, or ``None`` (the default) for black.

    Arrays:
        ``values``: ``ArrayLike`` ``(frames, 88)`` - the strength of each note in each frame (``NoteStrengths``).
    """
    own = background_or(background, OWN_BACKGROUND)
    state = SandboxState(44100, 4096, own)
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
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(strengths.shape[0]):
        picture = draw_frame(frame, strengths, data, state, colors, own, width, height)
        Image.fromarray(picture, "RGB").save(directory / f"frame_{frame:06d}.png", compress_level=1)
