"""The kinds of arrays that the application passes from one step to the next, one name for each kind.

No data processing: this module only holds the names (type aliases for NumPy arrays) and, beside each, the one
description of what that kind of array is. The type of an array says nothing about what its numbers mean or about its
shape, so a function that takes or returns an array is annotated with one of these names and its docstring gives the
concrete shape for that function (``specs/041-code-readability-docs/contracts/documentation-standard.md``). To find out
what a name means, search for it here.

How to read a description: **Shape** names the axes (``windows`` is one analysis window of the audio, ``frames`` one
picture of the animation, ``peaks`` one local peak of the energy of the file, and so on); **Meaning** is what each
number is, with its unit or range; **Made by** is the function that produces it.

Only NumPy is imported here, so every module can import these names without an import cycle.
"""

import numpy as np
import numpy.typing as npt

# --- anything that can become an array --------------------------------------------------------------------------------

# ArrayLike: an input that the function turns into an array itself.
#   Shape: stated by each function (a list or tuple of numbers, or an array, one or two dimensional).
#   Meaning: the quantity is stated by each function in its docstring; the function checks the shape and the numbers
#            (and refuses what does not fit) before using them.
#   Made by: the caller (a list of numbers, a tuple, or an array of any kind).
ArrayLike = npt.ArrayLike

# --- the audio --------------------------------------------------------------------------------------------------------

# RawSamples: one channel of a WAV file exactly as it was read.
#   Shape: ``(samples,)``.
#   Meaning: the amplitude of each sample in the units of the file (integers for 8, 16, 24 and 32 bit files, floating
#            point for float files); the range depends on the bit depth of the file, so it is scaled before anything is
#            measured.
#   Made by: ``note_analysis.read_wav``.
RawSamples = npt.NDArray[np.number]

# Samples: one channel of the audio, scaled.
#   Shape: ``(samples,)``.
#   Meaning: the amplitude of each sample as a floating point number scaled so that the full range of the file is about
#            -1 to 1; the bit depth of the file no longer matters.
#   Made by: ``note_analysis._to_float`` (from ``RawSamples``).
Samples = npt.NDArray[np.float64]

# --- the notes --------------------------------------------------------------------------------------------------------

# NoteStrengths: the strength of each of the 88 piano notes, for each analysis window or for each frame.
#   Shape: ``(windows, 88)`` right after the analysis, ``(frames, 88)`` once the windows are averaged into frames; the
#          last axis is the note: index 0 is the note of 55 Hz and each next index is
#          one semitone higher (index 87 is about 7040 Hz). Where only the 84 notes that are drawn are meant, the last
#          axis is 84.
#   Meaning: the strength of the note in that window or frame (the magnitude of the spectrum at the note's frequency,
#            averaged over the two channels): 0 or more, never negative, in the units of the scaled samples, with no
#            fixed upper limit (the pictures scale it to the loudest value of the file).
#   Made by: ``note_analysis.analyze_channels`` (windows), ``frame_rendering.average_frames`` (frames; the only smoothing of the note data,
#            since the frames are drawn as they are).
NoteStrengths = npt.NDArray[np.float64]

# LoudestIndices: the notes (or letters) that a picture counts as the loudest of each frame, one place for each.
#   Shape: ``(frames, count)``: one row for each frame; one column for each of the ``count`` places of the selection,
#          loudest first (``count`` is n: 5 for Decay, Decay Exp, Chromatic Decay and Chromatic Wireframe, 5 to 8 for
#          Polar Chords and Polychord, 5 to 12 for Spirograph).
#   Meaning: the index of the note at that place: 0 to 83 for a note (note 0 is 55 Hz, as in ``NoteStrengths``), 0 to 11
#            for a letter (A is 0) in the two Chromatic pictures. A note that was in the selection of the frame before
#            stays in it while it is among the loudest ``count + k`` of this frame and still sounds (it is *held*); a free
#            place goes to the loudest note that is not held. When fewer than ``count`` notes sound the last places hold
#            notes whose strength is 0, so that ``values[order] > 0`` says that a place is empty; they are never used as
#            notes.
#   Made by: ``held_notes.hold_loudest`` (also through ``spirograph.tracked_notes``, whose ``count`` is 5 to 12).
LoudestIndices = npt.NDArray[np.intp]

# WindowRanges: for each frame, which analysis windows it owns.
#   Shape: ``(frames,)`` (``frame_rendering.frame_windows`` returns three of them: ``first``, ``stop`` and ``earlier``).
#   Meaning: window numbers, counted from 0 in time order: the first window the frame owns, the window after the last it
#            owns, and the last window that started before the frame (the one to fall back to when the frame owns none).
#   Made by: ``frame_rendering.frame_windows``.
WindowRanges = npt.NDArray[np.intp]

# GridValues: the values of the cells of a grid, for each frame.
#   Shape: ``(frames, cells)``: one row for each frame, one column for each cell of the grid in row-major order (the
#          cell at row ``y`` and column ``x`` is column ``y * columns + x``); for the grid of the drawn notes, ``cells``
#          is 84 (7 rows by 12 columns), and a finer grid (the resolution setting) has ``r * r`` times as many cells.
#   Meaning: one value for each cell, in the same units as ``NoteStrengths`` (0 or more) when the cells hold note
#            strengths; which note is in which cell is decided by ``note_layout``.
#   Made by: ``note_layout.arrange_notes``, ``resolution.interpolate_grid``.
GridValues = npt.NDArray[np.float64]

# PixelEdges: where the cells of a row or a column of a grid start and end, in pixels.
#   Shape: ``(cells + 1,)``: the left (or top) edge of each cell and the right (or bottom) edge of the last.
#   Meaning: pixel positions from 0 to the size of the picture, increasing; the nearest whole pixel to an even split.
#   Made by: ``note_grid.tile_edges``.
PixelEdges = npt.NDArray[np.int64]

# FrameGrid: the values of one frame laid out as a grid.
#   Shape: ``(rows, columns)``: ``rows`` and ``columns`` of the grid being drawn (7 by 12 for the drawn notes, ``7 r``
#          by ``12 r`` at resolution ``r``).
#   Meaning: the value of the cell at each row and column, 0 or more (one frame of ``GridValues`` reshaped);
#            for the contour the rows are flipped so that the first row of notes is drawn at the top of the picture.
#   Made by: ``contour.smoothed_grid`` (from one row of ``GridValues``; ``contour.write_contour_frames`` and the 3D export both use it).
FrameGrid = npt.NDArray[np.float64]

# HiddenMask: which values are too faint to show.
#   Shape: the shape of the values that it was made from (any grid or list).
#   Meaning: True where the value is strictly below the threshold (a percentage of the largest value of the file) and is
#            to be shown as 0; False where it is shown.
#   Made by: ``frame_rendering.hidden_below``.
HiddenMask = npt.NDArray[np.bool_]

# WavePattern: the rings of the beat wave of the contour.
#   Shape: ``(rows, columns)``: the shape of the grid the contour is drawn from.
#   Meaning: a number from 0 to 1 for each cell: 1 on the crest of a ring, 0 between two rings, 0.5 at the center;
#            depends only on the shape and the number of waves; read-only.
#   Made by: ``beat_wave.wave_pattern``.
WavePattern = npt.NDArray[np.float64]

# WaveModifier: the factor that the beat wave multiplies a frame's grid by.
#   Shape: ``(rows, columns)``: the shape of the grid the contour is drawn from.
#   Meaning: a number from 0 to 1 for each cell: ``1 - pattern * sin(pi * k)`` for a frame at place ``k`` (0 to 1) in
#            the local energy peak; 1 means the value is left as it is.
#   Made by: ``beat_wave.wave_modifier``.
WaveModifier = npt.NDArray[np.float64]

# Indices: positions in another array.
#   Shape: ``(n,)`` (``n`` is stated by each function).
#   Meaning: whole numbers that are indices into a list or an axis of another array (for example the order in which
#            notes are placed, or the notes that are kept); the other array is named in the docstring of the function.
#   Made by: ``note_layout``, ``note_selection``.
Indices = npt.NDArray[np.intp]

# NoteFrequencies: the frequencies of the 88 notes.
#   Shape: ``(88,)``: one entry for each note, from the lowest (index 0) to the highest (index 87).
#   Meaning: the frequency of the note in hertz: 55 Hz for index 0, each next one a semitone (a factor of 2 to the power
#            1/12) higher.
#   Made by: ``note_analysis.note_frequencies``.
NoteFrequencies = npt.NDArray[np.float64]

# NoteBasis: the cosine and sine of each note's frequency at each sample of an analysis window.
#   Shape: ``(window_size, 176)``: one row for each sample of a window; the first 88 columns are the cosines of the 88 notes
#          (lowest first), the next 88 the sines.
#   Meaning: ``cos(2 pi f t / sample_rate)`` and ``sin(2 pi f t / sample_rate)`` for sample ``t`` and note frequency ``f``;
#            a window's samples times it give the real and imaginary parts of its Fourier transform at each note's own
#            frequency (since feature 049's revision 2, instead of the nearest FFT bin, which two low notes could share).
#   Made by: ``note_analysis.NoteBinAnalyzer.__init__``.
NoteBasis = npt.NDArray[np.float64]

# NoteWeights: the B-weighting of the notes (or of any frequencies).
#   Shape: ``(88,)``: one entry for each note, lowest first (or ``(n,)`` for the frequencies given to ``b_weighting``).
#   Meaning: how much the ear's sensitivity at the frequency turns a sound down: in decibels from ``b_weighting`` (about
#            -10.7 at 55 Hz, 0 at 1 kHz), or as the amplitude factor the strength is multiplied by from ``note_weights``
#            (about 0.29 at 55 Hz, 1 from A5 to A6, 0.94 at A7).
#   Made by: ``note_analysis.b_weighting``, ``note_analysis.note_weights``.
NoteWeights = npt.NDArray[np.float64]

