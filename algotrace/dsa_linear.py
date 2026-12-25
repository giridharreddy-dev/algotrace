"""Linear DSA algorithms: sorting, searching, arrays, linked lists, stacks, and queues.

Pure Python standard library only for full CLI and Pyodide compatibility.
Exports DSA_LINEAR_CATALOG and DSA_LINEAR_RUNNERS.
"""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Callable

from .core import MAX_ITEMS, Algorithm, Recorder

# ---------------------------------------------------------------------------
# Internal helpers (strictly bounded and JSON-safe)
# ---------------------------------------------------------------------------


def _int_list_param(params: dict, key: str, default: list[int]) -> list[int]:
    raw = params.get(key)
    if not isinstance(raw, list):
        return list(default)
    out: list[int] = []
    for item in raw[:MAX_ITEMS]:
        if type(item) is int:
            out.append(item)
    return out


def _ops_param(params: dict, key: str, default: list[list]) -> list[list]:
    raw = params.get(key)
    if not isinstance(raw, list):
        return [list(op) for op in default]
    out: list[list] = []
    for op in raw[:MAX_ITEMS]:
        if isinstance(op, (list, tuple)) and op:
            out.append(list(op))
    return out


def _pos_int_param(params: dict, key: str, default: int) -> int:
    val = params.get(key)
    return val if type(val) is int else default


def _str_param(params: dict, key: str, default: str) -> str:
    val = params.get(key)
    return val if isinstance(val, str) else default


class _SLLNode:
    __slots__ = ("next", "val")

    def __init__(self, val: int):
        self.val = val
        self.next: _SLLNode | None = None


class _DLLNode:
    __slots__ = ("key", "next", "prev", "val")

    def __init__(self, val: int, key: int = 0):
        self.key = key
        self.val = val
        self.prev: _DLLNode | None = None
        self.next: _DLLNode | None = None


def _build_sll(values: list[int]) -> list[_SLLNode]:
    nodes = [_SLLNode(v) for v in values]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    return nodes


def _build_dll(values: list[int]) -> list[_DLLNode]:
    nodes = [_DLLNode(v) for v in values]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
        nodes[i + 1].prev = nodes[i]
    return nodes


def _serialize_sll(head: _SLLNode | None, limit: int = MAX_ITEMS * 2 + 2) -> tuple[list[int], dict[int, int]]:
    items: list[int] = []
    idx_map: dict[int, int] = {}
    curr = head
    steps = 0
    while curr is not None and id(curr) not in idx_map and steps < limit:
        idx_map[id(curr)] = len(items)
        items.append(curr.val)
        curr = curr.next
        steps += 1
    return items, idx_map


def _serialize_dll(head: _DLLNode | None) -> tuple[list[int], dict[int, int]]:
    items: list[int] = []
    idx_map: dict[int, int] = {}
    curr = head
    steps = 0
    while curr is not None and id(curr) not in idx_map and steps < MAX_ITEMS:
        idx_map[id(curr)] = len(items)
        items.append(curr.val)
        curr = curr.next
        steps += 1
    return items, idx_map


# ---------------------------------------------------------------------------
# 1. Sorting (category="sort", view="array", input_mode="array")
# ---------------------------------------------------------------------------


def cycle_sort(rec: Recorder, _):
    n = len(rec.values)
    for cycle_start in range(n - 1):
        rec.step()
        item = rec.values[cycle_start]
        pos = cycle_start
        for i in range(cycle_start + 1, n):
            if rec.compare(rec.values[i], item, (i, cycle_start), 3) < 0:
                pos += 1
        if pos == cycle_start:
            continue
        while rec.compare(item, rec.values[pos], (pos,), 5) == 0:
            pos += 1
        displaced = rec.values[pos]
        rec.write(pos, item, 6)
        item = displaced
        while pos != cycle_start:
            rec.step()
            pos = cycle_start
            for i in range(cycle_start + 1, n):
                if rec.compare(rec.values[i], item, (i,), 8) < 0:
                    pos += 1
            while rec.compare(item, rec.values[pos], (pos,), 9) == 0:
                pos += 1
            displaced = rec.values[pos]
            rec.write(pos, item, 10)
            item = displaced
    return rec.values.copy()


class _TreeSortNode:
    __slots__ = ("count", "left", "right", "val")

    def __init__(self, val: int):
        self.val = val
        self.count = 1
        self.left: _TreeSortNode | None = None
        self.right: _TreeSortNode | None = None


def tree_sort(rec: Recorder, _):
    if not rec.values:
        return []
    root: _TreeSortNode | None = None
    for idx, val in enumerate(rec.values):
        rec.step()
        if root is None:
            root = _TreeSortNode(val)
            rec.event("insert", f"Create BST root {val}.", 2, (idx,))
            continue
        curr = root
        while True:
            rel = rec.compare(val, curr.val, (idx,), 3)
            if rel == 0:
                curr.count += 1
                break
            if rel < 0:
                if curr.left is None:
                    curr.left = _TreeSortNode(val)
                    break
                curr = curr.left
            else:
                if curr.right is None:
                    curr.right = _TreeSortNode(val)
                    break
                curr = curr.right

    stack: list[_TreeSortNode] = []
    curr = root
    write_idx = 0
    while curr is not None or stack:
        rec.step()
        while curr is not None:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        for _ in range(curr.count):
            rec.write(write_idx, curr.val, 6)
            write_idx += 1
        curr = curr.right
    return rec.values.copy()


def pigeonhole(rec: Recorder, _):
    if not rec.values:
        return []
    low = high = rec.values[0]
    for i, val in enumerate(rec.values[1:], 1):
        if rec.compare(val, low, (i,), 1) < 0:
            low = val
        if rec.compare(val, high, (i,), 1) > 0:
            high = val
    size = high - low + 1
    holes: list[list[int]] = [[] for _ in range(size)]
    for i, val in enumerate(rec.values):
        rec.step()
        hole_idx = val - low
        holes[hole_idx].append(val)
        rec.event(
            "distribute",
            f"Place {val} into pigeonhole {hole_idx}.",
            3,
            (i,),
            state={"hole": hole_idx, "range_size": size},
        )
    idx = 0
    for hole in holes:
        for val in hole:
            rec.write(idx, val, 5)
            idx += 1
    return rec.values.copy()


def _tim_min_run(n: int) -> int:
    r = 0
    while n >= 8:
        r |= n & 1
        n >>= 1
    return n + r


def tim_sort(rec: Recorder, _):
    n = len(rec.values)
    if n <= 1:
        return rec.values.copy()
    min_run = _tim_min_run(n)

    def insertion_range(left: int, right: int, start_from: int) -> None:
        for i in range(start_from, right + 1):
            key = rec.values[i]
            j = i - 1
            while j >= left and rec.compare(rec.values[j], key, (j,), 4) > 0:
                rec.write(j + 1, rec.values[j], 4)
                j -= 1
            rec.write(j + 1, key, 4)

    def merge_runs(start1: int, len1: int, len2: int) -> None:
        left = rec.values[start1 : start1 + len1]
        right = rec.values[start1 + len1 : start1 + len1 + len2]
        i = j = 0
        k = start1
        while i < len1 and j < len2:
            if rec.compare(left[i], right[j], (), 7) <= 0:
                rec.write(k, left[i], 7)
                i += 1
            else:
                rec.write(k, right[j], 7)
                j += 1
            k += 1
        while i < len1:
            rec.write(k, left[i], 7)
            i += 1
            k += 1
        while j < len2:
            rec.write(k, right[j], 7)
            j += 1
            k += 1

    runs: list[tuple[int, int]] = []
    pos = 0
    while pos < n:
        rec.step()
        run_end = pos + 1
        if run_end < n:
            if rec.compare(rec.values[run_end], rec.values[pos], (run_end, pos), 2) < 0:
                while run_end + 1 < n and rec.compare(rec.values[run_end + 1], rec.values[run_end], (run_end + 1, run_end), 2) < 0:
                    run_end += 1
                run_end += 1
                lo, hi = pos, run_end - 1
                while lo < hi:
                    rec.swap(lo, hi, 3)
                    lo += 1
                    hi -= 1
                rec.event(
                    "run",
                    f"Reversed strictly decreasing run [{pos}, {run_end}) so all equal-key order stays non-descending.",
                    3,
                    (),
                    [pos, run_end - 1],
                )
            else:
                while run_end + 1 < n and rec.compare(rec.values[run_end + 1], rec.values[run_end], (run_end + 1, run_end), 2) >= 0:
                    run_end += 1
                run_end += 1
        forced_end = min(n, pos + min_run)
        if forced_end > run_end:
            rec.event("extend", f"Extend short run to min_run={min_run} using binary/insertion pass because larger runs reduce merge cost.", 4, (), [pos, forced_end - 1])
            insertion_range(pos, forced_end - 1, run_end)
            run_end = forced_end
        runs.append((pos, run_end - pos))
        pos = run_end

        while len(runs) > 1:
            m = len(runs)
            if (m >= 3 and runs[-3][1] <= runs[-2][1] + runs[-1][1]) or (
                m >= 4 and runs[-4][1] <= runs[-3][1] + runs[-2][1]
            ):
                idx = m - 3 if runs[-3][1] < runs[-1][1] else m - 2
                s1, l1 = runs[idx]
                _, l2 = runs[idx + 1]
                rec.event("merge", f"Merge runs [{s1}..{s1 + l1}) and [{s1 + l1}..{s1 + l1 + l2}) because run-stack invariant failed.", 7, (), [s1, s1 + l1 + l2 - 1])
                merge_runs(s1, l1, l2)
                runs[idx] = (s1, l1 + l2)
                runs.pop(idx + 1)
            elif runs[-2][1] <= runs[-1][1]:
                s1, l1 = runs[-2]
                _, l2 = runs[-1]
                rec.event("merge", f"Merge runs [{s1}..{s1 + l1}) and [{s1 + l1}..{s1 + l1 + l2}) because earlier run is shorter than later run.", 7, (), [s1, s1 + l1 + l2 - 1])
                merge_runs(s1, l1, l2)
                runs[-2] = (s1, l1 + l2)
                runs.pop()
            else:
                break

    while len(runs) > 1:
        rec.step()
        s1, l1 = runs[-2]
        _, l2 = runs[-1]
        rec.event("merge", f"Final collapse merge of remaining runs [{s1}..{s1 + l1}) + [{s1 + l1}..{s1 + l1 + l2}).", 7, (), [s1, s1 + l1 + l2 - 1])
        merge_runs(s1, l1, l2)
        runs[-2] = (s1, l1 + l2)
        runs.pop()

    return rec.values.copy()


