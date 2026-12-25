"""Catalog-wide visualizer schema and renderer contract tests across all 401 algorithms."""

from __future__ import annotations

import json
import math
import unittest

from algotrace.algorithms import CATALOG, run_algorithm
from algotrace.core import MAX_TRACE_LIMIT


def _effective_input_mode(spec) -> str:
    return "grid" if spec.category == "ai" and spec.input_mode == "array" else spec.input_mode


def _effective_view(spec) -> str:
    return "grid" if spec.category == "ai" and spec.view == "array" else spec.view


def _is_finite_number(val: object) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


class CatalogRendererCompatibilityTests(unittest.TestCase):
    def test_all_401_algorithms_emit_valid_visualizer_states(self):
        self.assertEqual(len(CATALOG), 401)
        seen_views: set[str] = set()
        total_events = 0

        for key, spec in CATALOG.items():
            input_mode = _effective_input_mode(spec)
            view = _effective_view(spec)
            seen_views.add(view)

            defaults = spec.defaults or {}
            if input_mode == "array":
                if "values" in defaults:
                    values = list(defaults["values"])
                else:
                    values = [1, 2, 3, 4, 5] if spec.sorted_input else [4, 1, 3, 2, 5]
            else:
                values = []
            target = spec.parameter_default if (spec.category == "search" or spec.parameter) else None

            result = run_algorithm(key, values=values, target=target, trace_limit=MAX_TRACE_LIMIT)
            events = result["events"]
            self.assertGreaterEqual(len(events), 2, f"{key} should emit start and complete events")
            self.assertEqual(events[0]["kind"], "start", f"{key} must start with 'start'")
            self.assertEqual(events[-1]["kind"], "complete", f"{key} must end with 'complete'")
            json.dumps(result, allow_nan=False)

            if view == "grid":
                grid = result.get("grid")
                self.assertIsInstance(grid, dict, f"{key} missing grid object")
                rows, cols = grid["rows"], grid["cols"]
                self.assertGreater(rows, 0)
                self.assertGreater(cols, 0)
                self.assertEqual(len(grid["cells"]), rows)
                for row in grid["cells"]:
                    self.assertEqual(len(row), cols)
                sr, sc = grid["start"]
                gr, gc = grid["goal"]
                self.assertTrue(0 <= sr < rows and 0 <= sc < cols, f"{key} invalid grid start {grid['start']}")
                self.assertTrue(0 <= gr < rows and 0 <= gc < cols, f"{key} invalid grid goal {grid['goal']}")

            rendered_view_events = 0
            for idx, ev in enumerate(events):
                total_events += 1
                state = ev["state"]
                self.assertIsInstance(state, dict, f"{key}[{idx}] state must be a dict")
                state_view = state.get("view")
                if state_view is not None:
                    self.assertEqual(state_view, view, f"{key}[{idx}] state.view={state_view!r} != {view!r}")
                    rendered_view_events += 1

                if view == "array":
                    arr = ev["array"]
                    self.assertIsInstance(arr, list, f"{key}[{idx}] array must be list")
                    for v in arr:
                        self.assertTrue(_is_finite_number(v), f"{key}[{idx}] non-finite array value {v!r}")
                    for active_idx in ev["active"]:
                        self.assertIsInstance(active_idx, int)
                        self.assertTrue(0 <= active_idx < len(arr), f"{key}[{idx}] active index {active_idx} out of range")
                    if ev["window"] is not None:
                        self.assertEqual(len(ev["window"]), 2)

                elif view == "grid":
                    for list_key in ("open", "closed", "path"):
                        if list_key in state:
                            self.assertIsInstance(state[list_key], list, f"{key}[{idx}].{list_key} must be list")
                    if "scores" in state:
                        self.assertIsInstance(state["scores"], dict)
                        for coord_key, score_vec in state["scores"].items():
                            self.assertIsInstance(coord_key, str)
                            self.assertEqual(len(score_vec), 3)
                            self.assertTrue(all(_is_finite_number(x) for x in score_vec))

                elif view == "graph" and state_view == "graph":
                    nodes = state["nodes"]
                    edges = state["edges"]
                    self.assertIsInstance(nodes, list)
                    self.assertIsInstance(edges, list)
                    self.assertIsInstance(state["directed"], bool)
                    self.assertIsInstance(state["weighted"], bool)
                    node_ids: set[str] = set()
                    for n in nodes:
                        nid = str(n["id"]) if isinstance(n, dict) else str(n)
                        self.assertNotIn(nid, node_ids, f"{key}[{idx}] duplicate node ID {nid!r}")
                        node_ids.add(nid)
                    positions = state.get("positions")
                    if isinstance(positions, dict):
                        for nid in node_ids:
                            if nid in positions:
                                pt = positions[nid]
                                self.assertEqual(len(pt), 2, f"{key}[{idx}] position for {nid} must be 2D")
                                self.assertTrue(_is_finite_number(pt[0]) and _is_finite_number(pt[1]))
                    for edge in edges:
                        if isinstance(edge, dict):
                            u = edge.get("u", edge.get("from"))
                            v = edge.get("v", edge.get("to"))
                            self.assertIsNotNone(u)
                            self.assertIsNotNone(v)
                        else:
                            self.assertGreaterEqual(len(edge), 2)
                    for list_key in ("active_nodes", "visited_nodes", "frontier_nodes"):
                        self.assertIsInstance(state[list_key], list)
                    for ae in state["active_edges"]:
                        self.assertGreaterEqual(len(ae), 2)

                elif view == "table" and state_view == "table":
                    self.assertIsInstance(state["headers"], list)
                    self.assertIsInstance(state["rows"], list)
                    self.assertIsInstance(state["active_cells"], list)
                    for cell in state["active_cells"]:
                        self.assertEqual(len(cell), 2)
                        self.assertIsInstance(cell[0], int)
                        self.assertIsInstance(cell[1], int)
                    if "row_labels" in state and state["row_labels"] is not None:
                        self.assertIsInstance(state["row_labels"], list)

                elif view == "structure" and state_view == "structure":
                    struct_type = state["struct_type"]
                    items = state["items"]
                    pointers = state["pointers"]
                    active_indices = state["active_indices"]
                    self.assertIsInstance(struct_type, str)
                    self.assertTrue(bool(struct_type))
                    self.assertIsInstance(items, list)
                    self.assertIsInstance(pointers, dict)
                    self.assertIsInstance(active_indices, list)
                    if struct_type == "hanoi":
                        for peg in items:
                            self.assertIsInstance(peg, dict)
                            self.assertIsInstance(peg.get("discs", []), list)
                    elif struct_type == "board":
                        for row in items:
                            self.assertIsInstance(row, (list, tuple, str))
                    elif struct_type == "points" and "bounds" in state:
                        bounds = state["bounds"]
                        for bkey in ("minX", "maxX", "minY", "maxY"):
                            self.assertTrue(_is_finite_number(bounds[bkey]), f"{key}[{idx}] invalid bound {bkey}")
                        for pt in items:
                            x = pt["x"] if isinstance(pt, dict) else pt[0]
                            y = pt["y"] if isinstance(pt, dict) else pt[1]
                            self.assertTrue(_is_finite_number(x) and _is_finite_number(y))
                        for pt in state.get("hull", []):
                            self.assertTrue(_is_finite_number(pt[0]) and _is_finite_number(pt[1]))

            if view in ("graph", "table", "structure"):
                self.assertGreaterEqual(
                    rendered_view_events,
                    1,
                    f"{key} declared view={view!r} but emitted 0 {view!r} state snapshots",
                )

        self.assertEqual(seen_views, {"array", "grid", "graph", "table", "structure"})
        self.assertGreater(total_events, 4000)


if __name__ == "__main__":
    unittest.main()
