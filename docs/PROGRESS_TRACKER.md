# AlgoTrace Expansion Progress Tracker

Central integration ledger enforcing Governance Rule 14 and the Mandatory 8-Item Acceptance Checklist per batch.

## Gate & Batch Overview

| Batch / Gate | Owner | Scope | Target Count | Assigned | Implemented | Tested | Reviewed | Integrated |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- |
| Gate 0: Core & Contract | coordinator | `core.py`, `algorithms.py`, `server.py`, `__main__.py`, `contract_helpers.py`, `generate_docs.py` | 36 baseline | Yes | Yes | Yes | Yes | Yes |
| Gate 1: 5 UI Visualizers | ui-visualizer | `renderers.mjs`, `index.html`, `app.js`, `style.css`, `learning.mjs`, `test_renderers.mjs` | 5 views | Yes | Yes | Yes | Yes | Yes |
| Batch 1: `dsa_linear` | dsa-linear | Sorting, Searching, Arrays, Linked Lists, Stacks, Queues | 65 | Yes | Yes | Yes | Yes | Yes |
| Batch 2: `trees_graphs` | trees-graphs | Binary Trees, BST, AVL/RB/Splay/B-Tree/Trie/SegTree/BIT, Heaps, Graph Traversal/SP/MST/SCC/Flow/TSP | 80 | Yes | Yes | Yes | Yes | Yes |
| Batch 3: `design_techniques` | design-tech | Divide & Conquer, Greedy, Dynamic Programming, Backtracking, Branch & Bound, Randomized | 59 | Yes | Yes | Yes | Yes | Yes |
| Batch 4: `ai_suite` + `ml_suite` | ai-ml | Uninformed/Informed/Heuristic/Game/CSP/KRR/Problems + JNTUA ML Lab, Clustering, Trees, NN, SVM, Ensemble, PCA, Apriori, RL | 77 | Yes | Yes | Yes | Yes | Yes |
| Batch 5: `sec_net_cs` | sec-net-cs | CNS Bitwise/Classical/Symmetric/Asymmetric/Hashes/Math, Networks, Strings, OS/Geometry/Compression/Math | 84 | Yes | Yes | Yes | Yes | Yes |
| Gate 2: Release Candidate Hardening | coordinator | Audit fixes across all 6 modules, max-limit benchmarks, HTTP 500/400/cancel/timeout recovery, multi-view Prediction mode, 5-visualizer browser QA | 401 RC | Yes | Yes | Yes | Yes | Yes |
| Gate 3: Final Release Preparation (`v2.3.0`) | coordinator | Independent 4-domain audit fixes, AVL/edge prediction, timeline layout fix, clean wheel install, CI/Pages workflows, docs sync & live Pages verification | 401 v2.3.0 | Yes | Yes | Yes | Yes | Yes |

**Catalog Total:** `401` algorithms (`36` baseline + `65` `dsa_linear` + `80` `trees_graphs` + `59` `design_techniques` + `35` `ai_suite` + `42` `ml_suite` + `84` `sec_net_cs`).

## Mandatory 8-Item Acceptance Checklist (Per Algorithm / Batch)

1. `[x]` Correct implementation (deterministic, matches canonical output across all 401 entries)
2. `[x]` Correct time and space complexity metadata (`best`, `average`, `worst`, `space`)
3. `[x]` Edge cases tested (empty/single/sorted/reverse/boundary/zero-variance inputs)
4. `[x]` Trace events verified (`start`, valid `line`, `active` bounds, `complete`, `trace_limit`)
5. `[x]` Correct visualization (`array`, `grid`, `graph`, `table`, `structure` verified)
6. `[x]` Documentation completed (`scripts/generate_docs.py --check` synchronized `docs/ALGORITHMS.md`)
7. `[x]` Local Python execution verified (`pytest`, `cli`, HTTP server)
8. `[x]` Pyodide execution verified (`npm run build` + `scripts/verify_pyodide.mjs` WebAssembly execution across all 401 algorithms)

## Baseline Legacy Algorithms (36 Preserved)

- **Search (8):** `linear`, `binary`, `jump`, `exponential`, `interpolation`, `ternary`, `fibonacci_search`, `binary_first` -> `[x]` All 8 criteria verified on baseline
- **Sort (14):** `bubble`, `insertion`, `selection`, `merge`, `quick`, `heap`, `shell`, `counting`, `radix`, `bucket`, `cocktail`, `comb`, `gnome`, `odd_even` -> `[x]` All 8 criteria verified on baseline
- **Array (10):** `kadane`, `prefix_sum`, `running_max`, `reverse`, `rotate`, `deduplicate`, `majority`, `two_sum`, `sliding_window`, `lis` -> `[x]` All 8 criteria verified on baseline
- **AI (4):** `a_star`, `greedy_bfs`, `hill_climbing`, `bfs_grid` -> `[x]` All 8 criteria verified on baseline
