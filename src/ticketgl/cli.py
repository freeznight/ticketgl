"""Command-line entry point."""

import argparse
from pathlib import Path
import shutil
import sys
import time

import moderngl
from . import Project, Renderer, render, __version__
from .export import output_file
from .renderer import make_context


def parser():
    p = argparse.ArgumentParser(
        prog="ticketgl", description="GPU compositing for 2D frame lists"
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    cmds = p.add_subparsers(dest="cmd", required=True)
    for command, helptext in [
        ("doctor", "Check OpenGL and locate FFmpeg"),
        ("check", "Validate the timeline and image headers"),
        ("still", "Save one PNG"),
        ("render", "Write a full or partial MP4"),
    ]:
        q = cmds.add_parser(command, help=helptext)
        if command != "doctor":
            q.add_argument("project", type=Path)
        if command != "check":
            q.add_argument(
                "--backend", help="Override the OpenGL context backend (e.g. egl)"
            )
        if command in {"still", "render"}:
            q.add_argument("output", type=Path)
            q.add_argument("--overwrite", action="store_true")
        if command == "still":
            q.add_argument("--frame", type=int, default=0)
        if command == "render":
            q.add_argument(
                "--start", type=int, default=0, help="First frame, zero-based"
            )
            q.add_argument("--end", type=int, help="Exclusive end frame")
            q.add_argument(
                "--audio", type=Path, help="Local audio for the full timeline"
            )
            q.add_argument("--crf", type=int, default=16)
            q.add_argument("--threads", type=int, default=4)
            q.add_argument(
                "--preset",
                choices=[
                    "ultrafast",
                    "superfast",
                    "veryfast",
                    "faster",
                    "fast",
                    "medium",
                    "slow",
                    "slower",
                    "veryslow",
                ],
                default="veryfast",
            )
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    t0 = time.perf_counter()
    try:
        if a.cmd == "doctor":
            exe = shutil.which("ffmpeg")
            print("FFmpeg:", exe or "not found")
            ctx = make_context(a.backend)
            try:
                print("OpenGL:", ctx.info["GL_VERSION"])
                print("Device:", ctx.info["GL_RENDERER"])
            finally:
                ctx.release()
            return 0 if exe else 1
        p = Project.load(a.project)
        count = len(p.frames)
        print(
            f"{p.width}x{p.height} | {count} frames | {p.fps} fps | {p.duration:.3f}s | {len(p.assets)} assets"
        )
        if a.cmd == "check":
            return 0
        if a.cmd == "still":
            with (
                output_file(a.output, p, a.overwrite, ".png") as stage,
                Renderer(p, backend=a.backend) as renderer,
            ):
                renderer.image(a.frame).save(stage)
            n = 1
        else:
            device = render(
                p,
                a.output,
                start=a.start,
                end=a.end,
                audio=a.audio,
                crf=a.crf,
                preset=a.preset,
                threads=a.threads,
                overwrite=a.overwrite,
                backend=a.backend,
            )
            print("Device:", device)
            n = (a.end if a.end is not None else count) - a.start
        elapsed = time.perf_counter() - t0
        print(f"{a.output} | {n} frames in {elapsed:.3f}s ({n/elapsed:.1f} fps)")
        return 0
    except (OSError, RuntimeError, ValueError, IndexError, moderngl.Error) as err:
        print(f"ticketgl: {err}", file=sys.stderr)
        return 1
