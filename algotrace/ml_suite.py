"""Machine learning algorithms covering JNTUA R23 ML Lab & Section 4 syllabus.

Pure Python standard library only (math, random.Random, collections) with strict
numerical stability guards (no NaN/Inf, zero-variance & collinearity safety) and
bounded deterministic Recorder traces for CLI and Pyodide compatibility.
"""

from __future__ import annotations

import contextlib
import math
import random
from collections import Counter, defaultdict, deque
from collections.abc import Callable

from .core import Algorithm, Recorder

EPS = 1e-12


# ---------------------------------------------------------------------------
# Shared Data Parsing & Numerical Stability Helpers (Pure Stdlib)
# ---------------------------------------------------------------------------


def _finite(val: float, fallback: float = 0.0) -> float:
    return val if math.isfinite(val) else fallback


def _round_num(val: float, digits: int = 6) -> float:
    val = _finite(float(val))
    r = round(val, digits)
    return 0.0 if r == 0.0 else r


def _sigmoid(z: float) -> float:
    z = max(-35.0, min(35.0, float(z)))
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _log_sum_exp(vals: list[float]) -> float:
    if not vals:
        return 0.0
    m = max(vals)
    if not math.isfinite(m):
        return m
    return m + math.log(sum(math.exp(v - m) for v in vals))


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _euclidean(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)))


def _manhattan(a: list[float], b: list[float]) -> float:
    return sum(abs(x - y) for x, y in zip(a, b, strict=True))


def _to_float(v) -> float:
    if v is None:
        raise ValueError("Dataset contains null/None values where finite numbers are required.")
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    out = float(v)
    if not math.isfinite(out):
        raise ValueError("Dataset contains non-finite values (NaN/Inf).")
    return out


def _extract_tabular(
    config: dict,
    *,
    supervised: bool = True,
    numeric_x: bool = True,
) -> tuple[list[list], list, list[str], str]:
    dataset = config.get("dataset") or config.get("params", {}).get("dataset") or []
    params = config.get("params", {})
    if not dataset and "X" in params:
        raw_x = params["X"]
        if not raw_x:
            return [], [], [], "y"
        raw_y = list(params.get("y", [0] * len(raw_x)))
        if supervised and len(raw_x) != len(raw_y):
            raise ValueError("X and y must have identical row counts.")
        x_rows = [[_to_float(v) if numeric_x else v for v in row] for row in raw_x]
        d = len(x_rows[0])
        if d == 0 or any(len(r) != d for r in x_rows):
            raise ValueError("All rows in X must be non-empty and have the same number of columns.")
        f_names = [f"x{i}" for i in range(d)]
        return x_rows, raw_y if supervised else [], f_names, "y"

    if not dataset:
        return [], [], [], "target"

    first = dataset[0]
    if isinstance(first, dict):
        if not all(isinstance(row, dict) for row in dataset):
            raise ValueError("All dataset records must consistently be JSON objects.")
        keys = list(first.keys())
        target_key = params.get("target_col")
        if "target_col" in params and target_key not in keys:
            raise ValueError(f"Unknown target_col {target_key!r}; expected one of {keys}.")
        if target_key not in keys:
            target_key = keys[-1]
        feat_keys = [k for k in keys if not supervised or k != target_key]
        if not feat_keys:
            raise ValueError("Dataset records require at least one feature column.")
        x_rows = [
            [_to_float(row.get(k, 0.0)) if numeric_x else row.get(k) for k in feat_keys]
            for row in dataset
        ]
        y_vals = [row.get(target_key) for row in dataset] if supervised else []
        return x_rows, y_vals, feat_keys, str(target_key)

    if isinstance(first, (list, tuple)):
        n_cols = len(first)
        if any(not isinstance(row, (list, tuple)) or len(row) != n_cols for row in dataset):
            raise ValueError("Dataset rows must all have matching column counts.")
        if n_cols == 0:
            raise ValueError("Dataset rows must contain at least one column.")
        if supervised:
            if n_cols < 2:
                raise ValueError("Supervised dataset rows require at least 2 columns (features + target).")
            x_rows = [
                [_to_float(v) if numeric_x else v for v in row[:-1]]
                for row in dataset
            ]
            y_vals = [row[-1] for row in dataset]
            f_names = [f"f{i}" for i in range(n_cols - 1)]
            return x_rows, y_vals, f_names, "target"
        x_rows = [[_to_float(v) if numeric_x else v for v in row] for row in dataset]
        f_names = [f"f{i}" for i in range(n_cols)]
        return x_rows, [], f_names, "target"

    if supervised:
        raise ValueError("Supervised dataset requires rows with features and a target value.")
    # 1D numeric list fallback
    x_rows = [[_to_float(v) if numeric_x else v] for v in dataset]
    return x_rows, [], ["x0"], "target"


def _standardize(X: list[list[float]]) -> tuple[list[list[float]], list[float], list[float]]:
    if not X:
        return [], [], []
    n = len(X)
    d = len(X[0])
    means = [sum(row[j] for row in X) / n for j in range(d)]
    scales = []
    for j in range(d):
        var = sum((row[j] - means[j]) ** 2 for row in X) / n
        sd = math.sqrt(var)
        scales.append(sd if sd > EPS else 1.0)
    z = [[(row[j] - means[j]) / scales[j] for j in range(d)] for row in X]
    return z, means, scales


