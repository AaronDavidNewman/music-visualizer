# Quickstart: checking glow and trails (feature 051)

## Prerequisites

- Backend: `backend/.venv/Scripts/python.exe`. Frontend: `npm install` done in `frontend/`.
- A short test audio file (the tests make their own).

## 1. Unit and API tests

```powershell
cd backend
.venv/Scripts/python.exe -m pytest tests/test_glow_trails.py tests/test_glow_trails_api.py -q
```

Expected: all pass. These tests cover:
- the trail reaching the background at its length, at 10, 30 and 60 fps;
- line pixels kept exactly;
- the glow staying within range;
- threaded and one-by-one results being identical;
- the 400s, and the echo of 50 and 1.

## 2. Frames with both effects off are unchanged

```powershell
backend/.venv/Scripts/python.exe specs/051-glow-trails/tools/verify_frames_051.py
```

Expected:
- with `glow=0, trail=0`, all 11 cases match the 050 baseline;
- with the defaults, the 9 cases other than Spirograph and Polychord match, and those two differ.

## 3. Full suites

```powershell
cd backend; .venv/Scripts/python.exe -m pytest -q   # the same 32 known failures as the baseline, nothing new
cd frontend; npx vitest run; npx vue-tsc --noEmit
```

## 4. By eye

- Start the app.
- Choose **Polychord** with the defaults (Glow 50%, Trail 1 s) and make frames. Consecutive frames show the turning figure sweeping fading arcs, with a soft halo.
- Choose **Spirograph**: older curves linger and dissolve, and the curves glow.
- Set both to 0: the pictures match the old flat look.
- Pick a light background: the trails fade into it, and the halo is a soft tint of the line color.
