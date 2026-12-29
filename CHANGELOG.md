# Changes

## 2.3.1 — 30 December 2026

### Fixed & Root-Caused Local Runner / Packaging Edge Cases
- **Standalone script imports (`scripts/generate_docs.py`, `scripts/benchmark_release.py`):**
  - *Error observed in `v2.3.0`:* Running `python scripts/generate_docs.py --check` or `python scripts/benchmark_release.py` directly from a clean shell without `pip install -e .` or `PYTHONPATH=.` failed with `ModuleNotFoundError: No module named 'algotrace'` because Python places `scripts/` rather than the repository root on `sys.path`.
  - *Earlier workaround:* Initial `v2.3.0` local checks passed only after manually setting `PYTHONPATH=.` (and CI passed because `pip install -e ".[dev]"` installed `algotrace` into `site-packages`).
  - *Fix:* Both scripts now insert the repository root (`Path(__file__).resolve().parent.parent`) onto `sys.path` automatically via a clean import helper (and `benchmark_release.py` resolves `docs/benchmark_summary.json` relative to `ROOT`), guarded by a new regression test `test_generate_docs_runs_without_pythonpath` in `tests/test_core_contract.py` that executes with `PYTHONPATH` stripped and `cwd` outside the repo.
- **Local test fallback clarity (`Run-Tests.bat`, `README.md`):**
  - *Error observed in `v2.3.0`:* Running `python -m unittest discover -s tests -v` on a machine without global `pytest` passed `132` stdlib unittest cases, then failed at collection with `ModuleNotFoundError: No module named 'pytest'` on `tests/test_sec_net_cs.py` and `tests/test_trees_graphs.py` (which use `@pytest.fixture`, `@pytest.mark.parametrize`, `pytest.raises`, and `pytest.approx`).
  - *Earlier workaround:* GitHub Actions (`CI`) passed because `pip install -e ".[dev]"` installs `pytest`, while local fallback `unittest` failed on those two `pytest`-only files.
  - *Fix:* Updated `Run-Tests.bat` to auto-detect `.venv\Scripts\python.exe` when present, print an explicit notice with `.venv` setup instructions when `pytest` is missing, and execute the stdlib `unittest` modules cleanly instead of crashing on `import pytest` files. Updated `README.md` and `docs/VERIFICATION.md` with local `.venv` instructions and full test-scope transparency.
- **Version synchronization:** Updated package/UI metadata to `2.3.1` across `algotrace/__init__.py`, `pyproject.toml`, `package.json`, `package-lock.json`, and `algotrace/web/index.html`.

## 2.3.0 — 25 December 2026

- **401-Algorithm Multi-Domain Expansion (`13` Categories):** Expanded from 36 baseline entries to 401 deterministic traced algorithms by adding `dsa_linear.py` (65), `trees_graphs.py` (80), `design_techniques.py` (59), `ai_suite.py` (35), `ml_suite.py` (42), and `sec_net_cs.py` (84) while preserving all 36 legacy baseline runners and pure Python stdlib (`>= 3.10`) compatibility.
- **Five Unified Visualizers & Learning Controls:** Added interactive SVG Graph, Matrix/DP Table, and Pointer/Structure renderers (`algotrace/web/renderers.mjs`) alongside Array and 2D AI Grid views, synchronized working-state controls, category filters, tag search, educational cryptography disclaimers, and multi-view Prediction Mode (`learning.mjs`) supporting vertex, graph edge, structure element/pair, DP/table cell, and grid frontier predictions.
- **Release Hardening & Failure Recovery:** Fixed independent audit findings across all 11 backend modules (including intermediate AVL rotation snapshots and active highlights, Dijkstra/Bellman-Ford/Floyd-Warshall floating-point zero-cycle tolerance, SMA* parallel edge & backed-f selection, 8-puzzle admissible Linear Conflict vertex cover, ML one-vs-rest evaluation & Bayesian DAG validation, disk C-SCAN left sweep, regex literal `.`, and Newton-Raphson iterate convergence), added `#cancel-run` cancellation, Pyodide cold-boot timeout protection, HTTP 500 JSON error recovery, stabilized transport timeline layout, and synchronized CI/Pages workflows (`pytest`, `npm test`, `verify_pyodide.mjs`).

## 2.2.0 — 16 December 2026

- Added 4 AI grid search algorithms (`a_star`, `greedy_bfs`, `hill_climbing`, `bfs_grid`) with 2D grid state snapshots, `g/h/f` cost tracking, 5 instructional map presets (`trap`, `weighted`, `maze`, `open`, `blocked`), and an interactive grid editor in the browser UI.
- Updated the self-hosted Pyodide Web Worker build (`browser/build-pages.mjs`, `browser/engine-worker.mjs`, `.github/workflows/pages.yml`) to package all 36 algorithms including AI grid search into `dist-browser/` for GitHub Pages.
- Extended Prediction Mode (`learning.mjs`) to quiz frontier cell selection on AI grid traces, and added CLI `--grid` support (`--category ai`).

## 2.1.0 — 28 October 2026

- Added prediction questions before recorded comparisons/swaps, first-answer feedback, separate skips, replay protection and practice data in JSON exports.
- Added synchronized playback for any two supported sorts, shared input/value scales, independent trace-cap warnings and final-frame holding.
- Added six reproducible input presets with visible seed and size controls, including nearly sorted, duplicate-heavy and all-equal data.
- Added pure JavaScript learning helpers and 13 Node test cases, served as a local module without a new runtime dependency.
- Kept saved notes compatible, added keyboard focus handling for questions, and prevented optional preset constraints from blocking manual experiments.

## 2.0.1 — 28 October 2026

- Replaced the sage/cream/orange palette with white panels, navy text and blue accents throughout the browser interface.
- Improved text contrast, active-step emphasis and focus indicators; simplified the logo and removed decorative serif typography.
- Reorganized the stylesheet into readable sections and reusable color tokens. Algorithm behavior is unchanged.

## 2.0.0 — 28 October 2026

- Expanded from 6 to 32 algorithms: 8 searches, 14 sorts and 10 array techniques.
- Added category filtering, algorithm-name search and a CLI catalog command.
- Added working-state snapshots for DP tables, search spans, candidates, buckets and sums.
- Supported structured array results, parameter labels, negative rotations and strict input preconditions.
- Expanded sort comparison to 14 algorithms, separated distribution sorts from comparison-only highlighting, and explained unsupported counting-sort ranges.
- Added exhaustive and brute-force reference tests, complete catalog documentation and recorded browser runs for all 32 algorithms.
- Preserved the existing local-note storage format and the bounded trace recorder.

## 1.0.0 — 28 October 2026

- Initial offline Python lab with two searches, four sorts, trace playback, comparisons, notes, CLI and tests.