def intro_sort(rec: Recorder, _):
    n = len(rec.values)
    if n <= 1:
        return rec.values.copy()

    def insertion_range(low: int, high: int) -> None:
        for i in range(low + 1, high + 1):
            key = rec.values[i]
            j = i - 1
            while j >= low and rec.compare(rec.values[j], key, (j,), 2) > 0:
                rec.write(j + 1, rec.values[j], 2)
                j -= 1
            rec.write(j + 1, key, 2)

    def heap_range(low: int, high: int) -> None:
        length = high - low + 1

        def sift(root: int, end: int) -> None:
            while 2 * root + 1 < end:
                child = 2 * root + 1
                if child + 1 < end and rec.compare(
                    rec.values[low + child], rec.values[low + child + 1], (low + child, low + child + 1), 4
                ) < 0:
                    child += 1
                if rec.compare(rec.values[low + root], rec.values[low + child], (low + root, low + child), 4) >= 0:
                    break
                rec.swap(low + root, low + child, 4)
                root = child

        for root in range(length // 2 - 1, -1, -1):
            sift(root, length)
        for end in range(length - 1, 0, -1):
            rec.swap(low, low + end, 4)
            sift(0, end)

    def median_of_three(low: int, high: int) -> int:
        mid = (low + high) // 2
        if rec.compare(rec.values[low], rec.values[mid], (low, mid), 5) > 0:
            rec.swap(low, mid, 5)
        if rec.compare(rec.values[low], rec.values[high], (low, high), 5) > 0:
            rec.swap(low, high, 5)
        if rec.compare(rec.values[mid], rec.values[high], (mid, high), 5) > 0:
            rec.swap(mid, high, 5)
        rec.swap(mid, high, 5)
        return rec.values[high]

    def visit(low: int, high: int, depth: int) -> None:
        while low < high:
            rec.step()
            if high - low + 1 <= 4:
                rec.event("fallback", f"Use insertion sort on small slice [{low}, {high}] because overhead is lower than recursion.", 2, (), [low, high])
                insertion_range(low, high)
                return
            if depth == 0:
                rec.event("fallback", f"Switch slice [{low}, {high}] to heapsort because recursion limit hit 0, preventing O(n²) worst case.", 4, (), [low, high])
                heap_range(low, high)
                return
            pivot = median_of_three(low, high)
            rec.event("pivot", f"Picked median-of-three pivot {pivot} for [{low}, {high}] to avoid skewed partitions.", 5, (high,), [low, high])
            boundary = low
            for i in range(low, high):
                if rec.compare(rec.values[i], pivot, (i, high), 6) <= 0:
                    if i != boundary:
                        rec.swap(i, boundary, 6)
                    boundary += 1
            if boundary != high:
                rec.swap(boundary, high, 6)
            if boundary - low < high - boundary:
                visit(low, boundary - 1, depth - 1)
                low = boundary + 1
            else:
                visit(boundary + 1, high, depth - 1)
                high = boundary - 1
            depth -= 1

    visit(0, n - 1, 2 * n.bit_length())
    return rec.values.copy()


def bitonic_sort(rec: Recorder, _):
    n = len(rec.values)
    if n <= 1:
        return rec.values.copy()

    def compare_swap(i: int, j: int, ascending: bool) -> None:
        cmp = rec.compare(rec.values[i], rec.values[j], (i, j), 5)
        if (ascending and cmp > 0) or (not ascending and cmp < 0):
            rec.swap(i, j, 6)

    def merge(low: int, count: int, ascending: bool) -> None:
        if count <= 1:
            return
        k = 1 << ((count - 1).bit_length() - 1)
        for i in range(low, low + count - k):
            compare_swap(i, i + k, ascending)
        merge(low, k, ascending)
        merge(low + k, count - k, ascending)

    def sort(low: int, count: int, ascending: bool) -> None:
        if count <= 1:
            return
        rec.step()
        m = count // 2
        sort(low, m, not ascending)
        sort(low + m, count - m, ascending)
        merge(low, count, ascending)

    sort(0, n, True)
    return rec.values.copy()


def strand_sort(rec: Recorder, _):
    if len(rec.values) <= 1:
        return rec.values.copy()
    remaining = rec.values.copy()
    sorted_out: list[int] = []
    while remaining:
        rec.step()
        strand = [remaining.pop(0)]
        next_remaining: list[int] = []
        for val in remaining:
            if rec.compare(val, strand[-1], (), 3) >= 0:
                strand.append(val)
            else:
                next_remaining.append(val)
        remaining = next_remaining

        merged: list[int] = []
        i = j = 0
        while i < len(sorted_out) and j < len(strand):
            if rec.compare(sorted_out[i], strand[j], (), 5) <= 0:
                merged.append(sorted_out[i])
                i += 1
            else:
                merged.append(strand[j])
                j += 1
        merged.extend(sorted_out[i:])
        merged.extend(strand[j:])
        sorted_out = merged

        snapshot = sorted_out + remaining
        for idx, val in enumerate(snapshot):
            if rec.values[idx] != val:
                rec.write(idx, val, 6)
        rec.event(
            "strand",
            f"Merged strand of {len(strand)} item(s); {len(sorted_out)} sorted.",
            6,
            (),
            [0, len(sorted_out) - 1],
            state={"strand": strand, "sorted_prefix_len": len(sorted_out)},
        )
    return rec.values.copy()


def pancake_sort(rec: Recorder, _):
    def flip(end: int, line: int) -> None:
        lo, hi = 0, end
        while lo < hi:
            rec.swap(lo, hi, line)
            lo += 1
            hi -= 1

    for size in range(len(rec.values), 1, -1):
        rec.step()
        max_idx = 0
        for i in range(1, size):
            if rec.compare(rec.values[i], rec.values[max_idx], (i, max_idx), 2) > 0:
                max_idx = i
        if max_idx != size - 1:
            if max_idx > 0:
                rec.event("flip", f"Flip prefix [0, {max_idx}] so largest unsorted value {rec.values[max_idx]} moves to front.", 4, (max_idx,), [0, max_idx])
                flip(max_idx, 4)
            rec.event("flip", f"Flip [0, {size - 1}] to place maximum at its settled tail slot {size - 1}.", 5, (size - 1,), [0, size - 1])
            flip(size - 1, 5)
    return rec.values.copy()


# ---------------------------------------------------------------------------
# 2. Searching (category="search", input_mode="array")
# ---------------------------------------------------------------------------


def recursive_binary(rec: Recorder, target: int):
    def visit(low: int, high: int) -> int:
        rec.step()
        if low > high:
            return -1
        mid = (low + high) // 2
        rec.event("window", f"Check midpoint {mid} in [{low}, {high}].", 2, (mid,), [low, high])
        rel = rec.compare(rec.values[mid], target, (mid,), 3)
        if rel == 0:
            rec.event("found", f"Match at index {mid}.", 4, (mid,))
            return mid
        if rel < 0:
            return visit(mid + 1, high)
        return visit(low, mid - 1)

    return visit(0, len(rec.values) - 1)


def iterative_binary(rec: Recorder, target: int):
    low, high = 0, len(rec.values) - 1
    while low <= high:
        rec.step()
        mid = (low + high) // 2
        rec.event("window", f"Probe index {mid} in [{low}, {high}].", 3, (mid,), [low, high])
        rel = rec.compare(rec.values[mid], target, (mid,), 4)
        if rel == 0:
            rec.event("found", f"Match at index {mid}.", 5, (mid,))
            return mid
        if rel < 0:
            low = mid + 1
        else:
            high = mid - 1
    return -1


def lower_bound_search(rec: Recorder, target: int):
    n = len(rec.values)
    low, high = 0, n
    while low < high:
        rec.step()
        mid = (low + high) // 2
        rec.event(
            "window",
            f"Lower bound probe at index {mid} in [{low}, {high}).",
            3,
            (mid,),
            [low, high - 1],
            state={"low": low, "high": high, "mid": mid},
        )
        if rec.compare(rec.values[mid], target, (mid,), 4) < 0:
            low = mid + 1
        else:
            high = mid
    if low < n and rec.compare(rec.values[low], target, (low,), 6) == 0:
        rec.event("found", f"Lower bound matches target at index {low}.", 6, (low,), state={"lower_bound_index": low})
        return low
    rec.event(
        "miss",
        f"Target absent; lower bound insertion index is {low}.",
        7,
        (),
        state={"lower_bound_index": low},
    )
    return -1


def upper_bound_search(rec: Recorder, target: int):
    n = len(rec.values)
    low, high = 0, n
    while low < high:
        rec.step()
        mid = (low + high) // 2
        rec.event(
            "window",
            f"Upper bound probe at index {mid} in [{low}, {high}).",
            3,
            (mid,),
            [low, high - 1],
            state={"low": low, "high": high, "mid": mid},
        )
        if rec.compare(rec.values[mid], target, (mid,), 4) <= 0:
            low = mid + 1
        else:
            high = mid
    if low > 0 and rec.compare(rec.values[low - 1], target, (low - 1,), 6) == 0:
        rec.event(
            "found",
            f"Upper bound {low}; last match at index {low - 1}.",
            6,
            (low - 1,),
            state={"upper_bound_index": low, "match_index": low - 1},
        )
        return low - 1
    rec.event(
        "miss",
        f"Target absent; upper bound insertion index is {low}.",
        7,
        (),
        state={"upper_bound_index": low},
    )
    return -1


def hash_search(rec: Recorder, target: int):
    bucket_count = 7
    buckets: list[list[tuple[int, int]]] = [[] for _ in range(bucket_count)]

    def render_buckets() -> list[dict]:
        return [
            {
                "label": f"B{b}: " + (", ".join(f"{v}@{idx}" for v, idx in chain) if chain else "∅"),
                "bucket": b,
                "entries": [[v, idx] for v, idx in chain],
            }
            for b, chain in enumerate(buckets)
        ]

    for idx, val in enumerate(rec.values):
        rec.step()
        b = val % bucket_count
        inserted = all(existing != val for existing, _ in buckets[b])
        if inserted:
            buckets[b].append((val, idx))
        if len(rec.events) < rec.limit:
            rec.emit_structure(
                "insert" if inserted else "skip_duplicate",
                f"Hash {val}@{idx} into bucket {b}." if inserted else f"Skip duplicate {val}@{idx}; {val} is already chained in bucket {b}.",
                2,
                "hash_table",
                render_buckets(),
                pointers={"target": target, "bucket": b},
                active_indices=[b],
            )

    target_bucket = target % bucket_count
    chain = buckets[target_bucket]
    rec.emit_structure(
        "probe",
        f"Probe bucket {target_bucket} for {target}.",
        4,
        "hash_table",
        render_buckets(),
        pointers={"bucket": target_bucket},
        active_indices=[target_bucket],
        extra={"target": target},
    )
    for val, idx in chain:
        rec.step()
        if val == target:
            rec.emit_structure(
                "found",
                f"Found {target} at array index {idx} in bucket {target_bucket}.",
                5,
                "hash_table",
                render_buckets(),
                pointers={"bucket": target_bucket},
                active_indices=[target_bucket],
                extra={"target": target, "found_index": idx},
                comparisons=1,
            )
            return idx
        rec.emit_structure(
            "compare",
            f"Skip {val}@{idx} != {target} in bucket {target_bucket}.",
            5,
            "hash_table",
            render_buckets(),
            pointers={"bucket": target_bucket},
            active_indices=[target_bucket],
            extra={"target": target},
            comparisons=1,
        )
    rec.emit_structure(
        "miss",
        f"Target {target} not found in bucket {target_bucket}.",
        6,
        "hash_table",
        render_buckets(),
        pointers={"bucket": target_bucket},
        active_indices=[target_bucket],
        extra={"target": target},
    )
    return -1


class _BSTSearchNode:
    __slots__ = ("idx", "left", "right", "val")

    def __init__(self, val: int, idx: int):
        self.val = val
        self.idx = idx
        self.left: _BSTSearchNode | None = None
        self.right: _BSTSearchNode | None = None


def bst_search(rec: Recorder, target: int):
    if not rec.values:
        rec.emit_structure(
            "empty",
            "Empty array; BST contains no nodes.",
            1,
            "bst",
            [],
            extra={"target": target},
            active_indices=[],
        )
        return -1

    root: _BSTSearchNode | None = None
    nodes_order: list[_BSTSearchNode] = []
    pos_by_id: dict[int, int] = {}

    for idx, val in enumerate(rec.values):
        rec.step()
        if root is None:
            root = _BSTSearchNode(val, idx)
            pos_by_id[id(root)] = len(nodes_order)
            nodes_order.append(root)
            continue
        curr = root
        while True:
            if val == curr.val:
                break
            if val < curr.val:
                if curr.left is None:
                    node = _BSTSearchNode(val, idx)
                    curr.left = node
                    pos_by_id[id(node)] = len(nodes_order)
                    nodes_order.append(node)
                    break
                curr = curr.left
            else:
                if curr.right is None:
                    node = _BSTSearchNode(val, idx)
                    curr.right = node
                    pos_by_id[id(node)] = len(nodes_order)
                    nodes_order.append(node)
                    break
                curr = curr.right

    bst_items = [
        {
            "label": f"{node.val}@{node.idx}",
            "val": node.val,
            "index": node.idx,
            "left": node.left.val if node.left else None,
            "right": node.right.val if node.right else None,
        }
        for node in nodes_order
    ]

    curr = root
    while curr is not None:
        rec.step()
        node_pos = pos_by_id[id(curr)]
        if target == curr.val:
            rec.emit_structure(
                "found",
                f"BST hit: {target} at array index {curr.idx}.",
                4,
                "bst",
                bst_items,
                pointers={"root": 0, "curr": node_pos},
                active_indices=[node_pos],
                extra={"target": target, "found_index": curr.idx},
                comparisons=1,
            )
            return curr.idx
        direction = "left" if target < curr.val else "right"
        rec.emit_structure(
            "probe",
            f"Compare {target} vs {curr.val}@{curr.idx}; branch {direction}.",
            5 if target < curr.val else 6,
            "bst",
            bst_items,
            pointers={"root": 0, "curr": node_pos},
            active_indices=[node_pos],
            extra={"target": target},
            comparisons=1,
        )
        curr = curr.left if target < curr.val else curr.right

    rec.emit_structure(
        "miss",
        f"Reached null child; {target} not in BST.",
        7,
        "bst",
        bst_items,
        pointers={"root": 0, "target": target},
        active_indices=[],
    )
    return -1


# ---------------------------------------------------------------------------
# 3. Arrays (category="array", view="array", input_mode="array")
# ---------------------------------------------------------------------------


def array_insertion(rec: Recorder, target: int):
    n = len(rec.values)
    pos = n
    for i in range(n):
        if rec.compare(rec.values[i], target, (i,), 2) >= 0:
            pos = i
            break
    rec.values.append(target)
    rec.event("expand", f"Insert {target} at position {pos}; shift suffix right.", 3, (pos,))
    for j in range(n - 1, pos - 1, -1):
        rec.write(j + 1, rec.values[j], 4)
    rec.write(pos, target, 5)
    return rec.values.copy()


def array_deletion(rec: Recorder, target: int):
    n = len(rec.values)
    pos = -1
    for i in range(n):
        if rec.compare(rec.values[i], target, (i,), 2) == 0:
            pos = i
            break
    if pos == -1:
        rec.event("miss", f"Value {target} not found; array unchanged.", 3, (), state={"deleted": False, "value": target})
        return rec.values.copy()
    for j in range(pos, n - 1):
        rec.write(j, rec.values[j + 1], 4)
    rec.values.pop()
    rec.event(
        "shrink",
        f"Removed first occurrence of {target} from index {pos}.",
        5,
        (),
        state={"deleted": True, "deleted_index": pos, "value": target},
    )
    return rec.values.copy()


def difference_array(rec: Recorder, target: int | None):
    n = len(rec.values)
    if target is not None and type(target) is not int:
        raise ValueError("Delta must be an integer.")
    delta = 5 if target is None else target
    if n == 0:
        rec.event("empty", "Empty array; nothing to update.", 1, (), state={"diff_array": [], "delta": delta})
        return []
    diff = [rec.values[0]] + [rec.values[i] - rec.values[i - 1] for i in range(1, n)]
    left = 1 if n >= 3 else 0
    right = n - 2 if n >= 3 else n - 1
    rec.event(
        "diff",
        f"Build difference array and add {delta} on range [{left}, {right}].",
        2,
        tuple(range(left, right + 1)),
        [left, right],
        state={"diff_array": diff.copy(), "range": [left, right], "delta": delta},
    )
    diff[left] += delta
    if right + 1 < n:
        diff[right + 1] -= delta
    running = 0
    for i in range(n):
        running += diff[i]
        rec.state = {"diff_array": diff.copy(), "range": [left, right], "delta": delta, "running_sum": running}
        rec.write(i, running, 5)
    return rec.values.copy()


def two_pointer_pair(rec: Recorder, target: int):
    orig = rec.values.copy()
    n = len(orig)
    if n < 2:
        rec.event("miss", "Need at least two values to form a pair.", 1, ())
        return None
    indexed = sorted((val, idx) for idx, val in enumerate(orig))
    if any(rec.values[i] != indexed[i][0] for i in range(n)):
        for i, (val, _) in enumerate(indexed):
            rec.write(i, val, 1)
    left, right = 0, n - 1
    while left < right:
        rec.step()
        pair_sum = indexed[left][0] + indexed[right][0]
        rec.event(
            "window",
            f"Check {indexed[left][0]} + {indexed[right][0]} = {pair_sum} against {target}.",
            3,
            (left, right),
            [left, right],
            state={"left": left, "right": right, "pair_sum": pair_sum},
        )
        rel = rec.compare(pair_sum, target, (left, right), 4)
        if rel == 0:
            i_orig, j_orig = sorted((indexed[left][1], indexed[right][1]))
            return {
                "indices": [i_orig, j_orig],
                "sorted_indices": [left, right],
                "values": [orig[i_orig], orig[j_orig]],
            }
        if rel < 0:
            left += 1
        else:
            right -= 1
    return None


def dutch_national_flag(rec: Recorder, target: int | None):
    if target is not None and type(target) is not int:
        raise ValueError("Pivot must be an integer.")
    pivot = 1 if target is None else target
    low, mid, high = 0, 0, len(rec.values) - 1
    while mid <= high:
        rec.step()
        rel = rec.compare(rec.values[mid], pivot, (mid,), 3)
        if rel < 0:
            if low != mid:
                rec.swap(low, mid, 4)
            low += 1
            mid += 1
            reason = "Swap < pivot to low boundary and advance both low and mid."
        elif rel == 0:
            mid += 1
            reason = "Equal to pivot: advance mid without moving low or high."
        else:
            if mid != high:
                rec.swap(mid, high, 6)
            high -= 1
            reason = "Move > pivot to high boundary; keep mid fixed because swapped element is unexamined."
        rec.event(
            "partition",
            f"3-way partition around {pivot} (low={low}, mid={mid}, high={high}): {reason}",
            2,
            (),
            state={"pivot": pivot, "low": low, "mid": mid, "high": high},
        )
    return rec.values.copy()


def max_product_subarray(rec: Recorder, _):
    n = len(rec.values)
    if n == 0:
        return {"product": 0, "start": None, "end": None}
    cur_max = cur_min = best = rec.values[0]
    max_start = min_start = best_start = best_end = 0
    rec.event(
        "dp",
        f"Initialize cur_max=cur_min=best={best}.",
        1,
        (0,),
        [0, 0],
        state={"cur_max": cur_max, "cur_min": cur_min, "best_product": best, "best_interval": [0, 0]},
    )
    for i in range(1, n):
        x = rec.values[i]
        cand_self = (x, i)
        cand_max = (cur_max * x, max_start)
        cand_min = (cur_min * x, min_start)
        best_cand = cand_self
        worst_cand = cand_self
        for cand in (cand_max, cand_min):
            if rec.compare(cand[0], best_cand[0], (i,), 3) > 0:
                best_cand = cand
            if rec.compare(cand[0], worst_cand[0], (i,), 4) < 0:
                worst_cand = cand
        cur_max, max_start = best_cand
        cur_min, min_start = worst_cand
        if rec.compare(cur_max, best, (i,), 5) > 0:
            best, best_start, best_end = cur_max, max_start, i
        rec.event(
            "dp",
            f"Index {i} ({x}): cur_max={cur_max}, cur_min={cur_min} (tracked for negative sign-flips), best={best}.",
            5,
            (i,),
            [max_start, i],
            state={
                "cur_max": cur_max,
                "cur_min": cur_min,
                "best_product": best,
                "best_interval": [best_start, best_end],
            },
        )
    return {"product": best, "start": best_start, "end": best_end}


def binary_search_answer(rec: Recorder, target: int | None):
    k = 3 if target is None else target
    n = len(rec.values)
    if k <= 0:
        rec.event("invalid", f"Invalid partition count k={k} <= 0.", 1, (), state={"k": k, "feasible": False})
        return None
    if n == 0:
        return {"capacity": 0, "partitions": 0, "k": k, "groups": []}
    if any(val < 0 for val in rec.values):
        rec.event(
            "invalid",
            "Contiguous capacity binary search requires non-negative weights because negatives break greedy partition monotonicity.",
            1,
            (),
            state={"k": k, "feasible": False, "reason": "negative_weight"},
        )
        return None

    def split_groups(cap: int) -> list[list[int]]:
        groups: list[list[int]] = []
        curr: list[int] = []
        curr_sum = 0
        for val in rec.values:
            if not curr or curr_sum + val <= cap:
                curr.append(val)
                curr_sum += val
            else:
                groups.append(curr)
                curr = [val]
                curr_sum = val
        if curr:
            groups.append(curr)
        return groups

    low = max(rec.values)
    high = max(low, sum(v for v in rec.values if v > 0))
    answer = high
    while low <= high:
        rec.step()
        mid = (low + high) // 2
        groups = split_groups(mid)
        feasible = len(groups) <= k
        reason = "Feasible: try smaller capacity." if feasible else "Too many partitions: need larger capacity."
        rec.event(
            "probe",
            f"Test capacity {mid} -> {len(groups)} partition(s) (limit {k}). {reason}",
            4,
            (),
            state={"low": low, "high": high, "capacity": mid, "partitions": len(groups), "feasible": feasible},
        )
        if rec.compare(len(groups), k, (), 5) <= 0:
            answer = mid
            high = mid - 1
        else:
            low = mid + 1
    final_groups = split_groups(answer)
    return {"capacity": answer, "partitions": len(final_groups), "k": k, "groups": final_groups}


def next_permutation(rec: Recorder, _):
    n = len(rec.values)
    if n <= 1:
        return rec.values.copy()
    pivot = n - 2
    while pivot >= 0 and rec.compare(rec.values[pivot], rec.values[pivot + 1], (pivot, pivot + 1), 1) >= 0:
        pivot -= 1
    if pivot >= 0:
        swap_idx = n - 1
        while rec.compare(rec.values[swap_idx], rec.values[pivot], (swap_idx, pivot), 3) <= 0:
            swap_idx -= 1
        rec.swap(pivot, swap_idx, 4)
    lo, hi = pivot + 1, n - 1
    while lo < hi:
        rec.swap(lo, hi, 5)
        lo += 1
        hi -= 1
    return rec.values.copy()


def inversion_count(rec: Recorder, _):
    total = 0

    def merge_count(low: int, high: int) -> None:
        nonlocal total
        if high - low <= 1:
            return
        mid = (low + high) // 2
        merge_count(low, mid)
        merge_count(mid, high)
        left = rec.values[low:mid]
        right = rec.values[mid:high]
        i = j = 0
        k = low
        while i < len(left) and j < len(right):
            if rec.compare(left[i], right[j], (), 4) <= 0:
                rec.write(k, left[i], 4)
                i += 1
            else:
                total += len(left) - i
                rec.state = {"inversions": total}
                rec.write(k, right[j], 5)
                j += 1
            k += 1
        while i < len(left):
            rec.write(k, left[i], 6)
            i += 1
            k += 1
        while j < len(right):
            rec.write(k, right[j], 6)
            j += 1
            k += 1
        rec.event("merge", f"Merged [{low}, {high}); inversions={total}.", 6, (), [low, high - 1], state={"inversions": total})

    merge_count(0, len(rec.values))
    return total


def quickselect(rec: Recorder, target: int | None):
    n = len(rec.values)
    if target is None or n == 0 or target < 1 or target > n:
        rec.event(
            "out_of_range",
            f"Rank k={target} is out of range for length {n}.",
            1,
            (),
            state={"k": target, "length": n},
        )
        return None
    k_idx = target - 1
    low, high = 0, n - 1
    while low <= high:
        rec.step()
        if low == high:
            rec.event("found", f"{target}-th smallest is {rec.values[low]}.", 2, (low,), state={"k": target, "value": rec.values[low]})
            return rec.values[low]
        mid = (low + high) // 2
        if rec.compare(rec.values[low], rec.values[mid], (low, mid), 3) > 0:
            rec.swap(low, mid, 3)
        if rec.compare(rec.values[low], rec.values[high], (low, high), 3) > 0:
            rec.swap(low, high, 3)
        if rec.compare(rec.values[mid], rec.values[high], (mid, high), 3) > 0:
            rec.swap(mid, high, 3)
        pivot = rec.values[mid]
        lt, i, gt = low, low, high
        while i <= gt:
            rel = rec.compare(rec.values[i], pivot, (i,), 4)
            if rel < 0:
                if lt != i:
                    rec.swap(lt, i, 4)
                lt += 1
                i += 1
            elif rel > 0:
                if i != gt:
                    rec.swap(i, gt, 4)
                gt -= 1
            else:
                i += 1
        rec.event("partition", f"Pivot {pivot} spans [{lt}, {gt}].", 5, (), [low, high], state={"k": target, "lt": lt, "gt": gt})
        if lt <= k_idx <= gt:
            return rec.values[k_idx]
        if k_idx < lt:
            high = lt - 1
        else:
            low = gt + 1
    return None


# ---------------------------------------------------------------------------
# 4A. Linked Lists (18 algorithms, category="list_stack_queue", view="structure", input_mode="params")
# ---------------------------------------------------------------------------


def sll_traversal(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40, 50])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if not items:
        rec.emit_structure("empty", "Empty singly linked list.", 1, "linked_list", [], pointers={"head": None})
        return {"visited": [], "length": 0}
    visited: list[int] = []
    curr = head
    while curr is not None:
        rec.step()
        idx = idx_map[id(curr)]
        visited.append(curr.val)
        rec.emit_structure(
            "visit",
            f"Visit node {idx} with value {curr.val}.",
            3,
            "linked_list",
            items,
            pointers={"head": 0, "curr": idx},
            active_indices=[idx],
        )
        curr = curr.next
    return {"visited": visited, "length": len(visited)}


