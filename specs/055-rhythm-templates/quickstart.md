# Quickstart: validating tempo by rhythm templates

Run all commands from the repository root. Python is `backend/.venv/Scripts/python.exe`; run npx through PowerShell.

## 0. Before any code change

- Write the frame baseline: copy `specs/054-music-character/tools/verify_frames_054.py` to
  `specs/055-rhythm-templates/tools/verify_frames_055.py` and run it with `--write`.
- Record the backend failure baseline: `cd backend && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`. Save the failing ids
  to `specs/055-rhythm-templates/baseline-failures.txt`.

## 1. Unit and API tests

```bash
cd backend && .venv/Scripts/python.exe -m pytest tests/test_voice_starts.py tests/test_rhythm_templates.py tests/test_rhythm_circles.py tests/test_rhythm_circles_api.py tests/test_music_character.py tests/test_music_character_api.py tests/test_documentation.py tests/test_type_hints.py -q
```

**Expected:** all pass.

## 2. The reference set (SC-001 to SC-005)

```bash
backend/.venv/Scripts/python.exe docs/tools/score_rhythm.py --methods product
```

**Expected:**
- ALL tempo ≥ 92%, meter ≥ 98%, bar ≥ 55%, rhythmic ≥ 85%;
- piano-120 meter ≥ 95%; female-voice rhythmic ≥ 90%;
- no file's tempo more than 10 points below `docs/tools/baseline-2026-12-08.txt`'s `current` line;
- the totals within 0.5 points of the prototype's (`templates4-rhythmic-2026-12-08.txt`).

## 3. The bar circle (SC-009) and speed (SC-007)

```bash
backend/.venv/Scripts/python.exe specs/055-rhythm-templates/tools/measure_055.py
```

It renders the Rhythm Circles angles for the reference files and checks the two criteria:
- at every downbeat, the bar angle is within 1/16 turn of a whole number;
- no frame-to-frame step is larger than the largest bar speed allows.

It also times `rhythm_reading` on WMTS.wav.

**Expected:** PASS, and the reading of WMTS.wav within 30 s (the target of research Decision 2; SC-007 allows 60 s more than today).

## 4. Nothing else moved (SC-006)

```bash
backend/.venv/Scripts/python.exe specs/055-rhythm-templates/tools/verify_frames_055.py
```

**Expected:** every case identical except `rhythm-circles` and `music-character`.

## 5. The full suites

- **Backend:** `cd backend && .venv/Scripts/python.exe -m pytest -q`. The failures must be the baseline's ids, less the removed
  `tempo_votes` tests; no new ones.
- **Frontend:** `cd frontend && npx vitest run && npx vue-tsc --noEmit`. All must pass.

## 6. Watching (SC-008)

Render Rhythm Circles for piano-120bpm.wav, Thunderer.wav and invention.wav, and Music Character for fotr-intro1-echo.wav, into the
scratchpad. The user watches them.
