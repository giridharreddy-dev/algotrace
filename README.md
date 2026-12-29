# AlgoTrace

**See why code works.** A pure Python and Pyodide WebAssembly algorithm trace laboratory covering **401 algorithms** across **13 computer science categories** and **5 visualizers** (`array`, `grid`, `graph`, `table`, and `structure`).

![AlgoTrace browser lab](docs/screenshot.jpg)

**Live GitHub Pages Demo:** https://giridharreddy-dev.github.io/algotrace/

## Highlights

- **401 Syllabi-Aligned Algorithms:** Covers Searching, Sorting, Arrays, Linked Lists/Stacks/Queues, Trees & Heaps, Graphs & TSP, Algorithm Design Techniques (D&C, Greedy, DP, Backtracking, Branch & Bound, Randomized), AI Search/Games/CSP/KRR/Lab Problems, Machine Learning (JNTUA R23 ML Lab, Neural Nets, SVM, Ensembles, PCA/LDA, Clustering, RL), Cryptography & Number Theory *(Educational Demonstration Only)*, Computer Networks, String Matching, OS Scheduling, Computational Geometry, and Compilers.
- **Five Interactive Visualizers & Execution Controls:** Step forward/backward, play/pause/resume, adjust speed (`Slow`/`Normal`/`Fast`), scrub timelines, inspect `WHY & WHAT HAPPENS` cues, predict next steps in **Prediction Mode** across all 5 views, and compare sorting algorithms side by side.
- **Zero-Install Browser Mode + Local Python CLI/Server:** Runs completely offline via Python (`>= 3.10`, zero third-party runtime dependencies) or client-side in the browser via a self-hosted Pyodide WebAssembly Web Worker (`dist-browser/`), with JSON/Markdown exports and request cancellation.

## Quick Start

**Run locally on Windows / macOS / Linux (Python `>= 3.10`):**
```powershell
python -m algotrace serve
# Open http://127.0.0.1:8765 (or run `python -m algotrace run bubble --values "3,2,1"`)
```

**Install cleanly as a package:**
```powershell
pip install .
algotrace serve
```

**Run / Build Browser Edition:**
```powershell
npm ci --ignore-scripts
npm run build
```

## Tests & CI

```powershell
# Recommended full dev setup (includes pytest + ruff):
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"

python scripts/generate_docs.py --check
.venv\Scripts\ruff check .
.venv\Scripts\pytest -v
npm test
node scripts/verify_pyodide.mjs
```

Note: `tests/test_sec_net_cs.py` and `tests/test_trees_graphs.py` require `pytest` (installed via `.[dev]`). Without `pytest` installed globally, `Run-Tests.bat` warns and runs only the stdlib `unittest`-compatible suites.

CI verifies Python `3.10` and `3.12` (`ruff`, doc sync, full `pytest` suite), JavaScript syntax checks, `npm test`, `npm run build`, and `401`-algorithm Pyodide WebAssembly execution on `main`.

## Documentation

- [Complete Catalog of 401 Algorithms](docs/ALGORITHMS.md)
- [Experiments, Counting Rules, CLI & API Guide](docs/GUIDE.md)
- [Architecture Walkthrough & Exercises](docs/LEARNING.md)
- [Progress Tracker & Acceptance Ledger](docs/PROGRESS_TRACKER.md)
- [Release Verification Notes](docs/VERIFICATION.md)

## License

MIT. See [LICENSE](LICENSE).
