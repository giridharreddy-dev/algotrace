"""AI search, heuristic optimization, adversarial games, CSP, logic, and lab problems.

Pure Python standard library implementation using AlgoTrace's frozen Algorithm
contract and bounded Recorder emitters for CLI and Pyodide compatibility.
"""

from __future__ import annotations

import heapq
import math
import random
import re
from collections import deque
from collections.abc import Callable

from .core import Algorithm, Recorder

INF = 10**12


# ---------------------------------------------------------------------------
# Shared Graph Search Helpers (3.1 & 3.2)
# ---------------------------------------------------------------------------


def _build_adj(
    graph: dict,
) -> tuple[dict[str, list[tuple[str, float]]], dict[str, list[tuple[str, float]]]]:
    nodes: list[str] = graph["nodes"]
    directed: bool = graph["directed"]
    adj: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    rev: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], float(edge.get("weight", 1))
        adj[u].append((v, w))
        rev[v].append((u, w))
        if not directed:
            adj[v].append((u, w))
            rev[u].append((v, w))
    for n in nodes:
        adj[n].sort(key=lambda item: (item[0], item[1]))
        rev[n].sort(key=lambda item: (item[0], item[1]))
    return adj, rev


def _ensure_non_negative_weights(graph: dict) -> None:
    if any(float(e.get("weight", 1)) < 0 for e in graph["edges"]):
        raise ValueError("Edge weights must be non-negative for this search algorithm.")


def _heuristic_map(graph: dict, params: dict) -> dict[str, float]:
    nodes: list[str] = graph["nodes"]
    goal = graph.get("goal")
    raw_h = params.get("heuristics", {})
    positions = graph.get("positions", {})
    h_map: dict[str, float] = {}
    for n in nodes:
        if n == goal:
            h_map[n] = 0.0
        elif isinstance(raw_h, dict) and n in raw_h:
            h_map[n] = max(0.0, float(raw_h[n]))
        elif goal and n in positions and goal in positions:
            p1, p2 = positions[n], positions[goal]
            h_map[n] = round(math.hypot(p1[0] - p2[0], p1[1] - p2[1]), 4)
        else:
            h_map[n] = 0.0
    return h_map


def _reconstruct_graph_path(parent: dict[str, str | None], node: str) -> list[str]:
    path: list[str] = []
    cur: str | None = node
    seen: set[str] = set()
    while cur is not None and cur not in seen:
        seen.add(cur)
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()
    return path


def _path_edges(path: list[str]) -> list[list[str]]:
    return [[path[i], path[i + 1]] for i in range(len(path) - 1)]


def _path_cost(adj: dict[str, list[tuple[str, float]]], path: list[str]) -> float:
    total = 0.0
    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        weights = [w for nbr, w in adj[u] if nbr == v]
        total += min(weights) if weights else 1.0
    return round(total, 6) if not total.is_integer() else int(total)


def _emit_g(
    rec: Recorder,
    graph: dict,
    kind: str,
    message: str,
    line: int,
    *,
    active_nodes=(),
    active_edges=(),
    visited_nodes=(),
    frontier_nodes=(),
    labels: dict[str, str] | None = None,
    work_steps: int = 0,
) -> None:
    nodes_payload = (
        [{"id": n, "label": labels.get(n, n)} for n in graph["nodes"]]
        if labels
        else list(graph["nodes"])
    )
    weighted = any(float(e.get("weight", 1)) != 1.0 for e in graph["edges"])
    extra = {"positions": graph["positions"]} if "positions" in graph else None
    rec.emit_graph(
        kind,
        message,
        line,
        nodes_payload,
        graph["edges"],
        directed=graph["directed"],
        weighted=weighted,
        active_nodes=list(active_nodes),
        active_edges=[list(e) for e in active_edges],
        visited_nodes=sorted(visited_nodes),
        frontier_nodes=sorted(frontier_nodes),
        extra=extra,
        work_steps=work_steps,
    )


def _empty_graph_check(rec: Recorder, graph: dict) -> dict | None:
    if not graph["nodes"] or graph["start"] is None or graph["goal"] is None:
        _emit_g(rec, graph, "unreachable", "Graph is empty or missing start/goal.", 1)
        return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": 0}
    return None


# ---------------------------------------------------------------------------
# 3.1 Uninformed Graph Search (4)
# ---------------------------------------------------------------------------


