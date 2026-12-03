"""Membrane on the graphics card (feature 053): the shader must draw what the numpy drawing draws, within a small tolerance. Skipped,
with the reason, where no OpenGL 3.3 context can be made."""

import numpy as np
import pytest

from app.services import membrane as mb
from app.services import ripples as rp
from app.services.colormaps import MIDDLE_COLOR_ROW, lookup_table
from app.services.membrane_gpu import MembraneRenderer
from app.services.ripple_gpu import gpu_available

pytestmark = pytest.mark.skipif(not gpu_available(), reason="no OpenGL 3.3 context can be made here (no usable graphics card)")

W, H, FPS = 600, 400, 30


def close_enough(gpu: np.ndarray, cpu: np.ndarray) -> None:
    difference = np.abs(gpu.astype(int) - cpu.astype(int))
    assert np.mean(difference <= 2) >= 0.995, f"only {np.mean(difference <= 2):.4f} of the channels within 2"
    assert difference.max() <= 8


def scenes(width: int = W, height: int = H) -> list[tuple[str, np.ndarray, np.ndarray, float]]:
    steady = np.zeros((150, 84))
    steady[:, 40] = 1.0
    steady[40:, 47] = 0.7
    amounts = np.zeros((3, 84))
    amounts[0, 40], amounts[1, 47], amounts[2, [12, 83]] = 1.0, 0.8, 0.9
    starts = rp.RippleStarts(np.array([0.2, 1.0, 2.0]), amounts)
    many = rp.RippleStarts(np.array([0.1]), np.linspace(0.2, 1.0, 84)[None, :])
    result = []
    for label, time, use_steady, use_starts in (
        ("one", 0.6, np.zeros_like(steady), starts),
        ("two", 1.4, steady, starts),
        ("four", 2.5, steady, starts),
        ("many", 0.9, steady, many),
    ):
        profiles, notes = mb.frame_profiles(time, FPS, use_steady, use_starts, 3.0, 0.1, width, height)
        result.append((label, profiles, notes, time))
    return result


@pytest.mark.parametrize("colormap", ["coolwarm", "viridis"])
def test_the_graphics_card_draws_what_numpy_draws(colormap):
    colors = lookup_table(colormap)
    with MembraneRenderer(W, H, colors, 3.0) as gpu:
        for label, profiles, notes, time in scenes():
            assert len(notes) > 0, label
            close_enough(gpu.render(profiles, notes, time), mb.draw_cpu(profiles, notes, time, W, H, 3.0, colors))


@pytest.mark.parametrize("width, height", [(300, 500), (257, 211)])
def test_tall_and_odd_pictures_match_too(width, height):
    colors = lookup_table("viridis")
    with MembraneRenderer(width, height, colors, 3.0) as gpu:
        for label, profiles, notes, time in scenes(width, height)[1:3]:
            close_enough(gpu.render(profiles, notes, time), mb.draw_cpu(profiles, notes, time, width, height, 3.0, colors))


def test_a_calm_drumhead_is_exactly_the_middle_color():
    colors = lookup_table("coolwarm")
    calm = np.zeros((0, 2, rp.PROFILE_SAMPLES), np.float32)
    with MembraneRenderer(W, H, colors, 3.0) as gpu:
        picture = gpu.render(calm, np.zeros(0, np.int64), 5.0)
    assert (picture == colors[MIDDLE_COLOR_ROW]).all()


def test_the_same_frame_drawn_twice_is_identical():
    colors = lookup_table("coolwarm")
    label, profiles, notes, time = scenes()[2]
    with MembraneRenderer(W, H, colors, 3.0) as gpu:
        assert np.array_equal(gpu.render(profiles, notes, time), gpu.render(profiles, notes, time))


def test_the_writer_on_the_graphics_card_matches_the_numpy_writer(tmp_path):
    from PIL import Image

    values = np.zeros((10, 88))
    values[:, 40] = 1.0
    values[4:, 47] = 0.5
    amounts = np.zeros((1, 84))
    amounts[0, 47] = 0.8
    starts = rp.RippleStarts(np.array([0.4]), amounts)
    mb.write_membrane_frames(values, starts, mb.MembraneSettings(), "coolwarm", tmp_path / "gpu", W, H, 10, renderer="gpu")
    mb.write_membrane_frames(values, starts, mb.MembraneSettings(), "coolwarm", tmp_path / "cpu", W, H, 10, renderer="cpu")
    for i in range(10):
        name = f"frame_{i:06d}.png"
        with Image.open(tmp_path / "gpu" / name) as a, Image.open(tmp_path / "cpu" / name) as b:
            close_enough(np.asarray(a), np.asarray(b))
