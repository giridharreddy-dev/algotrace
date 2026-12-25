# AlgoTrace — Experiments, Counting Rules, CLI & API Reference

> Detailed walkthroughs, counting methodology, CLI options, HTTP API endpoints, and browser-edition build instructions for all **401 algorithms**.

## Browser Edition Build (`dist-browser/`)

The hosted GitHub Pages edition executes all `11` pure-Python modules inside a Web Worker via a self-hosted Pyodide WebAssembly runtime (`pyodide` 314.0.7; requires initial page load with no backend server or API key):

```powershell
npm ci --ignore-scripts
npm run build
```

This generates `dist-browser/` (`index.html`, `app.js`, `catalog.json`, `learning.mjs`, `renderers.mjs`, `browser-api.mjs`, `engine-worker.mjs`, `style.css`, `pyodide/`, and `python/algotrace/*.py`). Pushes to `main` trigger `.github/workflows/pages.yml` to run docs/lint/pytest/Node checks and publish GitHub Pages.

## Local Server Options

If Windows uses the Python launcher, replace `python` with `py -3`. To bind an alternate port or install as a standalone package:

```powershell
python -m algotrace serve --port 8766
# or after `pip install .`:
algotrace serve --port 8765
```

The server binds exclusively to `127.0.0.1` with Host/Origin/CSP validation for local single-learner use.

## Walkthrough Experiments Across All 5 Visualizers

1. **Array (`array`):** Choose **Bubble sort** (`3, 2, 1`), predict swaps, and inspect comparison vs write counts or **Compare all comparison/distribution sorts**.
2. **2D AI Grid (`grid`):** Under **AI Search & Reasoning**, pick **A\* Search (2D Grid)** or **Hill Climbing**, switch presets (`U-trap`, `Weighted terrain`), and paint walls, cost-6 cells, Start (`S`), or Goal (`G`).
3. **Graph & Tree SVG (`graph`):** Try **Dijkstra's Shortest Path**, **AVL Tree (Self-Balancing BST)**, or **Kruskal's MST** to inspect active vertices, rotation highlights, and relaxed edges.
4. **Matrix / DP / ML / Crypto Tables (`table`):** Try **0/1 Knapsack DP**, **AES / Rijndael**, **CRC Remainder**, or **MLP Classifier** to follow active cell updates per iteration. *(Cryptography runners display an educational disclaimer and are not intended for production security.)*
5. **Pointers & Structures (`structure`):** Try **Singly Linked List Traversal**, **Min Stack**, **Circular Queue**, **Tower of Hanoi**, or **Graham Scan** to watch pointer badges, pegs, boards, and geometric hulls update.

## Feature Mechanics

### Prediction Mode
![Prediction mode pauses before revealing the next operation](prediction.jpg)

1. Run any experiment, toggle **Prediction mode**, and advance with **Next** or **Play**.
2. Playback pauses before key steps across all 5 visualizers: array compare/swap operations, AI grid frontier selections, graph/tree vertices and active edges, table cell writes, and structure targets/pairs.
3. Timeline scrubbing is disabled while Prediction Mode is active; traces with omitted-event caps do not quiz across gaps.

### Side-by-Side Playback & Reproducible Input Presets
Choose **Left sort** and **Right sort** and click **Build comparison** to compare two array sorts on one input snapshot in lockstep. Expand **Input presets** (`nearly sorted`, `duplicate-heavy`, `all-equal`, `ascending`, `reverse`, `random`) with seed `0–4294967295` and size `2–32` for repeatable teaching datasets.

## Counting Rules & Frozen Limits

- **Array Bounds (`core.py`):** Up to `128` integers (`-1,000,000..1,000,000`); counting/pigeonhole sort enforces key span `<= 4096`.
- **Structured Input Bounds:** Graphs allow up to `16` vertices and `64` edges (`<= 8` vertices for exact exponential TSP solvers); text inputs allow up to `128` chars; tabular datasets allow up to `48` rows and `12` columns.
- **Trace & Execution Safety:** Web runs retain up to `1000` trace events plus completion, enforce `MAX_ITERATIONS = 5000`, support mid-flight cancellation (**Cancel**), and cap HTTP/Worker execution timeouts (`30s` HTTP / `120s` cold Pyodide boot).

## Known Algorithm Behaviors & Limitations

