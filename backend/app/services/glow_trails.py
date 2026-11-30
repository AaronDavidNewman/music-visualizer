"""Glow and trails for the Spirograph and Polychord pictures (feature 051).

**The two settings.** *Glow* (0 to 100 percent) gives every line a soft halo of its own color; *Trail length* (0 to 4
seconds) keeps a fading copy of the frames before, so a moving line leaves a trace. The page and a request that does not
send them use Glow 50 and a 1 second trail (``DEFAULT_GLOW_TRAILS``); the Python functions default to both off
(``NO_GLOW_TRAILS``), which is the old picture, drawn exactly as before.

**Offsets.** Everything is worked out as ``PictureOffsets``: each channel of the picture minus the background color, so
fading toward the background is shrinking toward 0 and works on any picked background (feature 050).

**The trail.** Each frame, every offset of the previous frame (without its glow) is faded: its size ``v`` becomes
``max(0, (v + c) keep - c)`` with ``keep = 0.5 ** (6 / (frame_rate * trail))`` and ``c = 255 / 63`` (``fade``). The
half-life is a sixth of the trail (a quarter filled Spirograph's dense curves into a solid disc), and ``c`` makes the
brightest offset, 255, reach exactly 0 after ``frame_rate * trail`` frames: a line has gone when the trail length has passed,
at any frame rate. The new frame's lines are then laid **over** the faded trail by their
coverage (``compose``): a pixel the lines cover keeps exactly the line's color, an edge blends into the trail.

**The glow.** Two blurs of the frame's offsets (trails too), with spreads of a hundredth and a thirtieth of the picture's
height, weighted 0.6 and 0.4 and multiplied by ``glow / 100 * GLOW_GAIN``, are screened onto the offsets **under** the lines
(``glow``): ``o + g (1 - o / room)``, ``room`` being how far the channel can go from the background in that direction, so
nothing passes white (or black) and the lines keep their colors.

**Order.** The pictures are drawn by a few threads; the trail needs the frames in order, so ``write_glow_frames`` draws a
batch in parallel, applies the trail and the glow one frame after another, then saves the batch in parallel. The result does
not depend on the threads.

Order of operations:
    1. Check the two settings - ``check_glow_trails()`` - a ``GlowTrails``; with both 0, draw and save each frame as before
       (``write_glow_frames()`` with ``draw_picture``) and stop.
    2. Work out the per-frame fade - ``keep_factor()`` - one number from the trail length and the frame rate (none without
       a trail).
    3. For each batch of frames, draw the lines on a transparent canvas, a few threads at once - ``draw_layer`` (the image
       type's ``_frame(..., transparent=True)``) - ``LineLayer`` ``(height, width, 4)``.
    4. For each frame in order: fade the previous frame's offsets - ``fade()`` - ``PictureOffsets``; lay the lines over
       them - ``compose()`` - ``PictureOffsets`` (kept for the next frame); add the glow - ``glow()`` - ``PictureOffsets``;
       add the background and round - ``Pictures`` ``(height, width, 3)``.
    5. Save the batch, a few threads at once, as ``frame_<index>.png``.
"""

import math
import numbers
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt
from PIL import Image
from scipy.ndimage import gaussian_filter

from .array_types import ArrayLike, LineLayer, PictureOffsets, Pictures
from .frame_saving import SAVE_WORKERS

CHANNEL_MAX = 255.0
MAX_GLOW = 100.0  # percent
MAX_TRAIL = 4.0  # seconds
DEFAULT_GLOW = 50.0  # the page's and the API's default (the user chose on by default)
DEFAULT_TRAIL = 1.0
HALF_LIVES_PER_TRAIL = 6  # the half-life of the fade is the trail length over this
FADE_OFFSET = CHANNEL_MAX / (2**HALF_LIVES_PER_TRAIL - 1)  # with that half-life, the brightest offset (255) reaches 0 exactly at the trail length
GLOW_SIGMA_DIVISORS = (100.0, 30.0)  # the spreads of the two blurs: the picture's height over these
GLOW_WEIGHTS = (0.6, 0.4)  # the narrow blur and the wide one
GLOW_GAIN = 2.0  # the glow at 100 percent (tuned by eye, research Decision 5)
SMALL_FACTOR = 2  # each blur of the halo is worked out on a picture made this many times smaller (never below a spread of 2 pixels)
BATCH_PER_WORKER = 4  # frames drawn at once for each thread when the trail needs them in order

