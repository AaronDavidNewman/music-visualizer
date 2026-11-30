"""Glow and Trail length through ``POST /api/jobs`` (feature 051): refused before the file is read, 50 and 1 when not sent,
echoed for every type, and used by Spirograph and Polychord only."""

import pytest

from app.services.image_types import IMAGE_TYPES

from .test_jobs_api import client, leftovers  # noqa: F401
from .test_resolution_api import frame_bytes, post, tiny

GLOW_MESSAGE = "The glow must be a number from 0 to 100."
TRAIL_MESSAGE = "The trail length must be a number of seconds from 0 to 4."


def all_frames(client, job) -> list[bytes]:
    return [frame_bytes(client, job, index) for index in range(job["frame_count"])]


@pytest.mark.parametrize("image_type", IMAGE_TYPES)
def test_not_sent_is_glow_50_and_a_1_second_trail_for_every_type(client, image_type):
    r = post(client, tiny(), image_type=image_type)
    assert r.status_code == 200, r.text
    assert (r.json()["glow"], r.json()["trail"]) == (50.0, 1.0)


@pytest.mark.parametrize("glow, trail", [("0", "0"), ("100", "4"), ("12.5", "0.3")])
def test_sent_values_are_echoed(client, glow, trail):
    for image_type in ("spirograph", "contour"):
        r = post(client, tiny(), image_type=image_type, glow=glow, trail=trail)
        assert r.status_code == 200, r.text
        assert (r.json()["glow"], r.json()["trail"]) == (float(glow), float(trail))


@pytest.mark.parametrize("value", ["", "-1", "100.5", "nan", "inf", "lots"])
def test_a_bad_glow_is_refused_before_the_file_is_read(client, value):
    for image_type in ("polychord", "decay"):
        r = post(client, b"not a wav file", image_type=image_type, glow=value)
        assert r.status_code == 400 and r.json()["detail"] == GLOW_MESSAGE
    assert leftovers() == []


@pytest.mark.parametrize("value", ["", "-0.1", "4.5", "nan", "a second"])
def test_a_bad_trail_is_refused_before_the_file_is_read(client, value):
    for image_type in ("spirograph", "energy-graphs"):
        r = post(client, b"not a wav file", image_type=image_type, trail=value)
        assert r.status_code == 400 and r.json()["detail"] == TRAIL_MESSAGE
    assert leftovers() == []


@pytest.mark.parametrize("image_type", ["spirograph", "polychord"])
def test_the_defaults_change_the_two_types_and_both_off_does_not(client, image_type):
    off = all_frames(client, post(client, image_type=image_type, glow="0", trail="0").json())
    again = all_frames(client, post(client, image_type=image_type, glow="0", trail="0").json())
    default = all_frames(client, post(client, image_type=image_type).json())
    assert off == again
    assert off != default


def test_other_types_are_unchanged_by_any_values(client):
    for image_type in ("decay", "chromatic-wireframe"):
        off = all_frames(client, post(client, image_type=image_type, glow="0", trail="0").json())
        strong = all_frames(client, post(client, image_type=image_type, glow="100", trail="4").json())
        assert off == strong
