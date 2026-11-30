"""Feature 051 frame check, against the feature 050 baseline (read only).

    python verify_frames_051.py

Pass (a): every case with glow=0 and trail=0 sent must be identical to the baseline (both effects off is the old picture).
Pass (b): every case with the defaults (glow 50, trail 1): every case but spirograph and polychord must be identical; those two
are expected to differ.
"""
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("verify_frames", HERE.parents[1] / "041-code-readability-docs" / "tools" / "verify_frames.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
BASELINE = HERE.parents[1] / "050-background-color-picker" / "tools" / "baseline-frames-050.json"
CHANGED = {"spirograph", "polychord"}


def run(extra_all: dict[str, str]) -> dict[str, list[str]]:
    audio = tool.make_audio()
    cases = [(name, name, {}) for name in tool.IMAGE_TYPES] + [("contour+beat-coloring", "contour", {"beat_coloring": "true"})]
    hashes: dict[str, list[str]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        tool.settings.audio_temp_dir = Path(tmp) / "audio"
        tool.settings.frames_temp_dir = Path(tmp) / "frames"
        client = tool.TestClient(tool.app)
        for label, image_type, extra in cases:
            response = client.post(
                "/api/jobs",
                files={"file": ("verify.wav", audio, "audio/wav")},
                data={"window_size": "4096", "frame_rate": "10", "colormap": "viridis", "image_type": image_type, **extra, **extra_all},
            )
            assert response.status_code == 200, (label, response.text)
            job = response.json()
            hashes[label] = [
                hashlib.sha256(client.get(job["frame_url_template"].replace("{index}", str(i))).content).hexdigest() for i in range(job["frame_count"])
            ]
    return hashes


def compare(title: str, hashes: dict[str, list[str]], baseline: dict[str, list[str]], expect_changed: set[str]) -> int:
    print(title)
    bad = 0
    for label, old in baseline.items():
        now = hashes.get(label)
        same = now == old
        if label in expect_changed:
            print(f"  {'changed (expected)' if not same else 'IDENTICAL (expected to change)'} {label}")
            bad += same
        else:
            print(f"  {'identical' if same else 'DIFFERENT'} {label}: {len(now or [])} frames")
            bad += not same
    return bad


def main() -> int:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    bad = compare("pass (a): glow=0, trail=0", run({"glow": "0", "trail": "0"}), baseline, set())
    if "--before" not in sys.argv:
        bad += compare("pass (b): defaults", run({}), baseline, CHANGED)
    print("all as expected" if not bad else f"{bad} case(s) not as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
