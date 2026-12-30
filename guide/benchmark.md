# FM4 Benchmark Suite v0.2

## Run the live Windows benchmark

Use PowerShell 7 and Python 3.10+ from the repository or extracted ZIP root. Close FM4 first. The tested setup uses the 0.4.0 Windows launcher, a completed first launch, an initialized default-XUID profile and the English Quick Race menu flow. This is a local development tool.

The runner uses the standalone [PresentMon 2.6.1 x64 CLI](https://github.com/GameTechDev/PresentMon/releases/tag/v2.6.1). It checks the binary against the release SHA-256 before launch. The CLI is separate from this ZIP. Place it as `PresentMon.exe` beside the tools folder or one level above, set `PRESENTMON_EXE`, or pass `-PresentMon` with the full path. The Windows account needs permission to collect ETW performance events. The runner never requests automatic elevation.

```powershell
pwsh -NoProfile -File tools/benchmark-run.ps1 -Doctor
pwsh -NoProfile -File tools/benchmark-run.ps1 -Baseline reference
pwsh -NoProfile -File tools/benchmark-run.ps1 -Compare reference
```

The first command checks installation paths, the collector binary and hardware without starting a race. The second records three races and saves a new reference. The third repeats the test and compares it to that reference. Omit both flags to just run a benchmark. Results stay under `.local/benchmarks/<timestamp>/`. Open `report.html` offline, select any run, then hover or use left and right arrows on the chart. JSON and Markdown sit alongside the HTML. A comparison adds `comparison.json`. Named references live under `.local/benchmarks/baselines/`. To reuse an exported live JSON report, copy it there as `reference.json` before using `-Compare reference`. Choose fresh names to avoid overwriting a baseline.

### Options

| Flag | Default | Effect |
|---|---|---|
| `-Install` | Automatic | Search FM4_INSTALL, current directory and FM4 at each drive root. Specify one launcher folder if ambiguous. The latest locally built numeric version is used. |
| `-Profile` | Automatic | Name of an initialized profile folder. Required when several qualify. |
| `-Preset` | current | Preserve copied graphics options. native, double and triple use 1×, 2× and 3× internal scales with bilinear presentation. dlss requests 1× with DLSS. Window size stays 1280×720. |
| `-Fps` | 60 | Target 60–240 FPS. Display refresh, presentation settings and hardware may limit actual throughput. |
| `-Runs` | 3 | 1–10 separate launches. At least three for saving baselines. |
| `-Warmup` | 5 | 2–15 seconds after confirmed full throttle. |
| `-Seconds` | 12 | 8–30 measured seconds per race. Long windows can include collisions as the scripted car drives straight. |

Example for a separate rendering workload

```powershell
pwsh -NoProfile -File tools/benchmark-run.ps1 -Install D:\FM4 -Preset double -Fps 120 -Baseline double120
```

Each launch gets a separate profile copy, cache, settings and logs. A batch shares one private copy of installed content. Allow space for the entire content folder, plus the seed and one shader cache per run. The private batch remains on disk for troubleshooting. Keep these folders private. Only export reviewed reports. The runner leaves the original settings, saves and content alone. Game windows open and close automatically. Do not use game controls during the test.

The runner calls the project's race.ps1 route, verifies full throttle and driving context in the log, then accepts one FM4 process and swap chain with a capture within 0.35 seconds of the requested length. The route targets the default Free Play Quick Race. Grid position, traffic, mod menus and collisions can change the workload. There is no exact replay guarantee. Use the same machine and power conditions. Review captures after changing the mod or menu layout.

If a report fails, inspect its local run folder. Rebuild a report from a complete batch with `python tools/benchmark_live.py .local/benchmarks/<timestamp>`, optionally adding `--compare reference`. The comparison key covers detected hardware, driver, launcher game mode, profile settings for the workload, raw graphics configuration hash, timing method, cap, warm-up and duration. It deliberately allows a different game build. It does not identify car, save contents or actual power mode.

## Offline tools

Offline capture analysis for Python 3.10+ using only the standard library. Run from the root of the checkout or extracted ZIP. No game, driver tools or network connection are needed for the demo. Tested on Windows with Python 3.13.

## Try the synthetic stutter demo

```powershell
python tools/benchmark_demo.py
python -m unittest discover -s tools/tests -p "test_benchmark*.py"
```

The demo writes six synthetic captures, two analyses and a comparison under a new `.local/demo-*` directory. It doubles every hundredth interval in the candidate. Look for a 50% drop in 1% low FPS despite a roughly 1% change in average FPS. No files leave the computer.

## Analyze real captures

Use one file per measured run. Trim menus, loading and warm-up before CSV export. Use the same PC, driver, car, track, camera, opponents, settings, cap, cache state, tracing mode, capture tool and duration. Record these in your notes and give the combination a unique profile ID. The tool checks the ID and timing column only. It cannot infer those conditions or verify independent runs. Alternate builds and collect at least three fresh captures per build.

```powershell
python tools/benchmark.py analyze a1.csv a2.csv a3.csv --profile pc1-alps-1x-warm --build main --out .local/benchmarks/base
python tools/benchmark.py analyze b1.csv b2.csv b3.csv --profile pc1-alps-1x-warm --build patch --out .local/benchmarks/new
python tools/benchmark.py compare .local/benchmarks/base.json .local/benchmarks/new.json --out .local/benchmarks/diff
```

Use fresh output prefixes. Each command writes JSON and Markdown, prints the report and leaves existing files alone. Use public-safe build and profile IDs of 1–100 letters, digits, dots, underscores, plus or minus signs. Reports omit paths and raw log contents. Review before sharing. Errors exit 2. Completed comparisons exit 0 even when a metric warrants investigation.

### Supported inputs

PresentMon 2.6.1 with `--v1_metrics` uses `msBetweenPresents`. The importer accepts this spelling and stores it as `MsBetweenPresents`.

- PresentMon CSV with `MsBetweenPresents` or `FrameTime`, in that order of preference. Filter to one game process and swap chain. Use UTF-8, comma delimiters and decimal points. The first empty, NA, N/A or zero interval is ignored. A generic CSV may instead use `frame_ms`. Each row represents one interval in milliseconds. GPU telemetry CSVs do not contain these timings.
- Existing Windows race-perf output with `--perf_critical_path_trace=true`. Pass the runtime log and keep its matching `-threads.txt` beside it. For example, run
  ```powershell
  python tools/benchmark.py analyze .local/perf/lap-runtime.log --profile pc1-alps-traced --build dev --out .local/benchmarks/lap
  ```
  The parser selects consumed_swap events inside the recorded window and differences their monotonic nanosecond timestamps. A duration discrepancy above 10% is rejected as a possible incomplete capture. Tracing can affect performance. Renderer timing is distinct from presentation timing. Untraced executor summaries cannot supply accurate per-frame lows. The original race scripts and game are separate from this analyzer.

## Reading results

Each run needs 100 or more positive finite intervals. Average FPS equals 1000 divided by the mean interval in milliseconds. The 1% low uses the same formula on the slowest floor(N/100) intervals, matching the existing perf_summary calculation. The 0.1% low requires 1,000 intervals and uses floor(N/1000). Very small tails are noisy. P99 uses nearest rank. Summaries use medians of per-run metrics.

| Metric | Warning | Potential regression |
|---|---:|---:|
| Average FPS decrease | 3% | 5% |
| 1% low decrease | 5% | 10% |
| P99 time increase | 5% | 10% |

These are provisional review thresholds. Each row is inconclusive if either build has fewer than three runs or if its range divided by its median reaches the warning threshold. The overall verdict prioritizes potential regression, warning, inconclusive, then pass. Inspect individual rows and repeat suspect measurements. No automated merge decision is implied.

v0.2 adds live Windows collection. The offline analyzer still accepts v0.1 JSON for comparisons. Live inventory records hardware and driver details. It does not sample GPU utilization, temperatures or power.

## Local scaling experiment

The scripts under `tools/benchmark_matrix/` preserve the December 30 experiment. They use the five fixed configurations, a 720p window, immediate presentation and three rotated rounds. The report template describes the original machine and date. Review those labels before reuse on other systems. The scripts expect the tested Windows launcher layout and independent flip support.

From the repository root, run `pwsh -File tools/benchmark_matrix/matrix.ps1` for a new batch. Use `pwsh -File tools/benchmark_matrix/matrix_repeat.ps1` after the initial rounds to replace captures affected by desktop composition. Run `python tools/benchmark_matrix/export_matrix.py` to write reports under `.local/matrix/reports`. An optional first argument points the exporter to an existing matrix folder. Keep the private seed, game content, saves and logs out of Git.
