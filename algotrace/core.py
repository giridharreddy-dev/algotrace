"""Frozen core types, Recorder protocol, strict bounds validators, and category schema.

All algorithm modules MUST import Algorithm, Recorder, and validators from this module
and use Python standard library modules only for full CLI and Pyodide compatibility.
"""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass

MAX_ITEMS = 128
MAX_ABSOLUTE_VALUE = 1_000_000
MAX_GRAPH_NODES = 16
MAX_GRAPH_EDGES = 64
MAX_EDGE_WEIGHT = 10_000
MAX_MATRIX_CELLS = 400
MAX_DATASET_ROWS = 48
MAX_DATASET_COLS = 12
MAX_TEXT_LEN = 128
MAX_PARAMS_KEYS = 24
MAX_ITERATIONS = 5_000
MAX_TRACE_LIMIT = 1_000
MAX_BODY = 65_536

CATEGORIES: tuple[tuple[str, str], ...] = (
    ("sort", "Sorting"),
    ("search", "Searching"),
    ("array", "Arrays"),
    ("list_stack_queue", "Linked Lists, Stacks & Queues"),
    ("tree_heap", "Trees & Heaps"),
    ("graph_tsp", "Graphs & TSP"),
    ("design", "Design Techniques"),
    ("ai", "AI Search & Logic"),
    ("ml", "Machine Learning"),
    ("crypto_math", "Cryptography & Number Theory"),
    ("network", "Computer Networks"),
    ("string", "String Matching"),
    ("os_geometry", "OS, Geometry & Systems"),
)

CATEGORY_LABELS: dict[str, str] = dict(CATEGORIES)
VALID_CATEGORIES: frozenset[str] = frozenset(CATEGORY_LABELS)
VALID_VIEWS: frozenset[str] = frozenset({"array", "grid", "graph", "table", "structure"})
VALID_INPUT_MODES: frozenset[str] = frozenset({"array", "grid", "graph", "text_pair", "dataset", "params"})


@dataclass(frozen=True)
class Algorithm:
    """Immutable descriptor and UI contract for every traceable algorithm."""

    title: str
    category: str
    best: str
    average: str
    worst: str
    space: str
    note: str
    pseudocode: tuple[str, ...]
    parameter: str | None = None
    parameter_default: int = 15
    sorted_input: bool = False
    family: str = "comparison"
    view: str = "array"
    input_mode: str = "array"
    defaults: dict | None = None
    prerequisites: tuple[str, ...] = ()
    educational_disclaimer: str = ""
    tags: tuple[str, ...] = ()


def _is_clean_int(value: object) -> bool:
    return type(value) is int


def _is_finite_number(value: object) -> bool:
    if type(value) is int:
        return True
    if type(value) is float:
        return math.isfinite(value)
    return False


def validate_values(values: object) -> list[int]:
    if not isinstance(values, list):
        raise ValueError("Values must be a list of integers.")
    if len(values) > MAX_ITEMS:
        raise ValueError(f"Use at most {MAX_ITEMS} values.")
    if any(not _is_clean_int(value) or abs(value) > MAX_ABSOLUTE_VALUE for value in values):
        raise ValueError(f"Each value must be an integer from {-MAX_ABSOLUTE_VALUE} to {MAX_ABSOLUTE_VALUE}.")
    return values.copy()