def uniform_cost_search(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    _ensure_non_negative_weights(graph)
    adj, _ = _build_adj(graph)
    start, goal = graph["start"], graph["goal"]
    best_g: dict[str, float] = {start: 0.0}
    parent: dict[str, str | None] = {start: None}
    closed: set[str] = set()
    frontier_set: set[str] = {start}
    heap: list[tuple[float, int, str]] = [(0.0, 0, start)]
    seq = 1

    while heap:
        rec.step()
        g_cur, _, cur = heapq.heappop(heap)
        if cur in closed:
            continue
        frontier_set.discard(cur)
        closed.add(cur)
        cur_path = _reconstruct_graph_path(parent, cur)
        _emit_g(
            rec,
            graph,
            "expand",
            f"Pop {cur} with cumulative cost g={g_cur:g}.",
            3,
            active_nodes=[cur],
            active_edges=_path_edges(cur_path),
            visited_nodes=closed,
            frontier_nodes=frontier_set,
            work_steps=1,
        )
        if cur == goal:
            cost = int(g_cur) if g_cur.is_integer() else round(g_cur, 6)
            _emit_g(
                rec,
                graph,
                "found",
                f"Reached goal {goal} with optimal cost {cost}.",
                4,
                active_nodes=cur_path,
                active_edges=_path_edges(cur_path),
                visited_nodes=closed,
                frontier_nodes=frontier_set,
            )
            return {
                "found": True,
                "path": cur_path,
                "cost": cost,
                "steps": len(cur_path) - 1,
                "expanded": len(closed),
            }

        for nxt, w in adj[cur]:
            if nxt in closed:
                continue
            cand_g = g_cur + w
            if cand_g < best_g.get(nxt, float("inf")):
                best_g[nxt] = cand_g
                parent[nxt] = cur
                frontier_set.add(nxt)
                heapq.heappush(heap, (cand_g, seq, nxt))
                seq += 1
                _emit_g(
                    rec,
                    graph,
                    "frontier",
                    f"Relax ({cur} -> {nxt}): new g={cand_g:g}.",
                    6,
                    active_nodes=[nxt],
                    active_edges=[[cur, nxt]],
                    visited_nodes=closed,
                    frontier_nodes=frontier_set,
                    work_steps=1,
                )

    _emit_g(rec, graph, "unreachable", "Priority queue empty; goal unreachable.", 7, visited_nodes=closed)
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": len(closed)}


def _run_dls(
    rec: Recorder,
    graph: dict,
    adj: dict[str, list[tuple[str, float]]],
    start: str,
    goal: str,
    limit: int,
) -> tuple[bool, bool, list[str], int]:
    visited_order: set[str] = set()
    best_depth: dict[str, int] = {}
    expanded = 0

    def dfs(node: str, depth: int, path: list[str], path_set: set[str]) -> tuple[bool, bool, list[str]]:
        nonlocal expanded
        rec.step()
        visited_order.add(node)
        expanded += 1
        _emit_g(
            rec,
            graph,
            "visit",
            f"Visit {node} at depth {depth}/{limit}.",
            2,
            active_nodes=[node],
            active_edges=_path_edges(path),
            visited_nodes=visited_order,
            work_steps=1,
        )
        if node == goal:
            return True, False, path
        if depth >= limit:
            return False, True, []
        prev_best = best_depth.get(node)
        if prev_best is not None and prev_best <= depth:
            return False, False, []
        best_depth[node] = depth
        cutoff_occurred = False
        for nxt, _ in adj[node]:
            if nxt in path_set:
                continue
            found, child_cutoff, sol = dfs(nxt, depth + 1, [*path, nxt], path_set | {nxt})
            if found:
                return True, False, sol
            if child_cutoff:
                cutoff_occurred = True
        return False, cutoff_occurred, []

    if limit < 0:
        return False, True, [], 0
    found, cutoff, path = dfs(start, 0, [start], {start})
    return found, cutoff, path, expanded


def depth_limited_search(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    adj, _ = _build_adj(graph)
    limit = int(config["params"].get("limit", 3))
    start, goal = graph["start"], graph["goal"]
    found, cutoff, path, expanded = _run_dls(rec, graph, adj, start, goal, limit)
    if found:
        cost = _path_cost(adj, path)
        _emit_g(
            rec,
            graph,
            "found",
            f"Found {goal} within depth limit {limit}: {' -> '.join(path)}.",
            3,
            active_nodes=path,
            active_edges=_path_edges(path),
            visited_nodes=path,
        )
        return {
            "found": True,
            "cutoff": False,
            "limit": limit,
            "path": path,
            "cost": cost,
            "steps": len(path) - 1,
            "expanded": expanded,
        }
    status = "cutoff" if cutoff else "unreachable"
    _emit_g(rec, graph, status, f"DLS finished at limit {limit} ({status}).", 5)
    return {
        "found": False,
        "cutoff": cutoff,
        "limit": limit,
        "path": [],
        "cost": None,
        "steps": 0,
        "expanded": expanded,
    }


def iterative_deepening_dfs(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    adj, _ = _build_adj(graph)
    start, goal = graph["start"], graph["goal"]
    max_depth = min(int(config["params"].get("max_depth", len(graph["nodes"]))), len(graph["nodes"]))
    total_expanded = 0

    for depth_limit in range(max(0, max_depth) + 1):
        rec.step()
        _emit_g(rec, graph, "iteration", f"Start DLS iteration with depth limit = {depth_limit}.", 2)
        found, cutoff, path, expanded = _run_dls(rec, graph, adj, start, goal, depth_limit)
        total_expanded += expanded
        if found:
            cost = _path_cost(adj, path)
            _emit_g(
                rec,
                graph,
                "found",
                f"Goal {goal} reached at minimum depth {depth_limit} ({len(path) - 1} hops).",
                4,
                active_nodes=path,
                active_edges=_path_edges(path),
                visited_nodes=path,
            )
            return {
                "found": True,
                "depth_found": depth_limit,
                "path": path,
                "cost": cost,
                "steps": len(path) - 1,
                "expanded": total_expanded,
            }
        if not cutoff:
            break

    _emit_g(rec, graph, "unreachable", "Exhausted reachable states without finding goal.", 5)
    return {
        "found": False,
        "depth_found": None,
        "path": [],
        "cost": None,
        "steps": 0,
        "expanded": total_expanded,
    }


def bidirectional_bfs(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    adj, rev = _build_adj(graph)
    start, goal = graph["start"], graph["goal"]
    if start == goal:
        _emit_g(rec, graph, "found", f"Start equals goal ({start}).", 2, active_nodes=[start], visited_nodes=[start])
        return {"found": True, "path": [start], "cost": 0, "steps": 0, "meeting_node": start, "expanded": 1}

    parent_f: dict[str, str | None] = {start: None}
    parent_b: dict[str, str | None] = {goal: None}
    q_f = deque([start])
    q_b = deque([goal])
    expanded = 0

    def join_paths(meet: str) -> list[str]:
        left = _reconstruct_graph_path(parent_f, meet)
        right: list[str] = []
        cur = parent_b.get(meet)
        while cur is not None:
            right.append(cur)
            cur = parent_b.get(cur)
        return left + right

    while q_f and q_b:
        rec.step()
        expand_fwd = len(q_f) <= len(q_b)
        if expand_fwd:
            level_len = len(q_f)
            for _ in range(level_len):
                cur = q_f.popleft()
                expanded += 1
                _emit_g(
                    rec,
                    graph,
                    "expand_forward",
                    f"Forward frontier expands {cur}.",
                    3,
                    active_nodes=[cur],
                    visited_nodes=set(parent_f) | set(parent_b),
                    frontier_nodes=set(q_f) | set(q_b),
                    work_steps=1,
                )
                for nxt, _ in adj[cur]:
                    if nxt not in parent_f:
                        parent_f[nxt] = cur
                        if nxt in parent_b:
                            path = join_paths(nxt)
                            cost = _path_cost(adj, path)
                            _emit_g(
                                rec,
                                graph,
                                "found",
                                f"Frontiers met at {nxt}: {' -> '.join(path)}.",
                                5,
                                active_nodes=path,
                                active_edges=_path_edges(path),
                                visited_nodes=set(parent_f) | set(parent_b),
                            )
                            return {
                                "found": True,
                                "path": path,
                                "cost": cost,
                                "steps": len(path) - 1,
                                "meeting_node": nxt,
                                "expanded": expanded,
                            }
                        q_f.append(nxt)
        else:
            level_len = len(q_b)
            for _ in range(level_len):
                cur = q_b.popleft()
                expanded += 1
                _emit_g(
                    rec,
                    graph,
                    "expand_backward",
                    f"Backward frontier expands {cur}.",
                    4,
                    active_nodes=[cur],
                    visited_nodes=set(parent_f) | set(parent_b),
                    frontier_nodes=set(q_f) | set(q_b),
                    work_steps=1,
                )
                for prev_node, _ in rev[cur]:
                    if prev_node not in parent_b:
                        parent_b[prev_node] = cur
                        if prev_node in parent_f:
                            path = join_paths(prev_node)
                            cost = _path_cost(adj, path)
                            _emit_g(
                                rec,
                                graph,
                                "found",
                                f"Frontiers met at {prev_node}: {' -> '.join(path)}.",
                                5,
                                active_nodes=path,
                                active_edges=_path_edges(path),
                                visited_nodes=set(parent_f) | set(parent_b),
                            )
                            return {
                                "found": True,
                                "path": path,
                                "cost": cost,
                                "steps": len(path) - 1,
                                "meeting_node": prev_node,
                                "expanded": expanded,
                            }
                        q_b.append(prev_node)

    _emit_g(rec, graph, "unreachable", "Bidirectional frontiers failed to intersect.", 6, visited_nodes=set(parent_f) | set(parent_b))
    return {"found": False, "path": [], "cost": None, "steps": 0, "meeting_node": None, "expanded": expanded}


# ---------------------------------------------------------------------------
# 3.2 Informed Graph Search (5)
# ---------------------------------------------------------------------------


def best_first_search(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    adj, _ = _build_adj(graph)
    h_map = _heuristic_map(graph, config["params"])
    start, goal = graph["start"], graph["goal"]
    parent: dict[str, str | None] = {start: None}
    seen: set[str] = {start}
    closed: set[str] = set()
    frontier: set[str] = {start}
    heap: list[tuple[float, int, str]] = [(h_map[start], 0, start)]
    seq = 1

    while heap:
        rec.step()
        h_val, _, cur = heapq.heappop(heap)
        frontier.discard(cur)
        closed.add(cur)
        cur_path = _reconstruct_graph_path(parent, cur)
        _emit_g(
            rec,
            graph,
            "expand",
            f"Expand {cur} with lowest h={h_val:g}.",
            3,
            active_nodes=[cur],
            active_edges=_path_edges(cur_path),
            visited_nodes=closed,
            frontier_nodes=frontier,
            work_steps=1,
        )
        if cur == goal:
            cost = _path_cost(adj, cur_path)
            _emit_g(
                rec,
                graph,
                "found",
                f"Greedy best-first reached {goal} with cost {cost}.",
                4,
                active_nodes=cur_path,
                active_edges=_path_edges(cur_path),
                visited_nodes=closed,
            )
            return {
                "found": True,
                "path": cur_path,
                "cost": cost,
                "steps": len(cur_path) - 1,
                "expanded": len(closed),
            }
        for nxt, _ in adj[cur]:
            if nxt in seen:
                continue
            seen.add(nxt)
            parent[nxt] = cur
            frontier.add(nxt)
            heapq.heappush(heap, (h_map[nxt], seq, nxt))
            seq += 1
            _emit_g(
                rec,
                graph,
                "frontier",
                f"Queue {nxt} with h={h_map[nxt]:g}.",
                6,
                active_nodes=[nxt],
                active_edges=[[cur, nxt]],
                visited_nodes=closed,
                frontier_nodes=frontier,
                work_steps=1,
            )

    _emit_g(rec, graph, "unreachable", "Frontier empty; goal unreachable.", 7, visited_nodes=closed)
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": len(closed)}


def rbfs_search(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    _ensure_non_negative_weights(graph)
    adj, _ = _build_adj(graph)
    h_map = _heuristic_map(graph, config["params"])
    start, goal = graph["start"], graph["goal"]
    visited: set[str] = set()
    expanded = 0

    def rbfs(node: str, g_val: float, f_val: float, f_limit: float, path: list[str], path_set: set[str]) -> tuple[bool, list[str], float, float]:
        nonlocal expanded
        rec.step()
        visited.add(node)
        expanded += 1
        _emit_g(
            rec,
            graph,
            "expand",
            f"RBFS at {node}: f={f_val:g}, f_limit={f_limit if f_limit < INF else 'inf'}.",
            2,
            active_nodes=[node],
            active_edges=_path_edges(path),
            visited_nodes=visited,
            work_steps=1,
        )
        if node == goal:
            return True, path, g_val, f_val

        successors: list[list] = []
        for idx, (nxt, w) in enumerate(adj[node]):
            if nxt in path_set:
                continue
            ng = g_val + w
            nf = max(ng + h_map[nxt], f_val)
            successors.append([nf, idx, nxt, ng])
        if not successors:
            return False, [], 0.0, float(INF)

        while True:
            rec.step()
            successors.sort(key=lambda item: (item[0], item[1]))
            best = successors[0]
            if best[0] > f_limit or best[0] >= INF:
                _emit_g(
                    rec,
                    graph,
                    "unwind",
                    f"Unwind from {node}: best child {best[2]} f={best[0] if best[0] < INF else 'inf'} exceeds budget {f_limit if f_limit < INF else 'inf'}.",
                    4,
                    active_nodes=[node],
                    visited_nodes=visited,
                    work_steps=1,
                )
                return False, [], 0.0, best[0]
            alternative = successors[1][0] if len(successors) > 1 else float(INF)
            found, sol_path, sol_cost, backed_f = rbfs(
                best[2],
                best[3],
                best[0],
                min(f_limit, alternative),
                [*path, best[2]],
                path_set | {best[2]},
            )
            best[0] = backed_f
            if found:
                return True, sol_path, sol_cost, backed_f

    found, path, cost_f, _ = rbfs(start, 0.0, h_map[start], float(INF), [start], {start})
    if found:
        cost = int(cost_f) if cost_f.is_integer() else round(cost_f, 6)
        _emit_g(
            rec,
            graph,
            "found",
            f"RBFS found optimal path to {goal} with cost {cost}.",
            6,
            active_nodes=path,
            active_edges=_path_edges(path),
            visited_nodes=visited,
        )
        return {"found": True, "path": path, "cost": cost, "steps": len(path) - 1, "expanded": expanded}
    _emit_g(rec, graph, "unreachable", "RBFS exhausted paths without reaching goal.", 7, visited_nodes=visited)
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": expanded}


def memory_bounded_a_star(rec: Recorder, config: dict) -> dict:
    """Simplified Memory-Bounded A* (SMA*) with bounded frontier and f-cost backup."""
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    _ensure_non_negative_weights(graph)
    adj, _ = _build_adj(graph)
    h_map = _heuristic_map(graph, config["params"])
    start, goal = graph["start"], graph["goal"]
    mem_limit = max(2, int(config["params"].get("memory_limit", 4)))

    # Each node preserves per-child backed f-values so evicted subtrees never reset blindly.
    nid_counter = 0

    def make_node(state: str, g_val: float, f_val: float, parent_id: int | None, depth: int) -> dict:
        nonlocal nid_counter
        nid_counter += 1
        return {
            "id": nid_counter,
            "state": state,
            "g": g_val,
            "f": f_val,
            "parent": parent_id,
            "depth": depth,
            "children": {},  # nxt_state -> {"id": cid | None, "w": w, "f": backed_f}
            "dead": False,
        }

    def init_children(nd: dict, anc: set[str]) -> None:
        if nd["children"] or nd["dead"]:
            return
        if nd["state"] == goal:
            return
        if nd["depth"] >= mem_limit - 1:
            nd["dead"] = True
            nd["f"] = float(INF)
            return
        for nxt_state, w in adj[nd["state"]]:
            if nxt_state in anc:
                continue
            child_f = max(nd["f"], nd["g"] + w + h_map[nxt_state])
            prev_c = nd["children"].get(nxt_state)
            if prev_c is None or w < prev_c["w"]:
                nd["children"][nxt_state] = {"id": None, "w": w, "f": child_f}
        if not nd["children"]:
            nd["dead"] = True
            nd["f"] = float(INF)

    root = make_node(start, 0.0, h_map[start], None, 0)
    nodes_by_id: dict[int, dict] = {root["id"]: root}
    in_memory: set[int] = {root["id"]}
    visited_states: set[str] = set()
    expanded = 0

    def reconstruct_tree_path(nid: int) -> list[str]:
        path: list[str] = []
        cur: int | None = nid
        while cur is not None:
            nd = nodes_by_id[cur]
            path.append(nd["state"])
            cur = nd["parent"]
        path.reverse()
        return path

    def ancestors_states(nid: int) -> tuple[set[str], set[int]]:
        states: set[str] = set()
        ids: set[int] = set()
        cur: int | None = nid
        while cur is not None:
            ids.add(cur)
            nd = nodes_by_id[cur]
            states.add(nd["state"])
            cur = nd["parent"]
        return states, ids

    def backup_upward(nid: int | None) -> None:
        cur = nid
        while cur is not None and cur in in_memory:
            nd = nodes_by_id[cur]
            if nd["state"] == goal:
                break
            if not nd["children"]:
                break
            vals = []
            for _st, rec_c in nd["children"].items():
                cid = rec_c["id"]
                if cid is not None and cid in in_memory:
                    rec_c["f"] = nodes_by_id[cid]["f"]
                vals.append(rec_c["f"])
            new_f = min(vals) if vals else float(INF)
            if new_f != nd["f"]:
                nd["f"] = new_f
                if new_f >= INF:
                    nd["dead"] = True
                    in_memory.discard(cur)
                p_id = nd["parent"]
                if p_id is not None and p_id in in_memory:
                    p_children = nodes_by_id[p_id]["children"]
                    if nd["state"] in p_children:
                        p_children[nd["state"]]["f"] = new_f
                        if cur not in in_memory:
                            p_children[nd["state"]]["id"] = None
                cur = p_id
                continue
            break

    while in_memory:
        rec.step()
        expandable: list[dict] = []
        for nid in list(in_memory):
            if nid not in in_memory:
                continue
            nd = nodes_by_id[nid]
            if nd["dead"] or nd["f"] >= INF:
                continue
            if nd["state"] == goal:
                expandable.append(nd)
                continue
            was_empty = not nd["children"]
            anc_s, _ = ancestors_states(nid)
            init_children(nd, anc_s)
            if not nd["dead"] and was_empty and nd["children"]:
                backup_upward(nid)
            if nd["dead"] or nd["f"] >= INF:
                in_memory.discard(nid)
                if nd["parent"] is not None and nd["parent"] in nodes_by_id:
                    p_children = nodes_by_id[nd["parent"]]["children"]
                    if nd["state"] in p_children:
                        p_children[nd["state"]]["f"] = float(INF)
                        p_children[nd["state"]]["id"] = None
                backup_upward(nd["parent"])
                continue
            has_unmaterialized = any(
                (info["id"] is None or info["id"] not in in_memory) and info["f"] < INF
                for info in nd["children"].values()
            )
            if has_unmaterialized:
                expandable.append(nd)
        if not expandable:
            break
        expandable.sort(key=lambda nd: (nd["f"], -nd["depth"], nd["id"]))
        best = expandable[0]
        if best["f"] >= INF:
            break

        cur_state = best["state"]
        visited_states.add(cur_state)
        cur_path = reconstruct_tree_path(best["id"])
        _emit_g(
            rec,
            graph,
            "expand",
            f"SMA* selects {cur_state} (f={best['f']:g}, mem={len(in_memory)}/{mem_limit}).",
            3,
            active_nodes=[cur_state],
            active_edges=_path_edges(cur_path),
            visited_nodes=visited_states,
            frontier_nodes={nodes_by_id[nid]["state"] for nid in in_memory},
            work_steps=1,
        )
        if cur_state == goal:
            cost = int(best["g"]) if best["g"].is_integer() else round(best["g"], 6)
            _emit_g(
                rec,
                graph,
                "found",
                f"SMA* reached {goal} with cost {cost} under memory limit {mem_limit}.",
                4,
                active_nodes=cur_path,
                active_edges=_path_edges(cur_path),
                visited_nodes=visited_states,
            )
            return {
                "found": True,
                "path": cur_path,
                "cost": cost,
                "steps": len(cur_path) - 1,
                "memory_limit": mem_limit,
                "expanded": expanded,
            }

        unmat = [
            (info["f"], best["g"] + info["w"] + h_map[nxt_s], nxt_s, info)
            for nxt_s, info in best["children"].items()
            if (info["id"] is None or info["id"] not in in_memory) and info["f"] < INF
        ]
        if not unmat:
            backup_upward(best["id"])
            continue
        unmat.sort(key=lambda item: (item[0], item[1], item[2]))
        cand_f, _, nxt_state, info = unmat[0]

        _, anc_ids = ancestors_states(best["id"])
        while len(in_memory) >= mem_limit:
            rec.step()
            evictable = [
                nodes_by_id[nid]
                for nid in in_memory
                if nid not in anc_ids
                and not any(
                    c_info["id"] is not None and c_info["id"] in in_memory
                    for c_info in nodes_by_id[nid]["children"].values()
                )
            ]
            if not evictable:
                break
            evictable.sort(key=lambda nd: (-nd["f"], nd["depth"], -nd["id"]))
            victim = evictable[0]
            in_memory.discard(victim["id"])
            p_id = victim["parent"]
            if p_id is not None and p_id in in_memory:
                p_nd = nodes_by_id[p_id]
                if victim["state"] in p_nd["children"]:
                    p_nd["children"][victim["state"]]["id"] = None
                    p_nd["children"][victim["state"]]["f"] = victim["f"]
                backup_upward(p_id)
            _emit_g(
                rec,
                graph,
                "evict",
                f"Evict leaf {victim['state']} (backed f={victim['f']:g}) to stay within memory limit {mem_limit}.",
                6,
                active_nodes=[victim["state"]],
                visited_nodes=visited_states,
                frontier_nodes={nodes_by_id[nid]["state"] for nid in in_memory},
            )

        if len(in_memory) >= mem_limit or best["id"] not in in_memory:
            info["f"] = float(INF)
            backup_upward(best["id"])
            continue

        expanded += 1
        child = make_node(nxt_state, best["g"] + info["w"], cand_f, best["id"], best["depth"] + 1)
        nodes_by_id[child["id"]] = child
        info["id"] = child["id"]
        in_memory.add(child["id"])
        backup_upward(best["id"])

    _emit_g(rec, graph, "unreachable", f"SMA* exhausted paths within memory limit {mem_limit}.", 7, visited_nodes=visited_states)
    return {"found": False, "path": [], "cost": None, "steps": 0, "memory_limit": mem_limit, "expanded": expanded}


def beam_search(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    adj, _ = _build_adj(graph)
    h_map = _heuristic_map(graph, config["params"])
    start, goal = graph["start"], graph["goal"]
    beam_width = max(1, int(config["params"].get("beam_width", 2)))
    score_mode = str(config["params"].get("score_mode", "h"))

    beam: list[tuple[float, float, list[str]]] = [(h_map[start], 0.0, [start])]
    visited: set[str] = {start}
    expanded = 0

    while beam:
        rec.step()
        candidates: list[tuple[float, float, list[str]]] = []
        beam_nodes = [item[2][-1] for item in beam]
        _emit_g(
            rec,
            graph,
            "beam_layer",
            f"Expand beam of width {len(beam)}: {beam_nodes}.",
            3,
            active_nodes=beam_nodes,
            visited_nodes=visited,
            frontier_nodes=beam_nodes,
            work_steps=len(beam),
        )
        for _, g_cur, path in beam:
            cur = path[-1]
            expanded += 1
            if cur == goal:
                cost = int(g_cur) if g_cur.is_integer() else round(g_cur, 6)
                _emit_g(
                    rec,
                    graph,
                    "found",
                    f"Beam search reached {goal} with cost {cost}.",
                    4,
                    active_nodes=path,
                    active_edges=_path_edges(path),
                    visited_nodes=visited,
                )
                return {
                    "found": True,
                    "path": path,
                    "cost": cost,
                    "steps": len(path) - 1,
                    "beam_width": beam_width,
                    "expanded": expanded,
                }
            for nxt, w in adj[cur]:
                if nxt in visited or nxt in path:
                    continue
                ng = g_cur + w
                score = ng + h_map[nxt] if score_mode == "f" else h_map[nxt]
                candidates.append((score, ng, [*path, nxt]))

        if not candidates:
            break
        candidates.sort(key=lambda item: (item[0], item[1], item[2][-1]))
        deduped: list[tuple[float, float, list[str]]] = []
        seen_end: set[str] = set()
        for cand in candidates:
            end_node = cand[2][-1]
            if end_node not in seen_end:
                seen_end.add(end_node)
                deduped.append(cand)
        beam = deduped[:beam_width]
        for _, _, c_path in beam:
            visited.add(c_path[-1])

    _emit_g(rec, graph, "unreachable", "Beam collapsed without reaching goal.", 6, visited_nodes=visited)
    return {"found": False, "path": [], "cost": None, "steps": 0, "beam_width": beam_width, "expanded": expanded}


def ida_star(rec: Recorder, config: dict) -> dict:
    graph = config["graph"]
    if (empty := _empty_graph_check(rec, graph)) is not None:
        return empty
    _ensure_non_negative_weights(graph)
    adj, _ = _build_adj(graph)
    h_map = _heuristic_map(graph, config["params"])
    start, goal = graph["start"], graph["goal"]
    threshold = h_map[start]
    visited: set[str] = set()
    expanded = 0
    iterations = 0

    def search(path: list[str], g_val: float, bound: float, path_set: set[str]) -> tuple[bool, float, list[str], float]:
        nonlocal expanded
        node = path[-1]
        f_val = g_val + h_map[node]
        if f_val > bound:
            return False, f_val, [], 0.0
        rec.step()
        visited.add(node)
        expanded += 1
        _emit_g(
            rec,
            graph,
            "visit",
            f"IDA* visit {node}: g={g_val:g}, h={h_map[node]:g}, f={f_val:g} <= {bound:g}.",
            4,
            active_nodes=[node],
            active_edges=_path_edges(path),
            visited_nodes=visited,
            work_steps=1,
        )
        if node == goal:
            return True, f_val, path, g_val
        min_exceed = float(INF)
        for nxt, w in adj[node]:
            if nxt in path_set:
                continue
            found, child_f, sol_path, sol_cost = search([*path, nxt], g_val + w, bound, path_set | {nxt})
            if found:
                return True, child_f, sol_path, sol_cost
            if child_f < min_exceed:
                min_exceed = child_f
        return False, min_exceed, [], 0.0

    while True:
        rec.step()
        iterations += 1
        _emit_g(rec, graph, "threshold", f"IDA* iteration {iterations} with f-bound {threshold:g}.", 2, visited_nodes=visited)
        found, next_bound, path, sol_cost = search([start], 0.0, threshold, {start})
        if found:
            cost = int(sol_cost) if sol_cost.is_integer() else round(sol_cost, 6)
            _emit_g(
                rec,
                graph,
                "found",
                f"IDA* reached {goal} with optimal cost {cost}.",
                5,
                active_nodes=path,
                active_edges=_path_edges(path),
                visited_nodes=visited,
            )
            return {
                "found": True,
                "path": path,
                "cost": cost,
                "steps": len(path) - 1,
                "iterations": iterations,
                "expanded": expanded,
            }
        if next_bound >= INF:
            _emit_g(rec, graph, "unreachable", "IDA* bound reached infinity; goal unreachable.", 6, visited_nodes=visited)
            return {
                "found": False,
                "path": [],
                "cost": None,
                "steps": 0,
                "iterations": iterations,
                "expanded": expanded,
            }
        threshold = next_bound


# ---------------------------------------------------------------------------
# 3.3 Heuristic Search (7, seeded, params-driven)
# ---------------------------------------------------------------------------

DEFAULT_LANDSCAPE = [2, 5, 8, 6, 3, 1, 4, 9, 12, 10, 6, 2, 7, 14, 11, 4]


def _read_landscape(params: dict) -> list[float]:
    raw = params.get("landscape", DEFAULT_LANDSCAPE)
    if not isinstance(raw, list) or not raw:
        return [float(v) for v in DEFAULT_LANDSCAPE]
    return [float(v) for v in raw]


def _landscape_neighbors(idx: int, n: int) -> list[int]:
    nbrs = []
    if idx - 1 >= 0:
        nbrs.append(idx - 1)
    if idx + 1 < n:
        nbrs.append(idx + 1)
    return nbrs


def simple_hill_climbing(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    cur = max(0, min(n - 1, int(params.get("start", 0))))
    steps = 0
    trajectory = [cur]
    while True:
        rec.step()
        rec.emit_structure(
            "evaluate",
            f"At index {cur} with value {landscape[cur]:g}.",
            2,
            "generic",
            [{"label": f"{i}:{v:g}"} for i, v in enumerate(landscape)],
            pointers={"current": cur, "peak_val": landscape[cur]},
            active_indices=[cur],
            comparisons=1,
        )
        best_nbr = None
        best_val = landscape[cur]
        for nxt in _landscape_neighbors(cur, n):
            if landscape[nxt] > best_val:
                best_val = landscape[nxt]
                best_nbr = nxt
        if best_nbr is None:
            rec.emit_structure(
                "converged",
                f"Local optimum reached at index {cur} (value {landscape[cur]:g}).",
                5,
                "generic",
                [{"label": f"{i}:{v:g}"} for i, v in enumerate(landscape)],
                pointers={"peak": cur, "value": landscape[cur]},
                active_indices=[cur],
            )
            return {
                "best_index": cur,
                "best_value": landscape[cur],
                "global_max": max(landscape),
                "found_global": landscape[cur] == max(landscape),
                "steps": steps,
                "trajectory": trajectory,
            }
        cur = best_nbr
        steps += 1
        trajectory.append(cur)


def stochastic_hill_climbing(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    rng = random.Random(int(params.get("seed", 42)))
    cur = max(0, min(n - 1, int(params.get("start", 0))))
    max_iters = max(1, min(500, int(params.get("max_iters", 40))))
    rows: list[list] = []
    trajectory = [cur]

    for step_idx in range(max_iters):
        rec.step()
        uphill = [nxt for nxt in _landscape_neighbors(cur, n) if landscape[nxt] > landscape[cur]]
        if not uphill:
            rows.append([step_idx, cur, landscape[cur], "-", "local_optimum"])
            rec.emit_table(
                "converged",
                f"No uphill neighbors from index {cur} (val={landscape[cur]:g}).",
                4,
                ["Step", "Index", "Value", "Chosen", "Action"],
                rows,
                active_cells=[[len(rows) - 1, 1], [len(rows) - 1, 2]],
            )
            break
        deltas = [landscape[nxt] - landscape[cur] for nxt in uphill]
        total_d = sum(deltas)
        pick_r = rng.random() * total_d
        acc = 0.0
        chosen = uphill[-1]
        for nxt, d in zip(uphill, deltas, strict=True):
            acc += d
            if acc >= pick_r:
                chosen = nxt
                break
        rows.append([step_idx, cur, landscape[cur], chosen, f"move -> {landscape[chosen]:g}"])
        rec.emit_table(
            "move",
            f"Stochastically move {cur} -> {chosen} (val {landscape[cur]:g} -> {landscape[chosen]:g}).",
            3,
            ["Step", "Index", "Value", "Chosen", "Action"],
            rows,
            active_cells=[[len(rows) - 1, 3]],
            comparisons=len(uphill),
        )
        cur = chosen
        trajectory.append(cur)

    return {
        "best_index": cur,
        "best_value": landscape[cur],
        "global_max": max(landscape),
        "trajectory": trajectory,
    }


def random_restart_hill_climbing(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    rng = random.Random(int(params.get("seed", 42)))
    restarts = max(1, min(30, int(params.get("restarts", 6))))
    global_best_idx = 0
    global_best_val = -float("inf")
    rows: list[list] = []

    for r_idx in range(restarts):
        rec.step()
        cur = rng.randrange(n)
        start_idx = cur
        hops = 0
        while True:
            rec.step()
            nbrs = _landscape_neighbors(cur, n)
            better = [nxt for nxt in nbrs if landscape[nxt] > landscape[cur]]
            if not better:
                break
            cur = max(better, key=lambda idx: landscape[idx])
            hops += 1
        if landscape[cur] > global_best_val:
            global_best_val = landscape[cur]
            global_best_idx = cur
        rows.append([r_idx + 1, start_idx, cur, landscape[cur], hops, global_best_val])
        rec.emit_table(
            "restart",
            f"Restart {r_idx + 1}: {start_idx} -> {cur} (val={landscape[cur]:g}, best={global_best_val:g}).",
            4,
            ["Restart", "Start", "PeakIdx", "PeakVal", "Hops", "GlobalBest"],
            rows,
            active_cells=[[len(rows) - 1, 3], [len(rows) - 1, 5]],
            comparisons=hops + 1,
        )

    return {
        "best_index": global_best_idx,
        "best_value": global_best_val,
        "global_max": max(landscape),
        "found_global": global_best_val == max(landscape),
        "restarts": restarts,
    }


def simulated_annealing(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    rng = random.Random(int(params.get("seed", 42)))
    cur = max(0, min(n - 1, int(params.get("start", 0))))
    temp = max(0.01, float(params.get("initial_temp", 12.0)))
    cooling = min(0.995, max(0.5, float(params.get("cooling", 0.9))))
    max_iters = max(1, min(300, int(params.get("max_iters", 45))))

    best_idx = cur
    best_val = landscape[cur]
    rows: list[list] = []

    for it in range(1, max_iters + 1):
        rec.step()
        nbrs = _landscape_neighbors(cur, n)
        if not nbrs:
            break
        nxt = rng.choice(nbrs)
        delta = landscape[nxt] - landscape[cur]
        if delta >= 0:
            prob = 1.0
            accepted = True
        else:
            exponent = max(-60.0, delta / max(temp, 1e-9))
            prob = math.exp(exponent)
            accepted = rng.random() < prob

        if accepted:
            cur = nxt
            if landscape[cur] > best_val:
                best_val = landscape[cur]
                best_idx = cur

        rows.append([it, round(temp, 4), cur, landscape[cur], round(delta, 4), round(prob, 4), accepted, best_val])
        if it <= 30 or accepted or it == max_iters:
            rec.emit_table(
                "anneal",
                f"Iter {it}: T={temp:.3f}, idx={cur}, val={landscape[cur]:g}, best={best_val:g}.",
                4,
                ["Iter", "Temp", "Idx", "Val", "Delta", "AcceptP", "Accepted", "BestVal"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 7]],
                comparisons=1,
            )
        temp *= cooling
        if temp < 1e-4:
            break

    return {
        "best_index": best_idx,
        "best_value": best_val,
        "final_index": cur,
        "global_max": max(landscape),
        "iterations": len(rows),
    }


def genetic_algorithm(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    target_str = str(params.get("target_bits", "11010110"))
    if not target_str or any(ch not in ("0", "1") for ch in target_str):
        target_str = "11010110"
    n_bits = len(target_str)
    pop_size = max(4, min(40, int(params.get("pop_size", 12))))
    generations = max(1, min(100, int(params.get("generations", 25))))
    mut_rate = min(0.5, max(0.0, float(params.get("mutation_rate", 0.08))))

    def fitness(chrom: list[int]) -> int:
        return sum(1 for a, b in zip(chrom, target_str, strict=True) if str(a) == b)

    pop = [[rng.randint(0, 1) for _ in range(n_bits)] for _ in range(pop_size)]
    best_chrom = max(pop, key=fitness)
    best_fit = fitness(best_chrom)
    rows: list[list] = []

    for gen in range(1, generations + 1):
        rec.step()
        scored = sorted([(fitness(c), c) for c in pop], key=lambda item: item[0], reverse=True)
        if scored[0][0] > best_fit:
            best_fit = scored[0][0]
            best_chrom = scored[0][1].copy()
        avg_fit = round(sum(s for s, _ in scored) / len(scored), 3)
        rows.append([gen, scored[0][0], avg_fit, best_fit, "".join(map(str, best_chrom))])
        rec.emit_table(
            "generation",
            f"Gen {gen}: best={best_fit}/{n_bits}, avg={avg_fit}.",
            3,
            ["Gen", "GenBest", "AvgFit", "GlobalBest", "BestChrom"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 3]],
            comparisons=pop_size,
        )
        if best_fit == n_bits:
            break

        next_pop = [scored[0][1].copy(), scored[1][1].copy()]
        while len(next_pop) < pop_size:
            p1 = max(rng.sample(scored, k=min(3, len(scored))), key=lambda item: item[0])[1]
            p2 = max(rng.sample(scored, k=min(3, len(scored))), key=lambda item: item[0])[1]
            cut = rng.randrange(1, n_bits) if n_bits > 1 else 1
            child = p1[:cut] + p2[cut:]
            for idx in range(n_bits):
                if rng.random() < mut_rate:
                    child[idx] ^= 1
            next_pop.append(child)
        pop = next_pop

    return {
        "best_chromosome": "".join(map(str, best_chrom)),
        "best_fitness": best_fit,
        "max_fitness": n_bits,
        "target_bits": target_str,
        "generations": len(rows),
    }


def local_beam_search(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    rng = random.Random(int(params.get("seed", 42)))
    k = max(1, min(n, int(params.get("beam_width", 3))))
    raw_starts = params.get("starts")
    if isinstance(raw_starts, list) and raw_starts:
        beam = sorted({max(0, min(n - 1, int(s))) for s in raw_starts})[:k]
    else:
        beam = sorted(rng.sample(range(n), k))

    best_idx = max(beam, key=lambda idx: landscape[idx])
    best_val = landscape[best_idx]
    seen_beams: set[tuple[int, ...]] = {tuple(sorted(beam))}

    for step_idx in range(1, 30):
        rec.step()
        rec.emit_structure(
            "beam",
            f"Step {step_idx}: beam={beam}, vals={[landscape[i] for i in beam]}.",
            2,
            "generic",
            [{"label": f"{i}:{landscape[i]:g}"} for i in beam],
            pointers={"best_idx": best_idx, "best_val": best_val},
            active_indices=list(range(len(beam))),
            comparisons=len(beam),
        )
        pool: set[int] = set(beam)
        for idx in beam:
            pool.update(_landscape_neighbors(idx, n))
        ranked = sorted(pool, key=lambda i: (landscape[i], -i), reverse=True)[:k]
        if not ranked:
            break
        top_idx = ranked[0]
        if landscape[top_idx] > best_val:
            best_idx = top_idx
            best_val = landscape[top_idx]
        beam_key = tuple(sorted(ranked))
        if beam_key in seen_beams:
            break
        seen_beams.add(beam_key)
        beam = ranked

    return {
        "best_index": best_idx,
        "best_value": best_val,
        "final_beam": beam,
        "global_max": max(landscape),
    }


def tabu_search(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    landscape = _read_landscape(params)
    n = len(landscape)
    cur = max(0, min(n - 1, int(params.get("start", 0))))
    tenure = max(1, min(10, int(params.get("tabu_tenure", 4))))
    max_iters = max(1, min(100, int(params.get("max_iters", 25))))

    tabu: deque[int] = deque([cur], maxlen=tenure)
    best_idx = cur
    best_val = landscape[cur]
    rows: list[list] = []

    for it in range(1, max_iters + 1):
        rec.step()
        nbrs = _landscape_neighbors(cur, n)
        if not nbrs:
            break
        # Aspiration criterion allows tabu move if it beats global best
        candidates = [
            nxt for nxt in nbrs if nxt not in tabu or landscape[nxt] > best_val
        ]
        if not candidates:
            candidates = nbrs
        nxt = max(candidates, key=lambda i: landscape[i])
        cur = nxt
        tabu.append(cur)
        if landscape[cur] > best_val:
            best_val = landscape[cur]
            best_idx = cur
        rows.append([it, cur, landscape[cur], list(tabu), best_idx, best_val])
        rec.emit_table(
            "tabu_step",
            f"Iter {it}: move to {cur} (val={landscape[cur]:g}), best={best_val:g}.",
            4,
            ["Iter", "CurIdx", "CurVal", "TabuList", "BestIdx", "BestVal"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 1], [min(len(rows), 20) - 1, 5]],
            comparisons=len(nbrs),
        )
        if best_val == max(landscape):
            break

    return {
        "best_index": best_idx,
        "best_value": best_val,
        "global_max": max(landscape),
        "iterations": len(rows),
    }


# ---------------------------------------------------------------------------
# 3.4 Game-Playing (5)
# ---------------------------------------------------------------------------


def _build_game_tree(params: dict) -> tuple[dict, list[str], list[dict], dict[str, list[float]]]:
    """Build a normalized game tree with graph coordinates for visualization."""
    raw_tree = params.get("tree")
    nodes: dict[str, dict] = {}
    order: list[str] = []
    edges: list[dict] = []
    positions: dict[str, list[float]] = {}
    counter = 0

    if isinstance(raw_tree, dict):
        def parse_dict(obj: dict | int | float, depth: int, is_max: bool) -> str:
            nonlocal counter
            counter += 1
            nid = f"N{counter}"
            if isinstance(obj, bool):
                raise ValueError("Game tree leaf values cannot be booleans.")
            if isinstance(obj, (int, float)):
                nodes[nid] = {"id": nid, "type": "leaf", "value": float(obj), "children": [], "probs": [], "depth": depth}
                order.append(nid)
                return nid
            if "value" in obj and not obj.get("children"):
                if isinstance(obj["value"], bool):
                    raise ValueError("Game tree leaf values cannot be booleans.")
                nodes[nid] = {"id": nid, "type": "leaf", "value": float(obj["value"]), "children": [], "probs": [], "depth": depth}
                order.append(nid)
                return nid
            ntype = str(obj.get("type", "max" if is_max else "min"))
            raw_children = obj.get("children")
            if not isinstance(raw_children, list) or not raw_children:
                raise ValueError(f"Internal game tree node {nid} must define a non-empty 'children' list.")
            child_ids = []
            for ch in raw_children:
                cid = parse_dict(ch, depth + 1, not is_max if ntype != "chance" else True)
                child_ids.append(cid)
                edges.append({"u": nid, "v": cid, "weight": 1})
            has_probs = "probs" in obj and obj["probs"] is not None
            probs = [float(p) for p in obj.get("probs", [])] if has_probs else []
            if any(p < 0 for p in probs):
                raise ValueError("Chance node probabilities must be non-negative.")
            if ntype == "chance":
                if has_probs and (len(probs) != len(child_ids) or sum(probs) <= 0):
                    raise ValueError("Chance node probabilities must match children count and have positive sum.")
                if not has_probs:
                    probs = [1.0 / len(child_ids)] * len(child_ids)
                else:
                    s = sum(probs)
                    probs = [p / s for p in probs]
            nodes[nid] = {"id": nid, "type": ntype, "value": None, "children": child_ids, "probs": probs, "depth": depth}
            order.append(nid)
            return nid

        root_id = parse_dict(raw_tree, 0, True)
    else:
        leaves = [float(v) for v in params.get("leaves", [3, 5, 6, 9, 1, 2, 0, -1])]
        if not leaves:
            leaves = [0.0]
        branching = max(2, min(4, int(params.get("branching", 2))))

        def build_from_values(vals: list[float], depth: int, is_max: bool) -> str:
            nonlocal counter
            counter += 1
            nid = f"N{counter}"
            if len(vals) == 1:
                nodes[nid] = {"id": nid, "type": "leaf", "value": vals[0], "children": [], "probs": [], "depth": depth}
                order.append(nid)
                return nid
            chunk_size = max(1, math.ceil(len(vals) / branching))
            chunks = [vals[i : i + chunk_size] for i in range(0, len(vals), chunk_size)]
            child_ids = []
            for ch in chunks:
                cid = build_from_values(ch, depth + 1, not is_max)
                child_ids.append(cid)
                edges.append({"u": nid, "v": cid, "weight": 1})
            nodes[nid] = {
                "id": nid,
                "type": "max" if is_max else "min",
                "value": None,
                "children": child_ids,
                "probs": [],
                "depth": depth,
            }
            order.append(nid)
            return nid

        root_id = build_from_values(leaves, 0, True)

    # Assign clean top-down coordinates
    by_depth: dict[int, list[str]] = {}
    leaf_x = 0

    def assign_pos(nid: str) -> float:
        nonlocal leaf_x
        nd = nodes[nid]
        by_depth.setdefault(nd["depth"], []).append(nid)
        if not nd["children"]:
            x = float(leaf_x * 100)
            leaf_x += 1
        else:
            xs = [assign_pos(cid) for cid in nd["children"]]
            x = sum(xs) / len(xs)
        positions[nid] = [x, float(nd["depth"] * 100)]
        return x

    assign_pos(root_id)
    return {"root": root_id, "nodes": nodes, "order": order}, order, edges, positions


def _emit_game_graph(
    rec: Recorder,
    tree_data: dict,
    edges: list[dict],
    positions: dict[str, list[float]],
    kind: str,
    message: str,
    line: int,
    *,
    active_nodes=(),
    active_edges=(),
    visited_nodes=(),
    colors: dict | None = None,
    work_steps: int = 0,
) -> None:
    nodes_map = tree_data["nodes"]
    payload_nodes = []
    tag_map = {"max": "MAX", "min": "MIN", "chance": "EXP"}
    for nid in tree_data["order"]:
        nd = nodes_map[nid]
        tag = tag_map.get(nd["type"], nd["type"].upper())
        if nd["type"] == "leaf":
            lbl = f"{nd['value']:g}"
        elif nd["value"] is not None:
            lbl = f"{tag}:{nd['value']:g}"
        else:
            lbl = tag
        payload_nodes.append({"id": nid, "label": lbl})
    rec.emit_graph(
        kind,
        message,
        line,
        payload_nodes,
        edges,
        directed=True,
        weighted=False,
        active_nodes=list(active_nodes),
        active_edges=[list(e) for e in active_edges],
        visited_nodes=list(visited_nodes),
        frontier_nodes=[],
        colors=colors,
        extra={"positions": positions},
        work_steps=work_steps,
    )


def minimax(rec: Recorder, config: dict) -> dict:
    tree_data, _, edges, positions = _build_game_tree(config["params"])
    nodes = tree_data["nodes"]
    visited: list[str] = []
    leaves_eval = 0

    def solve(nid: str) -> tuple[float, list[str]]:
        nonlocal leaves_eval
        rec.step()
        nd = nodes[nid]
        visited.append(nid)
        if nd["type"] == "chance":
            raise ValueError("Minimax applies to Max/Min game trees without chance nodes (use expectiminimax).")
        if nd["type"] == "leaf":
            leaves_eval += 1
            _emit_game_graph(
                rec, tree_data, edges, positions, "leaf", f"Evaluate leaf {nid} = {nd['value']:g}.", 2, active_nodes=[nid], visited_nodes=visited, work_steps=1
            )
            return nd["value"], [nid]

        best_val = -float("inf") if nd["type"] == "max" else float("inf")
        best_pv: list[str] = []
        for cid in nd["children"]:
            c_val, c_pv = solve(cid)
            if (nd["type"] == "max" and c_val > best_val) or (nd["type"] == "min" and c_val < best_val):
                best_val = c_val
                best_pv = c_pv
        nd["value"] = best_val
        _emit_game_graph(
            rec,
            tree_data,
            edges,
            positions,
            "backup",
            f"Back up {nd['type'].upper()} node {nid} = {best_val:g}.",
            4,
            active_nodes=[nid],
            visited_nodes=visited,
            work_steps=1,
        )
        return best_val, [nid, *best_pv]

    val, pv = solve(tree_data["root"])
    return {
        "value": int(val) if float(val).is_integer() else round(val, 6),
        "best_move": pv[1] if len(pv) > 1 else None,
        "pv": pv,
        "nodes_evaluated": len(visited),
        "leaves_evaluated": leaves_eval,
    }


def alpha_beta_pruning(rec: Recorder, config: dict) -> dict:
    tree_data, _, edges, positions = _build_game_tree(config["params"])
    nodes = tree_data["nodes"]
    visited: list[str] = []
    pruned: list[str] = []
    leaves_eval = 0
    colors: dict[str, int] = {}

    def solve(nid: str, alpha: float, beta: float) -> tuple[float, list[str]]:
        nonlocal leaves_eval
        rec.step()
        nd = nodes[nid]
        visited.append(nid)
        if nd["type"] == "chance":
            raise ValueError("Alpha-Beta Pruning applies to Max/Min game trees without chance nodes (use expectiminimax).")
        if nd["type"] == "leaf":
            leaves_eval += 1
            _emit_game_graph(
                rec,
                tree_data,
                edges,
                positions,
                "leaf",
                f"Evaluate leaf {nid} = {nd['value']:g} (α={alpha:g}, β={beta:g}).",
                2,
                active_nodes=[nid],
                visited_nodes=visited,
                colors=colors,
                work_steps=1,
            )
            return nd["value"], [nid]

        is_max = nd["type"] == "max"
        best_val = -float("inf") if is_max else float("inf")
        best_pv: list[str] = []
        for idx, cid in enumerate(nd["children"]):
            c_val, c_pv = solve(cid, alpha, beta)
            if (is_max and c_val > best_val) or (not is_max and c_val < best_val):
                best_val = c_val
                best_pv = c_pv
            if is_max:
                alpha = max(alpha, best_val)
            else:
                beta = min(beta, best_val)
            if alpha >= beta and idx + 1 < len(nd["children"]):
                rem = nd["children"][idx + 1 :]
                pruned.extend(rem)
                for r_id in rem:
                    colors[r_id] = 3
                _emit_game_graph(
                    rec,
                    tree_data,
                    edges,
                    positions,
                    "prune",
                    f"Prune siblings {rem} under {nid} since α={alpha:g} >= β={beta:g}.",
                    5,
                    active_nodes=[nid],
                    visited_nodes=visited,
                    colors=colors,
                )
                break
        nd["value"] = best_val
        _emit_game_graph(
            rec,
            tree_data,
            edges,
            positions,
            "backup",
            f"Back up {nd['type'].upper()} node {nid} = {best_val:g}.",
            6,
            active_nodes=[nid],
            visited_nodes=visited,
            colors=colors,
            work_steps=1,
        )
        return best_val, [nid, *best_pv]

    val, pv = solve(tree_data["root"], -float("inf"), float("inf"))
    return {
        "value": int(val) if float(val).is_integer() else round(val, 6),
        "best_move": pv[1] if len(pv) > 1 else None,
        "pv": pv,
        "nodes_evaluated": len(visited),
        "leaves_evaluated": leaves_eval,
        "pruned_count": len(pruned),
        "pruned_nodes": pruned,
    }


def negamax(rec: Recorder, config: dict) -> dict:
    tree_data, _, edges, positions = _build_game_tree(config["params"])
    nodes = tree_data["nodes"]
    visited: list[str] = []
    leaves_eval = 0

    def solve(nid: str, color: int) -> tuple[float, list[str]]:
        nonlocal leaves_eval
        rec.step()
        nd = nodes[nid]
        visited.append(nid)
        if nd["type"] == "chance":
            raise ValueError("Negamax applies only to two-player zero-sum Max/Min game trees without chance nodes.")
        if nd["type"] == "leaf":
            leaves_eval += 1
            signed_val = color * nd["value"]
            _emit_game_graph(
                rec,
                tree_data,
                edges,
                positions,
                "leaf",
                f"Leaf {nid}: raw={nd['value']:g}, color={color:+d} -> {signed_val:g}.",
                2,
                active_nodes=[nid],
                visited_nodes=visited,
                work_steps=1,
            )
            return signed_val, [nid]

        expected_type = "max" if color == 1 else "min"
        if nd["type"] != expected_type:
            raise ValueError("Negamax requires alternating MAX and MIN levels starting from a MAX root.")

        best_val = -float("inf")
        best_pv: list[str] = []
        for cid in nd["children"]:
            c_val, c_pv = solve(cid, -color)
            score = -c_val
            if score > best_val:
                best_val = score
                best_pv = c_pv
        nd["value"] = best_val * color
        _emit_game_graph(
            rec,
            tree_data,
            edges,
            positions,
            "backup",
            f"Negamax {nid} (color={color:+d}) = {best_val:g}.",
            4,
            active_nodes=[nid],
            visited_nodes=visited,
            work_steps=1,
        )
        return best_val, [nid, *best_pv]

    val, pv = solve(tree_data["root"], 1)
    return {
        "value": int(val) if float(val).is_integer() else round(val, 6),
        "best_move": pv[1] if len(pv) > 1 else None,
        "pv": pv,
        "nodes_evaluated": len(visited),
        "leaves_evaluated": leaves_eval,
    }


def mcts_search(rec: Recorder, config: dict) -> dict:
    """Seeded MCTS with UCB1 selection on Tic-Tac-Toe."""
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    iterations = max(10, min(200, int(params.get("iterations", 80))))
    c_param = float(params.get("exploration_c", 1.414))
    raw_board = params.get("board", ["X", "X", "", "O", "O", "", "", "", ""])
    board = [str(cell) if cell in ("X", "O") else "" for cell in list(raw_board)[:9]]
    while len(board) < 9:
        board.append("")

    win_lines = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))

    def winner(b: list[str]) -> str | None:
        for i, j, k in win_lines:
            if b[i] and b[i] == b[j] == b[k]:
                return b[i]
        return None

    x_cnt = board.count("X")
    o_cnt = board.count("O")
    root_player = "X" if x_cnt <= o_cnt else "O"

    def make_mcts_node(state: list[str], player: str, move: int | None, parent: dict | None) -> dict:
        empties = [i for i, v in enumerate(state) if v == ""]
        return {
            "state": state,
            "player": player,
            "move": move,
            "parent": parent,
            "untried": empties if winner(state) is None else [],
            "children": [],
            "visits": 0,
            "wins": 0.0,
        }

    root = make_mcts_node(board, root_player, None, None)

    for it in range(1, iterations + 1):
        rec.step()
        node = root
        # Selection
        while not node["untried"] and node["children"]:
            parent_n = max(1, node["visits"])
            node = max(
                node["children"],
                key=lambda ch: (ch["wins"] / ch["visits"]) + c_param * math.sqrt(math.log(parent_n) / ch["visits"]),
            )
        # Expansion
        if node["untried"]:
            mv = node["untried"].pop(0)
            nxt_state = node["state"].copy()
            nxt_state[mv] = node["player"]
            nxt_player = "O" if node["player"] == "X" else "X"
            child = make_mcts_node(nxt_state, nxt_player, mv, node)
            node["children"].append(child)
            node = child
        # Rollout
        sim_state = node["state"].copy()
        sim_player = node["player"]
        w = winner(sim_state)
        empties = [i for i, v in enumerate(sim_state) if v == ""]
        while w is None and empties:
            rec.step()
            pick = rng.choice(empties)
            empties.remove(pick)
            sim_state[pick] = sim_player
            sim_player = "O" if sim_player == "X" else "X"
            w = winner(sim_state)
        reward_root = 1.0 if w == root_player else (0.5 if w is None else 0.0)
        # Backpropagation
        cur: dict | None = node
        while cur is not None:
            cur["visits"] += 1
            # Reward from perspective of parent that moved into cur
            if cur["parent"] is None:
                cur["wins"] += reward_root
            else:
                mover = cur["parent"]["player"]
                cur["wins"] += 1.0 if w == mover else (0.5 if w is None else 0.0)
            cur = cur["parent"]

        if it in (1, iterations // 2, iterations) or it % 20 == 0:
            rows = []
            for ch in sorted(root["children"], key=lambda c: c["visits"], reverse=True):
                q_val = ch["wins"] / max(1, ch["visits"])
                ucb = q_val + c_param * math.sqrt(math.log(max(1, root["visits"])) / max(1, ch["visits"]))
                rows.append([ch["move"], ch["visits"], round(ch["wins"], 2), round(q_val, 4), round(ucb, 4)])
            if rows:
                rec.emit_table(
                    "mcts_iter",
                    f"MCTS iteration {it}/{iterations}: top move = {rows[0][0]}.",
                    4,
                    ["Move", "Visits", "Wins", "WinRate", "UCB1"],
                    rows,
                    active_cells=[[0, 0], [0, 1]],
                    comparisons=len(rows),
                )

    if not root["children"]:
        rec.emit_table("terminal", "Board already terminal; no legal moves.", 5, ["Move", "Visits"], [])
        return {"best_move": None, "player": root_player, "iterations": iterations, "stats": []}

    best_child = max(root["children"], key=lambda c: (c["visits"], c["wins"]))
    stats = [
        {"move": c["move"], "visits": c["visits"], "win_rate": round(c["wins"] / max(1, c["visits"]), 4)}
        for c in sorted(root["children"], key=lambda c: c["visits"], reverse=True)
    ]
    return {
        "best_move": best_child["move"],
        "player": root_player,
        "iterations": iterations,
        "stats": stats,
    }


def expectiminimax(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    if "tree" in params:
        tree_params = {"tree": params["tree"]}
    else:
        branches = params.get(
            "branches",
            [{"probs": [0.5, 0.5], "values": [3, 7]}, {"probs": [0.5, 0.5], "values": [2, 9]}],
        )
        tree_params = {
            "tree": {
                "type": "max",
                "children": [
                    {"type": "chance", "probs": b["probs"], "children": list(b["values"])}
                    for b in branches
                ],
            }
        }
    tree_data, _, edges, positions = _build_game_tree(tree_params)
    nodes = tree_data["nodes"]
    visited: list[str] = []

    def solve(nid: str) -> tuple[float, list[str]]:
        rec.step()
        nd = nodes[nid]
        visited.append(nid)
        if nd["type"] == "leaf":
            _emit_game_graph(
                rec, tree_data, edges, positions, "leaf", f"Leaf {nid} = {nd['value']:g}.", 2, active_nodes=[nid], visited_nodes=visited, work_steps=1
            )
            return nd["value"], [nid]

        if nd["type"] == "chance":
            exp_val = 0.0
            for cid, prob in zip(nd["children"], nd["probs"], strict=True):
                c_val, _ = solve(cid)
                exp_val += prob * c_val
            nd["value"] = exp_val
            _emit_game_graph(
                rec,
                tree_data,
                edges,
                positions,
                "chance",
                f"Expectation at CHANCE {nid} = {exp_val:g}.",
                4,
                active_nodes=[nid],
                visited_nodes=visited,
                work_steps=1,
            )
            return exp_val, [nid]

        is_max = nd["type"] == "max"
        best_val = -float("inf") if is_max else float("inf")
        best_pv: list[str] = []
        for cid in nd["children"]:
            c_val, c_pv = solve(cid)
            if (is_max and c_val > best_val) or (not is_max and c_val < best_val):
                best_val = c_val
                best_pv = c_pv
        nd["value"] = best_val
        _emit_game_graph(
            rec,
            tree_data,
            edges,
            positions,
            "backup",
            f"Back up {nd['type'].upper()} {nid} = {best_val:g}.",
            5,
            active_nodes=[nid],
            visited_nodes=visited,
            work_steps=1,
        )
        return best_val, [nid, *best_pv]

    val, pv = solve(tree_data["root"])
    return {
        "value": int(val) if float(val).is_integer() else round(val, 6),
        "best_move": pv[1] if len(pv) > 1 else None,
        "nodes_evaluated": len(visited),
    }


# ---------------------------------------------------------------------------
# 3.5 Constraint Satisfaction Problems (4)
# ---------------------------------------------------------------------------

AUSTRALIA_VARS = ["WA", "NT", "SA", "Q", "NSW", "V", "T"]
AUSTRALIA_CONSTRAINTS = [
    ["WA", "!=", "NT"],
    ["WA", "!=", "SA"],
    ["NT", "!=", "SA"],
    ["NT", "!=", "Q"],
    ["SA", "!=", "Q"],
    ["SA", "!=", "NSW"],
    ["SA", "!=", "V"],
    ["Q", "!=", "NSW"],
    ["NSW", "!=", "V"],
]


def _check_rel(a, op: str, b) -> bool:
    if op == "!=":
        return a != b
    if op == "==":
        return a == b
    if op == "<":
        return a < b
    if op == "<=":
        return a <= b
    if op == ">":
        return a > b
    if op == ">=":
        return a >= b
    return a != b


def _flip_op(op: str) -> str:
    return {"<": ">", "<=": ">=", ">": "<", ">=": "<="}.get(op, op)


def _parse_csp(params: dict, ac3_default: bool = False) -> tuple[list[str], dict[str, list], dict[str, list[tuple[str, str]]]]:
    if "variables" in params:
        variables = [str(v) for v in params["variables"]]
        if len(variables) != len(set(variables)):
            raise ValueError("CSP variable names must be distinct.")
    elif ac3_default:
        variables = ["WA", "NT", "SA", "Q", "NSW", "V"]
    else:
        variables = list(AUSTRALIA_VARS)

    if "domains" in params and isinstance(params["domains"], dict):
        domains = {v: list(params["domains"].get(v, [])) for v in variables}
    elif ac3_default:
        domains = {
            "WA": ["R"],
            "NT": ["R", "G"],
            "SA": ["R", "G", "B"],
            "Q": ["R", "G"],
            "NSW": ["G", "B"],
            "V": ["R", "G", "B"],
        }
    else:
        domains = {v: ["R", "G", "B"] for v in variables}

    raw_cons = params.get(
        "constraints",
        [c for c in AUSTRALIA_CONSTRAINTS if c[0] in domains and c[2] in domains] if ac3_default else AUSTRALIA_CONSTRAINTS,
    )
    adj: dict[str, list[tuple[str, str]]] = {v: [] for v in variables}
    for c in raw_cons:
        if isinstance(c, (list, tuple)) and len(c) == 3:
            u, op, v = str(c[0]), str(c[1]), str(c[2])
        elif isinstance(c, dict):
            u, op, v = str(c.get("u", "")), str(c.get("op", "!=")), str(c.get("v", ""))
        else:
            continue
        if u in adj and v in adj:
            if u == v:
                domains[u] = [val for val in domains[u] if _check_rel(val, op, val)]
            else:
                adj[u].append((v, op))
                adj[v].append((u, _flip_op(op)))
    return variables, domains, adj


def _is_consistent_assign(var: str, val, assignment: dict, adj: dict[str, list[tuple[str, str]]]) -> bool:
    for nbr, op in adj[var]:
        if nbr in assignment and not _check_rel(val, op, assignment[nbr]):
            return False
    return True


def _emit_csp_struct(rec: Recorder, variables: list[str], assignment: dict, domains: dict, active_var: str | None, kind: str, msg: str, line: int) -> None:
    items = []
    active_idx = []
    for i, v in enumerate(variables):
        if v in assignment:
            items.append({"label": f"{v}={assignment[v]}"})
        else:
            items.append({"label": f"{v}:{','.join(map(str, domains[v]))}"})
        if v == active_var:
            active_idx.append(i)
    rec.emit_structure(
        kind,
        msg,
        line,
        "generic",
        items,
        pointers={"assigned": len(assignment), "total": len(variables)},
        active_indices=active_idx,
        comparisons=1,
    )


def csp_backtracking(rec: Recorder, config: dict) -> dict:
    variables, domains, adj = _parse_csp(config["params"])
    assignment: dict = {}
    backtracks = 0
    nodes = 0

    def solve(idx: int) -> bool:
        nonlocal backtracks, nodes
        rec.step()
        if idx == len(variables):
            return True
        var = variables[idx]
        for val in domains[var]:
            nodes += 1
            if _is_consistent_assign(var, val, assignment, adj):
                assignment[var] = val
                _emit_csp_struct(rec, variables, assignment, domains, var, "assign", f"Assign {var} = {val}.", 3)
                if solve(idx + 1):
                    return True
                del assignment[var]
                backtracks += 1
                _emit_csp_struct(rec, variables, assignment, domains, var, "backtrack", f"Backtrack from {var} = {val}.", 5)
        return False

    solved = solve(0)
    return {"solved": solved, "assignment": assignment if solved else {}, "nodes_tried": nodes, "backtracks": backtracks}


def csp_forward_checking(rec: Recorder, config: dict) -> dict:
    variables, domains, adj = _parse_csp(config["params"])
    assignment: dict = {}
    backtracks = 0
    nodes = 0

    def solve(idx: int, cur_domains: dict[str, list]) -> bool:
        nonlocal backtracks, nodes
        rec.step()
        if idx == len(variables):
            return True
        var = variables[idx]
        for val in cur_domains[var]:
            nodes += 1
            if not _is_consistent_assign(var, val, assignment, adj):
                continue
            assignment[var] = val
            next_domains = {k: list(v) for k, v in cur_domains.items()}
            next_domains[var] = [val]
            wipeout = False
            for nbr, op in adj[var]:
                if nbr not in assignment:
                    filtered = [nv for nv in next_domains[nbr] if _check_rel(val, op, nv)]
                    next_domains[nbr] = filtered
                    if not filtered:
                        wipeout = True
                        break
            _emit_csp_struct(rec, variables, assignment, next_domains, var, "forward_check", f"Assign {var}={val}, forward-check neighbors.", 4)
            if not wipeout and solve(idx + 1, next_domains):
                return True
            del assignment[var]
            backtracks += 1
        return False

    solved = solve(0, domains)
    return {"solved": solved, "assignment": assignment if solved else {}, "nodes_tried": nodes, "backtracks": backtracks}


def ac3_arc_consistency(rec: Recorder, config: dict) -> dict:
    variables, domains, adj = _parse_csp(config["params"], ac3_default=True)
    initial_sizes = {v: len(domains[v]) for v in variables}
    queue = deque((xi, xj, op) for xi in variables for xj, op in adj[xi])
    revisions = 0
    rows: list[list] = []

    if any(not domains[v] for v in variables):
        rec.emit_table(
            "inconsistent",
            "AC-3 detected an empty domain before propagation.",
            1,
            ["Variable", "Domain"],
            [[v, list(domains[v])] for v in variables],
        )
        return {
            "consistent": False,
            "domains": domains,
            "revisions": 0,
            "reduced_count": sum(initial_sizes[v] - len(domains[v]) for v in variables),
        }

    def revise(xi: str, xj: str, op: str) -> bool:
        removed = []
        for x in list(domains[xi]):
            if not any(_check_rel(x, op, y) for y in domains[xj]):
                domains[xi].remove(x)
                removed.append(x)
        return bool(removed)

    while queue:
        rec.step()
        xi, xj, op = queue.popleft()
        if revise(xi, xj, op):
            revisions += 1
            rows.append([f"{xi} {op} {xj}", list(domains[xi]), len(queue)])
            rec.emit_table(
                "revise",
                f"Revise ({xi}, {xj}): domain({xi}) -> {domains[xi]}.",
                4,
                ["Arc", "UpdatedDomain", "QueueLen"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 1]],
                comparisons=1,
            )
            if not domains[xi]:
                return {
                    "consistent": False,
                    "domains": domains,
                    "revisions": revisions,
                    "reduced_count": sum(initial_sizes[v] - len(domains[v]) for v in variables),
                }
            for xk, op_k in adj[xi]:
                if xk != xj:
                    queue.append((xk, xi, _flip_op(op_k)))

    if not rows:
        rec.emit_table(
            "consistent",
            "AC-3 completed with no further domain reductions.",
            5,
            ["Variable", "Domain"],
            [[v, list(domains[v])] for v in variables],
        )
    return {
        "consistent": True,
        "domains": domains,
        "revisions": revisions,
        "reduced_count": sum(initial_sizes[v] - len(domains[v]) for v in variables),
    }


def csp_mrv_degree_lcv(rec: Recorder, config: dict) -> dict:
    variables, domains, adj = _parse_csp(config["params"])
    assignment: dict = {}
    backtracks = 0
    nodes = 0

    def select_var(cur_domains: dict[str, list]) -> str:
        unassigned = [v for v in variables if v not in assignment]
        return min(
            unassigned,
            key=lambda v: (
                len(cur_domains[v]),
                -sum(1 for nbr, _ in adj[v] if nbr not in assignment),
                variables.index(v),
            ),
        )

    def order_values(var: str, cur_domains: dict[str, list]) -> list:
        def ruled_out(val) -> int:
            cnt = 0
            for nbr, op in adj[var]:
                if nbr not in assignment:
                    cnt += sum(1 for nv in cur_domains[nbr] if not _check_rel(val, op, nv))
            return cnt

        return sorted(cur_domains[var], key=ruled_out)

    def solve(cur_domains: dict[str, list]) -> bool:
        nonlocal backtracks, nodes
        rec.step()
        if len(assignment) == len(variables):
            return True
        var = select_var(cur_domains)
        for val in order_values(var, cur_domains):
            nodes += 1
            if not _is_consistent_assign(var, val, assignment, adj):
                continue
            assignment[var] = val
            next_domains = {k: list(v) for k, v in cur_domains.items()}
            next_domains[var] = [val]
            wipeout = False
            for nbr, op in adj[var]:
                if nbr not in assignment:
                    filtered = [nv for nv in next_domains[nbr] if _check_rel(val, op, nv)]
                    next_domains[nbr] = filtered
                    if not filtered:
                        wipeout = True
                        break
            _emit_csp_struct(rec, variables, assignment, next_domains, var, "mrv_lcv", f"MRV+LCV assign {var}={val}.", 4)
            if not wipeout and solve(next_domains):
                return True
            del assignment[var]
            backtracks += 1
        return False

    solved = solve(domains)
    return {"solved": solved, "assignment": assignment if solved else {}, "nodes_tried": nodes, "backtracks": backtracks}


# ---------------------------------------------------------------------------
# 3.6 Knowledge Representation & Reasoning (6)
# ---------------------------------------------------------------------------

DEFAULT_HORN_RULES = [
    {"if": ["P"], "then": "Q"},
    {"if": ["L", "M"], "then": "P"},
    {"if": ["B", "L"], "then": "M"},
    {"if": ["A", "P"], "then": "L"},
    {"if": ["A", "B"], "then": "L"},
]


def _read_horn_kb(params: dict) -> tuple[list[dict], list[str], str]:
    raw_rules = params.get("rules", DEFAULT_HORN_RULES)
    rules = []
    for r in raw_rules:
        if isinstance(r, dict):
            prems = list(dict.fromkeys(str(p) for p in r.get("if", r.get("premises", []))))
            conc = str(r.get("then", r.get("conclusion", "")))
            if conc:
                rules.append({"if": prems, "then": conc})
    facts = [str(f) for f in params.get("facts", ["A", "B"])]
    query = str(params.get("query", "Q"))
    return rules, facts, query


def forward_chaining(rec: Recorder, config: dict) -> dict:
    rules, facts, query = _read_horn_kb(config["params"])
    count = [len(r["if"]) for r in rules]
    inferred: set[str] = set()
    agenda = deque(facts)
    fired: list[str] = []
    rows: list[list] = []

    for idx, r in enumerate(rules):
        if count[idx] == 0:
            conc = r["then"]
            fired.append(f"TRUE -> {conc}")
            agenda.append(conc)

    while agenda:
        rec.step()
        sym = agenda.popleft()
        if sym in inferred:
            continue
        inferred.add(sym)
        rows.append([sym, "fact/inferred", sorted(inferred)])
        rec.emit_table(
            "agenda",
            f"Process symbol {sym}; known={sorted(inferred)}.",
            3,
            ["Symbol", "Event", "KnownFacts"],
            rows,
            active_cells=[[len(rows) - 1, 0]],
            comparisons=1,
        )
        if sym == query:
            return {"entailed": True, "query": query, "inferred": sorted(inferred), "fired_rules": fired}
        for idx, r in enumerate(rules):
            if sym in r["if"]:
                count[idx] -= 1
                if count[idx] == 0:
                    conc = r["then"]
                    fired.append(f"{' & '.join(r['if'])} -> {conc}")
                    if conc == query:
                        inferred.add(conc)
                        rows.append([conc, fired[-1], sorted(inferred)])
                        rec.emit_table(
                            "proved",
                            f"Rule fired: {fired[-1]} -> proved {query}.",
                            5,
                            ["Symbol", "Event", "KnownFacts"],
                            rows,
                            active_cells=[[len(rows) - 1, 0], [len(rows) - 1, 1]],
                        )
                        return {"entailed": True, "query": query, "inferred": sorted(inferred), "fired_rules": fired}
                    agenda.append(conc)

    return {"entailed": query in inferred, "query": query, "inferred": sorted(inferred), "fired_rules": fired}


def backward_chaining(rec: Recorder, config: dict) -> dict:
    rules, facts, query = _read_horn_kb(config["params"])
    fact_set = set(facts)
    proved: set[str] = set(facts)
    rows: list[list] = []

    def prove(goal: str, stack: set[str]) -> bool:
        rec.step()
        if goal in proved:
            rows.append([goal, "known_fact", True])
            rec.emit_table("bc_hit", f"Goal {goal} already known.", 2, ["Goal", "Rule/Source", "Proved"], rows, active_cells=[[len(rows) - 1, 2]])
            return True
        if goal in stack:
            return False
        next_stack = stack | {goal}
        for r in rules:
            if r["then"] != goal:
                continue
            rule_str = f"{' & '.join(r['if'])} -> {goal}"
            rows.append([goal, rule_str, "checking"])
            rec.emit_table("bc_rule", f"Try proving {goal} via {rule_str}.", 4, ["Goal", "Rule/Source", "Proved"], rows, active_cells=[[len(rows) - 1, 1]], comparisons=1)
            if all(prove(p, next_stack) for p in r["if"]):
                proved.add(goal)
                rows.append([goal, rule_str, True])
                rec.emit_table("bc_proved", f"Proved subgoal {goal}.", 5, ["Goal", "Rule/Source", "Proved"], rows, active_cells=[[len(rows) - 1, 2]])
                return True
        rows.append([goal, "none", False])
        rec.emit_table("bc_fail", f"Cannot prove {goal}.", 6, ["Goal", "Rule/Source", "Proved"], rows, active_cells=[[len(rows) - 1, 2]])
        return False

    entailed = prove(query, set())
    return {
        "entailed": entailed,
        "query": query,
        "proved_facts": sorted(proved),
        "initial_facts": sorted(fact_set),
    }


def _norm_lit(lit: str) -> str:
    s = str(lit).strip()
    neg = False
    while True:
        s = s.lstrip()
        if s.startswith(("~", "!", "-")):
            neg = not neg
            s = s[1:]
        else:
            break
    return ("-" + s) if neg and s else s


def _neg_lit(lit: str) -> str:
    lit = _norm_lit(lit)
    return lit[1:] if lit.startswith("-") else "-" + lit


def _is_tautology(clause: frozenset[str]) -> bool:
    return any(_neg_lit(lit) in clause for lit in clause)


def propositional_resolution(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_clauses = params.get("clauses", [["-P", "Q"], ["-Q", "R"], ["P"]])
    query = params.get("query", "R")

    clauses: list[frozenset[str]] = []
    seen: set[frozenset[str]] = set()
    for cl in raw_clauses:
        fs = frozenset(_norm_lit(lit) for lit in cl)
        if not _is_tautology(fs) and fs not in seen:
            seen.add(fs)
            clauses.append(fs)
    if query is not None and str(query).strip():
        q_clause = frozenset({_neg_lit(str(query))})
        if q_clause not in seen:
            seen.add(q_clause)
            clauses.append(q_clause)

    rows: list[list] = []
    if frozenset() in seen:
        rec.emit_table("refuted", "Empty clause already in KB.", 2, ["ClauseA", "ClauseB", "Resolvent"], [["-", "-", "[]"]])
        return {"entailed": True, "empty_clause": True, "derived_count": 0}

    derived_count = 0
    idx = 0
    truncated = False
    while idx < len(clauses):
        rec.step()
        c1 = clauses[idx]
        for j in range(idx):
            c2 = clauses[j]
            for lit in c1:
                comp = _neg_lit(lit)
                if comp not in c2:
                    continue
                resolvent = (c1 - {lit}) | (c2 - {comp})
                if _is_tautology(resolvent):
                    continue
                if resolvent not in seen:
                    seen.add(resolvent)
                    clauses.append(resolvent)
                    derived_count += 1
                    res_str = "[]" if not resolvent else " | ".join(sorted(resolvent))
                    rows.append([" | ".join(sorted(c1)), " | ".join(sorted(c2)), res_str])
                    rec.emit_table(
                        "resolve",
                        f"Resolve complementary literals {lit}/{comp} to eliminate them -> {res_str}.",
                        4,
                        ["ClauseA", "ClauseB", "Resolvent"],
                        rows[-20:],
                        active_cells=[[min(len(rows), 20) - 1, 2]],
                        comparisons=1,
                    )
                    if not resolvent:
                        return {"entailed": True, "empty_clause": True, "derived_count": derived_count, "truncated": False}
                    if len(clauses) > 120:
                        truncated = True
                        break
            if truncated:
                break
        if truncated:
            break
        idx += 1

    if not rows:
        rec.emit_table("saturated", "No new resolvents produced.", 6, ["ClauseA", "ClauseB", "Resolvent"], [])
    return {"entailed": False, "empty_clause": False, "derived_count": derived_count, "truncated": truncated}


def _parse_term(expr, explicit_vars: set[str] | None = None):
    if isinstance(expr, tuple):
        return expr
    s = str(expr).strip()
    pos = 0

    def skip_ws():
        nonlocal pos
        while pos < len(s) and s[pos].isspace():
            pos += 1

    def parse_atom_or_fn():
        nonlocal pos
        skip_ws()
        m = re.match(r"[A-Za-z0-9_?]+", s[pos:])
        if not m:
            raise ValueError(f"Invalid term near {s[pos:]!r}")
        name = m.group(0)
        pos += len(name)
        skip_ws()
        if pos < len(s) and s[pos] == "(":
            pos += 1
            args = []
            skip_ws()
            if pos < len(s) and s[pos] != ")":
                while True:
                    args.append(parse_atom_or_fn())
                    skip_ws()
                    if pos < len(s) and s[pos] == ",":
                        pos += 1
                        continue
                    break
            if pos >= len(s) or s[pos] != ")":
                raise ValueError(f"Expected ')' in term {s!r}")
            pos += 1
            return ("fn", name, args)
        is_var = (
            (name in explicit_vars or name.startswith("?"))
            if explicit_vars is not None
            else (name.startswith("?") or (name[0].islower() and not name.isdigit()))
        )
        return ("var" if is_var else "const", name)

    parsed = parse_atom_or_fn()
    skip_ws()
    if pos != len(s):
        raise ValueError(f"Unexpected trailing characters in term {s!r}")
    return parsed


def _term_to_str(term, theta: dict | None = None) -> str:
    kind = term[0]
    if kind == "var":
        name = term[1]
        if theta and name in theta:
            return _term_to_str(theta[name], theta)
        return name
    if kind == "const":
        return term[1]
    return f"{term[1]}({', '.join(_term_to_str(a, theta) for a in term[2])})"


def robinson_unification(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    left_raw = params.get("left", "Knows(John, x)")
    right_raw = params.get("right", "Knows(y, Mother(y))")
    explicit_vars = {str(v) for v in params["variables"]} if isinstance(params.get("variables"), list) else None
    t1 = _parse_term(left_raw, explicit_vars)
    t2 = _parse_term(right_raw, explicit_vars)
    theta: dict = {}
    rows: list[list] = []

    def occur_check(var_name: str, term) -> bool:
        if term[0] == "var":
            if term[1] == var_name:
                return True
            if term[1] in theta:
                return occur_check(var_name, theta[term[1]])
            return False
        if term[0] == "fn":
            return any(occur_check(var_name, arg) for arg in term[2])
        return False

    def unify(x, y) -> tuple[bool, str]:
        rec.step()
        rows.append([_term_to_str(x), _term_to_str(y), {k: _term_to_str(v) for k, v in theta.items()}])
        rec.emit_table(
            "unify_step",
            f"Unify {_term_to_str(x)} with {_term_to_str(y)}.",
            2,
            ["Left", "Right", "Substitution"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 0], [min(len(rows), 20) - 1, 1]],
            comparisons=1,
        )
        if x == y:
            return True, "ok"
        if x[0] == "var":
            return unify_var(x[1], y)
        if y[0] == "var":
            return unify_var(y[1], x)
        if x[0] == "fn" and y[0] == "fn" and x[1] == y[1] and len(x[2]) == len(y[2]):
            for ax, ay in zip(x[2], y[2], strict=True):
                ok, reason = unify(ax, ay)
                if not ok:
                    return False, reason
            return True, "ok"
        return False, "symbol_or_arity_mismatch"

    def unify_var(var_name: str, val) -> tuple[bool, str]:
        if var_name in theta:
            return unify(theta[var_name], val)
        if val[0] == "var" and val[1] in theta:
            return unify(("var", var_name), theta[val[1]])
        if occur_check(var_name, val):
            return False, "occurs_check"
        theta[var_name] = val
        return True, "ok"

    ok, reason = unify(t1, t2)
    mgu = {k: _term_to_str(v, theta) for k, v in theta.items()} if ok else {}
    return {
        "unifiable": ok,
        "mgu": mgu,
        "unified_left": _term_to_str(t1, theta) if ok else None,
        "unified_right": _term_to_str(t2, theta) if ok else None,
        "reason": reason,
    }


def semantic_network_reasoning(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_edges = params.get(
        "edges",
        [
            ["Canary", "Bird"],
            ["Penguin", "Bird"],
            ["Bird", "Animal"],
            ["Tweety", "Canary"],
            ["Opus", "Penguin"],
        ],
    )
    props: dict[str, dict] = params.get(
        "props",
        {
            "Animal": {"breathes": True, "moves": True},
            "Bird": {"has_wings": True, "can_fly": True},
            "Canary": {"color": "Yellow"},
            "Penguin": {"can_fly": False},
        },
    )
    entity = str(params.get("entity", "Opus"))
    query_prop = str(params.get("property", "can_fly"))

    nodes_set: list[str] = []
    parents: dict[str, list[str]] = {}
    graph_edges: list[dict] = []
    for u, v in raw_edges:
        u_s, v_s = str(u), str(v)
        for s in (u_s, v_s):
            if s not in nodes_set:
                nodes_set.append(s)
            parents.setdefault(s, [])
        parents[u_s].append(v_s)
        graph_edges.append({"u": u_s, "v": v_s, "weight": 1, "label": "is_a"})

    for k in props:
        if k not in nodes_set:
            nodes_set.append(k)
            parents.setdefault(k, [])

    # BFS from entity up the is_a hierarchy so closest override wins
    q = deque([(entity, [entity])])
    seen = {entity}
    visited_order: list[str] = []
    inherited_props: dict[str, object] = {}
    prop_source: dict[str, str] = {}
    found_val = None
    found_source = None
    found_chain: list[str] = []

    while q:
        rec.step()
        cur, chain = q.popleft()
        visited_order.append(cur)
        for k, v in props.get(cur, {}).items():
            if k not in inherited_props:
                inherited_props[k] = v
                prop_source[k] = cur
        rec.emit_graph(
            "inherit",
            f"Inspect {cur} (chain: {' -> '.join(chain)}).",
            3,
            nodes_set,
            graph_edges,
            directed=True,
            weighted=False,
            active_nodes=[cur],
            active_edges=_path_edges(chain),
            visited_nodes=visited_order,
            work_steps=1,
        )
        if query_prop in props.get(cur, {}) and found_source is None:
            found_val = props[cur][query_prop]
            found_source = cur
            found_chain = chain
            break
        for p in parents.get(cur, []):
            if p not in seen:
                seen.add(p)
                q.append((p, [*chain, p]))

    return {
        "entity": entity,
        "property": query_prop,
        "found": found_source is not None,
        "value": found_val,
        "source": found_source,
        "inheritance_chain": found_chain,
        "properties": inherited_props,
    }


def rule_based_inference(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    wm: set[str] = {str(f) for f in params.get("facts", ["has_feathers", "lays_eggs", "cannot_fly", "swims"])}
    rules = params.get(
        "rules",
        [
            {"id": "R1", "if": ["has_feathers", "lays_eggs"], "then": "is_bird", "priority": 1},
            {"id": "R2", "if": ["is_bird", "cannot_fly", "swims"], "then": "is_penguin", "priority": 2},
            {"id": "R3", "if": ["is_penguin"], "then": "habitat_polar", "priority": 1},
        ],
    )
    for r in rules:
        if not isinstance(r, dict) or not str(r.get("then", "")).strip():
            raise ValueError("Each inference rule must provide a non-empty 'then' conclusion.")
    fired: list[str] = []
    rows: list[list] = []

    while True:
        rec.step()
        conflict_set = [
            r
            for r in rules
            if str(r.get("id")) not in fired
            and all(str(cond) in wm for cond in r.get("if", []))
            and str(r.get("then", "")) not in wm
        ]
        if not conflict_set:
            break
        chosen = max(conflict_set, key=lambda r: (int(r.get("priority", 0)), len(r.get("if", []))))
        rid = str(chosen.get("id", f"R{len(fired) + 1}"))
        conc = str(chosen["then"])
        wm.add(conc)
        fired.append(rid)
        rows.append([rid, chosen.get("if", []), conc, sorted(wm)])
        rec.emit_table(
            "fire_rule",
            f"Fire {rid}: assert {conc}.",
            4,
            ["Rule", "Conditions", "Asserted", "WorkingMemory"],
            rows,
            active_cells=[[len(rows) - 1, 0], [len(rows) - 1, 2]],
            comparisons=len(conflict_set),
        )

    if not rows:
        rec.emit_table("idle", "No rules matched initial working memory.", 5, ["WorkingMemory"], [[sorted(wm)]])
    return {"fired_rules": fired, "working_memory": sorted(wm)}


# ---------------------------------------------------------------------------
# 3.7 AI Lab Problems (4)
# ---------------------------------------------------------------------------


def wumpus_world(rec: Recorder, config: dict) -> dict:
    """Safe 4x4 Wumpus World propositional KB inference agent."""
    params = config["params"]
    size = 4
    pits = {(int(r), int(c)) for r, c in params.get("pits", [[3, 1], [3, 3]])}
    wumpus = tuple(int(v) for v in params.get("wumpus", [1, 3]))
    gold = tuple(int(v) for v in params.get("gold", [2, 3]))
    start = (1, 1)

    def adj_cells(cell: tuple[int, int]) -> list[tuple[int, int]]:
        r, c = cell
        out = []
        for dr, dc in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nr, nc = r + dr, c + dc
            if 1 <= nr <= size and 1 <= nc <= size:
                out.append((nr, nc))
        return out

    def percept(cell: tuple[int, int]) -> dict:
        nbrs = adj_cells(cell)
        return {
            "breeze": any(n in pits for n in nbrs),
            "stench": any(n == wumpus for n in nbrs),
            "glitter": cell == gold,
        }

    visited: set[tuple[int, int]] = set()
    no_pit: set[tuple[int, int]] = {start}
    no_wumpus: set[tuple[int, int]] = {start}
    pit_clauses: list[set[tuple[int, int]]] = []
    wumpus_clauses: list[set[tuple[int, int]]] = []
    inferred_pits: set[tuple[int, int]] = set()
    inferred_wumpus: set[tuple[int, int]] = set()

    def propagate_kb() -> None:
        changed = True
        while changed:
            changed = False
            for cl in pit_clauses:
                rem = {c for c in cl if c not in no_pit}
                if len(rem) == 1:
                    only = next(iter(rem))
                    if only not in inferred_pits:
                        inferred_pits.add(only)
                        changed = True
            for cl in wumpus_clauses:
                rem = {c for c in cl if c not in no_wumpus}
                if len(rem) == 1:
                    only = next(iter(rem))
                    if only not in inferred_wumpus:
                        inferred_wumpus.add(only)
                        changed = True
            if wumpus_clauses:
                common = set.intersection(*wumpus_clauses) - no_wumpus
                if len(common) == 1:
                    only = next(iter(common))
                    if only not in inferred_wumpus:
                        inferred_wumpus.add(only)
                        changed = True
            if len(inferred_wumpus) == 1:
                all_cells = {(r, c) for r in range(1, size + 1) for c in range(1, size + 1)}
                extra_safe = all_cells - inferred_wumpus - no_wumpus
                if extra_safe:
                    no_wumpus.update(extra_safe)
                    changed = True

    def safe_cells() -> set[tuple[int, int]]:
        return (no_pit & no_wumpus) - inferred_pits - inferred_wumpus

    def bfs_safe_path(src: tuple[int, int], targets: set[tuple[int, int]]) -> list[tuple[int, int]] | None:
        allowed = safe_cells() | {src}
        q = deque([[src]])
        seen = {src}
        while q:
            p = q.popleft()
            if p[-1] in targets:
                return p
            for n in adj_cells(p[-1]):
                if n in allowed and n not in seen:
                    seen.add(n)
                    q.append([*p, n])
        return None

    def render_board(cur: tuple[int, int]) -> list[list[str]]:
        grid = []
        for r in range(size, 0, -1):
            row = []
            for c in range(1, size + 1):
                cell = (r, c)
                if cell == cur:
                    row.append("A")
                elif cell in inferred_wumpus:
                    row.append("W")
                elif cell in inferred_pits:
                    row.append("P")
                elif cell == gold and cell in visited:
                    row.append("G")
                elif cell in visited:
                    row.append(".")
                elif cell in safe_cells():
                    row.append("S")
                else:
                    row.append("?")
            grid.append(row)
        return grid

    cur = start
    path_taken = [list(start)]
    found_gold = False

    while True:
        rec.step()
        visited.add(cur)
        perc = percept(cur)
        nbrs = adj_cells(cur)
        if not perc["breeze"]:
            no_pit.update(nbrs)
        else:
            pit_clauses.append(set(nbrs))
        if not perc["stench"]:
            no_wumpus.update(nbrs)
        else:
            wumpus_clauses.append(set(nbrs))
        propagate_kb()

        board = render_board(cur)
        rec.emit_structure(
            "percept",
            f"At {list(cur)}: breeze={perc['breeze']}, stench={perc['stench']}, glitter={perc['glitter']}.",
            3,
            "board",
            board,
            pointers={"agent": list(cur), "safe": len(safe_cells()), "gold": found_gold},
            active_indices=[size - cur[0]],
            comparisons=1,
        )

        if perc["glitter"]:
            found_gold = True
            home_path = bfs_safe_path(cur, {start}) or [cur]
            for step_cell in home_path[1:]:
                cur = step_cell
                path_taken.append(list(cur))
                rec.emit_structure(
                    "return_home",
                    f"Carry gold back to {list(cur)}.",
                    6,
                    "board",
                    render_board(cur),
                    pointers={"agent": list(cur), "gold": True},
                    active_indices=[size - cur[0]],
                )
            break

        unvisited_safe = safe_cells() - visited
        if not unvisited_safe:
            break
        move_path = bfs_safe_path(cur, unvisited_safe)
        if not move_path:
            break
        for step_cell in move_path[1:]:
            cur = step_cell
            path_taken.append(list(cur))

    survived = all(tuple(p) not in pits and tuple(p) != wumpus for p in path_taken)
    return {
        "found_gold": found_gold,
        "returned_home": found_gold and path_taken[-1] == [1, 1],
        "survived": survived,
        "path": path_taken,
        "inferred_pits": [list(c) for c in sorted(inferred_pits)],
        "inferred_wumpus": [list(c) for c in sorted(inferred_wumpus)],
        "safe_cells": [list(c) for c in sorted(safe_cells())],
    }


def eight_puzzle_a_star(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_board = params.get("board", [[1, 3, 6], [5, 0, 2], [4, 7, 8]])
    goal_tuple = (1, 2, 3, 4, 5, 6, 7, 8, 0)
    flat = tuple(int(v) for row in raw_board for v in row)
    if len(flat) != 9 or set(flat) != set(range(9)):
        raise ValueError("8-puzzle board must be a 3x3 permutation of 0..8.")

    def inversions(seq: tuple[int, ...]) -> int:
        nums = [x for x in seq if x != 0]
        return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > nums[j])

    def to_grid(state: tuple[int, ...]) -> list[list]:
        return [[state[r * 3 + c] if state[r * 3 + c] != 0 else "_" for c in range(3)] for r in range(3)]

    if inversions(flat) % 2 != 0:
        rec.emit_structure("unsolvable", "Odd inversion parity: 8-puzzle instance is unsolvable.", 2, "board", to_grid(flat), pointers={"solvable": False})
        return {"solvable": False, "solved": False, "moves": [], "num_moves": 0, "final_board": [list(flat[i : i + 3]) for i in (0, 3, 6)], "expanded": 0}

    goal_pos = {val: (idx // 3, idx % 3) for idx, val in enumerate(goal_tuple)}

    def _line_mvc_conflicts(goal_indices: list[int]) -> int:
        # Exact minimum vertex cover on <= 3 aligned tiles keeps Linear Conflict strictly admissible & consistent.
        m = len(goal_indices)
        if m < 2:
            return 0
        adj_c = [0] * m
        for i in range(m):
            for j in range(i + 1, m):
                if goal_indices[i] > goal_indices[j]:
                    adj_c[i] |= 1 << j
                    adj_c[j] |= 1 << i
        removed = 0
        while any(adj_c):
            worst = max(range(m), key=lambda k: adj_c[k].bit_count())
            adj_c[worst] = 0
            for k in range(m):
                adj_c[k] &= ~(1 << worst)
            removed += 1
        return removed

    def manhattan(state: tuple[int, ...]) -> int:
        dist = 0
        for idx, val in enumerate(state):
            if val != 0:
                gr, gc = goal_pos[val]
                dist += abs(idx // 3 - gr) + abs(idx % 3 - gc)
        conflicts = 0
        for r in range(3):
            row_goals = [goal_pos[state[r * 3 + c]][1] for c in range(3) if state[r * 3 + c] != 0 and goal_pos[state[r * 3 + c]][0] == r]
            conflicts += _line_mvc_conflicts(row_goals)
        for c in range(3):
            col_goals = [goal_pos[state[r * 3 + c]][0] for r in range(3) if state[r * 3 + c] != 0 and goal_pos[state[r * 3 + c]][1] == c]
            conflicts += _line_mvc_conflicts(col_goals)
        return dist + 2 * conflicts

    h0 = manhattan(flat)
    heap: list[tuple[int, int, int, tuple[int, ...]]] = [(h0, h0, 0, flat)]
    g_score: dict[tuple[int, ...], int] = {flat: 0}
    parent: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]] = {flat: (None, None)}
    closed: set[tuple[int, ...]] = set()
    seq = 1
    dir_map = ((-1, 0, "Up"), (1, 0, "Down"), (0, -1, "Left"), (0, 1, "Right"))

    while heap:
        f_cur, h_cur, _, cur = heapq.heappop(heap)
        if cur in closed:
            continue
        rec.step()
        closed.add(cur)
        cur_g = g_score[cur]
        if cur == goal_tuple:
            states_path: list[tuple[int, ...]] = []
            moves: list[str] = []
            node: tuple[int, ...] | None = cur
            while node is not None:
                states_path.append(node)
                p_node, mv = parent[node]
                if mv is not None:
                    moves.append(mv)
                node = p_node
            states_path.reverse()
            moves.reverse()
            for idx, st in enumerate(states_path):
                rec.emit_structure(
                    "solution_step" if idx < len(states_path) - 1 else "solved",
                    f"Move {idx}/{len(moves)}" + (f": {moves[idx - 1]}" if idx > 0 else " (initial)"),
                    6,
                    "board",
                    to_grid(st),
                    pointers={"g": idx, "h": manhattan(st), "moves": len(moves)},
                    active_indices=[st.index(0) // 3],
                )
            return {
                "solvable": True,
                "solved": True,
                "moves": moves,
                "num_moves": len(moves),
                "final_board": [list(cur[i : i + 3]) for i in (0, 3, 6)],
                "expanded": len(closed),
            }

        if len(closed) <= 15 or cur_g <= 2:
            rec.emit_structure(
                "expand",
                f"Expand state (g={cur_g}, h={h_cur}, f={f_cur}).",
                4,
                "board",
                to_grid(cur),
                pointers={"g": cur_g, "h": h_cur, "f": f_cur},
                active_indices=[cur.index(0) // 3],
                comparisons=1,
            )

        z = cur.index(0)
        zr, zc = z // 3, z % 3
        for dr, dc, mv_name in dir_map:
            nr, nc = zr + dr, zc + dc
            if 0 <= nr < 3 and 0 <= nc < 3:
                nz = nr * 3 + nc
                nxt_list = list(cur)
                nxt_list[z], nxt_list[nz] = nxt_list[nz], nxt_list[z]
                nxt = tuple(nxt_list)
                ng = cur_g + 1
                if ng < g_score.get(nxt, INF):
                    closed.discard(nxt)
                    g_score[nxt] = ng
                    parent[nxt] = (cur, mv_name)
                    nh = manhattan(nxt)
                    heapq.heappush(heap, (ng + nh, nh, seq, nxt))
                    seq += 1

    return {"solvable": True, "solved": False, "moves": [], "num_moves": 0, "final_board": [], "expanded": len(closed)}


DEFAULT_CHATBOT_RULES = [
    {"tag": "admissions", "keywords": ["admission", "apply", "seat", "eapcet", "rank", "join"], "reply": "Admissions follow JNTUA/EAPCET counseling; submit rank card and certificates."},
    {"tag": "courses", "keywords": ["cse", "ai", "ml", "branch", "course", "syllabus", "r23"], "reply": "Departments offer CSE, AI&ML, ECE, EEE, and Mechanical under R23 curriculum."},
    {"tag": "hostel", "keywords": ["hostel", "mess", "room", "fee", "accommodation"], "reply": "On-campus hostel provides twin rooms, Wi-Fi, and mess facilities."},
    {"tag": "timings", "keywords": ["lab", "timing", "schedule", "hours", "college", "library"], "reply": "College & labs operate 9:00 AM to 4:30 PM; central library stays open until 7:00 PM."},
    {"tag": "placements", "keywords": ["placement", "job", "package", "company", "internship"], "reply": "Training & Placement cell coordinates campus drives and technical internships."},
]


def rule_chatbot_trace(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    query = str(params.get("query", "What are the CSE lab timings and hostel fee?"))
    rules = params.get("rules", DEFAULT_CHATBOT_RULES)
    tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    rows: list[list] = []
    best_score = 0
    best_rule = None

    for rule in rules:
        rec.step()
        kws = [str(k).lower() for k in rule.get("keywords", [])]
        matched = [k for k in kws if k in tokens]
        score = len(matched)
        rows.append([rule.get("tag", "rule"), matched, score])
        if score > best_score:
            best_score = score
            best_rule = rule

    for idx, row in enumerate(rows):
        if row[2] == best_score and best_score > 0:
            active = [[idx, 0], [idx, 2]]
            break
    else:
        active = []

    reply = (
        best_rule["reply"]
        if best_rule is not None
        else "Sorry, I could not match your college query; please ask about admissions, courses, hostel, or timings."
    )
    rec.emit_table(
        "match_rules",
        f"Matched tag={best_rule['tag'] if best_rule else 'fallback'} (score={best_score}).",
        4,
        ["RuleTag", "MatchedKeywords", "Score"],
        rows,
        active_cells=active,
        comparisons=len(rules),
    )
    return {
        "query": query,
        "matched_tag": best_rule["tag"] if best_rule else "fallback",
        "score": best_score,
        "reply": reply,
    }


DEFAULT_IR_DOCS = [
    "A* search combines path cost and heuristic distance to find optimal graph paths.",
    "Naive Bayes classifiers apply Bayes theorem with conditional independence assumptions.",
    "TF IDF weights term frequency by inverse document frequency for document retrieval.",
    "Alpha beta pruning eliminates irrelevant branches while preserving exact minimax values.",
    "Cosine similarity ranks documents by vector angle against a query in retrieval systems.",
]


def info_retrieval_tfidf(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    docs = [str(d) for d in params.get("docs", DEFAULT_IR_DOCS)]
    query = str(params.get("query", "tfidf cosine similarity document ranking"))

    def tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    if not docs:
        rec.emit_table("empty", "No documents provided.", 1, ["DocID", "Score"], [])
        return {"query": query, "ranking": [], "top_doc_index": None}

    doc_tokens = [tokenize(d) for d in docs]
    q_tokens = tokenize(query)
    vocab = sorted({tok for dt in doc_tokens for tok in dt} | set(q_tokens))
    n_docs = len(docs)
    df = {tok: sum(1 for dt in doc_tokens if tok in dt) for tok in vocab}
    idf = {tok: math.log((n_docs + 1.0) / (df[tok] + 1.0)) + 1.0 for tok in vocab}

    def tfidf_vec(tokens: list[str]) -> dict[str, float]:
        if not tokens:
            return {}
        counts: dict[str, int] = {}
        for t in tokens:
            counts[t] = counts.get(t, 0) + 1
        length = len(tokens)
        return {t: (c / length) * idf.get(t, 1.0) for t, c in counts.items()}

    q_vec = tfidf_vec(q_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    ranking: list[dict] = []

    for idx, (doc_text, dt) in enumerate(zip(docs, doc_tokens, strict=True)):
        rec.step()
        d_vec = tfidf_vec(dt)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values()))
        dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
        sim = dot / (q_norm * d_norm) if q_norm > 0.0 and d_norm > 0.0 else 0.0
        ranking.append({"doc_id": idx, "score": round(sim, 6), "snippet": doc_text[:64]})

    ranking.sort(key=lambda item: (-item["score"], item["doc_id"]))
    rows = [[item["doc_id"], item["score"], item["snippet"]] for item in ranking]
    rec.emit_table(
        "rank",
        f"Ranked {n_docs} documents by TF-IDF cosine similarity.",
        5,
        ["DocID", "CosineSim", "Snippet"],
        rows,
        active_cells=[[0, 0], [0, 1]] if rows else [],
        comparisons=n_docs,
    )
    return {
        "query": query,
        "ranking": ranking,
        "top_doc_index": ranking[0]["doc_id"] if ranking else None,
        "top_score": ranking[0]["score"] if ranking else 0.0,
    }


# ---------------------------------------------------------------------------
# Catalog & Runners Registration
# ---------------------------------------------------------------------------

_DEFAULT_UNINFORMED_GRAPH = {
    "nodes": ["S", "A", "B", "C", "D", "G"],
    "edges": [
        ["S", "A", 1],
        ["S", "B", 4],
        ["A", "C", 2],
        ["A", "D", 5],
        ["B", "G", 6],
        ["C", "B", 1],
        ["C", "G", 8],
        ["D", "G", 2],
    ],
    "directed": True,
    "start": "S",
    "goal": "G",
    "positions": {"S": [0, 5], "A": [3, 8], "B": [3, 2], "C": [6, 7], "D": [6, 9], "G": [10, 5]},
}

_DEFAULT_INFORMED_GRAPH = {
    "nodes": ["S", "A", "B", "C", "D", "G"],
    "edges": [
        ["S", "A", 2],
        ["S", "B", 5],
        ["A", "C", 2],
        ["A", "D", 6],
        ["B", "G", 7],
        ["C", "D", 1],
        ["D", "G", 2],
    ],
    "directed": True,
    "start": "S",
    "goal": "G",
    "positions": {"S": [0, 5], "A": [3, 8], "B": [3, 2], "C": [6, 8], "D": [8, 6], "G": [10, 5]},
}

_DEFAULT_INFORMED_PARAMS = {"heuristics": {"S": 6, "A": 5, "B": 3, "C": 3, "D": 2, "G": 0}}


def _ai(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    view: str,
    input_mode: str,
    defaults: dict | None = None,
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="ai",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=pseudocode,
        family="ai_suite",
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        tags=tags,
    )


AI_SUITE_CATALOG: dict[str, Algorithm] = {
    # 3.1 Uninformed Graph Search (4)
    "uniform_cost_search": _ai(
        "Uniform-cost search (UCS)",
        "O(b^1)",
        "O(b^(1 + floor(C*/ε)))",
        "O(b^(1 + floor(C*/ε)))",
        "O(b^(1 + floor(C*/ε)))",
        "Expands the frontier node with lowest cumulative path cost g(n), guaranteeing minimum-cost paths on non-negative edge weights.",
        (
            "push (0, start) into min-heap",
            "while heap is non-empty:",
            "    pop node with minimum g(n)",
            "    if node == goal: return optimal path",
            "    for each neighbor (nxt, w):",
            "        if g(node) + w < best_g[nxt]: update and push",
            "return unreachable if heap empties",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_UNINFORMED_GRAPH},
        tags=("uninformed", "optimal", "graph-search"),
    ),
    "depth_limited_search": _ai(
        "Depth-limited search (DLS)",
        "O(1)",
        "O(b^l)",
        "O(b^l)",
        "O(b·l)",
        "Performs depth-first traversal bounded by cutoff depth l to prevent infinite descent in deep or cyclic graphs.",
        (
            "call dls(start, depth=0, limit=l)",
            "visit node at current depth",
            "if node == goal: return found",
            "if depth >= limit: signal cutoff",
            "recurse on unvisited path neighbors",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_UNINFORMED_GRAPH, "params": {"limit": 3}},
        tags=("uninformed", "depth-limited", "graph-search"),
    ),
    "iterative_deepening_dfs": _ai(
        "Iterative deepening DFS (IDDFS)",
        "O(b)",
        "O(b^d)",
        "O(b^d)",
        "O(b·d)",
        "Runs depth-limited search for increasing depth bounds 0, 1, ..., max_depth, combining BFS depth optimality with linear DFS space.",
        (
            "for limit from 0 to max_depth:",
            "    run depth_limited_search(limit)",
            "    if goal found:",
            "        return depth-optimal path",
            "    if no cutoff occurred: stop",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_UNINFORMED_GRAPH, "params": {"max_depth": 6}},
        tags=("uninformed", "optimal-hops", "iddfs"),
    ),
    "bidirectional_bfs": _ai(
        "Bidirectional BFS",
        "O(1)",
        "O(b^(d/2))",
        "O(b^(d/2))",
        "O(b^(d/2))",
        "Searches simultaneously forward from start and backward from goal until frontiers meet, cutting exponential branching in half.",
        (
            "init forward queue at start, backward queue at goal",
            "if start == goal: return [start]",
            "expand smaller frontier (forward)",
            "or expand smaller reverse frontier (backward)",
            "if frontiers intersect at node: stitch path",
            "return unreachable if either queue empties",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_UNINFORMED_GRAPH},
        tags=("uninformed", "bidirectional", "bfs"),
    ),
    # 3.2 Informed Graph Search (5)
    "best_first_search": _ai(
        "Best-first search · greedy graph",
        "O(d)",
        "O(b^m)",
        "O(b^m)",
        "O(b^m)",
        "Orders frontier vertices strictly by heuristic estimate h(n) toward goal, trading optimality for speed.",
        (
            "push (h(start), start) into min-heap",
            "while heap is non-empty:",
            "    pop node with minimum h(n)",
            "    if node == goal: return path",
            "    for each unseen neighbor:",
            "        mark seen and push h(neighbor)",
            "return unreachable if heap empties",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_INFORMED_GRAPH, "params": _DEFAULT_INFORMED_PARAMS},
        tags=("informed", "greedy", "heuristic"),
    ),
    "rbfs_search": _ai(
        "Recursive best-first search (RBFS)",
        "O(d)",
        "O(b^d)",
        "O(b^d)",
        "O(b·d)",
        "Simulates A* in linear space by tracking an f-limit from the best alternative branch and backing up f-values on unwind.",
        (
            "start rbfs(start, f=h(start), f_limit=inf)",
            "expand node and update child f = max(g + h, f_parent)",
            "sort children by backed-up f-value",
            "if best_f > f_limit: unwind returning best_f",
            "recurse on best child with min(f_limit, alt_f)",
            "return optimal path on reaching goal",
            "return unreachable if no path exists",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_INFORMED_GRAPH, "params": _DEFAULT_INFORMED_PARAMS},
        tags=("informed", "linear-space", "optimal"),
    ),
    "memory_bounded_a_star": _ai(
        "Simplified memory-bounded A* (SMA*)",
        "O(d)",
        "O(E log V)",
        "O(b^d)",
        "O(M)",
        "Expands lowest-f nodes up to memory_limit M; when full, drops the highest-f leaf and backs up its f-value to the parent.",
        (
            "insert root into bounded memory pool (limit M)",
            "while memory pool is non-empty:",
            "    pick lowest-f expandable node",
            "    if node == goal: return path",
            "    generate next child; if memory > M:",
            "        evict worst leaf and back up f to parent",
            "return failure if all routes exceed bound",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_INFORMED_GRAPH, "params": {**_DEFAULT_INFORMED_PARAMS, "memory_limit": 4}},
        tags=("informed", "memory-bounded", "sma-star"),
    ),
    "beam_search": _ai(
        "Beam search · graph",
        "O(k·d)",
        "O(k·b·d)",
        "O(k·b·d)",
        "O(k)",
        "Maintains at most beam_width k top-scoring candidate paths per layer, pruning lower-ranked branches.",
        (
            "initialize beam with [start]",
            "while beam is non-empty:",
            "    expand all states in current beam",
            "    if any state == goal: return path",
            "    retain top beam_width candidates by score",
            "return unreachable if beam empties",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_INFORMED_GRAPH, "params": {**_DEFAULT_INFORMED_PARAMS, "beam_width": 2}},
        tags=("informed", "beam", "pruned"),
    ),
    "ida_star": _ai(
        "Iterative deepening A* (IDA*)",
        "O(d)",
        "O(b^d)",
        "O(b^d)",
        "O(d)",
        "Performs depth-first contour searches bounded by f(n) = g(n) + h(n) <= threshold, guaranteeing optimal paths in linear space.",
        (
            "threshold = h(start)",
            "loop depth-first search with f <= threshold:",
            "    if f(node) > threshold: return min exceeding f",
            "    visit node within current f-contour",
            "    if node == goal: return optimal path",
            "    update threshold = next smallest f; stop if inf",
        ),
        view="graph",
        input_mode="graph",
        defaults={"graph": _DEFAULT_INFORMED_GRAPH, "params": _DEFAULT_INFORMED_PARAMS},
        tags=("informed", "optimal", "ida-star"),
    ),
    # 3.3 Heuristic Search (7)
    "simple_hill_climbing": _ai(
        "Simple hill climbing",
        "O(1)",
        "O(n)",
        "O(n)",
        "O(1)",
        "Moves strictly uphill on an objective landscape until no neighbor improves the score, illustrating local optimum trapping.",
        (
            "current = start index",
            "evaluate current landscape height",
            "scan neighbors for strictly higher score",
            "if improving neighbor exists: move there",
            "else stop at local optimum",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "start": 0}},
        tags=("local-search", "hill-climbing"),
    ),
    "stochastic_hill_climbing": _ai(
        "Stochastic hill climbing",
        "O(1)",
        "O(n)",
        "O(n)",
        "O(1)",
        "Samples probabilistically among uphill neighbors weighted by fitness improvement using a deterministic seeded PRNG.",
        (
            "current = start index",
            "collect uphill neighbors (val > current)",
            "sample one uphill neighbor proportional to delta",
            "stop when no uphill move remains",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "start": 0, "seed": 42}},
        tags=("local-search", "stochastic", "seeded"),
    ),
    "random_restart_hill_climbing": _ai(
        "Random-restart hill climbing",
        "O(n)",
        "O(r·n)",
        "O(r·n)",
        "O(1)",
        "Executes steepest-ascent hill climbing from multiple seeded random starting positions to escape local peaks.",
        (
            "global_best = -inf",
            "for restart in 1..restarts:",
            "    pick random start; climb until peak",
            "    update global_best if peak improves it",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "restarts": 10, "seed": 7}},
        tags=("local-search", "random-restart"),
    ),
    "simulated_annealing": _ai(
        "Simulated annealing",
        "O(k)",
        "O(k)",
        "O(k)",
        "O(1)",
        "Accepts uphill moves always and downhill moves with probability exp(delta / T) while cooling temperature T geometrically.",
        (
            "initialize current state and temperature T",
            "for iter = 1..max_iters:",
            "    sample random neighbor; compute delta",
            "    accept if delta >= 0 or rand < exp(delta / T)",
            "    cool T = T * cooling; track global best",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "start": 0, "initial_temp": 12.0, "cooling": 0.9, "seed": 42}},
        tags=("metaheuristic", "annealing", "seeded"),
    ),
    "genetic_algorithm": _ai(
        "Genetic algorithm (GA)",
        "O(g·p)",
        "O(g·p·L)",
        "O(g·p·L)",
        "O(p·L)",
        "Evolves a binary population using tournament selection, single-point crossover, bit-flip mutation, and elitism.",
        (
            "initialize seeded random population of size P",
            "evaluate fitness against target pattern",
            "record generation best, avg, and elite copy",
            "apply tournament selection, crossover, mutation",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"target_bits": "11010110", "pop_size": 12, "generations": 25, "mutation_rate": 0.08, "seed": 42}},
        tags=("evolutionary", "genetic", "seeded"),
    ),
    "local_beam_search": _ai(
        "Local beam search",
        "O(k)",
        "O(k·d)",
        "O(k·n)",
        "O(k)",
        "Maintains k parallel states on the landscape, pooling all neighbors each step and keeping the top k states.",
        (
            "initialize beam with k starting states",
            "emit current beam and global best",
            "generate all neighbors of beam states",
            "keep top k distinct states until convergence",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "beam_width": 3, "starts": [0, 5, 11], "seed": 42}},
        tags=("local-search", "beam"),
    ),
    "tabu_search": _ai(
        "Tabu search",
        "O(k)",
        "O(k·b)",
        "O(k·b)",
        "O(tenure)",
        "Uses short-term FIFO tabu memory to forbid revisiting recent states while allowing aspiration overrides for new global bests.",
        (
            "initialize current state and empty tabu queue",
            "for iter = 1..max_iters:",
            "    select best neighbor not in tabu (or aspiration)",
            "    push new state into FIFO tabu list and update best",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"landscape": DEFAULT_LANDSCAPE, "start": 0, "tabu_tenure": 4, "max_iters": 25}},
        tags=("metaheuristic", "tabu"),
    ),
    # 3.4 Game-Playing (5)
    "minimax": _ai(
        "Minimax game search",
        "O(b^m)",
        "O(b^m)",
        "O(b^m)",
        "O(b·m)",
        "Computes exact zero-sum adversarial game value by alternating MAX and MIN backups from leaf utilities to the root.",
        (
            "if node is leaf: return utility",
            "evaluate leaf utility directly",
            "for MAX: choose max over children; for MIN: choose min",
            "back up optimal minimax value to parent",
        ),
        view="graph",
        input_mode="params",
        defaults={"params": {"leaves": [3, 5, 6, 9, 1, 2, 0, -1], "branching": 2}},
        tags=("adversarial", "game-tree", "minimax"),
    ),
    "alpha_beta_pruning": _ai(
        "Alpha-beta pruning",
        "O(b^(m/2))",
        "O(b^(3m/4))",
        "O(b^m)",
        "O(b·m)",
        "Maintains [alpha, beta] cutoff bounds to prune subtrees that cannot alter the root minimax outcome.",
        (
            "call alphabeta(root, -inf, +inf)",
            "if node is leaf: return utility",
            "update alpha at MAX or beta at MIN",
            "for each child: recurse and update bounds",
            "if alpha >= beta: prune remaining siblings",
            "back up exact value",
        ),
        view="graph",
        input_mode="params",
        defaults={"params": {"leaves": [3, 5, 6, 9, 1, 2, 0, -1], "branching": 2}},
        tags=("adversarial", "pruning", "alpha-beta"),
    ),
    "negamax": _ai(
        "Negamax search",
        "O(b^m)",
        "O(b^m)",
        "O(b^m)",
        "O(b·m)",
        "Simplifies two-player minimax into a single recurrence val = max(-negamax(child, -color)) using signed player color.",
        (
            "call negamax(root, color=+1)",
            "if node is leaf: return color * utility",
            "best = max(-negamax(child, -color))",
            "back up negated optimal score",
        ),
        view="graph",
        input_mode="params",
        defaults={"params": {"leaves": [3, 5, 6, 9, 1, 2, 0, -1], "branching": 2}},
        tags=("adversarial", "negamax"),
    ),
    "mcts_search": _ai(
        "Monte Carlo tree search (MCTS · UCB1)",
        "O(N)",
        "O(N·d)",
        "O(N·d)",
        "O(N)",
        "Balances UCB1 exploration and exploitation with seeded Monte Carlo rollouts on Tic-Tac-Toe states.",
        (
            "select tree path maximizing UCB1 = Q/N + C*sqrt(ln Np / N)",
            "expand an untried legal move",
            "simulate seeded random playout to terminal state",
            "backpropagate win/draw reward up the tree",
            "return highest-visit root move",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"board": ["X", "X", "", "O", "O", "", "", "", ""], "iterations": 80, "exploration_c": 1.414, "seed": 42}},
        tags=("mcts", "ucb1", "seeded"),
    ),
    "expectiminimax": _ai(
        "Expectiminimax search",
        "O(b^m)",
        "O((b·n)^m)",
        "O((b·n)^m)",
        "O(b·m)",
        "Extends minimax with stochastic CHANCE nodes computing probability-weighted expected values over random events.",
        (
            "if node is leaf: return utility",
            "evaluate leaf node",
            "if CHANCE node: sum p_i * expectiminimax(child_i)",
            "back up weighted expectation",
            "if MAX/MIN node: take max/min over children",
        ),
        view="graph",
        input_mode="params",
        defaults={"params": {"branches": [{"probs": [0.5, 0.5], "values": [3, 7]}, {"probs": [0.5, 0.5], "values": [2, 9]}]}},
        tags=("stochastic-game", "expectiminimax"),
    ),
    # 3.5 CSP (4)
    "csp_backtracking": _ai(
        "CSP backtracking search",
        "O(n)",
        "O(d^n)",
        "O(d^n)",
        "O(n)",
        "Assigns CSP variables sequentially using depth-first backtracking whenever binary constraints are violated.",
        (
            "if all variables assigned: return solution",
            "select next unassigned variable",
            "for each value consistent with current assignment:",
            "    assign value and recurse",
            "    on failure: unassign and backtrack",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"variables": AUSTRALIA_VARS, "constraints": AUSTRALIA_CONSTRAINTS}},
        tags=("csp", "backtracking"),
    ),
    "csp_forward_checking": _ai(
        "CSP with forward checking",
        "O(n)",
        "O(d^n)",
        "O(d^n)",
        "O(n·d)",
        "Prunes inconsistent values from unassigned neighbors immediately after each assignment and backtracks early on domain wipeout.",
        (
            "if all variables assigned: return solution",
            "pick next variable and value",
            "prune violating values from neighbor domains",
            "if no neighbor domain empties: recurse",
            "else restore domains and try next value",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"variables": AUSTRALIA_VARS, "constraints": AUSTRALIA_CONSTRAINTS}},
        tags=("csp", "forward-checking"),
    ),
    "ac3_arc_consistency": _ai(
        "AC-3 arc consistency",
        "O(e·d²)",
        "O(e·d³)",
        "O(e·d³)",
        "O(e)",
        "Enforces arc consistency across directed constraint arcs (Xi, Xj), propagating domain reductions until quiescence or wipeout.",
        (
            "enqueue all directed constraint arcs (Xi, Xj)",
            "while queue non-empty: pop (Xi, Xj)",
            "remove values in D[Xi] lacking valid support in D[Xj]",
            "if D[Xi] changed: re-enqueue incoming arcs (Xk, Xi)",
            "report consistent domains or wipeout",
        ),
        view="table",
        input_mode="params",
        defaults={
            "params": {
                "variables": ["WA", "NT", "SA", "Q", "NSW", "V"],
                "domains": {
                    "WA": ["R"],
                    "NT": ["R", "G"],
                    "SA": ["R", "G", "B"],
                    "Q": ["R", "G"],
                    "NSW": ["G", "B"],
                    "V": ["R", "G", "B"],
                },
            }
        },
        tags=("csp", "ac-3", "arc-consistency"),
    ),
    "csp_mrv_degree_lcv": _ai(
        "CSP with MRV, Degree & LCV",
        "O(n)",
        "O(d^n)",
        "O(d^n)",
        "O(n·d)",
        "Combines Minimum Remaining Values, Degree tie-breaking, Least Constraining Value ordering, and forward checking.",
        (
            "if all variables assigned: return solution",
            "select variable with smallest domain (MRV), breaking ties by Degree",
            "order candidate values by fewest ruled-out neighbor values (LCV)",
            "assign and forward-check; backtrack on wipeout",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"variables": AUSTRALIA_VARS, "constraints": AUSTRALIA_CONSTRAINTS}},
        tags=("csp", "mrv", "lcv"),
    ),
    # 3.6 Knowledge Representation & Reasoning (6)
    "forward_chaining": _ai(
        "Propositional forward chaining",
        "O(n)",
        "O(|KB|)",
        "O(|KB|)",
        "O(|KB|)",
        "Data-driven Horn-clause inference advancing from initial facts until the query symbol is derived or the agenda empties.",
        (
            "initialize agenda with known facts",
            "while agenda non-empty: pop symbol p",
            "mark p inferred; if p == query: return True",
            "decrement premise counters of rules using p",
            "enqueue rule conclusion when all premises satisfied",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"rules": DEFAULT_HORN_RULES, "facts": ["A", "B"], "query": "Q"}},
        tags=("logic", "horn-clauses", "forward-chaining"),
    ),
    "backward_chaining": _ai(
        "Propositional backward chaining",
        "O(1)",
        "O(|KB|)",
        "O(|KB|)",
        "O(d)",
        "Goal-driven Horn-clause inference working backward from query to known facts with active-goal cycle detection.",
        (
            "call prove(query)",
            "if goal in facts: return True",
            "if goal in active stack: return False",
            "for each rule concluding goal:",
            "    if all premises prove recursively: return True",
            "return False if all rules fail",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"rules": DEFAULT_HORN_RULES, "facts": ["A", "B"], "query": "Q"}},
        tags=("logic", "horn-clauses", "backward-chaining"),
    ),
    "propositional_resolution": _ai(
        "Propositional resolution refutation",
        "O(1)",
        "O(2^n)",
        "O(2^n)",
        "O(2^n)",
        "Negates the query into CNF clauses and resolves complementary literals until empty clause [] proves entailment or saturation.",
        (
            "add negated query to CNF clause set",
            "check immediate empty clause",
            "pair distinct clauses sharing complementary literals",
            "derive non-tautological resolvent clause",
            "if resolvent == []: return entailed=True",
            "return False on saturation",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"clauses": [["-P", "Q"], ["-Q", "R"], ["P"]], "query": "R"}},
        tags=("logic", "cnf", "resolution"),
    ),
    "robinson_unification": _ai(
        "Robinson's FOL unification",
        "O(n)",
        "O(n)",
        "O(2^n)",
        "O(2^n)",
        "Computes the Most General Unifier (MGU) of two first-order terms with occurs-check protection against circular substitutions.",
        (
            "parse left and right first-order terms",
            "unify(x, y, theta): check equality or variable bindings",
            "apply occurs-check before binding var -> term",
            "recurse on matching functor symbols and arity",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"left": "Knows(John, x)", "right": "Knows(y, Mother(y))"}},
        tags=("fol", "unification", "mgu"),
    ),
    "semantic_network_reasoning": _ai(
        "Semantic network inheritance",
        "O(1)",
        "O(V + E)",
        "O(V + E)",
        "O(V)",
        "Resolves entity properties over IS-A taxonomies using BFS so specialized subclass overrides supersede general ancestor defaults.",
        (
            "enqueue (entity, [entity]) for IS-A BFS",
            "while queue non-empty: pop node",
            "check node properties; closest match overrides ancestors",
            "enqueue unseen IS-A parents",
        ),
        view="graph",
        input_mode="params",
        defaults={
            "params": {
                "edges": [["Canary", "Bird"], ["Penguin", "Bird"], ["Bird", "Animal"], ["Tweety", "Canary"], ["Opus", "Penguin"]],
                "props": {"Animal": {"breathes": True, "moves": True}, "Bird": {"has_wings": True, "can_fly": True}, "Canary": {"color": "Yellow"}, "Penguin": {"can_fly": False}},
                "entity": "Opus",
                "property": "can_fly",
            }
        },
        tags=("knowledge-rep", "semantic-network", "inheritance"),
    ),
    "rule_based_inference": _ai(
        "Rule-based production system",
        "O(r)",
        "O(r·k)",
        "O(r·k)",
        "O(|WM|)",
        "Executes recognize-act production cycles with salience and specificity conflict resolution over working memory.",
        (
            "initialize working memory with facts",
            "match all rules whose premises hold in WM",
            "resolve conflicts by priority and specificity",
            "fire chosen rule and assert conclusion into WM",
            "stop at fixed point when no new rule matches",
        ),
        view="table",
        input_mode="params",
        defaults={
            "params": {
                "facts": ["has_feathers", "lays_eggs", "cannot_fly", "swims"],
                "rules": [
                    {"id": "R1", "if": ["has_feathers", "lays_eggs"], "then": "is_bird", "priority": 1},
                    {"id": "R2", "if": ["is_bird", "cannot_fly", "swims"], "then": "is_penguin", "priority": 2},
                    {"id": "R3", "if": ["is_penguin"], "then": "habitat_polar", "priority": 1},
                ],
            }
        },
        tags=("expert-system", "production-rules"),
    ),
    # 3.7 AI Lab Problems (4)
    "wumpus_world": _ai(
        "Wumpus World 4x4 KB agent",
        "O(16)",
        "O(V·|KB|)",
        "O(V·|KB|)",
        "O(16)",
        "Navigates a 4x4 Wumpus World safely via propositional inference from Breeze/Stench/Glitter percepts without entering hazards.",
        (
            "start at safe cell (1,1)",
            "observe Breeze, Stench, Glitter percepts",
            "propagate no-pit/no-wumpus and disjunction clauses",
            "navigate only across proven-safe squares",
            "if Glitter: grab gold",
            "return safely along proven-safe path to (1,1)",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"pits": [[3, 1], [3, 3]], "wumpus": [1, 3], "gold": [2, 3]}},
        tags=("ai-lab", "wumpus", "knowledge-agent"),
    ),
    "eight_puzzle_a_star": _ai(
        "8-Puzzle solver · A* Manhattan",
        "O(d)",
        "O(b^d)",
        "O(b^d)",
        "O(b^d)",
        "Checks inversion parity for solvability and solves the 3x3 sliding 8-puzzle optimally using A* with Manhattan distance.",
        (
            "check inversion parity for solvability",
            "if odd parity: report unsolvable",
            "run A* min-heap ordered by g + Manhattan",
            "expand lowest-f board state",
            "generate Up/Down/Left/Right blank slides",
            "emit optimal solution move sequence",
        ),
        view="structure",
        input_mode="params",
        defaults={"params": {"board": [[1, 3, 6], [5, 0, 2], [4, 7, 8]]}},
        tags=("ai-lab", "8-puzzle", "a-star"),
    ),
    "rule_chatbot_trace": _ai(
        "Rule-based college chatbot",
        "O(r)",
        "O(r·t)",
        "O(r·t)",
        "O(r)",
        "Tokenizes user questions and scores rule patterns for college admissions, courses, hostel, timings, and placements.",
        (
            "normalize and tokenize user query",
            "score each rule by keyword overlap",
            "select highest-scoring rule or fallback",
            "emit rule score trace and chatbot reply",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"query": "What are the CSE lab timings and hostel fee?"}},
        tags=("ai-lab", "nlp", "chatbot"),
    ),
    "info_retrieval_tfidf": _ai(
        "Information retrieval · TF-IDF cosine",
        "O(N·V)",
        "O(N·V)",
        "O(N·V)",
        "O(N·V)",
        "Computes smoothed TF-IDF weights for documents and query, ranking documents by cosine similarity.",
        (
            "tokenize documents and query",
            "compute document frequencies and smooth IDF",
            "construct normalized TF-IDF vectors",
            "compute cosine similarity against query vector",
            "rank documents in descending relevance order",
        ),
        view="table",
        input_mode="params",
        defaults={"params": {"query": "tfidf cosine similarity document ranking", "docs": DEFAULT_IR_DOCS}},
        tags=("ai-lab", "ir", "tfidf"),
    ),
}

