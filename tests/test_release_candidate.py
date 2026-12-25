"""Release Candidate (RC) verification tests: audit reproducers, failure recovery, and max-limit budgets."""

from __future__ import annotations

import json
import math
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from algotrace import algorithms as algo_mod
from algotrace.algorithms import run_algorithm
from algotrace.core import (
    MAX_DATASET_ROWS,
    MAX_GRAPH_NODES,
    MAX_ITEMS,
    MAX_TEXT_LEN,
)
from algotrace.server import make_server


def _post_json(url: str, body: bytes | str) -> tuple[int, dict]:
    raw = body.encode("utf-8") if isinstance(body, str) else body
    req = Request(url, data=raw, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        payload = exc.read().decode("utf-8", errors="replace")
        return exc.code, json.loads(payload)


def _max_weighted_graph() -> dict:
    nodes = [f"N{i}" for i in range(MAX_GRAPH_NODES)]
    edges = []
    for i in range(MAX_GRAPH_NODES - 1):
        edges.append([nodes[i], nodes[i + 1], (i % 7) + 1])
        if i + 2 < MAX_GRAPH_NODES:
            edges.append([nodes[i], nodes[i + 2], ((i * 3) % 9) + 2])
    return {
        "nodes": nodes,
        "edges": edges,
        "directed": True,
        "start": nodes[0],
        "goal": nodes[-1],
    }


def _max_numeric_dataset() -> list[list[float]]:
    rows: list[list[float]] = []
    for r in range(MAX_DATASET_ROWS):
        label = 1 if r >= MAX_DATASET_ROWS // 2 else 0
        feats = [round(label * 3.0 + ((r * (c + 1)) % 7) * 0.2, 3) for c in range(11)]
        rows.append([*feats, label])
    return rows


class ReleaseCandidateReproducerTests(unittest.TestCase):
    """Regression suite covering high/medium RC code-review fixes across all 6 modules."""

    def test_dsa_linear_guards(self) -> None:
        res_cq = run_algorithm("circular_queue", params={"capacity": 999999, "operations": []})
        self.assertEqual(res_cq["result"]["buffer"], [])
        self.assertTrue(any(ev.get("kind") == "invalid" for ev in res_cq["events"]))
        res_pf_tok = run_algorithm("postfix_eval", params={"expression": "1 2 **"})
        self.assertEqual(res_pf_tok["result"]["error"], "Invalid token '**'")
        res_pf_div = run_algorithm("postfix_eval", params={"expression": "5 0 /"})
        self.assertEqual(res_pf_div["result"]["error"], "Division by zero")
        res_sq = run_algorithm(
            "stack_using_queues",
            params={"operations": [["push", i] for i in range(MAX_ITEMS)]},
        )
        self.assertEqual(len(res_sq["result"]["stack"]), MAX_ITEMS)
        res_bsa = run_algorithm("binary_search_answer", values=[-1, 4, 7], target=2)
        self.assertIsNone(res_bsa["result"])
        self.assertTrue(any(ev.get("kind") == "invalid" for ev in res_bsa["events"]))
        res_dnf = run_algorithm("dutch_national_flag", values=[3, 2, 0, 2, 4, 1], target=2)
        self.assertEqual(sorted(res_dnf["result"][:2]), [0, 1])
        self.assertEqual(res_dnf["result"][2:4], [2, 2])
        self.assertEqual(sorted(res_dnf["result"][4:]), [3, 4])
        with self.assertRaises(ValueError):
            run_algorithm("dutch_national_flag", values=[0, 1, 2], target=True)

    def test_trees_graphs_guards(self) -> None:
        res_j = run_algorithm("johnson_apsp")
        self.assertFalse(res_j["result"]["has_negative_cycle"])
        res_hk = run_algorithm("hopcroft_karp")
        self.assertEqual(res_hk["result"]["matching_size"], 3)
        res_hk_tsp = run_algorithm("tsp_dp_held_karp")
        self.assertEqual(len(res_hk_tsp["result"]["tour"]) - 1, 5)
        too_big = {
            "nodes": [f"N{i}" for i in range(9)],
            "edges": [[f"N{i}", f"N{i + 1}", 1] for i in range(8)],
            "directed": False,
            "start": "N0",
        }
        with self.assertRaises(ValueError):
            run_algorithm("tsp_brute_force", graph=too_big)
        with self.assertRaises(ValueError):
            run_algorithm("tsp_branch_bound", graph=too_big)

    def test_design_techniques_guards(self) -> None:
        res_k = run_algorithm(
            "knapsack_branch_bound",
            params={"capacity": 0, "weights": [0, 3], "values": [7, -5]},
        )
        self.assertEqual(res_k["result"]["max_value"], 7)

        res_a = run_algorithm(
            "assignment_branch_bound",
            params={"cost_matrix": [[1.5, 2.0], [3.0, 0.5]]},
        )
        self.assertAlmostEqual(res_a["result"]["min_cost"], 2.0, places=5)

        res_egg = run_algorithm("egg_dropping", params={"eggs": 12, "floors": 30})
        self.assertEqual(res_egg["result"]["min_trials"], 5)

        res_d = run_algorithm(
            "digit_dp_count",
            params={"low": 0, "high": 1000000000, "digit_sum_target": 1},
        )
        self.assertEqual(res_d["result"]["count"], 10)

        with self.assertRaises(ValueError):
            run_algorithm(
                "tree_dp_independent_set",
                params={"n": 3, "edges": [[0, 1], [1, 2], [2, 0]], "weights": [1, 2, 3]},
            )

        res_mc = run_algorithm(
            "m_coloring",
            params={"adjacency": [[1, 1], [1, 0]], "m": 2},
        )
        self.assertFalse(res_mc["result"]["solvable"])

    def test_ai_and_ml_guards(self) -> None:
        res_ac3 = run_algorithm(
            "ac3_arc_consistency",
            params={
                "variables": ["X", "Y"],
                "domains": {"X": [1, 2, 3], "Y": [1, 2]},
                "constraints": [["X", "<", "Y"]],
            },
        )
        self.assertEqual(res_ac3["result"]["domains"]["X"], [1])

        res_res = run_algorithm(
            "propositional_resolution",
            params={"clauses": [["- P", "Q"], ["P"]], "query": "Q"},
        )
        self.assertTrue(res_res["result"]["entailed"])

        res_bn = run_algorithm(
            "bayesian_network_inference",
            params={"preset": "alarm", "query": "Burglary", "evidence": {}},
        )
        self.assertAlmostEqual(res_bn["result"]["posterior"]["True"], 0.001, places=5)
        with self.assertRaises(ValueError):
            run_algorithm(
                "bayesian_network_inference",
                params={"preset": "alarm", "query": "Burglary", "evidence": {"Burglary": True}},
            )

        res_ada = run_algorithm(
            "adaboost",
            dataset=[[0, 0, 0], [0, 1, 1], [1, 0, 1], [1, 1, 0]],
            params={"n_estimators": 5},
        )
        self.assertAlmostEqual(res_ada["result"]["accuracy"], 0.5, places=3)

        res_pca = run_algorithm("pca_power_iteration")
        v0, v1 = res_pca["result"]["components"][0], res_pca["result"]["components"][1]
        dot = sum(a * b for a, b in zip(v0, v1, strict=True))
        self.assertLess(abs(dot), 1e-4)

    def test_sec_net_cs_guards(self) -> None:
        with self.assertRaises(ValueError):
            run_algorithm("crc_remainder", text="101100", pattern="1")
        res_des = run_algorithm(
            "des_cipher",
            text="0011223344556677",
            pattern="fedcba9876543210",
        )
        self.assertEqual(res_des["result"]["plaintext_hex"], "0011223344556677")
        self.assertEqual(res_des["result"]["key_hex"], "fedcba9876543210")
        res_ge = run_algorithm(
            "gaussian_elimination",
            params={"matrix": [[1, 0], [0, 1], [1, 1]], "rhs": [2, 3, 5]},
        )
        self.assertEqual(res_ge["result"]["status"], "unique")
        res_ll1 = run_algorithm(
            "ll1_parse_table",
            params={"start": "E", "productions": {"E": ["E + T", "T"]}, "tokens": ["T"]},
        )
        self.assertFalse(res_ll1["result"]["is_ll1"])
        self.assertTrue(any("Left recursion" in c for c in res_ll1["result"]["conflicts"]))
        res_gs = run_algorithm(
            "graham_scan",
            params={"points": [[0.0, 0.0], [1e-7, 0.0], [1e-7, 1e-7], [0.0, 1e-7]]},
        )
        self.assertEqual(res_gs["result"]["count"], 4)


class ReleaseCandidateFailureHandlingTests(unittest.TestCase):
    """Server error recovery and core limit boundary verification."""

    def test_http_400_500_recovery_and_limits(self) -> None:
        server = make_server(0)
        port = server.server_port
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        try:
            # 1. Malformed JSON -> HTTP 400 JSON
            status, data = _post_json(f"{base}/api/run", b"{not-json")
            self.assertEqual(status, 400)
            self.assertIn("error", data)

            # 2. Unknown algorithm -> HTTP 400 JSON
            status, data = _post_json(
                f"{base}/api/run",
                json.dumps({"algorithm": "no_such_algo"}),
            )
            self.assertEqual(status, 400)
            self.assertIn("error", data)

            # 3. Exceeding frozen core limits -> HTTP 400 JSON
            for payload in [
                {"algorithm": "merge", "values": list(range(MAX_ITEMS + 1))},
                {"algorithm": "manacher_palindrome", "text": "a" * (MAX_TEXT_LEN + 1)},
                {
                    "algorithm": "bfs_graph",
                    "graph": {"nodes": [f"N{i}" for i in range(MAX_GRAPH_NODES + 1)], "edges": []},
                },
                {
                    "algorithm": "knn_classifier",
                    "dataset": [[0.1, 0.2, 0] for _ in range(MAX_DATASET_ROWS + 1)],
                },
            ]:
                status, data = _post_json(f"{base}/api/run", json.dumps(payload))
                self.assertEqual(status, 400)
                self.assertIn("error", data)

            # 4. Unexpected internal crash -> HTTP 500 JSON, followed by clean HTTP 200 recovery
            def boom(*args, **kwargs):
                raise RuntimeError("injected-rc-failure")

            with patch.dict(algo_mod.RUNNERS, {"merge": boom}):
                status, data = _post_json(
                    f"{base}/api/run",
                    json.dumps({"algorithm": "merge", "values": [3, 1, 2]}),
                )
            self.assertEqual(status, 500)
            self.assertIn("error", data)

            status, data = _post_json(
                f"{base}/api/run",
                json.dumps({"algorithm": "merge", "values": [3, 1, 2]}),
            )
            self.assertEqual(status, 200)
            self.assertEqual(data["result"], [1, 2, 3])
        finally:
            server.shutdown()
            server.server_close()


class ReleaseCandidateMaxLimitPerformanceTests(unittest.TestCase):
    """Ensure former worst-case max-limit bottlenecks finish fast and compactly."""

    def test_max_limit_budgets(self) -> None:
        cases = [
            (
                "crc_remainder",
                {"text": "1" * MAX_TEXT_LEN, "pattern": "1011"},
                0.5,
                250_000,
            ),
            (
                "manacher_palindrome",
                {"text": "b" * MAX_TEXT_LEN},
                1.0,
                900_000,
            ),
            (
                "memory_bounded_a_star",
                {"graph": _max_weighted_graph(), "params": {"memory_limit": 8}},
                2.5,
                900_000,
            ),
            (
                "distance_vector_routing",
                {"graph": {**_max_weighted_graph(), "directed": False}},
                1.0,
                900_000,
            ),
            (
                "mlp_classifier",
                {"dataset": _max_numeric_dataset(), "params": {"epochs": 100}},
                1.5,
                900_000,
            ),
            (
                "candidate_elimination",
                {
                    "dataset": [
                        [f"v{i % 2}", f"w{(i // 2) % 2}", f"x{i % 3}", "Yes" if i % 2 == 0 else "No"]
                        for i in range(MAX_DATASET_ROWS)
                    ]
                },
                0.5,
                400_000,
            ),
            (
                "locally_weighted_regression",
                {"dataset": [[float(i), math.sin(i * 0.2)] for i in range(MAX_DATASET_ROWS)]},
                0.5,
                900_000,
            ),
        ]
        for alg, kwargs, max_sec, max_bytes in cases:
            with self.subTest(algorithm=alg):
                t0 = time.perf_counter()
                res = run_algorithm(alg, **kwargs)
                elapsed = time.perf_counter() - t0
                payload_size = len(json.dumps(res))
                self.assertLess(elapsed, max_sec, f"{alg} took {elapsed:.3f}s")
                self.assertLess(payload_size, max_bytes, f"{alg} serialized {payload_size} bytes")


class ReleasePreparationAuditRegressionTests(unittest.TestCase):
    """Targeted regression tests for defects reproduced during final release preparation."""

    def test_core_and_dispatcher_defects(self) -> None:
        with self.assertRaises(ValueError):
            run_algorithm(
                "bfs_graph",
                graph={"nodes": ["A"], "edges": [], "positions": {"A": [10**400, 0]}},
            )
        with self.assertRaises(ValueError):
            run_algorithm("bfs_graph", graph={"nodes": [None, "A"], "edges": []})
        with self.assertRaises(ValueError):
            run_algorithm("bubble", params={"a" * 49: 1})
        res_qs = run_algorithm("randomized_quickselect")
        self.assertEqual(res_qs["result"], 3)
        with self.assertRaises(ValueError):
            run_algorithm("difference_array", values=[10, 20, 30], target=10**12)

    def test_dsa_linear_audit_fixes(self) -> None:
        res_pow0 = run_algorithm("postfix_eval", params={"expression": "0 -1 ^"})
        self.assertIn("error", res_pow0["result"])
        res_div = run_algorithm("postfix_eval", params={"expression": "-7 3 /"})
        res_mod = run_algorithm("postfix_eval", params={"expression": "-7 3 %"})
        q, r = res_div["result"]["value"], res_mod["result"]["value"]
        self.assertEqual(q * 3 + r, -7)

        res_lru = run_algorithm(
            "lru_cache",
            params={"capacity": 2, "operations": [["put", 1, 10], ["put", True, 99], ["get", 1]]},
        )
        self.assertEqual(res_lru["result"]["outputs"], [None, 10])

        res_hash = run_algorithm("hash_search", values=[14, 29, 7, 42, 15, 29, 3], target=15)
        found_ev = next(e for e in res_hash["events"] if e["kind"] == "found")
        self.assertNotIn("found_index", found_ev["state"]["pointers"])

        res_pq = run_algorithm(
            "priority_queue_ops",
            params={"mode": "INVALID", "operations": [["push", 10], ["push", 20], ["push", 10]]},
        )
        self.assertEqual(res_pq["result"]["mode"], "min")
        push3 = [e for e in res_pq["events"] if e["kind"] == "push"][-1]
        self.assertEqual(push3["state"]["active_indices"], [2])

        with self.assertRaises(ValueError):
            run_algorithm("first_non_repeating_stream", params={"stream": ["ab"] * 80})
        with self.assertRaises(ValueError):
            run_algorithm("ll_merge_sorted", params={"list1": [5, 1], "list2": [4, 2]})

        res_ng = run_algorithm("next_greater", params={"values": [5, 4, 3, 2, 10]})
        self.assertEqual(res_ng["counts"]["comparisons"], 7)
        res_ms_empty = run_algorithm("monotonic_stack", params={"values": [5], "order": "increasing"})
        self.assertEqual(res_ms_empty["counts"]["comparisons"], 0)
        res_pre = run_algorithm("infix_to_prefix", params={"expression": "A+B)"})
        self.assertTrue(any(e["kind"] == "error" for e in res_pre["events"]))
        res_cq = run_algorithm("circular_queue", params={"capacity": 3, "operations": [["dequeue"]]})
        self.assertIsNone(res_cq["events"][1]["state"]["pointers"]["front"])
        res_min = run_algorithm("min_stack", params={"operations": [["push", 5], ["push", "bad"], ["getMin"]]})
        self.assertEqual(len(res_min["result"]["outputs"]), 3)

    def test_trees_graphs_and_design_audit_fixes(self) -> None:
        # Multi-rotation AVL must emit non-empty active_nodes and distinct intermediate trees
        avl_ops = [["insert", k] for k in [10, 20, 30, 5, 15, 25, 35, 1]] + [["delete", 1]]
        res_avl = run_algorithm("avl_tree", params={"ops": avl_ops})
        rot_evs = [e for e in res_avl["events"] if e["kind"] == "rotate"]
        self.assertGreater(len(rot_evs), 0)
        self.assertTrue(all(len(e["state"]["active_nodes"]) == 1 for e in rot_evs))

        # 0-weight float cycle must not trigger false positive negative cycle or -0.0
        g_zero = {
            "nodes": ["A", "B", "C"],
            "edges": [["C", "A", -0.2], ["B", "C", -0.1], ["A", "B", 0.3]],
            "directed": True,
            "start": "A",
            "goal": "C",
        }
        bf_res = run_algorithm("bellman_ford", graph=g_zero)["result"]
        fw_res = run_algorithm("floyd_warshall", graph=g_zero)["result"]
        self.assertFalse(bf_res["has_negative_cycle"])
        self.assertFalse(fw_res["has_negative_cycle"])
        self.assertNotIn("-0.0", json.dumps(fw_res["matrix"]))

        # bt_lca duplicate values match node identity
        res_lca = run_algorithm("bt_lca", params={"tree": [1, 2, 2, 3, 4], "p": 2, "q": 2})["result"]
        self.assertEqual(res_lca["lca"], 2)

        # graph coloring m=0 returns m=0 uncolorable
        res_gc = run_algorithm(
            "graph_coloring_backtrack",
            graph={"nodes": ["A", "B"], "edges": [["A", "B", 1]], "directed": False},
            params={"m": 0},
        )["result"]
        self.assertFalse(res_gc["solvable"])
        self.assertEqual(res_gc["m"], 0)

        # top_k_frequent consistent smaller-value tie-breaking
        self.assertEqual(run_algorithm("top_k_frequent", params={"values": [1, 1, 2, 2], "k": 1})["result"]["top_k"], [1])

        # Explicit DP bounds & minimum_platforms & strassen ragged guard
        for algo, bad_params in (
            ("equal_sum_partition", {"nums": [1] * 21}),
            ("subset_sum_dp", {"nums": [1] * 21, "target": 21}),
            ("coin_change_dp", {"coins": [10], "amount": 100}),
            ("rod_cutting", {"prices": [2] * 30, "length": 30}),
            ("egg_dropping", {"eggs": 1, "floors": 50}),
            ("unique_paths_dp", {"rows": 16, "cols": 2}),
            ("house_robber", {"nums": [10] * 41}),
        ):
            with self.subTest(dp_algo=algo), self.assertRaises(ValueError):
                run_algorithm(algo, params=bad_params)

        res_mp = run_algorithm("minimum_platforms", params={"arrivals": [900, 910], "departures": []})["result"]
        self.assertEqual(res_mp["min_platforms"], 2)
        with self.assertRaises(ValueError):
            run_algorithm("strassen_matrix", params={"A": [[], [1, 2]], "B": [[1], [2]]})

    def test_ai_ml_and_sec_net_cs_audit_fixes(self) -> None:
        # SMA* parallel edge & backed-f update
        g_par = {
            "nodes": ["S", "A", "G"],
            "edges": [["S", "A", 10], ["S", "A", 2], ["A", "G", 3], ["S", "S", 1]],
            "directed": True,
            "start": "S",
            "goal": "G",
        }
        self.assertEqual(run_algorithm("memory_bounded_a_star", graph=g_par)["result"]["cost"], 5)

        # 8-puzzle admissible linear conflict solves worst reversal optimally in 28 moves
        res_8 = run_algorithm("eight_puzzle_a_star", params={"board": [[0, 8, 7], [6, 5, 4], [3, 2, 1]]})["result"]
        self.assertEqual(res_8["num_moves"], 28)

        # AC-3 pre-existing/self-constraint empty domain -> consistent=False
        res_ac = run_algorithm(
            "ac3_arc_consistency",
            params={"variables": ["A"], "domains": {"A": [1]}, "constraints": [["A", "!=", "A"]]},
        )["result"]
        self.assertFalse(res_ac["consistent"])

        # Game tree strict validation
        with self.assertRaises(ValueError):
            run_algorithm("negamax", params={"tree": {"type": "min", "children": [3, 5]}})
        with self.assertRaises(ValueError):
            run_algorithm("minimax", params={"tree": {"type": "max", "children": []}})

        # ML binary accuracy vs 3 classes never inflates to 1.0 + symmetric LDA
        ds3 = [[0, 0, "cat"], [1, 1, "dog"], [2, 2, "bird"], [0.1, 0.2, "cat"], [1.1, 0.9, "dog"], [2.1, 1.9, "bird"]]
        res_ada3 = run_algorithm("adaboost", dataset=ds3)["result"]
        self.assertLess(res_ada3["accuracy"], 0.99)

        ds_lda = [
            [0.1, -5, "A"],
            [-0.1, -5, "A"],
            [0, -5.2, "A"],
            [0.1, 0, "B"],
            [-0.1, 0, "B"],
            [0, 0, "B"],
            [0.1, 5, "C"],
            [-0.1, 5, "C"],
            [0, 5.2, "C"],
        ]
        self.assertEqual(run_algorithm("lda_fisher", dataset=ds_lda)["result"]["accuracy"], 1.0)

        # Bayesian non-topological custom network + validation
        res_bn = run_algorithm(
            "bayesian_network_inference",
            params={"nodes": ["A", "B"], "parents": {"A": ["B"], "B": []}, "cpt": {"A": {"T": 0.9, "F": 0.1}, "B": {"": 0.5}}, "query": "A", "evidence": {}},
        )["result"]
        self.assertAlmostEqual(res_bn["posterior"]["True"], 0.5, places=4)
        with self.assertRaises(ValueError):
            run_algorithm("bayesian_network_inference", params={"preset": "alarm", "query": "BadVar"})

        # Sec / Net / CS fixes
        res_cs = run_algorithm("disk_cscan", params={"requests": [0, 37, 98, 199], "head": 53, "disk_size": 200, "direction": "left"})["result"]
        self.assertEqual(res_cs["order"], [37, 0, 199, 98])
        res_rx = run_algorithm("regex_thompson_nfa", params={"regex": "a.b", "test_string": "a.b"})["result"]
        self.assertTrue(res_rx["accepted"])
        res_nr = run_algorithm("newton_raphson", params={"coeffs": [1, 0, -1e-9], "x0": 1e-11, "tol": 1e-8})["result"]
        self.assertTrue(res_nr["converged"])
        self.assertGreater(res_nr["iterations"], 1)
        self.assertLessEqual(abs(res_nr["root"] ** 2 - 1e-9), 1e-7)
        res_ff = run_algorithm("first_follow_sets", params={"productions": {"S": ["E"], "E": ["id"]}})["result"]
        self.assertEqual(res_ff["start"], "S")
        res_rc4 = run_algorithm("rc4_stream", params={"plaintext": "", "key": "abc"})["result"]
        self.assertEqual(res_rc4["ciphertext_hex"], "")
        with self.assertRaises(ValueError):
            run_algorithm("rc4_stream", text="abc", pattern="")
        res_bf = run_algorithm("blowfish_cipher", params={"key": "deadbeef"})["result"]
        self.assertEqual(res_bf["key_hex"], "6465616462656566")
        res_ge = run_algorithm("gaussian_elimination", params={"matrix": [[1, 100000], [0, 3]], "rhs": [100000 / 3 + 1, 1]})["result"]
        self.assertAlmostEqual(res_ge["solution"][0], 1.0, places=4)
        with self.assertRaises(ValueError):
            run_algorithm("diffie_hellman", params={"p": 23, "g": 5, "a": 0, "b": 15})
        res_tcp = run_algorithm("tcp_congestion_control", params={"initial_cwnd": 1, "initial_ssthresh": 8, "events": ["triple_dup_ack"]})["result"]
        self.assertEqual(res_tcp["final_cwnd"], 1)
        res_bs = run_algorithm("bitwise_shift_mask", text="A", pattern="", params={"direction": "left", "shift": 8, "mask": 255})["result"]
        self.assertEqual(res_bs["bytes"], [0])


if __name__ == "__main__":
    unittest.main()
