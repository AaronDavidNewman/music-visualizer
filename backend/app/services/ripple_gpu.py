"""The graphics card drawing of the Ripples picture (feature 052): the first image type drawn with shaders (``moderngl``).

The music is worked out in ``ripples`` (the radial profile of each source of a frame); this module only adds up the ripples of the
sources at every pixel and lights the water, with the same formula as ``ripples.wave_field()`` and ``ripples.shade()`` (the numpy
drawing, which the tests hold this one to). It opens a **standalone** (headless) OpenGL 3.3 context, draws one full-screen triangle
strip into a framebuffer of the picture's size and reads the pixels back, about 0.3 ms a frame at 600 x 400.

* The profiles are a 32-bit float texture (2048 distances x 32 sources) read with ``texelFetch`` at the two nearest samples and mixed
  in the shader: the hardware's linear filter uses fewer bits for its weights and would drift from numpy's interpolation.
* The colormap is a 256 x 1 texture read with ``texelFetch`` at ``floor(255 level + 0.5)`` (GLSL's ``round`` leaves halves to the
  driver).
* The pixel centers are converted to the picture's axes (y from the top), and the rows read back are turned over (OpenGL's first row
  is the bottom one).

Order of operations:
    1. Make a context once to see whether the graphics card can be used - ``gpu_available()``.
    2. Make the context, the program, the profile and colormap textures and the framebuffer - ``RippleRenderer.__init__()``, from the
       ``ColorTable`` ``(256, 3)``, the ``SourcePlaces`` ``(84, 2)`` and the ``Wavelengths`` ``(84,)`` of ``ripples``.
    3. For each frame write the sources and the ``RadialProfiles`` ``(sources, 2048)`` of the frame's ``SourceNotes`` ``(sources,)``,
       draw and read back - ``RippleRenderer.render()`` - ``Pictures`` ``(height, width, 3)``.
"""

import math

import moderngl
import numpy as np

from .array_types import ArrayLike, ColorTable, Pictures, RadialProfiles, SourceNotes
from .ripples import (
    AMBIENT,
    DIFFUSE,
    EPSILON,
    HEIGHT_GAIN,
    MAX_SOURCES,
    PROFILE_SAMPLES,
    REFERENCE_NOTE,
    SHININESS,
    SLOPE_GAIN,
    FAST_SHARE,
    FAST_WEIGHT,
    PAIR_WEIGHT,
    SPECULAR,
    check_ripples_lifetime,
    drift_phase,
    lighting,
    source_places,
    wave_speed,
    wavelengths,
)

VERTEX_SHADER = """
#version 330
in vec2 corner;
void main() { gl_Position = vec4(corner, 0.0, 1.0); }
"""

FRAGMENT_SHADER = f"""
#version 330
uniform sampler2D profiles;      // R32F: x the distance sample, y the source
uniform sampler2D colors;        // RGB8, 256 x 1: the colormap
uniform vec4 sources[{MAX_SOURCES}];         // x, y (pixels, y from the top), wavelength, unused
uniform int count;
uniform float picture_height;
uniform float step;              // pixels between two distance samples
uniform float drift;             // the crests' drift, a part of a turn
uniform float reference;         // 2 pi over the wavelength the shading counts every source with
uniform vec3 light;
uniform vec3 halfway;
uniform float calm_diffuse;
uniform float calm_specular;
uniform float height_gain;
uniform float slope_gain;
uniform float ambient;
uniform float diffuse;
uniform float specular;
uniform float shininess;
out vec4 color;

const int SAMPLES = {PROFILE_SAMPLES};
const float TWO_PI = {2 * math.pi!r};
const float SLOWER = {1.0 + FAST_SHARE!r};   // the even crests' wavelength over the odd ones'
const float PAIR = {float(PAIR_WEIGHT)!r};
const float FAST = {float(FAST_WEIGHT)!r};   // the even crests' strength
const float SCALE = {1.0 / (1.0 + FAST_WEIGHT)!r};

void main() {{
    vec2 p = vec2(gl_FragCoord.x, picture_height - gl_FragCoord.y);
    float h = 0.0;
    vec2 slope = vec2(0.0);
    for (int i = 0; i < count; i++) {{
        vec2 delta = p - sources[i].xy;
        float d = sqrt(delta.x * delta.x + delta.y * delta.y);
        float position = d / step;
        float low = floor(position);
        float w = position - low;
        int index = int(low);
        float a = 0.0;
        if (index < SAMPLES - 1) {{
            a = texelFetch(profiles, ivec2(index, i), 0).r * (1.0 - w) + texelFetch(profiles, ivec2(index + 1, i), 0).r * w;
        }}
        float fa = TWO_PI * (d / sources[i].z - drift);
        float fb = TWO_PI * (d / (sources[i].z * SLOWER) - drift);
        h += a * (SCALE * ((sin(fa) + PAIR * sin(0.5 * fa)) + FAST * (sin(fb) - PAIR * sin(0.5 * fb))));
        float change = SCALE * ((cos(fa) + 0.5 * PAIR * cos(0.5 * fa)) + FAST * (cos(fb) - 0.5 * PAIR * cos(0.5 * fb)));
        slope += (a * change * reference / max(d, {EPSILON!r})) * delta;
    }}
    float level = 0.5 + 0.5 * tanh(height_gain * h);
    int row = int(clamp(floor(255.0 * level + 0.5), 0.0, 255.0));
    vec3 base = texelFetch(colors, ivec2(row, 0), 0).rgb;
    vec3 n = vec3(-slope_gain * slope.x, -slope_gain * slope.y, 1.0);
    n = n / sqrt(n.x * n.x + n.y * n.y + 1.0);
    float facing = n.x * light.x + n.y * light.y + n.z * light.z;
    float shade = (ambient + diffuse * max(facing, 0.0)) / calm_diffuse;
    float toward = max(n.x * halfway.x + n.y * halfway.y + n.z * halfway.z, 0.0);
    float highlight = clamp(specular * max(pow(toward, shininess) - calm_specular, 0.0), 0.0, 1.0);
    vec3 rgb = clamp(base * shade, 0.0, 1.0);
    rgb = rgb + highlight * (1.0 - rgb);
    color = vec4(rgb, 1.0);
}}
"""

