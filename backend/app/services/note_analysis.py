"""Reduce stereo audio to 88 musical-note values per analysis window.

For each window the left and right channels are transformed with a real FFT and
their magnitude spectra are averaged. Each of 88 notes (55 Hz, rising one
semitone at a time) then reads the Fourier transform of the window at **its own frequency** (a transform at
the 88 note frequencies, not the FFT bins: below about F#3 two semitones are closer than the 10.8 Hz between bins and
shared a bin, so D2 and D#2 read the same number and the B-weighting made the upper one win; and the old ``int`` bins
put C#4's bin halfway to C4, so every middle C lit C#4 as strongly), and is weighted by how
sensitive the ear is at its frequency: the **B-weighting** curve (IEC 651), about
-10.7 dB at A1 (55 Hz), -5 dB at A2, -1.7 dB at A3, -0.2 dB at C5, about 0 dB from A5 to A6 and
a little less above (-0.5 dB at A7) (``b_weighting()``, ``note_weights()``). Low sounds are heard as quieter than
high sounds of the same energy; B-weighting models music at moderate listening
levels and turns the bass down less than A-weighting (which models quiet sounds).
Every picture and measurement that reads the note strengths reads them weighted
(feature 048's revision; the beat and the trills read the waveform itself).

Order of operations:
    1. Read the file - ``read_wav()`` - two channels of ``RawSamples`` ``(samples,)`` (a mono file gives the same
       channel twice) and the file's sample rate.
    2. Choose the windows - ``window_count()``, ``window_starts()`` - ``WindowStarts`` ``(windows,)``: the nearest whole
       sample to ``k * step`` for each window ``k``. A job always passes the step of ``buffer_interval.buffer_step()``
       (60 ms, feature 043), so the windows (the frequency buffers) are the same whatever the frame rate; other callers
       may pass any step of 1 sample or more.
    3. Scale the samples - ``_to_float()`` - ``Samples`` ``(samples,)``: integer files are divided by their full scale,
       so the bit depth does not matter (done a chunk of windows at a time, so a long file never sits in memory as
       float64).
    4. Cut out each window, zero-padded to the window size - ``analyze_channels()`` - two arrays
       ``(windows in the chunk, window_size)``.
    5. Transform each window at the 88 note frequencies - ``NoteBinAnalyzer._note_values()`` - each channel times
       ``NoteBinAnalyzer.basis`` (``NoteBasis`` ``(window_size, 176)``) gives the real and imaginary parts at each note;
       the two channels' magnitudes are averaged.
    6. Weight the 88 notes - ``NoteBinAnalyzer._note_values()`` - times the note's B-weighting gain (``NoteWeights``
       ``(88,)``, from ``note_weights()``): ``NoteStrengths`` ``(windows, 88)``.
    7. Return everything (steps 2 to 7 are inside ``analyze_channels()``) - ``analyze_channels()`` - an
       ``AnalysisResult`` with the strengths, the window starts, the step and the sample rate (``analyze_wav()`` reads
       the file first, then does steps 2 to 7).
"""

import math
import numbers
import warnings
from dataclasses import dataclass
from os import PathLike
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .array_types import ArrayLike, NoteBasis, NoteFrequencies, NoteStrengths, NoteWeights, RawSamples, Samples, WindowPositions, WindowStarts, WindowTimes

NOTE_COUNT = 88
BASE_FREQUENCY = 55.0

# Upper bound on samples held as float64 per channel while transforming a file.
_CHUNK_SAMPLES = 1 << 22


class AudioAnalysisError(ValueError):
    """Invalid audio or analysis parameters."""


def note_frequencies() -> NoteFrequencies:
    """Frequencies in Hz of the 88 notes, starting at 55 Hz, one semitone apart.

    Returns:
        ``NoteFrequencies`` ``(88,)`` - the frequency in hertz of each note, from 55 Hz (index 0) upward by semitones.
    """
    return BASE_FREQUENCY * 2.0 ** (np.arange(NOTE_COUNT) / 12)


