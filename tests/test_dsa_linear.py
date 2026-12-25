"""Contract, Pyodide stdlib purity, and reference-correctness tests for algotrace.dsa_linear."""

from __future__ import annotations

import itertools
import math
import random
import unittest
from pathlib import Path
from typing import ClassVar

from algotrace.algorithms import (
    CATALOG,
    RUNNERS,
    compare_sorts,
    register_module,
    run_algorithm,
)
from algotrace.dsa_linear import DSA_LINEAR_CATALOG, DSA_LINEAR_RUNNERS
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parent.parent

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

EXPECTED_SORT_KEYS: frozenset[str] = frozenset(
    {
        "cycle_sort",
        "tree_sort",
        "pigeonhole",
        "tim_sort",
        "intro_sort",
        "bitonic_sort",
        "strand_sort",
        "pancake_sort",
    }
)

EXPECTED_SEARCH_KEYS: frozenset[str] = frozenset(
    {
        "recursive_binary",
        "iterative_binary",
        "lower_bound_search",
        "upper_bound_search",
        "hash_search",
        "bst_search",
    }
)

EXPECTED_ARRAY_KEYS: frozenset[str] = frozenset(
    {
        "array_insertion",
        "array_deletion",
        "difference_array",
        "two_pointer_pair",
        "dutch_national_flag",
        "max_product_subarray",
        "binary_search_answer",
        "next_permutation",
        "inversion_count",
        "quickselect",
    }
)

EXPECTED_LL_KEYS: frozenset[str] = frozenset(
    {
        "sll_traversal",
        "dll_traversal",
        "cll_traversal",
        "ll_insert_begin",
        "ll_insert_end",
        "ll_insert_pos",
        "ll_delete_begin",
        "ll_delete_end",
        "ll_delete_pos",
        "ll_reverse_iter",
        "ll_reverse_rec",
        "floyd_cycle_detection",
        "ll_middle_node",
        "ll_remove_loop",
        "ll_merge_sorted",
        "ll_intersection",
        "ll_palindrome",
        "lru_cache",
    }
)

EXPECTED_STACK_KEYS: frozenset[str] = frozenset(
    {
        "stack_ops",
        "infix_to_postfix",
        "infix_to_prefix",
        "postfix_eval",
        "prefix_eval",
        "balanced_parens",
        "next_greater",
        "next_smaller",
        "prev_greater",
        "prev_smaller",
        "stock_span",
        "largest_histogram",
        "min_stack",
        "monotonic_stack",
    }
)

EXPECTED_QUEUE_KEYS: frozenset[str] = frozenset(
    {
        "simple_queue",
        "circular_queue",
        "deque_ops",
        "priority_queue_ops",
        "queue_using_stacks",
        "stack_using_queues",
        "sliding_window_max",
        "first_non_repeating_stream",
        "monotonic_queue",
    }
)

EXPECTED_ALL_KEYS: frozenset[str] = (
    EXPECTED_SORT_KEYS
    | EXPECTED_SEARCH_KEYS
    | EXPECTED_ARRAY_KEYS
    | EXPECTED_LL_KEYS
    | EXPECTED_STACK_KEYS
    | EXPECTED_QUEUE_KEYS
)


class _RegisteredDSALinearMixin(unittest.TestCase):
    """Temporarily registers DSA_LINEAR entries into CATALOG/RUNNERS if not yet wired in."""

    _added_keys: ClassVar[list[str]] = []

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._added_keys = [k for k in DSA_LINEAR_CATALOG if k not in CATALOG]
        if cls._added_keys:
            register_module(
                {k: DSA_LINEAR_CATALOG[k] for k in cls._added_keys},
                {k: DSA_LINEAR_RUNNERS[k] for k in cls._added_keys},
            )

    @classmethod
    def tearDownClass(cls):
        for k in cls._added_keys:
            CATALOG.pop(k, None)
            RUNNERS.pop(k, None)
        cls._added_keys = []
        super().tearDownClass()


