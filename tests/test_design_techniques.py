"""Comprehensive contract, Pyodide purity, edge-case, and reference-oracle tests for design_techniques."""

from __future__ import annotations

import cmath
import itertools
import json
import math
import random
import unittest
from fractions import Fraction
from pathlib import Path

from algotrace.algorithms import CATALOG, RUNNERS, compare_sorts, run_algorithm
from algotrace.design_techniques import DESIGN_CATALOG, DESIGN_RUNNERS
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_DESIGN_KEYS: frozenset[str] = frozenset(
    {
        # Divide & Conquer (5)
        "closest_pair_points",
        "strassen_matrix",
        "max_subarray_dc",
        "karatsuba_mult",
        "fft_cooley_tukey",
        # Greedy (9)
        "activity_selection",
        "fractional_knapsack",
        "job_sequencing",
        "huffman_coding",
        "optimal_merge_pattern",
        "coin_change_greedy",
        "interval_scheduling",
        "minimum_platforms",
        "egyptian_fraction",
        # Dynamic Programming (23)
        "fib_memoization",
        "fib_tabulation",
        "knapsack_01",
        "unbounded_knapsack",
        "coin_change_dp",
        "lcs_dp",
        "longest_common_substring",
        "edit_distance",
        "matrix_chain_mult",
        "rod_cutting",
        "subset_sum_dp",
        "equal_sum_partition",
        "min_path_sum_dp",
        "unique_paths_dp",
        "house_robber",
        "word_break_dp",
        "longest_palindromic_subseq",
        "boolean_parenthesization",
        "egg_dropping",
        "bitmask_dp_assignment",
        "digit_dp_count",
        "tree_dp_independent_set",
        "interval_dp_burst_balloons",
        # Backtracking (12)
        "n_queens",
        "sudoku_solver",
        "rat_in_maze",
        "subset_generation",
        "permutation_generation",
        "combination_sum",
        "word_search_grid",
        "knights_tour",
        "tower_of_hanoi",
        "m_coloring",
        "palindrome_partitioning",
        "crossword_solver",
        # Branch & Bound (3)
        "knapsack_branch_bound",
        "assignment_branch_bound",
        "job_scheduling_bb",
        # Randomized (7)
        "randomized_quicksort",
        "randomized_quickselect",
        "miller_rabin",
        "monte_carlo_pi",
        "las_vegas_nqueens",
        "karger_min_cut",
        "reservoir_sampling",
    }
)

BASELINE_36_KEYS: frozenset[str] = frozenset(
    {
        "linear",
        "binary",
        "jump",
        "exponential",
        "interpolation",
        "ternary",
        "fibonacci_search",
        "binary_first",
        "bubble",
        "insertion",
        "selection",
        "merge",
        "quick",
        "heap",
        "shell",
        "counting",
        "radix",
        "bucket",
        "cocktail",
        "comb",
        "gnome",
        "odd_even",
        "kadane",
        "prefix_sum",
        "running_max",
        "reverse",
        "rotate",
        "deduplicate",
        "majority",
        "two_sum",
        "sliding_window",
        "lis",
        "a_star",
        "greedy_bfs",
        "hill_climbing",
        "bfs_grid",
    }
)

_ADDED_KEYS: list[str] = []


def setUpModule() -> None:
    for key, spec in DESIGN_CATALOG.items():
        if key not in CATALOG:
            CATALOG[key] = spec
            RUNNERS[key] = DESIGN_RUNNERS[key]
            _ADDED_KEYS.append(key)


def tearDownModule() -> None:
    for key in _ADDED_KEYS:
        CATALOG.pop(key, None)
        RUNNERS.pop(key, None)
    _ADDED_KEYS.clear()


def _is_subsequence(sub: str, full: str) -> bool:
    it = iter(full)
    return all(ch in it for ch in sub)


def _naive_matmul(a: list[list[int | float]], b: list[list[int | float]]) -> list[list[int | float]]:
    if not a or not b or not a[0] or not b[0]:
        return []
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def _direct_dft(signal: list[float], inverse: bool = False) -> list[complex]:
    n = len(signal)
    sign = 1.0 if inverse else -1.0
    out = [sum(signal[k] * cmath.exp(sign * 2j * math.pi * j * k / n) for k in range(n)) for j in range(n)]
    return [val / n for val in out] if inverse else out


def _valid_n_queens(queens: list[int]) -> bool:
    n = len(queens)
    return (
        len(set(queens)) == n
        and len({r - c for r, c in enumerate(queens)}) == n
        and len({r + c for r, c in enumerate(queens)}) == n
    )


