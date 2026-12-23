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
import matplotlib.colors as mcolors

import numpy as np
from PIL import Image

from .array_types import ArrayLike, BeatPositions, ColorTable, NoteStrengths, Pictures
from .background import BackgroundColor, background_or
from .colormaps import check_colormap, lookup_table
from .local_peaks import LocalPeaks
from .recent_notes import RecentNoteData
from .rhythm_circles import RhythmData

OWN_BACKGROUND = (0, 0, 0)  # the background when the default is chosen
SAMPLE_SIZE = 4096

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

class SandboxState:
  HISTORY_COUNT = 6
  def __init__(self, sample_rate: float, sample_size: float, 
    background: BackgroundColor, data: SandboxData, colors: ColorTable,
    width: int = 600, height: int = 400, speed_run = True):
    self.picture_buffer = []
    self.keynotes = np.zeros(2)
    self.tonenotes = np.zeros(2)
    self.history_index = 0
    self.sample_rate = sample_rate
    self.sample_size = sample_size
    self.frame_rate = data.frame_rate
    self.frame_count = data.frame_count
    self.background = background
    self.start_frequency = 64
    self.colors = colors
    # reverse colormap that gets darker
    if np.sum(colors[0]) > np.sum(colors[colors.shape[0] - 1]):
      self.colors = colors[::-1]
    self.speed_run = False
    self.initial_color = np.round(colors.shape[0] / SandboxState.HISTORY_COUNT)
    self.speed_checks = []
    self.speed_checks.append(0.25 * self.frame_count)
    self.speed_checks.append(0.5 * self.frame_count)
    # self.speed_checks.append(0.75 * self.frame_count)
    self.color_weight = 0.9
    self.reduce_value = 0.9
    self.height = height
    self.width = width
    self.xoffset = self.width // 2
    self.yoffset = self.height // 2
    self.max_color_index = self.colors.shape[0] - 1
    for i in range(SandboxState.HISTORY_COUNT):
      buf = np.empty((height, width), dtype=np.float32)
      buf[:] = 0
      self.picture_buffer.append(buf)
        
  def get_render_buffer(self):
    rv = np.full((self.height, self.width, 3), self.background, dtype=np.uint8)
    buf = self.picture_buffer[self.history_index]
    pp = np.argwhere(buf >= 1)
    for cix in range(pp.shape[0]):
      z = pp[cix]
      rv[z[0], z[1]] = self.colors[np.uint8(buf[z[0], z[1]])]
          
    return rv
  def bufferReduce(self):
    for i in range(SandboxState.HISTORY_COUNT - 1):
      hindex = (self.history_index + i + 1) % SandboxState.HISTORY_COUNT
      self.picture_buffer[hindex] *= self.reduce_value
    
  
  def speed_run_skip(self, frame: int):
    if not self.speed_run or self.frame_count < 400:
      return False
    for i in range(len(self.speed_checks)):
      if abs(self.speed_checks[i] - frame) < 50:
        return False
    return True  
  def advance_history(self):
    self.history_index = (self.history_index + 1) % SandboxState.HISTORY_COUNT
  
  def drift_towards_uppers(self, index, frequency, drift):
    if self.keynotes[index] == 0:
      self.keynotes[index] = frequency      
    elif frequency > self.keynotes[index] + drift:
      self.keynotes[index] += drift
    elif frequency < self.keynotes[index] - drift:
      self.keynotes[index] -= drift
    elif frequency != self.keynotes[index] and drift > 1:
      self.drift_towards_uppers(index, frequency, drift - 1)
  def drift_towards_lowers(self, index, frequency, drift):
    if self.tonenotes[index] == 0:
      self.tonenotes[index] = frequency
    elif frequency > self.tonenotes[index] + drift:
      self.tonenotes[index] += drift
    elif frequency < self.tonenotes[index] - drift:
      self.tonenotes[index] -= drift
    elif frequency != self.tonenotes[index] and drift > 1:
      self.drift_towards_lowers(index, frequency, drift - 1)

  def range_check(self, y, x, iy, ix):
    if y + iy >= self.height or y < 0 or x + ix >= self.width or x < 0:
      return False
    return True
  def write_color(self, y, x, color, size):
    buf = self.picture_buffer[self.history_index]
    points = np.unique(np.stack((y, x)).T, axis=0)

    for ix in range(points.shape[0]):
      point = points[ix]
      for bii in range(SandboxState.HISTORY_COUNT - 1):
        bix = (self.history_index + 1 + bii) % SandboxState.HISTORY_COUNT
        curcolor = color + self.color_weight * self.picture_buffer[bix][point[0], point[1]]
      px = min(point[1], self.width - 1)
      py = min(point[0], self.height - 1)
      buf[py, px] = min(self.max_color_index, curcolor)
      for sx in range((size // 2) + 1):
        for sy in range((size // 2) + 1):
          px = min(point[1] + sx, self.width - 1)
          py = min(point[0] + sy, self.height - 1)
          buf[py, px] = min(self.max_color_index, curcolor)

  def frame_to_time(self, frame, frame_rate):
    return frame / frame_rate
  def upperAngle(self, index):
    return self.keynotes[index] / (2 * np.pi)
  def lowerAngle(self, index):
    return self.tonenotes[index] / (2 * np.pi)
  def compute(self, amp: np.float32, frame: int, frame_rate: int):
    # we don't have a frequency yet
    if self.keynotes[0] == 0:
      return
    index = self.history_index
    buf = self.picture_buffer[index]
    ampcoff = self.height / 10
    beatampx = beatampy = ampcoff*2 + ampcoff * amp
    tim = np.linspace(self.frame_to_time(frame, frame_rate), 
      self.frame_to_time(frame + SandboxState.HISTORY_COUNT, frame_rate), self.width)
    func1 = np.sin(self.upperAngle(0) * tim)
    func2 = np.sin(self.lowerAngle(0) * tim)
    func3 = np.sin(self.upperAngle(1) * tim)
    func4 = np.sin(self.lowerAngle(1) * tim)
    margin = SandboxState.HISTORY_COUNT
    for z in range(SandboxState.HISTORY_COUNT):
      penpoints = []
      xs = np.minimum(np.round(self.xoffset + np.int32(beatampx * func1 + 
            0.5*beatampx * func2)), self.width - margin)
      ys = np.minimum(np.round(self.yoffset + np.int32(beatampy * func3 + 
        0.5*beatampy * func4)), self.height - margin)
      size = SandboxState.HISTORY_COUNT - z
      points = np.unique(np.stack((xs, ys)).T, axis=0)
      ogpoints = np.copy(points)
      for xx in range(size // 2 + 1)      :
        for yy in range(size // 2 + 1):
          points = np.concatenate((points, np.array((ogpoints[:, 0] + yy, ogpoints[:, 1] + xx)).T))
      points = np.unique(points, axis = 0)
      hvals = np.zeros(points.shape[0])
      for h in range(SandboxState.HISTORY_COUNT - 1):
        hix = (self.history_index + h + 1) % SandboxState.HISTORY_COUNT
        hbuf = self.picture_buffer[hix]
        hvals = hvals + \
          hbuf[points[:, 1], points[:, 0]]

      buf[points[:, 1], points[:, 0]] = \
        np.minimum(buf[points[:, 1], points[:, 0]] + hvals  + self.initial_color, self.max_color_index)

      beatampx *= 0.9
      beatampy *= 0.9    
      #self.write_color(ys, xs, 
      #  self.initial_color, size)
    return buf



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
    if state.speed_run_skip(frame):
      picture: Pictures = np.empty((height, width, 3), dtype=np.uint8)
      picture[:] = state.background
      return picture
    amp = data.peaks.position_at_time((frame + 0.5) / data.frame_rate)
    state.compute(amp, frame, data.frame_rate)
    state.bufferReduce()
    # state.add_buffers()

    def drift_from_frame_energy(data: SandboxData, frame: int, key: int):
      return np.round(data.energy.key.energy_votes[frame,key] / 2) + 1
    def drift_from_frame_key(data: SandboxData, frame: int, key: int):
      return np.round(data.energy.key.signature_votes[frame,key] / 2) + 1
    # cols = colors[np.uint8(np.interp(hspaces, np.arange(len(binix)), binix))]
    rv = state.get_render_buffer()
    state.advance_history()
    args = np.argsort(data.energy.key.energy_levels[frame])[::-1]
    args2 = np.argsort(data.energy.key.signature_levels[frame])[::-1]
    f1 = state.start_frequency * np.power(np.power(2, 1/12), args[0])
    f2 = state.start_frequency * np.power(np.power(2, 1/12), args[1])

    l1 = state.start_frequency * np.power(np.power(2, 1/12), args2[0])
    l2 = state.start_frequency * np.power(np.power(2, 1/12), args2[1])
    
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
    colors = lookup_table(colormap)
    state = SandboxState(44100, 4096, own, data, colors)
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
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(strengths.shape[0]):
        picture = draw_frame(frame, strengths, data, state, colors, own, width, height)
        Image.fromarray(picture, "RGB").save(directory / f"frame_{frame:06d}.png", compress_level=1)
