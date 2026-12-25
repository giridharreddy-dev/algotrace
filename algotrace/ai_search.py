"""AI search algorithms on bounded 2D grids using the shared Recorder."""

import heapq
from collections import deque

MAX_GRID_ROWS = 12
MAX_GRID_COLS = 14
MAX_GRID_CELLS = 128

DIRS = ((-1, 0), (0, 1), (1, 0), (0, -1))


def _empty_cells(rows: int, cols: int, fill: int = 0) -> list[list[int]]:
    return [[fill for _ in range(cols)] for _ in range(rows)]


def grid_preset(name: str = "trap") -> dict:
    """Return a deterministic 7x10 grid demonstrating AI search trade-offs."""
    rows, cols = 7, 10
    cells = _empty_cells(rows, cols, 0)
    if name == "trap":
        for r, c in ((1, 4), (1, 5), (2, 5), (3, 5), (4, 5), (5, 4), (5, 5)):
            cells[r][c] = -1
        return {"rows": rows, "cols": cols, "start": [3, 1], "goal": [3, 8], "cells": cells}
    if name == "weighted":
        for r in range(2, 5):
            for c in range(3, 7):
                cells[r][c] = 6
        return {"rows": rows, "cols": cols, "start": [3, 1], "goal": [3, 8], "cells": cells}
    if name == "maze":
        walls = (
            (0, 3), (1, 3), (2, 3), (3, 3), (4, 3),
            (2, 6), (3, 6), (4, 6), (5, 6), (6, 6),
            (1, 5), (5, 1), (5, 2),
        )
        for r, c in walls:
            cells[r][c] = -1
        return {"rows": rows, "cols": cols, "start": [3, 1], "goal": [3, 8], "cells": cells}
    if name == "open":
        for r, c in ((2, 4), (4, 5)):
            cells[r][c] = -1
        return {"rows": rows, "cols": cols, "start": [3, 1], "goal": [3, 8], "cells": cells}
    if name == "blocked":
        for r in range(rows):
            cells[r][5] = -1
        return {"rows": rows, "cols": cols, "start": [3, 1], "goal": [3, 8], "cells": cells}
    raise ValueError("Choose a supported grid preset: trap, weighted, maze, open, or blocked.")


def validate_grid(grid: object) -> dict:
    """Validate and copy a 2D grid specification."""
    if not isinstance(grid, dict):
        raise ValueError("Grid must be a JSON object.")
    rows, cols = grid.get("rows"), grid.get("cols")
    if type(rows) is not int or type(cols) is not int:
        raise ValueError("Grid rows and cols must be integers.")
    if not 3 <= rows <= MAX_GRID_ROWS or not 3 <= cols <= MAX_GRID_COLS or rows * cols > MAX_GRID_CELLS:
        raise ValueError(
            f"Grid dimensions must be 3..{MAX_GRID_ROWS} rows, 3..{MAX_GRID_COLS} cols, and at most {MAX_GRID_CELLS} cells."
        )
    cells = grid.get("cells")
    if not isinstance(cells, list) or len(cells) != rows or any(not isinstance(row, list) or len(row) != cols for row in cells):
        raise ValueError("Grid cells must match rows x cols.")
    clean_cells = []
    for row in cells:
        clean_row = []
        for value in row:
            if type(value) is not int or value < -1 or value > 9:
                raise ValueError("Grid cells must be integers from -1 (wall) to 9 (terrain cost).")
            clean_row.append(value)
        clean_cells.append(clean_row)

    def read_point(key: str) -> list[int]:
        pt = grid.get(key)
        if not isinstance(pt, (list, tuple)) or len(pt) != 2 or any(type(v) is not int for v in pt):
            raise ValueError(f"Grid {key} must be [row, col].")
        r, c = pt
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"Grid {key} is outside the grid.")
        if clean_cells[r][c] == -1:
            raise ValueError(f"Grid {key} cannot be on a wall.")
        return [r, c]

    return {
        "rows": rows,
        "cols": cols,
        "start": read_point("start"),
        "goal": read_point("goal"),
        "cells": clean_cells,
    }


def _manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _step_cost(cells: list[list[int]], pos: tuple[int, int]) -> int:
    value = cells[pos[0]][pos[1]]
    return max(1, value)


def _reconstruct(parent: dict[tuple[int, int], tuple[int, int] | None], node: tuple[int, int]) -> list[list[int]]:
    path = []
    cur: tuple[int, int] | None = node
    while cur is not None:
        path.append([cur[0], cur[1]])
        cur = parent.get(cur)
    path.reverse()
    return path


