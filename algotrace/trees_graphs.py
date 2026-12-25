"""Tree, Heap, Graph, and TSP algorithms for AlgoTrace (pure stdlib, Pyodide-safe)."""

from __future__ import annotations

import heapq
import math
import random
from collections import Counter, defaultdict, deque
from collections.abc import Callable
from copy import deepcopy

from .core import Algorithm, Recorder

# ---------------------------------------------------------------------------
# Shared JSON, Parameter, and Initial-State Helpers
# ---------------------------------------------------------------------------


def _is_int(val: object) -> bool:
    return type(val) is int


def _is_num(val: object) -> bool:
    return type(val) is int or (type(val) is float and math.isfinite(val))


def _clamp_int(val: object, default: int, lo: int, hi: int) -> int:
    if type(val) is int:
        return max(lo, min(hi, val))
    return default


def _clean_num(val: float | int) -> float | int:
    if type(val) is int:
        return val
    f = float(val)
    if abs(f) <= 1e-12 or f == 0.0:
        return 0
    if f.is_integer():
        return int(f)
    r = round(f, 4)
    if r == 0.0:
        return 0
    return int(r) if r.is_integer() else r


def _json_dist(val: float | int | None) -> float | int | str:
    if val is None or (isinstance(val, float) and math.isinf(val)):
        return "inf"
    return _clean_num(val)


def _params(config: dict) -> dict:
    p = config.get("params")
    return p if isinstance(p, dict) else {}


def _num_list(raw: object, default: list[int], limit: int = 32) -> list[int]:
    if not isinstance(raw, list):
        return list(default)
    out: list[int] = []
    for item in raw[:limit]:
        if type(item) is int and abs(item) <= 1_000_000:
            out.append(item)
    return out


def _init_start_graph(
    rec: Recorder,
    nodes: list,
    edges: list[dict],
    *,
    directed: bool = False,
    weighted: bool = False,
    colors: dict | None = None,
    extra: dict | None = None,
) -> None:
    if rec.events and rec.events[0]["kind"] == "start":
        payload: dict = {
            "view": "graph",
            "nodes": deepcopy(nodes),
            "edges": deepcopy(edges),
            "directed": bool(directed),
            "weighted": bool(weighted),
            "active_nodes": [],
            "active_edges": [],
            "visited_nodes": [],
            "frontier_nodes": [],
        }
        if colors is not None:
            payload["colors"] = dict(colors)
        if extra:
            payload.update(deepcopy(extra))
        rec.events[0]["state"] = payload
        rec.state = deepcopy(payload)


def _init_start_table(
    rec: Recorder,
    headers: list[str],
    rows: list[list],
    *,
    row_labels: list[str] | None = None,
    extra: dict | None = None,
) -> None:
    if rec.events and rec.events[0]["kind"] == "start":
        payload: dict = {
            "view": "table",
            "headers": list(headers),
            "rows": deepcopy(rows),
            "active_cells": [],
        }
        if row_labels is not None:
            payload["row_labels"] = list(row_labels)
        if extra:
            payload.update(deepcopy(extra))
        rec.events[0]["state"] = payload
        rec.state = deepcopy(payload)


def _init_start_structure(
    rec: Recorder,
    struct_type: str,
    items: list,
    *,
    pointers: dict | None = None,
    extra: dict | None = None,
) -> None:
    if rec.events and rec.events[0]["kind"] == "start":
        payload: dict = {
            "view": "structure",
            "struct_type": struct_type,
            "items": deepcopy(items),
            "pointers": deepcopy(pointers) if pointers is not None else {},
            "active_indices": [],
        }
        if extra:
            payload.update(deepcopy(extra))
        rec.events[0]["state"] = payload
        rec.state = deepcopy(payload)


# ---------------------------------------------------------------------------
# Binary Tree / BST / Balanced Tree Data Structures & Graph Emitters
# ---------------------------------------------------------------------------


class _BTNode:
    """Internal binary / balanced tree node."""

    __slots__ = ("color", "height", "left", "nid", "parent", "right", "size", "val")

    def __init__(self, nid: str, val: object, left: _BTNode | None = None, right: _BTNode | None = None):
        self.nid = nid
        self.val = val
        self.left: _BTNode | None = left
        self.right: _BTNode | None = right
        self.parent: _BTNode | None = None
        self.height = 1
        self.color = "R"
        self.size = 1


def _parse_bt(raw: object, prefix: str = "n", limit: int = 63) -> _BTNode | None:
    """Parse level-order list (e.g. [1, 2, None, 3]) or nested dict into _BTNode tree."""
    if raw is None:
        return None
    if isinstance(raw, dict) and "val" in raw:
        counter = [0]

        def build_dict(obj: object) -> _BTNode | None:
            if not isinstance(obj, dict) or "val" not in obj or obj["val"] is None or counter[0] >= limit:
                return None
            nid = f"{prefix}{counter[0]}"
            counter[0] += 1
            node = _BTNode(nid, obj["val"])
            node.left = build_dict(obj.get("left"))
            node.right = build_dict(obj.get("right"))
            return node

        return build_dict(raw)

    if not isinstance(raw, list) or not raw or raw[0] is None:
        return None
    idx = 0
    root = _BTNode(f"{prefix}0", raw[0])
    count = 1
    q: deque[_BTNode] = deque([root])
    i = 1
    while q and i < len(raw) and count < limit:
        curr = q.popleft()
        if i < len(raw):
            val = raw[i]
            i += 1
            if val is not None:
                idx += 1
                count += 1
                curr.left = _BTNode(f"{prefix}{idx}", val)
                q.append(curr.left)
        if i < len(raw) and count < limit:
            val = raw[i]
            i += 1
            if val is not None:
                idx += 1
                count += 1
                curr.right = _BTNode(f"{prefix}{idx}", val)
                q.append(curr.right)
    return root


def _bt_to_graph(
    root: _BTNode | None,
    *,
    label_fn: Callable[[_BTNode], str] | None = None,
    color_fn: Callable[[_BTNode], str | int] | None = None,
    extra_roots: list[_BTNode | None] | None = None,
) -> tuple[list[dict], list[dict], dict[str, list[float]], dict[str, str | int] | None]:
    """Convert one or more binary trees into positioned graph nodes/edges."""
    trees = [root] + (extra_roots or [])
    nodes: list[dict] = []
    edges: list[dict] = []
    positions: dict[str, list[float]] = {}
    colors: dict[str, str | int] = {}
    x_cursor = 0.0

    for tree_root in trees:
        if tree_root is None:
            x_cursor += 2.0
            continue
        start_x = x_cursor

        def inorder_pos(node: _BTNode | None, depth: int) -> None:
            nonlocal x_cursor
            if node is None:
                return
            inorder_pos(node.left, depth + 1)
            lbl = label_fn(node) if label_fn else str(node.val)
            nodes.append({"id": node.nid, "label": lbl[:16]})
            positions[node.nid] = [x_cursor, float(depth)]
            if color_fn is not None:
                colors[node.nid] = color_fn(node)
            x_cursor += 1.0
            if node.left is not None:
                edges.append({"u": node.nid, "v": node.left.nid, "weight": 1})
            if node.right is not None:
                edges.append({"u": node.nid, "v": node.right.nid, "weight": 1})
            inorder_pos(node.right, depth + 1)

        inorder_pos(tree_root, 0)
        if x_cursor == start_x:
            x_cursor += 1.0
        x_cursor += 1.5

    return nodes, edges, positions, (colors if color_fn is not None else None)


def _emit_bt(
    rec: Recorder,
    kind: str,
    message: str,
    line: int,
    root: _BTNode | None,
    *,
    active_nodes=(),
    active_edges=(),
    visited_nodes=(),
    frontier_nodes=(),
    label_fn: Callable[[_BTNode], str] | None = None,
    color_fn: Callable[[_BTNode], str | int] | None = None,
    extra_roots: list[_BTNode | None] | None = None,
    extra: dict | None = None,
    work_steps: int = 0,
) -> None:
    nodes, edges, positions, colors = _bt_to_graph(
        root, label_fn=label_fn, color_fn=color_fn, extra_roots=extra_roots
    )
    merged_extra = {"positions": positions}
    if extra:
        merged_extra.update(extra)
    rec.emit_graph(
        kind,
        message,
        line,
        nodes,
        edges,
        directed=True,
        weighted=False,
        active_nodes=active_nodes,
        active_edges=active_edges,
        visited_nodes=visited_nodes,
        frontier_nodes=frontier_nodes,
        colors=colors,
        extra=merged_extra,
        work_steps=work_steps,
    )


def _init_bt_start(
    rec: Recorder,
    root: _BTNode | None,
    *,
    label_fn: Callable[[_BTNode], str] | None = None,
    color_fn: Callable[[_BTNode], str | int] | None = None,
    extra_roots: list[_BTNode | None] | None = None,
) -> None:
    nodes, edges, positions, colors = _bt_to_graph(
        root, label_fn=label_fn, color_fn=color_fn, extra_roots=extra_roots
    )
    _init_start_graph(
        rec,
        nodes,
        edges,
        directed=True,
        weighted=False,
        colors=colors,
        extra={"positions": positions},
    )


def _general_tree_layout(
    root_id: str | None,
    children_of: dict[str, list[str]],
    labels: dict[str, str],
    *,
    extra_edges: list[dict] | None = None,
    colors: dict[str, str | int] | None = None,
) -> tuple[list[dict], list[dict], dict[str, list[float]], dict[str, str | int] | None]:
    """Compute clean x/y coordinates for an N-ary rooted tree."""
    if root_id is None:
        return [], [], {}, colors
    nodes: list[dict] = []
    edges: list[dict] = []
    positions: dict[str, list[float]] = {}
    x_leaf = [0.0]
    seen: set[str] = set()

    def dfs(u: str, depth: int) -> float:
        seen.add(u)
        kids = [v for v in children_of.get(u, []) if v not in seen]
        if not kids:
            x = x_leaf[0]
            x_leaf[0] += 1.0
        else:
            xs = []
            for v in kids:
                edges.append({"u": u, "v": v, "weight": 1})
                xs.append(dfs(v, depth + 1))
            x = sum(xs) / len(xs)
        positions[u] = [x, float(depth)]
        nodes.append({"id": u, "label": labels.get(u, u)[:16]})
        return x

    dfs(root_id, 0)
    if extra_edges:
        edges.extend(extra_edges)
    return nodes, edges, positions, colors


def _inorder_vals(root: _BTNode | None) -> list:
    out: list = []

    def dfs(n: _BTNode | None) -> None:
        if n is None:
            return
        dfs(n.left)
        out.append(n.val)
        dfs(n.right)

    dfs(root)
    return out


def _preorder_vals(root: _BTNode | None) -> list:
    out: list = []

    def dfs(n: _BTNode | None) -> None:
        if n is None:
            return
        out.append(n.val)
        dfs(n.left)
        dfs(n.right)

    dfs(root)
    return out


def _postorder_vals(root: _BTNode | None) -> list:
    out: list = []

    def dfs(n: _BTNode | None) -> None:
        if n is None:
            return
        dfs(n.left)
        dfs(n.right)
        out.append(n.val)

    dfs(root)
    return out


# ---------------------------------------------------------------------------
# 1.1 Binary Tree Algorithms (15)
# ---------------------------------------------------------------------------


def bt_preorder(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, None, 7]))
    _init_bt_start(rec, root)
    order: list = []
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> None:
        if node is None:
            return
        rec.step()
        order.append(node.val)
        visited.append(node.nid)
        _emit_bt(
            rec,
            "visit",
            f"Visit node {node.val} (Root -> Left -> Right).",
            2,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"order": list(order)},
            work_steps=1,
        )
        if node.left is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Recurse to left child {node.left.val} of {node.val}.",
                3,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.left.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.left)
        if node.right is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Recurse to right child {node.right.val} of {node.val}.",
                4,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.right.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.right)

    dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Tree is empty; preorder is [].", 1, root, extra={"order": []})
    return order


def bt_inorder(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [4, 2, 6, 1, 3, 5, 7]))
    _init_bt_start(rec, root)
    order: list = []
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> None:
        if node is None:
            return
        rec.step()
        if node.left is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Descend left from {node.val} to {node.left.val}.",
                2,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.left.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.left)
        order.append(node.val)
        visited.append(node.nid)
        _emit_bt(
            rec,
            "visit",
            f"Visit node {node.val} in inorder.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"order": list(order)},
            work_steps=1,
        )
        if node.right is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Descend right from {node.val} to {node.right.val}.",
                4,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.right.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.right)

    dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Tree is empty; inorder is [].", 1, root, extra={"order": []})
    return order


def bt_postorder(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, 6, 7]))
    _init_bt_start(rec, root)
    order: list = []
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> None:
        if node is None:
            return
        rec.step()
        if node.left is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Visit left subtree of {node.val}.",
                2,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.left.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.left)
        if node.right is not None:
            _emit_bt(
                rec,
                "traverse",
                f"Visit right subtree of {node.val}.",
                3,
                root,
                active_nodes=[node.nid],
                active_edges=[[node.nid, node.right.nid]],
                visited_nodes=visited,
                extra={"order": list(order)},
            )
            dfs(node.right)
        order.append(node.val)
        visited.append(node.nid)
        _emit_bt(
            rec,
            "visit",
            f"Visit node {node.val} after both subtrees.",
            4,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"order": list(order)},
            work_steps=1,
        )

    dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Tree is empty; postorder is [].", 1, root, extra={"order": []})
    return order


def bt_level_order(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [3, 9, 20, 4, 5, 15, 7]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Tree is empty.", 1, root, extra={"levels": [], "order": []})
        return {"levels": [], "order": []}
    q: deque[_BTNode] = deque([root])
    levels: list[list] = []
    flat: list = []
    visited: list[str] = []
    while q:
        level_vals: list = []
        for _ in range(len(q)):
            rec.step()
            curr = q.popleft()
            level_vals.append(curr.val)
            flat.append(curr.val)
            visited.append(curr.nid)
            if curr.left is not None:
                q.append(curr.left)
            if curr.right is not None:
                q.append(curr.right)
            _emit_bt(
                rec,
                "visit",
                f"Dequeue {curr.val} at level {len(levels)}.",
                3,
                root,
                active_nodes=[curr.nid],
                visited_nodes=visited,
                frontier_nodes=[n.nid for n in q],
                extra={"levels": [*deepcopy(levels), list(level_vals)], "order": list(flat)},
                work_steps=1,
            )
        levels.append(level_vals)
    return {"levels": levels, "order": flat}


def bt_reverse_level(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, 6, 7]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Tree is empty.", 1, root, extra={"levels": [], "order": []})
        return {"levels": [], "order": []}
    q: deque[_BTNode] = deque([root])
    levels: list[list] = []
    visited: list[str] = []
    while q:
        level_vals: list = []
        for _ in range(len(q)):
            rec.step()
            curr = q.popleft()
            level_vals.append(curr.val)
            visited.append(curr.nid)
            if curr.left is not None:
                q.append(curr.left)
            if curr.right is not None:
                q.append(curr.right)
            _emit_bt(
                rec,
                "scan",
                f"Collect {curr.val} into level {len(levels)} before reversing.",
                2,
                root,
                active_nodes=[curr.nid],
                visited_nodes=visited,
                frontier_nodes=[n.nid for n in q],
                extra={"levels": [*deepcopy(levels), list(level_vals)]},
                work_steps=1,
            )
        levels.append(level_vals)
    levels.reverse()
    flat = [v for lvl in levels for v in lvl]
    _emit_bt(
        rec,
        "reverse",
        f"Reverse collected levels bottom-up: {levels}.",
        4,
        root,
        visited_nodes=visited,
        extra={"levels": levels, "order": flat},
    )
    return {"levels": levels, "order": flat}


def bt_height(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, None, None, 5, 6]))
    _init_bt_start(rec, root)
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> int:
        if node is None:
            return 0
        rec.step()
        lh = dfs(node.left)
        rh = dfs(node.right)
        h = 1 + max(lh, rh)
        visited.append(node.nid)
        _emit_bt(
            rec,
            "height",
            f"Node {node.val}: left={lh}, right={rh} -> height={h}.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"node_height": h, "left_height": lh, "right_height": rh},
            work_steps=1,
        )
        return h

    h_nodes = dfs(root)
    h_edges = h_nodes - 1 if h_nodes > 0 else -1
    if root is None:
        _emit_bt(rec, "empty", "Empty tree has height 0 (edge height -1).", 1, root, extra={"height": 0, "edge_height": -1})
    return {"height": h_nodes, "edge_height": h_edges}


def bt_diameter(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, None, None, 6, None, None, 7]))
    _init_bt_start(rec, root)
    best_diam = 0
    best_path: list = []
    best_nids: list[str] = []
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> tuple[int, list[_BTNode]]:
        nonlocal best_diam, best_path, best_nids
        if node is None:
            return 0, []
        rec.step()
        lh, l_chain = dfs(node.left)
        rh, r_chain = dfs(node.right)
        if lh + rh > best_diam or (lh + rh == best_diam and not best_path):
            best_diam = lh + rh
            full = [*list(reversed(l_chain)), node, *r_chain]
            best_path = [n.val for n in full]
            best_nids = [n.nid for n in full]
        visited.append(node.nid)
        _emit_bt(
            rec,
            "diameter",
            f"At {node.val}: candidate diameter {lh + rh}, best={best_diam}.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"best_diameter": best_diam, "best_path": list(best_path)},
            work_steps=1,
        )
        if lh >= rh:
            return 1 + lh, [node, *l_chain]
        return 1 + rh, [node, *r_chain]

    dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree has diameter 0.", 1, root, extra={"diameter": 0, "path": []})
        return {"diameter": 0, "path": []}
    _emit_bt(
        rec,
        "result",
        f"Longest path has {best_diam} edge(s): {best_path}.",
        4,
        root,
        active_nodes=best_nids,
        visited_nodes=visited,
        extra={"diameter": best_diam, "path": best_path},
    )
    return {"diameter": best_diam, "path": best_path}


def bt_count_nodes(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [10, 20, 30, 40, 50, 60]))
    _init_bt_start(rec, root)
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> int:
        if node is None:
            return 0
        rec.step()
        lc = dfs(node.left)
        rc = dfs(node.right)
        total = 1 + lc + rc
        visited.append(node.nid)
        _emit_bt(
            rec,
            "count",
            f"Subtree at {node.val}: 1 + {lc} + {rc} = {total} nodes.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"subtree_count": total},
            work_steps=1,
        )
        return total

    total = dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree has 0 nodes.", 1, root, extra={"count": 0})
    return total


def bt_count_leaves(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, None, 6, None, None, 7, 8]))
    _init_bt_start(rec, root)
    leaves: list = []
    leaf_nids: list[str] = []
    visited: list[str] = []

    def dfs(node: _BTNode | None) -> int:
        if node is None:
            return 0
        rec.step()
        is_leaf = node.left is None and node.right is None
        visited.append(node.nid)
        if is_leaf:
            leaves.append(node.val)
            leaf_nids.append(node.nid)
            _emit_bt(
                rec,
                "leaf",
                f"Leaf node {node.val} found (count={len(leaves)}).",
                2,
                root,
                active_nodes=[node.nid],
                visited_nodes=leaf_nids,
                extra={"leaves": list(leaves)},
                work_steps=1,
            )
            return 1
        _emit_bt(
            rec,
            "internal",
            f"Internal node {node.val}: recurse to children.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=leaf_nids,
            extra={"leaves": list(leaves)},
        )
        return dfs(node.left) + dfs(node.right)

    count = dfs(root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree has 0 leaves.", 1, root, extra={"leaves": []})
    return count


def bt_identical(rec: Recorder, config: dict):
    p = _params(config)
    root_a = _parse_bt(p.get("tree_a", p.get("tree", [1, 2, 3, 4, 5])), prefix="A")
    root_b = _parse_bt(p.get("tree_b", [1, 2, 3, 4, 5]), prefix="B")
    _init_bt_start(rec, root_a, extra_roots=[root_b])
    matched: list[str] = []

    def check(a: _BTNode | None, b: _BTNode | None) -> bool:
        rec.step()
        if a is None and b is None:
            return True
        if a is None or b is None:
            present = a.nid if a is not None else b.nid  # type: ignore[union-attr]
            _emit_bt(
                rec,
                "mismatch",
                "Structural mismatch: one tree has a node where the other is null.",
                2,
                root_a,
                extra_roots=[root_b],
                active_nodes=[present],
                visited_nodes=matched,
                extra={"identical": False},
                work_steps=1,
            )
            return False
        if a.val != b.val:
            _emit_bt(
                rec,
                "mismatch",
                f"Value mismatch: {a.val} != {b.val}.",
                3,
                root_a,
                extra_roots=[root_b],
                active_nodes=[a.nid, b.nid],
                visited_nodes=matched,
                extra={"identical": False},
                work_steps=1,
            )
            return False
        matched.extend([a.nid, b.nid])
        _emit_bt(
            rec,
            "match",
            f"Nodes match with value {a.val}.",
            4,
            root_a,
            extra_roots=[root_b],
            active_nodes=[a.nid, b.nid],
            visited_nodes=matched,
            extra={"identical": True},
            work_steps=1,
        )
        return check(a.left, b.left) and check(a.right, b.right)

    ok = check(root_a, root_b)
    return {"identical": ok}


def bt_symmetric(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 2, 3, 4, 4, 3]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree is symmetric.", 1, root, extra={"symmetric": True})
        return {"symmetric": True}
    matched: list[str] = [root.nid]

    def mirror(a: _BTNode | None, b: _BTNode | None) -> bool:
        rec.step()
        if a is None and b is None:
            return True
        if a is None or b is None:
            present = a.nid if a is not None else b.nid  # type: ignore[union-attr]
            _emit_bt(
                rec,
                "asymmetric",
                "Mirror structure mismatch: missing counterpart.",
                2,
                root,
                active_nodes=[present],
                visited_nodes=matched,
                extra={"symmetric": False},
                work_steps=1,
            )
            return False
        if a.val != b.val:
            _emit_bt(
                rec,
                "asymmetric",
                f"Mirror values differ: {a.val} != {b.val}.",
                3,
                root,
                active_nodes=[a.nid, b.nid],
                visited_nodes=matched,
                extra={"symmetric": False},
                work_steps=1,
            )
            return False
        matched.extend([a.nid, b.nid])
        _emit_bt(
            rec,
            "mirror",
            f"Mirror pair ({a.val}, {b.val}) matches.",
            4,
            root,
            active_nodes=[a.nid, b.nid],
            visited_nodes=matched,
            extra={"symmetric": True},
            work_steps=1,
        )
        return mirror(a.left, b.right) and mirror(a.right, b.left)

    ok = mirror(root.left, root.right)
    return {"symmetric": ok}


def bt_lca(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]))
    target_p = p.get("p", 5)
    target_q = p.get("q", 4)
    _init_bt_start(rec, root)

    def find_path(node: _BTNode | None, target: object, path: list[_BTNode]) -> bool:
        if node is None:
            return False
        rec.step()
        path.append(node)
        if node.val == target:
            return True
        if find_path(node.left, target, path) or find_path(node.right, target, path):
            return True
        path.pop()
        return False

    path_p: list[_BTNode] = []
    path_q: list[_BTNode] = []
    found_p = find_path(root, target_p, path_p)
    found_q = find_path(root, target_q, path_q)
    if not found_p or not found_q:
        _emit_bt(
            rec,
            "missing",
            f"Target missing (found_p={found_p}, found_q={found_q}).",
            1,
            root,
            extra={"p": target_p, "q": target_q, "lca": None},
        )
        return {"lca": None, "found_p": found_p, "found_q": found_q}

    node_p, node_q = path_p[-1], path_q[-1]
    visited: list[str] = []

    def lca_dfs(node: _BTNode | None) -> _BTNode | None:
        if node is None:
            return None
        rec.step()
        visited.append(node.nid)
        if node is node_p or node is node_q:
            _emit_bt(
                rec,
                "match",
                f"Found target {node.val}; propagate up.",
                2,
                root,
                active_nodes=[node.nid],
                visited_nodes=visited,
                extra={"p": target_p, "q": target_q},
                work_steps=1,
            )
            return node
        left_res = lca_dfs(node.left)
        right_res = lca_dfs(node.right)
        if left_res is not None and right_res is not None:
            _emit_bt(
                rec,
                "lca",
                f"Targets split at {node.val}: this is the LCA.",
                4,
                root,
                active_nodes=[node.nid],
                visited_nodes=visited,
                extra={"lca": node.val},
                work_steps=1,
            )
            return node
        return left_res if left_res is not None else right_res

    ans = lca_dfs(root)
    _emit_bt(
        rec,
        "result",
        f"LCA({target_p}, {target_q}) = {ans.val if ans else None}.",
        4,
        root,
        active_nodes=[ans.nid] if ans else [],
        visited_nodes=[n.nid for n in path_p + path_q],
        extra={"lca": ans.val if ans else None, "p": target_p, "q": target_q},
    )
    return {
        "lca": ans.val if ans else None,
        "found_p": True,
        "found_q": True,
        "path_p": [n.val for n in path_p],
        "path_q": [n.val for n in path_q],
    }


