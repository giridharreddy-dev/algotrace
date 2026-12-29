@echo off
cd /d "%~dp0"
set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" (
  set "PY_CMD=.venv\Scripts\python.exe"
) else (
  where py >nul 2>&1
  if not errorlevel 1 set "PY_CMD=py -3"
)

%PY_CMD% -m pytest --version >nul 2>&1
if errorlevel 1 goto fallback_unittest
%PY_CMD% -m pytest -p no:cacheprovider -v
goto python_done

:fallback_unittest
echo [NOTE] pytest is not installed in %PY_CMD%.
echo [NOTE] Running stdlib unittest modules only; skipping pytest-only suites (test_sec_net_cs.py, test_trees_graphs.py).
echo [NOTE] For full dev suite (pytest + ruff): python -m venv .venv ^&^& .venv\Scripts\pip install -e ".[dev]"
%PY_CMD% -c "import pathlib, sys, unittest; files = [p.stem for p in sorted(pathlib.Path('tests').glob('test_*.py')) if 'import pytest' not in p.read_text(encoding='utf-8')]; suite = unittest.defaultTestLoader.loadTestsFromNames(['tests.' + f for f in files]); res = unittest.TextTestRunner(verbosity=2).run(suite); sys.exit(0 if res.wasSuccessful() else 1)"

:python_done
if errorlevel 1 goto failed
where node >nul 2>&1
if errorlevel 1 goto no_node
node --test tests/test_learning.mjs tests/test_renderers.mjs
if errorlevel 1 goto failed
echo All executed Python and JavaScript tests passed.
pause
exit /b 0
:no_node
echo Python tests passed. Optional JavaScript tests were not run because Node.js was not found.
pause
exit /b 0
:failed
echo Tests failed. Review the output above.
pause
exit /b 1