def _gauss_solve(A: list[list[float]], b: list[float]) -> list[float] | None:
    n = len(b)
    if n == 0:
        return []
    M = [[*row, b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-11:
            return None
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
        diag = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= diag
        for r in range(n):
            if r != col and M[r][col] != 0.0:
                factor = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= factor * M[col][j]
    sol = [M[i][n] for i in range(n)]
    return sol if all(math.isfinite(v) for v in sol) else None


def _solve_linear_robust(A: list[list[float]], b: list[float], ridge: float = 0.0, skip_intercept: bool = False) -> list[float]:
    """Solve (A + ridge*I) x = b with automatic Tikhonov fallback on singular/collinear matrices."""
    n = len(b)
    if n == 0:
        return []
    tries = [ridge] if ridge > 0 else [0.0, 1e-8, 1e-5, 1e-2, 1.0]
    if ridge > 0:
        tries.extend([max(ridge * 100, 1e-5), 1e-2, 1.0])
    for reg in tries:
        mat = [row[:] for row in A]
        if reg > 0:
            for i in range(n):
                if not (skip_intercept and i == 0):
                    mat[i][i] += reg
        sol = _gauss_solve(mat, b)
        if sol is not None:
            return sol
    return [0.0] * n


def _is_positive_label(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val > 0
    return str(val).strip().lower() in {"yes", "true", "1", "+", "positive", "y"}


def _empty_ml_result(rec: Recorder, view: str, reason: str = "empty_dataset") -> dict:
    if view == "table":
        rec.emit_table("empty", f"Cannot train on empty input ({reason}).", 1, ["Status"], [[reason]])
    elif view == "graph":
        rec.emit_graph("empty", f"Empty input ({reason}).", 1, [], [])
    else:
        rec.emit_structure("empty", f"Empty input ({reason}).", 1, "generic", [])
    return {"status": reason, "accuracy": 0.0, "predictions": []}


# ---------------------------------------------------------------------------
# Group 1: Concept Learning (2)
# ---------------------------------------------------------------------------

ENJOY_SPORT_DATASET = [
    ["Sunny", "Warm", "Normal", "Strong", "Warm", "Same", "Yes"],
    ["Sunny", "Warm", "High", "Strong", "Warm", "Same", "Yes"],
    ["Rainy", "Cold", "High", "Strong", "Warm", "Change", "No"],
    ["Sunny", "Warm", "High", "Strong", "Cool", "Change", "Yes"],
]


def find_s(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    n_attr = len(X[0])
    hyp = ["Ø"] * n_attr
    rows: list[list] = []

    for idx, (row, label) in enumerate(zip(X, y, strict=True), 1):
        rec.step()
        pos = _is_positive_label(label)
        if pos:
            for j in range(n_attr):
                val = str(row[j])
                if hyp[j] == "Ø":
                    hyp[j] = val
                elif hyp[j] != val:
                    hyp[j] = "?"
            action = "Generalize on +"
        else:
            action = "Ignore -"
        rows.append([idx, str(label), action, hyp.copy()])
        rec.emit_table(
            "step",
            f"Example {idx} ({label}): h = {hyp}.",
            4 if pos else 5,
            ["Ex", "Label", "Action", "Hypothesis"],
            rows,
            active_cells=[[len(rows) - 1, 3]],
            comparisons=n_attr if pos else 1,
        )

    return {"hypothesis": hyp, "attributes": f_names, "examples_processed": len(X)}


def candidate_elimination(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    n_attr = len(X[0])
    X_str = [[str(v) for v in row] for row in X]
    domains = [sorted({row[j] for row in X_str}) for j in range(n_attr)]

    def dedup(hyps: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
        return list(dict.fromkeys(hyps))

    def consistent(h: tuple[str, ...], x: list[str]) -> bool:
        return all(hv != "Ø" and (hv == "?" or hv == xv) for hv, xv in zip(h, x, strict=True))

    def more_general(h1: tuple[str, ...], h2: tuple[str, ...]) -> bool:
        for a, b in zip(h1, h2, strict=True):
            if a == "?" or b == "Ø":
                continue
            if a != b:
                return False
        return True

    def minimal_generalization(s: tuple[str, ...], x: list[str]) -> tuple[str, ...]:
        return tuple(xv if sv == "Ø" else (sv if sv == xv else "?") for sv, xv in zip(s, x, strict=True))

    S: list[tuple[str, ...]] = [("Ø",) * n_attr]
    G: list[tuple[str, ...]] = [("?",) * n_attr]
    rows: list[list] = []

    for idx, (x, label) in enumerate(zip(X_str, y, strict=True), 1):
        rec.step()
        prev_S, prev_G = S, G
        pos = _is_positive_label(label)
        if pos:
            G = [g for g in G if consistent(g, x)]
            next_S: list[tuple[str, ...]] = []
            for s in S:
                if consistent(s, x):
                    next_S.append(s)
                else:
                    gen = minimal_generalization(s, x)
                    if any(more_general(g, gen) for g in G):
                        next_S.append(gen)
            next_S = dedup(next_S)
            S = [s for s in next_S if not any(s != s2 and more_general(s, s2) for s2 in next_S)]
        else:
            S = [s for s in S if not consistent(s, x)]
            next_G: list[tuple[str, ...]] = []
            for g in G:
                if len(next_G) > 512:
                    break
                if not consistent(g, x):
                    next_G.append(g)
                else:
                    for j in range(n_attr):
                        if len(next_G) > 512:
                            break
                        if g[j] == "?":
                            for val in domains[j]:
                                if val != x[j]:
                                    spec = (*g[:j], val, *g[j + 1 :])
                                    if any(more_general(spec, s) for s in S):
                                        next_G.append(spec)
                                        if len(next_G) > 512:
                                            break
            next_G = dedup(next_G)
            G = [g for g in next_G if not any(g != g2 and more_general(g2, g) for g2 in next_G)]

        changed = (prev_S != S) or (prev_G != G)
        if changed or idx <= 8 or idx == len(X_str):
            rows.append([idx, str(label), [list(s) for s in S[:16]], [list(g) for g in G[:16]]])
            rec.emit_table(
                "version_space",
                f"Example {idx} ({label}): {'generalized S / pruned G' if pos else 'specialized G / pruned S'} -> |S|={len(S)}, |G|={len(G)}.",
                3 if pos else 5,
                ["Ex", "Label", "S (Specific)", "G (General)"],
                rows[-16:],
                active_cells=[[min(len(rows), 16) - 1, 2], [min(len(rows), 16) - 1, 3]],
                comparisons=len(S) + len(G),
            )

    return {"S": [list(s) for s in S], "G": [list(g) for g in G], "attributes": f_names, "version_space_nonempty": bool(S and G)}


# ---------------------------------------------------------------------------
# Group 2: Decision Trees (3)
# ---------------------------------------------------------------------------

PLAY_TENNIS_DATASET = [
    ["Sunny", "Hot", "High", "Weak", "No"],
    ["Sunny", "Hot", "High", "Strong", "No"],
    ["Overcast", "Hot", "High", "Weak", "Yes"],
    ["Rain", "Mild", "High", "Weak", "Yes"],
    ["Rain", "Cool", "Normal", "Weak", "Yes"],
    ["Rain", "Cool", "Normal", "Strong", "No"],
    ["Overcast", "Cool", "Normal", "Strong", "Yes"],
    ["Sunny", "Mild", "High", "Weak", "No"],
    ["Sunny", "Cool", "Normal", "Weak", "Yes"],
    ["Rain", "Mild", "Normal", "Weak", "Yes"],
    ["Sunny", "Mild", "Normal", "Strong", "Yes"],
    ["Overcast", "Mild", "High", "Strong", "Yes"],
    ["Overcast", "Hot", "Normal", "Weak", "Yes"],
    ["Rain", "Mild", "High", "Strong", "No"],
]


def _entropy(labels: list) -> float:
    n = len(labels)
    if n <= 1:
        return 0.0
    counts = Counter(labels)
    ent = 0.0
    for c in counts.values():
        p = c / n
        if p > 0:
            ent -= p * math.log2(p)
    return ent


def _gini(labels: list) -> float:
    n = len(labels)
    if n <= 1:
        return 0.0
    counts = Counter(labels)
    return 1.0 - sum((c / n) ** 2 for c in counts.values())


def _is_numeric_col(values: list) -> bool:
    return bool(values) and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)) for v in values)


def _predict_tree(tree: dict, row: list) -> object:
    if tree["leaf"]:
        return tree["prediction"]
    val = row[tree["col"]]
    if tree.get("kind") == "threshold":
        branch = tree["left"] if float(val) <= float(tree["threshold"]) else tree["right"]
        return _predict_tree(branch, row)
    if tree.get("kind") == "binary_cat":
        branch = tree["left"] if val == tree["value"] else tree["right"]
        return _predict_tree(branch, row)
    child = tree["children"].get(val)
    if child is not None:
        return _predict_tree(child, row)
    return tree["majority"]


def _build_id3_or_c45(
    rec: Recorder,
    X: list[list],
    y: list,
    f_names: list[str],
    *,
    use_gain_ratio: bool,
    max_depth: int,
) -> tuple[dict, str | None, list[list]]:
    rows_log: list[list] = []
    root_attr: str | None = None

    def majority_label(ys: list):
        return Counter(ys).most_common(1)[0][0]

    def build(indices: list[int], avail_cols: list[int], depth: int, node_tag: str) -> dict:
        nonlocal root_attr
        rec.step()
        ys = [y[i] for i in indices]
        maj = majority_label(ys)
        if len(set(ys)) == 1 or not avail_cols or depth >= max_depth:
            return {"leaf": True, "prediction": maj, "samples": len(indices)}

        base_ent = _entropy(ys)
        best_score = -1.0
        best_meta: dict | None = None
        n = len(indices)

        for col in avail_cols:
            col_vals = [X[i][col] for i in indices]
            if _is_numeric_col(col_vals):
                pairs = sorted((float(X[i][col]), i) for i in indices)
                uniq_vals = sorted({v for v, _ in pairs})
                if len(uniq_vals) <= 1:
                    continue
                for u_idx in range(len(uniq_vals) - 1):
                    thresh = 0.5 * (uniq_vals[u_idx] + uniq_vals[u_idx + 1])
                    left_idx = [i for i in indices if float(X[i][col]) <= thresh]
                    right_idx = [i for i in indices if float(X[i][col]) > thresh]
                    if not left_idx or not right_idx:
                        continue
                    w_ent = (len(left_idx) * _entropy([y[i] for i in left_idx]) + len(right_idx) * _entropy([y[i] for i in right_idx])) / n
                    gain = base_ent - w_ent
                    p_l, p_r = len(left_idx) / n, len(right_idx) / n
                    split_info = -(p_l * math.log2(p_l) + p_r * math.log2(p_r))
                    score = gain / split_info if (use_gain_ratio and split_info > EPS) else gain
                    if score > best_score:
                        best_score = score
                        best_meta = {"kind": "threshold", "col": col, "threshold": thresh, "left": left_idx, "right": right_idx, "gain": gain, "split_info": split_info}
            else:
                groups: dict[object, list[int]] = defaultdict(list)
                for i in indices:
                    groups[X[i][col]].append(i)
                w_ent = sum((len(g) / n) * _entropy([y[i] for i in g]) for g in groups.values())
                gain = base_ent - w_ent
                split_info = -sum((len(g) / n) * math.log2(len(g) / n) for g in groups.values() if g)
                score = gain / split_info if (use_gain_ratio and split_info > EPS) else gain
                if depth == 0:
                    rows_log.append([node_tag, f_names[col], round(base_ent, 4), round(gain, 4), round(split_info, 4), round(score, 4)])
                if score > best_score:
                    best_score = score
                    best_meta = {"kind": "categorical", "col": col, "groups": dict(groups), "gain": gain, "split_info": split_info}

        if best_meta is None or best_score <= EPS:
            return {"leaf": True, "prediction": maj, "samples": len(indices)}

        attr_name = f_names[best_meta["col"]]
        if depth == 0 and root_attr is None:
            root_attr = attr_name
            if not any(r[1] == attr_name for r in rows_log):
                rows_log.append([node_tag, attr_name, round(base_ent, 4), round(best_meta["gain"], 4), round(best_meta["split_info"], 4), round(best_score, 4)])
            rec.emit_table(
                "split_root",
                f"Selected root attribute '{attr_name}' (score={best_score:.4f}).",
                4,
                ["Node", "Attribute", "Entropy", "InfoGain", "SplitInfo", "Score"],
                rows_log,
                active_cells=[[len(rows_log) - 1, 1], [len(rows_log) - 1, 5]],
                comparisons=len(avail_cols),
            )

        if best_meta["kind"] == "threshold":
            return {
                "leaf": False,
                "kind": "threshold",
                "col": best_meta["col"],
                "attr": attr_name,
                "threshold": float(best_meta["threshold"]),
                "majority": maj,
                "left": build(best_meta["left"], avail_cols, depth + 1, f"{attr_name}<={best_meta['threshold']:.2f}"),
                "right": build(best_meta["right"], avail_cols, depth + 1, f"{attr_name}>{best_meta['threshold']:.2f}"),
            }

        rem_cols = [c for c in avail_cols if c != best_meta["col"]]
        children = {
            val: build(sub_idx, rem_cols, depth + 1, f"{attr_name}={val}")
            for val, sub_idx in best_meta["groups"].items()
        }
        return {
            "leaf": False,
            "kind": "categorical",
            "col": best_meta["col"],
            "attr": attr_name,
            "majority": maj,
            "children": children,
        }

    tree = build(list(range(len(X))), list(range(len(f_names))), 0, "Root")
    if not rows_log:
        rec.emit_table("leaf", "Dataset already pure; created single leaf.", 2, ["Node", "Attribute", "Score"], [["Root", "Leaf", 0.0]])
    return tree, root_attr, rows_log


def id3_decision_tree(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    max_depth = max(1, int(config["params"].get("max_depth", 8)))
    tree, root_attr, _ = _build_id3_or_c45(rec, X, y, f_names, use_gain_ratio=False, max_depth=max_depth)
    preds = [_predict_tree(tree, row) for row in X]
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / len(y)
    return {"root_attribute": root_attr, "accuracy": _round_num(acc), "predictions": preds, "tree": tree}


def c45_decision_tree(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    max_depth = max(1, int(config["params"].get("max_depth", 8)))
    tree, root_attr, _ = _build_id3_or_c45(rec, X, y, f_names, use_gain_ratio=True, max_depth=max_depth)
    preds = [_predict_tree(tree, row) for row in X]
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / len(y)
    return {"root_attribute": root_attr, "accuracy": _round_num(acc), "predictions": preds, "tree": tree}


def _build_cart_tree(
    X: list[list],
    y: list,
    f_names: list[str],
    *,
    max_depth: int = 5,
    min_samples_split: int = 2,
    feature_indices: list[int] | None = None,
    rng: random.Random | None = None,
    mtry: int | None = None,
    rec: Recorder | None = None,
    rows_log: list[list] | None = None,
) -> dict:
    all_cols = feature_indices if feature_indices is not None else list(range(len(f_names)))

    def build(indices: list[int], depth: int) -> dict:
        if rec is not None:
            rec.step()
        ys = [y[i] for i in indices]
        maj = Counter(ys).most_common(1)[0][0]
        if len(set(ys)) == 1 or len(indices) < min_samples_split or depth >= max_depth:
            return {"leaf": True, "prediction": maj, "samples": len(indices)}

        cols = (
            rng.sample(all_cols, k=min(mtry, len(all_cols)))
            if (rng is not None and mtry is not None and mtry < len(all_cols))
            else all_cols
        )
        parent_gini = _gini(ys)
        best_gain = 0.0
        best_split: dict | None = None
        n = len(indices)

        for col in cols:
            vals = [X[i][col] for i in indices]
            if _is_numeric_col(vals):
                uniq = sorted({float(v) for v in vals})
                for k in range(len(uniq) - 1):
                    thresh = 0.5 * (uniq[k] + uniq[k + 1])
                    left_i = [i for i in indices if float(X[i][col]) <= thresh]
                    right_i = [i for i in indices if float(X[i][col]) > thresh]
                    if not left_i or not right_i:
                        continue
                    w_gini = (len(left_i) * _gini([y[i] for i in left_i]) + len(right_i) * _gini([y[i] for i in right_i])) / n
                    gain = parent_gini - w_gini
                    if gain > best_gain:
                        best_gain = gain
                        best_split = {"kind": "threshold", "col": col, "threshold": thresh, "left": left_i, "right": right_i, "gini": w_gini}
            else:
                for cat in sorted(set(vals), key=str):
                    left_i = [i for i in indices if X[i][col] == cat]
                    right_i = [i for i in indices if X[i][col] != cat]
                    if not left_i or not right_i:
                        continue
                    w_gini = (len(left_i) * _gini([y[i] for i in left_i]) + len(right_i) * _gini([y[i] for i in right_i])) / n
                    gain = parent_gini - w_gini
                    if gain > best_gain:
                        best_gain = gain
                        best_split = {"kind": "binary_cat", "col": col, "value": cat, "left": left_i, "right": right_i, "gini": w_gini}

        if best_split is None or best_gain <= EPS:
            return {"leaf": True, "prediction": maj, "samples": len(indices)}

        if rows_log is not None and rec is not None:
            desc = (
                f"{f_names[best_split['col']]} <= {best_split['threshold']:.3f}"
                if best_split["kind"] == "threshold"
                else f"{f_names[best_split['col']]} == {best_split['value']}"
            )
            rows_log.append([depth, desc, round(best_split["gini"], 4), round(best_gain, 4), len(indices)])
            rec.emit_table(
                "gini_split",
                f"Depth {depth}: split {desc} (Gini gain={best_gain:.4f}).",
                4,
                ["Depth", "SplitRule", "WeightedGini", "GiniGain", "Samples"],
                rows_log[-20:],
                active_cells=[[min(len(rows_log), 20) - 1, 1]],
                comparisons=len(cols),
            )

        node = {
            "leaf": False,
            "kind": best_split["kind"],
            "col": best_split["col"],
            "majority": maj,
            "left": build(best_split["left"], depth + 1),
            "right": build(best_split["right"], depth + 1),
        }
        if best_split["kind"] == "threshold":
            node["threshold"] = float(best_split["threshold"])
        else:
            node["value"] = best_split["value"]
        return node

    return build(list(range(len(X))), 0)


def cart_tree(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    max_depth = max(1, int(config["params"].get("max_depth", 5)))
    min_split = max(2, int(config["params"].get("min_samples_split", 2)))
    rows_log: list[list] = []
    tree = _build_cart_tree(X, y, f_names, max_depth=max_depth, min_samples_split=min_split, rec=rec, rows_log=rows_log)
    if not rows_log:
        rec.emit_table("leaf", "Pure node; no splits required.", 2, ["Depth", "Prediction"], [[0, tree["prediction"]]])
    preds = [_predict_tree(tree, row) for row in X]
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / len(y)
    return {"accuracy": _round_num(acc), "predictions": preds, "tree": tree}


# ---------------------------------------------------------------------------
# Group 3: Neural Networks & Optimizers (6)
# ---------------------------------------------------------------------------


def _binary_targets(y: list) -> tuple[list[int], list]:
    uniq = list(dict.fromkeys(y))
    if len(uniq) == 1:
        val = 1 if _is_positive_label(uniq[0]) else 0
        return [val] * len(y), [uniq[0], uniq[0]]
    if len(uniq) == 2:
        p0, p1 = _is_positive_label(uniq[0]), _is_positive_label(uniq[1])
        if p0 != p1:
            pos_class, neg_class = (uniq[0], uniq[1]) if p0 else (uniq[1], uniq[0])
            return [1 if v == pos_class else 0 for v in y], [neg_class, pos_class]
    # Map sorted classes to 0 and 1
    try:
        classes = sorted(uniq)
    except TypeError:
        classes = uniq
    pos_class = classes[-1]
    neg_class = classes[0]
    return [1 if v == pos_class else 0 for v in y], [neg_class, pos_class]


def perceptron_learning(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    lr = float(params.get("lr", 0.2))
    if not math.isfinite(lr) or lr <= 0 or lr > 5.0:
        raise ValueError("Learning rate lr must be a finite number in (0, 5].")
    epochs = max(1, min(200, int(params.get("epochs", 40))))
    y_bin, class_pair = _binary_targets(y_raw)
    X_std, means, scales = _standardize(X)
    d = len(X[0])
    w = [0.0] * d
    b = 0.0
    rows: list[list] = []

    for ep in range(1, epochs + 1):
        rec.step()
        mistakes = 0
        for xi, yi in zip(X_std, y_bin, strict=True):
            pred = 1 if (_dot(w, xi) + b) >= 0.0 else 0
            err = yi - pred
            if err != 0:
                mistakes += 1
                for j in range(d):
                    w[j] += lr * err * xi[j]
                b += lr * err
        acc = 1.0 - mistakes / len(X_std)
        rows.append([ep, mistakes, round(acc, 4), [_round_num(v, 4) for v in w], _round_num(b, 4)])
        if ep <= 15 or mistakes == 0 or ep == epochs:
            rec.emit_table(
                "epoch",
                f"Epoch {ep}: mistakes={mistakes}, acc={acc:.3f}.",
                4,
                ["Epoch", "Mistakes", "Accuracy", "Weights", "Bias"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 2]],
                comparisons=len(X_std),
            )
        if mistakes == 0:
            break

    preds_bin = [1 if (_dot(w, xi) + b) >= 0.0 else 0 for xi in X_std]
    preds = [class_pair[p] for p in preds_bin]
    acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / len(y_raw)
    raw_w = [w[j] / scales[j] for j in range(d)]
    b_orig = _round_num(b - sum(raw_w[j] * means[j] for j in range(d)))
    w_orig = [_round_num(v) for v in raw_w]
    return {
        "weights": w_orig,
        "bias": b_orig,
        "accuracy": _round_num(acc),
        "predictions": preds,
        "epochs_run": len(rows),
    }


def ann_backpropagation(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    if config.get("dataset"):
        X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
        y_bin, _ = _binary_targets(y_raw)
        X_in, _, _ = _standardize(X)
    else:
        raw_x = params.get("X", [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
        raw_y = params.get("y", [0, 1, 1, 0])
        X_in = [[float(v) for v in row] for row in raw_x]
        y_bin = [1 if _is_positive_label(v) else 0 for v in raw_y]

    if not X_in:
        return _empty_ml_result(rec, "table")

    n_in = len(X_in[0])
    n_hid = max(2, min(16, int(params.get("hidden_units", 4))))
    lr = float(params.get("lr", 1.5))
    if not math.isfinite(lr) or lr <= 0 or lr > 10.0:
        raise ValueError("Learning rate lr must be a finite number in (0, 10].")
    momentum = min(0.95, max(0.0, float(params.get("momentum", 0.85))))
    epochs = max(10, min(1200, int(params.get("epochs", 500))))

    w1 = [[rng.uniform(-1.2, 1.2) for _ in range(n_in)] for _ in range(n_hid)]
    b1 = [rng.uniform(-0.5, 0.5) for _ in range(n_hid)]
    w2 = [rng.uniform(-1.2, 1.2) for _ in range(n_hid)]
    b2 = rng.uniform(-0.5, 0.5)

    vw1 = [[0.0] * n_in for _ in range(n_hid)]
    vb1 = [0.0] * n_hid
    vw2 = [0.0] * n_hid
    vb2 = 0.0

    loss_history: list[float] = []
    rows: list[list] = []

    for ep in range(1, epochs + 1):
        rec.step()
        total_loss = 0.0
        correct = 0
        gw1 = [[0.0] * n_in for _ in range(n_hid)]
        gb1 = [0.0] * n_hid
        gw2 = [0.0] * n_hid
        gb2 = 0.0

        for xi, yi in zip(X_in, y_bin, strict=True):
            hid = [_sigmoid(_dot(w1[h], xi) + b1[h]) for h in range(n_hid)]
            out = _sigmoid(_dot(w2, hid) + b2)
            err = out - yi
            total_loss += 0.5 * err * err
            if (1 if out >= 0.5 else 0) == yi:
                correct += 1
            delta2 = err * out * (1.0 - out)
            for h in range(n_hid):
                gw2[h] += delta2 * hid[h]
                delta1 = delta2 * w2[h] * hid[h] * (1.0 - hid[h])
                gb1[h] += delta1
                for j in range(n_in):
                    gw1[h][j] += delta1 * xi[j]
            gb2 += delta2

        n = len(X_in)
        mse = total_loss / n
        loss_history.append(_round_num(mse))
        acc = correct / n

        for h in range(n_hid):
            vw2[h] = momentum * vw2[h] - lr * (gw2[h] / n)
            w2[h] += vw2[h]
            vb1[h] = momentum * vb1[h] - lr * (gb1[h] / n)
            b1[h] += vb1[h]
            for j in range(n_in):
                vw1[h][j] = momentum * vw1[h][j] - lr * (gw1[h][j] / n)
                w1[h][j] += vw1[h][j]
        vb2 = momentum * vb2 - lr * (gb2 / n)
        b2 += vb2

        if ep in (1, 10, 50, 100, 200, 300, 400, epochs) or ep % 50 == 0:
            rows.append([ep, round(mse, 6), round(acc, 4)])
            rec.emit_table(
                "backprop",
                f"Epoch {ep}: MSE={mse:.5f}, acc={acc:.3f}.",
                4,
                ["Epoch", "MSELoss", "Accuracy"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 1]],
                writes=n_hid * (n_in + 1),
            )
        if mse < 0.005 and acc == 1.0:
            break

    probs = [_round_num(_sigmoid(_dot(w2, [_sigmoid(_dot(w1[h], xi) + b1[h]) for h in range(n_hid)]) + b2)) for xi in X_in]
    preds = [1 if p >= 0.5 else 0 for p in probs]
    final_acc = sum(1 for p, t in zip(preds, y_bin, strict=True) if p == t) / len(y_bin)
    return {
        "loss_history": loss_history,
        "initial_loss": loss_history[0],
        "final_loss": loss_history[-1],
        "accuracy": _round_num(final_acc),
        "predictions": preds,
        "probabilities": probs,
        "epochs_run": len(loss_history),
    }


def _gd_core(rec: Recorder, config: dict, *, batch_mode: str) -> dict:
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    if config.get("dataset"):
        X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
        y = [_to_float(v) for v in y_raw]
    else:
        raw_x = params.get("X", [[1.0], [2.0], [3.0], [4.0], [5.0], [6.0], [7.0], [8.0]])
        raw_y = params.get("y", [3.0, 5.0, 7.0, 9.0, 11.0, 13.0, 15.0, 17.0])
        if not isinstance(raw_x, list) or not isinstance(raw_y, list) or len(raw_x) != len(raw_y):
            raise ValueError("X and y must be equal-length lists.")
        X = [[_to_float(v) for v in row] for row in raw_x]
        y = [_to_float(v) for v in raw_y]
        if X and (not X[0] or any(len(row) != len(X[0]) for row in X)):
            raise ValueError("All rows in X must be non-empty and have matching column counts.")
    if not X:
        return _empty_ml_result(rec, "table")

    n = len(X)
    d = len(X[0])
    X_std, means, scales = _standardize(X)
    default_lr = 0.2 / max(1, d) if batch_mode == "batch" else 0.08 / max(1, d)
    lr = min(0.5 / max(1, d), max(1e-4, float(params.get("lr", default_lr))))
    epochs = max(5, min(300, int(params.get("epochs", 80))))
    batch_size = max(1, min(n, int(params.get("batch_size", 4)))) if batch_mode == "mini_batch" else (1 if batch_mode == "sgd" else n)

    w = [0.0] * d
    b = 0.0
    loss_history: list[float] = []
    rows: list[list] = []

    def mse_now() -> float:
        return sum(((_dot(w, xi) + b) - yi) ** 2 for xi, yi in zip(X_std, y, strict=True)) / n

    loss_history.append(_round_num(mse_now()))

    for ep in range(1, epochs + 1):
        rec.step()
        order = list(range(n))
        if batch_mode != "batch":
            rng.shuffle(order)
        for start in range(0, n, batch_size):
            batch_idx = order[start : start + batch_size]
            m = len(batch_idx)
            gw = [0.0] * d
            gb = 0.0
            for idx in batch_idx:
                err = (_dot(w, X_std[idx]) + b) - y[idx]
                gb += (2.0 / m) * err
                for j in range(d):
                    gw[j] += (2.0 / m) * err * X_std[idx][j]
            for j in range(d):
                w[j] -= lr * gw[j]
            b -= lr * gb

        cur_loss = mse_now()
        loss_history.append(_round_num(cur_loss))
        if ep <= 10 or ep % 10 == 0 or ep == epochs:
            rows.append([ep, round(cur_loss, 6), [_round_num(v, 4) for v in w], _round_num(b, 4)])
            rec.emit_table(
                "gd_step",
                f"Epoch {ep} ({batch_mode}): MSE={cur_loss:.6f}.",
                3,
                ["Epoch", "MSE", "StdWeights", "Bias"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 1]],
                writes=d + 1,
            )

    raw_w = [w[j] / scales[j] for j in range(d)]
    b_orig = _round_num(b - sum(raw_w[j] * means[j] for j in range(d)))
    w_orig = [_round_num(v) for v in raw_w]
    preds = [_round_num(_dot(w, xi) + b) for xi in X_std]
    return {
        "weights": w_orig,
        "bias": b_orig,
        "loss_history": loss_history,
        "initial_loss": loss_history[0],
        "final_loss": loss_history[-1],
        "predictions": preds,
    }


def gradient_descent(rec: Recorder, config: dict) -> dict:
    return _gd_core(rec, config, batch_mode="batch")


def sgd_optimizer(rec: Recorder, config: dict) -> dict:
    return _gd_core(rec, config, batch_mode="sgd")


def mini_batch_gd(rec: Recorder, config: dict) -> dict:
    return _gd_core(rec, config, batch_mode="mini_batch")


def mlp_classifier(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    classes = list(dict.fromkeys(y_raw))
    with contextlib.suppress(TypeError):
        classes = sorted(classes)
    c_to_idx = {c: i for i, c in enumerate(classes)}
    y_idx = [c_to_idx[v] for v in y_raw]
    n_classes = len(classes)
    if n_classes == 1:
        rec.emit_table("single_class", "Single class present in dataset.", 1, ["Class", "Count"], [[classes[0], len(y_raw)]])
        return {"classes": classes, "accuracy": 1.0, "predictions": list(y_raw), "loss_history": [0.0]}

    X_std, _, _ = _standardize(X)
    n, d = len(X_std), len(X_std[0])
    n_hid = max(4, min(16, int(params.get("hidden_units", 6))))
    lr = float(params.get("lr", 0.25))
    if not math.isfinite(lr) or lr <= 0 or lr > 10.0:
        raise ValueError("Learning rate lr must be a finite number in (0, 10].")
    epochs = max(10, min(600, int(params.get("epochs", 250))))

    w1 = [[rng.uniform(-0.8, 0.8) for _ in range(d)] for _ in range(n_hid)]
    b1 = [0.0] * n_hid
    w2 = [[rng.uniform(-0.8, 0.8) for _ in range(n_hid)] for _ in range(n_classes)]
    b2 = [0.0] * n_classes

    loss_history: list[float] = []
    rows: list[list] = []

    tanh = math.tanh
    log = math.log
    exp = math.exp
    lr_n = lr / n

    for ep in range(1, epochs + 1):
        rec.step()
        gw1 = [[0.0] * d for _ in range(n_hid)]
        gb1 = [0.0] * n_hid
        gw2 = [[0.0] * n_hid for _ in range(n_classes)]
        gb2 = [0.0] * n_classes
        ce_loss = 0.0
        correct = 0

        for idx_s in range(n):
            xi = X_std[idx_s]
            yi = y_idx[idx_s]
            hid = [0.0] * n_hid
            for h in range(n_hid):
                w1_h = w1[h]
                s_h = b1[h]
                for j in range(d):
                    s_h += w1_h[j] * xi[j]
                hid[h] = tanh(s_h)

            logits = [0.0] * n_classes
            m_logit = -1e18
            for c in range(n_classes):
                w2_c = w2[c]
                s_c = b2[c]
                for h in range(n_hid):
                    s_c += w2_c[h] * hid[h]
                logits[c] = s_c
                if s_c > m_logit:
                    m_logit = s_c

            exps = [0.0] * n_classes
            s_exp = 0.0
            best_c = 0
            best_logit = logits[0]
            for c in range(n_classes):
                v = logits[c] - m_logit
                if logits[c] > best_logit:
                    best_logit = logits[c]
                    best_c = c
                ev = exp(max(v, -40.0))
                exps[c] = ev
                s_exp += ev
            inv_s = 1.0 / (s_exp or 1.0)
            probs = [ev * inv_s for ev in exps]

            pyi = probs[yi]
            ce_loss -= log(max(pyi, 1e-12))
            if best_c == yi:
                correct += 1

            d_logits = [probs[c] - (1.0 if c == yi else 0.0) for c in range(n_classes)]
            for c in range(n_classes):
                dc = d_logits[c]
                gb2[c] += dc
                gw2_c = gw2[c]
                for h in range(n_hid):
                    gw2_c[h] += dc * hid[h]

            for h in range(n_hid):
                s_grad = 0.0
                for c in range(n_classes):
                    s_grad += d_logits[c] * w2[c][h]
                dh = s_grad * (1.0 - hid[h] * hid[h])
                gb1[h] += dh
                gw1_h = gw1[h]
                for j in range(d):
                    gw1_h[j] += dh * xi[j]

        avg_loss = ce_loss / n
        acc = correct / n
        loss_history.append(_round_num(avg_loss))

        for c in range(n_classes):
            b2[c] -= lr_n * gb2[c]
            w2_c = w2[c]
            gw2_c = gw2[c]
            for h in range(n_hid):
                w2_c[h] -= lr_n * gw2_c[h]
        for h in range(n_hid):
            b1[h] -= lr_n * gb1[h]
            w1_h = w1[h]
            gw1_h = gw1[h]
            for j in range(d):
                w1_h[j] -= lr_n * gw1_h[j]

        if ep in (1, 25, 50, 100, 150, 200, epochs):
            rows.append([ep, round(avg_loss, 5), round(acc, 4)])
            rec.emit_table(
                "mlp_epoch",
                f"Epoch {ep}: CrossEntropy={avg_loss:.4f}, acc={acc:.3f}.",
                4,
                ["Epoch", "CrossEntropy", "Accuracy"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 2]],
                writes=n_hid * d + n_classes * n_hid,
            )
        if avg_loss < 0.005 and acc == 1.0:
            break

    preds = []
    for xi in X_std:
        hid = [math.tanh(_dot(w1[h], xi) + b1[h]) for h in range(n_hid)]
        logits = [_dot(w2[c], hid) + b2[c] for c in range(n_classes)]
        preds.append(classes[max(range(n_classes), key=lambda c: logits[c])])
    final_acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n
    return {
        "classes": classes,
        "loss_history": loss_history,
        "final_loss": loss_history[-1],
        "accuracy": _round_num(final_acc),
        "predictions": preds,
    }


# ---------------------------------------------------------------------------
# Group 4: Bayesian Methods (5)
# ---------------------------------------------------------------------------


def naive_bayes(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    alpha = max(1e-6, float(config["params"].get("alpha", 1.0)))
    n = len(X)
    d = len(X[0])
    classes = list(dict.fromkeys(y))
    c_counts = Counter(y)
    vocab = [sorted({str(row[j]) for row in X}) for j in range(d)]

    log_prior = {c: math.log(c_counts[c] / n) for c in classes}
    cond_counts: dict[object, list[Counter]] = {c: [Counter() for _ in range(d)] for c in classes}
    for row, label in zip(X, y, strict=True):
        for j in range(d):
            cond_counts[label][j][str(row[j])] += 1

    def predict_one(row: list) -> tuple[object, dict]:
        log_posts = []
        for c in classes:
            lp = log_prior[c]
            for j in range(d):
                cnt = cond_counts[c][j][str(row[j])]
                v_size = max(1, len(vocab[j]))
                lp += math.log((cnt + alpha) / (c_counts[c] + alpha * v_size))
            log_posts.append(lp)
        lse = _log_sum_exp(log_posts)
        probs = {str(c): _round_num(math.exp(lp - lse), 4) for c, lp in zip(classes, log_posts, strict=True)}
        best_c = classes[max(range(len(classes)), key=lambda idx: log_posts[idx])]
        return best_c, probs

    preds = []
    table_rows = []
    for i, (row, true_y) in enumerate(zip(X, y, strict=True), 1):
        rec.step()
        pred, probs = predict_one(row)
        preds.append(pred)
        table_rows.append([i, str(row[0]), true_y, pred, probs])

    rec.emit_table(
        "classify",
        f"Categorical Naive Bayes (alpha={alpha}) evaluated {n} samples.",
        4,
        ["Row", f_names[0], "Actual", "Predicted", "Posteriors"],
        table_rows[:20],
        active_cells=[[0, 3]] if table_rows else [],
        comparisons=n * len(classes),
    )
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n
    return {"classes": classes, "accuracy": _round_num(acc), "predictions": preds, "alpha": alpha}


def gaussian_naive_bayes(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    n, d = len(X), len(X[0])
    var_smooth = float(config["params"].get("var_smoothing", 1e-9))
    global_vars = []
    for j in range(d):
        m = sum(row[j] for row in X) / n
        global_vars.append(sum((row[j] - m) ** 2 for row in X) / n)
    eps = max(1e-9, var_smooth * (max(global_vars) if global_vars else 1.0))

    classes = list(dict.fromkeys(y))
    stats: dict[object, tuple[float, list[float], list[float]]] = {}
    for c in classes:
        rec.step()
        sub = [X[i] for i in range(n) if y[i] == c]
        m_c = len(sub)
        means = [sum(row[j] for row in sub) / m_c for j in range(d)]
        variances = [max(eps, sum((row[j] - means[j]) ** 2 for row in sub) / m_c + eps) for j in range(d)]
        stats[c] = (math.log(m_c / n), means, variances)

    preds = []
    rows = []
    for c in classes:
        lp, mu, var = stats[c]
        rows.append([str(c), round(math.exp(lp), 4), [_round_num(v, 4) for v in mu], [_round_num(v, 4) for v in var]])

    for row in X:
        rec.step()
        scores = []
        for c in classes:
            lp, mu, var = stats[c]
            ll = lp
            for j in range(d):
                diff = row[j] - mu[j]
                ll -= 0.5 * (math.log(2.0 * math.pi * var[j]) + (diff * diff) / var[j])
            scores.append(ll)
        preds.append(classes[max(range(len(classes)), key=lambda i: scores[i])])

    rec.emit_table(
        "fit_gnb",
        f"Fitted Gaussian Naive Bayes across {len(classes)} class(es), {len(f_names)} features.",
        4,
        ["Class", "Prior", "Means", "Variances"],
        rows,
        active_cells=[[0, 2]] if rows else [],
        comparisons=n * len(classes),
    )
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n
    return {"classes": classes, "accuracy": _round_num(acc), "predictions": preds}


def multinomial_naive_bayes(rec: Recorder, config: dict) -> dict:
    X, y, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    alpha = max(1e-6, float(config["params"].get("alpha", 1.0)))
    n, d = len(X), len(X[0])
    # Clamp negative counts cleanly to 0 for multinomial safety
    X_cnt = [[max(0.0, v) for v in row] for row in X]
    classes = list(dict.fromkeys(y))
    c_counts = Counter(y)

    log_probs: dict[object, tuple[float, list[float]]] = {}
    rows = []
    for c in classes:
        rec.step()
        sub = [X_cnt[i] for i in range(n) if y[i] == c]
        feat_totals = [sum(row[j] for row in sub) for j in range(d)]
        denom = sum(feat_totals) + alpha * max(1, d)
        lps = [math.log((ft + alpha) / denom) for ft in feat_totals]
        log_probs[c] = (math.log(c_counts[c] / n), lps)
        rows.append([str(c), c_counts[c], [_round_num(math.exp(v), 4) for v in lps]])

    preds = []
    for row in X_cnt:
        rec.step()
        scores = [log_probs[c][0] + _dot(row, log_probs[c][1]) for c in classes]
        preds.append(classes[max(range(len(classes)), key=lambda i: scores[i])])

    rec.emit_table(
        "fit_mnb",
        f"Multinomial NB (alpha={alpha}): fitted word/count likelihoods.",
        4,
        ["Class", "Samples", "FeatureProbs"],
        rows,
        active_cells=[[0, 2]] if rows else [],
        comparisons=n * len(classes),
    )
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n
    return {"classes": classes, "accuracy": _round_num(acc), "predictions": preds}


def bernoulli_naive_bayes(rec: Recorder, config: dict) -> dict:
    X, y, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    alpha = max(1e-6, float(params.get("alpha", 1.0)))
    thresh = float(params.get("binarize", 0.0))
    n, d = len(X), len(X[0])
    X_bin = [[1.0 if v > thresh else 0.0 for v in row] for row in X]
    classes = list(dict.fromkeys(y))
    c_counts = Counter(y)

    probs_by_c: dict[object, tuple[float, list[float]]] = {}
    rows = []
    for c in classes:
        rec.step()
        sub = [X_bin[i] for i in range(n) if y[i] == c]
        denom = c_counts[c] + 2.0 * alpha
        p_j = [min(1.0 - 1e-9, max(1e-9, (sum(row[j] for row in sub) + alpha) / denom)) for j in range(d)]
        probs_by_c[c] = (math.log(c_counts[c] / n), p_j)
        rows.append([str(c), c_counts[c], [_round_num(v, 4) for v in p_j]])

    preds = []
    for row in X_bin:
        rec.step()
        scores = []
        for c in classes:
            lp, p_j = probs_by_c[c]
            ll = lp + sum(math.log(p_j[j]) if row[j] > 0.5 else math.log(1.0 - p_j[j]) for j in range(d))
            scores.append(ll)
        preds.append(classes[max(range(len(classes)), key=lambda i: scores[i])])

    rec.emit_table(
        "fit_bnb",
        f"Bernoulli NB (alpha={alpha}, binarize={thresh}): modeled presence & absence.",
        4,
        ["Class", "Samples", "PresenceProbs"],
        rows,
        active_cells=[[0, 2]] if rows else [],
        comparisons=n * len(classes),
    )
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n
    return {"classes": classes, "accuracy": _round_num(acc), "predictions": preds}


def bayesian_network_inference(rec: Recorder, config: dict) -> dict:
    """Exact Inference by Enumeration on ALARM (Burglary) or Rain-Sprinkler Bayes Net."""
    params = config["params"]
    preset = str(params.get("preset", "alarm"))
    def parse_ev_bool(val) -> bool:
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return bool(val)
        s = str(val).strip().lower()
        if s in {"true", "t", "1", "yes", "y"}:
            return True
        if s in {"false", "f", "0", "no", "n", ""}:
            return False
        raise ValueError(f"Invalid boolean evidence value: {val!r}.")

    raw_params = config.get("raw_params", params)
    has_user_evidence = isinstance(raw_params, dict) and "evidence" in raw_params
    has_user_query = isinstance(raw_params, dict) and "query" in raw_params

    if "nodes" in params and "cpt" in params:
        raw_nodes = [str(v) for v in params["nodes"]]
        parents = {str(k): [str(p) for p in v] for k, v in params.get("parents", {}).items()}
        cpt = params["cpt"]
        node_set = set(raw_nodes)
        for nd in raw_nodes:
            for p_nd in parents.get(nd, []):
                if p_nd not in node_set:
                    raise ValueError(f"Unknown parent node {p_nd!r} referenced by {nd!r}.")
        indeg = {nd: len(parents.get(nd, [])) for nd in raw_nodes}
        children_bn: dict[str, list[str]] = {nd: [] for nd in raw_nodes}
        for nd in raw_nodes:
            for p_nd in parents.get(nd, []):
                children_bn[p_nd].append(nd)
        q_bn = deque([nd for nd in raw_nodes if indeg[nd] == 0])
        nodes_order = []
        while q_bn:
            u_nd = q_bn.popleft()
            nodes_order.append(u_nd)
            for ch in children_bn[u_nd]:
                indeg[ch] -= 1
                if indeg[ch] == 0:
                    q_bn.append(ch)
        if len(nodes_order) != len(raw_nodes):
            raise ValueError("Bayesian network graph must be acyclic.")
        query_var = str(params.get("query", nodes_order[0]))
        if query_var not in node_set:
            raise ValueError(f"Unknown query variable {query_var!r}.")
        raw_ev = params.get("evidence", {})
        if isinstance(raw_ev, dict):
            for k in raw_ev:
                if str(k) not in node_set:
                    raise ValueError(f"Unknown evidence variable {k!r}.")
            evidence = {str(k): parse_ev_bool(v) for k, v in raw_ev.items()}
        else:
            evidence = {}
    elif preset == "rain_sprinkler":
        nodes_order = ["Rain", "Sprinkler", "GrassWet"]
        parents = {"Rain": [], "Sprinkler": ["Rain"], "GrassWet": ["Sprinkler", "Rain"]}
        cpt = {
            "Rain": {"": 0.2},
            "Sprinkler": {"T": 0.01, "F": 0.4},
            "GrassWet": {"TT": 0.99, "TF": 0.9, "FT": 0.8, "FF": 0.0},
        }
        raw_q = str(params.get("query", "Rain")) if has_user_query else "Rain"
        if raw_q not in nodes_order:
            raise ValueError(f"Unknown query variable {raw_q!r} for rain_sprinkler preset.")
        query_var = raw_q
        if has_user_evidence and isinstance(params.get("evidence"), dict):
            for k in params["evidence"]:
                if str(k) not in nodes_order:
                    raise ValueError(f"Unknown evidence variable {k!r} for rain_sprinkler preset.")
            evidence = {str(k): parse_ev_bool(v) for k, v in params["evidence"].items()}
        else:
            raw_ev = params.get("evidence", {})
            filtered_ev = {str(k): parse_ev_bool(v) for k, v in raw_ev.items() if str(k) in nodes_order} if isinstance(raw_ev, dict) else {}
            evidence = filtered_ev or {"GrassWet": True}
    else:
        nodes_order = ["Burglary", "Earthquake", "Alarm", "JohnCalls", "MaryCalls"]
        parents = {
            "Burglary": [],
            "Earthquake": [],
            "Alarm": ["Burglary", "Earthquake"],
            "JohnCalls": ["Alarm"],
            "MaryCalls": ["Alarm"],
        }
        cpt = {
            "Burglary": {"": 0.001},
            "Earthquake": {"": 0.002},
            "Alarm": {"TT": 0.95, "TF": 0.94, "FT": 0.29, "FF": 0.001},
            "JohnCalls": {"T": 0.90, "F": 0.05},
            "MaryCalls": {"T": 0.70, "F": 0.01},
        }
        raw_q = str(params.get("query", "Burglary")) if has_user_query else "Burglary"
        if raw_q not in nodes_order:
            raise ValueError(f"Unknown query variable {raw_q!r} for alarm preset.")
        query_var = raw_q
        if has_user_evidence and isinstance(params.get("evidence"), dict):
            for k in params["evidence"]:
                if str(k) not in nodes_order:
                    raise ValueError(f"Unknown evidence variable {k!r} for alarm preset.")
            evidence = {str(k): parse_ev_bool(v) for k, v in params["evidence"].items()}
        else:
            raw_ev = params.get("evidence", {})
            filtered_ev = {str(k): parse_ev_bool(v) for k, v in raw_ev.items() if str(k) in nodes_order} if isinstance(raw_ev, dict) else {}
            evidence = filtered_ev or {"JohnCalls": True, "MaryCalls": True}

    if len(nodes_order) > 10:
        raise ValueError("Exact Bayesian enumeration supports at most 10 network variables.")
    if query_var in evidence:
        raise ValueError(f"Query variable {query_var!r} cannot also be fixed in evidence.")

    edges = [{"u": p, "v": nd, "weight": 1} for nd in nodes_order for p in parents.get(nd, [])]
    colors = {nd: (1 if nd in evidence else (0 if nd == query_var else 4)) for nd in nodes_order}

    def p_node(var: str, val: bool, ev: dict[str, bool]) -> float:
        key = "".join("T" if ev[p] else "F" for p in parents.get(var, []))
        if var not in cpt or key not in cpt[var]:
            raise ValueError(f"Missing CPT entry for variable {var!r} with parent assignment {key!r}.")
        p_true = float(cpt[var][key])
        if not math.isfinite(p_true) or not 0.0 <= p_true <= 1.0:
            raise ValueError(f"CPT probability for {var!r}[{key!r}] must lie in [0, 1].")
        return p_true if val else (1.0 - p_true)

    def enumerate_all(vars_left: list[str], ev: dict[str, bool]) -> float:
        rec.step()
        if not vars_left:
            return 1.0
        y_var, rest = vars_left[0], vars_left[1:]
        if y_var in ev:
            return p_node(y_var, ev[y_var], ev) * enumerate_all(rest, ev)
        return (
            p_node(y_var, True, ev) * enumerate_all(rest, {**ev, y_var: True})
            + p_node(y_var, False, ev) * enumerate_all(rest, {**ev, y_var: False})
        )

    rec.emit_graph(
        "bayes_setup",
        f"Query P({query_var} | {evidence}) via enumeration.",
        2,
        nodes_order,
        edges,
        directed=True,
        weighted=False,
        active_nodes=[query_var],
        frontier_nodes=list(evidence.keys()),
        colors=colors,
    )
    raw_true = enumerate_all(nodes_order, {**evidence, query_var: True})
    raw_false = enumerate_all(nodes_order, {**evidence, query_var: False})
    total = raw_true + raw_false
    if total <= EPS:
        raise ValueError("Conditioning evidence has zero probability under network CPTs.")
    p_true = raw_true / total
    p_false = 1.0 - p_true

    rec.emit_graph(
        "bayes_posterior",
        f"Posterior P({query_var}=T) = {p_true:.6f}, P({query_var}=F) = {p_false:.6f}.",
        5,
        [{"id": nd, "label": f"{nd}:{p_true:.2f}" if nd == query_var else nd} for nd in nodes_order],
        edges,
        directed=True,
        weighted=False,
        active_nodes=[query_var],
        visited_nodes=nodes_order,
        colors=colors,
        work_steps=2 ** len(nodes_order),
    )
    return {
        "query": query_var,
        "evidence": evidence,
        "posterior": {"True": _round_num(p_true), "False": _round_num(p_false)},
    }


# ---------------------------------------------------------------------------
# Group 5: Clustering (7)
# ---------------------------------------------------------------------------

DEFAULT_CLUSTER_DATA = [
    [1.0, 1.2], [1.4, 0.9], [0.8, 1.5], [1.2, 1.1],
    [8.1, 8.3], [7.8, 7.9], [8.4, 8.0], [8.0, 8.5],
    [1.2, 8.1], [0.9, 7.8], [1.5, 8.4], [1.1, 8.0],
]


def kmeans_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    n, d = len(X), len(X[0])
    k = max(1, min(n, int(params.get("k", 3))))
    max_iters = max(1, min(100, int(params.get("max_iters", 30))))

    init_idx = rng.sample(range(n), k)
    centroids = [X[i][:] for i in init_idx]
    labels = [0] * n
    inertia_history: list[float] = []
    rows: list[list] = []

    for it in range(1, max_iters + 1):
        rec.step()
        new_labels = [
            min(range(k), key=lambda c: sum((X[i][j] - centroids[c][j]) ** 2 for j in range(d)))
            for i in range(n)
        ]
        sse = sum(sum((X[i][j] - centroids[new_labels[i]][j]) ** 2 for j in range(d)) for i in range(n))
        inertia_history.append(_round_num(sse))

        new_centroids = []
        used_reseed: set[int] = set()
        for c in range(k):
            members = [X[i] for i in range(n) if new_labels[i] == c]
            if members:
                new_centroids.append([sum(m[j] for m in members) / len(members) for j in range(d)])
            else:
                pool = [i for i in range(n) if i not in used_reseed] or list(range(n))
                farthest = max(pool, key=lambda idx: sum((X[idx][j] - centroids[new_labels[idx]][j]) ** 2 for j in range(d)))
                used_reseed.add(farthest)
                new_centroids.append(X[farthest][:])

        rows.append([it, round(sse, 5), new_labels[:]])
        rec.emit_table(
            "kmeans_iter",
            f"Iter {it}: inertia SSE={sse:.4f}.",
            4,
            ["Iter", "InertiaSSE", "Labels"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 1]],
            comparisons=n * k,
        )
        converged = (new_labels == labels) and it > 1
        labels = new_labels
        centroids = new_centroids
        if converged:
            break

    return {
        "k": k,
        "labels": labels,
        "centroids": [[_round_num(v, 4) for v in c] for c in centroids],
        "inertia_history": inertia_history,
        "final_inertia": inertia_history[-1],
    }


def kmedoids_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    n = len(X)
    k = max(1, min(n, int(params.get("k", 3))))
    medoids = sorted(rng.sample(range(n), k))
    d = len(X[0])
    man_mat = [[sum(abs(X[i][col] - X[j][col]) for col in range(d)) for j in range(n)] for i in range(n)]

    def assign_cost(med_idx: list[int]) -> tuple[list[int], float]:
        lbls = []
        tot = 0.0
        for i in range(n):
            row_i = man_mat[i]
            best_m = 0
            best_d = row_i[med_idx[0]]
            for m_pos in range(1, k):
                dv = row_i[med_idx[m_pos]]
                if dv < best_d:
                    best_d = dv
                    best_m = m_pos
            lbls.append(best_m)
            tot += best_d
        return lbls, tot

    def eval_cost_only(med_idx: list[int]) -> float:
        tot = 0.0
        for i in range(n):
            row_i = man_mat[i]
            best_d = row_i[med_idx[0]]
            for m_pos in range(1, k):
                dv = row_i[med_idx[m_pos]]
                if dv < best_d:
                    best_d = dv
            tot += best_d
        return tot

    labels, best_cost = assign_cost(medoids)
    rows = [[0, medoids[:], round(best_cost, 4)]]
    for it in range(1, 25):
        rec.step()
        improved = False
        best_cand = medoids
        best_cand_cost = best_cost
        med_set = set(medoids)
        for m_pos in range(k):
            for non_m in range(n):
                if non_m in med_set:
                    continue
                cand = medoids[:]
                cand[m_pos] = non_m
                cost = eval_cost_only(cand)
                if cost + 1e-9 < best_cand_cost:
                    best_cand_cost = cost
                    best_cand = cand
                    improved = True
        if not improved:
            break
        medoids = best_cand
        labels, best_cost = assign_cost(medoids)
        rows.append([it, medoids[:], round(best_cost, 4)])
        rec.emit_table(
            "pam_swap",
            f"Swap {it}: medoids={medoids}, total Manhattan cost={best_cost:.4f}.",
            4,
            ["Iter", "MedoidIndices", "TotalCost"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 2]],
            comparisons=k * n,
        )
    if len(rows) == 1:
        rec.emit_table("pam_init", f"Medoids {medoids} optimal (cost={best_cost:.4f}).", 2, ["Iter", "MedoidIndices", "TotalCost"], rows)
    return {"k": k, "medoids": medoids, "labels": labels, "total_cost": _round_num(best_cost)}


def agglomerative_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    n, d = len(X), len(X[0])
    k = max(1, min(n, int(params.get("k", 3))))
    linkage = str(params.get("linkage", "average"))
    if linkage not in ("single", "complete", "average"):
        raise ValueError(f"Unsupported agglomerative linkage: {linkage!r}.")

    dist_mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        xi = X[i]
        for j in range(i + 1, n):
            xj = X[j]
            dv = math.sqrt(sum((xi[col] - xj[col]) ** 2 for col in range(d)))
            dist_mat[i][j] = dist_mat[j][i] = dv

    clusters: list[list[int]] = [[i] for i in range(n)]
    rows: list[list] = []

    def cluster_dist(c1: list[int], c2: list[int]) -> float:
        if linkage == "single":
            best = math.inf
            for i in c1:
                row_i = dist_mat[i]
                for j in c2:
                    if row_i[j] < best:
                        best = row_i[j]
            return best
        if linkage == "complete":
            worst = 0.0
            for i in c1:
                row_i = dist_mat[i]
                for j in c2:
                    if row_i[j] > worst:
                        worst = row_i[j]
            return worst
        tot = 0.0
        for i in c1:
            row_i = dist_mat[i]
            for j in c2:
                tot += row_i[j]
        return tot / (len(c1) * len(c2))

    step_num = 0
    while len(clusters) > k:
        rec.step()
        step_num += 1
        best_pair = (0, 1)
        best_d = float("inf")
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                d_val = cluster_dist(clusters[i], clusters[j])
                if d_val < best_d:
                    best_d = d_val
                    best_pair = (i, j)
        a, b = best_pair
        merged = clusters[a] + clusters[b]
        c_b = clusters.pop(b)
        c_a = clusters.pop(a)
        clusters.append(merged)
        rows.append([step_num, c_a, c_b, round(best_d, 4), len(clusters)])
        rec.emit_table(
            "merge",
            f"Merge {c_a} + {c_b} (dist={best_d:.3f}) -> {len(clusters)} clusters.",
            4,
            ["Step", "ClusterA", "ClusterB", "Distance", "Remaining"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 3]],
            comparisons=len(clusters) ** 2,
        )

    if not rows:
        rec.emit_table("init", "Already at target cluster count.", 2, ["Clusters"], [[clusters]])
    labels = [0] * n
    for cid, members in enumerate(clusters):
        for idx in members:
            labels[idx] = cid
    return {"k": len(clusters), "linkage": linkage, "clusters": clusters, "labels": labels}


def divisive_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    n, d = len(X), len(X[0])
    k = max(1, min(n, int(config["params"].get("k", 3))))
    clusters: list[list[int]] = [list(range(n))]
    rows: list[list] = []

    def cluster_sse(members: list[int]) -> float:
        if len(members) <= 1:
            return 0.0
        mean = [sum(X[i][j] for i in members) / len(members) for j in range(d)]
        return sum(sum((X[i][j] - mean[j]) ** 2 for j in range(d)) for i in members)

    step_num = 0
    while len(clusters) < k:
        rec.step()
        splittable = [idx for idx, c in enumerate(clusters) if len(c) >= 2]
        if not splittable:
            break
        target_idx = max(splittable, key=lambda idx: cluster_sse(clusters[idx]))
        members = clusters.pop(target_idx)
        # Bisect along farthest pair in cluster
        p1, p2 = members[0], members[1]
        best_pair_d = -1.0
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                dv = _euclidean(X[members[i]], X[members[j]])
                if dv > best_pair_d:
                    best_pair_d = dv
                    p1, p2 = members[i], members[j]
        c1, c2 = X[p1][:], X[p2][:]
        left: list[int] = []
        right: list[int] = []
        for _ in range(5):
            left = [i for i in members if _euclidean(X[i], c1) <= _euclidean(X[i], c2)]
            right = [i for i in members if i not in left]
            if not left or not right:
                mid = len(members) // 2
                left, right = members[:mid], members[mid:]
                break
            c1 = [sum(X[i][j] for i in left) / len(left) for j in range(d)]
            c2 = [sum(X[i][j] for i in right) / len(right) for j in range(d)]
        clusters.extend([left, right])
        step_num += 1
        rows.append([step_num, members, left, right, len(clusters)])
        rec.emit_table(
            "split",
            f"Split cluster {members} -> {left} | {right}.",
            4,
            ["Step", "Parent", "Left", "Right", "TotalClusters"],
            rows,
            active_cells=[[len(rows) - 1, 2], [len(rows) - 1, 3]],
            comparisons=len(members),
        )

    if not rows:
        rec.emit_table("init", "Single cluster retained.", 2, ["Clusters"], [[clusters]])
    labels = [0] * n
    for cid, members in enumerate(clusters):
        for idx in members:
            labels[idx] = cid
    return {"k": len(clusters), "clusters": clusters, "labels": labels}


def em_gmm_clustering(rec: Recorder, config: dict) -> dict:
    """Expectation-Maximization for diagonal Gaussian Mixture Models (1D/ND)."""
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    n, d = len(X), len(X[0])
    k = max(1, min(n, int(params.get("k", 3))))
    max_iters = max(2, min(100, int(params.get("max_iters", 25))))
    reg_covar = max(1e-6, float(params.get("reg_covar", 1e-6)))

    # Initialize means by seeded furthest-point / sample without duplicates
    chosen = [rng.randrange(n)]
    while len(chosen) < k:
        nxt = max(range(n), key=lambda i: min(_euclidean(X[i], X[c]) for c in chosen))
        if nxt in chosen:
            rem = [i for i in range(n) if i not in chosen]
            nxt = rem[0] if rem else 0
        chosen.append(nxt)
    means = [X[i][:] for i in chosen]

    global_vars = [max(reg_covar, sum((X[i][j] - sum(r[j] for r in X) / n) ** 2 for i in range(n)) / n) for j in range(d)]
    variances = [global_vars[:] for _ in range(k)]
    weights = [1.0 / k] * k

    def e_step() -> tuple[list[list[float]], float]:
        resp: list[list[float]] = []
        total_ll = 0.0
        for i in range(n):
            log_joint = []
            for c in range(k):
                lp = math.log(max(1e-12, weights[c]))
                for j in range(d):
                    v = max(reg_covar, variances[c][j])
                    diff = X[i][j] - means[c][j]
                    lp -= 0.5 * (math.log(2.0 * math.pi * v) + (diff * diff) / v)
                log_joint.append(lp)
            lse = _log_sum_exp(log_joint)
            total_ll += lse
            resp.append([math.exp(lj - lse) for lj in log_joint])
        return resp, total_ll

    ll_history: list[float] = []
    rows: list[list] = []
    resp, ll = e_step()
    ll_history.append(_round_num(ll))

    for it in range(1, max_iters + 1):
        rec.step()
        # M-step
        for c in range(k):
            nk = sum(resp[i][c] for i in range(n))
            if nk <= 1e-8:
                weights[c] = 1e-6
                continue
            weights[c] = nk / n
            means[c] = [sum(resp[i][c] * X[i][j] for i in range(n)) / nk for j in range(d)]
            variances[c] = [
                max(reg_covar, sum(resp[i][c] * (X[i][j] - means[c][j]) ** 2 for i in range(n)) / nk)
                for j in range(d)
            ]
        w_sum = sum(weights) or 1.0
        weights = [w / w_sum for w in weights]

        # E-step
        resp, new_ll = e_step()
        ll_history.append(_round_num(new_ll))
        hard_labels = [max(range(k), key=lambda c: resp[i][c]) for i in range(n)]
        rows.append([it, round(new_ll, 5), [_round_num(w, 3) for w in weights], hard_labels])
        rec.emit_table(
            "em_iter",
            f"EM iter {it}: log-likelihood={new_ll:.4f}.",
            4,
            ["Iter", "LogLikelihood", "Weights", "HardLabels"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 1]],
            comparisons=n * k,
        )
        if abs(new_ll - ll) < 1e-5:
            ll = new_ll
            break
        ll = new_ll

    hard_labels = [max(range(k), key=lambda c: resp[i][c]) for i in range(n)]
    return {
        "k": k,
        "labels": hard_labels,
        "means": [[_round_num(v, 4) for v in m] for m in means],
        "variances": [[_round_num(v, 4) for v in vr] for vr in variances],
        "weights": [_round_num(w, 4) for w in weights],
        "responsibilities": [[_round_num(r, 4) for r in row] for row in resp],
        "log_likelihood_history": ll_history,
        "final_log_likelihood": ll_history[-1],
    }


def dbscan_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    eps = max(1e-6, float(params.get("eps", 1.2)))
    min_samples = max(1, int(params.get("min_samples", 3)))
    n = len(X)
    labels = [-2] * n  # -2 unvisited, -1 noise, >=0 cluster
    cid = 0
    rows: list[list] = []

    def region_query(idx: int) -> list[int]:
        return [j for j in range(n) if _euclidean(X[idx], X[j]) <= eps]

    for i in range(n):
        rec.step()
        if labels[i] != -2:
            continue
        nbrs = region_query(i)
        if len(nbrs) < min_samples:
            labels[i] = -1
            rows.append([i, "noise", len(nbrs), -1])
            continue
        labels[i] = cid
        q = deque(nbrs)
        in_queue = set(nbrs)
        while q:
            rec.step()
            cur = q.popleft()
            if labels[cur] == -1:
                labels[cur] = cid
                rows.append([cur, "border", 0, cid])
                continue
            if labels[cur] != -2:
                continue
            labels[cur] = cid
            cur_nbrs = region_query(cur)
            if len(cur_nbrs) >= min_samples:
                for nxt in cur_nbrs:
                    if labels[nxt] == -1:
                        labels[nxt] = cid
                        rows.append([nxt, "border", 0, cid])
                    elif labels[nxt] == -2 and nxt not in in_queue:
                        in_queue.add(nxt)
                        q.append(nxt)
        rows.append([i, "core_expand", len(nbrs), cid])
        rec.emit_table(
            "dbscan_cluster",
            f"Cluster {cid} expanded from core point {i}.",
            4,
            ["SeedIdx", "Role", "Neighbors", "ClusterID"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 3]],
            comparisons=n,
        )
        cid += 1

    if not rows:
        rec.emit_table("noise_only", "All points labeled noise.", 3, ["Idx", "Label"], [[i, labels[i]] for i in range(n)])
    return {"n_clusters": cid, "noise_count": labels.count(-1), "labels": labels}


def mean_shift_clustering(rec: Recorder, config: dict) -> dict:
    X, _, _, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    bw = max(1e-3, float(params.get("bandwidth", 1.5)))
    n, d = len(X), len(X[0])
    modes = [pt[:] for pt in X]

    for _it in range(1, 20):
        rec.step()
        max_move = 0.0
        new_modes = []
        for i in range(n):
            num = [0.0] * d
            den = 0.0
            for j in range(n):
                dist2 = sum((modes[i][col] - X[j][col]) ** 2 for col in range(d))
                w = math.exp(max(-60.0, -(dist2 / (2.0 * bw * bw))))
                den += w
                for col in range(d):
                    num[col] += w * X[j][col]
            shifted = [num[col] / den for col in range(d)] if den > EPS else modes[i][:]
            max_move = max(max_move, _euclidean(shifted, modes[i]))
            new_modes.append(shifted)
        modes = new_modes
        if max_move < 1e-4:
            break

    centers: list[list[float]] = []
    labels: list[int] = []
    for m in modes:
        assigned = -1
        for cid, c in enumerate(centers):
            if _euclidean(m, c) < bw * 0.5:
                assigned = cid
                break
        if assigned == -1:
            assigned = len(centers)
            centers.append(m)
        labels.append(assigned)

    rows = [[i, [_round_num(v, 3) for v in X[i]], [_round_num(v, 3) for v in modes[i]], labels[i]] for i in range(min(n, 20))]
    rec.emit_table(
        "modes",
        f"Mean shift converged to {len(centers)} mode(s) with bandwidth={bw}.",
        4,
        ["Idx", "Point", "ShiftedMode", "Cluster"],
        rows,
        active_cells=[[0, 3]] if rows else [],
        comparisons=n * n,
    )
    return {
        "n_clusters": len(centers),
        "labels": labels,
        "cluster_centers": [[_round_num(v, 4) for v in c] for c in centers],
    }


# ---------------------------------------------------------------------------
# Group 6: Instance-Based & Regression (9)
# ---------------------------------------------------------------------------


def _knn_core(rec: Recorder, config: dict, *, weighted: bool) -> dict:
    X, y, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    n = len(X)
    k = max(1, min(n, int(params.get("k", 3))))
    queries = params.get("queries")
    eval_X = [[_to_float(v) for v in q] for q in queries] if isinstance(queries, list) and queries else X

    preds = []
    rows = []
    for qi, qx in enumerate(eval_X):
        rec.step()
        # Leave-one-out when evaluating training set if n > 1 and no explicit queries
        candidates = [
            (_euclidean(qx, X[i]), i, y[i])
            for i in range(n)
            if queries or n == 1 or i != qi
        ]
        candidates.sort(key=lambda item: (item[0], item[1]))
        top_k = candidates[:k]
        votes: dict[object, float] = defaultdict(float)
        for dist, _, lbl in top_k:
            w = (1.0 / (dist + 1e-6)) if weighted else 1.0
            votes[lbl] += w
        pred = max(votes.items(), key=lambda item: item[1])[0]
        preds.append(pred)
        if qi < 20:
            rows.append([qi, [_round_num(v, 2) for v in qx], y[qi] if not queries else "?", pred, [_round_num(d, 3) for d, _, _ in top_k]])

    rec.emit_table(
        "knn_predict",
        f"{'Weighted ' if weighted else ''}k-NN (k={k}) predicted {len(eval_X)} point(s).",
        4,
        ["Idx", "Query", "Actual", "Pred", "NearestDists"],
        rows,
        active_cells=[[0, 3]] if rows else [],
        comparisons=len(eval_X) * n,
    )
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n if not queries else None
    return {"k": k, "weighted": weighted, "predictions": preds, "accuracy": _round_num(acc) if acc is not None else None}


def knn_classifier(rec: Recorder, config: dict) -> dict:
    return _knn_core(rec, config, weighted=False)


def weighted_knn(rec: Recorder, config: dict) -> dict:
    return _knn_core(rec, config, weighted=True)


def locally_weighted_regression(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    y = [_to_float(v) for v in y_raw]
    tau = max(1e-3, float(params.get("tau", 0.8)))
    kernel = str(params.get("kernel", "gaussian"))
    n, d = len(X), len(X[0])
    queries = params.get("queries")
    eval_X = [[_to_float(v) for v in q] for q in queries] if isinstance(queries, list) and queries else X
    X_aug = [[1.0, *row] for row in X]

    preds = []
    rows = []
    inv_2tau2 = 1.0 / (2.0 * tau * tau)
    dim = d + 1
    for qi, qx in enumerate(eval_X):
        rec.step()
        dists = [0.0] * n
        for i in range(n):
            xi = X[i]
            s_sq = 0.0
            for col in range(d):
                diff = qx[col] - xi[col]
                s_sq += diff * diff
            dists[i] = math.sqrt(s_sq)
        if kernel == "tricube":
            max_d = max(dists) + EPS
            ws = [(max(0.0, 1.0 - (dist / max_d) ** 3)) ** 3 for dist in dists]
        else:
            ws = [math.exp(max(-60.0, -(dist * dist * inv_2tau2))) for dist in dists]
        if sum(ws) <= 1e-12:
            ws = [1.0 / (dist + 1e-3) for dist in dists]

        # Build X^T W X + 1e-6 I and X^T W y
        A = [[0.0] * dim for _ in range(dim)]
        b_vec = [0.0] * dim
        for i in range(n):
            wi = ws[i]
            if wi <= 1e-15:
                continue
            xi = X_aug[i]
            yi = y[i]
            for r in range(dim):
                w_xir = wi * xi[r]
                b_vec[r] += w_xir * yi
                ar = A[r]
                for c in range(r, dim):
                    ar[c] += w_xir * xi[c]
        for r in range(dim):
            for c in range(r):
                A[r][c] = A[c][r]
        theta = _solve_linear_robust(A, b_vec, ridge=1e-6)
        pred = _round_num(_dot(theta, [1.0, *qx]))
        preds.append(pred)
        if qi < 20:
            rows.append([qi, [_round_num(v, 3) for v in qx], round(y[qi], 3) if not queries else "?", pred])

    mse = sum((p - t) ** 2 for p, t in zip(preds, y, strict=True)) / n if not queries else None
    rec.emit_table(
        "lwr",
        f"Locally weighted regression (tau={tau}, kernel={kernel}).",
        4,
        ["Idx", "Query", "Actual", "Predicted"],
        rows,
        active_cells=[[0, 3]] if rows else [],
        comparisons=len(eval_X) * n,
    )
    return {"tau": tau, "kernel": kernel, "predictions": preds, "mse": _round_num(mse) if mse is not None else None}


def _reg_metrics(y_true: list[float], y_pred: list[float]) -> tuple[float, float]:
    n = len(y_true)
    if n == 0:
        return 0.0, 0.0
    mse = sum((a - b) ** 2 for a, b in zip(y_true, y_pred, strict=True)) / n
    y_mean = sum(y_true) / n
    ss_tot = sum((a - y_mean) ** 2 for a in y_true)
    ss_res = sum((a - b) ** 2 for a, b in zip(y_true, y_pred, strict=True))
    r2 = 1.0 if ss_tot <= EPS and ss_res <= EPS else (0.0 if ss_tot <= EPS else 1.0 - ss_res / ss_tot)
    return _round_num(mse), _round_num(r2)


def simple_linear_regression(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    xs = [row[0] for row in X]
    ys = [_to_float(v) for v in y_raw]
    n = len(xs)
    x_bar = sum(xs) / n
    y_bar = sum(ys) / n
    sxx = sum((x - x_bar) ** 2 for x in xs)
    sxy = sum((x - x_bar) * (y - y_bar) for x, y in zip(xs, ys, strict=True))
    slope = sxy / sxx if sxx > EPS else 0.0
    intercept = y_bar - slope * x_bar
    preds = [_round_num(slope * x + intercept) for x in xs]
    mse, r2 = _reg_metrics(ys, preds)
    rows = [[round(x, 3), round(y, 3), p, _round_num(y - p, 4)] for x, y, p in zip(xs, ys, preds, strict=True)]
    rec.emit_table(
        "fit_ols",
        f"y = {slope:.4f}x + {intercept:.4f} (R²={r2:.4f}, MSE={mse:.4f}).",
        4,
        ["x", "y", "y_hat", "Residual"],
        rows[:20],
        active_cells=[[0, 2]] if rows else [],
        comparisons=n,
    )
    return {"slope": _round_num(slope), "intercept": _round_num(intercept), "mse": mse, "r2": r2, "predictions": preds}


def _ols_or_ridge(rec: Recorder, config: dict, *, ridge: float = 0.0, degree: int = 1) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    ys = [_to_float(v) for v in y_raw]
    n = len(X)
    if degree > 1:
        x_base = [row[0] for row in X]
        X_feat = [[x**p for p in range(1, degree + 1)] for x in x_base]
    else:
        X_feat = X

    X_std, means, scales = _standardize(X_feat)
    d = len(X_std[0])
    X_aug = [[1.0, *row] for row in X_std]
    dim = d + 1
    A = [[0.0] * dim for _ in range(dim)]
    b_vec = [0.0] * dim
    for xi, yi in zip(X_aug, ys, strict=True):
        rec.step()
        for r in range(dim):
            b_vec[r] += xi[r] * yi
            for c in range(dim):
                A[r][c] += xi[r] * xi[c]
    beta_std = _solve_linear_robust(A, b_vec, ridge=ridge, skip_intercept=True)
    preds = [_round_num(_dot(beta_std, xi)) for xi in X_aug]
    mse, r2 = _reg_metrics(ys, preds)
    raw_weights = [beta_std[j + 1] / scales[j] for j in range(d)]
    intercept = _round_num(beta_std[0] - sum(raw_weights[j] * means[j] for j in range(d)))
    weights_orig = [_round_num(v) for v in raw_weights]
    rows = [[i + 1, round(ys[i], 3), preds[i], _round_num(ys[i] - preds[i], 4)] for i in range(min(n, 20))]
    rec.emit_table(
        "fit_reg",
        f"Fitted regression (degree={degree}, ridge={ridge}): MSE={mse:.5f}, R²={r2:.4f}.",
        4,
        ["Row", "Actual", "Predicted", "Residual"],
        rows,
        active_cells=[[0, 2]] if rows else [],
        comparisons=n,
    )
    return {"weights": weights_orig, "intercept": intercept, "mse": mse, "r2": r2, "predictions": preds}


def multiple_linear_regression(rec: Recorder, config: dict) -> dict:
    return _ols_or_ridge(rec, config, ridge=0.0, degree=1)


def polynomial_regression(rec: Recorder, config: dict) -> dict:
    deg = max(1, min(5, int(config["params"].get("degree", 2))))
    return _ols_or_ridge(rec, config, ridge=1e-8, degree=deg)


def ridge_regression(rec: Recorder, config: dict) -> dict:
    alpha = max(0.0, float(config["params"].get("alpha", 1.0)))
    return _ols_or_ridge(rec, config, ridge=alpha, degree=1)


def lasso_regression(rec: Recorder, config: dict) -> dict:
    X, y_raw, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    alpha = max(0.0, float(params.get("alpha", 0.2)))
    max_iters = max(5, min(300, int(params.get("max_iters", 100))))
    ys = [_to_float(v) for v in y_raw]
    n, d = len(X), len(X[0])
    X_std, means, scales = _standardize(X)
    y_mean = sum(ys) / n
    y_c = [y - y_mean for y in ys]

    w = [0.0] * d
    col_norms = [sum(X_std[i][j] ** 2 for i in range(n)) / n for j in range(d)]

    def soft_thresh(rho: float, lam: float) -> float:
        if rho > lam:
            return rho - lam
        if rho < -lam:
            return rho + lam
        return 0.0

    rows: list[list] = []
    for it in range(1, max_iters + 1):
        rec.step()
        max_change = 0.0
        for j in range(d):
            if col_norms[j] <= EPS:
                w[j] = 0.0
                continue
            rho = 0.0
            for i in range(n):
                pred_other = sum(X_std[i][k] * w[k] for k in range(d) if k != j)
                rho += X_std[i][j] * (y_c[i] - pred_other)
            rho /= n
            new_wj = soft_thresh(rho, alpha) / col_norms[j]
            max_change = max(max_change, abs(new_wj - w[j]))
            w[j] = new_wj
        if it in (1, 10, 25, 50, max_iters) or max_change < 1e-6:
            preds_cur = [_dot(w, xi) + y_mean for xi in X_std]
            mse_cur, _ = _reg_metrics(ys, preds_cur)
            rows.append([it, mse_cur, [_round_num(v, 4) for v in w]])
            if max_change < 1e-6:
                break

    raw_w = [w[j] / scales[j] for j in range(d)]
    intercept = _round_num(y_mean - sum(raw_w[j] * means[j] for j in range(d)))
    w_orig = [_round_num(v) for v in raw_w]
    preds = [_round_num(_dot(w, xi) + y_mean) for xi in X_std]
    mse, r2 = _reg_metrics(ys, preds)
    rec.emit_table(
        "lasso_cd",
        f"Lasso (alpha={alpha}) coordinate descent: {sum(abs(v) > 1e-6 for v in w_orig)}/{len(f_names)} non-zero weights.",
        4,
        ["Iter", "MSE", "StdWeights"],
        rows[-20:],
        active_cells=[[min(len(rows), 20) - 1, 2]] if rows else [],
        writes=d,
    )
    return {"weights": w_orig, "intercept": intercept, "mse": mse, "r2": r2, "predictions": preds}


def logistic_regression(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    y_bin, class_pair = _binary_targets(y_raw)
    X_std, means, scales = _standardize(X)
    n, d = len(X_std), len(X_std[0])
    lr = min(1.0, max(1e-3, float(params.get("lr", 0.4))))
    epochs = max(10, min(400, int(params.get("epochs", 150))))

    w = [0.0] * d
    b = 0.0
    loss_history: list[float] = []
    rows: list[list] = []

    for ep in range(1, epochs + 1):
        rec.step()
        gw = [0.0] * d
        gb = 0.0
        bce = 0.0
        correct = 0
        for xi, yi in zip(X_std, y_bin, strict=True):
            p = _sigmoid(_dot(w, xi) + b)
            p_clip = min(1.0 - 1e-12, max(1e-12, p))
            bce -= yi * math.log(p_clip) + (1 - yi) * math.log(1.0 - p_clip)
            if (1 if p >= 0.5 else 0) == yi:
                correct += 1
            err = p - yi
            gb += err
            for j in range(d):
                gw[j] += err * xi[j]
        avg_loss = bce / n
        loss_history.append(_round_num(avg_loss))
        for j in range(d):
            w[j] -= lr * gw[j] / n
        b -= lr * gb / n
        if ep in (1, 10, 25, 50, 100, epochs):
            rows.append([ep, round(avg_loss, 5), round(correct / n, 4)])
            rec.emit_table(
                "logreg_step",
                f"Epoch {ep}: BCE={avg_loss:.4f}, acc={correct / n:.3f}.",
                4,
                ["Epoch", "BCELoss", "Accuracy"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 1]],
                writes=d + 1,
            )

    probs = [_round_num(_sigmoid(_dot(w, xi) + b)) for xi in X_std]
    preds_bin = [1 if p >= 0.5 else 0 for p in probs]
    preds = [class_pair[p] for p in preds_bin]
    acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n
    raw_w = [w[j] / scales[j] for j in range(d)]
    b_orig = _round_num(b - sum(raw_w[j] * means[j] for j in range(d)))
    w_orig = [_round_num(v) for v in raw_w]
    return {
        "weights": w_orig,
        "bias": b_orig,
        "loss_history": loss_history,
        "final_loss": loss_history[-1],
        "accuracy": _round_num(acc),
        "predictions": preds,
        "probabilities": probs,
    }


# ---------------------------------------------------------------------------
# Group 7: SVM, Ensembles, Dim Reduction, Association, RL (10)
# ---------------------------------------------------------------------------


def linear_svm_hinge(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    y_bin, class_pair = _binary_targets(y_raw)
    y_pm = [1.0 if v == 1 else -1.0 for v in y_bin]
    X_std, means, scales = _standardize(X)
    n, d = len(X_std), len(X_std[0])
    lam = max(1e-5, float(params.get("lambda", 0.01)))
    lr = float(params.get("lr", 0.1))
    if not math.isfinite(lr) or lr <= 0 or lr > 5.0:
        raise ValueError("Learning rate lr must be a finite number in (0, 5].")
    epochs = max(10, min(400, int(params.get("epochs", 150))))

    w = [0.0] * d
    b = 0.0
    loss_history: list[float] = []
    rows: list[list] = []

    for ep in range(1, epochs + 1):
        rec.step()
        gw = [lam * wj for wj in w]
        gb = 0.0
        hinge = 0.0
        correct = 0
        for xi, yi in zip(X_std, y_pm, strict=True):
            margin = yi * (_dot(w, xi) + b)
            if (1.0 if (_dot(w, xi) + b) >= 0.0 else -1.0) == yi:
                correct += 1
            if margin < 1.0:
                hinge += 1.0 - margin
                gb -= yi / n
                for j in range(d):
                    gw[j] -= (yi * xi[j]) / n
        obj = 0.5 * lam * sum(wj * wj for wj in w) + hinge / n
        loss_history.append(_round_num(obj))
        for j in range(d):
            w[j] -= lr * gw[j]
        b -= lr * gb
        if ep in (1, 10, 30, 60, 100, epochs):
            rows.append([ep, round(obj, 5), round(correct / n, 4)])
            rec.emit_table(
                "svm_step",
                f"Epoch {ep}: HingeObj={obj:.4f}, acc={correct / n:.3f}.",
                4,
                ["Epoch", "Objective", "Accuracy"],
                rows[-20:],
                active_cells=[[min(len(rows), 20) - 1, 1]],
                writes=d + 1,
            )

    preds_bin = [1 if (_dot(w, xi) + b) >= 0.0 else 0 for xi in X_std]
    preds = [class_pair[p] for p in preds_bin]
    acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n
    raw_w = [w[j] / scales[j] for j in range(d)]
    b_orig = _round_num(b - sum(raw_w[j] * means[j] for j in range(d)))
    w_orig = [_round_num(v) for v in raw_w]
    w_norm = math.sqrt(sum(v * v for v in raw_w))
    return {
        "weights": w_orig,
        "bias": b_orig,
        "margin": _round_num(2.0 / w_norm) if w_norm > EPS else None,
        "loss_history": loss_history,
        "accuracy": _round_num(acc),
        "predictions": preds,
    }


def random_forest_bagging(rec: Recorder, config: dict) -> dict:
    X, y, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=False)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    n = len(X)
    d = len(X[0])
    n_estimators = max(1, min(25, int(params.get("n_estimators", 7))))
    max_depth = max(1, int(params.get("max_depth", 4)))
    mtry = max(1, min(d, int(params.get("mtry", max(1, int(math.sqrt(d)))))))

    trees: list[dict] = []
    rows: list[list] = []
    for t_idx in range(1, n_estimators + 1):
        rec.step()
        boot_idx = [rng.randrange(n) for _ in range(n)]
        X_boot = [X[i] for i in boot_idx]
        y_boot = [y[i] for i in boot_idx]
        tree = _build_cart_tree(X_boot, y_boot, f_names, max_depth=max_depth, rng=rng, mtry=mtry)
        trees.append(tree)
        t_preds = [_predict_tree(tree, row) for row in X]
        t_acc = sum(1 for p, t in zip(t_preds, y, strict=True) if p == t) / n
        rows.append([t_idx, len(set(boot_idx)), round(t_acc, 4)])
        rec.emit_table(
            "bag_tree",
            f"Tree {t_idx}/{n_estimators}: unique_boot={len(set(boot_idx))}/{n}, tree_acc={t_acc:.3f}.",
            4,
            ["Tree", "UniqueBoot", "TreeTrainAcc"],
            rows,
            active_cells=[[len(rows) - 1, 2]],
            comparisons=n,
        )

    preds = [Counter(_predict_tree(tree, row) for tree in trees).most_common(1)[0][0] for row in X]
    acc = sum(1 for p, t in zip(preds, y, strict=True) if p == t) / n
    return {"n_estimators": n_estimators, "accuracy": _round_num(acc), "predictions": preds}


def adaboost(rec: Recorder, config: dict) -> dict:
    X, y_raw, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    n_rounds = max(1, min(30, int(params.get("n_estimators", 10))))
    y_bin, class_pair = _binary_targets(y_raw)
    y_pm = [1.0 if v == 1 else -1.0 for v in y_bin]
    n, d = len(X), len(X[0])
    weights = [1.0 / n] * n
    stumps: list[dict] = []
    rows: list[list] = []

    for r_idx in range(1, n_rounds + 1):
        rec.step()
        best_err = float("inf")
        best_stump: dict | None = None
        for col in range(d):
            vals = sorted({row[col] for row in X})
            thresholds = [vals[0] - 1.0] + [0.5 * (vals[i] + vals[i + 1]) for i in range(len(vals) - 1)] + [vals[-1] + 1.0]
            for thresh in thresholds:
                for pol in (1.0, -1.0):
                    err = sum(
                        weights[i]
                        for i in range(n)
                        if (pol if X[i][col] <= thresh else -pol) != y_pm[i]
                    )
                    if err < best_err:
                        best_err = err
                        best_stump = {"col": col, "threshold": thresh, "polarity": pol}

        if best_stump is None or best_err >= 0.5 - 1e-9:
            break
        err_clip = min(1.0 - 1e-10, max(1e-10, best_err))
        alpha = 0.5 * math.log((1.0 - err_clip) / err_clip)
        best_stump["alpha"] = alpha
        stumps.append(best_stump)

        for i in range(n):
            pred = best_stump["polarity"] if X[i][best_stump["col"]] <= best_stump["threshold"] else -best_stump["polarity"]
            weights[i] *= math.exp(-alpha * y_pm[i] * pred)
        w_sum = sum(weights) or 1.0
        weights = [w / w_sum for w in weights]

        ens_preds = [
            class_pair[1 if sum(s["alpha"] * (s["polarity"] if X[i][s["col"]] <= s["threshold"] else -s["polarity"]) for s in stumps) >= 0 else 0]
            for i in range(n)
        ]
        ens_acc = sum(1 for p, t in zip(ens_preds, y_raw, strict=True) if p == t) / n
        rows.append([r_idx, f_names[best_stump["col"]], round(best_stump["threshold"], 3), round(best_err, 4), round(alpha, 4), round(ens_acc, 4)])
        rec.emit_table(
            "boost_round",
            f"Round {r_idx}: err={best_err:.4f}, alpha={alpha:.3f}, ensemble_acc={ens_acc:.3f}.",
            4,
            ["Round", "Feature", "Threshold", "WeightedErr", "Alpha", "EnsembleAcc"],
            rows,
            active_cells=[[len(rows) - 1, 5]],
            comparisons=n * d,
        )
        if best_err < 1e-9:
            break

    if not stumps:
        maj = Counter(y_raw).most_common(1)[0][0]
        preds_maj = [maj] * n
        acc_maj = sum(1 for p, t in zip(preds_maj, y_raw, strict=True) if p == t) / n
        rec.emit_table("constant", f"No weak stump beats 0.5 error; predicting majority '{maj}' (acc={acc_maj:.3f}).", 2, ["Majority", "Accuracy"], [[maj, _round_num(acc_maj)]])
        return {"n_stumps": 0, "accuracy": _round_num(acc_maj), "predictions": preds_maj}

    preds_bin = [
        1 if sum(s["alpha"] * (s["polarity"] if X[i][s["col"]] <= s["threshold"] else -s["polarity"]) for s in stumps) >= 0 else 0
        for i in range(n)
    ]
    preds = [class_pair[p] for p in preds_bin]
    acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n
    return {"n_stumps": len(stumps), "accuracy": _round_num(acc), "predictions": preds}


def gradient_boosting_stumps(rec: Recorder, config: dict) -> dict:
    X, y_raw, f_names, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    n, d = len(X), len(X[0])
    n_rounds = max(1, min(40, int(params.get("n_estimators", 15))))
    lr = min(1.0, max(0.01, float(params.get("lr", 0.3))))
    task = str(params.get("task", "regression"))
    if task not in ("regression", "classification"):
        raise ValueError(f"Unsupported task {task!r}; expected 'regression' or 'classification'.")
    if task == "classification":
        y_bin, class_pair = _binary_targets(y_raw)
        y_vals = [float(v) for v in y_bin]
        p0 = min(1.0 - 1e-6, max(1e-6, sum(y_vals) / n))
        f0 = math.log(p0 / (1.0 - p0))
    else:
        y_vals = [_to_float(v) for v in y_raw]
        class_pair = []
        f0 = sum(y_vals) / n

    F = [f0] * n
    loss_history: list[float] = []
    rows: list[list] = []

    def cur_loss() -> float:
        if task == "classification":
            return sum(
                -(yi * math.log(max(1e-12, _sigmoid(fi))) + (1.0 - yi) * math.log(max(1e-12, 1.0 - _sigmoid(fi))))
                for yi, fi in zip(y_vals, F, strict=True)
            ) / n
        return sum((yi - fi) ** 2 for yi, fi in zip(y_vals, F, strict=True)) / n

    loss_history.append(_round_num(cur_loss()))

    for m in range(1, n_rounds + 1):
        rec.step()
        residuals = [yi - (_sigmoid(fi) if task == "classification" else fi) for yi, fi in zip(y_vals, F, strict=True)]
        tot_r = sum(residuals)
        best_gain = -1.0
        best_stump = (0, X[0][0], tot_r / n, tot_r / n)
        for col in range(d):
            order_c = sorted(range(n), key=lambda i: X[i][col])
            l_sum = 0.0
            for pos in range(n - 1):
                idx_p = order_c[pos]
                l_sum += residuals[idx_p]
                x_cur = X[idx_p][col]
                x_nxt = X[order_c[pos + 1]][col]
                if x_nxt - x_cur <= 1e-12:
                    continue
                l_cnt = pos + 1
                r_cnt = n - l_cnt
                r_sum = tot_r - l_sum
                gain = (l_sum * l_sum) / l_cnt + (r_sum * r_sum) / r_cnt
                if gain > best_gain + 1e-12:
                    best_gain = gain
                    best_stump = (col, 0.5 * (x_cur + x_nxt), l_sum / l_cnt, r_sum / r_cnt)

        col, thresh, l_val, r_val = best_stump
        for i in range(n):
            F[i] += lr * (l_val if X[i][col] <= thresh else r_val)
        loss_val = cur_loss()
        loss_history.append(_round_num(loss_val))
        rows.append([m, f_names[col], round(thresh, 3), round(loss_val, 5)])
        rec.emit_table(
            "gb_round",
            f"Boost round {m}: split {f_names[col]} <= {thresh:.2f}, loss={loss_val:.5f}.",
            4,
            ["Round", "Feature", "Threshold", "Loss"],
            rows[-20:],
            active_cells=[[min(len(rows), 20) - 1, 3]],
            comparisons=n * d,
        )

    if task == "classification":
        preds_bin = [1 if _sigmoid(fi) >= 0.5 else 0 for fi in F]
        preds = [class_pair[p] for p in preds_bin]
        acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n
        return {"task": task, "loss_history": loss_history, "final_loss": loss_history[-1], "accuracy": _round_num(acc), "predictions": preds}

    preds_f = [_round_num(fi) for fi in F]
    mse, r2 = _reg_metrics(y_vals, preds_f)
    return {"task": task, "loss_history": loss_history, "final_loss": loss_history[-1], "mse": mse, "r2": r2, "predictions": preds_f}


def pca_power_iteration(rec: Recorder, config: dict) -> dict:
    X, _, f_names, _ = _extract_tabular(config, supervised=False, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    n, d = len(X), len(X[0])
    n_comp = max(1, min(d, int(config["params"].get("n_components", min(2, d)))))
    means = [sum(row[j] for row in X) / n for j in range(d)]
    X_c = [[row[j] - means[j] for j in range(d)] for row in X]

    denom = max(1, n - 1)
    cov = [[sum(X_c[i][r] * X_c[i][c] for i in range(n)) / denom for c in range(d)] for r in range(d)]
    total_var = sum(cov[j][j] for j in range(d))

    components: list[list[float]] = []
    eigenvalues: list[float] = []
    ratios: list[float] = []
    rows: list[list] = []

    work_cov = [row[:] for row in cov]
    for k_idx in range(n_comp):
        rec.step()
        v = [1.0 if j == k_idx else 0.5 / (j + 1) for j in range(d)]
        for comp in components:
            proj = _dot(v, comp)
            v = [v[j] - proj * comp[j] for j in range(d)]
        v_norm = math.sqrt(sum(val * val for val in v)) or 1.0
        v = [val / v_norm for val in v]

        for _ in range(80):
            rec.step()
            mv = [_dot(work_cov[r], v) for r in range(d)]
            for comp in components:
                proj = _dot(mv, comp)
                mv = [mv[j] - proj * comp[j] for j in range(d)]
            mv_norm = math.sqrt(sum(val * val for val in mv))
            if mv_norm <= EPS:
                v = [1.0 if j == k_idx else 0.0 for j in range(d)]
                for comp in components:
                    proj = _dot(v, comp)
                    v = [v[j] - proj * comp[j] for j in range(d)]
                vn = math.sqrt(sum(val * val for val in v)) or 1.0
                v = [val / vn for val in v]
                break
            nxt_v = [val / mv_norm for val in mv]
            diff = math.sqrt(sum((a - b) ** 2 for a, b in zip(nxt_v, v, strict=True)))
            v = nxt_v
            if diff < 1e-8:
                break

        cv = [_dot(cov[r], v) for r in range(d)]
        eig = max(0.0, _dot(v, cv))
        eigenvalues.append(_round_num(eig))
        components.append([_round_num(x) for x in v])
        ratio = eig / total_var if total_var > EPS else 0.0
        ratios.append(_round_num(ratio))
        rows.append([f"PC{k_idx + 1}", round(eig, 5), round(ratio, 4), [_round_num(x, 4) for x in v]])
        rec.emit_table(
            "pca_component",
            f"PC{k_idx + 1}: eigenvalue={eig:.4f}, explained_ratio={ratio:.4f}.",
            4,
            ["Component", "Eigenvalue", "VarianceRatio", "Eigenvector"],
            rows,
            active_cells=[[len(rows) - 1, 2]],
            comparisons=d * d,
        )
        # Hotelling deflation
        for r in range(d):
            for c in range(d):
                work_cov[r][c] -= eig * v[r] * v[c]

    projected = [[_round_num(_dot(row, comp), 4) for comp in components] for row in X_c]
    return {
        "n_components": n_comp,
        "features": f_names,
        "components": components,
        "eigenvalues": eigenvalues,
        "explained_variance_ratio": ratios,
        "projected": projected,
    }


def lda_fisher(rec: Recorder, config: dict) -> dict:
    X, y_raw, _, _ = _extract_tabular(config, supervised=True, numeric_x=True)
    if not X:
        return _empty_ml_result(rec, "table")
    n, d = len(X), len(X[0])
    classes = list(dict.fromkeys(y_raw))
    if len(classes) < 2:
        rec.emit_table("single_class", "LDA requires >= 2 classes; returning constant prediction.", 1, ["Class"], [[classes[0]]])
        return {"classes": classes, "accuracy": 1.0, "predictions": list(y_raw), "weights": [0.0] * d}

    # Compute pooled within-class scatter S_W and between-class scatter S_B
    S_W = [[0.0] * d for _ in range(d)]
    S_B = [[0.0] * d for _ in range(d)]
    overall_mean = [sum(row[j] for row in X) / n for j in range(d)]
    class_means: dict[object, list[float]] = {}
    for c in classes:
        sub = [X[i] for i in range(n) if y_raw[i] == c]
        mc = [sum(row[j] for row in sub) / len(sub) for j in range(d)]
        class_means[c] = mc
        for r in range(d):
            dr = mc[r] - overall_mean[r]
            for col in range(d):
                S_B[r][col] += len(sub) * dr * (mc[col] - overall_mean[col])
        for row in sub:
            for r in range(d):
                for col in range(d):
                    S_W[r][col] += (row[r] - mc[r]) * (row[col] - mc[col])

    # Leading generalized eigenvector of (S_W + reg I)^(-1) S_B matches mu1-mu0 for 2 classes and handles multi-class inputs.
    if len(classes) == 2:
        mu_diff = [class_means[classes[1]][j] - class_means[classes[0]][j] for j in range(d)]
        w = _solve_linear_robust(S_W, mu_diff, ridge=1e-4)
    else:
        w = max(
            ([class_means[c][j] - overall_mean[j] for j in range(d)] for c in classes),
            key=lambda vec: sum(v * v for v in vec),
        )
        wn = math.sqrt(sum(v * v for v in w)) or 1.0
        w = [v / wn for v in w]
        for _ in range(25):
            sb_w = [_dot(S_B[r], w) for r in range(d)]
            cand_w = _solve_linear_robust(S_W, sb_w, ridge=1e-4)
            cn = math.sqrt(sum(v * v for v in cand_w))
            if cn <= EPS:
                break
            nxt_w = [v / cn for v in cand_w]
            if math.sqrt(sum((a - b) ** 2 for a, b in zip(nxt_w, w, strict=True))) < 1e-7:
                w = nxt_w
                break
            w = nxt_w
    w_norm = math.sqrt(sum(v * v for v in w))
    w = [v / w_norm for v in w] if w_norm > EPS else [1.0 if j == 0 else 0.0 for j in range(d)]

    proj_means = {c: _dot(w, class_means[c]) for c in classes}
    projected = [_round_num(_dot(w, row), 4) for row in X]
    preds = [min(classes, key=lambda c: abs(_dot(w, row) - proj_means[c])) for row in X]
    acc = sum(1 for p, t in zip(preds, y_raw, strict=True) if p == t) / n

    rows = [[str(c), [_round_num(v, 3) for v in class_means[c]], _round_num(proj_means[c], 4)] for c in classes]
    rec.emit_table(
        "fit_lda",
        f"Fisher LDA axis={[_round_num(v, 3) for v in w]}, train_acc={acc:.3f}.",
        4,
        ["Class", "ClassMean", "ProjectedCentroid"],
        rows,
        active_cells=[[0, 2]],
        comparisons=n * len(classes),
    )
    return {
        "classes": classes,
        "weights": [_round_num(v) for v in w],
        "projected": projected,
        "accuracy": _round_num(acc),
        "predictions": preds,
    }


DEFAULT_TRANSACTIONS = [
    ["Milk", "Bread", "Butter"],
    ["Milk", "Bread"],
    ["Milk", "Diapers", "Beer", "Eggs"],
    ["Bread", "Butter", "Eggs"],
    ["Milk", "Bread", "Butter", "Diapers"],
    ["Milk", "Bread", "Eggs"],
]


def _extract_baskets(config: dict) -> list[list[str]]:
    raw = config.get("dataset") or config.get("params", {}).get("transactions") or []
    baskets: list[list[str]] = []
    for row in raw:
        if isinstance(row, dict) and "items" in row:
            items = [str(v) for v in row["items"]]
        elif isinstance(row, (list, tuple)):
            items = [str(v) for v in row]
        else:
            items = [str(row)]
        uniq = sorted(set(items))
        if uniq:
            baskets.append(uniq)
    return baskets


def _generate_rules(freq_supports: dict[tuple[str, ...], float], min_conf: float) -> list[dict]:
    rules = []
    for itemset, sup in sorted(freq_supports.items(), key=lambda kv: (len(kv[0]), kv[0])):
        k = len(itemset)
        if k < 2 or k > 12:
            continue
        for mask in range(1, (1 << k) - 1):
            ant = tuple(itemset[i] for i in range(k) if mask & (1 << i))
            cons = tuple(itemset[i] for i in range(k) if not (mask & (1 << i)))
            sup_ant = freq_supports.get(ant)
            sup_cons = freq_supports.get(cons)
            if sup_ant and sup_ant > 0:
                conf = sup / sup_ant
                if conf + 1e-12 >= min_conf:
                    lift = conf / sup_cons if (sup_cons and sup_cons > 0) else 1.0
                    rules.append(
                        {
                            "antecedent": list(ant),
                            "consequent": list(cons),
                            "support": _round_num(sup, 4),
                            "confidence": _round_num(conf, 4),
                            "lift": _round_num(lift, 4),
                        }
                    )
    return rules


def apriori_association(rec: Recorder, config: dict) -> dict:
    baskets = _extract_baskets(config)
    if not baskets:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    min_sup = max(1e-6, min(1.0, float(params.get("min_support", 0.3))))
    min_conf = max(0.0, min(1.0, float(params.get("min_confidence", 0.6))))
    n = len(baskets)
    basket_sets = [set(b) for b in baskets]

    # L1
    item_counts: Counter = Counter()
    for b in basket_sets:
        for item in b:
            item_counts[item] += 1

    freq_supports: dict[tuple[str, ...], float] = {}
    current_l: list[tuple[str, ...]] = []
    for item, cnt in sorted(item_counts.items()):
        sup = cnt / n
        if sup + 1e-12 >= min_sup:
            tup = (item,)
            current_l.append(tup)
            freq_supports[tup] = sup

    rows: list[list] = []
    level = 1
    while current_l:
        rec.step()
        rows.append([level, [list(it) for it in current_l], len(current_l)])
        rec.emit_table(
            "apriori_level",
            f"L{level}: found {len(current_l)} frequent {level}-itemset(s).",
            3,
            ["Level", "FrequentItemsets", "Count"],
            rows,
            active_cells=[[len(rows) - 1, 1]],
            comparisons=len(current_l) * n,
        )
        level += 1
        prev_set = set(current_l)
        candidates: set[tuple[str, ...]] = set()
        for i in range(len(current_l)):
            for j in range(i + 1, len(current_l)):
                a, b = current_l[i], current_l[j]
                if a[:-1] == b[:-1]:
                    cand = tuple(sorted(set(a) | set(b)))
                    # Prune if any (k-1)-subset not frequent
                    if all(tuple(cand[:m] + cand[m + 1 :]) in prev_set for m in range(len(cand))):
                        candidates.add(cand)

        next_l: list[tuple[str, ...]] = []
        for cand in sorted(candidates):
            cand_s = set(cand)
            cnt = sum(1 for b in basket_sets if cand_s.issubset(b))
            sup = cnt / n
            if sup + 1e-12 >= min_sup:
                next_l.append(cand)
                freq_supports[cand] = sup
        current_l = next_l

    if not rows:
        rec.emit_table("empty_l1", "No itemsets met minimum support.", 2, ["Level", "Count"], [[1, 0]])
    rules = _generate_rules(freq_supports, min_conf)
    return {
        "frequent_itemsets": [{"items": list(k), "support": _round_num(v, 4)} for k, v in sorted(freq_supports.items(), key=lambda kv: (len(kv[0]), kv[0]))],
        "rules": rules,
    }


def fp_growth(rec: Recorder, config: dict) -> dict:
    """True FP-Tree + Conditional Pattern Base recursive mining."""
    baskets = _extract_baskets(config)
    if not baskets:
        return _empty_ml_result(rec, "table")
    params = config["params"]
    min_sup = max(1e-6, min(1.0, float(params.get("min_support", 0.3))))
    min_conf = max(0.0, min(1.0, float(params.get("min_confidence", 0.6))))
    n = len(baskets)
    min_cnt = min_sup * n - 1e-9

    class FPNode:
        __slots__ = ("children", "count", "item", "link", "parent")

        def __init__(self, item: str | None, count: int, parent: FPNode | None):
            self.item = item
            self.count = count
            self.parent = parent
            self.children: dict[str, FPNode] = {}
            self.link: FPNode | None = None

    def build_tree(weighted_tx: list[tuple[list[str], int]]) -> tuple[FPNode | None, dict[str, tuple[int, FPNode | None]]]:
        counts: Counter = Counter()
        for items, w in weighted_tx:
            for it in items:
                counts[it] += w
        freq = {it: c for it, c in counts.items() if c >= min_cnt}
        if not freq:
            return None, {}
        header: dict[str, list] = {it: [c, None] for it, c in freq.items()}
        root = FPNode(None, 1, None)
        for items, w in weighted_tx:
            ordered = [it for it in sorted(items, key=lambda x: (-freq.get(x, 0), x)) if it in freq]
            cur = root
            for it in ordered:
                if it in cur.children:
                    cur.children[it].count += w
                else:
                    nxt = FPNode(it, w, cur)
                    cur.children[it] = nxt
                    if header[it][1] is None:
                        header[it][1] = nxt
                    else:
                        tail = header[it][1]
                        while tail.link is not None:
                            tail = tail.link
                        tail.link = nxt
                cur = cur.children[it]
        return root, {it: (vals[0], vals[1]) for it, vals in header.items()}

    freq_supports: dict[tuple[str, ...], float] = {}
    rows: list[list] = []

    def mine(header: dict[str, tuple[int, FPNode | None]], prefix: tuple[str, ...]) -> None:
        sorted_items = sorted(header.items(), key=lambda kv: (kv[1][0], kv[0]))
        for item, (cnt, head_node) in sorted_items:
            rec.step()
            new_pat = tuple(sorted((*prefix, item)))
            freq_supports[new_pat] = cnt / n
            rows.append([list(new_pat), cnt, round(cnt / n, 4)])
            # Build conditional pattern base
            cond_tx: list[tuple[list[str], int]] = []
            node = head_node
            while node is not None:
                path: list[str] = []
                p = node.parent
                while p is not None and p.item is not None:
                    path.append(p.item)
                    p = p.parent
                if path:
                    cond_tx.append((path, node.count))
                node = node.link
            _, cond_header = build_tree(cond_tx)
            if cond_header:
                mine(cond_header, new_pat)

    _, root_header = build_tree([(b, 1) for b in baskets])
    if len(root_header) > 20:
        raise ValueError(f"Too many frequent 1-items ({len(root_header)} > 20) for exhaustive FP-Growth tracing; increase min_support.")
    if root_header:
        mine(root_header, ())
        rec.emit_table(
            "fp_mine",
            f"FP-Growth mined {len(freq_supports)} frequent itemset(s) via conditional FP-trees.",
            4,
            ["Itemset", "Count", "Support"],
            rows[:25],
            active_cells=[[0, 0]] if rows else [],
            comparisons=len(rows),
        )
    else:
        rec.emit_table("empty_fp", "No items met minimum support.", 2, ["Itemset", "Count"], [])

    rules = _generate_rules(freq_supports, min_conf)
    return {
        "frequent_itemsets": [{"items": list(k), "support": _round_num(v, 4)} for k, v in sorted(freq_supports.items(), key=lambda kv: (len(kv[0]), kv[0]))],
        "rules": rules,
    }


def _td_gridworld(rec: Recorder, config: dict, *, off_policy: bool) -> dict:
    """4x4 Cliff-Walking GridWorld comparing off-policy Q-Learning vs on-policy SARSA."""
    params = config["params"]
    rng = random.Random(int(params.get("seed", 42)))
    episodes = max(10, min(400, int(params.get("episodes", 160))))
    alpha = min(1.0, max(0.05, float(params.get("alpha", 0.25))))
    gamma = min(0.99, max(0.1, float(params.get("gamma", 0.95))))
    epsilon = min(0.5, max(0.01, float(params.get("epsilon", 0.12))))

    rows_n, cols_n = 4, 4
    start = (3, 0)
    goal = (3, 3)
    cliff = {(3, 1), (3, 2)}
    actions = ((-1, 0), (0, 1), (1, 0), (0, -1))
    action_names = ("U", "R", "D", "L")
    Q = [[[0.0] * 4 for _ in range(cols_n)] for _ in range(rows_n)]

    def choose_action(state: tuple[int, int]) -> int:
        if rng.random() < epsilon:
            return rng.randrange(4)
        q_vals = Q[state[0]][state[1]]
        best_q = max(q_vals)
        best_acts = [a for a, q in enumerate(q_vals) if q == best_q]
        return best_acts[0]

    def step_env(state: tuple[int, int], act: int) -> tuple[tuple[int, int], float, bool]:
        dr, dc = actions[act]
        nr = max(0, min(rows_n - 1, state[0] + dr))
        nc = max(0, min(cols_n - 1, state[1] + dc))
        nxt = (nr, nc)
        if nxt in cliff:
            return start, -10.0, False
        if nxt == goal:
            return goal, 10.0, True
        return nxt, -0.1, False

    ep_rewards: list[float] = []
    table_rows: list[list] = []

    for ep in range(1, episodes + 1):
        rec.step()
        state = start
        act = choose_action(state)
        tot_r = 0.0
        for _ in range(40):
            nxt, reward, done = step_env(state, act)
            tot_r += reward
            nxt_act = choose_action(nxt)
            td_target = reward if done else (reward + gamma * (max(Q[nxt[0]][nxt[1]]) if off_policy else Q[nxt[0]][nxt[1]][nxt_act]))
            Q[state[0]][state[1]][act] += alpha * (td_target - Q[state[0]][state[1]][act])
            state = nxt
            act = nxt_act
            if done:
                break
        ep_rewards.append(_round_num(tot_r, 3))
        if ep in (1, 20, 50, 100, episodes):
            table_rows.append([ep, round(tot_r, 3), round(Q[start[0]][start[1]][0], 3), round(Q[start[0]][start[1]][1], 3)])
            rec.emit_table(
                "td_episode",
                f"{'Q-Learning' if off_policy else 'SARSA'} episode {ep}: return={tot_r:.2f}.",
                4,
                ["Episode", "Return", "Q(start,U)", "Q(start,R)"],
                table_rows[-20:],
                active_cells=[[min(len(table_rows), 20) - 1, 1]],
                writes=1,
            )

    policy = [
        [
            "G" if (r, c) == goal else ("C" if (r, c) in cliff else action_names[max(range(4), key=lambda a: Q[r][c][a])])
            for c in range(cols_n)
        ]
        for r in range(rows_n)
    ]
    # Rollout learned greedy policy from start
    greedy_path = [list(start)]
    cur = start
    reached_goal = False
    for _ in range(20):
        best_a = max(range(4), key=lambda a: Q[cur[0]][cur[1]][a])
        nxt, _, done = step_env(cur, best_a)
        greedy_path.append(list(nxt))
        cur = nxt
        if done:
            reached_goal = True
            break

    return {
        "algorithm_type": "off_policy" if off_policy else "on_policy",
        "episodes": episodes,
        "reached_goal": reached_goal,
        "greedy_path": greedy_path,
        "policy": policy,
        "episode_rewards": ep_rewards,
        "final_avg_reward": _round_num(sum(ep_rewards[-20:]) / min(20, len(ep_rewards)), 3),
    }


def q_learning(rec: Recorder, config: dict) -> dict:
    return _td_gridworld(rec, config, off_policy=True)


def sarsa_rl(rec: Recorder, config: dict) -> dict:
    return _td_gridworld(rec, config, off_policy=False)


# ---------------------------------------------------------------------------
# Catalog & Runners Registration (42 algorithms)
# ---------------------------------------------------------------------------

_DEFAULT_BINARY_2D = [
    [0.8, 1.0, 0], [1.2, 0.7, 0], [1.5, 1.3, 0], [0.5, 1.5, 0],
    [1.8, 0.9, 0], [1.1, 1.8, 0],
    [4.2, 4.5, 1], [4.8, 3.9, 1], [5.1, 4.6, 1], [3.9, 4.8, 1],
    [5.4, 4.1, 1], [4.5, 5.2, 1],
]

_DEFAULT_COUNTS_DATA = [
    [3, 2, 0, 0, "Sports"], [4, 1, 0, 1, "Sports"], [2, 3, 1, 0, "Sports"], [5, 2, 0, 0, "Sports"],
    [0, 1, 3, 2, "Tech"], [1, 0, 4, 3, "Tech"], [0, 0, 2, 4, "Tech"], [1, 1, 3, 3, "Tech"],
]

_DEFAULT_REG_SIMPLE = [[1, 3.1], [2, 4.9], [3, 7.2], [4, 8.8], [5, 11.1], [6, 12.9], [7, 15.2], [8, 16.8]]
_DEFAULT_REG_MULTI = [
    [1.0, 1.0, 4.0], [2.0, 1.0, 6.0], [1.0, 2.0, 1.0], [3.0, 1.0, 8.0],
    [2.0, 2.0, 3.0], [4.0, 1.0, 10.0], [3.0, 2.0, 5.0], [4.0, 3.0, 4.0],
]
_DEFAULT_REG_POLY = [[-3, 11.0], [-2, 7.0], [-1, 4.0], [0, 2.0], [1, 1.0], [2, 1.0], [3, 2.0], [4, 4.0]]
_DEFAULT_REG_COLLINEAR = [
    [1.0, 2.0, 5.1], [2.0, 4.0, 8.9], [3.0, 6.0, 13.1], [4.0, 8.0, 16.9],
    [5.0, 10.0, 21.0], [6.0, 12.0, 25.1],
]
_DEFAULT_REG_SPARSE = [
    [1.0, 0.2, 0.9, 3.1], [2.0, 0.8, 0.1, 6.0], [3.0, 0.1, 0.5, 9.1], [4.0, 0.6, 0.2, 11.9],
    [5.0, 0.3, 0.7, 15.0], [6.0, 0.9, 0.4, 18.1],
]
_DEFAULT_LWR_CURVE = [
    [0.0, 0.0], [0.5, 0.48], [1.0, 0.84], [1.5, 1.0], [2.0, 0.91],
    [2.5, 0.60], [3.0, 0.14], [3.5, -0.35], [4.0, -0.76],
]
_DEFAULT_PCA_DATA = [
    [1.0, 2.1, 0.5], [2.0, 3.9, 1.1], [3.0, 6.1, 1.4], [4.0, 8.0, 2.0],
    [5.0, 10.2, 2.6], [6.0, 11.9, 3.0],
]


def _ml(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    view: str = "table",
    input_mode: str = "dataset",
    defaults: dict | None = None,
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="ml",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=pseudocode,
        family="ml_suite",
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        tags=tags,
    )


ML_SUITE_CATALOG: dict[str, Algorithm] = {
    # Concept Learning (2)
    "find_s": _ml(
        "Find-S concept learning",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(d)",
        "Finds the maximally specific conjunctive hypothesis consistent with all positive training examples (defaults to Mitchell's EnjoySport).",
        (
            "initialize h = [Ø, ..., Ø]",
            "for each training example (x, label):",
            "    if positive:",
            "        generalize conflicting attributes in h toward x / ?",
            "    else: ignore negative example",
        ),
        defaults={"dataset": ENJOY_SPORT_DATASET},
        tags=("concept-learning", "jntua-lab", "enjoysport"),
    ),
    "candidate_elimination": _ml(
        "Candidate-Elimination version space",
        "O(n·d)",
        "O(n·|S|·|G|)",
        "O(n·2^d)",
        "O(|S| + |G|)",
        "Maintains specific boundary S and general boundary G of the version space consistent with positive and negative examples.",
        (
            "initialize S = {[Ø...Ø]}, G = {[?... ?]}",
            "for each training example (x, label):",
            "    if positive: prune G and minimally generalize S",
            "    else: prune S and minimally specialize G",
            "keep maximally specific S and maximally general G",
        ),
        defaults={"dataset": ENJOY_SPORT_DATASET},
        tags=("concept-learning", "version-space", "enjoysport"),
    ),
    # Decision Trees (3)
    "id3_decision_tree": _ml(
        "ID3 decision tree · Entropy/InfoGain",
        "O(n·d)",
        "O(n·d·depth)",
        "O(n·d²)",
        "O(nodes)",
        "Constructs a decision tree greedily maximizing Shannon information gain (defaults to Quinlan's PlayTennis dataset).",
        (
            "compute class entropy of current subset",
            "if pure or empty attributes: return leaf",
            "score each attribute by Information Gain",
            "split on highest-gain attribute and recurse",
        ),
        defaults={"dataset": PLAY_TENNIS_DATASET},
        tags=("decision-tree", "id3", "playtennis"),
    ),
    "c45_decision_tree": _ml(
        "C4.5 decision tree · Gain Ratio",
        "O(n·d)",
        "O(n·d·depth)",
        "O(n²·d)",
        "O(nodes)",
        "Normalizes information gain by SplitInfo (Gain Ratio) to avoid bias toward high-cardinality attributes and handles numeric thresholds.",
        (
            "compute parent entropy",
            "evaluate Gain(A) and SplitInfo(A) for each attribute",
            "pick attribute maximizing GainRatio = Gain / SplitInfo",
            "recurse on split partitions",
        ),
        defaults={"dataset": PLAY_TENNIS_DATASET},
        tags=("decision-tree", "c4.5", "gain-ratio"),
    ),
    "cart_tree": _ml(
        "CART decision tree · Gini Impurity",
        "O(n·d)",
        "O(n·d·depth)",
        "O(n²·d)",
        "O(nodes)",
        "Builds binary decision trees minimizing weighted Gini impurity over continuous thresholds and categorical values.",
        (
            "compute parent Gini impurity 1 - sum(p_c^2)",
            "if stopping criteria met: return majority leaf",
            "scan candidate binary splits maximizing Gini gain",
            "split left/right subsets and recurse",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"max_depth": 4}},
        tags=("decision-tree", "cart", "gini"),
    ),
    # Neural Networks & Optimizers (6)
    "perceptron_learning": _ml(
        "Perceptron learning rule",
        "O(n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Updates linear separating weights via Rosenblatt's rule w <- w + lr * (y - y_hat) * x until convergence or epoch limit.",
        (
            "standardize features and init weights = 0",
            "for epoch = 1..epochs:",
            "    for each (x, y): compute sign(w·x + b)",
            "    if misclassified: update w and b",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"lr": 0.2, "epochs": 30}},
        tags=("neural-network", "perceptron", "linear"),
    ),
    "ann_backpropagation": _ml(
        "ANN backpropagation · 2-layer MLP",
        "O(e·n·h)",
        "O(e·n·h·d)",
        "O(e·n·h·d)",
        "O(h·d)",
        "Trains a 2-layer sigmoid neural network with momentum backpropagation (solves non-linear XOR by default).",
        (
            "initialize seeded weights W1, W2",
            "forward pass: hidden = sigmoid(W1·x + b1), out = sigmoid(W2·h + b2)",
            "backward pass: propagate output and hidden error deltas",
            "update weights with momentum and log epoch MSE",
        ),
        input_mode="params",
        defaults={"params": {"X": [[0, 0], [0, 1], [1, 0], [1, 1]], "y": [0, 1, 1, 0], "hidden_units": 4, "lr": 1.5, "epochs": 500, "seed": 42}},
        tags=("neural-network", "backprop", "xor"),
    ),
    "gradient_descent": _ml(
        "Batch gradient descent",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Minimizes MSE loss by taking full-dataset gradient steps on standardized features for smooth monotonic convergence.",
        (
            "standardize X and initialize w = 0, b = 0",
            "for epoch = 1..epochs:",
            "    compute full-batch gradient and update w, b",
        ),
        input_mode="params",
        defaults={"params": {"X": [[1], [2], [3], [4], [5], [6]], "y": [3, 5, 7, 9, 11, 13], "lr": 0.15, "epochs": 60, "seed": 42}},
        tags=("optimization", "gradient-descent"),
    ),
    "sgd_optimizer": _ml(
        "Stochastic gradient descent (SGD)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Updates parameters per shuffled training sample using a seeded PRNG.",
        (
            "standardize X and initialize w = 0, b = 0",
            "for epoch = 1..epochs: shuffle sample indices",
            "    update w, b on single-sample gradient",
        ),
        input_mode="params",
        defaults={"params": {"X": [[1], [2], [3], [4], [5], [6]], "y": [3, 5, 7, 9, 11, 13], "lr": 0.08, "epochs": 60, "seed": 42}},
        tags=("optimization", "sgd", "seeded"),
    ),
    "mini_batch_gd": _ml(
        "Mini-batch gradient descent",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Balances variance and throughput by averaging gradients over seeded shuffled mini-batches.",
        (
            "standardize X and initialize w = 0, b = 0",
            "for epoch = 1..epochs: shuffle and slice batches",
            "    update w, b from mini-batch gradient",
        ),
        input_mode="params",
        defaults={"params": {"X": [[1], [2], [3], [4], [5], [6], [7], [8]], "y": [3, 5, 7, 9, 11, 13, 15, 17], "batch_size": 3, "lr": 0.08, "epochs": 60, "seed": 42}},
        tags=("optimization", "mini-batch", "seeded"),
    ),
    "mlp_classifier": _ml(
        "MLP classifier · tanh + softmax",
        "O(e·n·h)",
        "O(e·n·h·d)",
        "O(e·n·h·d)",
        "O(h·d)",
        "Multi-layer perceptron with tanh hidden activations and softmax cross-entropy loss supporting binary and multi-class datasets.",
        (
            "standardize features and map classes",
            "forward pass: tanh hidden layer -> softmax logits",
            "compute cross-entropy loss and gradients",
            "update weights over epochs",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"hidden_units": 6, "lr": 0.25, "epochs": 200, "seed": 42}},
        tags=("neural-network", "mlp", "classification"),
    ),
    # Bayesian (5)
    "naive_bayes": _ml(
        "Naive Bayes · Categorical Laplace",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(|C|·|V|)",
        "Categorical Naive Bayes classifier with Laplace smoothing in log-probability space.",
        (
            "estimate log class priors P(c)",
            "count conditional feature occurrences per class",
            "apply Laplace smoothing (count + alpha) / (N_c + alpha*|V|)",
            "classify via argmax log posterior",
        ),
        defaults={"dataset": PLAY_TENNIS_DATASET, "params": {"alpha": 1.0}},
        tags=("bayesian", "naive-bayes", "jntua-lab"),
    ),
    "gaussian_naive_bayes": _ml(
        "Gaussian Naive Bayes",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(|C|·d)",
        "Models continuous feature likelihoods per class as independent Gaussians with variance smoothing against zero-variance collapse.",
        (
            "compute per-class mean and smoothed variance",
            "for each sample and class:",
            "    sum Gaussian log-likelihoods + log prior",
            "predict class with maximum posterior",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"var_smoothing": 1e-9}},
        tags=("bayesian", "gaussian-nb"),
    ),
    "multinomial_naive_bayes": _ml(
        "Multinomial Naive Bayes",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(|C|·d)",
        "Models discrete word/event frequency vectors with Dirichlet-smoothed multinomial log likelihoods.",
        (
            "clamp counts >= 0 and sum counts per class",
            "compute smoothed log P(feature | class)",
            "score samples via dot(counts, log_probs) + log_prior",
            "predict highest-scoring class",
        ),
        defaults={"dataset": _DEFAULT_COUNTS_DATA, "params": {"alpha": 1.0}},
        tags=("bayesian", "multinomial-nb", "text"),
    ),
    "bernoulli_naive_bayes": _ml(
        "Bernoulli Naive Bayes",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(|C|·d)",
        "Binarizes features around a threshold and explicitly models both feature presence and absence probabilities.",
        (
            "binarize features (x > threshold)",
            "estimate smoothed P(x_j = 1 | c)",
            "sum presence and absence log-probabilities",
            "predict class maximizing log posterior",
        ),
        defaults={"dataset": _DEFAULT_COUNTS_DATA, "params": {"alpha": 1.0, "binarize": 0.0}},
        tags=("bayesian", "bernoulli-nb"),
    ),
    "bayesian_network_inference": _ml(
        "Bayesian network exact enumeration",
        "O(2^n)",
        "O(2^n)",
        "O(2^n)",
        "O(n)",
        "Computes exact conditional posteriors over ALARM (Burglary-Earthquake-Alarm) or Rain-Sprinkler DAGs using Enumeration-Ask.",
        (
            "build causal DAG and conditional probability tables",
            "fix evidence variables in joint assignment",
            "recursively enumerate hidden variables over CPT factors",
            "sum out hidden variables and normalize posterior",
            "report normalized P(query | evidence)",
        ),
        view="graph",
        input_mode="params",
        defaults={"params": {"preset": "alarm", "query": "Burglary", "evidence": {"JohnCalls": True, "MaryCalls": True}}},
        tags=("bayesian-network", "enumeration", "alarm"),
    ),
    # Clustering (7)
    "kmeans_clustering": _ml(
        "K-Means clustering",
        "O(i·n·k·d)",
        "O(i·n·k·d)",
        "O(i·n·k·d)",
        "O(n + k·d)",
        "Iteratively assigns points to nearest centroids and updates cluster means until SSE inertia stabilizes.",
        (
            "sample k initial centroids deterministically",
            "assign each point to nearest centroid",
            "recompute cluster means (guarding empty clusters)",
            "repeat until assignments converge",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"k": 3, "seed": 42}},
        tags=("clustering", "kmeans", "em-comparison"),
    ),
    "kmedoids_clustering": _ml(
        "K-Medoids clustering (PAM)",
        "O(k·n²)",
        "O(i·k·n²)",
        "O(i·k·n²)",
        "O(n)",
        "Selects actual representative dataset medoids minimizing Manhattan dissimilarity via iterative swap search.",
        (
            "choose k initial representative medoids",
            "assign points to nearest medoid",
            "test medoid/non-medoid swaps reducing total cost",
            "converge when no swap improves cost",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"k": 3, "seed": 42}},
        tags=("clustering", "kmedoids", "pam"),
    ),
    "agglomerative_clustering": _ml(
        "Agglomerative hierarchical clustering",
        "O(n²)",
        "O(n³)",
        "O(n³)",
        "O(n²)",
        "Bottom-up hierarchical clustering merging the closest cluster pair under single, complete, or average linkage down to k clusters.",
        (
            "start with n singleton clusters",
            "compute pairwise linkage distances",
            "merge closest cluster pair",
            "repeat until k clusters remain",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"k": 3, "linkage": "average"}},
        tags=("clustering", "hierarchical", "agglomerative"),
    ),
    "divisive_clustering": _ml(
        "Divisive hierarchical clustering",
        "O(k·n)",
        "O(k·n·d)",
        "O(k·n²)",
        "O(n)",
        "Top-down hierarchical clustering recursively bisecting the highest-SSE cluster until reaching k clusters.",
        (
            "start with all points in one cluster",
            "select cluster with highest internal SSE",
            "bisect cluster around farthest seed pair",
            "repeat until k clusters formed",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"k": 3}},
        tags=("clustering", "hierarchical", "divisive"),
    ),
    "em_gmm_clustering": _ml(
        "EM Gaussian Mixture Model (GMM)",
        "O(i·n·k·d)",
        "O(i·n·k·d)",
        "O(i·n·k·d)",
        "O(n·k)",
        "Fits soft probabilistic Gaussian clusters via E-step posterior responsibilities and M-step parameter updates, maximizing log-likelihood.",
        (
            "initialize k Gaussian means, variances, priors",
            "E-step: compute normalized soft responsibilities",
            "M-step: update weights, means, and regularized variances",
            "evaluate log-likelihood until convergence",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"k": 3, "max_iters": 25, "seed": 42}},
        tags=("clustering", "em", "gmm", "em-comparison"),
    ),
    "dbscan_clustering": _ml(
        "DBSCAN density clustering",
        "O(n log n)",
        "O(n²)",
        "O(n²)",
        "O(n)",
        "Discovers arbitrarily shaped dense clusters with eps-neighborhoods and min_samples while flagging outliers as noise (-1).",
        (
            "visit unvisited points and inspect eps-neighborhood",
            "if neighbors < min_samples: mark noise",
            "else start new cluster and expand density-reachable points",
            "repeat until all points labeled",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"eps": 1.2, "min_samples": 3}},
        tags=("clustering", "density", "dbscan"),
    ),
    "mean_shift_clustering": _ml(
        "Mean shift clustering",
        "O(i·n²)",
        "O(i·n²)",
        "O(i·n²)",
        "O(n)",
        "Non-parametric mode-seeking algorithm shifting points toward Gaussian kernel density peaks and merging close modes.",
        (
            "initialize shifted points at dataset positions",
            "compute Gaussian kernel weighted mean shift",
            "iterate shifts until movement < tolerance",
            "merge modes within bandwidth / 2 into clusters",
        ),
        defaults={"dataset": DEFAULT_CLUSTER_DATA, "params": {"bandwidth": 1.5}},
        tags=("clustering", "kernel", "mean-shift"),
    ),
    # Instance-Based & Regression (9)
    "knn_classifier": _ml(
        "k-Nearest Neighbors (k-NN)",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "Instance-based classifier predicting majority class among k closest training points by Euclidean distance.",
        (
            "store labeled training vectors",
            "compute Euclidean distance from query to training points",
            "select k nearest neighbors",
            "predict majority vote class",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"k": 3}},
        tags=("instance-based", "knn", "jntua-lab"),
    ),
    "weighted_knn": _ml(
        "Distance-weighted k-NN",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "O(n·d)",
        "Weights each of the k nearest neighbors by inverse distance 1 / (d + eps) so closer neighbors exert stronger influence.",
        (
            "compute distances to training points",
            "pick k closest neighbors",
            "accumulate votes weighted by 1 / (dist + eps)",
            "return highest-weight class",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"k": 3}},
        tags=("instance-based", "weighted-knn"),
    ),
    "locally_weighted_regression": _ml(
        "Locally weighted regression (LWR / LOESS)",
        "O(n·d²)",
        "O(q·n·d²)",
        "O(q·(n·d² + d³))",
        "O(d²)",
        "Fits local weighted normal equations (X^T W X + eps I) theta = X^T W y around each query using Gaussian or tricube kernels.",
        (
            "compute kernel weights w_i around query point",
            "assemble weighted matrix X^T W X and X^T W y",
            "solve regularized normal equations for local theta",
            "predict local linear estimate theta · q",
        ),
        defaults={"dataset": _DEFAULT_LWR_CURVE, "params": {"tau": 0.7, "kernel": "gaussian"}},
        tags=("nonparametric", "lwr", "jntua-lab"),
    ),
    "simple_linear_regression": _ml(
        "Simple linear regression · OLS",
        "O(n)",
        "O(n)",
        "O(n)",
        "O(1)",
        "Computes exact closed-form 1D ordinary least squares slope and intercept with zero-variance protection.",
        (
            "compute sample means x_bar, y_bar",
            "compute Sxx and Sxy",
            "slope = Sxy / Sxx (or 0 if Sxx == 0)",
            "intercept = y_bar - slope * x_bar",
        ),
        defaults={"dataset": _DEFAULT_REG_SIMPLE},
        tags=("regression", "ols", "linear"),
    ),
    "multiple_linear_regression": _ml(
        "Multiple linear regression",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(d²)",
        "Solves multivariate OLS normal equations via partial-pivoted Gaussian elimination with automatic singularity fallback.",
        (
            "standardize design matrix and prepend intercept",
            "accumulate normal equations X^T X and X^T y",
            "solve via partial-pivoted elimination",
            "map coefficients back and report MSE & R²",
        ),
        defaults={"dataset": _DEFAULT_REG_MULTI},
        tags=("regression", "ols", "multivariate"),
    ),
    "polynomial_regression": _ml(
        "Polynomial regression",
        "O(n·p² + p³)",
        "O(n·p² + p³)",
        "O(n·p² + p³)",
        "O(p²)",
        "Expands 1D feature x into polynomial basis [x, x², ..., x^d] and solves regularized OLS for smooth curve fitting.",
        (
            "construct degree-d polynomial Vandermonde features",
            "standardize polynomial basis columns",
            "solve normal equations for coefficients",
            "evaluate curve predictions, MSE, and R²",
        ),
        defaults={"dataset": _DEFAULT_REG_POLY, "params": {"degree": 2}},
        tags=("regression", "polynomial"),
    ),
    "ridge_regression": _ml(
        "Ridge regression (L2)",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(d²)",
        "Adds L2 penalty alpha * ||w||² (excluding intercept) to stabilize regression under multicollinear features.",
        (
            "standardize features and form X^T X",
            "add alpha to non-intercept diagonal entries",
            "solve stabilized system for weights",
            "report weights, MSE, and R²",
        ),
        defaults={"dataset": _DEFAULT_REG_COLLINEAR, "params": {"alpha": 1.0}},
        tags=("regression", "ridge", "regularization"),
    ),
    "lasso_regression": _ml(
        "Lasso regression (L1 coordinate descent)",
        "O(i·n·d)",
        "O(i·n·d)",
        "O(i·n·d)",
        "O(d)",
        "Solves L1-regularized linear regression via cyclic coordinate descent and soft-thresholding to induce sparse feature weights.",
        (
            "standardize X and center y",
            "for each iteration and feature j:",
            "    compute partial residual correlation rho_j",
            "    apply soft-thresholding S(rho_j, alpha)",
        ),
        defaults={"dataset": _DEFAULT_REG_SPARSE, "params": {"alpha": 0.5, "max_iters": 100}},
        tags=("regression", "lasso", "sparse"),
    ),
    "logistic_regression": _ml(
        "Logistic regression · BCE",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Optimizes binary cross-entropy loss via gradient descent with overflow-clamped sigmoid activations.",
        (
            "standardize features and init w = 0, b = 0",
            "compute clamped sigmoid probabilities p = σ(w·x + b)",
            "evaluate binary cross-entropy loss",
            "update w, b along negative gradient",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"lr": 0.4, "epochs": 150}},
        tags=("classification", "logistic-regression"),
    ),
    # SVM, Ensemble, Dim Reduction, Association, RL (10)
    "linear_svm_hinge": _ml(
        "Linear SVM · Hinge loss",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(e·n·d)",
        "O(d)",
        "Optimizes soft-margin SVM objective 0.5*lambda*||w||² + mean(max(0, 1 - y*(w·x + b))) via subgradient descent.",
        (
            "map labels to {-1, +1} and standardize X",
            "compute margin y_i * (w·x_i + b)",
            "accumulate L2 + hinge subgradients",
            "update weights and report margin width 2/||w||",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"lambda": 0.01, "lr": 0.1, "epochs": 150}},
        tags=("svm", "hinge-loss", "classification"),
    ),
    "random_forest_bagging": _ml(
        "Random forest · bagging + feature subset",
        "O(T·n·m)",
        "O(T·n·m·log n)",
        "O(T·n²·m)",
        "O(T·nodes)",
        "Trains an ensemble of Gini CART trees over seeded bootstrap samples and random sqrt(d) feature subsets, predicting by majority vote.",
        (
            "for tree t = 1..n_estimators:",
            "    draw bootstrap sample of size n",
            "    train CART tree sampling mtry features per split",
            "aggregate predictions via majority vote",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"n_estimators": 7, "max_depth": 4, "seed": 42}},
        tags=("ensemble", "random-forest", "bagging"),
    ),
    "adaboost": _ml(
        "AdaBoost · weighted decision stumps",
        "O(T·n·d)",
        "O(T·n²·d)",
        "O(T·n²·d)",
        "O(n + T)",
        "Sequentially trains weighted decision stumps emphasizing previously misclassified samples with weight updates exp(-alpha * y * h(x)).",
        (
            "initialize uniform sample weights 1/n",
            "find decision stump minimizing weighted error",
            "compute stump weight alpha = 0.5 * ln((1 - err)/err)",
            "reweight samples and combine stump predictions",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D, "params": {"n_estimators": 10}},
        tags=("ensemble", "boosting", "adaboost"),
    ),
    "gradient_boosting_stumps": _ml(
        "Gradient boosting · regression/log-odds stumps",
        "O(T·n·d)",
        "O(T·n²·d)",
        "O(T·n²·d)",
        "O(n + T)",
        "Fits sequential depth-1 decision stumps to negative loss gradients (residuals), reducing training loss monotonically.",
        (
            "initialize F_0 to mean (or log-odds)",
            "for round m = 1..n_estimators:",
            "    compute negative gradient pseudo-residuals",
            "    fit stump to residuals and update F += lr * stump",
        ),
        defaults={"dataset": _DEFAULT_REG_POLY, "params": {"task": "regression", "n_estimators": 15, "lr": 0.3}},
        tags=("ensemble", "gradient-boosting"),
    ),
    "pca_power_iteration": _ml(
        "PCA · power iteration & deflation",
        "O(k·d²)",
        "O(k·i·d²)",
        "O(k·i·d²)",
        "O(d²)",
        "Extracts top principal components from the sample covariance matrix via power iteration and Hotelling deflation.",
        (
            "center features and compute sample covariance C",
            "for component k = 1..n_components:",
            "    run power iteration v <- C·v / ||C·v||",
            "    record eigenvalue & deflate C <- C - eig * v·v^T",
        ),
        defaults={"dataset": _DEFAULT_PCA_DATA, "params": {"n_components": 2}},
        tags=("dimensionality-reduction", "pca", "eigen"),
    ),
    "lda_fisher": _ml(
        "Fisher's Linear Discriminant Analysis (LDA)",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(n·d² + d³)",
        "O(d²)",
        "Maximizes between-class separation relative to pooled within-class scatter S_W via regularized linear projection.",
        (
            "compute class means and pooled within-class scatter S_W",
            "solve regularized (S_W + eps·I)·w = mu_1 - mu_0",
            "normalize discriminant axis w",
            "classify samples by nearest projected class centroid",
        ),
        defaults={"dataset": _DEFAULT_BINARY_2D},
        tags=("dimensionality-reduction", "lda", "classification"),
    ),
    "apriori_association": _ml(
        "Apriori frequent itemset & rule mining",
        "O(n·|L|)",
        "O(2^|I|)",
        "O(2^|I|)",
        "O(|C|)",
        "Generates level-wise frequent itemsets L_k using downward-closure pruning and derives support/confidence/lift rules.",
        (
            "scan baskets to build frequent 1-itemsets L1",
            "join L_{k-1} and prune candidates with infrequent subsets",
            "count support in baskets to form L_k",
            "extract rules meeting min_confidence",
        ),
        defaults={"dataset": DEFAULT_TRANSACTIONS, "params": {"min_support": 0.3, "min_confidence": 0.6}},
        tags=("association-rules", "apriori", "market-basket"),
    ),
    "fp_growth": _ml(
        "FP-Growth · conditional FP-tree mining",
        "O(n·|I|)",
        "O(n·|I|)",
        "O(2^|I|)",
        "O(tree)",
        "Compresses baskets into a frequency-ordered FP-tree with header links and mines conditional FP-trees without candidate generation.",
        (
            "count item frequencies and sort transactions descending",
            "insert baskets into compressed FP-tree with node links",
            "extract conditional pattern bases per header item",
            "recursively mine conditional FP-trees",
        ),
        defaults={"dataset": DEFAULT_TRANSACTIONS, "params": {"min_support": 0.3, "min_confidence": 0.6}},
        tags=("association-rules", "fp-growth", "tree"),
    ),
    "q_learning": _ml(
        "Q-Learning · off-policy TD control",
        "O(E·T)",
        "O(E·T)",
        "O(E·T)",
        "O(|S|·|A|)",
        "Learns optimal action-value table Q(s, a) off-policy using max_a' Q(s', a') on a 4x4 cliff-walking GridWorld.",
        (
            "initialize Q(s, a) = 0",
            "for each episode: start at (3,0)",
            "    pick epsilon-greedy action; observe r, s'",
            "    Q(s,a) += alpha * (r + gamma * max Q(s',a') - Q(s,a))",
        ),
        input_mode="params",
        defaults={"params": {"episodes": 160, "alpha": 0.25, "gamma": 0.95, "epsilon": 0.12, "seed": 42}},
        tags=("reinforcement-learning", "q-learning", "off-policy"),
    ),
    "sarsa_rl": _ml(
        "SARSA · on-policy TD control",
        "O(E·T)",
        "O(E·T)",
        "O(E·T)",
        "O(|S|·|A|)",
        "Learns action-value table Q(s, a) on-policy using the actual epsilon-greedy next action a', favoring safer cliff-avoidance paths.",
        (
            "initialize Q(s, a) = 0",
            "for each episode: pick initial a at s",
            "    step to s', r and choose epsilon-greedy a'",
            "    Q(s,a) += alpha * (r + gamma * Q(s',a') - Q(s,a))",
        ),
        input_mode="params",
        defaults={"params": {"episodes": 160, "alpha": 0.25, "gamma": 0.95, "epsilon": 0.12, "seed": 42}},
        tags=("reinforcement-learning", "sarsa", "on-policy"),
    ),
}