# WindowStarts: where each analysis window starts, in whole samples.
#   Shape: ``(windows,)``: one entry for each analysis window of the file, in time order.
#   Meaning: the number of the first sample of the window (counted from 0): the nearest whole sample to ``k * step``.
#   Made by: ``note_analysis.window_starts``, ``AnalysisResult.window_starts``.
WindowStarts = npt.NDArray[np.int64]

# WindowPositions: where each analysis window starts, exactly.
#   Shape: ``(windows,)``: one entry for each analysis window, in time order.
#   Meaning: the exact start of the window in samples (``k * step``, not rounded), used to decide which frame owns which
#            window.
#   Made by: ``AnalysisResult.window_positions``.
WindowPositions = npt.NDArray[np.float64]

# WindowTimes: when each analysis window starts, in seconds.
#   Shape: ``(windows,)``: one entry for each analysis window, in time order.
#   Meaning: the start of the window in seconds from the start of the file.
#   Made by: ``AnalysisResult.window_start_times``.
WindowTimes = npt.NDArray[np.float64]

# --- the chords -------------------------------------------------------------------------------------------------------

# LetterStrengths: the strength of each of the 12 letters (note names), for each analysis window.
#   Shape: ``(windows, 12)``: the last axis is the letter, 0 for the note name of the lowest column (A) and each next
#          one a semitone higher.
#   Meaning: the strengths of the 7 octaves of the note name added up (an octave is the same note): 0 or more.
#   Made by: ``chords._letters``.
LetterStrengths = npt.NDArray[np.float64]

# LetterNotes: the note that stands for each letter.
#   Shape: ``(windows, 12)``: the last axis is the letter, as in ``LetterStrengths``.
#   Meaning: the note number (0 to 83, 0 is the lowest drawn note) of the loudest octave of the letter in that window,
#            the lowest octave on a tie.
#   Made by: ``chords._letters``.
LetterNotes = npt.NDArray[np.intp]

# Scores: one number of the score of a chord match, for each analysis window.
#   Shape: ``(windows,)``.
#   Meaning: one kind of score (the number of intervals, the loudness of the letters, the widest interval, the
#            inversion, the order of the choice); several kinds are compared one after the other, and a larger number is
#            better.
#   Made by: ``chords.measure_chords``.
Scores = npt.NDArray[np.number]

# WindowFlags: a yes or no for each analysis window.
#   Shape: ``(windows,)``: one entry for each analysis window.
#   Meaning: True or False (here: whether the match being tried is better than the best so far in that window).
#   Made by: ``chords._greater``.
WindowFlags = npt.NDArray[np.bool_]

# ChordTypeIndexes: the chord type found in each analysis window.
#   Shape: ``(windows,)``: one entry for each analysis window.
#   Meaning: an index into the list of chord types that were asked for (``ChordSeries.chord_types``); -1 means no chord
#            was found.
#   Made by: ``chords.measure_chords``.
ChordTypeIndexes = npt.NDArray[np.int16]

# ChordInversions: the inversion of the chord found in each analysis window.
#   Shape: ``(windows,)``.
#   Meaning: 0 for the root position, 1 and more for the inversions; -1 means no chord was found.
#   Made by: ``chords.measure_chords``.
ChordInversions = npt.NDArray[np.int8]

# ChordNotes: the notes of the chord found in each analysis window.
#   Shape: ``(windows, 4)``: up to four notes, lowest first.
#   Meaning: the note numbers (0 to 83, 0 is the lowest drawn note) of the loudest octave of each letter of the chord as
#            they sound; -1 pads the unused entries and means no chord in a window with none.
#   Made by: ``chords.measure_chords``.
ChordNotes = npt.NDArray[np.int16]

# --- the local peaks, the beat and the tempo --------------------------------------------------------------------------

# PeakSamples: where the local peaks are, in samples.
#   Shape: ``(peaks,)``, one entry for each local peak, strictly increasing.
#   Meaning: the number of the first sample of the impulse window where the peak is (so exact to 32 samples), as
#            floating point numbers.
#   Made by: ``LocalPeaks._samples`` (from ``LocalPeak.sample``).
PeakSamples = npt.NDArray[np.float64]

# PeakEnergies: an energy for each local peak.
#   Shape: ``(peaks,)``, one entry for each local peak.
#   Meaning: the impulse energy at the peak, or the smallest or the largest impulse energy of the peaks window (about
#            three seconds) in which the peak was found: 0 or more.
#   Made by: ``LocalPeaks._energies``, ``LocalPeaks._window_mins``, ``LocalPeaks._window_maxs``.
PeakEnergies = npt.NDArray[np.float64]

# PointValues: one value for each point of the file that was asked about.
#   Shape: the shape of the points asked: ``()`` for one point, ``(points,)`` for a list of them.
#   Meaning: the quantity of the function (the interpolated energy, the rate in beats per minute, or the place in the
#            beat from 0 to 1) at each point; the points are sample numbers, or seconds for the functions whose name
#            ends in ``_at_time``.
#   Made by: ``LocalPeaks.energy_at``, ``rate_at``, ``position_at`` and their ``_at_time`` forms.
PointValues = npt.NDArray[np.float64]

# ImpulseEnergies: the loudness of the file, in short steps.
#   Shape: ``(impulses,)``: one entry for each window of 32 samples of the file, in time order.
#   Meaning: the energy of each window of 32 samples (the average of the standard deviation of the left channel and that
#            of the right channel, of the scaled samples): 0 or more.
#   Made by: ``local_peaks.impulse_energy``.
ImpulseEnergies = npt.NDArray[np.float64]

# PeakTimes: when the local peaks of the energy are.
#   Shape: ``(peaks,)``, one entry for each local peak, strictly increasing.
#   Meaning: the time of each peak in seconds from the start of the file.
#   Made by: ``LocalPeaks`` (the sample of each peak divided by the sample rate of the file).
PeakTimes = npt.NDArray[np.float64]

# PeakRates: how fast the local peaks follow each other.
#   Shape: ``(peaks,)``, one entry for each local peak.
#   Meaning: the rate of each peak in beats per minute: 60 times the sample rate divided by the samples since the
#            previous peak (60 for the first peak, which has none).
#   Made by: ``LocalPeak.rate``.
PeakRates = npt.NDArray[np.float64]

# Tempos: the current tempo of the tempo finder.
#   Shape: ``(peaks,)``, one entry for each local peak.
#   Meaning: the current tempo after each peak, in beats per minute, always from 60 to 156 (120 before the second peak).
#   Made by: ``tempo_finder.find_tempo``.
Tempos = npt.NDArray[np.float64]

# BeatPositions: where each frame is in the local energy peak.
#   Shape: ``(frames,)``, one entry for each frame.
#   Meaning: the place of the middle of the frame in the beat, from 0 (the bottom of the beat, or far from any peak) to
#            1 (the top of a peak).
#   Made by: ``LocalPeaks.frame_positions``.
BeatPositions = npt.NDArray[np.float64]

# --- Rhythm Circles ---------------------------------------------------------------------------------------------------

# CircleSeries: the speeds of a pair of rings of Rhythm Circles after each event.
#   Shape: ``(events, 2)``: one row for each event, the level's ring and its rate of change's ring. The tempo pair ``(events, 2)``:
#          an event at every active moment of the rhythm reading (feature 055), the tempo and its rate of change; the bar pair
#          ``(events, 2)``: an event at time 0 (when the first downbeat is later) and at every downbeat, the bar ring's speed and its
#          rate of change; the peak pair ``(peaks, 2)``: the local peak's own rate, its rate of change.
#   Meaning: revolutions per minute (a tempo is beats per minute, one turn a beat; the bar ring makes one turn per bar; a rate
#            of change is per second, drawn as revolutions per minute); negative turns the ring counterclockwise.
#   Made by: ``rhythm_circles.tempo_series`` (the tempo pair), ``rhythm_circles.bar_series`` (the bar pair),
#            ``rhythm_circles.peak_series`` (the peak pair).
CircleSeries = npt.NDArray[np.float64]

# StartTimes: when a sustained loudest note starts.
#   Shape: ``(starts,)``: one entry for each start, in time order.
#   Meaning: seconds from the start of the file at which a note begins; strictly increasing; notes that begin together are one
#            start (for a voice of ``voice_starts``, the starts of its register, feature 055). Found from the rise of the
#            note strengths and placed on the rise of the waveform (``note_onsets``; until the fourth round of feature 047 they
#            were the middle of each analysis window in which a sounding note entered the selection of the loudest notes).
#            Since the fifth round the notes of a trill, and the notes above it, make no starts (``trills``).
#   Made by: ``note_onsets.pick_onsets`` (the middle of a 60 ms window), ``note_onsets.refine_starts`` and
#            ``note_onsets.onset_starts`` (placed on the waveform); ``voice_starts.voice_starts`` (each voice) and
#            ``voice_starts.flux_peaks`` (the flux peaks of a band).
StartTimes = npt.NDArray[np.float64]

# OnsetRises: how much the notes rise in each 60 ms analysis window.
#   Shape: ``(windows,)``: one entry for each window, in time order.
#   Meaning: the sum over the 84 notes of how much the strength of the note is above the larger of its strength in the 2 windows
#            before (never below 0), in the units of ``NoteStrengths``; 0 or more; large where a note or a chord begins, 0 while
#            notes are sustained or die away.
#            Within a trill (``TrillSpans``) the notes from one semitone below its lowest note upward are left out.
#   Made by: ``note_onsets.onset_rises``.
OnsetRises = npt.NDArray[np.float64]

# NoteRises: how much each note rises in each 60 ms analysis window.
#   Shape: ``(windows, 84)``: one row for each window, in time order, one column for each of the 84 notes in note order.
#   Meaning: how much the strength of the note is above the larger of its strength in the 2 windows before (never below 0), in the
#            units of ``NoteStrengths``; 0 for the notes of a trill (from one semitone below its lowest note upward, within its
#            windows). The sum of a row is the ``OnsetRises`` of the window.
#   Made by: ``note_onsets.note_rises``.
NoteRises = npt.NDArray[np.float64]