def b_weighting(frequencies: ArrayLike) -> NoteWeights:
    """The B-weighting of the given frequencies, in decibels: a float64 array of the same shape.

    The curve of IEC 651 (the ear's sensitivity at moderate levels), normalised to 0 dB at 1 kHz:
    ``R(f) = 12194^2 f^3 / ((f^2 + 20.6^2) sqrt(f^2 + 158.5^2) (f^2 + 12194^2))``, ``20 log10(R(f)) + 0.17``.

    Arrays:
        ``frequencies``: ``ArrayLike`` ``(n,)`` - frequencies in hertz, above 0.

    Returns:
        ``NoteWeights`` ``(n,)`` - the weighting of each frequency in decibels (negative below about 1 kHz).
    """
    f = np.asarray(frequencies, dtype=np.float64)
    if f.size and (not np.isfinite(f).all() or f.min() <= 0):
        raise ValueError("The frequencies must be finite numbers above 0.")
    f2 = f * f
    response = (12194.0**2 * f**3) / ((f2 + 20.6**2) * np.sqrt(f2 + 158.5**2) * (f2 + 12194.0**2))
    return 20.0 * np.log10(response) + 0.17


def note_weights() -> NoteWeights:
    """The factor each of the 88 note strengths is multiplied by: the B-weighting of its frequency as an amplitude ratio.

    Returns:
        ``NoteWeights`` ``(88,)`` - ``10 ** (b_weighting(f) / 20)`` for each note frequency: about 0.29 for A1 (55 Hz),
        0.56 for A2, 0.97 for C5, about 1.0 from A5 to A6 (most at about 1 kHz), 0.94 for A7 and 0.69 for the top note (8.4 kHz).
    """
    return 10.0 ** (b_weighting(note_frequencies()) / 20.0)


