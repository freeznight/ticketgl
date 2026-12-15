# TicketGL scene format

A project consists of one UTF-8 JSON file and an adjacent `art/` directory. Asset keys are relative PNG/JPEG paths under that directory. Use forward slashes. Multiple timelines can share the same art.

```json
{
  "w": 1280,
  "h": 720,
  "fps": 30,
  "background": [0.03, 0.04, 0.07],
  "assets": { "card.png": [240, 120] },
  "frames": [
    [["card.png", 640, 360, 1, 1, 0, 1]],
    [["card.png", 660, 350, 1, 1, 5, 0.8]]
  ]
}
```

The example expects `art/card.png` to be 240 × 120 pixels. For a runnable project use [hello.py](../examples/hello.py).

| Field | Meaning |
| --- | --- |
| `w`, `h` | Canvas size in pixels. Positive integers up to 16384, subject to driver limits. MP4 needs even dimensions. |
| `fps` | Integer from 1 to 240. |
| `background` | Optional RGB channels in [0, 1]. The default is the dark background shown above. |
| `assets` | Map of filename to actual image dimensions. No fonts, URLs or scripts. |
| `frames` | One array per frame. An empty inner array shows only the background. At least one frame is required. |

## A layer

Each layer is an array of seven values, in order.

| Index | Value | Units |
| --- | --- | --- |
| 0 | asset key | Name in `assets` |
| 1, 2 | center x, y | Canvas pixels from top left, y down |
| 3, 4 | scale x, y | Multipliers of asset size. Zero hides a layer. Negative values flip it. |
| 5 | rotation | Degrees clockwise, around the center |
| 6 | opacity | 0 to 1, multiplied by intrinsic alpha |

Layers are drawn back to front, scaling before rotation. Coordinates may be fractional or outside the canvas. Frames are complete snapshots and do not inherit earlier layers. Frame `i` starts at `i / fps` seconds.

## Color and audio

Blending uses premultiplied alpha and the stored 8-bit color values. No linear-light conversion or HDR processing is applied. MP4 uses BT.709 limited-range YUV420p. A local audio file is optional. Its timeline position follows the start frame, with silence padded for short tracks and excess audio trimmed at the end.

## Failure behavior

The CLI checks names, file presence, header dimensions and layer values before rendering. Write output on a local filesystem. TicketGL stages the file beside its destination and only publishes it on success. On POSIX, exclusive publishing without `--overwrite` needs hard links. Validate and render only assets you trust; these checks do not sandbox media decoders.
