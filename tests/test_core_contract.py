"""Core contract, bounds, Pyodide stdlib purity, and documentation sync tests."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

from algotrace.algorithms import CATALOG, RUNNERS, register_module
from algotrace.core import (
    CATEGORIES,
    MAX_BODY,
    MAX_DATASET_ROWS,
    MAX_GRAPH_EDGES,
    MAX_GRAPH_NODES,
    MAX_ITERATIONS,
    MAX_TEXT_LEN,
    MAX_TRACE_LIMIT,
    Algorithm,
    Recorder,
    validate_dataset,
    validate_graph,
    validate_params,
    validate_text_pair,
)
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parent.parent


class CoreContractTests(unittest.TestCase):
    def test_pure_stdlib_for_pyodide(self):
        assert_pure_stdlib(ROOT / "algotrace")

    def test_core_bounds_constants_frozen(self):
        self.assertEqual(MAX_BODY, 65_536)
        self.assertEqual(MAX_TRACE_LIMIT, 1_000)
        self.assertEqual(MAX_ITERATIONS, 5_000)
        self.assertEqual(len(CATEGORIES), 13)

    def test_recorder_iteration_limit_and_emitters(self):
        rec = Recorder([1, 2, 3], limit=10)
        rec.emit_graph(
            "visit",
            "Inspect A",
            1,
            nodes=[{"id": "A"}],
            edges=[{"u": "A", "v": "A", "weight": 1}],
            directed=True,
            weighted=True,
            active_nodes=["A"],
            visited_nodes=["A"],
        )
        self.assertEqual(rec.events[-1]["state"]["view"], "graph")
        self.assertEqual(rec.events[-1]["state"]["active_nodes"], ["A"])

        rec.emit_table("dp", "Fill cell", 1, headers=["i", "dp"], rows=[[0, 1]], active_cells=[(0, 1)], writes=1)
        self.assertEqual(rec.events[-1]["state"]["view"], "table")
        self.assertEqual(rec.events[-1]["state"]["active_cells"], [[0, 1]])
        self.assertEqual(rec.counts["writes"], 1)

        rec.emit_structure("push", "Push 5", 1, "stack", [5], pointers={"top": 0}, active_indices=[0])
        self.assertEqual(rec.events[-1]["state"]["view"], "structure")
        self.assertEqual(rec.events[-1]["state"]["struct_type"], "stack")

        for _ in range(MAX_ITERATIONS):
            rec.step()
        with self.assertRaises(ValueError):
            rec.step()

    def test_validators_reject_oversize_and_malformed_inputs(self):
        with self.assertRaises(ValueError):
            validate_graph({"nodes": [f"N{i}" for i in range(MAX_GRAPH_NODES + 1)], "edges": []})
        with self.assertRaises(ValueError):
            validate_graph(
                {
                    "nodes": ["A", "B"],
                    "edges": [["A", "B", 1] for _ in range(MAX_GRAPH_EDGES + 1)],
                }
            )
        with self.assertRaises(ValueError):
            validate_graph({"nodes": ["A"], "edges": [["A", "MISSING", 1]]})
        with self.assertRaises(ValueError):
            validate_text_pair("x" * (MAX_TEXT_LEN + 1), "x")
        with self.assertRaises(ValueError):
            validate_dataset([[1, 2] for _ in range(MAX_DATASET_ROWS + 1)])
        with self.assertRaises(ValueError):
            validate_params({"bad": float("nan")})

        valid = validate_graph({"nodes": ["S", "G"], "edges": [["S", "G", 3]], "directed": True, "start": "S", "goal": "G"})
        self.assertEqual(valid["edges"], [{"u": "S", "v": "G", "weight": 3}])

    def test_register_module_rejects_duplicate_identifier(self):
        sample = Algorithm("Dup", "sort", "O(1)", "O(1)", "O(1)", "O(1)", "dup", ("step 1", "step 2"))
        with self.assertRaises(ValueError):
            register_module({"bubble": sample}, {})

    def test_structured_views_start_and_complete_events_valid(self):
        table_spec = Algorithm(
            "Sample Table",
            "design",
            "O(1)",
            "O(1)",
            "O(1)",
            "O(1)",
            "Sample table",
            ("init table", "finish"),
            view="table",
            input_mode="params",
            defaults={"params": {"n": 2}},
        )
        graph_spec = Algorithm(
            "Sample Graph",
            "graph_tsp",
            "O(1)",
            "O(1)",
            "O(1)",
            "O(1)",
            "Sample graph",
            ("visit", "finish"),
            view="graph",
            input_mode="graph",
            defaults={"graph": {"nodes": ["A", "B"], "edges": [["A", "B", 2]]}},
        )
        struct_spec = Algorithm(
            "Sample Struct",
            "list_stack_queue",
            "O(1)",
            "O(1)",
            "O(1)",
            "O(1)",
            "Sample struct",
            ("push", "finish"),
            view="structure",
            input_mode="params",
        )

        def run_table(rec: Recorder, _config: dict):
            rec.emit_table("fill", "Row 0", 1, headers=["k", "v"], rows=[[0, 1]], active_cells=[(0, 1)])
            return 1

        def run_graph(rec: Recorder, config: dict):
            g = config["graph"]
            rec.emit_graph("visit", "Visit A", 1, g["nodes"], g["edges"], active_nodes=["A"], visited_nodes=["A"])
            return ["A"]

        def run_struct(rec: Recorder, _config: dict):
            rec.emit_structure("push", "Push 1", 1, "stack", [1], pointers={"top": 0}, active_indices=[0])
            return [1]

        register_module(
            {"_tmp_table": table_spec, "_tmp_graph": graph_spec, "_tmp_struct": struct_spec},
            {"_tmp_table": run_table, "_tmp_graph": run_graph, "_tmp_struct": run_struct},
        )
        try:
            assert_valid_run_result("_tmp_table", table_spec, trace_limit=10)
            assert_valid_run_result("_tmp_graph", graph_spec, trace_limit=10)
            assert_valid_run_result("_tmp_struct", struct_spec, trace_limit=10)
        finally:
            for k in ("_tmp_table", "_tmp_graph", "_tmp_struct"):
                CATALOG.pop(k, None)
                RUNNERS.pop(k, None)

    def test_all_catalog_algorithms_satisfy_contract_and_smoke_run(self):
        self.assertGreaterEqual(len(CATALOG), 36)
        self.assertEqual(set(CATALOG), set(RUNNERS))
        for key, spec in CATALOG.items():
            assert_algorithm_contract(key, spec)
            values = [1, 2, 3, 4, 5] if spec.sorted_input else [4, 1, 3, 2, 5]
            assert_valid_run_result(key, spec, values=values, target=3, trace_limit=50)

    def test_algorithms_markdown_stays_synchronized(self):
        docs_text = (ROOT / "docs" / "ALGORITHMS.md").read_text(encoding="utf-8")
        for key, spec in CATALOG.items():
            self.assertIn(f"`{key}`", docs_text, f"{key} identifier missing from docs/ALGORITHMS.md")
            self.assertIn(spec.title, docs_text, f"{spec.title!r} title missing from docs/ALGORITHMS.md")

    def test_generate_docs_runs_without_pythonpath(self):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "generate_docs.py"), "--check"],
            cwd=ROOT.parent,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("synchronized", proc.stdout)


if __name__ == "__main__":
    unittest.main()
