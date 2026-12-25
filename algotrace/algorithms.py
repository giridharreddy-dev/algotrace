"""Unified algorithm registry and deterministic trace dispatcher."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from itertools import pairwise

from .ai_search import (
    AI_RUNNERS,
    ai_definitions,
    grid_preset,
    initial_grid_state,
    validate_grid,
)
from .ai_suite import AI_SUITE_CATALOG, AI_SUITE_RUNNERS
from .core import (
    CATEGORIES,
    CATEGORY_LABELS,
    MAX_ABSOLUTE_VALUE,
    MAX_BODY,
    MAX_ITEMS,
    MAX_TRACE_LIMIT,
    VALID_CATEGORIES,
    Algorithm,
    Recorder,
    validate_dataset,
    validate_graph,
    validate_params,
    validate_text_pair,
    validate_values,
)
from .design_techniques import DESIGN_CATALOG, DESIGN_RUNNERS
from .dsa_linear import DSA_LINEAR_CATALOG, DSA_LINEAR_RUNNERS
from .extra import EXTRA_RUNNERS, definitions
from .ml_suite import ML_SUITE_CATALOG, ML_SUITE_RUNNERS
from .sec_net_cs import SEC_NET_CS_CATALOG, SEC_NET_CS_RUNNERS
from .trees_graphs import TREES_GRAPHS_CATALOG, TREES_GRAPHS_RUNNERS

__all__ = [
    "CATALOG",
    "CATEGORIES",
    "CATEGORY_LABELS",
    "MAX_ABSOLUTE_VALUE",
    "MAX_BODY",
    "MAX_ITEMS",
    "RUNNERS",
    "VALID_CATEGORIES",
    "Algorithm",
    "Recorder",
    "compare_sorts",
    "register_module",
    "run_algorithm",
    "validate_values",
]

CATALOG: dict[str, Algorithm] = {
    "linear": Algorithm(
        "Linear search",
        "search",
        "O(1)",
        "O(n)",
        "O(n)",
        "O(1)",
        "Works on unsorted data. Returns the first matching index, or -1.",
        ("for each index i:", "    compare values[i] with target", "    if equal: return i", "return -1"),
        tags=("searching", "unsorted"),
    ),
    "binary": Algorithm(
        "Binary search",
        "search",
        "O(1)",
        "O(log n)",
        "O(log n)",
        "O(1)",
        "Requires ascending input. Returns one matching index; duplicates need not return the first. Sorting cost is not included.",
        (
            "low = 0; high = length - 1",
            "while low <= high:",
            "    mid = (low + high) // 2",
            "    compare values[mid] with target",
            "    if equal: return mid",
            "    if smaller: low = mid + 1",
            "    otherwise: high = mid - 1",
            "return -1",
        ),
        sorted_input=True,
        prerequisites=("Ascending sorted array",),
        tags=("searching", "divide-and-conquer"),
    ),
    "bubble": Algorithm(
        "Bubble sort",
        "sort",
        "O(n)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        "Adjacent swaps move the largest remaining value right. An unchanged pass stops early. Stable.",
        (
            "for end from length - 1 down to 1:",
            "    changed = false",
            "    for i from 0 to end - 1:",
            "        compare values[i] and values[i + 1]",
            "        if out of order: swap; changed = true",
            "    if unchanged: stop",
        ),
        tags=("sorting", "stable"),
    ),
    "insertion": Algorithm(
        "Insertion sort",
        "sort",
        "O(n)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        "Insert each value into a sorted prefix. Good for small or nearly sorted inputs. Stable.",
        (
            "for i from 1 to length - 1:",
            "    key = values[i]; j = i - 1",
            "    while j >= 0 and values[j] > key:",
            "        values[j + 1] = values[j]; j -= 1",
            "    values[j + 1] = key",
        ),
        tags=("sorting", "stable"),
    ),
    "selection": Algorithm(
        "Selection sort",
        "sort",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        "Find the smallest remaining value, then put it at the front. This swap-based implementation is not stable.",
        (
            "for start from 0 to length - 2:",
            "    minimum = start",
            "    for i from start + 1 to length - 1:",
            "        if values[i] < values[minimum]: minimum = i",
            "    if minimum differs: swap with start",
        ),
        tags=("sorting",),
    ),
    "merge": Algorithm(
        "Merge sort",
        "sort",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Recursively split and merge sorted halves. Stable. Auxiliary copies and the call stack are omitted from the main-array write counter.",
        (
            "sort(low, high):",
            "    if interval has at most one value: return",
            "    mid = (low + high) // 2",
            "    sort(low, mid); sort(mid, high)",
            "    copy both sorted halves",
            "    compare fronts; write smaller to values",
            "    write any remaining values",
        ),
        tags=("sorting", "divide-and-conquer", "stable"),
    ),
}


def linear(rec: Recorder, target: int):
    for i, value in enumerate(rec.values):
        if rec.compare(value, target, (i,), 2) == 0:
            rec.event("found", f"First match at index {i}.", 3, (i,))
            return i
    return -1


def binary(rec: Recorder, target: int):
    low, high = 0, len(rec.values) - 1
    while low <= high:
        mid = (low + high) // 2
        rec.event("window", f"Search indices {low} through {high}; midpoint {mid}.", 3, (mid,), [low, high])
        relation = rec.compare(rec.values[mid], target, (mid,), 4)
        if relation == 0:
            rec.event("found", f"Match at index {mid}.", 5, (mid,))
            return mid
        if relation < 0:
            low = mid + 1
            rec.event("window", "Discard the midpoint and everything to its left.", 6, (), [low, high])
        else:
            high = mid - 1
            rec.event("window", "Discard the midpoint and everything to its right.", 7, (), [low, high])
    return -1


def bubble(rec: Recorder, _):
    for end in range(len(rec.values) - 1, 0, -1):
        changed = False
        for i in range(end):
            if rec.compare(rec.values[i], rec.values[i + 1], (i, i + 1), 4) > 0:
                rec.swap(i, i + 1, 5)
                changed = True
        rec.event("pass", f"Pass complete. Position {end} is settled.", 6, (end,))
        if not changed:
            break
    return rec.values.copy()


def insertion(rec: Recorder, _):
    for i in range(1, len(rec.values)):
        key, j = rec.values[i], i - 1
        rec.event("key", f"Hold key {key}; insert it into the prefix.", 2, (i,))
        while j >= 0 and rec.compare(rec.values[j], key, (j,), 3) > 0:
            rec.write(j + 1, rec.values[j], 4)
            j -= 1
        rec.write(j + 1, key, 5)
    return rec.values.copy()


def selection(rec: Recorder, _):
    for start in range(len(rec.values) - 1):
        minimum = start
        for i in range(start + 1, len(rec.values)):
            if rec.compare(rec.values[i], rec.values[minimum], (i, minimum), 4) < 0:
                minimum = i
        if minimum != start:
            rec.swap(start, minimum, 5)
        rec.event("pass", f"Sorted prefix now ends at index {start}.", 1, (start,))
    return rec.values.copy()


def merge(rec: Recorder, _):
    def visit(low: int, high: int):
        if high - low <= 1:
            return
        mid = (low + high) // 2
        rec.event("split", f"Split [{low}, {high}) at index {mid}.", 3, (), [low, high - 1])
        visit(low, mid)
        visit(mid, high)
        left, right = rec.values[low:mid], rec.values[mid:high]
        i = j = 0
        k = low
        while i < len(left) and j < len(right):
            if rec.compare(left[i], right[j], (), 6) <= 0:
                rec.write(k, left[i], 6)
                i += 1
            else:
                rec.write(k, right[j], 6)
                j += 1
            k += 1
        for value in left[i:] + right[j:]:
            rec.write(k, value, 7)
            k += 1
        rec.event("merge", f"Merged sorted interval [{low}, {high}).", 6, (), [low, high - 1])

    visit(0, len(rec.values))
    return rec.values.copy()


RUNNERS: dict[str, Callable] = {
    "linear": linear,
    "binary": binary,
    "bubble": bubble,
    "insertion": insertion,
    "selection": selection,
    "merge": merge,
}


def register_module(catalog_entries: dict[str, Algorithm], runner_entries: dict[str, Callable]):
    for key in catalog_entries:
        if key in CATALOG:
            raise ValueError(f"Duplicate algorithm identifier: {key}")
    CATALOG.update(catalog_entries)
    RUNNERS.update(runner_entries)


register_module(definitions(Algorithm), EXTRA_RUNNERS)
register_module(ai_definitions(Algorithm), AI_RUNNERS)
register_module(DSA_LINEAR_CATALOG, DSA_LINEAR_RUNNERS)
register_module(TREES_GRAPHS_CATALOG, TREES_GRAPHS_RUNNERS)
register_module(DESIGN_CATALOG, DESIGN_RUNNERS)
register_module(AI_SUITE_CATALOG, AI_SUITE_RUNNERS)
register_module(ML_SUITE_CATALOG, ML_SUITE_RUNNERS)
register_module(SEC_NET_CS_CATALOG, SEC_NET_CS_RUNNERS)


def run_algorithm(
    name: str,
    values: object = None,
    target=None,
    trace_limit: int = 500,
    grid=None,
    *,
    graph=None,
    text=None,
    pattern=None,
    dataset=None,
    params=None,
) -> dict:
    if not isinstance(name, str) or name not in CATALOG:
        raise ValueError("Choose a supported algorithm.")
    if type(trace_limit) is not int or not 1 <= trace_limit <= MAX_TRACE_LIMIT:
        raise ValueError(f"Trace limit must be an integer from 1 to {MAX_TRACE_LIMIT}.")
    spec = CATALOG[name]

    if spec.input_mode == "grid" or (spec.category == "ai" and spec.input_mode == "array" and spec.view == "array"):
        clean = [] if values is None else validate_values(values)
        if grid is None:
            default_grid = (spec.defaults or {}).get("grid", "trap")
            clean_grid = grid_preset(default_grid) if isinstance(default_grid, str) else validate_grid(default_grid)
        elif isinstance(grid, str):
            clean_grid = grid_preset(grid)
        else:
            clean_grid = validate_grid(grid)
        flat = [cell for row in clean_grid["cells"] for cell in row]
        rec = Recorder(flat, trace_limit, initial_grid_state(clean_grid))
        result = RUNNERS[name](rec, clean_grid)
        if isinstance(result, dict) and "found" in result:
            if result["found"]:
                message = f"Goal reached in {result['steps']} step(s) with cost {result['cost']} ({result['expanded']} expanded)."
            elif result.get("reason") == "local_minimum":
                message = f"Stopped at local minimum {result['stuck_at']} after {result['expanded']} expanded node(s)."
            else:
                message = f"No path to goal ({result['expanded']} node(s) explored)."
        else:
            message = "Complete. Inspect the grid trace."
        rec.event("complete", message, 0, force=True)
        return {
            "algorithm": name,
            "title": spec.title,
            "category": spec.category,
            "view": spec.view,
            "input": clean,
            "grid": clean_grid,
            "target": None,
            "result": result,
            "counts": rec.counts,
            "events": rec.events,
            "total_events": rec.total_events,
            "omitted_events": rec.total_events - len(rec.events),
            "counting_note": "Comparisons count explicit score/cost comparisons, not frontier queue operations or neighbor checks. Expanded counts distinct popped states.",
        }

    if spec.input_mode != "array":
        defaults = deepcopy(spec.defaults or {})
        clean = validate_values(defaults.get("values", []) if values is None else values)
        if target is None and spec.parameter is not None:
            target = spec.parameter_default
        elif (spec.parameter is not None or spec.category == "search") and (
            type(target) is not int or abs(target) > MAX_ABSOLUTE_VALUE
        ):
            raise ValueError(f"{spec.parameter or 'Search target'} needs an integer between -1000000 and 1000000.")

        clean_graph = (
            validate_graph(graph if graph is not None else defaults.get("graph", {"nodes": [], "edges": []}))
            if spec.input_mode == "graph" or graph is not None
            else None
        )
        raw_text = defaults.get("text", "") if text is None else text
        raw_pattern = defaults.get("pattern", "") if pattern is None else pattern
        clean_text, clean_pattern = (
            validate_text_pair(raw_text, raw_pattern)
            if spec.input_mode == "text_pair" or text is not None or pattern is not None
            else ("", "")
        )
        clean_dataset = (
            validate_dataset(dataset if dataset is not None else defaults.get("dataset", []))
            if spec.input_mode == "dataset" or dataset is not None
            else []
        )
        user_params = validate_params(params)
        merged_params = deepcopy(defaults.get("params", {}))
        merged_params.update(user_params)
        if target is not None:
            merged_params.setdefault("target", target)

        config = {
            "values": clean,
            "target": target,
            "graph": clean_graph,
            "text": clean_text,
            "pattern": clean_pattern,
            "dataset": clean_dataset,
            "params": merged_params,
            "raw_params": user_params,
            "has_text": text is not None,
            "has_pattern": pattern is not None,
        }
        initial_state = (
            {
                "view": "graph",
                "nodes": deepcopy(clean_graph["nodes"]),
                "edges": deepcopy(clean_graph["edges"]),
                "directed": clean_graph["directed"],
                "weighted": any(edge.get("weight", 1) != 1 for edge in clean_graph["edges"]),
                "active_nodes": [],
                "active_edges": [],
                "visited_nodes": [],
                "frontier_nodes": [],
                **({"positions": deepcopy(clean_graph["positions"])} if "positions" in clean_graph else {}),
            }
            if spec.view == "graph" and clean_graph is not None
            else None
        )
        rec = Recorder(clean, trace_limit, initial_state)
        result = RUNNERS[name](rec, config)
        rec.event("complete", "Complete. Inspect the result and step trace.", 0, force=True)
        return {
            "algorithm": name,
            "title": spec.title,
            "category": spec.category,
            "view": spec.view,
            "input": clean,
            "target": target,
            "result": result,
            "counts": rec.counts,
            "events": rec.events,
            "total_events": rec.total_events,
            "omitted_events": rec.total_events - len(rec.events),
            "counting_note": "Operation counts capture explicit domain steps within bounded educational limits; trace snapshots are capped cleanly.",
        }

    # Standard array-mode runners (preserving 100% legacy signature & exact messages)
    defaults = deepcopy(spec.defaults or {})
    used_default_values = values is None and "values" in defaults
    if values is None:
        if "values" in defaults:
            values = defaults["values"]
        else:
            raise ValueError("Values must be a list of integers.")
    clean = validate_values(values)
    if (
        target is None
        and (used_default_values or name in ("difference_array", "dutch_national_flag"))
        and spec.parameter_default is not None
    ):
        target = spec.parameter_default
    if (spec.category == "search" or spec.parameter) and (type(target) is not int or abs(target) > MAX_ABSOLUTE_VALUE):
        raise ValueError(f"{spec.parameter or 'Search target'} needs an integer between -1000000 and 1000000.")
    if spec.sorted_input and any(a > b for a, b in pairwise(clean)):
        raise ValueError(f"{spec.title} requires ascending input. Use 'Sort input' first; sorting is a separate operation.")
    if name == "sliding_window" and not 1 <= target <= len(clean):
        raise ValueError("Window size must be from 1 to the input length; empty input has no valid window.")
    if name in ("counting", "pigeonhole") and clean and max(clean) - min(clean) > 4095:
        raise ValueError(
            f"{spec.title} supports a value range of at most 4096 (maximum - minimum + 1). Choose another sort for wide ranges."
        )
    rec = Recorder(clean, trace_limit)
    result = RUNNERS[name](rec, target)
    message = (
        (f"Search complete: index {result}." if result != -1 else "Target not found.")
        if spec.category == "search"
        else "Complete. The array is sorted."
        if spec.category == "sort"
        else "Complete. Inspect the result and working state."
    )
    rec.event("complete", message, 0, force=True)
    return {
        "algorithm": name,
        "title": spec.title,
        "category": spec.category,
        "view": spec.view,
        "input": clean,
        "target": target if spec.category == "search" or spec.parameter else None,
        "result": result,
        "counts": rec.counts,
        "events": rec.events,
        "total_events": rec.total_events,
        "omitted_events": rec.total_events - len(rec.events),
        "counting_note": "Comparisons count explicit key comparisons, not loop checks, arithmetic or hash lookups. Swaps count as two main-array writes. Auxiliary updates and tracing memory are excluded from these counters. Complexity excludes trace storage.",
    }


def compare_sorts(values: object) -> list[dict]:
    clean = validate_values(values)
    results = []
    for name, spec in CATALOG.items():
        if spec.category != "sort" or spec.view != "array":
            continue
        try:
            run = run_algorithm(name, clean, trace_limit=1)
            results.append({key: run[key] for key in ("algorithm", "title", "result", "counts")} | {"family": spec.family})
        except ValueError as error:
            results.append({"algorithm": name, "title": spec.title, "family": spec.family, "skipped": str(error)})
    return results