# StartWindows: the analysis window of each start picked from the rise.
#   Shape: ``(picked,)``: one entry for each start that ``pick_onsets`` picked, in time order.
#   Meaning: the index of the 60 ms analysis window of the start (0 for the first window of the file), whole numbers.
#   Made by: ``note_onsets.start_moments``.
StartWindows = npt.NDArray[np.int64]

# StartOwners: the start that each picked start became once placed on the waveform.
#   Shape: ``(picked,)``: one entry for each start that ``pick_onsets`` picked, in time order.
#   Meaning: the index in the ``StartTimes`` of ``refine_starts`` of the start this pick became: whole numbers, not decreasing,
#            every start appearing at least once; two picks share an index when they landed on the same moment and were merged.
#   Made by: ``note_onsets.start_moments``.
StartOwners = npt.NDArray[np.int64]

# WaveformRises: how much the level of the waveform rises, frame by frame, around one start.
#   Shape: ``(frames,)``: one entry for each frame of 512 samples that begins every 128 samples, from 0.10 s before the start to
#          0.05 s after it.
#   Meaning: the root-mean-square level of the mix of the two channels in the frame less the level of the frame before it (0 if
#            it is lower), in the units of the samples as read from the file; 0 or more; the start is moved to the frame
#            with the largest. Since the sixth round of feature 047 the mix is first filtered to the start's band (``BandSamples``).
#   Made by: ``note_onsets._waveform_rise``.
WaveformRises = npt.NDArray[np.float64]

# BandNotes: the notes of the band of each start, on which the start is placed on the waveform.
#   Shape: ``(picked, 84)``: one row for each start picked from the rise, in time order, one column for each of the 84 notes in note
#          order (or ``(84,)``: one row).
#   Meaning: true for a note whose rise in the start's 60 ms window is at least half of the largest rise of any note in that window
#            (the notes that began); all false when no note rose (the start is then placed on the whole mix).
#   Made by: ``note_onsets.band_notes`` (from rows of ``NoteRises``).
BandNotes = npt.NDArray[np.bool_]

# BandSamples: the mix of the two channels around one start, filtered to the start's band.
#   Shape: ``(samples,)``: the samples of the stretch searched for the start, in time order.
#   Meaning: the mix ``(left + right) / 2`` with every frequency further than one semitone from each note of the band removed (in
#            the Fourier transform of the stretch, padded on both sides), in the units of the samples as read from the file.
#   Made by: ``note_onsets._band_mix``.
BandSamples = npt.NDArray[np.float64]

# SemitoneLevels: the level of each semitone from C3 to G#7 in each short frame of the waveform (feature 047, fifth round: the trills).
#   Shape: ``(levels, 57)``: one row for each frame of 2048 samples, the frames 256 samples apart (about 6 ms at 44.1 kHz); the columns are
#          the semitones C3 (analysis column 15) to G#7 (column 71) in ascending order.
#   Meaning: ``log10(1 + energy)`` of the transform of the frame (a Hann window over the mix of the two channels) in the band of the
#            semitone, half a semitone either side; 0 or more.
#   Made by: ``trills.semitone_levels``.
SemitoneLevels = npt.NDArray[np.float64]

# SemitoneBands: which frequencies of the transform of a frame belong to which semitone.
#   Shape: ``(1025, 57)``: one row for each frequency of the transform of 2048 samples, one column for each semitone from C3 to G#7.
#   Meaning: 1 where the frequency is in the band of the semitone (or is the nearest frequency to a band that holds none), else 0.
#   Made by: ``trills._band_matrix``.
SemitoneBands = npt.NDArray[np.float64]

# TrillScores: how much a trill is playing around each 60 ms analysis window.
#   Shape: ``(windows,)``: one entry for each analysis window, in time order.
#   Meaning: from 0 to 1: for the best pair of notes 1 or 2 semitones apart that are both sounding, how much they take turns (minus
#            the correlation of their flicker) times how much of their flicker is at 6 to 20 times a second; 0.2 or more is a trill.
#   Made by: ``trills.trill_scores``.
TrillScores = npt.NDArray[np.float64]

# TrillNotes: the lower note of the best pair of each analysis window.
#   Shape: ``(windows,)``: one entry for each analysis window, in time order.
#   Meaning: the analysis column (0 = A1, 55 Hz) of the lower note of the pair that gave the window its ``TrillScores`` entry; -1 where
#            the score is 0.
#   Made by: ``trills.trill_scores``.
TrillNotes = npt.NDArray[np.int64]

# TrillSpans: the trills of a file.
#   Shape: ``(spans, 3)``: one row for each trill, in time order; the columns are the first window, the last window (60 ms analysis
#          windows, both included) and the analysis column of the trill's lowest note.
#   Meaning: within the windows of a span, the notes from one semitone below the lowest note upward make no starts.
#   Made by: ``trills.trill_spans`` and ``trills.find_trills``.
TrillSpans = npt.NDArray[np.int64]

# CircleAngles: the angle of the rings of Rhythm Circles in each frame.
#   Shape: ``(frames, 6)``: one row for each frame (or for each moment asked about, ``(moments, circles)``; ``(6,)`` for one
#          frame); the columns are the rings from the outer one to the innermost: the tempo of the rhythm reading, its rate of change, the
#          bar ring (one turn per bar, at the top at every downbeat), its rate of change, the local peak, its rate of change
#          (feature 055; until then the average and the raw voted tempo and their rates). A pair of rings alone has the width
#          of its ``CircleSeries``, 2.
#   Meaning: the angle of the notch of each ring at the middle of the frame, in turns (1.0 is a full turn), clockwise
#            positive, not wrapped to one turn.
#   Made by: ``rhythm_circles.rhythm_angles``, ``rhythm_circles.circle_angles``.
CircleAngles = npt.NDArray[np.float64]

# --- the circles of Decay, Decay Exp, Chromatic Decay and Chromatic Wireframe -----------------------------------------

# CirclePoints: the points that each circle holds.
#   Shape: ``(frames, circles)`` for all frames (``circles`` is 84 for Decay and Decay Exp, in cell order row by row,
#          and 12 for Chromatic Decay and Chromatic Wireframe, one for each letter in the order of the ring);
#          ``(circles,)`` for one frame; ``(7, 12)`` for one frame of the 84 laid out as the grid (rows are octaves,
#          columns note names).
#   Meaning: the points of the circle at the end of the frame, from 0 to 64 (0 before the first frame): they decide the
#            size, the color and the rings of its disc.
#   Made by: ``decay.circle_points``, ``decay_exp.circle_points``, ``chromatic_decay.circle_points``.
CirclePoints = npt.NDArray[np.float64]

# PointGains: the points that each note (or letter) gains in each frame.
#   Shape: ``(frames, 84)``: one row for each frame, one column for each of the 84 drawn notes in note order (not cell
#          order), for Decay and Decay Exp; ``(frames, 12)``, one column for each letter (A is 0), for Chromatic Decay
#          and Chromatic Wireframe.
#   Meaning: 0 for every note (or letter) but the five loudest of the frame (the five places of ``LoudestIndices``:
#            held notes first, see ``held_notes``); those gain 24, 20, 16, 12 and 8 points
#            (loudest first) plus up to 8 more at the top of the beat; for Decay Exp and the chromatic types each gain
#            ``g`` is then cut back to ``g * exp(-g / taper)``.
#   Made by: ``decay.gains``, ``decay_exp.exp_gains``, ``chromatic_decay._raw_gains``, ``chromatic_decay.letter_gains``.
PointGains = npt.NDArray[np.float64]

# GivePerFrame: how many points each circle gives to each neighbour in one frame.
#   Shape: the shape of the points it was made from (``(7, 12)`` or ``(12,)`` for one frame, or any shape).
#   Meaning: points per neighbour per frame: 0 for a circle with no points, then the decay amount of the circle's
#            saturation level (low, medium, high or saturated).
#   Made by: ``decay.decay_per_frame``, ``decay_exp.exp_loss_per_frame``.
GivePerFrame = npt.NDArray[np.float64]

# PointsGiven: how many points each circle gives away in one decay step.
#   Shape: ``(7, 12)``: one entry for each cell of the grid.
#   Meaning: the total points the circle gives to its neighbours in the step (never more than it has): an eighth of it
#            goes to each neighbour; what the missing neighbours of an edge or corner circle would have received is
#            lost.
#   Made by: ``decay.decay_step``, ``decay_exp.decay_exp_step``.
PointsGiven = npt.NDArray[np.float64]

# CircleRadii: the radius of each circle.
#   Shape: the shape of the points it was made from (``(84,)`` or ``(12,)`` for one frame, or ``(frames, circles)``).
#   Meaning: the radius in pixels: one twelfth of the full radius at 0 points, the full radius from 24 points on.
#   Made by: ``decay.circle_radii``, ``chromatic_decay.circle_radii``.
CircleRadii = npt.NDArray[np.float64]

# RingPositions: where on the colormap each ring of each circle is.
#   Shape: the shape of the points it was made from plus a last axis of 12: ``(84, 12)`` for one frame of Decay,
#          ``(12, 12)`` for one frame of Chromatic Decay.
#   Meaning: a place on the colormap from 0 (its first color) to 1 (its last) for each of the twelve rings of the
#            circle, ring 1 (at the center) first.
#   Made by: ``decay.ring_positions``.
RingPositions = npt.NDArray[np.float64]

# RingColors: the color of each ring of each circle.
#   Shape: the shape of the points it was made from plus ``(12, 3)``: ``(84, 12, 3)`` for one frame of Decay,
#          ``(12, 12, 3)`` for one frame of Chromatic Decay.
#   Meaning: the red, green and blue (0 to 255) of each of the twelve rings of the circle, ring 1 (at the center) first.
#   Made by: ``decay.ring_colors``.
RingColors = npt.NDArray[np.uint8]

