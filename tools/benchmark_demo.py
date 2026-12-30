# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Create synthetic captures and run the public CLI end to end."""
from pathlib import Path
import subprocess
import sys
import tempfile

Path(".local").mkdir(exist_ok=True)
root = Path(tempfile.mkdtemp(prefix="demo-", dir=".local"))
cli = Path(__file__).with_name("benchmark.py")


def run(*args):
    subprocess.run([sys.executable, str(cli), *args], check=True)


for build in ("baseline", "candidate"):
    files = []
    for i, ms in enumerate((9.99, 10, 10.01)):
        path = root / f"{build}-{i}.csv"
        frames = [ms] * 1200
        if build == "candidate":
            frames[::100] = [ms * 2] * 12
        path.write_text("frame_ms\n" + "".join(f"{x}\n" for x in frames), encoding="utf-8")
        files.append(path)
    run("analyze", *files, "--profile", "synthetic-stutter", "--build", build, "--out", root / build)
run("compare", root / "baseline.json", root / "candidate.json", "--out", root / "comparison")
print("Synthetic results in", root.resolve())
