"""The numbers of the Energy graphs (feature 048, ``recent_notes``): what a start adds, the decay, the sections, the reference
and the color levels. Every expectation is worked out here by hand."""

import math

import numpy as np
import pytest

from app.services import recent_notes as rn
from app.services.buffer_interval import buffer_step
from app.services.noise_floor import floor_analysis
from app.services.note_analysis import NOTE_COUNT, analyze_channels

STEP = 0.06  # seconds between the analysis windows
RATE = 44100


# --- the setting ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", [0.25, 0.5, 2.5, 7.75, 10, 10.0])
def test_a_half_life_from_a_quarter_second_to_ten_seconds_in_quarters_is_accepted(value):
    assert rn.check_half_life(value) == float(value) and isinstance(rn.check_half_life(value), float)


@pytest.mark.parametrize("value", [0, 0.2, 0.3, 10.25, 11, -1, float("nan"), float("inf"), True, "2.5", None])
def test_any_other_half_life_is_refused_with_the_message(value):
    with pytest.raises(ValueError) as caught:
        rn.check_half_life(value)
    assert str(caught.value) == rn.HALF_LIFE_MESSAGE == "The decay half-life must be a number of seconds from 0.25 to 10 in steps of 0.25."


def test_the_default_half_life_is_two_and_a_half_seconds():
    assert rn.DEFAULT_HALF_LIFE == 2.5 and rn.check_half_life(rn.DEFAULT_HALF_LIFE) == 2.5


# --- what a start adds ---------------------------------------------------------------------------------------------------


def strengths(windows=5):
    return np.zeros((windows, NOTE_COUNT))


def test_a_note_takes_part_when_its_rise_is_at_least_half_of_the_largest_rise_of_the_window():
    values = strengths()
    values[2, [10, 20, 30, 40]] = [1000.0, 100.0, 10.0, 50.0]
    rises = np.zeros((5, 84))
    rises[2, [10, 20, 30, 40]] = [8.0, 4.0, 3.9, 0.0]  # 10 the largest; 20 exactly half; 30 just under; 40 did not rise
    got = rn.start_amounts(values, rises, np.array([2]), np.array([0]), 1)
    assert got.shape == (1, 84)
    assert got[0, 10] == 1.0  # the loudest note of the file: quasi-dB 1
    assert got[0, 20] == pytest.approx(2.0 / 3.0)  # log10(100) / log10(1000)
    assert got[0, 30] == 0.0 and got[0, 40] == 0.0 and got[0].sum() == pytest.approx(1 + 2 / 3)


def test_the_quasi_decibels_use_the_loudest_note_of_the_whole_file():
    values = strengths(6)
    values[1, 5] = 100.0
    values[4, 7] = 10000.0  # later, louder: the peak of the file
    rises = np.zeros((6, 84))
    rises[1, 5] = 1.0
    got = rn.start_amounts(values, rises, np.array([1]), np.array([0]), 1)
    assert got[0, 5] == pytest.approx(0.5)


def test_picks_merged_into_one_start_add_up_and_a_start_with_no_rise_adds_nothing():
    values = strengths()
    values[[1, 2], 3] = 1000.0
    values[2, 9] = 100.0
    rises = np.zeros((5, 84))
    rises[1, 3] = 2.0
    rises[2, 9] = 2.0
    got = rn.start_amounts(values, rises, np.array([1, 2, 4]), np.array([0, 0, 1]), 2)
    assert got[0, 3] == 1.0 and got[0, 9] == pytest.approx(2 / 3)
    assert got[1].sum() == 0.0  # window 4 has no rise


def test_a_note_weaker_than_a_neighbour_does_not_take_part():
    """The neighbour rule: C#4 (column 28) leaking from C4 (column 27) rises as much but is weaker, so only C4 takes part."""
    values = strengths()
    values[2, [27, 28]] = [1000.0, 990.0]
    rises = np.zeros((5, 84))
    rises[2, [27, 28]] = [8.0, 9.0]  # the leak may even rise more
    got = rn.start_amounts(values, rises, np.array([2]), np.array([0]), 1)
    assert got[0, 27] == 1.0 and got[0, 28] == 0.0


