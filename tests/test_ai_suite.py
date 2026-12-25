"""Comprehensive tests for algotrace/ai_suite.py (35 AI Search & Logic algorithms)."""

from __future__ import annotations

import json
import random
import unittest
from contextlib import contextmanager
from pathlib import Path

from algotrace.ai_suite import AI_SUITE_CATALOG, AI_SUITE_RUNNERS
from algotrace.algorithms import CATALOG, RUNNERS, register_module, run_algorithm
from algotrace.core import validate_graph, validate_params
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def registered_ai_suite():
    added = [k for k in AI_SUITE_CATALOG if k not in CATALOG]
    if added:
        register_module(
            {k: AI_SUITE_CATALOG[k] for k in added},
            {k: AI_SUITE_RUNNERS[k] for k in added},
        )
    try:
        yield
    finally:
        for k in added:
            CATALOG.pop(k, None)
            RUNNERS.pop(k, None)


class AISuiteContractTests(unittest.TestCase):
    def test_pure_stdlib_for_pyodide(self):
        assert_pure_stdlib(ROOT / "algotrace")

    def test_catalog_count_uniqueness_and_array_guard(self):
        self.assertEqual(len(AI_SUITE_CATALOG), 35)
        self.assertEqual(set(AI_SUITE_CATALOG), set(AI_SUITE_RUNNERS))
        self.assertEqual(len({spec.title for spec in AI_SUITE_CATALOG.values()}), 35)
        for key, spec in AI_SUITE_CATALOG.items():
            assert_algorithm_contract(key, spec)
            self.assertEqual(spec.category, "ai")
            self.assertFalse(
                spec.input_mode == "array" and spec.view == "array",
                f"{key} must not combine input_mode='array' and view='array'",
            )
            if spec.defaults:
                if "graph" in spec.defaults:
                    validate_graph(spec.defaults["graph"])
                if "params" in spec.defaults:
                    validate_params(spec.defaults["params"])

    def test_all_ai_algorithms_smoke_contract(self):
        with registered_ai_suite():
            for key, spec in AI_SUITE_CATALOG.items():
                with self.subTest(algorithm=key):
                    assert_valid_run_result(key, spec, values=[4, 1, 3, 2, 5], target=3, trace_limit=60)


class AISuiteSearchTests(unittest.TestCase):
    def test_ucs_optimal_weighted_path_and_edge_cases(self):
        with registered_ai_suite():
            # Direct edge S->G costs 10, detour S->A->B->G costs 1+2+2 = 5
            graph = {
                "nodes": ["S", "A", "B", "G"],
                "edges": [["S", "G", 10], ["S", "A", 1], ["A", "B", 2], ["B", "G", 2]],
                "directed": True,
                "start": "S",
                "goal": "G",
            }
            res = run_algorithm("uniform_cost_search", graph=graph)["result"]
            self.assertTrue(res["found"])
            self.assertEqual(res["path"], ["S", "A", "B", "G"])
            self.assertEqual(res["cost"], 5)

            # Empty and disconnected graphs
            empty_res = run_algorithm("uniform_cost_search", graph={"nodes": [], "edges": []})["result"]
            self.assertFalse(empty_res["found"])
            disconn = run_algorithm(
                "uniform_cost_search",
                graph={"nodes": ["S", "A", "G"], "edges": [["S", "A", 1]], "directed": True, "start": "S", "goal": "G"},
            )["result"]
            self.assertFalse(disconn["found"])

            # Negative edge weights rejected cleanly
            with self.assertRaises(ValueError):
                run_algorithm(
                    "uniform_cost_search",
                    graph={"nodes": ["S", "G"], "edges": [["S", "G", -2]], "directed": True, "start": "S", "goal": "G"},
                )

    def test_dls_iddfs_and_bidirectional_bfs_depth_optimality(self):
        with registered_ai_suite():
            graph = {
                "nodes": ["S", "A", "B", "C", "G"],
                "edges": [["S", "A", 1], ["A", "B", 1], ["B", "C", 1], ["C", "G", 1], ["S", "C", 1]],
                "directed": True,
                "start": "S",
                "goal": "G",
            }
            dls_cut = run_algorithm("depth_limited_search", graph=graph, params={"limit": 1})["result"]
            self.assertFalse(dls_cut["found"])
            self.assertTrue(dls_cut["cutoff"])

            iddfs = run_algorithm("iterative_deepening_dfs", graph=graph, params={"max_depth": 5})["result"]
            self.assertTrue(iddfs["found"])
            self.assertEqual(iddfs["depth_found"], 2)
            self.assertEqual(iddfs["path"], ["S", "C", "G"])

            bibfs = run_algorithm("bidirectional_bfs", graph=graph)["result"]
            self.assertTrue(bibfs["found"])
            self.assertEqual(bibfs["steps"], 2)
            self.assertEqual(bibfs["path"], ["S", "C", "G"])

    def test_informed_graph_searches_agree_with_optimal_cost(self):
        with registered_ai_suite():
            ucs = run_algorithm("uniform_cost_search")["result"]
            # Default informed graph has optimal cost 7 (S->A->C->D->G = 2+2+1+2 = 7)
            rbfs = run_algorithm("rbfs_search")["result"]
            ida = run_algorithm("ida_star")["result"]
            sma = run_algorithm("memory_bounded_a_star", params={"memory_limit": 6})["result"]
            sma_tight = run_algorithm("memory_bounded_a_star", params={"memory_limit": 4})["result"]
            sma_tiny = run_algorithm("memory_bounded_a_star", params={"memory_limit": 2})["result"]
            best_first = run_algorithm("best_first_search")["result"]
            beam = run_algorithm("beam_search", params={"beam_width": 2})["result"]

            self.assertTrue(ucs["found"])
            self.assertTrue(rbfs["found"])
            self.assertTrue(ida["found"])
            self.assertTrue(sma["found"])
            self.assertTrue(sma_tight["found"])
            self.assertFalse(sma_tiny["found"])
            self.assertTrue(best_first["found"])
            self.assertTrue(beam["found"])
            self.assertEqual(rbfs["cost"], 7)
            self.assertEqual(ida["cost"], 7)
            self.assertEqual(sma["cost"], 7)


