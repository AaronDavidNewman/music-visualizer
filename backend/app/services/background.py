"""The background color that the user may pick for the pictures (feature 050).

No data processing: this module only holds the setting's default, its message, the check of the text sent with a job
(``check_background``) and its conversion to the color the drawing uses (``background_color``).

The text is ``default`` (each image type keeps its own background: the middle color of the colormap for Decay, Decay Exp,
Chromatic Decay, Polar chords and Rhythm Circles; black for Chromatic Wireframe, Polychord and Spirograph; dark grey for
Energy graphs) or ``#`` and six hex digits in either case. The color replaces the background of those nine types and
nothing else; Contour has no background (its colors fill the whole picture) and ignores it.
"""

import re

DEFAULT_BACKGROUND = "default"
BACKGROUND_MESSAGE = "The background must be default or a color written as # and six hex digits, such as #1a2b3c."

# BackgroundColor: the background a writer is asked to use - ``None`` for the type's own background, or one color as
# (red, green, blue), each a whole number from 0 to 255. A tuple, not an array, so it is not one of ``array_types``.
BackgroundColor = tuple[int, int, int] | None

_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def check_background(value: object) -> str:
    """Return the background setting in its normal form: ``"default"`` or the color as lowercase ``#rrggbb``.

    Anything else (not a string, an empty text, ``#fff``, a color name, a text with spaces) raises ``ValueError`` with
    ``BACKGROUND_MESSAGE``.
    """
    if value == DEFAULT_BACKGROUND:
        return DEFAULT_BACKGROUND
    if isinstance(value, str) and _HEX.fullmatch(value):
        return value.lower()
    raise ValueError(BACKGROUND_MESSAGE)


def background_color(value: str) -> BackgroundColor:
    """The color a checked setting asks for: ``None`` for ``"default"``, else ``(red, green, blue)`` from 0 to 255."""
    value = check_background(value)
    if value == DEFAULT_BACKGROUND:
        return None
    return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))


def check_background_color(value: object) -> BackgroundColor:
    """Return ``value`` as a ``BackgroundColor`` when it is ``None`` or three whole numbers from 0 to 255 (not bools);
    anything else raises ``ValueError``. Used by the drawing, which takes the color already converted."""
    if value is None:
        return None
    if isinstance(value, (tuple, list)) and len(value) == 3 and all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= 255 for c in value):
        return (int(value[0]), int(value[1]), int(value[2]))
    raise ValueError("The background color must be None or three whole numbers from 0 to 255.")


def background_or(background: BackgroundColor, own: tuple[int, int, int]) -> tuple[int, int, int]:
    """The background a writer draws on: the picked ``background``, or the type's ``own`` when none was picked."""
    return own if background is None else (int(background[0]), int(background[1]), int(background[2]))
