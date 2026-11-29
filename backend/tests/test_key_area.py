"""The two key areas (feature 049, revision 3): the signature votes, the energy of the pitch names, the fading, the frames and
the colormap places.

Everything is tested on small arrays made by hand, with no audio (the whole path through the analysis is measured by
``specs/049-key-area-quality/tools/verify_keys_rev3.py``).
"""

import math

import numpy as np
import pytest

from app.services import key_area as ka

C, CS, D, DS, E, F, FS, G, GS, A, AS, B = range(12)
WHITE = (C, D, E, F, G, A, B)


def column_of(pitch, octave=3):
    """An analysis column (0 = A1) of a pitch counted from C: C is column 3, 15, 27 ..."""
    return (pitch - ka.PITCH_OF_COLUMN_0) % 12 + 12 * octave


def amounts_of(*starts, amount=1.0):
    """``StartAmounts`` ``(starts, 84)``: each start a list of pitches (counted from C), each adding ``amount`` in octave 3."""
    out = np.zeros((len(starts), ka.NOTES))
    for row, pitches in enumerate(starts):
        for pitch in pitches:
            out[row, column_of(pitch)] += amount
    return out


def windows_of(*rows):
    """``NoteStrengths`` ``(windows, 88)``: each row a dict {column: strength}."""
    out = np.zeros((len(rows), 88))
    for w, row in enumerate(rows):
        for column, value in row.items():
            out[w, column] = value
    return out


# --- the key half-life ------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", [1, 16, 60, 30.0])
def test_a_whole_number_of_seconds_from_1_to_60_is_a_key_half_life(value):
    assert ka.check_key_half_life(value) == float(value)


@pytest.mark.parametrize("value", [0, 61, 2.5, True, "16", None, math.nan, math.inf])
def test_anything_else_is_refused_with_the_message(value):
    with pytest.raises(ValueError, match="key half-life"):
        ka.check_key_half_life(value)


def test_the_default_is_16_seconds():
    assert ka.DEFAULT_KEY_HALF_LIFE == 16.0


# --- the signature row --------------------------------------------------------------------------------------------------------------


def test_every_note_that_took_part_counts_once_whatever_its_amount_and_octaves_count_separately():
    amounts = amounts_of([C, E], [G])
    amounts[0, column_of(C)] = 0.3  # a soft C counts as much as a loud one
    amounts[0, column_of(C, 4)] = 0.9  # and its octave is another note
    counts = ka.pitch_counts(amounts)
    assert counts.shape == (2, 12)
    assert counts[0, C] == 2 and counts[0, E] == 1 and counts[0].sum() == 3 and counts[1, G] == 1 and counts[1].sum() == 1


@pytest.mark.parametrize("amounts", [np.zeros((2, 83)), np.zeros(84), -np.ones((1, 84)), [[math.nan] * 84]])
def test_pitch_counts_refuse_what_is_not_start_amounts(amounts):
    with pytest.raises(ValueError):
        ka.pitch_counts(amounts)


def test_an_f_votes_for_every_key_but_those_with_an_f_sharp_in_their_signature_except_f_sharp_itself():
    # F# major holds E#, the same pitch as F (and it is Gb major, which holds F): the audio cannot tell them apart, so an F
    # votes for F# as well, and every pitch votes for exactly seven keys
    votes = ka.signature_points(ka.pitch_counts(amounts_of([F])))[0]
    assert [k for k in range(12) if votes[k] == 0] == sorted([G, D, A, E, B])
    assert all(votes[k] == 1 for k in (C, F, AS, DS, GS, CS, FS))


def test_each_note_votes_for_the_seven_keys_whose_major_scale_holds_it():
    for pitch in range(12):
        votes = ka.signature_points(ka.pitch_counts(amounts_of([pitch])))[0]
        assert votes.sum() == 7
        assert all(votes[key] == (1 if (pitch - key) % 12 in ka.MAJOR_SCALE else 0) for key in range(12))


def test_the_white_keys_favour_c_alone():
    votes = ka.signature_points(ka.pitch_counts(amounts_of(list(WHITE))))[0]
    assert votes[C] == 7 and (np.delete(votes, C) < 7).all()  # every other signature misses at least one white key
    assert votes[F] == votes[G] == 6  # the neighbours on the circle of fifths miss one each (B, F)