def bt_boundary(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [1, 2, 3, 4, 5, 6, None, None, None, 7, 8, 9, 10]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree has boundary [].", 1, root, extra={"boundary": []})
        return []

    def is_leaf(n: _BTNode) -> bool:
        return n.left is None and n.right is None

    boundary: list = [root.val]
    bnids: list[str] = [root.nid]
    _emit_bt(rec, "root", f"Add root {root.val}.", 1, root, active_nodes=[root.nid], visited_nodes=bnids, extra={"boundary": list(boundary)})

    curr = root.left
    while curr is not None:
        rec.step()
        if not is_leaf(curr):
            boundary.append(curr.val)
            bnids.append(curr.nid)
            _emit_bt(
                rec,
                "left_boundary",
                f"Left boundary node {curr.val}.",
                2,
                root,
                active_nodes=[curr.nid],
                visited_nodes=bnids,
                extra={"boundary": list(boundary)},
                work_steps=1,
            )
        curr = curr.left if curr.left is not None else curr.right

    def add_leaves(node: _BTNode | None) -> None:
        if node is None:
            return
        rec.step()
        if is_leaf(node):
            if node is not root:
                boundary.append(node.val)
                bnids.append(node.nid)
                _emit_bt(
                    rec,
                    "leaf",
                    f"Bottom leaf {node.val}.",
                    3,
                    root,
                    active_nodes=[node.nid],
                    visited_nodes=bnids,
                    extra={"boundary": list(boundary)},
                    work_steps=1,
                )
            return
        add_leaves(node.left)
        add_leaves(node.right)

    add_leaves(root)

    right_stack: list[_BTNode] = []
    curr = root.right
    while curr is not None:
        rec.step()
        if not is_leaf(curr):
            right_stack.append(curr)
        curr = curr.right if curr.right is not None else curr.left
    for node in reversed(right_stack):
        rec.step()
        boundary.append(node.val)
        bnids.append(node.nid)
        _emit_bt(
            rec,
            "right_boundary",
            f"Right boundary (bottom-up) node {node.val}.",
            4,
            root,
            active_nodes=[node.nid],
            visited_nodes=bnids,
            extra={"boundary": list(boundary)},
            work_steps=1,
        )
    return boundary


def bt_vertical_order(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [3, 9, 20, 4, 5, 15, 7]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree.", 1, root, extra={"columns": [], "order": []})
        return {"columns": [], "order": []}
    cols: dict[int, list] = defaultdict(list)
    q: deque[tuple[_BTNode, int]] = deque([(root, 0)])
    visited: list[str] = []
    while q:
        rec.step()
        node, col = q.popleft()
        cols[col].append(node.val)
        visited.append(node.nid)
        if node.left is not None:
            q.append((node.left, col - 1))
        if node.right is not None:
            q.append((node.right, col + 1))
        _emit_bt(
            rec,
            "column",
            f"Assign {node.val} to vertical column {col}.",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            frontier_nodes=[n.nid for n, _ in q],
            extra={"col": col, "columns": {str(k): cols[k] for k in sorted(cols)}},
            work_steps=1,
        )
    ordered_cols = [{"col": k, "values": cols[k]} for k in sorted(cols)]
    flat = [v for entry in ordered_cols for v in entry["values"]]
    return {"columns": ordered_cols, "order": flat}


def bt_zigzag(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [3, 9, 20, 4, 5, 15, 7]))
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree.", 1, root, extra={"levels": [], "order": []})
        return {"levels": [], "order": []}
    q: deque[_BTNode] = deque([root])
    levels: list[list] = []
    visited: list[str] = []
    left_to_right = True
    while q:
        sz = len(q)
        lvl_nodes: list[_BTNode] = []
        for _ in range(sz):
            rec.step()
            curr = q.popleft()
            lvl_nodes.append(curr)
            if curr.left is not None:
                q.append(curr.left)
            if curr.right is not None:
                q.append(curr.right)
        ordered = lvl_nodes if left_to_right else list(reversed(lvl_nodes))
        vals = [n.val for n in ordered]
        visited.extend(n.nid for n in ordered)
        levels.append(vals)
        _emit_bt(
            rec,
            "zigzag",
            f"Level {len(levels) - 1} ({'L->R' if left_to_right else 'R->L'}): {vals}.",
            4,
            root,
            active_nodes=[n.nid for n in ordered],
            visited_nodes=visited,
            frontier_nodes=[n.nid for n in q],
            extra={"levels": deepcopy(levels), "direction": "L->R" if left_to_right else "R->L"},
            work_steps=sz,
        )
        left_to_right = not left_to_right
    flat = [v for lvl in levels for v in lvl]
    return {"levels": levels, "order": flat}


# ---------------------------------------------------------------------------
# 1.2 BST Algorithms (7)
# ---------------------------------------------------------------------------


def _bst_insert_silent(root: _BTNode | None, val: int, id_gen: list[int]) -> _BTNode:
    if root is None:
        nid = f"n{id_gen[0]}"
        id_gen[0] += 1
        return _BTNode(nid, val)
    curr = root
    while True:
        if val < curr.val:
            if curr.left is None:
                nid = f"n{id_gen[0]}"
                id_gen[0] += 1
                curr.left = _BTNode(nid, val)
                break
            curr = curr.left
        elif val > curr.val:
            if curr.right is None:
                nid = f"n{id_gen[0]}"
                id_gen[0] += 1
                curr.right = _BTNode(nid, val)
                break
            curr = curr.right
        else:
            break
    return root


def _build_bst_from_params(p: dict, default_vals: list[int]) -> tuple[_BTNode | None, list[int]]:
    if "tree" in p and isinstance(p["tree"], list):
        root = _parse_bt(p["tree"])
        max_id = 0
        q: deque[_BTNode] = deque([root]) if root else deque()
        while q:
            n = q.popleft()
            if not _is_int(n.val):
                raise ValueError("BST nodes must contain integer keys.")
            max_id += 1
            if n.left:
                q.append(n.left)
            if n.right:
                q.append(n.right)
        return root, [max_id + 1]
    vals = _num_list(p.get("values"), default_vals)
    id_gen = [0]
    root = None
    for v in vals:
        root = _bst_insert_silent(root, v, id_gen)
    return root, id_gen


def bst_insertion(rec: Recorder, config: dict):
    p = _params(config)
    root, id_gen = _build_bst_from_params(p, [50, 30, 70, 20, 40, 60, 80])
    inserts = _num_list(p.get("inserts", [p["key"]] if _is_int(p.get("key")) else [35, 65, 25]), [35, 65, 25])
    _init_bt_start(rec, root)
    inserted: list[int] = []
    for key in inserts:
        rec.step()
        if root is None:
            root = _BTNode(f"n{id_gen[0]}", key)
            id_gen[0] += 1
            inserted.append(key)
            _emit_bt(rec, "insert", f"Insert {key} as BST root.", 2, root, active_nodes=[root.nid], work_steps=1)
            continue
        curr = root
        path_nids: list[str] = []
        while True:
            rec.step()
            path_nids.append(curr.nid)
            if key < curr.val:
                _emit_bt(rec, "compare", f"{key} < {curr.val}: go left.", 3, root, active_nodes=[curr.nid], visited_nodes=path_nids, work_steps=1)
                if curr.left is None:
                    curr.left = _BTNode(f"n{id_gen[0]}", key)
                    id_gen[0] += 1
                    inserted.append(key)
                    _emit_bt(rec, "insert", f"Attach {key} as left child of {curr.val}.", 4, root, active_nodes=[curr.left.nid], active_edges=[[curr.nid, curr.left.nid]], visited_nodes=path_nids)
                    break
                curr = curr.left
            elif key > curr.val:
                _emit_bt(rec, "compare", f"{key} > {curr.val}: go right.", 3, root, active_nodes=[curr.nid], visited_nodes=path_nids, work_steps=1)
                if curr.right is None:
                    curr.right = _BTNode(f"n{id_gen[0]}", key)
                    id_gen[0] += 1
                    inserted.append(key)
                    _emit_bt(rec, "insert", f"Attach {key} as right child of {curr.val}.", 5, root, active_nodes=[curr.right.nid], active_edges=[[curr.nid, curr.right.nid]], visited_nodes=path_nids)
                    break
                curr = curr.right
            else:
                _emit_bt(rec, "duplicate", f"Key {key} already exists; skip insert.", 6, root, active_nodes=[curr.nid], visited_nodes=path_nids, work_steps=1)
                break
    return {"inorder": _inorder_vals(root), "preorder": _preorder_vals(root), "inserted": inserted}


def bst_deletion(rec: Recorder, config: dict):
    p = _params(config)
    root, _ = _build_bst_from_params(p, [50, 30, 70, 20, 40, 60, 80])
    deletes = _num_list(p.get("deletes", [p["key"]] if _is_int(p.get("key")) else [20, 30, 50]), [20, 30, 50])
    _init_bt_start(rec, root)
    deleted: list[int] = []

    def delete_rec(node: _BTNode | None, key: int, path: list[str]) -> tuple[_BTNode | None, bool]:
        if node is None:
            return None, False
        rec.step()
        path.append(node.nid)
        if key < node.val:
            _emit_bt(rec, "search", f"{key} < {node.val}: search left.", 2, root, active_nodes=[node.nid], visited_nodes=path, work_steps=1)
            node.left, ok = delete_rec(node.left, key, path)
            return node, ok
        if key > node.val:
            _emit_bt(rec, "search", f"{key} > {node.val}: search right.", 3, root, active_nodes=[node.nid], visited_nodes=path, work_steps=1)
            node.right, ok = delete_rec(node.right, key, path)
            return node, ok
        if node.left is None:
            _emit_bt(rec, "delete", f"Delete {key} (0 or 1 right child).", 4, root, active_nodes=[node.nid], visited_nodes=path, work_steps=1)
            return node.right, True
        if node.right is None:
            _emit_bt(rec, "delete", f"Delete {key} (1 left child).", 4, root, active_nodes=[node.nid], visited_nodes=path, work_steps=1)
            return node.left, True
        succ = node.right
        while succ.left is not None:
            rec.step()
            succ = succ.left
        _emit_bt(
            rec,
            "successor",
            f"Replace {key} with inorder successor {succ.val}, then delete {succ.val}.",
            5,
            root,
            active_nodes=[node.nid, succ.nid],
            visited_nodes=path,
            work_steps=1,
        )
        node.val = succ.val
        node.right, _ = delete_rec(node.right, succ.val, path)
        return node, True

    for key in deletes:
        path: list[str] = []
        root, ok = delete_rec(root, key, path)
        if ok:
            deleted.append(key)
        _emit_bt(
            rec,
            "after_delete",
            f"{'Deleted' if ok else 'Key not found:'} {key}.",
            6,
            root,
            extra={"inorder": _inorder_vals(root), "deleted": list(deleted)},
        )
    return {"inorder": _inorder_vals(root), "preorder": _preorder_vals(root), "deleted": deleted}


def bst_min_max(rec: Recorder, config: dict):
    p = _params(config)
    root, _ = _build_bst_from_params(p, [50, 30, 70, 20, 40, 60, 80, 10])
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty BST has no min or max.", 1, root, extra={"min": None, "max": None})
        return {"min": None, "max": None, "left_path": [], "right_path": []}
    left_path: list = []
    left_nids: list[str] = []
    curr = root
    while curr is not None:
        rec.step()
        left_path.append(curr.val)
        left_nids.append(curr.nid)
        _emit_bt(rec, "min_scan", f"Descend left spine: {curr.val}.", 2, root, active_nodes=[curr.nid], visited_nodes=left_nids, work_steps=1)
        if curr.left is None:
            break
        curr = curr.left
    min_val = curr.val

    right_path: list = []
    right_nids: list[str] = []
    curr = root
    while curr is not None:
        rec.step()
        right_path.append(curr.val)
        right_nids.append(curr.nid)
        _emit_bt(rec, "max_scan", f"Descend right spine: {curr.val}.", 4, root, active_nodes=[curr.nid], visited_nodes=right_nids, work_steps=1)
        if curr.right is None:
            break
        curr = curr.right
    max_val = curr.val
    _emit_bt(
        rec,
        "result",
        f"Minimum = {min_val}, Maximum = {max_val}.",
        5,
        root,
        active_nodes=[left_nids[-1], right_nids[-1]],
        extra={"min": min_val, "max": max_val},
    )
    return {"min": min_val, "max": max_val, "left_path": left_path, "right_path": right_path}


def bst_successor_predecessor(rec: Recorder, config: dict):
    p = _params(config)
    root, _ = _build_bst_from_params(p, [50, 30, 70, 20, 40, 60, 80])
    key = p.get("key", 40)
    if not _is_int(key):
        key = 40
    _init_bt_start(rec, root)
    if root is None:
        _emit_bt(rec, "empty", "Empty BST.", 1, root, extra={"key": key, "predecessor": None, "successor": None})
        return {"key": key, "found": False, "predecessor": None, "successor": None}
    pred: _BTNode | None = None
    succ: _BTNode | None = None
    curr: _BTNode | None = root
    found = False
    visited: list[str] = []
    while curr is not None:
        rec.step()
        visited.append(curr.nid)
        if key < curr.val:
            succ = curr
            _emit_bt(rec, "step", f"{key} < {curr.val}: update successor={curr.val}, go left.", 2, root, active_nodes=[curr.nid], visited_nodes=visited, work_steps=1)
            curr = curr.left
        elif key > curr.val:
            pred = curr
            _emit_bt(rec, "step", f"{key} > {curr.val}: update predecessor={curr.val}, go right.", 3, root, active_nodes=[curr.nid], visited_nodes=visited, work_steps=1)
            curr = curr.right
        else:
            found = True
            _emit_bt(rec, "found", f"Found {key}: check left max & right min.", 4, root, active_nodes=[curr.nid], visited_nodes=visited, work_steps=1)
            if curr.left is not None:
                t = curr.left
                while t.right is not None:
                    rec.step()
                    t = t.right
                pred = t
            if curr.right is not None:
                t = curr.right
                while t.left is not None:
                    rec.step()
                    t = t.left
                succ = t
            break
    hi_nodes = [n.nid for n in (pred, succ) if n is not None]
    _emit_bt(
        rec,
        "result",
        f"Key {key}: predecessor={pred.val if pred else None}, successor={succ.val if succ else None}.",
        5,
        root,
        active_nodes=hi_nodes,
        visited_nodes=visited,
        extra={"key": key, "found": found, "predecessor": pred.val if pred else None, "successor": succ.val if succ else None},
    )
    return {
        "key": key,
        "found": found,
        "predecessor": pred.val if pred else None,
        "successor": succ.val if succ else None,
    }


def bst_validate(rec: Recorder, config: dict):
    p = _params(config)
    root = _parse_bt(p.get("tree", [10, 5, 15, None, None, 6, 20]))
    q_chk: deque[_BTNode] = deque([root]) if root else deque()
    while q_chk:
        node_chk = q_chk.popleft()
        if not _is_int(node_chk.val):
            raise ValueError("BST nodes must contain integer keys.")
        if node_chk.left:
            q_chk.append(node_chk.left)
        if node_chk.right:
            q_chk.append(node_chk.right)
    _init_bt_start(rec, root)
    visited: list[str] = []
    violation: dict | None = None

    def check(node: _BTNode | None, lo: int | None, hi: int | None) -> bool:
        nonlocal violation
        if node is None:
            return True
        rec.step()
        visited.append(node.nid)
        ok_lo = lo is None or node.val > lo
        ok_hi = hi is None or node.val < hi
        if not ok_lo or not ok_hi:
            violation = {"node": node.val, "min_allowed": lo, "max_allowed": hi}
            _emit_bt(
                rec,
                "invalid",
                f"BST violation at {node.val}: expected ({lo}, {hi}).",
                2,
                root,
                active_nodes=[node.nid],
                visited_nodes=visited,
                extra={"valid": False, "violation": violation},
                work_steps=1,
            )
            return False
        _emit_bt(
            rec,
            "valid_node",
            f"Node {node.val} satisfies bounds ({lo}, {hi}).",
            3,
            root,
            active_nodes=[node.nid],
            visited_nodes=visited,
            extra={"valid": True},
            work_steps=1,
        )
        return check(node.left, lo, node.val) and check(node.right, node.val, hi)

    valid = check(root, None, None)
    if root is None:
        _emit_bt(rec, "empty", "Empty tree is a valid BST.", 1, root, extra={"valid": True})
    return {"valid": valid, "violation": violation}


def bst_from_traversals(rec: Recorder, config: dict):
    p = _params(config)
    pre = _num_list(p.get("preorder"), [30, 20, 10, 25, 40, 35, 50])
    ino = _num_list(p.get("inorder"), sorted(pre) if "preorder" in p and "inorder" not in p else [10, 20, 25, 30, 35, 40, 50])
    _init_bt_start(rec, None)
    if len(pre) != len(ino) or Counter(pre) != Counter(ino) or len(set(ino)) != len(ino):
        _emit_bt(rec, "invalid", "Preorder and inorder do not form a unique tree.", 1, None, extra={"valid": False})
        return {"valid": False, "preorder": [], "inorder": [], "postorder": []}
    if not pre:
        _emit_bt(rec, "empty", "Empty traversals yield empty tree.", 1, None, extra={"valid": True})
        return {"valid": True, "preorder": [], "inorder": [], "postorder": []}

    in_idx = {val: idx for idx, val in enumerate(ino)}
    pre_pos = [0]
    id_gen = [0]
    root_ref: list[_BTNode | None] = [None]

    class _BadTraversal(Exception):
        pass

    def build(lo: int, hi: int) -> _BTNode | None:
        if lo > hi:
            return None
        rec.step()
        if pre_pos[0] >= len(pre):
            raise _BadTraversal
        val = pre[pre_pos[0]]
        pre_pos[0] += 1
        mid = in_idx[val]
        if not (lo <= mid <= hi):
            raise _BadTraversal
        node = _BTNode(f"n{id_gen[0]}", val)
        id_gen[0] += 1
        if root_ref[0] is None:
            root_ref[0] = node
        node.left = build(lo, mid - 1)
        node.right = build(mid + 1, hi)
        _emit_bt(
            rec,
            "attach",
            f"Construct node {val} (inorder index {mid} splits [{lo}, {hi}] into left/right subtrees).",
            3,
            root_ref[0],
            active_nodes=[node.nid],
            work_steps=1,
        )
        return node

    try:
        root = build(0, len(ino) - 1)
    except _BadTraversal:
        _emit_bt(rec, "invalid", "Preorder and inorder sequences contradict ancestor-descendant bounds.", 1, None, extra={"valid": False})
        return {"valid": False, "preorder": [], "inorder": [], "postorder": []}
    return {
        "valid": True,
        "preorder": _preorder_vals(root),
        "inorder": _inorder_vals(root),
        "postorder": _postorder_vals(root),
    }


def sorted_array_to_bst(rec: Recorder, config: dict):
    p = _params(config)
    raw = _num_list(p.get("values"), [-10, -3, 0, 5, 9, 12, 18])
    vals = sorted(raw)
    _init_bt_start(rec, None)
    if not vals:
        _emit_bt(rec, "empty", "Empty array gives empty BST.", 1, None, extra={"height": 0})
        return {"inorder": [], "preorder": [], "height": 0}
    id_gen = [0]
    root_ref: list[_BTNode | None] = [None]

    def build(lo: int, hi: int) -> _BTNode | None:
        if lo > hi:
            return None
        rec.step()
        mid = (lo + hi) // 2
        node = _BTNode(f"n{id_gen[0]}", vals[mid])
        id_gen[0] += 1
        if root_ref[0] is None:
            root_ref[0] = node
        node.left = build(lo, mid - 1)
        node.right = build(mid + 1, hi)
        _emit_bt(
            rec,
            "split",
            f"Pick midpoint vals[{mid}]={vals[mid]} for range [{lo}, {hi}].",
            3,
            root_ref[0],
            active_nodes=[node.nid],
            work_steps=1,
        )
        return node

    root = build(0, len(vals) - 1)

    def height(n: _BTNode | None) -> int:
        return 0 if n is None else 1 + max(height(n.left), height(n.right))

    return {"inorder": _inorder_vals(root), "preorder": _preorder_vals(root), "height": height(root)}


# ---------------------------------------------------------------------------
# 1.3 Advanced Trees (10)
# ---------------------------------------------------------------------------


def avl_tree(rec: Recorder, config: dict):
    p = _params(config)
    raw_ops = p.get("ops")
    if isinstance(raw_ops, list):
        ops = []
        for item in raw_ops[:40]:
            if isinstance(item, (list, tuple)) and len(item) >= 2 and item[0] in ("insert", "delete") and _is_int(item[1]):
                ops.append((str(item[0]), item[1]))
            elif _is_int(item):
                ops.append(("insert", item))
    else:
        keys = _num_list(p.get("inserts", p.get("keys")), [10, 20, 30, 40, 50, 25])
        ops = [("insert", k) for k in keys]

    _init_bt_start(rec, None)
    root_box: list[_BTNode | None] = [None]
    id_gen = [0]
    rotations: list[str] = []

    def h(n: _BTNode | None) -> int:
        return n.height if n is not None else 0

    def upd(n: _BTNode) -> None:
        n.height = 1 + max(h(n.left), h(n.right))

    def bf(n: _BTNode | None) -> int:
        return 0 if n is None else h(n.left) - h(n.right)

    def _find_edge_to(cur: _BTNode | None, target_nid: str) -> list[list[str]]:
        if cur is None or not target_nid:
            return []
        if cur.left is not None and cur.left.nid == target_nid:
            return [[cur.nid, target_nid]]
        if cur.right is not None and cur.right.nid == target_nid:
            return [[cur.nid, target_nid]]
        return _find_edge_to(cur.left, target_nid) or _find_edge_to(cur.right, target_nid)

    def rot_right(y: _BTNode, attach) -> _BTNode:
        x = y.left
        assert x is not None
        t2 = x.right
        x.right = y
        y.left = t2
        upd(y)
        upd(x)
        attach(x)
        return x

    def rot_left(x: _BTNode, attach) -> _BTNode:
        y = x.right
        assert y is not None
        t2 = y.left
        y.left = x
        x.right = t2
        upd(x)
        upd(y)
        attach(y)
        return y

    def rebalance(node: _BTNode, attach) -> _BTNode:
        upd(node)
        b = bf(node)
        if b > 1:
            if bf(node.left) < 0:
                assert node.left is not None
                def _set_l(c: _BTNode) -> None:
                    node.left = c
                rot_left(node.left, _set_l)
                rotations.append(f"LR@{node.val}")
                note = f"LR rotation at {node.val} because bf={b} > 1 and left child leaned right."
            else:
                rotations.append(f"LL@{node.val}")
                note = f"LL right-rotation at {node.val} because bf={b} > 1 (left-heavy)."
            new_sub = rot_right(node, attach)
            _emit_bt(
                rec,
                "rotate",
                note,
                4,
                root_box[0],
                active_nodes=[new_sub.nid],
                active_edges=[[new_sub.nid, node.nid]],
                extra={"rotations": list(rotations)},
                work_steps=1,
            )
            return new_sub
        if b < -1:
            if bf(node.right) > 0:
                assert node.right is not None
                def _set_r(c: _BTNode) -> None:
                    node.right = c
                rot_right(node.right, _set_r)
                rotations.append(f"RL@{node.val}")
                note = f"RL rotation at {node.val} because bf={b} < -1 and right child leaned left."
            else:
                rotations.append(f"RR@{node.val}")
                note = f"RR left-rotation at {node.val} because bf={b} < -1 (right-heavy)."
            new_sub = rot_left(node, attach)
            _emit_bt(
                rec,
                "rotate",
                note,
                4,
                root_box[0],
                active_nodes=[new_sub.nid],
                active_edges=[[new_sub.nid, node.nid]],
                extra={"rotations": list(rotations)},
                work_steps=1,
            )
            return new_sub
        return node

    def _set_root(c: _BTNode | None) -> None:
        root_box[0] = c

    def insert_node(node: _BTNode | None, key: int, attach, active_ref: list[str]) -> _BTNode:
        rec.step()
        if node is None:
            nid = f"n{id_gen[0]}"
            id_gen[0] += 1
            created = _BTNode(nid, key)
            attach(created)
            active_ref[0] = nid
            return created
        if key < node.val:
            def _set_l(c: _BTNode | None) -> None:
                node.left = c
            insert_node(node.left, key, _set_l, active_ref)
        elif key > node.val:
            def _set_r(c: _BTNode | None) -> None:
                node.right = c
            insert_node(node.right, key, _set_r, active_ref)
        else:
            active_ref[0] = node.nid
            return node
        return rebalance(node, attach)

    def delete_node(node: _BTNode | None, key: int, attach, parent_nid: str, active_ref: list[str]) -> _BTNode | None:
        rec.step()
        if node is None:
            return None
        if key < node.val:
            def _set_l(c: _BTNode | None) -> None:
                node.left = c
            delete_node(node.left, key, _set_l, node.nid, active_ref)
        elif key > node.val:
            def _set_r(c: _BTNode | None) -> None:
                node.right = c
            delete_node(node.right, key, _set_r, node.nid, active_ref)
        else:
            if node.left is None:
                attach(node.right)
                active_ref[0] = node.right.nid if node.right is not None else parent_nid
                return node.right
            if node.right is None:
                attach(node.left)
                active_ref[0] = node.left.nid if node.left is not None else parent_nid
                return node.left
            succ = node.right
            while succ.left is not None:
                rec.step()
                succ = succ.left
            node.val = succ.val
            def _set_r(c: _BTNode | None) -> None:
                node.right = c
            delete_node(node.right, succ.val, _set_r, node.nid, active_ref)
            active_ref[0] = node.nid
        return rebalance(node, attach)

    for op, key in ops:
        active_ref = [""]
        if op == "insert":
            insert_node(root_box[0], key, _set_root, active_ref)
            act = [active_ref[0]] if active_ref[0] else []
            edges_act = _find_edge_to(root_box[0], active_ref[0])
            _emit_bt(rec, "insert", f"AVL after insert({key}).", 2, root_box[0], active_nodes=act, active_edges=edges_act, extra={"rotations": list(rotations)}, work_steps=1)
        else:
            delete_node(root_box[0], key, _set_root, "", active_ref)
            act_nid = active_ref[0] or (root_box[0].nid if root_box[0] is not None else "")
            act = [act_nid] if act_nid else []
            _emit_bt(rec, "delete", f"AVL after delete({key}).", 5, root_box[0], active_nodes=act, extra={"rotations": list(rotations)}, work_steps=1)

    root = root_box[0]
    if not ops:
        _emit_bt(rec, "empty", "No AVL operations provided.", 1, root)
    return {
        "inorder": _inorder_vals(root),
        "preorder": _preorder_vals(root),
        "rotations": rotations,
        "height": h(root),
    }


def rb_tree(rec: Recorder, config: dict):
    p = _params(config)
    keys = _num_list(p.get("keys", p.get("inserts")), [10, 20, 30, 15, 25, 5, 1])
    _init_bt_start(rec, None)
    root: _BTNode | None = None
    id_gen = [0]

    def rb_label(n: _BTNode) -> str:
        return f"{n.val}:{n.color}"

    def rb_color(n: _BTNode) -> str:
        return "#dc2626" if n.color == "R" else "#1e293b"

    def left_rotate(x: _BTNode) -> None:
        nonlocal root
        y = x.right
        assert y is not None
        x.right = y.left
        if y.left is not None:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is None:
            root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y

    def right_rotate(y: _BTNode) -> None:
        nonlocal root
        x = y.left
        assert x is not None
        y.left = x.right
        if x.right is not None:
            x.right.parent = y
        x.parent = y.parent
        if y.parent is None:
            root = x
        elif y is y.parent.right:
            y.parent.right = x
        else:
            y.parent.left = x
        x.right = y
        y.parent = x

    def fixup(z: _BTNode) -> None:
        while z.parent is not None and z.parent.color == "R":
            rec.step()
            gp = z.parent.parent
            if gp is None:
                break
            if z.parent is gp.left:
                uncle = gp.right
                if uncle is not None and uncle.color == "R":
                    z.parent.color = "B"
                    uncle.color = "B"
                    gp.color = "R"
                    conflict_val = z.val
                    z = gp
                    _emit_bt(rec, "recolor", f"Red-red conflict at {conflict_val}: uncle is RED, so recolor parent/uncle BLACK and grandparent RED to preserve black-height.", 4, root, active_nodes=[gp.nid], label_fn=rb_label, color_fn=rb_color, work_steps=1)
                else:
                    if z is z.parent.right:
                        z = z.parent
                        left_rotate(z)
                    assert z.parent is not None and z.parent.parent is not None
                    z.parent.color = "B"
                    z.parent.parent.color = "R"
                    right_rotate(z.parent.parent)
                    _emit_bt(rec, "rotate", f"Black uncle at {z.parent.val}: rotate right and swap colors to resolve red-red violation while preserving black-height.", 5, root, active_nodes=[z.parent.nid], label_fn=rb_label, color_fn=rb_color, work_steps=1)
            else:
                uncle = gp.left
                if uncle is not None and uncle.color == "R":
                    z.parent.color = "B"
                    uncle.color = "B"
                    gp.color = "R"
                    conflict_val = z.val
                    z = gp
                    _emit_bt(rec, "recolor", f"Red-red conflict at {conflict_val}: uncle is RED, so recolor parent/uncle BLACK and grandparent RED to preserve black-height.", 4, root, active_nodes=[gp.nid], label_fn=rb_label, color_fn=rb_color, work_steps=1)
                else:
                    if z is z.parent.left:
                        z = z.parent
                        right_rotate(z)
                    assert z.parent is not None and z.parent.parent is not None
                    z.parent.color = "B"
                    z.parent.parent.color = "R"
                    left_rotate(z.parent.parent)
                    _emit_bt(rec, "rotate", f"Black uncle at {z.parent.val}: rotate left and swap colors to resolve red-red violation while preserving black-height.", 5, root, active_nodes=[z.parent.nid], label_fn=rb_label, color_fn=rb_color, work_steps=1)
        if root is not None:
            root.color = "B"

    for key in keys:
        rec.step()
        y: _BTNode | None = None
        x = root
        dup = False
        while x is not None:
            rec.step()
            y = x
            if key < x.val:
                x = x.left
            elif key > x.val:
                x = x.right
            else:
                dup = True
                break
        if dup:
            continue
        z = _BTNode(f"n{id_gen[0]}", key)
        id_gen[0] += 1
        z.color = "R"
        z.parent = y
        if y is None:
            root = z
        elif key < y.val:
            y.left = z
        else:
            y.right = z
        _emit_bt(rec, "insert", f"Insert {key} as RED node.", 2, root, active_nodes=[z.nid], label_fn=rb_label, color_fn=rb_color, work_steps=1)
        fixup(z)

    def black_height(n: _BTNode | None) -> int:
        if n is None:
            return 1
        bh = black_height(n.left)
        return bh + (1 if n.color == "B" else 0)

    if root is None:
        _emit_bt(rec, "empty", "Empty Red-Black tree.", 1, root)
    else:
        _emit_bt(rec, "final", "Red-Black invariants satisfied.", 6, root, label_fn=rb_label, color_fn=rb_color)
    return {
        "inorder": _inorder_vals(root),
        "preorder": _preorder_vals(root),
        "root_color": root.color if root else None,
        "black_height": black_height(root) if root else 0,
    }


def splay_tree(rec: Recorder, config: dict):
    p = _params(config)
    raw_ops = p.get("ops")
    if isinstance(raw_ops, list):
        ops = []
        for item in raw_ops[:40]:
            if isinstance(item, (list, tuple)) and len(item) >= 2 and item[0] in ("insert", "search") and _is_int(item[1]):
                ops.append((str(item[0]), item[1]))
            elif _is_int(item):
                ops.append(("insert", item))
    else:
        ops = [("insert", 10), ("insert", 20), ("insert", 30), ("insert", 40), ("insert", 25), ("search", 10)]

    _init_bt_start(rec, None)
    root: _BTNode | None = None
    id_gen = [0]
    splays: list[str] = []

    def rot_right(y: _BTNode) -> None:
        nonlocal root
        x = y.left
        assert x is not None
        y.left = x.right
        if x.right is not None:
            x.right.parent = y
        x.parent = y.parent
        if y.parent is None:
            root = x
        elif y is y.parent.left:
            y.parent.left = x
        else:
            y.parent.right = x
        x.right = y
        y.parent = x

    def rot_left(x: _BTNode) -> None:
        nonlocal root
        y = x.right
        assert y is not None
        x.right = y.left
        if y.left is not None:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is None:
            root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y

    def splay(x: _BTNode) -> None:
        while x.parent is not None:
            rec.step()
            par = x.parent
            gp = par.parent
            if gp is None:
                step_kind = "Zig"
                if x is par.left:
                    rot_right(par)
                else:
                    rot_left(par)
            elif x is par.left and par is gp.left:
                step_kind = "Zig-Zig"
                rot_right(gp)
                rot_right(par)
            elif x is par.right and par is gp.right:
                step_kind = "Zig-Zig"
                rot_left(gp)
                rot_left(par)
            elif x is par.right and par is gp.left:
                step_kind = "Zig-Zag"
                rot_left(par)
                rot_right(gp)
            else:
                step_kind = "Zig-Zag"
                rot_right(par)
                rot_left(gp)
            splays.append(f"{step_kind}({x.val})")
            _emit_bt(rec, "splay", f"{step_kind} brings {x.val} upward.", 4, root, active_nodes=[x.nid], extra={"splays": list(splays)}, work_steps=1)

    for op, key in ops:
        rec.step()
        if root is None:
            if op == "insert":
                root = _BTNode(f"n{id_gen[0]}", key)
                id_gen[0] += 1
                _emit_bt(rec, "insert", f"Insert {key} as root.", 2, root, active_nodes=[root.nid])
            continue
        curr = root
        last = root
        found = False
        while curr is not None:
            rec.step()
            last = curr
            if key < curr.val:
                curr = curr.left
            elif key > curr.val:
                curr = curr.right
            else:
                found = True
                break
        if op == "insert" and not found:
            node = _BTNode(f"n{id_gen[0]}", key)
            id_gen[0] += 1
            node.parent = last
            if key < last.val:
                last.left = node
            else:
                last.right = node
            _emit_bt(rec, "insert", f"Insert {key}, now splay to root.", 2, root, active_nodes=[node.nid], work_steps=1)
            splay(node)
        else:
            _emit_bt(rec, "access", f"Access {last.val} ({'hit' if found else 'closest'}), splay to root.", 3, root, active_nodes=[last.nid], work_steps=1)
            splay(last)

    if root is None:
        _emit_bt(rec, "empty", "Empty Splay Tree.", 1, root)
    return {
        "root": root.val if root else None,
        "inorder": _inorder_vals(root),
        "preorder": _preorder_vals(root),
        "splays": splays,
    }


def b_tree(rec: Recorder, config: dict):
    p = _params(config)
    t = _clamp_int(p.get("t"), 2, 2, 4)
    keys = _num_list(p.get("keys", p.get("inserts")), [10, 20, 5, 6, 12, 30, 7, 17, 3, 25])
    _init_start_graph(rec, [], [], directed=True, weighted=False)

    class _BNode:
        def __init__(self, nid: str, leaf: bool):
            self.nid = nid
            self.leaf = leaf
            self.keys: list[int] = []
            self.children: list[_BNode] = []

    id_gen = [0]

    def new_node(leaf: bool) -> _BNode:
        n = _BNode(f"b{id_gen[0]}", leaf)
        id_gen[0] += 1
        return n

    root = new_node(True)

    def emit_btree(kind: str, msg: str, line: int, active_nid: str | None = None) -> None:
        ch: dict[str, list[str]] = {}
        lbls: dict[str, str] = {}

        def collect(u: _BNode) -> None:
            lbls[u.nid] = ",".join(str(k) for k in u.keys) or "∅"
            ch[u.nid] = [c.nid for c in u.children]
            for c in u.children:
                collect(c)

        collect(root)
        nodes, edges, positions, _ = _general_tree_layout(root.nid, ch, lbls)
        rec.emit_graph(
            kind,
            msg,
            line,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[active_nid] if active_nid else [],
            extra={"positions": positions, "node_keys": lbls, "t": t},
            work_steps=1,
        )

    def contains(u: _BNode, k: int) -> bool:
        i = 0
        while i < len(u.keys) and k > u.keys[i]:
            i += 1
        if i < len(u.keys) and u.keys[i] == k:
            return True
        if u.leaf:
            return False
        return contains(u.children[i], k)

    def split_child(parent: _BNode, idx: int) -> None:
        rec.step()
        y = parent.children[idx]
        z = new_node(y.leaf)
        mid = y.keys[t - 1]
        z.keys = y.keys[t:]
        y.keys = y.keys[: t - 1]
        if not y.leaf:
            z.children = y.children[t:]
            y.children = y.children[:t]
        parent.children.insert(idx + 1, z)
        parent.keys.insert(idx, mid)
        emit_btree("split", f"Split full child; promote median {mid}.", 3, parent.nid)

    def insert_nonfull(u: _BNode, k: int) -> None:
        rec.step()
        i = len(u.keys) - 1
        if u.leaf:
            u.keys.append(0)
            while i >= 0 and k < u.keys[i]:
                u.keys[i + 1] = u.keys[i]
                i -= 1
            u.keys[i + 1] = k
            emit_btree("insert", f"Insert {k} into leaf [{','.join(map(str, u.keys))}].", 4, u.nid)
        else:
            while i >= 0 and k < u.keys[i]:
                i -= 1
            i += 1
            if len(u.children[i].keys) == 2 * t - 1:
                split_child(u, i)
                if k > u.keys[i]:
                    i += 1
            insert_nonfull(u.children[i], k)

    for k in keys:
        rec.step()
        if contains(root, k):
            continue
        if len(root.keys) == 2 * t - 1:
            s = new_node(False)
            s.children.append(root)
            root = s
            split_child(s, 0)
            insert_nonfull(s, k)
        else:
            insert_nonfull(root, k)

    inorder: list[int] = []
    node_count = 0

    def walk(u: _BNode, depth: int) -> int:
        nonlocal node_count
        node_count += 1
        max_d = depth
        for idx, val in enumerate(u.keys):
            if not u.leaf:
                max_d = max(max_d, walk(u.children[idx], depth + 1))
            inorder.append(val)
        if not u.leaf:
            max_d = max(max_d, walk(u.children[-1], depth + 1))
        return max_d

    height = walk(root, 1) if root.keys else 0
    if not keys:
        emit_btree("empty", "Empty B-Tree.", 1)
    return {"t": t, "inorder": inorder, "height": height, "node_count": node_count}


def b_plus_tree(rec: Recorder, config: dict):
    p = _params(config)
    order = _clamp_int(p.get("order"), 4, 3, 5)
    max_keys = order - 1
    keys = _num_list(p.get("keys", p.get("inserts")), [5, 15, 25, 35, 45, 10, 20, 30, 40])
    _init_start_graph(rec, [], [], directed=True, weighted=False)

    class _BPNode:
        def __init__(self, nid: str, leaf: bool):
            self.nid = nid
            self.leaf = leaf
            self.keys: list[int] = []
            self.children: list[_BPNode] = []
            self.nxt: _BPNode | None = None

    id_gen = [0]

    def new_node(leaf: bool) -> _BPNode:
        n = _BPNode(f"bp{id_gen[0]}", leaf)
        id_gen[0] += 1
        return n

    root = new_node(True)

    def emit_bp(kind: str, msg: str, line: int, active_nid: str | None = None) -> None:
        ch: dict[str, list[str]] = {}
        lbls: dict[str, str] = {}
        leaf_edges: list[dict] = []

        def collect(u: _BPNode) -> None:
            lbls[u.nid] = ",".join(str(k) for k in u.keys) or "∅"
            ch[u.nid] = [c.nid for c in u.children]
            if u.leaf and u.nxt is not None:
                leaf_edges.append({"u": u.nid, "v": u.nxt.nid, "weight": 0, "label": "next"})
            for c in u.children:
                collect(c)

        collect(root)
        nodes, edges, positions, _ = _general_tree_layout(root.nid, ch, lbls, extra_edges=leaf_edges)
        rec.emit_graph(
            kind,
            msg,
            line,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[active_nid] if active_nid else [],
            extra={"positions": positions, "node_keys": lbls, "order": order},
            work_steps=1,
        )

    def insert_rec(u: _BPNode, k: int) -> tuple[int, _BPNode, tuple[str, str, int, str]] | None:
        rec.step()
        if u.leaf:
            if k in u.keys:
                return None
            idx = 0
            while idx < len(u.keys) and u.keys[idx] < k:
                idx += 1
            u.keys.insert(idx, k)
            emit_bp("insert", f"Insert {k} into B+ leaf [{','.join(map(str, u.keys))}].", 2, u.nid)
            if len(u.keys) <= max_keys:
                return None
            split = len(u.keys) // 2
            right = new_node(True)
            right.keys = u.keys[split:]
            u.keys = u.keys[:split]
            right.nxt = u.nxt
            u.nxt = right
            return right.keys[0], right, ("split_leaf", f"Split B+ leaf and copy separator {right.keys[0]} upward so leaf links remain sorted.", 3, right.nid)

        idx = 0
        while idx < len(u.keys) and k >= u.keys[idx]:
            idx += 1
        promoted = insert_rec(u.children[idx], k)
        if promoted is None:
            return None
        sep_key, new_child, split_evt = promoted
        u.keys.insert(idx, sep_key)
        u.children.insert(idx + 1, new_child)
        emit_bp(split_evt[0], split_evt[1], split_evt[2], split_evt[3])
        if len(u.keys) <= max_keys:
            return None
        mid_idx = len(u.keys) // 2
        push_key = u.keys[mid_idx]
        right_int = new_node(False)
        right_int.keys = u.keys[mid_idx + 1 :]
        right_int.children = u.children[mid_idx + 1 :]
        u.keys = u.keys[:mid_idx]
        u.children = u.children[: mid_idx + 1]
        return push_key, right_int, ("split_internal", f"Split internal node and push up {push_key} without copying.", 4, u.nid)

    for k in keys:
        rec.step()
        res = insert_rec(root, k)
        if res is not None:
            sep_key, right, split_evt = res
            new_root = new_node(False)
            new_root.keys = [sep_key]
            new_root.children = [root, right]
            root = new_root
            emit_bp(split_evt[0], split_evt[1], split_evt[2], split_evt[3])
            emit_bp("new_root", f"Create new B+ root [{sep_key}] linking both halves.", 5, root.nid)

    leaf_walk = root
    height = 1
    while not leaf_walk.leaf:
        height += 1
        leaf_walk = leaf_walk.children[0]
    leaves: list[int] = []
    cur: _BPNode | None = leaf_walk
    while cur is not None:
        leaves.extend(cur.keys)
        cur = cur.nxt
    if not keys:
        emit_bp("empty", "Empty B+ Tree.", 1)
    return {"order": order, "leaves": leaves, "root_keys": list(root.keys), "height": height if leaves else 0}


def trie_ops(rec: Recorder, config: dict):
    p = _params(config)
    raw_ops = p.get("ops")
    default_ops = [
        ["insert", "cat"],
        ["insert", "car"],
        ["insert", "card"],
        ["insert", "care"],
        ["insert", "dog"],
        ["search", "car"],
        ["search", "cab"],
        ["starts_with", "ca"],
    ]
    ops = raw_ops[:40] if isinstance(raw_ops, list) else default_ops
    _init_start_graph(rec, [{"id": "root", "label": "*"}], [], directed=True, weighted=False)

    class _TNode:
        def __init__(self, nid: str, ch: str):
            self.nid = nid
            self.ch = ch
            self.end = False
            self.children: dict[str, _TNode] = {}

    root = _TNode("root", "*")
    id_gen = [0]

    def emit_trie(kind: str, msg: str, line: int, active_nid: str | None = None, path_nids: list[str] | None = None) -> None:
        ch_map: dict[str, list[str]] = {}
        lbls: dict[str, str] = {}
        colors: dict[str, str | int] = {}

        def dfs(u: _TNode) -> None:
            lbls[u.nid] = f"{u.ch}*" if u.end and u.nid != "root" else u.ch
            if u.end and u.nid != "root":
                colors[u.nid] = "#059669"
            kids = [u.children[k] for k in sorted(u.children)]
            ch_map[u.nid] = [k.nid for k in kids]
            for k in kids:
                dfs(k)

        dfs(root)
        nodes, edges, positions, _ = _general_tree_layout("root", ch_map, lbls, colors=colors)
        rec.emit_graph(
            kind,
            msg,
            line,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[active_nid] if active_nid else [],
            visited_nodes=path_nids or [],
            colors=colors,
            extra={"positions": positions},
            work_steps=1,
        )

    words: set[str] = set()
    query_results: list[dict] = []

    def delete_word(node: _TNode, word: str, idx: int) -> bool:
        rec.step()
        if idx == len(word):
            if not node.end:
                return False
            node.end = False
            return len(node.children) == 0
        c = word[idx]
        child = node.children.get(c)
        if child is None:
            return False
        should_prune = delete_word(child, word, idx + 1)
        if should_prune:
            del node.children[c]
            return not node.end and len(node.children) == 0
        return False

    for entry in ops:
        if not isinstance(entry, (list, tuple)) or len(entry) < 2:
            continue
        op = str(entry[0])
        word = str(entry[1])[:24]
        rec.step()
        if op == "insert":
            curr = root
            path = ["root"]
            for c in word:
                rec.step()
                if c not in curr.children:
                    id_gen[0] += 1
                    curr.children[c] = _TNode(f"t{id_gen[0]}", c)
                curr = curr.children[c]
                path.append(curr.nid)
            curr.end = True
            words.add(word)
            emit_trie("insert", f"Inserted word {word!r}.", 2, curr.nid, path)
        elif op in ("search", "starts_with"):
            curr = root
            path = ["root"]
            ok = True
            for c in word:
                rec.step()
                if c not in curr.children:
                    ok = False
                    break
                curr = curr.children[c]
                path.append(curr.nid)
            res = ok if op == "starts_with" else (ok and curr.end)
            query_results.append({"op": op, "arg": word, "result": res})
            emit_trie("query", f"{op}({word!r}) -> {res}.", 4 if op == "search" else 5, curr.nid, path)
        elif op == "delete":
            existed = word in words
            if existed:
                words.discard(word)
                delete_word(root, word, 0)
            query_results.append({"op": "delete", "arg": word, "result": existed})
            emit_trie("delete", f"Delete {word!r}: {'removed' if existed else 'not found'}.", 6, "root", ["root"])

    return {"words": sorted(words), "query_results": query_results}


def segment_tree(rec: Recorder, config: dict):
    p = _params(config)
    arr = _num_list(p.get("values"), [1, 3, 5, 7, 9, 11], limit=16)
    mode = p.get("mode", "sum")
    if mode not in ("sum", "min", "max"):
        mode = "sum"
    raw_ops = p.get("ops")
    default_ops = [["query", 1, 3], ["update", 1, 10], ["query", 1, 3]]
    ops = raw_ops[:30] if isinstance(raw_ops, list) else default_ops
    _init_bt_start(rec, None)
    if not arr:
        _emit_bt(rec, "empty", "Empty array for segment tree.", 1, None)
        return {"array": [], "query_results": [], "mode": mode}

    n = len(arr)
    identity = 0 if mode == "sum" else (10**12 if mode == "min" else -(10**12))

    def combine(a: int, b: int) -> int:
        if mode == "sum":
            return a + b
        return min(a, b) if mode == "min" else max(a, b)

    nodes_map: dict[int, _BTNode] = {}

    def build(idx: int, seg_l: int, seg_r: int) -> _BTNode:
        rec.step()
        node = _BTNode(f"s{idx}", arr[seg_l])
        nodes_map[idx] = node
        if seg_l == seg_r:
            node.val = arr[seg_l]
        else:
            mid = (seg_l + seg_r) // 2
            node.left = build(2 * idx, seg_l, mid)
            node.right = build(2 * idx + 1, mid + 1, seg_r)
            node.val = combine(node.left.val, node.right.val)
        return node

    root = build(1, 0, n - 1)
    _emit_bt(rec, "build", f"Built {mode} segment tree over {n} elements.", 2, root, work_steps=n)

    def query(idx: int, seg_l: int, seg_r: int, ql: int, qr: int, touched: list[str]) -> int:
        rec.step()
        if qr < seg_l or ql > seg_r:
            return identity
        touched.append(nodes_map[idx].nid)
        if ql <= seg_l and seg_r <= qr:
            return nodes_map[idx].val
        mid = (seg_l + seg_r) // 2
        return combine(query(2 * idx, seg_l, mid, ql, qr, touched), query(2 * idx + 1, mid + 1, seg_r, ql, qr, touched))

    def update(idx: int, seg_l: int, seg_r: int, pos: int, val: int, touched: list[str]) -> None:
        rec.step()
        touched.append(nodes_map[idx].nid)
        if seg_l == seg_r:
            arr[pos] = val
            nodes_map[idx].val = val
            return
        mid = (seg_l + seg_r) // 2
        if pos <= mid:
            update(2 * idx, seg_l, mid, pos, val, touched)
        else:
            update(2 * idx + 1, mid + 1, seg_r, pos, val, touched)
        nodes_map[idx].val = combine(nodes_map[2 * idx].val, nodes_map[2 * idx + 1].val)

    results: list[dict] = []
    for op in ops:
        if not isinstance(op, (list, tuple)) or len(op) < 3:
            continue
        kind_op = str(op[0])
        if kind_op == "query" and _is_int(op[1]) and _is_int(op[2]):
            ql, qr = max(0, op[1]), min(n - 1, op[2])
            if ql > qr:
                results.append({"op": "query", "l": op[1], "r": op[2], "result": 0 if mode == "sum" else None})
                continue
            touched: list[str] = []
            ans = query(1, 0, n - 1, ql, qr, touched)
            results.append({"op": "query", "l": ql, "r": qr, "result": ans})
            _emit_bt(rec, "query", f"Query [{ql}, {qr}] -> {ans}.", 4, root, active_nodes=touched, extra={"query_results": list(results)}, work_steps=len(touched))
        elif kind_op == "update" and _is_int(op[1]) and _is_int(op[2]):
            pos, val = op[1], op[2]
            if 0 <= pos < n and abs(val) <= 1_000_000:
                touched = []
                update(1, 0, n - 1, pos, val, touched)
                results.append({"op": "update", "index": pos, "value": val})
                _emit_bt(rec, "update", f"Update arr[{pos}] = {val}.", 5, root, active_nodes=touched, extra={"array": list(arr)}, work_steps=len(touched))

    return {"array": list(arr), "mode": mode, "query_results": results}


def fenwick_bit(rec: Recorder, config: dict):
    p = _params(config)
    arr = _num_list(p.get("values"), [2, 1, 1, 3, 2, 3, 4, 5, 6, 7], limit=32)
    raw_ops = p.get("ops")
    default_ops = [["prefix", 5], ["range", 2, 6], ["add", 3, 6], ["prefix", 5]]
    ops = raw_ops[:30] if isinstance(raw_ops, list) else default_ops
    n = len(arr)
    bit = [0] * (n + 1)

    def items_view() -> list[dict]:
        return [{"label": f"{i}:{bit[i]}"} for i in range(1, n + 1)]

    _init_start_structure(rec, "fenwick_tree", items_view(), pointers={"size": n})
    if n == 0:
        rec.emit_structure("empty", "Empty Fenwick tree.", 1, "fenwick_tree", [], pointers={"size": 0})
        return {"bit": [], "array": [], "query_results": []}

    def bit_add(idx0: int, delta: int, msg_prefix: str) -> None:
        i = idx0 + 1
        touched: list[int] = []
        while i <= n:
            rec.step()
            bit[i] += delta
            touched.append(i - 1)
            i += i & -i
        rec.emit_structure(
            "add",
            f"{msg_prefix}: updated 1-based BIT indices {[t + 1 for t in touched]}.",
            2,
            "fenwick_tree",
            items_view(),
            pointers={"size": n},
            active_indices=touched,
            writes=len(touched),
            extra={"array": list(arr)},
        )

    for idx0, val in enumerate(arr):
        bit_add(idx0, val, f"Build idx {idx0} (+={val})")

    def bit_prefix(idx0: int) -> tuple[int, list[int]]:
        i = idx0 + 1
        s = 0
        touched: list[int] = []
        while i > 0:
            rec.step()
            s += bit[i]
            touched.append(i - 1)
            i -= i & -i
        return s, touched

    results: list[dict] = []
    for op in ops:
        if not isinstance(op, (list, tuple)) or len(op) < 2:
            continue
        kind_op = str(op[0])
        if kind_op == "add" and len(op) >= 3 and _is_int(op[1]) and _is_int(op[2]):
            idx0, delta = op[1], op[2]
            if 0 <= idx0 < n and abs(delta) <= 1_000_000:
                arr[idx0] += delta
                bit_add(idx0, delta, f"Add {delta} at index {idx0}")
                results.append({"op": "add", "index": idx0, "delta": delta})
        elif kind_op == "prefix" and _is_int(op[1]):
            idx0 = min(n - 1, max(-1, op[1]))
            ans, touched = (0, []) if idx0 < 0 else bit_prefix(idx0)
            results.append({"op": "prefix", "index": idx0, "result": ans})
            rec.emit_structure(
                "query",
                f"Prefix sum [0..{idx0}] = {ans}.",
                4,
                "fenwick_tree",
                items_view(),
                pointers={"query": idx0},
                active_indices=touched,
                comparisons=len(touched),
            )
        elif kind_op == "range" and len(op) >= 3 and _is_int(op[1]) and _is_int(op[2]):
            lo, hi = max(0, op[1]), min(n - 1, op[2])
            if lo > hi:
                ans, touched = 0, []
            else:
                sr, tr = bit_prefix(hi)
                sl, tl = (0, []) if lo == 0 else bit_prefix(lo - 1)
                ans = sr - sl
                touched = list(dict.fromkeys(tr + tl))
            results.append({"op": "range", "l": lo, "r": hi, "result": ans})
            rec.emit_structure(
                "query",
                f"Range sum [{lo}..{hi}] = {ans}.",
                5,
                "fenwick_tree",
                items_view(),
                pointers={"l": lo, "r": hi},
                active_indices=touched,
                comparisons=len(touched),
            )

    return {"bit": bit, "array": arr, "query_results": results}


def sparse_table(rec: Recorder, config: dict):
    p = _params(config)
    arr = _num_list(p.get("values"), [7, 2, 3, 0, 5, 10, 3, 12, 18], limit=32)
    mode = p.get("mode", "min")
    if mode not in ("min", "max"):
        mode = "min"
    raw_q = p.get("queries")
    queries = raw_q[:20] if isinstance(raw_q, list) else [[0, 4], [4, 7], [1, 8]]
    n = len(arr)
    headers = [f"i={i}" for i in range(n)]
    if n == 0:
        _init_start_table(rec, ["empty"], [[]], row_labels=["k=0"])
        rec.emit_table("empty", "Empty array; sparse table is empty.", 1, ["empty"], [[]], row_labels=["k=0"])
        return {"table": [], "query_results": [], "mode": mode}

    max_k = n.bit_length()
    st: list[list[int | None]] = [[None] * n for _ in range(max_k)]
    row_labels = [f"k={k} (len={1 << k})" for k in range(max_k)]
    _init_start_table(rec, headers, st, row_labels=row_labels, extra={"array": arr})

    for i in range(n):
        rec.step()
        st[0][i] = arr[i]
    rec.emit_table("init", "Fill base level k=0 (length 1 intervals).", 2, headers, st, row_labels=row_labels, active_cells=[(0, i) for i in range(n)], writes=n)

    cmp_fn = min if mode == "min" else max
    for k in range(1, max_k):
        span = 1 << k
        half = span >> 1
        updated: list[tuple[int, int]] = []
        for i in range(n - span + 1):
            rec.step()
            a, b = st[k - 1][i], st[k - 1][i + half]
            assert a is not None and b is not None
            st[k][i] = cmp_fn(a, b)
            updated.append((k, i))
        rec.emit_table(
            "build",
            f"Build level k={k} (interval length {span}).",
            3,
            headers,
            st,
            row_labels=row_labels,
            active_cells=updated,
            writes=len(updated),
            comparisons=len(updated),
        )

    results: list[dict] = []
    for pair in queries:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2 or not (_is_int(pair[0]) and _is_int(pair[1])):
            continue
        lo, hi = max(0, pair[0]), min(n - 1, pair[1])
        if lo > hi:
            results.append({"l": pair[0], "r": pair[1], "result": None})
            continue
        k = (hi - lo + 1).bit_length() - 1
        right_idx = hi - (1 << k) + 1
        a, b = st[k][lo], st[k][right_idx]
        assert a is not None and b is not None
        ans = cmp_fn(a, b)
        results.append({"l": lo, "r": hi, "result": ans})
        rec.emit_table(
            "query",
            f"RMQ[{lo}..{hi}] = {mode}(st[{k}][{lo}], st[{k}][{right_idx}]) = {ans}.",
            5,
            headers,
            st,
            row_labels=row_labels,
            active_cells=[(k, lo), (k, right_idx)],
            comparisons=1,
            extra={"query_results": list(results)},
        )

    return {"table": st, "query_results": results, "mode": mode}


def lca_binary_lifting(rec: Recorder, config: dict):
    p = _params(config)
    default_edges = [
        ["0", "1"], ["0", "2"], ["1", "3"], ["1", "4"],
        ["2", "5"], ["2", "6"], ["4", "7"], ["4", "8"],
    ]
    raw_edges = p.get("edges") if isinstance(p.get("edges"), list) else default_edges
    root = str(p.get("root", "0"))
    raw_queries = p.get("queries") if isinstance(p.get("queries"), list) else [["7", "8"], ["7", "3"], ["7", "6"]]

    adj: dict[str, list[str]] = defaultdict(list)
    node_set: list[str] = []
    seen_n: set[str] = set()

    def add_n(u: str) -> None:
        if u not in seen_n:
            seen_n.add(u)
            node_set.append(u)

    if raw_edges:
        for e in raw_edges[:64]:
            if isinstance(e, (list, tuple)) and len(e) >= 2:
                u, v = str(e[0]), str(e[1])
                add_n(u)
                add_n(v)
                adj[u].append(v)
                adj[v].append(u)
    if root not in seen_n and node_set:
        root = node_set[0]
    elif root not in seen_n and not raw_edges:
        add_n(root)

    if not node_set:
        _init_start_graph(rec, [], [], directed=True, weighted=False)
        rec.emit_graph("empty", "Empty tree.", 1, [], [])
        return {"depths": {}, "query_results": []}

    children: dict[str, list[str]] = {u: [] for u in node_set}
    depth: dict[str, int] = {root: 0}
    parent0: dict[str, str] = {root: root}
    q: deque[str] = deque([root])
    while q:
        rec.step()
        u = q.popleft()
        for v in adj[u]:
            if v not in depth:
                depth[v] = depth[u] + 1
                parent0[v] = u
                children[u].append(v)
                q.append(v)

    log = max(1, len(node_set).bit_length())
    up: dict[str, list[str]] = {u: [parent0.get(u, u)] * log for u in node_set}
    for k in range(1, log):
        for u in node_set:
            rec.step()
            up[u][k] = up[up[u][k - 1]][k - 1]

    labels = {u: f"{u}(d{depth.get(u, 0)})" for u in node_set}
    g_nodes, g_edges, positions, _ = _general_tree_layout(root, children, labels)
    _init_start_graph(rec, g_nodes, g_edges, directed=True, weighted=False, extra={"positions": positions})
    rec.emit_graph(
        "precompute",
        f"Precomputed binary lifting table (LOG={log}) rooted at {root}.",
        2,
        g_nodes,
        g_edges,
        directed=True,
        weighted=False,
        extra={"positions": positions, "depths": depth},
        work_steps=len(node_set) * log,
    )

    results: list[dict] = []
    for pair in raw_queries[:20]:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        u, v = str(pair[0]), str(pair[1])
        if u not in depth or v not in depth:
            results.append({"u": u, "v": v, "lca": None})
            continue
        orig_u, orig_v = u, v
        if depth[u] < depth[v]:
            u, v = v, u
        diff = depth[u] - depth[v]
        for k in range(log):
            rec.step()
            if (diff >> k) & 1:
                u = up[u][k]
        rec.emit_graph(
            "lift_depth",
            f"Align depths of {orig_u} and {orig_v} to depth {depth[u]} ({u}, {v}).",
            3,
            g_nodes,
            g_edges,
            directed=True,
            weighted=False,
            active_nodes=[u, v],
            extra={"positions": positions},
            work_steps=1,
        )
        if u != v:
            for k in range(log - 1, -1, -1):
                rec.step()
                if up[u][k] != up[v][k]:
                    u, v = up[u][k], up[v][k]
            lca = up[u][0]
        else:
            lca = u
        results.append({"u": orig_u, "v": orig_v, "lca": lca})
        rec.emit_graph(
            "lca",
            f"LCA({orig_u}, {orig_v}) = {lca}.",
            5,
            g_nodes,
            g_edges,
            directed=True,
            weighted=False,
            active_nodes=[lca],
            visited_nodes=[orig_u, orig_v],
            extra={"positions": positions, "query_results": list(results)},
            work_steps=log,
        )

    return {"depths": depth, "query_results": results}


# ---------------------------------------------------------------------------
# 1.4 Heaps (7)
# ---------------------------------------------------------------------------


def _heap_sift_up(heap: list[int], idx: int, is_max: bool, rec: Recorder, line: int) -> int:
    swaps = 0
    while idx > 0:
        rec.step()
        par = (idx - 1) // 2
        should_swap = (heap[idx] > heap[par]) if is_max else (heap[idx] < heap[par])
        if not should_swap:
            break
        heap[idx], heap[par] = heap[par], heap[idx]
        swaps += 1
        rec.emit_structure(
            "sift_up",
            f"Sift up: swap index {idx} ({heap[par]}) with parent {par} ({heap[idx]}).",
            line,
            "heap",
            list(heap),
            pointers={"parent": par, "child": idx},
            active_indices=[par, idx],
            writes=2,
            comparisons=1,
        )
        idx = par
    return swaps


def _heap_sift_down(heap: list[int], idx: int, n: int, is_max: bool, rec: Recorder, line: int) -> None:
    while 2 * idx + 1 < n:
        rec.step()
        left = 2 * idx + 1
        right = left + 1
        best = left
        if right < n:
            better_right = (heap[right] > heap[left]) if is_max else (heap[right] < heap[left])
            if better_right:
                best = right
        need_swap = (heap[best] > heap[idx]) if is_max else (heap[best] < heap[idx])
        if not need_swap:
            break
        heap[idx], heap[best] = heap[best], heap[idx]
        rec.emit_structure(
            "sift_down",
            f"Sift down: swap index {idx} ({heap[best]}) with child {best} ({heap[idx]}).",
            line,
            "heap",
            list(heap),
            pointers={"root": idx, "child": best},
            active_indices=[idx, best],
            writes=2,
            comparisons=2,
        )
        idx = best


def _run_heap_ops(rec: Recorder, config: dict, *, is_max: bool):
    p = _params(config)
    raw_ops = p.get("ops")
    if isinstance(raw_ops, list):
        ops = raw_ops[:40]
    else:
        ops = [["insert", 15], ["insert", 5], ["insert", 20], ["insert", 3], ["insert", 8], ["extract"], ["extract"]]
    heap: list[int] = []
    extracted: list[int | None] = []
    _init_start_structure(rec, "heap", [], pointers={"size": 0}, extra={"heap_type": "max" if is_max else "min"})

    for entry in ops:
        rec.step()
        if isinstance(entry, (list, tuple)) and entry:
            op = str(entry[0])
            arg = entry[1] if len(entry) > 1 else None
        elif _is_int(entry):
            op, arg = "insert", entry
        else:
            continue

        if op == "insert" and _is_int(arg):
            heap.append(arg)
            rec.emit_structure(
                "push",
                f"Append {arg} at index {len(heap) - 1}.",
                2,
                "heap",
                list(heap),
                pointers={"tail": len(heap) - 1},
                active_indices=[len(heap) - 1],
                writes=1,
            )
            _heap_sift_up(heap, len(heap) - 1, is_max, rec, 3)
        elif op in ("extract", "extract_min", "extract_max", "pop"):
            if not heap:
                extracted.append(None)
                rec.emit_structure("empty", "Heap is empty; extract returns None.", 4, "heap", [], pointers={"size": 0})
                continue
            top = heap[0]
            extracted.append(top)
            last = heap.pop()
            if heap:
                heap[0] = last
                rec.emit_structure("pop", f"Extract root {top}; move {last} to root.", 4, "heap", list(heap), pointers={"root": 0}, active_indices=[0], writes=1)
                _heap_sift_down(heap, 0, len(heap), is_max, rec, 5)
            else:
                rec.emit_structure("pop", f"Extract last element {top}.", 4, "heap", [], pointers={"size": 0})
        elif op in ("decrease_key", "increase_key") and len(entry) >= 3 and _is_int(entry[1]) and _is_int(entry[2]):
            idx, new_val = entry[1], entry[2]
            if 0 <= idx < len(heap):
                heap[idx] = new_val
                rec.emit_structure("update_key", f"Set heap[{idx}] = {new_val}.", 6, "heap", list(heap), active_indices=[idx], writes=1)
                _heap_sift_up(heap, idx, is_max, rec, 6)
                _heap_sift_down(heap, idx, len(heap), is_max, rec, 6)

    return {"heap": heap, "extracted": extracted, "peek": heap[0] if heap else None}


def min_heap_ops(rec: Recorder, config: dict):
    return _run_heap_ops(rec, config, is_max=False)


def max_heap_ops(rec: Recorder, config: dict):
    return _run_heap_ops(rec, config, is_max=True)


def build_heapify(rec: Recorder, config: dict):
    p = _params(config)
    heap = _num_list(p.get("values"), [15, 3, 17, 10, 84, 19, 6, 22, 9])
    mode = p.get("mode", "min")
    is_max = mode == "max"
    _init_start_structure(rec, "heap", list(heap), pointers={"n": len(heap)}, extra={"mode": "max" if is_max else "min"})
    n = len(heap)
    if n <= 1:
        rec.emit_structure("done", "Heap property trivially satisfied.", 1, "heap", list(heap), pointers={"n": n})
        return {"heap": heap, "mode": "max" if is_max else "min"}
    for i in range(n // 2 - 1, -1, -1):
        rec.step()
        rec.emit_structure("sift_start", f"Heapify subtree rooted at index {i} ({heap[i]}).", 2, "heap", list(heap), pointers={"root": i}, active_indices=[i])
        _heap_sift_down(heap, i, n, is_max, rec, 3)
    return {"heap": heap, "mode": "max" if is_max else "min"}


def kth_largest_heap(rec: Recorder, config: dict):
    p = _params(config)
    vals = _num_list(p.get("values"), [3, 2, 1, 5, 6, 4])
    k = p.get("k", 2)
    if not _is_int(k):
        k = 2
    _init_start_structure(rec, "heap", [], pointers={"k": k})
    if not vals or k < 1 or k > len(vals):
        rec.emit_structure("invalid", f"Invalid k={k} for {len(vals)} item(s).", 1, "heap", [], pointers={"k": k})
        return {"k": k, "kth_largest": None, "heap": []}
    heap: list[int] = []
    for idx, val in enumerate(vals):
        rec.step()
        if len(heap) < k:
            heap.append(val)
            rec.emit_structure("push", f"Push {val} into size-k min-heap.", 2, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[len(heap) - 1], writes=1)
            _heap_sift_up(heap, len(heap) - 1, False, rec, 2)
        elif val > heap[0]:
            old = heap[0]
            heap[0] = val
            rec.emit_structure("replace", f"{val} > min-heap root {old}: replace root.", 3, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[0], writes=1, comparisons=1)
            _heap_sift_down(heap, 0, len(heap), False, rec, 4)
        else:
            rec.emit_structure("skip", f"{val} <= min-heap root {heap[0]}: ignore.", 3, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[0], comparisons=1)
    return {"k": k, "kth_largest": heap[0], "heap": heap}


def kth_smallest_heap(rec: Recorder, config: dict):
    p = _params(config)
    vals = _num_list(p.get("values"), [7, 10, 4, 3, 20, 15])
    k = p.get("k", 3)
    if not _is_int(k):
        k = 3
    _init_start_structure(rec, "heap", [], pointers={"k": k})
    if not vals or k < 1 or k > len(vals):
        rec.emit_structure("invalid", f"Invalid k={k} for {len(vals)} item(s).", 1, "heap", [], pointers={"k": k})
        return {"k": k, "kth_smallest": None, "heap": []}
    heap: list[int] = []
    for idx, val in enumerate(vals):
        rec.step()
        if len(heap) < k:
            heap.append(val)
            rec.emit_structure("push", f"Push {val} into size-k max-heap.", 2, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[len(heap) - 1], writes=1)
            _heap_sift_up(heap, len(heap) - 1, True, rec, 2)
        elif val < heap[0]:
            old = heap[0]
            heap[0] = val
            rec.emit_structure("replace", f"{val} < max-heap root {old}: replace root.", 3, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[0], writes=1, comparisons=1)
            _heap_sift_down(heap, 0, len(heap), True, rec, 4)
        else:
            rec.emit_structure("skip", f"{val} >= max-heap root {heap[0]}: ignore.", 3, "heap", list(heap), pointers={"i": idx, "k": k}, active_indices=[0], comparisons=1)
    return {"k": k, "kth_smallest": heap[0], "heap": heap}


def merge_k_sorted(rec: Recorder, config: dict):
    p = _params(config)
    raw_lists = p.get("lists")
    if isinstance(raw_lists, list):
        lists = [_num_list(sub, [], limit=32) for sub in raw_lists[:16]]
    else:
        lists = [[1, 4, 5], [1, 3, 4], [2, 6]]

    for li, arr in enumerate(lists):
        if any(arr[i] > arr[i + 1] for i in range(len(arr) - 1)):
            raise ValueError(f"List {li} in merge_k_sorted must be sorted in ascending order.")

    _init_start_structure(rec, "heap", [], pointers={"lists": len(lists)})
    pq: list[tuple[int, int, int]] = []
    for li, arr in enumerate(lists):
        rec.step()
        if arr:
            heapq.heappush(pq, (arr[0], li, 0))
    merged: list[int] = []
    rec.emit_structure(
        "init",
        "Push head of each non-empty sorted list into min-heap.",
        2,
        "heap",
        [{"label": f"{v}(L{li})"} for v, li, _ in pq],
        pointers={"output_len": 0},
        writes=len(pq),
    )
    while pq:
        rec.step()
        val, li, ei = heapq.heappop(pq)
        merged.append(val)
        if ei + 1 < len(lists[li]):
            nxt = lists[li][ei + 1]
            heapq.heappush(pq, (nxt, li, ei + 1))
        rec.emit_structure(
            "pop",
            f"Pop minimum {val} from list {li}; merged length = {len(merged)}.",
            4,
            "heap",
            [{"label": f"{v}(L{i})"} for v, i, _ in pq],
            pointers={"last_list": li, "output_len": len(merged)},
            active_indices=[0] if pq else [],
            extra={"merged": list(merged)},
            writes=1,
            comparisons=max(1, len(pq).bit_length()),
        )
    return {"merged": merged}


def top_k_frequent(rec: Recorder, config: dict):
    p = _params(config)
    vals = _num_list(p.get("values"), [1, 1, 1, 2, 2, 3, 4, 4, 4, 4, 5])
    k = p.get("k", 2)
    if not _is_int(k):
        k = 2
    _init_start_structure(rec, "heap", [], pointers={"k": k})
    if not vals or k < 1:
        rec.emit_structure("empty", "Empty input or non-positive k.", 1, "heap", [], pointers={"k": k})
        return {"k": k, "top_k": [], "frequencies": []}

    counts = Counter(vals)
    k_eff = min(k, len(counts))
    pq: list[tuple[int, int]] = []
    for val, freq in sorted(counts.items()):
        rec.step()
        if len(pq) < k_eff:
            heapq.heappush(pq, (freq, -val))
        elif (freq, -val) > pq[0]:
            heapq.heapreplace(pq, (freq, -val))
        rec.emit_structure(
            "heap_update",
            f"Process value {val} (freq={freq}); heap tracks top {k_eff}.",
            3,
            "heap",
            [{"label": f"{-nv}:{f}"} for f, nv in pq],
            pointers={"k": k_eff},
            active_indices=[0] if pq else [],
            comparisons=1,
            writes=1,
        )
    ordered = sorted([(f, -nv) for f, nv in pq], key=lambda pair: (-pair[0], pair[1]))
    top_vals = [v for _, v in ordered]
    freq_pairs = [[v, f] for f, v in ordered]
    return {"k": k, "top_k": top_vals, "frequencies": freq_pairs}


# ---------------------------------------------------------------------------
# Graph Helpers, DSU, Flow Residual, and TSP Setup
# ---------------------------------------------------------------------------


def _graph_parts(config: dict) -> tuple[list[str], list[dict], bool, str | None, str | None, dict | None]:
    g = config.get("graph") or {}
    nodes: list[str] = list(g.get("nodes") or [])
    edges: list[dict] = list(g.get("edges") or [])
    directed: bool = bool(g.get("directed", False))
    start: str | None = g.get("start")
    goal: str | None = g.get("goal")
    positions: dict | None = g.get("positions")
    if start is None and nodes:
        start = nodes[0]
    if goal is None and nodes:
        goal = nodes[-1]
    return nodes, edges, directed, start, goal, positions


def _graph_extra(positions: dict | None, extra: dict | None = None) -> dict | None:
    out: dict = {}
    if positions:
        out["positions"] = positions
    if extra:
        out.update(extra)
    return out or None


def _build_adj(nodes: list[str], edges: list[dict], *, directed: bool) -> dict[str, list[tuple[str, float | int, int]]]:
    adj: dict[str, list[tuple[str, float | int, int]]] = {u: [] for u in nodes}
    for eid, e in enumerate(edges):
        u, v, w = e["u"], e["v"], e.get("weight", 1)
        adj[u].append((v, w, eid))
        if not directed and u != v:
            adj[v].append((u, w, eid))
    return adj


def _reconstruct_node_path(parent: dict[str, str | None], start: str | None, target: str | None) -> list[str]:
    if start is None or target is None or target not in parent:
        return []
    path: list[str] = []
    seen: set[str] = set()
    cur: str | None = target
    while cur is not None and cur not in seen:
        seen.add(cur)
        path.append(cur)
        if cur == start:
            break
        cur = parent.get(cur)
    path.reverse()
    return path if path and path[0] == start else []


def _path_edges(path: list[str]) -> list[list[str]]:
    return [[path[i], path[i + 1]] for i in range(len(path) - 1)]


class _DSU:
    """Disjoint Set Union with path compression and union by rank."""

    def __init__(self, items: list[str]):
        self.parent: dict[str, str] = {x: x for x in items}
        self.rank: dict[str, int] = {x: 0 for x in items}

    def find(self, x: str, rec: Recorder | None = None) -> str:
        root = x
        while self.parent[root] != root:
            if rec is not None:
                rec.step()
            root = self.parent[root]
        cur = x
        while self.parent[cur] != root:
            nxt = self.parent[cur]
            self.parent[cur] = root
            cur = nxt
        return root

    def union(self, a: str, b: str, rec: Recorder | None = None) -> bool:
        ra, rb = self.find(a, rec), self.find(b, rec)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


# ---------------------------------------------------------------------------
# 2.1 Graph Traversal (8)
# ---------------------------------------------------------------------------


def graph_bfs(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
        return {"start": None, "order": [], "distances": {}, "parents": {}, "path_to_goal": []}

    adj = _build_adj(nodes, edges, directed=directed)
    dist: dict[str, int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    q: deque[str] = deque([start])
    order: list[str] = []

    rec.emit_graph("init", f"Enqueue start vertex {start}.", 1, nodes, edges, directed=directed, weighted=weighted, frontier_nodes=[start], extra=_graph_extra(pos))
    while q:
        rec.step()
        u = q.popleft()
        order.append(u)
        rec.emit_graph(
            "visit",
            f"Dequeue {u} (distance={dist[u]}).",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            visited_nodes=order,
            frontier_nodes=list(q),
            extra=_graph_extra(pos, {"order": list(order)}),
            work_steps=1,
        )
        for v, _, _ in adj[u]:
            rec.step()
            if v not in dist:
                dist[v] = dist[u] + 1
                parent[v] = u
                q.append(v)
                rec.emit_graph(
                    "discover",
                    f"Discover {v} via {u} (dist={dist[v]}).",
                    5,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=weighted,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    visited_nodes=order,
                    frontier_nodes=list(q),
                    extra=_graph_extra(pos),
                    work_steps=1,
                )

    dist_json = {u: dist.get(u, "inf") for u in nodes}
    path = _reconstruct_node_path(parent, start, goal)
    return {"start": start, "order": order, "distances": dist_json, "parents": parent, "path_to_goal": path}


def graph_dfs_recursive(rec: Recorder, config: dict):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
        return {"start": None, "order": [], "tin": {}, "tout": {}, "parents": {}}

    adj = _build_adj(nodes, edges, directed=directed)
    visited: set[str] = set()
    order: list[str] = []
    tin: dict[str, int] = {}
    tout: dict[str, int] = {}
    parent: dict[str, str | None] = {start: None}
    timer = [0]

    def dfs(u: str) -> None:
        rec.step()
        visited.add(u)
        timer[0] += 1
        tin[u] = timer[0]
        order.append(u)
        rec.emit_graph(
            "enter",
            f"Enter {u} (tin={tin[u]}).",
            2,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            visited_nodes=order,
            extra=_graph_extra(pos, {"order": list(order)}),
            work_steps=1,
        )
        for v, _, _ in adj[u]:
            rec.step()
            if v not in visited:
                parent[v] = u
                rec.emit_graph(
                    "edge",
                    f"Explore tree edge ({u}, {v}).",
                    4,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=weighted,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    visited_nodes=order,
                    extra=_graph_extra(pos),
                    work_steps=1,
                )
                dfs(v)
        timer[0] += 1
        tout[u] = timer[0]

    dfs(start)
    return {"start": start, "order": order, "tin": tin, "tout": tout, "parents": parent}


def graph_dfs_iterative(rec: Recorder, config: dict):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
        return {"start": None, "order": [], "parents": {}}

    adj = _build_adj(nodes, edges, directed=directed)
    stack: list[tuple[str, str | None]] = [(start, None)]
    visited: set[str] = set()
    order: list[str] = []
    parent: dict[str, str | None] = {}

    while stack:
        rec.step()
        u, par = stack.pop()
        if u in visited:
            continue
        visited.add(u)
        parent[u] = par
        order.append(u)
        rec.emit_graph(
            "pop",
            f"Pop and visit {u}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            active_edges=[[par, u]] if par is not None else [],
            visited_nodes=order,
            frontier_nodes=[x for x, _ in stack if x not in visited],
            extra=_graph_extra(pos, {"order": list(order)}),
            work_steps=1,
        )
        for v, _, _ in reversed(adj[u]):
            rec.step()
            if v not in visited:
                stack.append((v, u))

    return {"start": start, "order": order, "parents": parent}


def connected_components(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has 0 connected components.", 1, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
        return {"count": 0, "components": [], "component_of": {}}

    adj = _build_adj(nodes, edges, directed=False)
    visited: set[str] = set()
    components: list[list[str]] = []
    comp_map: dict[str, int] = {}

    for root in nodes:
        rec.step()
        if root in visited:
            continue
        cid = len(components)
        comp: list[str] = []
        q: deque[str] = deque([root])
        visited.add(root)
        while q:
            rec.step()
            u = q.popleft()
            comp.append(u)
            comp_map[u] = cid
            for v, _, _ in adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        components.append(comp)
        rec.emit_graph(
            "component",
            f"Discovered component {cid}: {comp}.",
            4,
            nodes,
            edges,
            directed=False,
            weighted=weighted,
            active_nodes=comp,
            visited_nodes=list(comp_map.keys()),
            colors=comp_map,
            extra=_graph_extra(pos, {"components": deepcopy(components)}),
            work_steps=len(comp),
        )

    return {"count": len(components), "components": components, "component_of": comp_map}


def cycle_undirected(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has no cycles.", 1, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
        return {"has_cycle": False, "cycle": []}

    adj = _build_adj(nodes, edges, directed=False)
    visited: set[str] = set()
    parent: dict[str, str | None] = {}
    cycle: list[str] = []

    def dfs(u: str, par_eid: int) -> bool:
        nonlocal cycle
        rec.step()
        visited.add(u)
        rec.emit_graph(
            "visit",
            f"DFS at {u}.",
            2,
            nodes,
            edges,
            directed=False,
            weighted=weighted,
            active_nodes=[u],
            visited_nodes=sorted(visited),
            extra=_graph_extra(pos),
            work_steps=1,
        )
        for v, _, eid in adj[u]:
            rec.step()
            if eid == par_eid:
                continue
            if v in visited:
                path = [v]
                cur: str | None = u
                while cur is not None and cur != v:
                    path.append(cur)
                    cur = parent.get(cur)
                path.append(v)
                path.reverse()
                cycle = path
                rec.emit_graph(
                    "cycle",
                    f"Back-edge ({u}, {v}) closes cycle: {cycle}.",
                    4,
                    nodes,
                    edges,
                    directed=False,
                    weighted=weighted,
                    active_nodes=cycle,
                    active_edges=_path_edges(cycle),
                    visited_nodes=sorted(visited),
                    extra=_graph_extra(pos, {"cycle": cycle}),
                    work_steps=1,
                )
                return True
            parent[v] = u
            if dfs(v, eid):
                return True
        return False

    for root in nodes:
        if root not in visited:
            parent[root] = None
            if dfs(root, -1):
                return {"has_cycle": True, "cycle": cycle}

    rec.emit_graph("acyclic", "No cycle found in undirected graph.", 5, nodes, edges, directed=False, weighted=weighted, visited_nodes=nodes, extra=_graph_extra(pos))
    return {"has_cycle": False, "cycle": []}


def cycle_directed(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=weighted, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has no cycles.", 1, nodes, edges, directed=True, weighted=weighted, extra=_graph_extra(pos))
        return {"has_cycle": False, "cycle": []}

    adj = _build_adj(nodes, edges, directed=True)
    color: dict[str, int] = {u: 0 for u in nodes}
    stack: list[str] = []
    cycle: list[str] = []

    def dfs(u: str) -> bool:
        nonlocal cycle
        rec.step()
        color[u] = 1
        stack.append(u)
        rec.emit_graph(
            "visit",
            f"Mark {u} visiting (gray).",
            2,
            nodes,
            edges,
            directed=True,
            weighted=weighted,
            active_nodes=[u],
            frontier_nodes=[x for x, c in color.items() if c == 1],
            visited_nodes=[x for x, c in color.items() if c == 2],
            extra=_graph_extra(pos),
            work_steps=1,
        )
        for v, _, _ in adj[u]:
            rec.step()
            if color[v] == 1:
                idx = stack.index(v)
                cycle = [*stack[idx:], v]
                rec.emit_graph(
                    "cycle",
                    f"Back-edge ({u} -> {v}) detects directed cycle {cycle}.",
                    4,
                    nodes,
                    edges,
                    directed=True,
                    weighted=weighted,
                    active_nodes=cycle,
                    active_edges=_path_edges(cycle),
                    extra=_graph_extra(pos, {"cycle": cycle}),
                    work_steps=1,
                )
                return True
            if color[v] == 0 and dfs(v):
                return True
        stack.pop()
        color[u] = 2
        return False

    for u in nodes:
        if color[u] == 0 and dfs(u):
            return {"has_cycle": True, "cycle": cycle}

    rec.emit_graph("acyclic", "No directed cycle found (DAG).", 5, nodes, edges, directed=True, weighted=weighted, visited_nodes=nodes, extra=_graph_extra(pos))
    return {"has_cycle": False, "cycle": []}


def bipartite_check(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph is trivially bipartite.", 1, nodes, edges, directed=False, weighted=weighted, extra=_graph_extra(pos))
        return {"bipartite": True, "colors": {}, "partitions": [[], []], "conflict_edge": None}

    adj = _build_adj(nodes, edges, directed=False)
    colors: dict[str, int] = {}

    for root in nodes:
        rec.step()
        if root in colors:
            continue
        colors[root] = 0
        q: deque[str] = deque([root])
        rec.emit_graph("color", f"Color {root} = 0.", 2, nodes, edges, directed=False, weighted=weighted, active_nodes=[root], colors=colors, extra=_graph_extra(pos))
        while q:
            rec.step()
            u = q.popleft()
            for v, _, _ in adj[u]:
                rec.step()
                if v not in colors:
                    colors[v] = 1 - colors[u]
                    q.append(v)
                    rec.emit_graph(
                        "color",
                        f"Color neighbor {v} = {colors[v]} (opposite of {u}).",
                        4,
                        nodes,
                        edges,
                        directed=False,
                        weighted=weighted,
                        active_nodes=[v],
                        active_edges=[[u, v]],
                        visited_nodes=list(colors.keys()),
                        colors=colors,
                        extra=_graph_extra(pos),
                        work_steps=1,
                    )
                elif colors[v] == colors[u]:
                    rec.emit_graph(
                        "conflict",
                        f"Odd cycle conflict on edge ({u}, {v}): both color {colors[u]}.",
                        5,
                        nodes,
                        edges,
                        directed=False,
                        weighted=weighted,
                        active_nodes=[u, v],
                        active_edges=[[u, v]],
                        colors=colors,
                        extra=_graph_extra(pos, {"bipartite": False}),
                        work_steps=1,
                    )
                    return {"bipartite": False, "colors": colors, "partitions": [[], []], "conflict_edge": [u, v]}

    p0 = [u for u in nodes if colors.get(u) == 0]
    p1 = [u for u in nodes if colors.get(u) == 1]
    return {"bipartite": True, "colors": colors, "partitions": [p0, p1], "conflict_edge": None}


def graph_adj_matrix_bfs(rec: Recorder, config: dict):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    weighted = any(e.get("weight", 1) != 1 for e in edges)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos))
    n = len(nodes)
    if n == 0 or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos, {"matrix": []}))
        return {"start": None, "order": [], "distances": {}, "matrix": []}

    idx_of = {u: i for i, u in enumerate(nodes)}
    mat = [[0] * n for _ in range(n)]
    for e in edges:
        ui, vi = idx_of[e["u"]], idx_of[e["v"]]
        mat[ui][vi] = 1
        if not directed:
            mat[vi][ui] = 1

    rec.emit_graph("matrix", f"Built {n}x{n} adjacency matrix.", 2, nodes, edges, directed=directed, weighted=weighted, extra=_graph_extra(pos, {"matrix": mat}))
    dist: dict[str, int] = {start: 0}
    q: deque[str] = deque([start])
    order: list[str] = []
    while q:
        rec.step()
        u = q.popleft()
        ui = idx_of[u]
        order.append(u)
        rec.emit_graph(
            "scan_row",
            f"Dequeue {u} and scan matrix row {ui}.",
            4,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            visited_nodes=order,
            frontier_nodes=list(q),
            extra=_graph_extra(pos, {"matrix_row": mat[ui], "order": list(order)}),
            work_steps=n,
        )
        for vi, has_edge in enumerate(mat[ui]):
            rec.step()
            if has_edge:
                v = nodes[vi]
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)

    dist_json = {u: dist.get(u, "inf") for u in nodes}
    return {"start": start, "order": order, "distances": dist_json, "matrix": mat}


# ---------------------------------------------------------------------------
# 2.2 Shortest Path (6)
# ---------------------------------------------------------------------------


def dijkstra(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    for e in edges:
        if e.get("weight", 1) < 0:
            raise ValueError("Dijkstra requires non-negative edge weights; use Bellman-Ford for negative weights.")
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"start": None, "goal": None, "distances": {}, "parents": {}, "path_to_goal": [], "goal_distance": "inf"}

    adj = _build_adj(nodes, edges, directed=directed)
    dist: dict[str, float | int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    settled: set[str] = set()
    pq: list[tuple[float | int, str]] = [(0, start)]

    while pq:
        rec.step()
        d, u = heapq.heappop(pq)
        if u in settled:
            continue
        settled.add(u)
        rec.emit_graph(
            "settle",
            f"Settle {u} with shortest distance {_clean_num(d)}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=[u],
            visited_nodes=sorted(settled),
            frontier_nodes=[x for _, x in pq if x not in settled],
            extra=_graph_extra(pos, {"distances": {k: _json_dist(dist.get(k)) for k in nodes}}),
            work_steps=1,
        )
        for v, w, _ in adj[u]:
            rec.step()
            nd = d + w
            if v not in dist or nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))
                rec.emit_graph(
                    "relax",
                    f"Relax ({u}, {v}): dist[{v}] = {_clean_num(nd)}.",
                    5,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=True,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    visited_nodes=sorted(settled),
                    frontier_nodes=[x for _, x in pq if x not in settled],
                    extra=_graph_extra(pos),
                    work_steps=1,
                )

    dist_json = {k: _json_dist(dist.get(k)) for k in nodes}
    path = _reconstruct_node_path(parent, start, goal)
    if path:
        rec.emit_graph(
            "path",
            f"Shortest path {start} -> {goal}: {path} (cost {dist_json.get(goal)}).",
            6,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=path,
            active_edges=_path_edges(path),
            visited_nodes=sorted(settled),
            extra=_graph_extra(pos, {"distances": dist_json}),
        )
    return {
        "start": start,
        "goal": goal,
        "distances": dist_json,
        "parents": parent,
        "path_to_goal": path,
        "goal_distance": dist_json.get(goal, "inf") if goal is not None else "inf",
    }


def bellman_ford(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"start": None, "has_negative_cycle": False, "negative_cycle": [], "distances": {}, "parents": {}, "path_to_goal": []}

    relax_edges: list[tuple[str, str, float | int]] = []
    for e in edges:
        w = e.get("weight", 1)
        relax_edges.append((e["u"], e["v"], w))
        if not directed and e["u"] != e["v"]:
            relax_edges.append((e["v"], e["u"], w))

    dist: dict[str, float | int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    n = len(nodes)
    neg_eps = 1e-12

    for rnd in range(1, n):
        changed = False
        for u, v, w in relax_edges:
            rec.step()
            if u in dist and (v not in dist or dist[u] + w < dist[v] - neg_eps):
                dist[v] = dist[u] + w
                parent[v] = u
                changed = True
                rec.emit_graph(
                    "relax",
                    f"Round {rnd}: relax ({u}, {v}) because {_clean_num(dist[u])} + {_clean_num(w)} improves dist[{v}] to {_clean_num(dist[u] + w)}.",
                    3,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=True,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    extra=_graph_extra(pos, {"round": rnd, "distances": {k: _json_dist(dist.get(k)) for k in nodes}}),
                    work_steps=1,
                )
        if not changed:
            break

    neg_cycle: list[str] = []
    for u, v, w in relax_edges:
        rec.step()
        if u in dist and (v not in dist or dist[u] + w < dist[v] - neg_eps):
            parent[v] = u
            x: str | None = v
            for _ in range(n):
                assert x is not None
                x = parent.get(x)
            assert x is not None
            cyc = [x]
            cur = parent.get(x)
            while cur is not None and cur != x and len(cyc) <= n:
                cyc.append(cur)
                cur = parent.get(cur)
            cyc.append(x)
            cyc.reverse()
            neg_cycle = cyc
            rec.emit_graph(
                "negative_cycle",
                f"Negative-weight cycle detected: {neg_cycle}.",
                5,
                nodes,
                edges,
                directed=directed,
                weighted=True,
                active_nodes=neg_cycle,
                active_edges=_path_edges(neg_cycle),
                extra=_graph_extra(pos, {"negative_cycle": neg_cycle}),
                work_steps=1,
            )
            return {
                "start": start,
                "has_negative_cycle": True,
                "negative_cycle": neg_cycle,
                "distances": {},
                "parents": {},
                "path_to_goal": [],
            }

    dist_json = {k: _json_dist(dist.get(k)) for k in nodes}
    path = _reconstruct_node_path(parent, start, goal)
    return {
        "start": start,
        "has_negative_cycle": False,
        "negative_cycle": [],
        "distances": dist_json,
        "parents": parent,
        "path_to_goal": path,
    }


def floyd_warshall(rec: Recorder, config: dict):
    nodes, edges, directed, _, _, _ = _graph_parts(config)
    n = len(nodes)
    if n == 0:
        _init_start_table(rec, ["empty"], [[]], row_labels=["-"])
        rec.emit_table("empty", "Empty graph.", 1, ["empty"], [[]], row_labels=["-"])
        return {"nodes": [], "matrix": [], "has_negative_cycle": False}

    idx = {u: i for i, u in enumerate(nodes)}
    dist: list[list[float | int | None]] = [[None] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0
    for e in edges:
        ui, vi = idx[e["u"]], idx[e["v"]]
        w = e.get("weight", 1)
        cur = dist[ui][vi]
        if cur is None or w < cur:
            dist[ui][vi] = w
        if not directed:
            cur_r = dist[vi][ui]
            if cur_r is None or w < cur_r:
                dist[vi][ui] = w

    def rows_json() -> list[list]:
        return [[_json_dist(dist[r][c]) for c in range(n)] for r in range(n)]

    _init_start_table(rec, nodes, rows_json(), row_labels=nodes)
    rec.emit_table("init", "Initialized direct-edge distance matrix.", 1, nodes, rows_json(), row_labels=nodes, writes=n * n)

    neg_eps = 1e-12
    for k in range(n):
        updated: list[tuple[int, int]] = []
        for i in range(n):
            dik = dist[i][k]
            if dik is None:
                continue
            for j in range(n):
                rec.step()
                dkj = dist[k][j]
                if dkj is None:
                    continue
                cand = dik + dkj
                dij = dist[i][j]
                if dij is None or cand < dij - neg_eps:
                    dist[i][j] = cand
                    updated.append((i, j))
        rec.emit_table(
            "pivot",
            f"Allow intermediate vertex {nodes[k]} (updated {len(updated)} cell(s)).",
            4,
            nodes,
            rows_json(),
            row_labels=nodes,
            active_cells=updated,
            writes=len(updated),
            comparisons=n * n,
            extra={"pivot": nodes[k]},
        )

    has_neg = any(dist[i][i] is not None and dist[i][i] < -neg_eps for i in range(n))
    return {"nodes": nodes, "matrix": rows_json(), "has_negative_cycle": has_neg}


def johnson_apsp(rec: Recorder, config: dict):
    nodes, edges, directed, _, _, _ = _graph_parts(config)
    n = len(nodes)
    if n == 0:
        _init_start_table(rec, ["empty"], [[]], row_labels=["-"])
        rec.emit_table("empty", "Empty graph.", 1, ["empty"], [[]], row_labels=["-"])
        return {"nodes": [], "potentials": {}, "matrix": [], "has_negative_cycle": False}

    idx = {u: i for i, u in enumerate(nodes)}
    edge_list: list[tuple[int, int, float | int]] = []
    for e in edges:
        ui, vi, w = idx[e["u"]], idx[e["v"]], e.get("weight", 1)
        edge_list.append((ui, vi, w))
        if not directed and ui != vi:
            edge_list.append((vi, ui, w))

    eps = 1e-12
    h: list[float | int] = [0] * n
    for _ in range(n - 1):
        changed = False
        for ui, vi, w in edge_list:
            rec.step()
            if h[ui] + w < h[vi] - eps:
                h[vi] = h[ui] + w
                changed = True
        if not changed:
            break
    _init_start_table(rec, nodes, [[None] * n for _ in range(n)], row_labels=nodes)
    for ui, vi, w in edge_list:
        rec.step()
        if h[ui] + w < h[vi] - eps:
            rec.emit_table("negative_cycle", "Negative cycle detected by Bellman-Ford potentials; Johnson reweighting cannot yield non-negative edges.", 2, nodes, [["neg_cycle"] * n for _ in range(n)], row_labels=nodes)
            return {"nodes": nodes, "potentials": {}, "matrix": [], "has_negative_cycle": True}

    pot_map = {nodes[i]: _clean_num(0 if abs(h[i]) <= eps else h[i]) for i in range(n)}
    adj_rw: list[list[tuple[int, float | int]]] = [[] for _ in range(n)]
    for ui, vi, w in edge_list:
        adj_rw[ui].append((vi, max(0, w + h[ui] - h[vi])))

    mat: list[list[float | int | None]] = [[None] * n for _ in range(n)]

    def rows_json() -> list[list]:
        return [[_json_dist(mat[r][c]) for c in range(n)] for r in range(n)]

    rec.emit_table("reweight", "Computed Johnson potentials h[v] so every edge weight w + h[u] - h[v] >= 0 for Dijkstra.", 3, nodes, rows_json(), row_labels=nodes, extra={"potentials": pot_map})

    for s in range(n):
        d_rw: list[float | int | None] = [None] * n
        d_rw[s] = 0
        pq: list[tuple[float | int, int]] = [(0, s)]
        done: list[bool] = [False] * n
        while pq:
            rec.step()
            du, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True
            for v, w_rw in adj_rw[u]:
                nd = du + w_rw
                dv = d_rw[v]
                if dv is None or nd < dv:
                    d_rw[v] = nd
                    heapq.heappush(pq, (nd, v))
        updated_cells: list[tuple[int, int]] = []
        for t in range(n):
            if d_rw[t] is not None:
                mat[s][t] = d_rw[t] - h[s] + h[t]
                updated_cells.append((s, t))
        rec.emit_table(
            "dijkstra_row",
            f"Run Dijkstra from {nodes[s]} and restore original path distances.",
            5,
            nodes,
            rows_json(),
            row_labels=nodes,
            active_cells=updated_cells,
            writes=len(updated_cells),
            comparisons=n,
            extra={"potentials": pot_map},
        )

    return {"nodes": nodes, "potentials": pot_map, "matrix": rows_json(), "has_negative_cycle": False}


def dag_shortest_path(rec: Recorder, config: dict):
    nodes, edges, _, start, goal, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=True, weighted=True, extra=_graph_extra(pos))
        return {"is_dag": True, "topo_order": [], "start": None, "distances": {}, "parents": {}, "path_to_goal": []}

    adj = _build_adj(nodes, edges, directed=True)
    indeg = {u: 0 for u in nodes}
    for e in edges:
        indeg[e["v"]] += 1
    q: deque[str] = deque([u for u in nodes if indeg[u] == 0])
    topo: list[str] = []
    while q:
        rec.step()
        u = q.popleft()
        topo.append(u)
        for v, _, _ in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    if len(topo) != len(nodes):
        rec.emit_graph("cycle", "Graph contains a cycle; not a DAG.", 2, nodes, edges, directed=True, weighted=True, extra=_graph_extra(pos, {"is_dag": False}))
        return {"is_dag": False, "topo_order": [], "start": start, "distances": {}, "parents": {}, "path_to_goal": []}

    dist: dict[str, float | int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    visited: list[str] = []
    for u in topo:
        rec.step()
        visited.append(u)
        if u not in dist:
            continue
        for v, w, _ in adj[u]:
            rec.step()
            nd = dist[u] + w
            if v not in dist or nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                rec.emit_graph(
                    "relax",
                    f"Topo-relax ({u} -> {v}): dist[{v}] = {_clean_num(nd)}.",
                    4,
                    nodes,
                    edges,
                    directed=True,
                    weighted=True,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    visited_nodes=visited,
                    extra=_graph_extra(pos, {"topo_order": topo}),
                    work_steps=1,
                )

    dist_json = {k: _json_dist(dist.get(k)) for k in nodes}
    path = _reconstruct_node_path(parent, start, goal)
    return {"is_dag": True, "topo_order": topo, "start": start, "distances": dist_json, "parents": parent, "path_to_goal": path}


def unweighted_shortest_path(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
    if not nodes or start is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"start": None, "goal": None, "distances": {}, "path_to_goal": [], "parents": {}}

    adj = _build_adj(nodes, edges, directed=directed)
    dist: dict[str, int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    q: deque[str] = deque([start])
    visited: list[str] = []

    while q:
        rec.step()
        u = q.popleft()
        visited.append(u)
        rec.emit_graph(
            "expand",
            f"Visit {u} at hop distance {dist[u]}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=False,
            active_nodes=[u],
            visited_nodes=visited,
            frontier_nodes=list(q),
            extra=_graph_extra(pos),
            work_steps=1,
        )
        for v, _, _ in adj[u]:
            rec.step()
            if v not in dist:
                dist[v] = dist[u] + 1
                parent[v] = u
                q.append(v)

    dist_json = {k: dist.get(k, "inf") for k in nodes}
    path = _reconstruct_node_path(parent, start, goal)
    if path:
        rec.emit_graph(
            "path",
            f"Shortest hop path {start} -> {goal}: {path} ({len(path) - 1} hop(s)).",
            5,
            nodes,
            edges,
            directed=directed,
            weighted=False,
            active_nodes=path,
            active_edges=_path_edges(path),
            visited_nodes=visited,
            extra=_graph_extra(pos, {"distances": dist_json}),
        )
    return {"start": start, "goal": goal, "distances": dist_json, "path_to_goal": path, "parents": parent}


# ---------------------------------------------------------------------------
# 2.3 Minimum Spanning Tree (3)
# ---------------------------------------------------------------------------


def prim_mst(rec: Recorder, config: dict):
    nodes, edges, _, start, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
        return {"mst_edges": [], "total_weight": 0, "is_connected": True}

    adj = _build_adj(nodes, edges, directed=False)
    visited: set[str] = set()
    mst_edges: list[dict] = []
    mst_pairs: list[list[str]] = []
    total_w: float | int = 0
    order_roots = ([start] if start in nodes else []) + [u for u in nodes if u != start]
    components = 0

    for root in order_roots:
        if root in visited:
            continue
        components += 1
        pq: list[tuple[float | int, int, str, str | None]] = [(0, -1, root, None)]
        while pq:
            rec.step()
            w, _, u, par = heapq.heappop(pq)
            if u in visited:
                continue
            visited.add(u)
            if par is not None:
                mst_edges.append({"u": par, "v": u, "weight": w})
                mst_pairs.append([par, u])
                total_w += w
                rec.emit_graph(
                    "add_edge",
                    f"Add MST edge ({par}, {u}) weight={_clean_num(w)} (total={_clean_num(total_w)}).",
                    4,
                    nodes,
                    edges,
                    directed=False,
                    weighted=True,
                    active_nodes=[par, u],
                    active_edges=mst_pairs,
                    visited_nodes=sorted(visited),
                    extra=_graph_extra(pos, {"total_weight": _clean_num(total_w)}),
                    work_steps=1,
                )
            for v, vw, eid in adj[u]:
                rec.step()
                if v not in visited and u != v:
                    heapq.heappush(pq, (vw, eid, v, u))

    if len(nodes) == 1:
        rec.emit_graph("single", f"Single node {nodes[0]}; MST weight 0.", 1, nodes, edges, directed=False, weighted=True, visited_nodes=nodes, extra=_graph_extra(pos))
    return {"mst_edges": mst_edges, "total_weight": _clean_num(total_w), "is_connected": components <= 1}


def kruskal_mst(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
        return {"mst_edges": [], "total_weight": 0, "is_connected": True}

    sorted_edges = sorted(
        [(e.get("weight", 1), idx, e["u"], e["v"]) for idx, e in enumerate(edges) if e["u"] != e["v"]]
    )
    dsu = _DSU(nodes)
    mst_edges: list[dict] = []
    mst_pairs: list[list[str]] = []
    total_w: float | int = 0

    for w, _, u, v in sorted_edges:
        rec.step()
        if dsu.union(u, v, rec):
            mst_edges.append({"u": u, "v": v, "weight": w})
            mst_pairs.append([u, v])
            total_w += w
            rec.emit_graph(
                "accept",
                f"Accept edge ({u}, {v}) weight={_clean_num(w)} (total={_clean_num(total_w)}).",
                4,
                nodes,
                edges,
                directed=False,
                weighted=True,
                active_nodes=[u, v],
                active_edges=mst_pairs,
                extra=_graph_extra(pos, {"total_weight": _clean_num(total_w)}),
                work_steps=1,
            )
            if len(mst_edges) == len(nodes) - 1:
                break
        else:
            rec.emit_graph(
                "skip",
                f"Skip edge ({u}, {v}) weight={_clean_num(w)}: forms a cycle.",
                3,
                nodes,
                edges,
                directed=False,
                weighted=True,
                active_nodes=[u, v],
                active_edges=mst_pairs,
                extra=_graph_extra(pos, {"total_weight": _clean_num(total_w)}),
                work_steps=1,
            )

    if len(nodes) == 1 or not sorted_edges:
        rec.emit_graph("done", f"Kruskal complete with total weight {_clean_num(total_w)}.", 5, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
    is_conn = len({dsu.find(u) for u in nodes}) <= 1
    return {"mst_edges": mst_edges, "total_weight": _clean_num(total_w), "is_connected": is_conn}


def boruvka_mst(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
        return {"mst_edges": [], "total_weight": 0, "is_connected": True}

    idx_of = {u: i for i, u in enumerate(nodes)}
    cand_edges = [(e.get("weight", 1), idx, e["u"], e["v"]) for idx, e in enumerate(edges) if e["u"] != e["v"]]
    dsu = _DSU(nodes)
    mst_edges: list[dict] = []
    mst_pairs: list[list[str]] = []
    total_w: float | int = 0
    phase = 0

    while True:
        rec.step()
        cheapest: dict[str, tuple[tuple[float | int, int, int, int], str, str, float | int]] = {}
        for w, eid, u, v in cand_edges:
            rec.step()
            ru, rv = dsu.find(u), dsu.find(v)
            if ru == rv:
                continue
            key = (w, min(idx_of[u], idx_of[v]), max(idx_of[u], idx_of[v]), eid)
            if ru not in cheapest or key < cheapest[ru][0]:
                cheapest[ru] = (key, u, v, w)
            if rv not in cheapest or key < cheapest[rv][0]:
                cheapest[rv] = (key, u, v, w)
        if not cheapest:
            break
        phase += 1
        added_this_phase = 0
        phase_nodes: set[str] = set()
        for _, u, v, w in cheapest.values():
            rec.step()
            if dsu.union(u, v):
                mst_edges.append({"u": u, "v": v, "weight": w})
                mst_pairs.append([u, v])
                phase_nodes.update((u, v))
                total_w += w
                added_this_phase += 1
        rec.emit_graph(
            "phase",
            f"Boruvka phase {phase}: merged {added_this_phase} edge(s), total={_clean_num(total_w)}.",
            4,
            nodes,
            edges,
            directed=False,
            weighted=True,
            active_nodes=sorted(phase_nodes),
            visited_nodes=sorted({pt for pair in mst_pairs for pt in pair}),
            active_edges=mst_pairs,
            extra=_graph_extra(pos, {"phase": phase, "total_weight": _clean_num(total_w)}),
            work_steps=max(1, added_this_phase),
        )
        if added_this_phase == 0:
            break

    if phase == 0:
        rec.emit_graph("done", f"Boruvka complete with weight {_clean_num(total_w)}.", 5, nodes, edges, directed=False, weighted=True, extra=_graph_extra(pos))
    is_conn = len({dsu.find(u) for u in nodes}) <= 1
    return {"mst_edges": mst_edges, "total_weight": _clean_num(total_w), "is_connected": is_conn}


# ---------------------------------------------------------------------------
# 2.4 Advanced Graph (15)
# ---------------------------------------------------------------------------


def topological_sort_dfs(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty DAG.", 1, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
        return {"is_dag": True, "order": [], "cycle": []}

    adj = _build_adj(nodes, edges, directed=True)
    color: dict[str, int] = {u: 0 for u in nodes}
    post: list[str] = []
    stack: list[str] = []
    cycle: list[str] = []

    def dfs(u: str) -> bool:
        nonlocal cycle
        rec.step()
        color[u] = 1
        stack.append(u)
        for v, _, _ in adj[u]:
            rec.step()
            if color[v] == 1:
                idx = stack.index(v)
                cycle = [*stack[idx:], v]
                return True
            if color[v] == 0 and dfs(v):
                return True
        stack.pop()
        color[u] = 2
        post.append(u)
        rec.emit_graph(
            "finish",
            f"Finish {u}; prepend to topological order.",
            4,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[u],
            visited_nodes=list(reversed(post)),
            extra=_graph_extra(pos, {"partial_order": list(reversed(post))}),
            work_steps=1,
        )
        return False

    for u in nodes:
        if color[u] == 0 and dfs(u):
            rec.emit_graph("cycle", f"Cycle found: {cycle}; no topological sort.", 3, nodes, edges, directed=True, weighted=False, active_nodes=cycle, active_edges=_path_edges(cycle), extra=_graph_extra(pos))
            return {"is_dag": False, "order": [], "cycle": cycle}

    order = list(reversed(post))
    return {"is_dag": True, "order": order, "cycle": []}


def kahn_toposort(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty DAG.", 1, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
        return {"is_dag": True, "order": [], "remaining": []}

    adj = _build_adj(nodes, edges, directed=True)
    indeg = {u: 0 for u in nodes}
    for e in edges:
        indeg[e["v"]] += 1
    q: deque[str] = deque([u for u in nodes if indeg[u] == 0])
    order: list[str] = []

    rec.emit_graph("init", f"Zero-indegree queue: {list(q)}.", 2, nodes, edges, directed=True, weighted=False, frontier_nodes=list(q), extra=_graph_extra(pos, {"indegree": dict(indeg)}))
    while q:
        rec.step()
        u = q.popleft()
        order.append(u)
        for v, _, _ in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
        rec.emit_graph(
            "emit",
            f"Pop {u} into topological order: {order}.",
            4,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[u],
            visited_nodes=order,
            frontier_nodes=list(q),
            extra=_graph_extra(pos, {"order": list(order), "indegree": dict(indeg)}),
            work_steps=1,
        )

    remaining = [u for u in nodes if u not in order]
    is_dag = len(order) == len(nodes)
    if not is_dag:
        rec.emit_graph("cycle", f"Cycle prevents ordering {remaining}.", 5, nodes, edges, directed=True, weighted=False, active_nodes=remaining, visited_nodes=order, extra=_graph_extra(pos))
    return {"is_dag": is_dag, "order": order if is_dag else [], "remaining": remaining}


def kosaraju_scc(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has 0 SCCs.", 1, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
        return {"count": 0, "sccs": [], "component_of": {}}

    adj = _build_adj(nodes, edges, directed=True)
    rev_adj: dict[str, list[str]] = {u: [] for u in nodes}
    for e in edges:
        rev_adj[e["v"]].append(e["u"])

    visited: set[str] = set()
    finish: list[str] = []

    def dfs1(u: str) -> None:
        rec.step()
        visited.add(u)
        for v, _, _ in adj[u]:
            if v not in visited:
                dfs1(v)
        finish.append(u)

    for u in nodes:
        if u not in visited:
            dfs1(u)

    rec.emit_graph("pass1", f"Pass 1 finish stack: {finish}. Popping in reverse order on G^T isolates source SCCs without leaking across inter-SCC edges.", 2, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos, {"finish_order": list(finish)}), work_steps=len(nodes))

    visited2: set[str] = set()
    sccs: list[list[str]] = []
    comp_map: dict[str, int] = {}

    def dfs2(u: str, comp: list[str]) -> None:
        rec.step()
        visited2.add(u)
        comp.append(u)
        for v in rev_adj[u]:
            if v not in visited2:
                dfs2(v, comp)

    for u in reversed(finish):
        rec.step()
        if u not in visited2:
            comp: list[str] = []
            dfs2(u, comp)
            cid = len(sccs)
            sccs.append(comp)
            for node in comp:
                comp_map[node] = cid
            rec.emit_graph(
                "scc",
                f"Kosaraju SCC #{cid}: {comp}.",
                5,
                nodes,
                edges,
                directed=True,
                weighted=False,
                active_nodes=comp,
                visited_nodes=list(comp_map.keys()),
                colors=comp_map,
                extra=_graph_extra(pos, {"sccs": deepcopy(sccs)}),
                work_steps=len(comp),
            )

    return {"count": len(sccs), "sccs": sccs, "component_of": comp_map}


def tarjan_scc(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has 0 SCCs.", 1, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
        return {"count": 0, "sccs": [], "component_of": {}}

    adj = _build_adj(nodes, edges, directed=True)
    index_counter = [0]
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    sccs: list[list[str]] = []
    comp_map: dict[str, int] = {}

    def strongconnect(u: str) -> None:
        rec.step()
        indices[u] = lowlink[u] = index_counter[0]
        index_counter[0] += 1
        stack.append(u)
        on_stack.add(u)
        rec.emit_graph(
            "visit",
            f"Visit {u}: disc={indices[u]}, low={lowlink[u]}.",
            2,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[u],
            frontier_nodes=list(stack),
            colors=comp_map or None,
            extra=_graph_extra(pos),
            work_steps=1,
        )
        for v, _, _ in adj[u]:
            rec.step()
            if v not in indices:
                strongconnect(v)
                lowlink[u] = min(lowlink[u], lowlink[v])
            elif v in on_stack:
                lowlink[u] = min(lowlink[u], indices[v])

        if lowlink[u] == indices[u]:
            comp: list[str] = []
            cid = len(sccs)
            while True:
                w = stack.pop()
                on_stack.discard(w)
                comp.append(w)
                comp_map[w] = cid
                if w == u:
                    break
            sccs.append(comp)
            rec.emit_graph(
                "scc",
                f"Tarjan SCC #{cid} rooted at {u}: {comp} (popped because low[{u}] == disc[{u}], proving no ancestor reachability).",
                5,
                nodes,
                edges,
                directed=True,
                weighted=False,
                active_nodes=comp,
                visited_nodes=list(comp_map.keys()),
                colors=comp_map,
                extra=_graph_extra(pos, {"sccs": deepcopy(sccs)}),
                work_steps=len(comp),
            )

    for u in nodes:
        if u not in indices:
            strongconnect(u)

    return {"count": len(sccs), "sccs": sccs, "component_of": comp_map}


def bridges_tarjan(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has 0 bridges.", 1, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
        return {"bridges": [], "count": 0}

    adj = _build_adj(nodes, edges, directed=False)
    disc: dict[str, int] = {}
    low: dict[str, int] = {}
    timer = [0]
    bridges: list[list[str]] = []

    def dfs(u: str, par_eid: int) -> None:
        rec.step()
        timer[0] += 1
        disc[u] = low[u] = timer[0]
        for v, _, eid in adj[u]:
            rec.step()
            if eid == par_eid or u == v:
                continue
            if v not in disc:
                dfs(v, eid)
                low[u] = min(low[u], low[v])
                if low[v] > disc[u]:
                    bridges.append([u, v])
                    rec.emit_graph(
                        "bridge",
                        f"Bridge found: ({u}, {v}) since low[{v}]={low[v]} > disc[{u}]={disc[u]}.",
                        4,
                        nodes,
                        edges,
                        directed=False,
                        weighted=False,
                        active_nodes=[u, v],
                        active_edges=bridges,
                        visited_nodes=list(disc.keys()),
                        extra=_graph_extra(pos, {"bridges": deepcopy(bridges)}),
                        work_steps=1,
                    )
            else:
                low[u] = min(low[u], disc[v])

    for u in nodes:
        if u not in disc:
            dfs(u, -1)

    if not bridges:
        rec.emit_graph("no_bridges", "Graph has no bridges (2-edge-connected components).", 5, nodes, edges, directed=False, weighted=False, visited_nodes=nodes, extra=_graph_extra(pos))
    return {"bridges": bridges, "count": len(bridges)}


def articulation_points(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph has 0 articulation points.", 1, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
        return {"articulation_points": [], "count": 0}

    adj = _build_adj(nodes, edges, directed=False)
    disc: dict[str, int] = {}
    low: dict[str, int] = {}
    timer = [0]
    aps: set[str] = set()

    def dfs(u: str, par_eid: int, is_root: bool) -> None:
        rec.step()
        timer[0] += 1
        disc[u] = low[u] = timer[0]
        children = 0
        for v, _, eid in adj[u]:
            rec.step()
            if eid == par_eid or u == v:
                continue
            if v not in disc:
                children += 1
                dfs(v, eid, False)
                low[u] = min(low[u], low[v])
                if not is_root and low[v] >= disc[u]:
                    aps.add(u)
                    rec.emit_graph(
                        "cut_vertex",
                        f"Articulation point {u}: child {v} has low={low[v]} >= disc={disc[u]}.",
                        4,
                        nodes,
                        edges,
                        directed=False,
                        weighted=False,
                        active_nodes=sorted(aps),
                        visited_nodes=list(disc.keys()),
                        extra=_graph_extra(pos, {"articulation_points": sorted(aps)}),
                        work_steps=1,
                    )
            else:
                low[u] = min(low[u], disc[v])
        if is_root and children >= 2:
            aps.add(u)
            rec.emit_graph(
                "cut_vertex",
                f"DFS root {u} has {children} children -> articulation point.",
                5,
                nodes,
                edges,
                directed=False,
                weighted=False,
                active_nodes=sorted(aps),
                visited_nodes=list(disc.keys()),
                extra=_graph_extra(pos, {"articulation_points": sorted(aps)}),
                work_steps=1,
            )

    for u in nodes:
        if u not in disc:
            dfs(u, -1, True)

    sorted_aps = [u for u in nodes if u in aps]
    if not sorted_aps:
        rec.emit_graph("none", "No articulation points found (biconnected).", 5, nodes, edges, directed=False, weighted=False, visited_nodes=nodes, extra=_graph_extra(pos))
    return {"articulation_points": sorted_aps, "count": len(sorted_aps)}


def hierholzer_eulerian(rec: Recorder, config: dict):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"exists": True, "is_circuit": True, "trail": []}
    if not edges:
        trail = [start] if start else [nodes[0]]
        rec.emit_graph("trivial", "No edges; trivial Eulerian circuit.", 1, nodes, edges, directed=directed, weighted=False, active_nodes=trail, extra=_graph_extra(pos))
        return {"exists": True, "is_circuit": True, "trail": trail}

    # Check weak connectivity of vertices incident to at least one edge
    und_adj: dict[str, list[str]] = {u: [] for u in nodes}
    in_deg: dict[str, int] = {u: 0 for u in nodes}
    out_deg: dict[str, int] = {u: 0 for u in nodes}
    deg: dict[str, int] = {u: 0 for u in nodes}
    active_verts: list[str] = []
    for e in edges:
        u, v = e["u"], e["v"]
        und_adj[u].append(v)
        und_adj[v].append(u)
        out_deg[u] += 1
        in_deg[v] += 1
        deg[u] += 1
        deg[v] += 1
    for u in nodes:
        if und_adj[u]:
            active_verts.append(u)

    seen: set[str] = {active_verts[0]}
    q: deque[str] = deque([active_verts[0]])
    while q:
        rec.step()
        cur = q.popleft()
        for nxt in und_adj[cur]:
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
    if len(seen) != len(active_verts):
        rec.emit_graph("disconnected", "Edges belong to multiple disconnected components; no Eulerian trail.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"exists": False, "is_circuit": False, "trail": []}

    start_v = start if (start and deg[start] > 0) else active_verts[0]
    is_circuit = True
    if directed:
        plus_one = [u for u in active_verts if out_deg[u] - in_deg[u] == 1]
        minus_one = [u for u in active_verts if in_deg[u] - out_deg[u] == 1]
        bad = [u for u in active_verts if abs(out_deg[u] - in_deg[u]) > 1]
        if bad or len(plus_one) > 1 or len(minus_one) > 1 or len(plus_one) != len(minus_one):
            rec.emit_graph("invalid_degree", "Directed in/out-degree conditions fail for Eulerian trail.", 1, nodes, edges, directed=True, weighted=False, extra=_graph_extra(pos))
            return {"exists": False, "is_circuit": False, "trail": []}
        if plus_one:
            start_v = plus_one[0]
            is_circuit = False
    else:
        odd = [u for u in active_verts if deg[u] % 2 == 1]
        if len(odd) not in (0, 2):
            rec.emit_graph("invalid_degree", f"{len(odd)} odd-degree vertices; need 0 or 2 for Eulerian trail.", 1, nodes, edges, directed=False, weighted=False, active_nodes=odd, extra=_graph_extra(pos))
            return {"exists": False, "is_circuit": False, "trail": []}
        if len(odd) == 2:
            start_v = start if start in odd else odd[0]
            is_circuit = False

    adj = _build_adj(nodes, edges, directed=directed)
    used_edge = [False] * len(edges)
    ptr: dict[str, int] = {u: 0 for u in nodes}
    stack: list[str] = [start_v]
    circuit: list[str] = []

    while stack:
        rec.step()
        u = stack[-1]
        lst = adj[u]
        while ptr[u] < len(lst) and used_edge[lst[ptr[u]][2]]:
            ptr[u] += 1
        if ptr[u] < len(lst):
            v, _, eid = lst[ptr[u]]
            ptr[u] += 1
            used_edge[eid] = True
            stack.append(v)
            rec.emit_graph(
                "advance",
                f"Traverse edge ({u}, {v}); stack={stack}.",
                3,
                nodes,
                edges,
                directed=directed,
                weighted=False,
                active_nodes=[v],
                active_edges=[[u, v]],
                frontier_nodes=list(stack),
                extra=_graph_extra(pos),
                work_steps=1,
            )
        else:
            done_v = stack.pop()
            circuit.append(done_v)
            rec.emit_graph(
                "backtrack",
                f"Dead-end at {done_v}; record into trail.",
                5,
                nodes,
                edges,
                directed=directed,
                weighted=False,
                active_nodes=[done_v],
                visited_nodes=list(reversed(circuit)),
                extra=_graph_extra(pos, {"partial_trail": list(reversed(circuit))}),
                work_steps=1,
            )

    trail = list(reversed(circuit))
    return {"exists": True, "is_circuit": is_circuit, "trail": trail}


def hamiltonian_cycle(rec: Recorder, config: dict):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
    n = len(nodes)
    if n < 3:
        rec.emit_graph("trivial", "Simple Hamiltonian cycle requires at least 3 vertices.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"found": False, "cycle": []}

    root = start or nodes[0]
    adj_set: dict[str, list[str]] = {u: [] for u in nodes}
    edge_lookup: dict[str, set[str]] = {u: set() for u in nodes}
    in_deg: dict[str, int] = {u: 0 for u in nodes}
    for e in edges:
        u, v = e["u"], e["v"]
        if u != v and v not in edge_lookup[u]:
            adj_set[u].append(v)
            edge_lookup[u].add(v)
            in_deg[v] += 1
        if not directed and u != v and u not in edge_lookup[v]:
            adj_set[v].append(u)
            edge_lookup[v].add(u)
            in_deg[u] += 1

    # Necessary conditions: degree bounds + single weakly connected component
    if any((in_deg[u] < 2 if not directed else (len(adj_set[u]) == 0 or in_deg[u] == 0)) for u in nodes):
        rec.emit_graph("none", "No Hamiltonian cycle: vertex degree constraint violated.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"found": False, "cycle": []}
    undir_adj: dict[str, list[str]] = {u: list(adj_set[u]) for u in nodes}
    for u in nodes:
        for v in adj_set[u]:
            if u not in undir_adj[v]:
                undir_adj[v].append(u)
    comp_seen: set[str] = {root}
    comp_q: deque[str] = deque([root])
    while comp_q:
        cur_w = comp_q.popleft()
        for nxt_w in undir_adj[cur_w]:
            if nxt_w not in comp_seen:
                comp_seen.add(nxt_w)
                comp_q.append(nxt_w)
    if len(comp_seen) < n:
        rec.emit_graph("none", "No Hamiltonian cycle: graph is disconnected.", 1, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
        return {"found": False, "cycle": []}

    # Order neighbors by ascending Warnsdorff degree so bottleneck vertices fail fast
    for u in nodes:
        adj_set[u].sort(key=lambda v: len(adj_set[v]))

    path: list[str] = [root]
    used: set[str] = {root}
    sol: list[str] = []

    def all_unvisited_reachable(cur_u: str) -> bool:
        if len(used) == n:
            return True
        # Every remaining vertex must have an available exit (to another unvisited or root) and be reachable
        q_chk: deque[str] = deque([cur_u])
        reach: set[str] = {cur_u}
        while q_chk:
            w = q_chk.popleft()
            for nb in adj_set[w]:
                if nb not in used and nb not in reach:
                    reach.add(nb)
                    q_chk.append(nb)
        return len(reach) - 1 == n - len(used)

    def backtrack() -> bool:
        nonlocal sol
        rec.step()
        u = path[-1]
        if len(path) == n:
            if root in edge_lookup[u]:
                sol = [*path, root]
                rec.emit_graph(
                    "found",
                    f"Hamiltonian cycle found: {sol}.",
                    4,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=False,
                    active_nodes=sol,
                    active_edges=_path_edges(sol),
                    extra=_graph_extra(pos, {"cycle": sol}),
                    work_steps=1,
                )
                return True
            return False
        if not all_unvisited_reachable(u):
            return False
        for v in adj_set[u]:
            if v not in used:
                used.add(v)
                path.append(v)
                if len(rec.events) < rec.limit:
                    rec.emit_graph(
                        "extend",
                        f"Extend path with bottleneck-ordered vertex {v} -> {path}.",
                        3,
                        nodes,
                        edges,
                        directed=directed,
                        weighted=False,
                        active_nodes=[v],
                        active_edges=_path_edges(path),
                        visited_nodes=list(path),
                        extra=_graph_extra(pos),
                        work_steps=1,
                    )
                if backtrack():
                    return True
                path.pop()
                used.discard(v)
        return False

    found = backtrack()
    if not found:
        rec.emit_graph("none", "No Hamiltonian cycle exists.", 5, nodes, edges, directed=directed, weighted=False, extra=_graph_extra(pos))
    return {"found": found, "cycle": sol}


def disjoint_set_union(rec: Recorder, config: dict):
    nodes, edges, _, _, _, _ = _graph_parts(config)
    p = _params(config)
    dsu = _DSU(nodes)

    def struct_items() -> list[dict]:
        return [{"label": f"{u}->{dsu.parent[u]} (r={dsu.rank[u]})"} for u in nodes]

    _init_start_structure(rec, "disjoint_set", struct_items(), pointers={"sets": len(nodes)})
    if not nodes:
        rec.emit_structure("empty", "Empty DSU.", 1, "disjoint_set", [], pointers={"sets": 0})
        return {"parent": {}, "rank": {}, "components": [], "count": 0}

    sets_count = len(nodes)
    idx_of = {u: i for i, u in enumerate(nodes)}
    for e in edges:
        rec.step()
        u, v = e["u"], e["v"]
        merged = dsu.union(u, v, rec)
        if merged:
            sets_count -= 1
        rec.emit_structure(
            "union" if merged else "same_set",
            f"Union({u}, {v}): {'merged' if merged else 'already connected'} ({sets_count} set(s)).",
            3,
            "disjoint_set",
            struct_items(),
            pointers={"sets": sets_count},
            active_indices=[idx_of[u], idx_of[v]],
            writes=1 if merged else 0,
            comparisons=1,
        )

    query_results: list[dict] = []
    for q in (p.get("queries") or [])[:20]:
        if isinstance(q, (list, tuple)) and len(q) >= 2:
            a, b = str(q[0]), str(q[1])
            if a in dsu.parent and b in dsu.parent:
                ra = dsu.find(a, rec)
                rb = dsu.find(b, rec)
                same = ra == rb
                query_results.append({"u": a, "v": b, "same_set": same, "root": ra if same else None})
                rec.emit_structure(
                    "query",
                    f"SameSet({a}, {b}) -> {same} (roots {ra}, {rb}).",
                    3,
                    "disjoint_set",
                    struct_items(),
                    pointers={"sets": sets_count, "same_set": same},
                    active_indices=[idx_of[a], idx_of[b]],
                    comparisons=1,
                )

    groups: dict[str, list[str]] = defaultdict(list)
    for u in nodes:
        groups[dsu.find(u)].append(u)
    components = list(groups.values())
    res = {"parent": dict(dsu.parent), "rank": dict(dsu.rank), "components": components, "count": len(components)}
    if query_results:
        res["query_results"] = query_results
    return res


def graph_coloring_backtrack(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    p = _params(config)
    raw_m = p.get("m", 3)
    m = max(0, min(16, raw_m)) if type(raw_m) is int else 3
    _init_start_graph(rec, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph is 0-colorable.", 1, nodes, edges, directed=False, weighted=False, colors={}, extra=_graph_extra(pos))
        return {"solvable": True, "m": m, "colors": {}}
    if m == 0:
        rec.emit_graph("uncolorable", "0 colors cannot color a non-empty graph.", 1, nodes, edges, directed=False, weighted=False, colors={}, extra=_graph_extra(pos))
        return {"solvable": False, "m": 0, "colors": {}}

    adj: dict[str, set[str]] = {u: set() for u in nodes}
    for e in edges:
        u, v = e["u"], e["v"]
        if u == v:
            rec.emit_graph("self_loop", f"Self-loop at {u} prevents proper vertex coloring.", 1, nodes, edges, directed=False, weighted=False, active_nodes=[u], extra=_graph_extra(pos))
            return {"solvable": False, "m": m, "colors": {}}
        adj[u].add(v)
        adj[v].add(u)

    colors: dict[str, int] = {}
    ordered_nodes = sorted(nodes, key=lambda u: -len(adj[u]))

    def solve(idx: int, max_used: int) -> bool:
        rec.step()
        if idx == len(ordered_nodes):
            return True
        u = ordered_nodes[idx]
        used_neighbor_colors = {colors[v] for v in adj[u] if v in colors}
        upper_c = min(m - 1, max_used + 1)
        for c in range(upper_c + 1):
            if c not in used_neighbor_colors:
                colors[u] = c
                if len(rec.events) < rec.limit:
                    rec.emit_graph(
                        "assign",
                        f"Assign color {c} to vertex {u} (highest remaining degree; conflict-free with neighbors).",
                        3,
                        nodes,
                        edges,
                        directed=False,
                        weighted=False,
                        active_nodes=[u],
                        visited_nodes=list(colors.keys()),
                        colors=colors,
                        extra=_graph_extra(pos),
                        work_steps=1,
                    )
                if solve(idx + 1, max(max_used, c)):
                    return True
                del colors[u]
        return False

    solvable = solve(0, -1)
    if not solvable:
        rec.emit_graph("unsolvable", f"Graph is not {m}-colorable.", 5, nodes, edges, directed=False, weighted=False, colors={}, extra=_graph_extra(pos))
        return {"solvable": False, "m": m, "colors": {}}
    return {"solvable": True, "m": m, "colors": colors}


def _init_residual(nodes: list[str], edges: list[dict], directed: bool):
    idx = {u: i for i, u in enumerate(nodes)}
    adj: list[list[list]] = [[] for _ in nodes]
    orig_edges: list[tuple[int, int, float | int]] = []
    for e in edges:
        w = e.get("weight", 1)
        if w < 0:
            raise ValueError("Max-flow capacities must be non-negative.")
        ui, vi = idx[e["u"]], idx[e["v"]]
        if ui == vi or w == 0:
            continue
        orig_edges.append((ui, vi, w))
        fwd = [vi, w, len(adj[vi])]
        rev = [ui, 0 if directed else w, len(adj[ui])]
        adj[ui].append(fwd)
        adj[vi].append(rev)
    return idx, adj, orig_edges


_FLOW_EPS = 1e-12


def _min_cut_summary(nodes: list[str], edges: list[dict], directed: bool, adj: list[list[list]], s_idx: int) -> tuple[list[str], list[list[str]]]:
    n = len(nodes)
    seen = [False] * n
    seen[s_idx] = True
    q: deque[int] = deque([s_idx])
    while q:
        u = q.popleft()
        for v, cap, _ in adj[u]:
            if cap > _FLOW_EPS and not seen[v]:
                seen[v] = True
                q.append(v)
    idx = {u: i for i, u in enumerate(nodes)}
    reachable = [nodes[i] for i in range(n) if seen[i]]
    cut_edges: list[list[str]] = []
    for e in edges:
        ui, vi = idx[e["u"]], idx[e["v"]]
        if e.get("weight", 1) <= 0:
            continue
        if directed:
            if seen[ui] and not seen[vi]:
                cut_edges.append([e["u"], e["v"]])
        else:
            if seen[ui] != seen[vi]:
                cut_edges.append([e["u"], e["v"]])
    return reachable, cut_edges


def ford_fulkerson(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    idx, adj, _ = _init_residual(nodes, edges, directed)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None or goal is None or start == goal:
        rec.emit_graph("trivial", "Max flow is 0 (empty or source equals sink).", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"source": start, "sink": goal, "max_flow": 0, "min_cut_reachable": [start] if start else [], "min_cut_edges": []}

    s_idx, t_idx = idx[start], idx[goal]
    max_flow: float | int = 0

    def dfs_trace(u: int, pushed: float, seen: list[bool], aug_path: list[str]) -> float:
        rec.step()
        if u == t_idx:
            return pushed
        seen[u] = True
        for edge in adj[u]:
            v, cap, rev_i = edge
            if not seen[v] and cap > _FLOW_EPS:
                aug_path.append(nodes[v])
                tr = dfs_trace(v, min(pushed, cap), seen, aug_path)
                if tr > _FLOW_EPS:
                    edge[1] = 0 if edge[1] - tr <= _FLOW_EPS else edge[1] - tr
                    adj[v][rev_i][1] += tr
                    return tr
                aug_path.pop()
        return 0

    while True:
        rec.step()
        seen = [False] * len(nodes)
        aug_path = [start]
        bottleneck = dfs_trace(s_idx, 10**12, seen, aug_path)
        if bottleneck <= _FLOW_EPS:
            break
        max_flow += bottleneck
        rec.emit_graph(
            "augment",
            f"DFS augmenting path {aug_path} pushed bottleneck {_clean_num(bottleneck)} along min residual edge (flow={_clean_num(max_flow)}).",
            4,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=aug_path,
            active_edges=_path_edges(aug_path),
            extra=_graph_extra(pos, {"max_flow": _clean_num(max_flow)}),
            work_steps=len(aug_path),
        )

    reachable, cut_edges = _min_cut_summary(nodes, edges, directed, adj, s_idx)
    return {
        "source": start,
        "sink": goal,
        "max_flow": _clean_num(max_flow),
        "min_cut_reachable": reachable,
        "min_cut_edges": cut_edges,
    }


def edmonds_karp(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    idx, adj, _ = _init_residual(nodes, edges, directed)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None or goal is None or start == goal:
        rec.emit_graph("trivial", "Max flow is 0.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"source": start, "sink": goal, "max_flow": 0, "min_cut_reachable": [start] if start else [], "min_cut_edges": []}

    s_idx, t_idx = idx[start], idx[goal]
    max_flow: float | int = 0

    while True:
        rec.step()
        parent_edge: list[tuple[int, int] | None] = [None] * len(nodes)
        q: deque[tuple[int, float]] = deque([(s_idx, 10**12)])
        visited = [False] * len(nodes)
        visited[s_idx] = True
        found_flow = 0.0

        while q:
            rec.step()
            u, flow = q.popleft()
            if u == t_idx:
                found_flow = flow
                break
            for ei, edge in enumerate(adj[u]):
                v, cap, _ = edge
                if not visited[v] and cap > _FLOW_EPS:
                    visited[v] = True
                    parent_edge[v] = (u, ei)
                    q.append((v, min(flow, cap)))

        if found_flow <= _FLOW_EPS:
            break
        max_flow += found_flow
        path_nodes = [goal]
        cur = t_idx
        while cur != s_idx:
            par_info = parent_edge[cur]
            assert par_info is not None
            pu, ei = par_info
            fwd = adj[pu][ei]
            rev_i = fwd[2]
            fwd[1] = 0 if fwd[1] - found_flow <= _FLOW_EPS else fwd[1] - found_flow
            adj[cur][rev_i][1] += found_flow
            path_nodes.append(nodes[pu])
            cur = pu
        path_nodes.reverse()
        rec.emit_graph(
            "augment",
            f"BFS shortest augmenting path {path_nodes} pushed {_clean_num(found_flow)} (flow={_clean_num(max_flow)}).",
            4,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=path_nodes,
            active_edges=_path_edges(path_nodes),
            extra=_graph_extra(pos, {"max_flow": _clean_num(max_flow)}),
            work_steps=len(path_nodes),
        )

    reachable, cut_edges = _min_cut_summary(nodes, edges, directed, adj, s_idx)
    return {
        "source": start,
        "sink": goal,
        "max_flow": _clean_num(max_flow),
        "min_cut_reachable": reachable,
        "min_cut_edges": cut_edges,
    }


def dinic_max_flow(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    idx, adj, _ = _init_residual(nodes, edges, directed)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None or goal is None or start == goal:
        rec.emit_graph("trivial", "Max flow is 0.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"source": start, "sink": goal, "max_flow": 0, "min_cut_reachable": [start] if start else [], "min_cut_edges": []}

    s_idx, t_idx = idx[start], idx[goal]
    n = len(nodes)
    max_flow: float | int = 0
    level = [-1] * n

    def bfs() -> bool:
        for i in range(n):
            level[i] = -1
        level[s_idx] = 0
        q: deque[int] = deque([s_idx])
        while q:
            rec.step()
            u = q.popleft()
            for v, cap, _ in adj[u]:
                if cap > _FLOW_EPS and level[v] == -1:
                    level[v] = level[u] + 1
                    q.append(v)
        return level[t_idx] != -1

    def dfs(u: int, pushed: float, ptr: list[int], phase_edges: list[list[str]]) -> float:
        rec.step()
        if pushed <= _FLOW_EPS or u == t_idx:
            return pushed
        while ptr[u] < len(adj[u]):
            edge = adj[u][ptr[u]]
            v, cap, rev_i = edge
            if level[v] == level[u] + 1 and cap > _FLOW_EPS:
                tr = dfs(v, min(pushed, cap), ptr, phase_edges)
                if tr > _FLOW_EPS:
                    edge[1] = 0 if edge[1] - tr <= _FLOW_EPS else edge[1] - tr
                    adj[v][rev_i][1] += tr
                    phase_edges.append([nodes[u], nodes[v]])
                    return tr
            ptr[u] += 1
        return 0

    phase = 0
    while bfs():
        phase += 1
        ptr = [0] * n
        phase_flow = 0.0
        phase_edges: list[list[str]] = []
        while True:
            pushed = dfs(s_idx, 10**12, ptr, phase_edges)
            if pushed <= _FLOW_EPS:
                break
            phase_flow += pushed
            max_flow += pushed
        rec.emit_graph(
            "blocking_flow",
            f"Dinic phase {phase}: pushed blocking flow {_clean_num(phase_flow)} (total={_clean_num(max_flow)}).",
            4,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=[nodes[i] for i in range(n) if level[i] >= 0],
            active_edges=phase_edges,
            extra=_graph_extra(pos, {"phase": phase, "max_flow": _clean_num(max_flow)}),
            work_steps=n,
        )

    reachable, cut_edges = _min_cut_summary(nodes, edges, directed, adj, s_idx)
    return {
        "source": start,
        "sink": goal,
        "max_flow": _clean_num(max_flow),
        "min_cut_reachable": reachable,
        "min_cut_edges": cut_edges,
    }


def hopcroft_karp(rec: Recorder, config: dict):
    nodes, edges, _, _, _, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
    if not nodes:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=False, weighted=False, extra=_graph_extra(pos))
        return {"bipartite": True, "matching_size": 0, "matching": [], "partitions": [[], []]}

    adj = _build_adj(nodes, edges, directed=False)
    side: dict[str, int] = {}
    for root in nodes:
        if root in side:
            continue
        side[root] = 0
        q: deque[str] = deque([root])
        while q:
            rec.step()
            u = q.popleft()
            for v, _, _ in adj[u]:
                if v not in side:
                    side[v] = 1 - side[u]
                    q.append(v)
                elif side[v] == side[u]:
                    rec.emit_graph("not_bipartite", f"Odd cycle conflict ({u}, {v}); Hopcroft-Karp requires a bipartite graph.", 1, nodes, edges, directed=False, weighted=False, active_nodes=[u, v], active_edges=[[u, v]], colors=side, extra=_graph_extra(pos))
                    return {"bipartite": False, "matching_size": 0, "matching": [], "partitions": [[], []]}

    left_nodes = [u for u in nodes if side[u] == 0]
    right_nodes = [u for u in nodes if side[u] == 1]
    inf_dist = 10**9
    pair_u: dict[str, str | None] = {u: None for u in left_nodes}
    pair_v: dict[str, str | None] = {v: None for v in right_nodes}
    dist: dict[str, int] = {}

    dist_nil = inf_dist

    def bfs() -> bool:
        nonlocal dist_nil
        dist_nil = inf_dist
        q: deque[str] = deque()
        for u in left_nodes:
            if pair_u[u] is None:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = inf_dist
        while q:
            rec.step()
            u = q.popleft()
            if dist[u] >= dist_nil:
                continue
            for v, _, _ in adj[u]:
                pu = pair_v[v]
                if pu is None:
                    dist_nil = dist[u] + 1
                elif dist[pu] == inf_dist:
                    dist[pu] = dist[u] + 1
                    q.append(pu)
        return dist_nil < inf_dist

    def dfs(u: str) -> bool:
        rec.step()
        for v, _, _ in adj[u]:
            pu = pair_v[v]
            if (pu is None and dist[u] + 1 == dist_nil) or (pu is not None and dist[pu] == dist[u] + 1 and dfs(pu)):
                pair_v[v] = u
                pair_u[u] = v
                return True
        dist[u] = inf_dist
        return False

    matching_size = 0
    while bfs():
        rec.step()
        newly_matched: list[str] = []
        for u in left_nodes:
            if pair_u[u] is None and dfs(u):
                matching_size += 1
                v_match = pair_u[u]
                if v_match is not None:
                    newly_matched.extend((u, v_match))
        matched_edges = [[u, v] for u, v in pair_u.items() if v is not None]
        rec.emit_graph(
            "phase",
            f"Hopcroft-Karp phase complete: matching size = {matching_size}.",
            4,
            nodes,
            edges,
            directed=False,
            weighted=False,
            active_nodes=newly_matched,
            visited_nodes=sorted({pt for pair in matched_edges for pt in pair}),
            active_edges=matched_edges,
            colors=side,
            extra=_graph_extra(pos, {"matching": matched_edges}),
            work_steps=max(1, len(left_nodes)),
        )

    matched_edges = [[u, v] for u, v in pair_u.items() if v is not None]
    if matching_size == 0:
        rec.emit_graph("done", "Maximum matching size is 0.", 5, nodes, edges, directed=False, weighted=False, colors=side, extra=_graph_extra(pos))
    return {"bipartite": True, "matching_size": matching_size, "matching": matched_edges, "partitions": [left_nodes, right_nodes]}


def transitive_closure(rec: Recorder, config: dict):
    nodes, edges, directed, _, _, _ = _graph_parts(config)
    n = len(nodes)
    if n == 0:
        _init_start_table(rec, ["empty"], [[]], row_labels=["-"])
        rec.emit_table("empty", "Empty graph.", 1, ["empty"], [[]], row_labels=["-"])
        return {"nodes": [], "matrix": []}

    idx = {u: i for i, u in enumerate(nodes)}
    reach = [[0] * n for _ in range(n)]
    for i in range(n):
        reach[i][i] = 1
    for e in edges:
        ui, vi = idx[e["u"]], idx[e["v"]]
        reach[ui][vi] = 1
        if not directed:
            reach[vi][ui] = 1

    _init_start_table(rec, nodes, reach, row_labels=nodes)
    rec.emit_table("init", "Initialized reflexive adjacency reachability matrix.", 1, nodes, reach, row_labels=nodes, writes=n * n)

    for k in range(n):
        updated: list[tuple[int, int]] = []
        for i in range(n):
            if not reach[i][k]:
                continue
            for j in range(n):
                rec.step()
                if not reach[i][j] and reach[k][j]:
                    reach[i][j] = 1
                    updated.append((i, j))
        rec.emit_table(
            "warshall",
            f"Pivot {nodes[k]}: discovered {len(updated)} new reachable pair(s).",
            4,
            nodes,
            reach,
            row_labels=nodes,
            active_cells=updated,
            writes=len(updated),
            comparisons=n * n,
            extra={"pivot": nodes[k]},
        )

    return {"nodes": nodes, "matrix": reach}


# ---------------------------------------------------------------------------
# 2.5 TSP & Graph Pathfinding (9)
# ---------------------------------------------------------------------------


def _tsp_setup(config: dict, *, exponential: bool):
    nodes, edges, directed, start, _, pos = _graph_parts(config)
    n = len(nodes)
    if exponential and n > 8:
        raise ValueError("Exponential TSP solver supports at most 8 vertices; use nearest neighbor, simulated annealing, or genetic TSP for larger graphs.")
    if n == 0:
        return nodes, edges, 0, [], pos, False, directed

    idx = {u: i for i, u in enumerate(nodes)}
    start_idx = idx.get(start, 0)
    mat: list[list[float | int | None]] = [[None] * n for _ in range(n)]
    has_neg = False
    eff_edges = list(edges)

    if edges:
        for e in edges:
            ui, vi = idx[e["u"]], idx[e["v"]]
            w = e.get("weight", 1)
            if ui == vi:
                continue
            if w < 0:
                has_neg = True
            if mat[ui][vi] is None or w < mat[ui][vi]:  # type: ignore[operator]
                mat[ui][vi] = w
            if not directed and (mat[vi][ui] is None or w < mat[vi][ui]):  # type: ignore[operator]
                mat[vi][ui] = w
    elif pos and all(u in pos for u in nodes):
        eff_edges = []
        for i in range(n):
            for j in range(i + 1, n):
                p1, p2 = pos[nodes[i]], pos[nodes[j]]
                d = round(math.hypot(p1[0] - p2[0], p1[1] - p2[1]), 2)
                mat[i][j] = mat[j][i] = d
                eff_edges.append({"u": nodes[i], "v": nodes[j], "weight": d})
        directed = False

    return nodes, eff_edges, start_idx, mat, pos, has_neg, directed


def _find_any_valid_tour(n: int, start_idx: int, mat: list[list], rec: Recorder, *, max_checks: int = 400) -> list[int] | None:
    """Strictly bounded DFS fallback to find an initial valid Hamiltonian cycle on sparse graphs."""
    # Fast degree & connectivity check prevents factorial blowup on disconnected/degree-1 inputs
    for u in range(n):
        if not any(mat[u][v] is not None and v != u for v in range(n)):
            return None
        if not any(mat[v][u] is not None and v != u for v in range(n)):
            return None
    path = [start_idx]
    used = [False] * n
    used[start_idx] = True
    checks = 0

    def dfs(u: int) -> bool:
        nonlocal checks
        checks += 1
        if checks > max_checks:
            return False
        rec.step()
        if len(path) == n:
            return mat[u][start_idx] is not None
        neighbors = sorted(
            [(mat[u][v], v) for v in range(n) if not used[v] and mat[u][v] is not None],
            key=lambda x: x[0],
        )
        for _, v in neighbors:
            used[v] = True
            path.append(v)
            if dfs(v):
                return True
            path.pop()
            used[v] = False
        return False

    return [*path, start_idx] if dfs(start_idx) else None


def _tour_cost(tour_idx: list[int], mat: list[list]) -> float | int | None:
    total: float | int = 0
    for i in range(len(tour_idx) - 1):
        w = mat[tour_idx[i]][tour_idx[i + 1]]
        if w is None:
            return None
        total += w
    return total


def tsp_brute_force(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=True)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", f"Trivial single-node tour [{nodes[0]}].", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    others = [i for i in range(n) if i != start_idx]
    best_cost: float | int | None = None
    best_tour: list[int] = []
    checked = 0

    def permute(pos_i: int, cur: list[int]) -> None:
        nonlocal best_cost, best_tour, checked
        if pos_i < len(cur) - 1:
            rec.step()
        if pos_i == len(cur):
            full = [start_idx, *cur, start_idx]
            cost = _tour_cost(full, mat)
            checked += 1
            if cost is not None and (best_cost is None or cost < best_cost):
                best_cost = cost
                best_tour = full
                t_names = [nodes[k] for k in full]
                rec.emit_graph(
                    "best",
                    f"New best brute-force tour {t_names} cost={_clean_num(cost)}.",
                    4,
                    nodes,
                    edges,
                    directed=directed,
                    weighted=True,
                    active_nodes=t_names,
                    active_edges=_path_edges(t_names),
                    extra=_graph_extra(pos, {"best_cost": _clean_num(cost), "checked": checked}),
                    work_steps=1,
                )
            return
        for j in range(pos_i, len(cur)):
            cur[pos_i], cur[j] = cur[j], cur[pos_i]
            permute(pos_i + 1, cur)
            cur[pos_i], cur[j] = cur[j], cur[pos_i]

    permute(0, others)
    if best_cost is None:
        rec.emit_graph("none", "No Hamiltonian tour exists.", 5, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    return {"found": True, "tour": [nodes[k] for k in best_tour], "cost": _clean_num(best_cost)}


def tsp_backtracking(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, has_neg, directed = _tsp_setup(config, exponential=True)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    used = [False] * n
    used[start_idx] = True
    path = [start_idx]
    best_cost: float | int | None = None
    best_tour: list[int] = []

    def dfs(u: int, cur_cost: float | int) -> None:
        nonlocal best_cost, best_tour
        if len(path) < n - 1:
            rec.step()
        if not has_neg and best_cost is not None and cur_cost >= best_cost:
            return
        if len(path) == n:
            back = mat[u][start_idx]
            if back is not None:
                total = cur_cost + back
                if best_cost is None or total < best_cost:
                    best_cost = total
                    best_tour = [*path, start_idx]
                    t_names = [nodes[k] for k in best_tour]
                    rec.emit_graph(
                        "best",
                        f"Backtracking found better tour {t_names} cost={_clean_num(total)}.",
                        4,
                        nodes,
                        edges,
                        directed=directed,
                        weighted=True,
                        active_nodes=t_names,
                        active_edges=_path_edges(t_names),
                        extra=_graph_extra(pos, {"best_cost": _clean_num(total)}),
                        work_steps=1,
                    )
            return
        for v in range(n):
            w = mat[u][v]
            if not used[v] and w is not None:
                used[v] = True
                path.append(v)
                dfs(v, cur_cost + w)
                path.pop()
                used[v] = False

    dfs(start_idx, 0)
    if best_cost is None:
        rec.emit_graph("none", "No Hamiltonian tour exists.", 5, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    return {"found": True, "tour": [nodes[k] for k in best_tour], "cost": _clean_num(best_cost)}


def tsp_dp_held_karp(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=True)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    full_mask = (1 << n) - 1
    dp: dict[tuple[int, int], float | int] = {(1 << start_idx, start_idx): 0}
    parent: dict[tuple[int, int], int] = {}

    layers: dict[int, list[int]] = defaultdict(list)
    for mask in range(1, 1 << n):
        if mask & (1 << start_idx):
            layers[mask.bit_count()].append(mask)

    for sz in range(1, n):
        updated_nodes: set[str] = set()
        for mask in layers[sz]:
            for u in range(n):
                if not (mask & (1 << u)) or (mask, u) not in dp:
                    continue
                cur_d = dp[(mask, u)]
                for v in range(n):
                    rec.step()
                    if mask & (1 << v):
                        continue
                    w = mat[u][v]
                    if w is None:
                        continue
                    nmask = mask | (1 << v)
                    cand = cur_d + w
                    if (nmask, v) not in dp or cand < dp[(nmask, v)]:
                        dp[(nmask, v)] = cand
                        parent[(nmask, v)] = u
                        updated_nodes.add(nodes[v])
        rec.emit_graph(
            "dp_layer",
            f"Held-Karp subset size {sz + 1}: computed min sub-path costs ending at {sorted(updated_nodes)} ({len(dp)} states).",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            visited_nodes=sorted(updated_nodes),
            extra=_graph_extra(pos, {"subset_size": sz + 1, "dp_states": len(dp)}),
            work_steps=max(1, len(updated_nodes)),
        )

    best_cost: float | int | None = None
    last_node = -1
    for u in range(n):
        if u == start_idx or (full_mask, u) not in dp:
            continue
        w_back = mat[u][start_idx]
        if w_back is None:
            continue
        cand = dp[(full_mask, u)] + w_back
        if best_cost is None or cand < best_cost:
            best_cost = cand
            last_node = u

    if best_cost is None:
        rec.emit_graph("none", "No valid Held-Karp TSP tour exists.", 5, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}

    rev_tour = [start_idx]
    mask = full_mask
    cur = last_node
    while cur != start_idx:
        rev_tour.append(cur)
        prev = parent[(mask, cur)]
        mask ^= 1 << cur
        cur = prev
    rev_tour.append(start_idx)
    tour = [nodes[i] for i in reversed(rev_tour)]
    rec.emit_graph(
        "optimal",
        f"Held-Karp DP optimal tour {tour} cost={_clean_num(best_cost)}.",
        5,
        nodes,
        edges,
        directed=directed,
        weighted=True,
        active_nodes=tour,
        active_edges=_path_edges(tour),
        extra=_graph_extra(pos, {"dp_states": len(dp), "best_cost": _clean_num(best_cost)}),
        work_steps=len(dp),
    )
    return {"found": True, "tour": tour, "cost": _clean_num(best_cost)}


def tsp_branch_bound(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=True)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    def lower_bound(cur_cost: float | int, last: int, mask: int) -> float | int | None:
        # Admissible for arbitrary positive and negative weights: each remaining node must exit once
        unvisited = [v for v in range(n) if not (mask & (1 << v))]
        if not unvisited:
            back = mat[last][start_idx]
            return None if back is None else cur_cost + back
        min_from_last = [mat[last][v] for v in unvisited if mat[last][v] is not None]
        if not min_from_last:
            return None
        lb: float | int = cur_cost + min(min_from_last)
        for u in unvisited:
            cands = [mat[u][v] for v in unvisited if v != u and mat[u][v] is not None]
            if mat[u][start_idx] is not None:
                cands.append(mat[u][start_idx])
            if not cands:
                return None
            lb += min(cands)
        return lb

    init_lb = lower_bound(0, start_idx, 1 << start_idx)
    if init_lb is None:
        rec.emit_graph("none", "No valid TSP tour exists.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}

    seq = 0
    pq: list[tuple[float | int, int, float | int, list[int], int]] = [(init_lb, seq, 0, [start_idx], 1 << start_idx)]
    best_state: dict[tuple[int, int], float | int] = {(1 << start_idx, start_idx): 0}
    best_cost: float | int | None = None
    best_tour: list[int] = []

    while pq:
        lb, _, cur_cost, path, mask = heapq.heappop(pq)
        if best_cost is not None and lb >= best_cost:
            continue
        rec.step()
        u = path[-1]
        if cur_cost > best_state.get((mask, u), cur_cost):
            continue
        if len(path) == n:
            w_back = mat[u][start_idx]
            if w_back is not None:
                total = cur_cost + w_back
                if best_cost is None or total < best_cost:
                    best_cost = total
                    best_tour = [*path, start_idx]
                    t_names = [nodes[i] for i in best_tour]
                    rec.emit_graph(
                        "incumbent",
                        f"Branch & Bound new best {t_names} cost={_clean_num(total)} (prunes any branch with bound >= {_clean_num(total)}).",
                        4,
                        nodes,
                        edges,
                        directed=directed,
                        weighted=True,
                        active_nodes=t_names,
                        active_edges=_path_edges(t_names),
                        extra=_graph_extra(pos, {"best_cost": _clean_num(total), "lower_bound": _clean_num(lb)}),
                        work_steps=1,
                    )
            continue
        for v in range(n):
            w = mat[u][v]
            if not (mask & (1 << v)) and w is not None:
                nmask = mask | (1 << v)
                ncost = cur_cost + w
                prev_best = best_state.get((nmask, v))
                if prev_best is not None and ncost >= prev_best:
                    continue
                nlb = lower_bound(ncost, v, nmask)
                if nlb is not None and (best_cost is None or nlb < best_cost):
                    best_state[(nmask, v)] = ncost
                    seq += 1
                    heapq.heappush(pq, (nlb, seq, ncost, [*path, v], nmask))

    if best_cost is None:
        rec.emit_graph("none", "No valid TSP tour exists.", 5, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    return {"found": True, "tour": [nodes[i] for i in best_tour], "cost": _clean_num(best_cost)}


def tsp_nearest_neighbor(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=False)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    visited = [False] * n
    visited[start_idx] = True
    tour = [start_idx]
    total_cost: float | int = 0
    cur = start_idx

    for _ in range(n - 1):
        rec.step()
        best_v = -1
        best_w: float | int | None = None
        for v in range(n):
            w = mat[cur][v]
            if not visited[v] and w is not None and (best_w is None or w < best_w):
                best_w = w
                best_v = v
        if best_v == -1 or best_w is None:
            rec.emit_graph("stuck", f"Nearest neighbor stuck at {nodes[cur]} with no unvisited edge.", 3, nodes, edges, directed=directed, weighted=True, active_nodes=[nodes[cur]], extra=_graph_extra(pos))
            return {"found": False, "tour": [], "cost": None}
        visited[best_v] = True
        tour.append(best_v)
        total_cost += best_w
        t_names = [nodes[i] for i in tour]
        rec.emit_graph(
            "greedy_step",
            f"Move {nodes[cur]} -> {nodes[best_v]} (weight={_clean_num(best_w)}).",
            4,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=[nodes[best_v]],
            active_edges=_path_edges(t_names),
            visited_nodes=t_names,
            extra=_graph_extra(pos, {"partial_cost": _clean_num(total_cost)}),
            work_steps=1,
        )
        cur = best_v

    back = mat[cur][start_idx]
    if back is None:
        rec.emit_graph("stuck", f"No closing edge from {nodes[cur]} back to {nodes[start_idx]}.", 5, nodes, edges, directed=directed, weighted=True, active_nodes=[nodes[cur]], extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    tour.append(start_idx)
    total_cost += back
    t_names = [nodes[i] for i in tour]
    rec.emit_graph("complete_tour", f"Closed nearest-neighbor tour {t_names} cost={_clean_num(total_cost)}.", 5, nodes, edges, directed=directed, weighted=True, active_nodes=t_names, active_edges=_path_edges(t_names), extra=_graph_extra(pos))
    return {"found": True, "tour": t_names, "cost": _clean_num(total_cost)}


def _initial_tsp_tour(n: int, start_idx: int, mat: list[list], rec: Recorder) -> list[int] | None:
    visited = [False] * n
    visited[start_idx] = True
    tour = [start_idx]
    cur = start_idx
    ok = True
    for _ in range(n - 1):
        best_v = -1
        best_w = None
        for v in range(n):
            w = mat[cur][v]
            if not visited[v] and w is not None and (best_w is None or w < best_w):
                best_w = w
                best_v = v
        if best_v == -1:
            ok = False
            break
        visited[best_v] = True
        tour.append(best_v)
        cur = best_v
    if ok and mat[cur][start_idx] is not None:
        return [*tour, start_idx]
    return _find_any_valid_tour(n, start_idx, mat, rec)


def tsp_simulated_annealing(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=False)
    p = _params(config)
    seed = _clamp_int(p.get("seed"), 42, 0, 1_000_000)
    rng = random.Random(seed)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    cur = _initial_tsp_tour(n, start_idx, mat, rec)
    if cur is None:
        rec.emit_graph("none", "No Hamiltonian tour exists.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}

    cur_cost = _tour_cost(cur, mat)
    assert cur_cost is not None
    best = list(cur)
    best_cost = cur_cost
    temp = 100.0
    cooling = 0.94
    steps = min(80, max(20, n * 10))

    if n >= 4:
        for it in range(steps):
            rec.step()
            i = rng.randint(1, n - 2)
            j = rng.randint(i + 1, n - 1)
            cand = cur[:i] + list(reversed(cur[i : j + 1])) + cur[j + 1 :]
            cand_cost = _tour_cost(cand, mat)
            if cand_cost is None:
                temp *= cooling
                continue
            delta = cand_cost - cur_cost
            if delta < 0 or rng.random() < math.exp(-delta / max(temp, 1e-6)):
                cur = cand
                cur_cost = cand_cost
                if cur_cost < best_cost:
                    best = list(cur)
                    best_cost = cur_cost
                    t_names = [nodes[k] for k in best]
                    rec.emit_graph(
                        "improve",
                        f"SA iter {it}: improved tour {t_names} cost={_clean_num(best_cost)} (T={temp:.2f}).",
                        4,
                        nodes,
                        edges,
                        directed=directed,
                        weighted=True,
                        active_nodes=t_names,
                        active_edges=_path_edges(t_names),
                        extra=_graph_extra(pos, {"temperature": round(temp, 2), "best_cost": _clean_num(best_cost)}),
                        work_steps=1,
                    )
            temp *= cooling

    t_names = [nodes[k] for k in best]
    rec.emit_graph("final", f"SA best tour {t_names} cost={_clean_num(best_cost)}.", 5, nodes, edges, directed=directed, weighted=True, active_nodes=t_names, active_edges=_path_edges(t_names), extra=_graph_extra(pos))
    return {"found": True, "tour": t_names, "cost": _clean_num(best_cost)}


def tsp_genetic(rec: Recorder, config: dict):
    nodes, edges, start_idx, mat, pos, _, directed = _tsp_setup(config, exponential=False)
    p = _params(config)
    seed = _clamp_int(p.get("seed"), 42, 0, 1_000_000)
    rng = random.Random(seed)
    n = len(nodes)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if n == 0:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}
    if n == 1:
        rec.emit_graph("single", "Single-node tour.", 1, nodes, edges, directed=directed, weighted=True, active_nodes=nodes, extra=_graph_extra(pos))
        return {"found": True, "tour": [nodes[0], nodes[0]], "cost": 0}

    base = _initial_tsp_tour(n, start_idx, mat, rec)
    if base is None:
        rec.emit_graph("none", "No Hamiltonian tour exists.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "tour": [], "cost": None}

    base_inner = base[1:-1]
    pop_size = 12
    generations = 20
    pop: list[list[int]] = [list(base_inner)]
    for _ in range(pop_size * 3):
        if len(pop) >= pop_size:
            break
        rec.step()
        cand_in = list(base_inner)
        if len(cand_in) >= 2:
            rng.shuffle(cand_in)
        if _tour_cost([start_idx, *cand_in, start_idx], mat) is not None:
            pop.append(cand_in)

    def fitness(inner: list[int]) -> float | int:
        c = _tour_cost([start_idx, *inner, start_idx], mat)
        return c if c is not None else 10**12

    best_inner = min(pop, key=fitness)
    best_cost = fitness(best_inner)

    for gen in range(generations):
        rec.step()
        pop.sort(key=fitness)
        new_pop = [list(pop[0])]
        while len(new_pop) < len(pop):
            rec.step()
            p1 = min(rng.sample(pop, min(3, len(pop))), key=fitness)
            p2 = min(rng.sample(pop, min(3, len(pop))), key=fitness)
            if len(p1) >= 2:
                a, b = sorted(rng.sample(range(len(p1)), 2))
                mid = p1[a : b + 1]
                rest = [x for x in p2 if x not in mid]
                child = rest[:a] + mid + rest[a:]
                if rng.random() < 0.35:
                    i, j = rng.sample(range(len(child)), 2)
                    child[i], child[j] = child[j], child[i]
            else:
                child = list(p1)
            if _tour_cost([start_idx, *child, start_idx], mat) is not None:
                new_pop.append(child)
            else:
                new_pop.append(list(p1))
        pop = new_pop
        gen_best = min(pop, key=fitness)
        gen_cost = fitness(gen_best)
        if gen_cost < best_cost:
            best_cost = gen_cost
            best_inner = list(gen_best)
            t_names = [nodes[k] for k in [start_idx, *best_inner, start_idx]]
            rec.emit_graph(
                "generation",
                f"Gen {gen}: improved tour {t_names} cost={_clean_num(best_cost)}.",
                4,
                nodes,
                edges,
                directed=directed,
                weighted=True,
                active_nodes=t_names,
                active_edges=_path_edges(t_names),
                extra=_graph_extra(pos, {"generation": gen, "best_cost": _clean_num(best_cost)}),
                work_steps=1,
            )

    t_names = [nodes[k] for k in [start_idx, *best_inner, start_idx]]
    rec.emit_graph("final", f"GA best tour {t_names} cost={_clean_num(best_cost)}.", 5, nodes, edges, directed=directed, weighted=True, active_nodes=t_names, active_edges=_path_edges(t_names), extra=_graph_extra(pos))
    return {"found": True, "tour": t_names, "cost": _clean_num(best_cost)}


def _node_heuristic(u: str, goal: str | None, pos: dict | None, nodes: list[str]) -> float:
    if goal is None or u == goal:
        return 0.0
    if pos and u in pos and goal in pos:
        p1, p2 = pos[u], pos[goal]
        return math.hypot(p1[0] - p2[0], p1[1] - p2[1])
    return 0.0


def graph_a_star(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    for e in edges:
        if e.get("weight", 1) < 0:
            raise ValueError("Graph A* requires non-negative edge weights.")
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None or goal is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "start": start, "goal": goal, "cost": None, "path": [], "expanded": 0}

    adj = _build_adj(nodes, edges, directed=directed)
    g_score: dict[str, float | int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    closed: set[str] = set()
    h0 = _node_heuristic(start, goal, pos, nodes)
    pq: list[tuple[float, float | int, int, str]] = [(h0, 0, 0, start)]
    seq = 0

    while pq:
        rec.step()
        f_cur, g_cur, _, u = heapq.heappop(pq)
        if g_cur > g_score[u] + 1e-12:
            continue
        closed.add(u)
        rec.emit_graph(
            "expand",
            f"Expand {u} (g={_clean_num(g_score[u])}, f={round(f_cur, 2)}).",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=[u],
            visited_nodes=sorted(closed),
            frontier_nodes=[x for _, _, _, x in pq if x not in closed],
            extra=_graph_extra(pos),
            work_steps=1,
        )
        if u == goal:
            path = _reconstruct_node_path(parent, start, goal)
            rec.emit_graph(
                "found",
                f"Reached {goal} via {path} with cost {_clean_num(g_score[goal])}.",
                4,
                nodes,
                edges,
                directed=directed,
                weighted=True,
                active_nodes=path,
                active_edges=_path_edges(path),
                visited_nodes=sorted(closed),
                extra=_graph_extra(pos),
            )
            return {"found": True, "start": start, "goal": goal, "cost": _clean_num(g_score[goal]), "path": path, "expanded": len(closed)}
        for v, w, _ in adj[u]:
            rec.step()
            ng = g_score[u] + w
            if v not in g_score or ng < g_score[v]:
                g_score[v] = ng
                closed.discard(v)
                parent[v] = u
                nh = _node_heuristic(v, goal, pos, nodes)
                seq += 1
                heapq.heappush(pq, (ng + nh, ng, seq, v))

    rec.emit_graph("unreachable", f"Goal {goal} is unreachable from {start}.", 6, nodes, edges, directed=directed, weighted=True, visited_nodes=sorted(closed), extra=_graph_extra(pos))
    return {"found": False, "start": start, "goal": goal, "cost": None, "path": [], "expanded": len(closed)}


def graph_greedy_bfs(rec: Recorder, config: dict):
    nodes, edges, directed, start, goal, pos = _graph_parts(config)
    _init_start_graph(rec, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
    if not nodes or start is None or goal is None:
        rec.emit_graph("empty", "Empty graph.", 1, nodes, edges, directed=directed, weighted=True, extra=_graph_extra(pos))
        return {"found": False, "start": start, "goal": goal, "cost": None, "path": [], "expanded": 0}

    adj = _build_adj(nodes, edges, directed=directed)
    idx_of = {u: i for i, u in enumerate(nodes)}

    def h_val(u: str) -> float:
        if pos and u in pos and goal in pos:
            return _node_heuristic(u, goal, pos, nodes)
        return float(abs(idx_of[goal] - idx_of[u]))

    seen: set[str] = {start}
    closed: list[str] = []
    parent: dict[str, str | None] = {start: None}
    g_score: dict[str, float | int] = {start: 0}
    pq: list[tuple[float, int, str]] = [(h_val(start), 0, start)]
    seq = 0

    while pq:
        rec.step()
        h_cur, _, u = heapq.heappop(pq)
        closed.append(u)
        rec.emit_graph(
            "expand",
            f"Expand {u} with heuristic h={round(h_cur, 2)}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=True,
            active_nodes=[u],
            visited_nodes=closed,
            frontier_nodes=[x for _, _, x in pq],
            extra=_graph_extra(pos),
            work_steps=1,
        )
        if u == goal:
            path = _reconstruct_node_path(parent, start, goal)
            rec.emit_graph(
                "found",
                f"Reached {goal} via {path} (path cost={_clean_num(g_score[goal])}).",
                4,
                nodes,
                edges,
                directed=directed,
                weighted=True,
                active_nodes=path,
                active_edges=_path_edges(path),
                visited_nodes=closed,
                extra=_graph_extra(pos),
            )
            return {"found": True, "start": start, "goal": goal, "cost": _clean_num(g_score[goal]), "path": path, "expanded": len(closed)}
        for v, w, _ in adj[u]:
            rec.step()
            if v not in seen:
                seen.add(v)
                parent[v] = u
                g_score[v] = g_score[u] + w
                seq += 1
                heapq.heappush(pq, (h_val(v), seq, v))

    rec.emit_graph("unreachable", f"Goal {goal} is unreachable from {start}.", 6, nodes, edges, directed=directed, weighted=True, visited_nodes=closed, extra=_graph_extra(pos))
    return {"found": False, "start": start, "goal": goal, "cost": None, "path": [], "expanded": len(closed)}


# ---------------------------------------------------------------------------
# Catalog Presets, Metadata Builders, and Registry Exports
# ---------------------------------------------------------------------------


def _tree_spec(
    title: str,
    best: str,
    avg: str,
    worst: str,
    space: str,
    note: str,
    code: tuple[str, ...],
    params: dict,
    *,
    view: str = "graph",
    prereqs: tuple[str, ...] = ("Binary tree representation",),
    tags: tuple[str, ...] = ("tree",),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="tree_heap",
        best=best,
        average=avg,
        worst=worst,
        space=space,
        note=note,
        pseudocode=code,
        family="tree_heap",
        view=view,
        input_mode="params",
        defaults={"params": params},
        prerequisites=prereqs,
        tags=tags,
    )


def _graph_spec(
    title: str,
    best: str,
    avg: str,
    worst: str,
    space: str,
    note: str,
    code: tuple[str, ...],
    graph_default: dict,
    *,
    view: str = "graph",
    params: dict | None = None,
    prereqs: tuple[str, ...] = ("Adjacency representation",),
    tags: tuple[str, ...] = ("graph",),
) -> Algorithm:
    defaults: dict = {"graph": graph_default}
    if params:
        defaults["params"] = params
    return Algorithm(
        title=title,
        category="graph_tsp",
        best=best,
        average=avg,
        worst=worst,
        space=space,
        note=note,
        pseudocode=code,
        family="graph_tsp",
        view=view,
        input_mode="graph",
        defaults=defaults,
        prerequisites=prereqs,
        tags=tags,
    )


_G_TRAVERSAL = {
    "nodes": ["A", "B", "C", "D", "E", "F"],
    "edges": [["A", "B", 1], ["A", "C", 1], ["B", "D", 1], ["B", "E", 1], ["C", "F", 1], ["E", "F", 1]],
    "directed": False,
    "start": "A",
    "goal": "F",
    "positions": {"A": [0, 1], "B": [1, 0], "C": [1, 2], "D": [2, 0], "E": [2, 1], "F": [2, 2]},
}

_G_WEIGHTED_POS = {
    "nodes": ["A", "B", "C", "D", "E", "F"],
    "edges": [["A", "B", 4], ["A", "C", 2], ["B", "D", 5], ["C", "B", 1], ["C", "D", 8], ["C", "E", 10], ["D", "E", 2], ["D", "F", 6], ["E", "F", 3]],
    "directed": True,
    "start": "A",
    "goal": "F",
    "positions": {"A": [0, 1], "B": [1, 0], "C": [1, 2], "D": [2, 0], "E": [2, 2], "F": [3, 1]},
}

_G_BELLMAN = {
    "nodes": ["S", "A", "B", "C", "D"],
    "edges": [["S", "A", 6], ["S", "B", 7], ["A", "C", 5], ["A", "B", 8], ["A", "D", -4], ["B", "C", -3], ["B", "D", 9], ["C", "A", -2], ["D", "S", 2], ["D", "C", 7]],
    "directed": True,
    "start": "S",
    "goal": "D",
}

_G_MST = {
    "nodes": ["A", "B", "C", "D", "E"],
    "edges": [["A", "B", 2], ["A", "C", 3], ["B", "C", 1], ["B", "D", 4], ["C", "E", 5], ["D", "E", 2]],
    "directed": False,
    "start": "A",
    "goal": "E",
    "positions": {"A": [0, 1], "B": [1, 0], "C": [1, 2], "D": [2, 0], "E": [2, 2]},
}

_G_DAG = {
    "nodes": ["A", "B", "C", "D", "E", "F"],
    "edges": [["A", "B", 3], ["A", "C", 2], ["B", "D", 4], ["C", "B", 1], ["C", "E", 5], ["D", "F", 2], ["E", "D", -2], ["E", "F", 6]],
    "directed": True,
    "start": "A",
    "goal": "F",
    "positions": {"A": [0, 1], "B": [1, 0], "C": [1, 2], "D": [2, 0], "E": [2, 2], "F": [3, 1]},
}

_G_SCC = {
    "nodes": ["A", "B", "C", "D", "E", "F", "G"],
    "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["B", "D", 1], ["D", "E", 1], ["E", "F", 1], ["F", "D", 1], ["F", "G", 1]],
    "directed": True,
    "start": "A",
    "goal": "G",
}

_G_BRIDGES = {
    "nodes": ["0", "1", "2", "3", "4", "5"],
    "edges": [["0", "1", 1], ["1", "2", 1], ["2", "0", 1], ["1", "3", 1], ["3", "4", 1], ["4", "5", 1], ["5", "3", 1]],
    "directed": False,
    "start": "0",
    "goal": "5",
}

_G_BIPARTITE = {
    "nodes": ["U1", "U2", "U3", "V1", "V2", "V3"],
    "edges": [["U1", "V1", 1], ["U1", "V2", 1], ["U2", "V1", 1], ["U2", "V3", 1], ["U3", "V2", 1], ["U3", "V3", 1]],
    "directed": False,
    "start": "U1",
    "goal": "V3",
    "positions": {"U1": [0, 0], "U2": [0, 1], "U3": [0, 2], "V1": [2, 0], "V2": [2, 1], "V3": [2, 2]},
}

_G_FLOW = {
    "nodes": ["S", "A", "B", "C", "D", "T"],
    "edges": [["S", "A", 10], ["S", "B", 8], ["A", "C", 7], ["A", "B", 2], ["B", "D", 9], ["C", "T", 10], ["D", "C", 4], ["D", "T", 10]],
    "directed": True,
    "start": "S",
    "goal": "T",
    "positions": {"S": [0, 1], "A": [1, 0], "B": [1, 2], "C": [2, 0], "D": [2, 2], "T": [3, 1]},
}

_G_EULER = {
    "nodes": ["A", "B", "C", "D", "E"],
    "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["A", "D", 1], ["D", "E", 1], ["E", "A", 1]],
    "directed": False,
    "start": "A",
    "goal": "E",
}

_G_HAMILTONIAN = {
    "nodes": ["A", "B", "C", "D", "E"],
    "edges": [["A", "B", 1], ["B", "C", 1], ["C", "D", 1], ["D", "E", 1], ["E", "A", 1], ["A", "C", 1], ["B", "D", 1]],
    "directed": False,
    "start": "A",
    "goal": "E",
}

_G_TSP = {
    "nodes": ["A", "B", "C", "D", "E"],
    "edges": [
        ["A", "B", 10], ["A", "C", 15], ["A", "D", 20], ["A", "E", 12],
        ["B", "C", 35], ["B", "D", 25], ["B", "E", 18],
        ["C", "D", 30], ["C", "E", 22], ["D", "E", 14],
    ],
    "directed": False,
    "start": "A",
    "goal": "A",
    "positions": {"A": [0, 2], "B": [3, 0], "C": [6, 1], "D": [5, 4], "E": [1, 4]},
}

_G_ASTAR = {
    "nodes": ["S", "A", "B", "C", "D", "G"],
    "edges": [["S", "A", 3], ["S", "B", 4], ["A", "C", 4], ["B", "C", 2], ["B", "D", 5], ["C", "G", 5], ["D", "G", 3]],
    "directed": True,
    "start": "S",
    "goal": "G",
    "positions": {"S": [0, 2], "A": [2, 0], "B": [2, 3], "C": [5, 1], "D": [5, 4], "G": [8, 2]},
}


TREES_GRAPHS_CATALOG: dict[str, Algorithm] = {
    # --- 1.1 Binary Trees (15) ---
    "bt_preorder": _tree_spec(
        "Binary tree preorder traversal",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Depth-first traversal visiting root before left and right subtrees.",
        ("if node is null: return", "visit(node)", "preorder(node.left)", "preorder(node.right)"),
        {"tree": [1, 2, 3, 4, 5, None, 7]},
        tags=("binary-tree", "dfs", "traversal"),
    ),
    "bt_inorder": _tree_spec(
        "Binary tree inorder traversal",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Depth-first traversal visiting left subtree, root, then right subtree.",
        ("if node is null: return", "inorder(node.left)", "visit(node)", "inorder(node.right)"),
        {"tree": [4, 2, 6, 1, 3, 5, 7]},
        tags=("binary-tree", "dfs", "traversal"),
    ),
    "bt_postorder": _tree_spec(
        "Binary tree postorder traversal",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Depth-first traversal visiting both subtrees before the parent node.",
        ("if node is null: return", "postorder(node.left)", "postorder(node.right)", "visit(node)"),
        {"tree": [1, 2, 3, 4, 5, 6, 7]},
        tags=("binary-tree", "dfs", "traversal"),
    ),
    "bt_level_order": _tree_spec(
        "Binary tree level-order traversal",
        "O(n)", "O(n)", "O(n)", "O(w)",
        "Breadth-first traversal grouping nodes level by level using a FIFO queue.",
        ("push root to queue", "while queue non-empty:", "    pop node; record in current level", "    enqueue non-null children"),
        {"tree": [3, 9, 20, 4, 5, 15, 7]},
        tags=("binary-tree", "bfs", "traversal"),
    ),
    "bt_reverse_level": _tree_spec(
        "Binary tree reverse level-order",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Collects BFS levels top-down and reverses levels for bottom-up output.",
        ("if root is null: return []", "collect level nodes via BFS", "push each level onto stack", "reverse levels bottom-up"),
        {"tree": [1, 2, 3, 4, 5, 6, 7]},
        tags=("binary-tree", "bfs", "traversal"),
    ),
    "bt_height": _tree_spec(
        "Binary tree height",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Recursively computes tree height in nodes (empty=0, single=1; edge_height also returned).",
        ("if node is null: return 0", "lh = height(node.left); rh = height(node.right)", "return 1 + max(lh, rh)"),
        {"tree": [1, 2, 3, 4, None, None, 5, 6]},
        tags=("binary-tree", "recursion"),
    ),
    "bt_diameter": _tree_spec(
        "Binary tree diameter",
        "O(n)", "O(n²)", "O(n²)", "O(h²)",
        "Single-pass DFS finding the longest path (in edges) between any two nodes.",
        ("if node is null: return 0", "lh, rh = height(left), height(right)", "best = max(best, lh + rh)", "return 1 + max(lh, rh) and reconstruct best path"),
        {"tree": [1, 2, 3, 4, 5, None, None, 6, None, None, 7]},
        tags=("binary-tree", "dfs", "dp"),
    ),
    "bt_count_nodes": _tree_spec(
        "Binary tree node count",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Counts total vertices in a binary tree via divide-and-conquer.",
        ("if node is null: return 0", "lc = count(node.left); rc = count(node.right)", "return 1 + lc + rc"),
        {"tree": [10, 20, 30, 40, 50, 60]},
        tags=("binary-tree", "recursion"),
    ),
    "bt_count_leaves": _tree_spec(
        "Binary tree leaf count",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Counts nodes with no left and no right child.",
        ("if node is null: return 0", "if node.left is null and node.right is null: return 1", "return leaves(left) + leaves(right)"),
        {"tree": [1, 2, 3, 4, 5, None, 6, None, None, 7, 8]},
        tags=("binary-tree", "recursion"),
    ),
    "bt_identical": _tree_spec(
        "Identical binary trees check",
        "O(1)", "O(n)", "O(n)", "O(h)",
        "Verifies two binary trees match in both topology and node values side by side.",
        ("if a is null and b is null: return true", "if one is null: return false", "if a.val != b.val: return false", "return identical(a.left, b.left) and identical(a.right, b.right)"),
        {"tree_a": [1, 2, 3, 4, 5], "tree_b": [1, 2, 3, 4, 5]},
        tags=("binary-tree", "comparison"),
    ),
    "bt_symmetric": _tree_spec(
        "Symmetric binary tree check",
        "O(1)", "O(n)", "O(n)", "O(h)",
        "Checks whether a binary tree is a mirror reflection of itself around its root.",
        ("if root is null: return true", "if one mirror node is null: return false", "if a.val != b.val: return false", "return mirror(a.left, b.right) and mirror(a.right, b.left)"),
        {"tree": [1, 2, 2, 3, 4, 4, 3]},
        tags=("binary-tree", "symmetry"),
    ),
    "bt_lca": _tree_spec(
        "Binary tree lowest common ancestor",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Finds the deepest node having both target nodes p and q as descendants (verifies existence).",
        ("if node is null: return null", "if node in {p, q}: return node", "L = lca(left); R = lca(right)", "if L and R: return node; else return L or R"),
        {"tree": [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], "p": 5, "q": 4},
        tags=("binary-tree", "lca", "dfs"),
    ),
    "bt_boundary": _tree_spec(
        "Binary tree boundary traversal",
        "O(n)", "O(n)", "O(n)", "O(h)",
        "Anti-clockwise perimeter: root, left non-leaf spine, leaves left-to-right, and reversed right spine.",
        ("add root if non-null", "walk left boundary excluding leaves", "collect all leaves left-to-right", "walk right boundary excluding leaves in reverse"),
        {"tree": [1, 2, 3, 4, 5, 6, None, None, None, 7, 8, 9, 10]},
        tags=("binary-tree", "traversal"),
    ),
    "bt_vertical_order": _tree_spec(
        "Binary tree vertical order",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n)",
        "Groups nodes by horizontal column offset (left=-1, right=+1) in BFS top-to-bottom order.",
        ("enqueue (root, col=0)", "while queue non-empty: pop (node, col)", "append node to columns[col]; push children col±1", "emit columns sorted from min to max col"),
        {"tree": [3, 9, 20, 4, 5, 15, 7]},
        tags=("binary-tree", "bfs", "hashing"),
    ),
    "bt_zigzag": _tree_spec(
        "Binary tree zigzag level order",
        "O(n)", "O(n)", "O(n)", "O(w)",
        "Alternates level-order direction between left-to-right and right-to-left on consecutive levels.",
        ("enqueue root; left_to_right = true", "while queue non-empty:", "    collect level nodes", "    append level (reversed if !left_to_right); flip flag"),
        {"tree": [3, 9, 20, 4, 5, 15, 7]},
        tags=("binary-tree", "bfs", "spiral"),
    ),
    # --- 1.2 BST (7) ---
    "bst_insertion": _tree_spec(
        "BST insertion",
        "O(1)", "O(log n)", "O(n)", "O(1)",
        "Inserts keys into a Binary Search Tree by descending left (<) or right (>) to a null leaf link.",
        ("if root is null: create root", "while curr != null:", "    compare key with curr.val", "    if smaller and left null: attach left", "    if larger and right null: attach right", "skip duplicates"),
        {"values": [50, 30, 70, 20, 40, 60, 80], "inserts": [35, 65, 25]},
        prereqs=("Binary search tree invariant",),
        tags=("bst", "insertion"),
    ),
    "bst_deletion": _tree_spec(
        "BST deletion",
        "O(1)", "O(log n)", "O(n)", "O(h)",
        "Deletes keys from a BST covering 0-child, 1-child, and 2-child (inorder successor) cases.",
        ("if node is null: return null", "if key < node.val: delete in left", "if key > node.val: delete in right", "if <= 1 child: splice child", "replace with inorder successor and delete successor", "return updated tree"),
        {"values": [50, 30, 70, 20, 40, 60, 80], "deletes": [20, 30, 50]},
        prereqs=("Binary search tree invariant",),
        tags=("bst", "deletion"),
    ),
    "bst_min_max": _tree_spec(
        "BST minimum & maximum",
        "O(1)", "O(log n)", "O(n)", "O(1)",
        "Follows the leftmost spine for minimum and rightmost spine for maximum in a BST.",
        ("if root is null: return none", "walk curr = curr.left until left is null", "record minimum", "walk curr = curr.right until right is null", "record maximum"),
        {"values": [50, 30, 70, 20, 40, 60, 80, 10]},
        prereqs=("Binary search tree invariant",),
        tags=("bst", "search"),
    ),
    "bst_successor_predecessor": _tree_spec(
        "BST inorder successor & predecessor",
        "O(1)", "O(log n)", "O(n)", "O(1)",
        "Finds floor predecessor and ceiling successor in O(h) even when the target key is absent.",
        ("curr = root; pred = succ = null", "if key < curr.val: succ = curr; go left", "if key > curr.val: pred = curr; go right", "if equal: check max(left) & min(right)", "return predecessor and successor"),
        {"values": [50, 30, 70, 20, 40, 60, 80], "key": 40},
        prereqs=("Binary search tree invariant",),
        tags=("bst", "search"),
    ),
    "bst_validate": _tree_spec(
        "Validate binary search tree",
        "O(1)", "O(n)", "O(n)", "O(h)",
        "Checks strict BST invariant (low < val < high) across all subtrees, catching cross-level violations.",
        ("if node is null: return true", "if not (low < node.val < high): return false", "return validate(left, low, node.val) and validate(right, node.val, high)"),
        {"tree": [10, 5, 15, None, None, 6, 20]},
        prereqs=("Binary search tree invariant",),
        tags=("bst", "validation"),
    ),
    "bst_from_traversals": _tree_spec(
        "Construct tree from preorder & inorder",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Reconstructs a unique binary tree / BST from preorder root picks and inorder subtree splits.",
        ("validate matching traversal lengths & keys", "pick next root from preorder", "split inorder at root index; recurse left & right"),
        {"preorder": [30, 20, 10, 25, 40, 35, 50], "inorder": [10, 20, 25, 30, 35, 40, 50]},
        prereqs=("Preorder and inorder traversals",),
        tags=("bst", "binary-tree", "divide-and-conquer"),
    ),
    "sorted_array_to_bst": _tree_spec(
        "Sorted array to balanced BST",
        "O(n)", "O(n)", "O(n)", "O(log n)",
        "Recursively chooses the middle element as root to construct a height-balanced BST.",
        ("if lo > hi: return null", "mid = (lo + hi) // 2; root = vals[mid]", "root.left = build(lo, mid-1); root.right = build(mid+1, hi)"),
        {"values": [-10, -3, 0, 5, 9, 12, 18]},
        prereqs=("Sorted array",),
        tags=("bst", "divide-and-conquer", "balanced"),
    ),
    # --- 1.3 Advanced Trees (10) ---
    "avl_tree": _tree_spec(
        "AVL self-balancing tree",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "Height-balanced BST maintaining |bf| <= 1 via LL, RR, LR, and RL single/double rotations.",
        ("if ops empty: done", "BST insert/delete recursively", "update node height & balance factor", "if |bf| > 1: perform LL/RR/LR/RL rotation", "emit balanced tree"),
        {"inserts": [10, 20, 30, 40, 50, 25]},
        prereqs=("BST operations", "Tree rotations"),
        tags=("avl", "balanced-tree", "rotations"),
    ),
    "rb_tree": _tree_spec(
        "Red-black tree insertion",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "CLRS Red-Black Tree balancing via red/black recoloring and rotations; enforces uniform black-height.",
        ("if keys empty: done", "BST insert new node colored RED", "while parent is RED:", "    if uncle is RED: recolor parent, uncle, grandparent", "    else: rotate triangle/line & recolor", "force root BLACK"),
        {"keys": [10, 20, 30, 15, 25, 5, 1]},
        prereqs=("BST operations", "Tree rotations"),
        tags=("red-black", "balanced-tree"),
    ),
    "splay_tree": _tree_spec(
        "Splay tree (Zig / Zig-Zig / Zig-Zag)",
        "O(1)", "O(log n)*", "O(n)", "O(n)",
        "Self-adjusting BST that moves each inserted or accessed node to the root (*amortized O(log n)).",
        ("if empty: done", "insert or locate key/nearest node", "access node x", "splay x to root via Zig, Zig-Zig, or Zig-Zag rotations"),
        {"ops": [["insert", 10], ["insert", 20], ["insert", 30], ["insert", 40], ["insert", 25], ["search", 10]]},
        prereqs=("BST rotations",),
        tags=("splay-tree", "amortized"),
    ),
    "b_tree": _tree_spec(
        "B-Tree (proactive split)",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "Multi-way search tree of minimum degree t keeping all leaves at identical depth via proactive child splits.",
        ("if keys empty: done", "if root full (2t-1 keys): split root", "split full child before descending", "insert key into non-full leaf"),
        {"t": 2, "keys": [10, 20, 5, 6, 12, 30, 7, 17, 3, 25]},
        prereqs=("Multi-way search trees",),
        tags=("b-tree", "disk-index"),
    ),
    "b_plus_tree": _tree_spec(
        "B+ Tree (leaf-linked index)",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "Database index tree storing all records in a sorted linked leaf chain with separator keys in internal nodes.",
        ("if keys empty: done", "insert key sorted in target leaf", "if leaf overflows: split & copy up min right key", "if internal overflows: split & push up median", "update root if split propagates"),
        {"order": 4, "keys": [5, 15, 25, 35, 45, 10, 20, 30, 40]},
        prereqs=("B-Tree splitting",),
        tags=("b-plus-tree", "database-index"),
    ),
    "trie_ops": _tree_spec(
        "Trie (Prefix Tree) operations",
        "O(L)", "O(L)", "O(L)", "O(N·L)",
        "Character-by-character prefix tree supporting insert, exact search, prefix query, and branch-pruning delete.",
        ("start at root '*'", "for insert: create missing character edges; mark end", "for search: walk chars & check end marker", "for search/prefix: report match", "for starts_with: verify prefix path exists", "for delete: unmark end & prune dead nodes"),
        {"ops": [["insert", "cat"], ["insert", "car"], ["insert", "card"], ["insert", "care"], ["insert", "dog"], ["search", "car"], ["search", "cab"], ["starts_with", "ca"]]},
        prereqs=("Trees & strings",),
        tags=("trie", "prefix-tree", "strings"),
    ),
    "segment_tree": _tree_spec(
        "Segment tree (range query & update)",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "Binary tree over array intervals supporting O(log n) range queries (sum/min/max) and point updates.",
        ("if array empty: return", "recursively build left/right interval halves", "aggregate child values", "query overlapping intervals in O(log n)", "update leaf and recompute ancestors"),
        {"values": [1, 3, 5, 7, 9, 11], "mode": "sum", "ops": [["query", 1, 3], ["update", 1, 10], ["query", 1, 3]]},
        prereqs=("Divide and conquer",),
        tags=("segment-tree", "range-query"),
    ),
    "fenwick_bit": _tree_spec(
        "Fenwick tree (Binary Indexed Tree)",
        "O(log n)", "O(log n)", "O(log n)", "O(n)",
        "1-based implicit tree using i += i & -i for updates and i -= i & -i for prefix sums (0-based external indices).",
        ("if empty: done", "add delta upward via i += i & -i", "query prefix sum downward via i -= i & -i", "answer prefix(idx)", "answer range(l, r) = prefix(r) - prefix(l - 1)"),
        {"values": [2, 1, 1, 3, 2, 3, 4, 5, 6, 7], "ops": [["prefix", 5], ["range", 2, 6], ["add", 3, 6], ["prefix", 5]]},
        view="structure",
        prereqs=("Bitwise lowbit (i & -i)",),
        tags=("fenwick", "bit", "range-query"),
    ),
    "sparse_table": _tree_spec(
        "Sparse table (O(1) static RMQ)",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n log n)",
        "Precomputes power-of-2 overlapping subintervals for O(1) idempotent range min/max queries.",
        ("if empty: done", "fill base level k=0 with input values", "for k >= 1: st[k][i] = op(st[k-1][i], st[k-1][i+2^(k-1)])", "for query [l, r]: k = floor(log2(r - l + 1))", "return op(st[k][l], st[k][r - 2^k + 1])"),
        {"values": [7, 2, 3, 0, 5, 10, 3, 12, 18], "mode": "min", "queries": [[0, 4], [4, 7], [1, 8]]},
        view="table",
        prereqs=("Idempotent operators", "Powers of 2"),
        tags=("sparse-table", "rmq", "dp"),
    ),
    "lca_binary_lifting": _tree_spec(
        "LCA via binary lifting",
        "O(log n)", "O(log n)", "O(log n)", "O(n log n)",
        "Precomputes 2^k-th ancestor table up[u][k] to answer tree Lowest Common Ancestor queries in O(log n).",
        ("if empty: done", "DFS/BFS depths and DP table up[u][k] = up[up[u][k-1]][k-1]", "lift deeper node by binary powers of depth difference", "if u == v: return u", "lift both downward from k=LOG-1..0; return up[u][0]"),
        {
            "root": "0",
            "edges": [["0", "1"], ["0", "2"], ["1", "3"], ["1", "4"], ["2", "5"], ["2", "6"], ["4", "7"], ["4", "8"]],
            "queries": [["7", "8"], ["7", "3"], ["7", "6"]],
        },
        prereqs=("Tree DFS", "Dynamic programming"),
        tags=("lca", "binary-lifting", "tree"),
    ),
    # --- 1.4 Heaps (7) ---
    "min_heap_ops": _tree_spec(
        "Binary min-heap operations",
        "O(1)", "O(log n)", "O(log n)", "O(n)",
        "Array-backed complete binary tree maintaining parent <= children across insert, extract_min, and decrease_key.",
        ("initialize empty heap", "insert: append at end", "sift up while smaller than parent", "extract_min: pop root, move tail to root", "sift down while larger than smaller child", "update_key: re-sift up/down"),
        {"ops": [["insert", 15], ["insert", 5], ["insert", 20], ["insert", 3], ["insert", 8], ["extract"], ["extract"]]},
        view="structure",
        prereqs=("Complete binary tree indexing",),
        tags=("heap", "priority-queue"),
    ),
    "max_heap_ops": _tree_spec(
        "Binary max-heap operations",
        "O(1)", "O(log n)", "O(log n)", "O(n)",
        "Array-backed complete binary tree maintaining parent >= children across insert, extract_max, and increase_key.",
        ("initialize empty heap", "insert: append at end", "sift up while larger than parent", "extract_max: pop root, move tail to root", "sift down while smaller than larger child", "update_key: re-sift up/down"),
        {"ops": [["insert", 15], ["insert", 5], ["insert", 20], ["insert", 3], ["insert", 8], ["extract"], ["extract"]]},
        view="structure",
        prereqs=("Complete binary tree indexing",),
        tags=("heap", "priority-queue"),
    ),
    "build_heapify": _tree_spec(
        "Floyd bottom-up heapify",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Builds a binary heap in linear O(n) time by sifting down internal nodes from n//2 - 1 down to 0.",
        ("if n <= 1: already a heap", "for i from n // 2 - 1 down to 0:", "    sift_down(heap, i, n)"),
        {"values": [15, 3, 17, 10, 84, 19, 6, 22, 9], "mode": "min"},
        view="structure",
        prereqs=("Binary heap property",),
        tags=("heap", "heapify", "linear-time"),
    ),
    "kth_largest_heap": _tree_spec(
        "Kth largest element (size-k min-heap)",
        "O(n)", "O(n log k)", "O(n log k)", "O(k)",
        "Maintains a min-heap of the k largest seen elements; the heap root is the kth largest.",
        ("validate 1 <= k <= n", "if len(heap) < k: push value", "else if value > heap[0]: replace root", "sift down to restore min-heap; return heap[0]"),
        {"values": [3, 2, 1, 5, 6, 4], "k": 2},
        view="structure",
        prereqs=("Min-heap",),
        tags=("heap", "selection"),
    ),
    "kth_smallest_heap": _tree_spec(
        "Kth smallest element (size-k max-heap)",
        "O(n)", "O(n log k)", "O(n log k)", "O(k)",
        "Maintains a max-heap of the k smallest seen elements; the heap root is the kth smallest.",
        ("validate 1 <= k <= n", "if len(heap) < k: push value", "else if value < heap[0]: replace root", "sift down to restore max-heap; return heap[0]"),
        {"values": [7, 10, 4, 3, 20, 15], "k": 3},
        view="structure",
        prereqs=("Max-heap",),
        tags=("heap", "selection"),
    ),
    "merge_k_sorted": _tree_spec(
        "Merge k sorted lists (min-heap)",
        "O(N log k)", "O(N log k)", "O(N log k)", "O(k)",
        "Keeps one frontier element per list in a min-heap, extracting the global minimum in O(log k) per item.",
        ("create empty min-heap", "push first element (val, list_idx, 0) of each non-empty list", "while heap non-empty:", "    pop min, append to output, push next from same list"),
        {"lists": [[1, 4, 5], [1, 3, 4], [2, 6]]},
        view="structure",
        prereqs=("Min-heap",),
        tags=("heap", "k-way-merge"),
    ),
    "top_k_frequent": _tree_spec(
        "Top-k frequent elements (heap)",
        "O(n)", "O(n log n)", "O(n log n)", "O(n)",
        "Counts frequencies with a hash map and retains the top k pairs using a size-k min-heap.",
        ("count frequencies of all values", "maintain size-k min-heap of (freq, val)", "push or replace when (freq, val) > heap[0]", "sort retained pairs descending by frequency"),
        {"values": [1, 1, 1, 2, 2, 3, 4, 4, 4, 4, 5], "k": 2},
        view="structure",
        prereqs=("Hash counting", "Min-heap"),
        tags=("heap", "frequency"),
    ),
    # --- 2.1 Graph Traversal (8) ---
    "graph_bfs": _graph_spec(
        "Breadth-first search (Graph BFS)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Explores vertices in non-decreasing hop distance from start using a FIFO queue.",
        ("if empty: return; enqueue start", "while queue non-empty:", "    pop u; record visit", "    for each neighbor v of u:", "        if unvisited: mark dist[v] = dist[u] + 1; enqueue v"),
        _G_TRAVERSAL,
        tags=("bfs", "traversal"),
    ),
    "graph_dfs_recursive": _graph_spec(
        "Depth-first search (recursive)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Recursively explores as deep as possible along each branch, recording discovery (tin) and finish (tout) times.",
        ("if empty: return", "mark u visited; tin[u] = ++timer", "for each neighbor v of u:", "    if v unvisited: parent[v] = u; dfs(v)", "tout[u] = ++timer"),
        _G_TRAVERSAL,
        tags=("dfs", "recursion", "traversal"),
    ),
    "graph_dfs_iterative": _graph_spec(
        "Depth-first search (iterative stack)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Explicit stack-based DFS pushing neighbors in reverse order to mirror recursive traversal order.",
        ("push (start, null) onto stack", "while stack non-empty:", "    pop u; if visited: continue; mark visited", "    push unvisited neighbors in reverse order"),
        _G_TRAVERSAL,
        tags=("dfs", "stack", "traversal"),
    ),
    "connected_components": _graph_spec(
        "Connected components (undirected)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Finds all maximal connected subgraphs in an undirected graph via repeated BFS sweeps.",
        ("if empty: return 0", "for each vertex u:", "    if u unvisited:", "        BFS from u to collect component"),
        {
            "nodes": ["A", "B", "C", "D", "E", "F"],
            "edges": [["A", "B", 1], ["B", "C", 1], ["D", "E", 1]],
            "directed": False,
            "start": "A",
            "goal": "F",
        },
        tags=("components", "bfs"),
    ),
    "cycle_undirected": _graph_spec(
        "Cycle detection (undirected graph)",
        "O(1)", "O(V + E)", "O(V + E)", "O(V)",
        "Uses DFS tracking parent edge ID so parallel edges and self-loops are accurately detected as cycles.",
        ("if empty: no cycle", "visit u in DFS", "for each incident edge (u, v, eid):", "    if eid != parent_eid and v visited: return cycle", "no cycle found"),
        _G_TRAVERSAL,
        tags=("cycle-detection", "dfs"),
    ),
    "cycle_directed": _graph_spec(
        "Cycle detection (directed 3-color DFS)",
        "O(1)", "O(V + E)", "O(V + E)", "O(V)",
        "3-color DFS (unvisited, visiting/gray, finished/black) detecting back-edges onto the active recursion stack.",
        ("if empty: no cycle", "color[u] = GRAY (active stack)", "for v in adj[u]:", "    if color[v] == GRAY: back-edge -> cycle!", "mark BLACK after exploring all outgoing edges"),
        {
            "nodes": ["A", "B", "C", "D"],
            "edges": [["A", "B", 1], ["B", "C", 1], ["C", "A", 1], ["C", "D", 1]],
            "directed": True,
            "start": "A",
            "goal": "D",
        },
        tags=("cycle-detection", "dfs", "directed"),
    ),
    "bipartite_check": _graph_spec(
        "Bipartite graph check (2-coloring)",
        "O(1)", "O(V + E)", "O(V + E)", "O(V)",
        "BFS 2-coloring across all connected components; detects odd-length cycles on color conflicts.",
        ("if empty: trivially bipartite", "for uncolored root: color[root] = 0; enqueue", "while queue non-empty: pop u", "    color unvisited v = 1 - color[u]", "    if color[v] == color[u]: odd cycle conflict!"),
        _G_BIPARTITE,
        tags=("bipartite", "coloring", "bfs"),
    ),
    "graph_adj_matrix_bfs": _graph_spec(
        "Adjacency matrix BFS",
        "O(V²)", "O(V²)", "O(V²)", "O(V²)",
        "Constructs an explicit V x V adjacency matrix and scans each dequeued vertex's matrix row.",
        ("if empty: return", "build V x V adjacency matrix M", "enqueue start", "pop u; scan row M[u][0..V-1] for unvisited neighbors"),
        _G_TRAVERSAL,
        tags=("bfs", "adjacency-matrix"),
    ),
    # --- 2.2 Shortest Path (6) ---
    "dijkstra": _graph_spec(
        "Dijkstra shortest path",
        "O((V+E) log V)", "O((V+E) log V)", "O((V+E) log V)", "O(V + E)",
        "Greedy min-heap shortest paths from start; requires non-negative edge weights.",
        ("if empty: return; dist[start] = 0", "while min-heap non-empty:", "    pop settled vertex u with min dist", "    for each edge (u, v, w):", "        if dist[u] + w < dist[v]: update & push", "reconstruct shortest path to goal"),
        _G_WEIGHTED_POS,
        prereqs=("Non-negative edge weights", "Min-heap"),
        tags=("shortest-path", "greedy", "dijkstra"),
    ),
    "bellman_ford": _graph_spec(
        "Bellman-Ford shortest path",
        "O(E)", "O(VE)", "O(VE)", "O(V)",
        "Relaxes all edges up to V-1 rounds supporting negative weights, and detects reachable negative cycles.",
        ("if empty: return; dist[start] = 0", "repeat V - 1 rounds:", "    relax every edge (u, v, w)", "check V-th round for negative cycle:", "    if edge still relaxes: trace negative cycle"),
        _G_BELLMAN,
        tags=("shortest-path", "dp", "negative-weights"),
    ),
    "floyd_warshall": _graph_spec(
        "Floyd-Warshall APSP",
        "O(V³)", "O(V³)", "O(V³)", "O(V²)",
        "Dynamic programming computing all-pairs shortest distances via intermediate vertices k = 0..V-1.",
        ("initialize V x V distance matrix", "for k from 0 to V - 1:", "    for i, j in V x V:", "        dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])"),
        _G_WEIGHTED_POS,
        view="table",
        tags=("apsp", "dp", "matrix"),
    ),
    "johnson_apsp": _graph_spec(
        "Johnson's all-pairs shortest paths",
        "O(V + E)", "O(VE log V + V²)", "O(V² log V + VE log V)", "O(V² + E)",
        "Reweights negative edges to >= 0 using Bellman-Ford potentials h[v], then runs V-source Dijkstra.",
        ("if empty: return", "run Bellman-Ford from virtual source for potentials h", "reweight w'(u,v) = w(u,v) + h[u] - h[v] >= 0", "for each vertex s:", "    run Dijkstra and restore d(s,t) = d'(s,t) - h[s] + h[t]"),
        _G_DAG,
        view="table",
        prereqs=("Bellman-Ford", "Dijkstra"),
        tags=("apsp", "reweighting", "sparse-graphs"),
    ),
    "dag_shortest_path": _graph_spec(
        "DAG shortest path (topological relax)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Computes topological order and relaxes outgoing edges in one linear pass (allows negative edge weights).",
        ("if empty: return", "compute topological order (reject cycles)", "dist[start] = 0", "for u in topo_order: relax all (u -> v, w)"),
        _G_DAG,
        prereqs=("Directed Acyclic Graph", "Topological sort"),
        tags=("shortest-path", "dag", "linear-time"),
    ),
    "unweighted_shortest_path": _graph_spec(
        "Unweighted shortest path (BFS)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Finds fewest-hop paths from start in unit-weight graphs using breadth-first search.",
        ("if empty: return", "dist[start] = 0; enqueue start", "pop u; explore unvisited neighbors", "set dist[v] = dist[u] + 1; parent[v] = u", "reconstruct shortest hop path to goal"),
        _G_TRAVERSAL,
        tags=("shortest-path", "bfs", "unweighted"),
    ),
    # --- 2.3 MST (3) ---
    "prim_mst": _graph_spec(
        "Prim's minimum spanning tree",
        "O(E log V)", "O(E log V)", "O(E log V)", "O(V + E)",
        "Grows the MST from a starting vertex by greedily selecting the minimum-weight cut edge via min-heap.",
        ("if empty: return", "push (0, start) to min-heap", "pop lightest edge (u, v) to unvisited v", "add (u, v) to MST; push outgoing edges of v"),
        _G_MST,
        prereqs=("Undirected weighted graph", "Cut property"),
        tags=("mst", "greedy", "prim"),
    ),
    "kruskal_mst": _graph_spec(
        "Kruskal's minimum spanning tree",
        "O(E log E)", "O(E log E)", "O(E log E)", "O(V)",
        "Sorts all undirected edges ascending by weight and greedily adds edges that do not form a cycle via DSU.",
        ("if empty: return", "sort edges ascending by weight", "if find(u) == find(v): skip cycle edge", "else: union(u, v) and add edge to MST", "emit final MST/forest"),
        _G_MST,
        prereqs=("Disjoint Set Union", "Cycle property"),
        tags=("mst", "greedy", "kruskal"),
    ),
    "boruvka_mst": _graph_spec(
        "Borůvka's minimum spanning tree",
        "O(E log V)", "O(E log V)", "O(E log V)", "O(V)",
        "Simultaneously picks the lightest outgoing edge per component in O(log V) parallel-style phases.",
        ("if empty: return", "each vertex starts as its own DSU component", "find cheapest outgoing edge per component", "merge selected edges across components until <= 1 tree", "emit MST/forest"),
        _G_MST,
        prereqs=("Disjoint Set Union",),
        tags=("mst", "greedy", "boruvka"),
    ),
    # --- 2.4 Advanced Graph (15) ---
    "topological_sort_dfs": _graph_spec(
        "Topological sort (DFS post-order)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Orders DAG vertices so every edge u -> v has u before v by reversing DFS finish times; detects cycles.",
        ("if empty: return []", "DFS with 3 colors (0/1/2)", "if back-edge to active GRAY node: abort (cycle)", "append u on finish; reverse list at end"),
        _G_DAG,
        prereqs=("Directed Acyclic Graph",),
        tags=("toposort", "dfs", "dag"),
    ),
    "kahn_toposort": _graph_spec(
        "Kahn's topological sort (indegree queue)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Iteratively removes zero-indegree vertices and decrements neighbor indegrees; detects cycles if leftover nodes remain.",
        ("if empty: return []", "compute indegree[v]; enqueue indegree == 0", "while queue non-empty: pop u, append to order", "decrement neighbor indegrees; enqueue new zeros", "if len(order) < V: graph has a cycle"),
        _G_DAG,
        prereqs=("Directed Acyclic Graph",),
        tags=("toposort", "bfs", "dag"),
    ),
    "kosaraju_scc": _graph_spec(
        "Kosaraju's strongly connected components",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V + E)",
        "Two-pass DFS: collects finish stack on G, then pops in reverse finish order on transpose graph G^T.",
        ("if empty: return []", "Pass 1: DFS on G to build finish stack", "transpose all edges to build G^T", "Pass 2: pop stack, DFS on G^T", "each DFS tree in G^T is an SCC"),
        _G_SCC,
        prereqs=("Directed DFS", "Transpose graph"),
        tags=("scc", "dfs", "directed"),
    ),
    "tarjan_scc": _graph_spec(
        "Tarjan's strongly connected components",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Single-pass DFS maintaining discovery index, lowlink, and an active stack to pop SCCs at root low == disc.",
        ("if empty: return []", "disc[u] = low[u] = ++time; push u on stack", "for v in adj[u]: recurse or update low[u]", "if low[u] == disc[u]:", "    pop vertices up to u to form an SCC"),
        _G_SCC,
        prereqs=("Directed DFS", "Lowlink"),
        tags=("scc", "tarjan", "dfs"),
    ),
    "bridges_tarjan": _graph_spec(
        "Bridges in undirected graph (Tarjan)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Finds edges whose removal disconnects a component (low[v] > disc[u]), handling parallel edges via edge ID.",
        ("if empty: return []", "DFS computing disc[u] and low[u]", "skip parent edge by eid", "if low[v] > disc[u]: (u, v) is a bridge", "emit bridge summary"),
        _G_BRIDGES,
        prereqs=("Undirected DFS", "Lowlink"),
        tags=("bridges", "tarjan", "connectivity"),
    ),
    "articulation_points": _graph_spec(
        "Articulation points (cut vertices)",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V)",
        "Identifies vertices whose removal increases connected components: DFS root with >=2 children or low[v] >= disc[u].",
        ("if empty: return []", "DFS tracking disc[u] and low[u]", "for child v: recurse and update low[u]", "if non-root and low[v] >= disc[u]: u is cut vertex", "if root has >= 2 DFS children: u is cut vertex"),
        _G_BRIDGES,
        prereqs=("Undirected DFS", "Lowlink"),
        tags=("articulation-points", "tarjan", "connectivity"),
    ),
    "hierholzer_eulerian": _graph_spec(
        "Hierholzer's Eulerian path / circuit",
        "O(V + E)", "O(V + E)", "O(V + E)", "O(V + E)",
        "Validates degree & connectivity invariants (directed or undirected) and splices cycles in O(V+E) time.",
        ("validate connectivity & even/balanced degrees", "push start vertex onto stack", "while stack top has unused edge: push neighbor", "else pop stuck vertex onto trail", "reverse trail for Eulerian walk"),
        _G_EULER,
        prereqs=("Eulerian degree theorem",),
        tags=("eulerian", "hierholzer"),
    ),
    "hamiltonian_cycle": _graph_spec(
        "Hamiltonian cycle backtracking",
        "O(N)", "O(N!)", "O(N!)", "O(N)",
        "Backtracks over simple vertex paths visiting all V >= 3 vertices exactly once and closing back to start.",
        ("require V >= 3; start path at root", "try each unvisited neighbor v of path[-1]", "append v and mark visited", "if len(path) == V and edge to root exists: solved!", "backtrack if no extension succeeds"),
        _G_HAMILTONIAN,
        prereqs=("Backtracking",),
        tags=("hamiltonian", "backtracking", "np-complete"),
    ),
    "disjoint_set_union": _graph_spec(
        "Disjoint Set Union (Union-Find)",
        "O(α(V))", "O(α(V))", "O(α(V))", "O(V)",
        "Maintains dynamic connected sets across graph edges using path compression and union by rank.",
        ("initialize parent[u]=u, rank[u]=0", "for each edge (u, v):", "    union(find(u), find(v)) by rank with path compression"),
        _G_MST,
        view="structure",
        tags=("dsu", "union-find"),
    ),
    "graph_coloring_backtrack": _graph_spec(
        "Graph m-coloring (backtracking)",
        "O(V)", "O(m^V)", "O(m^V)", "O(V)",
        "Backtracks over vertex color assignments {0..m-1} ensuring no adjacent vertices share a color.",
        ("reject self-loops; handle empty graph", "for vertex u at index idx:", "    try color c in 0..m-1 unused by neighbors", "    recurse to idx + 1; unassign on failure", "report chromatic coloring or unsolvable"),
        _G_MST,
        params={"m": 3},
        prereqs=("Backtracking",),
        tags=("coloring", "backtracking", "csp"),
    ),
    "ford_fulkerson": _graph_spec(
        "Ford-Fulkerson max flow (DFS)",
        "O(V + E)", "O(E · max_flow)", "O(E · max_flow)", "O(V + E)",
        "Repeatedly pushes DFS augmenting paths through the residual network and extracts the exact min-cut.",
        ("validate non-negative capacities", "build residual forward/reverse edges", "while DFS finds residual s->t path:", "    augment flow along path and update residual caps; compute min-cut"),
        _G_FLOW,
        prereqs=("Residual networks", "Max-flow min-cut"),
        tags=("max-flow", "min-cut", "dfs"),
    ),
    "edmonds_karp": _graph_spec(
        "Edmonds-Karp max flow (BFS)",
        "O(VE²)", "O(VE²)", "O(VE²)", "O(V + E)",
        "Strongly polynomial O(VE²) Ford-Fulkerson variant selecting shortest augmenting paths via BFS; computes min-cut.",
        ("validate non-negative capacities", "build residual graph", "while BFS finds shortest residual s->t path:", "    push bottleneck flow along parent links & update residual; compute min-cut"),
        _G_FLOW,
        prereqs=("Residual networks", "BFS"),
        tags=("max-flow", "min-cut", "bfs"),
    ),
    "dinic_max_flow": _graph_spec(
        "Dinic's max flow (level graph + blocking flow)",
        "O(V + E)", "O(V²E)", "O(V²E)", "O(V + E)",
        "Constructs BFS level graphs and pushes blocking flows via DFS with current-arc pointers; computes min-cut.",
        ("validate non-negative capacities", "build residual graph", "while BFS builds level graph reaching sink:", "    push blocking flow via DFS with current-arc pointer; compute min-cut"),
        _G_FLOW,
        prereqs=("Level graphs", "Residual networks"),
        tags=("max-flow", "min-cut", "dinic"),
    ),
    "hopcroft_karp": _graph_spec(
        "Hopcroft-Karp bipartite matching",
        "O(V + E)", "O(E sqrt(V))", "O(E sqrt(V))", "O(V + E)",
        "Checks bipartiteness and computes maximum cardinality bipartite matching via multi-path BFS + DFS phases.",
        ("2-color graph to partition U and V", "BFS finds shortest augmenting path layers", "DFS augments vertex-disjoint paths along layers", "repeat phases while augmenting paths exist", "return maximum matching"),
        _G_BIPARTITE,
        prereqs=("Bipartite graphs", "Augmenting paths"),
        tags=("matching", "bipartite", "hopcroft-karp"),
    ),
    "transitive_closure": _graph_spec(
        "Transitive closure (Warshall)",
        "O(V³)", "O(V³)", "O(V³)", "O(V²)",
        "Reflexive transitive closure (reach[i][i] = 1) using Warshall's O(V³) bit-reachability DP.",
        ("initialize reach[i][i]=1 and edges reach[u][v]=1", "for k from 0 to V - 1:", "    for i from 0 to V - 1:", "        if reach[i][k]: reach[i][j] |= reach[k][j]"),
        _G_DAG,
        view="table",
        tags=("reachability", "warshall", "matrix"),
    ),
    # --- 2.5 TSP & Graph Pathfinding (9) ---
    "tsp_brute_force": _graph_spec(
        "TSP brute force (exact, N <= 8)",
        "O(N!)", "O(N!)", "O(N!)", "O(N)",
        "Evaluates all (N-1)! vertex permutations from start (bounded N <= 8) to guarantee the global optimal tour.",
        ("check N <= 8", "fix start vertex", "generate permutations of remaining N-1 vertices", "compute closed tour cost and keep minimum", "return optimal tour"),
        _G_TSP,
        prereqs=("Hamiltonian cycles",),
        tags=("tsp", "exact", "brute-force"),
    ),
    "tsp_backtracking": _graph_spec(
        "TSP backtracking (exact, N <= 8)",
        "O(N!)", "O(N!)", "O(N!)", "O(N)",
        "DFS permutation search (bounded N <= 8) pruning partial tours whose cost already meets or exceeds best.",
        ("check N <= 8", "start at root; track partial cost", "prune if non-negative partial_cost >= best_cost", "close tour at depth N and update best", "return optimal tour"),
        _G_TSP,
        prereqs=("Backtracking",),
        tags=("tsp", "exact", "backtracking"),
    ),
    "tsp_dp_held_karp": _graph_spec(
        "TSP Held-Karp bitmask DP (N <= 8)",
        "O(N² 2^N)", "O(N² 2^N)", "O(N² 2^N)", "O(N 2^N)",
        "Dynamic programming over visited bitmasks dp[mask][last] (bounded N <= 8) finding the exact minimum TSP tour.",
        ("check N <= 8; dp[1<<s][s] = 0", "for each visited mask containing s:", "    for last in mask: try extending to unvisited v", "close full_mask tours back to s", "reconstruct optimal tour via predecessors"),
        _G_TSP,
        prereqs=("Bitmask DP",),
        tags=("tsp", "exact", "dp", "held-karp"),
    ),
    "tsp_branch_bound": _graph_spec(
        "TSP branch & bound (N <= 8)",
        "O(N³)", "O(2^N)", "O(N · N!)", "O(N 2^N)",
        "Best-first search ordered by an admissible minimum-outgoing-edge lower bound (bounded N <= 8).",
        ("check N <= 8; compute initial lower bound", "pop lowest-bound partial tour from min-heap", "prune states with lb >= best_cost", "update incumbent when full tour closes", "return optimal tour"),
        _G_TSP,
        prereqs=("Admissible lower bounds", "Priority queue"),
        tags=("tsp", "exact", "branch-and-bound"),
    ),
    "tsp_nearest_neighbor": _graph_spec(
        "TSP nearest neighbor heuristic",
        "O(N²)", "O(N²)", "O(N²)", "O(N)",
        "Fast greedy TSP heuristic repeatedly moving to the closest unvisited vertex and returning to start.",
        ("start at start vertex", "repeat N - 1 times:", "    pick cheapest edge to an unvisited vertex", "    advance and accumulate cost", "close edge back to start"),
        _G_TSP,
        tags=("tsp", "heuristic", "greedy"),
    ),
    "tsp_simulated_annealing": _graph_spec(
        "TSP simulated annealing (seeded 2-opt)",
        "O(I · N)", "O(I · N)", "O(I · N)", "O(N)",
        "Deterministic seeded (default seed=42) 2-opt local search accepting uphill moves with cooling probability exp(-Δ/T) (bounded initial fallback).",
        ("build initial valid tour", "pick random 2-opt reversal [i..j]", "accept if shorter or with probability exp(-Δ/T)", "update global best tour; cool temperature", "return best tour found"),
        _G_TSP,
        params={"seed": 42},
        tags=("tsp", "metaheuristic", "simulated-annealing"),
    ),
    "tsp_genetic": _graph_spec(
        "TSP genetic algorithm (seeded OX1)",
        "O(G · P · N)", "O(G · P · N)", "O(G · P · N)", "O(P · N)",
        "Deterministic seeded (default seed=42) evolutionary TSP solver using Order Crossover (OX1) and swap mutation (bounded initial fallback).",
        ("seed population of valid tours", "tournament-select parents", "apply Order Crossover (OX1) & swap mutation", "preserve elite & record improved best tour", "return best tour"),
        _G_TSP,
        params={"seed": 42},
        tags=("tsp", "metaheuristic", "genetic-algorithm"),
    ),
    "graph_a_star": _graph_spec(
        "Graph A* search",
        "O(E)", "O((V+E) log V)", "O((V+E) log V)", "O(V + E)",
        "Informed best-first shortest path f(u) = g(u) + h(u) using Euclidean positions (or h=0 fallback when absent).",
        ("validate non-negative weights", "push start with f = h(start)", "pop lowest f(u) from min-heap", "if u == goal: reconstruct optimal path", "relax neighbors and push g(v) + h(v)", "report unreachable if open set empties"),
        _G_ASTAR,
        prereqs=("Admissible heuristics", "Dijkstra"),
        tags=("pathfinding", "a-star", "heuristic"),
    ),
    "graph_greedy_bfs": _graph_spec(
        "Graph greedy best-first search",
        "O(E)", "O((V+E) log V)", "O((V+E) log V)", "O(V)",
        "Expands the frontier vertex minimizing heuristic h(u) toward goal; fast but not guaranteed optimal.",
        ("if empty: return", "push start with key h(start)", "pop lowest h(u) vertex", "if u == goal: reconstruct discovered path", "enqueue unseen neighbors by h(v)", "report unreachable if frontier empties"),
        _G_ASTAR,
        prereqs=("Heuristic functions",),
        tags=("pathfinding", "greedy", "heuristic"),
    ),
}

TREES_GRAPHS_RUNNERS: dict[str, Callable] = {
    key: globals()[key] for key in TREES_GRAPHS_CATALOG
}