def test_neighbour_peaks_keep_notes_not_weaker_than_either_neighbour():
    values = np.zeros((1, NOTE_COUNT))
    values[0, [0, 1, 10, 11, 12, 20, 21, 83, 84]] = [5.0, 4.0, 3.0, 3.0, 1.0, 2.0, 6.0, 7.0, 9.0]
    peaks = rn.neighbour_peaks(values)
    assert peaks.shape == (1, 84) and peaks.dtype == bool
    assert peaks[0, 0] and not peaks[0, 1]  # the lowest note has no neighbour below
    assert peaks[0, 10] and peaks[0, 11] and not peaks[0, 12]  # equal strengths are both peaks
    assert not peaks[0, 20] and peaks[0, 21]
    assert not peaks[0, 83]  # the 85th note (column 84, not drawn) is stronger
    assert rn.neighbour_peaks(values[:, :84])[0, 83]  # with only 84 notes the top has no neighbour above
    assert rn.neighbour_peaks(np.zeros((2, NOTE_COUNT))).all()


def test_neighbour_peaks_refuse_fewer_than_84_notes():
    with pytest.raises(ValueError):
        rn.neighbour_peaks(np.zeros((2, 83)))


def test_no_start_gives_no_rows():
    assert rn.start_amounts(strengths(), np.zeros((5, 84)), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), 0).shape == (0, 84)


@pytest.mark.parametrize(
    "rises, windows, owners, starts",
    [
        (np.zeros((4, 84)), np.array([1]), np.array([0]), 1),  # rises for other windows
        (np.zeros((5, 84)), np.array([5]), np.array([0]), 1),  # a window after the last
        (np.zeros((5, 84)), np.array([1]), np.array([1]), 1),  # an owner that is not a start
        (np.zeros((5, 84)), np.array([1.0]), np.array([0]), 1),  # not whole numbers
        (np.zeros((5, 84)), np.array([1, 2]), np.array([0]), 1),  # not one owner for each window
        (-np.ones((5, 84)), np.array([1]), np.array([0]), 1),  # negative rises
    ],
)
def test_start_amounts_refuse_what_does_not_fit(rises, windows, owners, starts):
    with pytest.raises(ValueError):
        rn.start_amounts(strengths(), rises, windows, owners, starts)


# --- the decay -----------------------------------------------------------------------------------------------------------


def one_note(amount=0.8, note=12):
    row = np.zeros((1, 84))
    row[0, note] = amount
    return row


def test_one_start_halves_every_half_life_and_is_nothing_before_it():
    moments = np.array([0.5, 0.999, 1.0, 3.0, 5.0, 11.0])
    got = rn.note_values([1.0], one_note(0.8), moments, 2.0)
    assert got.shape == (6, 84)
    assert got[:2, 12].tolist() == [0.0, 0.0]
    assert got[2:, 12] == pytest.approx([0.8, 0.4, 0.2, 0.8 / 32])
    assert np.delete(got, 12, axis=1).sum() == 0.0  # the other notes get nothing


def test_starts_add_up_and_each_keeps_decaying_from_its_own_time():
    amounts = np.zeros((2, 84))
    amounts[0, 3] = 0.6
    amounts[1, 3] = 0.5
    amounts[1, 7] = 0.9
    got = rn.note_values([1.0, 2.0], amounts, np.array([1.5, 2.0, 4.0]), 1.0)
    expected = lambda m: 0.6 * 2 ** -(m - 1.0) + (0.5 * 2 ** -(m - 2.0) if m >= 2.0 else 0.0)
    assert got[:, 3] == pytest.approx([expected(1.5), expected(2.0), expected(4.0)])
    assert got[:, 7] == pytest.approx([0.0, 0.9, 0.9 / 4])


