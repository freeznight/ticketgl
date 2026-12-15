"""Read and validate the frame list without creating a graphics context."""

import json
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import NamedTuple

from PIL import Image


class Layer(NamedTuple):
    name: str
    x: float
    y: float
    sx: float
    sy: float
    degrees: float
    opacity: float


def _size(pair, where):
    if not (
        isinstance(pair, list)
        and len(pair) == 2
        and all(type(n) is int and 0 < n <= 16384 for n in pair)
    ):
        raise ValueError(f"{where}: expected two positive integer dimensions <= 16384")
    return tuple(pair)


def _layer(row, assets, label):
    if not isinstance(row, list) or len(row) != 7:
        raise ValueError(f"{label}: expected [asset, x, y, sx, sy, degrees, opacity]")
    name, *values = row
    if not isinstance(name, str) or name not in assets:
        raise ValueError(f"{label}: unknown asset {name!r}")
    if any(type(v) not in (int, float) or not -1e12 <= v <= 1e12 for v in values):
        raise ValueError(
            f"{label}: coordinates must be finite numbers in [-1e12, 1e12]"
        )
    if not 0 <= values[-1] <= 1:
        raise ValueError(f"{label}: opacity must be between 0 and 1")
    return Layer(name, *values)


@dataclass(frozen=True)
class Project:
    width: int
    height: int
    fps: int
    assets: dict[str, Path]
    frames: tuple[tuple[Layer, ...], ...]
    background: tuple[float, float, float]

    @property
    def duration(self):
        return len(self.frames) / self.fps

    @classmethod
    def load(cls, filename):
        path = Path(filename).resolve(strict=True)
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Expected a project object")
        width, height = _size([data.get("w"), data.get("h")], "canvas")
        fps = data.get("fps")
        if type(fps) is not int or not 1 <= fps <= 240:
            raise ValueError("fps must be an integer between 1 and 240")
        bg = data.get("background", [0.03, 0.04, 0.07])
        if not (
            isinstance(bg, list)
            and len(bg) == 3
            and all(type(x) in (float, int) and 0 <= x <= 1 for x in bg)
        ):
            raise ValueError("background must contain three RGB components in [0, 1]")
        spec = data.get("assets")
        if not isinstance(spec, dict):
            raise ValueError("assets must be an object")
        root = (path.parent / "art").resolve()
        if not root.is_relative_to(path.parent):
            raise ValueError("art/ must be within the project")
        assets = {}
        for key, size in spec.items():
            dims = _size(size, key)
            if (
                not key
                or "\\" in key
                or ":" in key
                or ".." in key.split("/")
                or PureWindowsPath(key).root
                or not key.lower().endswith((".png", ".jpg", ".jpeg"))
            ):
                raise ValueError(f"Invalid PNG/JPEG path: {key!r}")
            image = (root / key).resolve()
            if not image.is_relative_to(root) or not image.is_file():
                raise ValueError(f"Missing or out-of-project asset: {key!r}")
            with Image.open(image, formats=["PNG", "JPEG"]) as src:
                if src.size != dims:
                    raise ValueError(f"{key}: expected {dims}, got {src.size}")
            assets[key] = image
        raw = data.get("frames")
        if not isinstance(raw, list) or not raw:
            raise ValueError("frames must be a non-empty array")
        frames = []
        for i, row in enumerate(raw):
            if not isinstance(row, list):
                raise ValueError(f"Frame {i}: expected a layer list")
            frames.append(
                tuple(
                    _layer(v, assets, f"Frame {i}, layer {j}")
                    for j, v in enumerate(row)
                )
            )
        return cls(width, height, fps, assets, tuple(frames), tuple(bg))
