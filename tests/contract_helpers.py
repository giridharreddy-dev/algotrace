"""Shared verification helpers enforcing AlgoTrace's contract, bounds, and Pyodide compatibility."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

from algotrace.algorithms import run_algorithm
from algotrace.core import (
    VALID_CATEGORIES,
    VALID_INPUT_MODES,
    VALID_VIEWS,
    Algorithm,
)

ALLOWED_ROOT_IMPORTS: frozenset[str] = frozenset(sys.stdlib_module_names) | {"algotrace"}

EXPECTED_RESULT_KEYS: frozenset[str] = frozenset(
    {
        "algorithm",
        "title",
        "category",
        "view",
        "input",
        "target",
        "result",
        "counts",
        "events",
        "total_events",
        "omitted_events",
        "counting_note",
    }
)


def assert_pure_stdlib(package_dir: Path) -> None:
    """Assert that every Python module in algotrace/ imports only Python stdlib or relative package symbols."""
    violations: list[str] = []
    for py_file in sorted(package_dir.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root not in ALLOWED_ROOT_IMPORTS:
                        violations.append(f"{py_file.name}:{node.lineno} imports {alias.name!r}")
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_ROOT_IMPORTS:
                    violations.append(f"{py_file.name}:{node.lineno} imports from {node.module!r}")
    if violations:
        raise AssertionError("Non-stdlib imports break Pyodide compatibility:\n" + "\n".join(violations))


def assert_algorithm_contract(key: str, spec: Algorithm) -> None:
    """Validate static catalog metadata against frozen core contract and educational rules."""
    assert key and key.isidentifier(), f"Algorithm key {key!r} must be a valid identifier."
    assert isinstance(spec, Algorithm), f"{key} catalog entry must be an Algorithm dataclass."
    assert spec.title.strip(), f"{key} is missing title."
    assert spec.category in VALID_CATEGORIES, f"{key} has invalid category {spec.category!r}."
    assert spec.view in VALID_VIEWS, f"{key} has invalid view {spec.view!r}."
    assert spec.input_mode in VALID_INPUT_MODES, f"{key} has invalid input_mode {spec.input_mode!r}."
    assert all(val.strip() for val in (spec.best, spec.average, spec.worst, spec.space)), (
        f"{key} must define best/average/worst/space complexities."
    )
    assert spec.note.strip(), f"{key} must define a non-empty note."
    assert isinstance(spec.pseudocode, tuple) and len(spec.pseudocode) >= 2, (
        f"{key} must define at least 2 pseudocode lines."
    )
    assert isinstance(spec.prerequisites, tuple), f"{key}.prerequisites must be a tuple."
    assert isinstance(spec.tags, tuple), f"{key}.tags must be a tuple."
    if spec.category == "crypto_math":
        assert "Educational" in spec.educational_disclaimer and "Not Production" in spec.educational_disclaimer, (
            f"{key} must include an explicit educational non-production security disclaimer."
        )


def assert_view_payload(view: str, state: dict) -> None:
    """Verify state payload invariants matching an algorithm's declared visualizer view."""
    assert isinstance(state, dict), "event['state'] must be a dict."
    if not state:
        return
    if view == "grid" and "cells" in state:
        assert "rows" in state and "cols" in state
        return
    state_view = state.get("view")
    if state_view is None:
        return
    assert state_view == view, f"Event state view {state_view!r} disagrees with spec.view {view!r}."
    if state_view == "graph":
        for req in ("nodes", "edges", "directed", "weighted", "active_nodes", "active_edges", "visited_nodes", "frontier_nodes"):
            assert req in state, f"Graph view payload missing key {req!r}."
    elif state_view == "table":
        for req in ("headers", "rows", "active_cells"):
            assert req in state, f"Table view payload missing key {req!r}."
    elif state_view == "structure":
        for req in ("struct_type", "items", "pointers", "active_indices"):
            assert req in state, f"Structure view payload missing key {req!r}."


def assert_valid_run_result(
    key: str,
    spec: Algorithm,
    *,
    values: list[int] | None = None,
    target: int | None = None,
    trace_limit: int = 500,
    grid=None,
    graph=None,
    text=None,
    pattern=None,
    dataset=None,
    params=None,
) -> dict:
    """Run an algorithm and verify JSON safety, trace bounds, line numbers, and view state schema."""
    run = run_algorithm(
        key,
        values=values,
        target=target,
        trace_limit=trace_limit,
        grid=grid,
        graph=graph,
        text=text,
        pattern=pattern,
        dataset=dataset,
        params=params,
    )
    assert EXPECTED_RESULT_KEYS.issubset(run), f"{key} result missing required keys."
    assert run["algorithm"] == key
    assert run["title"] == spec.title
    assert run["category"] == spec.category
    assert run["view"] == spec.view

    events = run["events"]
    assert len(events) >= 2, f"{key} emitted fewer than 2 events (start + complete)."
    assert len(events) <= trace_limit + 1, f"{key} exceeded trace_limit + 1."
    assert events[0]["kind"] == "start", f"{key} first event must be 'start'."
    assert events[-1]["kind"] == "complete", f"{key} final event must be 'complete'."

    max_line = len(spec.pseudocode)
    for event in events:
        assert 0 <= event["line"] <= max_line, f"{key} emitted out-of-range line {event['line']} (max {max_line})."
        assert all(0 <= idx < len(event["array"]) for idx in event["active"]), (
            f"{key} emitted out-of-bounds active index {event['active']} for array length {len(event['array'])}."
        )
        assert_view_payload(spec.view, event["state"])

    # Verify the full trace serializes cleanly to strict JSON (no NaN/Infinity/sets).
    json.dumps(run, allow_nan=False)
    return run