class DesignContractTests(unittest.TestCase):
    def test_pure_stdlib_for_pyodide(self) -> None:
        assert_pure_stdlib(ROOT / "algotrace")

    def test_catalog_count_uniqueness_and_contract(self) -> None:
        self.assertEqual(len(DESIGN_CATALOG), 59)
        self.assertEqual(set(DESIGN_CATALOG), EXPECTED_DESIGN_KEYS)
        self.assertEqual(set(DESIGN_CATALOG), set(DESIGN_RUNNERS))
        self.assertTrue(DESIGN_CATALOG.keys().isdisjoint(BASELINE_36_KEYS))
        self.assertEqual(len({spec.title for spec in DESIGN_CATALOG.values()}), 59)
        for key, spec in DESIGN_CATALOG.items():
            with self.subTest(algorithm=key):
                self.assertEqual(spec.category, "design")
                assert_algorithm_contract(key, spec)

    def test_all_59_algorithms_smoke_and_adversarial_harness_inputs(self) -> None:
        for key, spec in DESIGN_CATALOG.items():
            with self.subTest(algorithm=key, case="default"):
                assert_valid_run_result(key, spec, values=[4, 1, 3, 2, 5], target=3, trace_limit=50)
            with self.subTest(algorithm=key, case="adversarial_params"):
                run = assert_valid_run_result(key, spec, values=[3, -1, 2, 3, 0], target=99, trace_limit=2)
                self.assertEqual(run["events"][0]["kind"], "start")
                self.assertEqual(run["events"][-1]["kind"], "complete")
                json.dumps(run, allow_nan=False)

    def test_compare_sorts_excludes_design_category(self) -> None:
        from algotrace.algorithms import CATALOG

        rows = compare_sorts([5, 1, 3, 2])
        expected_sorts = sum(1 for spec in CATALOG.values() if spec.category == "sort" and spec.view == "array")
        self.assertEqual(len(rows), expected_sorts)
        self.assertFalse(set(DESIGN_CATALOG) & {row["algorithm"] for row in rows})


class DivideAndConquerTests(unittest.TestCase):
    def test_closest_pair_matches_brute_force_and_edge_cases(self) -> None:
        rng = random.Random(101)
        for _ in range(25):
            pts = [[round(rng.uniform(-50, 50), 2), round(rng.uniform(-50, 50), 2)] for _ in range(rng.randint(2, 20))]
            expected = min(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i in range(len(pts)) for j in range(i + 1, len(pts)))
            res = run_algorithm("closest_pair_points", params={"points": pts})["result"]
            self.assertAlmostEqual(res["distance"], expected, places=7)
            i1, i2 = res["indices"]
            self.assertNotEqual(i1, i2)
            self.assertAlmostEqual(math.hypot(pts[i1][0] - pts[i2][0], pts[i1][1] - pts[i2][1]), expected, places=7)

        dup = run_algorithm("closest_pair_points", params={"points": [[1, 2], [4, 5], [1, 2]]})["result"]
        self.assertEqual(dup["distance"], 0.0)
        collinear = run_algorithm("closest_pair_points", params={"points": [[3, 0], [3, 10], [3, 2], [3, 50]]})["result"]
        self.assertEqual(collinear["distance"], 2.0)
        self.assertIsNone(run_algorithm("closest_pair_points", params={"points": [[1, 1]]})["result"]["distance"])
        self.assertIsNone(run_algorithm("closest_pair_points", params={"points": []})["result"]["distance"])

    def test_strassen_matches_naive_matmul(self) -> None:
        cases = [
            ([[1, 2], [3, 4]], [[5, 6], [7, 8]]),
            ([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[9, 8, 7], [6, 5, 4], [3, 2, 1]]),
            ([[1, -2, 3], [0, 4, -1]], [[2, 1, 0, -1], [3, -2, 5, 2], [1, 0, -3, 4]]),
            ([[5]], [[-3]]),
        ]
        for a, b in cases:
            res = run_algorithm("strassen_matrix", params={"A": a, "B": b})["result"]
            self.assertEqual(res["product"], _naive_matmul(a, b))
        default_spec = DESIGN_CATALOG["strassen_matrix"].defaults["params"]
        res_def = run_algorithm("strassen_matrix")["result"]
        self.assertEqual(res_def["product"], _naive_matmul(default_spec["A"], default_spec["B"]))
        empty_res = run_algorithm("strassen_matrix", params={"A": [], "B": []})["result"]
        self.assertEqual(empty_res["product"], [])

    def test_max_subarray_dc_against_brute_force(self) -> None:
        cases = [[], [7], [-3, -1, -2], [3, -1, 2, 3, 0], [-2, 1, -3, 4, -1, 2, 1, -5, 4]]
        rng = random.Random(202)
        cases += [[rng.randint(-15, 15) for _ in range(rng.randint(1, 18))] for _ in range(40)]
        for arr in cases:
            res = run_algorithm("max_subarray_dc", values=arr, trace_limit=2)["result"]
            if not arr:
                self.assertEqual(res, {"sum": 0, "start": None, "end": None})
            else:
                expected = max(sum(arr[i : j + 1]) for i in range(len(arr)) for j in range(i, len(arr)))
                self.assertEqual(res["sum"], expected)
                self.assertEqual(sum(arr[res["start"] : res["end"] + 1]), expected)

    def test_karatsuba_exact_multiplication(self) -> None:
        pairs = [(0, 12345), (9, 8), (1234, 5678), (-9876, 5432), (-111, -222), ("1234567890123", "9876543210987")]
        for x, y in pairs:
            res = run_algorithm("karatsuba_mult", params={"x": x, "y": y})["result"]
            self.assertEqual(res["product"], int(x) * int(y))

    def test_fft_matches_direct_dft_and_inverse_roundtrip(self) -> None:
        for sig in ([1.0], [1, 2, 3, 4], [0.5, -1.2, 3.3, 0.0, 2.1, -0.7, 4.4, -2.0], [1, 2, 3, 4, 5]):
            res = run_algorithm("fft_cooley_tukey", params={"signal": sig, "inverse": False})["result"]
            n = res["padded_n"]
            padded = [*sig, *([0.0] * (n - len(sig)))]
            oracle = _direct_dft([float(v) for v in padded], inverse=False)
            for k in range(n):
                self.assertAlmostEqual(res["real"][k], oracle[k].real, delta=1e-6)
                self.assertAlmostEqual(res["imag"][k], oracle[k].imag, delta=1e-6)

            freq = [[r, im] for r, im in zip(res["real"], res["imag"], strict=True)]
            inv = run_algorithm("fft_cooley_tukey", params={"signal": freq, "inverse": True})["result"]
            for k in range(n):
                self.assertAlmostEqual(inv["real"][k], float(padded[k]), delta=1e-6)
                self.assertAlmostEqual(inv["imag"][k], 0.0, delta=1e-6)

        empty_fft = run_algorithm("fft_cooley_tukey", params={"signal": []})["result"]
        self.assertEqual(empty_fft["padded_n"], 0)
        self.assertEqual(empty_fft["real"], [])