- **K-Means Initialization (`kmeans_clustering`):** Samples `k` initial centroids uniformly without replacement using `rng.sample(range(n), k)` from the supplied `seed` (default `42`), rather than `k-means++` seeding or multi-restart selection. Runs are reproducible per seed, but unfavorable seeds may converge to local inertia (SSE) minima; empty clusters re-seed from the farthest data point.
- **Cipher Key Fallbacks vs. Strict Validation (`sec_net_cs.py`):** Classical ciphers prioritize educational exploration and apply permissive fallbacks when optional patterns are omitted or lack expected tokens—`caesar_cipher` defaults to shift `+3` (or derives `1..25` from ordinal sums on non-numeric text), `substitution_cipher` defaults to `"QWERTYUIOPASDFGHJKLZXCVBNM"` and auto-completes partial alphabets, `vigenere_cipher` falls back to `"KEY"`, `playfair_cipher` defaults to `"PLAYFAIREXAMPLE"`, `affine_cipher` defaults to `(a=5, b=8)` when fewer than two integers are parsed, `rail_fence_cipher` defaults to `3` rails (clamped to `1..16`), and `columnar_transposition` defaults to `"ZEBRAS"`. Strict algebraic/block ciphers reject invalid explicit keys with `ValueError` (for example `hill_cipher` singular/malformed 2×2 keys, `affine_cipher` non-coprime `a`, and `blowfish_cipher` explicit keys shorter than `4` bytes).
- **Expression Validation Boundaries (`dsa_linear.py`):** `infix_to_postfix` and `infix_to_prefix` tokenize alphanumeric symbols, parentheses, and binary operators (`+ - * / % ^`), rejecting unbalanced parentheses on the operator stack; they assume well-formed binary infix inputs and do not check operand/operator arity or reject unary signs or adjacent operators/operands (such as `"A+"`, `"*AB"`, `"A++B"`, or `"AB"`). By contrast, `postfix_eval` and `prefix_eval` strictly enforce binary operator arity, integer operands, single leftover result, divide/modulo-by-zero checks, and safe exponent/bit-length bounds.
- **Additional Domain Notes:** `path_vector_routing` updates peer routes in place (Gauss-Seidel style) within each round; dynamic/combinatorial solvers in `design_techniques.py` coerce scalar parameters with `int(...)` and use IEEE-754 floating-point arithmetic.

## Command-Line Interface

```powershell
python -m algotrace list --category graph_tsp
python -m algotrace run binary --values "1,3,5,7,9" --target 7
python -m algotrace run bubble --values "3,2,1" --compare
python -m algotrace run a_star --grid weighted
python -m algotrace run avl_tree
python -m algotrace run dijkstra
python -m algotrace run knapsack_01 --params "{\"params\":{\"capacity\":7}}"
```

## Local HTTP API

- `GET /api/catalog`: Complete `401`-algorithm metadata and pseudocode dictionary.
- `GET /api/categories`: Ordered `13` category identifiers and labels.
- `POST /api/run`: JSON `{ "algorithm": "...", "values": [...], "target": ..., "grid": ..., "graph": ..., "text": ..., "pattern": ..., "dataset": ..., "params": ... }`.
- `POST /api/compare`: JSON `{ "values": [3, 2, 1] }` returning array sort summaries.

## Project Map

```text
algotrace/
  core.py               # Frozen categories, bounds, validators, Recorder
  algorithms.py         # Unified catalog registry, dispatcher, legacy 6 runners
  extra.py              # Extended legacy sorts, searches, arrays
  ai_search.py          # Legacy 2D grid AI search (A*, Greedy BFS, Hill Climbing, BFS)
  dsa_linear.py         # Extended sorts, searches, arrays, linked lists, stacks, queues (65)
  trees_graphs.py       # Binary/balanced trees, heaps, graph & TSP algorithms (80)
  design_techniques.py  # D&C, greedy, DP, backtracking, branch & bound, randomized (59)
  ai_suite.py           # Search, heuristic search, game trees, CSP, logic & AI lab (35)
  ml_suite.py           # JNTUA R23 ML Lab, neural nets, SVM, ensembles, PCA/LDA, RL (42)
  sec_net_cs.py         # Cryptography, networks, strings, OS, geometry, compilers (84)
  server.py             # Loopback HTTP/JSON server with security headers & error recovery
  __main__.py           # CLI entrypoint (`serve`, `list`, `run`)
  web/                  # UI shell, 5 visualizers (renderers.mjs), learning.mjs
browser/                # Self-hosted Pyodide Web Worker + static dist-browser builder
scripts/                # Doc generator (generate_docs.py), benchmark, Pyodide verifier
tests/                  # Pytest suite (400+ tests) + Node test suite (learning & renderers)
docs/                   # ALGORITHMS.md, GUIDE.md, LEARNING.md, PROGRESS_TRACKER.md, VERIFICATION.md
```