def validate_graph(graph: object) -> dict:
    if not isinstance(graph, dict):
        raise ValueError("Graph specification must be a JSON object.")
    raw_nodes = graph.get("nodes")
    raw_edges = graph.get("edges", [])
    if not isinstance(raw_nodes, list) or len(raw_nodes) > MAX_GRAPH_NODES:
        raise ValueError(f"Graph nodes must be a list of at most {MAX_GRAPH_NODES} vertices.")
    nodes: list[str] = []
    seen_nodes: set[str] = set()
    for node in raw_nodes:
        raw_id = node.get("id") if isinstance(node, dict) else node
        if raw_id is None or isinstance(raw_id, bool) or not isinstance(raw_id, (str, int)):
            raise ValueError("Each graph vertex must be a string or integer identifier.")
        label = str(raw_id).strip()
        if not label or len(label) > 24 or label in seen_nodes:
            raise ValueError("Each graph vertex must have a unique non-empty identifier (<= 24 chars).")
        seen_nodes.add(label)
        nodes.append(label)

    if not isinstance(raw_edges, list) or len(raw_edges) > MAX_GRAPH_EDGES:
        raise ValueError(f"Graph edges must be a list of at most {MAX_GRAPH_EDGES} edges.")

    edges: list[dict] = []
    for edge in raw_edges:
        if isinstance(edge, dict):
            raw_u = edge.get("from") if edge.get("from") is not None else edge.get("u")
            raw_v = edge.get("to") if edge.get("to") is not None else edge.get("v")
            w = edge.get("weight", 1)
        elif isinstance(edge, (list, tuple)) and len(edge) in (2, 3):
            raw_u, raw_v = edge[0], edge[1]
            w = edge[2] if len(edge) == 3 else 1
        else:
            raise ValueError("Each graph edge must be [u, v], [u, v, weight], or {from, to, weight}.")
        if (
            raw_u is None
            or raw_v is None
            or isinstance(raw_u, bool)
            or isinstance(raw_v, bool)
            or not isinstance(raw_u, (str, int))
            or not isinstance(raw_v, (str, int))
        ):
            raise ValueError("Graph edge endpoints must be valid vertex identifiers.")
        u = str(raw_u).strip()
        v = str(raw_v).strip()
        if u not in seen_nodes or v not in seen_nodes:
            raise ValueError(f"Edge ({u}, {v}) references an unknown vertex.")
        if not _is_finite_number(w) or abs(w) > MAX_EDGE_WEIGHT:
            raise ValueError(f"Edge weight must be finite and within [-{MAX_EDGE_WEIGHT}, {MAX_EDGE_WEIGHT}].")
        edges.append({"u": u, "v": v, "weight": w})

    directed = bool(graph.get("directed", False))
    start = graph.get("start", nodes[0] if nodes else None)
    goal = graph.get("goal", nodes[-1] if nodes else None)
    if start is not None:
        if isinstance(start, bool) or not isinstance(start, (str, int)):
            raise ValueError("Graph start vertex must be a valid vertex identifier.")
        start = str(start).strip()
        if start not in seen_nodes:
            raise ValueError("Graph start vertex is not in nodes.")
    if goal is not None:
        if isinstance(goal, bool) or not isinstance(goal, (str, int)):
            raise ValueError("Graph goal vertex must be a valid vertex identifier.")
        goal = str(goal).strip()
        if goal not in seen_nodes:
            raise ValueError("Graph goal vertex is not in nodes.")

    result = {
        "nodes": nodes,
        "edges": edges,
        "directed": directed,
        "start": start,
        "goal": goal,
    }
    if "positions" in graph and isinstance(graph["positions"], dict):
        pos_clean = {}
        for k, pt in graph["positions"].items():
            if k in seen_nodes and isinstance(pt, (list, tuple)) and len(pt) == 2 and all(_is_finite_number(c) for c in pt):
                if any(abs(c) > MAX_ABSOLUTE_VALUE * 1000 for c in pt):
                    raise ValueError("Graph position coordinates exceed safe range.")
                pos_clean[k] = [float(pt[0]), float(pt[1])]
        if pos_clean:
            result["positions"] = pos_clean
    return result


def validate_text_pair(text: object, pattern: object = None) -> tuple[str, str]:
    if not isinstance(text, str):
        raise ValueError("Input text must be a string.")
    if len(text) > MAX_TEXT_LEN:
        raise ValueError(f"Input text must be at most {MAX_TEXT_LEN} characters.")
    if pattern is None:
        clean_pattern = ""
    elif isinstance(pattern, str):
        if len(pattern) > MAX_TEXT_LEN:
            raise ValueError(f"Pattern or key must be at most {MAX_TEXT_LEN} characters.")
        clean_pattern = pattern
    else:
        raise ValueError("Pattern or key must be a string.")
    return text, clean_pattern


