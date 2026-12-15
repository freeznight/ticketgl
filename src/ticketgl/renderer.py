"""An offscreen OpenGL 3.3 compositing pass with one draw call per layer."""

import math
import os
import sys
from contextlib import ExitStack
from pathlib import Path

import moderngl as gl
from PIL import Image

from .project import Project


VERTEX = """#version 330
uniform vec2 canvas;
uniform vec2 center;
uniform vec2 extent;
uniform float angle;
out vec2 uv;
void main() {
    uv = vec2(float(gl_VertexID % 2), float(gl_VertexID / 2));
    vec2 local = extent * (uv - .5);
    mat2 rotation = mat2(cos(angle), sin(angle), -sin(angle), cos(angle));
    gl_Position = vec4((center + rotation * local) / canvas * vec2(2., -2.)
                       + vec2(-1., 1.), 0., 1.);
}
"""
FRAGMENT = """#version 330
uniform sampler2D tex;
uniform float alpha;
in vec2 uv;
out vec4 color;
void main() {
    color = texture(tex, uv) * alpha;
}
"""


def make_context(backend=None):
    if backend is None:
        backend = os.environ.get("TICKETGL_BACKEND")
    if (
        not backend
        and sys.platform.startswith("linux")
        and not os.environ.get("DISPLAY")
    ):
        backend = "egl"
    options = {"backend": backend} if backend else {}
    try:
        return gl.create_standalone_context(require=330, **options)
    except Exception as exc:
        raise RuntimeError(
            f"OpenGL 3.3 context creation failed ({backend or 'default'}): {exc}"
        ) from exc


class Renderer:
    """Use as a context manager on one thread. Frame indices are zero-based."""

    def __init__(self, project: Project, *, backend=None):
        self.project = project
        self._stack = ExitStack()
        try:
            self.ctx = self._keep(make_context(backend))
            self.device = self.ctx.info["GL_RENDERER"]
            size = project.width, project.height
            self.fb = self._keep(self.ctx.simple_framebuffer(size, components=4))
            p = self._keep(
                self.ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
            )
            self.quad = self._keep(self.ctx.vertex_array(p, []))
            p["canvas"].value = size
            p["tex"].value = 0
            self.center, self.extent = p["center"], p["extent"]
            self.angle, self.alpha = p["angle"], p["alpha"]
            self.ctx.enable(gl.BLEND)
            self.ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.textures = {
                name: self._upload(path) for name, path in project.assets.items()
            }
        except BaseException:
            self.close()
            raise

    def _keep(self, obj):
        self._stack.callback(obj.release)
        return obj

    def _upload(self, path: Path):
        with Image.open(path, formats=["PNG", "JPEG"]) as source:
            # Multiply RGB by alpha before interpolation and mipmap generation.
            pixels = source.convert("RGBA").convert("RGBa")
        texture = self._keep(self.ctx.texture(pixels.size, 4, pixels.tobytes()))
        texture.repeat_x = texture.repeat_y = False
        texture.build_mipmaps()
        return texture

    def read_rgb(self, index: int) -> bytes:
        """Bottom-up RGB24 bytes for FFmpeg. image() returns an upright PIL image."""
        if self._stack is None:
            raise RuntimeError("Renderer is closed")
        if not 0 <= index < len(self.project.frames):
            raise IndexError(f"Frame {index} out of range")
        self.fb.use()
        self.fb.clear(*self.project.background, 1.0)
        for name, x, y, sx, sy, rotation, opacity in self.project.frames[index]:
            if opacity == 0 or sx == 0 or sy == 0:
                continue
            texture = self.textures[name]
            texture.use(0)
            self.center.value = (x, y)
            self.extent.value = (texture.width * sx, texture.height * sy)
            self.angle.value = math.radians(rotation)
            self.alpha.value = opacity
            self.quad.render(gl.TRIANGLE_STRIP, vertices=4)
        return self.fb.read(components=3, alignment=1)

    def image(self, index: int) -> Image.Image:
        return Image.frombytes(
            "RGB", self.fb.size, self.read_rgb(index), "raw", "RGB", 0, -1
        )

    def close(self):
        if self._stack is not None:
            self._stack.close()
            self._stack = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
