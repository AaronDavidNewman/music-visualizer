"""The graphics card drawing of the Membrane picture (feature 053), with moderngl, as ``ripple_gpu`` draws Ripples.

The music is worked out in ``membrane`` (the two radial profiles of each source of a frame); this module only adds up, at every pixel,
the waves of each source's nine images (itself and its mirror images across the edges and corners of the picture, the edges reflecting
the waves upside down) and lights the surface, with the same formula as ``membrane.wave_field()`` and ``ripples.shade()`` (the numpy
drawing, which the tests hold this one to). Every texture is read with ``texelFetch`` and an explicit mix, never the hardware's filter
(which would drift from numpy):

* the profiles: a 32-bit float texture of 2048 distances x 64 rows (row ``2i`` the sine component of source ``i``, ``2i + 1`` its
  cosine component);
* the colormap: 256 x 1, read at ``floor(255 level + 0.5)``.

Order of operations:
    1. Make the context, the program, the profile and colormap textures and the framebuffer - ``MembraneRenderer.__init__()``, from
       the ``ColorTable`` ``(256, 3)``, the ``ImageSources`` ``(12, 9, 3)`` and the ``Wavelengths`` ``(84,)``.
    2. For each frame write the images of the frame's ``SourceNotes`` ``(sources,)`` and their ``TrainProfiles``
       ``(sources, 2, 2048)``, draw and read back - ``MembraneRenderer.render()`` - ``Pictures`` ``(height, width, 3)``.
"""

import math

import moderngl
import numpy as np

from .array_types import ArrayLike, ColorTable, Pictures, SourceNotes, TrainProfiles
from .membrane import IMAGES, LETTERS, check_membrane_lifetime, image_sources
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
    SPECULAR,
    drift_phase,
    lighting,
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
uniform sampler2D profiles;      // R32F: x the distance sample, y = 2 source + component
uniform sampler2D colors;        // RGB8, 256 x 1: the colormap
uniform vec4 images[{MAX_SOURCES * IMAGES}];   // for each source its nine images: x, y (pixels, y from the top), sign, wavelength
uniform int count;
uniform float picture_height;
uniform float step;
uniform float drift;
uniform float reference;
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
const int IMAGES = {IMAGES};
const float TWO_PI = {2 * math.pi!r};

vec2 read(int i, float d) {{
    float position = d / step;
    float low = floor(position);
    float w = position - low;
    int index = int(low);
    if (index >= SAMPLES - 1) return vec2(0.0);
    index = max(index, 0);
    float a = texelFetch(profiles, ivec2(index, 2 * i), 0).r * (1.0 - w) + texelFetch(profiles, ivec2(index + 1, 2 * i), 0).r * w;
    float b = texelFetch(profiles, ivec2(index, 2 * i + 1), 0).r * (1.0 - w) + texelFetch(profiles, ivec2(index + 1, 2 * i + 1), 0).r * w;
    return vec2(a, b);
}}

