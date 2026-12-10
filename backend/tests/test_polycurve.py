"""The Polycurve picture: Polychord's figure with each link a cubic Bezier curve through the corners; the control points
lie on the line at the average of the old and the new angle, as far apart as CONTROL_FACTOR times the figure's width."""

import numpy as np
import pytest

import app.routers.jobs as jobs
from app.services import polychord as pc
from app.services import polycurve as cv
from app.services.frame_rendering import write_frames
from app.services.image_types import IMAGE_TYPES

from .frame_size import HEIGHT, WIDTH
from .test_jobs_api import client  # noqa: F401
from .test_peak_tile_colors_api import post, pulse_wav
from .test_polychord_api import served_bytes, spying
from .test_resolution_api import tiny

C, D, G, F_SHARP = 3, 5, 10, 9


def pieces(letters: list[int], start: float = 0.0, copies: int = 1, notes: int = 6, maker=cv.curve_segments):
    row = np.array(letters + [-1] * (notes - len(letters)))
    turns = pc.link_turns(row[None, :])[0]
    return maker(turns, row, start, copies, WIDTH, HEIGHT, notes)


def link_ends(segments: np.ndarray, per_link: int) -> np.ndarray:
    """The end point of each link: the far end of its last piece."""
    return segments[per_link - 1 :: per_link, 1]


# --- the geometry ---------------------------------------------------------------------------------------------------


def test_each_link_has_twelve_pieces_and_the_curves_end_at_polychords_corners():
    letters = [C, G, D, 0, F_SHARP]
    curve, curve_widths = pieces(letters, start=25.0, copies=3)
    straight, _ = pieces(letters, start=25.0, copies=3, maker=pc.figure_segments)
    assert curve.shape == (3 * 5 * cv.PIECES_PER_CURVE, 2, 2) and curve_widths.shape == (3 * 5 * cv.PIECES_PER_CURVE,)
    assert np.allclose(link_ends(curve, cv.PIECES_PER_CURVE), link_ends(straight, pc.PIECES_PER_LINK))
    assert np.allclose(curve[0, 0], [WIDTH / 2, HEIGHT / 2])  # it starts at the center


def test_the_pieces_join_end_to_end_within_a_copy():
    curve, _ = pieces([C, G, D, 0, F_SHARP, D])
    assert np.allclose(curve[1:, 0], curve[:-1, 1])


def test_the_curve_has_no_corner_where_two_links_meet():
    def cosines(segments: np.ndarray, n: int) -> list[float]:
        found = []
        for knot in (1, 2, 3):
            arriving = segments[knot * n - 1, 1] - segments[knot * n - 1, 0]
            leaving = segments[knot * n, 1] - segments[knot * n, 0]
            found.append(arriving @ leaving / np.linalg.norm(arriving) / np.linalg.norm(leaving))
        return found

    curve, _ = pieces([C, G, F_SHARP, D])
    straight, _ = pieces([C, G, F_SHARP, D], maker=pc.figure_segments)
    assert min(cosines(curve, cv.PIECES_PER_CURVE)) > 0.9  # almost the same direction (the pieces are chords of the curve)
    assert min(cosines(straight, pc.PIECES_PER_LINK)) < 0.5  # where Polychord turns sharply


def test_the_direction_at_a_knot_is_the_average_of_the_old_and_the_new_angle():
    turns = np.array([0.0, 90.0, -45.0])
    knots, handles = cv.knot_handles(turns, 10.0, 2, HEIGHT, 3)
    assert np.allclose(knots, [[10, 55, 77.5, 55], [40, 85, 107.5, 85]])
    expected = [cv.CONTROL_FACTOR * pc.figure_width(i / 3, HEIGHT) / 2 for i in range(4)]
    assert np.allclose(handles, expected) and handles[0] > handles[-1]  # wider at the center, so rounder there


def test_a_figure_without_turns_is_the_same_straight_line_as_polychord():
    curve, _ = pieces([C, C, C])
    straight, _ = pieces([C, C, C], maker=pc.figure_segments)
    start, end = straight[0, 0], straight[-1, 1]
    across = np.cross(end - start, curve[:, 1] - start) / np.linalg.norm(end - start)
    assert np.allclose(across, 0, atol=1e-9) and np.allclose(curve[-1, 1], end)