# CircleColors: the color at the center of each circle.
#   Shape: the shape of the points it was made from plus a last axis of 3 (red, green, blue).
#   Meaning: the color of ring 1: the one color of a flat circle (up to 32 points), each channel from 0 to 255.
#   Made by: ``decay.circle_colors``.
CircleColors = npt.NDArray[np.uint8]

# PixelCells: which cell each pixel of the picture is in.
#   Shape: ``(height * width,)``: one entry for each pixel of the picture, row by row.
#   Meaning: the number of the cell of the grid (0 to 83, row by row) that contains the pixel.
#   Made by: ``decay._geometry``.
PixelCells = npt.NDArray[np.int32]

# PixelDistances: how far each pixel is from the center of a circle.
#   Shape: ``(height, width)`` of the picture (Decay: each pixel from the center of its cell), or ``(rows, columns)`` of
#          the box around a circle (the chromatic types).
#   Meaning: the distance in pixels from the center of the circle (the middle of the pixel is taken as its position).
#   Made by: ``decay._geometry``, ``chromatic_decay._geometry``, ``chromatic_decay._peak_geometry``.
PixelDistances = npt.NDArray[np.floating]

# RingWeights: how much each ring of a circle shows in each pixel of its cell.
#   Shape: ``(cell height * cell width, 12)``: one row for each pixel of the cell, row by row; one column for each of
#          the 12 rings.
#   Meaning: the share (0 to 1; each row adds up to 1) of the ring in the pixel: the ring the pixel is in, less the
#            shares that the rings on either side reach into it for a smooth edge.
#   Made by: ``decay._geometry``.
RingWeights = npt.NDArray[np.float32]

# Rgb: one color.
#   Shape: ``(3,)``: red, green, blue.
#   Meaning: the color with each channel from 0 to 255, as whole numbers (a row of a ``ColorTable``) or as floating
#            point numbers (when colors are blended without rounding).
#   Made by: the drawing of each picture (the background, the first and the last color of a ring).
Rgb = npt.NDArray[np.number]

# FrameTapers: the taper of Decay Exp in each frame.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: the number ``taper`` in the cut ``g * exp(-g / taper)`` that the points a circle gains are multiplied by in
#            that frame: from 8 to 12, 8 for the first frame.
#   Made by: ``decay_exp.circle_tapers``, ``decay_exp._simulate``.
FrameTapers = npt.NDArray[np.float64]

# --- Chromatic Decay and Chromatic Wireframe --------------------------------------------------------------------------

# LetterEnergies: the energy of each of the 12 letters in each frame.
#   Shape: ``(frames, 12)``: one row for each frame, one column for each letter (the note name without its octave; 0 is
#          A, then A#, B, C, ... G# is 11).
#   Meaning: the largest of the strengths of the 7 octaves of the letter in that frame (not their sum): 0 or more.
#   Made by: ``chromatic_decay.letter_energies``.
LetterEnergies = npt.NDArray[np.float64]

# BeatDistances: how far each frame is from the top of the beat.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: from 0 (at the top of a local energy peak) to 1 (far from a peak, or at its bottom): ``1 - position`` or,
#            stretched over the range of the beat of the file so that the whole colormap is used, ``beat_distances``.
#   Made by: ``chromatic_decay.peak_distances``, ``chromatic_decay.beat_distances``.
BeatDistances = npt.NDArray[np.float64]

# RingLevels: how far from the top of the beat each ring of the target is, in each frame.
#   Shape: ``(frames, 12)``: one row for each frame, one column for each of the 12 rings of the target, the center ring
#          first.
#   Meaning: a distance from the top of the beat, 0 to 1: the center ring shows the current frame's distance, ring ``k``
#            the average of the distances of two earlier frames.
#   Made by: ``chromatic_decay.ring_levels``.
RingLevels = npt.NDArray[np.float64]

# TargetColors: the colors of the rings of the target of the beat.
#   Shape: ``(frames, 12, 3)`` for all frames, ``(12, 3)`` for one frame: one color for each of the 12 rings, the center
#          ring first; red, green, blue.
#   Meaning: the row of the colormap at the ring's level (0 to 255 each channel): the first color at the top of the
#            beat, the last far from it.
#   Made by: ``chromatic_decay.ring_colors_of``.
TargetColors = npt.NDArray[np.uint8]

# --- Chromatic Wireframe ----------------------------------------------------------------------------------------------

# LineAngles: the angle of the sine that each letter adds at each sample of a line.
#   Shape: ``(12, n)``: one row for each of the 12 letters (A first), one column for each of the ``n`` samples across
#          the plot (two for each pixel).
#   Meaning: the angle in radians: ``2 pi * (points / 16) * u / width of the plot + 2 pi * start / width of the plot``
#            for the letter's points (the frequency) and where its share of the width starts (the phase); the wave added
#            is the sine of it squared.
#   Made by: ``chromatic_wireframe.line_angles``.
LineAngles = npt.NDArray[np.float64]

# LineSums: the sum of the 12 waves at each sample of a line.
#   Shape: ``(n,)``: one entry for each sample across the plot.
#   Meaning: ``S``, from 0 to 1: the 12 waves (each the letter's radius over the full radius times the sine squared)
#            added and divided by 12.
#   Made by: ``chromatic_wireframe.line_sums``.
LineSums = npt.NDArray[np.float64]

# LineX: where the samples of a line are across the picture.
#   Shape: ``(n,)``: one entry for each sample, increasing.
#   Meaning: the position in pixels from the left of the picture, from the margin to the width less the margin, every
#            half pixel; the same for every line.
#   Made by: ``chromatic_wireframe.line_heights``.
LineX = npt.NDArray[np.float64]

# LineHeights: the height of a line above its base.
#   Shape: ``(n,)`` for one line, ``(frames, n)`` for the line of every frame.
#   Meaning: the height in pixels above the base of the line at each sample, from 0 to ``A`` (two fifths of the
#            picture's height): ``A * clip((S - floor) / (ceiling - floor), 0, 1)``.
#   Made by: ``chromatic_wireframe.line_heights``.
LineHeights = npt.NDArray[np.float64]

# ScreenCoordinates: one coordinate of each point of a line on the screen.
#   Shape: ``(n,)``: one entry for each sample of the line.
#   Meaning: the x position (pixels from the left) or the y position (pixels from the top) of the point after the line
#            was moved back and made smaller by its depth.
#   Made by: ``chromatic_wireframe.project_line``.
ScreenCoordinates = npt.NDArray[np.float64]

# LineColors: the color of the line of each frame.
#   Shape: ``(frames, 3)``: one row for each frame; red, green, blue.
#   Meaning: the row of the colormap at the frame's place in the beat (0 to 255 each channel): the last color at the top
#            of a peak, the first at the bottom of the beat.
#   Made by: ``chromatic_wireframe.line_colors``.
LineColors = npt.NDArray[np.uint8]

# --- Polychord --------------------------------------------------------------------------------------------------------

# LoudLetters: the letters of the loudest notes of each frame.
#   Shape: ``(frames, count)``: one row for each frame; one column for each of the loudest notes, loudest first
#          (``count`` is the Number of notes setting, 5 to 8).
#   Meaning: the letter (the chromatic tone without its octave) of the note, 0 for A up to 11 for G#, as in
#            ``chromatic_decay``; -1 where fewer than ``count`` notes sound in the frame.
#   Made by: ``polychord.loudest_letters`` (the notes come from ``held_notes.hold_loudest``).
LoudLetters = npt.NDArray[np.intp]

# LinkTurns: how much each link of a figure turns from the link before it.
#   Shape: ``(frames, count)``: one row for each frame; one column for each link of the figure, the first at the center.
#   Meaning: the turn in degrees, clockwise positive: 0 for the first link, then 30 for each step of a fifth between the
#            letter of the link and the letter of the link before it (from -150 to +180); 0 for a missing link.
#   Made by: ``polychord.link_turns``.
LinkTurns = npt.NDArray[np.float64]

# CopyCounts: how many copies of the figure each frame has.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: a whole number from the minimum to the maximum number of copies: the maximum at the top of the beat, the
#            minimum at its bottom.
#   Made by: ``polychord.copy_counts``.
CopyCounts = npt.NDArray[np.intp]

# FrameTempos: the current tempo at the middle of each frame.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: the tempo in beats per minute that the tempo finder has after the latest local peak, from 60 to 156 (120
#            before the first peak and with no peak).
#   Made by: ``polychord.frame_tempos``.
FrameTempos = npt.NDArray[np.float64]

# StartAngles: where the figure of each frame starts.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: the angle in degrees, clockwise from straight up, of the first link of the first copy: the rotation in
#            degrees per second times the time of the frame in seconds.
#   Made by: ``polychord.start_angles``.
StartAngles = npt.NDArray[np.float64]

# FigureColors: the color of the links of each frame.
#   Shape: ``(frames, 3)``: one row for each frame; red, green, blue.
#   Meaning: the row of the colormap at the tempo's place between 60 and 156 beats per minute (0 to 255 each channel):
#            the first color for the slowest tempo, the last for the fastest; one color for every link of a frame.
#   Made by: ``polychord.tempo_colors``.
FigureColors = npt.NDArray[np.uint8]

# LinkSegments: the pieces of line drawn in one picture.
#   Shape: ``(segments, 2, 2)``: one entry for each piece; its two end points; the x and y of each point.
#   Meaning: positions in pixels from the left and from the top of the picture; the pieces of every copy of the figure,
#            copy 0 first, each link cut into the same number of consecutive pieces.
#   Made by: ``polychord.figure_segments`` and ``polycurve.curve_segments`` (each curve cut into 12 pieces).
LinkSegments = npt.NDArray[np.float64]

# LinkWidths: how wide each piece of line of a picture is.
#   Shape: ``(segments,)``: one entry for each piece of ``LinkSegments``.
#   Meaning: the width in pixels of the piece, at least 1; it falls along the figure from the center outward, so a link
#            ends as wide as the next one starts.
#   Made by: ``polychord.figure_segments`` and ``polycurve.curve_segments``.
LinkWidths = npt.NDArray[np.float64]

