"""Run the feature 041 frame check against a baseline kept in this feature's folder (so the shared baseline is not overwritten).

    python verify_frames_050.py --write    before the change
    python verify_frames_050.py            after it: every frame of every type, default settings, must be identical
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("verify_frames", HERE.parents[1] / "041-code-readability-docs" / "tools" / "verify_frames.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
tool.BASELINE = HERE / "baseline-frames-050.json"
sys.exit(tool.main())
