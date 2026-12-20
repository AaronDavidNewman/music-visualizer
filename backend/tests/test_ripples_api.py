"""The ``ripples`` image type through ``POST /api/jobs`` (feature 052): the type, its two settings, Extra notes, the settings sent with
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

TYPE = "ripples"
TYPE_MESSAGE = f"The image type must be one of {', '.join(IMAGE_TYPES)}."
SOURCES_MESSAGE = "The number of sources must be a whole number from 1 to 12."
LIFETIME_MESSAGE = "The ring lifetime must be a number of seconds from 1 to 8."


def ripples(client, data=None, **fields):
    return post(client, data, image_type=TYPE, **fields)


def served(client, job):
    return [client.get(job["frame_url_template"].replace("{index}", str(i))).content for i in range(job["frame_count"])]


def test_it_is_the_eleventh_of_the_image_types_and_the_message_lists_it():
    assert IMAGE_TYPES[11] == TYPE and len(IMAGE_TYPES) == 16  # Membrane (feature 053) came after it
    assert TYPE_MESSAGE.endswith("polychord, polycurve, spirograph, ripples, membrane, music-character, harmonograph, sandbox.")


def test_ripples_with_no_other_field_makes_frames_and_reports_the_defaults(client):
    r = ripples(client, pulse_wav(seconds=3.0))
    assert r.status_code == 200, r.text
    job = r.json()
    assert job["image_type"] == TYPE
    assert (job["ripples_sources"], job["ripples_lifetime"], job["extra_notes"]) == (6, 3.0, 2)
    frames = served(client, job)
    assert len(frames) == job["frame_count"] > 0
    pictures = [np.asarray(Image.open(io.BytesIO(f)).convert("RGB")) for f in frames]
    assert pictures[0].shape == (HEIGHT, WIDTH, 3)
    assert len({p.tobytes() for p in pictures}) > 1  # the water moves


def test_the_settings_are_reported_for_every_type(client):
    for image_type in ("contour", "spirograph", TYPE):
        job = post(client, tiny(), image_type=image_type).json()
        assert (job["ripples_sources"], job["ripples_lifetime"]) == (6, 3.0)


@pytest.mark.parametrize("value, expected", [("1", 1), ("12", 12), (" 7 ", 7), ("4.0", 4)])
def test_a_number_of_sources_from_1_to_12_is_accepted_and_echoed(client, value, expected):
    r = ripples(client, tiny(), ripples_sources=value)
    assert r.status_code == 200, r.text
    assert r.json()["ripples_sources"] == expected and type(r.json()["ripples_sources"]) is int


@pytest.mark.parametrize("value, expected", [("1", 1.0), ("8", 8.0), ("2.5", 2.5), (" 4 ", 4.0)])
def test_a_lifetime_from_1_to_8_is_accepted_and_echoed(client, value, expected):
    r = ripples(client, tiny(), ripples_lifetime=value)
    assert r.status_code == 200, r.text
    assert r.json()["ripples_lifetime"] == expected


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"ripples_sources": "0"}, SOURCES_MESSAGE),
        ({"ripples_sources": "13"}, SOURCES_MESSAGE),
        ({"ripples_sources": "2.5"}, SOURCES_MESSAGE),
        ({"ripples_sources": ""}, SOURCES_MESSAGE),
        ({"ripples_sources": "abc"}, SOURCES_MESSAGE),
        ({"ripples_lifetime": "0.5"}, LIFETIME_MESSAGE),
        ({"ripples_lifetime": "9"}, LIFETIME_MESSAGE),
        ({"ripples_lifetime": "nan"}, LIFETIME_MESSAGE),
        ({"ripples_lifetime": ""}, LIFETIME_MESSAGE),
    ],
)
def test_bad_settings_are_refused_before_the_file_is_read_with_nothing_created(client, fields, message):
    r = client.post("/api/jobs", data={"window_size": "4096", "frame_rate": "10", "image_type": TYPE, **fields})  # no file at all
    assert r.status_code == 400 and r.json()["detail"] == message
    garbage = client.post("/api/jobs", files={"file": ("song.wav", b"not a wav", "audio/wav")}, data={"window_size": "4096", "frame_rate": "10", "image_type": "contour", **fields})
    assert garbage.status_code == 400 and garbage.json()["detail"] == message  # checked for every type
    assert leftovers() == []


def test_extra_notes_are_limited_by_the_sources(client):
    assert ripples(client, tiny(), ripples_sources="3", extra_notes="3").status_code == 200
    r = ripples(client, tiny(), ripples_sources="3", extra_notes="4")
    assert r.status_code == 400 and r.json()["detail"] == "The extra notes must be a whole number from 1 to 3."
    one = ripples(client, tiny(), ripples_sources="1")
    assert one.status_code == 200 and one.json()["extra_notes"] == 1  # the default 2 is more than 1 source allows


@pytest.mark.parametrize("image_type", ["contour", "spirograph", "decay"])
def test_the_ripples_settings_sent_with_another_type_have_no_effect(client, image_type):
    audio = tiny()
    plain = post(client, audio, image_type=image_type).json()
    sent = post(client, audio, image_type=image_type, ripples_sources="2", ripples_lifetime="7.5")
    assert sent.status_code == 200
    assert (sent.json()["ripples_sources"], sent.json()["ripples_lifetime"]) == (2, 7.5)
    assert served(client, sent.json()) == served(client, plain)


def test_the_settings_change_the_pictures(client):
    audio = pulse_wav(seconds=3.0)
    base = served(client, ripples(client, audio).json())
    assert served(client, ripples(client, audio, ripples_lifetime="1").json()) != base
    assert served(client, ripples(client, audio, ripples_sources="1").json()) != base
