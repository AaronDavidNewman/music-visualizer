"""Retune Music Character's Rhythmic scale (low, high) for a variant of added_starts_variants.py (2026-12-09).

The scale maps the median fit (twice the Response time either side) to 0-1; right is above 2/3 in rhythmic sections and below 1/3 in
the others (score_rhythm.py). The search maximises the mean of the rhythmic and not-rhythmic shares (each section kind counts the
same), and prints the leave-one-file-out result as a check against over-fitting.

    backend/.venv/Scripts/python.exe docs/tools/tune_rhythmic_scale.py VARIANT
"""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from score_rhythm import TRUTH, WINDOW, load  # first: it puts backend/ on the path

import added_starts_variants as av

from app.services import rhythm_templates as rt
from app.services.music_character import DEFAULT_RESPONSE


def fits_for(variant: str, rec) -> np.ndarray:
    captured = {}
    original = rt.rhythmic_fit

    def capture(reading, n, response):
        out = original(reading, n, response)
        captured["fit"] = out
        return out

    rt.rhythmic_fit = capture
    try:
        av.METHODS[variant](rec)
    finally:
        rt.rhythmic_fit = original
    return captured["fit"]


def labels(sections, count):
    lab = np.full(count, -1)
    for sec in sections:
        if sec.get("rhythmic") is None:
            continue
        a, b = int(sec["from"] / WINDOW), min(int(sec["to"] / WINDOW), count)
        lab[a:b] = 1 if sec["rhythmic"] else 0
    return lab


def balanced(data, low, high):
    right = {0: [0, 0], 1: [0, 0]}
    for fit, lab in data:
        level = np.clip((fit - low) / (high - low), 0, 1)
        for k in (0, 1):
            sel = lab == k
            ok = level[sel] > 2 / 3 if k else level[sel] < 1 / 3
            right[k][0] += int(ok.sum())
            right[k][1] += int(sel.sum())
    shares = [right[k][0] / max(right[k][1], 1) for k in (0, 1)]
    return (shares[0] + shares[1]) / 2, shares


def search(data):
    best = None
    for low in np.arange(0.20, 1.00, 0.01):
        for width in np.arange(0.05, 0.40, 0.01):
            score, shares = balanced(data, low, low + width)
            if best is None or score > best[0] + 1e-12:
                best = (score, low, low + width, shares)
    return best


def main():
    variant = sys.argv[1]
    cache = Path(tempfile.gettempdir()) / "rhythm-score-cache"
    store = Path(tempfile.gettempdir()) / f"rhythmic-fits-{variant}.npz"
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))["recordings"]
    if store.exists():
        saved = np.load(store, allow_pickle=True)
        data = list(saved["data"])
    else:
        data = []
        for entry in truth:
            rec = load(entry["file"], cache)
            fit = fits_for(variant, rec)
            data.append((fit, labels(entry["sections"], fit.shape[0])))
        np.savez(store, data=np.array(data, dtype=object))
    score, low, high, shares = search(data)
    print(f"{variant}: best scale {low:.2f}-{high:.2f}: not rhythmic {shares[0]:.1%}, rhythmic {shares[1]:.1%}, mean {score:.1%}")
    current = balanced(data, 0.40, 0.55)
    print(f"  at today's 0.40-0.55: not rhythmic {current[1][0]:.1%}, rhythmic {current[1][1]:.1%}")
    outs = []
    for i, entry in enumerate(truth):
        rest = data[:i] + data[i + 1:]
        _, lo, hi, _ = search(rest)
        _, sh = balanced([data[i]], lo, hi)
        lab = data[i][1]
        parts = [f"{'not ' if k == 0 else ''}rhythmic {sh[k]:.0%}" for k in (0, 1) if (lab == k).any()]
        outs.append(f"  left out {entry['file']:22} scale {lo:.2f}-{hi:.2f}: " + ", ".join(parts))
    print("\n".join(outs))
    for (fit, lab), entry in zip(data, truth):
        level = np.clip((fit - low) / (high - low), 0, 1)
        parts = []
        for k in (0, 1):
            sel = lab == k
            if sel.any():
                ok = level[sel] > 2 / 3 if k else level[sel] < 1 / 3
                parts.append(f"{'not ' if k == 0 else ''}rhythmic {ok.mean():.0%} (median fit {np.median(fit[sel]):.2f})")
        print(f"  {entry['file']:22} " + ", ".join(parts))


if __name__ == "__main__":
    main()