# KnotAngles: the direction of Polycurve's curve where it passes each knot (the center, each corner of the links, the far end).
#   Shape: ``(copies, links + 1)``: one row for each copy of the figure; one column for each knot, the center first.
#   Meaning: degrees clockwise from straight up, not wrapped: the first link's angle at the center, the last link's at the
#            far end, and between them the average of the angles of the link that arrives and the link that leaves.
#   Made by: ``polycurve.knot_handles``.
KnotAngles = npt.NDArray[np.float64]

# HandleLengths: how far Polycurve's control points are from each knot.
#   Shape: ``(links + 1,)``: one entry for each knot, the center first.
#   Meaning: pixels before the squeeze: half the distance between the knot's two control points, which is
#            ``CONTROL_FACTOR`` times the width of the figure at the knot.
#   Made by: ``polycurve.knot_handles``.
HandleLengths = npt.NDArray[np.float64]

# --- Spirograph (feature 046) -----------------------------------------------------------------------------------------

# TrackedValues: the value of each tracked note of each frame, the user's "bin values".
#   Shape: ``(frames, count)``: one row for each frame (a *history entry*); one column for each of the ``count`` tracked
#          notes, loudest first (``count`` is the Number of notes setting, 5 to 12). The indices of the same notes are
#          ``LoudestIndices`` of the same shape.
#   Meaning: the square root of the strength of the note over the largest strength of the whole file, from 0 to 1 (the
#            loudest note of the file is 1; the square root pulls the quiet notes up toward it); 0 for a place with no sounding note, for which nothing is drawn. It sets the size, the loop width
#            and the color of the note's curve.
#   Made by: ``spirograph.tracked_notes``.
TrackedValues = npt.NDArray[np.float64]

# ReducedColors: the 13 colors that Spirograph takes from the colormap.
#   Shape: ``(13, 3)``: one row for each color number 0 to 12; red, green, blue.
#   Meaning: row ``k`` is the row of the colormap's ``ColorTable`` at ``min(255, floor(sqrt(k / 12) * 256))`` (each channel
#            0 to 255): the steps between colors are small at the quiet end and large at the loud end.
#   Made by: ``spirograph.reduced_colors``.
ReducedColors = npt.NDArray[np.uint8]

# ColorNumbers: which of the 13 reduced colors each curve takes.
#   Shape: ``(curves,)``: one entry for each curve of a picture, in drawing order.
#   Meaning: ``min(floor(12 * value), 12)``, 0 to 12: the row of ``ReducedColors`` of the curve.
#   Made by: ``spirograph.color_numbers``, ``spirograph.window_curves``.
ColorNumbers = npt.NDArray[np.intp]

# PeakPercents: how near each frame is to the top of the local energy peak, for Spirograph.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: from 0 (at the bottom of the local energy, far from a peak) to 1 (at the top of a peak): ``1 -
#            beat_distances`` (the beat stretched over the range of the beat of the file). Above 0.5 a frame is closer to
#            the peak than to the bottom. Every frame is 1 when no beat was measured.
#   Made by: ``spirograph.peak_percents``.
PeakPercents = npt.NDArray[np.float64]

# CurveTurns: how many times the small circle turns round the big one in each spirograph curve.
#   Shape: ``(curves,)``: one entry for each curve.
#   Meaning: ``2 * 7 * pct + 6``, from 6 (the bottom of the local energy) to 20 (the top of a peak), not rounded.
#   Made by: ``spirograph.turns_of``.
CurveTurns = npt.NDArray[np.float64]

# BigRadii: the radius ``rc`` of the big circle of each spirograph curve.
#   Shape: ``(curves,)``: one entry for each curve.
#   Meaning: 5 when the curve's frame is closer to the top of the peak than to the bottom (``pct`` above 0.5), 4 otherwise.
#   Made by: ``spirograph.big_radii``.
BigRadii = npt.NDArray[np.float64]

# CurveExtents: the farthest point of each spirograph curve from the center.
#   Shape: ``(curves,)``: one entry for each curve.
#   Meaning: ``val (rc + (index mod 12) val)`` in the units of the formula: the first point of the curve, above 0 for a
#            curve that sounds.
#   Made by: ``spirograph._extents``.
CurveExtents = npt.NDArray[np.float64]

# CurveWidths: how wide the line of each spirograph curve of a picture is.
#   Shape: ``(curves,)``: one entry for each curve of a picture, in drawing order (the order of ``SpiroCurves``).
#   Meaning: the width in pixels, a whole number: 3 for the picture's own frame (the newest history entry), at most 2 for
#            every older entry, down to 1 for the oldest place of the history; stored as float64 for the drawing.
#   Made by: ``spirograph.window_curves`` (from ``spirograph.entry_line_width``).
CurveWidths = npt.NDArray[np.float64]

# SpiroCurves: the points of the spirograph curves of a picture.
#   Shape: ``(curves, 1000, 2)``: one entry for each curve (one for each tracked note of each history entry whose value is
#          above 0); its 1000 points in order; the x and y of each point.
#   Meaning: ``spiro_curves`` gives the points in units of the formula (centered on 0, y up, a curve of value 1 reaches up to
#            about 17); ``window_curves`` gives them in pixels from the left and the top of the picture (y down), the
#            oldest history entry first, the loudest place first inside an entry, each curve sized so that its farthest
#            point is between a quarter of the smallest side and the room of the picture from the center.
#   Made by: ``spirograph.spiro_curves``, ``spirograph.window_curves``.
SpiroCurves = npt.NDArray[np.float64]

# --- Polar Chords -----------------------------------------------------------------------------------------------------

# BarArcs: the arc of the circle that each note bar is in, in each frame.
#   Shape: ``(frames, volumes)``: one row for each frame; one column for each volume (the loudest note, the second
#          loudest, ... up to the number of notes shown, 5 to 8).
#   Meaning: the number of the arc (0 to 83, each 360 / 84 degrees wide, clockwise from straight up) of the bar of that
#            volume, the arc of its note (a bar jumps to a new note); -1 where there is no bar.
#   Made by: ``polar_chords.note_targets`` and ``polar_chords.polar_bars`` (the arcs of the notes chosen by
#            ``held_notes.hold_loudest``).
BarArcs = npt.NDArray[np.int16]

# BarStrengths: how strong the note or chord of each bar is.
#   Shape: ``(frames, volumes)`` for the note bars, ``(frames,)`` for the chord bar of each frame.
#   Meaning: the square root of the strength as a share of the largest value of the whole file, from 0 to 1 (0 where
#            there is no bar); it decides the color of the bar.
#   Made by: ``polar_chords._targets``, ``polar_chords.polar_bars``.
BarStrengths = npt.NDArray[np.float64]

# ChordPlaces: the arc of the chord bar in each frame.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: ``7 * root letter + the number of the chord type`` (0 to 83, the arcs run counterclockwise from straight
#            up; the root letter is 0 for A); -1 where the frame has no chord.
#   Made by: ``polar_chords.polar_bars``.
ChordPlaces = npt.NDArray[np.int16]

# BarLengths: how far the bars of each frame reach.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: ``0.5 + 0.5 * the frame's place in the beat``: the length of every bar of the frame as a share of the full
#            radius, from 0.5 to 1.
#   Made by: ``polar_chords.polar_bars``.
BarLengths = npt.NDArray[np.float64]

# PixelNumbers: pixels of the picture, by their flat number.
#   Shape: ``(pixels,)``: the pixels of one arc (or of the part of a neighbour that reaches into it).
#   Meaning: the number of each pixel counted row by row from the top left of the picture (``row * width + column``).
#   Made by: ``polar_chords._geometry``.
PixelNumbers = npt.NDArray[np.intp]

# PixelWeights: how much of each pixel belongs to an arc.
#   Shape: ``(pixels,)``: one entry for each pixel of a ``PixelNumbers``.
#   Meaning: the share of the pixel (0 to 1) that belongs to the arc, so that the sides of a bar are smooth and two bars
#            next to each other have no seam.
#   Made by: ``polar_chords._geometry``.
PixelWeights = npt.NDArray[np.floating]

# CenterDistances: how far each pixel is from the center of the picture.
#   Shape: ``(pixels,)``: one entry for each pixel of a ``PixelNumbers``.
#   Meaning: the distance in pixels from the center of the picture to the middle of the pixel.
#   Made by: ``polar_chords._geometry``.
CenterDistances = npt.NDArray[np.floating]

# BarColors: the color of each bar.
#   Shape: ``(bars, 3)``: one row for each bar being drawn; red, green, blue.
#   Meaning: the color of the bar as floating point numbers from 0 to 255 (a row of the colormap).
#   Made by: ``polar_chords._frame``.
BarColors = npt.NDArray[np.float32]

# Coverage: how much of each pixel the bars of one layer cover.
#   Shape: ``(height * width,)``: one entry for each pixel of the picture, row by row.
#   Meaning: the total share of the pixel (0 or more; 1 is all of it) covered by the bars of the layer.
#   Made by: ``polar_chords._layer``.
Coverage = npt.NDArray[np.float32]

# PremultipliedColors: the colors of the bars of one layer, already multiplied by how much of each pixel they cover.
#   Shape: ``(height * width, 3)``: one row for each pixel of the picture, row by row; red, green, blue.
#   Meaning: the sum over the bars that touch the pixel of ``coverage * color`` (0 to 255 each channel); added to the
#            background times ``1 - coverage``.
#   Made by: ``polar_chords._layer``.
PremultipliedColors = npt.NDArray[np.float32]

# --- Energy Graphs (feature 048: the recent notes) --------------------------------------------------------------------

# QuasiDecibels: the quasi-decibel value of each note in each analysis window.
#   Shape: ``(windows, 84)``: one row for each analysis window, one column for each of the 84 drawn notes in note order.
#   Meaning: ``20 log10(amplitude) / (20 log10(loudest amplitude of the file))``: 1 for the loudest note of the file,
#            less for fainter notes, never below 0; 0 for a silent note.
#   Made by: ``energy_graphs.quasi_db``.
QuasiDecibels = npt.NDArray[np.float64]