class DSALinearContractTests(_RegisteredDSALinearMixin):
    def test_pure_stdlib_for_pyodide(self):
        assert_pure_stdlib(ROOT / "algotrace")

    def test_catalog_keys_counts_and_disjoint_from_baseline(self):
        self.assertEqual(len(EXPECTED_ALL_KEYS), 65)
        self.assertEqual(set(DSA_LINEAR_CATALOG), EXPECTED_ALL_KEYS)
        self.assertEqual(set(DSA_LINEAR_RUNNERS), EXPECTED_ALL_KEYS)
        self.assertTrue(BASELINE_36_KEYS.isdisjoint(DSA_LINEAR_CATALOG))
        titles = [spec.title for spec in DSA_LINEAR_CATALOG.values()]
        self.assertEqual(len(titles), len(set(titles)))

    def test_contract_and_smoke_runs_for_all_65_algorithms(self):
        for key, spec in DSA_LINEAR_CATALOG.items():
            with self.subTest(algorithm=key):
                assert_algorithm_contract(key, spec)
                if spec.input_mode == "array":
                    sample = [1, 2, 2, 3, 5] if spec.sorted_input else [3, -1, 2, 3, 0]
                    target = 2 if spec.category == "search" else spec.parameter_default if spec.parameter else None
                    assert_valid_run_result(key, spec, values=sample, target=target, trace_limit=50)
                    assert_valid_run_result(key, spec, values=[], target=target, trace_limit=2)
                    assert_valid_run_result(key, spec, values=[7], target=target, trace_limit=2)
                else:
                    assert_valid_run_result(key, spec, values=[3, -1, 2, 3, 0], target=99, trace_limit=50)
                    assert_valid_run_result(key, spec, values=[], target=0, trace_limit=2)

    def test_direct_registration_rejects_duplicate_keys(self):
        dup_key = next(iter(DSA_LINEAR_CATALOG))
        with self.assertRaises(ValueError):
            register_module({dup_key: DSA_LINEAR_CATALOG[dup_key]}, {dup_key: DSA_LINEAR_RUNNERS[dup_key]})


class SortingTests(_RegisteredDSALinearMixin):
    def test_all_sorts_against_python_reference_and_non_power_of_two(self):
        rng = random.Random(2026)
        cases = [list(c) for n in range(5) for c in itertools.product((-1, 0, 1), repeat=n)]
        # Explicit coverage of power-of-2 and non-power-of-2 lengths for bitonic & others
        for length in range(0, 34):
            cases.append([rng.randint(-50, 50) for _ in range(length)])
        cases += [
            list(range(128)),
            list(range(128, 0, -1)),
            [1_000_000] * 128,
            [-1_000_000, 1_000_000, 0, -500_000, 500_000],
            [rng.randint(-1_000_000, 1_000_000) for _ in range(60)],
        ]
        for name in sorted(EXPECTED_SORT_KEYS):
            for values in cases:
                if name == "pigeonhole" and values and max(values) - min(values) > 4095:
                    continue
                with self.subTest(algorithm=name, n=len(values)):
                    original = values.copy()
                    res = run_algorithm(name, values, trace_limit=5)
                    self.assertEqual(res["result"], sorted(values))
                    self.assertEqual(res["events"][-1]["array"], sorted(values))
                    self.assertEqual(values, original)

    def test_pigeonhole_range_guard_and_compare_sorts(self):
        self.assertEqual(run_algorithm("pigeonhole", [-2048, 2047])["result"], [-2048, 2047])
        with self.assertRaisesRegex(ValueError, "4096"):
            run_algorithm("pigeonhole", [-2048, 2048])
        rows = compare_sorts([-1_000_000, 1_000_000, 5])
        skipped = {row["algorithm"] for row in rows if "skipped" in row}
        self.assertEqual(skipped, {"counting", "pigeonhole"})
        for row in rows:
            if "skipped" not in row:
                self.assertEqual(row["result"], [-1_000_000, 5, 1_000_000])


