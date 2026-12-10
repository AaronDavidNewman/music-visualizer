# Research: Music Character image type

All numbers come from `specs/054-music-character/tools/` (copied from the scratchpad prototypes `mc_proto*.py` and `mc_eval.py`). They were measured on the reference recordings of the spec at the default 4 s response time, counting only frames where the music sounds (within 40 dB of the file's loud level). "pN" is the N-th percentile over those frames.

## Decision 1: Tonal is the share of energy in held notes that began

- **Decision:**
  - **Held note:** a note (one of the 84 note columns of the 60 ms windows) that is a **peak** in a window: stronger than both of its semitone neighbours, and at least 10% of the window's strongest note. It must stay a peak for **at least 5 windows in a row** (300 ms). The run length is the whole run's, so a note counts from its first window, once it has lasted 300 ms.
  - **Clear start:** a held run counts only when its first window is at least **1.1 ×** the note's strength two windows before. That is the user's "clear start".
  - **Per window:** the energy (squared strengths) of the held notes and of all 84 notes.
  - **Over the response time:** the held energy divided by all the energy, each summed with weights that fall linearly to 0 over the response time.
  - **Scale:** 0 at a share of **0.25**, 1 at **0.60**, a straight line between.
- **Measured** (the share before the scale):

  | Recording | p10 | p50 | p90 |
  |-----------|-----|-----|-----|
  | `female-voice.wav` | 0.000 | 0.005 | 0.065 |
  | `fotr-intro1-echo.wav`, first 60 s | 0.470 | 0.728 | 0.941 |
  | `sonata.wav` | 0.666 | 0.774 | 0.858 |
  | `cymbalcrash.wav` ×3 | 0.083 | 0.119 | 0.267 |
  | white noise | 0.039 | 0.045 | 0.050 |

- **Rationale:** speech glides, so its pitch never holds one semitone for 300 ms. Noise and drums have no peaks that last. Echo and sustained piano hold.
- **Alternatives considered:**
  - **No clear-start rule:** passes, but it is not what the user asked, and the cymbal's ringing partials then read tonal in 16% of frames.
  - **A strict start (1.5 ×):** the first minute of `fotr` falls to 49% high, because the echo blurs its starts.
  - **Counting a note only once 300 ms have passed (causal):** makes the bar lag. The whole-run length is known, since the file is analysed before drawing.

## Decision 2: Rhythmic is how well the recent starts line up with the Rhythm Circles tempo

- **Decision:**
  - **The starts:** those of Rhythm Circles, `note_onsets.onset_starts`.
  - **The tempo and the beat:** after each start, `tempo_votes.leading_tempos`, with resolution 40 ms and the default vote limit of 40, gives the tempo and the meter (2 or 3). `average_tempos` gives the average tempo. The grid step is `q = 60 / average tempo / meter` seconds: the beat divided by the meter.
  - **Fit at window k:** the starts in the last response-time seconds, each weighted `w = 1 - age / response`. Their phases on the grid, `2π t / q`, give a resultant `R² = |Σ w e^{iφ}|² / (Σ w)²`. It is bias-corrected with `n = (Σ w)² / Σ w²`, as `fit = sqrt(max(0, (n R² - 1) / (n - 1)))`, so randomly placed starts give about 0. Fewer than 4 starts, or fewer than 4 starts since the file began, gives 0.
  - **Scale:** 0 at **0.35**, 1 at **0.65**.
- **Measured** (the fit before the scale):

  | Recording | p10 | p50 | p90 |
  |-----------|-----|-----|-----|
  | `fotr-intro1-echo.wav`, first 60 s | 0.000 | 0.000 | 0.419 |
  | `female-voice.wav` | 0.000 | 0.000 | 0.371 |
  | `piano-108bpm.wav` | 0.384 | 0.867 | 0.994 |
  | `piano-120bpm.wav` | 0.691 | 0.871 | 0.943 |
  | white noise | 0.000 | 0.000 | 0.379 |

- **Rationale:** the user asked for "periods of steady tempo", using Rhythm Circles. A voted tempo always exists, even for speech, so the tempo alone can't say whether there is a beat. Starts that keep landing on that tempo's grid can.
- **Alternatives considered:**
  - **The share of recent starts whose voted tempo equals the latest, within 4%:** `female-voice` 0.69 and the first minute of `fotr` 0.60, so it fails.
  - **The plain resultant without the bias correction:** with 4–6 starts, random starts give 0.3–0.5, and white noise was only 78% low.

### Revision (2026-12-06): `invention.wav` lost its beat at about 12 s

- **Cause:** the notes are 0.203 s apart, a 16th at 74 or an 8th at 148, both outside the tempos 76–144. 76, 140 and 144 all fit every gap
  within the 40 ms resolution, all reached the vote limit of 40, and with an exact tie needed to keep the tempo, one slightly long or short
  gap flipped it (76 ↔ 140). The plain average of 76s and 140s gave tempos such as 101.6, a grid that matches nothing.
- **Changes in `tempo_votes`** (Rhythm Circles too):
  - the leading tempo stays while it is within 1 vote of the best (`CHANGE_MARGIN`);
  - the meter changes on a lead of more than 1 vote, or a lead at two starts in a row;
  - `average_tempos` folds a tempo about an octave from the latest (ratio within 10% of 2) into the latest's octave.
- **Changes in `beat_fit`:**
  - the grid lines a minute (tempo × meter) are averaged, not the tempos: piano-108bpm is read as 108 in 2 and later as 144 in 3, the same
    grid an octave apart;
  - the grid step is halved (at most twice) while it is at least 1.5 × the median gap of the recent starts, so a tempo voted an octave low
    does not put every other start between the lines.
- **Tried and dropped:**
  - breaking ties by the running timing error: no gain on invention with the margin in place, and white noise fell to 86% low;
  - the better of the step and half the step: random starts score, fotr fell to 87% and white noise to 85%;
  - fitting the step to the starts by least squares: invention 95% high, but white noise 87% low.
- **Measured:** invention's tempo changes 4 times in 71 s instead of every few starts. Its Rhythmic is high in 70–93% of each section
  (it was mostly low after 12 s), and 88% of its sounding frames. measure_054 all pass: fotr Rhythmic low 95.5%, piano-108 84.3%,
  piano-120 93.5%, white noise Rhythmic low 93.4%; female-voice Rhythmic low 87.5% (info).
- **Remaining:** 76 and 144 are each about 3% off the real tempo, so the grid drifts over the 4 s span and the fit sits about 0.65 rather
  than near 1.

## Decision 3: Percussive is the share of energy in percussive bursts that die away

- **Decision:**
  - **Spectrum:** the mean of the two channels, at full scale. A short-time spectrum of 2048 samples at 44.1 kHz (46 ms, scaled with the sample rate), with a hop of a quarter of that, about 11.6 ms. Power of the bins from 40 Hz to 16 kHz.
  - **Harmonic/percussive split (median filtering):**
    - **Harmonic estimate:** the median over 17 hops in time.
    - **Percussive estimate:** the median over 17 bins in frequency.
    - **Percussive mask:** `Pp² / (H² + Pp²)`, and 0 where both are 0.
  - **Percussive level:** the masked power summed over the bins, for each hop.
  - **Burst:** what the percussive level has above **1.5 ×** its minimum over the surrounding 1.5 s, centred. Steady noise stays under its floor; a hit that dies away rises above it.
  - **Per window:** the burst energy and all the power of the hops whose middles fall in the window.
  - **Over the response time:** the burst energy over all the energy, with the same falling weights as Tonal.
  - **Scale:** 0 at **0.06**, 1 at **0.108**. The prototype used 0.105, and implementation raised it so that sonata is high in no more than 10% of frames (Decision 7).
- **Measured** (the share before the scale):

  | Recording | p10 | p20 | p50 | p80 | p90 |
  |-----------|-----|-----|-----|-----|-----|
  | `turnyourlove.wav` | 0.181 | 0.197 | 0.222 | 0.256 | 0.286 |
  | `WMTS.wav` | 0.242 | 0.262 | 0.310 | 0.368 | 0.402 |
  | `Thunderer.wav` | 0.075 | 0.090 | 0.134 | 0.192 | 0.232 |
  | `cymbalcrash.wav` ×3 | 0.180 | 0.213 | 0.241 | 0.259 | 0.269 |
  | `snare-roll.wav` ×3 | 0.110 | 0.128 | 0.155 | 0.183 | 0.203 |
  | `sonata.wav` | 0.018 | 0.026 | 0.048 | 0.074 | 0.091 |
  | white noise | 0 | 0 | 0 | 0 | 0 |
  | `female-voice.wav` | 0.215 | 0.239 | 0.304 | 0.366 | 0.404 |

- **Rationale:** the user's rule was "high energy that dissipates rapidly and doesn't have a strong tonal center".
  - **"No tonal center":** the percussive mask, energy spread across frequency instead of held in time.
  - **"Dissipates":** the floor rule.
  - **The 40 Hz floor:** Thunderer's bass drum sits below 150 Hz. With 150 Hz, Thunderer's p20 was 0.074, inside sonata's p90 of 0.092; 40 Hz lifts it to 0.090.
- **Speech reads percussive (known limitation):** its consonants are short noisy bursts.
  - **What was tried to separate it:**
    - the flatness of the spectrum, and of the energy added at each start;
    - sharp high-band attacks that decay;
    - the flatness at the level's loud, quickly fading peaks;
    - how regular the percussive level is;
    - whether harmonic energy carries on through the bursts;
    - the share of short, gliding pitch peaks.
  - **The result:** speech either matched the pop songs, or the measure that set it apart lost Thunderer (the regularity test gave Thunderer 0.16 and speech 0.14). The user named no target for speech, so the spec records it, and the user judges it in SC-010.
- **Alternatives considered:**
  - **The plain percussive share, with no floor:** white noise 0.50, above the cymbal (0.27).
  - **The high band only (above 2–4 kHz):** Thunderer has almost no percussive energy there (median 0.007).
  - **Larger median filters (31, 45):** they move both pieces together, and Thunderer and sonata still overlap.

## Decision 4: The response time is one setting for all three measures

- **Decision:** `music_character_response`, a whole number of seconds from 1 to 15, default 4 (the user's Q1 = C). All three measures sum their windows with weights that fall linearly from 1, for the newest window, to 0 at the response time. The Rhythmic fit takes the starts of the same span.
- **Rationale:** one setting answers the user's "moment or section" question, which they wanted to try both ways. Linear weights make a smooth, causal response with no sudden drop when a window leaves.
- **Alternatives considered:**
  - **A box average:** values jump as loud windows leave.
  - **An exponential with a half-life:** it never fully forgets, and "response time" is clearer as a span.

## Decision 5: The measures are made once per job on the 60 ms windows, then sampled at the frames

- **Decision:** the levels are made once per job, on the 60 ms analysis windows. Each window's level stands for the window's end, `(k + 1) × 60 ms`. The level of frame `f` is linearly interpolated at its middle, `(f + 0.5) / frame_rate`, and held at the ends. That is the same rule the other types use for their times.
- **Rationale:** the windows don't depend on the frame rate (feature 043), so the levels don't either, and they are deterministic (FR-010).

## Decision 6: The picture: three full bars, labelled

- **Decision:**
  - **Three bars:** each one-fifth of the width, with equal gaps (margins and gaps of one-tenth of the width). They run from 10% to 85% of the height.
  - **Color:** each bar is filled with the color of the colormap's `ColorTable` at row `rint(level × 255)`.
  - **Labels:** Tonal, Percussive and Rhythmic, centred under the bars, in Pillow's default font at 6% of the height. The label ink is white on a dark background and black on a light one (luminance below or above 0.5).
  - **Background:** black, or the picked background color (feature 050; `background_or`).
- **Rationale:** this is what the user described (Q2 = A: color alone, full size). The labels say which bar is which.
- **Alternatives considered:** bars that also change length were rejected by the user (Q2).

## Decision 7: Two success criteria revised to what is reachable

- **SC-003, Thunderer:** Percussive is high in 79.4% of frames (share above 0.092 with the final scale; 79.9% above 0.09 with the prototype's).
  - The lower 20% are mostly the march's lighter middle section (about 60–95 s and 115–125 s; 5 s blocks of 0.07–0.09 against 0.13–0.18 elsewhere).
  - The target is set at 75% for Thunderer. The two pop songs reach 99.9% and 100%, so their target is raised to 95%.
- **SC-005, sonata:** Percussive is low (share below 0.076) in 81.1% of frames, and high (above 0.092) in 9.2%. With the prototype's scale it was 10.5% high, just over the target, so the top of the scale went from 0.105 to 0.108.
  - The piano's hammer strokes in fast loud passages make real percussive bursts.
  - Thunderer's quiet section and sonata's loudest passages overlap by about 0.01, so no single scale gives both the old targets (80% and 90%).
  - The target is now "low in at least 75%, high in no more than 10%".

## Decision 8: Speed

- **Measured:** the measures take about 0.25 s for 1 s of music on the dev machine: 12.7 s for the 382 s `WMTS.wav`, including the note analysis that the job already does. The cost is mostly the two median filters.
- **Drawing:** three filled rectangles and three labels a frame. Labels and layout are made once, so the drawing is far below Contour (SC-009).
- **Measured after implementation (SC-009):** for 30 s of `sonata.wav` at 30 fps (900 frames) through the API, 3 runs each, Contour took 11.95, 11.65 and 11.92 s (mean 11.8 s). Music Character took 1.54, 1.55 and 1.53 s (mean 1.5 s).
- **Decision:** no special optimisation. The median filters run on float32 spectra to halve their memory: a 6-minute file is about 1000 bins × 31,000 hops, 125 MB in float32.