def test_a_note_started_four_times_in_two_seconds_climbs_further_than_one_started_once():
    amounts = np.zeros((5, 84))
    amounts[:4, 10] = 0.7  # at 0, 0.5, 1 and 1.5 s
    amounts[4, 20] = 0.7  # once, at 1.5 s
    got = rn.note_values([0.0, 0.5, 1.0, 1.5, 1.5], amounts, np.array([1.5, 2.0, 3.0]), 2.5)
    assert (got[:, 10] > got[:, 20]).all()
    assert got[0, 10] == pytest.approx(0.7 * sum(2 ** (-t / 2.5) for t in (0.0, 0.5, 1.0, 1.5)))


def test_a_note_that_never_starts_stays_at_zero_while_its_neighbours_fade():
    got = rn.note_values([0.2], one_note(1.0, note=40), np.linspace(0, 30, 301), 1.0)
    assert got[:, 39].sum() == 0.0 and got[:, 41].sum() == 0.0
    assert got[-1, 40] < 1e-3 * got[:, 40].max()  # ten half-lives later, below a thousandth


def test_starts_closer_together_than_the_frames_all_count():
    amounts = np.zeros((3, 84))
    amounts[:, 5] = 0.5
    got = rn.note_values([1.01, 1.02, 1.03], amounts, np.array([1.0, 1.1]), 10.0)
    assert got[0, 5] == 0.0 and got[1, 5] == pytest.approx(sum(0.5 * 2 ** (-(1.1 - s) / 10.0) for s in (1.01, 1.02, 1.03)))


def test_the_values_depend_on_the_seconds_not_on_the_frame_rate():
    amounts = np.zeros((2, 84))
    amounts[0, 1] = 0.9
    amounts[1, 2] = 0.4
    fine = rn.note_values([0.3, 0.7], amounts, np.arange(40) / 20, 1.5)
    coarse = rn.note_values([0.3, 0.7], amounts, np.arange(10) / 5, 1.5)
    assert coarse == pytest.approx(fine[::4])  # k / 5 is 4k / 20: the same moments give the same values


def test_no_starts_or_no_moments_give_zeros_of_the_right_shape():
    assert rn.note_values([], np.zeros((0, 84)), np.array([0.5, 1.0]), 1.0).tolist() == np.zeros((2, 84)).tolist()
    assert rn.note_values([1.0], one_note(), np.zeros(0), 1.0).shape == (0, 84)


def test_note_values_refuse_bad_inputs():
    for times, amounts, moments, life in (
        ([2.0, 1.0], np.zeros((2, 84)), np.array([1.0]), 1.0),  # decreasing starts
        ([1.0], np.zeros((2, 84)), np.array([1.0]), 1.0),  # not one row for each start
        ([1.0], one_note(), np.array([2.0, 1.0]), 1.0),  # decreasing moments
        ([1.0], one_note(), np.array([1.0]), 0.3),  # a half-life between two steps
        ([1.0], -one_note(), np.array([1.0]), 1.0),  # a negative amount
    ):
        with pytest.raises(ValueError):
            rn.note_values(times, amounts, moments, life)


def test_note_values_do_not_change_their_inputs():
    amounts = one_note()
    moments = np.array([1.0, 2.0])
    before = (amounts.copy(), moments.copy())
    rn.note_values([0.5], amounts, moments, 1.0)
    assert np.array_equal(amounts, before[0]) and np.array_equal(moments, before[1])


# --- the sections --------------------------------------------------------------------------------------------------------


def energy_of(levels_and_seconds):
    """A window energy made of steps: ``[(energy, seconds), ...]``."""
    return np.concatenate([np.full(int(round(seconds / STEP)), float(level)) for level, seconds in levels_and_seconds])


def test_the_harmonic_energy_of_a_window_is_the_sum_of_its_84_notes():
    values = strengths(2)
    values[0, [0, 83]] = [2.0, 3.0]
    values[1, 86] = 50.0  # not a note
    assert rn.window_energy(values).tolist() == [5.0, 0.0]


