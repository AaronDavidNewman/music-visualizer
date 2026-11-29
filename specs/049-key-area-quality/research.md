# Research: Key Area and Quality in Energy graphs (feature 049)

Two scratch experiments informed the plan. Both are kept in the session scratchpad and are repeated by `tools/verify_keys.py` during implementation.

- **The voting rule alone, on pitch classes (no audio):** `key_sim.py` and `key_sim2.py`.
- **A prototype on the nine sample files, using the starts and amounts of feature 048:** `key_audio.py`, output `key_audio_round1.txt`.

## Decision 1: The key points (Clarification 2)

**Decision.** A note gives points to each key by the interval from the key's tonic up to the note:

| Interval | Points |
|---|---|
| unison | 4 |
| fourth, fifth | 3 |
| minor or major third or sixth | 2 |
| major second, minor or major seventh | 1 |
| minor second, tritone | 0 |

Written as `KEY_POINTS = (4, 0, 1, 2, 2, 3, 0, 3, 2, 2, 1, 1)`, indexed by semitones 0 to 11. The points are multiplied by the note's amount at that start.

**Rationale.** These are the user's values. The minor second is not named, so it gets 0.

The simulation measured how often the tonic leads in the last two thirds of a repeated progression, over all 12 keys:

| Material | User's first points (3/2/2/1) | **These points, minor 2nd 0** | These points, minor 2nd 1 |
|---|---|---|---|
| I–IV–V–I triads | 25% | 25% | 25% |
| i–iv–V–i triads | 25% | **100%** | 25% |
| I–IV–V7–I | – | **100%** | 100% |
| i–iv–V7–i | – | **100%** | 100% |
| scale up and down | 27% | 27% | 27% |

Why the triads fail and the seventh fixes it:

- On plain major triads the tonic and the key a fifth above tie. A C triad gives C 4+2+3 and G 3+2+4: the same total.
- The F of a G7 gives C 3 (it is C's fourth) and G 1 (it is G's seventh), which breaks the tie.

The user accepted this limit and will add rules after seeing the picture with music.

**Alternatives.** Fewer points for the fourth than for the fifth gave 100% on triads too. The user chose to keep their own system.

## Decision 2: What a note's "amount" is, and where the votes come from

**Decision.** The amounts are those of feature 048: at each start, each note whose rise is at least half of the largest adds its quasi-decibel value (`recent_notes.start_amounts`, `StartAmounts (starts, 84)`). They are summed by pitch name over the octaves into `PitchAmounts (starts, 12)`. Column `c` (0 = A1) is pitch `(c + 9) % 12`, counted from C.

**Rationale.**

- It is the same rule as the keyboard, so the key bars and the keyboard agree (FR-003, FR-004).
- It uses the same starts, with the trills left out.
- It uses the B-weighted strengths and the band-placed starts.

## Decision 3: Voting at the starts, sampling at the frames

**Decision.** The votes change only at the starts. Between two starts every key fades by the same factor, so the ranking cannot change between them. The work is therefore done once per start, in order:

1. Fade all 12 key totals and both quality totals to the time of the start.
2. Add the key points.
3. Choose the leader: the most votes. On a tie, the leader before stays; otherwise the lowest pitch counted from C.
4. If the leader changed, set both quality totals to 0.
5. Add the quality points for the leader. A note at 4, 9 or 11 semitones above the tonic adds its amount to major. A note at 3, 8 or 10 semitones adds its amount to minor.

A frame then takes the state after the last start at or before its moment, `(f + 0.5) / fps`, faded to that moment. The leader is the last start's. Before the first start there are no votes and no leader.

**Rationale.**

- The result is the same at any frame rate (FR-005).
- Changes of leader and the quality reset happen at the moment of the start that causes them (FR-008b).

## Decision 4: The key half-life (FR-010)

**Decision.** `key_half_life` is in seconds, **from 1 to 60 in steps of 1, default 16**. It is a separate request field from the `half_life` of feature 048. The quality totals fade at the same rate.

**Rationale.** These are prototype results on the nine files: how often the leader changes, and the share of starts after 10 s at which the leader equals the Krumhansl–Kessler estimate of the whole file.

