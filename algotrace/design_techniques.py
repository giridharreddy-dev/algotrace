"""Design Techniques algorithm suite (Divide & Conquer, Greedy, DP, Backtracking, Branch & Bound, Randomized).

Pure Python standard library implementation compatible with CLI, HTTP server, and Pyodide.
All algorithms belong to category="design" and emit strictly JSON-serializable trace events.
"""

from __future__ import annotations

import heapq
import math
import random
from collections.abc import Callable
from copy import deepcopy

from .core import Algorithm, Recorder


def _spec(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    view: str = "table",
    input_mode: str = "params",
    defaults: dict | None = None,
    parameter: str | None = None,
    parameter_default: int = 15,
    prerequisites: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="design",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=pseudocode,
        parameter=parameter,
        parameter_default=parameter_default,
        sorted_input=False,
        family="design",
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        prerequisites=prerequisites,
        tags=tags,
    )


def _clean_float(val: float) -> float:
    return 0.0 if val == 0.0 else float(val)


def _board_copy(board: list[list[str | int]]) -> list[list[str | int]]:
    return [row.copy() for row in board]


def _seed_from_params(params: dict) -> int:
    raw = params.get("seed", 42)
    return int(raw) if isinstance(raw, int) and not isinstance(raw, bool) else 42


# ---------------------------------------------------------------------------
# 1. Divide & Conquer (5)
# ---------------------------------------------------------------------------


