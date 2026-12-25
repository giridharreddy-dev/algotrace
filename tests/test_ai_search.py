"""Tests for AI grid search algorithms, grid validation, and GitHub Pages bundle sync."""

import unittest
from pathlib import Path

from algotrace.ai_search import grid_preset
from algotrace.algorithms import run_algorithm

ROOT = Path(__file__).resolve().parents[1]


class AISearchTests(unittest.TestCase):
    def assert_valid_path(self, grid, path, reported_cost):
        rows, cols, cells = grid["rows"], grid["cols"], grid["cells"]
        self.assertGreaterEqual(len(path), 1)
        self.assertEqual(path[0], grid["start"])
        self.assertEqual(path[-1], grid["goal"])
        cost = 0
        for idx, (r, c) in enumerate(path):
            self.assertTrue(0 <= r < rows and 0 <= c < cols)
            self.assertNotEqual(cells[r][c], -1)
            if idx > 0:
                pr, pc = path[idx - 1]
                self.assertEqual(abs(r - pr) + abs(c - pc), 1)
                cost += max(1, cells[r][c])
        self.assertEqual(cost, reported_cost)

    def test_weighted_preset_a_star_finds_minimum_cost_path(self):
        grid = grid_preset("weighted")
        a_star_res = run_algorithm("a_star", [], grid=grid)
        bfs_res = run_algorithm("bfs_grid", [], grid=grid)
        greedy_res = run_algorithm("greedy_bfs", [], grid=grid)
        self.assertTrue(a_star_res["result"]["found"])
        self.assertTrue(bfs_res["result"]["found"])
        self.assertTrue(greedy_res["result"]["found"])
        self.assertEqual(a_star_res["result"]["cost"], 11)
        self.assertEqual(bfs_res["result"]["cost"], 27)
        self.assertEqual(greedy_res["result"]["cost"], 27)
        self.assert_valid_path(grid, a_star_res["result"]["path"], 11)
        self.assert_valid_path(grid, bfs_res["result"]["path"], 27)

    def test_trap_preset_shows_hill_climbing_local_minimum(self):
        grid = grid_preset("trap")
        hc = run_algorithm("hill_climbing", [], grid=grid)["result"]
        self.assertFalse(hc["found"])
        self.assertEqual(hc["reason"], "local_minimum")
        self.assertEqual(hc["stuck_at"], [3, 4])
        for algo in ("a_star", "greedy_bfs", "bfs_grid"):
            res = run_algorithm(algo, [], grid=grid)["result"]
            self.assertTrue(res["found"])
            self.assert_valid_path(grid, res["path"], res["cost"])

    def test_open_and_blocked_and_trivial_start_goal(self):
        open_grid = grid_preset("open")
        for algo in ("a_star", "greedy_bfs", "hill_climbing", "bfs_grid"):
            res = run_algorithm(algo, [], grid=open_grid)["result"]
            self.assertTrue(res["found"])
            self.assert_valid_path(open_grid, res["path"], res["cost"])
        blocked = grid_preset("blocked")
        for algo in ("a_star", "greedy_bfs", "hill_climbing", "bfs_grid"):
            res = run_algorithm(algo, [], grid=blocked)["result"]
            self.assertFalse(res["found"])
            self.assertEqual(res["cost"] if algo != "hill_climbing" else res["stuck_at"], None if algo != "hill_climbing" else [3, 4])
        trivial = {"rows": 3, "cols": 3, "start": [1, 1], "goal": [1, 1], "cells": [[0, 0, 0], [0, 0, 0], [0, 0, 0]]}
        for algo in ("a_star", "greedy_bfs", "hill_climbing", "bfs_grid"):
            res = run_algorithm(algo, [], grid=trivial)["result"]
            self.assertTrue(res["found"])
            self.assertEqual(res["cost"], 0)
            self.assertEqual(res["steps"], 0)
            self.assertEqual(res["path"], [[1, 1]])

    def test_grid_validation_errors(self):
        bad_grids = [
            "unknown_preset",
            [],
            {"rows": 2, "cols": 3, "start": [0, 0], "goal": [1, 1], "cells": [[0, 0, 0], [0, 0, 0]]},
            {"rows": 12, "cols": 12, "start": [0, 0], "goal": [1, 1], "cells": [[0] * 12 for _ in range(12)]},
            {"rows": 3, "cols": 3, "start": [0, 0], "goal": [2, 2], "cells": [[-1, 0, 0], [0, 0, 0], [0, 0, 0]]},
            {"rows": 3, "cols": 3, "start": [0, 0], "goal": [3, 2], "cells": [[0] * 3 for _ in range(3)]},
            {"rows": 3, "cols": 3, "start": [0, 0], "goal": [2, 2], "cells": [[True, 0, 0], [0, 0, 0], [0, 0, 0]]},
            {"rows": 3, "cols": 3, "start": [0, 0], "goal": [2, 2], "cells": [[10, 0, 0], [0, 0, 0], [0, 0, 0]]},
        ]
        for bad in bad_grids:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_algorithm("a_star", [], grid=bad)

    def test_initial_step_has_grid_state_for_scrubbing(self):
        trace = run_algorithm("a_star", [], grid="trap")
        first = trace["events"][0]
        self.assertEqual(first["kind"], "start")
        self.assertIn("grid", first["state"])
        self.assertEqual(first["state"]["grid"]["start"], [3, 1])

    def test_algorithms_catalog_doc_lists_all_36_algorithms(self):
        from algotrace.algorithms import CATALOG

        doc_text = (ROOT / "docs" / "ALGORITHMS.md").read_text(encoding="utf-8")
        for key in CATALOG:
            self.assertIn(f"`{key}`", doc_text)
        build_script = (ROOT / "browser" / "build-pages.mjs").read_text(encoding="utf-8")
        self.assertIn("'ai_search.py'", build_script)
        self.assertIn("Object.keys(catalogue).length<36", build_script)
        worker_script = (ROOT / "browser" / "engine-worker.mjs").read_text(encoding="utf-8")
        self.assertIn("isinstance(payload, dict)", worker_script)
        self.assertIn("browser_handle", worker_script)


if __name__ == "__main__":
    unittest.main()
