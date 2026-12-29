# Verification — AlgoTrace 2.3.1, 30 December 2026

Environment: Windows, Python 3.15.3 (with local `.venv` editable install `.[dev]`, static `ast.parse(..., feature_version=(3, 10))` check, and Python `3.10` / `3.12` GitHub Actions matrix), Node.js v24.14.0, Pyodide `314.0.7` (self-hosted npm build), and Chromium browser checks. No third-party Python packages are required at runtime.

## Why `v2.3.0` local checks needed `v2.3.1` fixes (root causes & earlier workarounds)

1. **`python scripts/generate_docs.py --check` (`ModuleNotFoundError: No module named 'algotrace'`):**
   - **Why it failed in `v2.3.0`:** Running a script under `scripts/` without `pip install -e .` puts `scripts/` on `sys.path` instead of the repository root.
   - **Why it passed earlier:** CI ran `pip install -e ".[dev]"` first, and manual local checks temporarily passed `PYTHONPATH=.`.
   - **Fixed in `v2.3.1`:** `scripts/generate_docs.py` and `scripts/benchmark_release.py` now prepend the repository root onto `sys.path` automatically, verified with `PYTHONPATH` empty and tested by `test_generate_docs_runs_without_pythonpath` in `tests/test_core_contract.py`.
2. **`python -m unittest discover -s tests -v` (`ModuleNotFoundError: No module named 'pytest'`):**
   - **Why it failed in `v2.3.0` without global `pytest`:** `132` stdlib `unittest` cases passed, while `tests/test_sec_net_cs.py` and `tests/test_trees_graphs.py` failed collection because they require `pytest` (`@pytest.fixture`, `@pytest.mark.parametrize`, `pytest.raises`, `pytest.approx`).
   - **Why CI passed earlier:** CI installed `.[dev]` (`pytest>=8.0`, `ruff>=0.4.0`), whereas `Run-Tests.bat` fell back to `unittest discover` on machines without global `pytest`.
   - **Fixed in `v2.3.1`:** `Run-Tests.bat` now prefers `.venv\Scripts\python.exe`, warns explicitly when `pytest` is missing, and skips `pytest`-only files during fallback instead of failing collection; full `pytest` and `ruff` checks were verified locally inside `.venv`.

## Automated Verification Summary (`v2.3.1`)

- `python scripts/generate_docs.py --check` (with `PYTHONPATH=""`, no editable install in global Python): **`docs/ALGORITHMS.md is synchronized (401 algorithms).`**
- `.venv\Scripts\ruff.exe check --no-cache .`: **All checks passed** (`target-version = "py310"`).
- `.venv\Scripts\pytest.exe -p no:cacheprovider -v`: **`406 passed, 64887 subtests passed` in `77.12s`**, `0` failures.
- Global Python `unittest` fallback (`tests/` excluding `import pytest` files): verified cleanly without collection errors.
- `node --check`: passed on `algotrace/web/app.js`, `algotrace/web/learning.mjs`, `algotrace/web/renderers.mjs`, `browser/browser-api.mjs`, `browser/build-pages.mjs`, and `browser/engine-worker.mjs`.
- `npm test`: **`24 / 24` tests passed** (`tests/test_learning.mjs` + `tests/test_renderers.mjs`, including catalog-wide rendering & prediction validation across all `401` algorithms).
- `npm run build` + `node scripts/verify_pyodide.mjs`: built `dist-browser/` and verified all **`401` algorithms (`11` modules)** in Pyodide WebAssembly.

## Retained Browser Verification Summary (from `v2.3.0`)

Verified on both local HTTP (`http://127.0.0.1:8134`) and live GitHub Pages (`https://giridharreddy-dev.github.io/algotrace/`): all `5` visualizers, Prediction Mode, transport controls, and `0` console / HTTP `>= 400` errors. (See `v2.3.1` post-publish live check in GitHub Actions & Pages.)