def test_the_widths_fall_from_the_center_as_polychords_do():
    _, widths = pieces([C, G, D, 0, F_SHARP, D], copies=2)
    one = widths[: widths.size // 2]
    assert np.all(np.diff(one) <= 0) and np.array_equal(widths[: one.size], widths[one.size :])
    assert one[0] == pytest.approx(pc.figure_width(0.5 / (6 * cv.PIECES_PER_CURVE), HEIGHT))


def test_a_silent_frame_has_no_pieces_and_bad_input_is_refused():
    segments, widths = pieces([])
    assert segments.shape == (0, 2, 2) and widths.shape == (0,)
    with pytest.raises(ValueError):
        cv.curve_segments(np.zeros(5), np.zeros(5, dtype=int), 0.0, 1, WIDTH, HEIGHT, 6)
    with pytest.raises(ValueError):
        pieces([C, G], copies=13)


# --- the frames -----------------------------------------------------------------------------------------------------


def frames_and_tempos(count: int = 6):
    rng = np.random.default_rng(1)
    values = rng.random((count, 88)) * (rng.random((count, 88)) > 0.8)
    return values, np.full(count, 120.0)


def test_polycurve_frames_differ_from_polychords_and_polychord_is_unchanged_by_the_new_argument(tmp_path):
    values, tempos = frames_and_tempos()
    settings = pc.DEFAULT_POLYCHORD_SETTINGS
    cv.write_polycurve_frames(values, None, tempos, settings, 10.0, "viridis", tmp_path / "curve", WIDTH, HEIGHT)
    pc.write_polychord_frames(values, None, tempos, settings, 10.0, "viridis", tmp_path / "chord", WIDTH, HEIGHT)
    pc.write_polychord_frames(values, None, tempos, settings, 10.0, "viridis", tmp_path / "same", WIDTH, HEIGHT, segments_of=pc.figure_segments)
    for i in range(len(values)):
        curve, chord, same = ((tmp_path / d / f"frame_{i:06d}.png").read_bytes() for d in ("curve", "chord", "same"))
        assert curve != chord and chord == same


def test_write_frames_needs_the_polychord_data_and_draws_what_the_module_draws(tmp_path):
    values, tempos = frames_and_tempos()
    with pytest.raises(ValueError, match="Polycurve needs the polychord data"):
        write_frames(values, tmp_path / "none", image_type="polycurve")
    write_frames(values, tmp_path / "job", colormap="viridis", image_type="polycurve", polychord=pc.PolychordData(tempos, 10.0), frame_rate=10.0)
    cv.write_polycurve_frames(values, None, tempos, pc.DEFAULT_POLYCHORD_SETTINGS, 10.0, "viridis", tmp_path / "direct", WIDTH, HEIGHT)
    for i in range(len(values)):
        assert (tmp_path / "job" / f"frame_{i:06d}.png").read_bytes() == (tmp_path / "direct" / f"frame_{i:06d}.png").read_bytes()


# --- through the job ------------------------------------------------------------------------------------------------


def test_it_follows_polychord_in_the_list_of_image_types():
    assert IMAGE_TYPES[IMAGE_TYPES.index("polychord") + 1] == "polycurve"


def test_the_job_gives_polycurve_the_beat_the_tempos_and_polychords_settings(client, monkeypatch):
    calls = spying(monkeypatch)
    r = post(client, pulse_wav(), image_type="polycurve", polychord_notes="7", polychord_min_copies="2", polychord_max_copies="9", polychord_rotation="-20")
    assert r.status_code == 200, r.text
    job = r.json()
    (values, kwargs), = calls
    assert job["image_type"] == "polycurve" and kwargs["image_type"] == "polycurve"
    assert kwargs["beat"] is not None and kwargs["beat"].shape == (job["frame_count"],)
    assert kwargs["polychord"].tempos.shape == (job["frame_count"],)
    assert kwargs["polychord_settings"] == pc.PolychordSettings(7, 2, 9, -20.0)


def test_the_served_frames_are_what_the_module_draws(client, tmp_path, monkeypatch):
    calls = spying(monkeypatch)
    job = post(client, pulse_wav(), image_type="polycurve").json()
    (values, kwargs), = calls
    data = kwargs["polychord"]
    cv.write_polycurve_frames(values, kwargs["beat"], data.tempos, kwargs["polychord_settings"], data.frame_rate, kwargs["colormap"], tmp_path / "expected", WIDTH, HEIGHT, kwargs["extra_notes"], glow_trails=kwargs["glow_trails"])
    assert served_bytes(client, job) == [(tmp_path / "expected" / f"frame_{i:06d}.png").read_bytes() for i in range(job["frame_count"])]


def test_the_number_of_notes_bounds_the_extra_notes_as_for_polychord(client):
    assert post(client, tiny(), image_type="polycurve", polychord_notes="5", extra_notes="5").status_code == 200
    r = post(client, tiny(), image_type="polycurve", polychord_notes="5", extra_notes="6")
    assert r.status_code == 400