class NoteBinAnalyzer:
    """Turns one window of left/right audio into 88 note values.

    Attributes:
        ``frequencies``: ``NoteFrequencies`` ``(88,)`` - the frequency in hertz of each note.
        ``bin_indices``: ``Indices`` ``(88,)`` - the FFT bin nearest each note,
            ``floor((window_size / sample_rate) * frequency + 0.5)``; no longer read (the notes are read at their own
            frequencies with :attr:`basis`), kept for the check of the sample rate and for tests that place a tone on a bin.
        ``basis``: ``NoteBasis`` ``(window_size, 176)`` - the cosines and then the sines of each note's frequency at each
            sample of a window; a window times it gives the real and imaginary parts of its Fourier transform at the 88 notes.
        ``weights``: ``NoteWeights`` ``(88,)`` - the B-weighting factor each note's strength is multiplied by.
    """

    def __init__(self, sample_rate: float, window_size: int) -> None:
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, numbers.Real)
            or not math.isfinite(sample_rate)
            or sample_rate <= 0
        ):
            raise AudioAnalysisError(f"The sample rate must be a number greater than 0 (got {sample_rate!r}).")
        if isinstance(window_size, bool) or not isinstance(window_size, numbers.Integral) or window_size < 1:
            raise AudioAnalysisError(f"The window size must be a whole number of samples, at least 1 (got {window_size!r}).")

        self.sample_rate = sample_rate
        self.window_size = int(window_size)
        self.frequencies = note_frequencies()
        self.weights = note_weights()
        self.bin_indices = np.array(
            [math.floor((self.window_size / sample_rate) * f + 0.5) for f in self.frequencies], dtype=np.intp
        )
        phase = 2.0 * np.pi * np.outer(np.arange(self.window_size), self.frequencies) / sample_rate
        self.basis = np.hstack([np.cos(phase), np.sin(phase)])

        last_usable = self.window_size // 2
        too_high = np.flatnonzero(self.bin_indices > last_usable)
        if too_high.size:
            n = int(too_high[0])
            min_rate = math.ceil(2 * self.frequencies[-1])
            raise AudioAnalysisError(
                f"The sample rate {sample_rate} is too low for a window size of {self.window_size}: "
                f"note {n} ({self.frequencies[n]:.1f} Hz) falls beyond the spectrum. "
                f"Use a sample rate of at least {min_rate} Hz."
            )

    def analyze(self, left: ArrayLike, right: ArrayLike) -> NoteStrengths:
        """Return the 88 note values (lowest note first) for one window of audio.

        Arrays:
            ``left``: ``ArrayLike`` ``(n,)`` with ``n`` at most the window size - the samples of the left channel of one
                window (any numbers; they are used as they are).
            ``right``: ``ArrayLike`` ``(n,)`` - the same for the right channel, the same length as ``left``.

        Returns:
            ``NoteStrengths`` ``(88,)`` - the strength of each of the 88 notes in this one window (0 or more), lowest
            note first.
        """
        try:
            left = np.asarray(left, dtype=np.float64)
            right = np.asarray(right, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise AudioAnalysisError(f"Audio buffers must be numeric: {exc}") from exc
        if left.ndim != 1 or right.ndim != 1:
            raise AudioAnalysisError("Audio buffers must be 1-D (one channel each).")
        if left.shape != right.shape:
            raise AudioAnalysisError(
                f"The left and right buffers must have the same length ({left.size} vs {right.size})."
            )
        if left.size > self.window_size:
            raise AudioAnalysisError(
                f"The buffers ({left.size} samples) are longer than the window size ({self.window_size})."
            )
        return self._note_values(left, right)

    def _note_values(self, left: Samples, right: Samples) -> NoteStrengths:
        """Note values for buffers of shape (..., n), zero-padded to the window size on the last axis.

        Arrays:
            ``left``: ``Samples`` ``(..., n)`` - the scaled samples of the left channel; one row for each window when
                there are several, ``n`` at most the window size.
            ``right``: ``Samples`` ``(..., n)`` - the same for the right channel.

        Returns:
            ``NoteStrengths`` ``(..., 88)`` - for each window (each row of the buffers) the strength of each of the 88
            notes: the average of the two channels' magnitudes of the Fourier transform at each note's own frequency
            (:attr:`basis`), times the note's B-weighting factor.
        """
        basis: NoteBasis = self.basis[: left.shape[-1]]  # the missing samples of a short buffer are zeros: they add nothing
        notes = self.frequencies.shape[0]
        left_parts = left @ basis
        right_parts = right @ basis
        left_mag = np.hypot(left_parts[..., :notes], left_parts[..., notes:])
        right_mag = np.hypot(right_parts[..., :notes], right_parts[..., notes:])
        return ((left_mag + right_mag) / 2) * self.weights


@dataclass(frozen=True)
class AnalysisResult:
    """Note values for every window of a file, in time order.

    Attributes:
        ``frames``: ``NoteStrengths`` ``(windows, 88)`` - the strength of each of the 88 notes in each analysis window
            (0 or more); axis 0 is the window in time order, axis 1 the note (index 0 is 55 Hz, each next one a semitone
            higher). They are called ``frames`` for historical reasons: they are windows of the audio, and
            ``frame_rendering.average_frames`` turns them into the frames of the animation.
        ``starts``: ``WindowStarts`` ``(windows,)`` or ``None`` - the first sample of each window; ``None`` means
            consecutive windows of the window size.
    """

    sample_rate: float
    window_size: int
    frames: NoteStrengths  # shape (window_count, 88)
    sample_count: int = 0  # samples per channel in the analyzed audio
    starts: WindowStarts | None = None  # start sample of each window; default: consecutive windows
    step: float | None = None  # exact distance in samples between window starts, if known

    @property
    def window_count(self) -> int:
        """The number of analysis windows: the length of axis 0 of ``frames``."""
        return self.frames.shape[0]

    @property
    def window_starts(self) -> WindowStarts:
        """Start sample of each window (rounded to whole samples).

        Returns:
            ``WindowStarts`` ``(windows,)`` - the first sample of each window.
        """
        if self.starts is not None:
            return self.starts
        return np.arange(self.window_count) * self.window_size

    @property
    def window_positions(self) -> WindowPositions:
        """Exact start position of each window in samples (``k * step``), used to assign windows to frames.

        Returns:
            ``WindowPositions`` ``(windows,)`` - the exact start of each window in samples (not rounded).
        """
        if self.step is not None:
            return np.arange(self.window_count) * self.step
        return self.window_starts.astype(np.float64)

    def window_start_times(self) -> WindowTimes:
        """Start time in seconds of each window.

        Returns:
            ``WindowTimes`` ``(windows,)`` - the start of each window in seconds from the start of the file.
        """
        return self.window_starts / self.sample_rate


def window_count(sample_count: int, step: float) -> int:
    """Number of windows: how many ``rint(k * step)`` fall before ``sample_count``. No arrays are built."""
    if sample_count <= 0:
        return 0
    n = max(1, math.ceil((sample_count - 0.5) / step - 1e-9))
    while n > 1 and round((n - 1) * step) >= sample_count:
        n -= 1
    while round(n * step) < sample_count:
        n += 1
    return n


def window_starts(sample_count: int, step: float) -> WindowStarts:
    """Start sample of each window: the nearest whole sample to ``k * step``, counted from sample 0.

    Returns:
        ``WindowStarts`` ``(windows,)`` - the first sample of each window, from sample 0.
    """
    return np.rint(np.arange(window_count(sample_count, step)) * step).astype(np.int64)


def _to_float(samples: RawSamples) -> Samples:
    """Scale PCM samples to float64 in about [-1, 1] so bit depth does not matter.

    Arrays:
        ``samples``: ``RawSamples`` ``(samples,)`` - one channel as read from the file (unsigned 8 bit around 128,
            signed integers, or floating point).

    Returns:
        ``Samples`` ``(samples,)`` - the same samples as float64, the full range of the file scaled to about -1 to 1.
    """
    if samples.dtype == np.uint8:
        return (samples.astype(np.float64) - 128.0) / 128.0
    if np.issubdtype(samples.dtype, np.integer):
        return samples.astype(np.float64) / (float(np.iinfo(samples.dtype).max) + 1.0)
    return samples.astype(np.float64)


def read_wav(path: str | PathLike[str], display_name: str | None = None) -> tuple[int, RawSamples, RawSamples]:
    """Read a mono or stereo WAV file. Returns (file sample rate, left, right) as raw PCM arrays.

    ``display_name`` is the file name used in error messages (default: the name in ``path``).

    Returns:
        A tuple of the file's sample rate in hertz, then two ``RawSamples`` ``(samples,)``: the left and the right
        channel as read (a mono file gives the same channel twice).
    """
    name = display_name or Path(path).name
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", wavfile.WavFileWarning)
            file_rate, data = wavfile.read(str(path))
    except (OSError, ValueError, EOFError) as exc:
        raise AudioAnalysisError(f"Could not read {name!r} as a WAV file: {exc}") from exc

    if data.ndim == 1:
        return file_rate, data, data
    channels = data.shape[1]
    if channels == 1:
        return file_rate, data[:, 0], data[:, 0]
    if channels == 2:
        return file_rate, data[:, 0], data[:, 1]
    raise AudioAnalysisError(
        f"{name!r} has {channels} channels; only mono and stereo files are supported."
    )


def analyze_wav(path: str | PathLike[str], sample_rate: float, window_size: int) -> AnalysisResult:
    """Analyze a WAV file in consecutive, non-overlapping windows.

    The final partial window is zero-padded. ``sample_rate`` is the value used
    for the note mapping; a warning is issued if it differs from the file's own.
    """
    NoteBinAnalyzer(sample_rate, window_size)  # parameter errors first

    file_rate, left, right = read_wav(path)
    if file_rate != sample_rate:
        warnings.warn(
            f"The supplied sample rate ({sample_rate}) differs from the file's sample rate ({file_rate}); "
            "using the supplied value.",
            UserWarning,
            stacklevel=2,
        )
    return analyze_channels(left, right, sample_rate, window_size)


def analyze_channels(
    left: RawSamples, right: RawSamples, sample_rate: float, window_size: int, step: float | None = None
) -> AnalysisResult:
    """Analyze already-read PCM channels in windows ``step`` samples apart (see analyze_wav).

    ``step`` defaults to the window size: consecutive, non-overlapping windows. A smaller step
    overlaps the windows and a larger one leaves gaps between them. It must be at least 1 sample.

    Arrays:
        ``left``: ``RawSamples`` ``(samples,)`` - the left channel as read from the file.
        ``right``: ``RawSamples`` ``(samples,)`` - the right channel, the same length as ``left``.

    Returns:
        An ``AnalysisResult`` whose ``frames`` is ``NoteStrengths`` ``(windows, 88)``: the strength of each note in each
        window; ``windows`` is the number of windows that ``window_count()`` gives for ``samples`` and ``step``.
    """
    analyzer = NoteBinAnalyzer(sample_rate, window_size)
    window = analyzer.window_size
    step = float(window if step is None else step)
    if not math.isfinite(step) or step < 1:
        raise AudioAnalysisError(f"The step between windows must be at least 1 sample (got {step!r}).")

    total = left.shape[0]
    starts = window_starts(total, step)
    frames = np.empty((starts.size, NOTE_COUNT), dtype=np.float64)

    windows_per_chunk = max(1, _CHUNK_SAMPLES // max(window, math.ceil(step)))
    offsets = np.arange(window)
    for first in range(0, starts.size, windows_per_chunk):
        last = min(first + windows_per_chunk, starts.size)
        seg_start = int(starts[first])
        seg_stop = int(starts[last - 1]) + window
        index = (starts[first:last] - seg_start)[:, None] + offsets[None, :]
        gathered = []
        for channel in (left, right):
            segment = np.zeros(seg_stop - seg_start, dtype=np.float64)
            available = channel[seg_start : min(seg_stop, total)]
            segment[: available.shape[0]] = _to_float(available)
            gathered.append(segment[index])
        frames[first:last] = analyzer._note_values(*gathered)

    return AnalysisResult(
        sample_rate=sample_rate, window_size=window, frames=frames, sample_count=total, starts=starts, step=step
    )
