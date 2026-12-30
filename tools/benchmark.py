# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""FM4 Benchmark Suite capture analysis. See guide/benchmark.md."""
import argparse
import csv
import json
import math
import re
from datetime import time
from pathlib import Path
from statistics import median

VERSION = "0.2"
# name: (display name, direction of improvement, warning %, regression %)
RULES = {
    "avg_fps": ("Average FPS", 1, 3, 5),
    "low_1_fps": ("1% low FPS", 1, 5, 10),
    "p99_ms": ("P99 frame time (ms)", -1, 5, 10),
}
LABELS = {k: v[0] for k, v in RULES.items()}
LABELS.update(median_ms="Median (ms)", max_ms="Worst frame (ms)", low_01_fps="0.1% low FPS")


def metrics(values):
    frames = sorted(values)
    n = len(frames)
    if n < 100 or any(not math.isfinite(x) or x <= 0 for x in frames):
        raise ValueError("need at least 100 positive finite frame intervals")

    def rate(sample):
        return 1000 * len(sample) / math.fsum(sample)

    result = dict(avg_fps=rate(frames), low_1_fps=rate(frames[-(n // 100):]),
                  p99_ms=frames[math.ceil(n * .99) - 1], median_ms=median(frames),
                  max_ms=frames[-1])
    if n >= 1000:
        result["low_01_fps"] = rate(frames[-(n // 1000):])
    if not all(math.isfinite(x) and x > 0 for x in result.values()):
        raise ValueError("invalid frame rate")
    return {"frames": n, "duration_s": math.fsum(frames) / 1000, "metrics": result}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        # PresentMon 2.6.1 --v1_metrics emits msBetweenPresents (lowercase m).
        if rows.fieldnames:
            rows.fieldnames = ["MsBetweenPresents" if name == "msBetweenPresents" else name
                               for name in rows.fieldnames]
        column = next((c for c in ("MsBetweenPresents", "FrameTime", "frame_ms")
                       if c in (rows.fieldnames or [])), None)
        if not column:
            raise ValueError("expected MsBetweenPresents, FrameTime or frame_ms in milliseconds")
        frames, sources = [], set()
        for i, row in enumerate(rows, 1):
            sources.add(tuple(row.get(k) for k in ("Application", "ProcessID", "SwapChainAddress")))
            if len(sources) > 1:
                raise ValueError("filter CSV to one application, process and swap chain")
            value = (row[column] or "").strip()
            if i == 1 and (value in ("", "NA", "N/A") or float(value) == 0):
                continue
            frames.append(float(value))
    return column, metrics(frames)


def read_trace(path):
    suffix = "-runtime.log"
    if not path.name.endswith(suffix):
        raise ValueError("expected a CSV or <tag>-runtime.log")
    threads = path.with_name(path.name[:-len(suffix)] + "-threads.txt")
    window = re.search(r"window (\S+) to (\S+)", threads.read_text(encoding="utf-8-sig"))
    if not window:
        raise ValueError("missing race-perf measurement window")
    start, end = map(time.fromisoformat, window.groups())
    if start == end:
        raise ValueError("empty measurement window")
    swaps = []
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            prefix, marker, payload = line.partition("CRITICAL_PATH ")
            if not marker or "consumed_swap" not in payload:
                continue
            stamp = re.match(r"^\[\d+-\d+-\d+ (\S+?)\]", prefix)
            if not stamp:
                raise ValueError("missing runtime timestamp")
            t = time.fromisoformat(stamp[1])
            if not (start <= t <= end if start < end else t >= start or t <= end):
                continue
            event = json.loads(payload)
            if event.get("event") == "consumed_swap":
                swaps.append(int(event["time_ns"]))
    if not swaps:
        raise ValueError("no consumed_swap events in window; capture with --perf_critical_path_trace=true")
    result = metrics((b - a) / 1e6 for a, b in zip(swaps, swaps[1:]))
    def seconds(t):
        return 3600 * t.hour + 60 * t.minute + t.second + t.microsecond / 1e6

    expected = (seconds(end) - seconds(start)) % 86400
    if abs(result["duration_s"] - expected) > expected * .1:
        raise ValueError("trace duration differs from window by over 10%; check for log rotation")
    return "consumed_swap", result


def analyze(paths, profile, build):
    captures = [read_csv(p) if p.suffix.lower() == ".csv" else read_trace(p) for p in paths]
    if len({p.resolve() for p in paths}) != len(paths):
        raise ValueError("repeated capture path")
    if len({source for source, _ in captures}) != 1:
        raise ValueError("mixed timing sources")
    return {"version": VERSION, "profile": profile, "build": build,
            "source": captures[0][0], "runs": [r for _, r in captures]}


def summary(data):
    if data["version"] not in ("0.1", VERSION) or data["source"] not in (
            "consumed_swap", "MsBetweenPresents", "FrameTime", "frame_ms"):
        raise ValueError("unsupported report version or source")
    for key in ("profile", "build"):
        if not re.fullmatch(r"[a-zA-Z0-9_.+-]{1,100}", data[key]):
            raise ValueError(f"use letters, digits, dots, underscores, plus or minus for {key}")
    runs = data["runs"]
    if not runs:
        raise ValueError("empty report")
    for run in runs:
        if run["frames"] < 100 or not 0 < run["duration_s"] < math.inf:
            raise ValueError("invalid run")
        for key in LABELS:
            if key == "low_01_fps" and run["frames"] < 1000:
                continue
            if not 0 < run["metrics"][key] < math.inf:
                raise ValueError("invalid metric")
    return {k: median(r["metrics"][k] for r in runs) for k in LABELS
            if k != "low_01_fps" or all(r["frames"] >= 1000 for r in runs)}


def compare(a, b):
    left, right = summary(a), summary(b)
    if (a["profile"], a["source"]) != (b["profile"], b["source"]):
        raise ValueError("different profiles or timing sources; cannot compare")
    rows = {}
    for key, (_, direction, warn, fail) in RULES.items():
        delta = (right[key] / left[key] - 1) * 100
        loss = round(-direction * delta, 8)
        spread = 0
        for data, center in ((a, left[key]), (b, right[key])):
            samples = [run["metrics"][key] for run in data["runs"]]
            spread = max(spread, 100 * (max(samples) - min(samples)) / center)
        if min(len(a["runs"]), len(b["runs"])) < 3 or spread >= warn:
            status = "inconclusive"
        elif loss >= fail:
            status = "potential regression"
        elif loss >= warn:
            status = "warning"
        else:
            status = "within tolerance" if loss > -warn else "improved"
        rows[key] = dict(baseline=left[key], candidate=right[key], change_pct=delta,
                         max_spread_pct=spread, status=status)
    verdict = next((v for v in ("potential regression", "warning", "inconclusive")
                    if any(r["status"] == v for r in rows.values())), "pass")
    return dict(version=VERSION, profile=a["profile"], source=a["source"],
                baseline=a["build"], candidate=b["build"], verdict=verdict, comparisons=rows)


def markdown(data):
    lines = ["# FM4 Benchmark Suite " + VERSION, "",
             f'Profile `{data["profile"]}` / Timing `{data["source"]}`', ""]
    if "runs" in data:
        stats = summary(data)
        lines += [f'Build `{data["build"]}` / {len(data["runs"])} run(s)', "",
                  "| Metric | Median across runs |", "|---|---:|"]
        lines += [f"| {LABELS[k]} | {v:.2f} |" for k, v in stats.items()]
        lines += ["", "| Run | Intervals | Seconds | Average FPS | 1% low | P99 ms |", "|---:|---:|---:|---:|---:|---:|"]
        for i, r in enumerate(data["runs"], 1):
            m = r["metrics"]
            lines.append(f'| {i} | {r["frames"]} | {r["duration_s"]:.2f} | {m["avg_fps"]:.2f} | '
                         f'{m["low_1_fps"]:.2f} | {m["p99_ms"]:.2f} |')
    else:
        lines += [f'`{data["baseline"]}` vs `{data["candidate"]}` / **{data["verdict"]}**', "",
                  "| Metric | Baseline | Candidate | Change | Max spread | Result |",
                  "|---|---:|---:|---:|---:|---|"]
        for k, r in data["comparisons"].items():
            lines.append(f'| {LABELS[k]} | {r["baseline"]:.2f} | {r["candidate"]:.2f} | '
                         f'{r["change_pct"]:+.2f}% | {r["max_spread_pct"]:.2f}% | {r["status"]} |')
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("analyze", help="summarize one or more captures")
    run.add_argument("captures", nargs="+", type=Path)
    run.add_argument("--profile", required=True, help="machine + scenario + settings identifier")
    run.add_argument("--build", required=True)
    diff = commands.add_parser("compare", help="compare two analysis JSON files")
    diff.add_argument("baseline", type=Path)
    diff.add_argument("candidate", type=Path)
    for cmd in (run, diff):
        cmd.add_argument("--out", required=True, type=Path, help="output prefix for .json and .md")
    args = parser.parse_args()
    try:
        if args.command == "analyze":
            data = analyze(args.captures, args.profile, args.build)
        else:
            data = compare(*(json.loads(p.read_text(encoding="utf-8-sig"))
                             for p in (args.baseline, args.candidate)))
        report = markdown(data)
        encoded = json.dumps(data, indent=2, allow_nan=False) + "\n"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        outputs = [Path(str(args.out) + ext) for ext in (".json", ".md")]
        if any(p.exists() for p in outputs):
            raise ValueError("output exists; choose a fresh --out prefix")
        for path, content in zip(outputs, (encoded, report)):
            with path.open("x", encoding="utf-8") as stream:
                stream.write(content)
        print(report)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
