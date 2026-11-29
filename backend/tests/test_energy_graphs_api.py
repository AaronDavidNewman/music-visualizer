"""The ``energy-graphs`` image type through ``POST /api/jobs`` (feature 048): the type, the Decay half-life setting, real notes,
silence and the ignored settings."""

import io

import numpy as np
import pytest
from PIL import Image

from app.services import energy_graphs as eg
from app.services.colormaps import lookup_table
from app.services.image_types import IMAGE_TYPES

from .frame_size import HEIGHT, WIDTH
from .test_jobs_api import SR, client, leftovers, wav_bytes  # noqa: F401
from .test_peak_tile_colors_api import post
from .test_resolution_api import tiny

TYPE_MESSAGE = f"The image type must be one of {', '.join(IMAGE_TYPES)}."
HALF_LIFE_MESSAGE = "The decay half-life must be a number of seconds from 0.25 to 10 in steps of 0.25."
LAYOUT = eg._Layout(WIDTH, HEIGHT)


def energy(client, data=None, **fields):
    return post(client, data, image_type="energy-graphs", **fields)


def picture(client, job, index):
    r = client.get(job["frame_url_template"].replace("{index}", str(index)))
    assert r.status_code == 200
    return np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))


def frames(client, job):
    return [picture(client, job, i) for i in range(job["frame_count"])]


def notes(seconds=3.0, every=0.5, first=0.25, frequency=440.0):
    """A4 (440 Hz) as a struck note every ``every`` seconds from ``first``, then silence to ``seconds``."""
    x = np.zeros(int(SR * seconds))
    for at in np.arange(first, seconds - 1.0, every):
        i, m = int(round(at * SR)), int(0.45 * SR)
        t = np.arange(m) / SR
        x[i : i + m] += 0.3 * np.sin(2 * np.pi * frequency * t) * np.exp(-t * 6)
    return wav_bytes(x)


def top_color(image, note):
    x, y = LAYOUT.top_center(note)
    return image[y, x].tolist()


# --- choosing it --------------------------------------------------------------------------------------------------------------


def test_energy_graphs_is_still_the_fifth_image_type():
    assert IMAGE_TYPES[4] == "energy-graphs" and "polar-chords, energy-graphs" in TYPE_MESSAGE


@pytest.mark.parametrize("name", ["energy_graphs", "Energy-Graphs", "energy-graphs ", ""])
def test_a_name_that_is_not_exactly_energy_graphs_is_refused(client, name):
    r = post(client, tiny(), image_type=name)
    assert r.status_code == 400 and r.json()["detail"] == TYPE_MESSAGE
    assert leftovers() == []


def test_it_is_accepted_and_echoes_the_default_half_life_like_every_type(client):
    energy_job = energy(client, tiny())
    polar_job = post(client, tiny(), image_type="polar-chords")
    assert energy_job.status_code == 200, energy_job.text
    job = energy_job.json()
    assert job["image_type"] == "energy-graphs" and job["half_life"] == 2.5
    assert polar_job.json()["half_life"] == 2.5
    assert set(job) == set(polar_job.json())  # the same fields for every type


def test_the_frames_are_png_pictures_of_the_usual_size(client):
    job = energy(client, notes(seconds=1.5)).json()
    for i in range(job["frame_count"]):
        r = client.get(job["frame_url_template"].replace("{index}", str(i)))
        assert r.headers["content-type"] == "image/png"
        assert Image.open(io.BytesIO(r.content)).size == (WIDTH, HEIGHT)


# --- the Decay half-life --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value, echoed", [("0.25", 0.25), ("2.5", 2.5), ("10", 10.0), ("7.75", 7.75)])
def test_a_half_life_in_its_range_is_accepted_and_echoed(client, value, echoed):
    r = energy(client, tiny(), half_life=value)
    assert r.status_code == 200, r.text
    assert r.json()["half_life"] == echoed


@pytest.mark.parametrize("value", ["0", "0.2", "0.3", "10.25", "abc", "", "nan", "-1"])
def test_any_other_half_life_is_refused_before_the_file_is_read_for_every_type(client, value):
    for image_type in ("energy-graphs", "contour"):
        r = post(client, b"not a wav file", image_type=image_type, half_life=value)
        assert r.status_code == 400 and r.json()["detail"] == HALF_LIFE_MESSAGE
    assert leftovers() == []


def test_a_shorter_half_life_fades_the_notes_sooner(client):
    data = notes(seconds=5.0, every=0.5)
    quick_job = energy(client, data, half_life="0.25").json()
    quick = frames(client, quick_job)
    slow = frames(client, energy(client, data, half_life="10").json())
    table = lookup_table(quick_job["colormap"]).astype(int)
    row = lambda rgb: int(np.abs(table - np.asarray(rgb)).sum(axis=1).argmin())  # the place in the colormap of a color
    a4 = 36
    # 1.1 s after the last note (at 3.75 s) a quarter-second half-life has faded A4 nearly to the first color; ten seconds have not
    assert row(top_color(quick[48], a4)) < 26
    assert row(top_color(slow[48], a4)) > 128
    assert not all(np.array_equal(a, b) for a, b in zip(quick, slow))


# --- the Key half-life (feature 049) --------------------------------------------------------------------------------------------

KEY_HALF_LIFE_MESSAGE = "The key half-life must be a whole number of seconds from 1 to 60."


def test_the_default_key_half_life_is_echoed_for_every_type(client):
    for image_type in ("energy-graphs", "contour", "rhythm-circles"):
        r = post(client, tiny(), image_type=image_type)
        assert r.status_code == 200, r.text
        assert r.json()["key_half_life"] == 16.0