def closest_pair_points(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get("points", [[2, 3], [12, 30], [40, 50], [5, 1], [12, 10], [3, 4]])
    pts: list[tuple[float, float, int]] = []
    for idx, pt in enumerate(raw):
        if isinstance(pt, dict):
            x, y = float(pt.get("x", 0)), float(pt.get("y", 0))
        else:
            x, y = float(pt[0]), float(pt[1])
        pts.append((_clean_float(x), _clean_float(y), idx))

    items = [[x, y] for x, y, _ in pts]
    if pts:
        xs = [x for x, _, _ in pts]
        ys = [y for _, y, _ in pts]
        bounds = {"minX": min(xs), "maxX": max(xs), "minY": min(ys), "maxY": max(ys)}
    else:
        bounds = {"minX": 0.0, "maxX": 10.0, "minY": 0.0, "maxY": 10.0}

    if len(pts) < 2:
        rec.emit_structure(
            "init",
            "Fewer than two points; closest pair undefined.",
            1,
            "points",
            items,
            pointers={"count": len(pts)},
            extra={"bounds": bounds, "hull": []},
        )
        return {"distance": None, "pair": None, "indices": [], "points": items}

    def dist(a: tuple[float, float, int], b: tuple[float, float, int]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def emit_best(kind: str, msg: str, line: int, best_d: float, pair: tuple[int, int]) -> None:
        p1, p2 = items[pair[0]], items[pair[1]]
        rec.emit_structure(
            kind,
            msg,
            line,
            "points",
            items,
            pointers={"best_dist": round(best_d, 4), "pair": f"{pair[0]} & {pair[1]}"},
            active_indices=list(pair),
            extra={"bounds": bounds, "hull": [p1, p2]},
        )

    def solve(px: list[tuple[float, float, int]], py: list[tuple[float, float, int]]) -> tuple[float, tuple[int, int]]:
        rec.step()
        n = len(px)
        if n <= 3:
            best_d = math.inf
            best_pair = (px[0][2], px[1][2])
            for i in range(n):
                for j in range(i + 1, n):
                    rec.step()
                    d = dist(px[i], px[j])
                    rec.counts["comparisons"] += 1
                    if d < best_d:
                        best_d = d
                        best_pair = (px[i][2], px[j][2])
                        emit_best("base", f"Base check updates closest distance to {best_d:.4f}.", 2, best_d, best_pair)
            return best_d, best_pair

        mid = n // 2
        mid_pt = px[mid]
        mid_x = mid_pt[0]
        left_ids = {p[2] for p in px[:mid]}
        py_left = [p for p in py if p[2] in left_ids]
        py_right = [p for p in py if p[2] not in left_ids]

        d_left, pair_left = solve(px[:mid], py_left)
        d_right, pair_right = solve(px[mid:], py_right)
        if d_left <= d_right:
            best_d, best_pair = d_left, pair_left
        else:
            best_d, best_pair = d_right, pair_right

        strip = [p for p in py if abs(p[0] - mid_x) < best_d]
        for i in range(len(strip)):
            j = i + 1
            while j < len(strip) and (strip[j][1] - strip[i][1]) < best_d:
                rec.step()
                d = dist(strip[i], strip[j])
                rec.counts["comparisons"] += 1
                if d < best_d:
                    best_d = d
                    best_pair = (strip[i][2], strip[j][2])
                    emit_best("strip", f"Strip check improves closest distance to {best_d:.4f}.", 6, best_d, best_pair)
                j += 1
        return best_d, best_pair

    px = sorted(pts, key=lambda p: (p[0], p[1], p[2]))
    py = sorted(pts, key=lambda p: (p[1], p[0], p[2]))
    best_d, best_pair = solve(px, py)
    i1, i2 = sorted(best_pair)
    emit_best("found", f"Closest pair indices ({i1}, {i2}) at distance {best_d:.6f}.", 7, best_d, (i1, i2))
    return {"distance": _clean_float(best_d), "pair": [items[i1], items[i2]], "indices": [i1, i2]}


def strassen_matrix(rec: Recorder, config: dict) -> dict:
    a = config["params"].get("A", [[1, 2, 3, 4], [5, 6, 7, 8], [9, 1, 2, 3], [4, 5, 6, 7]])
    b = config["params"].get("B", [[2, 0, 1, 3], [1, 2, 0, 4], [3, 1, 2, 1], [0, 4, 1, 2]])
    if not a or not b:
        rec.emit_table("empty", "Empty matrix input.", 1, ["Status"], [["Empty"]])
        return {"product": [], "rows": 0, "cols": 0, "padded_size": 0, "strassen_multiplies": 0}

    ra, ca = len(a), len(a[0])
    rb, cb = len(b), len(b[0])
    if any(len(row) != ca for row in a) or any(len(row) != cb for row in b) or ca != rb:
        raise ValueError("Incompatible matrix dimensions for Strassen multiplication.")
    if ca == 0 or cb == 0:
        rec.emit_table("empty", "Empty matrix input.", 1, ["Status"], [["Empty"]])
        return {"product": [], "rows": 0, "cols": 0, "padded_size": 0, "strassen_multiplies": 0}
    max_dim = max(ra, ca, cb)
    if max_dim > 16:
        raise ValueError("Matrix dimensions must be at most 16x16.")

    n = 1
    while n < max_dim:
        n *= 2

    def pad(mat: list[list[int | float]], rows: int, cols: int) -> list[list[int | float]]:
        out = [[0] * n for _ in range(n)]
        for i in range(rows):
            for j in range(cols):
                out[i][j] = mat[i][j]
        return out

    def add_mat(x: list[list], y: list[list], sign: int = 1) -> list[list]:
        m = len(x)
        return [[x[i][j] + sign * y[i][j] for j in range(m)] for i in range(m)]

    def split_mat(mat: list[list]) -> tuple[list[list], list[list], list[list], list[list]]:
        h = len(mat) // 2
        return (
            [r[:h] for r in mat[:h]],
            [r[h:] for r in mat[:h]],
            [r[:h] for r in mat[h:]],
            [r[h:] for r in mat[h:]],
        )

    def join_mat(c11: list[list], c12: list[list], c21: list[list], c22: list[list]) -> list[list]:
        return [r1 + r2 for r1, r2 in zip(c11, c12, strict=True)] + [r1 + r2 for r1, r2 in zip(c21, c22, strict=True)]

    mults = 0

    def strassen(x: list[list], y: list[list], depth: int = 0) -> list[list]:
        nonlocal mults
        rec.step()
        m = len(x)
        if m == 1:
            mults += 1
            res = [[x[0][0] * y[0][0]]]
            if depth == 0:
                headers = [f"C{j}" for j in range(cb)]
                trimmed = [row[:cb] for row in res[:ra]]
                rec.emit_table(
                    "combine",
                    f"Computed 1x1 base product [[{trimmed[0][0]}]].",
                    6,
                    headers,
                    trimmed,
                    row_labels=[f"R{i}" for i in range(ra)],
                    active_cells=[(i, j) for i in range(ra) for j in range(cb)],
                    writes=ra * cb,
                )
            return res
        a11, a12, a21, a22 = split_mat(x)
        b11, b12, b21, b22 = split_mat(y)
        m1 = strassen(add_mat(a11, a22), add_mat(b11, b22), depth + 1)
        m2 = strassen(add_mat(a21, a22), b11, depth + 1)
        m3 = strassen(a11, add_mat(b12, b22, -1), depth + 1)
        m4 = strassen(a22, add_mat(b21, b11, -1), depth + 1)
        m5 = strassen(add_mat(a11, a12), b22, depth + 1)
        m6 = strassen(add_mat(a21, a11, -1), add_mat(b11, b12), depth + 1)
        m7 = strassen(add_mat(a12, a22, -1), add_mat(b21, b22), depth + 1)

        c11 = add_mat(add_mat(m1, m4), add_mat(m7, m5, -1))
        c12 = add_mat(m3, m5)
        c21 = add_mat(m2, m4)
        c22 = add_mat(add_mat(m1, m2, -1), add_mat(m3, m6))
        res = join_mat(c11, c12, c21, c22)
        if depth == 0:
            headers = [f"C{j}" for j in range(cb)]
            trimmed = [row[:cb] for row in res[:ra]]
            rec.emit_table(
                "combine",
                f"Combined M1..M7 into {ra}x{cb} product matrix.",
                6,
                headers,
                trimmed,
                row_labels=[f"R{i}" for i in range(ra)],
                active_cells=[(i, j) for i in range(ra) for j in range(cb)],
                writes=ra * cb,
            )
        return res

    pa, pb = pad(a, ra, ca), pad(b, rb, cb)
    headers = [f"C{j}" for j in range(cb)]
    rec.emit_table(
        "pad",
        f"Padded {ra}x{ca} and {rb}x{cb} inputs to {n}x{n}.",
        1,
        headers,
        [[0] * cb for _ in range(ra)],
        row_labels=[f"R{i}" for i in range(ra)],
    )
    full = strassen(pa, pb, 0)
    product = [row[:cb] for row in full[:ra]]
    return {
        "product": product,
        "rows": ra,
        "cols": cb,
        "padded_size": n,
        "strassen_multiplies": mults,
    }


def max_subarray_dc(rec: Recorder, _) -> dict:
    n = len(rec.values)
    if n == 0:
        rec.event("empty", "Empty array has maximum subarray sum 0.", 1, ())
        return {"sum": 0, "start": None, "end": None}

    def solve(low: int, high: int) -> tuple[int, int, int]:
        rec.step()
        if low == high:
            rec.event("base", f"Single element at index {low}: {rec.values[low]}.", 2, (low,), [low, high])
            return rec.values[low], low, low
        mid = (low + high) // 2
        rec.event("split", f"Split [{low}, {high}] at mid={mid}.", 3, (mid,), [low, high])
        left_res = solve(low, mid)
        right_res = solve(mid + 1, high)

        left_sum = -math.inf
        running = 0
        best_left_idx = mid
        for i in range(mid, low - 1, -1):
            rec.step()
            running += rec.values[i]
            if running > left_sum:
                left_sum = running
                best_left_idx = i

        right_sum = -math.inf
        running = 0
        best_right_idx = mid + 1
        for j in range(mid + 1, high + 1):
            rec.step()
            running += rec.values[j]
            if running > right_sum:
                right_sum = running
                best_right_idx = j

        cross_res = (int(left_sum + right_sum), best_left_idx, best_right_idx)
        best = left_res
        if rec.compare(right_res[0], best[0], (right_res[1], best[1]), 6) > 0:
            best = right_res
        if rec.compare(cross_res[0], best[0], (cross_res[1], cross_res[2]), 6) > 0:
            best = cross_res
        rec.event(
            "combine",
            f"Best in [{low}, {high}] is sum {best[0]} over [{best[1]}, {best[2]}].",
            7,
            (best[1], best[2]),
            [best[1], best[2]],
            state={"best_sum": best[0], "best_interval": [best[1], best[2]]},
        )
        return best

    best_sum, start, end = solve(0, n - 1)
    return {"sum": best_sum, "start": start, "end": end}


def karatsuba_mult(rec: Recorder, config: dict) -> dict:
    x_raw = config["params"].get("x", 1234)
    y_raw = config["params"].get("y", 5678)
    x = int(x_raw)
    y = int(y_raw)
    if len(str(abs(x))) > 64 or len(str(abs(y))) > 64:
        raise ValueError("Karatsuba operands must be at most 64 digits.")

    sign = -1 if (x < 0) ^ (y < 0) else 1
    ax, ay = abs(x), abs(y)
    headers = ["Depth", "x", "y", "z0", "z1", "z2", "Product"]
    rows: list[list] = []
    calls = 0

    def karatsuba(a: int, b: int, depth: int) -> int:
        nonlocal calls
        rec.step()
        calls += 1
        if a < 10 or b < 10:
            prod = a * b
            rec.counts["comparisons"] += 1
            if len(rows) < 58:
                rows.append([depth, a, b, prod, 0, 0, prod])
                rec.emit_table("base", f"Base product {a} * {b} = {prod} (single-digit termination).", 2, headers, rows, active_cells=[(len(rows) - 1, 6)], writes=1)
            return prod
        m = max(len(str(a)), len(str(b))) // 2
        power = 10**m
        high1, low1 = divmod(a, power)
        high2, low2 = divmod(b, power)
        z0 = karatsuba(low1, low2, depth + 1)
        z2 = karatsuba(high1, high2, depth + 1)
        z1 = karatsuba(low1 + high1, low2 + high2, depth + 1) - z2 - z0
        prod = z2 * (10 ** (2 * m)) + z1 * power + z0
        if len(rows) < 58 or depth == 0:
            disp_a = x if depth == 0 else a
            disp_b = y if depth == 0 else b
            rows.append([depth, disp_a, disp_b, z0, z1, z2, sign * prod if depth == 0 else prod])
            rec.emit_table(
                "combine",
                f"Combine at depth {depth}: {a} * {b} = {prod} using 3 sub-products z0, z1, z2 instead of 4.",
                6,
                headers,
                rows,
                active_cells=[(len(rows) - 1, 6)],
                writes=1,
            )
        return prod

    product = 0 if ax == 0 or ay == 0 else sign * karatsuba(ax, ay, 0)
    if not rows:
        rows.append([0, x, y, 0, 0, 0, product])
        rec.emit_table("base", f"Zero operand gives {product}.", 1, headers, rows, active_cells=[(0, 6)], writes=1)
    elif rows[-1][0] == 0 and rows[-1][6] != product:
        rows.append([0, x, y, rows[-1][3], rows[-1][4], rows[-1][5], product])
        rec.emit_table("combine", f"Apply sign -> {x} * {y} = {product}.", 6, headers, rows, active_cells=[(len(rows) - 1, 6)], writes=1)
    return {"x": x, "y": y, "product": product, "recursive_calls": calls}


def fft_cooley_tukey(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get("signal", [1, 2, 3, 4])
    inverse = bool(config["params"].get("inverse", False))
    orig_n = len(raw)
    headers = ["k", "Real", "Imag", "Magnitude", "Phase (rad)"]

    if orig_n == 0:
        rec.emit_table("empty", "Empty signal.", 1, headers, [])
        return {"n": 0, "padded_n": 0, "real": [], "imag": [], "magnitude": [], "inverse": inverse}

    n = 1 << (orig_n - 1).bit_length()
    if n > 128:
        raise ValueError("FFT signal length (padded) must be at most 128.")

    re = [0.0] * n
    im = [0.0] * n
    for i, item in enumerate(raw):
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            re[i], im[i] = float(item[0]), float(item[1])
        else:
            re[i] = float(item)

    def emit_spectrum(kind: str, msg: str, line: int, active_indices: list[int]) -> None:
        table_rows = [
            [
                k,
                round(re[k], 6),
                round(im[k], 6),
                round(math.hypot(re[k], im[k]), 6),
                round(math.atan2(im[k], re[k]), 4),
            ]
            for k in range(n)
        ]
        rec.emit_table(
            kind,
            msg,
            line,
            headers,
            table_rows,
            active_cells=[(idx, 1) for idx in active_indices] + [(idx, 2) for idx in active_indices],
            writes=len(active_indices),
        )

    bits = n.bit_length() - 1
    for i in range(n):
        rec.step()
        rev = 0
        for b in range(bits):
            if (i >> b) & 1:
                rev |= 1 << (bits - 1 - b)
        if i < rev:
            re[i], re[rev] = re[rev], re[i]
            im[i], im[rev] = im[rev], im[i]

    emit_spectrum("bit_reverse", f"Bit-reversed order for N={n} samples.", 2, list(range(min(n, 4))))

    size = 2
    stage = 1
    sign = 1.0 if inverse else -1.0
    while size <= n:
        half = size // 2
        angle_step = sign * 2.0 * math.pi / size
        for start in range(0, n, size):
            for k in range(half):
                rec.step()
                angle = angle_step * k
                wr, wi = math.cos(angle), math.sin(angle)
                i1, i2 = start + k, start + k + half
                tr = wr * re[i2] - wi * im[i2]
                ti = wr * im[i2] + wi * re[i2]
                ur, ui = re[i1], im[i1]
                re[i1], im[i1] = ur + tr, ui + ti
                re[i2], im[i2] = ur - tr, ui - ti
        emit_spectrum("butterfly", f"Completed butterfly stage {stage} (size={size}).", 5, list(range(n)))
        size *= 2
        stage += 1

    if inverse:
        re = [val / n for val in re]
        im = [val / n for val in im]
        emit_spectrum("scale", f"Scaled inverse transform by 1/{n}.", 6, list(range(n)))

    clean_re = [_clean_float(v) for v in re]
    clean_im = [_clean_float(v) for v in im]
    mags = [_clean_float(math.hypot(r, i)) for r, i in zip(clean_re, clean_im, strict=True)]
    return {
        "n": orig_n,
        "padded_n": n,
        "real": clean_re,
        "imag": clean_im,
        "magnitude": mags,
        "inverse": inverse,
    }


# ---------------------------------------------------------------------------
# 2. Greedy (9)
# ---------------------------------------------------------------------------


def activity_selection(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get(
        "activities",
        [
            {"id": "A1", "start": 1, "finish": 4},
            {"id": "A2", "start": 3, "finish": 5},
            {"id": "A3", "start": 0, "finish": 6},
            {"id": "A4", "start": 5, "finish": 7},
            {"id": "A5", "start": 3, "finish": 9},
            {"id": "A6", "start": 5, "finish": 9},
            {"id": "A7", "start": 6, "finish": 10},
            {"id": "A8", "start": 8, "finish": 11},
            {"id": "A9", "start": 8, "finish": 12},
            {"id": "A10", "start": 2, "finish": 14},
            {"id": "A11", "start": 12, "finish": 16},
        ],
    )
    if len(raw) > 128:
        raise ValueError("Activity count must be at most 128.")
    items = []
    for idx, item in enumerate(raw):
        if isinstance(item, dict):
            s_val, f_val = float(item["start"]), float(item["finish"])
            aid = str(item.get("id", f"A{idx + 1}"))
        else:
            s_val, f_val = float(item[0]), float(item[1])
            aid = f"A{idx + 1}"
        if s_val > f_val:
            raise ValueError(f"Activity {aid} has start {s_val} > finish {f_val}.")
        items.append((aid, s_val, f_val))
    items.sort(key=lambda t: (t[2], t[1]))

    headers = ["Activity", "Start", "Finish", "Decision"]
    rows = [[aid, s, f, "Pending"] for aid, s, f in items]
    if not items:
        rec.emit_table("empty", "No activities provided.", 1, headers, rows)
        return {"selected": [], "intervals": [], "count": 0}

    selected: list[str] = []
    intervals: list[list[float]] = []
    last_finish = -math.inf
    for idx, (aid, s, f) in enumerate(items):
        rec.step()
        rec.counts["comparisons"] += 1
        if s >= last_finish:
            selected.append(aid)
            intervals.append([_clean_float(s), _clean_float(f)])
            last_finish = f
            rows[idx][3] = "Selected"
            msg = f"Select {aid} [{s}, {f}] because earliest finish leaves max time for remaining activities (next free {f})."
        else:
            rows[idx][3] = "Skipped (overlap)"
            msg = f"Skip {aid} [{s}, {f}] because start {s} < last finish {last_finish}."
        rec.emit_table("greedy", msg, 3 if s >= last_finish else 4, headers, rows, active_cells=[(idx, 3)], writes=1)

    return {"selected": selected, "intervals": intervals, "count": len(selected)}


def fractional_knapsack(rec: Recorder, config: dict) -> dict:
    capacity = float(config["params"].get("capacity", 50))
    raw_items = config["params"].get(
        "items",
        [
            {"name": "I1", "value": 60, "weight": 10},
            {"name": "I2", "value": 100, "weight": 20},
            {"name": "I3", "value": 120, "weight": 30},
        ],
    )
    if capacity < 0:
        raise ValueError("Knapsack capacity must be non-negative.")
    if len(raw_items) > 128:
        raise ValueError("Item list must have at most 128 entries.")
    items = []
    for idx, it in enumerate(raw_items):
        name = str(it.get("name", f"I{idx + 1}")) if isinstance(it, dict) else f"I{idx + 1}"
        val = float(it["value"] if isinstance(it, dict) else it[0])
        wt = float(it["weight"] if isinstance(it, dict) else it[1])
        if wt < 0:
            raise ValueError(f"Item {name} has negative weight {wt}.")
        ratio = math.inf if wt == 0 and val > 0 else (val / wt if wt > 0 else 0.0)
        items.append((ratio, name, val, wt))
    items.sort(key=lambda t: t[0], reverse=True)

    headers = ["Item", "Value", "Weight", "Ratio", "Fraction", "Gained"]
    rows = [[name, val, wt, "inf" if math.isinf(ratio) else round(ratio, 3), 0.0, 0.0] for ratio, name, val, wt in items]
    if not items:
        rec.emit_table("init", "Empty item list.", 1, headers, rows)
        return {"max_value": 0.0, "capacity": _clean_float(capacity), "taken": []}

    rem = capacity
    total_val = 0.0
    taken = []
    for idx, (_, name, val, wt) in enumerate(items):
        rec.step()
        if val <= 0 or (rem <= 0 and wt > 0):
            break
        rec.counts["comparisons"] += 1
        if wt == 0:
            frac = 1.0
            wt_taken = 0.0
        elif wt <= rem:
            frac = 1.0
            wt_taken = wt
        else:
            frac = rem / wt
            wt_taken = rem
        gained = val * frac
        rem -= wt_taken
        total_val += gained
        rows[idx][4] = round(frac, 4)
        rows[idx][5] = round(gained, 4)
        if frac > 0:
            taken.append(
                {
                    "name": name,
                    "fraction": _clean_float(frac),
                    "weight_taken": _clean_float(wt_taken),
                    "value_gained": _clean_float(gained),
                }
            )
        rec.emit_table(
            "take",
            f"Take {frac:.2%} of {name} (highest remaining value/weight ratio -> +{gained:.2f}, rem cap={rem:.2f}).",
            4,
            headers,
            rows,
            active_cells=[(idx, 4), (idx, 5)],
            writes=2,
        )
    if not taken and capacity <= 0:
        rec.emit_table("init", "Zero capacity allows only weightless positive items.", 1, headers, rows)

    return {"max_value": _clean_float(total_val), "capacity": _clean_float(capacity), "taken": taken}


def job_sequencing(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get(
        "jobs",
        [
            {"id": "J1", "deadline": 2, "profit": 100},
            {"id": "J2", "deadline": 1, "profit": 19},
            {"id": "J3", "deadline": 2, "profit": 27},
            {"id": "J4", "deadline": 1, "profit": 25},
            {"id": "J5", "deadline": 3, "profit": 15},
        ],
    )
    if len(raw) > 128:
        raise ValueError("Job list must have at most 128 entries.")
    jobs = []
    for idx, j in enumerate(raw):
        if isinstance(j, dict):
            jobs.append((int(j["profit"]), int(j["deadline"]), str(j.get("id", f"J{idx + 1}"))))
        else:
            jobs.append((int(j[2]), int(j[1]), str(j[0])))
    jobs.sort(key=lambda t: (-t[0], t[1], t[2]))

    # With n jobs, clamping deadlines > n to n preserves optimal schedulable subsets.
    n_jobs = len(jobs)
    max_dl = min(n_jobs, max((dl for prof, dl, _ in jobs if dl > 0 and prof > 0), default=0))
    slots: list[str | None] = [None] * max_dl
    headers = ["Job", "Deadline", "Profit", "Assigned Slot"]
    rows = [[jid, dl, prof, "Pending"] for prof, dl, jid in jobs]
    if max_dl == 0 or not jobs:
        rec.emit_table("empty", "No profitable jobs with positive deadlines.", 1, headers, rows)
        return {"schedule": [], "total_profit": 0, "slots": []}

    parent = list(range(max_dl + 1))

    def find_slot(s: int) -> int:
        root = s
        while parent[root] != root:
            root = parent[root]
        while parent[s] != root:
            nxt = parent[s]
            parent[s] = root
            s = nxt
        return root

    total_profit = 0
    for idx, (prof, dl, jid) in enumerate(jobs):
        rec.step()
        rec.counts["comparisons"] += 1
        placed = -1
        if prof > 0 and dl > 0:
            avail = find_slot(min(dl, max_dl))
            if avail > 0:
                slots[avail - 1] = jid
                parent[avail] = find_slot(avail - 1)
                placed = avail
                total_profit += prof
        rows[idx][3] = f"Slot {placed}" if placed != -1 else ("Skipped (non-positive)" if prof <= 0 else "Rejected")
        rec.emit_table(
            "assign",
            f"Job {jid} (profit {prof}, dl {dl}) -> {rows[idx][3]} (latest free slot keeps earlier slots open).",
            3 if placed != -1 else 4,
            headers,
            rows,
            active_cells=[(idx, 3)],
            writes=1,
        )

    schedule = [s for s in slots if s is not None]
    return {"schedule": schedule, "total_profit": total_profit, "slots": slots}


def huffman_coding(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    if params.get("text") is not None:
        freqs: dict[str, int] = {}
        for ch in str(params["text"]):
            freqs[ch] = freqs.get(ch, 0) + 1
    else:
        raw = params.get("frequencies", {"a": 5, "b": 9, "c": 12, "d": 13, "e": 16, "f": 45})
        items = raw.items() if isinstance(raw, dict) else raw
        freqs = {}
        for k, v in items:
            iv = int(v)
            if iv < 0:
                raise ValueError(f"Frequency for symbol {k!r} cannot be negative.")
            if iv > 0:
                freqs[str(k)] = iv
    headers = ["Symbol", "Freq", "Code", "Bits", "Weighted"]

    if not freqs:
        rec.emit_table("empty", "No positive-frequency symbols.", 1, headers, [])
        return {"codes": {}, "weighted_length": 0, "symbols": 0}

    if len(freqs) == 1:
        sym, freq = next(iter(freqs.items()))
        codes = {sym: "0"}
        rec.emit_table("single", f"Single symbol {sym!r} gets 1-bit code '0'.", 2, headers, [[sym, freq, "0", 1, freq]], active_cells=[(0, 2)], writes=1)
        return {"codes": codes, "weighted_length": freq, "symbols": 1}

    heap: list[tuple[int, int, tuple]] = []
    seq = 0
    for sym, freq in sorted(freqs.items()):
        heapq.heappush(heap, (freq, seq, (sym, None, None)))
        seq += 1

    merge_rows: list[list] = []
    merge_headers = ["Step", "Left", "Right", "Combined Freq"]
    step_num = 0
    while len(heap) > 1:
        rec.step()
        f1, _, n1 = heapq.heappop(heap)
        f2, _, n2 = heapq.heappop(heap)
        rec.counts["comparisons"] += 1
        step_num += 1
        combined = f1 + f2
        heapq.heappush(heap, (combined, seq, (None, n1, n2)))
        seq += 1
        left_lbl = (repr(n1[0]) if n1[0] == "" else n1[0]) if n1[0] is not None else f"({f1})"
        right_lbl = (repr(n2[0]) if n2[0] == "" else n2[0]) if n2[0] is not None else f"({f2})"
        merge_rows.append([step_num, left_lbl, right_lbl, combined])
        rec.emit_table(
            "merge",
            f"Merge least-frequent trees {f1} and {f2} -> {combined} so rare symbols receive longer codes.",
            4,
            merge_headers,
            merge_rows,
            active_cells=[(len(merge_rows) - 1, 3)],
            writes=1,
        )

    codes: dict[str, str] = {}

    def build_codes(node: tuple, prefix: str) -> None:
        sym, left, right = node
        if sym is not None:
            codes[sym] = prefix or "0"
            return
        if left is not None:
            build_codes(left, prefix + "0")
        if right is not None:
            build_codes(right, prefix + "1")

    build_codes(heap[0][2], "")
    total_bits = sum(freqs[sym] * len(code) for sym, code in codes.items())
    code_rows = [[sym, freqs[sym], codes[sym], len(codes[sym]), freqs[sym] * len(codes[sym])] for sym in sorted(codes)]
    rec.emit_table(
        "codes",
        f"Generated {len(codes)} prefix-free codes (weighted length={total_bits}).",
        5,
        headers,
        code_rows,
        active_cells=[(r, 2) for r in range(len(code_rows))],
        writes=len(code_rows),
    )
    return {"codes": codes, "weighted_length": total_bits, "symbols": len(codes)}


def optimal_merge_pattern(rec: Recorder, config: dict) -> dict:
    sizes = [int(x) for x in config["params"].get("sizes", [20, 30, 10, 5, 30]) if int(x) >= 0]
    headers = ["Step", "Left Size", "Right Size", "Merge Cost", "Total Cost", "Heap"]
    if len(sizes) <= 1:
        total = sizes[0] if sizes else 0
        rec.emit_table("base", f"Need >=2 files to merge; total merge cost is 0 (size={total}).", 1, headers, [[0, total, 0, 0, 0, str(sizes)]])
        return {"total_cost": 0, "merges": [], "final_size": total}

    heap = list(sizes)
    heapq.heapify(heap)
    rows: list[list] = []
    merges: list[list[int]] = []
    total_cost = 0
    step = 0
    while len(heap) > 1:
        rec.step()
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        rec.counts["comparisons"] += 1
        cost = a + b
        total_cost += cost
        heapq.heappush(heap, cost)
        step += 1
        merges.append([a, b, cost])
        rows.append([step, a, b, cost, total_cost, str(sorted(heap))])
        rec.emit_table(
            "merge",
            f"Merge {a} + {b} = {cost}; cumulative cost = {total_cost}.",
            3,
            headers,
            rows,
            active_cells=[(step - 1, 3), (step - 1, 4)],
            writes=1,
        )
    return {"total_cost": total_cost, "merges": merges, "final_size": heap[0]}


def coin_change_greedy(rec: Recorder, config: dict) -> dict:
    coins = sorted({int(c) for c in config["params"].get("coins", [1, 2, 5, 10, 20, 50, 100]) if int(c) > 0}, reverse=True)
    amount = int(config["params"].get("amount", 93))
    headers = ["Denomination", "Count Taken", "Subtotal", "Remaining"]
    if amount <= 0 or not coins:
        rec.emit_table("init", f"Amount={amount}, coins={coins}.", 1, headers, [[0, 0, 0, max(0, amount)]])
        return {"coins_used": [], "count": 0, "remaining": max(0, amount), "exact": amount == 0, "amount": amount}

    rem = amount
    used: list[int] = []
    rows: list[list] = []
    for coin in coins:
        rec.step()
        rec.counts["comparisons"] += 1
        cnt = rem // coin
        if cnt > 0:
            rem -= cnt * coin
            used.extend([coin] * cnt)
        rows.append([coin, cnt, cnt * coin, rem])
        rec.emit_table(
            "pick",
            f"Coin {coin}: take {cnt}, remaining={rem}.",
            3,
            headers,
            rows,
            active_cells=[(len(rows) - 1, 1), (len(rows) - 1, 3)],
            writes=1,
        )
        if rem == 0:
            break
    return {"coins_used": used, "count": len(used), "remaining": rem, "exact": rem == 0, "amount": amount}


def interval_scheduling(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get("intervals", [[0, 6], [1, 4], [3, 5], [3, 8], [4, 7], [5, 9], [6, 10], [8, 11]])
    if len(raw) > 128:
        raise ValueError("Interval list must have at most 128 entries.")
    parsed = []
    for idx, iv in enumerate(raw):
        s_val, e_val = float(iv[0]), float(iv[1])
        if s_val > e_val:
            raise ValueError(f"Interval {idx + 1} has start {s_val} > end {e_val}.")
        parsed.append((s_val, e_val, idx))
    intervals = sorted(parsed, key=lambda t: (t[1], t[0]))
    headers = ["Interval", "Start", "End", "Status"]
    rows = [[f"I{orig + 1}", s, e, "Pending"] for s, e, orig in intervals]
    if not intervals:
        rec.emit_table("empty", "No intervals given.", 1, headers, rows)
        return {"selected": [], "count": 0}

    chosen: list[list[float]] = []
    last_end = -math.inf
    for idx, (s, e, _) in enumerate(intervals):
        rec.step()
        rec.counts["comparisons"] += 1
        ok = s >= last_end
        if ok:
            chosen.append([_clean_float(s), _clean_float(e)])
            last_end = e
            rows[idx][3] = "Accepted"
        else:
            rows[idx][3] = "Conflict"
        rec.emit_table(
            "schedule",
            f"[{s}, {e}] -> {rows[idx][3]} ({'earliest finish fits after ' + str(last_end) if ok else 'overlaps current finish'}).",
            3 if ok else 4,
            headers,
            rows,
            active_cells=[(idx, 3)],
            writes=1,
        )
    return {"selected": chosen, "count": len(chosen)}


def minimum_platforms(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    if "trains" in params:
        trains = params["trains"]
        arrivals = sorted(int(t[0]) for t in trains)
        departures = sorted(int(t[1]) for t in trains)
    else:
        arrivals = sorted(int(x) for x in params.get("arrivals", [900, 940, 950, 1100, 1500, 1800]))
        departures = sorted(int(x) for x in params.get("departures", [910, 1200, 1120, 1130, 1900, 2000]))

    headers = ["Event", "Time", "Platforms Needed", "Max Platforms"]
    if not arrivals:
        rec.emit_table("empty", "No train arrivals.", 1, headers, [])
        return {"min_platforms": 0, "events_processed": 0}

    i = j = 0
    platforms = 0
    max_platforms = 0
    rows: list[list] = []
    n_arr, n_dep = len(arrivals), len(departures)
    while i < n_arr and j < n_dep:
        rec.step()
        rec.counts["comparisons"] += 1
        if arrivals[i] <= departures[j]:
            platforms += 1
            max_platforms = max(max_platforms, platforms)
            rows.append(["Arrival", arrivals[i], platforms, max_platforms])
            i += 1
        else:
            platforms = max(0, platforms - 1)
            rows.append(["Departure", departures[j], platforms, max_platforms])
            j += 1
        rec.emit_table(
            "sweep",
            f"{rows[-1][0]} at {rows[-1][1]} -> active={platforms}, max={max_platforms}.",
            4,
            headers,
            rows,
            active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3)],
            writes=1,
        )
    while i < n_arr:
        rec.step()
        platforms += 1
        max_platforms = max(max_platforms, platforms)
        rows.append(["Arrival", arrivals[i], platforms, max_platforms])
        i += 1
        rec.emit_table("sweep", f"Arrival at {rows[-1][1]} -> active={platforms}.", 4, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)

    return {"min_platforms": max_platforms, "events_processed": len(rows)}


def egyptian_fraction(rec: Recorder, config: dict) -> dict:
    nr = int(config["params"].get("numerator", 6))
    dr = int(config["params"].get("denominator", 14))
    if dr <= 0:
        raise ValueError("Denominator must be a positive integer.")
    if nr < 0:
        raise ValueError("Numerator must be non-negative.")

    orig_nr, orig_dr = nr, dr
    headers = ["Step", "Rem Numerator", "Rem Denominator", "Unit Denom (1/d)"]
    if nr == 0:
        rec.emit_table("zero", "0 has no unit fraction terms.", 1, headers, [[0, 0, dr, "0"]])
        return {"numerator": 0, "denominator": orig_dr, "integer_part": 0, "denominators": [], "terms": []}

    int_part = nr // dr
    nr %= dr
    denoms: list[int] = []
    rows: list[list] = []
    step = 0
    while nr > 0:
        rec.step()
        rec.counts["comparisons"] += 1
        d = (dr + nr - 1) // nr
        if d.bit_length() > 1024 or len(denoms) >= 64:
            raise ValueError("Egyptian fraction denominator exceeded 1024-bit precision limit.")
        denoms.append(d)
        nr = nr * d - dr
        dr = dr * d
        if nr > 0:
            g = math.gcd(nr, dr)
            nr //= g
            dr //= g
            if dr.bit_length() > 1024:
                raise ValueError("Egyptian fraction remainder denominator exceeded 1024-bit precision limit.")
        step += 1
        rows.append([step, nr, dr if nr > 0 else 1, f"1/{d}"])
        rec.emit_table(
            "greedy",
            f"Extract largest unit fraction 1/{d} (ceil(dr/nr)); remainder {nr}/{dr if nr > 0 else 1}.",
            3,
            headers,
            rows,
            active_cells=[(step - 1, 3)],
            writes=1,
        )
    if not rows:
        rec.emit_table("integer", f"Exact integer {int_part}.", 2, headers, [[0, 0, 1, str(int_part)]])
    return {
        "numerator": orig_nr,
        "denominator": orig_dr,
        "integer_part": int_part,
        "denominators": denoms,
        "terms": [f"1/{d}" for d in denoms],
    }


# ---------------------------------------------------------------------------
# 3. Dynamic Programming (23)
# ---------------------------------------------------------------------------


def fib_memoization(rec: Recorder, config: dict) -> dict:
    n = max(0, min(35, int(config["params"].get("n", 8))))
    memo: dict[int, int] = {}
    calls = 0
    headers = [f"F({i})" for i in range(n + 1)]
    row = [None] * (n + 1)

    def solve(k: int) -> int:
        nonlocal calls
        rec.step()
        calls += 1
        if k in memo:
            rec.counts["comparisons"] += 1
            return memo[k]
        val = k if k <= 1 else solve(k - 1) + solve(k - 2)
        memo[k] = val
        row[k] = val
        rec.emit_table("memo", f"Memoize F({k}) = {val}.", 4 if k > 1 else 2, headers, [row.copy()], active_cells=[(0, k)], writes=1)
        return val

    ans = solve(n)
    return {"n": n, "value": ans, "memo": [memo.get(i, 0) for i in range(n + 1)], "calls": calls}


def fib_tabulation(rec: Recorder, config: dict) -> dict:
    n = max(0, min(40, int(config["params"].get("n", 8))))
    headers = [f"F({i})" for i in range(n + 1)]
    dp: list[int | None] = [None] * (n + 1)
    dp[0] = 0
    rec.emit_table("base", "Initialize dp[0] = 0.", 1, headers, [dp.copy()], active_cells=[(0, 0)], writes=1)
    if n >= 1:
        dp[1] = 1
        rec.emit_table("base", "Initialize dp[1] = 1.", 2, headers, [dp.copy()], active_cells=[(0, 1)], writes=1)
    for i in range(2, n + 1):
        rec.step()
        dp[i] = int(dp[i - 1]) + int(dp[i - 2])
        rec.emit_table("dp", f"dp[{i}] = dp[{i - 1}] + dp[{i - 2}] = {dp[i]}.", 4, headers, [dp.copy()], active_cells=[(0, i)], writes=1)
    clean_dp = [int(v) for v in dp]
    return {"n": n, "value": clean_dp[n], "table": clean_dp}


def knapsack_01(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_cap = int(params.get("capacity", 7))
    raw_weights = [int(w) for w in params.get("weights", [1, 3, 4, 5])]
    raw_values = [int(v) for v in params.get("values", [1, 4, 5, 7])]
    if raw_cap < 0 or raw_cap > 40:
        raise ValueError("Knapsack capacity must be between 0 and 40.")
    if len(raw_weights) > 20 or len(raw_values) > 20:
        raise ValueError("0/1 Knapsack supports at most 20 items.")
    if len(raw_weights) != len(raw_values):
        raise ValueError("weights and values must have matching lengths.")
    if any(w < 0 for w in raw_weights):
        raise ValueError("Item weights must be non-negative.")
    cap = raw_cap
    weights, values = raw_weights, raw_values
    n = len(weights)

    headers = [f"w={w}" for w in range(cap + 1)]
    row_labels = ["i=0"] + [f"i={i + 1}(w{weights[i]},v{values[i]})" for i in range(n)]
    dp = [[0] * (cap + 1) for _ in range(n + 1)]
    rec.emit_table("init", f"Initialize ({n + 1})x({cap + 1}) DP table.", 1, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, n + 1):
        wt, val = weights[i - 1], values[i - 1]
        for w in range(cap + 1):
            rec.step()
            dp[i][w] = dp[i - 1][w]
            took = False
            if wt <= w:
                rec.counts["comparisons"] += 1
                cand = val + dp[i - 1][w - wt]
                if cand > dp[i][w]:
                    dp[i][w] = cand
                    took = True
            reason = f"include item {i} (+{val} using rem {w - wt})" if took else f"keep best without item {i}"
            rec.emit_table(
                "dp",
                f"dp[{i}][{w}] = {dp[i][w]} ({reason}).",
                4,
                headers,
                dp,
                row_labels=row_labels,
                active_cells=[(i, w)],
                writes=1,
            )

    selected: list[int] = []
    w = cap
    for i in range(n, 0, -1):
        rec.step()
        if dp[i][w] != dp[i - 1][w]:
            selected.append(i - 1)
            w -= weights[i - 1]
    selected.reverse()
    return {
        "max_value": dp[n][cap],
        "selected_indices": selected,
        "total_weight": sum(weights[i] for i in selected),
        "table": dp,
    }


def unbounded_knapsack(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_cap = int(params.get("capacity", 8))
    raw_weights = [int(w) for w in params.get("weights", [1, 3, 4, 5])]
    raw_values = [int(v) for v in params.get("values", [10, 40, 50, 70])]
    if raw_cap < 0 or raw_cap > 40:
        raise ValueError("Unbounded knapsack capacity must be between 0 and 40.")
    if len(raw_weights) > 20 or len(raw_values) > 20:
        raise ValueError("Unbounded knapsack supports at most 20 items.")
    if len(raw_weights) != len(raw_values):
        raise ValueError("weights and values must have matching lengths.")
    if any(w <= 0 for w in raw_weights):
        raise ValueError("Unbounded knapsack item weights must be strictly positive (zero-weight positive items give infinite value).")
    cap = raw_cap
    weights, values = raw_weights, raw_values
    n = len(weights)

    headers = [f"w={w}" for w in range(cap + 1)]
    dp = [0] * (cap + 1)
    choice = [-1] * (cap + 1)
    rec.emit_table("init", f"Initialize 1D DP capacity 0..{cap}.", 1, headers, [dp.copy()], row_labels=["dp"], active_cells=[(0, 0)])

    for w in range(1, cap + 1):
        for i in range(n):
            rec.step()
            wt, val = weights[i], values[i]
            if 0 < wt <= w:
                rec.counts["comparisons"] += 1
                cand = dp[w - wt] + val
                if cand > dp[w]:
                    dp[w] = cand
                    choice[w] = i
        rec.emit_table("dp", f"Best value for capacity {w} is {dp[w]}.", 3, headers, [dp.copy()], row_labels=["dp"], active_cells=[(0, w)], writes=1)

    selected: list[int] = []
    cur = cap
    while cur > 0 and choice[cur] != -1:
        rec.step()
        idx = choice[cur]
        selected.append(idx)
        cur -= weights[idx]
    selected.sort()
    return {"max_value": dp[cap], "selected_indices": selected, "table": dp}


def coin_change_dp(rec: Recorder, config: dict) -> dict:
    raw_coins = [int(c) for c in config["params"].get("coins", [1, 2, 5]) if int(c) > 0]
    if len(raw_coins) > 20:
        raise ValueError("Coin Change DP supports at most 20 coin denominations.")
    coins = raw_coins
    amount = int(config["params"].get("amount", 11))
    if amount < 0:
        rec.emit_table("invalid", "Negative amount cannot be formed.", 1, ["Amount", "Min Coins"], [[amount, -1]])
        return {"min_coins": -1, "coins_used": [], "possible": False, "table": []}
    if amount > 50:
        raise ValueError("Coin Change DP amount must be at most 50.")
    headers = [f"a={a}" for a in range(amount + 1)]
    dp: list[int | None] = [None] * (amount + 1)
    parent = [-1] * (amount + 1)
    dp[0] = 0

    def view_row() -> list[int | str]:
        return [v if v is not None else "inf" for v in dp]

    rec.emit_table("init", "dp[0] = 0; remaining amounts initialized to inf.", 1, headers, [view_row()], row_labels=["dp"], active_cells=[(0, 0)])
    for a in range(1, amount + 1):
        for coin in coins:
            rec.step()
            if coin <= a and dp[a - coin] is not None:
                rec.counts["comparisons"] += 1
                cand = dp[a - coin] + 1
                if dp[a] is None or cand < dp[a]:
                    dp[a] = cand
                    parent[a] = coin
        rec.emit_table("dp", f"dp[{a}] = {dp[a] if dp[a] is not None else 'inf'}.", 4, headers, [view_row()], row_labels=["dp"], active_cells=[(0, a)], writes=1)

    ans = -1 if dp[amount] is None else dp[amount]
    used: list[int] = []
    if ans != -1:
        cur = amount
        while cur > 0 and parent[cur] != -1:
            rec.step()
            used.append(parent[cur])
            cur -= parent[cur]
        used.sort()
    return {"min_coins": ans, "coins_used": used, "possible": ans != -1, "table": view_row()}


def lcs_dp(rec: Recorder, config: dict) -> dict:
    s1 = str(config["params"].get("s1", "AGGTAB"))[:24]
    s2 = str(config["params"].get("s2", "GXTXAYB"))[:24]
    m, n = len(s1), len(s2)
    headers = ["''", *list(s2)]
    row_labels = ["''", *list(s1)]
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    rec.emit_table("init", f"LCS table ({m + 1}x{n + 1}).", 1, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
            rec.emit_table("dp", f"dp[{i}][{j}] = {dp[i][j]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(i, j)], writes=1)

    chars: list[str] = []
    i, j = m, n
    while i > 0 and j > 0:
        rec.step()
        if s1[i - 1] == s2[j - 1]:
            chars.append(s1[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    chars.reverse()
    return {"length": dp[m][n], "lcs": "".join(chars)}


def longest_common_substring(rec: Recorder, config: dict) -> dict:
    s1 = str(config["params"].get("s1", "ABABC"))[:24]
    s2 = str(config["params"].get("s2", "BABCA"))[:24]
    m, n = len(s1), len(s2)
    headers = ["''", *list(s2)]
    row_labels = ["''", *list(s1)]
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    best_len = 0
    end_i = 0
    rec.emit_table("init", f"Common substring table ({m + 1}x{n + 1}).", 1, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
                if dp[i][j] > best_len:
                    best_len = dp[i][j]
                    end_i = i
            rec.emit_table("dp", f"dp[{i}][{j}] = {dp[i][j]} (best={best_len}).", 4, headers, dp, row_labels=row_labels, active_cells=[(i, j)], writes=1)

    sub = s1[end_i - best_len : end_i] if best_len > 0 else ""
    return {"length": best_len, "substring": sub}


def edit_distance(rec: Recorder, config: dict) -> dict:
    s1 = str(config["params"].get("s1", "kitten"))[:20]
    s2 = str(config["params"].get("s2", "sitting"))[:20]
    m, n = len(s1), len(s2)
    headers = ["''", *list(s2)]
    row_labels = ["''", *list(s1)]
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    rec.emit_table("init", f"Initialized edit distance base cases ({m + 1}x{n + 1}).", 1, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
            rec.emit_table("dp", f"dp[{i}][{j}] = {dp[i][j]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(i, j)], writes=1)

    ops: list[str] = []
    i, j = m, n
    while i > 0 or j > 0:
        rec.step()
        if i > 0 and j > 0 and s1[i - 1] == s2[j - 1]:
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append(f"replace {s1[i - 1]}->{s2[j - 1]}@{j - 1}")
            i -= 1
            j -= 1
        elif j > 0 and dp[i][j] == dp[i][j - 1] + 1:
            ops.append(f"insert {s2[j - 1]}@{j - 1}")
            j -= 1
        else:
            ops.append(f"delete {s1[i - 1]}@{j}")
            i -= 1
    ops.reverse()
    return {"distance": dp[m][n], "operations": ops}


def matrix_chain_mult(rec: Recorder, config: dict) -> dict:
    raw_dims = [int(d) for d in config["params"].get("dims", [10, 30, 5, 60])]
    if len(raw_dims) > 15:
        raise ValueError("Matrix chain supports at most 15 dimensions.")
    if any(d <= 0 for d in raw_dims):
        raise ValueError("Matrix dimensions must be positive integers.")
    dims = raw_dims
    if len(dims) < 2:
        rec.emit_table("empty", "Fewer than 2 dimensions; cost is 0.", 1, ["Cost"], [[0]])
        return {"min_cost": 0, "parenthesization": "", "table": [[0]]}
    n = len(dims) - 1
    headers = [f"j={j + 1}" for j in range(n)]
    row_labels = [f"i={i + 1}" for i in range(n)]
    dp: list[list[int | None]] = [[None] * n for _ in range(n)]
    split = [[0] * n for _ in range(n)]
    for i in range(n):
        dp[i][i] = 0
    rec.emit_table("init", f"Matrix chain of {n} matrices.", 1, headers, dp, row_labels=row_labels, active_cells=[(i, i) for i in range(n)])

    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            best: int | None = None
            best_k = i
            for k in range(i, j):
                rec.step()
                rec.counts["comparisons"] += 1
                cost = int(dp[i][k]) + int(dp[k + 1][j]) + dims[i] * dims[k + 1] * dims[j + 1]
                if best is None or cost < best:
                    best = cost
                    best_k = k
            dp[i][j] = best
            split[i][j] = best_k
            rec.emit_table("dp", f"dp[{i + 1}][{j + 1}] = {best} (split at k={best_k + 1}).", 4, headers, dp, row_labels=row_labels, active_cells=[(i, j)], writes=1)

    def build_parens(i: int, j: int) -> str:
        if i == j:
            return f"A{i + 1}"
        k = split[i][j]
        return f"({build_parens(i, k)} x {build_parens(k + 1, j)})"

    return {"min_cost": int(dp[0][n - 1]), "parenthesization": build_parens(0, n - 1), "table": dp}


def rod_cutting(rec: Recorder, config: dict) -> dict:
    raw_prices = [int(p) for p in config["params"].get("prices", [1, 5, 8, 9, 10, 17, 17, 20])]
    if len(raw_prices) > 25:
        raise ValueError("Rod Cutting DP supports at most 25 price entries.")
    prices = raw_prices
    length = int(config["params"].get("length", len(prices)))
    if length < 0 or length > 25:
        raise ValueError("Rod Cutting DP length must be between 0 and 25.")
    headers = [f"L={i}" for i in range(length + 1)]
    dp = [0] * (length + 1)
    first_cut = [0] * (length + 1)
    rec.emit_table("init", f"Rod cutting DP for length {length}.", 1, headers, [dp.copy()], row_labels=["rev"], active_cells=[(0, 0)])

    for i in range(1, length + 1):
        best = -math.inf
        best_cut = 0
        for j in range(1, min(i, len(prices)) + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            cand = prices[j - 1] + dp[i - j]
            if cand > best:
                best = cand
                best_cut = j
        dp[i] = 0 if best == -math.inf else int(best)
        first_cut[i] = best_cut
        rec.emit_table("dp", f"Best revenue for length {i} is {dp[i]} (first cut {best_cut}).", 4, headers, [dp.copy()], row_labels=["rev"], active_cells=[(0, i)], writes=1)

    cuts: list[int] = []
    rem = length
    while rem > 0 and first_cut[rem] > 0:
        rec.step()
        cuts.append(first_cut[rem])
        rem -= first_cut[rem]
    return {"max_revenue": dp[length], "cuts": cuts, "table": dp}


def subset_sum_dp(rec: Recorder, config: dict) -> dict:
    raw_nums = config["params"].get("nums", [3, 34, 4, 12, 5, 2])
    if len(raw_nums) > 20:
        raise ValueError("Subset Sum DP supports at most 20 integers.")
    nums = [int(x) for x in raw_nums]
    target = int(config["params"].get("target", 9))

    if target == 0:
        rec.emit_table("trivial", "Target 0 achieved by empty subset.", 1, ["s=0"], [[True]], row_labels=["i=0"], active_cells=[(0, 0)])
        return {"possible": True, "subset": [], "target": target}

    if any(x < 0 for x in nums) or target > 50 or target < 0:
        parent_map: dict[int, tuple[int, int] | None] = {0: None}
        for idx, val in enumerate(nums):
            rec.step()
            additions: dict[int, tuple[int, int]] = {}
            for s in list(parent_map):
                rec.step()
                ns = s + val
                if ns not in parent_map and ns not in additions:
                    additions[ns] = (s, val)
            parent_map.update(additions)
            sample_sums = sorted(parent_map)[:10]
            rec.emit_table(
                "dp",
                f"After item {idx + 1} ({val}), {len(parent_map)} sums reachable via state expansion.",
                3,
                ["Item", "Reachable Count", "Sample Sums"],
                [[val, len(parent_map), str(sample_sums)]],
                active_cells=[(0, 1)],
                writes=1,
            )
        possible = target in parent_map
        subset: list[int] = []
        cur_s = target
        if possible:
            while cur_s != 0 and parent_map.get(cur_s) is not None:
                prev_s, used_val = parent_map[cur_s]
                subset.append(used_val)
                cur_s = prev_s
            subset.reverse()
        return {"possible": possible, "subset": subset, "target": target}

    n = len(nums)
    headers = [f"s={s}" for s in range(target + 1)]
    row_labels = ["i=0"] + [f"i={i + 1}({nums[i]})" for i in range(n)]
    dp = [[False] * (target + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = True
    rec.emit_table("init", f"Subset sum DP for target={target}.", 1, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, n + 1):
        val = nums[i - 1]
        for s in range(1, target + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            dp[i][s] = dp[i - 1][s] or (s >= val and dp[i - 1][s - val])
        rec.emit_table("dp", f"Completed row i={i} (value {val}).", 4, headers, dp, row_labels=row_labels, active_cells=[(i, target)], writes=1)

    subset: list[int] = []
    if dp[n][target]:
        s = target
        for i in range(n, 0, -1):
            rec.step()
            if not dp[i - 1][s]:
                subset.append(nums[i - 1])
                s -= nums[i - 1]
        subset.reverse()
    return {"possible": dp[n][target], "subset": subset, "target": target}


def equal_sum_partition(rec: Recorder, config: dict) -> dict:
    raw_nums = config["params"].get("nums", [1, 5, 11, 5])
    if len(raw_nums) > 20:
        raise ValueError("Equal Sum Partition DP supports at most 20 integers.")
    nums = [int(x) for x in raw_nums]
    total = sum(nums)
    if not nums:
        rec.emit_table("empty", "Empty array partitions trivially into [] and [].", 1, ["Sum", "Possible"], [[0, True]])
        return {"possible": True, "target_sum": 0, "partition_a": [], "partition_b": []}
    if total % 2 != 0:
        rec.emit_table("odd", f"Total sum {total} is odd; equal partition impossible.", 2, ["Total", "Possible"], [[total, False]], active_cells=[(0, 1)])
        return {"possible": False, "target_sum": total // 2, "partition_a": [], "partition_b": []}

    target = total // 2
    n = len(nums)
    if any(x < 0 for x in nums) or target > 60:
        parent_map: dict[int, tuple[int, int] | None] = {0: None}
        for idx, val in enumerate(nums):
            rec.step()
            additions: dict[int, tuple[int, int]] = {}
            for s in list(parent_map):
                rec.step()
                ns = s + val
                if ns not in parent_map and ns not in additions:
                    additions[ns] = (s, idx)
            parent_map.update(additions)
            rec.emit_table(
                "dp",
                f"After item {idx + 1} ({val}), {len(parent_map)} sums reachable.",
                3,
                ["Item", "Reachable Sums", "Target Found"],
                [[val, len(parent_map), target in parent_map]],
                active_cells=[(0, 2)],
                writes=1,
            )
        if target not in parent_map:
            return {"possible": False, "target_sum": target, "partition_a": [], "partition_b": []}
        taken_set: set[int] = set()
        cur_s = target
        while cur_s != 0 and parent_map.get(cur_s) is not None:
            prev_s, used_idx = parent_map[cur_s]
            taken_set.add(used_idx)
            cur_s = prev_s
        return {
            "possible": True,
            "target_sum": target,
            "partition_a": [nums[i] for i in range(n) if i in taken_set],
            "partition_b": [nums[i] for i in range(n) if i not in taken_set],
        }
    headers = [f"s={s}" for s in range(target + 1)]
    row_labels = ["i=0"] + [f"i={i + 1}({nums[i]})" for i in range(n)]
    dp = [[False] * (target + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = True
    rec.emit_table("init", f"Target half-sum = {target}.", 2, headers, dp, row_labels=row_labels, active_cells=[(0, 0)])

    for i in range(1, n + 1):
        val = nums[i - 1]
        for s in range(1, target + 1):
            rec.step()
            rec.counts["comparisons"] += 1
            dp[i][s] = dp[i - 1][s] or (s >= val and dp[i - 1][s - val])
        rec.emit_table("dp", f"Row i={i} ({val}) -> target {dp[i][target]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(i, target)], writes=1)

    part_a: list[int] = []
    part_b: list[int] = []
    if dp[n][target]:
        taken = [False] * n
        s = target
        for i in range(n, 0, -1):
            rec.step()
            if not dp[i - 1][s]:
                taken[i - 1] = True
                s -= nums[i - 1]
        part_a = [nums[i] for i in range(n) if taken[i]]
        part_b = [nums[i] for i in range(n) if not taken[i]]
    return {"possible": dp[n][target], "target_sum": target, "partition_a": part_a, "partition_b": part_b}


def min_path_sum_dp(rec: Recorder, config: dict) -> dict:
    grid = config["params"].get("grid", [[1, 3, 1], [1, 5, 1], [4, 2, 1]])
    if not grid or not grid[0]:
        rec.emit_table("empty", "Empty grid.", 1, ["Min Sum"], [[0]])
        return {"min_sum": 0, "path": [], "table": []}
    m, n = len(grid), len(grid[0])
    if m > 15 or n > 15 or any(len(row) != n for row in grid):
        raise ValueError("Minimum Path Sum grid must be rectangular and at most 15x15.")
    headers = [f"c={c}" for c in range(n)]
    row_labels = [f"r={r}" for r in range(m)]
    dp = [[0] * n for _ in range(m)]

    for r in range(m):
        for c in range(n):
            rec.step()
            val = int(grid[r][c])
            if r == 0 and c == 0:
                dp[r][c] = val
            elif r == 0:
                dp[r][c] = dp[r][c - 1] + val
            elif c == 0:
                dp[r][c] = dp[r - 1][c] + val
            else:
                rec.counts["comparisons"] += 1
                dp[r][c] = min(dp[r - 1][c], dp[r][c - 1]) + val
            rec.emit_table("dp", f"dp[{r}][{c}] = {dp[r][c]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(r, c)], writes=1)

    path: list[list[int]] = []
    r, c = m - 1, n - 1
    while r >= 0 and c >= 0:
        rec.step()
        path.append([r, c])
        if r == 0 and c == 0:
            break
        if r == 0:
            c -= 1
        elif c == 0 or dp[r - 1][c] <= dp[r][c - 1]:
            r -= 1
        else:
            c -= 1
    path.reverse()
    return {"min_sum": dp[m - 1][n - 1], "path": path, "table": dp}


def unique_paths_dp(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    obstacles = params.get("obstacles")
    if isinstance(obstacles, list) and obstacles and isinstance(obstacles[0], list) and len(obstacles[0]) > 0:
        if len(obstacles) > 15 or len(obstacles[0]) > 15:
            raise ValueError("Unique Paths DP obstacle grid must be at most 15x15.")
        rows, cols = len(obstacles), len(obstacles[0])
        blocked = {(r, c) for r in range(rows) for c in range(cols) if obstacles[r][c]}
    else:
        rows = int(params.get("rows", 3))
        cols = int(params.get("cols", 7))
        if rows < 0 or cols < 0 or rows > 15 or cols > 15:
            raise ValueError("Unique Paths DP rows and cols must be between 0 and 15.")
        blocked = set()

    if rows == 0 or cols == 0:
        rec.emit_table("empty", "Zero grid dimensions.", 1, ["Paths"], [[0]])
        return {"paths": 0, "rows": rows, "cols": cols, "table": []}

    headers = [f"c={c}" for c in range(cols)]
    row_labels = [f"r={r}" for r in range(rows)]
    dp = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            rec.step()
            if (r, c) in blocked:
                dp[r][c] = 0
            elif r == 0 and c == 0:
                dp[r][c] = 1
            else:
                dp[r][c] = (dp[r - 1][c] if r > 0 else 0) + (dp[r][c - 1] if c > 0 else 0)
            rec.emit_table("dp", f"dp[{r}][{c}] = {dp[r][c]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(r, c)], writes=1)

    return {"paths": dp[rows - 1][cols - 1], "rows": rows, "cols": cols, "table": dp}


def house_robber(rec: Recorder, config: dict) -> dict:
    raw_nums = config["params"].get("nums", [2, 7, 9, 3, 1])
    if len(raw_nums) > 40:
        raise ValueError("House Robber DP supports at most 40 houses.")
    nums = [int(x) for x in raw_nums]
    n = len(nums)
    if n == 0:
        rec.emit_table("empty", "No houses.", 1, ["House", "Best"], [["None", 0]])
        return {"max_amount": 0, "robbed_indices": [], "table": []}

    headers = [f"H{i}({nums[i]})" for i in range(n)]
    dp = [0] * n
    take = [False] * n
    dp[0] = max(0, nums[0])
    take[0] = nums[0] > 0
    rec.emit_table("base", f"dp[0] = {dp[0]}.", 1, headers, [dp.copy()], row_labels=["dp"], active_cells=[(0, 0)], writes=1)

    if n >= 2:
        rec.counts["comparisons"] += 1
        if nums[1] > dp[0]:
            dp[1] = nums[1]
            take[1] = True
        else:
            dp[1] = dp[0]
        rec.emit_table("base", f"dp[1] = {dp[1]}.", 2, headers, [dp.copy()], row_labels=["dp"], active_cells=[(0, 1)], writes=1)

    for i in range(2, n):
        rec.step()
        rec.counts["comparisons"] += 1
        rob_cur = dp[i - 2] + nums[i]
        if rob_cur > dp[i - 1]:
            dp[i] = rob_cur
            take[i] = True
        else:
            dp[i] = dp[i - 1]
        rec.emit_table("dp", f"dp[{i}] = {dp[i]}.", 4, headers, [dp.copy()], row_labels=["dp"], active_cells=[(0, i)], writes=1)

    chosen: list[int] = []
    i = n - 1
    while i >= 0:
        rec.step()
        if take[i]:
            chosen.append(i)
            i -= 2
        else:
            i -= 1
    chosen.reverse()
    return {"max_amount": dp[-1], "robbed_indices": chosen, "table": dp}


def word_break_dp(rec: Recorder, config: dict) -> dict:
    s = str(config["params"].get("s", "applepenapple"))[:40]
    word_dict = {str(w) for w in config["params"].get("word_dict", ["apple", "pen"]) if str(w)}
    n = len(s)
    headers = ["Index", "Prefix", "Reachable", "Last Word"]
    dp = [False] * (n + 1)
    parent: list[tuple[int, str] | None] = [None] * (n + 1)
    dp[0] = True
    rows = [[0, "''", True, "—"]]
    rec.emit_table("init", "Empty prefix is reachable.", 1, headers, rows, active_cells=[(0, 2)])

    for i in range(1, n + 1):
        matched = ""
        for j in range(i):
            rec.step()
            rec.counts["comparisons"] += 1
            word = s[j:i]
            if dp[j] and word in word_dict:
                dp[i] = True
                parent[i] = (j, word)
                matched = word
                break
        rows.append([i, s[:i], dp[i], matched or "—"])
        rec.emit_table("dp", f"Prefix {s[:i]!r}: {dp[i]}.", 4, headers, rows, active_cells=[(i, 2)], writes=1)

    words: list[str] = []
    if dp[n]:
        cur = n
        while cur > 0 and parent[cur] is not None:
            rec.step()
            prev, w = parent[cur]
            words.append(w)
            cur = prev
        words.reverse()
    return {"possible": dp[n], "segmentation": words}


def longest_palindromic_subseq(rec: Recorder, config: dict) -> dict:
    s = str(config["params"].get("s", "bbbab"))[:20]
    n = len(s)
    if n == 0:
        rec.emit_table("empty", "Empty string has LPS 0.", 1, ["LPS"], [[0]])
        return {"length": 0, "subsequence": ""}

    headers = list(s)
    row_labels = list(s)
    dp = [[0] * n for _ in range(n)]
    for i in range(n):
        dp[i][i] = 1
    rec.emit_table("init", "Single characters have palindrome length 1.", 1, headers, dp, row_labels=row_labels, active_cells=[(i, i) for i in range(n)])

    for length in range(2, n + 1):
        for i in range(n - length + 1):
            rec.step()
            j = i + length - 1
            rec.counts["comparisons"] += 1
            if s[i] == s[j]:
                dp[i][j] = 2 + (dp[i + 1][j - 1] if i + 1 <= j - 1 else 0)
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j - 1])
            rec.emit_table("dp", f"dp[{i}][{j}] = {dp[i][j]}.", 4, headers, dp, row_labels=row_labels, active_cells=[(i, j)], writes=1)

    left_chars: list[str] = []
    right_chars: list[str] = []
    i, j = 0, n - 1
    while i <= j:
        rec.step()
        if i == j:
            left_chars.append(s[i])
            break
        if s[i] == s[j]:
            left_chars.append(s[i])
            right_chars.append(s[j])
            i += 1
            j -= 1
        elif dp[i + 1][j] >= dp[i][j - 1]:
            i += 1
        else:
            j -= 1
    pal = "".join(left_chars) + "".join(reversed(right_chars))
    return {"length": dp[0][n - 1], "subsequence": pal}


def boolean_parenthesization(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    if "expr" in params:
        expr = "".join(str(params["expr"]).split())
        symbols = expr[0::2]
        operators = expr[1::2]
    else:
        symbols = "".join(str(params.get("symbols", "TTFT")).split())
        operators = "".join(str(params.get("operators", "|&^")).split())

    n = len(symbols)
    if n == 0:
        rec.emit_table("empty", "Empty expression.", 1, ["True", "False"], [[0, 0]])
        return {"ways_true": 0, "ways_false": 0}
    if any(ch.upper() not in ("T", "F") for ch in symbols):
        raise ValueError("Boolean symbols must only contain 'T' or 'F'.")
    if len(operators) != n - 1:
        raise ValueError("operators length must equal len(symbols) - 1.")
    if n > 14:
        raise ValueError("Expression must have at most 14 boolean symbols.")

    t_dp = [[0] * n for _ in range(n)]
    f_dp = [[0] * n for _ in range(n)]
    for i, ch in enumerate(symbols):
        t_dp[i][i] = 1 if ch.upper() == "T" else 0
        f_dp[i][i] = 1 if ch.upper() == "F" else 0

    headers = [f"j={j}" for j in range(n)]
    row_labels = [f"i={i}" for i in range(n)]

    def snapshot_grid() -> list[list[str]]:
        return [[f"{t_dp[r][c]}/{f_dp[r][c]}" if r <= c else "—" for c in range(n)] for r in range(n)]

    rec.emit_table("init", "Base T/F counts initialized on diagonal.", 1, headers, snapshot_grid(), row_labels=row_labels, active_cells=[(i, i) for i in range(n)])

    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            for k in range(i, j):
                rec.step()
                rec.counts["comparisons"] += 1
                op = operators[k]
                lt, lf = t_dp[i][k], f_dp[i][k]
                rt, rf = t_dp[k + 1][j], f_dp[k + 1][j]
                tot_l, tot_r = lt + lf, rt + rf
                if op == "&":
                    t_dp[i][j] += lt * rt
                    f_dp[i][j] += tot_l * tot_r - lt * rt
                elif op == "|":
                    f_dp[i][j] += lf * rf
                    t_dp[i][j] += tot_l * tot_r - lf * rf
                elif op == "^":
                    t_dp[i][j] += lt * rf + lf * rt
                    f_dp[i][j] += lt * rt + lf * rf
                else:
                    raise ValueError(f"Unsupported boolean operator: {op!r}.")
            rec.emit_table("dp", f"Subexpr [{i}..{j}] T/F = {t_dp[i][j]}/{f_dp[i][j]}.", 4, headers, snapshot_grid(), row_labels=row_labels, active_cells=[(i, j)], writes=1)

    return {"ways_true": t_dp[0][n - 1], "ways_false": f_dp[0][n - 1]}


def egg_dropping(rec: Recorder, config: dict) -> dict:
    eggs = int(config["params"].get("eggs", 2))
    floors = int(config["params"].get("floors", 6))
    if eggs < 0 or eggs > 12 or floors < 0 or floors > 30:
        raise ValueError("Egg Dropping DP supports 0..12 eggs and 0..30 floors.")
    if floors == 0 or eggs == 0:
        rec.emit_table("base", f"eggs={eggs}, floors={floors} -> 0 trials.", 1, ["Trials"], [[0]])
        return {"min_trials": 0, "eggs": eggs, "floors": floors, "table": [[0]]}

    headers = [f"f={f}" for f in range(floors + 1)]
    row_labels = [f"e={e}" for e in range(eggs + 1)]
    dp = [[0] * (floors + 1) for _ in range(eggs + 1)]
    for f in range(floors + 1):
        dp[1][f] = f
    for e in range(1, eggs + 1):
        dp[e][1] = 1
    rec.emit_table("init", f"Base cases for {eggs} egg(s), {floors} floor(s).", 1, headers, dp, row_labels=row_labels, active_cells=[(1, floors)])

    for e in range(2, eggs + 1):
        for f in range(2, floors + 1):
            low_x, high_x = 1, f
            best = f + 1
            best_x = 1
            while low_x <= high_x:
                rec.step()
                rec.counts["comparisons"] += 1
                mid_x = (low_x + high_x) // 2
                broken = dp[e - 1][mid_x - 1]
                survived = dp[e][f - mid_x]
                worst_case = 1 + max(broken, survived)
                if worst_case < best:
                    best = worst_case
                    best_x = mid_x
                if broken < survived:
                    low_x = mid_x + 1
                elif broken > survived:
                    high_x = mid_x - 1
                else:
                    break
            dp[e][f] = best
            rec.emit_table("dp", f"dp[{e}][{f}] = {best} (drop at floor {best_x} balances break vs survive).", 4, headers, dp, row_labels=row_labels, active_cells=[(e, f)], writes=1)

    return {"min_trials": dp[eggs][floors], "eggs": eggs, "floors": floors, "table": dp}


def bitmask_dp_assignment(rec: Recorder, config: dict) -> dict:
    matrix = config["params"].get(
        "cost_matrix",
        [[9, 2, 7, 8], [6, 4, 3, 7], [5, 8, 1, 8], [7, 6, 9, 4]],
    )
    n = len(matrix)
    if n == 0:
        rec.emit_table("empty", "Empty assignment matrix.", 1, ["Cost"], [[0]])
        return {"min_cost": 0, "assignment": []}
    if n > 10 or any(len(row) != n for row in matrix):
        raise ValueError("Assignment cost matrix must be square and at most 10x10.")

    size = 1 << n
    dp: list[int | None] = [None] * size
    parent: list[tuple[int, int] | None] = [None] * size
    dp[0] = 0
    headers = ["Mask", "Workers Done", "Min Cost", "Last Task"]
    rows = [[f"{0:0{n}b}", 0, 0, "—"]]
    rec.emit_table("init", f"Bitmask DP over {n} workers/tasks.", 1, headers, rows, active_cells=[(0, 2)])

    for mask in range(size):
        if dp[mask] is None:
            continue
        worker = mask.bit_count()
        if worker >= n:
            continue
        rec.step()
        rem_bits = (size - 1) ^ mask
        while rem_bits:
            lsb = rem_bits & -rem_bits
            rem_bits ^= lsb
            task = lsb.bit_length() - 1
            nxt = mask | lsb
            rec.counts["comparisons"] += 1
            cand = int(dp[mask]) + int(matrix[worker][task])
            if dp[nxt] is None or cand < int(dp[nxt]):
                dp[nxt] = cand
                parent[nxt] = (mask, task)
                if len(rows) < 64:
                    rows.append([f"{nxt:0{n}b}", worker + 1, cand, task])
                    rec.emit_table(
                        "dp",
                        f"dp[{nxt:0{n}b}] = {cand} (assigning worker {worker} -> task {task} reduces partial cost).",
                        4,
                        headers,
                        rows,
                        active_cells=[(len(rows) - 1, 2)],
                        writes=1,
                    )

    assignment = [0] * n
    cur = size - 1
    for worker in range(n - 1, -1, -1):
        rec.step()
        prev_mask, task = parent[cur]
        assignment[worker] = task
        cur = prev_mask
    final_cost = int(dp[size - 1])
    if len(rows) >= 64:
        rows.append([f"{(size - 1):0{n}b}", n, final_cost, str(assignment)])
        rec.emit_table("complete_dp", f"Optimal assignment cost = {final_cost}.", 5, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {"min_cost": final_cost, "assignment": assignment}


def digit_dp_count(rec: Recorder, config: dict) -> dict:
    low = int(config["params"].get("low", 1))
    high = int(config["params"].get("high", 50))
    target_sum = int(config["params"].get("digit_sum_target", 5))
    if low < 0 or high < 0:
        raise ValueError("Digit DP bounds must be non-negative integers.")
    if high > 1_000_000_000:
        raise ValueError("Upper bound must be at most 1,000,000,000.")
    if target_sum < 0 or target_sum > 200:
        raise ValueError("digit_sum_target must be between 0 and 200.")
    headers = ["Bound", "Pos", "Sum", "Tight", "Count"]
    rows: list[list] = []

    def count_up_to(bound: int, label: str) -> int:
        if bound < 0:
            return 0
        digits = [int(ch) for ch in str(bound)]
        memo: dict[tuple[int, int, int], int] = {}

        def dfs(pos: int, cur_sum: int, tight: int) -> int:
            rem_digits = len(digits) - pos
            if cur_sum > target_sum or cur_sum + 9 * rem_digits < target_sum:
                return 0
            if pos == len(digits):
                return 1 if cur_sum == target_sum else 0
            key = (pos, cur_sum, tight)
            if key in memo:
                rec.counts["comparisons"] += 1
                return memo[key]
            rec.step()
            limit = digits[pos] if tight else 9
            total = 0
            for d in range(limit + 1):
                total += dfs(pos + 1, cur_sum + d, 1 if (tight and d == limit) else 0)
            memo[key] = total
            if len(rows) < 50:
                rows.append([label, pos, cur_sum, bool(tight), total])
                rec.emit_table("dp", f"{label} pos={pos}, sum={cur_sum}, tight={bool(tight)} -> {total} valid suffixes.", 4, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
            return total

        return dfs(0, 0, 1)

    if low > high:
        rec.emit_table("empty", f"Empty range [{low}, {high}].", 1, headers, rows)
        return {"count": 0, "low": low, "high": high, "digit_sum_target": target_sum}

    ans = count_up_to(high, f"<={high}") - count_up_to(low - 1, f"<={low - 1}")
    rows.append([f"[{low},{high}]", "done", target_sum, False, ans])
    rec.emit_table("result", f"{ans} integer(s) in [{low}, {high}] have digit sum {target_sum}.", 5, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
    return {"count": ans, "low": low, "high": high, "digit_sum_target": target_sum}


def tree_dp_independent_set(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    n = max(0, min(64, int(params.get("n", 7))))
    edges = params.get("edges", [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]])
    weights = [int(w) for w in params.get("weights", [10, 4, 5, 8, 2, 7, 3])]
    if len(weights) < n:
        weights.extend([1] * (n - len(weights)))

    headers = ["Node", "Weight", "dp[u][0] (Skip)", "dp[u][1] (Take)", "Selected"]
    if n == 0:
        rec.emit_table("empty", "Empty tree.", 1, headers, [])
        return {"max_weight": 0, "selected_nodes": []}

    adj: list[list[int]] = [[] for _ in range(n)]
    seen_edges: set[tuple[int, int]] = set()
    for u, v in edges:
        iu, iv = int(u), int(v)
        if not (0 <= iu < n and 0 <= iv < n):
            raise ValueError(f"Tree edge ({iu}, {iv}) references vertex out of range [0, {n - 1}].")
        if iu == iv:
            raise ValueError(f"Self-loop ({iu}, {iv}) is not allowed in Tree DP.")
        pair = (min(iu, iv), max(iu, iv))
        if pair in seen_edges:
            raise ValueError(f"Duplicate/parallel edge ({iu}, {iv}) creates a cycle.")
        seen_edges.add(pair)
        adj[iu].append(iv)
        adj[iv].append(iu)

    dp = [[0, 0] for _ in range(n)]
    children: list[list[int]] = [[] for _ in range(n)]
    visited = [False] * n
    rows = [[u, weights[u], 0, 0, "—"] for u in range(n)]

    def dfs(u: int, parent_node: int) -> None:
        rec.step()
        visited[u] = True
        dp[u][0] = 0
        dp[u][1] = weights[u]
        for v in adj[u]:
            if v == parent_node:
                continue
            if visited[v]:
                raise ValueError(f"Cycle detected between nodes {u} and {v}; Tree DP requires an acyclic graph.")
            children[u].append(v)
            dfs(v, u)
            rec.counts["comparisons"] += 1
            dp[u][0] += max(dp[v][0], dp[v][1])
            dp[u][1] += dp[v][0]
        rows[u][2] = dp[u][0]
        rows[u][3] = dp[u][1]
        rec.emit_table("dp", f"Node {u}: skip={dp[u][0]} (children free), take={dp[u][1]} (children must skip).", 4, headers, rows, active_cells=[(u, 2), (u, 3)], writes=2)

    roots = []
    for u in range(n):
        if not visited[u]:
            roots.append(u)
            dfs(u, -1)

    chosen: list[int] = []

    def reconstruct(u: int, must_skip: bool) -> None:
        rec.step()
        take_u = (not must_skip) and dp[u][1] > dp[u][0]
        rows[u][4] = "Yes" if take_u else "No"
        if take_u:
            chosen.append(u)
        for v in children[u]:
            reconstruct(v, take_u)

    total_best = 0
    for root in roots:
        total_best += max(dp[root][0], dp[root][1])
        reconstruct(root, False)
    chosen.sort()
    rec.emit_table(
        "reconstruct",
        f"Maximum weight independent set = {total_best} (nodes {chosen}).",
        5,
        headers,
        rows,
        active_cells=[(u, 4) for u in chosen],
        writes=len(chosen),
    )
    return {"max_weight": total_best, "selected_nodes": chosen}


def interval_dp_burst_balloons(rec: Recorder, config: dict) -> dict:
    nums = [int(x) for x in config["params"].get("nums", [3, 1, 5, 8])][:14]
    if not nums:
        rec.emit_table("empty", "No balloons.", 1, ["Max Coins"], [[0]])
        return {"max_coins": 0, "table": [[0]]}

    arr = [1, *nums, 1]
    m = len(arr)
    headers = [f"j={j}" for j in range(m)]
    row_labels = [f"i={i}" for i in range(m)]
    dp = [[0] * m for _ in range(m)]
    rec.emit_table("init", f"Padded array {arr}.", 1, headers, dp, row_labels=row_labels, active_cells=[(0, m - 1)])

    for length in range(2, m):
        for left in range(0, m - length):
            right = left + length
            best: int | None = None
            for k in range(left + 1, right):
                rec.step()
                rec.counts["comparisons"] += 1
                coins = arr[left] * arr[k] * arr[right] + dp[left][k] + dp[k][right]
                if best is None or coins > best:
                    best = coins
            dp[left][right] = 0 if best is None else best
            rec.emit_table("dp", f"dp[{left}][{right}] = {dp[left][right]} (k is last balloon burst in interval).", 4, headers, dp, row_labels=row_labels, active_cells=[(left, right)], writes=1)

    return {"max_coins": dp[0][m - 1], "table": dp}


# ---------------------------------------------------------------------------
# 4. Backtracking (12)
# ---------------------------------------------------------------------------


def n_queens(rec: Recorder, config: dict) -> dict:
    n = max(1, min(8, int(config["params"].get("n", 4))))
    board: list[list[str | int]] = [["."] * n for _ in range(n)]
    cols: set[int] = set()
    diag1: set[int] = set()
    diag2: set[int] = set()
    queens = [-1] * n
    backtracks = 0

    def emit_board(kind: str, msg: str, line: int, row: int) -> None:
        rec.emit_structure(
            kind,
            msg,
            line,
            "board",
            _board_copy(board),
            pointers={"row": row, "backtracks": backtracks},
            active_indices=[row] if 0 <= row < n else [],
            writes=1,
        )

    def backtrack(row: int) -> bool:
        nonlocal backtracks
        rec.step()
        if row == n:
            return True
        for col in range(n):
            rec.counts["comparisons"] += 1
            if col in cols or (row - col) in diag1 or (row + col) in diag2:
                continue
            cols.add(col)
            diag1.add(row - col)
            diag2.add(row + col)
            board[row][col] = "Q"
            queens[row] = col
            emit_board("place", f"Place queen at ({row}, {col}).", 3, row)
            if backtrack(row + 1):
                return True
            backtracks += 1
            board[row][col] = "."
            queens[row] = -1
            cols.remove(col)
            diag1.remove(row - col)
            diag2.remove(row + col)
            emit_board("backtrack", f"Backtrack from ({row}, {col}).", 5, row)
        return False

    solved = backtrack(0)
    emit_board("solved" if solved else "unsolved", f"{n}-Queens {'solved' if solved else 'has no solution'}.", 6, n - 1 if solved else 0)
    return {
        "solved": solved,
        "n": n,
        "queens": queens if solved else [],
        "board": _board_copy(board),
        "backtracks": backtracks,
    }


def sudoku_solver(rec: Recorder, config: dict) -> dict:
    default_board = [
        [5, 3, 0, 0, 7, 0, 0, 0, 0],
        [6, 0, 0, 1, 9, 5, 0, 0, 0],
        [0, 9, 8, 0, 0, 0, 0, 6, 0],
        [8, 0, 0, 0, 6, 0, 0, 0, 3],
        [4, 0, 0, 8, 0, 3, 0, 0, 1],
        [7, 0, 0, 0, 2, 0, 0, 0, 6],
        [0, 6, 0, 0, 0, 0, 2, 8, 0],
        [0, 0, 0, 4, 1, 9, 0, 0, 5],
        [0, 0, 0, 0, 8, 0, 0, 7, 9],
    ]
    raw = config["params"].get("board", default_board)
    n = len(raw)
    box = math.isqrt(n)
    if n not in (4, 9) or any(len(r) != n for r in raw):
        raise ValueError("Sudoku board must be 4x4 or 9x9.")

    board: list[list[int]] = []
    for row in raw:
        parsed_row: list[int] = []
        for cell in row:
            if isinstance(cell, bool):
                raise ValueError("Sudoku board cells must be digits or '.', not booleans.")
            parsed_row.append(0 if cell in (".", 0, None, "") else int(cell))
        board.append(parsed_row)
    row_mask = [0] * n
    col_mask = [0] * n
    box_mask = [0] * n
    empties: list[tuple[int, int]] = []
    full_mask = (1 << n) - 1

    valid_initial = True
    for r in range(n):
        for c in range(n):
            v = board[r][c]
            if v == 0:
                empties.append((r, c))
            elif not 1 <= v <= n:
                valid_initial = False
            else:
                bit = 1 << (v - 1)
                b = (r // box) * box + (c // box)
                if (row_mask[r] & bit) or (col_mask[c] & bit) or (box_mask[b] & bit):
                    valid_initial = False
                row_mask[r] |= bit
                col_mask[c] |= bit
                box_mask[b] |= bit

    def display_board() -> list[list[str | int]]:
        return [[cell if cell != 0 else "." for cell in row] for row in board]

    if not valid_initial:
        rec.emit_structure("invalid", "Initial board violates Sudoku constraints.", 1, "board", display_board(), pointers={"solved": False})
        return {"solved": False, "board": board, "backtracks": 0}

    backtracks = 0
    rec.emit_structure("init", f"Loaded {n}x{n} Sudoku with {len(empties)} empty cells.", 1, "board", display_board(), pointers={"empty": len(empties)})

    def solve(remaining: list[tuple[int, int]]) -> bool:
        nonlocal backtracks
        rec.step()
        if not remaining:
            return True
        best_idx = 0
        best_avail = 0
        best_count = n + 1
        for idx, (r, c) in enumerate(remaining):
            b = (r // box) * box + (c // box)
            avail = full_mask & ~(row_mask[r] | col_mask[c] | box_mask[b])
            cnt = avail.bit_count()
            rec.counts["comparisons"] += 1
            if cnt < best_count:
                best_count = cnt
                best_avail = avail
                best_idx = idx
                if cnt <= 1:
                    break
        if best_count == 0:
            return False

        r, c = remaining[best_idx]
        b = (r // box) * box + (c // box)
        nxt_remaining = remaining[:best_idx] + remaining[best_idx + 1 :]
        for d in range(1, n + 1):
            bit = 1 << (d - 1)
            if not (best_avail & bit):
                continue
            board[r][c] = d
            row_mask[r] |= bit
            col_mask[c] |= bit
            box_mask[b] |= bit
            rec.emit_structure("place", f"Try {d} at ({r}, {c}).", 4, "board", display_board(), pointers={"cell": f"({r},{c})", "val": d}, active_indices=[r], writes=1)
            if solve(nxt_remaining):
                return True
            backtracks += 1
            board[r][c] = 0
            row_mask[r] &= ~bit
            col_mask[c] &= ~bit
            box_mask[b] &= ~bit
        rec.emit_structure("backtrack", f"Backtrack at ({r}, {c}).", 5, "board", display_board(), pointers={"backtracks": backtracks}, active_indices=[r])
        return False

    solved = solve(empties)
    rec.emit_structure("done", f"Sudoku {'solved' if solved else 'unsolvable'} ({backtracks} backtracks).", 6, "board", display_board(), pointers={"solved": solved, "backtracks": backtracks})
    return {"solved": solved, "board": board, "backtracks": backtracks}


def rat_in_maze(rec: Recorder, config: dict) -> dict:
    maze = config["params"].get("maze", [[1, 0, 0, 0], [1, 1, 0, 1], [0, 1, 0, 0], [1, 1, 1, 1]])
    if not maze or not maze[0]:
        rec.emit_structure("empty", "Empty maze.", 1, "board", [["#"]])
        return {"found": False, "path": [], "moves": ""}

    rows, cols = len(maze), len(maze[0])
    if rows > 10 or cols > 10 or any(len(row) != cols for row in maze):
        raise ValueError("Maze must be rectangular and at most 10x10.")
    grid = [[1 if int(maze[r][c]) else 0 for c in range(cols)] for r in range(rows)]
    disp = [["." if grid[r][c] else "#" for c in range(cols)] for r in range(rows)]
    if grid[0][0] == 0 or grid[rows - 1][cols - 1] == 0:
        rec.emit_structure("blocked", "Start or goal cell is blocked.", 1, "board", disp, pointers={"found": False})
        return {"found": False, "path": [], "moves": ""}

    visited = [[False] * cols for _ in range(rows)]
    path: list[list[int]] = []
    moves: list[str] = []
    dirs = ((1, 0, "D"), (0, 1, "R"), (-1, 0, "U"), (0, -1, "L"))

    def dfs(r: int, c: int) -> bool:
        rec.step()
        visited[r][c] = True
        path.append([r, c])
        disp[r][c] = "P"
        rec.emit_structure("step", f"Visit ({r}, {c}).", 3, "board", _board_copy(disp), pointers={"pos": f"({r},{c})"}, active_indices=[r], writes=1)
        if r == rows - 1 and c == cols - 1:
            return True
        for dr, dc, label in dirs:
            nr, nc = r + dr, c + dc
            rec.counts["comparisons"] += 1
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 1 and not visited[nr][nc]:
                moves.append(label)
                if dfs(nr, nc):
                    return True
                moves.pop()
        path.pop()
        disp[r][c] = "x"
        rec.emit_structure("backtrack", f"Dead end at ({r}, {c}); backtrack.", 5, "board", _board_copy(disp), pointers={"pos": f"({r},{c})"}, active_indices=[r])
        return False

    found = dfs(0, 0)
    return {"found": found, "path": path if found else [], "moves": "".join(moves) if found else ""}


def subset_generation(rec: Recorder, config: dict) -> dict:
    nums = list(config["params"].get("nums", [1, 2, 3]))[:6]
    subsets: list[list] = []
    cur: list = []

    def backtrack(idx: int) -> None:
        rec.step()
        if idx == len(nums):
            snap = cur.copy()
            subsets.append(snap)
            rec.emit_structure(
                "record",
                f"Record subset {snap}.",
                2,
                "generic",
                [str(s) for s in subsets],
                pointers={"current": str(snap), "count": len(subsets)},
                active_indices=[len(subsets) - 1],
                writes=1,
            )
            return
        cur.append(nums[idx])
        rec.emit_structure(
            "include",
            f"Include {nums[idx]} -> {cur}.",
            4,
            "generic",
            [str(s) for s in subsets] if subsets else [str(cur)],
            pointers={"index": idx, "current": str(cur)},
            active_indices=[max(0, len(subsets) - 1)],
        )
        backtrack(idx + 1)
        cur.pop()
        backtrack(idx + 1)

    backtrack(0)
    return {"subsets": subsets, "count": len(subsets)}


def permutation_generation(rec: Recorder, config: dict) -> dict:
    nums = list(config["params"].get("nums", [1, 2, 3]))[:5]
    perms: list[list] = []
    arr = nums.copy()

    def backtrack(start: int) -> None:
        rec.step()
        if start == len(arr):
            snap = arr.copy()
            perms.append(snap)
            rec.emit_structure(
                "record",
                f"Emit permutation {snap}.",
                2,
                "generic",
                [str(p) for p in perms],
                pointers={"count": len(perms)},
                active_indices=[len(perms) - 1],
                writes=1,
            )
            return
        for i in range(start, len(arr)):
            arr[start], arr[i] = arr[i], arr[start]
            rec.counts["swaps"] += 1
            backtrack(start + 1)
            arr[start], arr[i] = arr[i], arr[start]

    backtrack(0)
    return {"permutations": perms, "count": len(perms)}


def combination_sum(rec: Recorder, config: dict) -> dict:
    raw_cands = [int(c) for c in config["params"].get("candidates", [2, 3, 6, 7])]
    if any(c <= 0 for c in raw_cands):
        raise ValueError("Combination sum candidates must be positive integers.")
    candidates = sorted(set(raw_cands))[:12]
    target = int(config["params"].get("target", 7))
    if target > 40:
        raise ValueError("Combination sum target must be at most 40.")
    results: list[list[int]] = []
    cur: list[int] = []
    truncated = False

    if target < 0:
        rec.emit_structure("empty", "Negative target has no combinations.", 1, "generic", [], pointers={"target": target})
        return {"combinations": [], "count": 0, "target": target, "truncated": False}
    if target == 0:
        rec.emit_structure("found", "Target 0 achieved by [].", 2, "generic", ["[]"], pointers={"target": 0}, active_indices=[0])
        return {"combinations": [[]], "count": 1, "target": 0, "truncated": False}

    def dfs(start: int, rem: int) -> None:
        nonlocal truncated
        rec.step()
        if rem == 0:
            snap = cur.copy()
            results.append(snap)
            rec.emit_structure(
                "found",
                f"Found combination {snap}.",
                2,
                "generic",
                [str(r) for r in results],
                pointers={"current": str(snap), "target": target},
                active_indices=[len(results) - 1],
                writes=1,
            )
            return
        for i in range(start, len(candidates)):
            val = candidates[i]
            rec.counts["comparisons"] += 1
            if val > rem:
                break
            if len(results) >= 40:
                truncated = True
                return
            cur.append(val)
            dfs(i, rem - val)
            cur.pop()

    dfs(0, target)
    if truncated:
        rec.emit_structure("limit", "Stopped after reaching display cap of 40 combinations.", 5, "generic", [str(r) for r in results], pointers={"count": len(results), "truncated": True})
    elif not results:
        rec.emit_structure("none", f"No combinations sum to {target}.", 5, "generic", [f"target={target}"], pointers={"count": 0})
    return {"combinations": results, "count": len(results), "target": target, "truncated": truncated}


def word_search_grid(rec: Recorder, config: dict) -> dict:
    board = config["params"].get(
        "board",
        [["A", "B", "C", "E"], ["S", "F", "C", "S"], ["A", "D", "E", "E"]],
    )
    word = str(config["params"].get("word", "ABCCED"))
    if word == "":
        disp = [[str(c) for c in r] for r in board] if board else [["."]]
        rec.emit_structure("empty", "Empty word trivially matches.", 1, "board", disp, pointers={"found": True})
        return {"found": True, "word": "", "path": []}
    if not board or not board[0]:
        rec.emit_structure("empty", "Empty board.", 1, "board", [["."]], pointers={"found": False})
        return {"found": False, "word": word, "path": []}

    rows, cols = len(board), len(board[0])
    if any(len(row) != cols for row in board) or rows > 10 or cols > 10:
        raise ValueError("Word search board must be rectangular and at most 10x10.")
    if len(word) > rows * cols:
        rec.emit_structure("not_found", f"Word length {len(word)} exceeds grid cells.", 1, "board", [[str(c) for c in r] for r in board], pointers={"found": False})
        return {"found": False, "word": word, "path": []}
    disp = [[str(board[r][c]) for c in range(cols)] for r in range(rows)]
    used = [[False] * cols for _ in range(rows)]
    path: list[list[int]] = []

    def dfs(r: int, c: int, idx: int) -> bool:
        rec.step()
        rec.counts["comparisons"] += 1
        if str(board[r][c]) != word[idx]:
            return False
        used[r][c] = True
        path.append([r, c])
        orig = disp[r][c]
        disp[r][c] = f"[{orig}]"
        rec.emit_structure("match", f"Match '{word[idx]}' at ({r}, {c}).", 4, "board", _board_copy(disp), pointers={"word": word, "idx": idx}, active_indices=[r], writes=1)
        if idx == len(word) - 1:
            return True
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not used[nr][nc] and dfs(nr, nc, idx + 1):
                return True
        used[r][c] = False
        path.pop()
        disp[r][c] = orig
        rec.emit_structure("backtrack", f"Unmark ({r}, {c}).", 6, "board", _board_copy(disp), pointers={"word": word, "idx": idx}, active_indices=[r])
        return False

    found = False
    for r in range(rows):
        for c in range(cols):
            if str(board[r][c]) == word[0] and dfs(r, c, 0):
                found = True
                break
        if found:
            break
    if not found:
        rec.emit_structure("not_found", f"Word {word!r} not found in grid.", 7, "board", _board_copy(disp), pointers={"found": False})
    return {"found": found, "word": word, "path": path if found else []}


def knights_tour(rec: Recorder, config: dict) -> dict:
    n = max(1, min(6, int(config["params"].get("n", 5))))
    start = config["params"].get("start", [0, 0])
    sr, sc = int(start[0]), int(start[1])
    if not (0 <= sr < n and 0 <= sc < n):
        raise ValueError("Knight start position must lie within the board.")

    board: list[list[str | int]] = [[-1] * n for _ in range(n)]
    moves = ((2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1))
    board[sr][sc] = 0
    path = [[sr, sc]]

    def display() -> list[list[str | int]]:
        return [[cell if cell != -1 else "." for cell in row] for row in board]

    rec.emit_structure("init", f"Start knight at ({sr}, {sc}) on {n}x{n} board.", 1, "board", display(), pointers={"visited": 1}, active_indices=[sr])
    if n == 1:
        return {"solved": True, "n": 1, "board": board, "visited_count": 1, "path": path}
    if n % 2 == 1 and (sr + sc) % 2 == 1:
        rec.emit_structure("unsolved", f"Parity impossibility on {n}x{n} board from odd cell ({sr}, {sc}).", 6, "board", display(), pointers={"solved": False})
        return {"solved": False, "n": n, "board": display(), "visited_count": 1, "path": []}

    def onward_degree(r: int, c: int) -> int:
        cnt = 0
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and board[nr][nc] == -1:
                cnt += 1
        return cnt

    center = (n - 1) / 2.0

    def backtrack(r: int, c: int, step_idx: int) -> bool:
        rec.step()
        if step_idx == n * n:
            return True
        candidates = []
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            rec.counts["comparisons"] += 1
            if 0 <= nr < n and 0 <= nc < n and board[nr][nc] == -1:
                edge_dist = -((nr - center) ** 2 + (nc - center) ** 2)
                candidates.append((onward_degree(nr, nc), edge_dist, nr, nc))
        candidates.sort()
        for _, _, nr, nc in candidates:
            board[nr][nc] = step_idx
            path.append([nr, nc])
            rec.emit_structure("move", f"Step {step_idx}: knight chooses ({nr}, {nc}) by fewest onward moves (Warnsdorff heuristic).", 4, "board", display(), pointers={"step": step_idx}, active_indices=[nr], writes=1)
            if backtrack(nr, nc, step_idx + 1):
                return True
            board[nr][nc] = -1
            path.pop()
            if rec.iterations > 4000:
                return False
        return False

    solved = backtrack(sr, sc, 1)
    if not solved:
        rec.emit_structure("unsolved", f"No complete tour found from ({sr}, {sc}) on {n}x{n}.", 6, "board", display(), pointers={"solved": False})
    return {"solved": solved, "n": n, "board": board if solved else display(), "visited_count": len(path), "path": path if solved else []}


def tower_of_hanoi(rec: Recorder, config: dict) -> dict:
    n = max(0, min(6, int(config["params"].get("n", 3))))
    pegs = [
        {"name": "Source (A)", "discs": list(range(n, 0, -1))},
        {"name": "Auxiliary (B)", "discs": []},
        {"name": "Target (C)", "discs": []},
    ]
    names = ["A", "B", "C"]
    moves: list[dict] = []
    rec.emit_structure("init", f"Initialized Tower of Hanoi with {n} disc(s).", 1, "hanoi", pegs, pointers={"moves": 0}, active_indices=[0])

    def move_discs(count: int, src: int, aux: int, dst: int) -> None:
        rec.step()
        if count <= 0:
            return
        move_discs(count - 1, src, dst, aux)
        disc = pegs[src]["discs"].pop()
        pegs[dst]["discs"].append(disc)
        moves.append({"disc": disc, "from": names[src], "to": names[dst]})
        rec.emit_structure(
            "move",
            f"Move disc {disc} from {names[src]} to {names[dst]}.",
            3,
            "hanoi",
            pegs,
            pointers={"moves": len(moves), "disc": disc},
            active_indices=[src, dst],
            writes=1,
        )
        move_discs(count - 1, aux, src, dst)

    move_discs(n, 0, 1, 2)
    return {"n": n, "moves": moves, "move_count": len(moves)}


def m_coloring(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    adj = params.get(
        "adjacency",
        [[0, 1, 1, 1], [1, 0, 1, 0], [1, 1, 0, 1], [1, 0, 1, 0]],
    )
    m = int(params.get("m", 3))
    if m < 0:
        raise ValueError("Color count m must be non-negative.")
    m = min(8, m)
    n = len(adj)
    if n > 12 or any(len(row) != n for row in adj):
        raise ValueError("Adjacency matrix must be square and at most 12x12.")
    colors = [0] * n

    def state_items() -> list[dict]:
        return [{"label": f"V{i}: C{colors[i]}" if colors[i] else f"V{i}: -"} for i in range(n)]

    if n == 0:
        rec.emit_structure("empty", "Empty graph.", 1, "generic", [], pointers={"solvable": True})
        return {"solvable": True, "m": m, "colors": []}
    if any(adj[i][i] for i in range(n)):
        rec.emit_structure("impossible", "Self-loop detected: a vertex cannot have a distinct color from itself.", 1, "generic", state_items(), pointers={"solvable": False})
        return {"solvable": False, "m": m, "colors": []}
    if m == 0:
        rec.emit_structure("impossible", "0 colors cannot color a non-empty graph.", 1, "generic", state_items(), pointers={"solvable": False})
        return {"solvable": False, "m": 0, "colors": []}

    def safe(u: int, c: int) -> bool:
        for v in range(n):
            rec.counts["comparisons"] += 1
            if (adj[u][v] or adj[v][u]) and (u == v or colors[v] == c):
                return False
        return True

    def backtrack(u: int) -> bool:
        rec.step()
        if u == n:
            return True
        for c in range(1, m + 1):
            if safe(u, c):
                colors[u] = c
                rec.emit_structure("color", f"Color V{u} with C{c}.", 3, "generic", state_items(), pointers={"vertex": u, "color": c}, active_indices=[u], writes=1)
                if backtrack(u + 1):
                    return True
                colors[u] = 0
                rec.emit_structure("backtrack", f"Uncolor V{u}.", 5, "generic", state_items(), pointers={"vertex": u}, active_indices=[u])
        return False

    solvable = backtrack(0)
    return {"solvable": solvable, "m": m, "colors": colors if solvable else []}


def palindrome_partitioning(rec: Recorder, config: dict) -> dict:
    s = str(config["params"].get("s", "aab"))[:12]
    results: list[list[str]] = []
    cur: list[str] = []

    def is_pal(sub: str) -> bool:
        rec.counts["comparisons"] += 1
        return sub == sub[::-1]

    def dfs(start: int) -> None:
        rec.step()
        if start == len(s):
            snap = cur.copy()
            results.append(snap)
            rec.emit_structure(
                "found",
                f"Partition {snap}.",
                2,
                "generic",
                [str(p) for p in results],
                pointers={"count": len(results)},
                active_indices=[len(results) - 1],
                writes=1,
            )
            return
        for end in range(start + 1, len(s) + 1):
            sub = s[start:end]
            if is_pal(sub):
                cur.append(sub)
                dfs(end)
                cur.pop()

    dfs(0)
    return {"partitions": results, "count": len(results)}


def crossword_solver(rec: Recorder, config: dict) -> dict:
    default_grid = [
        ["+", "-", "+", "-", "+"],
        ["+", "-", "+", "-", "+"],
        ["+", "-", "-", "-", "+"],
        ["+", "-", "+", "-", "+"],
        ["+", "+", "+", "+", "+"],
    ]
    default_words = ["TEA", "PLAN", "CATS"]
    raw_grid = config["params"].get("grid", default_grid)
    words = [str(w).upper() for w in config["params"].get("words", default_words)]
    if not raw_grid or not raw_grid[0]:
        rec.emit_structure("empty", "Empty crossword grid.", 1, "board", [["+"]])
        return {"solved": False, "board": [], "placements": []}

    rows, cols = len(raw_grid), len(raw_grid[0])
    if rows > 12 or cols > 12 or any(len(row) != cols for row in raw_grid):
        raise ValueError("Crossword grid must be rectangular and at most 12x12.")
    board = [
        [str(raw_grid[r][c]) if str(raw_grid[r][c]) in ("+", "#", "-", "_") else str(raw_grid[r][c]).upper() for c in range(cols)]
        for r in range(rows)
    ]
    def is_blocked(r: int, c: int) -> bool:
        return board[r][c] in ("+", "#")

    slots: list[tuple[str, list[tuple[int, int]]]] = []
    for r in range(rows):
        c = 0
        while c < cols:
            if not is_blocked(r, c) and (c == 0 or is_blocked(r, c - 1)):
                coords = []
                k = c
                while k < cols and not is_blocked(r, k):
                    coords.append((r, k))
                    k += 1
                if len(coords) >= 2:
                    slots.append(("H", coords))
                c = k
            else:
                c += 1
    for c in range(cols):
        r = 0
        while r < rows:
            if not is_blocked(r, c) and (r == 0 or is_blocked(r - 1, c)):
                coords = []
                k = r
                while k < rows and not is_blocked(k, c):
                    coords.append((k, c))
                    k += 1
                if len(coords) >= 2:
                    slots.append(("V", coords))
                r = k
            else:
                r += 1

    slots.sort(key=lambda s: -len(s[1]))
    used_words = [False] * len(words)
    placements: list[dict] = []
    rec.emit_structure("init", f"Found {len(slots)} slot(s) for {len(words)} word(s).", 1, "board", _board_copy(board), pointers={"slots": len(slots)})

    def candidates_for(coords: list[tuple[int, int]]) -> list[int]:
        need_len = len(coords)
        return [
            wi
            for wi, word in enumerate(words)
            if not used_words[wi]
            and len(word) == need_len
            and all(board[r][c] in ("-", "_") or board[r][c] == word[i] for i, (r, c) in enumerate(coords))
        ]

    def solve(remaining_slots: list[tuple[str, list[tuple[int, int]]]]) -> bool:
        rec.step()
        if not remaining_slots:
            return True
        best_idx = 0
        best_cands: list[int] | None = None
        for idx, (_, coords) in enumerate(remaining_slots):
            cands = candidates_for(coords)
            rec.counts["comparisons"] += len(cands) + 1
            if best_cands is None or len(cands) < len(best_cands):
                best_idx = idx
                best_cands = cands
                if len(cands) == 0:
                    return False
                if len(cands) == 1:
                    break
        assert best_cands is not None
        direction, coords = remaining_slots[best_idx]
        next_slots = remaining_slots[:best_idx] + remaining_slots[best_idx + 1 :]
        for wi in best_cands:
            word = words[wi]
            prev = [board[r][c] for r, c in coords]
            for i, (r, c) in enumerate(coords):
                board[r][c] = word[i]
            used_words[wi] = True
            placements.append({"word": word, "direction": direction, "start": list(coords[0])})
            rec.emit_structure("place", f"Place {word} ({direction}, MRV slot) at {coords[0]}.", 4, "board", _board_copy(board), pointers={"word": word}, active_indices=[coords[0][0]], writes=len(coords))
            if solve(next_slots):
                return True
            placements.pop()
            used_words[wi] = False
            for i, (r, c) in enumerate(coords):
                board[r][c] = prev[i]
            rec.emit_structure("backtrack", f"Remove {word} from {coords[0]} after downstream conflict.", 5, "board", _board_copy(board), pointers={"backtrack": word}, active_indices=[coords[0][0]])
        return False

    solved = len(slots) <= len(words) and solve(slots)
    return {"solved": solved, "board": _board_copy(board), "placements": placements if solved else []}


# ---------------------------------------------------------------------------
# 5. Branch & Bound (3)
# ---------------------------------------------------------------------------


def knapsack_branch_bound(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    capacity = float(params.get("capacity", 10))
    raw_weights = [float(w) for w in params.get("weights", [2, 3, 5, 7])]
    raw_values = [float(v) for v in params.get("values", [10, 15, 25, 28])]
    if capacity < 0:
        raise ValueError("Knapsack capacity must be non-negative.")
    if len(raw_weights) > 14 or len(raw_values) > 14:
        raise ValueError("Knapsack Branch & Bound supports at most 14 items.")
    if len(raw_weights) != len(raw_values):
        raise ValueError("weights and values must have matching lengths.")
    if any(w < 0 for w in raw_weights):
        raise ValueError("Item weights must be non-negative.")

    eps = 1e-9
    free_profit = 0.0
    free_indices: list[int] = []
    items = []
    for idx, (w, v) in enumerate(zip(raw_weights, raw_values, strict=True)):
        if v <= 0:
            continue
        if w <= eps:
            free_profit += v
            free_indices.append(idx)
        else:
            items.append((v / w, idx, w, v))
    items.sort(key=lambda t: t[0], reverse=True)
    m = len(items)
    headers = ["Node", "Level", "Weight", "Profit", "Upper Bound", "Action"]

    if m == 0 or capacity <= eps:
        final_free = int(free_profit) if free_profit.is_integer() else _clean_float(free_profit)
        rec.emit_table("init", f"Solved directly using {len(free_indices)} weightless positive item(s) -> {final_free}.", 1, headers, [[1, 0, 0, final_free, final_free, "Done"]])
        return {"max_value": final_free, "selected_indices": sorted(free_indices), "nodes_explored": 1, "nodes_pruned": 0}

    all_int_vals = all(v.is_integer() for _, _, _, v in items)

    def upper_bound(level: int, cur_w: float, cur_p: float) -> float:
        if cur_w > capacity + eps:
            return -1.0
        extra = 0.0
        tot_w = cur_w
        idx = level
        while idx < m and tot_w + items[idx][2] <= capacity + eps:
            tot_w += items[idx][2]
            extra += items[idx][3]
            idx += 1
        if idx < m:
            rem_cap = max(0.0, capacity - tot_w)
            extra += rem_cap * (items[idx][3] / items[idx][2])
        if all_int_vals:
            extra = float(math.floor(extra + eps))
        return cur_p + extra

    # Seed tight feasible incumbent via greedy pass in ratio order.
    best_profit = free_profit
    best_taken: tuple[int, ...] = tuple(free_indices)
    gw = 0.0
    for _, orig_idx, w, v in items:
        if gw + w <= capacity + eps:
            gw += w
            best_profit += v
            best_taken = (*best_taken, orig_idx)

    explored = 0
    pruned = 0
    seq = 0
    b0 = upper_bound(0, 0.0, free_profit)
    pq: list[tuple[float, float, int, int, float, float, tuple[int, ...]]] = [(-b0, -free_profit, seq, 0, 0.0, free_profit, tuple(free_indices))]
    rows: list[list] = []

    while pq:
        rec.step()
        neg_b, _, _, level, cur_w, cur_p, taken = heapq.heappop(pq)
        bound = -neg_b
        explored += 1
        rec.counts["comparisons"] += 1
        if bound <= best_profit + eps and level > 0:
            pruned += 1
            if len(rows) < 60:
                rows.append([explored, level, round(cur_w, 2), round(cur_p, 2), round(bound, 2), "Pruned"])
                rec.emit_table("prune", f"Prune node {explored}: optimistic upper bound {bound:.2f} cannot beat best {best_profit:.2f}.", 4, headers, rows, active_cells=[(len(rows) - 1, 5)])
            continue

        action = "Branch"
        if cur_p > best_profit + eps:
            best_profit = cur_p
            best_taken = taken
            action = "New Best"

        if len(rows) < 60:
            rows.append([explored, level, round(cur_w, 2), round(cur_p, 2), round(bound, 2), action])
            rec.emit_table("expand", f"Explore level {level}: weight={cur_w:.2f}, profit={cur_p:.2f}, ub={bound:.2f} ({action}).", 3, headers, rows, active_cells=[(len(rows) - 1, 4), (len(rows) - 1, 5)], writes=1)

        if level == m or bound <= best_profit + eps:
            continue

        _, orig_idx, w, v = items[level]
        if cur_w + w <= capacity + eps:
            inc_w, inc_p = cur_w + w, cur_p + v
            inc_taken = (*taken, orig_idx)
            inc_b = upper_bound(level + 1, inc_w, inc_p)
            if inc_b > best_profit + eps:
                seq += 1
                heapq.heappush(pq, (-inc_b, -inc_p, seq, level + 1, inc_w, inc_p, inc_taken))
            else:
                pruned += 1
        else:
            pruned += 1

        exc_b = upper_bound(level + 1, cur_w, cur_p)
        if exc_b > best_profit + eps:
            seq += 1
            heapq.heappush(pq, (-exc_b, -cur_p, seq, level + 1, cur_w, cur_p, taken))
        else:
            pruned += 1

    final_val = round(best_profit) if abs(best_profit - round(best_profit)) <= eps else _clean_float(best_profit)
    return {
        "max_value": final_val,
        "selected_indices": sorted(best_taken),
        "nodes_explored": explored,
        "nodes_pruned": pruned,
    }


def assignment_branch_bound(rec: Recorder, config: dict) -> dict:
    matrix = config["params"].get(
        "cost_matrix",
        [[9, 2, 7, 8], [6, 4, 3, 7], [5, 8, 1, 8], [7, 6, 9, 4]],
    )
    n = len(matrix)
    headers = ["Node", "Worker", "Cost So Far", "Lower Bound", "Action"]
    if n == 0:
        rec.emit_table("empty", "Empty cost matrix.", 1, headers, [[0, 0, 0, 0, "Done"]])
        return {"min_cost": 0, "assignment": [], "nodes_explored": 1, "nodes_pruned": 0}
    if n > 10 or any(len(row) != n for row in matrix):
        raise ValueError("Assignment matrix must be square and at most 10x10.")

    eps = 1e-9
    costs = [[float(matrix[r][c]) for c in range(n)] for r in range(n)]
    all_int = all(val.is_integer() for row in costs for val in row)

    def fmt_cost(v: float) -> int | float:
        return round(v) if (all_int or abs(v - round(v)) <= eps) else round(_clean_float(v), 6)

    def calc_lb(row: int, used_mask: int, cur_cost: float) -> float:
        if row == n:
            return cur_cost
        rem_cols = [c for c in range(n) if not (used_mask & (1 << c))]
        row_mins = []
        red = 0.0
        for r in range(row, n):
            rm = min(costs[r][c] for c in rem_cols)
            row_mins.append(rm)
            red += rm
        col_red = 0.0
        for c in rem_cols:
            cm = min(costs[r][c] - row_mins[idx] for idx, r in enumerate(range(row, n)))
            col_red += cm
        return cur_cost + red + col_red

    # Greedy nearest-unused incumbent guarantees a finite initial bound.
    g_mask = 0
    g_cost = 0.0
    g_assign: list[int] = []
    for r in range(n):
        best_c = min((c for c in range(n) if not (g_mask & (1 << c))), key=lambda c: costs[r][c])
        g_mask |= 1 << best_c
        g_cost += costs[r][best_c]
        g_assign.append(best_c)

    best_cost: float = g_cost + eps
    best_assign: list[int] = list(g_assign)
    true_best: float = g_cost
    explored = 0
    pruned = 0
    seq = 0
    lb0 = calc_lb(0, 0, 0.0)
    pq: list[tuple[float, int, int, int, float, tuple[int, ...]]] = [(lb0, seq, 0, 0, 0.0, ())]
    best_seen_mask: dict[int, float] = {0: 0.0}
    rows: list[list] = []

    while pq:
        rec.step()
        lb, _, worker, used_mask, cur_cost, assign = heapq.heappop(pq)
        if cur_cost > best_seen_mask.get(used_mask, math.inf) + eps:
            pruned += 1
            continue
        explored += 1
        rec.counts["comparisons"] += 1
        if lb >= true_best - eps and not (worker == n and cur_cost <= true_best + eps):
            pruned += 1
            if len(rows) < 60:
                rows.append([explored, worker, fmt_cost(cur_cost), fmt_cost(lb), "Pruned"])
                rec.emit_table("prune", f"Prune node {explored} (reduced lower bound {fmt_cost(lb)} >= best {fmt_cost(true_best)}).", 4, headers, rows, active_cells=[(len(rows) - 1, 4)])
            continue

        if worker == n:
            if cur_cost < best_cost:
                best_cost = cur_cost
                true_best = cur_cost
                best_assign = list(assign)
                if len(rows) < 60:
                    rows.append([explored, worker, fmt_cost(cur_cost), fmt_cost(lb), f"Best {fmt_cost(true_best)}"])
                    rec.emit_table("best", f"Found optimal assignment cost {fmt_cost(true_best)}: {best_assign}.", 5, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
            continue

        if len(rows) < 60:
            rows.append([explored, worker, fmt_cost(cur_cost), fmt_cost(lb), "Branch"])
            rec.emit_table("expand", f"Expand worker {worker} (reduced matrix lower bound={fmt_cost(lb)}).", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)

        for task in range(n):
            if used_mask & (1 << task):
                continue
            nxt_cost = cur_cost + costs[worker][task]
            nxt_mask = used_mask | (1 << task)
            if nxt_cost >= best_seen_mask.get(nxt_mask, math.inf) - eps:
                pruned += 1
                continue
            nxt_lb = calc_lb(worker + 1, nxt_mask, nxt_cost)
            if nxt_lb < true_best - eps:
                best_seen_mask[nxt_mask] = nxt_cost
                seq += 1
                heapq.heappush(pq, (nxt_lb, seq, worker + 1, nxt_mask, nxt_cost, (*assign, task)))
            else:
                pruned += 1

    return {
        "min_cost": fmt_cost(true_best),
        "assignment": best_assign,
        "nodes_explored": explored,
        "nodes_pruned": pruned,
    }


def job_scheduling_bb(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get(
        "jobs",
        [
            {"id": "J1", "deadline": 2, "penalty": 5, "duration": 1},
            {"id": "J2", "deadline": 1, "penalty": 10, "duration": 1},
            {"id": "J3", "deadline": 2, "penalty": 6, "duration": 2},
            {"id": "J4", "deadline": 4, "penalty": 3, "duration": 1},
        ],
    )
    if len(raw) > 12:
        raise ValueError("Job Scheduling Branch & Bound supports at most 12 jobs.")
    headers = ["Node", "Level", "Time Used", "Penalty", "Lower Bound", "Action"]
    if not raw:
        rec.emit_table("empty", "No jobs to schedule.", 1, headers, [[0, 0, 0, 0, 0, "Done"]])
        return {"min_penalty": 0, "scheduled_jobs": [], "late_jobs": [], "nodes_explored": 1, "nodes_pruned": 0}

    jobs = []
    for idx, j in enumerate(raw):
        if isinstance(j, dict):
            dl, dur, pen, jid = int(j["deadline"]), int(j.get("duration", 1)), int(j.get("penalty", j.get("profit", 0))), str(j.get("id", f"J{idx + 1}"))
        else:
            dl, dur, pen, jid = int(j[1]), int(j[2]), int(j[3]), str(j[0])
        if dur <= 0 or dl < 0 or pen < 0:
            raise ValueError(f"Job {jid} requires duration > 0 and non-negative deadline/penalty.")
        jobs.append((dl, dur, pen, jid))
    jobs.sort(key=lambda t: (t[0], t[1], t[3]))
    n = len(jobs)

    def lb_from(level: int, cur_time: int, cur_pen: int) -> int:
        lb = cur_pen
        for i in range(level, n):
            dl, dur, pen, _ = jobs[i]
            if cur_time + dur > dl:
                lb += pen
        return lb

    # Greedy EDF feasible pass for a strong initial incumbent.
    edf_t = 0
    edf_pen = 0
    edf_mask = 0
    for i, (dl, dur, pen, _) in enumerate(jobs):
        if edf_t + dur <= dl:
            edf_t += dur
            edf_mask |= 1 << i
        else:
            edf_pen += pen

    best_penalty = edf_pen
    best_mask = edf_mask
    explored = 0
    pruned = 0
    seq = 0
    best_state_pen: dict[tuple[int, int], int] = {(0, 0): 0}
    pq: list[tuple[int, int, int, int, int, int]] = [(lb_from(0, 0, 0), seq, 0, 0, 0, 0)]
    rows: list[list] = []

    while pq:
        rec.step()
        lb, _, level, cur_time, cur_pen, mask = heapq.heappop(pq)
        if cur_pen > best_state_pen.get((level, cur_time), 10**18):
            pruned += 1
            continue
        explored += 1
        rec.counts["comparisons"] += 1
        if lb >= best_penalty:
            pruned += 1
            if len(rows) < 60:
                rows.append([explored, level, cur_time, cur_pen, lb, "Pruned"])
                rec.emit_table("prune", f"Prune node {explored}: forced late penalty bound {lb} >= incumbent {best_penalty}.", 4, headers, rows, active_cells=[(len(rows) - 1, 5)])
            continue

        if level == n:
            best_penalty = cur_pen
            best_mask = mask
            if len(rows) < 60:
                rows.append([explored, level, cur_time, cur_pen, lb, f"Best ({best_penalty})"])
                rec.emit_table("best", f"New best schedule with penalty {best_penalty}.", 5, headers, rows, active_cells=[(len(rows) - 1, 5)], writes=1)
            continue

        if len(rows) < 60:
            rows.append([explored, level, cur_time, cur_pen, lb, "Branch"])
            rec.emit_table("expand", f"Branch on {jobs[level][3]} (lb={lb}).", 3, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)

        dl, dur, pen, _ = jobs[level]
        if cur_time + dur <= dl:
            inc_t = cur_time + dur
            inc_lb = lb_from(level + 1, inc_t, cur_pen)
            if inc_lb < best_penalty and cur_pen < best_state_pen.get((level + 1, inc_t), 10**18):
                best_state_pen[(level + 1, inc_t)] = cur_pen
                seq += 1
                heapq.heappush(pq, (inc_lb, seq, level + 1, inc_t, cur_pen, mask | (1 << level)))
            else:
                pruned += 1
        else:
            pruned += 1

        exc_pen = cur_pen + pen
        exc_lb = lb_from(level + 1, cur_time, exc_pen)
        if exc_lb < best_penalty and exc_pen < best_state_pen.get((level + 1, cur_time), 10**18):
            best_state_pen[(level + 1, cur_time)] = exc_pen
            seq += 1
            heapq.heappush(pq, (exc_lb, seq, level + 1, cur_time, exc_pen, mask))
        else:
            pruned += 1

    scheduled = [jobs[i][3] for i in range(n) if best_mask & (1 << i)]
    late = [jobs[i][3] for i in range(n) if not (best_mask & (1 << i))]
    return {
        "min_penalty": best_penalty,
        "scheduled_jobs": scheduled,
        "late_jobs": late,
        "nodes_explored": explored,
        "nodes_pruned": pruned,
    }


# ---------------------------------------------------------------------------
# 6. Randomized (7)
# ---------------------------------------------------------------------------


def randomized_quicksort(rec: Recorder, target=None) -> list[int]:
    seed = target if isinstance(target, int) and not isinstance(target, bool) else 42
    rng = random.Random(seed)

    def sort_range(low: int, high: int) -> None:
        while low < high:
            rec.step()
            p_idx = rng.randint(low, high)
            if p_idx != low:
                rec.swap(low, p_idx, 2)
            pivot = rec.values[low]
            rec.event("pivot", f"Random pivot {pivot} at index {low}.", 2, (low,), [low, high])
            lt, i, gt = low, low + 1, high
            while i <= gt:
                rec.step()
                cmp = rec.compare(rec.values[i], pivot, (i, lt), 4)
                if cmp < 0:
                    rec.swap(lt, i, 4)
                    lt += 1
                    i += 1
                elif cmp > 0:
                    rec.swap(i, gt, 5)
                    gt -= 1
                else:
                    i += 1
            if lt - low < high - gt:
                sort_range(low, lt - 1)
                low = gt + 1
            else:
                sort_range(gt + 1, high)
                high = lt - 1

    sort_range(0, len(rec.values) - 1)
    return rec.values.copy()


def randomized_quickselect(rec: Recorder, k: int) -> int | None:
    n = len(rec.values)
    if n == 0 or not isinstance(k, int) or isinstance(k, bool) or k < 1 or k > n:
        rec.event("invalid", f"Quickselect k={k} is out of range for length {n}.", 1, ())
        return None

    rng = random.Random(42)
    target_idx = k - 1
    low, high = 0, n - 1
    while low <= high:
        rec.step()
        if low == high:
            rec.event("found", f"{k}-th smallest element is {rec.values[low]} at index {low}.", 6, (low,))
            return rec.values[low]
        p_idx = rng.randint(low, high)
        if p_idx != low:
            rec.swap(low, p_idx, 2)
        pivot = rec.values[low]
        lt, i, gt = low, low + 1, high
        while i <= gt:
            rec.step()
            cmp = rec.compare(rec.values[i], pivot, (i, lt), 4)
            if cmp < 0:
                rec.swap(lt, i, 4)
                lt += 1
                i += 1
            elif cmp > 0:
                rec.swap(i, gt, 4)
                gt -= 1
            else:
                i += 1
        if lt <= target_idx <= gt:
            rec.event("found", f"{k}-th smallest element is {pivot}.", 5, (target_idx,))
            return pivot
        if target_idx < lt:
            high = lt - 1
        else:
            low = gt + 1
    return None


def miller_rabin(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    n = int(params.get("n", 561))
    if n.bit_length() > 256:
        raise ValueError("Input n must fit within 256 bits for Miller-Rabin tracing.")
    rounds = max(1, min(20, int(params.get("rounds", 5))))
    rng = random.Random(_seed_from_params(params))
    headers = ["Round", "Base a", "x = a^d mod n", "Squarings", "Verdict"]

    if n < 2:
        rec.emit_table("trivial", f"{n} < 2 is not prime.", 1, headers, [[0, "—", "—", 0, "Composite"]])
        return {"n": n, "is_prime": False, "rounds": 0, "witness": None}
    if n in (2, 3):
        rec.emit_table("trivial", f"{n} is prime.", 1, headers, [[0, "—", "—", 0, "Prime"]])
        return {"n": n, "is_prime": True, "rounds": 0, "witness": None}
    if n % 2 == 0:
        rec.emit_table("even", f"{n} is even -> composite.", 1, headers, [[0, 2, 0, 0, "Composite (even)"]])
        return {"n": n, "is_prime": False, "rounds": 0, "witness": 2}

    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    # Use deterministic prime bases first (exact for all n < 2^64 with 12 bases), then distinct random bases.
    det_bases = [b for b in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37) if 2 <= b <= n - 2]
    chosen_bases: list[int] = det_bases[:rounds]
    used_bases = set(chosen_bases)
    max_unique = min(rounds, max(1, n - 3))
    while len(chosen_bases) < max_unique:
        cand = rng.randint(2, n - 2)
        if cand not in used_bases:
            used_bases.add(cand)
            chosen_bases.append(cand)

    rows: list[list] = []
    for r_idx, a in enumerate(chosen_bases, 1):
        rec.step()
        x = pow(a, d, n)
        rec.counts["comparisons"] += 1
        if x == 1 or x == n - 1:
            rows.append([r_idx, a, x, 0, "Probably prime"])
            rec.emit_table("round", f"Round {r_idx}: base {a} passes Fermat/square-root check immediately.", 4, headers, rows, active_cells=[(r_idx - 1, 4)], writes=1)
            continue
        witness = True
        squarings = 0
        for _ in range(s - 1):
            rec.step()
            x = pow(x, 2, n)
            squarings += 1
            rec.counts["comparisons"] += 1
            if x == 1:
                break
            if x == n - 1:
                witness = False
                break
        if witness:
            rows.append([r_idx, a, x, squarings, "Composite witness"])
            rec.emit_table("witness", f"Round {r_idx}: base {a} violates -1 mod n condition -> provably composite!", 6, headers, rows, active_cells=[(r_idx - 1, 4)], writes=1)
            return {"n": n, "is_prime": False, "rounds": r_idx, "witness": a}
        rows.append([r_idx, a, x, squarings, "Probably prime"])
        rec.emit_table("round", f"Round {r_idx}: base {a} reaches -1 mod n after {squarings} squaring(s).", 5, headers, rows, active_cells=[(r_idx - 1, 4)], writes=1)

    return {"n": n, "is_prime": True, "rounds": len(chosen_bases), "witness": None}


def monte_carlo_pi(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    samples = max(1, min(2000, int(params.get("samples", 80))))
    rng = random.Random(_seed_from_params(params))
    bounds = {"minX": 0.0, "maxX": 1.0, "minY": 0.0, "maxY": 1.0}
    arc = [[0.0, 0.0]] + [[math.cos(t * math.pi / 40.0), math.sin(t * math.pi / 40.0)] for t in range(21)]

    points: list[list[float]] = []
    inside_indices: list[int] = []
    inside = 0
    emit_stride = max(1, samples // 40)

    for i in range(1, samples + 1):
        rec.step()
        x, y = rng.random(), rng.random()
        rec.counts["comparisons"] += 1
        in_circle = (x * x + y * y) <= 1.0
        if in_circle:
            inside += 1
        if len(points) < 120:
            if in_circle:
                inside_indices.append(len(points))
            points.append([round(x, 4), round(y, 4)])
        if i % emit_stride == 0 or i == samples:
            pi_est = 4.0 * inside / i
            rec.emit_structure(
                "sample",
                f"Sample {i}/{samples}: {inside} inside -> pi ≈ {pi_est:.4f}.",
                4,
                "points",
                points,
                pointers={"samples": i, "inside": inside, "pi_est": round(pi_est, 4)},
                active_indices=inside_indices,
                extra={"bounds": bounds, "hull": arc},
                writes=1,
            )

    pi_est = 4.0 * inside / samples
    return {
        "pi_estimate": _clean_float(pi_est),
        "samples": samples,
        "inside": inside,
        "error": _clean_float(abs(pi_est - math.pi)),
    }


def las_vegas_nqueens(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    n = max(1, min(10, int(params.get("n", 8))))
    max_restarts = max(1, min(400, int(params.get("max_restarts", 200))))
    rng = random.Random(_seed_from_params(params))

    def build_board(queens: list[int]) -> list[list[str]]:
        return [["Q" if queens[r] == c else "." for c in range(n)] for r in range(n)]

    if n in (2, 3):
        rec.emit_structure("impossible", f"{n}-Queens has no valid solution.", 1, "board", build_board([-1] * n), pointers={"solved": False})
        return {"solved": False, "n": n, "queens": [], "board": build_board([-1] * n), "attempts": 1}

    attempts = 0
    for _ in range(max_restarts):
        attempts += 1
        queens = [-1] * n
        cols: set[int] = set()
        d1: set[int] = set()
        d2: set[int] = set()
        failed = False
        for row in range(n):
            rec.step()
            safe_cols = [c for c in range(n) if c not in cols and (row - c) not in d1 and (row + c) not in d2]
            rec.counts["comparisons"] += n
            if not safe_cols:
                failed = True
                break
            col = rng.choice(safe_cols)
            queens[row] = col
            cols.add(col)
            d1.add(row - col)
            d2.add(row + col)
        if not failed:
            board = build_board(queens)
            rec.emit_structure("solved", f"Found {n}-Queens solution in {attempts} random attempt(s).", 5, "board", board, pointers={"attempts": attempts}, active_indices=list(range(n)), writes=n)
            return {"solved": True, "n": n, "queens": queens, "board": board, "attempts": attempts}
        if attempts <= 15 or attempts % 10 == 0:
            rec.emit_structure("restart", f"Attempt {attempts} hit dead end; restarting.", 4, "board", build_board(queens), pointers={"attempts": attempts})

    board = build_board([-1] * n)
    rec.emit_structure("limit", f"Did not find solution in {max_restarts} restarts.", 6, "board", board, pointers={"attempts": attempts})
    return {"solved": False, "n": n, "queens": [], "board": board, "attempts": attempts}


def karger_min_cut(rec: Recorder, config: dict) -> dict:
    graph = config["graph"] or {"nodes": [], "edges": []}
    if graph.get("directed", False):
        raise ValueError("Karger's Minimum Cut is defined for undirected graphs only.")
    params = config["params"]
    rng = random.Random(_seed_from_params(params))
    trials = max(1, min(48, int(params.get("trials", 16))))

    orig_nodes = list(graph.get("nodes", []))
    raw_edges = list(graph.get("edges", []))
    if len(orig_nodes) <= 1:
        rec.emit_graph("empty", "Fewer than 2 vertices; cut size is 0.", 1, orig_nodes, [])
        return {"cut_size": 0, "partitions": [orig_nodes, []], "cut_edges": [], "trials": 0}

    base_edges = []
    for edge in raw_edges:
        u, v = str(edge["u"]), str(edge["v"])
        if u == v:
            continue
        w = float(edge.get("weight", 1))
        if w <= 0:
            raise ValueError(f"Edge ({u}, {v}) weight must be positive (got {w}).")
        base_edges.append((u, v, w))

    if not base_edges:
        side_a, side_b = [orig_nodes[0]], orig_nodes[1:]
        colors = {u: 0 for u in side_a} | {u: 1 for u in side_b}
        rec.emit_graph("disconnected", "No edges; graph is already partitioned with cut 0.", 1, orig_nodes, [], colors=colors)
        return {"cut_size": 0, "partitions": [side_a, side_b], "cut_edges": [], "trials": 1}

    best_cut = math.inf
    best_groups: tuple[list[str], list[str]] = ([orig_nodes[0]], orig_nodes[1:])

    for trial in range(trials):
        groups: dict[str, list[str]] = {u: [u] for u in orig_nodes}
        edges = list(base_edges)
        emit_this = trial == 0

        while len(groups) > 2 and edges:
            rec.step()
            total_w = sum(e[2] for e in edges)
            pick = rng.random() * total_w
            acc = 0.0
            chosen_idx = len(edges) - 1
            for idx, e in enumerate(edges):
                acc += e[2]
                if acc >= pick:
                    chosen_idx = idx
                    break
            u, v, _ = edges[chosen_idx]
            if emit_this:
                rec.emit_graph(
                    "contract",
                    f"Contract edge ({u}, {v}); {len(groups)} supernodes remain.",
                    3,
                    list(groups),
                    [{"u": a, "v": b, "weight": w} for a, b, w in edges],
                    weighted=True,
                    active_nodes=[u, v],
                    active_edges=[[u, v]],
                    work_steps=1,
                )
            groups[u].extend(groups.pop(v))
            new_edges = []
            for a, b, w in edges:
                na = u if a == v else a
                nb = u if b == v else b
                if na != nb:
                    new_edges.append((na, nb, w))
            edges = new_edges

        keys = list(groups)
        side_a = groups[keys[0]]
        side_b = [node for k in keys[1:] for node in groups[k]]
        set_a = set(side_a)
        cut_val = sum(w for a, b, w in base_edges if (a in set_a) != (b in set_a))
        rec.counts["comparisons"] += 1
        if cut_val < best_cut:
            best_cut = cut_val
            best_groups = (sorted(side_a), sorted(side_b))

    side_a, side_b = best_groups
    set_a = set(side_a)
    cut_edges = [[a, b] for a, b, _ in base_edges if (a in set_a) != (b in set_a)]
    colors = {u: 0 for u in side_a} | {u: 1 for u in side_b}
    clean_cut = int(best_cut) if float(best_cut).is_integer() else _clean_float(best_cut)
    rec.emit_graph(
        "min_cut",
        f"Minimum cut size {clean_cut} across {trials} trial(s).",
        5,
        orig_nodes,
        [{"u": a, "v": b, "weight": w} for a, b, w in base_edges],
        weighted=True,
        active_edges=cut_edges,
        colors=colors,
    )
    return {
        "cut_size": clean_cut,
        "partitions": [side_a, side_b],
        "cut_edges": cut_edges,
        "trials": trials,
    }


def reservoir_sampling(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    stream = list(params.get("stream", [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]))
    k = int(params.get("k", 3))
    rng = random.Random(_seed_from_params(params))
    headers = ["Stream Index", "Item", "Random j", "Action", "Reservoir"]

    if k <= 0 or not stream:
        rec.emit_table("empty", "Empty stream or k <= 0.", 1, headers, [[0, "—", "—", "Stop", "[]"]])
        return {"reservoir": [], "k": k, "stream_length": len(stream)}

    reservoir: list = []
    rows: list[list] = []
    for i, item in enumerate(stream):
        rec.step()
        if i < k:
            reservoir.append(item)
            rows.append([i, item, "—", f"Fill slot {i}", str(reservoir)])
            rec.emit_table("fill", f"Fill reservoir[{i}] = {item}.", 2, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
        else:
            j = rng.randint(0, i)
            rec.counts["comparisons"] += 1
            if j < k:
                reservoir[j] = item
                action = f"Replace slot {j}"
            else:
                action = "Discard"
            rows.append([i, item, j, action, str(reservoir)])
            rec.emit_table("sample", f"Item {item} (i={i}, j={j}) -> {action}.", 4, headers, rows, active_cells=[(len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1 if j < k else 0)

    return {"reservoir": reservoir, "k": k, "stream_length": len(stream)}


# ---------------------------------------------------------------------------
# Catalog & Runners Export (59 Algorithms)
# ---------------------------------------------------------------------------

_DC_GRAPH_DEFAULTS = {
    "graph": {
        "nodes": ["A", "B", "C", "D", "E", "F"],
        "edges": [
            ["A", "B", 1],
            ["A", "C", 1],
            ["B", "C", 1],
            ["D", "E", 1],
            ["D", "F", 1],
            ["E", "F", 1],
            ["C", "D", 1],
        ],
        "directed": False,
        "start": "A",
        "goal": "F",
    },
    "params": {"seed": 42, "trials": 16},
}


DESIGN_CATALOG: dict[str, Algorithm] = {
    # 1. Divide & Conquer (5)
    "closest_pair_points": _spec(
        "Closest pair of points",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Divide points by median x-coordinate, solve halves recursively, then inspect strip within distance d.",
        (
            "sort points by x and by y",
            "if n <= 3: check all pairs directly",
            "split around median x into left and right halves",
            "d = min(solve(left), solve(right))",
            "filter points within d of split line sorted by y",
            "compare each strip point with up to 7 neighbors",
            "return global minimum distance and pair",
        ),
        view="structure",
        defaults={"params": {"points": [[2, 3], [12, 30], [40, 50], [5, 1], [12, 10], [3, 4]]}},
        tags=("divide-and-conquer", "geometry"),
    ),
    "strassen_matrix": _spec(
        "Strassen matrix multiplication",
        "O(n^2.81)",
        "O(n^2.81)",
        "O(n^2.81)",
        "O(n²)",
        "Pads matrices to a power of two and computes 7 recursive block products instead of 8.",
        (
            "pad A and B to next power of 2 size n",
            "if n == 1: return [[A[0][0] * B[0][0]]]",
            "partition A and B into 4 quadrants each",
            "compute 7 Strassen products M1..M7",
            "combine M1..M7 into C11, C12, C21, C22",
            "strip padding to original output dimensions",
        ),
        defaults={
            "params": {
                "A": [[1, 2, 3, 4], [5, 6, 7, 8], [9, 1, 2, 3], [4, 5, 6, 7]],
                "B": [[2, 0, 1, 3], [1, 2, 0, 4], [3, 1, 2, 1], [0, 4, 1, 2]],
            }
        },
        tags=("divide-and-conquer", "matrix"),
    ),
    "max_subarray_dc": _spec(
        "Maximum subarray · divide & conquer",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(log n)",
        "Finds the maximum contiguous subarray sum by taking the best of left, right, and midpoint-crossing sums.",
        (
            "if empty: return sum 0",
            "if low == high: return values[low]",
            "mid = (low + high) // 2",
            "solve left [low, mid] and right [mid+1, high]",
            "scan left suffix and right prefix for best crossing sum",
            "compare left, right, and crossing sums",
            "return best sum and endpoints",
        ),
        view="array",
        input_mode="array",
        defaults={"values": [-2, 1, -3, 4, -1, 2, 1, -5, 4]},
        tags=("divide-and-conquer", "subarray"),
    ),
    "karatsuba_mult": _spec(
        "Karatsuba fast multiplication",
        "O(n^1.58)",
        "O(n^1.58)",
        "O(n^1.58)",
        "O(n)",
        "Splits operands into high/low halves and computes three recursive products instead of four.",
        (
            "handle signs and zero operands",
            "if single digit: return a * b",
            "split a, b at half digit length m",
            "z0 = low1 * low2; z2 = high1 * high2",
            "z1 = (low1 + high1) * (low2 + high2) - z2 - z0",
            "combine z2 * 10^(2m) + z1 * 10^m + z0",
        ),
        defaults={"params": {"x": 1234, "y": 5678}},
        tags=("divide-and-conquer", "arithmetic"),
    ),
    "fft_cooley_tukey": _spec(
        "Cooley–Tukey FFT",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Iterative radix-2 Fast Fourier Transform (with optional zero-padding and inverse mode) via real/imag butterflies.",
        (
            "zero-pad signal to power of 2 length N",
            "permute elements by bit-reversed indices",
            "for butterfly block size 2, 4, ..., N:",
            "    compute twiddle factors cos(θ), sin(θ)",
            "    combine upper and lower butterfly pairs",
            "scale by 1/N if inverse transform requested",
        ),
        defaults={"params": {"signal": [1, 2, 3, 4], "inverse": False}},
        tags=("divide-and-conquer", "signal-processing"),
    ),
    # 2. Greedy (9)
    "activity_selection": _spec(
        "Activity selection · greedy",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Selects the maximum number of mutually compatible activities by sorting on earliest finish time.",
        (
            "sort activities by finish time ascending",
            "last_finish = -infinity",
            "for each activity (start, finish):",
            "    if start >= last_finish: select and update last_finish",
            "    else: skip overlapping activity",
        ),
        defaults={
            "params": {
                "activities": [
                    {"id": "A1", "start": 1, "finish": 4},
                    {"id": "A2", "start": 3, "finish": 5},
                    {"id": "A3", "start": 0, "finish": 6},
                    {"id": "A4", "start": 5, "finish": 7},
                    {"id": "A5", "start": 3, "finish": 9},
                    {"id": "A6", "start": 5, "finish": 9},
                    {"id": "A7", "start": 6, "finish": 10},
                    {"id": "A8", "start": 8, "finish": 11},
                    {"id": "A9", "start": 8, "finish": 12},
                    {"id": "A10", "start": 2, "finish": 14},
                    {"id": "A11", "start": 12, "finish": 16},
                ]
            }
        },
        tags=("greedy", "scheduling"),
    ),
    "fractional_knapsack": _spec(
        "Fractional knapsack",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Greedily takes items by highest value-to-weight ratio, taking a fraction of the last item if needed.",
        (
            "compute value/weight ratio and sort descending",
            "for each item while remaining capacity > 0:",
            "    if item weight <= remaining: take whole item",
            "    else: take remaining / weight fraction",
            "return maximum achievable total value",
        ),
        defaults={
            "params": {
                "capacity": 50,
                "items": [
                    {"name": "I1", "value": 60, "weight": 10},
                    {"name": "I2", "value": 100, "weight": 20},
                    {"name": "I3", "value": 120, "weight": 30},
                ],
            }
        },
        tags=("greedy", "optimization"),
    ),
    "job_sequencing": _spec(
        "Job sequencing with deadlines",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Schedules unit-time jobs in descending profit order into the latest free slot before each deadline.",
        (
            "sort jobs by profit descending",
            "allocate timeline slots up to max deadline",
            "for each job: find latest free slot <= deadline",
            "if found: schedule job and add profit; else reject",
        ),
        defaults={
            "params": {
                "jobs": [
                    {"id": "J1", "deadline": 2, "profit": 100},
                    {"id": "J2", "deadline": 1, "profit": 19},
                    {"id": "J3", "deadline": 2, "profit": 27},
                    {"id": "J4", "deadline": 1, "profit": 25},
                    {"id": "J5", "deadline": 3, "profit": 15},
                ]
            }
        },
        tags=("greedy", "scheduling"),
    ),
    "huffman_coding": _spec(
        "Huffman coding",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Builds an optimal prefix-free binary code by repeatedly merging the two lowest-frequency nodes.",
        (
            "handle empty or single-symbol alphabets",
            "push all (frequency, symbol) nodes onto min-heap",
            "while heap has more than one node:",
            "    pop two smallest nodes and merge their frequencies",
            "traverse tree to assign '0'/'1' prefix-free codes",
        ),
        defaults={"params": {"frequencies": {"a": 5, "b": 9, "c": 12, "d": 13, "e": 16, "f": 45}}},
        tags=("greedy", "compression"),
    ),
    "optimal_merge_pattern": _spec(
        "Optimal merge pattern",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Minimizes total record movements when merging sorted files by always merging the two smallest files.",
        (
            "if <= 1 file: merge cost is 0",
            "heapify file sizes into a min-heap",
            "while > 1 file: pop two smallest, add cost, push sum",
            "return cumulative merge cost",
        ),
        defaults={"params": {"sizes": [20, 30, 10, 5, 30]}},
        tags=("greedy", "heap"),
    ),
    "coin_change_greedy": _spec(
        "Coin change · greedy",
        "O(c log c)",
        "O(c log c)",
        "O(c log c)",
        "O(c)",
        "Takes as many of the largest coin <= remaining amount. Optimal for canonical coin systems (not arbitrary ones).",
        (
            "sort positive coin denominations descending",
            "for each coin while remaining > 0:",
            "    count = remaining // coin; remaining %= coin",
            "return coins used and whether change is exact",
        ),
        defaults={"params": {"coins": [1, 2, 5, 10, 20, 50, 100], "amount": 93}},
        tags=("greedy", "coins"),
    ),
    "interval_scheduling": _spec(
        "Interval scheduling · earliest finish",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Selects a maximum-cardinality subset of non-overlapping intervals by earliest finishing endpoint.",
        (
            "sort intervals by end time ascending",
            "track end time of last accepted interval",
            "if interval start >= last_end: accept interval",
            "else: reject due to overlap",
        ),
        defaults={"params": {"intervals": [[0, 6], [1, 4], [3, 5], [3, 8], [4, 7], [5, 9], [6, 10], [8, 11]]}},
        tags=("greedy", "intervals"),
    ),
    "minimum_platforms": _spec(
        "Minimum railway platforms",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        "Sweeps sorted arrival and departure times with two pointers to find peak concurrent trains.",
        (
            "sort arrival and departure times separately",
            "initialize pointers i = j = 0, platforms = 0",
            "while arrivals remain:",
            "    if arrival <= departure: increment platforms; else decrement",
            "return maximum concurrent platforms needed",
        ),
        defaults={"params": {"arrivals": [900, 940, 950, 1100, 1500, 1800], "departures": [910, 1200, 1120, 1130, 1900, 2000]}},
        tags=("greedy", "sweep-line"),
    ),
    "egyptian_fraction": _spec(
        "Egyptian fraction · Fibonacci–Sylvester",
        "O(nr)",
        "O(nr)",
        "O(nr)",
        "O(nr)",
        "Decomposes a positive fraction into distinct unit fractions 1/d by greedily choosing d = ceil(dr / nr).",
        (
            "extract integer part if numerator >= denominator",
            "while remaining numerator > 0:",
            "    d = ceil(dr / nr); record 1/d",
            "    subtract 1/d and reduce fraction by gcd",
        ),
        defaults={"params": {"numerator": 6, "denominator": 14}},
        tags=("greedy", "number-theory"),
    ),
    # 3. Dynamic Programming (23)
    "fib_memoization": _spec(
        "Fibonacci · top-down memoization",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(n)",
        "Computes Fibonacci numbers recursively while caching solved subproblems in a memo table.",
        (
            "if k in memo: return memo[k]",
            "if k <= 1: memo[k] = k",
            "else: solve(k - 1) + solve(k - 2)",
            "store memo[k] and return value",
        ),
        defaults={"params": {"n": 8}},
        tags=("dynamic-programming", "memoization"),
    ),
    "fib_tabulation": _spec(
        "Fibonacci · bottom-up tabulation",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(n)",
        "Fills a 1D DP table iteratively from F(0) and F(1) up to F(n).",
        (
            "dp[0] = 0",
            "if n >= 1: dp[1] = 1",
            "for i from 2 to n:",
            "    dp[i] = dp[i - 1] + dp[i - 2]",
        ),
        defaults={"params": {"n": 8}},
        tags=("dynamic-programming", "tabulation"),
    ),
    "knapsack_01": _spec(
        "0/1 Knapsack · DP",
        "O(nW)",
        "O(nW)",
        "O(nW)",
        "O(nW)",
        "Computes maximum value without splitting items via 2D DP table over item prefix and capacity.",
        (
            "initialize (n+1) x (W+1) DP table to 0",
            "for each item i and capacity w:",
            "    dp[i][w] = dp[i-1][w]",
            "    if weight[i] <= w: maximize with value[i] + dp[i-1][w - weight[i]]",
            "backtrack table to reconstruct chosen item indices",
        ),
        defaults={"params": {"capacity": 7, "weights": [1, 3, 4, 5], "values": [1, 4, 5, 7]}},
        tags=("dynamic-programming", "knapsack"),
    ),
    "unbounded_knapsack": _spec(
        "Unbounded knapsack · DP",
        "O(nW)",
        "O(nW)",
        "O(nW)",
        "O(W)",
        "Allows unlimited copies of each item type using a 1D DP table over capacity 0..W.",
        (
            "initialize dp[0..W] = 0",
            "for each capacity w from 1 to W:",
            "    for each item with weight <= w: maximize dp[w - weight] + value",
            "reconstruct item choices from parent pointers",
        ),
        defaults={"params": {"capacity": 8, "weights": [1, 3, 4, 5], "values": [10, 40, 50, 70]}},
        tags=("dynamic-programming", "knapsack"),
    ),
    "coin_change_dp": _spec(
        "Coin change · minimum coins DP",
        "O(nA)",
        "O(nA)",
        "O(nA)",
        "O(A)",
        "Finds the minimum number of coins summing to target amount (or reports impossibility as 'inf').",
        (
            "dp[0] = 0; dp[1..amount] = inf",
            "for a from 1 to amount:",
            "    for each coin <= a:",
            "        dp[a] = min(dp[a], dp[a - coin] + 1)",
            "reconstruct coins used if dp[amount] is finite",
        ),
        defaults={"params": {"coins": [1, 2, 5], "amount": 11}},
        tags=("dynamic-programming", "coins"),
    ),
    "lcs_dp": _spec(
        "Longest common subsequence · DP",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "Finds the longest common subsequence between two strings via a 2D prefix DP table.",
        (
            "initialize (m+1) x (n+1) table to 0",
            "for i in 1..m, j in 1..n:",
            "    if s1[i-1] == s2[j-1]: dp[i][j] = 1 + dp[i-1][j-1]",
            "    else: dp[i][j] = max(dp[i-1][j], dp[i][j-1])",
            "backtrack from (m, n) to recover LCS characters",
        ),
        defaults={"params": {"s1": "AGGTAB", "s2": "GXTXAYB"}},
        tags=("dynamic-programming", "strings"),
    ),
    "longest_common_substring": _spec(
        "Longest common substring · DP",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "Tracks the longest matching suffix at each (i, j) pair; resets to 0 on character mismatch.",
        (
            "initialize (m+1) x (n+1) table to 0",
            "for i in 1..m, j in 1..n:",
            "    if s1[i-1] == s2[j-1]: dp[i][j] = dp[i-1][j-1] + 1",
            "    else: dp[i][j] = 0; track global maximum length",
        ),
        defaults={"params": {"s1": "ABABC", "s2": "BABCA"}},
        tags=("dynamic-programming", "strings"),
    ),
    "edit_distance": _spec(
        "Edit distance (Levenshtein) · DP",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "Computes minimum single-character insertions, deletions, and replacements to transform s1 into s2.",
        (
            "initialize row 0 and col 0 with prefix lengths",
            "for i in 1..m, j in 1..n:",
            "    if s1[i-1] == s2[j-1]: dp[i][j] = dp[i-1][j-1]",
            "    else: dp[i][j] = 1 + min(insert, delete, replace)",
            "trace operations back from (m, n) to (0, 0)",
        ),
        defaults={"params": {"s1": "kitten", "s2": "sitting"}},
        tags=("dynamic-programming", "strings"),
    ),
    "matrix_chain_mult": _spec(
        "Matrix chain multiplication · DP",
        "O(n³)",
        "O(n³)",
        "O(n³)",
        "O(n²)",
        "Finds the optimal parenthesization minimizing scalar multiplications for a chain of matrices.",
        (
            "dp[i][i] = 0 for single matrices",
            "for chain length L from 2 to n:",
            "    for start i, end j = i + L - 1:",
            "        try every split k in [i, j-1] and keep minimum cost",
            "reconstruct optimal parenthesization from split table",
        ),
        defaults={"params": {"dims": [10, 30, 5, 60]}},
        tags=("dynamic-programming", "interval-dp"),
    ),
    "rod_cutting": _spec(
        "Rod cutting · DP",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "O(n)",
        "Determines the optimal cuts of a rod of length n to maximize total sale revenue.",
        (
            "dp[0] = 0",
            "for length i from 1 to L:",
            "    for first cut j from 1 to min(i, len(prices)):",
            "        dp[i] = max(dp[i], prices[j-1] + dp[i-j])",
            "reconstruct optimal piece lengths",
        ),
        defaults={"params": {"prices": [1, 5, 8, 9, 10, 17, 17, 20], "length": 8}},
        tags=("dynamic-programming", "optimization"),
    ),
    "subset_sum_dp": _spec(
        "Subset sum · DP",
        "O(nS)",
        "O(nS)",
        "O(nS)",
        "O(nS)",
        "Determines if a subset sums to target S and reconstructs a witnessing subset.",
        (
            "dp[i][0] = True for all prefixes",
            "for item i and sum s from 1 to target:",
            "    if negative values: track reachable sum dictionary",
            "    else: dp[i][s] = dp[i-1][s] or dp[i-1][s - val]",
            "reconstruct subset if dp[n][target] is True",
        ),
        defaults={"params": {"nums": [3, 34, 4, 12, 5, 2], "target": 9}},
        tags=("dynamic-programming", "subset"),
    ),
    "equal_sum_partition": _spec(
        "Equal sum partition · DP",
        "O(1)*",
        "O(nS)",
        "O(nS)",
        "O(nS)",
        "Checks whether an array can be split into two subsets of equal sum via subset-sum DP on total/2.",
        (
            "compute total sum; return False immediately if odd",
            "initialize subset-sum DP table for target = total // 2",
            "for each item i and sum s:",
            "    dp[i][s] = dp[i-1][s] or dp[i-1][s - val]",
            "partition elements into partition_a and partition_b",
        ),
        defaults={"params": {"nums": [1, 5, 11, 5]}},
        tags=("dynamic-programming", "subset"),
    ),
    "min_path_sum_dp": _spec(
        "Minimum path sum · grid DP",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "Computes the minimum-cost path from top-left to bottom-right moving only right or down.",
        (
            "handle empty grid",
            "fill first row and first column prefix sums",
            "for each interior cell (r, c):",
            "    dp[r][c] = grid[r][c] + min(dp[r-1][c], dp[r][c-1])",
            "backtrack from bottom-right to reconstruct path",
        ),
        defaults={"params": {"grid": [[1, 3, 1], [1, 5, 1], [4, 2, 1]]}},
        tags=("dynamic-programming", "grid"),
    ),
    "unique_paths_dp": _spec(
        "Unique grid paths · DP",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "O(mn)",
        "Counts distinct right/down paths from (0, 0) to (rows-1, cols-1), respecting optional obstacles.",
        (
            "return 0 for zero dimensions or blocked cells",
            "dp[0][0] = 1 unless blocked",
            "for each cell (r, c):",
            "    dp[r][c] = dp[r-1][c] + dp[r][c-1]",
        ),
        defaults={"params": {"rows": 3, "cols": 7}},
        tags=("dynamic-programming", "combinatorics"),
    ),
    "house_robber": _spec(
        "House robber · 1D DP",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(n)",
        "Maximizes non-adjacent sum along a row of houses and reconstructs chosen indices.",
        (
            "dp[0] = max(0, nums[0])",
            "dp[1] = max(dp[0], nums[1])",
            "for i from 2 to n - 1:",
            "    dp[i] = max(dp[i-1], dp[i-2] + nums[i])",
            "backtrack decisions to list robbed indices",
        ),
        defaults={"params": {"nums": [2, 7, 9, 3, 1]}},
        tags=("dynamic-programming", "1d-dp"),
    ),
    "word_break_dp": _spec(
        "Word break · DP",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "O(n)",
        "Checks if string s can be segmented into dictionary words and reconstructs a valid segmentation.",
        (
            "dp[0] = True (empty prefix)",
            "for prefix length i from 1 to n:",
            "    for split j from 0 to i - 1:",
            "        if dp[j] and s[j:i] in word_dict: dp[i] = True",
            "backtrack parent links to recover word sequence",
        ),
        defaults={"params": {"s": "applepenapple", "word_dict": ["apple", "pen"]}},
        tags=("dynamic-programming", "strings"),
    ),
    "longest_palindromic_subseq": _spec(
        "Longest palindromic subsequence · DP",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "Computes the longest palindromic subsequence via interval DP and reconstructs the palindrome.",
        (
            "dp[i][i] = 1 for all single characters",
            "for substring length L from 2 to n:",
            "    for start i, end j = i + L - 1:",
            "        if s[i] == s[j]: dp[i][j] = 2 + dp[i+1][j-1]; else max(dp[i+1][j], dp[i][j-1])",
            "reconstruct symmetric left/right characters",
        ),
        defaults={"params": {"s": "bbbab"}},
        tags=("dynamic-programming", "strings"),
    ),
    "boolean_parenthesization": _spec(
        "Boolean parenthesization · DP",
        "O(n³)",
        "O(n³)",
        "O(n³)",
        "O(n²)",
        "Counts ways to parenthesize a boolean expression of T/F and &, |, ^ operators to evaluate True.",
        (
            "initialize diagonal T[i][i] and F[i][i]",
            "for subexpression length L from 2 to n:",
            "    for split operator k between i and j:",
            "        accumulate True and False counts per operator truth table",
        ),
        defaults={"params": {"symbols": "TTFT", "operators": "|&^"}},
        tags=("dynamic-programming", "interval-dp"),
    ),
    "egg_dropping": _spec(
        "Egg dropping · minimax DP",
        "O(ef log f)",
        "O(ef log f)",
        "O(ef log f)",
        "O(ef)",
        "Finds the minimum worst-case trials needed with e eggs and f floors to locate the critical floor.",
        (
            "set base cases dp[1][f] = f and dp[e][1] = 1",
            "for eggs e from 2 to E and floors f from 2 to F:",
            "    for drop floor x in 1..f:",
            "        dp[e][f] = min over x of (1 + max(dp[e-1][x-1], dp[e][f-x]))",
        ),
        defaults={"params": {"eggs": 2, "floors": 6}},
        tags=("dynamic-programming", "minimax"),
    ),
    "bitmask_dp_assignment": _spec(
        "Bitmask DP · worker assignment",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(2^n)",
        "Solves the minimum-cost bipartite assignment problem using subset bitmasks over assigned tasks.",
        (
            "dp[0] = 0",
            "for each reachable bitmask of assigned tasks:",
            "    worker = popcount(mask)",
            "    for each unassigned task: relax dp[mask | (1 << task)]",
            "reconstruct optimal worker-to-task assignment",
        ),
        defaults={"params": {"cost_matrix": [[9, 2, 7, 8], [6, 4, 3, 7], [5, 8, 1, 8], [7, 6, 9, 4]]}},
        tags=("dynamic-programming", "bitmask"),
    ),
    "digit_dp_count": _spec(
        "Digit DP · digit-sum count",
        "O(D·S)",
        "O(D·S)",
        "O(D·S)",
        "O(D·S)",
        "Counts integers in [low, high] whose digits sum to digit_sum_target using tight-bound memoization.",
        (
            "decompose count([low, high]) = count(high) - count(low - 1)",
            "memoize dfs(pos, cur_sum, tight)",
            "branch over digit d from 0 to (digits[pos] if tight else 9)",
            "return 1 at end iff cur_sum == target_sum",
            "combine prefix counts for exact range answer",
        ),
        defaults={"params": {"low": 1, "high": 50, "digit_sum_target": 5}},
        tags=("dynamic-programming", "digit-dp"),
    ),
    "tree_dp_independent_set": _spec(
        "Tree DP · max independent set",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(n)",
        "Computes the maximum-weight independent set on a tree with skip/take states per subtree.",
        (
            "build adjacency list from edges",
            "post-order DFS computing dp[u][0] (skip) and dp[u][1] (take)",
            "dp[u][0] += max(dp[v][0], dp[v][1])",
            "dp[u][1] = weight[u] + sum(dp[v][0])",
            "top-down pass reconstructs selected nodes",
        ),
        defaults={
            "params": {
                "n": 7,
                "edges": [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]],
                "weights": [10, 4, 5, 8, 2, 7, 3],
            }
        },
        tags=("dynamic-programming", "tree-dp"),
    ),
    "interval_dp_burst_balloons": _spec(
        "Burst balloons · interval DP",
        "O(n³)",
        "O(n³)",
        "O(n³)",
        "O(n²)",
        "Maximizes coins by choosing which balloon k bursts LAST inside each open interval (left, right).",
        (
            "pad balloons with virtual boundary 1s",
            "for interval width from 2 to m - 1:",
            "    for each (left, right) pair:",
            "        dp[left][right] = max over last burst k of arr[left]*arr[k]*arr[right] + dp[left][k] + dp[k][right]",
        ),
        defaults={"params": {"nums": [3, 1, 5, 8]}},
        tags=("dynamic-programming", "interval-dp"),
    ),
    # 4. Backtracking (12)
    "n_queens": _spec(
        "N-Queens · backtracking",
        "O(n!)",
        "O(n!)",
        "O(n!)",
        "O(n)",
        "Places n non-attacking queens row by row while tracking occupied columns and both diagonals.",
        (
            "if row == n: solution complete",
            "for each column c in 0..n-1:",
            "    if c and diagonals safe: place queen",
            "    recurse to row + 1",
            "    if dead end: remove queen and backtrack",
            "report solved board or no solution",
        ),
        view="structure",
        defaults={"params": {"n": 4}},
        tags=("backtracking", "constraint-satisfaction"),
    ),
    "sudoku_solver": _spec(
        "Sudoku solver · backtracking",
        "O(9^k)",
        "O(9^k)",
        "O(9^k)",
        "O(k)",
        "Solves a 4x4 or 9x9 Sudoku using bitmask constraint tracking and Minimum Remaining Values (MRV) selection.",
        (
            "validate initial clues and build row/col/box bitmasks",
            "if no empty cells remain: return solved",
            "pick empty cell with fewest valid candidate digits (MRV)",
            "try each candidate digit and recurse",
            "undo placement and backtrack on conflict",
            "display solved board or unsolvable status",
        ),
        view="structure",
        defaults={
            "params": {
                "board": [
                    [5, 3, 0, 0, 7, 0, 0, 0, 0],
                    [6, 0, 0, 1, 9, 5, 0, 0, 0],
                    [0, 9, 8, 0, 0, 0, 0, 6, 0],
                    [8, 0, 0, 0, 6, 0, 0, 0, 3],
                    [4, 0, 0, 8, 0, 3, 0, 0, 1],
                    [7, 0, 0, 0, 2, 0, 0, 0, 6],
                    [0, 6, 0, 0, 0, 0, 2, 8, 0],
                    [0, 0, 0, 4, 1, 9, 0, 0, 5],
                    [0, 0, 0, 0, 8, 0, 0, 7, 9],
                ]
            }
        },
        tags=("backtracking", "puzzle"),
    ),
    "rat_in_maze": _spec(
        "Rat in a maze · backtracking",
        "O(rc)",
        "O(rc)",
        "O(rc)",
        "O(rc)",
        "Explores open maze cells from (0, 0) to bottom-right via DFS; dead-end cells remain marked visited so each cell is explored at most once.",
        (
            "check start and goal cells are open",
            "mark current cell visited and append to path",
            "if at goal: return path",
            "try D, R, U, L unvisited open neighbors recursively",
            "unmark path cell and retain dead-end marker on backtrack",
        ),
        view="structure",
        defaults={"params": {"maze": [[1, 0, 0, 0], [1, 1, 0, 1], [0, 1, 0, 0], [1, 1, 1, 1]]}},
        tags=("backtracking", "maze"),
    ),
    "subset_generation": _spec(
        "Subset generation · power set",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(n)",
        "Generates all 2^n subsets via binary include/exclude recursion.",
        (
            "at index == n: record copy of current subset",
            "record snapshot",
            "include nums[index] and recurse",
            "exclude nums[index] and recurse",
        ),
        view="structure",
        defaults={"params": {"nums": [1, 2, 3]}},
        tags=("backtracking", "combinatorics"),
    ),
    "permutation_generation": _spec(
        "Permutation generation · backtracking",
        "O(n·n!)",
        "O(n·n!)",
        "O(n·n!)",
        "O(n)",
        "Generates all n! orderings by swapping each remaining element into the current prefix.",
        (
            "if start == n: record current permutation",
            "emit snapshot",
            "for i from start to n - 1: swap(start, i), recurse, swap back",
        ),
        view="structure",
        defaults={"params": {"nums": [1, 2, 3]}},
        tags=("backtracking", "combinatorics"),
    ),
    "combination_sum": _spec(
        "Combination sum · backtracking",
        "O(n^(T/m))",
        "O(n^(T/m))",
        "O(n^(T/m))",
        "O(T/m)",
        "Finds all unique combinations of positive candidates (with reuse) summing to target.",
        (
            "sort unique positive candidates",
            "if remaining == 0: record combination",
            "for each candidate >= last chosen and <= remaining:",
            "    include candidate and recurse with rem - val",
            "pop candidate on backtrack",
        ),
        view="structure",
        defaults={"params": {"candidates": [2, 3, 6, 7], "target": 7}},
        tags=("backtracking", "combinatorics"),
    ),
    "word_search_grid": _spec(
        "Word search in grid · backtracking",
        "O(rc)",
        "O(rc·3^L)",
        "O(rc·3^L)",
        "O(L)",
        "Searches 4-adjacent grid cells for a target word without revisiting a cell in the same path.",
        (
            "handle empty word or empty board",
            "scan every cell matching word[0]",
            "if board[r][c] != word[idx]: return False",
            "mark cell used and match remaining characters in 4 directions",
            "if idx == len(word) - 1: return True",
            "restore cell on backtrack",
            "report search outcome",
        ),
        view="structure",
        defaults={"params": {"board": [["A", "B", "C", "E"], ["S", "F", "C", "S"], ["A", "D", "E", "E"]], "word": "ABCCED"}},
        tags=("backtracking", "strings"),
    ),
    "knights_tour": _spec(
        "Knight's tour · Warnsdorff backtracking",
        "O(n²)",
        "O(n²)",
        "O(8^(n²))",
        "O(n²)",
        "Finds a knight's tour on bounded boards (up to 6x6), ordering moves by Warnsdorff's fewest-onward-moves heuristic.",
        (
            "mark start square as step 0",
            "if step_idx == n*n: tour complete",
            "sort unvisited knight moves by onward degree ascending",
            "place knight at next square and recurse",
            "backtrack if all branches fail",
            "report complete tour or no tour",
        ),
        view="structure",
        defaults={"params": {"n": 5, "start": [0, 0]}},
        tags=("backtracking", "chess"),
    ),
    "tower_of_hanoi": _spec(
        "Tower of Hanoi",
        "O(2^n)",
        "O(2^n)",
        "O(2^n)",
        "O(n)",
        "Recursively transfers n discs from peg A to peg C via auxiliary peg B without placing a larger disc on a smaller one.",
        (
            "initialize n discs on Source peg A",
            "move top n - 1 discs from src to aux via dst",
            "move largest disc from src to dst",
            "move n - 1 discs from aux to dst via src",
        ),
        view="structure",
        defaults={"params": {"n": 3}},
        tags=("backtracking", "recursion"),
    ),
    "m_coloring": _spec(
        "Graph m-coloring · backtracking",
        "O(n)",
        "O(m^n)",
        "O(m^n)",
        "O(n)",
        "Assigns colors 1..m to graph vertices so no adjacent vertices share a color.",
        (
            "if all vertices colored: return True",
            "for each color c in 1..m:",
            "    if no neighbor uses c: assign c",
            "    recurse to next vertex",
            "    on failure: reset color to 0 and backtrack",
        ),
        view="structure",
        defaults={"params": {"adjacency": [[0, 1, 1, 1], [1, 0, 1, 0], [1, 1, 0, 1], [1, 0, 1, 0]], "m": 3}},
        tags=("backtracking", "graph-coloring"),
    ),
    "palindrome_partitioning": _spec(
        "Palindrome partitioning · backtracking",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(n·2^n)",
        "O(n)",
        "Enumerates all partitions of string s where every piece is a palindrome.",
        (
            "if start == len(s): record current partition",
            "emit partition snapshot",
            "for each palindrome prefix s[start:end]: append and recurse",
        ),
        view="structure",
        defaults={"params": {"s": "aab"}},
        tags=("backtracking", "strings"),
    ),
    "crossword_solver": _spec(
        "Crossword puzzle solver · backtracking",
        "O(W!)",
        "O(W!)",
        "O(W!)",
        "O(W)",
        "Extracts horizontal and vertical word slots and fills matching intersecting words via backtracking.",
        (
            "scan grid for horizontal and vertical slots",
            "if all slots filled: return solved board",
            "try each unused word of matching length and compatible intersections",
            "place word letters and recurse",
            "restore previous slot characters on backtrack",
        ),
        view="structure",
        defaults={
            "params": {
                "grid": [
                    ["+", "-", "+", "-", "+"],
                    ["+", "-", "+", "-", "+"],
                    ["+", "-", "-", "-", "+"],
                    ["+", "-", "+", "-", "+"],
                    ["+", "+", "+", "+", "+"],
                ],
                "words": ["TEA", "PLAN", "CATS"],
            }
        },
        tags=("backtracking", "puzzle"),
    ),
    # 5. Branch & Bound (3)
    "knapsack_branch_bound": _spec(
        "0/1 Knapsack · branch & bound",
        "O(n log n)",
        "O(2^n)",
        "O(2^n)",
        "O(2^n)",
        "Best-first Branch & Bound using fractional-knapsack LP upper bounds to prune suboptimal branches.",
        (
            "sort items by value/weight ratio descending",
            "compute fractional upper bound for root node",
            "pop node with highest upper bound",
            "prune if upper bound <= best integer profit",
            "branch on include (if feasible) and exclude children",
        ),
        defaults={"params": {"capacity": 10, "weights": [2, 3, 5, 7], "values": [10, 15, 25, 28]}},
        tags=("branch-and-bound", "knapsack"),
    ),
    "assignment_branch_bound": _spec(
        "Assignment problem · branch & bound",
        "O(n²)",
        "O(n!)",
        "O(n!)",
        "O(n!)",
        "Least-cost Branch & Bound minimizing total assignment cost using remaining row-minimum lower bounds.",
        (
            "compute initial lower bound as sum of row minimums",
            "pop node with smallest lower bound from min-heap",
            "branch across unassigned tasks for next worker",
            "prune subtrees whose lower bound >= best cost",
            "update best cost and assignment at leaf",
        ),
        defaults={"params": {"cost_matrix": [[9, 2, 7, 8], [6, 4, 3, 7], [5, 8, 1, 8], [7, 6, 9, 4]]}},
        tags=("branch-and-bound", "assignment"),
    ),
    "job_scheduling_bb": _spec(
        "Job scheduling · branch & bound",
        "O(n log n)",
        "O(2^n)",
        "O(2^n)",
        "O(2^n)",
        "Minimizes late-job penalties via Earliest-Due-Date ordering and Least-Cost Branch & Bound.",
        (
            "sort jobs by deadline (EDD feasibility order)",
            "compute lower bound from penalty + infeasible remaining jobs",
            "pop lowest-bound node from min-heap",
            "prune if lower bound >= best penalty",
            "update best schedule when reaching leaf level",
        ),
        defaults={
            "params": {
                "jobs": [
                    {"id": "J1", "deadline": 2, "penalty": 5, "duration": 1},
                    {"id": "J2", "deadline": 1, "penalty": 10, "duration": 1},
                    {"id": "J3", "deadline": 2, "penalty": 6, "duration": 2},
                    {"id": "J4", "deadline": 4, "penalty": 3, "duration": 1},
                ]
            }
        },
        tags=("branch-and-bound", "scheduling"),
    ),
    # 6. Randomized (7)
    "randomized_quicksort": _spec(
        "Randomized quicksort (3-way)",
        "O(n)",
        "O(n log n)",
        "O(n²)",
        "O(log n)",
        "Selects a seeded random pivot and applies 3-way partitioning so duplicates and adversarial orderings stay fast.",
        (
            "if low >= high: return",
            "pick random pivot index in [low, high] and move to front",
            "partition into < pivot, == pivot, > pivot",
            "swap smaller keys left",
            "swap larger keys right",
            "recurse on smaller side and iterate on larger side",
        ),
        view="array",
        input_mode="array",
        defaults={"values": [9, 3, 7, 1, 8, 2, 6, 4]},
        tags=("randomized", "sorting"),
    ),
    "randomized_quickselect": _spec(
        "Randomized quickselect",
        "O(n)",
        "O(n)",
        "O(n²)",
        "O(1)",
        "Finds the k-th smallest element (1-based) in expected linear time using seeded random 3-way pivots.",
        (
            "return None if empty or k outside [1, n]",
            "pick random pivot in [low, high]",
            "3-way partition into [low..lt-1], [lt..gt], [gt+1..high]",
            "compare elements against pivot",
            "if target index in [lt, gt]: return pivot",
            "narrow search to left or right partition",
        ),
        view="array",
        input_mode="array",
        parameter="k (1-based)",
        parameter_default=3,
        defaults={"values": [9, 3, 7, 1, 8, 2, 6, 4]},
        tags=("randomized", "selection"),
    ),
    "miller_rabin": _spec(
        "Miller–Rabin primality test",
        "O(k log³ n)",
        "O(k log³ n)",
        "O(k log³ n)",
        "O(1)",
        "Seeded probabilistic primality test checking modular exponentiation witnesses for n - 1 = d * 2^s.",
        (
            "handle n < 2, n in {2, 3}, and even n",
            "factor n - 1 = d * 2^s",
            "for each round up to k:",
            "    choose random base a in [2, n - 2]; compute a^d mod n",
            "    square up to s - 1 times looking for n - 1",
            "    if never -1 mod n: return composite witness",
        ),
        defaults={"params": {"n": 561, "rounds": 5, "seed": 42}},
        tags=("randomized", "number-theory"),
    ),
    "monte_carlo_pi": _spec(
        "Monte Carlo π estimation",
        "O(N)",
        "O(N)",
        "O(N)",
        "O(1)",
        "Samples seeded random points in [0, 1]^2 and estimates π = 4 * inside_quarter_circle / samples.",
        (
            "initialize inside count = 0",
            "for i from 1 to samples:",
            "    sample seeded (x, y) in [0, 1]^2",
            "    if x² + y² <= 1: increment inside; update 4 * inside / i",
        ),
        view="structure",
        defaults={"params": {"samples": 80, "seed": 42}},
        tags=("randomized", "monte-carlo"),
    ),
    "las_vegas_nqueens": _spec(
        "Las Vegas N-Queens",
        "O(n²)",
        "O(n²)*",
        "O(restarts·n²)",
        "O(n)",
        "Places queens row by row by sampling uniformly from safe columns and restarting on dead ends.",
        (
            "detect trivial impossible sizes n in {2, 3}",
            "for each restart attempt:",
            "    for row 0..n-1: find safe columns",
            "    if no safe column: restart from row 0",
            "    choose random safe column and place queen",
            "return valid board once all n rows succeed",
        ),
        view="structure",
        defaults={"params": {"n": 8, "seed": 42, "max_restarts": 200}},
        tags=("randomized", "las-vegas"),
    ),
    "karger_min_cut": _spec(
        "Karger's randomized min cut",
        "O(V²)",
        "O(T·V²)",
        "O(T·V²)",
        "O(V + E)",
        "Repeatedly contracts seeded random edges until two supernodes remain and retains the minimum cut across T trials.",
        (
            "handle <= 1 node or edgeless disconnected graphs",
            "for each randomized contraction trial:",
            "    pick a random edge proportional to weight and contract",
            "    remove self-loops until 2 supernodes remain",
            "retain minimum cut and highlight cut edges",
        ),
        view="graph",
        input_mode="graph",
        defaults=deepcopy(_DC_GRAPH_DEFAULTS),
        tags=("randomized", "graph-cut"),
    ),
    "reservoir_sampling": _spec(
        "Reservoir sampling · Algorithm R",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(k)",
        "Selects k items uniformly at random from a single pass over an unknown-length stream.",
        (
            "handle k <= 0 or empty stream",
            "copy first k items into reservoir",
            "for stream item at index i >= k:",
            "    draw random j in [0, i]; if j < k: reservoir[j] = item",
        ),
        defaults={"params": {"stream": [10, 20, 30, 40, 50, 60, 70, 80, 90, 100], "k": 3, "seed": 42}},
        tags=("randomized", "streaming"),
    ),
}


DESIGN_RUNNERS: dict[str, Callable] = {name: globals()[name] for name in DESIGN_CATALOG}
