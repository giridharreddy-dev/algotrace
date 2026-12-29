"""Release-candidate stress benchmark measuring runtime, peak memory, and JSON payload size
across all 401 algorithms at maximum core.py input limits.
"""

from __future__ import annotations

import json
import random
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _ensure_root() -> None:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))


def build_max_graph(directed: bool = True) -> dict:
    _ensure_root()
    from algotrace.core import MAX_GRAPH_EDGES, MAX_GRAPH_NODES
    nodes = [f"N{i}" for i in range(MAX_GRAPH_NODES)]
    edges = []
    # Ring backbone plus dense deterministic chords up to MAX_GRAPH_EDGES=64
    for i in range(MAX_GRAPH_NODES):
        edges.append([nodes[i], nodes[(i + 1) % MAX_GRAPH_NODES], (i % 7) + 1])
    step = 2
    while len(edges) < MAX_GRAPH_EDGES and step < MAX_GRAPH_NODES:
        for i in range(MAX_GRAPH_NODES):
            if len(edges) >= MAX_GRAPH_EDGES:
                break
            j = (i + step) % MAX_GRAPH_NODES
            if i != j:
                edges.append([nodes[i], nodes[j], ((i + j) % 9) + 1])
        step += 1
    return {
        "nodes": nodes,
        "edges": edges,
        "directed": directed,
        "start": nodes[0],
        "goal": nodes[-1],
    }


def build_max_dataset() -> list[list[float]]:
    _ensure_root()
    from algotrace.core import MAX_DATASET_ROWS

    rng = random.Random(2026)
    return [[round(rng.uniform(-5.0, 5.0), 3) for _ in range(11)] + [i % 2] for i in range(MAX_DATASET_ROWS)]


def build_max_grid() -> dict:
    rows, cols = 10, 12  # 120 <= MAX_GRID_CELLS=128
    cells = [[0 for _ in range(cols)] for _ in range(rows)]
    for r in range(1, rows - 1):
        if r % 2 == 1:
            cells[r][cols // 2] = -1
    return {"rows": rows, "cols": cols, "start": [0, 0], "goal": [rows - 1, cols - 1], "cells": cells}


def main() -> int:
    _ensure_root()
    from algotrace.algorithms import CATALOG, run_algorithm
    from algotrace.core import (
        MAX_DATASET_ROWS,
        MAX_ITEMS,
        MAX_TEXT_LEN,
        MAX_TRACE_LIMIT,
    )

    rng = random.Random(77)
    max_unsorted = [rng.randint(-500, 500) for _ in range(MAX_ITEMS)]
    max_sorted = sorted(max_unsorted)
    max_graph_dir = build_max_graph(directed=True)
    max_graph_undir = build_max_graph(directed=False)
    max_text = ("ABCABDABACDABABC" * 8)[:MAX_TEXT_LEN]
    max_pat = ("ABABC" * 4)[:20]
    max_dataset = build_max_dataset()
    max_grid = build_max_grid()

    results = []
    tracemalloc.start()
    total_count = len(CATALOG)
    for idx, (key, spec) in enumerate(CATALOG.items(), 1):
        print(f"[{idx}/{total_count}] {key}", flush=True)
        kwargs: dict = {"trace_limit": MAX_TRACE_LIMIT}
        if spec.input_mode == "grid" or (spec.category == "ai" and spec.view == "array"):
            values = []
            target = None
            kwargs["grid"] = max_grid
        elif spec.input_mode == "graph":
            values = []
            target = spec.parameter_default if spec.parameter is not None else None
            default_directed = bool((spec.defaults or {}).get("graph", {}).get("directed", False))
            kwargs["graph"] = max_graph_dir if default_directed else max_graph_undir
        elif spec.input_mode == "text_pair":
            values = []
            target = spec.parameter_default if spec.parameter is not None else None
            # Preserve algorithm-specific dataset defaults if cipher requires specific key shape, stress text length up to 128
            default_pat = str((spec.defaults or {}).get("pattern", max_pat))
            kwargs["text"] = max_text
            kwargs["pattern"] = default_pat or max_pat
        elif spec.input_mode == "dataset":
            values = []
            target = spec.parameter_default if spec.parameter is not None else None
            # Preserve dict-schema datasets for symbolic learners like Find-S / ID3
            def_ds = (spec.defaults or {}).get("dataset", [])
            if def_ds and isinstance(def_ds[0], dict):
                # Tile cleanly up to MAX_DATASET_ROWS=48
                kwargs["dataset"] = [def_ds[i % len(def_ds)] for i in range(MAX_DATASET_ROWS)]
            else:
                kwargs["dataset"] = max_dataset
        elif spec.input_mode == "params":
            values = []
            target = spec.parameter_default if spec.parameter is not None else None
        else:
            values = max_sorted if spec.sorted_input else max_unsorted
            target = values[len(values) // 2] if spec.category == "search" else spec.parameter_default if spec.parameter is not None else None

        tracemalloc.reset_peak()
        t0 = time.perf_counter()
        status = "ok"
        error_msg = ""
        payload_bytes = 0
        events_count = 0
        total_events = 0
        try:
            out = run_algorithm(key, values=values, target=target, **kwargs)
            payload_bytes = len(json.dumps(out, allow_nan=False).encode("utf-8"))
            events_count = len(out["events"])
            total_events = out["total_events"]
        except ValueError as err:
            status = "value_error"
            error_msg = str(err)
        except Exception as err:
            status = f"crash:{type(err).__name__}"
            error_msg = str(err)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        results.append(
            {
                "key": key,
                "category": spec.category,
                "view": spec.view,
                "input_mode": spec.input_mode,
                "status": status,
                "elapsed_ms": round(elapsed_ms, 2),
                "peak_kb": round(peak_bytes / 1024.0, 1),
                "payload_kb": round(payload_bytes / 1024.0, 1),
                "events": events_count,
                "total_events": total_events,
                "error": error_msg,
            }
        )

    tracemalloc.stop()
    slowest = sorted(results, key=lambda r: r["elapsed_ms"], reverse=True)[:15]
    heaviest_mem = sorted(results, key=lambda r: r["peak_kb"], reverse=True)[:10]
    heaviest_json = sorted(results, key=lambda r: r["payload_kb"], reverse=True)[:10]
    failures = [r for r in results if r["status"] != "ok"]

    summary = {
        "total": len(results),
        "ok": len(results) - len(failures),
        "failures": failures,
        "top_slowest_ms": slowest,
        "top_peak_kb": heaviest_mem,
        "top_payload_kb": heaviest_json,
    }
    out_path = ROOT / "docs" / "benchmark_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Benchmarked {len(results)} algorithms: ok={summary['ok']}, non_ok={len(failures)}")
    print("Top 10 slowest (ms):", [(r["key"], r["elapsed_ms"], r["peak_kb"], r["payload_kb"]) for r in slowest[:10]])
    print("Non-ok:", [(r["key"], r["status"], r["error"]) for r in failures[:20]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