def _clean_json_value(val: object, depth: int = 0) -> object:
    if depth > 4:
        raise ValueError("Nested dataset or parameter structure is too deep.")
    if val is None or isinstance(val, (bool, str)):
        if isinstance(val, str) and len(val) > MAX_TEXT_LEN:
            raise ValueError(f"String parameter exceeds {MAX_TEXT_LEN} characters.")
        return val
    if type(val) is int:
        if abs(val) > MAX_ABSOLUTE_VALUE * 1000:
            raise ValueError("Integer parameter exceeds safe range.")
        return val
    if type(val) is float:
        if not math.isfinite(val) or abs(val) > MAX_ABSOLUTE_VALUE * 1000:
            raise ValueError("Numeric parameter must be finite and within safe range.")
        return val
    if isinstance(val, (list, tuple)):
        if len(val) > MAX_ITEMS:
            raise ValueError(f"Sequence parameter length exceeds {MAX_ITEMS}.")
        return [_clean_json_value(item, depth + 1) for item in val]
    if isinstance(val, dict):
        if len(val) > MAX_PARAMS_KEYS:
            raise ValueError(f"Object parameter exceeds {MAX_PARAMS_KEYS} keys.")
        clean_dict: dict[str, object] = {}
        for k, v in val.items():
            key_str = str(k)
            if len(key_str) > 48:
                raise ValueError("Parameter key exceeds 48 characters.")
            clean_dict[key_str] = _clean_json_value(v, depth + 1)
        return clean_dict
    raise ValueError("Unsupported parameter value type.")


def validate_dataset(dataset: object) -> list:
    if not isinstance(dataset, list):
        raise ValueError("Dataset must be a list of records or rows.")
    if len(dataset) > MAX_DATASET_ROWS:
        raise ValueError(f"Dataset must have at most {MAX_DATASET_ROWS} rows.")
    clean = []
    for row in dataset:
        if isinstance(row, dict):
            if len(row) > MAX_DATASET_COLS:
                raise ValueError(f"Each dataset record may have at most {MAX_DATASET_COLS} fields.")
            clean.append(_clean_json_value(row))
        elif isinstance(row, (list, tuple)):
            if len(row) > MAX_DATASET_COLS:
                raise ValueError(f"Each dataset row may have at most {MAX_DATASET_COLS} columns.")
            clean.append(_clean_json_value(list(row)))
        else:
            clean.append(_clean_json_value(row))
    return clean


def validate_params(params: object) -> dict:
    if params is None:
        return {}
    if not isinstance(params, dict):
        raise ValueError("Parameters must be a JSON object.")
    if len(params) > MAX_PARAMS_KEYS:
        raise ValueError(f"Provide at most {MAX_PARAMS_KEYS} parameter keys.")
    return _clean_json_value(params)


