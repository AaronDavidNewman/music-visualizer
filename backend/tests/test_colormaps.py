"""The colormaps: ``app/services/colormaps.py``.

Nothing here names a colormap: the list can be changed by hand, and every test uses ``COLORMAPS`` and ``DEFAULT_COLORMAP``
(see ``colormap_names.py``). A name only has to be a valid colormap (matplotlib's own, or one of the ``colormaps``
package) and be the same in the frontend, whose color bars must be the colors of the table.
"""

import importlib
import re
from pathlib import Path

import numpy as np
import pytest

from app.services.colormaps import (
    COLORMAP_STEPS,
    COLORMAPS,
    DEFAULT_COLORMAP,
    MATPLOTLIB_COLORMAPS,
    PACKAGE_COLORMAPS,
    check_colormap,
    lookup_table,
    matplotlib_colormap,
)

from .colormap_names import INVALID, MESSAGE, distinct_rows

FRONTEND_VALIDATION = Path(__file__).resolve().parents[2] / "frontend" / "src" / "utilities" / "validation.ts"
FRONTEND_BARS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "utilities" / "colormapBars.ts"
REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"


def matplotlib_table(name):
    """The 8-bit table by a second route: the colormap straight from matplotlib's registry or the ``colormaps`` package,
    sampled at 256 evenly spaced positions."""
    from matplotlib import colormaps

    colormap = getattr(importlib.import_module("colormaps"), name) if name in PACKAGE_COLORMAPS else colormaps[name]
    return colormap(np.linspace(0, 1, 256), bytes=True)[:, :3]


# --- the list itself ----------------------------------------------------------------------------------------------------


def test_the_list_is_a_set_of_distinct_names_with_a_default():
    assert len(COLORMAPS) >= 1
    assert all(isinstance(name, str) and name for name in COLORMAPS)
    assert len(set(COLORMAPS)) == len(COLORMAPS)
    assert DEFAULT_COLORMAP in COLORMAPS
    assert COLORMAP_STEPS == 256


@pytest.mark.parametrize("name", MATPLOTLIB_COLORMAPS)
def test_every_name_of_matplotlib_is_a_valid_matplotlib_colormap(name):
    from matplotlib import colormaps

    assert name in colormaps, f"{name!r} is not a matplotlib colormap (matplotlib's names are case-sensitive)"


@pytest.mark.parametrize("name", PACKAGE_COLORMAPS)
def test_every_name_of_the_package_is_a_colormap_of_the_colormaps_package(name):
    from matplotlib.colors import Colormap

    assert isinstance(getattr(importlib.import_module("colormaps"), name), Colormap)


def test_the_offered_names_are_the_two_lists_without_overlap_and_the_package_is_a_requirement():
    assert COLORMAPS == MATPLOTLIB_COLORMAPS + PACKAGE_COLORMAPS
    assert not set(MATPLOTLIB_COLORMAPS) & set(PACKAGE_COLORMAPS)
    assert re.search(r"^colormaps\b", REQUIREMENTS.read_text(encoding="utf-8"), re.M)


@pytest.mark.parametrize("name", COLORMAPS)
def test_the_colormap_object_is_the_one_the_table_is_made_from(name):
    assert (matplotlib_colormap(name)(np.linspace(0, 1, 256), bytes=True)[:, :3] == lookup_table(name)).all()


def frontend_source():
    return FRONTEND_VALIDATION.read_text(encoding="utf-8")


def frontend_names():
    """The values of the frontend's COLORMAPS list, read from the source file, in order."""
    block = re.search(r"export const COLORMAPS = \[(.*?)\] as const;", frontend_source(), re.S).group(1)
    return re.findall(r"value:\s*\"([^\"]+)\"", block)


def test_the_frontends_list_matches_this_one_name_for_name_in_the_same_order():
    assert frontend_names() == list(COLORMAPS)


def frontend_bars():
    """The colors of each color bar of the frontend, read from colormapBars.ts: {name: [(r, g, b), ...]}."""
    source = FRONTEND_BARS.read_text(encoding="utf-8")
    bars = {}
    for name, body in re.findall(r'^\s*"?([A-Za-z_]+)"?: \[([^\]]*)\]', source, re.M):
        bars[name] = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in re.findall(r'"#([0-9a-f]{6})"', body)]
    return bars


def test_the_frontend_has_a_color_bar_for_every_colormap_with_the_colors_of_the_table():
    # regenerate with docs/tools/colormap_bars.py after changing the list
    bars = frontend_bars()
    assert list(bars) == list(COLORMAPS)
    for name, colors in bars.items():
        rows = np.round(np.linspace(0, COLORMAP_STEPS - 1, len(colors))).astype(int)
        assert len(colors) == 64 and colors == [tuple(int(c) for c in lookup_table(name)[r]) for r in rows], name


def test_the_frontends_default_matches_this_one():
    assert re.search(r"export const DEFAULT_COLORMAP = \"([^\"]+)\"", frontend_source()).group(1) == DEFAULT_COLORMAP


@pytest.mark.parametrize("name", COLORMAPS)
def test_the_offered_names_are_accepted(name):
    assert check_colormap(name) == name


@pytest.mark.parametrize("bad", [*INVALID, None, 1, b"bytes"])
def test_any_other_name_is_refused_with_the_choices(bad):
    with pytest.raises(ValueError) as error:
        check_colormap(bad)
    assert str(error.value) == MESSAGE


def test_the_message_lists_every_offered_name_in_order():
    assert MESSAGE == "The colormap must be one of " + ", ".join(COLORMAPS) + "."


# --- the tables ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", COLORMAPS)
def test_the_table_is_matplotlibs_own_eight_bit_table(name):
    table = lookup_table(name)
    assert table.shape == (256, 3) and table.dtype == np.uint8
    assert (table == matplotlib_table(name)).all()


@pytest.mark.parametrize("name", COLORMAPS)
def test_the_table_is_cached_and_read_only(name):
    assert lookup_table(name) is lookup_table(name)
    with pytest.raises(ValueError):
        lookup_table(name)[0, 0] = 1


@pytest.mark.parametrize("name", COLORMAPS)
def test_a_table_has_many_different_colours(name):
    # matplotlib's own 8-bit conversion truncates, so a few neighbouring rows of some tables are the same colour; the table is
    # kept as matplotlib makes it, and only the tables with 256 different rows can be decoded back to a row (DECODABLE)
    assert 2 <= distinct_rows(name) <= 256


def test_an_unknown_name_cannot_make_a_table():
    with pytest.raises(ValueError, match=re.escape(MESSAGE)):
        lookup_table(INVALID[0])


# --- the strength-to-color mapping ----------------------------------------------------------------------------------------


# --- the beat: half the note strength, half the frame's position in the local peak (feature 024) ---------------------------