AI_SUITE_RUNNERS: dict[str, Callable] = {
    "uniform_cost_search": uniform_cost_search,
    "depth_limited_search": depth_limited_search,
    "iterative_deepening_dfs": iterative_deepening_dfs,
    "bidirectional_bfs": bidirectional_bfs,
    "best_first_search": best_first_search,
    "rbfs_search": rbfs_search,
    "memory_bounded_a_star": memory_bounded_a_star,
    "beam_search": beam_search,
    "ida_star": ida_star,
    "simple_hill_climbing": simple_hill_climbing,
    "stochastic_hill_climbing": stochastic_hill_climbing,
    "random_restart_hill_climbing": random_restart_hill_climbing,
    "simulated_annealing": simulated_annealing,
    "genetic_algorithm": genetic_algorithm,
    "local_beam_search": local_beam_search,
    "tabu_search": tabu_search,
    "minimax": minimax,
    "alpha_beta_pruning": alpha_beta_pruning,
    "negamax": negamax,
    "mcts_search": mcts_search,
    "expectiminimax": expectiminimax,
    "csp_backtracking": csp_backtracking,
    "csp_forward_checking": csp_forward_checking,
    "ac3_arc_consistency": ac3_arc_consistency,
    "csp_mrv_degree_lcv": csp_mrv_degree_lcv,
    "forward_chaining": forward_chaining,
    "backward_chaining": backward_chaining,
    "propositional_resolution": propositional_resolution,
    "robinson_unification": robinson_unification,
    "semantic_network_reasoning": semantic_network_reasoning,
    "rule_based_inference": rule_based_inference,
    "wumpus_world": wumpus_world,
    "eight_puzzle_a_star": eight_puzzle_a_star,
    "rule_chatbot_trace": rule_chatbot_trace,
    "info_retrieval_tfidf": info_retrieval_tfidf,
}