class SearchingTests(_RegisteredDSALinearMixin):
    def test_all_searches_exhaustive_sorted_arrays(self):
        cases = [list(c) for n in range(6) for c in itertools.combinations_with_replacement(range(-2, 3), n)]
        cases += [[], [7], [-1_000_000, 0, 1_000_000], [3] * 128, list(range(128))]
        for name in sorted(EXPECTED_SEARCH_KEYS):
            for values in cases:
                for target in (-1_000_000, -3, -2, 0, 1, 2, 3, 7, 127, 128, 1_000_000):
                    with self.subTest(algorithm=name, values=values, target=target):
                        run = run_algorithm(name, values, target, trace_limit=5)
                        ans = run["result"]
                        if target not in values:
                            self.assertEqual(ans, -1)
                        elif name == "lower_bound_search":
                            self.assertEqual(ans, values.index(target))
                        elif name == "upper_bound_search":
                            last_idx = len(values) - 1 - values[::-1].index(target)
                            self.assertEqual(ans, last_idx)
                        else:
                            self.assertGreaterEqual(ans, 0)
                            self.assertLess(ans, len(values))
                            self.assertEqual(values[ans], target)
                        for ev in run["events"]:
                            self.assertTrue(all(0 <= idx < len(ev["array"]) for idx in ev["active"]))

    def test_sorted_searches_reject_unsorted_and_structure_searches_accept_unsorted(self):
        for name in ("recursive_binary", "iterative_binary", "lower_bound_search", "upper_bound_search"):
            with self.subTest(algorithm=name), self.assertRaisesRegex(ValueError, "ascending"):
                run_algorithm(name, [5, 1, 3], 3)

        unsorted_cases = [[], [7], [3, -1, 2, 3, 0], [5, 1, 3, -100, 5, 42]]
        for name in ("hash_search", "bst_search"):
            for values in unsorted_cases:
                for target in (-100, -1, 0, 3, 7, 42, 99):
                    with self.subTest(algorithm=name, values=values, target=target):
                        run = run_algorithm(name, values, target, trace_limit=20)
                        ans = run["result"]
                        if target not in values:
                            self.assertEqual(ans, -1)
                        else:
                            self.assertEqual(values[ans], target)
                        for ev in run["events"]:
                            self.assertEqual(ev["active"], [])


