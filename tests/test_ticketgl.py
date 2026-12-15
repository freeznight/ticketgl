import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from ticketgl import Project, Renderer, render
from ticketgl.export import output_file
from ticketgl.cli import main


class Demo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        art = self.root / "art"
        art.mkdir()
        self.asset = art / "tile.png"
        Image.new("RGBA", (12, 12), (255, 0, 0, 255)).save(self.asset)
        self.data = {
            "w": 64,
            "h": 48,
            "fps": 12,
            "assets": {"tile.png": [12, 12]},
            "background": [0, 0, 0],
            "frames": [[["tile.png", x, 9, 1, 1, 0, 1]] for x in range(8, 56, 4)],
        }
        self.path = self.root / "演示 01.json"

    def project(self):
        self.path.write_text(json.dumps(self.data), encoding="utf8")
        return Project.load(self.path)

    def test_validate_without_gpu(self):
        p = self.project()
        self.assertEqual(p.duration, 1)
        self.assertEqual(len(p.frames), 12)
        self.assertEqual(main(["check", str(self.path)]), 0)

    def test_bad_asset(self):
        for bad in [
            "../tile.png",
            "/tile.png",
            "D:/tile.png",
            "file:tile.png",
            "x\\tile.png",
            "data.svg",
        ]:
            self.data["assets"] = {bad: [1, 1]}
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Invalid"):
                self.project()

    def test_missing_asset(self):
        self.data["assets"] = {"missing.png": [12, 12]}
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.project()

    def test_dimension_mismatch(self):
        self.data["assets"]["tile.png"][0] = 11
        with self.assertRaisesRegex(ValueError, "expected"):
            self.project()

    def test_invalid_values(self):
        for k, v in [
            ("fps", 0),
            ("fps", False),
            ("w", 0),
            ("h", -2),
            ("frames", []),
            ("background", [1, 2, 3]),
        ]:
            with (
                self.subTest(k=k, v=v),
                patch.dict(self.data, {k: v}),
                self.assertRaises(ValueError),
            ):
                self.project()

    def test_layer_errors(self):
        for col, val in [(0, "absent.jpg"), (1, float("nan")), (2, False), (6, 1.5)]:
            old = self.data["frames"][0][0][col]
            self.data["frames"][0][0][col] = val
            with (
                self.subTest(col=col),
                self.assertRaisesRegex(ValueError, "Frame 0, layer 0"),
            ):
                self.project()
            self.data["frames"][0][0][col] = old

    def test_no_clobber(self):
        p = self.project()
        f = self.root / "output.mp4"
        f.write_bytes(b"first")
        with self.assertRaises(FileExistsError):
            render(p, f)
        with self.assertRaises(RuntimeError):
            with output_file(f, p, True, ".mp4") as stage:
                stage.write_bytes(b"aborted")
                raise RuntimeError("error")
        self.assertEqual(f.read_bytes(), b"first")
        with self.assertRaisesRegex(ValueError, "source asset"):
            with output_file(self.asset, p, True, ".png"):
                self.fail()

    def test_bad_range(self):
        for s, e in [(-1, 3), (1, 1), (3, 2), (3, 13)]:
            with self.subTest(start=s, end=e), self.assertRaises(ValueError):
                render(self.project(), self.root / "invalid.mp4", start=s, end=e)

    def test_odd_size(self):
        self.data["h"] = 47
        with self.assertRaisesRegex(ValueError, "even"):
            render(self.project(), self.root / "invalid.mp4")

    def test_random_access_orientation_and_close(self):
        with Renderer(self.project()) as r:
            a = r.image(0)
            self.assertEqual(a.getpixel((8, 9)), (255, 0, 0))
            self.assertEqual(a.getpixel((8, 39)), (0, 0, 0))
            self.assertNotEqual(r.image(9).tobytes(), a.tobytes())
            self.assertEqual(r.image(0).tobytes(), a.tobytes())
            with self.assertRaises(IndexError):
                r.image(-1)
        r.close()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            r.read_rgb(0)

    def test_opacity(self):
        self.data["frames"][0][0][-1] = 0.5
        with Renderer(self.project()) as r:
            self.assertLessEqual(abs(r.image(0).getpixel((8, 9))[0] - 128), 1)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"),
        "requires FFmpeg and ffprobe",
    )
    def test_partial_render_with_audio(self):
        f = self.root / "with audio.mp4"
        audio = self.root / "tone.wav"
        with wave.open(str(audio), "wb") as fd:
            fd.setparams((1, 2, 48000, 0, "NONE", ""))
            fd.writeframes(bytes(48000 * 2))
        render(self.project(), f, start=3, end=9, audio=audio)
        streams = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(f)]
            )
        )["streams"]
        self.assertEqual([s["codec_name"] for s in streams], ["h264", "aac"])
        self.assertEqual(int(streams[0]["nb_frames"]), 6)
        self.assertAlmostEqual(float(streams[0]["duration"]), 0.5, places=3)
        rgb = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(f),
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        first = Image.frombytes("RGB", (64, 48), rgb)
        self.assertGreater(first.getpixel((20, 9))[0], 200)
        self.assertLess(first.getpixel((20, 39))[0], 10)


if __name__ == "__main__":
    unittest.main()
