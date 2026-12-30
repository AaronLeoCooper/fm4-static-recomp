# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
"""Validate a local Windows benchmark batch and publish portable reports."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re

import benchmark as bench


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def clock(value):
    # PowerShell emits seven fractional digits. The log is local wall time.
    return datetime.fromisoformat(value[:23])


def check_game(log, window, settings):
    start = clock(window["started"])
    end = start + timedelta(seconds=settings["seconds"])
    if clock(window["finished"]) < end - timedelta(milliseconds=300):
        raise ValueError("collector returned early")
    driving = throttle = False
    since = None
    for line in log.splitlines():
        if not ("Input context:" in line or "Scripted input: t=" in line):
            continue
        stamp = clock(line[1:24])
        if stamp > end:
            break
        if "Input context:" in line:
            driving = "Input context: driving" in line
        elif "rt=" in line:
            throttle = "rt=255" in line
            if throttle:
                since = stamp
        if stamp >= start and not (driving and throttle):
            raise ValueError("interrupted driving or throttle during measurement")
    if not driving or not throttle or not since:
        raise ValueError("no confirmed full-throttle driving window")
    elapsed = (start - since).total_seconds()
    if elapsed < settings["warmup"] - .15:
        raise ValueError("insufficient warm-up")
    gpu = re.search(r"Vulkan device '([^']+)'", log)
    if not gpu or "Created 1280x720 swapchain" not in log or "pushed: race MSAA" not in log:
        raise ValueError("missing GPU, window or race confirmation")
    if settings["preset"] == "dlss" and "DLSS: feature for" not in log:
        raise ValueError("DLSS not active")
    return gpu[1], round(elapsed, 3)


def capture(folder, settings):
    window = load(folder / "window.json")
    logs = folder / "state/logs"
    log = "\n".join(p.read_text(encoding="utf-8", errors="replace")
                    for p in sorted(logs.glob("runtime*.log"), key=lambda p: p.stat().st_mtime_ns))
    gpu, warmup = check_game(log, window, settings)
    path = folder / "capture.csv"
    column, result = bench.read_csv(path)
    if column != "MsBetweenPresents" or abs(result["duration_s"] - settings["seconds"]) > .35:
        raise ValueError("missing or incomplete PresentMon sample")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))[-result["frames"]:]
    intervals = []
    drops = []
    for i, row in enumerate(rows):
        if int(row["ProcessID"]) != window["pid"] or row["Application"].lower() != "fm4_static_recomp.exe":
            raise ValueError("wrong game process")
        intervals.append(float(row.get("msBetweenPresents", row.get("MsBetweenPresents"))))
        if row["Dropped"] == "1":
            drops.append(i)
    result.update(warmup_s=warmup, dropped=len(drops),
                  over_33ms=sum(ms > 1000/30 for ms in intervals))
    return gpu, result, dict(ms=intervals, drops=drops)


def assemble(folder):
    meta = load(folder / "metadata.json")
    settings = meta["settings"]
    hw = meta["hardware"]
    samples = [capture(folder / f"run-{i+1}", settings) for i in range(meta["count"])]
    if not samples or len({s[0] for s in samples}) != 1:
        raise ValueError("missing runs or inconsistent graphics devices")
    hw["gpu"] = samples[0][0]
    hw["driver"] = next((a["DriverVersion"] for a in hw["adapters"]
                         if a["Name"] == hw["gpu"]), "unknown")
    fingerprint = hashlib.sha256(json.dumps([hw, settings], sort_keys=True).encode()).hexdigest()
    data = dict(version=bench.VERSION, build=meta["build"], started=meta["started"],
                source="MsBetweenPresents", profile="QuickRace-" + fingerprint[:16],
                hardware=hw, settings=settings, runs=[s[1] for s in samples])
    data["median"] = bench.summary(data)
    data["spread_pct"] = {k: spread(data["runs"], k, data["median"][k]) for k in bench.RULES}
    return data, [s[2] for s in samples]


def spread(runs, key, center):
    values = [r["metrics"][key] for r in runs]
    return 100 * (max(values) - min(values)) / center


def baseline_path(folder, name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", name):
        raise ValueError("invalid baseline name")
    return folder.parent / "baselines" / (name + ".json")


def publish(folder, save=None, compare=None):
    data, series = assemble(folder)
    if save and len(series) < 3:
        raise ValueError("a reference needs at least three captures")
    diff = bench.compare(load(baseline_path(folder, compare)), data) if compare else None
    report = bench.markdown(data)
    hw, s = data["hardware"], data["settings"]
    report += (f'\n{hw["cpu"]} / {hw["gpu"]} / driver {hw["driver"]}\n\n'
               f'{s["game"]} / {s["window"]} / {s["preset"]} / {s["fps"]} FPS target / '
               f'{s["warmup"]} s warm-up / {s["seconds"]} s sample\n\n')
    report += "| Run | Dropped presents | Intervals over 33.33 ms | Worst ms |\n|---:|---:|---:|---:|\n"
    for i, run in enumerate(data["runs"], 1):
        report += f'| {i} | {run["dropped"]} | {run["over_33ms"]} | {run["metrics"]["max_ms"]:.2f} |\n'
    report += "\nRange as a percentage of the median\n\n"
    for k, pct in data["spread_pct"].items():
        warning = " (inconclusive)" if len(series) < 3 or pct >= bench.RULES[k][2] else ""
        report += f"- {bench.LABELS[k]} {pct:.2f}%{warning}\n"
    if diff:
        report += "\n" + bench.markdown(diff)
    payload = json.dumps(dict(data=data, series=series, diff=diff), allow_nan=False).replace("<", r"\u003c")
    html = Path(__file__).with_name("benchmark_report.html").read_text(encoding="utf-8")
    encoded = json.dumps(data, indent=2, allow_nan=False) + "\n"
    (folder / "report.html").write_text(html.replace("__PAYLOAD__", payload), encoding="utf-8")
    (folder / "report.json").write_text(encoded, encoding="utf-8")
    (folder / "report.md").write_text(report, encoding="utf-8")
    if diff:
        (folder / "comparison.json").write_text(json.dumps(diff, indent=2), encoding="utf-8")
    if save:
        path = baseline_path(folder, save)
        path.parent.mkdir(exist_ok=True)
        with path.open("x", encoding="utf-8") as output:
            output.write(encoded)
    print(report)
    print(folder / "report.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--save")
    parser.add_argument("--compare")
    args = parser.parse_args()
    try:
        publish(args.folder, args.save, args.compare)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