class ArrayTests(_RegisteredDSALinearMixin):
    def test_all_array_algorithms_never_raise_on_edge_inputs(self):
        for name in sorted(EXPECTED_ARRAY_KEYS):
            for values in ([3, -1, 2, 3, 0], [], [7]):
                for target in (-5, 0, 1, 3, 99):
                    with self.subTest(algorithm=name, values=values, target=target):
                        run = run_algorithm(name, values, target, trace_limit=10)
                        self.assertEqual(run["events"][-1]["kind"], "complete")

    def test_array_insertion_and_deletion(self):
        self.assertEqual(run_algorithm("array_insertion", [1, 3, 5, 7], 4)["result"], [1, 3, 4, 5, 7])
        self.assertEqual(run_algorithm("array_insertion", [], 42)["result"], [42])
        self.assertEqual(run_algorithm("array_insertion", [7], 2)["result"], [2, 7])
        self.assertEqual(run_algorithm("array_insertion", [3, -1, 2], 1)["result"], [1, 3, -1, 2])

        self.assertEqual(run_algorithm("array_deletion", [4, 1, 3, 7, 3], 3)["result"], [4, 1, 7, 3])
        self.assertEqual(run_algorithm("array_deletion", [4, 1, 3], 99)["result"], [4, 1, 3])
        self.assertEqual(run_algorithm("array_deletion", [7], 7)["result"], [])
        self.assertEqual(run_algorithm("array_deletion", [], 7)["result"], [])

    def test_difference_array_and_dutch_national_flag(self):
        self.assertEqual(run_algorithm("difference_array", [10, 20, 30, 40, 50], 5)["result"], [10, 25, 35, 45, 50])
        self.assertEqual(run_algorithm("difference_array", [7], -3)["result"], [4])
        self.assertEqual(run_algorithm("difference_array", [], 5)["result"], [])

        dnf = run_algorithm("dutch_national_flag", [2, 0, 2, 1, 1, 0])["result"]
        self.assertEqual(dnf, [0, 0, 1, 1, 2, 2])
        res = run_algorithm("dutch_national_flag", [3, -1, 2, 3, 0], 2)["result"]
        self.assertEqual(sorted(res), [-1, 0, 2, 3, 3])
        lt_end = next((i for i, x in enumerate(res) if x >= 2), len(res))
        gt_start = next((i for i, x in enumerate(res) if x > 2), len(res))
        self.assertTrue(all(x < 2 for x in res[:lt_end]))
        self.assertTrue(all(x == 2 for x in res[lt_end:gt_start]))
        self.assertTrue(all(x > 2 for x in res[gt_start:]))

    def test_two_pointer_pair_against_brute_force(self):
        rng = random.Random(101)
        for _ in range(80):
            values = [rng.randint(-10, 10) for _ in range(rng.randrange(14))]
            target = rng.randint(-20, 20)
            exists = any(values[i] + values[j] == target for i in range(len(values)) for j in range(i + 1, len(values)))
            res = run_algorithm("two_pointer_pair", values, target, trace_limit=5)["result"]
            self.assertEqual(res is not None, exists)
            if exists:
                i, j = res["indices"]
                self.assertLess(i, j)
                self.assertEqual(values[i] + values[j], target)
                self.assertEqual(res["values"], [values[i], values[j]])

    def test_max_product_subarray_against_brute_force(self):
        for n in range(6):
            for tup in itertools.product((-2, -1, 0, 2, 3), repeat=n):
                values = list(tup)
                res = run_algorithm("max_product_subarray", values, trace_limit=5)["result"]
                if not values:
                    self.assertEqual(res, {"product": 0, "start": None, "end": None})
                else:
                    expected = max(math.prod(values[i : j + 1]) for i in range(n) for j in range(i, n))
                    self.assertEqual(res["product"], expected)
                    self.assertEqual(math.prod(values[res["start"] : res["end"] + 1]), expected)

    def test_binary_search_answer_and_quickselect_and_inversions_and_next_perm(self):
        self.assertEqual(run_algorithm("binary_search_answer", [7, 2, 5, 10, 8], 2)["result"]["capacity"], 18)
        self.assertEqual(run_algorithm("binary_search_answer", [7, 2, 5, 10, 8], 3)["result"]["capacity"], 14)
        self.assertEqual(run_algorithm("binary_search_answer", [7], 1)["result"]["capacity"], 7)
        self.assertEqual(run_algorithm("binary_search_answer", [], 3)["result"]["capacity"], 0)
        self.assertIsNone(run_algorithm("binary_search_answer", [1, 2, 3], 0)["result"])
        self.assertIsNone(run_algorithm("binary_search_answer", [1, 2, 3], -2)["result"])

        # next_permutation full cycle on [1, 2, 3]
        seq = [1, 2, 3]
        seen = [seq.copy()]
        for _ in range(6):
            seq = run_algorithm("next_permutation", seq)["result"]
            seen.append(seq.copy())
        self.assertEqual(seen[:-1], [list(p) for p in itertools.permutations([1, 2, 3])])
        self.assertEqual(seen[-1], [1, 2, 3])
        self.assertEqual(run_algorithm("next_permutation", [1, 1, 2])["result"], [1, 2, 1])

        # inversion_count against O(n^2) oracle
        rng = random.Random(55)
        for _ in range(40):
            values = [rng.randint(-20, 20) for _ in range(rng.randrange(20))]
            expected = sum(1 for i in range(len(values)) for j in range(i + 1, len(values)) if values[i] > values[j])
            self.assertEqual(run_algorithm("inversion_count", values, trace_limit=5)["result"], expected)

        # quickselect against sorted()[k-1] + out-of-range
        for values in ([3, -1, 2, 3, 0], [7], [4, 4, 4, 4], list(range(15, 0, -1))):
            ordered = sorted(values)
            for k in range(1, len(values) + 1):
                self.assertEqual(run_algorithm("quickselect", values, k)["result"], ordered[k - 1])
            self.assertIsNone(run_algorithm("quickselect", values, 0)["result"])
            self.assertIsNone(run_algorithm("quickselect", values, len(values) + 1)["result"])
        self.assertIsNone(run_algorithm("quickselect", [], 1)["result"])