def test_a_minor_key_shows_as_its_relative_majors_signature():
    a_minor = amounts_of([A, C, E], [D, F, A], [E, GS, B, D], [A, C, E])  # harmonic minor: the G# of the dominant
    votes = ka.signature_points(ka.pitch_counts(a_minor)).sum(axis=0)
    assert votes.argmax() == C  # one G# is outvoted by the Fs (and Cs ...) of the other chords


# --- the energy row ---------------------------------------------------------------------------------------------------------------


def test_the_energy_notes_are_the_five_strongest_neighbour_peaks():
    row = {column_of(C, o): 10.0 - o for o in range(7)}  # seven Cs, the lower the stronger
    row[column_of(C, 0) + 1] = 4.0  # C#, weaker than its neighbour C: a candidate (not weaker than D, 0)
    values = windows_of(row)
    chosen = ka.energy_notes(values)[0]
    assert chosen.sum() == 5 and all(chosen[column_of(C, o)] for o in range(5)) and not chosen[column_of(C, 5)]


def test_a_note_weaker_than_a_neighbour_adds_no_energy():
    values = windows_of({column_of(C): 8.0, column_of(CS): 5.0, column_of(D): 6.0})  # C# is a valley between C and D
    chosen = ka.energy_notes(values)[0]
    assert chosen[column_of(C)] and chosen[column_of(D)] and not chosen[column_of(CS)]


def test_a_tie_for_the_last_place_goes_to_the_lower_note():
    values = windows_of({column_of(p, octave): 1.0 for p in (C, E, G) for octave in (1, 3)})  # six equal notes
    chosen = ka.energy_notes(values)[0]
    assert chosen.sum() == 5 and not chosen[column_of(G, 3)]  # the highest is left out


def test_the_energy_is_the_strength_as_a_share_of_the_file_peak_times_the_window_time_summed_by_pitch():
    values = windows_of({column_of(D): 4.0, column_of(D, 4): 2.0, column_of(A): 1.0}, {column_of(D): 2.0})
    energy = ka.pitch_energy(values)
    assert energy.shape == (2, 12)
    assert energy[0, D] == pytest.approx((4.0 + 2.0) / 4.0 * 0.06) and energy[0, A] == pytest.approx(0.25 * 0.06)
    assert energy[1, D] == pytest.approx(0.5 * 0.06) and energy[1].sum() == pytest.approx(energy[1, D])


def test_louder_and_longer_notes_give_more_energy():
    # C at 4 for one window, E at a quarter of that for four windows, G at a quarter for eight: loudness times time
    energy = ka.pitch_energy(windows_of({column_of(C): 4.0}, *[{column_of(E): 1.0, column_of(G): 1.0}] * 4, *[{column_of(G): 1.0}] * 4)).sum(axis=0)
    assert energy[C] == pytest.approx(0.06) and energy[E] == pytest.approx(0.06) and energy[G] == pytest.approx(0.12)


def test_a_silent_file_has_no_energy():
    assert (ka.pitch_energy(np.zeros((5, 88))) == 0).all()


# --- the fading and the frames ------------------------------------------------------------------------------------------------------


def test_the_totals_fade_by_the_half_life_between_events():
    points = np.zeros((2, 12))
    points[0, C] = 8.0
    points[1, G] = 1.0
    after = ka.fade_votes([1.0, 5.0], points, 4.0)
    assert after[0, C] == 8.0 and after[1, C] == pytest.approx(4.0) and after[1, G] == 1.0


def test_fade_votes_refuses_bad_events():
    with pytest.raises(ValueError):
        ka.fade_votes([2.0, 1.0], np.zeros((2, 12)), 16)
    with pytest.raises(ValueError):
        ka.fade_votes([1.0], np.zeros((2, 12)), 16)


