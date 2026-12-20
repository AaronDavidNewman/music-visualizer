"""The Harmonograph: ``app/services/harmonograph.py``, its key areas (``recent_notes.key_areas``, the Tone half-life of
``key_area.key_area_data``) and its two settings through ``POST /api/jobs`` (the Trail buffers and the Tone half-life)."""

import io
import math

import numpy as np
import pytest
from PIL import Image

from app.services import harmonograph as hg
from app.services.frame_rendering import IMAGE_HEIGHT, IMAGE_WIDTH, write_frames
from app.services.image_types import IMAGE_TYPES
from app.services.key_area import KeyAreaData, frame_votes, fade_votes, key_area_data, key_levels

from .test_energy_graphs_api import a_then_e
from .test_jobs_api import client, leftovers  # noqa: F401
from .test_peak_tile_colors_api import post, pulse_wav
from .test_polychord_api import spying


def key_data(frames: int, tone: int = 0, sign: int = 7, votes: float = 10.0) -> KeyAreaData:
    """Key areas of ``frames`` frames in which pitch ``tone`` leads the energy row and key ``sign`` the signature row."""
    energy = np.zeros((frames, 12))
    energy[:, tone] = votes
    energy[:, (tone + 7) % 12] = votes / 2
    signature = np.zeros((frames, 12))
    signature[:, sign] = votes
    signature[:, (sign + 5) % 12] = votes / 2
    return KeyAreaData(signature, energy, key_levels(signature), key_levels(energy))


def data(frames: int, **kwargs) -> hg.HarmonographData:
    return hg.HarmonographData(key_data(frames, **kwargs), np.linspace(0, 1, frames), 10.0)