class LinkedListTests(_RegisteredDSALinearMixin):
    def test_traversals_insertions_deletions_reversals(self):
        self.assertEqual(run_algorithm("sll_traversal", params={"nodes": [1, 2, 3]})["result"]["visited"], [1, 2, 3])
        self.assertEqual(run_algorithm("sll_traversal", params={"nodes": []})["result"]["visited"], [])

        dll = run_algorithm("dll_traversal", params={"nodes": [10, 20, 30]})["result"]
        self.assertEqual(dll["forward"], [10, 20, 30])
        self.assertEqual(dll["backward"], [30, 20, 10])

        cll = run_algorithm("cll_traversal", params={"nodes": [5, 10, 15]})["result"]
        self.assertEqual(cll, {"visited": [5, 10, 15], "length": 3, "circular": True})

        self.assertEqual(run_algorithm("ll_insert_begin", params={"nodes": [2, 3], "value": 1})["result"]["items"], [1, 2, 3])
        self.assertEqual(run_algorithm("ll_insert_begin", params={"nodes": [], "value": 9})["result"]["items"], [9])
        self.assertEqual(run_algorithm("ll_insert_end", params={"nodes": [1, 2], "value": 3})["result"]["items"], [1, 2, 3])
        self.assertEqual(run_algorithm("ll_insert_end", params={"nodes": [], "value": 9})["result"]["items"], [9])
        self.assertEqual(run_algorithm("ll_insert_pos", params={"nodes": [1, 3, 4], "value": 2, "position": 1})["result"]["items"], [1, 2, 3, 4])
        self.assertEqual(run_algorithm("ll_insert_pos", params={"nodes": [1, 2], "value": 9, "position": 99})["result"]["items"], [1, 2, 9])

        self.assertEqual(run_algorithm("ll_delete_begin", params={"nodes": [1, 2, 3]})["result"]["items"], [2, 3])
        self.assertIsNone(run_algorithm("ll_delete_begin", params={"nodes": []})["result"]["deleted"])
        self.assertEqual(run_algorithm("ll_delete_end", params={"nodes": [1, 2, 3]})["result"]["items"], [1, 2])
        self.assertEqual(run_algorithm("ll_delete_end", params={"nodes": [5]})["result"], {"items": [], "deleted": 5})
        self.assertEqual(run_algorithm("ll_delete_pos", params={"nodes": [10, 20, 30], "position": 1})["result"]["items"], [10, 30])
        self.assertIsNone(run_algorithm("ll_delete_pos", params={"nodes": [10, 20], "position": 5})["result"]["deleted"])

        self.assertEqual(run_algorithm("ll_reverse_iter", params={"nodes": [1, 2, 3, 4]})["result"]["items"], [4, 3, 2, 1])
        self.assertEqual(run_algorithm("ll_reverse_rec", params={"nodes": [1, 2, 3, 4]})["result"]["items"], [4, 3, 2, 1])
        self.assertEqual(run_algorithm("ll_reverse_rec", params={"nodes": []})["result"]["items"], [])

    def test_cycle_middle_merge_intersection_palindrome_lru(self):
        cyc = run_algorithm("floyd_cycle_detection", params={"nodes": [1, 2, 3, 4, 5], "cycle_index": 2})["result"]
        self.assertTrue(cyc["has_cycle"])
        self.assertEqual(cyc["cycle_start_index"], 2)
        self.assertEqual(cyc["cycle_start_value"], 3)

        cyc_head = run_algorithm("floyd_cycle_detection", params={"nodes": [10, 20, 30], "cycle_index": 0})["result"]
        self.assertTrue(cyc_head["has_cycle"])
        self.assertEqual(cyc_head["cycle_start_index"], 0)

        no_cyc = run_algorithm("floyd_cycle_detection", params={"nodes": [1, 2, 3], "cycle_index": -1})["result"]
        self.assertFalse(no_cyc["has_cycle"])

        self.assertEqual(run_algorithm("ll_middle_node", params={"nodes": [1, 2, 3, 4, 5]})["result"], {"index": 2, "value": 3})
        self.assertEqual(run_algorithm("ll_middle_node", params={"nodes": [1, 2, 3, 4, 5, 6]})["result"], {"index": 3, "value": 4})

        rem = run_algorithm("ll_remove_loop", params={"nodes": [1, 2, 3, 4, 5], "cycle_index": 0})["result"]
        self.assertEqual(rem, {"had_cycle": True, "removed_loop_at": 0, "items": [1, 2, 3, 4, 5]})
        self.assertEqual(run_algorithm("ll_remove_loop", params={"nodes": [42], "cycle_index": 0})["result"], {"had_cycle": True, "removed_loop_at": 0, "items": [42]})
        self.assertEqual(run_algorithm("ll_remove_loop", params={"nodes": [1, 2], "cycle_index": -1})["result"], {"had_cycle": False, "removed_loop_at": None, "items": [1, 2]})

        merged = run_algorithm("ll_merge_sorted", params={"list1": [1, 5, 9], "list2": [2, 5, 8]})["result"]
        self.assertEqual(merged["items"], [1, 2, 5, 5, 8, 9])
        self.assertEqual(run_algorithm("ll_merge_sorted", params={"list1": [], "list2": [2, 3]})["result"]["items"], [2, 3])

        inter = run_algorithm("ll_intersection", params={"prefix_a": [1, 2], "prefix_b": [9, 8, 7], "shared": [10, 20]})["result"]
        self.assertEqual(inter, {"intersects": True, "intersection_value": 10, "shared_suffix": [10, 20]})
        disjoint = run_algorithm("ll_intersection", params={"prefix_a": [1, 2], "prefix_b": [3, 4], "shared": []})["result"]
        self.assertFalse(disjoint["intersects"])

        self.assertTrue(run_algorithm("ll_palindrome", params={"nodes": [1, 2, 2, 1]})["result"]["is_palindrome"])
        self.assertTrue(run_algorithm("ll_palindrome", params={"nodes": [1, 2, 3, 2, 1]})["result"]["is_palindrome"])
        self.assertTrue(run_algorithm("ll_palindrome", params={"nodes": [7]})["result"]["is_palindrome"])
        self.assertFalse(run_algorithm("ll_palindrome", params={"nodes": [1, 2, 3, 1]})["result"]["is_palindrome"])

        lru = run_algorithm(
            "lru_cache",
            params={
                "capacity": 2,
                "operations": [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 2], ["put", 4, 4], ["get", 1], ["get", 3], ["get", 4]],
            },
        )["result"]
        self.assertEqual(lru["outputs"], [None, None, 1, None, -1, None, -1, 3, 4])
        self.assertEqual(lru["cache"], [[4, 4], [3, 3]])
        lru_zero = run_algorithm("lru_cache", params={"capacity": 0, "operations": [["put", 1, 10], ["get", 1]]})["result"]
        self.assertEqual(lru_zero["outputs"], [None, -1])
        self.assertEqual(lru_zero["cache"], [])


