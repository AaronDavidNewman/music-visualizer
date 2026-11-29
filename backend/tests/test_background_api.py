"""The Background setting through ``POST /api/jobs`` (feature 050): refused before the file is read, echoed for every type, and
drawn as the background of the types that have one (Contour ignores it)."""

import io

import numpy as np
import pytest
from PIL import Image

from app.services.image_types import IMAGE_TYPES

from .test_jobs_api import client, leftovers  # noqa: F401
from .test_peak_tile_colors_api import post
from .test_resolution_api import tiny

MESSAGE = "The background must be default or a color written as # and six hex digits, such as #1a2b3c."


def first_picture(client, job):
    r = client.get(job["frame_url_template"].replace("{index}", "0"))
    assert r.status_code == 200
    return np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))


@pytest.mark.parametrize("image_type", IMAGE_TYPES)
def test_the_default_background_is_echoed_for_every_type(client, image_type):
    r = post(client, tiny(), image_type=image_type)
    assert r.status_code == 200, r.text
    assert r.json()["background"] == "default"


@pytest.mark.parametrize("value, echoed", [("default", "default"), ("#1a2b3c", "#1a2b3c"), ("#ABCDEF", "#abcdef")])
def test_an_allowed_background_is_echoed_in_its_normal_form(client, value, echoed):
    for image_type in ("decay", "contour"):
        r = post(client, tiny(), image_type=image_type, background=value)
        assert r.status_code == 200, r.text
        assert r.json()["background"] == echoed


@pytest.mark.parametrize("value", ["", "red", "#fff", "#12345", "#1234567", "123456", "#zzzzzz", "Default"])
def test_any_other_background_is_refused_before_the_file_is_read_for_every_type(client, value):
    for image_type in ("decay", "contour", "energy-graphs"):
        r = post(client, b"not a wav file", image_type=image_type, background=value)
        assert r.status_code == 400 and r.json()["detail"] == MESSAGE
    assert leftovers() == []


@pytest.mark.parametrize("image_type", ["decay", "polychord", "energy-graphs"])
def test_the_picked_color_reaches_the_pictures(client, image_type):
    picked = first_picture(client, post(client, tiny(), image_type=image_type, background="#0dc961").json())
    plain = first_picture(client, post(client, tiny(), image_type=image_type).json())
    assert picked[0, 0].tolist() == [13, 201, 97]
    assert plain[0, 0].tolist() != [13, 201, 97]


def test_contour_draws_the_same_pictures_with_a_background(client):
    plain = post(client, tiny(), image_type="contour").json()
    picked = post(client, tiny(), image_type="contour", background="#0dc961").json()
    assert np.array_equal(first_picture(client, plain), first_picture(client, picked))
