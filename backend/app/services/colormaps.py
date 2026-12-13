"""Colors from a named colormap: one of matplotlib's own, or one of the scientific colormaps of the ``colormaps``
package (cmocean's algae, deep and speed, Crameri's acton and managua, and CMasher's amber, ember, emerald, pepper and
seasons).

A picture takes its colors from the table of the chosen colormap (256 entries, row 0 the first color and row 255 the
last; row 128 is the middle color that most pictures use as their background).

This module finds the colormaps. matplotlib and the ``colormaps`` package are imported the first time a colormap is
needed (never ``pyplot``), so the server starts and the tests that do not draw run without paying for them.

Order of operations:
    1. Check the name - ``check_colormap()`` - one of ``COLORMAPS``, else refused.
    2. Find the colormap - ``matplotlib_colormap()`` - matplotlib's registry for ``MATPLOTLIB_COLORMAPS``, the
       ``colormaps`` package for ``PACKAGE_COLORMAPS``: a matplotlib ``Colormap`` (Contour hands it to ``contourf``).
    3. Build the table - ``lookup_table()`` (made once for each name, then cached) - samples the colormap at 256 evenly
       spaced positions: ``ColorTable`` ``(256, 3)``, the RGB color of each step, read-only.
    4. (Separate check, used by the drawing of the types that follow the beat) ``check_beat()`` - turns the beat
       positions into a float64 array and refuses what is not one number from 0 to 1 for each frame: ``BeatPositions``
       ``(frames,)``.
"""

import functools
import importlib
from typing import TYPE_CHECKING

import numpy as np

from .array_types import ArrayLike, BeatPositions, ColorTable

if TYPE_CHECKING:
    from matplotlib.colors import Colormap

# matplotlib's own colormaps, found by name in its registry
MATPLOTLIB_COLORMAPS = (
    "coolwarm", "YlOrRd", "inferno", "Blues", "viridis", "Greys", "hsv", "hot", "Wistia", "Paired", "gist_rainbow",
)
# the scientific colormaps of the ``colormaps`` package, taken from the package by name (managua is in matplotlib 3.10 as
# well, with the same colors; the package is used for all ten so that the colors do not depend on the matplotlib version)
PACKAGE_COLORMAPS = ("algae", "deep", "speed", "acton", "amber", "ember", "emerald", "pepper", "managua", "seasons")
COLORMAPS = MATPLOTLIB_COLORMAPS + PACKAGE_COLORMAPS
DEFAULT_COLORMAP = "coolwarm"
COLORMAP_STEPS = 256
MIDDLE_COLOR_ROW = 128  # the middle color of the colormap: the background of most pictures


def check_colormap(value: object) -> str:
    """Return ``value`` when it is exactly one of the offered names (no trimming, no case folding)."""
    if not isinstance(value, str) or value not in COLORMAPS:
        raise ValueError(f"The colormap must be one of {', '.join(COLORMAPS)}.")
    return value


def matplotlib_colormap(name: str) -> "Colormap":
    """The matplotlib ``Colormap`` of the offered colormap ``name``: from matplotlib's registry, or from the ``colormaps``
    package for the names in ``PACKAGE_COLORMAPS`` (whose colormaps are matplotlib ``ListedColormap`` objects)."""
    check_colormap(name)
    if name in PACKAGE_COLORMAPS:
        return getattr(importlib.import_module("colormaps"), name)
    from matplotlib import colormaps  # imported here on purpose: see the module docstring

    return colormaps[name]


@functools.lru_cache(maxsize=None)
def lookup_table(name: str) -> ColorTable:
    """The 8-bit colors of the colormap ``name``: a read-only ``uint8`` array of shape ``(256, 3)``.

    The scale is sampled at 256 evenly spaced positions, so the table spans the whole colormap whatever its own number
    of entries is: row 0 is the first color of the scale and row 255 the last.

    Returns:
        ``ColorTable`` ``(256, 3)`` - the red, green and blue (0 to 255) of each of the 256 steps of the colormap, from
        its first color to its last; read-only.
    """
    colormap = matplotlib_colormap(name)
    table = np.ascontiguousarray(colormap(np.linspace(0, 1, COLORMAP_STEPS), bytes=True)[:, :3], dtype=np.uint8)
    table.setflags(write=False)
    return table


def check_beat(beat: ArrayLike, frames: int) -> BeatPositions:
    """Return ``beat`` as a float64 array when it is one number from 0 to 1 for each of ``frames`` frames; else refuse
    it.

    Arrays:
        ``beat``: ``ArrayLike`` ``(frames,)`` - the place of the middle of each frame in the local energy peak, from 0
            (the bottom of the beat) to 1 (the top).

    Returns:
        ``BeatPositions`` ``(frames,)`` - the same numbers as float64, checked to be finite and from 0 to 1.
    """
    message = f"The beat must be one number from 0 to 1 for each of the {frames} frames."
    array = np.asarray(beat)
    if array.ndim != 1 or array.shape[0] != frames or array.dtype.kind not in "iuf":
        raise ValueError(message)
    array = array.astype(np.float64)
    if not np.all(np.isfinite(array)) or array.min(initial=0.0) < 0.0 or array.max(initial=1.0) > 1.0:
        raise ValueError(message)
    return array