def _grid_state(
    grid: dict,
    current: tuple[int, int] | None,
    open_nodes,
    closed_nodes,
    path: list[list[int]],
    scores: dict[tuple[int, int], tuple[int, int, int]],
    expanded: int,
    status: str,
    cost: int | None = None,
) -> dict:
    return {
        "grid": {
            "rows": grid["rows"],
            "cols": grid["cols"],
            "start": grid["start"],
            "goal": grid["goal"],
        },
        "current": list(current) if current is not None else None,
        "open": [list(pt) for pt in sorted(open_nodes)],
        "closed": [list(pt) for pt in sorted(closed_nodes)],
        "path": path,
        "scores": {f"{r},{c}": [g, h, f] for (r, c), (g, h, f) in scores.items()},
        "expanded": expanded,
        "cost": cost,
        "status": status,
    }


def initial_grid_state(grid: dict) -> dict:
    start = tuple(grid["start"])
    goal = tuple(grid["goal"])
    h = _manhattan(start, goal)
    return _grid_state(grid, start, [start], [], [], {start: (0, h, h)}, 0, "ready", 0)


def _neighbors(grid: dict, pos: tuple[int, int]):
    rows, cols, cells = grid["rows"], grid["cols"], grid["cells"]
    for dr, dc in DIRS:
        nr, nc = pos[0] + dr, pos[1] + dc
        if 0 <= nr < rows and 0 <= nc < cols and cells[nr][nc] != -1:
            yield (nr, nc)


def _idx(grid: dict, pos: tuple[int, int]) -> int:
    return pos[0] * grid["cols"] + pos[1]


def a_star(r, grid: dict):
    start, goal = tuple(grid["start"]), tuple(grid["goal"])
    cells = grid["cells"]
    h0 = _manhattan(start, goal)
    g_score = {start: 0}
    scores = {start: (0, h0, h0)}
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    open_set = {start}
    closed: set[tuple[int, int]] = set()
    heap: list[tuple[int, int, int, tuple[int, int]]] = [(h0, h0, 0, start)]
    seq = 1

    while heap:
        f_cur, _, _, current = heapq.heappop(heap)
        if current in closed:
            continue
        open_set.discard(current)
        closed.add(current)
        cur_g = g_score[current]
        cur_h = _manhattan(current, goal)
        r.event(
            "expand",
            f"Expand ({current[0]}, {current[1]}) with f={f_cur} (g={cur_g}, h={cur_h}).",
            3,
            (_idx(grid, current),),
            state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
        )
        if current == goal:
            path = _reconstruct(parent, goal)
            r.event(
                "found",
                f"Reached goal ({goal[0]}, {goal[1]}) with optimal cost {cur_g}.",
                4,
                tuple(_idx(grid, tuple(p)) for p in path),
                state=_grid_state(grid, goal, open_set, closed, path, scores, len(closed), "found", cur_g),
            )
            return {"found": True, "path": path, "cost": cur_g, "steps": len(path) - 1, "expanded": len(closed)}

        for nxt in _neighbors(grid, current):
            if nxt in closed:
                continue
            tentative_g = cur_g + _step_cost(cells, nxt)
            old_g = g_score.get(nxt)
            improved = old_g is None or r.compare(tentative_g, old_g, (_idx(grid, nxt),), 7) < 0
            if improved:
                g_score[nxt] = tentative_g
                parent[nxt] = current
                nh = _manhattan(nxt, goal)
                nf = tentative_g + nh
                scores[nxt] = (tentative_g, nh, nf)
                open_set.add(nxt)
                heapq.heappush(heap, (nf, nh, seq, nxt))
                seq += 1
                r.event(
                    "frontier",
                    f"Update ({nxt[0]}, {nxt[1]}): g={tentative_g}, h={nh}, f={nf}.",
                    7,
                    (_idx(grid, nxt),),
                    state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
                )

    r.event(
        "unreachable",
        "Open set is empty; no path reaches the goal.",
        8,
        (),
        state=_grid_state(grid, None, set(), closed, [], scores, len(closed), "unreachable", None),
    )
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": len(closed)}


