"""The sandbox picture: handed the note values, the recent-note data, the local peaks, the beat and the Rhythm Circles
angles; not implemented, so every frame is the plain background."""

import io

import numpy as np
import pytest
from PIL import Image

from app.services import sandbox as sb
from app.services.frame_rendering import IMAGE_HEIGHT, IMAGE_WIDTH, write_frames
from app.services.image_types import IMAGE_TYPES
from app.services.local_peaks import LocalPeaks
from app.services.recent_notes import RecentNoteData
from app.services.rhythm_circles import RhythmData

from .test_jobs_api import client  # noqa: F401
from .test_peak_tile_colors_api import post, pulse_wav
from .test_polychord_api import spying


def fake_data(frames: int) -> sb.SandboxData:
    """A ``SandboxData`` of ``frames`` frames whose numbers do not matter (the drawing does not read them yet)."""
    energy = RecentNoteData(np.zeros((frames, 84)), np.ones(frames), np.zeros((frames, 84)), None)
    peaks = LocalPeaks((), 44100, 44100, 0.35, 15.0)
    return sb.SandboxData(energy, peaks, np.zeros(frames), RhythmData(np.zeros((frames, 6))), 10.0)


def picture(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


def test_it_is_the_last_image_type():
    assert IMAGE_TYPES[-1] == "sandbox"


def test_every_frame_is_the_background_black_or_the_picked_color(tmp_path):
    values = np.random.default_rng(1).random((4, 88))
    sb.write_frames_sandbox(values, fake_data(4), "viridis", tmp_path / "black", 60, 40)
    sb.write_frames_sandbox(values, fake_data(4), "viridis", tmp_path / "blue", 60, 40, background=(10, 20, 200))
    for i in range(4):
        assert np.all(picture(tmp_path / "black" / f"frame_{i:06d}.png") == 0)
        assert np.all(picture(tmp_path / "blue" / f"frame_{i:06d}.png") == [10, 20, 200])
    assert not (tmp_path / "black" / "frame_000004.png").exists()


def test_bad_input_is_refused_before_anything_is_written(tmp_path):
    with pytest.raises(ValueError, match="one row for each"):
        sb.write_frames_sandbox(np.zeros((5, 88)), fake_data(4), "viridis", tmp_path / "a", 60, 40)
    with pytest.raises(ValueError):
        sb.write_frames_sandbox(np.zeros((4, 88)), fake_data(4), "no-such-map", tmp_path / "b", 60, 40)
    with pytest.raises(ValueError):
        sb.write_frames_sandbox(np.zeros((4, 88)), fake_data(4), "viridis", tmp_path / "c", 0, 40)
    assert not any(tmp_path.iterdir())


def test_write_frames_needs_the_sandbox_data_and_draws_what_the_module_draws(tmp_path):
    values = np.zeros((3, 88))
    with pytest.raises(ValueError, match="sandbox data"):
        write_frames(values, tmp_path / "none", image_type="sandbox")
    write_frames(values, tmp_path / "job", image_type="sandbox", sandbox=fake_data(3))
    assert picture(tmp_path / "job" / "frame_000002.png").shape == (IMAGE_HEIGHT, IMAGE_WIDTH, 3)


def test_the_job_hands_the_sandbox_every_measurement_and_serves_background_frames(client, monkeypatch):
    calls = spying(monkeypatch)
    r = post(client, pulse_wav(), image_type="sandbox", background="#102030")
    assert r.status_code == 200, r.text
    job = r.json()
    (values, kwargs), = calls
    data = kwargs["sandbox"]
    frames = job["frame_count"]
    assert isinstance(data, sb.SandboxData) and values.shape == (frames, 88)
    assert data.frame_count == frames and data.energy.frame_count == frames and data.rhythm.angles.shape == (frames, 6)
    assert len(data.peaks.peaks) > 0 and data.frame_rate == job["frame_rate"]
    served = client.get(job["frame_url_template"].replace("{index}", "0")).content
    assert np.all(np.asarray(Image.open(io.BytesIO(served)).convert("RGB")) == [0x10, 0x20, 0x30])