void main() {{
    vec2 p = vec2(gl_FragCoord.x, picture_height - gl_FragCoord.y);
    float h = 0.0;
    vec2 slope = vec2(0.0);
    for (int i = 0; i < count; i++) {{
        for (int k = 0; k < IMAGES; k++) {{
            vec4 image = images[i * IMAGES + k];
            vec2 delta = p - image.xy;
            float d = sqrt(delta.x * delta.x + delta.y * delta.y);
            vec2 ab = read(i, d);
            float c = TWO_PI * (d / image.w - drift);
            h += image.z * (ab.x * sin(c) + ab.y * cos(c));
            float change = image.z * (ab.x * cos(c) - ab.y * sin(c)) * reference / max(d, {EPSILON!r});
            slope += change * delta;
        }}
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


class MembraneRenderer:
    """One headless OpenGL context that draws Membrane pictures of one size and colormap; use it in a ``with`` block (the context is
    released at its end).

    Attributes:
        ``width``, ``height``: the picture size in pixels.
        ``images``: ``ImageSources`` ``(12, 9, 3)`` - each letter's source and its mirror images (``membrane.image_sources``).
        ``waves``: ``Wavelengths`` ``(84,)`` - the wavelength of each note (``ripples.wavelengths``).
    """

    def __init__(self, width: int, height: int, colors: ArrayLike, lifetime: float) -> None:
        """Make the context, the program, the textures and the framebuffer for pictures of ``width`` x ``height`` whose trains live
        ``lifetime`` seconds.

        Arrays:
            ``colors``: ``ArrayLike`` ``(256, 3)`` - the colormap (``ColorTable``).
        """
        table: ColorTable = np.ascontiguousarray(np.asarray(colors, dtype=np.uint8))
        if table.shape != (256, 3):
            raise ValueError("The colors must be a (256, 3) table.")
        self.images = image_sources(width, height)
        self.waves = wavelengths(height)
        self.width, self.height = int(width), int(height)
        self.context = moderngl.create_standalone_context(require=330)
        self.program = self.context.program(vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        self.buffer = self.context.buffer(corners.tobytes())
        self.vertices = self.context.vertex_array(self.program, [(self.buffer, "2f", "corner")])
        self.profile_texture = self.context.texture((PROFILE_SAMPLES, 2 * MAX_SOURCES), 1, dtype="f4")
        self.profile_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.color_texture = self.context.texture((256, 1), 3, data=table.tobytes(), alignment=1)
        self.color_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.framebuffer = self.context.simple_framebuffer((self.width, self.height), components=4)
        light, halfway, calm_diffuse, calm_specular = lighting()
        uniforms = {
            "profiles": 0,
            "colors": 1,
            "picture_height": float(self.height),
            "step": float(np.float32(wave_speed(width, height) * check_membrane_lifetime(lifetime) / (PROFILE_SAMPLES - 1))),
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

    def __enter__(self) -> "MembraneRenderer":
        return self

    def __exit__(self, *exception: object) -> None:
        self.context.release()

    def render(self, profiles: ArrayLike, notes: ArrayLike, time: float) -> Pictures:
        """The picture at ``time`` seconds of the sources ``notes`` with their ``profiles``.

        Arrays:
            ``profiles``: ``ArrayLike`` ``(sources, 2, 2048)`` - what each source sends out by distance (``TrainProfiles``).
            ``notes``: ``ArrayLike`` ``(sources,)`` - the note of each source (``SourceNotes``).

        Returns:
            ``Pictures`` ``(height, width, 3)``, rows from the top.
        """
        rows: TrainProfiles = np.asarray(profiles, dtype=np.float32)
        which: SourceNotes = np.asarray(notes, dtype=np.int64)
        if rows.ndim != 3 or rows.shape[1:] != (2, PROFILE_SAMPLES) or which.shape != (rows.shape[0],) or rows.shape[0] > MAX_SOURCES:
            raise ValueError(f"The profiles must be (sources, 2, {PROFILE_SAMPLES}) with one note for each, at most {MAX_SOURCES}.")
        count = rows.shape[0]
        padded = np.zeros((2 * MAX_SOURCES, PROFILE_SAMPLES), dtype=np.float32)
        padded[: 2 * count] = rows.reshape(2 * count, PROFILE_SAMPLES)
        self.profile_texture.write(padded.tobytes())
        images = np.zeros((MAX_SOURCES, IMAGES, 4), dtype=np.float32)
        images[:count, :, 0:3] = self.images[which % LETTERS]
        images[:count, :, 3] = self.waves[which][:, None]
        self.program["images"].write(images.tobytes())
        self.program["count"].value = count
        self.program["drift"].value = drift_phase(time)
        self.framebuffer.use()
        self.profile_texture.use(0)
        self.color_texture.use(1)
        self.vertices.render(moderngl.TRIANGLE_STRIP)
        data = self.framebuffer.read(components=3, alignment=1)
        picture: Pictures = np.frombuffer(data, dtype=np.uint8).reshape(self.height, self.width, 3)[::-1].copy()
        return picture
