# Make AlgoTrace your own

## The four parts

1. **Algorithm (`algotrace/`):** Deterministic runners across `11` stdlib Python modules (`algorithms.py`, `extra.py`, `ai_search.py`, `dsa_linear.py`, `trees_graphs.py`, `design_techniques.py`, `ai_suite.py`, `ml_suite.py`, `sec_net_cs.py`).
2. **Recorder (`core.py`):** Captures deep-isolated trace snapshots (`array`, `grid`, `graph`, `table`, `structure`) and operation counts without altering control flow.
3. **Runtime (`server.py` or `browser/engine-worker.mjs`):** Either the loopback HTTP server or the self-hosted Pyodide Web Worker executing identical Python code and returning bounded JSON results.
4. **Browser (`algotrace/web/`):** Renders the 5 visualizers (`app.js`, `renderers.mjs`), Prediction Mode (`learning.mjs`), playback transport, and working state from recorded snapshots.

```text
Inputs in the form → JSON request → Python algorithm + Recorder
                                            ↓
Browser playback ← JSON response with bounded trace snapshots & counters
```

## Start with one function

Read `linear` in `algotrace/algorithms.py` and `avl_tree` in `algotrace/trees_graphs.py`. Before running them in the CLI or browser, predict:

- Which array indices or tree nodes become active next?
- How do comparison/write counters and tree balance factors change at each rotation or probe?
- What snapshot fields must stay isolated so timeline scrubbing works forward and backward?

## Questions you should be able to answer

- Why does binary search reject unsorted input?
- What is the difference between one swap and two main-array writes?
- Why can trace storage use more memory than the underlying algorithm unless states are bounded (`MAX_TRACE_LIMIT`, windowed table rows)?
- Why must 8-Puzzle Linear Conflict compute a minimum vertex cover instead of summing all inverted pairs naively?
- Why do shortest-path algorithms (`bellman_ford`, `floyd_warshall`, `johnson_apsp`) need a small floating-point epsilon before flagging negative cycles?
- Why does Prediction Mode resolve object node IDs (`n1`) to their displayed labels (`20`)?

## Extending responsibly

Always run all verification gates before finalizing any edit:

```powershell
python scripts/generate_docs.py --check
ruff check .
pytest -v
npm test
node scripts/verify_pyodide.mjs
```