_AVAILABLE: list[bool] = []  # the answer of gpu_available(), once known


def gpu_available() -> bool:
    """Whether a standalone OpenGL 3.3 context can be made here (asked once, then remembered); any failure means no."""
    if not _AVAILABLE:
        try:
            context = moderngl.create_standalone_context(require=330)
            context.release()
            _AVAILABLE.append(True)
        except Exception:  # no driver, no display server, a remote session...: the numpy drawing takes over
            _AVAILABLE.append(False)
    return _AVAILABLE[0]


class RippleRenderer:
    """One headless OpenGL context that draws Ripples pictures of one size and colormap; use it in a ``with`` block (the context is
    released at its end).

    Attributes:
        ``width``, ``height``: the picture size in pixels.
        ``places``: ``SourcePlaces`` ``(84, 2)`` - the source of each note (``ripples.source_places``).
        ``waves``: ``Wavelengths`` ``(84,)`` - the wavelength of each note (``ripples.wavelengths``).
    """

    def __init__(self, width: int, height: int, colors: ArrayLike, lifetime: float) -> None:
        """Make the context, the program, the textures and the framebuffer for pictures of ``width`` x ``height`` whose rings live
        ``lifetime`` seconds.

        Arrays:
            ``colors``: ``ArrayLike`` ``(256, 3)`` - the colormap (``ColorTable``).
        """
        table: ColorTable = np.ascontiguousarray(np.asarray(colors, dtype=np.uint8))
        if table.shape != (256, 3):
            raise ValueError("The colors must be a (256, 3) table.")
        self.places = source_places(width, height)
        self.waves = wavelengths(height)
        self.width, self.height = int(width), int(height)
        self.context = moderngl.create_standalone_context(require=330)
        self.program = self.context.program(vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        self.buffer = self.context.buffer(corners.tobytes())
        self.vertices = self.context.vertex_array(self.program, [(self.buffer, "2f", "corner")])
        self.profile_texture = self.context.texture((PROFILE_SAMPLES, MAX_SOURCES), 1, dtype="f4")
        self.profile_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.color_texture = self.context.texture((256, 1), 3, data=table.tobytes(), alignment=1)
        self.color_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.framebuffer = self.context.simple_framebuffer((self.width, self.height), components=4)
        light, halfway, calm_diffuse, calm_specular = lighting()
        uniforms = {
            "profiles": 0,
            "colors": 1,
            "picture_height": float(self.height),
            "step": float(np.float32(wave_speed(width, height) * check_ripples_lifetime(lifetime) / (PROFILE_SAMPLES - 1))),
            "reference": float(np.float32(2 * math.pi) / np.float32(self.waves[REFERENCE_NOTE])),
            "light": light,
            "halfway": halfway,
            "calm_diffuse": calm_diffuse,
            "calm_specular": calm_specular,
            "height_gain": HEIGHT_GAIN,
            "slope_gain": SLOPE_GAIN,
            "ambient": AMBIENT,
            "diffuse": DIFFUSE,
            "specular": SPECULAR,
            "shininess": SHININESS,
        }
        for name, value in uniforms.items():
            self.program[name].value = value

    def __enter__(self) -> "RippleRenderer":
        return self

    def __exit__(self, *exception: object) -> None:
        self.context.release()

    def render(self, profiles: ArrayLike, notes: ArrayLike, time: float) -> Pictures:
        """The picture at ``time`` seconds of the sources ``notes`` with their ``profiles``.

        Arrays:
            ``profiles``: ``ArrayLike`` ``(sources, 2048)`` - what each source sends out by distance (``RadialProfiles``).
            ``notes``: ``ArrayLike`` ``(sources,)`` - the note of each source (``SourceNotes``).

        Returns:
            ``Pictures`` ``(height, width, 3)``, rows from the top.
        """
        rows: RadialProfiles = np.asarray(profiles, dtype=np.float32)
        which: SourceNotes = np.asarray(notes, dtype=np.int64)
        if rows.ndim != 2 or rows.shape[1] != PROFILE_SAMPLES or which.shape != (rows.shape[0],) or rows.shape[0] > MAX_SOURCES:
            raise ValueError(f"The profiles must be (sources, {PROFILE_SAMPLES}) with one note for each, at most {MAX_SOURCES}.")
        count = rows.shape[0]
        padded = np.zeros((MAX_SOURCES, PROFILE_SAMPLES), dtype=np.float32)
        padded[:count] = rows
        self.profile_texture.write(padded.tobytes())
        sources = np.zeros((MAX_SOURCES, 4), dtype=np.float32)
        sources[:count, 0:2] = self.places[which]
        sources[:count, 2] = self.waves[which]
        self.program["sources"].write(sources.tobytes())
        self.program["count"].value = count
        self.program["drift"].value = drift_phase(time)
        self.framebuffer.use()
        self.profile_texture.use(0)
        self.color_texture.use(1)
        self.vertices.render(moderngl.TRIANGLE_STRIP)
        data = self.framebuffer.read(components=3, alignment=1)
        picture: Pictures = np.frombuffer(data, dtype=np.uint8).reshape(self.height, self.width, 3)[::-1].copy()
        return picture