def test_a_frame_takes_the_totals_after_its_last_event_faded_to_its_moment():
    points = np.zeros((2, 12))
    points[0, C] = 2.0
    points[1, D] = 2.0
    after = ka.fade_votes([1.0, 3.0], points, 2.0)
    votes = ka.frame_votes([1.0, 3.0], after, [0.5, 1.0, 2.0, 3.0, 5.0], 2.0)
    assert (votes[0] == 0).all()  # before the first event
    assert votes[1, C] == 2.0 and votes[2, C] == pytest.approx(2.0 / math.sqrt(2))
    assert votes[3, C] == pytest.approx(1.0) and votes[3, D] == 2.0 and votes[4, D] == pytest.approx(1.0)


def test_a_frame_holds_what_an_event_with_no_points_at_its_moment_would_hold_so_the_frame_rate_changes_nothing():
    points = np.random.default_rng(1).random((6, 12))
    times = [0.2, 0.9, 1.4, 2.0, 3.3, 4.1]
    after = ka.fade_votes(times, points, 5.0)
    for moment in (0.45, 1.4, 2.65, 4.5):
        late = [t for t in times if t <= moment]
        alone = ka.fade_votes(late + [moment], np.vstack([points[: len(late)], np.zeros(12)]), 5.0)[-1]
        assert np.allclose(ka.frame_votes(times, after, [moment], 5.0)[0], alone)


def test_the_key_levels_are_shares_of_the_largest_of_the_row():
    levels = ka.key_levels([[2.0, 1.0] + [0.0] * 10, [0.0] * 12])
    assert levels[0, 0] == 1.0 and levels[0, 1] == 0.5 and (levels[1] == 0).all()


# --- both rows together -------------------------------------------------------------------------------------------------------------


def test_key_area_data_has_one_row_per_frame_in_every_field():
    amounts = amounts_of(list(WHITE), [D, F, A])
    values = windows_of(*[{column_of(D): 5.0, column_of(A): 2.0}] * 20)
    data = ka.key_area_data([0.1, 0.6], amounts, values, (np.arange(15) + 0.5) / 10, 16)
    assert data.frame_count == 15
    for field in (data.signature_votes, data.energy_votes, data.signature_levels, data.energy_levels):
        assert field.shape == (15, 12)
    assert (data.signature_votes[0] == 0).all()  # before the first start
    assert data.signature_levels[-1].argmax() == C  # the white keys and a D minor triad: C's signature
    assert data.energy_levels[-1].argmax() == D  # the loudest note is D


def test_a_mode_on_the_white_keys_shows_c_in_the_signature_row_and_its_centre_in_the_energy_row():
    dorian = amounts_of([D, F, A], [C, E, G], [D, F, A], [G, B, D])  # D dorian: i, VII, i, IV
    values = windows_of(*([{column_of(D): 6.0, column_of(F): 3.0, column_of(A): 3.0}] * 10 + [{column_of(C): 3.0, column_of(E): 2.0}] * 3))
    data = ka.key_area_data([0.0, 0.3, 0.6, 0.9], dorian, values, [0.75], 16)
    assert data.signature_levels[0].argmax() == C and data.energy_levels[0].argmax() == D


def test_no_starts_and_silence_give_no_votes_anywhere():
    data = ka.key_area_data([], np.zeros((0, 84)), np.zeros((10, 88)), (np.arange(5) + 0.5) / 10, 16)
    assert data.frame_count == 5 and (data.signature_votes == 0).all() and (data.energy_votes == 0).all()
    assert (data.signature_levels == 0).all() and (data.energy_levels == 0).all()


def test_the_inputs_are_not_changed():
    amounts = amounts_of([C, E])
    values = windows_of({column_of(C): 2.0})
    a, v = amounts.copy(), values.copy()
    ka.key_area_data([0.5], amounts, values, [1.0], 16)
    assert np.array_equal(a, amounts) and np.array_equal(v, values)


def test_key_area_data_refuses_a_bad_half_life_and_mismatched_starts():
    with pytest.raises(ValueError, match="key half-life"):
        ka.key_area_data([0.5], amounts_of([C]), np.zeros((2, 88)), [1.0], 0)
    with pytest.raises(ValueError):
        ka.key_area_data([0.5, 0.7], amounts_of([C]), np.zeros((2, 88)), [1.0], 16)