class GreedyTests(unittest.TestCase):
    def test_activity_and_interval_scheduling_optimal(self) -> None:
        act = run_algorithm("activity_selection")["result"]
        self.assertEqual(act["count"], 4)
        for (_, e1), (s2, _) in itertools.pairwise(act["intervals"]):
            self.assertLessEqual(e1, s2)
        self.assertEqual(run_algorithm("activity_selection", params={"activities": []})["result"]["count"], 0)

        iv_res = run_algorithm("interval_scheduling")["result"]
        ivs = DESIGN_CATALOG["interval_scheduling"].defaults["params"]["intervals"]
        best = 0
        for mask in range(1 << len(ivs)):
            sub = sorted([ivs[i] for i in range(len(ivs)) if mask & (1 << i)])
            if all(a[1] <= b[0] for a, b in itertools.pairwise(sub)):
                best = max(best, len(sub))
        self.assertEqual(iv_res["count"], best)

    def test_fractional_knapsack_and_edge_cases(self) -> None:
        res = run_algorithm("fractional_knapsack")["result"]
        self.assertAlmostEqual(res["max_value"], 240.0, places=6)
        self.assertEqual(run_algorithm("fractional_knapsack", params={"capacity": 0})["result"]["max_value"], 0.0)
        zero_wt = run_algorithm(
            "fractional_knapsack",
            params={"capacity": 5, "items": [{"name": "Free", "value": 10, "weight": 0}, {"name": "A", "value": 20, "weight": 10}]},
        )["result"]
        self.assertAlmostEqual(zero_wt["max_value"], 20.0, places=6)

    def test_job_sequencing_and_optimal_merge(self) -> None:
        job_res = run_algorithm("job_sequencing")["result"]
        self.assertEqual(job_res["total_profit"], 142)
        self.assertEqual(run_algorithm("job_sequencing", params={"jobs": []})["result"]["total_profit"], 0)

        merge_res = run_algorithm("optimal_merge_pattern")["result"]
        self.assertEqual(merge_res["total_cost"], 205)
        self.assertEqual(run_algorithm("optimal_merge_pattern", params={"sizes": [10]})["result"]["total_cost"], 0)

    def test_huffman_prefix_free_and_optimal_weighted_length(self) -> None:
        res = run_algorithm("huffman_coding")["result"]
        codes = res["codes"]
        code_list = list(codes.values())
        for i, c1 in enumerate(code_list):
            for j, c2 in enumerate(code_list):
                if i != j:
                    self.assertFalse(c2.startswith(c1), f"{c1!r} is a prefix of {c2!r}")
        # Standard CLRS textbook alphabet {a:45, b:13, c:12, d:16, e:9, f:5} -> 224 bits
        self.assertEqual(res["weighted_length"], 224)

        single = run_algorithm("huffman_coding", params={"frequencies": {"z": 7}})["result"]
        self.assertEqual(single["codes"], {"z": "0"})
        self.assertEqual(single["weighted_length"], 7)
        text_huff = run_algorithm("huffman_coding", params={"text": "abracadabra"})["result"]
        self.assertEqual(text_huff["symbols"], 5)
        empty = run_algorithm("huffman_coding", params={"frequencies": {}})["result"]
        self.assertEqual(empty["codes"], {})

    def test_coin_greedy_platforms_and_egyptian_fraction(self) -> None:
        cg = run_algorithm("coin_change_greedy")["result"]
        self.assertTrue(cg["exact"])
        self.assertEqual(sum(cg["coins_used"]), 93)
        self.assertEqual(cg["count"], 5)
        cg_fail = run_algorithm("coin_change_greedy", params={"coins": [2, 5], "amount": 3})["result"]
        self.assertFalse(cg_fail["exact"])
        self.assertEqual(cg_fail["coins_used"], [2])
        self.assertEqual(cg_fail["remaining"], 1)
        cg_none = run_algorithm("coin_change_greedy", params={"coins": [4, 5], "amount": 3})["result"]
        self.assertFalse(cg_none["exact"])
        self.assertEqual(cg_none["remaining"], 3)

        mp = run_algorithm("minimum_platforms")["result"]
        self.assertEqual(mp["min_platforms"], 3)
        self.assertEqual(run_algorithm("minimum_platforms", params={"arrivals": [], "departures": []})["result"]["min_platforms"], 0)

        for nr, dr in ((6, 14), (2, 3), (5, 121), (7, 3), (0, 5)):
            ef = run_algorithm("egyptian_fraction", params={"numerator": nr, "denominator": dr})["result"]
            total = ef["integer_part"] + sum((Fraction(1, d) for d in ef["denominators"]), Fraction(0))
            self.assertEqual(total, Fraction(nr, dr))
            self.assertEqual(len(ef["denominators"]), len(set(ef["denominators"])))