@pytest.mark.parametrize("value, echoed", [("1", 1.0), ("16", 16.0), ("60", 60.0), ("30.0", 30.0)])
def test_a_key_half_life_in_its_range_is_accepted_and_echoed(client, value, echoed):
    r = energy(client, tiny(), key_half_life=value)
    assert r.status_code == 200, r.text
    assert r.json()["key_half_life"] == echoed


@pytest.mark.parametrize("value", ["0", "61", "2.5", "abc", "", "nan", "-1"])
def test_any_other_key_half_life_is_refused_before_the_file_is_read_for_every_type(client, value):
    for image_type in ("energy-graphs", "contour"):
        r = post(client, b"not a wav file", image_type=image_type, key_half_life=value)
        assert r.status_code == 400 and r.json()["detail"] == KEY_HALF_LIFE_MESSAGE
    assert leftovers() == []


def a_then_e(seconds=10.0, change=6.0):
    """A5 (880 Hz) struck every half second until ``change`` seconds, then E5 (659.26 Hz) until the end: a change of key area."""
    x = np.zeros(int(SR * seconds))
    for at in np.arange(0.25, seconds - 0.5, 0.5):
        frequency = 880.0 if at < change else 659.26
        i, m = int(round(at * SR)), int(0.45 * SR)
        t = np.arange(m) / SR
        x[i : i + m] += 0.3 * np.sin(2 * np.pi * frequency * t) * np.exp(-t * 6)
    return wav_bytes(x)


def test_a_shorter_key_half_life_follows_a_change_of_key_sooner(client):
    data = a_then_e()
    quick_job = energy(client, data, key_half_life="1").json()
    quick = frames(client, quick_job)
    slow = frames(client, energy(client, data, key_half_life="60").json())
    last = lookup_table(quick_job["colormap"])[-1].tolist()
    key_color = lambda image, key: image[LAYOUT.key_top_center(key)[1], LAYOUT.key_top_center(key)[0]].tolist()
    a, e = 9, 4
    at = 78  # 7.85 s: 1.6 s after E took over
    assert key_color(quick[50], a) == last and key_color(slow[50], a) == last  # A leads before the change, either way
    assert key_color(quick[at], e) == last  # a one-second half-life has already moved to E
    assert key_color(slow[at], a) == last  # sixty seconds still hold A
    for image in quick[:2]:  # before the first note (0.05 and 0.15 s; it starts at 0.25 s): every box of the strip in the first color
        first = lookup_table(quick_job["colormap"])[0].tolist()
        assert all(key_color(image, key) == first for key in range(12))


# --- real notes -------------------------------------------------------------------------------------------------------------------


def test_a_note_lights_its_bar_when_it_starts_and_a_note_that_never_starts_keeps_the_first_color(client):
    job = energy(client, notes(seconds=4.0)).json()
    images = frames(client, job)
    first = lookup_table(job["colormap"])[0].tolist()
    a4 = 36
    assert top_color(images[0], a4) == first  # before the first note
    lit = [top_color(image, a4) != first for image in images[3:25]]
    assert all(lit)
    for image in images:
        assert top_color(image, 0) == first and top_color(image, 83) == first  # A1 and G#8 never sound


def test_the_same_file_and_settings_make_identical_frames(client):
    first = frames(client, energy(client, notes(seconds=1.5)).json())
    second = frames(client, energy(client, notes(seconds=1.5)).json())
    assert all(np.array_equal(a, b) for a, b in zip(first, second))


# --- silence, the ignored settings ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("seconds", [0.0023, 0.5])
def test_a_silent_file_or_one_shorter_than_a_window_has_every_bar_in_the_first_color(client, seconds):
    job = energy(client, wav_bytes(np.zeros(int(SR * seconds)))).json()
    assert job["frame_count"] >= 1
    image = picture(client, job, 0)
    first = lookup_table(job["colormap"])[0].tolist()
    assert all(top_color(image, note) == first for note in range(84))


SETTINGS = [
    {"threshold": "5"},
    {"resolution": "3", "note_count": "20", "interpolate": "2"},
    {"note_layout": "spiral"},
    {"polar_notes": "7", "decay_rate": "2"},
    {"peak_distance": "500", "beat_coloring": "true"},
    {"vote_limit": "10"},
]


@pytest.mark.parametrize("fields", SETTINGS)
def test_the_settings_that_do_not_apply_are_accepted_and_change_nothing(client, fields):
    plain = frames(client, energy(client, notes(seconds=1.5)).json())
    other = energy(client, notes(seconds=1.5), **fields)
    assert other.status_code == 200, other.text
    assert all(np.array_equal(a, b) for a, b in zip(plain, frames(client, other.json())))


def test_a_setting_that_is_not_allowed_is_refused_as_for_every_type(client):
    r = energy(client, tiny(), polar_notes="9")
    assert r.status_code == 400 and r.json()["detail"] == "The number of notes shown must be a whole number from 5 to 8."
    assert leftovers() == []


def test_the_colormap_decides_the_colors_of_the_bars_not_of_the_background(client):
    one = energy(client, notes(seconds=1.5), colormap="viridis").json()
    two = energy(client, notes(seconds=1.5), colormap="hot").json()
    assert top_color(picture(client, one, 0), 10) != top_color(picture(client, two, 0), 10)
    assert picture(client, one, 0)[2, WIDTH - 3].tolist() == picture(client, two, 0)[2, WIDTH - 3].tolist() == list(eg.BACKGROUND)
