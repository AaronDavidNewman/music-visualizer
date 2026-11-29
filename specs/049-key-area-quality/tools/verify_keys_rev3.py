"""Measure the two key areas of feature 049's revision 3 (nothing is asserted: the numbers are a result to look at).

Usage (from the repository root, with the backend's interpreter):

    backend/.venv/Scripts/python.exe specs/049-key-area-quality/tools/verify_keys_rev3.py

Everything goes through the real path of a job (``verify_keys.key_data``) at 10 frames a second, the default key half-life:

* **Cadences**: I-IV-V7-I (major) and i-iv-V7-i (harmonic minor) in all 12 keys, 12 s each: the share of the frames after 4 s in
  which the signature row's leader is the key's signature (the major tonic, or the relative major of a minor key) and the
  energy row's leader is the tonic.
* **Modes**: D dorian and G mixolydian (the white keys, chords and melody centred on D or G): the signature row should lead
  C, the energy row D or G.
* **Recordings**: the nine sample files, frames after 10 s: each row's most frequent leader and its share, against the
  Krumhansl-Kessler estimate of the whole file (an estimate, not the truth), and how often each leader changes.

Arrays (the shapes and meanings are those of ``backend/app/services/array_types.py``): the synthetic audio is ``RawSamples``
``(samples,)``; the key data is a ``KeyAreaData`` with ``KeyVotes`` and ``KeyLevels`` ``(frames, 12)``.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from verify_keys import FILES, FPS, NAMES, ROOT, cadence, key_data, kk_key, render  # noqa: E402

from app.services.note_analysis import read_wav  # noqa: E402


def leaders(votes):
    """The leader of each frame (the lowest from C on a tie), -1 without votes. ``votes``: ``KeyVotes`` ``(frames, 12)``."""
    out = votes.argmax(axis=1)
    out[votes.max(axis=1) <= 0] = -1
    return out


def cadences():
    print("Cadences, 12 s each, frames after 4 s: signature leads the key signature / energy leads the tonic")
    rows = []
    for minor in (False, True):
        for tonic in range(12):
            data = key_data(render(cadence(tonic, minor) * 6))
            late = slice(int(4 * FPS), None)
            signature = (tonic + 3) % 12 if minor else tonic
            s = float((leaders(data.signature_votes[late]) == signature).mean())
            e = float((leaders(data.energy_votes[late]) == tonic).mean())
            rows.append((s, e))
            got_s = NAMES[int(np.bincount(leaders(data.signature_votes[late]) % 12, minlength=12).argmax())]
            got_e = NAMES[int(np.bincount(leaders(data.energy_votes[late]) % 12, minlength=12).argmax())]
            print(f"   {NAMES[tonic]:2s} {'minor' if minor else 'major'}: signature {NAMES[signature]:2s} {s:5.0%} (mostly {got_s:2s}), energy {NAMES[tonic]:2s} {e:5.0%} (mostly {got_e:2s})")
    rows = np.array(rows)
    print(f"   major: signature {rows[:12, 0].mean():.0%}, energy {rows[:12, 1].mean():.0%}; minor: signature {rows[12:, 0].mean():.0%}, energy {rows[12:, 1].mean():.0%}")


def modal(tonic_midi):
    """White-key chords and a melody centred on ``tonic_midi`` (D4 = 62 for dorian, G3 = 55 for mixolydian): i, the chord a
    step below, i, the chord a fourth up, each with its root in the bass and the tonic often in the melody."""
    white = [0, 2, 4, 5, 7, 9, 11]

    def triad(root):
        idx = white.index(root % 12)
        return [root - 12] + [root + (white[(idx + k) % 7] - white[idx]) % 12 for k in (0, 2, 4)]

    r = tonic_midi
    below = r - 2
    fourth = r + 5
    return [triad(r) + [r + 12], triad(below) + [r + 12 + 2], triad(r) + [r + 12], triad(fourth) + [r + 12]]


def modes():
    print("Modes on the white keys, 16 s each, frames after 4 s")
    for name, tonic_midi in (("D dorian", 62), ("G mixolydian", 55), ("E phrygian", 64)):
        data = key_data(render(modal(tonic_midi) * 8))
        late = slice(int(4 * FPS), None)
        s = leaders(data.signature_votes[late])
        e = leaders(data.energy_votes[late])
        print(f"   {name}: signature leads C {float((s == 0).mean()):5.0%}, energy leads {NAMES[tonic_midi % 12]} {float((e == tonic_midi % 12).mean()):5.0%}"
              f" (mostly {NAMES[int(np.bincount(e % 12, minlength=12).argmax())]})")


def recordings():
    print("Recordings, frames after 10 s: most frequent leader of each row, against the Krumhansl-Kessler estimate")
    for name in FILES:
        path = ROOT / "backend" / "audio" / name
        if not path.exists():
            print(f"   {name}: missing")
            continue
        rate, left, right = read_wav(path)
        data = key_data(left, rate, left=left, right=right)
        late = slice(int(10 * FPS), None)
        total = data.energy_votes.sum(axis=0)
        r, tonic, quality = kk_key(total)
        signature_of_kk = (tonic + 3) % 12 if quality == "minor" else tonic
        parts = []
        for row, votes in (("signature", data.signature_votes), ("energy", data.energy_votes)):
            lead = leaders(votes[late])
            counts = np.bincount(lead % 12, minlength=12)
            top = int(counts.argmax())
            changes = int((np.diff(lead) != 0).sum())
            minutes = max(lead.size / FPS / 60, 1e-9)
            parts.append(f"{row} {NAMES[top]:2s} {counts[top] / lead.size:4.0%} ({changes / minutes:4.1f} changes/min)")
        print(f"   {name:18s} KK {NAMES[tonic]} {quality} (r {r:.2f}, signature {NAMES[signature_of_kk]}): " + ", ".join(parts))


if __name__ == "__main__":
    cadences()
    modes()
    recordings()
