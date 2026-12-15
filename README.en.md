# TicketGL

[中文](README.md) · [Releases](https://github.com/freeznight/ticketgl/releases/latest) · [Scene format](docs/format.md) · [MIT](LICENSE)

TicketGL turns an ordered list of image layers per frame into an MP4 or a still. Jump directly to a frame, change a shot, or export just the interval you need. All rendering happens locally.

![A duplicated ticket batch is marked during the animation](docs/tickets.gif)

## Quick start

Use Python 3.10+, an OpenGL 3.3 driver and a system FFmpeg build with libx264 on PATH. The repository includes two complete example timelines with pre-rendered text, so you don't need the original fonts. The wheel contains the library and CLI only.

```sh
git clone https://github.com/freeznight/ticketgl.git
cd ticketgl
python -m pip install .
python -m ticketgl doctor
python -m ticketgl check examples/tickets/main.json
python -m ticketgl render examples/tickets/main.json renders/tickets.mp4
python -m ticketgl render examples/tickets/portrait.json renders/portrait.mp4
python -m ticketgl still examples/tickets/main.json renders/stamp.png --frame 285
python -m ticketgl render examples/tickets/main.json renders/patch.mp4 --start 351 --end 471
```

Frames are zero-based. The end is exclusive, so the last command produces 120 frames. Use `--overwrite` to replace an existing output or `--audio music.wav` for one local soundtrack. The soundtrack starts at timeline zero, even when rendering a range.

Run `python examples/hello.py` to author a four-second loop, then render `renders/hello/hello.json`. Edit [the tickets timeline](examples/tickets/make_timeline.py) to see how a more involved shot tracks a ticket through a scene change. Its sales data is fictional.

## Implementation and performance

The renderer uploads PNG and JPEG assets as premultiplied textures, composites them in an offscreen framebuffer and streams RGB24 frames to FFmpeg. The bundled example uses 540 frames at 1920×1080 and 30 fps. Two early Windows runs with an RTX 4060 took 4.435 and 4.107 seconds from process launch to exit. The second cut had minor timing changes. Those runs used CPU libx264, veryfast, CRF 16 and four encoding threads. Asset authoring and audio production were separate. Run `python benchmark.py` for a local measurement.

The v0.1.0 wheel on that machine ran the same landscape example in 5.118, 5.251 and 5.121 seconds in three fresh processes. The median was 5.121 seconds (105.4 fps), including process startup. Software versions were Python 3.12, ModernGL 5.13.0, Pillow 13.0.0 and FFmpeg 7.1.

The scene and all textures must fit in memory. Output is opaque. Text layout, interpolation and complex effects are handled by the scene author. Only use trusted projects. Windows with NVIDIA has been tested. Linux without DISPLAY defaults to EGL and requires a suitable driver. Other platforms are unverified.

Run `python -m unittest discover -s tests -v` with the package installed. The integration tests need a working OpenGL context and the MP4 test needs FFmpeg and ffprobe.

TicketGL code and original sample art are licensed under [MIT](LICENSE). External libraries, fonts and FFmpeg are not bundled.