# NeighbourPeaks: which notes are at least as strong as both notes a semitone away.
#   Shape: ``(windows, 84)``: one row for each analysis window looked at (the windows of the picked starts), one column for
#          each of the 84 drawn notes in note order.
#   Meaning: true where the note's strength in the window is not below that of the note a semitone lower or higher (the
#            neighbour rule: a played note leaks into the bins beside it, so only a local peak can be a played note).
#   Made by: ``recent_notes.neighbour_peaks``.
NeighbourPeaks = npt.NDArray[np.bool_]

# StartAmounts: what each note start adds to the recent value of each note.
#   Shape: ``(starts, 84)``: one row for each start of ``StartTimes``, one column for each of the 84 notes in note order.
#   Meaning: the quasi-decibel value (0 to 1) of the note in the window of the start when the note took part in it (its rise at
#            least half of the largest rise of the window, and not weaker than either neighbour: ``NeighbourPeaks``), else 0; the amounts of picks merged into one start are added.
#   Made by: ``recent_notes.start_amounts``.
StartAmounts = npt.NDArray[np.float64]

# RecentValues: the recent value of each note in each frame.
#   Shape: ``(frames, 84)``: one row for each frame, one column for each of the 84 notes in note order.
#   Meaning: the sum of the amounts of the note's starts up to the middle of the frame, each halved for every half-life (seconds)
#            since its start: 0 or more, no upper bound (about 5 for a note started every half-second).
#   Made by: ``recent_notes.note_values``.
RecentValues = npt.NDArray[np.float64]

# WindowEnergy: the harmonic energy of each analysis window.
#   Shape: ``(windows,)``: one entry for each 60 ms analysis window, in time order.
#   Meaning: the sum of the strengths of the 84 notes of the window, in the units of ``NoteStrengths``; 0 or more.
#   Made by: ``recent_notes.window_energy``.
WindowEnergy = npt.NDArray[np.float64]

# SectionBounds: where the sections of the piece begin.
#   Shape: ``(bounds,)``: one entry for each section after the first, in time order.
#   Meaning: the seconds from the start of the file at which the section begins (the beginning of a 60 ms analysis window),
#            strictly increasing; at least 4 s apart and from either end of the file.
#   Made by: ``recent_notes.section_bounds``.
SectionBounds = npt.NDArray[np.float64]

# SectionIndex: the section of the piece that each frame is in.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: whole numbers: 0 for the first section, one more after each boundary (a marked, lasting change of the harmonic energy).
#   Made by: ``recent_notes.frame_sections``.
SectionIndex = npt.NDArray[np.int64]

# PeakReference: the recent value that is drawn in the last color of the colormap, in each frame.
#   Shape: ``(frames,)``: one entry for each frame.
#   Meaning: above 0, in the units of ``RecentValues``: the geometric mean of the peak of the frame's section and the peak of the
#            file (a peak being the 90th percentile of the frames' largest values), smoothed over 1 s at the section boundaries.
#   Made by: ``recent_notes.peak_reference``.
PeakReference = npt.NDArray[np.float64]

# ColorLevels: the place in the colormap of the bar of each note in each frame.
#   Shape: ``(frames, 84)``: one row for each frame, one column for each of the 84 notes in note order (or ``(84,)`` for
#          one frame).
#   Meaning: ``min(value / reference, 1)``: 0 for the first color of the colormap (no recent start), 1 for the last.
#   Made by: ``recent_notes.color_levels``.
ColorLevels = npt.NDArray[np.float64]

# PitchCounts: how many notes of each pitch name took part in each note start, for the signature row of the Energy graphs.
#   Shape: ``(starts, 12)``: one row for each start, in time order, one column for each pitch name from C (0) to B (11).
#   Meaning: the number of the 84 notes of that pitch whose ``StartAmounts`` are above 0 (analysis column ``c`` is pitch
#            ``(c + 9) % 12``, column 0 being A1); whole numbers, 0 or more.
#   Made by: ``key_area.pitch_counts``.
PitchCounts = npt.NDArray[np.float64]

# EnergyNotes: the notes of each window that add energy to the energy row of the Energy graphs.
#   Shape: ``(windows, 84)``: one row for each 60 ms analysis window, one column for each of the 84 notes.
#   Meaning: true for the ``key_area.ENERGY_NOTES`` (5) strongest notes of the window among those above 0 and at least as
#            strong as both notes a semitone away (ties to the lower note); false for the others.
#   Made by: ``key_area.energy_notes``.
EnergyNotes = npt.NDArray[np.bool_]

# PitchEnergy: what each analysis window adds to each pitch name in the energy row of the Energy graphs.
#   Shape: ``(windows, 12)``: one row for each 60 ms analysis window, one column for each pitch name from C (0) to B (11).
#   Meaning: the strengths of the window's ``EnergyNotes`` as shares of the loudest of the 84 notes of the whole file, times the
#            0.06 s the window stands for, summed over the octaves; 0 or more (louder and longer notes add more).
#   Made by: ``key_area.pitch_energy``.
PitchEnergy = npt.NDArray[np.float64]

# KeyVotes: the totals of a row of key bars (feature 049, revision 3).
#   Shape: ``(events, 12)``: what one event adds, or the totals just after each event (a note start for the signature row, an
#          analysis window for the energy row), in time order; or ``(frames, 12)``: at the middle of each frame. One column for
#          each bar from C (0) to B (11): a key signature named by its major key (C for C major and A minor) for the signature
#          row, a pitch name for the energy row.
#   Meaning: signature row: one vote for each note that took part in a start, to every key whose signature holds its pitch;
#            energy row: the ``PitchEnergy``. In the totals each addition is halved every key half-life seconds since its
#            event; 0 or more.
#   Made by: ``key_area.signature_points`` (what each start adds), ``key_area.fade_votes`` (after each event),
#            ``key_area.frame_votes`` (at the frames).
KeyVotes = npt.NDArray[np.float64]

# KeyLevels: the place of each key bar in the colormap.
#   Shape: ``(frames, 12)``: one row for each frame, one column for each bar of the row from C (0) to B (11).
#   Meaning: the bar's ``KeyVotes`` divided by the largest of its row in that frame, 0 (first color) to 1 (last color); all 0
#            without votes.
#   Made by: ``key_area.key_levels``.
KeyLevels = npt.NDArray[np.float64]

# CircleSpeeds: the speed of the rings of Rhythm Circles at each moment.
#   Shape: ``(moments, circles)``: one row for each moment asked about; the columns are the rings in the same order as
#          the ``CircleSeries`` it comes from (4 for the vote rings, 2 for the peak rings).
#   Meaning: revolutions per minute (clockwise positive): the row of ``CircleSeries`` of the latest event (a start or a peak)
#            at or before the moment, or the default speeds before the first event.
#   Made by: ``rhythm_circles.circle_speeds``.
CircleSpeeds = npt.NDArray[np.float64]

# Moments: times of the file to ask about.
#   Shape: ``(moments,)``.
#   Meaning: times in seconds from the start of the file, 0 or more (the middle of each frame is at
#            ``(f + 0.5) / frame rate``).
#   Made by: ``rhythm_circles.rhythm_angles``, ``rhythm_circles._moments``.
Moments = npt.NDArray[np.float64]

# PixelAngles: the direction of each pixel from the center of the picture.
#   Shape: ``(pixels,)``: one entry for each pixel that a ring touches.
#   Meaning: the angle in turns, clockwise from straight up, from 0 (up to 1).
#   Made by: ``rhythm_circles._geometry``.
PixelAngles = npt.NDArray[np.float32]

# ColorList: a list of colors.
#   Shape: ``(n, 3)``: one row for each color (``n`` is stated by each function); red, green, blue.
#   Meaning: each color as floating point numbers from 0 to 255 (rows of the colormap, ready to be blended).
#   Made by: the drawing of each picture (the colors of the rings and of their notches).
ColorList = npt.NDArray[np.float32]

# --- the pictures -----------------------------------------------------------------------------------------------------

# ColorTable: the colors of a colormap.
#   Shape: ``(256, 3)``: one row for each of the 256 steps of the colormap, from its start to its end; the columns are
#          red, green and blue.
#   Meaning: the color of each step, each channel from 0 to 255.
#   Made by: ``colormaps.lookup_table``.
ColorTable = npt.NDArray[np.uint8]

# Pictures: one picture, a frame of the animation.
#   Shape: ``(height, width, 3)``: rows from the top, columns from the left, then red, green and blue (the pictures of
#          the application are 400 rows by 600 columns).
#   Meaning: the color of each pixel, each channel from 0 to 255.
#   Made by: the drawing of each image type (``contour``, ``decay``, ``polar_chords``, ``energy_graphs``,
#            ``chromatic_decay``, ``chromatic_wireframe``, ``rhythm_circles``, ``polychord``, ``spirograph``).
Pictures = npt.NDArray[np.uint8]

# --- Glow and trails (feature 051) -----------------------------------------------------------------------------------

# LineLayer: the lines of one picture drawn on a transparent canvas.
#   Shape: `(height, width, 4)`: rows from the top, columns from the left, then red, green, blue and the coverage.
#   Meaning: the color of the line at each pixel (0 to 255 each channel) and how much of the pixel the lines cover, from 0
#            (nothing drawn: the color does not matter) to 1 (fully covered); float32.
#   Made by: `spirograph._frame` and `polychord._frame` with `transparent=True`.
LineLayer = npt.NDArray[np.float32]

# PictureOffsets: a picture measured from its background color.
#   Shape: `(height, width, 3)`: rows from the top, columns from the left, then red, green and blue.
#   Meaning: each channel of the picture minus the same channel of the background, signed, from -255 to 255 (0 is the
#            background itself); float32. A trail fades toward 0, a glow adds in the direction of the line.
#   Made by: `glow_trails.compose`, `glow_trails.fade` and `glow_trails.glow`.
PictureOffsets = npt.NDArray[np.float32]

