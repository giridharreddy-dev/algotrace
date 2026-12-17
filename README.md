# AlgoTrace

**See why code works.** A Python and Pyodide algorithm visualization lab covering **36 algorithms** (8 searches, 14 sorts, 10 array/DP techniques, and 4 AI grid searches: `A*`, Greedy Best-First, Hill Climbing, and BFS).

![AlgoTrace browser lab](docs/screenshot.jpg)

**Live GitHub Pages Demo:** https://giridharreddy-dev.github.io/algotrace/

## Highlights

- **Interactive Trace & 2D Grid Execution:** Step forward/backward through array swaps, working state, pseudocode, counters, and painted 2D pathfinding terrains (`A*`, Greedy BFS, Hill Climbing, BFS).
- **Prediction Mode & Two-Sort Comparison:** Pause before steps to predict swaps/comparisons, compare two sorts side-by-side in sync, or compare all 14 sorts on one input.
- **Zero-Install Browser Mode + Local Python CLI/Server:** Runs offline via standard-library Python (`>= 3.10`) or directly in the browser via Pyodide WebAssembly, with JSON/Markdown export.

## Quick Start

**Run locally on Windows / macOS / Linux (Python `>= 3.10`):**
```powershell
python -m algotrace serve
# Open http://127.0.0.1:8765 (or run `python -m algotrace run bubble --values "3,2,1"`)
```

**Run / Build Browser Edition:**
```powershell
npm ci --ignore-scripts
npm run build
```

## Tests & CI

```powershell
python -m unittest discover -s tests -v
npm test
```

With dev tooling installed: `ruff check .` and `pytest -v`. CI runs Python (`3.10`, `3.12`), JS syntax checks, `npm test`, and `npm run build` on `main`.

## Documentation

- [Complete Catalog of 36 Algorithms](docs/ALGORITHMS.md)
- [Experiments, Counting Rules, CLI & API Guide](docs/GUIDE.md)
- [Architecture Walkthrough & Exercises](docs/LEARNING.md)
- [Browser Verification Notes](docs/VERIFICATION.md)

## License

MIT. See [LICENSE](LICENSE).
