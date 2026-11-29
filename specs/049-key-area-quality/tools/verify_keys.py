"""Measure the key area and its quality of feature 049 (nothing is asserted: the numbers are a result to look at).

Usage (from the repository root, with the backend's interpreter):

    backend/.venv/Scripts/python.exe specs/049-key-area-quality/tools/verify_keys.py

Everything goes through the real path of a job (60 ms analysis, B-weighting, noise floor, the starts of Rhythm Circles placed on
the band of their notes, the amounts of the Energy graphs) with ``recent_notes.recent_note_data`` at 10 frames a second:

* **SC-001**: synthetic I-IV-V7-I (major) and i-iv-V7-i (minor, harmonic) cadences with a melody note on each chord, one chord
  every half second, 12 seconds, in all 12 keys: the share of the frames after 4 s with the right tonic leading, with the right
  quality's bar ahead of the other, and the median level of the right quality's bar; and a single note repeated, and the tonic
  with its fifth, where both quality bars should stay low.
* **SC-002**: 20 s of a cadence in one key, then 20 s in another: the seconds after the change until the new tonic leads, and the
  share of the frames after that with the new tonic leading.
* **SC-003 / SC-004**: the nine sample files at the default key half-life: the leader against the Krumhansl-Kessler estimate of the
  whole file (an estimate, not the truth), how often the leader changes, and the median quality levels.

Arrays (the shapes and meanings are those of ``backend/app/services/array_types.py``): the synthetic audio is ``RawSamples``
``(samples,)``; ``analysed()`` returns ``NoteStrengths`` ``(windows, 88)``.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.buffer_interval import buffer_step  # noqa: E402
from app.services.key_area import DEFAULT_KEY_HALF_LIFE  # noqa: E402
from app.services.noise_floor import floor_analysis  # noqa: E402
from app.services.note_analysis import analyze_channels, read_wav  # noqa: E402
from app.services.recent_notes import DEFAULT_HALF_LIFE, recent_note_data  # noqa: E402

RATE = 44100
FPS = 10.0
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FILES = ["sonata.wav", "almost2.wav", "piano-108bpm.wav", "piano2-108bpm.wav", "piano-120bpm.wav", "Thunderer.wav", "WMTS.wav", "turnyourlove.wav", "02_Mean_.wav"]
KK_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KK_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def tone(midi, seconds, amplitude):
    """A struck tone of the MIDI note with 3 partials, decaying."""
    t = np.arange(int(seconds * RATE)) / RATE
    f = 440.0 * 2 ** ((midi - 69) / 12)
    wave = sum(a * np.sin(2 * np.pi * f * k * t) for k, a in ((1, 1.0), (2, 0.5), (3, 0.25)))
    return amplitude * wave * np.exp(-t * 3) * np.minimum(1.0, t / 0.005)


def cadence(tonic, minor, start_midi=60):
    """The chords (MIDI notes) of I-IV-V7-I or i-iv-V7-i with a melody note above each, in the octave of C4 + tonic."""
    third = 3 if minor else 4
    root = start_midi + tonic
    return [
        [root - 12, root, root + third, root + 7, root + 12 + third],
        [root - 7, root + 5, root + 5 + third, root + 12, root + 12 + 5],
        [root - 5, root + 7, root + 11, root + 14, root + 17, root + 12 + 2],
        [root - 12, root, root + third, root + 7, root + 12],
    ]


def render(chords, step=0.5):
    """``RawSamples`` ``(samples,)``: the chords one every ``step`` seconds, each note a struck tone."""
    x = np.zeros(int((len(chords) * step + 1.0) * RATE))
    for i, chord in enumerate(chords):
        at = int(i * step * RATE)
        for midi in chord:
            piece = tone(midi, 0.9, 2000.0)
            x[at : at + piece.size] += piece
    return np.clip(x, -32768, 32767).astype(np.int16)


def analysed(x):
    """``NoteStrengths`` ``(windows, 88)`` of a mono signal, as a job makes them."""
    return floor_analysis(analyze_channels(x, x, RATE, 4096, step=buffer_step(RATE))).frames


def key_data(x, rate=RATE, key_half_life=DEFAULT_KEY_HALF_LIFE, left=None, right=None):
    left = x if left is None else left
    right = x if right is None else right
    values = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    frames = int(len(left) / rate * FPS)
    return recent_note_data(values, left, right, rate, FPS, frames, DEFAULT_HALF_LIFE, key_half_life).key


def sc001():
    print("SC-001: V7 cadences with a melody, 12 s each, frames after 4 s")
    rows = []
    for minor in (False, True):
        for tonic in range(12):
            data = key_data(render(cadence(tonic, minor) * 6))
            late = slice(int(4 * FPS), None)
            lead = float((data.leaders[late] == tonic).mean())
            right, other = (1, 0) if minor else (0, 1)
            ahead = float((data.quality_levels[late, right] > data.quality_levels[late, other]).mean())
            level = float(np.median(data.quality_levels[late, right]))
            rows.append((lead, ahead, level))
            print(f"   {NAMES[tonic]:2s} {'minor' if minor else 'major'}: tonic leads {lead:5.0%}, right quality ahead {ahead:5.0%}, its median level {level:.2f}")
    rows = np.array(rows)
    print(f"   all 24: tonic leads {rows[:, 0].mean():.0%} (worst {rows[:, 0].min():.0%}), right quality ahead {rows[:, 1].mean():.0%} (worst {rows[:, 1].min():.0%}), median level {np.median(rows[:, 2]):.2f}")
    for name, chords in (("single note C5, repeated", [[72]] * 24), ("tonic and fifth C4 + G4", [[60, 67]] * 24)):
        data = key_data(render(chords))
        late = slice(int(4 * FPS), None)
        print(f"   {name}: leader {NAMES[int(np.bincount(data.leaders[late] % 12).argmax())]}, quality levels max {data.quality_levels[late].max(axis=0).round(2).tolist()}")


def sc002():
    print("SC-002: 20 s in one key, then 20 s in another, default key half-life")
    for (a, minor_a), (b, minor_b) in (((0, False), (9, False)), ((0, False), (7, False)), ((0, False), (3, False)), ((9, True), (2, True))):
        x = render(cadence(a, minor_a) * 10 + cadence(b, minor_b) * 10)
        data = key_data(x)
        after = data.leaders[int(20 * FPS) :]
        hits = np.flatnonzero(after == b)
        if hits.size:
            first = int(hits[0])
            share = float((after[first:] == b).mean())
            print(f"   {NAMES[a]} {'minor' if minor_a else 'major'} -> {NAMES[b]} {'minor' if minor_b else 'major'}: new tonic leads after {first / FPS:4.1f} s, then {share:5.0%} of the frames")
        else:
            print(f"   {NAMES[a]} -> {NAMES[b]}: the new tonic never leads")


def kk_key(pitch_total):
    best = None
    for tonic in range(12):
        for quality, profile in (("major", KK_MAJOR), ("minor", KK_MINOR)):
            r = float(np.corrcoef(np.roll(profile, tonic), pitch_total)[0, 1])
            if best is None or r > best[0]:
                best = (r, tonic, quality)
    return best


def samples():
    print(f"SC-003 / SC-004: the nine sample files, key half-life {DEFAULT_KEY_HALF_LIFE:g} s, frames after 10 s")
    for name in FILES:
        path = ROOT / "backend" / "audio" / name
        if not path.exists():
            print(f"   {name}: missing")
            continue
        rate, left, right = read_wav(path, display_name=name)
        data = key_data(None, rate, DEFAULT_KEY_HALF_LIFE, left, right)
        r, tonic, quality = kk_key(data.votes.sum(axis=0) * 0 + _pitch_profile(left, right, rate))
        late = slice(int(10 * FPS), None)
        leaders = data.leaders[late]
        changes = int((np.diff(data.leaders[data.leaders >= 0]) != 0).sum())
        seconds = data.frame_count / FPS
        values, counts = np.unique(leaders[leaders >= 0], return_counts=True)
        top = ", ".join(f"{NAMES[v]} {c / leaders.size:.0%}" for v, c in sorted(zip(values, counts), key=lambda vc: -vc[1])[:3])
        lead = float((leaders == tonic).mean())
        second = float(np.mean([np.argsort(-row)[1] == tonic for row in data.votes[late]]))
        q = np.median(data.quality_levels[late], axis=0)
        print(
            f"   {name:18s} estimate {NAMES[tonic]} {quality} (r={r:.2f}): leads {lead:4.0%}, first or second {lead + second:4.0%} | "
            f"leaders {top} | {changes} changes, one per {seconds / max(changes, 1):4.1f} s | median major {q[0]:.2f}, minor {q[1]:.2f}"
        )


def _pitch_profile(left, right, rate):
    """The total amount of each pitch name over the file (for the Krumhansl-Kessler estimate), from the same starts."""
    from app.services.key_area import pitch_amounts
    from app.services.note_onsets import note_rises, start_moments
    from app.services.recent_notes import start_amounts

    values = floor_analysis(analyze_channels(left, right, rate, 4096, step=buffer_step(rate))).frames
    times, picks, owners, spans = start_moments(values, left, right, rate)
    return pitch_amounts(start_amounts(values, note_rises(values, spans), picks, owners, times.shape[0])).sum(axis=0)


def main() -> int:
    sc001()
    sc002()
    samples()
    return 0


if __name__ == "__main__":
    sys.exit(main())