ML_SUITE_RUNNERS: dict[str, Callable] = {
    "find_s": find_s,
    "candidate_elimination": candidate_elimination,
    "id3_decision_tree": id3_decision_tree,
    "c45_decision_tree": c45_decision_tree,
    "cart_tree": cart_tree,
    "perceptron_learning": perceptron_learning,
    "ann_backpropagation": ann_backpropagation,
    "gradient_descent": gradient_descent,
    "sgd_optimizer": sgd_optimizer,
    "mini_batch_gd": mini_batch_gd,
    "mlp_classifier": mlp_classifier,
    "naive_bayes": naive_bayes,
    "gaussian_naive_bayes": gaussian_naive_bayes,
    "multinomial_naive_bayes": multinomial_naive_bayes,
    "bernoulli_naive_bayes": bernoulli_naive_bayes,
    "bayesian_network_inference": bayesian_network_inference,
    "kmeans_clustering": kmeans_clustering,
    "kmedoids_clustering": kmedoids_clustering,
    "agglomerative_clustering": agglomerative_clustering,
    "divisive_clustering": divisive_clustering,
    "em_gmm_clustering": em_gmm_clustering,
    "dbscan_clustering": dbscan_clustering,
    "mean_shift_clustering": mean_shift_clustering,
    "knn_classifier": knn_classifier,
    "weighted_knn": weighted_knn,
    "locally_weighted_regression": locally_weighted_regression,
    "simple_linear_regression": simple_linear_regression,
    "multiple_linear_regression": multiple_linear_regression,
    "polynomial_regression": polynomial_regression,
    "ridge_regression": ridge_regression,
    "lasso_regression": lasso_regression,
    "logistic_regression": logistic_regression,
    "linear_svm_hinge": linear_svm_hinge,
    "random_forest_bagging": random_forest_bagging,
    "adaboost": adaboost,
    "gradient_boosting_stumps": gradient_boosting_stumps,
    "pca_power_iteration": pca_power_iteration,
    "lda_fisher": lda_fisher,
    "apriori_association": apriori_association,
    "fp_growth": fp_growth,
    "q_learning": q_learning,
    "sarsa_rl": sarsa_rl,
}