class DynamicProgrammingTests(unittest.TestCase):
    def test_fibonacci_memo_and_tabulation(self) -> None:
        a, b = 0, 1
        for n in range(15):
            r_memo = run_algorithm("fib_memoization", params={"n": n})["result"]
            r_tab = run_algorithm("fib_tabulation", params={"n": n})["result"]
            self.assertEqual(r_memo["value"], a)
            self.assertEqual(r_tab["value"], a)
            a, b = b, a + b

    def test_knapsack_01_and_unbounded_and_coin_change_dp(self) -> None:
        rng = random.Random(303)
        for _ in range(15):
            n = rng.randint(1, 8)
            weights = [rng.randint(1, 6) for _ in range(n)]
            values = [rng.randint(1, 20) for _ in range(n)]
            cap = rng.randint(0, 15)
            oracle = max(
                sum(values[i] for i in range(n) if mask & (1 << i))
                for mask in range(1 << n)
                if sum(weights[i] for i in range(n) if mask & (1 << i)) <= cap
            )
            dp_res = run_algorithm("knapsack_01", params={"capacity": cap, "weights": weights, "values": values})["result"]
            bb_res = run_algorithm("knapsack_branch_bound", params={"capacity": cap, "weights": weights, "values": values})["result"]
            self.assertEqual(dp_res["max_value"], oracle)
            self.assertEqual(bb_res["max_value"], oracle)
            self.assertEqual(sum(values[i] for i in dp_res["selected_indices"]), oracle)

        self.assertEqual(run_algorithm("knapsack_01", params={"capacity": 0})["result"]["max_value"], 0)
        self.assertEqual(run_algorithm("knapsack_01", params={"capacity": 10, "weights": [], "values": []})["result"]["max_value"], 0)

        ub = run_algorithm("unbounded_knapsack", params={"capacity": 8, "weights": [1, 3, 4, 5], "values": [10, 40, 50, 70]})["result"]
        self.assertEqual(ub["max_value"], 110)

        cc = run_algorithm("coin_change_dp", params={"coins": [1, 3, 4], "amount": 6})["result"]
        self.assertEqual(cc["min_coins"], 2)
        self.assertEqual(sum(cc["coins_used"]), 6)
        self.assertEqual(run_algorithm("coin_change_dp", params={"coins": [1, 2], "amount": 0})["result"]["min_coins"], 0)
        self.assertFalse(run_algorithm("coin_change_dp", params={"coins": [2], "amount": 3})["result"]["possible"])

    def test_string_dp_lcs_lcsubstr_edit_and_lps(self) -> None:
        lcs_res = run_algorithm("lcs_dp", params={"s1": "AGGTAB", "s2": "GXTXAYB"})["result"]
        self.assertEqual(lcs_res["length"], 4)
        self.assertEqual(len(lcs_res["lcs"]), 4)
        self.assertTrue(_is_subsequence(lcs_res["lcs"], "AGGTAB"))
        self.assertTrue(_is_subsequence(lcs_res["lcs"], "GXTXAYB"))
        self.assertEqual(run_algorithm("lcs_dp", params={"s1": "", "s2": "ABC"})["result"]["length"], 0)

        lcsub = run_algorithm("longest_common_substring", params={"s1": "ABABC", "s2": "BABCA"})["result"]
        self.assertEqual(lcsub["length"], 4)
        self.assertEqual(lcsub["substring"], "BABC")
        self.assertEqual(run_algorithm("longest_common_substring", params={"s1": "ABC", "s2": "XYZ"})["result"]["length"], 0)

        for s1, s2, exp in (("kitten", "sitting", 3), ("", "abc", 3), ("", "", 0), ("intention", "execution", 5), ("abc", "ac", 1)):
            ed = run_algorithm("edit_distance", params={"s1": s1, "s2": s2})["result"]
            self.assertEqual(ed["distance"], exp)
            self.assertEqual(len(ed["operations"]), exp)
            buf = list(s1)
            for op in ed["operations"]:
                kind, rest = op.split(" ", 1)
                body, idx_s = rest.rsplit("@", 1)
                pos = int(idx_s)
                if kind == "replace":
                    old, new = body.split("->")
                    self.assertEqual(buf[pos], old)
                    buf[pos] = new
                elif kind == "insert":
                    buf.insert(pos, body)
                elif kind == "delete":
                    self.assertEqual(buf[pos], body)
                    buf.pop(pos)
            self.assertEqual("".join(buf), s2)

        lps = run_algorithm("longest_palindromic_subseq", params={"s": "bbbab"})["result"]
        self.assertEqual(lps["length"], 4)
        self.assertEqual(lps["subsequence"], lps["subsequence"][::-1])
        self.assertTrue(_is_subsequence(lps["subsequence"], "bbbab"))
        self.assertEqual(run_algorithm("longest_palindromic_subseq", params={"s": ""})["result"]["length"], 0)

    def test_matrix_chain_rod_cutting_subset_partition_word_break(self) -> None:
        self.assertEqual(run_algorithm("matrix_chain_mult", params={"dims": [10, 30, 5, 60]})["result"]["min_cost"], 4500)
        self.assertEqual(run_algorithm("matrix_chain_mult", params={"dims": [40, 20, 30, 10, 30]})["result"]["min_cost"], 26000)

        rod = run_algorithm("rod_cutting", params={"prices": [1, 5, 8, 9, 10, 17, 17, 20], "length": 8})["result"]
        self.assertEqual(rod["max_revenue"], 22)
        self.assertEqual(sum(rod["cuts"]), 8)

        sub_ok = run_algorithm("subset_sum_dp", params={"nums": [3, 34, 4, 12, 5, 2], "target": 9})["result"]
        self.assertTrue(sub_ok["possible"])
        self.assertEqual(sum(sub_ok["subset"]), 9)
        sub_neg = run_algorithm("subset_sum_dp", params={"nums": [5, -2, 3], "target": 1})["result"]
        self.assertTrue(sub_neg["possible"])
        self.assertEqual(sum(sub_neg["subset"]), 1)

        eq_ok = run_algorithm("equal_sum_partition", params={"nums": [1, 5, 11, 5]})["result"]
        self.assertTrue(eq_ok["possible"])
        self.assertEqual(sum(eq_ok["partition_a"]), sum(eq_ok["partition_b"]))
        self.assertFalse(run_algorithm("equal_sum_partition", params={"nums": [1, 2, 5]})["result"]["possible"])

        wb = run_algorithm("word_break_dp")["result"]
        self.assertTrue(wb["possible"])
        self.assertEqual("".join(wb["segmentation"]), "applepenapple")
        self.assertFalse(
            run_algorithm("word_break_dp", params={"s": "catsandog", "word_dict": ["cats", "dog", "sand", "and", "cat"]})["result"]["possible"]
        )

    def test_grid_house_robber_bool_egg_bitmask_digit_tree_interval_dp(self) -> None:
        mps = run_algorithm("min_path_sum_dp")["result"]
        self.assertEqual(mps["min_sum"], 7)
        self.assertEqual(mps["path"][0], [0, 0])
        self.assertEqual(mps["path"][-1], [2, 2])

        self.assertEqual(run_algorithm("unique_paths_dp", params={"rows": 3, "cols": 7})["result"]["paths"], 28)
        obs = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
        self.assertEqual(run_algorithm("unique_paths_dp", params={"obstacles": obs})["result"]["paths"], 2)

        hr = run_algorithm("house_robber", params={"nums": [2, 7, 9, 3, 1]})["result"]
        self.assertEqual(hr["max_amount"], 12)
        self.assertTrue(all(b - a >= 2 for a, b in itertools.pairwise(hr["robbed_indices"])))

        bp = run_algorithm("boolean_parenthesization", params={"symbols": "TTFT", "operators": "|&^"})["result"]
        self.assertEqual(bp, {"ways_true": 4, "ways_false": 1})
        self.assertEqual(run_algorithm("boolean_parenthesization", params={"expr": "T&F^T"})["result"], {"ways_true": 2, "ways_false": 0})
        self.assertEqual(run_algorithm("boolean_parenthesization", params={"expr": "T^T&F"})["result"], {"ways_true": 1, "ways_false": 1})

        self.assertEqual(run_algorithm("egg_dropping", params={"eggs": 2, "floors": 6})["result"]["min_trials"], 3)
        self.assertEqual(run_algorithm("egg_dropping", params={"eggs": 2, "floors": 10})["result"]["min_trials"], 4)
        self.assertEqual(run_algorithm("egg_dropping", params={"eggs": 3, "floors": 14})["result"]["min_trials"], 4)

        mat = [[9, 2, 7, 8], [6, 4, 3, 7], [5, 8, 1, 8], [7, 6, 9, 4]]
        oracle_assign = min(sum(mat[w][perm[w]] for w in range(4)) for perm in itertools.permutations(range(4)))
        bm = run_algorithm("bitmask_dp_assignment", params={"cost_matrix": mat})["result"]
        bb_assign = run_algorithm("assignment_branch_bound", params={"cost_matrix": mat})["result"]
        self.assertEqual(bm["min_cost"], oracle_assign)
        self.assertEqual(bb_assign["min_cost"], oracle_assign)
        self.assertEqual(sorted(bm["assignment"]), [0, 1, 2, 3])
        self.assertEqual(sorted(bb_assign["assignment"]), [0, 1, 2, 3])

        for low, high, s_target in ((1, 50, 5), (0, 100, 0), (15, 130, 8)):
            expected_cnt = sum(1 for x in range(low, high + 1) if sum(int(d) for d in str(x)) == s_target)
            dd = run_algorithm("digit_dp_count", params={"low": low, "high": high, "digit_sum_target": s_target})["result"]
            self.assertEqual(dd["count"], expected_cnt)

        edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]]
        weights = [10, 4, 5, 8, 2, 7, 3]
        oracle_mwis = max(
            sum(weights[i] for i in range(7) if mask & (1 << i))
            for mask in range(1 << 7)
            if not any((mask & (1 << u)) and (mask & (1 << v)) for u, v in edges)
        )
        tdp = run_algorithm("tree_dp_independent_set", params={"n": 7, "edges": edges, "weights": weights})["result"]
        self.assertEqual(tdp["max_weight"], oracle_mwis)
        sel = set(tdp["selected_nodes"])
        self.assertFalse(any(u in sel and v in sel for u, v in edges))

        self.assertEqual(run_algorithm("interval_dp_burst_balloons", params={"nums": [3, 1, 5, 8]})["result"]["max_coins"], 167)
        self.assertEqual(run_algorithm("interval_dp_burst_balloons", params={"nums": []})["result"]["max_coins"], 0)