def picture(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


# --- the type and its settings -----------------------------------------------------------------------------------------


def test_it_comes_after_music_character_and_before_the_sandbox():
    assert IMAGE_TYPES[-2:] == ("harmonograph", "sandbox") and IMAGE_TYPES[-3] == "music-character"


@pytest.mark.parametrize("value", [4, 5, 6, 7, 8, 6.0])
def test_the_trail_buffers_are_a_whole_number_from_4_to_8(value):
    assert hg.check_harmonograph_buffers(value) == int(value)


@pytest.mark.parametrize("value", [3, 9, 5.5, True, math.nan, math.inf, "6", None])
def test_any_other_number_of_buffers_is_refused(value):
    with pytest.raises(ValueError, match="trail buffers must be a whole number from 4 to 8"):
        hg.check_harmonograph_buffers(value)


# --- the pendulums -----------------------------------------------------------------------------------------------------


def stepped(current, target, step):
    """The user's sandbox rule, one hertz at a time: move by ``step`` when farther, else try one hertz less."""
    if current == 0:
        return target
    if target > current + step:
        return current + step
    if target < current - step:
        return current - step
    if target != current and step > 1:
        return stepped(current, target, step - 1)
    return current


@pytest.mark.parametrize(
    "current, target, step, after",
    [(0, 70, 3, 70), (60, 70, 3, 63), (80, 70, 3, 77), (65, 70, 5, 69), (68, 70, 5, 69), (69.5, 70, 5, 69.5), (70, 70, 4, 70), (66.5, 70, 9, 69.5)],
)
def test_a_pendulum_drifts_toward_the_pitch_as_the_sandbox_did(current, target, step, after):
    assert hg.drift_toward(current, target, step) == pytest.approx(after)
    assert stepped(current, target, step) == pytest.approx(after)


def test_the_drift_is_the_sandbox_rule_for_many_numbers():
    rng = np.random.default_rng(3)
    for _ in range(5000):
        current, target, step = float(rng.uniform(50, 130)), float(rng.uniform(60, 125)), float(rng.integers(1, 30))
        assert hg.drift_toward(current, target, step) == pytest.approx(stepped(current, target, step))


def test_a_pitch_name_is_a_semitone_above_the_one_before_from_64_hertz():
    assert hg.pitch_frequency(0) == 64.0 and hg.pitch_frequency(12) == pytest.approx(128.0)
    assert hg.pitch_frequency(7) / hg.pitch_frequency(0) == pytest.approx(2 ** (7 / 12))


def test_the_curve_has_one_point_per_column_for_each_copy_each_copy_smaller():
    xs, ys = hg.curve_points(5, 30.0, 6, 0.5, (70.0, 80.0), (90.0, 100.0), 600, 400)
    assert xs.shape == ys.shape == (6, 600)
    reach = np.abs(xs - 300).max(axis=1)
    assert np.all(np.diff(reach) <= 0) and reach[0] <= 400 * 0.1 * 2.5 * 1.5 + 1


def test_a_louder_beat_swings_wider():
    quiet = hg.curve_points(5, 30.0, 6, 0.0, (70.0, 80.0), (90.0, 100.0), 600, 400)[1]
    loud = hg.curve_points(5, 30.0, 6, 1.0, (70.0, 80.0), (90.0, 100.0), 600, 400)[1]
    assert np.abs(loud - 200).max() > np.abs(quiet - 200).max()


# --- the trail ----------------------------------------------------------------------------------------------------------


def test_a_pen_square_paints_right_and_down_from_its_point_and_is_cut_at_the_edges():
    state = hg.Harmonograph(4, 10, 8, np.zeros((256, 3), np.uint8), (0, 0, 0))
    xs = np.array([[2], [8], [-1], [3]])
    ys = np.array([[1], [6], [2], [-1]])
    painted = state.mask(xs, ys)
    want = np.zeros((8, 10), bool)
    want[1:5, 2:6] = True  # copy 0: a pen of 4
    want[6:8, 8:10] = True  # copy 1: a pen of 3, cut at the right and bottom edges
    assert np.array_equal(painted, want)  # copies 2 and 3 start left of or above the picture: nothing


def test_a_painted_pixel_adds_most_of_the_other_buffers_and_the_others_fade():
    state = hg.Harmonograph(4, 3, 2, np.zeros((256, 3), np.uint8), (0, 0, 0))
    state.buffers[1:] = 10.0
    painted = np.zeros((2, 3), bool)
    painted[0, 0] = True
    state.paint(painted)
    assert state.buffers[0, 0, 0] == pytest.approx(64 + 0.9 * 30)  # 256 / 4 plus 0.9 of the three other buffers
    assert state.buffers[0, 1, 1] == 0.0
    assert np.allclose(state.buffers[1:], 9.0)


def test_a_number_below_1_is_the_background_and_a_bright_first_color_is_turned_last():
    colors = np.zeros((256, 3), np.uint8)
    colors[:, 0] = 255 - np.arange(256)  # bright first
    state = hg.Harmonograph(4, 2, 1, colors, (1, 2, 3))
    state.buffers[0] = [[0.5, 300.0]]
    image = state.picture()
    assert image[0, 0].tolist() == [1, 2, 3] and image[0, 1].tolist() == [255, 0, 0]  # turned around: 255 is now the bright end


# --- the frames ---------------------------------------------------------------------------------------------------------


def test_the_first_frame_is_the_background_and_then_the_curve_is_drawn(tmp_path):
    hg.write_frames_harmonograph(np.zeros((6, 88)), data(6), "viridis", tmp_path / "a", 60, 40, 4, (10, 20, 30))
    first = picture(tmp_path / "a" / "frame_000000.png")
    assert np.all(first == [10, 20, 30])  # no frequency before the first frame's key areas
    later = picture(tmp_path / "a" / "frame_000003.png")
    assert (np.any(later != [10, 20, 30], axis=2)).sum() > 20
    assert not (tmp_path / "a" / "frame_000006.png").exists()


def test_the_same_data_make_the_same_frames(tmp_path):
    for name in ("a", "b"):
        hg.write_frames_harmonograph(np.zeros((8, 88)), data(8), "inferno", tmp_path / name, 80, 60, 5)
    for i in range(8):
        assert np.array_equal(picture(tmp_path / "a" / f"frame_{i:06d}.png"), picture(tmp_path / "b" / f"frame_{i:06d}.png"))


def test_bad_input_is_refused_before_anything_is_written(tmp_path):
    with pytest.raises(ValueError, match="one row for each"):
        hg.write_frames_harmonograph(np.zeros((5, 88)), data(4), "viridis", tmp_path / "a", 60, 40)
    with pytest.raises(ValueError, match="trail buffers"):
        hg.write_frames_harmonograph(np.zeros((4, 88)), data(4), "viridis", tmp_path / "b", 60, 40, 9)
    with pytest.raises(ValueError):
        hg.write_frames_harmonograph(np.zeros((4, 88)), data(4), "no-such-map", tmp_path / "c", 60, 40)
    with pytest.raises(ValueError):
        hg.write_frames_harmonograph(np.zeros((4, 88)), data(4), "viridis", tmp_path / "d", 0, 40)
    assert not any(tmp_path.iterdir())


def test_write_frames_needs_the_data_and_checks_the_buffers_for_every_type(tmp_path):
    values = np.zeros((3, 88))
    with pytest.raises(ValueError, match="Harmonograph needs its data"):
        write_frames(values, tmp_path / "none", image_type="harmonograph")
    with pytest.raises(ValueError, match="trail buffers"):
        write_frames(values, tmp_path / "contour", harmonograph_buffers=3)
    write_frames(values, tmp_path / "job", image_type="harmonograph", harmonograph=data(3), harmonograph_buffers=8)
    assert picture(tmp_path / "job" / "frame_000002.png").shape == (IMAGE_HEIGHT, IMAGE_WIDTH, 3)


# --- the Tone half-life of the key areas ---------------------------------------------------------------------------------


def test_the_energy_row_can_fade_at_a_half_life_of_its_own():
    times = np.array([0.1, 0.5, 1.0])
    amounts = np.zeros((3, 84))
    amounts[:, 3] = 1.0
    values = np.zeros((40, 84))
    values[:, 15] = 1.0
    moments = np.arange(10) * 0.3 + 0.15
    both = key_area_data(times, amounts, values, moments, 16.0)
    apart = key_area_data(times, amounts, values, moments, 16.0, 2.0)
    assert np.array_equal(apart.signature_votes, both.signature_votes)
    assert np.array_equal(key_area_data(times, amounts, values, moments, 16.0, 16.0).energy_votes, both.energy_votes)
    windows = (np.arange(40) + 0.5) * 0.06
    from app.services.key_area import pitch_energy

    want = frame_votes(windows, fade_votes(windows, pitch_energy(values), 2.0), moments, 2.0)
    assert np.allclose(apart.energy_votes, want) and not np.allclose(apart.energy_votes, both.energy_votes)


# --- through the job ----------------------------------------------------------------------------------------------------


def test_the_job_hands_the_key_areas_and_the_beat_and_echoes_the_defaults(client, monkeypatch):
    calls = spying(monkeypatch)
    r = post(client, pulse_wav(), image_type="harmonograph", background="#102030")
    assert r.status_code == 200, r.text
    job = r.json()
    assert job["harmonograph_buffers"] == 6 and job["tone_half_life"] == 16.0 and job["key_half_life"] == 16.0
    (values, kwargs), = calls
    given = kwargs["harmonograph"]
    frames = job["frame_count"]
    assert isinstance(given, hg.HarmonographData) and kwargs["harmonograph_buffers"] == 6
    assert given.frame_count == frames and given.key.frame_count == frames and given.frame_rate == job["frame_rate"]
    assert np.all((given.beat >= 0) & (given.beat <= 1))
    served = client.get(job["frame_url_template"].replace("{index}", "0")).content
    assert np.all(np.asarray(Image.open(io.BytesIO(served)).convert("RGB")) == [0x10, 0x20, 0x30])


def test_the_two_settings_are_echoed_for_every_type_and_reach_the_drawing(client, monkeypatch):
    calls = spying(monkeypatch)
    r = post(client, pulse_wav(3.0), image_type="harmonograph", harmonograph_buffers="8", tone_half_life="3", key_half_life="40")
    assert r.status_code == 200, r.text
    assert r.json()["harmonograph_buffers"] == 8 and r.json()["tone_half_life"] == 3.0
    assert calls[-1][1]["harmonograph_buffers"] == 8
    r = post(client, pulse_wav(3.0), image_type="contour", harmonograph_buffers="4", tone_half_life="60")
    assert r.status_code == 200 and r.json()["harmonograph_buffers"] == 4 and r.json()["tone_half_life"] == 60.0
    assert calls[-1][1].get("harmonograph") is None


def test_a_shorter_tone_half_life_changes_only_the_energy_votes(client, monkeypatch):
    calls = spying(monkeypatch)
    for tone in ("1", "60"):
        assert post(client, a_then_e(), image_type="harmonograph", tone_half_life=tone).status_code == 200
    quick, slow = calls[0][1]["harmonograph"].key, calls[1][1]["harmonograph"].key
    assert np.array_equal(quick.signature_votes, slow.signature_votes)
    assert not np.allclose(quick.energy_votes, slow.energy_votes)


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("harmonograph_buffers", "3", hg.BUFFERS_MESSAGE),
        ("harmonograph_buffers", "9", hg.BUFFERS_MESSAGE),
        ("harmonograph_buffers", "6.5", hg.BUFFERS_MESSAGE),
        ("harmonograph_buffers", "", hg.BUFFERS_MESSAGE),
        ("harmonograph_buffers", "abc", hg.BUFFERS_MESSAGE),
        ("tone_half_life", "0", hg.TONE_HALF_LIFE_MESSAGE),
        ("tone_half_life", "61", hg.TONE_HALF_LIFE_MESSAGE),
        ("tone_half_life", "2.5", hg.TONE_HALF_LIFE_MESSAGE),
        ("tone_half_life", "nan", hg.TONE_HALF_LIFE_MESSAGE),
        ("tone_half_life", "", hg.TONE_HALF_LIFE_MESSAGE),
    ],
)
def test_a_setting_out_of_range_is_refused_before_the_file_is_read_for_every_type(client, field, value, message):
    for image_type in ("harmonograph", "contour"):
        r = post(client, b"not a wav file", image_type=image_type, **{field: value})
        assert r.status_code == 400 and r.json()["detail"] == message
    assert leftovers() == []
