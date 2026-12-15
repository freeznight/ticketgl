"""Generate a looping four-second project with Pillow and the standard library."""

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw


def make_timeline(folder):
    art = folder / "art"
    art.mkdir(parents=True, exist_ok=True)
    shapes = {}
    for name, color in [("coral", "#ff603c"), ("lime", "#d0fc48"), ("blue", "#546af8")]:
        img = Image.new("RGBA", (256, 256))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((10, 10, 245, 245), radius=42, fill=color)
        draw.ellipse((43, 43, 100, 100), fill="#131924")
        draw.line((45, 187, 209, 187), fill="#131924", width=13)
        img.save(art / f"{name}.png")
        shapes[name + ".png"] = img.size

    frames = []
    for frame in range(120):
        t = math.tau * frame / 120
        stack = []
        for i, asset in enumerate(shapes):
            phase = t + math.tau * i / 3
            depth = math.sin(phase)
            scale = 1 + 0.24 * depth
            stack.append(
                (
                    depth,
                    [
                        asset,
                        640 + 371 * math.cos(phase),
                        360 + 136 * depth,
                        scale,
                        scale,
                        18 * math.cos(phase),
                        0.87 + 0.13 * depth,
                    ],
                )
            )
        frames.append([layer for _, layer in sorted(stack)])
    timeline = {"w": 1280, "h": 720, "fps": 30, "assets": shapes, "frames": frames}
    path = folder / "hello.json"
    path.write_text(json.dumps(timeline, indent=2), encoding="utf8")
    return path


if __name__ == "__main__":
    print(make_timeline(Path("renders") / "hello"))
