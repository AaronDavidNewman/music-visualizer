# Quickstart: Recent Notes Histogram (feature 048)

Run these from the repository root.

## 1. Backend tests

```sh
backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests/test_recent_notes.py backend/tests/test_energy_graphs.py backend/tests/test_energy_graphs_rendering.py backend/tests/test_energy_graphs_api.py backend/tests/test_note_onsets.py
backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests/test_type_hints.py backend/tests/test_documentation.py
backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests > specs/048-recent-notes-histogram/full-run.txt
```

**Expected**:

- The feature's tests pass.
- The full run fails exactly the ids in `baseline-failures-before.txt` (32 that failed before this feature) and nothing else.

## 2. Rhythm Circles and the other pictures unchanged

```sh
backend/.venv/Scripts/python.exe specs/047-rhythm-note-voting/tools/verify_votes.py
backend/.venv/Scripts/python.exe specs/041-code-readability-docs/tools/verify_frames.py
```

**Expected**:

- The verify_votes numbers are the same as in `specs/047-rhythm-note-voting/verify_votes-output-5.txt`.
- verify_frames reports every type except `energy-graphs` as unchanged.

## 3. Contrast at the defaults (SC-003, SC-004)

```sh
backend/.venv/Scripts/python.exe specs/048-recent-notes-histogram/tools/verify_contrast.py
```

**Expected**, for each of the nine files at a half-life of 2.5 s:

- the strongest bar of the median frame is at 0.6 or more;
- top (bars in the top quarter) is 12 or fewer on average;
- lit (bars outside the first 10%) is between 3 and 30 on average;
- at a half-life of 1.0 s, lit is lower than at 2.5 s.

## 4. Frontend

```sh
cd frontend && npx vitest run && npx vue-tsc --noEmit
```

## 5. By eye (optional)

1. Start the app.
2. Pick **Energy graphs** and render `piano-108bpm.wav`.
3. Check that the two rows of piano-key bars stay still, that the notes light up as they start, and that they fade within a few seconds.
4. Set the Decay half-life to 0.5 and render again. The notes should fade faster.
