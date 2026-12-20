"""The ``membrane`` image type through ``POST /api/jobs`` (feature 053): the type, its three settings, Extra notes, the settings sent with
other types, and the frames."""

import io

import numpy as np
import pytest
from PIL import Image

from app.services.image_types import IMAGE_TYPES

from .frame_size import HEIGHT, WIDTH
from .test_jobs_api import SR, client, leftovers, note_tone, wav_bytes  # noqa: F401
from .test_peak_tile_colors_api import post, pulse_wav
from .test_resolution_api import tiny

TYPE = "membrane"
TYPE_MESSAGE = f"The image type must be one of {', '.join(IMAGE_TYPES)}."
SOURCES_MESSAGE = "The Membrane number of sources must be a whole number from 1 to 12."
LIFETIME_MESSAGE = "The Membrane ring lifetime must be a number of seconds from 1 to 8."
SPREAD_MESSAGE = "The Membrane spread must be a number from 0.02 to 0.3."


def membrane(client, data=None, **fields):
    return post(client, data, image_type=TYPE, **fields)


def served(client, job):
    return [client.get(job["frame_url_template"].replace("{index}", str(i))).content for i in range(job["frame_count"])]


def test_it_is_the_thirteenth_of_the_fourteen_image_types_and_the_message_lists_them():
    assert IMAGE_TYPES[12] == TYPE and len(IMAGE_TYPES) == 16  # Music Character (feature 054) came after it
    assert TYPE_MESSAGE.endswith("spirograph, ripples, membrane, music-character, harmonograph, sandbox.")


def test_membrane_with_no_other_field_makes_frames_and_reports_the_defaults(client):
    r = membrane(client, pulse_wav(seconds=3.0))
    assert r.status_code == 200, r.text
    job = r.json()
    assert job["image_type"] == TYPE
    assert (job["membrane_sources"], job["membrane_lifetime"], job["membrane_spread"], job["extra_notes"]) == (6, 3.0, 0.1, 2)
    frames = served(client, job)
    assert len(frames) == job["frame_count"] > 0
    pictures = [np.asarray(Image.open(io.BytesIO(f)).convert("RGB")) for f in frames]
    assert pictures[0].shape == (HEIGHT, WIDTH, 3)
    assert len({p.tobytes() for p in pictures}) > 1  # the drumhead moves


def test_the_settings_are_reported_for_every_type(client):
    for image_type in ("contour", "ripples", TYPE):
        job = post(client, tiny(), image_type=image_type).json()
        assert (job["membrane_sources"], job["membrane_lifetime"], job["membrane_spread"]) == (6, 3.0, 0.1)


@pytest.mark.parametrize("value, expected", [("1", 1), ("12", 12), (" 7 ", 7), ("4.0", 4)])
def test_a_number_of_sources_from_1_to_12_is_accepted_and_echoed(client, value, expected):
    r = membrane(client, tiny(), membrane_sources=value)
    assert r.status_code == 200, r.text
    assert r.json()["membrane_sources"] == expected and type(r.json()["membrane_sources"]) is int


@pytest.mark.parametrize("value, expected", [("1", 1.0), ("8", 8.0), ("2.5", 2.5)])
def test_a_lifetime_from_1_to_8_is_accepted_and_echoed(client, value, expected):
    r = membrane(client, tiny(), membrane_lifetime=value)
    assert r.status_code == 200, r.text
    assert r.json()["membrane_lifetime"] == expected


@pytest.mark.parametrize("value, expected", [("0.02", 0.02), ("0.3", 0.3), (" 0.15 ", 0.15)])
def test_a_spread_from_0_02_to_0_3_is_accepted_and_echoed(client, value, expected):
    r = membrane(client, tiny(), membrane_spread=value)
    assert r.status_code == 200, r.text
    assert r.json()["membrane_spread"] == expected


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"membrane_sources": "0"}, SOURCES_MESSAGE),
        ({"membrane_sources": "13"}, SOURCES_MESSAGE),
        ({"membrane_sources": "2.5"}, SOURCES_MESSAGE),
        ({"membrane_sources": ""}, SOURCES_MESSAGE),
        ({"membrane_lifetime": "0.5"}, LIFETIME_MESSAGE),
        ({"membrane_lifetime": "9"}, LIFETIME_MESSAGE),
        ({"membrane_lifetime": "abc"}, LIFETIME_MESSAGE),
        ({"membrane_spread": "0.01"}, SPREAD_MESSAGE),
        ({"membrane_spread": "0.31"}, SPREAD_MESSAGE),
        ({"membrane_spread": "nan"}, SPREAD_MESSAGE),
        ({"membrane_spread": ""}, SPREAD_MESSAGE),
    ],
)
def test_bad_settings_are_refused_before_the_file_is_read_with_nothing_created(client, fields, message):
    r = client.post("/api/jobs", data={"window_size": "4096", "frame_rate": "10", "image_type": TYPE, **fields})  # no file at all
    assert r.status_code == 400 and r.json()["detail"] == message
    garbage = client.post("/api/jobs", files={"file": ("song.wav", b"not a wav", "audio/wav")}, data={"window_size": "4096", "frame_rate": "10", "image_type": "contour", **fields})
    assert garbage.status_code == 400 and garbage.json()["detail"] == message  # checked for every type
    assert leftovers() == []


def test_extra_notes_are_limited_by_the_sources(client):
    assert membrane(client, tiny(), membrane_sources="3", extra_notes="3").status_code == 200
    r = membrane(client, tiny(), membrane_sources="3", extra_notes="4")
    assert r.status_code == 400 and r.json()["detail"] == "The extra notes must be a whole number from 1 to 3."
    one = membrane(client, tiny(), membrane_sources="1")
    assert one.status_code == 200 and one.json()["extra_notes"] == 1


@pytest.mark.parametrize("image_type", ["contour", "ripples", "decay"])
def test_the_membrane_settings_sent_with_another_type_have_no_effect(client, image_type):
    audio = tiny()
    plain = post(client, audio, image_type=image_type).json()
    sent = post(client, audio, image_type=image_type, membrane_sources="2", membrane_lifetime="7.5", membrane_spread="0.25")
    assert sent.status_code == 200
    assert (sent.json()["membrane_sources"], sent.json()["membrane_lifetime"], sent.json()["membrane_spread"]) == (2, 7.5, 0.25)
    assert served(client, sent.json()) == served(client, plain)


def test_the_settings_change_the_pictures(client):
    audio = pulse_wav(seconds=3.0)
    base = served(client, membrane(client, audio).json())
    assert served(client, membrane(client, audio, membrane_lifetime="1").json()) != base
    assert served(client, membrane(client, audio, membrane_spread="0.3").json()) != base
    assert served(client, membrane(client, audio, membrane_sources="1").json()) != base