def greedy_bfs(r, grid: dict):
    start, goal = tuple(grid["start"]), tuple(grid["goal"])
    cells = grid["cells"]
    h0 = _manhattan(start, goal)
    g_score = {start: 0}
    scores = {start: (0, h0, h0)}
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    seen = {start}
    open_set = {start}
    closed: set[tuple[int, int]] = set()
    heap: list[tuple[int, int, tuple[int, int]]] = [(h0, 0, start)]
    seq = 1

    while heap:
        cur_h, _, current = heapq.heappop(heap)
        open_set.discard(current)
        closed.add(current)
        cur_g = g_score[current]
        r.event(
            "expand",
            f"Expand ({current[0]}, {current[1]}) with heuristic h={cur_h} (g={cur_g}).",
            3,
            (_idx(grid, current),),
            state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
        )
        if current == goal:
            path = _reconstruct(parent, goal)
            r.event(
                "found",
                f"Reached goal ({goal[0]}, {goal[1]}) in {len(path) - 1} steps (cost {cur_g}).",
                4,
                tuple(_idx(grid, tuple(p)) for p in path),
                state=_grid_state(grid, goal, open_set, closed, path, scores, len(closed), "found", cur_g),
            )
            return {"found": True, "path": path, "cost": cur_g, "steps": len(path) - 1, "expanded": len(closed)}

        for nxt in _neighbors(grid, current):
            if nxt in seen:
                continue
            seen.add(nxt)
            parent[nxt] = current
            ng = cur_g + _step_cost(cells, nxt)
            nh = _manhattan(nxt, goal)
            g_score[nxt] = ng
            scores[nxt] = (ng, nh, nh)
            open_set.add(nxt)
            heapq.heappush(heap, (nh, seq, nxt))
            seq += 1
            r.event(
                "frontier",
                f"Queue ({nxt[0]}, {nxt[1]}) with h={nh} (g={ng}).",
                6,
                (_idx(grid, nxt),),
                state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
            )

    r.event(
        "unreachable",
        "Frontier exhausted; goal is unreachable.",
        7,
        (),
        state=_grid_state(grid, None, set(), closed, [], scores, len(closed), "unreachable", None),
    )
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": len(closed)}


def hill_climbing(r, grid: dict):
    start, goal = tuple(grid["start"]), tuple(grid["goal"])
    cells = grid["cells"]
    current = start
    cur_g = 0
    cur_h = _manhattan(current, goal)
    path = [[current[0], current[1]]]
    closed = {current}
    scores = {current: (0, cur_h, cur_h)}

    while True:
        r.event(
            "expand",
            f"Evaluate neighbors of ({current[0]}, {current[1]}) at h={cur_h}.",
            2,
            (_idx(grid, current),),
            state=_grid_state(grid, current, [], closed, path, scores, len(closed), "searching", cur_g),
        )
        if current == goal:
            r.event(
                "found",
                f"Reached goal ({goal[0]}, {goal[1]}) with cost {cur_g}.",
                3,
                tuple(_idx(grid, tuple(p)) for p in path),
                state=_grid_state(grid, goal, [], closed, path, scores, len(closed), "found", cur_g),
            )
            return {"found": True, "path": path, "cost": cur_g, "steps": len(path) - 1, "expanded": len(closed)}

        best_neighbor = None
        best_h = cur_h
        candidates = list(_neighbors(grid, current))
        for nxt in candidates:
            if nxt in closed:
                continue
            nh = _manhattan(nxt, goal)
            ng = cur_g + _step_cost(cells, nxt)
            scores[nxt] = (ng, nh, nh)
            if r.compare(nh, best_h, (_idx(grid, nxt),), 4) < 0:
                best_h = nh
                best_neighbor = nxt

        if best_neighbor is None:
            r.event(
                "stuck",
                f"Local minimum at ({current[0]}, {current[1]}): no neighbor improves h={cur_h}.",
                6,
                (_idx(grid, current),),
                state=_grid_state(grid, current, [], closed, path, scores, len(closed), "stuck", cur_g),
            )
            return {
                "found": False,
                "stuck_at": [current[0], current[1]],
                "reason": "local_minimum",
                "path": path,
                "cost": cur_g,
                "steps": len(path) - 1,
                "expanded": len(closed),
            }

        cur_g += _step_cost(cells, best_neighbor)
        cur_h = best_h
        current = best_neighbor
        closed.add(current)
        path.append([current[0], current[1]])