def dll_traversal(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40])
    nodes = _build_dll(vals)
    if not nodes:
        rec.emit_structure("empty", "Empty doubly linked list.", 1, "doubly_linked_list", [], pointers={"head": None})
        return {"forward": [], "backward": [], "length": 0}
    items, idx_map = _serialize_dll(nodes[0])
    tail_idx = len(nodes) - 1
    forward: list[int] = []
    curr: _DLLNode | None = nodes[0]
    while curr is not None:
        rec.step()
        idx = idx_map[id(curr)]
        forward.append(curr.val)
        rec.emit_structure(
            "forward",
            f"Forward visit [{idx}] = {curr.val}.",
            2,
            "doubly_linked_list",
            items,
            pointers={"head": 0, "tail": tail_idx, "curr": idx},
            active_indices=[idx],
        )
        curr = curr.next

    backward: list[int] = []
    curr = nodes[-1]
    while curr is not None:
        rec.step()
        idx = idx_map[id(curr)]
        backward.append(curr.val)
        rec.emit_structure(
            "backward",
            f"Backward visit [{idx}] = {curr.val}.",
            4,
            "doubly_linked_list",
            items,
            pointers={"head": 0, "tail": tail_idx, "curr": idx},
            active_indices=[idx],
        )
        curr = curr.prev
    return {"forward": forward, "backward": backward, "length": len(forward)}


def cll_traversal(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [5, 15, 25, 35])
    nodes = _build_sll(vals)
    if not nodes:
        rec.emit_structure("empty", "Empty circular linked list.", 1, "circular_linked_list", [], pointers={"head": None})
        return {"visited": [], "length": 0, "circular": False}
    nodes[-1].next = nodes[0]
    head = nodes[0]
    items, idx_map = _serialize_sll(head)
    visited: list[int] = []
    curr = head
    while True:
        rec.step()
        idx = idx_map[id(curr)]
        visited.append(curr.val)
        rec.emit_structure(
            "visit",
            f"Visit circular node [{idx}] = {curr.val}.",
            3,
            "circular_linked_list",
            items,
            pointers={"head": 0, "curr": idx},
            active_indices=[idx],
        )
        curr = curr.next
        if curr is head:
            break
    return {"visited": visited, "length": len(visited), "circular": True}


def ll_insert_begin(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [20, 30, 40])
    value = _pos_int_param(params, "value", 10)
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, _ = _serialize_sll(head)
    rec.emit_structure("init", f"Prepare to insert {value} at head.", 1, "linked_list", items, pointers={"head": 0 if items else None})
    new_node = _SLLNode(value)
    new_node.next = head
    head = new_node
    after, _ = _serialize_sll(head)
    rec.emit_structure("insert", f"Inserted {value} as new head.", 3, "linked_list", after, pointers={"head": 0}, active_indices=[0], writes=1)
    return {"items": after, "inserted": value, "position": 0}


def ll_insert_end(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30])
    value = _pos_int_param(params, "value", 40)
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    rec.emit_structure("init", f"Walk to tail to insert {value}.", 1, "linked_list", items, pointers={"head": 0 if items else None})
    new_node = _SLLNode(value)
    if head is None:
        head = new_node
    else:
        curr = head
        while curr.next is not None:
            rec.step()
            idx = idx_map[id(curr)]
            rec.emit_structure("walk", f"Advance past node [{idx}] = {curr.val}.", 3, "linked_list", items, pointers={"head": 0, "curr": idx}, active_indices=[idx])
            curr = curr.next
        curr.next = new_node
    after, _ = _serialize_sll(head)
    pos = len(after) - 1
    rec.emit_structure("insert", f"Linked {value} at tail position {pos}.", 5, "linked_list", after, pointers={"head": 0, "tail": pos}, active_indices=[pos], writes=1)
    return {"items": after, "inserted": value, "position": pos}


def ll_insert_pos(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 40, 50])
    value = _pos_int_param(params, "value", 30)
    raw_pos = _pos_int_param(params, "position", 2)
    pos = max(0, min(raw_pos, len(vals)))
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    rec.emit_structure("init", f"Insert {value} at position {pos}.", 1, "linked_list", items, pointers={"head": 0 if items else None, "target_pos": pos})
    new_node = _SLLNode(value)
    if pos == 0 or head is None:
        new_node.next = head
        head = new_node
    else:
        curr = head
        for _ in range(pos - 1):
            rec.step()
            idx = idx_map[id(curr)]
            rec.emit_structure("walk", f"Advance to predecessor [{idx}].", 3, "linked_list", items, pointers={"head": 0, "curr": idx}, active_indices=[idx])
            assert curr.next is not None
            curr = curr.next
        new_node.next = curr.next
        curr.next = new_node
    after, _ = _serialize_sll(head)
    rec.emit_structure("insert", f"Inserted {value} at index {pos}.", 5, "linked_list", after, pointers={"head": 0, "inserted": pos}, active_indices=[pos], writes=1)
    return {"items": after, "inserted": value, "position": pos, "clamped": pos != raw_pos}