# --- Harmonograph ------------------------------------------------------------------------------------------------------

# PixelCoordinates: the pixels of the points of the copies of a Harmonograph curve.
#   Shape: ``(copies, width)``: one row for each copy of the curve, from the largest to the smallest; one column for each point
#          (one point for each column of the picture).
#   Meaning: the column (for x) or the row (for y) of each point, a whole number counted from the left or the top; it may lie
#            outside the picture.
#   Made by: ``harmonograph.curve_points``.
PixelCoordinates = npt.NDArray[np.int32]

# PaintMask: which pixels a Harmonograph curve paints in a frame.
#   Shape: ``(height, width)``: rows from the top, columns from the left.
#   Meaning: True where a pen square of a copy of the curve covers the pixel.
#   Made by: ``harmonograph.Harmonograph.mask``.
PaintMask = npt.NDArray[np.bool_]

# TrailBuffers: the trail buffers of the Harmonograph, used in turn.
#   Shape: ``(buffers, height, width)``: one picture of numbers for each buffer (4 to 8), rows from the top, columns from the left.
#   Meaning: the number of each pixel, 0 to 255, float32: the place in the colormap where it is 1 or more, the background below.
#            A painted pixel gets 256 / buffers plus 0.9 of what the other buffers hold there; every frame, each buffer but the
#            one drawn into keeps 0.9 of its numbers.
#   Made by: ``harmonograph.Harmonograph``.
TrailBuffers = npt.NDArray[np.float32]

# --- Ripples (feature 052) -------------------------------------------------------------------------------------------

# SourcePlaces: where each note's waves start in a Ripples picture.
#   Shape: `(84, 2)`: one row for each of the 84 drawn notes (index 0 to 83, in order of pitch); the columns are x and y.
#   Meaning: the pixel position (x from the left, y from the top) of the note's source: its letter's place on a circle in
#            fifths order (C at the top, then clockwise G, D, A, ...), centered, of radius 0.3 times the smaller side; every
#            octave of a letter has the same place.
#   Made by: `ripples.source_places`.
SourcePlaces = npt.NDArray[np.float64]

# Wavelengths: the wavelength of each note's ripples.
#   Shape: `(84,)`: one value for each of the 84 drawn notes, in order of pitch.
#   Meaning: the distance between two crests in pixels, `height * 0.12 * (1/8) ** (index / 83)`: 48 for the lowest note
#            and 6 for the highest at 400 rows; it falls strictly with the pitch.
#   Made by: `ripples.wavelengths`.
Wavelengths = npt.NDArray[np.float64]

# SteadyValues: the strength of each note's steady wave in each frame.
#   Shape: `(frames, 84)`: one row for each frame; one column for each of the 84 drawn notes, in order of pitch.
#   Meaning: from 0 to 1: the note's value (the square root of its strength over the largest strength of the file) while
#            it is among the held loudest notes of the frame (Number of sources, Extra notes), 0 otherwise.
#   Made by: `ripples.steady_values`.
SteadyValues = npt.NDArray[np.float64]

# RadialProfiles: what each wave source of one frame sends out, by distance.
#   Shape: `(sources, 2048)`: one row for each source drawn in the frame (at most 32); one column for each of 2048
#          distances from 0 to the farthest a wave lives (speed times Ring lifetime), evenly spaced.
#   Meaning: the strength of the source's waves at that distance from it (0 to about 2): its steady wave and its start
#            rings as they were when sent out, faded by their age (the distance over the speed) and soft near the source;
#            float32. The ripples themselves (the sine) are added by the drawing.
#   Made by: `ripples.frame_profiles`.
RadialProfiles = npt.NDArray[np.float32]

# SourceNotes: which note each drawn source of one frame is.
#   Shape: `(sources,)`: one value for each row of the frame's `RadialProfiles`.
#   Meaning: the note index (0 to 83), in increasing order; it gives the source's place and wavelength.
#   Made by: `ripples.frame_profiles`.
SourceNotes = npt.NDArray[np.int64]

# WaveField: the height of the water at each pixel of one Ripples picture.
#   Shape: `(height, width)`: rows from the top, columns from the left.
#   Meaning: the sum of the ripples of every source at the pixel's center, signed (0 is calm water); float32.
#   Made by: `ripples.wave_field` (the CPU drawing; the GPU works it out inside its shader).
WaveField = npt.NDArray[np.float32]

# WaveSlopes: the slope of the water at each pixel of one Ripples picture, for its lighting.
#   Shape: `(height, width, 2)`: rows from the top, columns from the left, then the slope along x and along y.
#   Meaning: the shading slope, with every source's ripples counted as if they had the middle wavelength (so fine ripples
#            are not much shinier than coarse ones); float32.
#   Made by: `ripples.wave_field`.
WaveSlopes = npt.NDArray[np.float32]

# --- Membrane (feature 053) -------------------------------------------------------------------------------------------

# TrainProfiles: what each wave source of one Membrane frame sends out, by distance, as two components.
#   Shape: `(sources, 2, 2048)`: one row for each source drawn in the frame (at most 32); the two components; one column for
#          each of 2048 distances from 0 to speed times Ring lifetime, evenly spaced.
#   Meaning: component 0 multiplies the sine of the crest phase `2 pi (d / wavelength - drift)` and component 1 its cosine,
#            so the phase can change along a train of crests; a steady wave is in component 0 only. Signed, about -2 to 2,
#            already faded by age and soft near the source; float32.
#   Made by: `membrane.frame_profiles`.
TrainProfiles = npt.NDArray[np.float32]

# ImageSources: each letter's wave source and its mirror images across the edges of the Membrane picture.
#   Shape: `(12, 9, 3)`: one row for each letter (A first); the source itself, then its eight images (across the four edges
#          and the four corners); then x, y and the sign.
#   Meaning: the pixel position (y down; an image lies outside the picture) and +1 or -1: what an image sends is the wave
#            reflected by the edges, upside down (-1) after one reflection and the right way up (+1) after two; float32.
#   Made by: `membrane.image_sources`.
ImageSources = npt.NDArray[np.float32]

# ProfileDistances: one value for each distance of a radial profile.
#   Shape: `(2048,)`: the distances from 0 to speed times Ring lifetime, evenly spaced.
#   Meaning: the distances themselves in pixels, or a quantity along them (a train's envelope, its softening 0 to 1, one
#            note's profile before it is stored); float64.
#   Made by: `membrane.frame_profiles`, `membrane.train_limit`.
ProfileDistances = npt.NDArray[np.float64]

# --- the 3D export (feature 045) --------------------------------------------------------------------------------------

# MeshVertices: the points of the mesh of one frame of the 3D export.
#   Shape: ``(points, 6)``: one row for each point; ``points`` is 84 for the contour and 12 times the lines (1 to 12) for
#          Chromatic Wireframe; the columns are x, y, z, red, green, blue.
#   Meaning: x, y and z are the position in grid units (x the column or letter, y the row or the age of the line, z the
#            height scaled to 0 to 12) and red, green and blue the color from 0 to 1; row ``k`` is vertex ``k + 1`` of the
#            OBJ file, the ``k``-th ``v`` line.
#   Made by: ``obj_export.contour_mesh``, ``obj_export.wireframe_mesh``.
MeshVertices = npt.NDArray[np.float64]

# MeshFaces: the four-sided faces of the mesh of one frame of the 3D export.
#   Shape: ``(faces, 4)``: one row for each face; 66 for the contour, ``11 * (lines - 1)`` for Chromatic Wireframe; the
#          columns are the four corners.
#   Meaning: the numbers of the four corner points, counted from 1 as in OBJ files (row ``k`` of ``MeshVertices`` is point
#            ``k + 1``), in the order round the face, counterclockwise seen from +Z.
#   Made by: ``obj_export.contour_mesh``, ``obj_export.wireframe_mesh``.
MeshFaces = npt.NDArray[np.intp]

# LetterAmplitudes: the amplitude of the sine of each letter of Chromatic Wireframe.
#   Shape: ``(frames, 12)``: one row for each frame; one column for each of the 12 letters in the order of the letters (A
#          first); the shape of the ``CirclePoints`` it is made from.
#   Meaning: the radius of the letter's circle as a share of the full radius, from 1/12 (0 points) to 1 (24 points or
#            more): the amplitude of the letter's wave in the picture, and the height of its point in the 3D export.
#   Made by: ``obj_export.amplitude_share``.
LetterAmplitudes = npt.NDArray[np.float64]

# --- Music Character (feature 054) -----------------------------------------------------------------------------------

# HeldEnergy: the energy of the held notes and of all the notes of each analysis window.
#   Shape: ``(windows, 2)``: one row for each 60 ms analysis window, in time order; column 0 the held notes, column 1 all 84
#          notes.
#   Meaning: the sum of the squared strengths (units of ``NoteStrengths`` squared), 0 or more. A held note is a semitone peak
#            (stronger than both neighbours, at least a tenth of the window's strongest note) for at least 5 windows in a row
#            (300 ms) whose run began with a rise.
#   Made by: ``music_character.held_energy``.
HeldEnergy = npt.NDArray[np.float64]

# PowerSpectra: the short-time power spectra of the mean of the two channels.
#   Shape: ``(bins, hops)``: one row for each frequency bin from 40 Hz to 16 kHz, one column for each hop (a spectrum of 46 ms
#          every quarter of that, about 11.6 ms).
#   Meaning: the power of each bin (the squared magnitude of the short-time Fourier transform of the samples at full scale 1),
#            0 or more; float32.
#   Made by: ``music_character.power_spectra``.
PowerSpectra = npt.NDArray[np.float32]

# PercussiveMask: the percussive share of each bin of the power spectra.
#   Shape: ``(bins, hops)``: the shape of the ``PowerSpectra`` it is made from.
#   Meaning: ``Pp^2 / (H^2 + Pp^2)`` with ``H`` the median of the power over 17 hops in time and ``Pp`` over 17 bins in frequency:
#            0 (held in time: harmonic) to 1 (spread across frequency: percussive); float32.
#   Made by: ``music_character.percussive_mask``.
PercussiveMask = npt.NDArray[np.float32]