| File (estimate, r) | 8 s | **16 s** | 30 s |
|---|---|---|---|
| sonata (A major, 0.83) | 36%, one change per 3.4 s | **37%, one per 4.9 s** | 29%, one per 5.5 s |
| almost2 (G minor, 0.54) | 13%, 2.4 s | **1%, 6.4 s** (leads D, its dominant) | 0%, 8.8 s |
| piano-108 (A major, 0.70) | 70%, 1.3 s | **83%, 1.7 s** | 95%, 2.8 s |
| piano2-108 (D major, 0.72) | 84%, 2.9 s | **100%, 15.1 s** | 100%, 15.1 s |
| piano-120 (C major, 0.62) | 5%, 3.7 s | **0%, 13.5 s** (leads E) | 0% |
| Thunderer (F major, 0.86) | 45%, 4.2 s | **50%, 9.8 s** (C, its dominant, 49%) | 44%, 11.2 s |
| WMTS (A# minor, 0.37) | 10%, 3.5 s | **12%, 4.8 s** | 15%, 4.7 s |
| turnyourlove (C# minor, 0.27) | 4%, 3.0 s | **0%, 11.9 s** | 0%, 22 s |
| 02_Mean_ (D major, 0.33) | 79%, 6.1 s | **78%, 6.1 s** | 73%, 4.6 s |

- 16 s is the shortest half-life at which the leader changes no more often than about once every 4.8 s on every file except piano-108 (SC-004).
- 8 s changes every 1.3 to 4 s.
- 30 s holds the key too long to show a modulation.

The estimate is a reference, not the truth: its correlation is low (0.27 to 0.54) on almost2, WMTS, turnyourlove and Mean.

Where the votes disagree with a confident estimate, they mostly pick the **dominant**: almost2 D for G, Thunderer C for F, sonata E and B for A. That is the triad tie of Decision 1, accepted by the user.

**Alternatives.**

- Reusing `half_life`: the note half-life (default 2.5 s) is far too short for a key.
- A count of starts instead of seconds: this depends on the tempo.

## Decision 5: Colours

**Decision.**

- **Key bars:** `votes / leading key's votes`, from 0 (first colour) to 1 (last colour). With no votes, every bar is 0.
- **Quality bars:** each is `min(total / (QUALITY_SHARE × leading key's votes), 1)`, with `QUALITY_SHARE = 0.15`, and 0 when there is no leader. The two bars use the same scale and neither depends on the other (FR-009).

**Rationale.**

- One even pass of a major scale gives the tonic 4+3+3+2+2+1+1 = 16 points per unit of amount, and major 3 (the third, sixth and seventh). That ratio is 0.19, so a clear key with its full scale saturates the right bar.
- In the prototype at 16 s, the larger of the two ratios had a median of 0.02 to 0.13 and a 90th percentile of 0.06 to 0.16. With 0.15 that is about 0.15 to 0.85 of the colormap, and about 1 in strong passages.
- After a reset, the bars build up again from 0, which shows as a dark moment at a change of key.
- In the prototype, the quality of the estimate won over the other in 47% to 100% of starts, depending on the file (98% on Thunderer, 100% on piano2).

## Decision 6: The picture

**Decision.** It stays 600 × 400, with the same projection, shading, background and font.

- **Keyboard:** shrunk to make room. The white-key height goes from 120 to 80, the back-row rise from 110 to 80, and the front row's base from 360 to 280. The octave labels stay.
- **New strip at the bottom, centred:**
  - 12 key boxes, C to B, front base at 372. Each is 22 wide with gaps of 3, 50 high for white keys and 75% of that for black keys. Each pitch name is written under its box.
  - After a gap, 2 quality boxes of the same height, 34 wide, labelled "major" and "minor".
  - Above the strip, the small headings "Key" and "Quality".
- **Colours:** the key and quality boxes take their colours from the colormap with the same shading as the keyboard. The keyboard's levels are unchanged (FR-013); only its size and place change.

**Rationale.** No box covers another. Everything fits in 400 pixels: the back-row labels sit at about 110 and the strip labels at about 390.

## Decision 7: Code structure

**Decision.**

- **New pure module `key_area.py`:** the constants, `check_key_half_life`, `pitch_amounts`, `key_points`, `vote_keys`, `frame_votes`, `frame_quality`, `frame_leaders`, `key_levels`, `quality_levels`, `key_area_data` and the record `KeyAreaData`.
- **`recent_notes.recent_note_data`** gains `key_half_life`. `RecentNoteData` gains a field `key: KeyAreaData`. Its `values`, `reference` and `levels` are computed exactly as before.
- **`energy_graphs.py`:** new layout and strip.
- **`jobs.py`:** the `key_half_life` field (parsed for every type before the file is read, echoed in the answer).
- **The page:** a second slider in the Energy graphs group.

**Rationale.** `key_area.py` depends only on arrays, so it can be tested without audio. `recent_notes` already has the starts and the amounts, so the starts are found once.

## Decision 8: Neighbouring semitones in the low and middle registers (found in implementation)

**Finding.** With the 4096-sample analysis window (10.8 Hz between bins), two neighbouring semitones below about A4 are only 1 to 3 bins apart, so a pure tone lights the semitone above it nearly as much: a pure C4 gave C 6.25 and C# 6.07, a pure A4 gave A 4.78 and A# 3.62 (as amounts at its starts); both take part in the start (half of the largest rise). The key votes then follow both: a pure A4 made D lead (A is D's fifth and A# its minor sixth, 3 + 2 against A's 4 + 0). From A5 (880 Hz) up the semitones separate and a pure tone votes for itself.

**Decision.** Nothing is changed in this feature: real instruments have partials in the higher registers, where the semitones separate, and the user prefers to see the picture with music before adding rules. A later rule could keep only the local maxima across neighbouring semitones at each start. The test of the whole path uses A5.

## Decision 9: Nearest bins and the neighbour rule (revision 1, 2026-11-28)

**Finding.** The user saw C# lit throughout `piano-120bpm.wav`, which has no C#. The cause was Decision 8's leakage, and its root: `note_analysis` read each note at the bin `int(4096 / 44100 * f)`, cut down rather than rounded, so the bin of C#4 was 269.2 Hz, exactly halfway between C4 (261.6) and C#4 (277.2). In the windows where C#4 took part it was as strong as C4 (64.2 against 64.4), and C# got 17.5% of all start amounts (C 19.8%). A#3, B3, D#4 and others read halfway or more towards the note below.

**Decision (the user's choice of the two I proposed).**
- `NoteBinAnalyzer` reads the **nearest bin**, `floor(4096 / sample_rate * f + 0.5)`. This changes the analysis of every picture type.
- **Neighbour rule**: a note takes part in a start only if its strength in the start's window is at least that of both notes a semitone away (`recent_notes.neighbour_peaks`). It applies to the Energy graphs keyboard and so to the key votes (same amounts).

Measured on piano-120bpm, the share of C# in the start amounts: 17.5% before, 14% with the neighbour rule alone, 5% with nearest bins alone, **0.9% with both**.

**Results after the revision** (`verify_keys-output-rev1.txt`):
- SC-001: the tonic leads in **100%** of the frames (worst C minor 94%, D minor 22% before); the right quality is ahead in 100% (worst 89%); median level **0.48** (0.39 before).
- A pure tone and tonic-with-fifth are unchanged (C; G).
- SC-002: C to A and C to G after 4.0 s (2.5 and 2.0 before); A minor to D minor after 16.5 s, then 67% (10.5 s, 86% before); C to D# still never switches.
- Recordings: the pitch profiles fit the Krumhansl-Kessler estimate better (r 0.62 to 0.90 on piano-120, 0.70 to 0.90 on piano-108, 0.37 to 0.44 on WMTS). The leaders: piano-120 now has C 44% (E 100% before), WMTS A# 64% (13%); but the dominant now leads where the tonic did: piano-108 E 93% (A 84% before), piano2-108 A 100% (D 100%), Thunderer C 84% (F 56%), Mean A# 57% (D 74%, though its estimate changed from D major to G minor). The leakage had been spreading votes in a way that happened to favour the tonic; without it the known tonic/dominant tie of the point table (Decision 1) shows more often.

## Decision 10: Each note read at its own frequency (revision 2, 2026-11-28)

**Finding.** The user saw the bass of `02_Mean_.wav` at about 13 s as C# and D# instead of C and D. The real bass there is D2 (73.35 Hz, in tune, measured with a long FFT), with D3 and A3. With 10.8 Hz between FFT bins, two semitones below about F#3 are closer than a bin, and nearest bins put both on one bin: C2 and C#2 on bin 6, D2 and D#2 on bin 7, D3 and D#3 on bin 14 (A1/A#1, E2/F2, F#2/G2, G#2/A2, A#2/B2 too). Both notes read the same number; the B-weighting then made the upper one a little stronger, so the neighbour rule of Decision 9 kept the wrong one. With bins, a pure tone peaked at its own note for 75 of the 84 drawn notes.

**Decision.** `NoteBinAnalyzer` reads each note with a Fourier transform at the note's own frequency: each window times a basis of the cosines and sines of the 88 frequencies (`NoteBasis` `(window_size, 176)`), the magnitudes of the two channels averaged, then the B-weighting. The window and the 60 ms step are unchanged; `bin_indices` is kept (the check of the sample rate, and tests that place a tone on a bin). The cost is about the same as the FFT. A pure tone now peaks at its own note for all 84. Results are the same as before up to the last bits whatever the chunking of a long file (a matrix product), so two tests compare with a tolerance of 1e-12 instead of exactly.

**Results** (`verify_keys-output-rev2.txt`):
- Mean at 12 to 14.5 s: the starts read A#2 + F3, then D2 + D3 + A3 (were B2 + F3, D#2 + D#3 + A3).
- SC-001: the tonic leads in **100%** in all 24 keys, the right quality is ahead in 100%, median level 0.52.
- SC-002: C to A after 3.5 s, C to G after 4.0 s, A minor to D minor after 14.5 s (77% afterwards); C to D# still never.
- Recordings: the pitch profiles fit the Krumhansl-Kessler estimate better on most files (almost2 0.63 to 0.72, WMTS 0.44 to 0.68, turnyourlove 0.48 to 0.65, Mean 0.45 to 0.66; piano-120 0.90 to 0.86). The leaders are still often the dominant (piano-108 E, piano2-108 A, Thunderer C 50% against F 48%), and piano-120 now leads E 66% (C 9%): the point table's limits (Decision 1), not the reading of the notes.

**Tests (option 1, chosen by the user 2026-11-29).** Reading each note at its own frequency made 38 tests fail; none used a recording. They built tones exactly on an FFT bin, and the old reading saw such a tone as exactly 0 at every other note. Read at the notes' own frequencies, a steady tone leaks into the notes around it (a C5 lights some 60 notes above the noise floor, up to 22 percent of its strength next to C4 at a window of 4096, 6 percent next to C6); a real tone always did, under the old reading too (65 to 77 notes). The user chose to keep the reading and change the tests:
- `note_tone` (tests/test_jobs_api.py) now plays the note's exact frequency instead of the centre of its old bin; that alone fixed 5 (the chords on audio, the triad with a faint seventh, the Wireframe/Chromatic Decay parity).
- Noise floor: the faint tone sounds after the loud one instead of with it (the floor is measured against the whole file), and the check that nothing is under the floor is made on the analysed windows, since a frame made from windows in which a leaked note is once above the floor and once cut can be under it.
- Chromatic Decay, Chromatic Wireframe: the steady tones are C6 or above with a Threshold of 10 percent, which hides their leakage; the faint note of the Threshold test is 5 percent (was 2) and is hidden at 10 (was 5).
- Decay, Decay Exp: the Threshold does not change the gains, so the first frame is checked against `decay.circle_points` of the values the job gave (24 gained, 16 given away, and a little back from the leaked neighbours) instead of exactly 8 points.
- Contour: 1 percent hides the leakage but not the 3 percent note; a threshold under the floor (0.05) changes nothing.
- Polychord: the library comparison passes the job's Extra notes (2), which now matter because the leaked notes are candidates.
- Note onsets: the bass starts of the trill test are within 20 ms (were 10): the two that start in the middle of a 60 ms window get the band G2 to B2, which smears the rise of a 110 Hz note by up to 16 ms.

## Decision 11: Two key areas, signature and energy; quality deferred (revision 3, 2026-11-29)

**The user's request.** Defer the chord quality, and show two versions of the key area: a "theory" one, in which each note gives a single vote to every key it could belong to by key signature (an F to every key but those with an F# in their signature, so white-key music favours C), and one "simply based on largest energy notes", louder and longer notes giving more, for a song in a mode such as dorian or a jazz tune that visits many keys but centres on one.

**Decision.**
- *Signature row*: at every start each note that took part (the keyboard's notes: rise at least half the largest, not weaker than a semitone neighbour) gives 1 vote to each of the 7 keys whose major scale holds its pitch; octaves count as separate notes. By pitch, F is in F# major (its E#), so an F votes for F# too, unlike the user's example: the audio cannot tell E# from F, and this way every pitch votes for exactly 7 keys. Box k is the signature of k major and its relative minor.
- *Energy row*: in every 60 ms window the 5 loudest notes among those not weaker than either semitone neighbour (which leaves out the leakage of revision 2) add strength / file peak x 0.06 s to their pitch name. Amplitude rather than quasi-decibels, so loudness counts as the user asked; the 5 as for Decay's loudest notes.
- Both fade at the existing Key half-life (default 16 s); a box is at votes / largest of its set. Picture: two sets side by side, "Key: signature" and "Key: energy", boxes 18 wide (were 22).
- The point table (Decision 1) and the quality (Decisions 2, 5) are removed from the code; revision 2's module and tests are kept in `deferred/`.

**Results** (`verify_keys-output-rev3.txt`, tool `tools/verify_keys_rev3.py`):
- Cadences: signature right in all 12 minor keys (as the relative major) but only 7 of 12 major keys: in G, G#, A, A# and B major the key a fourth below leads. The cause is the start rule, not the vote: the V7 voicing doubles one note, whose rise is then twice the others, and the leading tone and the seventh fall under half of it, so the one note that tells G from C is not counted. A lower share for this row (0.35, 0.25, 0.15) made all 24 cadences right but let piano overtones vote (B's third partial is F#), dropped one of the three modes, and did not make the recordings better; the keyboard's rule was kept. Energy row: the tonic leads 95%.
- Modes (D dorian, G mixolydian, E phrygian on the white keys): signature leads C and energy the modal centre in 100%.
- Recordings, frames after 10 s, against the Krumhansl-Kessler estimate: energy leads the KK tonic or its relative on piano-120 (C 100%), piano-108 (A 67%), piano2 (A, KK F# minor), Thunderer (F 51%), WMTS (A# 45%), Mean (D 43%), almost2 (A#, KK G minor); sonata leads E (the dominant). The signature row is right on Mean (F 59%) and mostly a neighbour elsewhere (sonata D, piano-108 D, piano-120 G, Thunderer C): neighbouring signatures differ by one pitch, so one accidental (a secondary dominant, a raised leading tone) or one missed note moves the leader, and the boxes of the leader's neighbours are always nearly as bright (6 of 7 notes).

## Results (`tools/verify_keys.py`, `verify_keys-output.txt`, implementation)

- **SC-001** (synthetic V7 cadences with a melody, 24 keys, frames after 4 s): the tonic led in **96%** of the frames on average; 21 keys at 89 to 100%, but **D minor 22%** (D and G, its iv, tie: 122 against 121.7) and F, B, D major 89 to 94%. The bar of the right quality was ahead in **97%** (C# minor 33%). Its median level was **0.39** (0.15 to 0.55), not the last quarter of the colormap that SC-001 asked for: the real ratio of quality to key votes on these cadences is about 0.06, lower than the 0.19 of an even scale (Decision 5), because the partials of each tone add other pitches. `QUALITY_SHARE` is the lever (about 0.075 would put the median near 0.75, but on the recordings both bars would then saturate). A single note and the tonic with its fifth left both quality bars at 0.0.
- **SC-002** (20 s in one key, then 20 s in another, default 16 s): C major to A major after **2.5 s** and C major to G major after **2.0 s**, then 100% of the frames; A minor to D minor after **10.5 s** (86% afterwards); **C major to D# major never switched**: D#'s chords keep feeding C (C is their relative minor tonic: D# is C's minor third, G its fifth, A# its minor seventh), and C stayed ahead, 296 to 280. SC-002 holds for 2 of the 4 changes.
- **SC-003 / SC-004** (the recordings, 16 s, after 10 s; the reference is the Krumhansl-Kessler estimate): the leader equals the estimate or is second in 100% (piano-108, piano2-108), 98% (piano-120: E leads, C second), 84% (Mean), 80% (Thunderer), 67% (sonata), 55% (almost2), 30% (WMTS) and 26% (turnyourlove) of the frames; the leader changes once per 1.7 s (piano-108) to 15.3 s (piano2-108), once per 5 s or more on the other seven. SC-003 (70%) holds on 5 of the 9 files; SC-004 on 8 of 9.