class Recorder:
    """Bounded deterministic trace recorder shared by every AlgoTrace runner."""

    def __init__(self, values: list[int], limit: int, initial_state: dict | None = None):
        self.values = values.copy()
        self.events: list[dict] = []
        self.limit = limit
        self.counts = {"comparisons": 0, "swaps": 0, "writes": 0}
        self.total_events = 0
        self.iterations = 0
        self.state: dict = deepcopy(initial_state) if initial_state is not None else {}
        self.event("start", "Input ready. No operations yet.", 0)

    def step(self, max_steps: int = MAX_ITERATIONS) -> int:
        self.iterations += 1
        if self.iterations > max_steps:
            raise ValueError(f"Iteration limit ({max_steps}) exceeded; use a smaller input.")
        return self.iterations

    def event(
        self,
        kind: str,
        message: str,
        line: int,
        active=(),
        window=None,
        force=False,
        state=None,
        *,
        _clone_state: bool = True,
    ):
        if state is not None:
            self.state = state
        self.total_events += 1
        if len(self.events) < self.limit or force:
            state_snapshot = deepcopy(self.state) if _clone_state else self.state
            self.events.append(
                {
                    "kind": kind,
                    "message": message,
                    "line": line,
                    "array": self.values.copy(),
                    "active": list(active),
                    "window": window,
                    "counts": self.counts.copy(),
                    "sequence": self.total_events,
                    "state": state_snapshot,
                }
            )

    def compare(self, left: int | float, right: int | float, indices: tuple[int, ...], line: int) -> int:
        self.counts["comparisons"] += 1
        result = (left > right) - (left < right)
        symbol = "=" if result == 0 else "<" if result < 0 else ">"
        self.event("compare", f"Compare {left} {symbol} {right}.", line, indices)
        return result

    def swap(self, a: int, b: int, line: int):
        self.values[a], self.values[b] = self.values[b], self.values[a]
        self.counts["swaps"] += 1
        self.counts["writes"] += 2
        self.event("swap", f"Swap positions {a} and {b}.", line, (a, b))

    def write(self, index: int, value: int, line: int):
        self.values[index] = value
        self.counts["writes"] += 1
        self.event("write", f"Write {value} at position {index}.", line, (index,))

    def emit_graph(
        self,
        kind: str,
        message: str,
        line: int,
        nodes: list[dict | str],
        edges: list[dict],
        *,
        directed: bool = False,
        weighted: bool = False,
        active_nodes=(),
        active_edges=(),
        visited_nodes=(),
        frontier_nodes=(),
        colors: dict | None = None,
        extra: dict | None = None,
        work_steps: int = 0,
    ):
        if work_steps:
            self.counts["comparisons"] += work_steps
        payload: dict = {
            "view": "graph",
            "nodes": deepcopy(nodes),
            "edges": deepcopy(edges),
            "directed": bool(directed),
            "weighted": bool(weighted),
            "active_nodes": list(active_nodes),
            "active_edges": [list(edge) for edge in active_edges],
            "visited_nodes": list(visited_nodes),
            "frontier_nodes": list(frontier_nodes),
        }
        if colors is not None:
            payload["colors"] = dict(colors)
        if extra:
            payload.update(deepcopy(extra))
        self.event(kind, message, line, state=payload, _clone_state=False)

    def emit_table(
        self,
        kind: str,
        message: str,
        line: int,
        headers: list[str],
        rows: list[list],
        *,
        row_labels: list[str] | None = None,
        active_cells=(),
        extra: dict | None = None,
        writes: int = 0,
        comparisons: int = 0,
    ):
        if comparisons:
            self.counts["comparisons"] += comparisons
        if writes:
            self.counts["writes"] += writes
        payload: dict = {
            "view": "table",
            "headers": list(headers),
            "rows": deepcopy(rows),
            "active_cells": [[int(r), int(c)] for r, c in active_cells],
        }
        if row_labels is not None:
            payload["row_labels"] = list(row_labels)
        if extra:
            payload.update(deepcopy(extra))
        self.event(kind, message, line, state=payload, _clone_state=False)

    def emit_structure(
        self,
        kind: str,
        message: str,
        line: int,
        struct_type: str,
        items: list,
        *,
        pointers: dict | None = None,
        active_indices=(),
        extra: dict | None = None,
        writes: int = 0,
        comparisons: int = 0,
    ):
        if comparisons:
            self.counts["comparisons"] += comparisons
        if writes:
            self.counts["writes"] += writes
        payload: dict = {
            "view": "structure",
            "struct_type": struct_type,
            "items": deepcopy(items),
            "pointers": deepcopy(pointers) if pointers is not None else {},
            "active_indices": list(active_indices),
        }
        if extra:
            payload.update(deepcopy(extra))
        self.event(kind, message, line, state=payload, _clone_state=False)
