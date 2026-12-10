"""Variants of the flux starts that voice_starts adds (score_rhythm plug-in), after the user's report (2026-12-09) that Thunderer's
Rhythmic level drops at 72-100 s and from 110 s while the quarter notes go on in the low brass.

Diagnosis (thunderer_diag3): in Thunderer the added bass flux starts come at 6-9 a second and land on the 8th grid at chance (20-30%,
chance 29%), while the rise starts (2.3 a second, the quarters) land 65-100%; the fit is divided by the weight of all the starts, so the
noise dilutes it below the Rhythmic cut. Piano-120's beat divided in 3 was read right only through that noise (random starts at 1/3 and
2/3 of the beat fed the triplet cue).

The variants replace ``rhythm_templates.start_sets`` with one set of starts used for both the reading and the Rhythmic fit (as before
revision 1), and use the scale of that time, 0.40-0.55:

* ``base``: the app before revision 1 (all the starts for both).
* ``nobass``: no flux starts added to the bass; ``rF``: added starts only from flux peaks above F x the local median.
* ``half``: the added starts count half; ``confirmQ``: an added start is kept only where the voice's notes rise in the 60 ms windows
  around it by at least Q x the median rise of the voice's picked starts.
* ``nbr3-...``: no bass, r3, with changes to the triplet cue (``figF``; ``swF`` against swing only; ``stF`` against straight 8ths when
  nothing is at the half beat) and to the fine slots (``ss100``: no 16ths or sixths under 100 ms apart; ``no6``: no sixths).

The result (``ALL`` of score_rhythm): the clean starts everywhere need ss100 + fig3 to keep piano-120's meter, a knife edge (fig2.5 loses
piano-120, fig4 breaks invention and sonata) that costs tempo (93.1 -> 91.2%). Revision 1 of feature 055 keeps all the starts for the
reading and re-scores the path's hypotheses with the clean starts (nobass, r3) for the Rhythmic fit only, scale 0.52-0.67: that is the
app (``product``, also ``cleanfit`` here): Rhythmic 86.4 -> 93.9%, the reading unchanged.

    backend/.venv/Scripts/python.exe docs/tools/score_rhythm.py --plugin docs/tools/added_starts_variants.py --methods base,nobass,...
"""

import inspect

import numpy as np

from app.services import music_character as mc
from app.services import rhythm_templates as rt
from app.services import voice_starts as vs

from score_rhythm import method_product

OLD_SCALE = (0.40, 0.55)  # the Rhythmic scale before revision 1


def make_starts(add_voices=("bass", "middle", "top"), added_weight=1.0, confirm=None, factor=None):
    """A ``VoiceStarts`` maker: the rise starts, with flux starts added in ``add_voices`` from peaks above ``factor`` x the local median."""

    def starts(windows, rises, spans, left, right, sample_rate):
        rate = vs._check_rate(sample_rate)
        strengths = np.asarray(windows, dtype=np.float64)
        flux, times = vs.band_flux(left, right, rate)
        trills = [(float(f) * vs.WINDOW_SECONDS, (float(l) + 1) * vs.WINDOW_SECONDS + vs.TRILL_TAIL, int(lo)) for f, l, lo in np.asarray(spans).reshape(-1, 3)]
        columns = list(vs.FLUX_BANDS)
        voices = {}
        for name, (low, high) in vs.VOICES.items():
            voice = vs._rise_voice(rises, low, high, left, right, rate)
            if name not in add_voices or not flux.shape[0]:
                voices[name] = voice
                continue
            peaks, power = vs.flux_peaks(flux[:, columns.index(name)], times, vs.LOCAL_FACTOR if factor is None else factor)
            keep = power >= vs.ADD_RELATIVE
            peaks, power = peaks[keep], power[keep]
            if confirm is not None and peaks.size:
                total = rises[:, low:high].sum(axis=1)
                picked = vs.pick_onsets(total)
                ref = float(np.median(total[np.clip(np.rint(picked / vs.WINDOW_SECONDS - 0.5).astype(int), 0, total.size - 1)])) if picked.size else 1.0
                idx = np.clip(np.rint(peaks / vs.WINDOW_SECONDS - 1).astype(int), 0, total.size - 1)
                near = np.max(np.stack([total[np.clip(idx + d, 0, total.size - 1)] for d in (-1, 0, 1)]), axis=0)
                keep = near >= confirm * ref
                peaks, power = peaks[keep], power[keep]
            reaching = [(f, l) for f, l, lo in trills if high > lo - 1]
            merged = vs._merge_voice(voice, peaks, power, low, high, strengths, reaching)
            if added_weight != 1.0 and merged.times.size != voice.times.size:
                old = np.isin(np.round(merged.times, 9), np.round(voice.times, 9))
                merged = vs.Voice(merged.times, np.where(old, merged.accents, merged.accents * added_weight), merged.repeats, merged.notes)
            voices[name] = merged
        return vs.VoiceStarts(voices["bass"], voices["middle"], voices["top"])

    return starts


