"""The kinds of picture a frame can be drawn as.

``contour`` is the grid of note values (12 x 7) drawn as a filled contour map. It is drawn by ``contour.py``, because it
needs matplotlib's drawing; this module stays pure Python and only lists its name. ``decay`` has a circle for each of
the 84 notes on the 12 x 7 grid (``note_grid.py``), each one flat disc that keeps points from frame to frame, charged by
the loudest notes and spreading into its neighbours as time passes (``decay.py``). ``decay-exp`` is ``decay`` with the
points gained and lost along an exponential curve (``decay_exp.py``). ``polar-chords`` is a polar bar graph of the
loudest notes (clockwise) and the chord of the frame (counterclockwise) (``polar_chords.py``). ``energy-graphs`` is the
recent notes as 84 piano-key boxes in two rows seen in three dimensions, each colored by how strongly and how often its
note started lately, fading with a half-life (``recent_notes.py``, ``energy_graphs.py``, feature 048), with under it two sets
of 12 bars for the suspected key area: the key signatures voted by the notes that start, and the energy of the pitch names
(``key_area.py``, feature 049, revision 3).
``chromatic-decay`` is ``decay-exp`` for the 12
chromatic tones only: 12 circles on a ring in circle-of-fifths order, charged by the loudest octave of each letter,
whose points decay to the letters 5 and 7 above (``chromatic_decay.py``). ``rhythm-circles`` is six concentric notched
rings that turn with the tempo of the rhythm reading, a bar circle at the top at every downbeat, the tempo of the latest local peak and the
rates of change of the three (``rhythm_circles.py``; the reading matches the starts of the voices against rhythmic grids:
``voice_starts.py``, ``rhythm_templates.py``, feature 055). ``chromatic-wireframe`` draws the points of ``chromatic-decay`` as a ridge plot in
three dimensions: one line for each frame across the 12 letters, the newest in front, each in the color of its place in
the beat (``chromatic_wireframe.py``). ``polychord`` draws the loudest notes of each frame as a chain of tapering links
that starts at the center and bends by the circle of fifths, repeated as copies turned 30 degrees (as many as the beat
says), the whole picture turning, every link in one color taken from the current tempo (``polychord.py``). ``polycurve`` is ``polychord`` with each link
drawn as a smooth curve through the corners of the links (``polycurve.py``). ``spirograph``
draws the loudest notes of the last few frames as spirograph curves, a circle rolling inside a circle, one curve for each
note of each frame (their value and place in the pitch range set its size, loops and one of 13 colors), on black
(``spirograph.py``). ``ripples`` (feature 052) draws the notes as wave sources on water, each at its letter's place on the circle of
fifths with a wavelength set by its pitch: a note start sends out a ring, the held loudest notes keep a gentle steady wave, the rings
interfere and fade, and the water is colored by the colormap and lit from the upper left; the first type drawn on the graphics card
(``ripples.py``, ``ripple_gpu.py``). ``membrane`` (feature 053) is the same sources and steady waves on a struck drumhead: a note
start sends out a widening train of crests (long crests ahead, fine ones behind), and every wave reflects upside down off the edges
of the picture, which is the whole drumhead (``membrane.py``, ``membrane_gpu.py``). ``music-character`` (feature 054) is three
bars for how tonal, percussive and rhythmic the music is at each moment, each colored by the colormap from its start (not at all) to
its end (strongly) (``music_character.py``). ``harmonograph`` is a harmonograph: a curve drawn by two pendulums for each
axis, tuned by the two leading pitch names of the tonal centre and the two leading key signatures of the key area, swelling with
the beat and leaving a fading trail through a ring of 4 to 8 buffers (``harmonograph.py``). ``sandbox`` is a place to try out graphs: it is handed the note values, the
recent-note data, the local peaks, the beat and the Rhythm Circles angles, and draws only the background until its
``draw_frame()`` is filled in (``sandbox.py``); nothing else depends on it. (Tiles,
blended tiles, circles, circles paint and concentric, the first five kinds of picture, were removed in feature 040.)

No data processing: this module only holds the names of the sixteen kinds of picture (``IMAGE_TYPES``), the default and
the check of a name; the map of how each kind is made from an uploaded file is the pipeline overview below.

Pipeline overview:
    How a job makes the frames of every image type, in order (``routers/jobs.py`` ``create_job()`` and
    ``frame_rendering.write_frames()``). The first steps are the same for every type; MEASURE is done only by the types
    marked below; DRAW is each type's own. Each step names the function and the data after it (the names of the arrays
    are in ``array_types.py``; ``windows`` are the frequency buffers (the analysis windows) of the audio, one every 60
    ms whatever the frame rate, ``frames`` the pictures of the animation, which is 1 to 60 a second).

    READ     - ``note_analysis.read_wav()`` - two ``RawSamples`` ``(samples,)`` (left and right channel) and the
               file's sample rate.
    ANALYZE  - ``note_analysis.analyze_channels()`` with the step of ``buffer_interval.buffer_step()`` (60 ms of the
               file's sample rate, fixed since feature 043) - ``NoteStrengths`` ``(windows, 88)``: the strength of each of
               the 88 notes in each analysis window, B-weighted (the ear's sensitivity: about -10.7 dB at A1, 0 dB
               around A5 to A6; feature 048's revision), so every picture and measurement below reads weighted strengths.
    FLOOR    - ``noise_floor.floor_analysis()`` - ``NoteStrengths`` ``(windows, 88)``: a strength below a thousandth
               of the loudest of the file is 0.
    MEASURE  - only for some types, one of three measurements (all use the two channels of the file or the analysis,
               never the picture):
               * BEAT: ``local_peaks.measure_local_peaks()`` then ``LocalPeaks.frame_positions()`` - ``BeatPositions``
                 ``(frames,)``: the place of each frame in the local energy peak, 0 to 1. Done before AVERAGE.
               * RHYTHM: ``local_peaks.measure_local_peaks()`` then ``rhythm_circles.rhythm_angles()`` (which asks
                 ``rhythm_templates.rhythm_reading()`` for the rhythm: the starts of the low, middle and high voices of the 60 ms ANALYZE
                 windows and the two channels (``voice_starts``), matched against the grids of every tempo, beat division and bar, the
                 best path and its downbeats, feature 055; then ``tempo_series()`` and ``bar_series()``) -
                 ``CircleAngles`` ``(frames, 6)``: the angle of each ring in each frame. Needs only the ANALYZE windows and the two
                 channels (the reading does not depend on the frame rate).
               * ENERGY: ``recent_notes.recent_note_data()`` (the starts of the notes and the trills of
                 ``note_onsets.start_moments()``, the rise of each note ``note_onsets.note_rises()``, then
                 ``start_amounts()``, ``note_values()``, ``window_energy()``, ``section_bounds()``,
                 ``frame_sections()``, ``peak_reference()``, ``color_levels()`` and, for the key areas, ``key_area.key_area_data()``:
                 ``pitch_counts()``, ``signature_points()``, ``energy_notes()``, ``pitch_energy()``, ``fade_votes()``,
                 ``frame_votes()``, ``key_levels()``) - a ``RecentNoteData``: ``RecentValues`` ``(frames, 84)``,
                 ``PeakReference`` ``(frames,)``, ``ColorLevels`` ``(frames, 84)`` and a ``KeyAreaData`` (``KeyVotes``
                 ``(frames, 12)`` and ``KeyLevels`` ``(frames, 12)`` for the signature and the energy rows). Needs the
                 ANALYZE windows and the two channels, the
                 Decay half-life and the Key half-life; made in the same call as AVERAGE, right after it.
               * STARTS (feature 052): ``ripples.ripple_starts()`` (the starts of ``note_onsets.start_moments()``, the rise of each note
                 ``note_onsets.note_rises()``, then ``recent_notes.start_amounts()``) - a ``RippleStarts``: ``StartTimes`` ``(starts,)``
                 and ``StartAmounts`` ``(starts, 84)``. Needs the ANALYZE windows and the two channels. Ripples and Membrane.
               * CHARACTER (feature 054): ``music_character.music_character_data()`` (the held notes of the ANALYZE windows, the
                 percussive bursts of a short-time spectrum of the two channels, and the fit of ``rhythm_templates.rhythm_reading()``,
                 feature 055) - a ``MusicCharacterData``: ``CharacterLevels`` ``(frames, 3)``. Needs the ANALYZE windows, the two
                 channels and the Response time. Music Character.
               * KEY (harmonograph): ``recent_notes.key_areas()`` - only the ``KeyAreaData`` of ENERGY (the starts, their
                 amounts and ``key_area.key_area_data()``), with the Key half-life for the signature row and the Tone half-life
                 for the energy row; with BEAT, a ``harmonograph.HarmonographData``.
               * ALL (sandbox): the local peaks once (``local_peaks.measure_local_peaks()``), then BEAT and RHYTHM from them
                 and ENERGY - a ``sandbox.SandboxData``.
    AVERAGE  - ``frame_rendering.average_frames()`` - ``NoteStrengths`` ``(frames, 88)``: the mean of the windows each
               frame owns (the windows that start in its period; the latest earlier window when none does). This is
               the only smoothing of the note data: the frame rate decides how many windows each frame averages, and
               the frames are not blended with each other. Energy Graphs and Rhythm Circles draw from their
               measurement and do not draw from these values (Rhythm Circles finds the starts of its voted
               tempos in the windows and on the waveform, before averaging).
    DRAW     - the type's own stages (below) - ``Pictures`` ``(height, width, 3)`` for each frame, 400 rows by 600
               columns.
               Every type but the contour draws on a background: the colormap's middle color (decay, decay-exp,
               chromatic-decay, polar-chords, rhythm-circles), black (chromatic-wireframe, polychord, polycurve, spirograph, music-character) or dark grey
               (energy-graphs); the Background setting (feature 050, ``background.background_color()``) replaces it with
               the picked color. The contour has no background (its colors fill the whole picture) and ignores it.
               Polychord, polycurve and spirograph (feature 051, `glow_trails.write_glow_frames()`) can lay each picture over the
               faded pictures before it (Trail length, seconds) and give the lines a soft halo (Glow, percent).
    SAVE     - each picture is written as ``frame_<index>.png`` (a few threads, ``frame_saving.SAVE_WORKERS``) and
               ``render.json`` records the frame rate; the job answers with the settings used and the address of the
               frames.
    contour (default) - MEASURE: BEAT only when Beat coloring is on, else none. Settings that apply: Threshold, Notes,
    Oversampling, Interpolate, Gaussian smoothing, Wave count, Export 3D files.
      DRAW:
        1. ``note_selection.spread_notes()`` (Notes) - ``NoteStrengths`` ``(frames, 84)``: only the loudest notes of
           the file, spread over the 84 places.
        2. ``resolution.interpolate_grid()`` (Oversampling) - ``GridValues`` ``(frames, 7r * 12r)``: the grid made
           finer.
        3. ``frame_rendering.hidden_below()`` (Threshold) - faint values set to 0.
        4. ``frame_interpolation.key_frames()`` (Interpolate) - which frames are drawn from the music.
        5. ``contour.write_contour_frames()`` - for each drawn frame: ``FrameGrid`` ``(7r, 12r)``,
           ``contour.directionalSmoothing()``, with a beat above 0 multiplied by ``beat_wave.wave_modifier()``, then
           ``contourf``: ``Pictures``.
        6. ``gaussian.blur_frames()`` (Gaussian smoothing) - the drawn frames blurred.
        7. ``frame_interpolation.write_interpolated_frames()`` - the in-between frames made from their drawn
           neighbours.
      EXPORT (only with Export 3D files, after DRAW, feature 045):
        8. ``obj_export.write_contour_obj()`` - the 12 x 7 notes (Notes and Threshold applied, no Oversampling): for
           each frame ``contour.smoothed_grid()`` (``FrameGrid`` ``(7, 12)``), with a beat above 0 multiplied by
           ``beat_wave.wave_modifier()``, then ``obj_export.contour_mesh()`` (``MeshVertices`` ``(84, 6)``,
           ``MeshFaces`` ``(66, 4)``) and ``obj_export.format_obj()``: ``frame_<index>.obj`` in the ``obj`` folder.
    decay - MEASURE: BEAT. Settings that apply: Decay rate, the four decay amounts, Note layout, Extra notes (k).
      DRAW:
        1. ``decay.circle_points()`` - ``CirclePoints`` ``(frames, 84)``: it first asks ``decay.gains()`` for
           ``PointGains`` ``(frames, 84)`` (the five loudest notes of each frame, chosen by ``held_notes.hold_loudest()``:
           ``LoudestIndices`` ``(frames, 5)``, a note that was among them in the frame before keeping its place while it
           is among the loudest 5 + k, gain 24, 20, 16, 12 and 8 points plus the beat bonus) and ``note_layout.arrange_notes()`` (Note layout) to put them in cell order, then for each
           frame adds the gains and calls ``decay.decay_step()`` as often as the decay rate says.
        2. ``decay.write_decay_frames()`` - ``decay._geometry()`` once, then ``decay._frame()`` for each frame:
           ``Pictures``.
    decay-exp - MEASURE: BEAT. Settings that apply: Decay rate, Note layout, Extra notes (k) (the decay amounts are not used).
      DRAW: as decay, with 1. ``decay_exp.circle_points()`` (which runs ``decay_exp._simulate()``: the gains of
            ``decay.gains()``, with its held notes, each cut to ``g * exp(-g / taper)``, then ``decay_exp.decay_exp_step()``, in which a
            circle gives ``sin(pi / 2 * p / 64) ** 2`` to each neighbour per frame, and at the end of each frame the
            taper of the next one from ``decay_exp.next_taper()``, moving between 8 and 12); the drawing is
            ``decay.write_decay_frames()``.
    polar-chords - MEASURE: BEAT. Settings that apply: Notes shown, Note layout, Extra notes (k).
      DRAW:
        1. ``polar_chords.polar_bars()`` - the arc of each of the loudest notes (``BarArcs`` ``(frames, count)``, the notes
           chosen by ``held_notes.hold_loudest()``: ``LoudestIndices`` ``(frames, count)``); a bar jumps to a new note,
           it does not move toward it.
        2. ``chords.measure_chords()`` - the chord of each frame: ``ChordPlaces`` ``(frames,)``.
        3. ``polar_chords.write_polar_frames()`` - ``polar_chords._geometry()`` once, then ``polar_chords._frame()``
           for each frame: ``Pictures``.
    energy-graphs - MEASURE: ENERGY (no beat). Settings that apply: Decay half-life (0.25 to 10 s, default 2.5), Key
      half-life (1 to 60 s, default 16), the colormap.
      DRAW: ``energy_graphs.write_energy_frames()`` - makes the layout of the 84 keyboard boxes and the two sets of 12 key
            boxes and the background once (``_Layout``, ``_background()``), then ``energy_graphs._frame()`` for each
            frame: the side, front and top of each box in the colors of its ``ColorLevels`` ``(84,)``, back row first,
            then the strip from its two ``KeyLevels`` ``(12,)``: ``Pictures``.
    chromatic-decay - MEASURE: BEAT. Settings that apply: Threshold, Decay rate (whole numbers 1 to 10), Extra notes (k).
      DRAW:
        1. ``chromatic_decay.circle_points()`` - ``CirclePoints`` ``(frames, 12)``:
           ``chromatic_decay.apply_threshold()``, then the gains (``chromatic_decay._raw_gains()``, which uses
           ``chromatic_decay.letter_energies()``: ``LetterEnergies`` ``(frames, 12)``, and chooses the five loudest
           letters with ``held_notes.hold_loudest()``: ``LoudestIndices`` ``(frames, 5)``), then for each frame the cut
           gains and ``chromatic_decay.chromatic_step()``.
        2. ``chromatic_decay.write_chromatic_frames()`` - the target of the beat (``ring_levels()``,
           ``ring_colors_of()``), then ``chromatic_decay._frame()`` for each frame: the 12 circles on a ring in
           circle-of-fifths order: ``Pictures``.
    rhythm-circles - MEASURE: RHYTHM (no beat; the local peaks for the two inner rings, the rhythm reading for the four outer ones). Settings
      that apply: Minimum distance (the peaks), the colormap, the background; Extra notes (k) plays no part, and a Vote limit that is still sent
      is ignored (feature 055 removed it).
      DRAW:
        1. ``rhythm_templates.rhythm_reading()`` - a ``RhythmReading``: the trills (``trills.find_trills()`` - ``TrillSpans``
           ``(spans, 3)``) and the rises (``note_onsets.note_rises()`` - ``NoteRises`` ``(windows, 84)``); the starts of the voices
           (``voice_starts.starts_from_rises()``: per register ``StartTimes``, ``StartAccents``, ``StartRepeats``, ``StartNotes``
           ``(starts,)``, with the flux starts of ``BandFlux`` ``(flux_frames, 4)``); the bar repetition (``repetition()`` -
           ``RepeatContrast`` ``(moments, lags + 1)``); the scores (``template_scores()`` - ``TemplateScores`` ``(moments, 1272)``,
           ``TemplatePhases`` ``(moments, 1272, 2)``); the path (``best_path()`` - ``Indices`` ``(moments,)``); the downbeats
           (``place_downbeats()`` - ``DownbeatTimes`` ``(downbeats,)``). Then ``rhythm_circles.tempo_series()`` - ``CircleSeries``
           ``(events, 2)``, ``rhythm_circles.bar_series()`` - ``CircleSeries`` ``(events, 2)`` and ``rhythm_circles.peak_series()`` -
           ``CircleSeries`` ``(peaks, 2)``; each pair turned into angles by ``rhythm_circles.circle_angles()`` and joined:
           ``CircleAngles`` ``(frames, 6)`` (tempo, its rate, bar, its rate, peak, its rate).
        2. ``rhythm_circles.write_rhythm_frames()`` - ``rhythm_circles.ring_colors_rows()`` and
           ``rhythm_circles._geometry()`` once, then ``rhythm_circles._frame()`` for each frame: six rings with a
           notch turned by ``CircleAngles``: ``Pictures``.
    chromatic-wireframe - MEASURE: BEAT. Settings that apply: Threshold, Decay rate (whole numbers 1 to 10), Extra notes (k), Export 3D files.
      DRAW:
        1. ``chromatic_decay.circle_points()`` - as chromatic-decay: ``CirclePoints`` ``(frames, 12)``.
        2. ``chromatic_wireframe.write_wireframe_frames()`` - ``chromatic_wireframe.line_colors()`` (``LineColors``
           ``(frames, 3)``), the line of each frame (``chromatic_wireframe.line_heights()``, which uses ``line_sums()``
           and ``line_angles()``: ``LineHeights`` ``(frames, n)``), then ``chromatic_wireframe._frame()`` for each
           frame: the lines of the frame and the frames before it, oldest first: ``Pictures``.
      EXPORT (only with Export 3D files, after DRAW, feature 045):
        3. ``obj_export.write_wireframe_obj()`` - from the same ``CirclePoints`` and ``chromatic_wireframe.line_colors()``:
           ``obj_export.amplitude_share()`` (``LetterAmplitudes`` ``(frames, 12)``), then for each frame
           ``obj_export.wireframe_mesh()`` (the frame and the 11 before it: ``MeshVertices`` ``(12 * lines, 6)``,
           ``MeshFaces`` ``(11 * (lines - 1), 4)``) and ``obj_export.format_obj()``: ``frame_<index>.obj`` in the
           ``obj`` folder.
    polychord - MEASURE: BEAT and the tempo, from one measurement of the local peaks (``frame_tempos()``). Settings that
    apply: Number of notes, Copies (minimum), Copies (maximum), Rotation, Extra notes (k).
      DRAW:
        1. ``polychord.loudest_letters()`` - ``LoudLetters`` ``(frames, count)``: the letter of each of the loudest
           notes of each frame (chosen by ``held_notes.hold_loudest()``: ``LoudestIndices`` ``(frames, count)``), loudest
           first, -1 where fewer sound.
        2. ``polychord.link_turns()`` - ``LinkTurns`` ``(frames, count)``: 22.5 degrees for every step of a fifth from the
           previous link's letter.
        3. ``polychord.copy_counts()`` (which uses ``chromatic_decay.beat_distances()``) - ``CopyCounts`` ``(frames,)``:
           from the minimum number of copies at the bottom of the beat to the maximum at its top.
        4. ``polychord.start_angles()`` and ``polychord.tempo_colors()`` - ``StartAngles`` ``(frames,)`` and
           ``FigureColors`` ``(frames, 3)``: the rotation times the time of the frame, and one color from the tempo.
        5. ``polychord.write_polychord_frames()`` - ``polychord._frame()`` for each frame, with the pieces of every copy
           from ``polychord.figure_segments()`` (``LinkSegments`` ``(segments, 2, 2)``, ``LinkWidths``
           ``(segments,)``) in one ``LineCollection``: ``Pictures``.
    polycurve - MEASURE: as polychord (BEAT and the tempo). Settings that apply: Polychord's (Number of notes, Copies (minimum),
    Copies (maximum), Rotation), Extra notes (k), the background, Glow and Trail length.
      DRAW: as polychord, steps 1 to 4; then
        5. ``polycurve.write_polycurve_frames()`` - ``polychord.write_polychord_frames()`` with the pieces of every copy from
           ``polycurve.curve_segments()``: the knots and control points of ``polycurve.knot_handles()`` (``KnotAngles``
           ``(copies, links + 1)``, ``HandleLengths`` ``(links + 1,)``), each link a cubic Bezier curve cut into 12 pieces
           (``LinkSegments`` ``(segments, 2, 2)``, ``LinkWidths`` ``(segments,)``), drawn by ``polychord._frame()``: ``Pictures``.
    spirograph - MEASURE: the beat (``local_peaks.measure_local_peaks()`` with ``frame_positions()``: ``BeatPositions`` ``(frames,)``),
    no tempo. Settings that apply: Number of notes (5 to 12), History length (5 to 12), History fade (0.4 to 0.85), Extra notes (k),
    Minimum distance (the peaks of the beat).
      DRAW:
        1. ``spirograph.tracked_notes()`` - ``TrackedValues`` ``(frames, count)`` and ``LoudestIndices`` ``(frames, count)``:
           the value (0 to 1: the square root of the strength over the largest of the file) and the index (0 to 83) of each of the loudest notes of
           each frame (chosen by ``held_notes.hold_loudest()``), loudest first; one frame's row is a history entry.
        2. ``spirograph.peak_percents()`` - ``PeakPercents`` ``(frames,)``: ``1 - chromatic_decay.beat_distances()``, 1 at the top
           of the local energy peak, 0 at the bottom (1 for every frame when there is no beat).
        3. ``spirograph.reduced_colors()`` - ``ReducedColors`` ``(13, 3)``: 13 colors of the colormap at ``sqrt(k / 12) * 256``.
        4. ``spirograph.file_extent()`` then ``spirograph.pixels_per_unit()`` - the farthest any curve reaches in the whole
           file (with the big circle's radius of its frame), and the one scale (pixels a unit) that makes it fill the room
           (``spirograph.full_radius()``).
        5. ``spirograph.write_spirograph_frames()`` - for each frame ``spirograph.window_curves()`` (the last History length
           entries, oldest first, each entry's values multiplied by the History fade once for every frame it is older,
           the notes whose value is above 0, each made by ``spirograph.spiro_curves()`` with the turns and the big circle's
           radius of its own entry's ``PeakPercents``: ``SpiroCurves`` ``(curves, 1000, 2)``, with ``ColorNumbers`` ``(curves,)``
           from ``spirograph.color_numbers()`` and ``CurveWidths`` ``(curves,)``),
           then ``spirograph._frame()``: all the curves in one ``LineCollection`` on black: ``Pictures``.
    ripples - MEASURE: STARTS (no beat). Settings that apply: Number of sources (1 to 12), Ring lifetime (1 to 8 s), Extra notes (k),
    the colormap. No background (the water fills the picture), no glow or trails.
      DRAW:
        1. ``ripples.steady_values()`` - ``SteadyValues`` ``(frames, 84)``: the value of each of the held loudest notes of each frame
           (``held_notes.hold_loudest()``: ``LoudestIndices`` ``(frames, sources)``), 0 for the other notes.
        2. ``ripples.source_places()`` and ``ripples.wavelengths()`` - ``SourcePlaces`` ``(84, 2)`` and ``Wavelengths`` ``(84,)``.
        3. ``ripples.write_ripples_frames()`` - for each frame ``ripples.frame_profiles()`` (the steady waves and the start rings by
           distance, faded by age: ``RadialProfiles`` ``(sources, 2048)``, ``SourceNotes`` ``(sources,)``), then on the graphics card
           ``ripple_gpu.RippleRenderer.render()``, or with numpy ``ripples.wave_field()`` (``WaveField`` ``(height, width)``,
           ``WaveSlopes`` ``(height, width, 2)``) and ``ripples.shade()``: ``Pictures``.
    membrane - MEASURE: STARTS (no beat). Settings that apply: Number of sources (1 to 12), Ring lifetime (1 to 8 s), Spread (0.02 to
    0.3), Extra notes (k), the colormap. No background (the drumhead fills the picture), no glow
    or trails.
      DRAW:
        1. ``ripples.steady_values()`` - ``SteadyValues`` ``(frames, 84)``, as ripples.
        2. ``membrane.image_sources()`` - ``ImageSources`` ``(12, 9, 3)``: each letter's source and its mirror images across the edges
           and corners of the picture, with the sign of what comes back.
        3. ``membrane.write_membrane_frames()`` - for each frame ``membrane.frame_profiles()`` (the steady waves and the trains of
           crests by distance, each train softened by ``membrane.train_limit()``: ``TrainProfiles`` ``(sources, 2, 2048)``,
           ``SourceNotes`` ``(sources,)``), then on the graphics card ``membrane_gpu.MembraneRenderer.render()``, or with numpy
           ``membrane.wave_field()`` (the waves of each source's nine images: ``WaveField``, ``WaveSlopes``) and ``ripples.shade()``:
           ``Pictures``.
    music-character - MEASURE: CHARACTER (no beat). Settings that apply: Response time (1 to 15 s, default 4), the colormap, the
    background. Draws from its measurement, not from the AVERAGE values.
      DRAW (the measurement first, ``music_character.music_character_data()``):
        1. ``music_character.held_energy()`` - ``HeldEnergy`` ``(windows, 2)``: the energy of the held notes (a semitone peak for at
           least 300 ms that began with a rise) and of all 84 notes of each window.
        2. ``music_character.power_spectra()`` - ``PowerSpectra`` ``(bins, hops)`` and ``HopTimes`` ``(hops,)``; then
           ``music_character.percussive_mask()`` - ``PercussiveMask`` ``(bins, hops)``; then ``music_character.burst_energy()`` -
           ``BurstEnergy`` ``(windows, 2)``: the percussive level above 1.5 times its 1.5 s floor, and all the energy.
        3. ``rhythm_templates.rhythm_reading()`` - a ``RhythmReading`` (as for rhythm-circles; ``ReadingFits`` ``(moments,)``); then
           ``rhythm_templates.rhythmic_fit()`` - ``BeatFit`` ``(windows,)``: the median fit over twice the Response time either side.
        4. ``music_character.character_shares()`` - ``CharacterShares`` ``(windows, 3)``: summed over the Response time with
           linearly falling weights; ``music_character.character_levels()`` - ``CharacterLevels`` ``(windows, 3)`` on the fixed
           scales; ``music_character.frame_levels()`` - ``CharacterLevels`` ``(frames, 3)`` at the middle of each frame.
        5. ``music_character.write_music_character_frames()`` - the background and the labels once, then
           ``music_character.draw_bars()`` for each frame: three bars in the colormap's colors of Tonal, Percussive and Rhythmic:
           ``Pictures``.
    harmonograph - MEASURE: BEAT and KEY. Settings that apply: the Trail buffers (4 to 8), the Key half-life, the Tone half-life,
    the Minimum distance (Local peaks), the colormap and the background (black by default). Draws from its measurements, not from
    the AVERAGE values.
      DRAW: ``harmonograph.write_frames_harmonograph()`` - the colormap table (darkest first) and the background once, the trail
            buffers ``TrailBuffers`` ``(buffers, height, width)``, then for each frame in order (``harmonograph.draw_frame()``):
        1. ``harmonograph.curve_points()`` - two ``PixelCoordinates`` ``(buffers, width)``: the copies of the curve of the four
           pendulum frequencies over the next frames, sized by the beat.
        2. ``Harmonograph.mask()`` - ``PaintMask`` ``(height, width)``; ``Harmonograph.paint()`` paints it into the frame's buffer
           (plus 0.9 of the other buffers) and fades the others.
        3. ``Harmonograph.picture()`` - ``Pictures``: the colors of that buffer; then ``Harmonograph.retune()`` moves the
           frequencies toward the frame's leading pitches (``harmonograph.drift_toward()``).
    sandbox - MEASURE: ALL (the local peaks, BEAT, RHYTHM and ENERGY). Settings that apply: the colormap, the background; the
    Minimum distance, the Decay half-life and the Key half-life shape the data but are not shown on the page for it.
      DRAW: ``sandbox.write_frames_sandbox()`` - the colormap table and the background once, then ``sandbox.draw_frame()`` for each
            frame, one at a time (not implemented: the plain background): ``Pictures``.

    The types that take the n loudest notes (decay, decay-exp, polar-chords, chromatic-decay, chromatic-wireframe,
    polychord, polycurve, spirograph, ripples and membrane (the notes with a steady wave)) choose them with ``held_notes.hold_loudest()`` (feature 044): a note that was among the n loudest
    of the frame before keeps its place while it is among the loudest n + k and still sounds, k being the Extra notes setting
    (1 to n, at most 8; the job passes 2 when the request does not say). A louder note that is not held waits for a free place.

    When an image type is added or changed, its block here is changed in the same piece of work.

This module knows nothing about the note analysis or the grid of the application.
"""

IMAGE_TYPES = (
    "contour",
    "decay",
    "decay-exp",
    "polar-chords",
    "energy-graphs",
    "chromatic-decay",
    "rhythm-circles",
    "chromatic-wireframe",
    "polychord",
    "polycurve",
    "spirograph",
    "ripples",
    "membrane",
    "music-character",
    "harmonograph",
    "sandbox",
)
DEFAULT_IMAGE_TYPE = "contour"


def check_image_type(value: object) -> str:
    """Return ``value`` when it is exactly one of the offered names (no trimming, no case folding)."""
    if not isinstance(value, str) or value not in IMAGE_TYPES:
        raise ValueError(f"The image type must be one of {', '.join(IMAGE_TYPES)}.")
    return value