class StackTests(_RegisteredDSALinearMixin):
    def test_stack_ops_expressions_and_brackets(self):
        st = run_algorithm("stack_ops", params={"operations": [["pop"], ["push", 1], ["push", 2], ["peek"], ["traverse"], ["pop"], ["pop"]]})["result"]
        self.assertEqual(st["outputs"], [None, 1, 2, 2, [2, 1], 2, 1])
        self.assertEqual(st["stack"], [])

        self.assertEqual(run_algorithm("infix_to_postfix", params={"expression": "A+B*(C^D-E)^(F+G*H)-I"})["result"]["postfix"], "ABCD^E-FGH*+^*+I-")
        self.assertEqual(run_algorithm("infix_to_postfix", params={"expression": "A^B^C"})["result"]["postfix"], "ABC^^")
        self.assertEqual(run_algorithm("infix_to_postfix", params={"expression": "12 + 3 * 4"})["result"]["postfix"], "12 3 4 * +")

        self.assertEqual(run_algorithm("infix_to_prefix", params={"expression": "(A-B/C)*(A/K-L)"})["result"]["prefix"], "*-A/BC-/AKL")
        self.assertEqual(run_algorithm("infix_to_prefix", params={"expression": "A^B^C"})["result"]["prefix"], "^A^BC")

        self.assertEqual(run_algorithm("postfix_eval", params={"expression": "5 1 2 + 4 * + 3 -"})["result"]["value"], 14)
        self.assertEqual(run_algorithm("postfix_eval", params={"expression": "10 6 9 3 + -11 * / * 17 + 5 +"})["result"]["value"], 22)
        self.assertIsNone(run_algorithm("postfix_eval", params={"expression": "4 0 /"})["result"]["value"])

        self.assertEqual(run_algorithm("prefix_eval", params={"expression": "- + 8 / 6 3 2"})["result"]["value"], 8)
        self.assertIsNone(run_algorithm("prefix_eval", params={"expression": "/ 5 0"})["result"]["value"])

        self.assertTrue(run_algorithm("balanced_parens", params={"expression": "{[a+(b*c)]}"})["result"]["balanced"])
        self.assertFalse(run_algorithm("balanced_parens", params={"expression": "([)]"})["result"]["balanced"])
        self.assertFalse(run_algorithm("balanced_parens", params={"expression": "((("})["result"]["balanced"])
        self.assertTrue(run_algorithm("balanced_parens", params={"expression": ""})["result"]["balanced"])

    def test_monotonic_stack_problems_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(30):
            arr = [rng.randint(-15, 25) for _ in range(rng.randrange(15))]
            nge_exp = [next((arr[j] for j in range(i + 1, len(arr)) if arr[j] > arr[i]), -1) for i in range(len(arr))]
            nse_exp = [next((arr[j] for j in range(i + 1, len(arr)) if arr[j] < arr[i]), -1) for i in range(len(arr))]
            pge_exp = [next((arr[j] for j in range(i - 1, -1, -1) if arr[j] > arr[i]), -1) for i in range(len(arr))]
            pse_exp = [next((arr[j] for j in range(i - 1, -1, -1) if arr[j] < arr[i]), -1) for i in range(len(arr))]
            self.assertEqual(run_algorithm("next_greater", params={"values": arr}, trace_limit=5)["result"], nge_exp)
            self.assertEqual(run_algorithm("next_smaller", params={"values": arr}, trace_limit=5)["result"], nse_exp)
            self.assertEqual(run_algorithm("prev_greater", params={"values": arr}, trace_limit=5)["result"], pge_exp)
            self.assertEqual(run_algorithm("prev_smaller", params={"values": arr}, trace_limit=5)["result"], pse_exp)

        prices = [100, 80, 60, 70, 60, 75, 85]
        self.assertEqual(run_algorithm("stock_span", params={"prices": prices})["result"], [1, 1, 1, 2, 1, 4, 6])

        for heights in ([2, 1, 5, 6, 2, 3], [2, 4], [5, 5, 5], []):
            expected_area = max(
                (min(heights[i : j + 1]) * (j - i + 1) for i in range(len(heights)) for j in range(i, len(heights))),
                default=0,
            )
            self.assertEqual(run_algorithm("largest_histogram", params={"heights": heights})["result"]["max_area"], expected_area)

        ms = run_algorithm("min_stack", params={"operations": [["push", 5], ["push", 2], ["push", 7], ["getMin"], ["push", 1], ["getMin"], ["pop"], ["getMin"], ["top"]]})["result"]
        self.assertEqual(ms["outputs"], [None, None, None, 2, None, 1, 1, 2, 7])

        inc = run_algorithm("monotonic_stack", params={"values": [3, 1, 4, 1, 5, 9, 2, 6], "order": "increasing"})["result"]["stack"]
        self.assertTrue(all(a <= b for a, b in itertools.pairwise(inc)))
        dec = run_algorithm("monotonic_stack", params={"values": [3, 1, 4, 1, 5, 9, 2, 6], "order": "decreasing"})["result"]["stack"]
        self.assertTrue(all(a >= b for a, b in itertools.pairwise(dec)))