class AISuiteHeuristicAndGameTests(unittest.TestCase):
    def test_heuristic_search_and_seeded_reproducibility(self):
        with registered_ai_suite():
            # Simple hill climbing stops at first local peak (index 2, value 8)
            shc = run_algorithm("simple_hill_climbing")["result"]
            self.assertEqual(shc["best_value"], 8.0)
            self.assertFalse(shc["found_global"])

            # Random-restart, local beam, and tabu reach global max (14)
            rrhc = run_algorithm("random_restart_hill_climbing")["result"]
            self.assertEqual(rrhc["best_value"], 14.0)
            lbs = run_algorithm("local_beam_search")["result"]
            self.assertEqual(lbs["best_value"], 14.0)
            tabu = run_algorithm("tabu_search", params={"tabu_tenure": 5, "max_iters": 40})["result"]
            self.assertEqual(tabu["best_value"], 14.0)

            ga = run_algorithm("genetic_algorithm")["result"]
            self.assertEqual(ga["best_fitness"], ga["max_fitness"])
            self.assertEqual(ga["best_chromosome"], "11010110")

            # Deterministic seeded reproducibility
            for algo in ("stochastic_hill_climbing", "random_restart_hill_climbing", "simulated_annealing", "genetic_algorithm"):
                r1 = run_algorithm(algo, params={"seed": 77})
                r2 = run_algorithm(algo, params={"seed": 77})
                self.assertEqual(r1["result"], r2["result"])

    def test_alpha_beta_matches_minimax_and_negamax_with_pruning(self):
        with registered_ai_suite():
            mm = run_algorithm("minimax")["result"]
            ab = run_algorithm("alpha_beta_pruning")["result"]
            nm = run_algorithm("negamax")["result"]
            self.assertEqual(mm["value"], 5)
            self.assertEqual(ab["value"], mm["value"])
            self.assertEqual(nm["value"], mm["value"])
            self.assertLess(ab["leaves_evaluated"], mm["leaves_evaluated"])
            self.assertGreater(ab["pruned_count"], 0)

            # Fuzz random game trees of depth 3 (8 leaves) and depth 2 (9 leaves, branching=3)
            rng = random.Random(2026)
            for _ in range(10):
                leaves = [rng.randint(-20, 20) for _ in range(8)]
                m_r = run_algorithm("minimax", params={"leaves": leaves, "branching": 2}, trace_limit=5)["result"]
                a_r = run_algorithm("alpha_beta_pruning", params={"leaves": leaves, "branching": 2}, trace_limit=5)["result"]
                n_r = run_algorithm("negamax", params={"leaves": leaves, "branching": 2}, trace_limit=5)["result"]
                self.assertEqual(a_r["value"], m_r["value"])
                self.assertEqual(n_r["value"], m_r["value"])
                self.assertLessEqual(a_r["leaves_evaluated"], m_r["leaves_evaluated"])

                leaves_odd = [rng.randint(-20, 20) for _ in range(9)]
                m_o = run_algorithm("minimax", params={"leaves": leaves_odd, "branching": 3}, trace_limit=5)["result"]
                n_o = run_algorithm("negamax", params={"leaves": leaves_odd, "branching": 3}, trace_limit=5)["result"]
                self.assertEqual(n_o["value"], m_o["value"])

    def test_mcts_and_expectiminimax(self):
        with registered_ai_suite():
            mcts = run_algorithm("mcts_search")["result"]
            self.assertEqual(mcts["best_move"], 2)  # Winning move on top row ["X","X","",...]
            mcts2 = run_algorithm("mcts_search")["result"]
            self.assertEqual(mcts, mcts2)

            exp = run_algorithm("expectiminimax")["result"]
            self.assertAlmostEqual(exp["value"], 5.5, places=6)


