"""Stream RGB frames to a local FFmpeg process. Publish the result on success."""

from contextlib import contextmanager
import os
from pathlib import Path
from shutil import which
import subprocess
import tempfile

from .project import Project
from .renderer import Renderer


@contextmanager
def output_file(dest, project, overwrite, suffix):
    dest = Path(dest).absolute()
    if dest.suffix.lower() != suffix:
        raise ValueError(f"Expected a {suffix} output")
    if dest.resolve() in project.assets.values():
        raise ValueError("Refusing to overwrite a source asset")
    if dest.exists() and not overwrite:
        raise FileExistsError(f"{dest} exists; use --overwrite to replace it")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ticketgl-", dir=dest.parent) as tmp:
        stage = Path(tmp) / ("render" + suffix)
        yield stage
        if overwrite:
            os.replace(stage, dest)
        elif os.name == "nt":
            # Windows rename fails if the destination exists. It also works
            # on volumes where hard links are unavailable.
            stage.rename(dest)
        else:
            # Don't replace another writer's completed result.
            os.link(stage, dest)


def render(
    project: Project,
    output,
    *,
    start=0,
    end=None,
    audio=None,
    crf=16,
    preset="veryfast",
    threads=4,
    overwrite=False,
    backend=None,
):
    """Encode [start, end) to H.264. Audio is positioned on the full timeline."""
    if end is None:
        end = len(project.frames)
    if not 0 <= start < end <= len(project.frames):
        raise ValueError(f"Expected 0 <= start < end <= {len(project.frames)}")
    if project.width % 2 or project.height % 2:
        raise ValueError("MP4 output requires even width and height")
    if not 0 <= crf <= 51 or threads < 0:
        raise ValueError("Use CRF 0..51 and a non-negative thread count")
    exe = which("ffmpeg")
    if not exe:
        raise RuntimeError("Install FFmpeg with libx264 and put ffmpeg on PATH")
    args = [
        exe,
        "-v",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{project.width}x{project.height}",
        "-r",
        str(project.fps),
        "-i",
        "pipe:0",
    ]
    if audio is not None:
        track = Path(audio).resolve(strict=True)
        if not track.is_file() or track == Path(output).resolve():
            raise ValueError("Audio must be a separate local file")
        args += [
            "-ss",
            f"{start/project.fps:.9f}",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(track),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            "apad",
            "-t",
            f"{(end-start)/project.fps:.9f}",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    args += [
        "-map_metadata",
        "-1",
        "-vf",
        "vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        str(threads),
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-g",
        str(2 * project.fps),
        "-bf",
        "2",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-movflags",
        "+faststart",
    ]
    with (
        output_file(output, project, overwrite, ".mp4") as dst,
        Renderer(project, backend=backend) as engine,
    ):
        proc = subprocess.Popen([*args, str(dst)], stdin=subprocess.PIPE)
        try:
            with proc.stdin as stream:
                for i in range(start, end):
                    stream.write(engine.read_rgb(i))
            status = proc.wait()
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            raise
        if status:
            raise RuntimeError(f"FFmpeg exited with status {status}")
        return engine.device