def test_a_steady_energy_has_one_section_and_silence_too():
    assert rn.section_bounds(energy_of([(5.0, 30.0)])).shape == (0,)
    assert rn.section_bounds(np.zeros(500)).shape == (0,)
    assert rn.section_bounds(np.zeros(0)).shape == (0,)


@pytest.mark.parametrize("factor", [4.0, 0.25, 100.0])
def test_a_step_of_the_energy_by_a_factor_of_four_is_one_boundary_near_the_step(factor):
    bounds = rn.section_bounds(energy_of([(1.0, 8.0), (factor, 8.0)]))
    assert bounds.shape == (1,) and abs(bounds[0] - 8.0) <= 0.5


def test_a_small_change_is_not_a_boundary():
    assert rn.section_bounds(energy_of([(1.0, 8.0), (1.8, 8.0)])).shape == (0,)  # about 5 dB


def test_sections_are_at_least_four_seconds_long_and_not_within_four_seconds_of_either_end():
    bounds = rn.section_bounds(energy_of([(1.0, 8.0), (10.0, 2.0), (1.0, 8.0)]))  # two steps 2 s apart
    assert 1 <= len(bounds) <= 2 and (np.diff(bounds) >= rn.MIN_SECTION - 1e-9).all()
    rng = np.random.default_rng(7)
    for _ in range(20):  # random steps every 1 to 3 s: never two boundaries closer than the shortest section
        pieces = [(10 ** rng.uniform(0, 2), rng.uniform(1, 3)) for _ in range(12)]
        got = rn.section_bounds(energy_of(pieces))
        total = sum(seconds for _, seconds in pieces)
        assert (np.diff(got) >= rn.MIN_SECTION - 1e-9).all() and (got >= rn.MIN_SECTION - 0.06).all() and (got <= total - rn.MIN_SECTION + 0.06).all()
    near_ends = rn.section_bounds(energy_of([(1.0, 2.0), (10.0, 10.0), (1.0, 2.5)]))
    assert near_ends.shape == (0,)
    many = rn.section_bounds(energy_of([(1.0, 6.0), (10.0, 6.0), (1.0, 6.0), (10.0, 6.0)]))
    assert many.shape == (3,) and (np.diff(many) >= rn.MIN_SECTION - 1e-9).all()


def test_the_section_of_each_frame_counts_the_boundaries_before_it():
    assert rn.frame_sections([4.0, 9.0], np.array([0.5, 3.99, 4.0, 8.0, 9.5])).tolist() == [0, 0, 1, 1, 2]
    assert rn.frame_sections([], np.array([1.0, 2.0])).tolist() == [0, 0]


# --- the reference and the levels ------------------------------------------------------------------------------------------