class QueueTests(_RegisteredDSALinearMixin):
    def test_queues_deques_and_adapters(self):
        sq = run_algorithm("simple_queue", params={"operations": [["dequeue"], ["enqueue", 1], ["enqueue", 2], ["front"], ["dequeue"], ["dequeue"]]})["result"]
        self.assertEqual(sq["outputs"], [None, 1, 2, 1, 1, 2])
        self.assertEqual(sq["queue"], [])

        cq = run_algorithm("circular_queue", params={"capacity": 2, "operations": [["enqueue", 1], ["enqueue", 2], ["enqueue", 3], ["dequeue"], ["enqueue", 4], ["dequeue"], ["dequeue"], ["dequeue"]]})["result"]
        self.assertEqual(cq["outputs"], [True, True, False, 1, True, 2, 4, None])
        self.assertEqual(cq["size"], 0)

        dq = run_algorithm("deque_ops", params={"operations": [["push_back", 2], ["push_front", 1], ["push_back", 3], ["pop_front"], ["pop_back"]]})["result"]
        self.assertEqual(dq["outputs"], [2, 1, 3, 1, 3])
        self.assertEqual(dq["deque"], [2])

        pq_min = run_algorithm("priority_queue_ops", params={"mode": "min", "operations": [["push", 30], ["push", 10], ["push", 20], ["pop"], ["pop"], ["pop"]]})["result"]
        self.assertEqual(pq_min["outputs"], [None, None, None, 10, 20, 30])
        pq_max = run_algorithm("priority_queue_ops", params={"mode": "max", "operations": [["push", 30], ["push", 10], ["push", 20], ["pop"], ["pop"], ["pop"]]})["result"]
        self.assertEqual(pq_max["outputs"], [None, None, None, 30, 20, 10])

        q2s = run_algorithm("queue_using_stacks", params={"operations": [["enqueue", 1], ["enqueue", 2], ["dequeue"], ["enqueue", 3], ["peek"], ["dequeue"], ["dequeue"]]})["result"]
        self.assertEqual(q2s["outputs"], [1, 2, 1, 3, 2, 2, 3])

        s2q = run_algorithm("stack_using_queues", params={"operations": [["push", 1], ["push", 2], ["top"], ["pop"], ["push", 3], ["pop"], ["pop"]]})["result"]
        self.assertEqual(s2q["outputs"], [1, 2, 2, 2, 3, 3, 1])

    def test_sliding_window_max_stream_and_monotonic_queue(self):
        rng = random.Random(314)
        for _ in range(25):
            arr = [rng.randint(-10, 10) for _ in range(rng.randint(1, 20))]
            for k in (1, 3, len(arr)):
                expected = [max(arr[i : i + k]) for i in range(len(arr) - k + 1)]
                self.assertEqual(run_algorithm("sliding_window_max", params={"values": arr, "k": k}, trace_limit=5)["result"], expected)
        self.assertEqual(run_algorithm("sliding_window_max", params={"values": [], "k": 3})["result"], [])
        self.assertEqual(run_algorithm("sliding_window_max", params={"values": [1, 2], "k": 5})["result"], [])

        self.assertEqual(run_algorithm("first_non_repeating_stream", params={"stream": "aabcbd"})["result"], "a#bbcc")
        self.assertEqual(run_algorithm("first_non_repeating_stream", params={"stream": ""})["result"], "")

        mq_min = run_algorithm("monotonic_queue", params={"values": [4, 2, 7, 5, 8, 3, 6], "mode": "increasing", "k": 3})["result"]
        self.assertEqual(mq_min["window_extrema"], [2, 2, 5, 3, 3])
        mq_max = run_algorithm("monotonic_queue", params={"values": [4, 2, 7, 5, 8, 3, 6], "mode": "decreasing", "k": 3})["result"]
        self.assertEqual(mq_max["window_extrema"], [7, 7, 8, 8, 8])


if __name__ == "__main__":
    unittest.main()