def bfs_grid(r, grid: dict):
    start, goal = tuple(grid["start"]), tuple(grid["goal"])
    cells = grid["cells"]
    g_score = {start: 0}
    scores = {start: (0, _manhattan(start, goal), 0)}
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    queue = deque([start])
    seen = {start}
    open_set = {start}
    closed: set[tuple[int, int]] = set()

    while queue:
        current = queue.popleft()
        open_set.discard(current)
        closed.add(current)
        cur_g = g_score[current]
        steps = len(_reconstruct(parent, current)) - 1
        r.event(
            "expand",
            f"Dequeue ({current[0]}, {current[1]}) at depth {steps} (path cost {cur_g}).",
            3,
            (_idx(grid, current),),
            state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
        )
        if current == goal:
            path = _reconstruct(parent, goal)
            r.event(
                "found",
                f"Reached goal ({goal[0]}, {goal[1]}) in fewest hops ({len(path) - 1}, weighted cost {cur_g}).",
                4,
                tuple(_idx(grid, tuple(p)) for p in path),
                state=_grid_state(grid, goal, open_set, closed, path, scores, len(closed), "found", cur_g),
            )
            return {"found": True, "path": path, "cost": cur_g, "steps": len(path) - 1, "expanded": len(closed)}

        for nxt in _neighbors(grid, current):
            if nxt in seen:
                continue
            seen.add(nxt)
            parent[nxt] = current
            ng = cur_g + _step_cost(cells, nxt)
            nh = _manhattan(nxt, goal)
            g_score[nxt] = ng
            scores[nxt] = (ng, nh, steps + 1)
            open_set.add(nxt)
            queue.append(nxt)
            r.event(
                "frontier",
                f"Enqueue ({nxt[0]}, {nxt[1]}) at depth {steps + 1}.",
                6,
                (_idx(grid, nxt),),
                state=_grid_state(grid, current, open_set, closed, _reconstruct(parent, current), scores, len(closed), "searching", cur_g),
            )

    r.event(
        "unreachable",
        "Queue is empty; goal is unreachable.",
        7,
        (),
        state=_grid_state(grid, None, set(), closed, [], scores, len(closed), "unreachable", None),
    )
    return {"found": False, "path": [], "cost": None, "steps": 0, "expanded": len(closed)}


def ai_definitions(A) -> dict:
    def ai(title, best, average, worst, space, note, code):
        return A(title, "ai", best, average, worst, space, note, tuple(code), family="heuristic")

    return {
        "a_star": ai(
            "A* search",
            "O(E)*",
            "O(E log V)",
            "O(E log V)",
            "O(V)",
            "Balances path cost g(n) and admissible Manhattan heuristic h(n) via f(n) = g(n) + h(n). Finds minimum-cost paths on weighted grids and routes around traps.",
            (
                "open = min-heap by f = g + h starting at S",
                "while open is not empty:",
                "    pop cell with smallest f = g + h",
                "    if cell == goal: return optimal path",
                "    for each open neighbor:",
                "        tentative_g = g[cell] + step_cost(neighbor)",
                "        if tentative_g < g[neighbor]: update parent and push",
                "return no path if open empties",
            ),
        ),
        "greedy_bfs": ai(
            "Greedy best-first search",
            "O(d)*",
            "O(E log V)",
            "O(E log V)",
            "O(V)",
            "Orders the frontier strictly by Manhattan distance h(n) to the goal, ignoring g(n). Fast on open maps, but can pick costly paths across weighted terrain.",
            (
                "open = min-heap by h(n) starting at S",
                "while open is not empty:",
                "    pop cell with smallest h(n)",
                "    if cell == goal: return path",
                "    for each unvisited open neighbor:",
                "        mark seen, set parent, push with h(neighbor)",
                "return no path if open empties",
            ),
        ),
        "hill_climbing": ai(
            "Hill climbing · steepest-ascent",
            "O(d)",
            "O(V)",
            "O(V)",
            "O(1)",
            "Always moves to the neighbor with strictly lowest distance h(n) to the goal without keeping a backtrack frontier. Stops if trapped in a local minimum.",
            (
                "current = start",
                "while true:",
                "    if current == goal: return path",
                "    pick open neighbor with strictly lowest h(n)",
                "    if no neighbor improves h(current):",
                "        stop at local minimum",
                "    current = best_neighbor",
            ),
        ),
        "bfs_grid": ai(
            "Breadth-first search · grid",
            "O(1)",
            "O(V + E)",
            "O(V + E)",
            "O(V)",
            "Explores level by level without a heuristic or edge weights. Guarantees fewest steps on unweighted grids, but ignores high-cost terrain.",
            (
                "queue = FIFO queue starting at S",
                "while queue is not empty:",
                "    pop oldest cell from queue",
                "    if cell == goal: return path",
                "    for each unvisited open neighbor:",
                "        mark seen, set parent, enqueue",
                "return no path if queue empties",
            ),
        ),
    }


AI_RUNNERS = {
    "a_star": a_star,
    "greedy_bfs": greedy_bfs,
    "hill_climbing": hill_climbing,
    "bfs_grid": bfs_grid,
}
