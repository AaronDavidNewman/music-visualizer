"""The ``music-character`` image type through ``POST /api/jobs`` (feature 054): the type, its Response time, the setting sent with
other types, and the frames."""

import io

import numpy as np
import pytest
from PIL import Image

from app.services.colormaps import lookup_table
from app.services.image_types import IMAGE_TYPES

from .frame_size import HEIGHT, WIDTH
from .test_jobs_api import SR, client, leftovers, note_tone, wav_bytes  # noqa: F401
from .test_peak_tile_colors_api import post, pulse_wav
from .test_resolution_api import tiny

TYPE = "music-character"
TYPE_MESSAGE = f"The image type must be one of {', '.join(IMAGE_TYPES)}."
RESPONSE_MESSAGE = "The Music Character response time must be a whole number of seconds from 1 to 15."


def character(client, data=None, **fields):
    return post(client, data, image_type=TYPE, **fields)


def served(client, job):
    return [client.get(job["frame_url_template"].replace("{index}", str(i))).content for i in range(job["frame_count"])]


def pictures(client, job):
    return [np.asarray(Image.open(io.BytesIO(f)).convert("RGB")) for f in served(client, job)]


def test_it_is_the_last_of_the_fourteen_image_types_and_the_message_lists_them():
    assert IMAGE_TYPES[-3] == TYPE and len(IMAGE_TYPES) == 16
    assert TYPE_MESSAGE.endswith("ripples, membrane, music-character, harmonograph, sandbox.")


def test_it_makes_frames_of_three_bars_in_the_colormap_and_reports_the_default(client):
    r = character(client, pulse_wav(seconds=3.0), colormap="viridis")
    assert r.status_code == 200, r.text
    job = r.json()
    assert job["image_type"] == TYPE and job["music_character_response"] == 4.0
    frames = pictures(client, job)
    assert len(frames) == job["frame_count"] > 0
    assert frames[0].shape == (HEIGHT, WIDTH, 3)
    table = {tuple(c) for c in lookup_table("viridis").tolist()}
    middle = HEIGHT // 2
    for picture in frames:
        for column in (WIDTH * 2 // 10, WIDTH // 2, WIDTH * 8 // 10):  # the middle of each bar
            assert tuple(picture[middle, column].tolist()) in table
        assert picture[middle, WIDTH // 20].tolist() == [0, 0, 0]  # the margin is the black background


def test_the_picked_background_is_used(client):
    job = character(client, tiny(), background="#102030").json()
    assert pictures(client, job)[0][HEIGHT // 2, WIDTH // 20].tolist() == [16, 32, 48]


def test_the_response_time_is_reported_for_every_type(client):
    for image_type in ("contour", "membrane", TYPE):
        assert post(client, tiny(), image_type=image_type).json()["music_character_response"] == 4.0


@pytest.mark.parametrize("value, expected", [("1", 1.0), ("15", 15.0), (" 7 ", 7.0), ("9.0", 9.0)])
def test_a_response_time_from_1_to_15_is_accepted_and_echoed(client, value, expected):
    r = character(client, tiny(), music_character_response=value)
    assert r.status_code == 200, r.text
    assert r.json()["music_character_response"] == expected


@pytest.mark.parametrize("value", ["0", "16", "2.5", "", "abc", "nan"])
def test_a_bad_response_time_is_refused_before_the_file_is_read_with_nothing_created(client, value):
    r = client.post("/api/jobs", data={"window_size": "4096", "frame_rate": "10", "image_type": TYPE, "music_character_response": value})
    assert r.status_code == 400 and r.json()["detail"] == RESPONSE_MESSAGE
    garbage = client.post(
        "/api/jobs",
        files={"file": ("song.wav", b"not a wav", "audio/wav")},
        data={"window_size": "4096", "frame_rate": "10", "image_type": "contour", "music_character_response": value},
    )
    assert garbage.status_code == 400 and garbage.json()["detail"] == RESPONSE_MESSAGE  # checked for every type
    assert leftovers() == []


@pytest.mark.parametrize("image_type", ["contour", "rhythm-circles", "decay"])
def test_the_response_time_sent_with_another_type_has_no_effect(client, image_type):
    audio = tiny()
    plain = post(client, audio, image_type=image_type).json()
    sent = post(client, audio, image_type=image_type, music_character_response="12")
    assert sent.status_code == 200 and sent.json()["music_character_response"] == 12.0
    assert served(client, sent.json()) == served(client, plain)


def test_the_same_request_makes_the_same_frames(client):
    audio = pulse_wav(seconds=3.0)
    assert served(client, character(client, audio).json()) == served(client, character(client, audio).json())