def ll_delete_begin(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, _ = _serialize_sll(head)
    if head is None:
        rec.emit_structure("empty", "List is empty; nothing to delete.", 1, "linked_list", [], pointers={"head": None})
        return {"items": [], "deleted": None}
    rec.emit_structure("target", f"Delete head node {head.val}.", 2, "linked_list", items, pointers={"head": 0}, active_indices=[0])
    deleted = head.val
    head = head.next
    after, _ = _serialize_sll(head)
    rec.emit_structure("delete", f"Removed {deleted}; head moved forward.", 3, "linked_list", after, pointers={"head": 0 if after else None}, writes=1)
    return {"items": after, "deleted": deleted}


def ll_delete_end(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if head is None:
        rec.emit_structure("empty", "List is empty; nothing to delete.", 1, "linked_list", [], pointers={"head": None})
        return {"items": [], "deleted": None}
    if head.next is None:
        deleted = head.val
        rec.emit_structure("delete", f"Removed only node {deleted}.", 2, "linked_list", [], pointers={"head": None}, writes=1)
        return {"items": [], "deleted": deleted}
    curr = head
    while curr.next is not None and curr.next.next is not None:
        rec.step()
        idx = idx_map[id(curr)]
        rec.emit_structure("walk", f"Find penultimate node: at [{idx}].", 4, "linked_list", items, pointers={"head": 0, "curr": idx}, active_indices=[idx])
        curr = curr.next
    assert curr.next is not None
    deleted = curr.next.val
    curr.next = None
    after, _ = _serialize_sll(head)
    rec.emit_structure("delete", f"Unlinked tail node {deleted}.", 5, "linked_list", after, pointers={"head": 0, "tail": len(after) - 1}, active_indices=[len(after) - 1], writes=1)
    return {"items": after, "deleted": deleted}


def ll_delete_pos(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40])
    pos = _pos_int_param(params, "position", 2)
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if head is None or pos < 0 or pos >= len(items):
        rec.emit_structure("miss", f"Position {pos} out of bounds for length {len(items)}.", 1, "linked_list", items, pointers={"head": 0 if items else None})
        return {"items": items, "deleted": None, "position": pos}
    if pos == 0:
        deleted = head.val
        head = head.next
    else:
        curr = head
        for _ in range(pos - 1):
            rec.step()
            idx = idx_map[id(curr)]
            rec.emit_structure("walk", f"Move to predecessor [{idx}].", 3, "linked_list", items, pointers={"head": 0, "curr": idx}, active_indices=[idx])
            assert curr.next is not None
            curr = curr.next
        assert curr.next is not None
        deleted = curr.next.val
        curr.next = curr.next.next
    after, _ = _serialize_sll(head)
    rec.emit_structure("delete", f"Deleted {deleted} from position {pos}.", 5, "linked_list", after, pointers={"head": 0 if after else None}, writes=1)
    return {"items": after, "deleted": deleted, "position": pos}


def ll_reverse_iter(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [1, 2, 3, 4, 5])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if head is None:
        rec.emit_structure("empty", "Empty list.", 1, "linked_list", [], pointers={"head": None})
        return {"items": []}
    prev: _SLLNode | None = None
    curr: _SLLNode | None = head
    while curr is not None:
        rec.step()
        nxt = curr.next
        curr_idx = idx_map[id(curr)]
        prev_idx = idx_map[id(prev)] if prev is not None else None
        nxt_idx = idx_map[id(nxt)] if nxt is not None else None
        rec.emit_structure(
            "reverse",
            f"Reverse link at node [{curr_idx}] = {curr.val}.",
            4,
            "linked_list",
            items,
            pointers={"prev": prev_idx, "curr": curr_idx, "next": nxt_idx},
            active_indices=[curr_idx],
            writes=1,
        )
        curr.next = prev
        prev = curr
        curr = nxt
    after, _ = _serialize_sll(prev)
    rec.emit_structure("done", "Reversal complete.", 6, "linked_list", after, pointers={"head": 0})
    return {"items": after}


def ll_reverse_rec(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [1, 2, 3, 4, 5])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if head is None:
        rec.emit_structure("empty", "Empty list.", 1, "linked_list", [], pointers={"head": None})
        return {"items": []}

    def reverse_node(node: _SLLNode, depth: int) -> _SLLNode:
        rec.step()
        idx = idx_map[id(node)]
        if node.next is None:
            rec.emit_structure("base", f"Base case at tail [{idx}] = {node.val}.", 2, "linked_list", items, pointers={"new_head": idx}, active_indices=[idx], extra={"depth": depth})
            return node
        new_head = reverse_node(node.next, depth + 1)
        node.next.next = node
        node.next = None
        rec.emit_structure(
            "unwind",
            f"Unwind depth {depth}: attach [{idx}] behind successor.",
            4,
            "linked_list",
            items,
            pointers={"curr": idx, "new_head": idx_map[id(new_head)]},
            active_indices=[idx],
            extra={"depth": depth},
            writes=1,
        )
        return new_head

    new_head = reverse_node(head, 0)
    after, _ = _serialize_sll(new_head)
    rec.emit_structure("done", "Recursive reversal complete.", 5, "linked_list", after, pointers={"head": 0})
    return {"items": after}


def floyd_cycle_detection(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [1, 2, 3, 4, 5, 6])
    cycle_idx = params.get("cycle_index", 2)
    nodes = _build_sll(vals)
    if not nodes:
        rec.emit_structure("empty", "Empty list has no cycle.", 1, "linked_list", [], pointers={"has_cycle": False})
        return {"has_cycle": False, "cycle_start_index": None, "cycle_start_value": None, "meeting_index": None}
    has_link = type(cycle_idx) is int and 0 <= cycle_idx < len(nodes)
    if has_link:
        nodes[-1].next = nodes[cycle_idx]
    head = nodes[0]
    items, idx_map = _serialize_sll(head)
    slow: _SLLNode | None = head
    fast: _SLLNode | None = head
    meeting: _SLLNode | None = None
    while fast is not None and fast.next is not None:
        rec.step()
        assert slow is not None
        slow = slow.next
        fast = fast.next.next
        s_idx = idx_map[id(slow)] if slow is not None else None
        f_idx = idx_map[id(fast)] if fast is not None else None
        active = [i for i in (s_idx, f_idx) if i is not None]
        rec.emit_structure(
            "step",
            f"Slow at {s_idx}, fast at {f_idx}.",
            3,
            "linked_list",
            items,
            pointers={"slow": s_idx, "fast": f_idx, "tail_next": cycle_idx if has_link else None},
            active_indices=active,
            comparisons=1,
        )
        if slow is fast:
            meeting = slow
            break

    if meeting is None:
        rec.emit_structure("acyclic", "Fast reached null; no cycle.", 4, "linked_list", items, pointers={"has_cycle": False})
        return {"has_cycle": False, "cycle_start_index": None, "cycle_start_value": None, "meeting_index": None}

    meet_idx = idx_map[id(meeting)]
    rec.emit_structure(
        "meet",
        f"Slow and fast met at index {meet_idx}; reset p1 to head to locate cycle start (L1 = kC - L2).",
        5,
        "linked_list",
        items,
        pointers={"p1": 0, "p2": meet_idx, "meeting": meet_idx},
        active_indices=[0, meet_idx],
    )
    p1: _SLLNode | None = head
    p2: _SLLNode | None = meeting
    while p1 is not p2:
        rec.step()
        assert p1 is not None and p2 is not None
        p1 = p1.next
        p2 = p2.next
        i1, i2 = idx_map[id(p1)], idx_map[id(p2)]
        rec.emit_structure(
            "converge",
            f"Advance p1 -> [{i1}] and p2 -> [{i2}] one step each toward entry.",
            6,
            "linked_list",
            items,
            pointers={"p1": i1, "p2": i2},
            active_indices=[i1, i2],
        )
    assert p1 is not None
    start_idx = idx_map[id(p1)]
    rec.emit_structure(
        "cycle_found",
        f"p1 == p2 at index {start_idx} (value {p1.val}): cycle entry located.",
        7,
        "linked_list",
        items,
        pointers={"cycle_start": start_idx, "meeting": meet_idx},
        active_indices=[start_idx],
    )
    return {
        "has_cycle": True,
        "cycle_start_index": start_idx,
        "cycle_start_value": p1.val,
        "meeting_index": meet_idx,
    }


def ll_middle_node(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [10, 20, 30, 40, 50, 60])
    nodes = _build_sll(vals)
    if not nodes:
        rec.emit_structure("empty", "Empty list has no middle node.", 1, "linked_list", [], pointers={"middle": None})
        return {"index": None, "value": None}
    head = nodes[0]
    items, idx_map = _serialize_sll(head)
    slow: _SLLNode = head
    fast: _SLLNode | None = head
    while fast is not None and fast.next is not None:
        rec.step()
        assert slow.next is not None
        slow = slow.next
        fast = fast.next.next
        s_idx = idx_map[id(slow)]
        f_idx = idx_map[id(fast)] if fast is not None else None
        active = [i for i in (s_idx, f_idx) if i is not None]
        rec.emit_structure(
            "advance",
            f"Slow -> [{s_idx}], fast -> {f_idx}.",
            3,
            "linked_list",
            items,
            pointers={"slow": s_idx, "fast": f_idx},
            active_indices=active,
        )
    mid_idx = idx_map[id(slow)]
    rec.emit_structure("found", f"Middle node at index {mid_idx} with value {slow.val}.", 4, "linked_list", items, pointers={"middle": mid_idx}, active_indices=[mid_idx])
    return {"index": mid_idx, "value": slow.val}


def ll_remove_loop(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [1, 2, 3, 4, 5])
    cycle_idx = params.get("cycle_index", 1)
    nodes = _build_sll(vals)
    if not nodes:
        rec.emit_structure("empty", "Empty list.", 1, "linked_list", [], pointers={"had_cycle": False})
        return {"had_cycle": False, "removed_loop_at": None, "items": []}
    if type(cycle_idx) is int and 0 <= cycle_idx < len(nodes):
        nodes[-1].next = nodes[cycle_idx]
    head = nodes[0]
    items, idx_map = _serialize_sll(head)
    slow: _SLLNode | None = head
    fast: _SLLNode | None = head
    meeting: _SLLNode | None = None
    while fast is not None and fast.next is not None:
        rec.step()
        assert slow is not None
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            meeting = slow
            break
    if meeting is None:
        rec.emit_structure("acyclic", "No loop present.", 3, "linked_list", items, pointers={"had_cycle": False})
        return {"had_cycle": False, "removed_loop_at": None, "items": items}
    meet_idx = idx_map[id(meeting)]
    rec.emit_structure("meet", f"Cycle detected at meeting node [{meet_idx}]; reset p1 to head.", 4, "linked_list", items, pointers={"p1": 0, "p2": meet_idx}, active_indices=[0, meet_idx])
    p1: _SLLNode | None = head
    p2: _SLLNode | None = meeting
    while p1 is not p2:
        rec.step()
        assert p1 is not None and p2 is not None
        p1 = p1.next
        p2 = p2.next
    assert p1 is not None
    loop_start = p1
    start_idx = idx_map[id(loop_start)]
    tail = loop_start
    while tail.next is not loop_start:
        rec.step()
        assert tail.next is not None
        tail = tail.next
    tail_idx = idx_map[id(tail)]
    rec.emit_structure(
        "found_tail",
        f"Found tail [{tail_idx}] linking back into loop entry [{start_idx}]; cutting back-edge.",
        6,
        "linked_list",
        items,
        pointers={"loop_start": start_idx, "tail": tail_idx},
        active_indices=[start_idx, tail_idx],
    )
    tail.next = None
    clean_items, _ = _serialize_sll(head)
    rec.emit_structure(
        "unlinked",
        f"Removed back-edge into index {start_idx}; list is now linear.",
        7,
        "linked_list",
        clean_items,
        pointers={"head": 0, "removed_loop_at": start_idx},
        active_indices=[start_idx],
        writes=1,
    )
    return {"had_cycle": True, "removed_loop_at": start_idx, "items": clean_items}


def ll_merge_sorted(rec: Recorder, config: dict):
    params = config["params"]
    vals1 = _int_list_param(params, "list1", [1, 4, 7, 10])
    vals2 = _int_list_param(params, "list2", [2, 3, 6, 8, 9])
    if any(vals1[i] > vals1[i + 1] for i in range(len(vals1) - 1)) or any(vals2[i] > vals2[i + 1] for i in range(len(vals2) - 1)):
        raise ValueError("Merging sorted linked lists requires non-decreasing input lists.")
    n1 = _build_sll(vals1)
    n2 = _build_sll(vals2)
    p1: _SLLNode | None = n1[0] if n1 else None
    p2: _SLLNode | None = n2[0] if n2 else None
    dummy = _SLLNode(0)
    tail = dummy
    while p1 is not None and p2 is not None:
        rec.step()
        if p1.val <= p2.val:
            tail.next = p1
            p1 = p1.next
        else:
            tail.next = p2
            p2 = p2.next
        tail = tail.next
        # Show merged prefix safely by detaching temporary tail.next only for snapshot
        saved = tail.next
        tail.next = None
        merged_so_far, _ = _serialize_sll(dummy.next)
        tail.next = saved
        rec.emit_structure(
            "merge",
            f"Append {tail.val} to merged list.",
            4,
            "linked_list",
            merged_so_far,
            pointers={"tail": len(merged_so_far) - 1},
            active_indices=[len(merged_so_far) - 1],
            extra={"rem1": p1.val if p1 else None, "rem2": p2.val if p2 else None},
            comparisons=1,
            writes=1,
        )
    tail.next = p1 if p1 is not None else p2
    merged, _ = _serialize_sll(dummy.next)
    rec.emit_structure("done", "Sorted linked lists merged.", 6, "linked_list", merged, pointers={"head": 0 if merged else None})
    return {"items": merged}


def ll_intersection(rec: Recorder, config: dict):
    params = config["params"]
    pref_a = _int_list_param(params, "prefix_a", [1, 2])
    pref_b = _int_list_param(params, "prefix_b", [9, 8, 7])
    shared_vals = _int_list_param(params, "shared", [10, 20, 30])
    nodes_a = _build_sll(pref_a)
    nodes_b = _build_sll(pref_b)
    nodes_s = _build_sll(shared_vals)
    shared_head = nodes_s[0] if nodes_s else None
    if nodes_a:
        nodes_a[-1].next = shared_head
        head_a: _SLLNode | None = nodes_a[0]
    else:
        head_a = shared_head
    if nodes_b:
        nodes_b[-1].next = shared_head
        head_b: _SLLNode | None = nodes_b[0]
    else:
        head_b = shared_head

    items_a, map_a = _serialize_sll(head_a)
    p_a, p_b = head_a, head_b
    steps = 0
    limit = len(pref_a) + len(pref_b) + 2 * len(shared_vals) + 4
    while p_a is not p_b and steps <= limit:
        rec.step()
        steps += 1
        rec.emit_structure(
            "align",
            f"pA={p_a.val if p_a else None}, pB={p_b.val if p_b else None}.",
            3,
            "linked_list",
            items_a,
            pointers={"pA": map_a.get(id(p_a)) if p_a else None},
            active_indices=[map_a[id(p_a)]] if p_a and id(p_a) in map_a else [],
            extra={"pB_val": p_b.val if p_b else None},
            comparisons=1,
        )
        p_a = head_b if p_a is None else p_a.next
        p_b = head_a if p_b is None else p_b.next

    if p_a is not None:
        tail_vals, _ = _serialize_sll(p_a)
        idx = map_a.get(id(p_a), 0)
        rec.emit_structure(
            "found",
            f"Intersection node has value {p_a.val}.",
            5,
            "linked_list",
            items_a,
            pointers={"intersection": idx, "value": p_a.val},
            active_indices=[idx] if items_a else [],
        )
        return {"intersects": True, "intersection_value": p_a.val, "shared_suffix": tail_vals}
    rec.emit_structure("disjoint", "Lists do not intersect.", 6, "linked_list", items_a, pointers={"intersects": False})
    return {"intersects": False, "intersection_value": None, "shared_suffix": []}


def ll_palindrome(rec: Recorder, config: dict):
    params = config["params"]
    vals = _int_list_param(params, "nodes", [1, 2, 3, 2, 1])
    nodes = _build_sll(vals)
    head = nodes[0] if nodes else None
    items, idx_map = _serialize_sll(head)
    if head is None or head.next is None:
        rec.emit_structure("palindrome", "Length <= 1 is trivially a palindrome.", 1, "linked_list", items, pointers={"is_palindrome": True})
        return {"is_palindrome": True, "items": items}
    slow = head
    fast = head
    while fast.next is not None and fast.next.next is not None:
        rec.step()
        assert slow.next is not None
        slow = slow.next
        fast = fast.next.next
    rec.emit_structure("middle", f"Split after middle [{idx_map[id(slow)]}] = {slow.val}.", 2, "linked_list", items, pointers={"mid": idx_map[id(slow)]}, active_indices=[idx_map[id(slow)]])

    def reverse_chain(node: _SLLNode | None) -> _SLLNode | None:
        prev: _SLLNode | None = None
        curr = node
        while curr is not None:
            rec.step()
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev

    second = reverse_chain(slow.next)
    p1: _SLLNode | None = head
    p2: _SLLNode | None = second
    is_pal = True
    while p2 is not None:
        rec.step()
        assert p1 is not None
        i1, i2 = idx_map[id(p1)], idx_map[id(p2)]
        match = p1.val == p2.val
        rec.emit_structure(
            "compare",
            f"Compare [{i1}]={p1.val} and [{i2}]={p2.val}: {'match' if match else 'mismatch'}.",
            5,
            "linked_list",
            items,
            pointers={"left": i1, "right": i2},
            active_indices=[i1, i2],
            comparisons=1,
        )
        if not match:
            is_pal = False
            break
        p1 = p1.next
        p2 = p2.next
    slow.next = reverse_chain(second)
    return {"is_palindrome": is_pal, "items": items}


def lru_cache(rec: Recorder, config: dict):
    params = config["params"]
    capacity = _pos_int_param(params, "capacity", 3)
    ops = _ops_param(
        params,
        "operations",
        [["put", 1, 10], ["put", 2, 20], ["get", 1], ["put", 3, 30], ["put", 4, 40], ["get", 2], ["get", 3]],
    )
    head = _DLLNode(0, 0)
    tail = _DLLNode(0, 0)
    head.next = tail
    tail.prev = head
    table: dict[int, _DLLNode] = {}
    outputs: list[int | None] = []
    if not ops:
        rec.emit_structure("empty", "No cache operations provided.", 1, "lru_cache", [], pointers={"capacity": capacity})

    def remove_node(node: _DLLNode) -> None:
        assert node.prev is not None and node.next is not None
        node.prev.next = node.next
        node.next.prev = node.prev

    def insert_front(node: _DLLNode) -> None:
        assert head.next is not None
        node.next = head.next
        node.prev = head
        head.next.prev = node
        head.next = node

    def snapshot() -> list[dict]:
        entries: list[dict] = []
        curr = head.next
        while curr is not None and curr is not tail:
            entries.append({"label": f"{curr.key}:{curr.val}", "key": curr.key, "val": curr.val})
            curr = curr.next
        return entries

    for op in ops:
        rec.step()
        kind = str(op[0]).lower()
        if kind == "get" and len(op) >= 2:
            key = op[1]
            if not (isinstance(key, str) or type(key) is int):
                rec.emit_structure("invalid", "LRU key must be an integer or string.", 1, "lru_cache", snapshot(), extra={"capacity": capacity})
                continue
            if key in table and capacity > 0:
                node = table[key]
                remove_node(node)
                insert_front(node)
                outputs.append(node.val)
                items = snapshot()
                rec.emit_structure(
                    "hit",
                    f"get({key}) -> {node.val} (promoted to MRU front because key is now most recently used).",
                    3,
                    "lru_cache",
                    items,
                    pointers={"mru": 0, "lru": len(items) - 1},
                    active_indices=[0],
                    extra={"capacity": capacity},
                )
            else:
                outputs.append(-1)
                items = snapshot()
                rec.emit_structure(
                    "miss",
                    f"get({key}) -> -1 (cache miss).",
                    4,
                    "lru_cache",
                    items,
                    pointers={"mru": 0 if items else None, "lru": len(items) - 1 if items else None},
                    extra={"capacity": capacity},
                )
        elif kind == "put" and len(op) >= 3:
            key, val = op[1], op[2]
            if not (isinstance(key, str) or type(key) is int) or type(val) is not int:
                rec.emit_structure("invalid", "LRU key must be int/str and value must be an integer.", 5, "lru_cache", snapshot(), extra={"capacity": capacity})
                continue
            if capacity <= 0 or capacity > MAX_ITEMS:
                outputs.append(None)
                rec.emit_structure("noop", f"Invalid LRU capacity {capacity}; expected 1..{MAX_ITEMS}.", 5, "lru_cache", [], pointers={"capacity": capacity})
                continue
            evicted_key = None
            if key in table:
                node = table[key]
                node.val = val
                remove_node(node)
                insert_front(node)
            else:
                if len(table) >= capacity:
                    evict = tail.prev
                    assert evict is not None and evict is not head
                    evicted_key = evict.key
                    remove_node(evict)
                    table.pop(evict.key, None)
                node = _DLLNode(val, key)
                table[key] = node
                insert_front(node)
            outputs.append(None)
            items = snapshot()
            msg = (
                f"put({key}, {val}); evicted LRU key {evicted_key} at tail because cache reached capacity {capacity}."
                if evicted_key is not None
                else f"put({key}, {val}); size={len(items)}/{capacity}."
            )
            rec.emit_structure(
                "put",
                msg,
                6,
                "lru_cache",
                items,
                pointers={"mru": 0, "lru": len(items) - 1, "capacity": capacity},
                active_indices=[0],
                writes=1,
            )
    final_items = snapshot()
    return {
        "capacity": capacity,
        "outputs": outputs,
        "cache": [[entry["key"], entry["val"]] for entry in final_items],
    }


# ---------------------------------------------------------------------------
# 4B. Stacks (14 algorithms, category="list_stack_queue", view="structure", input_mode="params")
# ---------------------------------------------------------------------------


def stack_ops(rec: Recorder, config: dict):
    params = config["params"]
    ops = _ops_param(params, "operations", [["push", 10], ["push", 20], ["peek"], ["push", 30], ["pop"], ["traverse"], ["pop"]])
    stack: list = []
    outputs: list = []
    if not ops:
        rec.emit_structure("empty", "No stack operations provided.", 1, "stack", [])
        return {"stack": stack, "outputs": outputs}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd == "push" and len(op) >= 2:
            stack.append(op[1])
            outputs.append(op[1])
            rec.emit_structure("push", f"Push {op[1]}.", 1, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], writes=1)
        elif cmd == "pop":
            val = stack.pop() if stack else None
            outputs.append(val)
            rec.emit_structure("pop", f"Pop -> {val}.", 2, "stack", stack.copy(), pointers={"top": len(stack) - 1 if stack else None}, writes=1 if val is not None else 0)
        elif cmd in ("peek", "top"):
            val = stack[-1] if stack else None
            outputs.append(val)
            rec.emit_structure("peek", f"Peek -> {val}.", 3, "stack", stack.copy(), pointers={"top": len(stack) - 1 if stack else None}, active_indices=[len(stack) - 1] if stack else [])
        elif cmd == "traverse":
            snap = list(reversed(stack))
            outputs.append(snap)
            rec.emit_structure("traverse", f"Traverse top-to-bottom: {snap}.", 4, "stack", stack.copy(), pointers={"top": len(stack) - 1 if stack else None})
    return {"stack": stack, "outputs": outputs}


def _tokenize_infix(expr: str) -> list[str]:
    tokens: list[str] = []
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(expr) and expr[j].isdigit():
                j += 1
            tokens.append(expr[i:j])
            i = j
        elif ch.isalpha():
            tokens.append(ch)
            i += 1
        else:
            tokens.append(ch)
            i += 1
    return tokens


_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "%": 2, "^": 3}


def _format_expr_tokens(tokens: list[str]) -> str:
    if not tokens:
        return ""
    if all(len(tok) == 1 for tok in tokens):
        return "".join(tokens)
    return " ".join(tokens)


def infix_to_postfix(rec: Recorder, config: dict):
    expr = _str_param(config["params"], "expression", "A+B*(C^D-E)^(F+G*H)-I")
    tokens = _tokenize_infix(expr)
    op_stack: list[str] = []
    out: list[str] = []
    for tok in tokens:
        rec.step()
        if tok == "(":
            op_stack.append(tok)
        elif tok == ")":
            while op_stack and op_stack[-1] != "(":
                rec.step()
                out.append(op_stack.pop())
            if not op_stack:
                rec.emit_structure("error", "Mismatched closing parenthesis.", 5, "stack", op_stack.copy())
                return {"postfix": "", "tokens": [], "error": "Unbalanced parentheses"}
            op_stack.pop()
        elif tok in _PREC:
            while (
                op_stack
                and op_stack[-1] in _PREC
                and (_PREC[op_stack[-1]] > _PREC[tok] if tok == "^" else _PREC[op_stack[-1]] >= _PREC[tok])
            ):
                rec.step()
                out.append(op_stack.pop())
            op_stack.append(tok)
        else:
            out.append(tok)
        rec.emit_structure(
            "scan",
            f"Token {tok!r} -> output={_format_expr_tokens(out)!r}.",
            4,
            "stack",
            op_stack.copy(),
            pointers={"top": len(op_stack) - 1 if op_stack else None, "output": _format_expr_tokens(out)},
            active_indices=[len(op_stack) - 1] if op_stack else [],
            writes=1,
        )
    while op_stack:
        rec.step()
        top = op_stack.pop()
        if top == "(":
            rec.emit_structure("error", "Unclosed opening parenthesis.", 6, "stack", op_stack.copy())
            return {"postfix": "", "tokens": [], "error": "Unbalanced parentheses"}
        out.append(top)
    rec.emit_structure("done", f"Postfix: {_format_expr_tokens(out)}.", 7, "stack", [], pointers={"output": _format_expr_tokens(out)})
    return {"postfix": _format_expr_tokens(out), "tokens": out}


def infix_to_prefix(rec: Recorder, config: dict):
    expr = _str_param(config["params"], "expression", "(A-B/C)*(A/K-L)")
    tokens = _tokenize_infix(expr)
    rev_tokens = [")" if t == "(" else "(" if t == ")" else t for t in reversed(tokens)]
    op_stack: list[str] = []
    out: list[str] = []
    for tok in rev_tokens:
        rec.step()
        if tok == "(":
            op_stack.append(tok)
        elif tok == ")":
            while op_stack and op_stack[-1] != "(":
                rec.step()
                out.append(op_stack.pop())
            if not op_stack:
                rec.emit_structure("error", "Unbalanced parentheses.", 4, "stack", [])
                return {"prefix": "", "tokens": [], "error": "Unbalanced parentheses"}
            op_stack.pop()
        elif tok in _PREC:
            while (
                op_stack
                and op_stack[-1] in _PREC
                and (_PREC[op_stack[-1]] >= _PREC[tok] if tok == "^" else _PREC[op_stack[-1]] > _PREC[tok])
            ):
                rec.step()
                out.append(op_stack.pop())
            op_stack.append(tok)
        else:
            out.append(tok)
        rec.emit_structure(
            "scan",
            f"Reversed token {tok!r} -> partial={_format_expr_tokens(out)!r}.",
            4,
            "stack",
            op_stack.copy(),
            pointers={"top": len(op_stack) - 1 if op_stack else None},
            active_indices=[len(op_stack) - 1] if op_stack else [],
            writes=1,
        )
    while op_stack:
        rec.step()
        top = op_stack.pop()
        if top == "(":
            rec.emit_structure("error", "Unbalanced parentheses.", 5, "stack", [])
            return {"prefix": "", "tokens": [], "error": "Unbalanced parentheses"}
        out.append(top)
    prefix_tokens = list(reversed(out))
    prefix_str = _format_expr_tokens(prefix_tokens)
    rec.emit_structure("done", f"Prefix: {prefix_str}.", 6, "stack", [], pointers={"output": prefix_str})
    return {"prefix": prefix_str, "tokens": prefix_tokens}


