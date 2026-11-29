# Quickstart: validating feature 049

All commands from the repository root.

## 1. Unit and API tests

```bash
backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests/test_key_area.py backend/tests/test_recent_notes.py backend/tests/test_energy_graphs_rendering.py backend/tests/test_energy_graphs_api.py backend/tests/test_type_hints.py backend/tests/test_documentation.py
```

Expected: all pass. Then the whole backend suite: the failing ids are exactly those of `baseline-failures-before.txt` (32).

## 2. The measurements (SC-001 to SC-004)

```bash
backend/.venv/Scripts/python.exe specs/049-key-area-quality/tools/verify_keys.py
```

Prints:
- synthetic cadences with a dominant seventh in the 12 major and 12 minor keys (through the real analysis): share of frames after 4 s with the right tonic leading and the right quality bar ahead (SC-001: ≥ 90%), and a single note / tonic-and-fifth case with both quality bars below 0.1;
- a synthetic change of key after 20 s: seconds until the new key leads and its share afterwards (SC-002: ≤ 8 s, ≥ 80%);
- for the nine sample files at the default 16 s: the leader against the Krumhansl–Kessler estimate (labelled as an estimate), leader changes per second (SC-004), the median quality levels.

Saved as `verify_keys-output.txt`.

## 3. Nothing else moved (SC-005)

- `tests/test_recent_notes.py` checks that `values`, `reference` and `levels` of `recent_note_data` are the same with any `key_half_life`.
- `specs/048-recent-notes-histogram/tools/verify_frames.py` (baseline made before the change): every type but `energy-graphs` identical.

## 4. Frontend

```bash
cd frontend && npx vitest run && npx vue-tsc --noEmit
```

The Energy graphs group shows "Decay half-life" and "Key half-life" (1 to 60 s, default 16 s); a job's result shows "Key half-life".

## 5. By eye (not automated)

Render `backend/audio/piano2-108bpm.wav` as Energy graphs: the D key bar should lead for most of the file and the major bar be well along the colormap.
