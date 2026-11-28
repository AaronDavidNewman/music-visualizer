"""The numbers and the layout of the ``energy-graphs`` image type: the quasi-decibels (kept from feature 034) and the boxes of the
3D keyboard of feature 048.

Every expectation is worked out here with plain loops, not with the code under test.
"""

import math

import numpy as np
import pytest

from app.services import energy_graphs as eg
from app.services.energy_graphs import quasi_db
from app.services.note_analysis import NOTE_COUNT


def oracle_quasi_db(window, peak):
    """20 log10(amp) / (20 log10(peak)) for a sounding note, clamped at 0; 0 for a silent note and when the peak is 1 or less."""
    if peak <= 1:
        return [0.0] * 84
    return [max(0.0, 20 * math.log10(a) / (20 * math.log10(peak))) if a > 0 else 0.0 for a in window[:84]]


# --- quasi-decibels ----------------------------------------------------------------------------


def test_the_loudest_note_of_the_file_gets_1_and_a_note_a_tenth_as_loud_gets_the_ratio_of_the_decibel_values():
    values = np.zeros((2, NOTE_COUNT))
    values[0, 5] = 1000.0
    values[1, 6] = 100.0  # 20 log10(100) / 20 log10(1000) = 40 / 60
    got = quasi_db(values)
    assert got.shape == (2, 84) and got.dtype == np.float64
    assert got[0, 5] == 1.0
    assert got[1, 6] == pytest.approx(40.0 / 60.0, rel=1e-12)


def test_quasi_db_agrees_with_the_oracle_on_random_windows():
    rng = np.random.default_rng(4)
    values = rng.random((40, NOTE_COUNT)) * 500
    values[rng.random(values.shape) < 0.4] = 0.0
    got = quasi_db(values)
    peak = values[:, :84].max()
    for w in range(40):
        assert got[w].tolist() == pytest.approx(oracle_quasi_db(values[w], peak), rel=1e-12, abs=1e-15)


def test_the_peak_is_the_largest_of_the_84_notes_not_of_the_four_extra_columns():
    values = np.zeros((1, NOTE_COUNT))
    values[0, 3] = 100.0
    values[0, 86] = 1e6  # not a piano note
    assert quasi_db(values)[0, 3] == 1.0


def test_a_silent_note_gets_nothing_and_an_amplitude_under_1_is_clamped_at_0():
    values = np.zeros((1, NOTE_COUNT))
    values[0, 0] = 1000.0
    values[0, 1] = 0.5  # 20 log10(0.5) is negative: clamped
    values[0, 2] = 1.0  # exactly 0 dB
    got = quasi_db(values)[0]
    assert got[1] == 0.0 and got[2] == 0.0 and got[3] == 0.0 and (got >= 0).all()


@pytest.mark.parametrize("loudest", [1.0, 0.9, 0.01])
def test_a_file_whose_loudest_amplitude_is_1_or_less_gets_nothing_at_all(loudest):
    values = np.zeros((2, NOTE_COUNT))
    values[0, 0] = loudest
    values[1, 7] = loudest / 2
    assert quasi_db(values).sum() == 0.0


def test_a_silent_file_gets_nothing():
    assert quasi_db(np.zeros((3, NOTE_COUNT))).sum() == 0.0


def test_a_given_peak_overrides_the_one_of_the_array():
    values = np.zeros((1, NOTE_COUNT))
    values[0, 0] = 100.0
    assert quasi_db(values, peak=10000.0)[0, 0] == pytest.approx(0.5, rel=1e-12)
    assert quasi_db(values, peak=1.0).sum() == 0.0
    for bad in (-1.0, float("nan"), True, "x"):
        with pytest.raises(ValueError):
            quasi_db(values, peak=bad)


@pytest.mark.parametrize(
    "bad",
    [np.zeros(NOTE_COUNT), np.zeros((3, 83)), -np.ones((2, NOTE_COUNT)), np.full((2, NOTE_COUNT), np.nan), np.full((2, NOTE_COUNT), np.inf)],
)
def test_quasi_db_refuses_what_is_not_note_values(bad):
    with pytest.raises(ValueError):
        quasi_db(bad)


def test_quasi_db_does_not_change_its_input():
    values = np.random.default_rng(0).random((4, NOTE_COUNT))
    before = values.copy()
    quasi_db(values)
    assert np.array_equal(values, before)


# --- the boxes of the keyboard ------------------------------------------------------------------------------------------------

NAMES = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"]  # column 0 is A1


def test_the_black_keys_are_c_sharp_d_sharp_f_sharp_g_sharp_and_a_sharp_of_every_octave():
    for note in range(84):
        assert eg.is_black_key(note) == NAMES[note % 12].endswith("#")
    assert sum(eg.is_black_key(n) for n in range(84)) == 35


def test_two_rows_of_42_the_low_notes_in_front_each_from_low_to_high_left_to_right():
    layout = eg._Layout(600, 400)
    front = [layout.corner(n) for n in range(42)]
    back = [layout.corner(n) for n in range(42, 84)]
    assert len({c[1] for c in front}) == 1 and len({c[1] for c in back}) == 1  # one base for each row
    assert back[0][1] < front[0][1]  # the back row is higher up in the picture
    for row in (front, back):
        xs = [c[0] for c in row]
        assert all(b > a for a, b in zip(xs, xs[1:]))
        assert len({round(b - a, 9) for a, b in zip(xs, xs[1:])}) == 1  # evenly spaced


def test_all_boxes_have_the_same_width_and_the_black_keys_are_three_quarters_of_the_white_ones():
    layout = eg._Layout(600, 400)
    heights = [layout.corner(n)[2] for n in range(84)]
    white = {h for n, h in enumerate(heights) if not eg.is_black_key(n)}
    black = {h for n, h in enumerate(heights) if eg.is_black_key(n)}
    assert len(white) == 1 and len(black) == 1
    assert black.pop() == pytest.approx(0.75 * white.pop())
    widths = [front[1][0] - front[0][0] for _, front, _ in layout.faces]  # in pixels: equal to within the rounding of a pixel
    assert max(widths) - min(widths) <= 1


def test_the_tops_of_the_back_row_are_above_the_tops_of_the_front_row():
    layout = eg._Layout(600, 400)
    highest_front_top = min(layout.corner(n)[1] - layout.corner(n)[2] for n in range(42)) - eg.DEPTH_Y
    lowest_back_top = max(layout.corner(n)[1] - layout.corner(n)[2] for n in range(42, 84))
    assert lowest_back_top < highest_front_top


def test_the_keyboard_fits_in_the_picture_with_its_labels():
    layout = eg._Layout(600, 400)
    xs = [p[0] for faces in layout.faces for face in faces for p in face]
    ys = [p[1] for faces in layout.faces for face in faces for p in face]
    assert min(xs) >= 0 and max(xs) < 600 and min(ys) > 30 and max(ys) < 380