class BacktrackingAndBranchBoundTests(unittest.TestCase):
    def test_n_queens_and_las_vegas_nqueens(self) -> None:
        for n in (1, 4, 5, 8):
            res = run_algorithm("n_queens", params={"n": n})["result"]
            self.assertTrue(res["solved"])
            self.assertTrue(_valid_n_queens(res["queens"]))

            lv = run_algorithm("las_vegas_nqueens", params={"n": n, "seed": 42})["result"]
            self.assertTrue(lv["solved"])
            self.assertTrue(_valid_n_queens(lv["queens"]))

        for n in (2, 3):
            self.assertFalse(run_algorithm("n_queens", params={"n": n})["result"]["solved"])
            self.assertFalse(run_algorithm("las_vegas_nqueens", params={"n": n})["result"]["solved"])

    def test_sudoku_solver_constraints(self) -> None:
        initial = DESIGN_CATALOG["sudoku_solver"].defaults["params"]["board"]
        res = run_algorithm("sudoku_solver")["result"]
        self.assertTrue(res["solved"])
        solved = res["board"]
        for r in range(9):
            self.assertEqual(set(solved[r]), set(range(1, 10)))
            for c in range(9):
                if initial[r][c] != 0:
                    self.assertEqual(solved[r][c], initial[r][c])
        for c in range(9):
            self.assertEqual({solved[r][c] for r in range(9)}, set(range(1, 10)))
        for br in range(0, 9, 3):
            for bc in range(0, 9, 3):
                self.assertEqual({solved[br + dr][bc + dc] for dr in range(3) for dc in range(3)}, set(range(1, 10)))

        bad = [[5 if c < 2 else 0 for c in range(4)] for _ in range(4)]
        self.assertFalse(run_algorithm("sudoku_solver", params={"board": bad})["result"]["solved"])

    def test_rat_maze_word_search_knights_hanoi_coloring_crossword(self) -> None:
        maze_res = run_algorithm("rat_in_maze")["result"]
        self.assertTrue(maze_res["found"])
        self.assertEqual(maze_res["path"][0], [0, 0])
        self.assertEqual(maze_res["path"][-1], [3, 3])
        for (r1, c1), (r2, c2) in itertools.pairwise(maze_res["path"]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)
        self.assertFalse(run_algorithm("rat_in_maze", params={"maze": [[1, 0], [0, 1]]})["result"]["found"])

        sub_res = run_algorithm("subset_generation", params={"nums": [1, 2, 3]})["result"]
        self.assertEqual(sub_res["count"], 8)
        perm_res = run_algorithm("permutation_generation", params={"nums": [1, 2, 3]})["result"]
        self.assertEqual(perm_res["count"], 6)
        comb_res = run_algorithm("combination_sum", params={"candidates": [2, 3, 6, 7], "target": 7})["result"]
        self.assertEqual(comb_res["count"], 2)
        self.assertTrue(all(sum(c) == 7 for c in comb_res["combinations"]))

        ws_ok = run_algorithm("word_search_grid")["result"]
        self.assertTrue(ws_ok["found"])
        self.assertEqual(len(ws_ok["path"]), 6)
        self.assertFalse(run_algorithm("word_search_grid", params={"word": "ABCB"})["result"]["found"])

        kt5 = run_algorithm("knights_tour", params={"n": 5, "start": [0, 0]})["result"]
        self.assertTrue(kt5["solved"])
        self.assertEqual(len(kt5["path"]), 25)
        self.assertEqual(len({tuple(p) for p in kt5["path"]}), 25)
        for (r1, c1), (r2, c2) in itertools.pairwise(kt5["path"]):
            self.assertEqual({abs(r1 - r2), abs(c1 - c2)}, {1, 2})
        kt4 = run_algorithm("knights_tour", params={"n": 4, "start": [0, 0]})["result"]
        self.assertFalse(kt4["solved"])

        hanoi = run_algorithm("tower_of_hanoi", params={"n": 3})["result"]
        self.assertEqual(hanoi["move_count"], 7)
        pegs = {"A": [3, 2, 1], "B": [], "C": []}
        for mv in hanoi["moves"]:
            disc = pegs[mv["from"]].pop()
            self.assertEqual(disc, mv["disc"])
            self.assertTrue(not pegs[mv["to"]] or pegs[mv["to"]][-1] > disc)
            pegs[mv["to"]].append(disc)
        self.assertEqual(pegs["C"], [3, 2, 1])

        adj_k3 = [[0, 1, 1], [1, 0, 1], [1, 1, 0]]
        self.assertFalse(run_algorithm("m_coloring", params={"adjacency": adj_k3, "m": 2})["result"]["solvable"])
        mc3 = run_algorithm("m_coloring", params={"adjacency": adj_k3, "m": 3})["result"]
        self.assertTrue(mc3["solvable"])
        self.assertEqual(len(set(mc3["colors"])), 3)

        pp = run_algorithm("palindrome_partitioning", params={"s": "aab"})["result"]
        self.assertEqual(pp["partitions"], [["a", "a", "b"], ["aa", "b"]])

        cw = run_algorithm("crossword_solver")["result"]
        self.assertTrue(cw["solved"])
        self.assertFalse(any("-" in row for row in cw["board"]))

    def test_job_scheduling_bb_matches_brute_force(self) -> None:
        jobs = [
            {"id": "J1", "deadline": 2, "penalty": 5, "duration": 1},
            {"id": "J2", "deadline": 1, "penalty": 10, "duration": 1},
            {"id": "J3", "deadline": 2, "penalty": 6, "duration": 2},
            {"id": "J4", "deadline": 4, "penalty": 3, "duration": 1},
        ]
        ordered = sorted(jobs, key=lambda j: j["deadline"])
        best_pen = math.inf
        for mask in range(1 << len(ordered)):
            t = 0
            pen = 0
            ok = True
            for i, job in enumerate(ordered):
                if mask & (1 << i):
                    t += job["duration"]
                    if t > job["deadline"]:
                        ok = False
                        break
                else:
                    pen += job["penalty"]
            if ok:
                best_pen = min(best_pen, pen)
        res = run_algorithm("job_scheduling_bb", params={"jobs": jobs})["result"]
        self.assertEqual(res["min_penalty"], best_pen)
        self.assertEqual(run_algorithm("job_scheduling_bb", params={"jobs": []})["result"]["min_penalty"], 0)