def two_sections(loud=4.0, soft=1.0, frames=200):
    """Values whose largest is ``loud`` in the first half and ``soft`` in the second; sections 0 and 1."""
    values = np.zeros((frames, 84))
    values[: frames // 2, 0] = loud
    values[frames // 2 :, 1] = soft
    return values, np.repeat([0, 1], frames // 2)


def test_the_loudest_section_has_the_peak_of_the_file_and_a_soft_one_the_geometric_mean():
    values, sections = two_sections()
    got = rn.peak_reference(values, sections, frame_rate=10.0)
    file_peak = np.percentile(values.max(axis=1), 90)  # 4
    assert got[10:90] == pytest.approx(file_peak)
    assert got[110:190] == pytest.approx(math.sqrt(file_peak * 1.0))
    assert (got[110:190] >= 1.0).all() and (got <= file_peak + 1e-12).all()


def test_the_reference_changes_smoothly_over_a_second():
    values, sections = two_sections()
    got = rn.peak_reference(values, sections, frame_rate=10.0)
    logs = np.log(got)
    assert np.abs(np.diff(logs)).max() <= (math.log(4.0) - math.log(2.0)) / 10 + 1e-12  # the change spread over 10 frames
    assert 1.9 < got[100] < 4.0  # in the middle of the change


def test_a_peak_is_the_90th_percentile_of_the_frames_largest_values_not_the_single_highest():
    values = np.zeros((100, 84))
    values[:, 3] = 1.0
    values[50, 3] = 50.0  # one outlier
    got = rn.peak_reference(values, np.zeros(100, dtype=np.int64), frame_rate=10.0)
    assert got == pytest.approx(np.ones(100))


def test_with_no_value_the_reference_is_one_and_every_level_is_zero():
    got = rn.peak_reference(np.zeros((20, 84)), np.zeros(20, dtype=np.int64), 10.0)
    assert got.tolist() == [1.0] * 20
    assert rn.color_levels(np.zeros((20, 84)), got).sum() == 0.0
    assert rn.peak_reference(np.zeros((0, 84)), np.zeros(0, dtype=np.int64), 10.0).shape == (0,)


def test_the_levels_are_the_value_over_the_reference_up_to_one():
    values = np.zeros((2, 84))
    values[0, :3] = [0.0, 1.0, 5.0]
    values[1, 5] = 2.0
    got = rn.color_levels(values, np.array([2.0, 4.0]))
    assert got[0, :3].tolist() == [0.0, 0.5, 1.0] and got[1, 5] == 0.5 and got.min() == 0.0 and got.max() == 1.0


def test_the_reference_and_the_levels_refuse_what_does_not_fit():
    values, sections = two_sections()
    for bad in ((values, sections[:-1], 10.0), (values, sections.astype(float), 10.0), (values, sections, 0.0), (-values, sections, 10.0)):
        with pytest.raises(ValueError):
            rn.peak_reference(*bad)
    for bad in ((values, np.ones(5)), (values, np.zeros(len(values)))):
        with pytest.raises(ValueError):
            rn.color_levels(*bad)


# --- a whole file ----------------------------------------------------------------------------------------------------------


def notes_every_half_second(seconds, amplitude, first=0.25, notes=(220.0, 277.18, 329.63, 440.0)):
    x = np.zeros(int(RATE * seconds))
    for k, at in enumerate(np.arange(first, seconds - 0.5, 0.5)):
        i, m = int(round(at * RATE)), int(0.45 * RATE)
        t = np.arange(m) / RATE
        x[i : i + m] += amplitude * np.sin(2 * np.pi * notes[k % len(notes)] * t) * np.exp(-t * 6)
    return x


def analysed(x):
    channel = x.astype(np.int16)
    return floor_analysis(analyze_channels(channel, channel, RATE, 4096, step=buffer_step(RATE))).frames, channel


def test_a_soft_passage_is_boosted_but_stays_dimmer_than_the_loud_one():
    loud = notes_every_half_second(10.0, 12000.0)
    # an eighth of the amplitude: 18 dB less (at 12 dB less the section boundary fell 2 s early, inside the loud notes, and the
    # boost was within 3%, so the neighbour rule of the starts tipped it)
    soft = notes_every_half_second(10.0, 1500.0)
    windows, channel = analysed(np.concatenate([loud, soft]))
    data = rn.recent_note_data(windows, channel, channel, RATE, 10.0, 200, 2.5)
    assert data.values.shape == (200, 84) and data.reference.shape == (200,) and data.levels.shape == (200, 84)
    strongest = data.levels.max(axis=1)
    loud_typical = np.median(strongest[30:95])  # well inside each passage, after the first starts and away from the change
    soft_typical = np.median(strongest[135:195])
    assert soft_typical >= 0.5  # still clearly visible (SC-006)
    assert soft_typical < loud_typical  # but not as far along as the loud passage
    assert data.reference[150] < data.reference[60]  # the soft section's reference is lower: the boost


def test_a_whole_file_gives_values_that_rise_at_the_notes_and_fade_afterwards():
    x = np.concatenate([notes_every_half_second(3.0, 10000.0, notes=(440.0,)), np.zeros(RATE * 8)])
    windows, channel = analysed(x)
    data = rn.recent_note_data(windows, channel, channel, RATE, 10.0, 110, 1.0)
    a4 = 36  # A4 is 3 octaves above A1
    assert data.values[25, a4] > 0 and abs(int(data.values[25].argmax()) - a4) <= 1  # A4, or the semitone next to it that its energy leaks into
    assert data.values[100, a4] < data.values[30, a4] / 50  # 7 s later: 7 half-lives
    assert data.frame_count == 110 and (data.levels >= 0).all() and (data.levels <= 1).all()


def test_a_silent_file_has_every_bar_at_the_first_color():
    silence = np.zeros(RATE * 2, dtype=np.int16)
    windows, channel = analysed(silence)
    data = rn.recent_note_data(windows, channel, channel, RATE, 10.0, 20, 2.5)
    assert data.levels.sum() == 0.0 and data.values.sum() == 0.0


def test_recent_note_data_refuses_a_bad_half_life_or_frame_rate():
    windows, channel = analysed(np.zeros(RATE))
    for life, rate in ((0.3, 10.0), (2.5, 0.0), (2.5, float("nan"))):
        with pytest.raises(ValueError):
            rn.recent_note_data(windows, channel, channel, RATE, rate, 10, life)


# --- feature 049: the key area travels with the keyboard ------------------------------------------------------------------------


def test_the_keyboard_is_the_same_whatever_the_key_half_life_and_the_key_data_has_every_frame():
    windows, channel = analysed(notes_every_half_second(6.0, 10000.0))
    runs = [rn.recent_note_data(windows, channel, channel, RATE, 10.0, 60, 2.5, life) for life in (1, 16, 60)]
    for other in runs[1:]:
        assert np.array_equal(other.values, runs[0].values) and np.array_equal(other.reference, runs[0].reference)
        assert np.array_equal(other.levels, runs[0].levels)
    default = rn.recent_note_data(windows, channel, channel, RATE, 10.0, 60, 2.5)
    assert np.array_equal(default.key.signature_votes, runs[1].key.signature_votes)  # the default key half-life is 16 s
    assert np.array_equal(default.key.energy_votes, runs[1].key.energy_votes)
    for data in runs:
        assert data.key.frame_count == 60 and data.key.signature_levels.shape == (60, 12) and data.key.energy_levels.shape == (60, 12)
        assert (data.key.signature_votes[-30:].max(axis=1) > 0).all() and (data.key.energy_votes[-30:].max(axis=1) > 0).all()  # notes were played
    assert not np.array_equal(runs[0].key.signature_votes, runs[2].key.signature_votes)  # the key half-life does change both rows
    assert not np.array_equal(runs[0].key.energy_votes, runs[2].key.energy_votes)


def test_the_notes_that_vote_for_the_keys_are_those_of_the_keyboard_and_the_energy_is_that_of_the_windows():
    windows, channel = analysed(notes_every_half_second(4.0, 10000.0, notes=(880.0,)))  # A5, again and again
    data = rn.recent_note_data(windows, channel, channel, RATE, 10.0, 40, 2.5)
    a = 9  # the pitch A, counted from C
    holding_a = [key for key in range(12) if (a - key) % 12 in (0, 2, 4, 5, 7, 9, 11)]  # the seven signatures with an A
    late = data.key.signature_levels[5:]
    assert (late[:, holding_a] == 1.0).all() and (np.delete(late, holding_a, axis=1) == 0.0).all()  # one vote to each of them
    assert (data.key.energy_levels[5:].argmax(axis=1) == a).all()  # only A was played: A has the most energy


def test_recent_note_data_refuses_a_bad_key_half_life():
    windows, channel = analysed(np.zeros(RATE))
    for life in (0, 61, 2.5):
        with pytest.raises(ValueError, match="key half-life"):
            rn.recent_note_data(windows, channel, channel, RATE, 10.0, 10, 2.5, life)