class AISuiteCSPLogicAndLabTests(unittest.TestCase):
    def _assert_valid_coloring(self, assignment: dict, constraints: list[list[str]]):
        self.assertEqual(len(assignment), 7)
        for u, _, v in constraints:
            self.assertNotEqual(assignment[u], assignment[v])

    def test_csp_solvers_and_ac3_reduction(self):
        with registered_ai_suite():
            from algotrace.ai_suite import AUSTRALIA_CONSTRAINTS

            bt = run_algorithm("csp_backtracking")["result"]
            fc = run_algorithm("csp_forward_checking")["result"]
            mrv = run_algorithm("csp_mrv_degree_lcv")["result"]
            for res in (bt, fc, mrv):
                self.assertTrue(res["solved"])
                self._assert_valid_coloring(res["assignment"], AUSTRALIA_CONSTRAINTS)
            self.assertLessEqual(mrv["nodes_tried"], bt["nodes_tried"])

            ac3 = run_algorithm("ac3_arc_consistency")["result"]
            self.assertTrue(ac3["consistent"])
            self.assertGreater(ac3["reduced_count"], 0)
            self.assertEqual(ac3["domains"]["NT"], ["G"])
            self.assertEqual(ac3["domains"]["SA"], ["B"])
            self.assertEqual(ac3["domains"]["Q"], ["R"])

            unsat = run_algorithm(
                "ac3_arc_consistency",
                params={"variables": ["A", "B"], "domains": {"A": [1], "B": [1]}, "constraints": [["A", "!=", "B"]]},
            )["result"]
            self.assertFalse(unsat["consistent"])

    def test_knowledge_representation_and_unification(self):
        with registered_ai_suite():
            fc = run_algorithm("forward_chaining")["result"]
            bc = run_algorithm("backward_chaining")["result"]
            self.assertTrue(fc["entailed"])
            self.assertTrue(bc["entailed"])
            self.assertFalse(run_algorithm("forward_chaining", params={"query": "Z"})["result"]["entailed"])
            self.assertFalse(run_algorithm("backward_chaining", params={"query": "Z"})["result"]["entailed"])

            res_ok = run_algorithm("propositional_resolution")["result"]
            self.assertTrue(res_ok["entailed"])
            self.assertTrue(res_ok["empty_clause"])
            res_no = run_algorithm("propositional_resolution", params={"clauses": [["-P", "Q"], ["P"]], "query": "Z"})["result"]
            self.assertFalse(res_no["entailed"])

            uni = run_algorithm("robinson_unification")["result"]
            self.assertTrue(uni["unifiable"])
            self.assertEqual(uni["mgu"], {"y": "John", "x": "Mother(John)"})
            self.assertEqual(uni["unified_left"], uni["unified_right"])

            occ = run_algorithm("robinson_unification", params={"left": "x", "right": "f(x)"})["result"]
            self.assertFalse(occ["unifiable"])
            self.assertEqual(occ["reason"], "occurs_check")

            sem = run_algorithm("semantic_network_reasoning")["result"]
            self.assertTrue(sem["found"])
            self.assertFalse(sem["value"])
            self.assertEqual(sem["source"], "Penguin")

            rbi = run_algorithm("rule_based_inference")["result"]
            self.assertIn("is_penguin", rbi["working_memory"])
            self.assertIn("habitat_polar", rbi["working_memory"])

    def test_ai_lab_problems(self):
        with registered_ai_suite():
            wumpus = run_algorithm("wumpus_world")["result"]
            self.assertTrue(wumpus["found_gold"])
            self.assertTrue(wumpus["returned_home"])
            self.assertTrue(wumpus["survived"])
            self.assertIn([3, 1], wumpus["inferred_pits"])
            self.assertIn([1, 3], wumpus["inferred_wumpus"])

            puzzle = run_algorithm("eight_puzzle_a_star")["result"]
            self.assertTrue(puzzle["solvable"])
            self.assertTrue(puzzle["solved"])
            self.assertEqual(puzzle["final_board"], [[1, 2, 3], [4, 5, 6], [7, 8, 0]])
            self.assertGreater(puzzle["num_moves"], 0)

            unsolv = run_algorithm("eight_puzzle_a_star", params={"board": [[1, 2, 3], [4, 5, 6], [8, 7, 0]]})["result"]
            self.assertFalse(unsolv["solvable"])
            self.assertFalse(unsolv["solved"])

            chat = run_algorithm("rule_chatbot_trace")["result"]
            self.assertIn(chat["matched_tag"], ("timings", "hostel", "courses"))
            self.assertGreater(chat["score"], 0)

            ir = run_algorithm("info_retrieval_tfidf")["result"]
            self.assertIn(ir["top_doc_index"], (2, 4))
            ir_zero = run_algorithm("info_retrieval_tfidf", params={"query": "quantum teleportation"})["result"]
            self.assertEqual(ir_zero["top_score"], 0.0)
            json.dumps(ir_zero, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
