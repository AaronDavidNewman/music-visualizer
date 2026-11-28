"""Report the contrast of the Energy graphs (feature 048) on the nine sample files (nothing is asserted: the numbers are a result to look at).

Usage (from the repository root, with the backend's interpreter):

    backend/.venv/Scripts/python.exe specs/048-recent-notes-histogram/tools/verify_contrast.py

For each file of ``backend/audio`` it does what a job does for Energy graphs: read the file, analyze it with the fixed 60 ms step, apply
the noise floor, then ``recent_notes.recent_note_data`` at 20 frames a second, for the half-lives 1.0 s and 2.5 s (the default). It
prints, over the frames during music (window energy above 2 % of the file's 95th percentile): the median of the strongest level of a
frame, the average number of bars in the top quarter of the colormap (level 0.75 or more, "top"), the average number of bars outside
its first 10 % (level 0.1 or more, "lit"), and the number of sections. SC-003: at 2.5 s, median 0.6 or more, top 12 or fewer, lit 3 to
30; SC-004: lit at 1.0 s below lit at 2.5 s.

Arrays (the shapes and meanings are those of ``backend/app/services/array_types.py``):
    * the analysis is ``NoteStrengths`` ``(windows, 88)``; ``RecentNoteData.levels`` is ``ColorLevels`` ``(frames, 84)``.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parents[2] / "backend" / "audio"
sys.path.insert(0, str(HERE.parents[2] / "backend"))

from app.services.buffer_interval import buffer_step  # noqa: E402
from app.services.frame_rendering import frame_count  # noqa: E402
from app.services.noise_floor import floor_analysis  # noqa: E402
from app.services.note_analysis import analyze_channels, read_wav  # noqa: E402
from app.services.recent_notes import frame_sections, recent_note_data, section_bounds, window_energy  # noqa: E402

FILES = ["sonata.wav", "almost2.wav", "piano-108bpm.wav", "piano2-108bpm.wav", "piano-120bpm.wav", "Thunderer.wav", "WMTS.wav", "turnyourlove.wav", "02_Mean_.wav"]
FPS = 20.0
HALF_LIVES = (1.0, 2.5)


def main() -> None:
    print(f"{'file':14s} " + " | ".join(f"half-life {h:g} s: median  top   lit" for h in HALF_LIVES) + " | sections")
    for name in FILES:
        rate, left, right = read_wav(AUDIO / name, display_name=name)
        windows = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
        frames = frame_count(left.shape[0], rate, FPS)
        moments = (np.arange(frames) + 0.5) / FPS
        energy = window_energy(windows)
        index = np.minimum((moments / 0.06).astype(int), len(energy) - 1)
        music = energy[index] > 0.02 * np.percentile(energy, 95)
        sections = int(frame_sections(section_bounds(energy), moments).max()) + 1
        cells = []
        for life in HALF_LIVES:
            levels = recent_note_data(windows, left, right, rate, FPS, frames, life).levels[music]
            cells.append(f"{np.median(levels.max(axis=1)):17.2f} {(levels >= 0.75).sum(axis=1).mean():5.1f} {(levels >= 0.1).sum(axis=1).mean():5.1f}")
        print(f"{name[:14]:14s} " + " | ".join(cells) + f" | {sections}")


if __name__ == "__main__":
    main()
