"""Time independent CLI processes with the bundled 18-second scene."""

import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=int, default=3)
    opts = p.parse_args()
    if opts.runs < 1:
        p.error("at least one run is required")
    scene = Path(__file__).resolve().parent / "examples" / "tickets" / "main.json"
    elapsed = []
    with tempfile.TemporaryDirectory() as directory:
        for idx in range(opts.runs):
            output = Path(directory) / "bench.mp4"
            cmd = [
                sys.executable,
                "-m",
                "ticketgl",
                "render",
                str(scene),
                str(output),
                "--overwrite",
            ]
            start = time.perf_counter()
            subprocess.run(cmd, check=True)
            elapsed.append(time.perf_counter() - start)
            print(f"Process {idx+1}: {elapsed[-1]:.3f} s", flush=True)
    median = statistics.median(elapsed)
    print(f"Median: {median:.3f} s / 540 frames ({540/median:.1f} fps)")


if __name__ == "__main__":
    main()