GLOW_MESSAGE = f"The glow must be a number from 0 to {MAX_GLOW:g}."
TRAIL_MESSAGE = f"The trail length must be a number of seconds from 0 to {MAX_TRAIL:g}."


@dataclass(frozen=True)
class GlowTrails:
    """The two settings.

    Attributes:
        ``glow``: the strength of the halo, a number from 0 (none) to 100 percent.
        ``trail``: the trail length, a number of seconds from 0 (none) to 4: how long a line takes to fade into the
            background.
    """

    glow: float
    trail: float

    @property
    def off(self) -> bool:
        """True when both are 0: the old picture."""
        return self.glow == 0 and self.trail == 0


NO_GLOW_TRAILS = GlowTrails(0.0, 0.0)
DEFAULT_GLOW_TRAILS = GlowTrails(DEFAULT_GLOW, DEFAULT_TRAIL)


def _number(value: object, high: float, message: str) -> float:
    """``value`` as a float from 0 to ``high``; a bool, NaN, an infinity or anything else is refused with ``message``."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real) or not math.isfinite(value) or not 0 <= value <= high:
        raise ValueError(message)
    return float(value)


def check_glow(value: object) -> float:
    """The glow, a number from 0 to 100."""
    return _number(value, MAX_GLOW, GLOW_MESSAGE)


def check_trail(value: object) -> float:
    """The trail length, a number of seconds from 0 to 4."""
    return _number(value, MAX_TRAIL, TRAIL_MESSAGE)


def check_glow_trails(value: object) -> GlowTrails:
    """``value`` if it is a ``GlowTrails`` with both settings in range; anything else is refused."""
    if not isinstance(value, GlowTrails):
        raise ValueError("The glow and trail settings must be a GlowTrails.")
    return GlowTrails(check_glow(value.glow), check_trail(value.trail))


def keep_factor(trail: float, frame_rate: float) -> float:
    """The factor of the fade each frame, ``0.5 ** (6 / (frame_rate * trail))``: the half-life is a sixth of the trail."""
    trail = check_trail(trail)
    if trail == 0:
        raise ValueError("A trail of 0 seconds has no fade.")
    if isinstance(frame_rate, (bool, np.bool_)) or not isinstance(frame_rate, numbers.Real) or not math.isfinite(frame_rate) or frame_rate <= 0:
        raise ValueError("The frame rate must be a number above 0.")
    return 0.5 ** (HALF_LIVES_PER_TRAIL / (float(frame_rate) * trail))


def line_layer(buffer: ArrayLike, width: int, height: int, message: str) -> LineLayer:
    """The RGBA buffer of a transparent matplotlib canvas as a ``LineLayer``: the colors as they are (matplotlib's buffer is
    not premultiplied) and the alpha over 255 as the coverage.

    Arrays:
        ``buffer``: ``ArrayLike`` ``(height, width, 4)`` - the canvas, ``uint8``.

    Returns:
        ``LineLayer`` ``(height, width, 4)`` - float32; a ``buffer`` of another size is refused with ``message``.
    """
    array = np.asarray(buffer)
    if array.shape != (height, width, 4):
        raise ValueError(message)
    layer = array.astype(np.float32)
    layer[..., 3] /= CHANNEL_MAX
    return layer


def fade(offsets: ArrayLike, keep: float) -> PictureOffsets:
    """The offsets one frame later: each size ``v`` becomes ``max(0, (v + c) keep - c)`` (``c`` = ``FADE_OFFSET``), the sign kept.

    Arrays:
        ``offsets``: ``PictureOffsets`` ``(height, width, 3)`` - the previous frame minus the background.

    Returns:
        ``PictureOffsets`` ``(height, width, 3)`` - nearer the background; 255 reaches 0 after ``frame_rate * trail`` frames.
    """
    array = np.asarray(offsets, dtype=np.float32)
    size = np.abs(array)  # a new array: the input is not changed; the rest is done in place, as this runs once a frame in order
    size *= np.float32(keep)  # (v + c) keep - c = v keep - c (1 - keep)
    size -= np.float32(FADE_OFFSET * (1.0 - keep))
    np.maximum(size, 0.0, out=size)
    return np.copysign(size, array, out=size)


def compose(layer: ArrayLike, background: tuple[int, int, int], under: ArrayLike) -> PictureOffsets:
    """The lines laid over ``under`` by their coverage: ``coverage (color - background) + (1 - coverage) under``.

    Arrays:
        ``layer``: ``LineLayer`` ``(height, width, 4)`` - the line colors and their coverage.
        ``under``: ``PictureOffsets`` ``(height, width, 3)`` - what lies below (the faded trail, or zeros).

    Returns:
        ``PictureOffsets`` ``(height, width, 3)`` - a fully covered pixel is exactly the line's color.
    """
    lines = np.asarray(layer, dtype=np.float32)
    below = np.asarray(under, dtype=np.float32)
    if lines.ndim != 3 or lines.shape[2] != 4 or below.shape != lines.shape[:2] + (3,):
        raise ValueError("The layer must be (height, width, 4) and what lies under it (height, width, 3).")
    coverage = lines[..., 3:4]
    result = lines[..., :3] - np.asarray(background, dtype=np.float32)  # the same as coverage (C - B) + (1 - coverage) under,
    result -= below  # written as under + coverage (C - B - under) so that it takes a few passes over the picture
    result *= coverage
    result += below
    return result


def glow(offsets: ArrayLike, coverage: ArrayLike, strength: float, height: int, background: tuple[int, int, int] = (0, 0, 0)) -> PictureOffsets:
    """The offsets with a soft halo screened in under the lines.

    ``g = strength * GLOW_GAIN * (0.6 blur(offsets, height / 100) + 0.4 blur(offsets, height / 30))``; each channel becomes
    ``o + (1 - coverage) g (1 - o' / room)``, ``o'`` the part of ``o`` in the direction of ``g`` and ``room`` how far the
    channel can go from the background that way (``255 - background`` up, ``background`` down), then clipped to that room.

    Arrays:
        ``offsets``: ``PictureOffsets`` ``(height, width, 3)`` - the composed frame minus the background.
        ``coverage``: ``ArrayLike`` ``(height, width)`` - the lines' coverage, 0 to 1 (the last channel of ``LineLayer``).

    Returns:
        ``PictureOffsets`` ``(height, width, 3)`` - the same where the lines cover a pixel, brighter toward the line color
        around them; ``strength`` 0 returns the offsets unchanged.
    """
    array = np.asarray(offsets, dtype=np.float32)
    if strength <= 0:
        return array
    halo = _halo(array, height)
    halo *= np.float32(strength * GLOW_GAIN)
    back = np.asarray(background, dtype=np.float32)
    room_up, room_down = CHANNEL_MAX - back, back
    if not back.any():  # on black every offset and the halo are 0 or more: the screen is two passes
        halo *= 1.0 - array / CHANNEL_MAX
    else:
        up = halo >= 0
        room = np.where(up, room_up, room_down)
        along = np.where(up, np.maximum(array, 0.0), np.maximum(-array, 0.0))  # the part of the offset already in the halo's direction
        along /= np.maximum(room, 1.0)
        halo *= 1.0 - along  # the screen: the nearer the channel is to white (or black), the less is added
    halo *= 1.0 - np.asarray(coverage, dtype=np.float32)[..., None]  # under the lines
    halo += array
    return np.clip(halo, -room_down, room_up, out=halo)


def _halo(array: PictureOffsets, height: int) -> PictureOffsets:
    """The two blurs of the glow added up: ``0.6 blur(height / 100) + 0.4 blur(height / 30)`` of each channel.

    The halo is smooth, so it is worked out on smaller pictures and scaled back up with straight lines between the pixels: the
    narrow blur on the picture made up to 2 times smaller, the wide one on that made 2 times smaller again (each spread made as
    many times smaller, never below 2 pixels), so it looks the same at a fraction of the cost and its size relative to the
    picture does not change.

    Arrays:
        ``array``: ``PictureOffsets`` ``(height, width, 3)`` - the offsets to blur.

    Returns:
        ``PictureOffsets`` ``(height, width, 3)`` - the blurred offsets, weighted (not yet multiplied by the strength).
    """
    narrow, wide = (height / divisor for divisor in GLOW_SIGMA_DIVISORS)
    first = SMALL_FACTOR if narrow / SMALL_FACTOR >= 2 else 1  # the narrow blur's picture
    second = SMALL_FACTOR if wide / (first * SMALL_FACTOR) >= 2 else 1  # the wide blur's, smaller again
    rows, columns = array.shape[:2]
    size1 = (max(1, columns // first), max(1, rows // first))
    size2 = (max(1, size1[0] // second), max(1, size1[1] // second))
    channels = []
    for channel in range(array.shape[2]):
        plane = Image.fromarray(np.ascontiguousarray(array[..., channel]), "F")
        reduced = plane.resize(size1, Image.Resampling.BOX) if first > 1 else plane
        mixed = np.float32(GLOW_WEIGHTS[0]) * gaussian_filter(np.asarray(reduced), sigma=narrow / first)
        smaller = reduced.resize(size2, Image.Resampling.BOX) if second > 1 else reduced
        spread = Image.fromarray(gaussian_filter(np.asarray(smaller), sigma=wide / (first * second)), "F")
        mixed += np.float32(GLOW_WEIGHTS[1]) * np.asarray(spread.resize(size1, Image.Resampling.BILINEAR) if second > 1 else spread)
        image = Image.fromarray(mixed, "F")
        channels.append(np.asarray(image.resize((columns, rows), Image.Resampling.BILINEAR) if first > 1 else image))
    return np.stack(channels, axis=2)


def _picture(offsets: PictureOffsets, background: tuple[int, int, int]) -> Pictures:
    """The offsets plus the background, rounded and kept within 0 to 255.

    Arrays:
        ``offsets``: ``PictureOffsets`` ``(height, width, 3)`` - the finished frame minus the background.

    Returns:
        ``Pictures`` ``(height, width, 3)`` - the picture to save.
    """
    picture = offsets + np.asarray(background, dtype=np.float32)
    np.rint(picture, out=picture)
    np.clip(picture, 0, CHANNEL_MAX, out=picture)  # the offsets are within the room already; this only guards the rounding
    return picture.astype(np.uint8)


def _save(picture: Pictures, directory: Path, index: int) -> None:
    """Save one picture as ``frame_<index>.png`` in ``directory``.

    Arrays:
        ``picture``: ``Pictures`` ``(height, width, 3)`` - the picture.
    """
    Image.fromarray(picture, "RGB").save(directory / f"frame_{index:06d}.png", compress_level=1)


def write_glow_frames(
    draw_picture: Callable[[int], Pictures],
    draw_layer: Callable[[int], LineLayer],
    count: int,
    directory: Path,
    background: tuple[int, int, int],
    settings: GlowTrails,
    frame_rate: float | None,
    workers: int = SAVE_WORKERS,
) -> None:
    """Save ``count`` frames as ``frame_000000.png`` and up, with the glow and the trail of ``settings``.

    With both settings 0 each frame is ``draw_picture(index)``, drawn and saved by a few threads as before. Otherwise
    ``draw_layer(index)`` (the lines on a transparent canvas) is drawn in batches by ``workers`` threads, the trail and
    the glow are applied in frame order, and the batch is saved; the pictures are the same whatever ``workers`` is.
    ``frame_rate`` (frames a second) is needed when there is a trail.

    Arrays:
        ``draw_picture``: a function of the frame index that returns its ``Pictures`` ``(height, width, 3)`` on the
            background (the old drawing).
        ``draw_layer``: a function of the frame index that returns its ``LineLayer`` ``(height, width, 4)``: the lines on
            a transparent canvas.
    """
    settings = check_glow_trails(settings)
    if settings.off:
        def write(index: int) -> None:
            _save(draw_picture(index), directory, index)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            for future in [pool.submit(write, index) for index in range(count)]:
                future.result()  # raises the first error of a worker, if there was one
        return
    keep = 0.0  # no trail: each frame is laid over the plain background
    if settings.trail > 0:
        if frame_rate is None:
            raise ValueError("A trail needs the frame rate.")
        keep = keep_factor(settings.trail, frame_rate)
    strength = settings.glow / MAX_GLOW

    def finish(index: int, current: PictureOffsets, coverage: npt.NDArray[np.float32]) -> None:
        _save(_picture(glow(current, coverage, strength, current.shape[0], background), background), directory, index)

    ahead = max(1, workers * BATCH_PER_WORKER)  # layers drawn ahead of the frame being laid over its trail
    previous: PictureOffsets | None = None
    finishing: list[Future[None]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        drawing = {index: pool.submit(draw_layer, index) for index in range(min(count, ahead))}
        for index in range(count):
            lines = np.asarray(drawing.pop(index).result(), dtype=np.float32)
            if index + ahead < count:
                drawing[index + ahead] = pool.submit(draw_layer, index + ahead)
            under = fade(previous, keep) if previous is not None and keep > 0 else np.zeros(lines.shape[:2] + (3,), np.float32)
            current = compose(lines, background, under)  # in order, on this thread: the next frame's trail
            previous = current
            finishing.append(pool.submit(finish, index, current, lines[..., 3]))  # the glow and the saving, on the threads
            if len(finishing) > ahead:  # keep the pictures waiting to be saved few, and raise a worker's error early
                finishing.pop(0).result()
        for future in finishing:
            future.result()
