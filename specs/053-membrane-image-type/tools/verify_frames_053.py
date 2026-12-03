"""Run the feature 041 frame check against a baseline kept in this feature's folder (so the shared baseline is not overwritten).

    python verify_frames_053.py --write    before the change (the eleven types of feature 052)
    python verify_frames_053.py            after it: every frame of the eleven existing types must be identical; a case with no
                                           baseline entry (the new membrane) is reported as new and not compared

The 041 tool compares the cases of the baseline only, so a new image type never fails it; this wrapper names it.
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("verify_frames", HERE.parents[1] / "041-code-readability-docs" / "tools" / "verify_frames.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
tool.BASELINE = HERE / "baseline-frames-053.json"

if "--write" in sys.argv:
    sys.exit(tool.main())

real_run = tool.run
seen: dict[str, list[str]] = {}


def run_and_keep() -> dict[str, list[str]]:
    seen.update(real_run())
    return seen


tool.run = run_and_keep
code = tool.main()
known = json.loads(tool.BASELINE.read_text(encoding="utf-8"))
for label in seen:
    if label not in known:
        print(f"new      {label}: {len(seen[label])} frames (not compared: no baseline entry)")
sys.exit(code)