def _tokenize_rpn_or_pn(expr: str) -> list[str]:
    stripped = expr.strip()
    if not stripped:
        return []
    if any(ch.isspace() for ch in stripped):
        return stripped.split()
    return list(stripped)


def _apply_op(op: str, left: int, right: int) -> int:
    if op == "+":
        res = left + right
    elif op == "-":
        res = left - right
    elif op == "*":
        res = left * right
    elif op == "/":
        if right == 0:
            raise ZeroDivisionError("Division by zero")
        sign = -1 if (left < 0) ^ (right < 0) else 1
        res = sign * (abs(left) // abs(right))
    elif op == "%":
        if right == 0:
            raise ZeroDivisionError("Modulo by zero")
        sign = -1 if (left < 0) ^ (right < 0) else 1
        trunc_q = sign * (abs(left) // abs(right))
        res = left - trunc_q * right
    elif op == "^":
        if right < 0:
            if left == 0:
                raise ZeroDivisionError("Division by zero (0 to negative power)")
            return 0 if abs(left) != 1 else (1 if left == 1 or right % 2 == 0 else -1)
        if right > 64 or (abs(left) > 1024 and right > 10):
            raise OverflowError("Exponent exceeds safe educational range.")
        res = int(left ** right)
    else:
        raise ValueError(f"Unsupported operator {op!r}")
    if res.bit_length() > 2048:
        raise OverflowError("Intermediate value exceeds safe educational bit-length (2048 bits).")
    return res


def postfix_eval(rec: Recorder, config: dict):
    expr = _str_param(config["params"], "expression", "5 1 2 + 4 * + 3 -")
    tokens = _tokenize_rpn_or_pn(expr)
    if not tokens:
        rec.emit_structure("empty", "Empty postfix expression.", 1, "stack", [])
        return {"value": None, "tokens": []}
    stack: list[int] = []
    for tok in tokens:
        rec.step()
        if tok in ("+", "-", "*", "/", "%", "^"):
            if len(stack) < 2:
                rec.emit_structure("error", f"Stack underflow on operator {tok}.", 4, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": "Invalid postfix expression"}
            right = stack.pop()
            left = stack.pop()
            try:
                val = _apply_op(tok, left, right)
            except (ZeroDivisionError, OverflowError) as exc:
                rec.emit_structure("error", str(exc), 4, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": str(exc)}
            stack.append(val)
            rec.emit_structure("apply", f"{left} {tok} {right} = {val}.", 4, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], writes=1)
        else:
            try:
                num = int(tok)
            except ValueError:
                rec.emit_structure("error", f"Invalid token {tok!r}.", 3, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": f"Invalid token {tok!r}"}
            if num.bit_length() > 2048:
                rec.emit_structure("error", "Operand exceeds safe bit-length.", 3, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": "Operand exceeds safe bit-length"}
            stack.append(num)
            rec.emit_structure("push", f"Push operand {num}.", 3, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], writes=1)
    if len(stack) != 1:
        rec.emit_structure("error", "Malformed postfix expression (unused operands remain).", 5, "stack", stack.copy())
        return {"value": None, "tokens": tokens, "error": "Malformed postfix expression"}
    return {"value": stack[0], "tokens": tokens}


def prefix_eval(rec: Recorder, config: dict):
    expr = _str_param(config["params"], "expression", "- + 8 / 6 3 2")
    tokens = _tokenize_rpn_or_pn(expr)
    if not tokens:
        rec.emit_structure("empty", "Empty prefix expression.", 1, "stack", [])
        return {"value": None, "tokens": []}
    stack: list[int] = []
    for tok in reversed(tokens):
        rec.step()
        if tok in ("+", "-", "*", "/", "%", "^"):
            if len(stack) < 2:
                rec.emit_structure("error", f"Stack underflow on operator {tok}.", 4, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": "Invalid prefix expression"}
            left = stack.pop()
            right = stack.pop()
            try:
                val = _apply_op(tok, left, right)
            except (ZeroDivisionError, OverflowError) as exc:
                rec.emit_structure("error", str(exc), 4, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": str(exc)}
            stack.append(val)
            rec.emit_structure("apply", f"{left} {tok} {right} = {val}.", 4, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], writes=1)
        else:
            try:
                num = int(tok)
            except ValueError:
                rec.emit_structure("error", f"Invalid token {tok!r}.", 3, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": f"Invalid token {tok!r}"}
            if num.bit_length() > 2048:
                rec.emit_structure("error", "Operand exceeds safe bit-length.", 3, "stack", stack.copy())
                return {"value": None, "tokens": tokens, "error": "Operand exceeds safe bit-length"}
            stack.append(num)
            rec.emit_structure("push", f"Push operand {num}.", 3, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], writes=1)
    if len(stack) != 1:
        rec.emit_structure("error", "Malformed prefix expression (unused operands remain).", 5, "stack", stack.copy())
        return {"value": None, "tokens": tokens, "error": "Malformed prefix expression"}
    return {"value": stack[0], "tokens": tokens}


def balanced_parens(rec: Recorder, config: dict):
    expr = _str_param(config["params"], "expression", "{[()()]}")
    pairs = {")": "(", "]": "[", "}": "{"}
    openers = set(pairs.values())
    stack: list[str] = []
    for idx, ch in enumerate(expr):
        rec.step()
        if ch in openers:
            stack.append(ch)
            rec.emit_structure("push", f"Push opener {ch!r} at {idx}.", 2, "stack", stack.copy(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], extra={"pos": idx})
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                rec.emit_structure("mismatch", f"Mismatch {ch!r} at index {idx}.", 4, "stack", stack.copy(), extra={"mismatch": idx})
                return {"balanced": False, "mismatch_index": idx}
            stack.pop()
            rec.emit_structure("match", f"Matched {ch!r} at index {idx}.", 5, "stack", stack.copy(), pointers={"top": len(stack) - 1 if stack else None}, extra={"pos": idx})
    if stack:
        rec.emit_structure("unclosed", "Unclosed opener remains on stack.", 6, "stack", stack.copy(), pointers={"top": len(stack) - 1})
        return {"balanced": False, "mismatch_index": len(expr)}
    rec.emit_structure("balanced", "All brackets balanced.", 6, "stack", [], extra={"balanced": True})
    return {"balanced": True, "mismatch_index": None}


def _mono_neighbor(rec: Recorder, arr: list[int], *, reverse_dir: bool, find_greater: bool) -> list[int]:
    n = len(arr)
    if not arr:
        rec.emit_structure("empty", "Empty input array.", 1, "stack", [])
        return []
    ans = [-1] * n
    stack: list[int] = []
    indices = range(n - 1, -1, -1) if reverse_dir else range(n)
    for i in indices:
        rec.step()
        comps = 0
        while stack:
            comps += 1
            if (arr[stack[-1]] <= arr[i]) if find_greater else (arr[stack[-1]] >= arr[i]):
                rec.step()
                stack.pop()
            else:
                break
        if stack:
            ans[i] = arr[stack[-1]]
        stack.append(i)
        rec.emit_structure(
            "mono",
            f"Index {i} ({arr[i]}) -> {ans[i]}.",
            4,
            "stack",
            [arr[k] for k in stack],
            pointers={"top": len(stack) - 1},
            active_indices=[len(stack) - 1],
            extra={"i": i, "answer_i": ans[i]},
            comparisons=comps,
        )
    return ans


def next_greater(rec: Recorder, config: dict):
    arr = _int_list_param(config["params"], "values", [4, 5, 2, 25, 7, 8])
    return _mono_neighbor(rec, arr, reverse_dir=True, find_greater=True)


def next_smaller(rec: Recorder, config: dict):
    arr = _int_list_param(config["params"], "values", [4, 8, 5, 2, 25])
    return _mono_neighbor(rec, arr, reverse_dir=True, find_greater=False)


def prev_greater(rec: Recorder, config: dict):
    arr = _int_list_param(config["params"], "values", [10, 4, 2, 20, 40, 12, 30])
    return _mono_neighbor(rec, arr, reverse_dir=False, find_greater=True)


def prev_smaller(rec: Recorder, config: dict):
    arr = _int_list_param(config["params"], "values", [1, 6, 4, 10, 2, 5])
    return _mono_neighbor(rec, arr, reverse_dir=False, find_greater=False)


def stock_span(rec: Recorder, config: dict):
    prices = _int_list_param(config["params"], "prices", [100, 80, 60, 70, 60, 75, 85])
    if not prices:
        rec.emit_structure("empty", "No prices provided.", 1, "stack", [])
        return []
    spans: list[int] = []
    stack: list[int] = []
    for i, price in enumerate(prices):
        rec.step()
        comps = 0
        while stack:
            comps += 1
            if prices[stack[-1]] <= price:
                rec.step()
                stack.pop()
            else:
                break
        span = i + 1 if not stack else i - stack[-1]
        spans.append(span)
        stack.append(i)
        rec.emit_structure(
            "span",
            f"Day {i} price {price} -> span {span}.",
            4,
            "stack",
            [{"label": f"d{k}:{prices[k]}", "index": k, "price": prices[k]} for k in stack],
            pointers={"top": len(stack) - 1},
            active_indices=[len(stack) - 1],
            extra={"day": i, "span": span},
            comparisons=comps,
        )
    return spans


def largest_histogram(rec: Recorder, config: dict):
    heights = _int_list_param(config["params"], "heights", [2, 1, 5, 6, 2, 3])
    if not heights:
        rec.emit_structure("empty", "Empty histogram has area 0.", 1, "stack", [])
        return {"max_area": 0, "left": 0, "right": -1, "height": 0}
    stack: list[int] = []
    best_area = 0
    best_l = 0
    best_r = -1
    best_h = 0
    for i in range(len(heights) + 1):
        rec.step()
        curr_h = heights[i] if i < len(heights) else 0
        term_comp = 0
        while stack:
            if heights[stack[-1]] > curr_h:
                rec.step()
                h_idx = stack.pop()
                h = heights[h_idx]
                left = stack[-1] + 1 if stack else 0
                width = i - left
                area = h * width
                if area > best_area:
                    best_area, best_l, best_r, best_h = area, left, i - 1, h
                rec.emit_structure(
                    "pop_bar",
                    f"Height {h} across [{left}, {i - 1}] gives area {area} (best {best_area}).",
                    4,
                    "stack",
                    [{"label": f"[{k}]:{heights[k]}", "index": k, "height": heights[k]} for k in stack],
                    pointers={"top": len(stack) - 1 if stack else None},
                    active_indices=[len(stack) - 1] if stack else [],
                    extra={"best_area": best_area},
                    comparisons=1,
                )
            else:
                term_comp = 1
                break
        if i < len(heights):
            stack.append(i)
            rec.emit_structure(
                "push_bar",
                f"Push bar [{i}] height {curr_h}.",
                5,
                "stack",
                [{"label": f"[{k}]:{heights[k]}", "index": k, "height": heights[k]} for k in stack],
                pointers={"top": len(stack) - 1},
                active_indices=[len(stack) - 1],
                extra={"best_area": best_area},
                comparisons=term_comp,
            )
        elif term_comp:
            rec.counts["comparisons"] += term_comp
    return {"max_area": best_area, "left": best_l, "right": best_r, "height": best_h}


def min_stack(rec: Recorder, config: dict):
    ops = _ops_param(
        config["params"],
        "operations",
        [["push", 5], ["push", 2], ["push", 7], ["getMin"], ["push", 1], ["getMin"], ["pop"], ["getMin"], ["top"]],
    )
    stack: list[tuple[int, int]] = []
    outputs: list[int | None] = []

    def items_view() -> list[dict]:
        return [{"label": f"{v} (min={m})", "val": v, "min": m} for v, m in stack]

    if not ops:
        rec.emit_structure("empty", "No min-stack operations provided.", 1, "stack", [])
        return {"outputs": outputs, "stack": [], "current_min": None}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd == "push" and len(op) >= 2:
            val = op[1]
            if type(val) is not int:
                outputs.append(None)
                rec.emit_structure("invalid", "Min-stack push expects an integer value.", 2, "stack", items_view())
                continue
            cur_min = val if not stack else min(val, stack[-1][1])
            stack.append((val, cur_min))
            outputs.append(None)
            rec.emit_structure("push", f"Push {val}; min={cur_min}.", 2, "stack", items_view(), pointers={"top": len(stack) - 1}, active_indices=[len(stack) - 1], extra={"min": cur_min}, writes=1)
        elif cmd == "pop":
            val = stack.pop()[0] if stack else None
            outputs.append(val)
            rec.emit_structure("pop", f"Pop -> {val}.", 3, "stack", items_view(), pointers={"top": len(stack) - 1 if stack else None}, extra={"min": stack[-1][1] if stack else None})
        elif cmd in ("top", "peek"):
            val = stack[-1][0] if stack else None
            outputs.append(val)
            rec.emit_structure("top", f"Top -> {val}.", 4, "stack", items_view(), pointers={"top": len(stack) - 1 if stack else None}, active_indices=[len(stack) - 1] if stack else [])
        elif cmd in ("getmin", "get_min", "min"):
            val = stack[-1][1] if stack else None
            outputs.append(val)
            rec.emit_structure("get_min", f"getMin -> {val}.", 5, "stack", items_view(), pointers={"top": len(stack) - 1 if stack else None}, active_indices=[len(stack) - 1] if stack else [], extra={"min": val})
    return {
        "outputs": outputs,
        "stack": [v for v, _ in stack],
        "current_min": stack[-1][1] if stack else None,
    }


def monotonic_stack(rec: Recorder, config: dict):
    params = config["params"]
    arr = _int_list_param(params, "values", [3, 1, 4, 1, 5, 9, 2, 6])
    raw_order = _str_param(params, "order", "increasing").lower()
    decreasing = raw_order == "decreasing"
    canonical_order = "decreasing" if decreasing else "increasing"
    stack: list[int] = []
    popped_trace: list[dict] = []
    if not arr:
        rec.emit_structure("empty", "Empty input array.", 1, "stack", [])
        return {"stack": [], "popped_events": [], "order": canonical_order}
    for i, val in enumerate(arr):
        rec.step()
        popped_here: list[int] = []
        comps = 0
        while stack:
            comps += 1
            if (stack[-1] < val) if decreasing else (stack[-1] > val):
                rec.step()
                popped_here.append(stack.pop())
            else:
                break
        stack.append(val)
        if popped_here:
            popped_trace.append({"by": val, "index": i, "popped": popped_here})
        rec.emit_structure(
            "push",
            f"Push {val} (popped {popped_here}) maintaining {canonical_order} order.",
            4,
            "stack",
            stack.copy(),
            pointers={"top": len(stack) - 1},
            active_indices=[len(stack) - 1],
            extra={"order": canonical_order},
            comparisons=comps,
        )
    return {"stack": stack, "popped_events": popped_trace, "order": canonical_order}


# ---------------------------------------------------------------------------
# 4C. Queues (9 algorithms, category="list_stack_queue", view="structure", input_mode="params")
# ---------------------------------------------------------------------------


def simple_queue(rec: Recorder, config: dict):
    ops = _ops_param(config["params"], "operations", [["enqueue", 10], ["enqueue", 20], ["enqueue", 30], ["front"], ["dequeue"], ["enqueue", 40], ["dequeue"]])
    q: deque = deque()
    outputs: list = []
    if not ops:
        rec.emit_structure("empty", "No queue operations provided.", 1, "queue", [])
        return {"queue": [], "outputs": []}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd in ("enqueue", "push") and len(op) >= 2:
            q.append(op[1])
            outputs.append(op[1])
            items = list(q)
            rec.emit_structure("enqueue", f"Enqueue {op[1]}.", 1, "queue", items, pointers={"front": 0, "rear": len(items) - 1}, active_indices=[len(items) - 1], writes=1)
        elif cmd in ("dequeue", "pop"):
            val = q.popleft() if q else None
            outputs.append(val)
            items = list(q)
            rec.emit_structure("dequeue", f"Dequeue -> {val}.", 2, "queue", items, pointers={"front": 0 if items else None, "rear": len(items) - 1 if items else None}, writes=1 if val is not None else 0)
        elif cmd in ("front", "peek"):
            val = q[0] if q else None
            outputs.append(val)
            items = list(q)
            rec.emit_structure("front", f"Front -> {val}.", 3, "queue", items, pointers={"front": 0 if items else None, "rear": len(items) - 1 if items else None}, active_indices=[0] if items else [])
    return {"queue": list(q), "outputs": outputs}


def circular_queue(rec: Recorder, config: dict):
    params = config["params"]
    capacity = _pos_int_param(params, "capacity", 4)
    ops = _ops_param(
        params,
        "operations",
        [["enqueue", 10], ["enqueue", 20], ["enqueue", 30], ["dequeue"], ["enqueue", 40], ["enqueue", 50], ["enqueue", 60], ["dequeue"]],
    )
    if capacity <= 0 or capacity > MAX_ITEMS:
        rec.emit_structure("invalid", f"Circular queue capacity {capacity} must be in 1..{MAX_ITEMS}.", 1, "queue", [], pointers={"capacity": capacity})
        return {"buffer": [], "front": -1, "rear": -1, "size": 0, "outputs": []}
    buf: list[int | None] = [None] * capacity
    front = 0
    rear = -1
    count = 0
    outputs: list = []

    def slots() -> list[str]:
        return [str(v) if v is not None else "∅" for v in buf]

    if not ops:
        rec.emit_structure("empty", "No circular-queue operations provided.", 1, "queue", slots(), pointers={"capacity": capacity, "size": 0})
        return {"buffer": buf, "front": front, "rear": rear, "size": count, "outputs": outputs}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd in ("enqueue", "push") and len(op) >= 2:
            if type(op[1]) is not int:
                outputs.append(False)
                rec.emit_structure("invalid", "Circular queue expects integer items.", 2, "queue", slots(), pointers={"front": front, "rear": rear, "size": count})
                continue
            if count == capacity:
                outputs.append(False)
                rec.emit_structure("full", f"Queue full; cannot enqueue {op[1]}.", 2, "queue", slots(), pointers={"front": front, "rear": rear}, extra={"size": count})
            else:
                rear = (rear + 1) % capacity
                buf[rear] = op[1]
                count += 1
                outputs.append(True)
                rec.emit_structure("enqueue", f"Enqueue {op[1]} at slot {rear}.", 3, "queue", slots(), pointers={"front": front, "rear": rear}, active_indices=[rear], extra={"size": count}, writes=1)
        elif cmd in ("dequeue", "pop"):
            if count == 0:
                outputs.append(None)
                rec.emit_structure("empty", "Queue empty; dequeue -> None.", 4, "queue", slots(), pointers={"front": None, "rear": None}, extra={"size": 0})
            else:
                val = buf[front]
                buf[front] = None
                front = (front + 1) % capacity
                count -= 1
                outputs.append(val)
                rec.emit_structure("dequeue", f"Dequeue {val}; front -> {front}.", 5, "queue", slots(), pointers={"front": front if count else None, "rear": rear if count else None}, extra={"size": count}, writes=1)
    return {"buffer": buf, "front": front, "rear": rear, "size": count, "outputs": outputs}


def deque_ops(rec: Recorder, config: dict):
    ops = _ops_param(config["params"], "operations", [["push_back", 10], ["push_front", 5], ["push_back", 20], ["pop_front"], ["push_front", 1], ["pop_back"]])
    dq: deque = deque()
    outputs: list = []
    if not ops:
        rec.emit_structure("empty", "No deque operations provided.", 1, "deque", [])
        return {"deque": [], "outputs": []}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd == "push_front" and len(op) >= 2:
            dq.appendleft(op[1])
            outputs.append(op[1])
            items = list(dq)
            rec.emit_structure("push_front", f"Push front {op[1]}.", 1, "deque", items, pointers={"front": 0, "rear": len(items) - 1}, active_indices=[0], writes=1)
        elif cmd == "push_back" and len(op) >= 2:
            dq.append(op[1])
            outputs.append(op[1])
            items = list(dq)
            rec.emit_structure("push_back", f"Push back {op[1]}.", 2, "deque", items, pointers={"front": 0, "rear": len(items) - 1}, active_indices=[len(items) - 1], writes=1)
        elif cmd == "pop_front":
            val = dq.popleft() if dq else None
            outputs.append(val)
            items = list(dq)
            rec.emit_structure("pop_front", f"Pop front -> {val}.", 3, "deque", items, pointers={"front": 0 if items else None, "rear": len(items) - 1 if items else None})
        elif cmd == "pop_back":
            val = dq.pop() if dq else None
            outputs.append(val)
            items = list(dq)
            rec.emit_structure("pop_back", f"Pop back -> {val}.", 4, "deque", items, pointers={"front": 0 if items else None, "rear": len(items) - 1 if items else None})
        elif cmd == "front":
            val = dq[0] if dq else None
            outputs.append(val)
            items = list(dq)
            rec.emit_structure("front", f"Front -> {val}.", 1, "deque", items, pointers={"front": 0 if items else None}, active_indices=[0] if items else [])
        elif cmd == "back":
            val = dq[-1] if dq else None
            outputs.append(val)
            items = list(dq)
            rec.emit_structure("back", f"Back -> {val}.", 2, "deque", items, pointers={"rear": len(items) - 1 if items else None}, active_indices=[len(items) - 1] if items else [])
    return {"deque": list(dq), "outputs": outputs}


def priority_queue_ops(rec: Recorder, config: dict):
    params = config["params"]
    mode = _str_param(params, "mode", "min").lower()
    is_max = mode == "max"
    canon_mode = "max" if is_max else "min"
    ops = _ops_param(params, "operations", [["push", 30], ["push", 10], ["push", 20], ["peek"], ["pop"], ["push", 5], ["pop"]])
    heap: list[int] = []
    outputs: list[int | None] = []

    def display_heap() -> list[int]:
        return [-x if is_max else x for x in heap]

    def heappush_idx(item: int) -> int:
        heap.append(item)
        idx = len(heap) - 1
        while idx > 0:
            parent = (idx - 1) >> 1
            if heap[idx] < heap[parent]:
                heap[idx], heap[parent] = heap[parent], heap[idx]
                idx = parent
            else:
                break
        return idx

    if not ops:
        rec.emit_structure("empty", "No priority-queue operations provided.", 1, "queue", [], extra={"mode": canon_mode})
        return {"heap": [], "outputs": [], "mode": canon_mode}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd in ("push", "enqueue") and len(op) >= 2:
            val = op[1]
            if type(val) is not int:
                outputs.append(None)
                rec.emit_structure("invalid", "Priority queue expects integer keys.", 2, "queue", display_heap(), extra={"mode": canon_mode})
                continue
            inserted_idx = heappush_idx(-val if is_max else val)
            outputs.append(None)
            items = display_heap()
            rec.emit_structure("push", f"Push {val} into {canon_mode} heap and sift up to index {inserted_idx}.", 2, "queue", items, pointers={"top": 0}, active_indices=[inserted_idx], extra={"mode": canon_mode}, writes=1)
        elif cmd in ("pop", "dequeue"):
            val = (-heapq.heappop(heap) if is_max else heapq.heappop(heap)) if heap else None
            outputs.append(val)
            items = display_heap()
            rec.emit_structure("pop", f"Pop -> {val}.", 3, "queue", items, pointers={"top": 0 if items else None}, extra={"mode": canon_mode})
        elif cmd in ("peek", "top"):
            val = (-heap[0] if is_max else heap[0]) if heap else None
            outputs.append(val)
            items = display_heap()
            rec.emit_structure("peek", f"Peek -> {val}.", 4, "queue", items, pointers={"top": 0 if items else None}, active_indices=[0] if items else [], extra={"mode": canon_mode})
    return {"heap": display_heap(), "outputs": outputs, "mode": canon_mode}


def queue_using_stacks(rec: Recorder, config: dict):
    ops = _ops_param(config["params"], "operations", [["enqueue", 1], ["enqueue", 2], ["enqueue", 3], ["dequeue"], ["enqueue", 4], ["peek"], ["dequeue"]])
    in_stack: list = []
    out_stack: list = []
    outputs: list = []

    def logical_queue() -> list:
        return list(reversed(out_stack)) + in_stack

    def transfer() -> None:
        if not out_stack:
            while in_stack:
                rec.step()
                out_stack.append(in_stack.pop())

    if not ops:
        rec.emit_structure("empty", "No queue-using-stacks operations provided.", 1, "queue", [])
        return {"queue": [], "outputs": []}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd in ("enqueue", "push") and len(op) >= 2:
            in_stack.append(op[1])
            outputs.append(op[1])
            items = logical_queue()
            rec.emit_structure("enqueue", f"Push {op[1]} onto in_stack.", 1, "queue", items, pointers={"in_stack": in_stack.copy(), "out_stack": out_stack.copy()}, active_indices=[len(items) - 1], writes=1)
        elif cmd in ("dequeue", "pop"):
            transfer()
            val = out_stack.pop() if out_stack else None
            outputs.append(val)
            items = logical_queue()
            rec.emit_structure("dequeue", f"Pop from out_stack -> {val}.", 3, "queue", items, pointers={"in_stack": in_stack.copy(), "out_stack": out_stack.copy()})
        elif cmd in ("peek", "front"):
            transfer()
            val = out_stack[-1] if out_stack else None
            outputs.append(val)
            items = logical_queue()
            rec.emit_structure("peek", f"Front via out_stack -> {val}.", 4, "queue", items, pointers={"in_stack": in_stack.copy(), "out_stack": out_stack.copy()}, active_indices=[0] if items else [])
    return {"queue": logical_queue(), "outputs": outputs}


def stack_using_queues(rec: Recorder, config: dict):
    ops = _ops_param(config["params"], "operations", [["push", 10], ["push", 20], ["push", 30], ["top"], ["pop"], ["push", 40], ["pop"]])
    q: deque = deque()
    outputs: list = []
    if not ops:
        rec.emit_structure("empty", "No stack-using-queues operations provided.", 1, "stack", [])
        return {"stack": [], "outputs": []}
    for op in ops:
        rec.step()
        cmd = str(op[0]).lower()
        if cmd == "push" and len(op) >= 2:
            q.append(op[1])
            rotations = len(q) - 1
            for _ in range(rotations):
                q.append(q.popleft())
            outputs.append(op[1])
            items = list(q)
            rec.emit_structure("push", f"Push {op[1]} and rotate {rotations} prior element(s) so {op[1]} sits at queue front (stack top).", 2, "stack", items, pointers={"top": 0}, active_indices=[0], writes=rotations + 1)
        elif cmd == "pop":
            val = q.popleft() if q else None
            outputs.append(val)
            items = list(q)
            rec.emit_structure("pop", f"Pop front -> {val}.", 3, "stack", items, pointers={"top": 0 if items else None})
        elif cmd in ("top", "peek"):
            val = q[0] if q else None
            outputs.append(val)
            items = list(q)
            rec.emit_structure("top", f"Top -> {val}.", 4, "stack", items, pointers={"top": 0 if items else None}, active_indices=[0] if items else [])
    return {"stack": list(q), "outputs": outputs}


def sliding_window_max(rec: Recorder, config: dict):
    params = config["params"]
    arr = _int_list_param(params, "values", [1, 3, -1, -3, 5, 3, 6, 7])
    k = _pos_int_param(params, "k", 3)
    n = len(arr)
    if n == 0 or k <= 0 or k > n:
        rec.emit_structure("empty", f"No valid windows for len={n}, k={k}.", 1, "deque", [], extra={"k": k})
        return []
    dq: deque[int] = deque()
    out: list[int] = []
    for i, val in enumerate(arr):
        rec.step()
        while dq and dq[0] <= i - k:
            dq.popleft()
        comps = 0
        while dq:
            comps += 1
            if arr[dq[-1]] <= val:
                rec.step()
                dq.pop()
            else:
                break
        dq.append(i)
        if i >= k - 1:
            out.append(arr[dq[0]])
        rec.emit_structure(
            "window",
            f"Index {i} ({val}); deque={[arr[idx] for idx in dq]}.",
            5,
            "deque",
            [arr[idx] for idx in dq],
            pointers={"front": 0, "rear": len(dq) - 1},
            active_indices=[0],
            extra={"window_max": arr[dq[0]] if i >= k - 1 else None},
            comparisons=comps,
        )
    return out


def first_non_repeating_stream(rec: Recorder, config: dict):
    raw_stream = config["params"].get("stream", "aabcbd")
    if isinstance(raw_stream, list):
        stream = "".join(str(x) for x in raw_stream)
        if len(stream) > MAX_ITEMS:
            raise ValueError(f"Stream length must be at most {MAX_ITEMS} characters.")
    elif isinstance(raw_stream, str):
        stream = raw_stream[:MAX_ITEMS]
    else:
        stream = "aabcbd"
    freq: dict[str, int] = {}
    q: deque[str] = deque()
    out: list[str] = []
    for ch in stream:
        rec.step()
        freq[ch] = freq.get(ch, 0) + 1
        q.append(ch)
        while q and freq[q[0]] > 1:
            rec.step()
            q.popleft()
        ans = q[0] if q else "#"
        out.append(ans)
        items = list(q)
        rec.emit_structure(
            "stream",
            f"Read {ch!r} -> first non-repeating is {ans!r}.",
            4,
            "queue",
            items,
            pointers={"front": 0 if items else None},
            active_indices=[0] if items else [],
            extra={"char": ch, "first_unique": ans, "output": "".join(out)},
        )
    if not stream:
        rec.emit_structure("empty", "Empty stream.", 1, "queue", [], extra={"output": ""})
    return "".join(out)


def monotonic_queue(rec: Recorder, config: dict):
    params = config["params"]
    arr = _int_list_param(params, "values", [4, 2, 7, 5, 8, 3, 6])
    mode = _str_param(params, "mode", "decreasing").lower()
    k = _pos_int_param(params, "k", 3)
    increasing = mode == "increasing"
    dq: deque[int] = deque()
    extrema: list[int] = []
    if not arr:
        rec.emit_structure("empty", "Empty input array.", 1, "deque", [])
        return {"queue": [], "window_extrema": [], "mode": "increasing" if increasing else "decreasing"}
    for i, val in enumerate(arr):
        rec.step()
        if k > 0:
            while dq and dq[0] <= i - k:
                dq.popleft()
        comps = 0
        while dq:
            comps += 1
            if (arr[dq[-1]] >= val) if increasing else (arr[dq[-1]] <= val):
                rec.step()
                dq.pop()
            else:
                break
        dq.append(i)
        if k <= 0 or i >= k - 1:
            extrema.append(arr[dq[0]])
        rec.emit_structure(
            "enqueue",
            f"Insert {val}; {'min' if increasing else 'max'} front is {arr[dq[0]]}.",
            4,
            "deque",
            [arr[idx] for idx in dq],
            pointers={"front": 0, "rear": len(dq) - 1},
            active_indices=[0],
            extra={"extremum": arr[dq[0]], "mode": "increasing" if increasing else "decreasing"},
            comparisons=comps,
        )
    return {
        "queue": [arr[idx] for idx in dq],
        "window_extrema": extrema,
        "mode": "increasing" if increasing else "decreasing",
    }


# ---------------------------------------------------------------------------
# Catalog metadata and Runner mapping
# ---------------------------------------------------------------------------


def _build_catalog() -> dict[str, Algorithm]:
    def sort_spec(title: str, best: str, avg: str, worst: str, space: str, note: str, code: tuple[str, ...], family: str = "comparison", defaults: dict | None = None) -> Algorithm:
        return Algorithm(
            title=title,
            category="sort",
            best=best,
            average=avg,
            worst=worst,
            space=space,
            note=note,
            pseudocode=code,
            family=family,
            view="array",
            input_mode="array",
            defaults=defaults,
            tags=("sorting", family),
        )

    def search_spec(
        title: str,
        best: str,
        avg: str,
        worst: str,
        space: str,
        note: str,
        code: tuple[str, ...],
        *,
        sorted_input: bool = False,
        view: str = "array",
        family: str = "divide-and-conquer",
        default_target: int = 15,
        defaults: dict | None = None,
    ) -> Algorithm:
        prereqs = ("Ascending sorted array",) if sorted_input else ()
        return Algorithm(
            title=title,
            category="search",
            best=best,
            average=avg,
            worst=worst,
            space=space,
            note=note,
            pseudocode=code,
            parameter_default=default_target,
            sorted_input=sorted_input,
            family=family,
            view=view,
            input_mode="array",
            defaults=defaults,
            prerequisites=prereqs,
            tags=("searching", family),
        )

    def array_spec(
        title: str,
        best: str,
        avg: str,
        worst: str,
        space: str,
        note: str,
        code: tuple[str, ...],
        *,
        parameter: str | None = None,
        default: int = 3,
        family: str = "array",
        defaults: dict | None = None,
    ) -> Algorithm:
        return Algorithm(
            title=title,
            category="array",
            best=best,
            average=avg,
            worst=worst,
            space=space,
            note=note,
            pseudocode=code,
            parameter=parameter,
            parameter_default=default,
            family=family,
            view="array",
            input_mode="array",
            defaults=defaults,
            tags=("arrays", family),
        )

    def lsq_spec(
        title: str,
        best: str,
        avg: str,
        worst: str,
        space: str,
        note: str,
        code: tuple[str, ...],
        *,
        family: str,
        params: dict,
        tags: tuple[str, ...],
    ) -> Algorithm:
        return Algorithm(
            title=title,
            category="list_stack_queue",
            best=best,
            average=avg,
            worst=worst,
            space=space,
            note=note,
            pseudocode=code,
            family=family,
            view="structure",
            input_mode="params",
            defaults={"params": params},
            tags=tags,
        )

    return {
        # --- Sorting (8) ---
        "cycle_sort": sort_spec(
            "Cycle sort",
            "O(n²)",
            "O(n²)",
            "O(n²)",
            "O(1)",
            "In-place unstable sort that minimizes the total number of main-array writes by rotating permutation cycles directly.",
            (
                "for cycle_start from 0 to n - 2:",
                "    item = values[cycle_start]; pos = cycle_start",
                "    count items strictly smaller than item to find pos",
                "    if pos == cycle_start: continue",
                "    skip equal elements after pos",
                "    swap item with values[pos]",
                "    while pos != cycle_start:",
                "        recompute pos by counting smaller elements",
                "        skip equal elements after pos",
                "        swap item with values[pos]",
            ),
        ),
        "tree_sort": sort_spec(
            "Tree sort (BST)",
            "O(n log n)",
            "O(n log n)",
            "O(n²)",
            "O(n)",
            "Inserts every key into a binary search tree with duplicate counts and writes back in sorted order via iterative in-order traversal.",
            (
                "root = null",
                "for each value in values:",
                "    insert value into BST (increment count on equal)",
                "push left spine onto traversal stack",
                "while stack is non-empty:",
                "    pop node; write node.val count times; visit right",
            ),
            family="tree",
        ),
        "pigeonhole": sort_spec(
            "Pigeonhole sort",
            "O(n + range)",
            "O(n + range)",
            "O(n + range)",
            "O(n + range)",
            "Stable distribution sort placing keys into range = max - min + 1 pigeonholes (capped at 4096) and flattening in order.",
            (
                "find minimum and maximum values",
                "allocate size = max - min + 1 pigeonholes",
                "for each value:",
                "    append value to hole[value - min]",
                "flatten non-empty pigeonholes back into array",
            ),
            family="distribution",
            defaults={"values": [8, 3, 2, 7, 4, 6, 8]},
        ),
        "tim_sort": sort_spec(
            "Tim sort",
            "O(n)",
            "O(n log n)",
            "O(n log n)",
            "O(n)",
            "Adaptive hybrid of natural run detection, descending-run reversal, insertion sort up to min_run, and balanced stack merging. Stable.",
            (
                "compute min_run from length n",
                "scan natural ascending or strictly descending run",
                "if descending: reverse run in place",
                "extend short run to min_run via insertion sort",
                "push (start, length) onto run stack",
                "while stack violates balance invariant:",
                "    merge adjacent runs on stack",
                "collapse all remaining runs to finish",
            ),
            family="hybrid",
        ),
        "intro_sort": sort_spec(
            "Intro sort",
            "O(n log n)",
            "O(n log n)",
            "O(n log n)",
            "O(log n)",
            "Hybrid quicksort with median-of-three pivot that falls back to heapsort beyond depth 2*log2(n) and insertion sort on tiny ranges.",
            (
                "depth_limit = 2 * floor(log2(n))",
                "if range size <= 4: insertion_sort(range)",
                "if depth_limit == 0:",
                "    heapsort(range)",
                "choose median-of-three pivot",
                "partition range; recurse on smaller, loop on larger",
            ),
            family="hybrid",
        ),
        "bitonic_sort": sort_spec(
            "Bitonic sort",
            "O(n log² n)",
            "O(n log² n)",
            "O(n log² n)",
            "O(log n)",
            "Sorting network adapted for arbitrary (including non-power-of-2) array lengths by splitting at n//2 and merging with greatest power of 2 < count.",
            (
                "bitonic_sort(low, count, dir):",
                "    m = count // 2",
                "    sort [low, low + m) in opposite dir; [low + m, low + count) in dir",
                "    bitonic_merge(low, count, dir) using k = largest power of 2 < count",
                "    compare pairs (i, i + k) for direction",
                "    swap if out of order; recurse on k and count - k",
            ),
            family="network",
        ),
        "strand_sort": sort_spec(
            "Strand sort",
            "O(n)",
            "O(n²)",
            "O(n²)",
            "O(n)",
            "Repeatedly extracts non-decreasing sorted strands from the remaining items and merges each strand into the sorted output.",
            (
                "while remaining items exist:",
                "    start strand with first remaining item",
                "    if item >= strand[-1]: append to strand",
                "    remove extracted items from remaining",
                "    merge strand into sorted output",
                "write sorted prefix + remaining back to array",
            ),
        ),
        "pancake_sort": sort_spec(
            "Pancake sort",
            "O(n²)",
            "O(n²)",
            "O(n²)",
            "O(1)",
            "Sorts using only prefix reversals: moves each remaining maximum to index 0, then flips it into its final position.",
            (
                "for size from n down to 2:",
                "    find index max_idx of maximum in [0, size - 1]",
                "    if max_idx != size - 1:",
                "        if max_idx > 0: flip prefix [0, max_idx]",
                "        flip prefix [0, size - 1]",
            ),
        ),
        # --- Searching (6) ---
        "recursive_binary": search_spec(
            "Binary search · recursive",
            "O(1)",
            "O(log n)",
            "O(log n)",
            "O(log n)",
            "Recursively halves an ascending array and returns a matching index or -1.",
            (
                "if low > high: return -1",
                "mid = (low + high) // 2",
                "compare values[mid] with target",
                "if equal: return mid",
                "recurse left or right half",
            ),
            sorted_input=True,
            default_target=15,
            defaults={"values": [2, 5, 8, 12, 15, 19, 23]},
        ),
        "iterative_binary": search_spec(
            "Binary search · iterative",
            "O(1)",
            "O(log n)",
            "O(log n)",
            "O(1)",
            "Iteratively narrows [low, high] on ascending input and returns a matching index or -1.",
            (
                "low = 0; high = n - 1",
                "while low <= high:",
                "    mid = (low + high) // 2",
                "    compare values[mid] with target",
                "    if equal: return mid; else narrow half",
                "return -1",
            ),
            sorted_input=True,
            default_target=15,
            defaults={"values": [2, 5, 8, 12, 15, 19, 23]},
        ),
        "lower_bound_search": search_spec(
            "Lower bound search",
            "O(log n)",
            "O(log n)",
            "O(log n)",
            "O(1)",
            "Finds the first index i with values[i] >= target; returns that first matching index if equal, or -1 (recording insertion point).",
            (
                "low = 0; high = n",
                "while low < high:",
                "    mid = (low + high) // 2",
                "    if values[mid] < target: low = mid + 1",
                "    else: high = mid",
                "if low < n and values[low] == target: return low",
                "return -1",
            ),
            sorted_input=True,
            default_target=15,
            defaults={"values": [2, 5, 15, 15, 15, 19, 23]},
        ),
        "upper_bound_search": search_spec(
            "Upper bound search",
            "O(log n)",
            "O(log n)",
            "O(log n)",
            "O(1)",
            "Finds the first index i with values[i] > target; returns last matching index i - 1 when present, or -1.",
            (
                "low = 0; high = n",
                "while low < high:",
                "    mid = (low + high) // 2",
                "    if values[mid] <= target: low = mid + 1",
                "    else: high = mid",
                "if low > 0 and values[low - 1] == target: return low - 1",
                "return -1",
            ),
            sorted_input=True,
            default_target=15,
            defaults={"values": [2, 5, 15, 15, 15, 19, 23]},
        ),
        "hash_search": search_spec(
            "Hash table search (chaining)",
            "O(1)*",
            "O(1)*",
            "O(n)",
            "O(n)",
            "Hashes keys into 7 separate-chaining buckets and probes target % 7 to return a matching index or -1. Works on unsorted input. *O(1) table lookup after O(n) setup.",
            (
                "allocate 7 chaining buckets",
                "insert each (value, index) into bucket value % 7",
                "compute target_bucket = target % 7",
                "probe chain at target_bucket",
                "if key == target: return stored index",
                "return -1",
            ),
            sorted_input=False,
            view="structure",
            family="hashing",
            default_target=15,
            defaults={"values": [14, 29, 7, 42, 15, 29, 3]},
        ),
        "bst_search": search_spec(
            "BST search",
            "O(1)",
            "O(log n)*",
            "O(n)",
            "O(n)",
            "Builds a binary search tree iteratively from arbitrary input and descends left/right to return a matching index or -1. *O(log n) lookup after tree setup.",
            (
                "if input empty: return -1",
                "insert unique (value, first_index) nodes into BST",
                "curr = root",
                "while curr != null:",
                "    if target == curr.val: return curr.index",
                "    elif target < curr.val: curr = curr.left; else curr = curr.right",
                "return -1",
            ),
            sorted_input=False,
            view="structure",
            family="tree",
            default_target=15,
            defaults={"values": [25, 15, 35, 10, 18, 30, 40]},
        ),
        # --- Arrays (10) ---
        "array_insertion": array_spec(
            "Array insertion",
            "O(n)",
            "O(n)",
            "O(n)",
            "O(1)*",
            "Finds the first index >= target (or end), shifts trailing elements right, and writes target into place.",
            (
                "scan from 0 to find first index pos with values[pos] >= target",
                "append slot at end of array",
                "shift elements [pos, n - 1] right by 1",
                "write target at values[pos]",
                "return updated array",
            ),
            parameter="Value to insert",
            default=4,
            defaults={"values": [1, 3, 5, 7, 9]},
        ),
        "array_deletion": array_spec(
            "Array deletion",
            "O(n)",
            "O(n)",
            "O(n)",
            "O(1)*",
            "Finds the first occurrence of target, shifts following elements left, and shrinks the array by 1.",
            (
                "scan for first index pos with values[pos] == target",
                "if not found: return unchanged array",
                "else:",
                "    shift elements [pos + 1, n - 1] left by 1",
                "    pop trailing slot and return array",
            ),
            parameter="Value to delete",
            default=3,
            defaults={"values": [4, 1, 3, 7, 3, 9]},
        ),
        "difference_array": array_spec(
            "Difference array range update",
            "O(n)",
            "O(n)",
            "O(n)",
            "O(n)",
            "Constructs a difference array, adds delta (= target or 5) over the middle range [l, r] in O(1), and reconstructs via prefix sum.",
            (
                "if empty: return []",
                "diff[0] = a[0]; diff[i] = a[i] - a[i - 1]",
                "diff[l] += delta; if r + 1 < n: diff[r + 1] -= delta",
                "reconstruct updated values via running prefix sum",
                "write each updated value",
            ),
            parameter="Delta value",
            default=5,
            family="prefix",
            defaults={"values": [10, 20, 30, 40, 50]},
        ),
        "two_pointer_pair": array_spec(
            "Two-pointer pair sum",
            "O(n)",
            "O(n log n)",
            "O(n log n)",
            "O(n)",
            "Sorts (value, original_index) pairs if needed and converges left/right pointers to find two distinct indices summing to target.",
            (
                "sort pairs (value, original_index) if unsorted",
                "left = 0; right = n - 1",
                "while left < right:",
                "    compare sorted[left] + sorted[right] with target",
                "    if equal: return original indices; else move inward",
            ),
            parameter="Target sum",
            default=9,
            family="two-pointers",
            defaults={"values": [1, 2, 4, 6, 8, 11]},
        ),
        "dutch_national_flag": array_spec(
            "Dutch national flag · 3-way partition",
            "O(n)",
            "O(n)",
            "O(n)",
            "O(1)",
            "Single-pass 3-way partition into (< pivot), (== pivot), and (> pivot) regions around pivot (= target or 1).",
            (
                "low = 0; mid = 0; high = n - 1",
                "while mid <= high:",
                "    compare values[mid] with pivot",
                "    if < pivot: swap(low, mid); low += 1; mid += 1",
                "    if == pivot: mid += 1",
                "    if > pivot: swap(mid, high); high -= 1",
            ),
            parameter="Pivot value",
            default=1,
            family="two-pointers",
            defaults={"values": [2, 0, 2, 1, 1, 0]},
        ),
        "max_product_subarray": array_spec(
            "Maximum product subarray",
            "O(n)",
            "O(n)",
            "O(n)",
            "O(1)",
            "Tracks both cur_max and cur_min products at every step so sign flips from negative numbers are captured accurately.",
            (
                "cur_max = cur_min = best = values[0]",
                "for each remaining x:",
                "    new_max = max(x, cur_max * x, cur_min * x)",
                "    new_min = min(x, cur_max * x, cur_min * x)",
                "    best = max(best, new_max)",
            ),
            family="dp",
            defaults={"values": [2, 3, -2, 4, -1]},
        ),
        "binary_search_answer": array_spec(
            "Binary search on answer (split/ship k)",
            "O(n log S)",
            "O(n log S)",
            "O(n log S)",
            "O(1)",
            "Finds the minimum capacity so contiguous partitions fit within k groups. Returns None gracefully when k <= 0.",
            (
                "if k <= 0: return null",
                "low = max(values); high = sum of positive values",
                "while low <= high:",
                "    mid = (low + high) // 2; count greedy partitions",
                "    if partitions <= k: save answer, high = mid - 1; else low = mid + 1",
            ),
            parameter="Partitions k",
            default=3,
            family="binary-search",
            defaults={"values": [7, 2, 5, 10, 8]},
        ),
        "next_permutation": array_spec(
            "Next lexicographical permutation",
            "O(1)",
            "O(n)",
            "O(n)",
            "O(1)",
            "Finds the rightmost ascent pivot, swaps with the smallest greater suffix element, and reverses the suffix (wraps descending arrays).",
            (
                "find largest i with values[i] < values[i + 1]",
                "if i >= 0:",
                "    find largest j > i with values[j] > values[i]",
                "    swap(i, j)",
                "reverse suffix [i + 1, n - 1]",
            ),
            family="permutation",
            defaults={"values": [1, 3, 5, 4, 2]},
        ),
        "inversion_count": array_spec(
            "Inversion count (merge sort)",
            "O(n log n)",
            "O(n log n)",
            "O(n log n)",
            "O(n)",
            "Counts all pairs (i < j) with values[i] > values[j] by adding len(left) - i whenever a right-half key merges first.",
            (
                "split [low, high) at mid",
                "recursively count inversions in left and right halves",
                "merge sorted halves:",
                "    if left[i] <= right[j]: write left[i]",
                "    else: add (len(left) - i) inversions; write right[j]",
                "write remaining tail elements",
            ),
            family="divide-and-conquer",
            defaults={"values": [8, 4, 2, 1, 5]},
        ),
        "quickselect": array_spec(
            "Quickselect (kth smallest)",
            "O(n)",
            "O(n)",
            "O(n²)",
            "O(1)",
            "Finds the 1-based kth smallest value using median-of-three 3-way partitioning. Returns None if k is out of [1, n].",
            (
                "if k < 1 or k > n: return null",
                "if low == high: return values[low]",
                "pick median-of-three pivot",
                "3-way partition into < pivot, == pivot, > pivot",
                "return pivot if k - 1 in [lt, gt], else narrow side",
            ),
            parameter="k (1-based)",
            default=3,
            family="divide-and-conquer",
            defaults={"values": [7, 10, 4, 3, 20, 15]},
        ),
        # --- Linked Lists (18) ---
        "sll_traversal": lsq_spec(
            "Singly linked list · traversal",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Walks from head via .next pointers visiting every node until null.",
            ("if head is null: return []", "curr = head", "while curr is not null: visit curr.val; curr = curr.next"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40, 50]},
            tags=("linked-list", "traversal"),
        ),
        "dll_traversal": lsq_spec(
            "Doubly linked list · forward & backward traversal",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Walks forward from head to tail via .next, then backward from tail to head via .prev.",
            ("if empty: return", "walk curr = head -> tail via curr.next", "set curr = tail", "walk curr = tail -> head via curr.prev"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40]},
            tags=("linked-list", "doubly-linked"),
        ),
        "cll_traversal": lsq_spec(
            "Circular linked list · traversal",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Starts at head and loops with .next until returning to the head node.",
            ("if head is null: return []", "curr = head", "visit curr.val; curr = curr.next; stop when curr == head"),
            family="linked-list",
            params={"nodes": [5, 15, 25, 35]},
            tags=("linked-list", "circular"),
        ),
        "ll_insert_begin": lsq_spec(
            "Linked list · insert at beginning",
            "O(1)", "O(1)", "O(1)", "O(1)",
            "Creates a new node, points its .next to current head, and updates head in O(1).",
            ("allocate node(value)", "node.next = head", "head = node"),
            family="linked-list",
            params={"nodes": [20, 30, 40], "value": 10},
            tags=("linked-list", "insertion"),
        ),
        "ll_insert_end": lsq_spec(
            "Linked list · insert at end",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Traverses to the tail node (or sets head when empty) and links the new node at the end.",
            ("allocate node(value)", "if head is null: head = node", "while curr.next is not null: curr = curr.next", "attach new node", "curr.next = node"),
            family="linked-list",
            params={"nodes": [10, 20, 30], "value": 40},
            tags=("linked-list", "insertion"),
        ),
        "ll_insert_pos": lsq_spec(
            "Linked list · insert at position",
            "O(1)", "O(n)", "O(n)", "O(1)",
            "Clamps position into [0, n], advances to predecessor position - 1, and splices the new node.",
            ("clamp position into [0, n]", "if position == 0: prepend at head", "walk curr to position - 1", "node.next = curr.next", "curr.next = node"),
            family="linked-list",
            params={"nodes": [10, 20, 40, 50], "value": 30, "position": 2},
            tags=("linked-list", "insertion"),
        ),
        "ll_delete_begin": lsq_spec(
            "Linked list · delete at beginning",
            "O(1)", "O(1)", "O(1)", "O(1)",
            "Removes the head node by advancing head = head.next.",
            ("if head is null: return null", "deleted = head.val", "head = head.next; return deleted"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40]},
            tags=("linked-list", "deletion"),
        ),
        "ll_delete_end": lsq_spec(
            "Linked list · delete at end",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Finds the penultimate node and sets its .next pointer to null.",
            ("if head is null: return null", "if head.next is null: head = null; return val", "curr = head", "while curr.next.next is not null: curr = curr.next", "curr.next = null"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40]},
            tags=("linked-list", "deletion"),
        ),
        "ll_delete_pos": lsq_spec(
            "Linked list · delete at position",
            "O(1)", "O(n)", "O(n)", "O(1)",
            "Deletes the node at 0-based position by bypassing curr.next = curr.next.next; returns None if out of bounds.",
            ("if out of bounds: return null", "if pos == 0: head = head.next", "walk curr to pos - 1", "target = curr.next", "curr.next = target.next"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40], "position": 2},
            tags=("linked-list", "deletion"),
        ),
        "ll_reverse_iter": lsq_spec(
            "Linked list · reverse (iterative)",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Reverses all .next pointers in-place using three pointers (prev, curr, next).",
            ("prev = null; curr = head", "while curr is not null:", "    nxt = curr.next", "    curr.next = prev", "    prev = curr; curr = nxt", "head = prev"),
            family="linked-list",
            params={"nodes": [1, 2, 3, 4, 5]},
            tags=("linked-list", "reversal"),
        ),
        "ll_reverse_rec": lsq_spec(
            "Linked list · reverse (recursive)",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Recurses to the tail for new_head and flips node.next.next = node while unwinding.",
            ("if head is null: return null", "if node.next is null: return node", "new_head = reverse(node.next)", "node.next.next = node; node.next = null", "return new_head"),
            family="linked-list",
            params={"nodes": [1, 2, 3, 4, 5]},
            tags=("linked-list", "recursion"),
        ),
        "floyd_cycle_detection": lsq_spec(
            "Floyd cycle detection (tortoise & hare)",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Advances slow by 1 and fast by 2 to detect a loop, then resets slow to head to locate the exact cycle entry node.",
            ("if empty: return false", "slow = head; fast = head", "while fast and fast.next: slow += 1, fast += 2", "if fast reached null: return false", "reset p1 = head, advance p1 and p2 by 1", "while p1 != p2: advance both", "return cycle_start = p1"),
            family="linked-list",
            params={"nodes": [1, 2, 3, 4, 5, 6], "cycle_index": 2},
            tags=("linked-list", "two-pointers", "cycle"),
        ),
        "ll_middle_node": lsq_spec(
            "Linked list · middle node (slow & fast)",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Moves slow by 1 and fast by 2; returns the middle node (second middle for even lengths).",
            ("if head is null: return null", "slow = head; fast = head", "while fast and fast.next: slow = slow.next; fast = fast.next.next", "return slow"),
            family="linked-list",
            params={"nodes": [10, 20, 30, 40, 50, 60]},
            tags=("linked-list", "two-pointers"),
        ),
        "ll_remove_loop": lsq_spec(
            "Linked list · detect and remove loop",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Finds the loop start via Floyd's algorithm, walks around the cycle to its predecessor, and breaks tail.next = null.",
            ("if empty: return", "detect meeting point with slow/fast", "if no meeting: return linear list", "find loop_start from head and meeting", "walk tail around loop until tail.next == loop_start", "set tail.next = null", "return clean linear list"),
            family="linked-list",
            params={"nodes": [1, 2, 3, 4, 5], "cycle_index": 1},
            tags=("linked-list", "cycle"),
        ),
        "ll_merge_sorted": lsq_spec(
            "Linked list · merge two sorted lists",
            "O(n + m)", "O(n + m)", "O(n + m)", "O(1)",
            "Uses a dummy sentinel and tail pointer to splice the smaller head node from two sorted linked lists.",
            ("create dummy sentinel; tail = dummy", "while p1 and p2:", "    pick smaller of p1, p2", "    attach to tail.next and advance", "attach remaining tail", "return dummy.next"),
            family="linked-list",
            params={"list1": [1, 4, 7, 10], "list2": [2, 3, 6, 8, 9]},
            tags=("linked-list", "merge"),
        ),
        "ll_intersection": lsq_spec(
            "Linked list · intersection node (two pointers)",
            "O(n + m)", "O(n + m)", "O(n + m)", "O(1)",
            "Traverses both lists switching heads upon reaching null so both pointers equalize path lengths and meet at the shared node.",
            ("pA = headA; pB = headB", "while pA != pB:", "    pA = pA.next if pA else headB", "    pB = pB.next if pB else headA", "return intersection node", "return null if disjoint"),
            family="linked-list",
            params={"prefix_a": [1, 2], "prefix_b": [9, 8, 7], "shared": [10, 20, 30]},
            tags=("linked-list", "two-pointers"),
        ),
        "ll_palindrome": lsq_spec(
            "Linked list · palindrome check",
            "O(n)", "O(n)", "O(n)", "O(1)",
            "Finds the midpoint, reverses the second half in-place, compares node values symmetrically, and restores the list.",
            ("if length <= 1: return true", "find middle node via slow/fast", "reverse second half starting at slow.next", "compare first half and reversed second half", "restore second half and return result"),
            family="linked-list",
            params={"nodes": [1, 2, 3, 2, 1]},
            tags=("linked-list", "two-pointers"),
        ),
        "lru_cache": lsq_spec(
            "LRU cache (doubly linked list + hash map)",
            "O(1)", "O(1)", "O(1)", "O(cap)",
            "Maintains MRU-to-LRU order in a doubly linked list with O(1) hash map lookups and evicts the tail entry when over capacity.",
            ("map key -> DLL node", "get(key): if hit, move node to MRU front", "if hit: return value", "if miss: return -1", "put(key, val): ignore if capacity <= 0", "update or insert at MRU front; evict LRU tail if full"),
            family="cache",
            params={"capacity": 3, "operations": [["put", 1, 10], ["put", 2, 20], ["get", 1], ["put", 3, 30], ["put", 4, 40], ["get", 2], ["get", 3]]},
            tags=("linked-list", "cache", "hashing"),
        ),
        # --- Stacks (14) ---
        "stack_ops": lsq_spec(
            "Stack operations (push, pop, peek, traverse)",
            "O(1)", "O(1)", "O(n)", "O(n)",
            "LIFO stack supporting push, pop, peek, and top-to-bottom traversal with safe empty underflow handling.",
            ("push x: append x to top", "pop: remove and return top (or null)", "peek: inspect top without removing", "traverse: list items from top down"),
            family="stack",
            params={"operations": [["push", 10], ["push", 20], ["peek"], ["push", 30], ["pop"], ["traverse"], ["pop"]]},
            tags=("stack", "lifo"),
        ),
        "infix_to_postfix": lsq_spec(
            "Infix to postfix (Shunting Yard)",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Converts infix expressions with + - * / ^ and parentheses into postfix using operator precedence and right-associative ^.",
            ("tokenize expression", "operands go straight to output", "push '(' onto operator stack", "pop stack to output by precedence/associativity", "')' pops until matching '('", "pop remaining operators at end", "return postfix expression"),
            family="stack",
            params={"expression": "A+B*(C^D-E)^(F+G*H)-I"},
            tags=("stack", "expression"),
        ),
        "infix_to_prefix": lsq_spec(
            "Infix to prefix conversion",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Reverses tokens swapping parentheses, runs postfix conversion with adjusted associativity, and reverses the output into prefix.",
            ("reverse infix tokens and swap '(' with ')'", "operands go to output", "on operator: pop according to reversed associativity", "emit stack snapshot", "pop remaining operators", "reverse output tokens for prefix"),
            family="stack",
            params={"expression": "(A-B/C)*(A/K-L)"},
            tags=("stack", "expression"),
        ),
        "postfix_eval": lsq_spec(
            "Postfix expression evaluation",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Evaluates space-separated or single-digit RPN tokens using a value stack with truncating integer division.",
            ("if empty: return null", "scan tokens left to right", "if operand: push int(token)", "if operator: pop right then left, push left op right"),
            family="stack",
            params={"expression": "5 1 2 + 4 * + 3 -"},
            tags=("stack", "expression"),
        ),
        "prefix_eval": lsq_spec(
            "Prefix expression evaluation",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Scans Polish notation tokens right-to-left, popping left then right operand on each operator.",
            ("if empty: return null", "scan tokens right to left", "if operand: push int(token)", "if operator: pop left then right, push left op right"),
            family="stack",
            params={"expression": "- + 8 / 6 3 2"},
            tags=("stack", "expression"),
        ),
        "balanced_parens": lsq_spec(
            "Balanced parentheses checker",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Pushes opening brackets (, [, { and verifies every closing bracket matches the stack top.",
            ("initialize empty stack", "on opener: push bracket", "on closer: check stack top matches opener", "if mismatch: return false with index", "pop matched opener", "return true iff stack is empty"),
            family="stack",
            params={"expression": "{[()()]}"},
            tags=("stack", "brackets"),
        ),
        "next_greater": lsq_spec(
            "Next greater element",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Scans right-to-left with a decreasing monotonic stack to find the nearest strictly greater value to the right (-1 if none).",
            ("ans = [-1] * n; stack = []", "for i from n - 1 down to 0:", "    pop stack while arr[top] <= arr[i]", "    ans[i] = arr[top] if stack else -1; push i"),
            family="monotonic-stack",
            params={"values": [4, 5, 2, 25, 7, 8]},
            tags=("stack", "monotonic"),
        ),
        "next_smaller": lsq_spec(
            "Next smaller element",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Scans right-to-left with an increasing monotonic stack to find the nearest strictly smaller value to the right (-1 if none).",
            ("ans = [-1] * n; stack = []", "for i from n - 1 down to 0:", "    pop stack while arr[top] >= arr[i]", "    ans[i] = arr[top] if stack else -1; push i"),
            family="monotonic-stack",
            params={"values": [4, 8, 5, 2, 25]},
            tags=("stack", "monotonic"),
        ),
        "prev_greater": lsq_spec(
            "Previous greater element",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Scans left-to-right with a decreasing monotonic stack to find the nearest strictly greater value to the left (-1 if none).",
            ("ans = [-1] * n; stack = []", "for i from 0 to n - 1:", "    pop stack while arr[top] <= arr[i]", "    ans[i] = arr[top] if stack else -1; push i"),
            family="monotonic-stack",
            params={"values": [10, 4, 2, 20, 40, 12, 30]},
            tags=("stack", "monotonic"),
        ),
        "prev_smaller": lsq_spec(
            "Previous smaller element",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Scans left-to-right with an increasing monotonic stack to find the nearest strictly smaller value to the left (-1 if none).",
            ("ans = [-1] * n; stack = []", "for i from 0 to n - 1:", "    pop stack while arr[top] >= arr[i]", "    ans[i] = arr[top] if stack else -1; push i"),
            family="monotonic-stack",
            params={"values": [1, 6, 4, 10, 2, 5]},
            tags=("stack", "monotonic"),
        ),
        "stock_span": lsq_spec(
            "Stock span problem",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Uses a monotonic decreasing stack of day indices to compute consecutive prior days with price <= today's price.",
            ("for each day i:", "    pop stack while price[top] <= price[i]", "    span[i] = i + 1 if empty else i - top", "    push i"),
            family="monotonic-stack",
            params={"prices": [100, 80, 60, 70, 60, 75, 85]},
            tags=("stack", "monotonic"),
        ),
        "largest_histogram": lsq_spec(
            "Largest rectangle in histogram",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Maintains an increasing stack of bar indices and computes maximal rectangle area whenever a shorter bar closes prior bars.",
            ("if empty: return area 0", "iterate bars 0..n (with trailing 0 sentinel)", "while stack top bar > current height:", "    pop bar h; width = i - (stack[-1] + 1); update max_area", "push current bar index"),
            family="monotonic-stack",
            params={"heights": [2, 1, 5, 6, 2, 3]},
            tags=("stack", "monotonic"),
        ),
        "min_stack": lsq_spec(
            "Min stack (O(1) getMin)",
            "O(1)", "O(1)", "O(1)", "O(n)",
            "Stores (value, prefix_min) pairs so push, pop, top, and getMin all run in constant O(1) time.",
            ("initialize stack of (value, current_min)", "push x: cur_min = min(x, top_min); push (x, cur_min)", "pop: remove top pair", "top: return top value", "getMin: return top current_min"),
            family="stack",
            params={"operations": [["push", 5], ["push", 2], ["push", 7], ["getMin"], ["push", 1], ["getMin"], ["pop"], ["getMin"], ["top"]]},
            tags=("stack", "design"),
        ),
        "monotonic_stack": lsq_spec(
            "Monotonic stack builder",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Maintains a strictly/non-strictly increasing or decreasing stack by popping violating elements before each push.",
            ("for each value in input:", "    while stack top violates monotonic order:", "        pop violating element", "    push value onto stack"),
            family="monotonic-stack",
            params={"values": [3, 1, 4, 1, 5, 9, 2, 6], "order": "increasing"},
            tags=("stack", "monotonic"),
        ),
        # --- Queues (9) ---
        "simple_queue": lsq_spec(
            "Simple FIFO queue",
            "O(1)", "O(1)", "O(1)", "O(n)",
            "First-in, first-out queue supporting enqueue at rear, dequeue from front, and front peek.",
            ("enqueue x: append x to rear", "dequeue: pop from front (or null)", "front: inspect oldest element"),
            family="queue",
            params={"operations": [["enqueue", 10], ["enqueue", 20], ["enqueue", 30], ["front"], ["dequeue"], ["enqueue", 40], ["dequeue"]]},
            tags=("queue", "fifo"),
        ),
        "circular_queue": lsq_spec(
            "Circular queue (ring buffer)",
            "O(1)", "O(1)", "O(1)", "O(cap)",
            "Fixed-capacity ring buffer advancing front and rear indices modulo capacity while tracking occupancy count.",
            ("if capacity <= 0: stop", "enqueue: fail if size == cap", "rear = (rear + 1) % cap; buf[rear] = x; size += 1", "dequeue: fail if size == 0", "val = buf[front]; front = (front + 1) % cap; size -= 1"),
            family="queue",
            params={"capacity": 4, "operations": [["enqueue", 10], ["enqueue", 20], ["enqueue", 30], ["dequeue"], ["enqueue", 40], ["enqueue", 50], ["enqueue", 60], ["dequeue"]]},
            tags=("queue", "circular"),
        ),
        "deque_ops": lsq_spec(
            "Double-ended queue (deque)",
            "O(1)", "O(1)", "O(1)", "O(n)",
            "Supports O(1) push_front, push_back, pop_front, and pop_back at both ends.",
            ("push_front x: insert at front", "push_back x: append at rear", "pop_front: remove front element", "pop_back: remove rear element"),
            family="deque",
            params={"operations": [["push_back", 10], ["push_front", 5], ["push_back", 20], ["pop_front"], ["push_front", 1], ["pop_back"]]},
            tags=("queue", "deque"),
        ),
        "priority_queue_ops": lsq_spec(
            "Priority queue (binary heap)",
            "O(1)", "O(log n)", "O(log n)", "O(n)",
            "Binary heap priority queue (min-heap or max-heap mode) extracting the highest-priority key in O(log n).",
            ("configure min or max heap", "push x: heappush into binary heap", "pop: heappop root extreme key", "peek: inspect heap[0]"),
            family="heap",
            params={"mode": "min", "operations": [["push", 30], ["push", 10], ["push", 20], ["peek"], ["pop"], ["push", 5], ["pop"]]},
            tags=("queue", "heap"),
        ),
        "queue_using_stacks": lsq_spec(
            "Queue using two stacks",
            "O(1)*", "O(1)*", "O(n)", "O(n)",
            "Simulates FIFO semantics with an input stack and an output stack; lazy transfer yields amortized O(1) dequeue.",
            ("enqueue x: push onto in_stack", "if out_stack empty: transfer all in_stack items", "dequeue: pop from out_stack", "peek: read out_stack top"),
            family="queue",
            params={"operations": [["enqueue", 1], ["enqueue", 2], ["enqueue", 3], ["dequeue"], ["enqueue", 4], ["peek"], ["dequeue"]]},
            tags=("queue", "stack"),
        ),
        "stack_using_queues": lsq_spec(
            "Stack using a single queue",
            "O(1)", "O(n)", "O(n)", "O(n)",
            "Rotates all prior queue elements behind each newly pushed element so the queue front acts as LIFO top.",
            ("enqueue x at back", "rotate len(q) - 1 older items to back", "pop: dequeue front element", "top: inspect front element"),
            family="stack",
            params={"operations": [["push", 10], ["push", 20], ["push", 30], ["top"], ["pop"], ["push", 40], ["pop"]]},
            tags=("stack", "queue"),
        ),
        "sliding_window_max": lsq_spec(
            "Sliding window maximum (monotonic deque)",
            "O(n)", "O(n)", "O(n)", "O(k)",
            "Keeps a decreasing deque of candidate indices inside window [i - k + 1, i] to emit every window maximum in O(n) total time.",
            ("if k <= 0 or k > n: return []", "evict front index if <= i - k", "pop back indices with smaller/equal values", "push i; once i >= k - 1 emit arr[dq[0]]", "repeat for all elements"),
            family="monotonic-queue",
            params={"values": [1, 3, -1, -3, 5, 3, 6, 7], "k": 3},
            tags=("queue", "deque", "sliding-window"),
        ),
        "first_non_repeating_stream": lsq_spec(
            "First non-repeating character in a stream",
            "O(n)", "O(n)", "O(n)", "O(A)",
            "Tracks character frequencies and a FIFO queue of candidates, popping repeated heads until the first unique char or '#' remains.",
            ("if stream empty: return ''", "increment freq[ch]; enqueue ch", "while queue front has freq > 1: pop front", "emit queue[0] if non-empty else '#'"),
            family="queue",
            params={"stream": "aabcbd"},
            tags=("queue", "stream"),
        ),
        "monotonic_queue": lsq_spec(
            "Monotonic queue (min / max sliding deque)",
            "O(n)", "O(n)", "O(n)", "O(n)",
            "Maintains a monotonic deque (decreasing max-queue or increasing min-queue) optionally bounded by window size k.",
            ("evict expired front index if window k > 0", "pop back indices violating monotonic order", "push current index i", "record front extremum"),
            family="monotonic-queue",
            params={"values": [4, 2, 7, 5, 8, 3, 6], "mode": "decreasing", "k": 3},
            tags=("queue", "deque", "monotonic"),
        ),
    }


DSA_LINEAR_CATALOG: dict[str, Algorithm] = _build_catalog()

DSA_LINEAR_RUNNERS: dict[str, Callable] = {
    key: globals()[key] for key in DSA_LINEAR_CATALOG
}