# HopTimes: when each hop of the power spectra is.
#   Shape: ``(hops,)``: one entry for each column of the ``PowerSpectra``.
#   Meaning: the time in seconds of the middle of the hop's spectrum, from the start of the file; increasing.
#   Made by: ``music_character.power_spectra``.
HopTimes = npt.NDArray[np.float64]

# BurstEnergy: the percussive burst energy and all the spectrum energy of each analysis window.
#   Shape: ``(windows, 2)``: one row for each 60 ms analysis window, in time order; column 0 the bursts, column 1 all the power.
#   Meaning: sums of power over the hops whose middle falls in the window (units of ``PowerSpectra``), 0 or more. A burst is the
#            percussive level (the power times the ``PercussiveMask``, summed over the bins) above 1.5 times its minimum over
#            1.5 s: what dies away.
#   Made by: ``music_character.burst_energy``.
BurstEnergy = npt.NDArray[np.float64]

# BeatFit: how well the music around each moment fits its rhythm reading (feature 055).
#   Shape: ``(windows,)``: one entry for each 60 ms analysis window (window ``k`` at ``(k + 1) x 60 ms``).
#   Meaning: the median of the clean ``ReadingFits`` (``RhythmReading.clean_fits``, revision 1) over twice the Response time
#            either side of the window (linearly interpolated between the moments): about 0.4 for free time or speech, 0.75 to 2 for
#            music with a steady beat; any number (Music Character scales it from 0.52 to 0.67).
#   Made by: ``rhythm_templates.rhythmic_fit``.
BeatFit = npt.NDArray[np.float64]

# CharacterShares: the three raw measures of Music Character before their scales.
#   Shape: ``(windows, 3)``: one row for each 60 ms analysis window; the columns are the held share, the burst share and the
#          beat fit.
#   Meaning: the held energy over all the note energy and the burst energy over all the spectrum energy, each summed over the
#            response time with linearly falling weights, and the ``BeatFit``; each from 0 to 1.
#   Made by: ``music_character.character_shares``.
CharacterShares = npt.NDArray[np.float64]

# CharacterLevels: how tonal, percussive and rhythmic the music is.
#   Shape: ``(windows, 3)`` (one row for each 60 ms analysis window) or ``(frames, 3)`` (one row for each frame, at its
#          middle); the columns are Tonal, Percussive and Rhythmic.
#   Meaning: each ``CharacterShares`` column on its fixed scale, from 0 (not at all) to 1 (strongly): the colormap row of a bar
#            is ``rint(level x 255)``.
#   Made by: ``music_character.character_levels`` (the windows), ``music_character.frame_levels`` (the frames).
CharacterLevels = npt.NDArray[np.float64]

# --- Rhythm templates (feature 055) -----------------------------------------------------------------------------------

# StartAccents: how strongly each start of a voice begins.
#   Shape: ``(starts,)``: one entry for each start of the voice (or each flux peak of a band), in time order.
#   Meaning: the voice's rise at the start over the voice's median rise, clipped to 4, square-rooted (0 to 2; 1 is a typical
#            start); for a start added from the flux, its flux over the band's median peak, the same way. For a flux peak alone,
#            its flux over the largest flux within 1 s (0.1 to 1).
#   Made by: ``voice_starts.voice_starts`` (the voices), ``voice_starts.flux_peaks`` (the peaks).
StartAccents = npt.NDArray[np.float64]

# StartRepeats: whether each start of a voice repeats a recent note.
#   Shape: ``(starts,)``: one entry for each start of the voice, in time order.
#   Meaning: true when the start's note was heard in the same voice within 2.5 s before it; never for a start added from the flux.
#   Made by: ``voice_starts.voice_starts``.
StartRepeats = npt.NDArray[np.bool_]

# StartNotes: the note of each start of a voice.
#   Shape: ``(starts,)``: one entry for each start of the voice, in time order.
#   Meaning: the analysis column (0 = A1, 55 Hz, up to 83) of the voice's note that rose most at the start (for an added start, the
#            voice's strongest note in the window after it), or -1 when none rose.
#   Made by: ``voice_starts.voice_starts``.
StartNotes = npt.NDArray[np.int64]

# BandFlux: the spectral flux of the mix in four bands.
#   Shape: ``(flux_frames, 4)``: one row for each flux frame after the first (2048 samples every 256); the columns are the bands
#          all (30 to 8000 Hz), bass (52 to 155 Hz), middle (155 to 605 Hz) and top (605 to 8000 Hz).
#   Meaning: the sum over the band's frequencies of how much the log-compressed magnitude ``log(1 + 1000 x |X| / max |X|)`` rose
#            since the frame before, never below 0; no unit.
#   Made by: ``voice_starts.band_flux``.
BandFlux = npt.NDArray[np.float64]

# FluxTimes: when each flux frame is.
#   Shape: ``(flux_frames,)``: one entry for each row of ``BandFlux``.
#   Meaning: seconds from the start of the file of the middle of the frame, increasing (5.8 ms apart at 44.1 kHz).
#   Made by: ``voice_starts.band_flux``.
FluxTimes = npt.NDArray[np.float64]

# ReadingTempos: the tempo of the rhythm reading at each moment.
#   Shape: ``(moments,)``: one entry for each moment, 0.5 s apart from 0.
#   Meaning: beats per minute of the path's hypothesis, from 60 to 180 (``60 x 2^(0.015 k)``).
#   Made by: ``rhythm_templates.rhythm_reading``.
ReadingTempos = npt.NDArray[np.float64]

# ReadingMeters: the beat division of the rhythm reading at each moment.
#   Shape: ``(moments,)``: one entry for each moment.
#   Meaning: 2 (the beat divided in 2, straight or swung) or 3 (divided in 3).
#   Made by: ``rhythm_templates.rhythm_reading``.
ReadingMeters = npt.NDArray[np.int64]

# ReadingSwings: where the second eighth falls in the rhythm reading at each moment.
#   Shape: ``(moments,)``: one entry for each moment.
#   Meaning: the share of the beat at which the second eighth falls, 0.5 (straight), 0.58 or 0.63 (swung); 0 when the beat is
#            divided in 3.
#   Made by: ``rhythm_templates.rhythm_reading``.
ReadingSwings = npt.NDArray[np.float64]

# ReadingBars: the beats in a bar of the rhythm reading at each moment.
#   Shape: ``(moments,)``: one entry for each moment.
#   Meaning: 2, 3 or 4 beats.
#   Made by: ``rhythm_templates.rhythm_reading``.
ReadingBars = npt.NDArray[np.int64]

# ReadingFits: how well the music around each moment fits a rhythm hypothesis.
#   Shape: ``(moments,)``: one entry for each moment.
#   Meaning: the score of a hypothesis (in a ``RhythmReading``, the path's): the weighted values of the starts on its grid less what
#            randomly placed starts would earn, less the cost of the empty beats, plus the downbeat accents and the triplet figure, over
#            the starts' total weight, less the tempo and feel preference, plus the bar repetition; 0 where no start is within 3 s.
#            About 0.3 for free time or speech, 0.6 to 1.5 for music with a steady beat; with the clean starts (``clean_fits``,
#            revision 1: no flux starts added in the bass) about 0.4 and 0.75 to 2. Also one moment's bar-repetition contrast.
#   Made by: ``rhythm_templates.rhythm_reading`` (and ``rhythm_templates._contrast_at`` for a contrast).
ReadingFits = npt.NDArray[np.float64]

# MomentFlags: which moments of the rhythm reading have starts near them.
#   Shape: ``(moments,)``: one entry for each moment.
#   Meaning: true where a start of any voice is within 3 s (the starts' weight at the moment is above 0).
#   Made by: ``rhythm_templates.template_scores``.
MomentFlags = npt.NDArray[np.bool_]

# DownbeatTimes: the downbeats of the rhythm reading.
#   Shape: ``(downbeats,)``: one entry for each downbeat, in time order.
#   Meaning: seconds from the start of the file, strictly increasing, at least half a bar apart: where the path's hypotheses place
#            the first beat of a bar, with long gaps (silences) filled at the bar length before them.
#   Made by: ``rhythm_templates.place_downbeats``.
DownbeatTimes = npt.NDArray[np.float64]

# TemplateScores: the score of every rhythm hypothesis at every moment.
#   Shape: ``(moments, 1272)``: one row for each moment; the columns are ``rhythm_templates.HYPOTHESES``: 106 tempos x 4 feels x
#          3 bars, tempo-major, then feel, then bar.
#   Meaning: the ``ReadingFits`` of each hypothesis (0 for every hypothesis at a moment with no start near it).
#   Made by: ``rhythm_templates.template_scores``.
TemplateScores = npt.NDArray[np.float64]

# TemplatePhases: where the grid of each scored hypothesis lies.
#   Shape: ``(moments, 1272, 2)``: as ``TemplateScores``; the last axis is the phase and the downbeat offset.
#   Meaning: the phase, the share of a beat by which the grid's beats are shifted from 0 s (0 to 1), and the offset, the beat (0 to
#            bar - 1) counted from that phase that is the downbeat, of the best of each score: the downbeats are at
#            ``(phase + offset + k x bar) x 60 / tempo`` seconds.
#   Made by: ``rhythm_templates.template_scores``.
TemplatePhases = npt.NDArray[np.float64]

# RepeatContrast: how alike the pattern of note rises is to itself a lag later.
#   Shape: ``(moments, lags + 1)``: one row for each moment of the rhythm reading; column ``k`` is a lag of ``k`` 60 ms windows
#          (0 to 145; column 0 is 0).
#   Meaning: the cosine of the square-rooted note rises of the windows around the moment and of the windows a lag later, each pair
#            counted at its middle and weighted by the moment's triangle of 3 s: 1 when the pattern recurs exactly at that lag.
#   Made by: ``rhythm_templates.repetition``.
RepeatContrast = npt.NDArray[np.float64]
