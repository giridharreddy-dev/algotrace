# AlgoTrace — Experiments, Counting Rules, CLI & API Reference

> Detailed walkthroughs, counting methodology, CLI options, HTTP API endpoints, and browser-edition build instructions moved from `README.md`.

## Browser Edition Build (`dist-browser/`)

The hosted GitHub Pages edition runs the Python algorithm source inside a Web Worker via a self-hosted Pyodide WebAssembly runtime (requires an initial network load; no backend server or API key needed):

```powershell
npm ci --ignore-scripts
npm run build
```

This generates `dist-browser/`. Pushes to `main` trigger `.github/workflows/pages.yml` to run checks and publish GitHub Pages.

## Local Windows Server Options

If Windows uses the Python launcher, replace `python` with `py -3`. To bind an alternate port:

```powershell
python -m algotrace serve --port 8766
```

The server binds exclusively to `127.0.0.1` (`http://127.0.0.1:8765` by default) with Host/Origin validation for single-learner local use.

## Walkthrough Experiments

### First Experiment
1. Choose **Bubble sort** and enter `3, 2, 1`.
2. Predict the first swap and click **Run experiment**.
3. Step forward—the completed run records **3 comparisons, 3 swaps, and 6 main-array writes**.
4. Choose **Sort input**, re-run, and compare the counts or use **Compare all sorts**.

> Searches other than Linear search require ascending input (preprocessing is excluded from search counters). Linear search, jump search, and first-occurrence binary search return the first duplicate match.

### Sample Datasets
- **Kadane:** `-2, 1, -3, 4, -1, 2, 1, -5, 4` (max subarray sum `6` at indices `3–6`).
- **LIS:** `10, 9, 2, 5, 3, 7, 101, 18` (length `4`).
- **Two sum:** `2, 7, 11, 15` with target `9` (indices `0, 1`).
- **Fixed window:** `1, 2, 3, 4` with window size `2` (best sum `7` at indices `2–3`).
- **Rotation:** `1, 2, 3, 4, 5` with `2` positions (`[4, 5, 1, 2, 3]`; negative rotates left).
- **AI Grid Search (`A*` vs Hill Climbing vs BFS):** Choose **AI search · 4**, pick **U-trap · local minimum** to see Hill Climbing get stuck while `A*` routes around obstacles, or **Weighted terrain** to compare `A*` (`cost 11`) vs BFS / Greedy Best-First (`cost 27`). Paint walls, cost-6 terrain, Start (`S`), or Goal (`G`) directly on the grid.

## Feature Mechanics

### Prediction Mode
![Prediction mode pauses before revealing the next operation](prediction.jpg)

1. Run an experiment, turn on **Prediction mode**, and step with **Next** or **Play**.
2. Playback pauses before comparisons/swaps to ask for the next indices, operation, or comparison relation; first answers are scored once while skips are counted separately.
3. Scrubbing is disabled while Prediction mode is active; traces with omitted-event gaps are not quizzed across gaps.

### Side-by-Side Playback
![Two-sort synchronized playback](paired.jpg)

Choose **Left sort** and **Right sort**, then **Build comparison**. Both share one input snapshot and advance one recorded event per algorithm per tick (completed traces hold their final frame). Counting-sort range violations report an error rather than showing a misleading pair.

### Reproducible Input Presets
Expand **Input presets**, select a shape (`nearly sorted`, `duplicate-heavy`, `all-equal`, etc.), size (`2–32`), and deterministic seed (`0–4294967295`), then click **Apply preset**. Presets generate deterministic teaching data (not cryptographic randomness) separate from the manual 128-value cap.

## Counting Rules & Limits

- **Comparisons:** Counts explicit key/decision comparisons only (loop bounds, arithmetic, hash lookups, sorted checks are excluded; zero comparisons does not mean zero work).
- **Swaps & Writes:** A swap increments swap count by 1 and main-array writes by 2; insertion/merge count writes instead of swaps. Auxiliary arrays/buckets/hash-maps/DP tables are shown separately from main-array writes.
- **Algorithm Bounds:** Input accepts up to 128 integers between `-1,000,000` and `1,000,000`; counting sort enforces key span `<= 4096`.
- **Trace & Chart Rules:** Web runs retain the first 500 trace events plus completion; bar heights normalize to `[min, max]` with explicit labels; comparison-based best highlighting excludes distribution sorts.
- **Browser Notes:** Learning notes persist strictly in local browser storage; export Markdown/JSON copies if needed.

## Command-Line Interface

```powershell
python -m algotrace run binary --values "1,3,5,7,9" --target 7
python -m algotrace run merge --values "12,7,19,3,15,8,2,11"
python -m algotrace run bubble --values "3,2,1" --compare
python -m algotrace list --category array
python -m algotrace list --category ai
python -m algotrace run a_star --grid weighted
python -m algotrace run hill_climbing --grid trap
python -m algotrace run lis --values "10,9,2,5,3,7,101,18"
python -m algotrace run sliding_window --values "1,2,3,4" --target 2
python -m algotrace run rotate --values "1,2,3,4,5" --target -2
```

> Use `--values=-3,-1,2` when passing leading negative numbers.

## Local HTTP API

- `GET /api/catalog`: Algorithm metadata and pseudocode.
- `POST /api/run`: JSON `{ "algorithm": "bubble", "values": [3, 2, 1] }` (optional `target`, or `grid` `{ rows, cols, start, goal, cells }` for AI search).
- `POST /api/compare`: JSON `{ "values": [3, 2, 1] }` returning 14 sort summaries.

## Project Map & Development Notes

```text
algotrace/
  algorithms.py     # Core searches, sorts, array techniques, and trace Recorder
  extra.py          # Extended searches, sorts, DP, and array algorithms
  ai_search.py      # 2D grid AI search (A*, Greedy BFS, Hill Climbing, BFS)
  server.py         # Loopback HTTP/JSON server with Host/Origin/body checks
  __main__.py       # CLI entrypoint
  web/              # UI shell, 2D grid editor, learning.mjs helpers
browser/            # Pyodide Web Worker + static site bundler
tests/              # Python unittest suite + JS helper tests
docs/               # Catalog, guide, architecture questions, and verification logs
```

AlgoTrace was developed with AI assistance as an educational algorithm lab. See [LEARNING.md](LEARNING.md) for guided study exercises and [VERIFICATION.md](VERIFICATION.md) for browser checks.
