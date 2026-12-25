"""Contract, Pyodide stdlib, edge-case, and reference-oracle tests for algotrace/trees_graphs.py."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from algotrace.algorithms import CATALOG, RUNNERS, register_module, run_algorithm
from algotrace.trees_graphs import TREES_GRAPHS_CATALOG, TREES_GRAPHS_RUNNERS
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parent.parent

BASELINE_PROTECTED_KEYS: frozenset[str] = frozenset(
    {
        "linear", "binary", "jump", "exponential", "interpolation", "ternary",
        "fibonacci_search", "binary_first", "bubble", "insertion", "selection",
        "merge", "quick", "heap", "shell", "counting", "radix", "bucket",
        "cocktail", "comb", "gnome", "odd_even", "kadane", "prefix_sum",
        "running_max", "reverse", "rotate", "deduplicate", "majority", "two_sum",
        "sliding_window", "lis", "a_star", "greedy_bfs", "hill_climbing", "bfs_grid",
        "bst_search", "hash_search",
    }
)

EXPECTED_KEYS: frozenset[str] = frozenset(
    {
        # 1.1 Binary Trees (15)
        "bt_preorder", "bt_inorder", "bt_postorder", "bt_level_order",
        "bt_reverse_level", "bt_height", "bt_diameter", "bt_count_nodes",
        "bt_count_leaves", "bt_identical", "bt_symmetric", "bt_lca",
        "bt_boundary", "bt_vertical_order", "bt_zigzag",
        # 1.2 BST (7)
        "bst_insertion", "bst_deletion", "bst_min_max",
        "bst_successor_predecessor", "bst_validate", "bst_from_traversals",
        "sorted_array_to_bst",
        # 1.3 Advanced Trees (10)
        "avl_tree", "rb_tree", "splay_tree", "b_tree", "b_plus_tree",
        "trie_ops", "segment_tree", "fenwick_bit", "sparse_table",
        "lca_binary_lifting",
        # 1.4 Heaps (7)
        "min_heap_ops", "max_heap_ops", "build_heapify", "kth_largest_heap",
        "kth_smallest_heap", "merge_k_sorted", "top_k_frequent",
        # 2.1 Graph Traversal (8)
        "graph_bfs", "graph_dfs_recursive", "graph_dfs_iterative",
        "connected_components", "cycle_undirected", "cycle_directed",
        "bipartite_check", "graph_adj_matrix_bfs",
        # 2.2 Shortest Path (6)
        "dijkstra", "bellman_ford", "floyd_warshall", "johnson_apsp",
        "dag_shortest_path", "unweighted_shortest_path",
        # 2.3 MST (3)
        "prim_mst", "kruskal_mst", "boruvka_mst",
        # 2.4 Advanced Graph (15)
        "topological_sort_dfs", "kahn_toposort", "kosaraju_scc", "tarjan_scc",
        "bridges_tarjan", "articulation_points", "hierholzer_eulerian",
        "hamiltonian_cycle", "disjoint_set_union", "graph_coloring_backtrack",
        "ford_fulkerson", "edmonds_karp", "dinic_max_flow", "hopcroft_karp",
        "transitive_closure",
        # 2.5 TSP & Graph Pathfinding (9)
        "tsp_brute_force", "tsp_backtracking", "tsp_dp_held_karp",
        "tsp_branch_bound", "tsp_nearest_neighbor", "tsp_simulated_annealing",
        "tsp_genetic", "graph_a_star", "graph_greedy_bfs",
    }
)


@pytest.fixture(scope="module", autouse=True)
def _temporary_registration():
    added = [k for k in TREES_GRAPHS_CATALOG if k not in CATALOG]
    if added:
        register_module(
            {k: TREES_GRAPHS_CATALOG[k] for k in added},
            {k: TREES_GRAPHS_RUNNERS[k] for k in added},
        )
    try:
        yield
    finally:
        for k in added:
            CATALOG.pop(k, None)
            RUNNERS.pop(k, None)


# ---------------------------------------------------------------------------
# Contract, Stdlib, Registration, and Generic Robustness Tests
# ---------------------------------------------------------------------------


def test_catalog_keys_count_and_no_collisions():
    assert len(EXPECTED_KEYS) == 80
    assert set(TREES_GRAPHS_CATALOG) == EXPECTED_KEYS
    assert set(TREES_GRAPHS_RUNNERS) == EXPECTED_KEYS
    assert set(TREES_GRAPHS_CATALOG).isdisjoint(BASELINE_PROTECTED_KEYS)


def test_pure_stdlib_for_pyodide():
    assert_pure_stdlib(ROOT / "algotrace")


@pytest.mark.parametrize("key", sorted(EXPECTED_KEYS))
def test_contract_default_run_and_arbitrary_harness_inputs(key: str):
    spec = TREES_GRAPHS_CATALOG[key]
    assert_algorithm_contract(key, spec)
    assert spec.category in ("tree_heap", "graph_tsp")

    run_default = assert_valid_run_result(key, spec, trace_limit=500)
    assert run_default["events"][0]["state"].get("view") == spec.view
    for ev in run_default["events"]:
        if ev["kind"] not in ("start", "complete"):
            assert 1 <= ev["line"] <= len(spec.pseudocode)

    # Must never crash when a generic harness supplies arbitrary values/target
    run_arbitrary = assert_valid_run_result(
        key,
        spec,
        values=[3, -1, 2, 3, 0],
        target=99,
        trace_limit=200,
    )
    json.dumps(run_arbitrary, allow_nan=False)


@pytest.mark.parametrize("key", sorted(k for k, v in TREES_GRAPHS_CATALOG.items() if v.category == "tree_heap"))
def test_tree_heap_empty_inputs_never_crash(key: str):
    spec = TREES_GRAPHS_CATALOG[key]
    empty_params = {
        "tree": [],
        "tree_a": [],
        "tree_b": [],
        "values": [],
        "inserts": [],
        "deletes": [],
        "keys": [],
        "ops": [],
        "lists": [],
        "edges": [],
        "queries": [],
        "preorder": [],
        "inorder": [],
        "k": 0,
    }
    res = assert_valid_run_result(key, spec, params=empty_params, trace_limit=100)
    assert res["events"][-1]["kind"] == "complete"


@pytest.mark.parametrize("key", sorted(k for k, v in TREES_GRAPHS_CATALOG.items() if v.category == "graph_tsp"))
def test_graph_tsp_empty_single_and_disconnected_never_crash(key: str):
    spec = TREES_GRAPHS_CATALOG[key]
    for g in (
        {"nodes": [], "edges": []},
        {"nodes": ["Solo"], "edges": [], "start": "Solo", "goal": "Solo"},
        {
            "nodes": ["A", "B", "C"],
            "edges": [["A", "B", 2]],
            "directed": False,
            "start": "A",
            "goal": "C",
        },
    ):
        res = assert_valid_run_result(key, spec, graph=g, trace_limit=100)
        assert res["events"][-1]["kind"] == "complete"


# ---------------------------------------------------------------------------
# 1.1 Binary Tree Correctness
# ---------------------------------------------------------------------------


def test_binary_tree_traversals_and_metrics():
    tree = [1, 2, 3, 4, 5, None, 7]
    assert run_algorithm("bt_preorder", params={"tree": tree})["result"] == [1, 2, 4, 5, 3, 7]
    assert run_algorithm("bt_inorder", params={"tree": tree})["result"] == [4, 2, 5, 1, 3, 7]
    assert run_algorithm("bt_postorder", params={"tree": tree})["result"] == [4, 5, 2, 7, 3, 1]
    assert run_algorithm("bt_level_order", params={"tree": tree})["result"] == {
        "levels": [[1], [2, 3], [4, 5, 7]],
        "order": [1, 2, 3, 4, 5, 7],
    }
    assert run_algorithm("bt_reverse_level", params={"tree": tree})["result"] == {
        "levels": [[4, 5, 7], [2, 3], [1]],
        "order": [4, 5, 7, 2, 3, 1],
    }
    assert run_algorithm("bt_zigzag", params={"tree": tree})["result"] == {
        "levels": [[1], [3, 2], [4, 5, 7]],
        "order": [1, 3, 2, 4, 5, 7],
    }
    assert run_algorithm("bt_height", params={"tree": tree})["result"] == {"height": 3, "edge_height": 2}
    assert run_algorithm("bt_count_nodes", params={"tree": tree})["result"] == 6
    assert run_algorithm("bt_count_leaves", params={"tree": tree})["result"] == 3

    # Diameter NOT passing through root: root has 1 -> 2 (max through root = 4),
    # while subtree under 2 has 7-5-3-2-4-6-8 with diameter 6 edges.
    off_root = [1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8]
    diam_res = run_algorithm("bt_diameter", params={"tree": off_root})["result"]
    assert diam_res["diameter"] == 6
    assert len(diam_res["path"]) == 7


def test_binary_tree_structural_checks_and_lca_boundary_vertical():
    assert run_algorithm("bt_identical", params={"tree_a": [1, 2, 3], "tree_b": [1, 2, 3]})["result"]["identical"] is True
    assert run_algorithm("bt_identical", params={"tree_a": [1, 2, 3], "tree_b": [1, None, 2, 3]})["result"]["identical"] is False

    assert run_algorithm("bt_symmetric", params={"tree": [1, 2, 2, 3, 4, 4, 3]})["result"]["symmetric"] is True
    assert run_algorithm("bt_symmetric", params={"tree": [1, 2, 2, None, 3, None, 3]})["result"]["symmetric"] is False

    lca_tree = [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]
    assert run_algorithm("bt_lca", params={"tree": lca_tree, "p": 5, "q": 1})["result"]["lca"] == 3
    assert run_algorithm("bt_lca", params={"tree": lca_tree, "p": 5, "q": 4})["result"]["lca"] == 5
    assert run_algorithm("bt_lca", params={"tree": lca_tree, "p": 5, "q": 999})["result"]["lca"] is None

    boundary_tree = [1, 2, 3, 4, 5, 6, None, None, None, 7, 8, 9, 10]
    assert run_algorithm("bt_boundary", params={"tree": boundary_tree})["result"] == [1, 2, 4, 7, 8, 9, 10, 6, 3]
    assert run_algorithm("bt_boundary", params={"tree": [42]})["result"] == [42]

    vert = run_algorithm("bt_vertical_order", params={"tree": [3, 9, 20, 4, 5, 15, 7]})["result"]
    assert vert["columns"] == [
        {"col": -2, "values": [4]},
        {"col": -1, "values": [9]},
        {"col": 0, "values": [3, 5, 15]},
        {"col": 1, "values": [20]},
        {"col": 2, "values": [7]},
    ]


# ---------------------------------------------------------------------------
# 1.2 BST Correctness
# ---------------------------------------------------------------------------


def test_bst_operations_and_validation():
    ins = run_algorithm("bst_insertion", params={"values": [50, 30, 70], "inserts": [20, 40, 60, 40]})["result"]
    assert ins["inorder"] == [20, 30, 40, 50, 60, 70]

    dele = run_algorithm("bst_deletion", params={"values": [50, 30, 70, 20, 40, 60, 80], "deletes": [20, 30, 50, 999]})["result"]
    assert dele["inorder"] == [40, 60, 70, 80]
    assert dele["deleted"] == [20, 30, 50]

    mm = run_algorithm("bst_min_max", params={"values": [50, 30, 70, 20, 80]})["result"]
    assert mm["min"] == 20 and mm["max"] == 80

    sp1 = run_algorithm("bst_successor_predecessor", params={"values": [50, 30, 70, 20, 40, 60, 80], "key": 40})["result"]
    assert (sp1["predecessor"], sp1["successor"], sp1["found"]) == (30, 50, True)
    sp2 = run_algorithm("bst_successor_predecessor", params={"values": [50, 30, 70, 20, 40, 60, 80], "key": 55})["result"]
    assert (sp2["predecessor"], sp2["successor"], sp2["found"]) == (50, 60, False)

    assert run_algorithm("bst_validate", params={"tree": [10, 5, 15, None, None, 12, 20]})["result"]["valid"] is True
    assert run_algorithm("bst_validate", params={"tree": [10, 5, 15, None, None, 6, 20]})["result"]["valid"] is False

    rec = run_algorithm("bst_from_traversals", params={"preorder": [30, 20, 10, 25, 40], "inorder": [10, 20, 25, 30, 40]})["result"]
    assert rec["valid"] is True
    assert rec["postorder"] == [10, 25, 20, 40, 30]
    bad_rec = run_algorithm("bst_from_traversals", params={"preorder": [1, 2], "inorder": [1, 3]})["result"]
    assert bad_rec["valid"] is False

    bal = run_algorithm("sorted_array_to_bst", params={"values": [-10, -3, 0, 5, 9, 12, 18]})["result"]
    assert bal["inorder"] == [-10, -3, 0, 5, 9, 12, 18]
    assert bal["height"] == 3


# ---------------------------------------------------------------------------
# 1.3 Advanced Trees & 1.4 Heaps
# ---------------------------------------------------------------------------


def test_balanced_trees_and_trie():
    # Sequential sorted insertions into AVL would be height 10 in naive BST, must stay balanced <= 4 in AVL
    avl = run_algorithm("avl_tree", params={"ops": [["insert", i] for i in range(1, 11)] + [["delete", 4]]})["result"]
    assert avl["inorder"] == [1, 2, 3, 5, 6, 7, 8, 9, 10]
    assert avl["height"] <= 4
    assert len(avl["rotations"]) > 0

    rb = run_algorithm("rb_tree", params={"keys": [1, 2, 3, 4, 5, 6, 7, 8, 9]})["result"]
    assert rb["inorder"] == [1, 2, 3, 4, 5, 6, 7, 8, 9]
    assert rb["root_color"] == "B"
    assert rb["black_height"] >= 2

    splay = run_algorithm("splay_tree", params={"ops": [["insert", 10], ["insert", 20], ["insert", 30], ["search", 10]]})["result"]
    assert splay["root"] == 10
    assert splay["inorder"] == [10, 20, 30]

    keys = [10, 20, 5, 6, 12, 30, 7, 17, 3, 25, 1, 2]
    bt = run_algorithm("b_tree", params={"t": 2, "keys": keys})["result"]
    assert bt["inorder"] == sorted(keys)

    bp = run_algorithm("b_plus_tree", params={"order": 3, "keys": keys})["result"]
    assert bp["leaves"] == sorted(keys)

    trie = run_algorithm(
        "trie_ops",
        params={
            "ops": [
                ["insert", "apple"],
                ["insert", "app"],
                ["search", "app"],
                ["starts_with", "ap"],
                ["delete", "app"],
                ["search", "app"],
                ["search", "apple"],
            ]
        },
    )["result"]
    assert trie["words"] == ["apple"]
    assert [q["result"] for q in trie["query_results"]] == [True, True, True, False, True]


def test_range_query_trees_and_binary_lifting():
    arr = [2, 5, 1, 4, 9, 3]
    seg = run_algorithm(
        "segment_tree",
        params={"values": arr, "mode": "sum", "ops": [["query", 1, 4], ["update", 2, 10], ["query", 1, 4]]},
    )["result"]
    assert [q["result"] for q in seg["query_results"] if q["op"] == "query"] == [19, 28]

    bit = run_algorithm(
        "fenwick_bit",
        params={"values": list(arr), "ops": [["prefix", 3], ["range", 1, 4], ["add", 2, 9], ["range", 1, 4]]},
    )["result"]
    assert [q["result"] for q in bit["query_results"] if q["op"] != "add"] == [12, 19, 28]

    st = run_algorithm("sparse_table", params={"values": [7, 2, 3, 0, 5, 10, 3, 12], "mode": "min", "queries": [[0, 2], [3, 7], [1, 6]]})["result"]
    assert [q["result"] for q in st["query_results"]] == [2, 0, 0]

    lca = run_algorithm(
        "lca_binary_lifting",
        params={
            "root": "0",
            "edges": [["0", "1"], ["0", "2"], ["1", "3"], ["1", "4"], ["4", "5"], ["2", "6"]],
            "queries": [["5", "3"], ["5", "6"], ["5", "4"], ["5", "99"]],
        },
    )["result"]
    assert [q["lca"] for q in lca["query_results"]] == ["1", "0", "4", None]


def test_heaps_correctness():
    mn = run_algorithm("min_heap_ops", params={"ops": [["insert", 9], ["insert", 2], ["insert", 7], ["insert", 1], ["extract"], ["extract"]]})["result"]
    assert mn["extracted"] == [1, 2]
    assert mn["peek"] == 7

    mx = run_algorithm("max_heap_ops", params={"ops": [["insert", 9], ["insert", 2], ["insert", 7], ["insert", 1], ["extract"], ["extract"]]})["result"]
    assert mx["extracted"] == [9, 7]
    assert mx["peek"] == 2

    built_min = run_algorithm("build_heapify", params={"values": [15, 3, 17, 10, 84, 19, 6], "mode": "min"})["result"]["heap"]
    for i in range(len(built_min)):
        if 2 * i + 1 < len(built_min):
            assert built_min[i] <= built_min[2 * i + 1]
        if 2 * i + 2 < len(built_min):
            assert built_min[i] <= built_min[2 * i + 2]

    vals = [7, -1, 10, 4, 3, 20, 15, 10]
    assert run_algorithm("kth_largest_heap", params={"values": vals, "k": 3})["result"]["kth_largest"] == sorted(vals)[-3]
    assert run_algorithm("kth_smallest_heap", params={"values": vals, "k": 3})["result"]["kth_smallest"] == sorted(vals)[2]
    assert run_algorithm("kth_largest_heap", params={"values": vals, "k": 99})["result"]["kth_largest"] is None

    lists = [[1, 4, 5], [], [1, 3, 4], [2, 6]]
    assert run_algorithm("merge_k_sorted", params={"lists": lists})["result"]["merged"] == [1, 1, 2, 3, 4, 4, 5, 6]

    freq_vals = [1, 1, 1, 2, 2, 3, 4, 4, 4, 4, 5]
    top2 = run_algorithm("top_k_frequent", params={"values": freq_vals, "k": 2})["result"]
    assert top2["top_k"] == [k for k, _ in Counter(freq_vals).most_common(2)]


# ---------------------------------------------------------------------------
# 2.1 - 2.5 Graph & TSP Reference Oracle Tests
# ---------------------------------------------------------------------------


def test_graph_traversal_cycles_and_bipartite():
    g_cyc = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["C", "D", 1]],
        "directed": False,
        "start": "A",
        "goal": "D",
    }
    bfs = run_algorithm("graph_bfs", graph=g_cyc)["result"]
    mat_bfs = run_algorithm("graph_adj_matrix_bfs", graph=g_cyc)["result"]
    assert bfs["distances"] == {"A": 0, "B": 1, "C": 1, "D": 2}
    assert mat_bfs["distances"] == bfs["distances"]

    dfs_r = run_algorithm("graph_dfs_recursive", graph=g_cyc)["result"]
    dfs_i = run_algorithm("graph_dfs_iterative", graph=g_cyc)["result"]
    assert set(dfs_r["order"]) == {"A", "B", "C", "D"}
    assert dfs_i["order"] == dfs_r["order"]

    assert run_algorithm("cycle_undirected", graph=g_cyc)["result"]["has_cycle"] is True
    tree_g = {"nodes": ["A", "B", "C"], "edges": [["A", "B", 1], ["B", "C", 1]], "directed": False}
    assert run_algorithm("cycle_undirected", graph=tree_g)["result"]["has_cycle"] is False

    dag_g = {"nodes": ["A", "B", "C"], "edges": [["A", "B", 1], ["A", "C", 1], ["B", "C", 1]], "directed": True}
    dir_cyc = {"nodes": ["A", "B", "C"], "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1]], "directed": True}
    assert run_algorithm("cycle_directed", graph=dag_g)["result"]["has_cycle"] is False
    assert run_algorithm("cycle_directed", graph=dir_cyc)["result"]["has_cycle"] is True

    odd_cycle = {"nodes": ["0", "1", "2"], "edges": [["0", "1", 1], ["1", "2", 1], ["2", "0", 1]], "directed": False}
    even_cycle = {"nodes": ["0", "1", "2", "3"], "edges": [["0", "1", 1], ["1", "2", 1], ["2", "3", 1], ["3", "0", 1]], "directed": False}
    assert run_algorithm("bipartite_check", graph=odd_cycle)["result"]["bipartite"] is False
    bip = run_algorithm("bipartite_check", graph=even_cycle)["result"]
    assert bip["bipartite"] is True
    assert bip["colors"]["0"] != bip["colors"]["1"] and bip["colors"]["1"] != bip["colors"]["2"]


def test_shortest_paths_dijkstra_bellman_ford_apsp_and_dag():
    g_pos = {
        "nodes": ["S", "A", "B", "C", "D"],
        "edges": [["S", "A", 10], ["S", "B", 3], ["B", "A", 4], ["B", "C", 2], ["A", "D", 1], ["C", "D", 9]],
        "directed": True,
        "start": "S",
        "goal": "D",
    }
    dij = run_algorithm("dijkstra", graph=g_pos)["result"]
    assert dij["distances"] == {"S": 0, "A": 7, "B": 3, "C": 5, "D": 8}
    assert dij["path_to_goal"] == ["S", "B", "A", "D"]

    # Negative edge must be rejected by Dijkstra, accepted by Bellman-Ford
    g_neg = {
        "nodes": ["S", "A", "B", "C"],
        "edges": [["S", "A", 4], ["S", "B", 5], ["A", "C", 6], ["B", "A", -3]],
        "directed": True,
        "start": "S",
        "goal": "C",
    }
    with pytest.raises(ValueError):
        run_algorithm("dijkstra", graph=g_neg)

    bf = run_algorithm("bellman_ford", graph=g_neg)["result"]
    assert bf["has_negative_cycle"] is False
    assert bf["distances"] == {"S": 0, "A": 2, "B": 5, "C": 8}

    # Negative cycle detection
    g_neg_cyc = {
        "nodes": ["S", "A", "B"],
        "edges": [["S", "A", 1], ["A", "B", -2], ["B", "A", -1]],
        "directed": True,
        "start": "S",
        "goal": "B",
    }
    bf_cyc = run_algorithm("bellman_ford", graph=g_neg_cyc)["result"]
    assert bf_cyc["has_negative_cycle"] is True
    assert len(bf_cyc["negative_cycle"]) >= 2

    # Floyd-Warshall vs Johnson APSP equivalence with negative edge (no negative cycle: 1+2-2 = +1)
    g_apsp = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 3], ["A", "C", 8], ["B", "D", 1], ["C", "B", -2], ["D", "C", 2]],
        "directed": True,
        "start": "A",
        "goal": "D",
    }
    fw = run_algorithm("floyd_warshall", graph=g_apsp)["result"]
    jh = run_algorithm("johnson_apsp", graph=g_apsp)["result"]
    assert fw["has_negative_cycle"] is False
    assert jh["has_negative_cycle"] is False
    assert fw["matrix"] == jh["matrix"]

    # Both APSP algorithms detect negative cycle B->D->C->B (1 + 2 - 4 = -1)
    g_apsp_neg = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 3], ["A", "C", 8], ["B", "D", 1], ["C", "B", -4], ["D", "C", 2]],
        "directed": True,
    }
    assert run_algorithm("floyd_warshall", graph=g_apsp_neg)["result"]["has_negative_cycle"] is True
    assert run_algorithm("johnson_apsp", graph=g_apsp_neg)["result"]["has_negative_cycle"] is True

    dag_sp = run_algorithm("dag_shortest_path", graph=g_neg)["result"]
    assert dag_sp["is_dag"] is True
    assert dag_sp["distances"] == bf["distances"]

    unw = run_algorithm("unweighted_shortest_path", graph=g_pos)["result"]
    assert unw["distances"] == {"S": 0, "A": 1, "B": 1, "C": 2, "D": 2}


def test_mst_prim_kruskal_boruvka_equal_weights():
    graphs = [
        {
            "nodes": ["A", "B", "C", "D", "E"],
            "edges": [["A", "B", 2], ["A", "C", 3], ["B", "C", 1], ["B", "D", 4], ["C", "E", 5], ["D", "E", 2]],
            "directed": False,
        },
        # Equal-weight triangle + negative edge + disconnected component
        {
            "nodes": ["0", "1", "2", "3", "4", "5"],
            "edges": [["0", "1", 1], ["1", "2", 1], ["2", "0", 1], ["2", "3", -3], ["4", "5", 7]],
            "directed": False,
        },
    ]
    for g in graphs:
        p = run_algorithm("prim_mst", graph=g)["result"]
        k = run_algorithm("kruskal_mst", graph=g)["result"]
        b = run_algorithm("boruvka_mst", graph=g)["result"]
        assert p["total_weight"] == k["total_weight"] == b["total_weight"]
        assert p["is_connected"] == k["is_connected"] == b["is_connected"]
        assert len(p["mst_edges"]) == len(k["mst_edges"]) == len(b["mst_edges"])


def test_advanced_graph_algorithms():
    dag = {
        "nodes": ["A", "B", "C", "D", "E"],
        "edges": [["A", "B", 1], ["A", "C", 1], ["B", "D", 1], ["C", "D", 1], ["D", "E", 1]],
        "directed": True,
    }
    for algo in ("topological_sort_dfs", "kahn_toposort"):
        res = run_algorithm(algo, graph=dag)["result"]
        assert res["is_dag"] is True
        pos = {u: i for i, u in enumerate(res["order"])}
        for u, v, _ in dag["edges"]:
            assert pos[u] < pos[v]

    # Tarjan and Kosaraju matching SCCs
    scc_g = {
        "nodes": ["A", "B", "C", "D", "E", "F", "G"],
        "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["B", "D", 1], ["D", "E", 1], ["E", "F", 1], ["F", "D", 1], ["F", "G", 1]],
        "directed": True,
    }
    kos = run_algorithm("kosaraju_scc", graph=scc_g)["result"]
    tar = run_algorithm("tarjan_scc", graph=scc_g)["result"]
    assert kos["count"] == tar["count"] == 3
    assert {frozenset(c) for c in kos["sccs"]} == {frozenset(c) for c in tar["sccs"]} == {
        frozenset({"A", "B", "C"}),
        frozenset({"D", "E", "F"}),
        frozenset({"G"}),
    }

    # Bridges & Articulation Points (plus parallel edge must NOT be a bridge)
    bridge_g = {
        "nodes": ["0", "1", "2", "3", "4", "5"],
        "edges": [["0", "1", 1], ["1", "2", 1], ["2", "0", 1], ["1", "3", 1], ["3", "4", 1], ["4", "5", 1], ["5", "3", 1]],
        "directed": False,
    }
    br = run_algorithm("bridges_tarjan", graph=bridge_g)["result"]
    ap = run_algorithm("articulation_points", graph=bridge_g)["result"]
    assert {frozenset(e) for e in br["bridges"]} == {frozenset({"1", "3"})}
    assert set(ap["articulation_points"]) == {"1", "3"}

    parallel_g = {"nodes": ["A", "B"], "edges": [["A", "B", 1], ["A", "B", 1]], "directed": False}
    assert run_algorithm("bridges_tarjan", graph=parallel_g)["result"]["count"] == 0

    # Eulerian circuit
    eul_g = {
        "nodes": ["A", "B", "C", "D", "E"],
        "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["A", "D", 1], ["D", "E", 1], ["E", "A", 1]],
        "directed": False,
        "start": "A",
    }
    eul = run_algorithm("hierholzer_eulerian", graph=eul_g)["result"]
    assert eul["exists"] is True and eul["is_circuit"] is True
    assert len(eul["trail"]) == len(eul_g["edges"]) + 1
    assert eul["trail"][0] == eul["trail"][-1]

    # Hamiltonian cycle
    ham_g = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 1], ["B", "C", 1], ["C", "D", 1], ["D", "A", 1]],
        "directed": False,
    }
    ham = run_algorithm("hamiltonian_cycle", graph=ham_g)["result"]
    assert ham["found"] is True
    assert len(ham["cycle"]) == 5 and ham["cycle"][0] == ham["cycle"][-1]

    # DSU matches connected components
    comp_g = {"nodes": ["A", "B", "C", "D"], "edges": [["A", "B", 1], ["C", "D", 1]], "directed": False}
    dsu_res = run_algorithm("disjoint_set_union", graph=comp_g)["result"]
    cc_res = run_algorithm("connected_components", graph=comp_g)["result"]
    assert dsu_res["count"] == cc_res["count"] == 2

    # Graph coloring on K4
    k4 = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 1], ["A", "C", 1], ["A", "D", 1], ["B", "C", 1], ["B", "D", 1], ["C", "D", 1]],
        "directed": False,
    }
    assert run_algorithm("graph_coloring_backtrack", graph=k4, params={"m": 3})["result"]["solvable"] is False
    c4 = run_algorithm("graph_coloring_backtrack", graph=k4, params={"m": 4})["result"]
    assert c4["solvable"] is True
    assert all(c4["colors"][e[0]] != c4["colors"][e[1]] for e in k4["edges"])

    # Max-Flow Min-Cut equivalence across Ford-Fulkerson, Edmonds-Karp, Dinic
    flow_g = {
        "nodes": ["S", "A", "B", "C", "D", "T"],
        "edges": [
            ["S", "A", 16], ["S", "C", 13], ["A", "B", 12], ["C", "A", 4],
            ["B", "C", 9], ["C", "D", 14], ["D", "B", 7], ["B", "T", 20], ["D", "T", 4],
        ],
        "directed": True,
        "start": "S",
        "goal": "T",
    }
    cap_map = {(u, v): w for u, v, w in flow_g["edges"]}
    for algo in ("ford_fulkerson", "edmonds_karp", "dinic_max_flow"):
        fl = run_algorithm(algo, graph=flow_g)["result"]
        assert fl["max_flow"] == 23
        cut_cap = sum(cap_map[(u, v)] for u, v in fl["min_cut_edges"])
        assert cut_cap == fl["max_flow"]

    # Hopcroft-Karp bipartite matching
    bip_g = {
        "nodes": ["U1", "U2", "U3", "V1", "V2", "V3"],
        "edges": [["U1", "V1", 1], ["U1", "V2", 1], ["U2", "V1", 1], ["U3", "V2", 1], ["U3", "V3", 1]],
        "directed": False,
    }
    hk = run_algorithm("hopcroft_karp", graph=bip_g)["result"]
    assert hk["bipartite"] is True and hk["matching_size"] == 3
    matched_verts = [v for edge in hk["matching"] for v in edge]
    assert len(matched_verts) == len(set(matched_verts)) == 6

    # Transitive closure matches Floyd-Warshall reachability
    tc = run_algorithm("transitive_closure", graph=scc_g)["result"]
    fw_scc = run_algorithm("floyd_warshall", graph=scc_g)["result"]
    expected_reach = [[0 if cell == "inf" else 1 for cell in row] for row in fw_scc["matrix"]]
    assert tc["matrix"] == expected_reach


def test_tsp_exact_heuristic_and_graph_pathfinding():
    tsp_g = {
        "nodes": ["A", "B", "C", "D", "E"],
        "edges": [
            ["A", "B", 10], ["A", "C", 15], ["A", "D", 20], ["A", "E", 12],
            ["B", "C", 35], ["B", "D", 25], ["B", "E", 18],
            ["C", "D", 30], ["C", "E", 22], ["D", "E", 14],
        ],
        "directed": False,
        "start": "A",
        "goal": "A",
    }
    bf = run_algorithm("tsp_brute_force", graph=tsp_g)["result"]
    bt = run_algorithm("tsp_backtracking", graph=tsp_g)["result"]
    hk = run_algorithm("tsp_dp_held_karp", graph=tsp_g)["result"]
    bb = run_algorithm("tsp_branch_bound", graph=tsp_g)["result"]
    nn = run_algorithm("tsp_nearest_neighbor", graph=tsp_g)["result"]
    sa1 = run_algorithm("tsp_simulated_annealing", graph=tsp_g, params={"seed": 7})["result"]
    sa2 = run_algorithm("tsp_simulated_annealing", graph=tsp_g, params={"seed": 7})["result"]
    ga1 = run_algorithm("tsp_genetic", graph=tsp_g, params={"seed": 7})["result"]
    ga2 = run_algorithm("tsp_genetic", graph=tsp_g, params={"seed": 7})["result"]

    assert bf["cost"] == bt["cost"] == hk["cost"] == bb["cost"]
    for res in (bf, bt, hk, bb, nn, sa1, ga1):
        assert res["found"] is True
        assert res["tour"][0] == res["tour"][-1] == "A"
        assert set(res["tour"][:-1]) == set(tsp_g["nodes"])
    assert bf["cost"] <= nn["cost"]
    assert bf["cost"] <= sa1["cost"]
    assert bf["cost"] <= ga1["cost"]
    assert sa1 == sa2
    assert ga1 == ga2

    # Exponential TSP N <= 8 enforcement
    g9 = {"nodes": [f"N{i}" for i in range(9)], "edges": [[f"N{i}", f"N{(i + 1) % 9}", 1] for i in range(9)]}
    for exp_algo in ("tsp_brute_force", "tsp_backtracking", "tsp_dp_held_karp", "tsp_branch_bound"):
        with pytest.raises(ValueError):
            run_algorithm(exp_algo, graph=g9)

    # Graph A* vs Dijkstra optimality and Greedy BFS reachability
    path_g = {
        "nodes": ["S", "A", "B", "C", "D", "G"],
        "edges": [["S", "A", 3], ["S", "B", 4], ["A", "C", 4], ["B", "C", 2], ["B", "D", 5], ["C", "G", 5], ["D", "G", 3]],
        "directed": True,
        "start": "S",
        "goal": "G",
        "positions": {"S": [0, 2], "A": [2, 0], "B": [2, 3], "C": [5, 1], "D": [5, 4], "G": [8, 2]},
    }
    astar = run_algorithm("graph_a_star", graph=path_g)["result"]
    dij = run_algorithm("dijkstra", graph=path_g)["result"]
    gbfs = run_algorithm("graph_greedy_bfs", graph=path_g)["result"]
    assert astar["found"] is True
    assert astar["cost"] == dij["goal_distance"] == 11
    assert gbfs["found"] is True and gbfs["path"][0] == "S" and gbfs["path"][-1] == "G"