class RandomizedTests(unittest.TestCase):
    def test_randomized_quicksort_and_quickselect(self) -> None:
        rng = random.Random(77)
        cases = [[], [5], [2, 2, 2], [5] * 64, [-1000000, 1000000, 0], [-3, -1, -2], [3, -1, 2, 3, 0]]
        cases += [[rng.randint(-1000, 1000) for _ in range(rng.randint(0, 40))] for _ in range(25)]
        for arr in cases:
            self.assertEqual(run_algorithm("randomized_quicksort", values=arr, trace_limit=2)["result"], sorted(arr))
            if arr:
                s = sorted(arr)
                for k in (1, len(arr) // 2 + 1, len(arr)):
                    self.assertEqual(run_algorithm("randomized_quickselect", values=arr, target=k, trace_limit=2)["result"], s[k - 1])
        self.assertIsNone(run_algorithm("randomized_quickselect", values=[], target=1)["result"])
        self.assertIsNone(run_algorithm("randomized_quickselect", values=[1, 2, 3], target=0)["result"])
        self.assertIsNone(run_algorithm("randomized_quickselect", values=[1, 2, 3], target=4)["result"])

    def test_miller_rabin_primes_and_carmichael_composites(self) -> None:
        for p in (2, 3, 5, 97, 7919, 104729):
            self.assertTrue(run_algorithm("miller_rabin", params={"n": p, "rounds": 8, "seed": 42})["result"]["is_prime"])
        for c in (1, 4, 15, 561, 1105, 1729, 2821):
            self.assertFalse(run_algorithm("miller_rabin", params={"n": c, "rounds": 8, "seed": 42})["result"]["is_prime"])

    def test_monte_carlo_pi_karger_min_cut_and_reservoir_sampling_deterministic(self) -> None:
        pi1 = run_algorithm("monte_carlo_pi", params={"samples": 500, "seed": 123})["result"]
        pi2 = run_algorithm("monte_carlo_pi", params={"samples": 500, "seed": 123})["result"]
        self.assertEqual(pi1, pi2)
        self.assertTrue(2.5 <= pi1["pi_estimate"] <= 3.7)

        k1 = run_algorithm("karger_min_cut")["result"]
        k2 = run_algorithm("karger_min_cut")["result"]
        self.assertEqual(k1, k2)
        self.assertEqual(k1["cut_size"], 1)
        self.assertEqual(sorted(k1["partitions"][0] + k1["partitions"][1]), ["A", "B", "C", "D", "E", "F"])

        c4 = {"nodes": ["1", "2", "3", "4"], "edges": [["1", "2", 1], ["2", "3", 1], ["3", "4", 1], ["4", "1", 1]], "directed": False}
        self.assertEqual(run_algorithm("karger_min_cut", graph=c4, params={"seed": 42, "trials": 16})["result"]["cut_size"], 2)
        disc = {"nodes": ["A", "B", "C"], "edges": [["A", "B", 1]], "directed": False}
        self.assertEqual(run_algorithm("karger_min_cut", graph=disc)["result"]["cut_size"], 0)
        self.assertEqual(run_algorithm("karger_min_cut", graph={"nodes": [], "edges": []})["result"]["cut_size"], 0)
        weighted_bridge = {
            "nodes": ["A", "B", "C", "D"],
            "edges": [["A", "B", 10], ["A", "C", 10], ["B", "C", 10], ["C", "D", 2]],
            "directed": False,
        }
        self.assertEqual(run_algorithm("karger_min_cut", graph=weighted_bridge, params={"seed": 42, "trials": 16})["result"]["cut_size"], 2)

        rs1 = run_algorithm("reservoir_sampling", params={"stream": list(range(50)), "k": 5, "seed": 99})["result"]
        rs2 = run_algorithm("reservoir_sampling", params={"stream": list(range(50)), "k": 5, "seed": 99})["result"]
        self.assertEqual(rs1, rs2)
        self.assertEqual(len(rs1["reservoir"]), 5)
        self.assertTrue(set(rs1["reservoir"]).issubset(set(range(50))))
        self.assertEqual(run_algorithm("reservoir_sampling", params={"stream": [], "k": 3})["result"]["reservoir"], [])


if __name__ == "__main__":
    unittest.main()