# template_scores with the experimental triplet cue and fine-slot switches (the source of the app's function, patched)
_SOURCE = inspect.getsource(rt.template_scores)
_OLD_FIGURE = """            if (meter == 3 or (swing is not None and swing > 0.5)) and pooled.size:
                tol3 = min(TOL, 0.4 * beat / 6)
                near = [_nearest_distance(pooled, beat_times + third * beat) <= tol3 for third in (1 / 3, 2 / 3)]
                figure = (beat_band @ (near[0] & near[1]).astype(np.float64)) * mean_weight[:, None] * TRIPLET_FIGURE
                base = base + figure if meter == 3 else base - figure
"""
_NEW_FIGURE = """            if pooled.size:
                tol3 = min(TOL, 0.4 * beat / 6)
                near = [_nearest_distance(pooled, beat_times + third * beat) <= tol3 for third in (1 / 3, 2 / 3)]
                mask = near[0] & near[1]
                factor = 1.0 if meter == 3 else SWING_FIGURE
                if meter == 2 and swing == 0.5:
                    mask = mask & (_nearest_distance(pooled, beat_times + 0.5 * beat) > tol3)
                    factor = STRAIGHT_FIGURE
                figure = (beat_band @ mask.astype(np.float64)) * mean_weight[:, None] * TRIPLET_FIGURE * factor
                base = base + figure if meter == 3 else base - figure
"""
_OLD_SLOTS = "            fractions, levels = slot_table(meter, swing)\n"
_NEW_SLOTS = _OLD_SLOTS + """            if len(fractions) > 2 and (beat / len(fractions) < MIN_SUBSUB or (meter == 3 and NO_SIXTHS)):
                keep = levels != SUBSUB
                fractions, levels = fractions[keep], levels[keep]
"""
assert _OLD_FIGURE in _SOURCE and _OLD_SLOTS in _SOURCE
_PATCHED = {}
exec(_SOURCE.replace(_OLD_FIGURE, _NEW_FIGURE).replace(_OLD_SLOTS, _NEW_SLOTS), rt.__dict__, _PATCHED)
rt.SWING_FIGURE, rt.STRAIGHT_FIGURE, rt.MIN_SUBSUB, rt.NO_SIXTHS = 1.0, 0.0, 0.0, False


def method(figure=None, swing_figure=None, straight_figure=None, min_subsub=None, no_sixths=False, **kwargs):
    """The reading and the Rhythmic fit from one variant set of starts (``kwargs`` as for make_starts), at the old scale."""

    def run(rec):
        names = ("start_sets", "TRIPLET_FIGURE", "template_scores", "SWING_FIGURE", "STRAIGHT_FIGURE", "MIN_SUBSUB", "NO_SIXTHS")
        saved = {n: getattr(rt, n) for n in names}
        saved_scale = mc.RHYTHMIC_SCALE
        maker = make_starts(**kwargs)

        def start_sets(*args):
            starts = maker(*args)
            return starts, starts

        rt.start_sets = start_sets
        mc.RHYTHMIC_SCALE = OLD_SCALE
        if figure is not None:
            rt.TRIPLET_FIGURE = figure
        if swing_figure is not None or straight_figure is not None or min_subsub is not None or no_sixths:
            rt.template_scores = _PATCHED["template_scores"]
            rt.SWING_FIGURE = 1.0 if swing_figure is None else swing_figure
            rt.STRAIGHT_FIGURE = 0.0 if straight_figure is None else straight_figure
            rt.MIN_SUBSUB = 0.0 if min_subsub is None else min_subsub
            rt.NO_SIXTHS = no_sixths
        try:
            return method_product(rec)
        finally:
            for n, v in saved.items():
                setattr(rt, n, v)
            mc.RHYTHMIC_SCALE = saved_scale

    return run


METHODS = {
    "cleanfit": method_product,  # revision 1 is the app
    "base": method(),
    "nobass": method(add_voices=("middle", "top")),
    "half": method(added_weight=0.5),
    "confirm0.1": method(confirm=0.1),
    "confirm0.25": method(confirm=0.25),
    "nobass-c0.25": method(add_voices=("middle", "top"), confirm=0.25),
    "r3": method(factor=3.0),
    "nobass-r3": method(add_voices=("middle", "top"), factor=3.0),
    "nobass-r2.5": method(add_voices=("middle", "top"), factor=2.5),
    "nobass-r4": method(add_voices=("middle", "top"), factor=4.0),
    "nbr3-fig3": method(add_voices=("middle", "top"), factor=3.0, figure=3.0),
    "nbr3-fig4": method(add_voices=("middle", "top"), factor=3.0, figure=4.0),
    "nbr3-fig6": method(add_voices=("middle", "top"), factor=3.0, figure=6.0),
    "nbr3-sw2": method(add_voices=("middle", "top"), factor=3.0, swing_figure=2.0),
    "nbr3-sw3": method(add_voices=("middle", "top"), factor=3.0, swing_figure=3.0),
    "nbr3-sw5": method(add_voices=("middle", "top"), factor=3.0, swing_figure=5.0),
    "nbr3-st1": method(add_voices=("middle", "top"), factor=3.0, straight_figure=1.0),
    "nbr3-st1-sw2": method(add_voices=("middle", "top"), factor=3.0, straight_figure=1.0, swing_figure=2.0),
    "nbr3-st2-sw2": method(add_voices=("middle", "top"), factor=3.0, straight_figure=2.0, swing_figure=2.0),
    "nbr3-ss100": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1),
    "nbr3-ss120": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.12),
    "nbr3-no6": method(add_voices=("middle", "top"), factor=3.0, no_sixths=True),
    "nbr3-ss100-fig3": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1, figure=3.0),
    "nbr3-ss100-fig2.5": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1, figure=2.5),
    "nbr3-ss100-fig4": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1, figure=4.0),
    "nbr3-ss100-sw2": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1, swing_figure=2.0),
    "nbr3-ss100-st1sw2": method(add_voices=("middle", "top"), factor=3.0, min_subsub=0.1, swing_figure=2.0, straight_figure=1.0),
}
