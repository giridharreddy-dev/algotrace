# Algorithms

All entries listed here execute locally in both pure Python (CLI / Flask-free stdlib HTTP server) and the browser Pyodide WebAssembly edition (`dist-browser/`).

Total catalog entries: **401** across **13** active categories.

CLI usage:

```bash
python -m algotrace list
python -m algotrace run --algorithm binary --values 2,5,8,12,16,23 --target 12
python -m algotrace serve --port 8000
```

## Sorting · 22

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `bubble` | Bubble sort | O(n) | O(n²) | O(n²) | O(1) | `array` |
| `insertion` | Insertion sort | O(n) | O(n²) | O(n²) | O(1) | `array` |
| `selection` | Selection sort | O(n²) | O(n²) | O(n²) | O(1) | `array` |
| `merge` | Merge sort | O(n log n) | O(n log n) | O(n log n) | O(n) | `array` |
| `quick` | Quicksort | O(n log n) | O(n log n)* | O(n²) | O(log n) | `array` |
| `heap` | Heap sort | O(n)* | O(n log n) | O(n log n) | O(1) | `array` |
| `shell` | Shell sort | O(n log n) | Gap-dependent | O(n²) | O(1) | `array` |
| `counting` | Counting sort | O(n + k) | O(n + k) | O(n + k) | O(k) | `array` |
| `radix` | Radix sort · LSD base 10 | O(d(n + 10)) | O(d(n + 10)) | O(d(n + 10)) | O(n + 10) | `array` |
| `bucket` | Bucket sort | O(n) | O(n)* | O(n²) | O(n) | `array` |
| `cocktail` | Cocktail shaker sort | O(n) | O(n²) | O(n²) | O(1) | `array` |
| `comb` | Comb sort | O(n log n) | Gap-dependent | O(n²) | O(1) | `array` |
| `gnome` | Gnome sort | O(n) | O(n²) | O(n²) | O(1) | `array` |
| `odd_even` | Odd-even transposition sort | O(n) | O(n²) | O(n²) | O(1) | `array` |
| `cycle_sort` | Cycle sort | O(n²) | O(n²) | O(n²) | O(1) | `array` |
| `tree_sort` | Tree sort (BST) | O(n log n) | O(n log n) | O(n²) | O(n) | `array` |
| `pigeonhole` | Pigeonhole sort | O(n + range) | O(n + range) | O(n + range) | O(n + range) | `array` |
| `tim_sort` | Tim sort | O(n) | O(n log n) | O(n log n) | O(n) | `array` |
| `intro_sort` | Intro sort | O(n log n) | O(n log n) | O(n log n) | O(log n) | `array` |
| `bitonic_sort` | Bitonic sort | O(n log² n) | O(n log² n) | O(n log² n) | O(log n) | `array` |
| `strand_sort` | Strand sort | O(n) | O(n²) | O(n²) | O(n) | `array` |
| `pancake_sort` | Pancake sort | O(n²) | O(n²) | O(n²) | O(1) | `array` |

### Bubble sort

Adjacent swaps move the largest remaining value right. An unchanged pass stops early. Stable.

Identifier: `bubble` · Input mode: `array` · View: `array` · Tags: `sorting`, `stable`

```text
for end from length - 1 down to 1:
    changed = false
    for i from 0 to end - 1:
        compare values[i] and values[i + 1]
        if out of order: swap; changed = true
    if unchanged: stop
```

### Insertion sort

Insert each value into a sorted prefix. Good for small or nearly sorted inputs. Stable.

Identifier: `insertion` · Input mode: `array` · View: `array` · Tags: `sorting`, `stable`

```text
for i from 1 to length - 1:
    key = values[i]; j = i - 1
    while j >= 0 and values[j] > key:
        values[j + 1] = values[j]; j -= 1
    values[j + 1] = key
```

### Selection sort

Find the smallest remaining value, then put it at the front. This swap-based implementation is not stable.

Identifier: `selection` · Input mode: `array` · View: `array` · Tags: `sorting`

```text
for start from 0 to length - 2:
    minimum = start
    for i from start + 1 to length - 1:
        if values[i] < values[minimum]: minimum = i
    if minimum differs: swap with start
```

### Merge sort

Recursively split and merge sorted halves. Stable. Auxiliary copies and the call stack are omitted from the main-array write counter.

Identifier: `merge` · Input mode: `array` · View: `array` · Tags: `sorting`, `divide-and-conquer`, `stable`

```text
sort(low, high):
    if interval has at most one value: return
    mid = (low + high) // 2
    sort(low, mid); sort(mid, high)
    copy both sorted halves
    compare fronts; write smaller to values
    write any remaining values
```

### Quicksort

Lomuto partition with the final value as pivot. *Average assumes random input order. Smaller-part recursion bounds stack depth; equal/sorted keys can still cost quadratic work. Not stable.

Identifier: `quick` · Input mode: `array` · View: `array`

```text
choose final value as pivot
scan: move keys <= pivot to the left
put pivot at its final position
recurse on the smaller partition
iterate over the larger partition
```

### Heap sort

Build a max heap; move its root to the end and restore the heap. *All-equal keys permit early-stop sifts and linear best-case work here. Not stable.

Identifier: `heap` · Input mode: `array` · View: `array`

```text
build max heap from bottom to top
swap root with final unsorted value
sift the new root down
repeat for the smaller heap
```

### Shell sort

Uses gaps n//2, n//4, …, 1 with gapped insertion. Complexity depends on the gap sequence. Not stable.

Identifier: `shell` · Input mode: `array` · View: `array`

```text
gap = n // 2
perform insertion sort across each gap
halve the gap
stop after gap 1
```

### Counting sort

k = max - min + 1, capped at 4096. Supports negative values by an offset. Reconstructs integer keys; it does not preserve attached-record order. Distribution work is not captured by key comparisons alone.

Identifier: `counting` · Input mode: `array` · View: `array`

```text
find minimum and maximum
count each key at key - minimum
visit counts in ascending key order
write each key its recorded number of times
```

### Radix sort · LSD base 10

Stable digit buckets. Subtract the minimum to support signed integers; d is the number of digits in the shifted maximum. Auxiliary bucket work is not key comparison work.

Identifier: `radix` · Input mode: `array` · View: `array`

```text
find minimum; use key - minimum for digits
for each digit, from least significant:
    distribute keys into 10 stable buckets
    flatten buckets back into the array
```

### Bucket sort

n numeric-range buckets, each sorted using insertion sort. *Average assumes uniformly distributed keys. Stable. Bucket writes are auxiliary, not main-array writes.

Identifier: `bucket` · Input mode: `array` · View: `array`

```text
find range; allocate n buckets
distribute keys by their numeric range
insertion-sort each bucket
flatten buckets into the main array
```

### Cocktail shaker sort

Bubble in both directions, settling a value at either end per sweep. Stable.

Identifier: `cocktail` · Input mode: `array` · View: `array`

```text
sweep left to right, swapping inversions
reduce the right boundary
sweep right to left, swapping inversions
increase the left boundary; stop if unchanged
```

### Comb sort

Shrink a comparison gap by about 1.3; finish with adjacent passes until unchanged. Not stable. Average bounds depend on the gap policy.

Identifier: `comb` · Input mode: `array` · View: `array`

```text
gap = n; changed = true
shrink gap to max(1, gap * 10 // 13)
compare and swap keys separated by gap
repeat until gap 1 has no swaps
```

### Gnome sort

Move forward when neighbors are ordered; otherwise swap and step back. Stable.

Identifier: `gnome` · Input mode: `array` · View: `array`

```text
position = 1
if at start or neighbors ordered: step forward
otherwise: swap neighbors; step backward
stop at the end
```

### Odd-even transposition sort

Alternate odd and even adjacent pairs until neither pass swaps anything. This implementation is sequential. Stable.

Identifier: `odd_even` · Input mode: `array` · View: `array`

```text
repeat:
    compare and swap odd adjacent pairs
    compare and swap even adjacent pairs
stop after a complete unchanged round
```

### Cycle sort

In-place unstable sort that minimizes the total number of main-array writes by rotating permutation cycles directly.

Identifier: `cycle_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `comparison`

```text
for cycle_start from 0 to n - 2:
    item = values[cycle_start]; pos = cycle_start
    count items strictly smaller than item to find pos
    if pos == cycle_start: continue
    skip equal elements after pos
    swap item with values[pos]
    while pos != cycle_start:
        recompute pos by counting smaller elements
        skip equal elements after pos
        swap item with values[pos]
```

### Tree sort (BST)

Inserts every key into a binary search tree with duplicate counts and writes back in sorted order via iterative in-order traversal.

Identifier: `tree_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `tree`

```text
root = null
for each value in values:
    insert value into BST (increment count on equal)
push left spine onto traversal stack
while stack is non-empty:
    pop node; write node.val count times; visit right
```

### Pigeonhole sort

Stable distribution sort placing keys into range = max - min + 1 pigeonholes (capped at 4096) and flattening in order.

Identifier: `pigeonhole` · Input mode: `array` · View: `array` · Tags: `sorting`, `distribution`

```text
find minimum and maximum values
allocate size = max - min + 1 pigeonholes
for each value:
    append value to hole[value - min]
flatten non-empty pigeonholes back into array
```

### Tim sort

Adaptive hybrid of natural run detection, descending-run reversal, insertion sort up to min_run, and balanced stack merging. Stable.

Identifier: `tim_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `hybrid`

```text
compute min_run from length n
scan natural ascending or strictly descending run
if descending: reverse run in place
extend short run to min_run via insertion sort
push (start, length) onto run stack
while stack violates balance invariant:
    merge adjacent runs on stack
collapse all remaining runs to finish
```

### Intro sort

Hybrid quicksort with median-of-three pivot that falls back to heapsort beyond depth 2*log2(n) and insertion sort on tiny ranges.

Identifier: `intro_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `hybrid`

```text
depth_limit = 2 * floor(log2(n))
if range size <= 4: insertion_sort(range)
if depth_limit == 0:
    heapsort(range)
choose median-of-three pivot
partition range; recurse on smaller, loop on larger
```

### Bitonic sort

Sorting network adapted for arbitrary (including non-power-of-2) array lengths by splitting at n//2 and merging with greatest power of 2 < count.

Identifier: `bitonic_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `network`

```text
bitonic_sort(low, count, dir):
    m = count // 2
    sort [low, low + m) in opposite dir; [low + m, low + count) in dir
    bitonic_merge(low, count, dir) using k = largest power of 2 < count
    compare pairs (i, i + k) for direction
    swap if out of order; recurse on k and count - k
```

### Strand sort

Repeatedly extracts non-decreasing sorted strands from the remaining items and merges each strand into the sorted output.

Identifier: `strand_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `comparison`

```text
while remaining items exist:
    start strand with first remaining item
    if item >= strand[-1]: append to strand
    remove extracted items from remaining
    merge strand into sorted output
write sorted prefix + remaining back to array
```

### Pancake sort

Sorts using only prefix reversals: moves each remaining maximum to index 0, then flips it into its final position.

Identifier: `pancake_sort` · Input mode: `array` · View: `array` · Tags: `sorting`, `comparison`

```text
for size from n down to 2:
    find index max_idx of maximum in [0, size - 1]
    if max_idx != size - 1:
        if max_idx > 0: flip prefix [0, max_idx]
        flip prefix [0, size - 1]
```

## Searching · 14

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `linear` | Linear search | O(1) | O(n) | O(n) | O(1) | `array` |
| `binary` | Binary search | O(1) | O(log n) | O(log n) | O(1) | `array` |
| `jump` | Jump search | O(1) | O(√n) | O(√n) | O(1) | `array` |
| `exponential` | Exponential search | O(1) | O(log n) | O(log n) | O(1) | `array` |
| `interpolation` | Interpolation search | O(1) | O(log log n)* | O(n) | O(1) | `array` |
| `ternary` | Ternary search (sorted keys) | O(1) | O(log n) | O(log n) | O(1) | `array` |
| `fibonacci_search` | Fibonacci search | O(log n) | O(log n) | O(log n) | O(1) | `array` |
| `binary_first` | Binary search · first occurrence | O(log n) | O(log n) | O(log n) | O(1) | `array` |
| `recursive_binary` | Binary search · recursive | O(1) | O(log n) | O(log n) | O(log n) | `array` |
| `iterative_binary` | Binary search · iterative | O(1) | O(log n) | O(log n) | O(1) | `array` |
| `lower_bound_search` | Lower bound search | O(log n) | O(log n) | O(log n) | O(1) | `array` |
| `upper_bound_search` | Upper bound search | O(log n) | O(log n) | O(log n) | O(1) | `array` |
| `hash_search` | Hash table search (chaining) | O(1)* | O(1)* | O(n) | O(n) | `structure` |
| `bst_search` | BST search | O(1) | O(log n)* | O(n) | O(n) | `structure` |

### Linear search

Works on unsorted data. Returns the first matching index, or -1.

Identifier: `linear` · Input mode: `array` · View: `array` · Tags: `searching`, `unsorted`

```text
for each index i:
    compare values[i] with target
    if equal: return i
return -1
```

### Binary search

Requires ascending input. Returns one matching index; duplicates need not return the first. Sorting cost is not included.

Identifier: `binary` · Input mode: `array` · View: `array` · Prerequisites: Ascending sorted array · Tags: `searching`, `divide-and-conquer`

```text
low = 0; high = length - 1
while low <= high:
    mid = (low + high) // 2
    compare values[mid] with target
    if equal: return mid
    if smaller: low = mid + 1
    otherwise: high = mid - 1
return -1
```

### Jump search

Jump by √n, then scan the candidate block. Returns the first match. Requires ascending input; preprocessing is excluded.

Identifier: `jump` · Input mode: `array` · View: `array`

```text
step = floor(sqrt(n)); start = 0
jump while block's last key < target
scan this block left to right
return first match, or -1
```

### Exponential search

Double the search bound, then binary-search the bracket. Returns any match. Requires ascending input; preprocessing is excluded.

Identifier: `exponential` · Input mode: `array` · View: `array`

```text
check the first key
double bound while key < target
binary-search the bounded interval
return a match, or -1
```

### Interpolation search

*Average assumes roughly uniform numeric keys. Estimate a probe from key values; equal endpoints are handled. Returns any match. Requires ascending input; preprocessing is excluded.

Identifier: `interpolation` · Input mode: `array` · View: `array`

```text
low = 0; high = n - 1
check target is between endpoint keys
if endpoint keys equal: check that key
estimate probe using target's relative value
compare probe; narrow interval
return a match, or -1
```

### Ternary search (sorted keys)

Split an interval at two probes to find an exact key. This is not unimodal-function optimization. Returns any match. Requires ascending input; preprocessing is excluded.

Identifier: `ternary` · Input mode: `array` · View: `array`

```text
while interval is nonempty:
    select one-third and two-third probes
    compare target with both probes
    retain the only possible third
return -1 if no match
```

### Fibonacci search

Use Fibonacci-sized intervals rather than midpoint division. Returns any match. Requires ascending input; preprocessing is excluded.

Identifier: `fibonacci_search` · Input mode: `array` · View: `array`

```text
grow Fibonacci numbers until F >= n
probe offset + F(previous previous)
if smaller: move offset and shrink right
if larger: shrink left
check the last possible key
return match or -1
```

### Binary search · first occurrence

Keep a match and continue left to locate the first duplicate. Requires ascending input; preprocessing is excluded.

Identifier: `binary_first` · Input mode: `array` · View: `array`

```text
low = 0; high = n - 1; answer = -1
while low <= high:
    compare midpoint with target
    if equal: save answer and continue left
    otherwise: discard an impossible half
return answer
```

### Binary search · recursive

Recursively halves an ascending array and returns a matching index or -1.

Identifier: `recursive_binary` · Input mode: `array` · View: `array` · Prerequisites: Ascending sorted array · Tags: `searching`, `divide-and-conquer`

```text
if low > high: return -1
mid = (low + high) // 2
compare values[mid] with target
if equal: return mid
recurse left or right half
```

### Binary search · iterative

Iteratively narrows [low, high] on ascending input and returns a matching index or -1.

Identifier: `iterative_binary` · Input mode: `array` · View: `array` · Prerequisites: Ascending sorted array · Tags: `searching`, `divide-and-conquer`

```text
low = 0; high = n - 1
while low <= high:
    mid = (low + high) // 2
    compare values[mid] with target
    if equal: return mid; else narrow half
return -1
```

### Lower bound search

Finds the first index i with values[i] >= target; returns that first matching index if equal, or -1 (recording insertion point).

Identifier: `lower_bound_search` · Input mode: `array` · View: `array` · Prerequisites: Ascending sorted array · Tags: `searching`, `divide-and-conquer`

```text
low = 0; high = n
while low < high:
    mid = (low + high) // 2
    if values[mid] < target: low = mid + 1
    else: high = mid
if low < n and values[low] == target: return low
return -1
```

### Upper bound search

Finds the first index i with values[i] > target; returns last matching index i - 1 when present, or -1.

Identifier: `upper_bound_search` · Input mode: `array` · View: `array` · Prerequisites: Ascending sorted array · Tags: `searching`, `divide-and-conquer`

```text
low = 0; high = n
while low < high:
    mid = (low + high) // 2
    if values[mid] <= target: low = mid + 1
    else: high = mid
if low > 0 and values[low - 1] == target: return low - 1
return -1
```

### Hash table search (chaining)

Hashes keys into 7 separate-chaining buckets and probes target % 7 to return a matching index or -1. Works on unsorted input. *O(1) table lookup after O(n) setup.

Identifier: `hash_search` · Input mode: `array` · View: `structure` · Tags: `searching`, `hashing`

```text
allocate 7 chaining buckets
insert each (value, index) into bucket value % 7
compute target_bucket = target % 7
probe chain at target_bucket
if key == target: return stored index
return -1
```

### BST search

Builds a binary search tree iteratively from arbitrary input and descends left/right to return a matching index or -1. *O(log n) lookup after tree setup.

Identifier: `bst_search` · Input mode: `array` · View: `structure` · Tags: `searching`, `tree`

```text
if input empty: return -1
insert unique (value, first_index) nodes into BST
curr = root
while curr != null:
    if target == curr.val: return curr.index
    elif target < curr.val: curr = curr.left; else curr = curr.right
return -1
```

## Arrays · 20

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `kadane` | Maximum subarray · Kadane | O(n) | O(n) | O(n) | O(1) | `array` |
| `prefix_sum` | Prefix sums | O(n) | O(n) | O(n) | O(1)* | `array` |
| `running_max` | Running maximum | O(n) | O(n) | O(n) | O(1)* | `array` |
| `reverse` | Array reversal · two pointers | O(n) | O(n) | O(n) | O(1)* | `array` |
| `rotate` | Array rotation · three reversals | O(1)* | O(n) | O(n) | O(1)* | `array` |
| `deduplicate` | Remove duplicates · hash set | O(n)* | O(n)* | O(n)* | O(n) | `array` |
| `majority` | Majority element · Boyer–Moore | O(n) | O(n) | O(n) | O(1) | `array` |
| `two_sum` | Two sum · hash map | O(n)* | O(n)* | O(n)* | O(n) | `array` |
| `sliding_window` | Maximum fixed-window sum | O(n) | O(n) | O(n) | O(1) | `array` |
| `lis` | Longest increasing subsequence · DP | O(n²) | O(n²) | O(n²) | O(n) | `array` |
| `array_insertion` | Array insertion | O(n) | O(n) | O(n) | O(1)* | `array` |
| `array_deletion` | Array deletion | O(n) | O(n) | O(n) | O(1)* | `array` |
| `difference_array` | Difference array range update | O(n) | O(n) | O(n) | O(n) | `array` |
| `two_pointer_pair` | Two-pointer pair sum | O(n) | O(n log n) | O(n log n) | O(n) | `array` |
| `dutch_national_flag` | Dutch national flag · 3-way partition | O(n) | O(n) | O(n) | O(1) | `array` |
| `max_product_subarray` | Maximum product subarray | O(n) | O(n) | O(n) | O(1) | `array` |
| `binary_search_answer` | Binary search on answer (split/ship k) | O(n log S) | O(n log S) | O(n log S) | O(1) | `array` |
| `next_permutation` | Next lexicographical permutation | O(1) | O(n) | O(n) | O(1) | `array` |
| `inversion_count` | Inversion count (merge sort) | O(n log n) | O(n log n) | O(n log n) | O(n) | `array` |
| `quickselect` | Quickselect (kth smallest) | O(n) | O(n) | O(n²) | O(1) | `array` |

### Maximum subarray · Kadane

Find a nonempty contiguous subarray with maximum sum. Empty input returns sum 0 with null endpoints. Ties keep an earlier discovered optimum.

Identifier: `kadane` · Input mode: `array` · View: `array`

```text
start a sum at the first value
extend the previous sum or start here
update the best sum and endpoints
return sum, start and end
```

### Prefix sums

Each position becomes the sum through that index. *Mutates the working array; the returned copy and recorder snapshots are excluded.

Identifier: `prefix_sum` · Input mode: `array` · View: `array`

```text
total = 0
for each value:
    total += value
    write total at this position
```

### Running maximum

Each position becomes the maximum seen so far. *Mutates the working array; result-copy and trace storage are excluded.

Identifier: `running_max` · Input mode: `array` · View: `array`

```text
best = first value
for each next value: compare with best
write the current best at each position
```

### Array reversal · two pointers

Swap the two endpoints and move inward. *Result-copy and trace storage are excluded.

Identifier: `reverse` · Input mode: `array` · View: `array`

```text
left = 0; right = n - 1
while left < right:
    swap endpoints
    left += 1; right -= 1
```

### Array rotation · three reversals

Positive positions rotate right; negative positions rotate left. Reduce positions modulo n. *Zero effective rotation needs only constant algorithm work; result-copy and trace storage are excluded.

Identifier: `rotate` · Input mode: `array` · View: `array` · Parameter: **Positions (right)** (default `3`)

```text
k = positions modulo n
reverse the whole array
reverse the first k values
reverse the remaining values
```

### Remove duplicates · hash set

Keep first occurrences in input order. *Expected time assumes average constant-time hashing. The chart retains input; the result is a separate list. Hash lookups are not key comparisons.

Identifier: `deduplicate` · Input mode: `array` · View: `array`

```text
seen = set(); output = []
for each value: look it up in seen
if new: remember it and append to output
return output
```

### Majority element · Boyer–Moore

Cancel unequal votes, then verify the candidate occurs more than n/2 times. Returns null when no majority exists.

Identifier: `majority` · Input mode: `array` · View: `array`

```text
candidate = none; votes = 0
if no votes: choose this value
equal value adds a vote; unequal cancels one
count the candidate in a second pass
return it only if count > n // 2
```

### Two sum · hash map

Find two distinct input indices whose values add to the target. *Expected hashing time. Returns the first pair discovered or null. The input is unchanged; hash lookups are not key comparisons.

Identifier: `two_sum` · Input mode: `array` · View: `array` · Parameter: **Target sum** (default `20`)

```text
remembered = map of value to first index
for each index i:
    look up target - values[i]
    if found: return the two indices
    otherwise remember this value
return null
```

### Maximum fixed-window sum

For window size k, add the entering value and subtract the leaving value. Requires 1 <= k <= n. Returns the best sum and its endpoints.

Identifier: `sliding_window` · Input mode: `array` · View: `array` · Parameter: **Window size (k)** (default `3`)

```text
sum the first k values
record that first window
slide: add entering key, subtract leaving key
update best sum and start
return best window
```

### Longest increasing subsequence · DP

Strictly increasing: equal values do not extend a sequence. Dynamic programming stores a length and predecessor per position. Returns a reconstructed sequence. State shows the DP table.

Identifier: `lis` · Input mode: `array` · View: `array`

```text
length[i] = 1; previous[i] = none
for each position i:
    inspect each earlier j
    if values[j] < values[i]: try extending j
reconstruct a best sequence via predecessors
```

### Array insertion

Finds the first index >= target (or end), shifts trailing elements right, and writes target into place.

Identifier: `array_insertion` · Input mode: `array` · View: `array` · Parameter: **Value to insert** (default `4`) · Tags: `arrays`, `array`

```text
scan from 0 to find first index pos with values[pos] >= target
append slot at end of array
shift elements [pos, n - 1] right by 1
write target at values[pos]
return updated array
```

### Array deletion

Finds the first occurrence of target, shifts following elements left, and shrinks the array by 1.

Identifier: `array_deletion` · Input mode: `array` · View: `array` · Parameter: **Value to delete** (default `3`) · Tags: `arrays`, `array`

```text
scan for first index pos with values[pos] == target
if not found: return unchanged array
else:
    shift elements [pos + 1, n - 1] left by 1
    pop trailing slot and return array
```

### Difference array range update

Constructs a difference array, adds delta (= target or 5) over the middle range [l, r] in O(1), and reconstructs via prefix sum.

Identifier: `difference_array` · Input mode: `array` · View: `array` · Parameter: **Delta value** (default `5`) · Tags: `arrays`, `prefix`

```text
if empty: return []
diff[0] = a[0]; diff[i] = a[i] - a[i - 1]
diff[l] += delta; if r + 1 < n: diff[r + 1] -= delta
reconstruct updated values via running prefix sum
write each updated value
```

### Two-pointer pair sum

Sorts (value, original_index) pairs if needed and converges left/right pointers to find two distinct indices summing to target.

Identifier: `two_pointer_pair` · Input mode: `array` · View: `array` · Parameter: **Target sum** (default `9`) · Tags: `arrays`, `two-pointers`

```text
sort pairs (value, original_index) if unsorted
left = 0; right = n - 1
while left < right:
    compare sorted[left] + sorted[right] with target
    if equal: return original indices; else move inward
```

### Dutch national flag · 3-way partition

Single-pass 3-way partition into (< pivot), (== pivot), and (> pivot) regions around pivot (= target or 1).

Identifier: `dutch_national_flag` · Input mode: `array` · View: `array` · Parameter: **Pivot value** (default `1`) · Tags: `arrays`, `two-pointers`

```text
low = 0; mid = 0; high = n - 1
while mid <= high:
    compare values[mid] with pivot
    if < pivot: swap(low, mid); low += 1; mid += 1
    if == pivot: mid += 1
    if > pivot: swap(mid, high); high -= 1
```

### Maximum product subarray

Tracks both cur_max and cur_min products at every step so sign flips from negative numbers are captured accurately.

Identifier: `max_product_subarray` · Input mode: `array` · View: `array` · Tags: `arrays`, `dp`

```text
cur_max = cur_min = best = values[0]
for each remaining x:
    new_max = max(x, cur_max * x, cur_min * x)
    new_min = min(x, cur_max * x, cur_min * x)
    best = max(best, new_max)
```

### Binary search on answer (split/ship k)

Finds the minimum capacity so contiguous partitions fit within k groups. Returns None gracefully when k <= 0.

Identifier: `binary_search_answer` · Input mode: `array` · View: `array` · Parameter: **Partitions k** (default `3`) · Tags: `arrays`, `binary-search`

```text
if k <= 0: return null
low = max(values); high = sum of positive values
while low <= high:
    mid = (low + high) // 2; count greedy partitions
    if partitions <= k: save answer, high = mid - 1; else low = mid + 1
```

### Next lexicographical permutation

Finds the rightmost ascent pivot, swaps with the smallest greater suffix element, and reverses the suffix (wraps descending arrays).

Identifier: `next_permutation` · Input mode: `array` · View: `array` · Tags: `arrays`, `permutation`

```text
find largest i with values[i] < values[i + 1]
if i >= 0:
    find largest j > i with values[j] > values[i]
    swap(i, j)
reverse suffix [i + 1, n - 1]
```

### Inversion count (merge sort)

Counts all pairs (i < j) with values[i] > values[j] by adding len(left) - i whenever a right-half key merges first.

Identifier: `inversion_count` · Input mode: `array` · View: `array` · Tags: `arrays`, `divide-and-conquer`

```text
split [low, high) at mid
recursively count inversions in left and right halves
merge sorted halves:
    if left[i] <= right[j]: write left[i]
    else: add (len(left) - i) inversions; write right[j]
write remaining tail elements
```

### Quickselect (kth smallest)

Finds the 1-based kth smallest value using median-of-three 3-way partitioning. Returns None if k is out of [1, n].

Identifier: `quickselect` · Input mode: `array` · View: `array` · Parameter: **k (1-based)** (default `3`) · Tags: `arrays`, `divide-and-conquer`

```text
if k < 1 or k > n: return null
if low == high: return values[low]
pick median-of-three pivot
3-way partition into < pivot, == pivot, > pivot
return pivot if k - 1 in [lt, gt], else narrow side
```

## Linked Lists, Stacks & Queues · 41

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `sll_traversal` | Singly linked list · traversal | O(n) | O(n) | O(n) | O(1) | `structure` |
| `dll_traversal` | Doubly linked list · forward & backward traversal | O(n) | O(n) | O(n) | O(1) | `structure` |
| `cll_traversal` | Circular linked list · traversal | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_insert_begin` | Linked list · insert at beginning | O(1) | O(1) | O(1) | O(1) | `structure` |
| `ll_insert_end` | Linked list · insert at end | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_insert_pos` | Linked list · insert at position | O(1) | O(n) | O(n) | O(1) | `structure` |
| `ll_delete_begin` | Linked list · delete at beginning | O(1) | O(1) | O(1) | O(1) | `structure` |
| `ll_delete_end` | Linked list · delete at end | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_delete_pos` | Linked list · delete at position | O(1) | O(n) | O(n) | O(1) | `structure` |
| `ll_reverse_iter` | Linked list · reverse (iterative) | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_reverse_rec` | Linked list · reverse (recursive) | O(n) | O(n) | O(n) | O(n) | `structure` |
| `floyd_cycle_detection` | Floyd cycle detection (tortoise & hare) | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_middle_node` | Linked list · middle node (slow & fast) | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_remove_loop` | Linked list · detect and remove loop | O(n) | O(n) | O(n) | O(1) | `structure` |
| `ll_merge_sorted` | Linked list · merge two sorted lists | O(n + m) | O(n + m) | O(n + m) | O(1) | `structure` |
| `ll_intersection` | Linked list · intersection node (two pointers) | O(n + m) | O(n + m) | O(n + m) | O(1) | `structure` |
| `ll_palindrome` | Linked list · palindrome check | O(n) | O(n) | O(n) | O(1) | `structure` |
| `lru_cache` | LRU cache (doubly linked list + hash map) | O(1) | O(1) | O(1) | O(cap) | `structure` |
| `stack_ops` | Stack operations (push, pop, peek, traverse) | O(1) | O(1) | O(n) | O(n) | `structure` |
| `infix_to_postfix` | Infix to postfix (Shunting Yard) | O(n) | O(n) | O(n) | O(n) | `structure` |
| `infix_to_prefix` | Infix to prefix conversion | O(n) | O(n) | O(n) | O(n) | `structure` |
| `postfix_eval` | Postfix expression evaluation | O(n) | O(n) | O(n) | O(n) | `structure` |
| `prefix_eval` | Prefix expression evaluation | O(n) | O(n) | O(n) | O(n) | `structure` |
| `balanced_parens` | Balanced parentheses checker | O(n) | O(n) | O(n) | O(n) | `structure` |
| `next_greater` | Next greater element | O(n) | O(n) | O(n) | O(n) | `structure` |
| `next_smaller` | Next smaller element | O(n) | O(n) | O(n) | O(n) | `structure` |
| `prev_greater` | Previous greater element | O(n) | O(n) | O(n) | O(n) | `structure` |
| `prev_smaller` | Previous smaller element | O(n) | O(n) | O(n) | O(n) | `structure` |
| `stock_span` | Stock span problem | O(n) | O(n) | O(n) | O(n) | `structure` |
| `largest_histogram` | Largest rectangle in histogram | O(n) | O(n) | O(n) | O(n) | `structure` |
| `min_stack` | Min stack (O(1) getMin) | O(1) | O(1) | O(1) | O(n) | `structure` |
| `monotonic_stack` | Monotonic stack builder | O(n) | O(n) | O(n) | O(n) | `structure` |
| `simple_queue` | Simple FIFO queue | O(1) | O(1) | O(1) | O(n) | `structure` |
| `circular_queue` | Circular queue (ring buffer) | O(1) | O(1) | O(1) | O(cap) | `structure` |
| `deque_ops` | Double-ended queue (deque) | O(1) | O(1) | O(1) | O(n) | `structure` |
| `priority_queue_ops` | Priority queue (binary heap) | O(1) | O(log n) | O(log n) | O(n) | `structure` |
| `queue_using_stacks` | Queue using two stacks | O(1)* | O(1)* | O(n) | O(n) | `structure` |
| `stack_using_queues` | Stack using a single queue | O(1) | O(n) | O(n) | O(n) | `structure` |
| `sliding_window_max` | Sliding window maximum (monotonic deque) | O(n) | O(n) | O(n) | O(k) | `structure` |
| `first_non_repeating_stream` | First non-repeating character in a stream | O(n) | O(n) | O(n) | O(A) | `structure` |
| `monotonic_queue` | Monotonic queue (min / max sliding deque) | O(n) | O(n) | O(n) | O(n) | `structure` |

### Singly linked list · traversal

Walks from head via .next pointers visiting every node until null.

Identifier: `sll_traversal` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `traversal`

```text
if head is null: return []
curr = head
while curr is not null: visit curr.val; curr = curr.next
```

### Doubly linked list · forward & backward traversal

Walks forward from head to tail via .next, then backward from tail to head via .prev.

Identifier: `dll_traversal` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `doubly-linked`

```text
if empty: return
walk curr = head -> tail via curr.next
set curr = tail
walk curr = tail -> head via curr.prev
```

### Circular linked list · traversal

Starts at head and loops with .next until returning to the head node.

Identifier: `cll_traversal` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `circular`

```text
if head is null: return []
curr = head
visit curr.val; curr = curr.next; stop when curr == head
```

### Linked list · insert at beginning

Creates a new node, points its .next to current head, and updates head in O(1).

Identifier: `ll_insert_begin` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `insertion`

```text
allocate node(value)
node.next = head
head = node
```

### Linked list · insert at end

Traverses to the tail node (or sets head when empty) and links the new node at the end.

Identifier: `ll_insert_end` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `insertion`

```text
allocate node(value)
if head is null: head = node
while curr.next is not null: curr = curr.next
attach new node
curr.next = node
```

### Linked list · insert at position

Clamps position into [0, n], advances to predecessor position - 1, and splices the new node.

Identifier: `ll_insert_pos` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `insertion`

```text
clamp position into [0, n]
if position == 0: prepend at head
walk curr to position - 1
node.next = curr.next
curr.next = node
```

### Linked list · delete at beginning

Removes the head node by advancing head = head.next.

Identifier: `ll_delete_begin` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `deletion`

```text
if head is null: return null
deleted = head.val
head = head.next; return deleted
```

### Linked list · delete at end

Finds the penultimate node and sets its .next pointer to null.

Identifier: `ll_delete_end` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `deletion`

```text
if head is null: return null
if head.next is null: head = null; return val
curr = head
while curr.next.next is not null: curr = curr.next
curr.next = null
```

### Linked list · delete at position

Deletes the node at 0-based position by bypassing curr.next = curr.next.next; returns None if out of bounds.

Identifier: `ll_delete_pos` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `deletion`

```text
if out of bounds: return null
if pos == 0: head = head.next
walk curr to pos - 1
target = curr.next
curr.next = target.next
```

### Linked list · reverse (iterative)

Reverses all .next pointers in-place using three pointers (prev, curr, next).

Identifier: `ll_reverse_iter` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `reversal`

```text
prev = null; curr = head
while curr is not null:
    nxt = curr.next
    curr.next = prev
    prev = curr; curr = nxt
head = prev
```

### Linked list · reverse (recursive)

Recurses to the tail for new_head and flips node.next.next = node while unwinding.

Identifier: `ll_reverse_rec` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `recursion`

```text
if head is null: return null
if node.next is null: return node
new_head = reverse(node.next)
node.next.next = node; node.next = null
return new_head
```

### Floyd cycle detection (tortoise & hare)

Advances slow by 1 and fast by 2 to detect a loop, then resets slow to head to locate the exact cycle entry node.

Identifier: `floyd_cycle_detection` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `two-pointers`, `cycle`

```text
if empty: return false
slow = head; fast = head
while fast and fast.next: slow += 1, fast += 2
if fast reached null: return false
reset p1 = head, advance p1 and p2 by 1
while p1 != p2: advance both
return cycle_start = p1
```

### Linked list · middle node (slow & fast)

Moves slow by 1 and fast by 2; returns the middle node (second middle for even lengths).

Identifier: `ll_middle_node` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `two-pointers`

```text
if head is null: return null
slow = head; fast = head
while fast and fast.next: slow = slow.next; fast = fast.next.next
return slow
```

### Linked list · detect and remove loop

Finds the loop start via Floyd's algorithm, walks around the cycle to its predecessor, and breaks tail.next = null.

Identifier: `ll_remove_loop` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `cycle`

```text
if empty: return
detect meeting point with slow/fast
if no meeting: return linear list
find loop_start from head and meeting
walk tail around loop until tail.next == loop_start
set tail.next = null
return clean linear list
```

### Linked list · merge two sorted lists

Uses a dummy sentinel and tail pointer to splice the smaller head node from two sorted linked lists.

Identifier: `ll_merge_sorted` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `merge`

```text
create dummy sentinel; tail = dummy
while p1 and p2:
    pick smaller of p1, p2
    attach to tail.next and advance
attach remaining tail
return dummy.next
```

### Linked list · intersection node (two pointers)

Traverses both lists switching heads upon reaching null so both pointers equalize path lengths and meet at the shared node.

Identifier: `ll_intersection` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `two-pointers`

```text
pA = headA; pB = headB
while pA != pB:
    pA = pA.next if pA else headB
    pB = pB.next if pB else headA
return intersection node
return null if disjoint
```

### Linked list · palindrome check

Finds the midpoint, reverses the second half in-place, compares node values symmetrically, and restores the list.

Identifier: `ll_palindrome` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `two-pointers`

```text
if length <= 1: return true
find middle node via slow/fast
reverse second half starting at slow.next
compare first half and reversed second half
restore second half and return result
```

### LRU cache (doubly linked list + hash map)

Maintains MRU-to-LRU order in a doubly linked list with O(1) hash map lookups and evicts the tail entry when over capacity.

Identifier: `lru_cache` · Input mode: `params` · View: `structure` · Tags: `linked-list`, `cache`, `hashing`

```text
map key -> DLL node
get(key): if hit, move node to MRU front
if hit: return value
if miss: return -1
put(key, val): ignore if capacity <= 0
update or insert at MRU front; evict LRU tail if full
```

### Stack operations (push, pop, peek, traverse)

LIFO stack supporting push, pop, peek, and top-to-bottom traversal with safe empty underflow handling.

Identifier: `stack_ops` · Input mode: `params` · View: `structure` · Tags: `stack`, `lifo`

```text
push x: append x to top
pop: remove and return top (or null)
peek: inspect top without removing
traverse: list items from top down
```

### Infix to postfix (Shunting Yard)

Converts infix expressions with + - * / ^ and parentheses into postfix using operator precedence and right-associative ^.

Identifier: `infix_to_postfix` · Input mode: `params` · View: `structure` · Tags: `stack`, `expression`

```text
tokenize expression
operands go straight to output
push '(' onto operator stack
pop stack to output by precedence/associativity
')' pops until matching '('
pop remaining operators at end
return postfix expression
```

### Infix to prefix conversion

Reverses tokens swapping parentheses, runs postfix conversion with adjusted associativity, and reverses the output into prefix.

Identifier: `infix_to_prefix` · Input mode: `params` · View: `structure` · Tags: `stack`, `expression`

```text
reverse infix tokens and swap '(' with ')'
operands go to output
on operator: pop according to reversed associativity
emit stack snapshot
pop remaining operators
reverse output tokens for prefix
```

### Postfix expression evaluation

Evaluates space-separated or single-digit RPN tokens using a value stack with truncating integer division.

Identifier: `postfix_eval` · Input mode: `params` · View: `structure` · Tags: `stack`, `expression`

```text
if empty: return null
scan tokens left to right
if operand: push int(token)
if operator: pop right then left, push left op right
```

### Prefix expression evaluation

Scans Polish notation tokens right-to-left, popping left then right operand on each operator.

Identifier: `prefix_eval` · Input mode: `params` · View: `structure` · Tags: `stack`, `expression`

```text
if empty: return null
scan tokens right to left
if operand: push int(token)
if operator: pop left then right, push left op right
```

### Balanced parentheses checker

Pushes opening brackets (, [, { and verifies every closing bracket matches the stack top.

Identifier: `balanced_parens` · Input mode: `params` · View: `structure` · Tags: `stack`, `brackets`

```text
initialize empty stack
on opener: push bracket
on closer: check stack top matches opener
if mismatch: return false with index
pop matched opener
return true iff stack is empty
```

### Next greater element

Scans right-to-left with a decreasing monotonic stack to find the nearest strictly greater value to the right (-1 if none).

Identifier: `next_greater` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
ans = [-1] * n; stack = []
for i from n - 1 down to 0:
    pop stack while arr[top] <= arr[i]
    ans[i] = arr[top] if stack else -1; push i
```

### Next smaller element

Scans right-to-left with an increasing monotonic stack to find the nearest strictly smaller value to the right (-1 if none).

Identifier: `next_smaller` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
ans = [-1] * n; stack = []
for i from n - 1 down to 0:
    pop stack while arr[top] >= arr[i]
    ans[i] = arr[top] if stack else -1; push i
```

### Previous greater element

Scans left-to-right with a decreasing monotonic stack to find the nearest strictly greater value to the left (-1 if none).

Identifier: `prev_greater` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
ans = [-1] * n; stack = []
for i from 0 to n - 1:
    pop stack while arr[top] <= arr[i]
    ans[i] = arr[top] if stack else -1; push i
```

### Previous smaller element

Scans left-to-right with an increasing monotonic stack to find the nearest strictly smaller value to the left (-1 if none).

Identifier: `prev_smaller` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
ans = [-1] * n; stack = []
for i from 0 to n - 1:
    pop stack while arr[top] >= arr[i]
    ans[i] = arr[top] if stack else -1; push i
```

### Stock span problem

Uses a monotonic decreasing stack of day indices to compute consecutive prior days with price <= today's price.

Identifier: `stock_span` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
for each day i:
    pop stack while price[top] <= price[i]
    span[i] = i + 1 if empty else i - top
    push i
```

### Largest rectangle in histogram

Maintains an increasing stack of bar indices and computes maximal rectangle area whenever a shorter bar closes prior bars.

Identifier: `largest_histogram` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
if empty: return area 0
iterate bars 0..n (with trailing 0 sentinel)
while stack top bar > current height:
    pop bar h; width = i - (stack[-1] + 1); update max_area
push current bar index
```

### Min stack (O(1) getMin)

Stores (value, prefix_min) pairs so push, pop, top, and getMin all run in constant O(1) time.

Identifier: `min_stack` · Input mode: `params` · View: `structure` · Tags: `stack`, `design`

```text
initialize stack of (value, current_min)
push x: cur_min = min(x, top_min); push (x, cur_min)
pop: remove top pair
top: return top value
getMin: return top current_min
```

### Monotonic stack builder

Maintains a strictly/non-strictly increasing or decreasing stack by popping violating elements before each push.

Identifier: `monotonic_stack` · Input mode: `params` · View: `structure` · Tags: `stack`, `monotonic`

```text
for each value in input:
    while stack top violates monotonic order:
        pop violating element
    push value onto stack
```

### Simple FIFO queue

First-in, first-out queue supporting enqueue at rear, dequeue from front, and front peek.

Identifier: `simple_queue` · Input mode: `params` · View: `structure` · Tags: `queue`, `fifo`

```text
enqueue x: append x to rear
dequeue: pop from front (or null)
front: inspect oldest element
```

### Circular queue (ring buffer)

Fixed-capacity ring buffer advancing front and rear indices modulo capacity while tracking occupancy count.

Identifier: `circular_queue` · Input mode: `params` · View: `structure` · Tags: `queue`, `circular`

```text
if capacity <= 0: stop
enqueue: fail if size == cap
rear = (rear + 1) % cap; buf[rear] = x; size += 1
dequeue: fail if size == 0
val = buf[front]; front = (front + 1) % cap; size -= 1
```

### Double-ended queue (deque)

Supports O(1) push_front, push_back, pop_front, and pop_back at both ends.

Identifier: `deque_ops` · Input mode: `params` · View: `structure` · Tags: `queue`, `deque`

```text
push_front x: insert at front
push_back x: append at rear
pop_front: remove front element
pop_back: remove rear element
```

### Priority queue (binary heap)

Binary heap priority queue (min-heap or max-heap mode) extracting the highest-priority key in O(log n).

Identifier: `priority_queue_ops` · Input mode: `params` · View: `structure` · Tags: `queue`, `heap`

```text
configure min or max heap
push x: heappush into binary heap
pop: heappop root extreme key
peek: inspect heap[0]
```

### Queue using two stacks

Simulates FIFO semantics with an input stack and an output stack; lazy transfer yields amortized O(1) dequeue.

Identifier: `queue_using_stacks` · Input mode: `params` · View: `structure` · Tags: `queue`, `stack`

```text
enqueue x: push onto in_stack
if out_stack empty: transfer all in_stack items
dequeue: pop from out_stack
peek: read out_stack top
```

### Stack using a single queue

Rotates all prior queue elements behind each newly pushed element so the queue front acts as LIFO top.

Identifier: `stack_using_queues` · Input mode: `params` · View: `structure` · Tags: `stack`, `queue`

```text
enqueue x at back
rotate len(q) - 1 older items to back
pop: dequeue front element
top: inspect front element
```

### Sliding window maximum (monotonic deque)

Keeps a decreasing deque of candidate indices inside window [i - k + 1, i] to emit every window maximum in O(n) total time.

Identifier: `sliding_window_max` · Input mode: `params` · View: `structure` · Tags: `queue`, `deque`, `sliding-window`

```text
if k <= 0 or k > n: return []
evict front index if <= i - k
pop back indices with smaller/equal values
push i; once i >= k - 1 emit arr[dq[0]]
repeat for all elements
```

### First non-repeating character in a stream

Tracks character frequencies and a FIFO queue of candidates, popping repeated heads until the first unique char or '#' remains.

Identifier: `first_non_repeating_stream` · Input mode: `params` · View: `structure` · Tags: `queue`, `stream`

```text
if stream empty: return ''
increment freq[ch]; enqueue ch
while queue front has freq > 1: pop front
emit queue[0] if non-empty else '#'
```

### Monotonic queue (min / max sliding deque)

Maintains a monotonic deque (decreasing max-queue or increasing min-queue) optionally bounded by window size k.

Identifier: `monotonic_queue` · Input mode: `params` · View: `structure` · Tags: `queue`, `deque`, `monotonic`

```text
evict expired front index if window k > 0
pop back indices violating monotonic order
push current index i
record front extremum
```

## Trees & Heaps · 39

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `bt_preorder` | Binary tree preorder traversal | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_inorder` | Binary tree inorder traversal | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_postorder` | Binary tree postorder traversal | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_level_order` | Binary tree level-order traversal | O(n) | O(n) | O(n) | O(w) | `graph` |
| `bt_reverse_level` | Binary tree reverse level-order | O(n) | O(n) | O(n) | O(n) | `graph` |
| `bt_height` | Binary tree height | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_diameter` | Binary tree diameter | O(n) | O(n²) | O(n²) | O(h²) | `graph` |
| `bt_count_nodes` | Binary tree node count | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_count_leaves` | Binary tree leaf count | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_identical` | Identical binary trees check | O(1) | O(n) | O(n) | O(h) | `graph` |
| `bt_symmetric` | Symmetric binary tree check | O(1) | O(n) | O(n) | O(h) | `graph` |
| `bt_lca` | Binary tree lowest common ancestor | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_boundary` | Binary tree boundary traversal | O(n) | O(n) | O(n) | O(h) | `graph` |
| `bt_vertical_order` | Binary tree vertical order | O(n log n) | O(n log n) | O(n log n) | O(n) | `graph` |
| `bt_zigzag` | Binary tree zigzag level order | O(n) | O(n) | O(n) | O(w) | `graph` |
| `bst_insertion` | BST insertion | O(1) | O(log n) | O(n) | O(1) | `graph` |
| `bst_deletion` | BST deletion | O(1) | O(log n) | O(n) | O(h) | `graph` |
| `bst_min_max` | BST minimum & maximum | O(1) | O(log n) | O(n) | O(1) | `graph` |
| `bst_successor_predecessor` | BST inorder successor & predecessor | O(1) | O(log n) | O(n) | O(1) | `graph` |
| `bst_validate` | Validate binary search tree | O(1) | O(n) | O(n) | O(h) | `graph` |
| `bst_from_traversals` | Construct tree from preorder & inorder | O(n) | O(n) | O(n) | O(n) | `graph` |
| `sorted_array_to_bst` | Sorted array to balanced BST | O(n) | O(n) | O(n) | O(log n) | `graph` |
| `avl_tree` | AVL self-balancing tree | O(log n) | O(log n) | O(log n) | O(n) | `graph` |
| `rb_tree` | Red-black tree insertion | O(log n) | O(log n) | O(log n) | O(n) | `graph` |
| `splay_tree` | Splay tree (Zig / Zig-Zig / Zig-Zag) | O(1) | O(log n)* | O(n) | O(n) | `graph` |
| `b_tree` | B-Tree (proactive split) | O(log n) | O(log n) | O(log n) | O(n) | `graph` |
| `b_plus_tree` | B+ Tree (leaf-linked index) | O(log n) | O(log n) | O(log n) | O(n) | `graph` |
| `trie_ops` | Trie (Prefix Tree) operations | O(L) | O(L) | O(L) | O(N·L) | `graph` |
| `segment_tree` | Segment tree (range query & update) | O(log n) | O(log n) | O(log n) | O(n) | `graph` |
| `fenwick_bit` | Fenwick tree (Binary Indexed Tree) | O(log n) | O(log n) | O(log n) | O(n) | `structure` |
| `sparse_table` | Sparse table (O(1) static RMQ) | O(n log n) | O(n log n) | O(n log n) | O(n log n) | `table` |
| `lca_binary_lifting` | LCA via binary lifting | O(log n) | O(log n) | O(log n) | O(n log n) | `graph` |
| `min_heap_ops` | Binary min-heap operations | O(1) | O(log n) | O(log n) | O(n) | `structure` |
| `max_heap_ops` | Binary max-heap operations | O(1) | O(log n) | O(log n) | O(n) | `structure` |
| `build_heapify` | Floyd bottom-up heapify | O(n) | O(n) | O(n) | O(1) | `structure` |
| `kth_largest_heap` | Kth largest element (size-k min-heap) | O(n) | O(n log k) | O(n log k) | O(k) | `structure` |
| `kth_smallest_heap` | Kth smallest element (size-k max-heap) | O(n) | O(n log k) | O(n log k) | O(k) | `structure` |
| `merge_k_sorted` | Merge k sorted lists (min-heap) | O(N log k) | O(N log k) | O(N log k) | O(k) | `structure` |
| `top_k_frequent` | Top-k frequent elements (heap) | O(n) | O(n log n) | O(n log n) | O(n) | `structure` |

### Binary tree preorder traversal

Depth-first traversal visiting root before left and right subtrees.

Identifier: `bt_preorder` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `dfs`, `traversal`

```text
if node is null: return
visit(node)
preorder(node.left)
preorder(node.right)
```

### Binary tree inorder traversal

Depth-first traversal visiting left subtree, root, then right subtree.

Identifier: `bt_inorder` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `dfs`, `traversal`

```text
if node is null: return
inorder(node.left)
visit(node)
inorder(node.right)
```

### Binary tree postorder traversal

Depth-first traversal visiting both subtrees before the parent node.

Identifier: `bt_postorder` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `dfs`, `traversal`

```text
if node is null: return
postorder(node.left)
postorder(node.right)
visit(node)
```

### Binary tree level-order traversal

Breadth-first traversal grouping nodes level by level using a FIFO queue.

Identifier: `bt_level_order` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `bfs`, `traversal`

```text
push root to queue
while queue non-empty:
    pop node; record in current level
    enqueue non-null children
```

### Binary tree reverse level-order

Collects BFS levels top-down and reverses levels for bottom-up output.

Identifier: `bt_reverse_level` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `bfs`, `traversal`

```text
if root is null: return []
collect level nodes via BFS
push each level onto stack
reverse levels bottom-up
```

### Binary tree height

Recursively computes tree height in nodes (empty=0, single=1; edge_height also returned).

Identifier: `bt_height` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `recursion`

```text
if node is null: return 0
lh = height(node.left); rh = height(node.right)
return 1 + max(lh, rh)
```

### Binary tree diameter

Single-pass DFS finding the longest path (in edges) between any two nodes.

Identifier: `bt_diameter` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `dfs`, `dp`

```text
if node is null: return 0
lh, rh = height(left), height(right)
best = max(best, lh + rh)
return 1 + max(lh, rh) and reconstruct best path
```

### Binary tree node count

Counts total vertices in a binary tree via divide-and-conquer.

Identifier: `bt_count_nodes` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `recursion`

```text
if node is null: return 0
lc = count(node.left); rc = count(node.right)
return 1 + lc + rc
```

### Binary tree leaf count

Counts nodes with no left and no right child.

Identifier: `bt_count_leaves` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `recursion`

```text
if node is null: return 0
if node.left is null and node.right is null: return 1
return leaves(left) + leaves(right)
```

### Identical binary trees check

Verifies two binary trees match in both topology and node values side by side.

Identifier: `bt_identical` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `comparison`

```text
if a is null and b is null: return true
if one is null: return false
if a.val != b.val: return false
return identical(a.left, b.left) and identical(a.right, b.right)
```

### Symmetric binary tree check

Checks whether a binary tree is a mirror reflection of itself around its root.

Identifier: `bt_symmetric` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `symmetry`

```text
if root is null: return true
if one mirror node is null: return false
if a.val != b.val: return false
return mirror(a.left, b.right) and mirror(a.right, b.left)
```

### Binary tree lowest common ancestor

Finds the deepest node having both target nodes p and q as descendants (verifies existence).

Identifier: `bt_lca` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `lca`, `dfs`

```text
if node is null: return null
if node in {p, q}: return node
L = lca(left); R = lca(right)
if L and R: return node; else return L or R
```

### Binary tree boundary traversal

Anti-clockwise perimeter: root, left non-leaf spine, leaves left-to-right, and reversed right spine.

Identifier: `bt_boundary` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `traversal`

```text
add root if non-null
walk left boundary excluding leaves
collect all leaves left-to-right
walk right boundary excluding leaves in reverse
```

### Binary tree vertical order

Groups nodes by horizontal column offset (left=-1, right=+1) in BFS top-to-bottom order.

Identifier: `bt_vertical_order` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `bfs`, `hashing`

```text
enqueue (root, col=0)
while queue non-empty: pop (node, col)
append node to columns[col]; push children col±1
emit columns sorted from min to max col
```

### Binary tree zigzag level order

Alternates level-order direction between left-to-right and right-to-left on consecutive levels.

Identifier: `bt_zigzag` · Input mode: `params` · View: `graph` · Prerequisites: Binary tree representation · Tags: `binary-tree`, `bfs`, `spiral`

```text
enqueue root; left_to_right = true
while queue non-empty:
    collect level nodes
    append level (reversed if !left_to_right); flip flag
```

### BST insertion

Inserts keys into a Binary Search Tree by descending left (<) or right (>) to a null leaf link.

Identifier: `bst_insertion` · Input mode: `params` · View: `graph` · Prerequisites: Binary search tree invariant · Tags: `bst`, `insertion`

```text
if root is null: create root
while curr != null:
    compare key with curr.val
    if smaller and left null: attach left
    if larger and right null: attach right
skip duplicates
```

### BST deletion

Deletes keys from a BST covering 0-child, 1-child, and 2-child (inorder successor) cases.

Identifier: `bst_deletion` · Input mode: `params` · View: `graph` · Prerequisites: Binary search tree invariant · Tags: `bst`, `deletion`

```text
if node is null: return null
if key < node.val: delete in left
if key > node.val: delete in right
if <= 1 child: splice child
replace with inorder successor and delete successor
return updated tree
```

### BST minimum & maximum

Follows the leftmost spine for minimum and rightmost spine for maximum in a BST.

Identifier: `bst_min_max` · Input mode: `params` · View: `graph` · Prerequisites: Binary search tree invariant · Tags: `bst`, `search`

```text
if root is null: return none
walk curr = curr.left until left is null
record minimum
walk curr = curr.right until right is null
record maximum
```

### BST inorder successor & predecessor

Finds floor predecessor and ceiling successor in O(h) even when the target key is absent.

Identifier: `bst_successor_predecessor` · Input mode: `params` · View: `graph` · Prerequisites: Binary search tree invariant · Tags: `bst`, `search`

```text
curr = root; pred = succ = null
if key < curr.val: succ = curr; go left
if key > curr.val: pred = curr; go right
if equal: check max(left) & min(right)
return predecessor and successor
```

### Validate binary search tree

Checks strict BST invariant (low < val < high) across all subtrees, catching cross-level violations.

Identifier: `bst_validate` · Input mode: `params` · View: `graph` · Prerequisites: Binary search tree invariant · Tags: `bst`, `validation`

```text
if node is null: return true
if not (low < node.val < high): return false
return validate(left, low, node.val) and validate(right, node.val, high)
```

### Construct tree from preorder & inorder

Reconstructs a unique binary tree / BST from preorder root picks and inorder subtree splits.

Identifier: `bst_from_traversals` · Input mode: `params` · View: `graph` · Prerequisites: Preorder and inorder traversals · Tags: `bst`, `binary-tree`, `divide-and-conquer`

```text
validate matching traversal lengths & keys
pick next root from preorder
split inorder at root index; recurse left & right
```

### Sorted array to balanced BST

Recursively chooses the middle element as root to construct a height-balanced BST.

Identifier: `sorted_array_to_bst` · Input mode: `params` · View: `graph` · Prerequisites: Sorted array · Tags: `bst`, `divide-and-conquer`, `balanced`

```text
if lo > hi: return null
mid = (lo + hi) // 2; root = vals[mid]
root.left = build(lo, mid-1); root.right = build(mid+1, hi)
```

### AVL self-balancing tree

Height-balanced BST maintaining |bf| <= 1 via LL, RR, LR, and RL single/double rotations.

Identifier: `avl_tree` · Input mode: `params` · View: `graph` · Prerequisites: BST operations, Tree rotations · Tags: `avl`, `balanced-tree`, `rotations`

```text
if ops empty: done
BST insert/delete recursively
update node height & balance factor
if |bf| > 1: perform LL/RR/LR/RL rotation
emit balanced tree
```

### Red-black tree insertion

CLRS Red-Black Tree balancing via red/black recoloring and rotations; enforces uniform black-height.

Identifier: `rb_tree` · Input mode: `params` · View: `graph` · Prerequisites: BST operations, Tree rotations · Tags: `red-black`, `balanced-tree`

```text
if keys empty: done
BST insert new node colored RED
while parent is RED:
    if uncle is RED: recolor parent, uncle, grandparent
    else: rotate triangle/line & recolor
force root BLACK
```

### Splay tree (Zig / Zig-Zig / Zig-Zag)

Self-adjusting BST that moves each inserted or accessed node to the root (*amortized O(log n)).

Identifier: `splay_tree` · Input mode: `params` · View: `graph` · Prerequisites: BST rotations · Tags: `splay-tree`, `amortized`

```text
if empty: done
insert or locate key/nearest node
access node x
splay x to root via Zig, Zig-Zig, or Zig-Zag rotations
```

### B-Tree (proactive split)

Multi-way search tree of minimum degree t keeping all leaves at identical depth via proactive child splits.

Identifier: `b_tree` · Input mode: `params` · View: `graph` · Prerequisites: Multi-way search trees · Tags: `b-tree`, `disk-index`

```text
if keys empty: done
if root full (2t-1 keys): split root
split full child before descending
insert key into non-full leaf
```

### B+ Tree (leaf-linked index)

Database index tree storing all records in a sorted linked leaf chain with separator keys in internal nodes.

Identifier: `b_plus_tree` · Input mode: `params` · View: `graph` · Prerequisites: B-Tree splitting · Tags: `b-plus-tree`, `database-index`

```text
if keys empty: done
insert key sorted in target leaf
if leaf overflows: split & copy up min right key
if internal overflows: split & push up median
update root if split propagates
```

### Trie (Prefix Tree) operations

Character-by-character prefix tree supporting insert, exact search, prefix query, and branch-pruning delete.

Identifier: `trie_ops` · Input mode: `params` · View: `graph` · Prerequisites: Trees & strings · Tags: `trie`, `prefix-tree`, `strings`

```text
start at root '*'
for insert: create missing character edges; mark end
for search: walk chars & check end marker
for search/prefix: report match
for starts_with: verify prefix path exists
for delete: unmark end & prune dead nodes
```

### Segment tree (range query & update)

Binary tree over array intervals supporting O(log n) range queries (sum/min/max) and point updates.

Identifier: `segment_tree` · Input mode: `params` · View: `graph` · Prerequisites: Divide and conquer · Tags: `segment-tree`, `range-query`

```text
if array empty: return
recursively build left/right interval halves
aggregate child values
query overlapping intervals in O(log n)
update leaf and recompute ancestors
```

### Fenwick tree (Binary Indexed Tree)

1-based implicit tree using i += i & -i for updates and i -= i & -i for prefix sums (0-based external indices).

Identifier: `fenwick_bit` · Input mode: `params` · View: `structure` · Prerequisites: Bitwise lowbit (i & -i) · Tags: `fenwick`, `bit`, `range-query`

```text
if empty: done
add delta upward via i += i & -i
query prefix sum downward via i -= i & -i
answer prefix(idx)
answer range(l, r) = prefix(r) - prefix(l - 1)
```

### Sparse table (O(1) static RMQ)

Precomputes power-of-2 overlapping subintervals for O(1) idempotent range min/max queries.

Identifier: `sparse_table` · Input mode: `params` · View: `table` · Prerequisites: Idempotent operators, Powers of 2 · Tags: `sparse-table`, `rmq`, `dp`

```text
if empty: done
fill base level k=0 with input values
for k >= 1: st[k][i] = op(st[k-1][i], st[k-1][i+2^(k-1)])
for query [l, r]: k = floor(log2(r - l + 1))
return op(st[k][l], st[k][r - 2^k + 1])
```

### LCA via binary lifting

Precomputes 2^k-th ancestor table up[u][k] to answer tree Lowest Common Ancestor queries in O(log n).

Identifier: `lca_binary_lifting` · Input mode: `params` · View: `graph` · Prerequisites: Tree DFS, Dynamic programming · Tags: `lca`, `binary-lifting`, `tree`

```text
if empty: done
DFS/BFS depths and DP table up[u][k] = up[up[u][k-1]][k-1]
lift deeper node by binary powers of depth difference
if u == v: return u
lift both downward from k=LOG-1..0; return up[u][0]
```

### Binary min-heap operations

Array-backed complete binary tree maintaining parent <= children across insert, extract_min, and decrease_key.

Identifier: `min_heap_ops` · Input mode: `params` · View: `structure` · Prerequisites: Complete binary tree indexing · Tags: `heap`, `priority-queue`

```text
initialize empty heap
insert: append at end
sift up while smaller than parent
extract_min: pop root, move tail to root
sift down while larger than smaller child
update_key: re-sift up/down
```

### Binary max-heap operations

Array-backed complete binary tree maintaining parent >= children across insert, extract_max, and increase_key.

Identifier: `max_heap_ops` · Input mode: `params` · View: `structure` · Prerequisites: Complete binary tree indexing · Tags: `heap`, `priority-queue`

```text
initialize empty heap
insert: append at end
sift up while larger than parent
extract_max: pop root, move tail to root
sift down while smaller than larger child
update_key: re-sift up/down
```

### Floyd bottom-up heapify

Builds a binary heap in linear O(n) time by sifting down internal nodes from n//2 - 1 down to 0.

Identifier: `build_heapify` · Input mode: `params` · View: `structure` · Prerequisites: Binary heap property · Tags: `heap`, `heapify`, `linear-time`

```text
if n <= 1: already a heap
for i from n // 2 - 1 down to 0:
    sift_down(heap, i, n)
```

### Kth largest element (size-k min-heap)

Maintains a min-heap of the k largest seen elements; the heap root is the kth largest.

Identifier: `kth_largest_heap` · Input mode: `params` · View: `structure` · Prerequisites: Min-heap · Tags: `heap`, `selection`

```text
validate 1 <= k <= n
if len(heap) < k: push value
else if value > heap[0]: replace root
sift down to restore min-heap; return heap[0]
```

### Kth smallest element (size-k max-heap)

Maintains a max-heap of the k smallest seen elements; the heap root is the kth smallest.

Identifier: `kth_smallest_heap` · Input mode: `params` · View: `structure` · Prerequisites: Max-heap · Tags: `heap`, `selection`

```text
validate 1 <= k <= n
if len(heap) < k: push value
else if value < heap[0]: replace root
sift down to restore max-heap; return heap[0]
```

### Merge k sorted lists (min-heap)

Keeps one frontier element per list in a min-heap, extracting the global minimum in O(log k) per item.

Identifier: `merge_k_sorted` · Input mode: `params` · View: `structure` · Prerequisites: Min-heap · Tags: `heap`, `k-way-merge`

```text
create empty min-heap
push first element (val, list_idx, 0) of each non-empty list
while heap non-empty:
    pop min, append to output, push next from same list
```

### Top-k frequent elements (heap)

Counts frequencies with a hash map and retains the top k pairs using a size-k min-heap.

Identifier: `top_k_frequent` · Input mode: `params` · View: `structure` · Prerequisites: Hash counting, Min-heap · Tags: `heap`, `frequency`

```text
count frequencies of all values
maintain size-k min-heap of (freq, val)
push or replace when (freq, val) > heap[0]
sort retained pairs descending by frequency
```

## Graphs & TSP · 41

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `graph_bfs` | Breadth-first search (Graph BFS) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `graph_dfs_recursive` | Depth-first search (recursive) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `graph_dfs_iterative` | Depth-first search (iterative stack) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `connected_components` | Connected components (undirected) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `cycle_undirected` | Cycle detection (undirected graph) | O(1) | O(V + E) | O(V + E) | O(V) | `graph` |
| `cycle_directed` | Cycle detection (directed 3-color DFS) | O(1) | O(V + E) | O(V + E) | O(V) | `graph` |
| `bipartite_check` | Bipartite graph check (2-coloring) | O(1) | O(V + E) | O(V + E) | O(V) | `graph` |
| `graph_adj_matrix_bfs` | Adjacency matrix BFS | O(V²) | O(V²) | O(V²) | O(V²) | `graph` |
| `dijkstra` | Dijkstra shortest path | O((V+E) log V) | O((V+E) log V) | O((V+E) log V) | O(V + E) | `graph` |
| `bellman_ford` | Bellman-Ford shortest path | O(E) | O(VE) | O(VE) | O(V) | `graph` |
| `floyd_warshall` | Floyd-Warshall APSP | O(V³) | O(V³) | O(V³) | O(V²) | `table` |
| `johnson_apsp` | Johnson's all-pairs shortest paths | O(V + E) | O(VE log V + V²) | O(V² log V + VE log V) | O(V² + E) | `table` |
| `dag_shortest_path` | DAG shortest path (topological relax) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `unweighted_shortest_path` | Unweighted shortest path (BFS) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `prim_mst` | Prim's minimum spanning tree | O(E log V) | O(E log V) | O(E log V) | O(V + E) | `graph` |
| `kruskal_mst` | Kruskal's minimum spanning tree | O(E log E) | O(E log E) | O(E log E) | O(V) | `graph` |
| `boruvka_mst` | Borůvka's minimum spanning tree | O(E log V) | O(E log V) | O(E log V) | O(V) | `graph` |
| `topological_sort_dfs` | Topological sort (DFS post-order) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `kahn_toposort` | Kahn's topological sort (indegree queue) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `kosaraju_scc` | Kosaraju's strongly connected components | O(V + E) | O(V + E) | O(V + E) | O(V + E) | `graph` |
| `tarjan_scc` | Tarjan's strongly connected components | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `bridges_tarjan` | Bridges in undirected graph (Tarjan) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `articulation_points` | Articulation points (cut vertices) | O(V + E) | O(V + E) | O(V + E) | O(V) | `graph` |
| `hierholzer_eulerian` | Hierholzer's Eulerian path / circuit | O(V + E) | O(V + E) | O(V + E) | O(V + E) | `graph` |
| `hamiltonian_cycle` | Hamiltonian cycle backtracking | O(N) | O(N!) | O(N!) | O(N) | `graph` |
| `disjoint_set_union` | Disjoint Set Union (Union-Find) | O(α(V)) | O(α(V)) | O(α(V)) | O(V) | `structure` |
| `graph_coloring_backtrack` | Graph m-coloring (backtracking) | O(V) | O(m^V) | O(m^V) | O(V) | `graph` |
| `ford_fulkerson` | Ford-Fulkerson max flow (DFS) | O(V + E) | O(E · max_flow) | O(E · max_flow) | O(V + E) | `graph` |
| `edmonds_karp` | Edmonds-Karp max flow (BFS) | O(VE²) | O(VE²) | O(VE²) | O(V + E) | `graph` |
| `dinic_max_flow` | Dinic's max flow (level graph + blocking flow) | O(V + E) | O(V²E) | O(V²E) | O(V + E) | `graph` |
| `hopcroft_karp` | Hopcroft-Karp bipartite matching | O(V + E) | O(E sqrt(V)) | O(E sqrt(V)) | O(V + E) | `graph` |
| `transitive_closure` | Transitive closure (Warshall) | O(V³) | O(V³) | O(V³) | O(V²) | `table` |
| `tsp_brute_force` | TSP brute force (exact, N <= 8) | O(N!) | O(N!) | O(N!) | O(N) | `graph` |
| `tsp_backtracking` | TSP backtracking (exact, N <= 8) | O(N!) | O(N!) | O(N!) | O(N) | `graph` |
| `tsp_dp_held_karp` | TSP Held-Karp bitmask DP (N <= 8) | O(N² 2^N) | O(N² 2^N) | O(N² 2^N) | O(N 2^N) | `graph` |
| `tsp_branch_bound` | TSP branch & bound (N <= 8) | O(N³) | O(2^N) | O(N · N!) | O(N 2^N) | `graph` |
| `tsp_nearest_neighbor` | TSP nearest neighbor heuristic | O(N²) | O(N²) | O(N²) | O(N) | `graph` |
| `tsp_simulated_annealing` | TSP simulated annealing (seeded 2-opt) | O(I · N) | O(I · N) | O(I · N) | O(N) | `graph` |
| `tsp_genetic` | TSP genetic algorithm (seeded OX1) | O(G · P · N) | O(G · P · N) | O(G · P · N) | O(P · N) | `graph` |
| `graph_a_star` | Graph A* search | O(E) | O((V+E) log V) | O((V+E) log V) | O(V + E) | `graph` |
| `graph_greedy_bfs` | Graph greedy best-first search | O(E) | O((V+E) log V) | O((V+E) log V) | O(V) | `graph` |

### Breadth-first search (Graph BFS)

Explores vertices in non-decreasing hop distance from start using a FIFO queue.

Identifier: `graph_bfs` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `bfs`, `traversal`

```text
if empty: return; enqueue start
while queue non-empty:
    pop u; record visit
    for each neighbor v of u:
        if unvisited: mark dist[v] = dist[u] + 1; enqueue v
```

### Depth-first search (recursive)

Recursively explores as deep as possible along each branch, recording discovery (tin) and finish (tout) times.

Identifier: `graph_dfs_recursive` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `dfs`, `recursion`, `traversal`

```text
if empty: return
mark u visited; tin[u] = ++timer
for each neighbor v of u:
    if v unvisited: parent[v] = u; dfs(v)
tout[u] = ++timer
```

### Depth-first search (iterative stack)

Explicit stack-based DFS pushing neighbors in reverse order to mirror recursive traversal order.

Identifier: `graph_dfs_iterative` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `dfs`, `stack`, `traversal`

```text
push (start, null) onto stack
while stack non-empty:
    pop u; if visited: continue; mark visited
    push unvisited neighbors in reverse order
```

### Connected components (undirected)

Finds all maximal connected subgraphs in an undirected graph via repeated BFS sweeps.

Identifier: `connected_components` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `components`, `bfs`

```text
if empty: return 0
for each vertex u:
    if u unvisited:
        BFS from u to collect component
```

### Cycle detection (undirected graph)

Uses DFS tracking parent edge ID so parallel edges and self-loops are accurately detected as cycles.

Identifier: `cycle_undirected` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `cycle-detection`, `dfs`

```text
if empty: no cycle
visit u in DFS
for each incident edge (u, v, eid):
    if eid != parent_eid and v visited: return cycle
no cycle found
```

### Cycle detection (directed 3-color DFS)

3-color DFS (unvisited, visiting/gray, finished/black) detecting back-edges onto the active recursion stack.

Identifier: `cycle_directed` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `cycle-detection`, `dfs`, `directed`

```text
if empty: no cycle
color[u] = GRAY (active stack)
for v in adj[u]:
    if color[v] == GRAY: back-edge -> cycle!
mark BLACK after exploring all outgoing edges
```

### Bipartite graph check (2-coloring)

BFS 2-coloring across all connected components; detects odd-length cycles on color conflicts.

Identifier: `bipartite_check` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `bipartite`, `coloring`, `bfs`

```text
if empty: trivially bipartite
for uncolored root: color[root] = 0; enqueue
while queue non-empty: pop u
    color unvisited v = 1 - color[u]
    if color[v] == color[u]: odd cycle conflict!
```

### Adjacency matrix BFS

Constructs an explicit V x V adjacency matrix and scans each dequeued vertex's matrix row.

Identifier: `graph_adj_matrix_bfs` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `bfs`, `adjacency-matrix`

```text
if empty: return
build V x V adjacency matrix M
enqueue start
pop u; scan row M[u][0..V-1] for unvisited neighbors
```

### Dijkstra shortest path

Greedy min-heap shortest paths from start; requires non-negative edge weights.

Identifier: `dijkstra` · Input mode: `graph` · View: `graph` · Prerequisites: Non-negative edge weights, Min-heap · Tags: `shortest-path`, `greedy`, `dijkstra`

```text
if empty: return; dist[start] = 0
while min-heap non-empty:
    pop settled vertex u with min dist
    for each edge (u, v, w):
        if dist[u] + w < dist[v]: update & push
reconstruct shortest path to goal
```

### Bellman-Ford shortest path

Relaxes all edges up to V-1 rounds supporting negative weights, and detects reachable negative cycles.

Identifier: `bellman_ford` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `shortest-path`, `dp`, `negative-weights`

```text
if empty: return; dist[start] = 0
repeat V - 1 rounds:
    relax every edge (u, v, w)
check V-th round for negative cycle:
    if edge still relaxes: trace negative cycle
```

### Floyd-Warshall APSP

Dynamic programming computing all-pairs shortest distances via intermediate vertices k = 0..V-1.

Identifier: `floyd_warshall` · Input mode: `graph` · View: `table` · Prerequisites: Adjacency representation · Tags: `apsp`, `dp`, `matrix`

```text
initialize V x V distance matrix
for k from 0 to V - 1:
    for i, j in V x V:
        dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
```

### Johnson's all-pairs shortest paths

Reweights negative edges to >= 0 using Bellman-Ford potentials h[v], then runs V-source Dijkstra.

Identifier: `johnson_apsp` · Input mode: `graph` · View: `table` · Prerequisites: Bellman-Ford, Dijkstra · Tags: `apsp`, `reweighting`, `sparse-graphs`

```text
if empty: return
run Bellman-Ford from virtual source for potentials h
reweight w'(u,v) = w(u,v) + h[u] - h[v] >= 0
for each vertex s:
    run Dijkstra and restore d(s,t) = d'(s,t) - h[s] + h[t]
```

### DAG shortest path (topological relax)

Computes topological order and relaxes outgoing edges in one linear pass (allows negative edge weights).

Identifier: `dag_shortest_path` · Input mode: `graph` · View: `graph` · Prerequisites: Directed Acyclic Graph, Topological sort · Tags: `shortest-path`, `dag`, `linear-time`

```text
if empty: return
compute topological order (reject cycles)
dist[start] = 0
for u in topo_order: relax all (u -> v, w)
```

### Unweighted shortest path (BFS)

Finds fewest-hop paths from start in unit-weight graphs using breadth-first search.

Identifier: `unweighted_shortest_path` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `shortest-path`, `bfs`, `unweighted`

```text
if empty: return
dist[start] = 0; enqueue start
pop u; explore unvisited neighbors
set dist[v] = dist[u] + 1; parent[v] = u
reconstruct shortest hop path to goal
```

### Prim's minimum spanning tree

Grows the MST from a starting vertex by greedily selecting the minimum-weight cut edge via min-heap.

Identifier: `prim_mst` · Input mode: `graph` · View: `graph` · Prerequisites: Undirected weighted graph, Cut property · Tags: `mst`, `greedy`, `prim`

```text
if empty: return
push (0, start) to min-heap
pop lightest edge (u, v) to unvisited v
add (u, v) to MST; push outgoing edges of v
```

### Kruskal's minimum spanning tree

Sorts all undirected edges ascending by weight and greedily adds edges that do not form a cycle via DSU.

Identifier: `kruskal_mst` · Input mode: `graph` · View: `graph` · Prerequisites: Disjoint Set Union, Cycle property · Tags: `mst`, `greedy`, `kruskal`

```text
if empty: return
sort edges ascending by weight
if find(u) == find(v): skip cycle edge
else: union(u, v) and add edge to MST
emit final MST/forest
```

### Borůvka's minimum spanning tree

Simultaneously picks the lightest outgoing edge per component in O(log V) parallel-style phases.

Identifier: `boruvka_mst` · Input mode: `graph` · View: `graph` · Prerequisites: Disjoint Set Union · Tags: `mst`, `greedy`, `boruvka`

```text
if empty: return
each vertex starts as its own DSU component
find cheapest outgoing edge per component
merge selected edges across components until <= 1 tree
emit MST/forest
```

### Topological sort (DFS post-order)

Orders DAG vertices so every edge u -> v has u before v by reversing DFS finish times; detects cycles.

Identifier: `topological_sort_dfs` · Input mode: `graph` · View: `graph` · Prerequisites: Directed Acyclic Graph · Tags: `toposort`, `dfs`, `dag`

```text
if empty: return []
DFS with 3 colors (0/1/2)
if back-edge to active GRAY node: abort (cycle)
append u on finish; reverse list at end
```

### Kahn's topological sort (indegree queue)

Iteratively removes zero-indegree vertices and decrements neighbor indegrees; detects cycles if leftover nodes remain.

Identifier: `kahn_toposort` · Input mode: `graph` · View: `graph` · Prerequisites: Directed Acyclic Graph · Tags: `toposort`, `bfs`, `dag`

```text
if empty: return []
compute indegree[v]; enqueue indegree == 0
while queue non-empty: pop u, append to order
decrement neighbor indegrees; enqueue new zeros
if len(order) < V: graph has a cycle
```

### Kosaraju's strongly connected components

Two-pass DFS: collects finish stack on G, then pops in reverse finish order on transpose graph G^T.

Identifier: `kosaraju_scc` · Input mode: `graph` · View: `graph` · Prerequisites: Directed DFS, Transpose graph · Tags: `scc`, `dfs`, `directed`

```text
if empty: return []
Pass 1: DFS on G to build finish stack
transpose all edges to build G^T
Pass 2: pop stack, DFS on G^T
each DFS tree in G^T is an SCC
```

### Tarjan's strongly connected components

Single-pass DFS maintaining discovery index, lowlink, and an active stack to pop SCCs at root low == disc.

Identifier: `tarjan_scc` · Input mode: `graph` · View: `graph` · Prerequisites: Directed DFS, Lowlink · Tags: `scc`, `tarjan`, `dfs`

```text
if empty: return []
disc[u] = low[u] = ++time; push u on stack
for v in adj[u]: recurse or update low[u]
if low[u] == disc[u]:
    pop vertices up to u to form an SCC
```

### Bridges in undirected graph (Tarjan)

Finds edges whose removal disconnects a component (low[v] > disc[u]), handling parallel edges via edge ID.

Identifier: `bridges_tarjan` · Input mode: `graph` · View: `graph` · Prerequisites: Undirected DFS, Lowlink · Tags: `bridges`, `tarjan`, `connectivity`

```text
if empty: return []
DFS computing disc[u] and low[u]
skip parent edge by eid
if low[v] > disc[u]: (u, v) is a bridge
emit bridge summary
```

### Articulation points (cut vertices)

Identifies vertices whose removal increases connected components: DFS root with >=2 children or low[v] >= disc[u].

Identifier: `articulation_points` · Input mode: `graph` · View: `graph` · Prerequisites: Undirected DFS, Lowlink · Tags: `articulation-points`, `tarjan`, `connectivity`

```text
if empty: return []
DFS tracking disc[u] and low[u]
for child v: recurse and update low[u]
if non-root and low[v] >= disc[u]: u is cut vertex
if root has >= 2 DFS children: u is cut vertex
```

### Hierholzer's Eulerian path / circuit

Validates degree & connectivity invariants (directed or undirected) and splices cycles in O(V+E) time.

Identifier: `hierholzer_eulerian` · Input mode: `graph` · View: `graph` · Prerequisites: Eulerian degree theorem · Tags: `eulerian`, `hierholzer`

```text
validate connectivity & even/balanced degrees
push start vertex onto stack
while stack top has unused edge: push neighbor
else pop stuck vertex onto trail
reverse trail for Eulerian walk
```

### Hamiltonian cycle backtracking

Backtracks over simple vertex paths visiting all V >= 3 vertices exactly once and closing back to start.

Identifier: `hamiltonian_cycle` · Input mode: `graph` · View: `graph` · Prerequisites: Backtracking · Tags: `hamiltonian`, `backtracking`, `np-complete`

```text
require V >= 3; start path at root
try each unvisited neighbor v of path[-1]
append v and mark visited
if len(path) == V and edge to root exists: solved!
backtrack if no extension succeeds
```

### Disjoint Set Union (Union-Find)

Maintains dynamic connected sets across graph edges using path compression and union by rank.

Identifier: `disjoint_set_union` · Input mode: `graph` · View: `structure` · Prerequisites: Adjacency representation · Tags: `dsu`, `union-find`

```text
initialize parent[u]=u, rank[u]=0
for each edge (u, v):
    union(find(u), find(v)) by rank with path compression
```

### Graph m-coloring (backtracking)

Backtracks over vertex color assignments {0..m-1} ensuring no adjacent vertices share a color.

Identifier: `graph_coloring_backtrack` · Input mode: `graph` · View: `graph` · Prerequisites: Backtracking · Tags: `coloring`, `backtracking`, `csp`

```text
reject self-loops; handle empty graph
for vertex u at index idx:
    try color c in 0..m-1 unused by neighbors
    recurse to idx + 1; unassign on failure
report chromatic coloring or unsolvable
```

### Ford-Fulkerson max flow (DFS)

Repeatedly pushes DFS augmenting paths through the residual network and extracts the exact min-cut.

Identifier: `ford_fulkerson` · Input mode: `graph` · View: `graph` · Prerequisites: Residual networks, Max-flow min-cut · Tags: `max-flow`, `min-cut`, `dfs`

```text
validate non-negative capacities
build residual forward/reverse edges
while DFS finds residual s->t path:
    augment flow along path and update residual caps; compute min-cut
```

### Edmonds-Karp max flow (BFS)

Strongly polynomial O(VE²) Ford-Fulkerson variant selecting shortest augmenting paths via BFS; computes min-cut.

Identifier: `edmonds_karp` · Input mode: `graph` · View: `graph` · Prerequisites: Residual networks, BFS · Tags: `max-flow`, `min-cut`, `bfs`

```text
validate non-negative capacities
build residual graph
while BFS finds shortest residual s->t path:
    push bottleneck flow along parent links & update residual; compute min-cut
```

### Dinic's max flow (level graph + blocking flow)

Constructs BFS level graphs and pushes blocking flows via DFS with current-arc pointers; computes min-cut.

Identifier: `dinic_max_flow` · Input mode: `graph` · View: `graph` · Prerequisites: Level graphs, Residual networks · Tags: `max-flow`, `min-cut`, `dinic`

```text
validate non-negative capacities
build residual graph
while BFS builds level graph reaching sink:
    push blocking flow via DFS with current-arc pointer; compute min-cut
```

### Hopcroft-Karp bipartite matching

Checks bipartiteness and computes maximum cardinality bipartite matching via multi-path BFS + DFS phases.

Identifier: `hopcroft_karp` · Input mode: `graph` · View: `graph` · Prerequisites: Bipartite graphs, Augmenting paths · Tags: `matching`, `bipartite`, `hopcroft-karp`

```text
2-color graph to partition U and V
BFS finds shortest augmenting path layers
DFS augments vertex-disjoint paths along layers
repeat phases while augmenting paths exist
return maximum matching
```

### Transitive closure (Warshall)

Reflexive transitive closure (reach[i][i] = 1) using Warshall's O(V³) bit-reachability DP.

Identifier: `transitive_closure` · Input mode: `graph` · View: `table` · Prerequisites: Adjacency representation · Tags: `reachability`, `warshall`, `matrix`

```text
initialize reach[i][i]=1 and edges reach[u][v]=1
for k from 0 to V - 1:
    for i from 0 to V - 1:
        if reach[i][k]: reach[i][j] |= reach[k][j]
```

### TSP brute force (exact, N <= 8)

Evaluates all (N-1)! vertex permutations from start (bounded N <= 8) to guarantee the global optimal tour.

Identifier: `tsp_brute_force` · Input mode: `graph` · View: `graph` · Prerequisites: Hamiltonian cycles · Tags: `tsp`, `exact`, `brute-force`

```text
check N <= 8
fix start vertex
generate permutations of remaining N-1 vertices
compute closed tour cost and keep minimum
return optimal tour
```

### TSP backtracking (exact, N <= 8)

DFS permutation search (bounded N <= 8) pruning partial tours whose cost already meets or exceeds best.

Identifier: `tsp_backtracking` · Input mode: `graph` · View: `graph` · Prerequisites: Backtracking · Tags: `tsp`, `exact`, `backtracking`

```text
check N <= 8
start at root; track partial cost
prune if non-negative partial_cost >= best_cost
close tour at depth N and update best
return optimal tour
```

### TSP Held-Karp bitmask DP (N <= 8)

Dynamic programming over visited bitmasks dp[mask][last] (bounded N <= 8) finding the exact minimum TSP tour.

Identifier: `tsp_dp_held_karp` · Input mode: `graph` · View: `graph` · Prerequisites: Bitmask DP · Tags: `tsp`, `exact`, `dp`, `held-karp`

```text
check N <= 8; dp[1<<s][s] = 0
for each visited mask containing s:
    for last in mask: try extending to unvisited v
close full_mask tours back to s
reconstruct optimal tour via predecessors
```

### TSP branch & bound (N <= 8)

Best-first search ordered by an admissible minimum-outgoing-edge lower bound (bounded N <= 8).

Identifier: `tsp_branch_bound` · Input mode: `graph` · View: `graph` · Prerequisites: Admissible lower bounds, Priority queue · Tags: `tsp`, `exact`, `branch-and-bound`

```text
check N <= 8; compute initial lower bound
pop lowest-bound partial tour from min-heap
prune states with lb >= best_cost
update incumbent when full tour closes
return optimal tour
```

### TSP nearest neighbor heuristic

Fast greedy TSP heuristic repeatedly moving to the closest unvisited vertex and returning to start.

Identifier: `tsp_nearest_neighbor` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `tsp`, `heuristic`, `greedy`

```text
start at start vertex
repeat N - 1 times:
    pick cheapest edge to an unvisited vertex
    advance and accumulate cost
close edge back to start
```

### TSP simulated annealing (seeded 2-opt)

Deterministic seeded (default seed=42) 2-opt local search accepting uphill moves with cooling probability exp(-Δ/T) (bounded initial fallback).

Identifier: `tsp_simulated_annealing` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `tsp`, `metaheuristic`, `simulated-annealing`

```text
build initial valid tour
pick random 2-opt reversal [i..j]
accept if shorter or with probability exp(-Δ/T)
update global best tour; cool temperature
return best tour found
```

### TSP genetic algorithm (seeded OX1)

Deterministic seeded (default seed=42) evolutionary TSP solver using Order Crossover (OX1) and swap mutation (bounded initial fallback).

Identifier: `tsp_genetic` · Input mode: `graph` · View: `graph` · Prerequisites: Adjacency representation · Tags: `tsp`, `metaheuristic`, `genetic-algorithm`

```text
seed population of valid tours
tournament-select parents
apply Order Crossover (OX1) & swap mutation
preserve elite & record improved best tour
return best tour
```

### Graph A* search

Informed best-first shortest path f(u) = g(u) + h(u) using Euclidean positions (or h=0 fallback when absent).

Identifier: `graph_a_star` · Input mode: `graph` · View: `graph` · Prerequisites: Admissible heuristics, Dijkstra · Tags: `pathfinding`, `a-star`, `heuristic`

```text
validate non-negative weights
push start with f = h(start)
pop lowest f(u) from min-heap
if u == goal: reconstruct optimal path
relax neighbors and push g(v) + h(v)
report unreachable if open set empties
```

### Graph greedy best-first search

Expands the frontier vertex minimizing heuristic h(u) toward goal; fast but not guaranteed optimal.

Identifier: `graph_greedy_bfs` · Input mode: `graph` · View: `graph` · Prerequisites: Heuristic functions · Tags: `pathfinding`, `greedy`, `heuristic`

```text
if empty: return
push start with key h(start)
pop lowest h(u) vertex
if u == goal: reconstruct discovered path
enqueue unseen neighbors by h(v)
report unreachable if frontier empties
```

## Design Techniques · 59

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `closest_pair_points` | Closest pair of points | O(n log n) | O(n log n) | O(n log n) | O(n) | `structure` |
| `strassen_matrix` | Strassen matrix multiplication | O(n^2.81) | O(n^2.81) | O(n^2.81) | O(n²) | `table` |
| `max_subarray_dc` | Maximum subarray · divide & conquer | O(n log n) | O(n log n) | O(n log n) | O(log n) | `array` |
| `karatsuba_mult` | Karatsuba fast multiplication | O(n^1.58) | O(n^1.58) | O(n^1.58) | O(n) | `table` |
| `fft_cooley_tukey` | Cooley–Tukey FFT | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `activity_selection` | Activity selection · greedy | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `fractional_knapsack` | Fractional knapsack | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `job_sequencing` | Job sequencing with deadlines | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `huffman_coding` | Huffman coding | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `optimal_merge_pattern` | Optimal merge pattern | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `coin_change_greedy` | Coin change · greedy | O(c log c) | O(c log c) | O(c log c) | O(c) | `table` |
| `interval_scheduling` | Interval scheduling · earliest finish | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `minimum_platforms` | Minimum railway platforms | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `egyptian_fraction` | Egyptian fraction · Fibonacci–Sylvester | O(nr) | O(nr) | O(nr) | O(nr) | `table` |
| `fib_memoization` | Fibonacci · top-down memoization | O(n) | O(n) | O(n) | O(n) | `table` |
| `fib_tabulation` | Fibonacci · bottom-up tabulation | O(n) | O(n) | O(n) | O(n) | `table` |
| `knapsack_01` | 0/1 Knapsack · DP | O(nW) | O(nW) | O(nW) | O(nW) | `table` |
| `unbounded_knapsack` | Unbounded knapsack · DP | O(nW) | O(nW) | O(nW) | O(W) | `table` |
| `coin_change_dp` | Coin change · minimum coins DP | O(nA) | O(nA) | O(nA) | O(A) | `table` |
| `lcs_dp` | Longest common subsequence · DP | O(mn) | O(mn) | O(mn) | O(mn) | `table` |
| `longest_common_substring` | Longest common substring · DP | O(mn) | O(mn) | O(mn) | O(mn) | `table` |
| `edit_distance` | Edit distance (Levenshtein) · DP | O(mn) | O(mn) | O(mn) | O(mn) | `table` |
| `matrix_chain_mult` | Matrix chain multiplication · DP | O(n³) | O(n³) | O(n³) | O(n²) | `table` |
| `rod_cutting` | Rod cutting · DP | O(n²) | O(n²) | O(n²) | O(n) | `table` |
| `subset_sum_dp` | Subset sum · DP | O(nS) | O(nS) | O(nS) | O(nS) | `table` |
| `equal_sum_partition` | Equal sum partition · DP | O(1)* | O(nS) | O(nS) | O(nS) | `table` |
| `min_path_sum_dp` | Minimum path sum · grid DP | O(mn) | O(mn) | O(mn) | O(mn) | `table` |
| `unique_paths_dp` | Unique grid paths · DP | O(mn) | O(mn) | O(mn) | O(mn) | `table` |
| `house_robber` | House robber · 1D DP | O(n) | O(n) | O(n) | O(n) | `table` |
| `word_break_dp` | Word break · DP | O(n²) | O(n²) | O(n²) | O(n) | `table` |
| `longest_palindromic_subseq` | Longest palindromic subsequence · DP | O(n²) | O(n²) | O(n²) | O(n²) | `table` |
| `boolean_parenthesization` | Boolean parenthesization · DP | O(n³) | O(n³) | O(n³) | O(n²) | `table` |
| `egg_dropping` | Egg dropping · minimax DP | O(ef log f) | O(ef log f) | O(ef log f) | O(ef) | `table` |
| `bitmask_dp_assignment` | Bitmask DP · worker assignment | O(n·2^n) | O(n·2^n) | O(n·2^n) | O(2^n) | `table` |
| `digit_dp_count` | Digit DP · digit-sum count | O(D·S) | O(D·S) | O(D·S) | O(D·S) | `table` |
| `tree_dp_independent_set` | Tree DP · max independent set | O(n) | O(n) | O(n) | O(n) | `table` |
| `interval_dp_burst_balloons` | Burst balloons · interval DP | O(n³) | O(n³) | O(n³) | O(n²) | `table` |
| `n_queens` | N-Queens · backtracking | O(n!) | O(n!) | O(n!) | O(n) | `structure` |
| `sudoku_solver` | Sudoku solver · backtracking | O(9^k) | O(9^k) | O(9^k) | O(k) | `structure` |
| `rat_in_maze` | Rat in a maze · backtracking | O(rc) | O(rc) | O(rc) | O(rc) | `structure` |
| `subset_generation` | Subset generation · power set | O(n·2^n) | O(n·2^n) | O(n·2^n) | O(n) | `structure` |
| `permutation_generation` | Permutation generation · backtracking | O(n·n!) | O(n·n!) | O(n·n!) | O(n) | `structure` |
| `combination_sum` | Combination sum · backtracking | O(n^(T/m)) | O(n^(T/m)) | O(n^(T/m)) | O(T/m) | `structure` |
| `word_search_grid` | Word search in grid · backtracking | O(rc) | O(rc·3^L) | O(rc·3^L) | O(L) | `structure` |
| `knights_tour` | Knight's tour · Warnsdorff backtracking | O(n²) | O(n²) | O(8^(n²)) | O(n²) | `structure` |
| `tower_of_hanoi` | Tower of Hanoi | O(2^n) | O(2^n) | O(2^n) | O(n) | `structure` |
| `m_coloring` | Graph m-coloring · backtracking | O(n) | O(m^n) | O(m^n) | O(n) | `structure` |
| `palindrome_partitioning` | Palindrome partitioning · backtracking | O(n·2^n) | O(n·2^n) | O(n·2^n) | O(n) | `structure` |
| `crossword_solver` | Crossword puzzle solver · backtracking | O(W!) | O(W!) | O(W!) | O(W) | `structure` |
| `knapsack_branch_bound` | 0/1 Knapsack · branch & bound | O(n log n) | O(2^n) | O(2^n) | O(2^n) | `table` |
| `assignment_branch_bound` | Assignment problem · branch & bound | O(n²) | O(n!) | O(n!) | O(n!) | `table` |
| `job_scheduling_bb` | Job scheduling · branch & bound | O(n log n) | O(2^n) | O(2^n) | O(2^n) | `table` |
| `randomized_quicksort` | Randomized quicksort (3-way) | O(n) | O(n log n) | O(n²) | O(log n) | `array` |
| `randomized_quickselect` | Randomized quickselect | O(n) | O(n) | O(n²) | O(1) | `array` |
| `miller_rabin` | Miller–Rabin primality test | O(k log³ n) | O(k log³ n) | O(k log³ n) | O(1) | `table` |
| `monte_carlo_pi` | Monte Carlo π estimation | O(N) | O(N) | O(N) | O(1) | `structure` |
| `las_vegas_nqueens` | Las Vegas N-Queens | O(n²) | O(n²)* | O(restarts·n²) | O(n) | `structure` |
| `karger_min_cut` | Karger's randomized min cut | O(V²) | O(T·V²) | O(T·V²) | O(V + E) | `graph` |
| `reservoir_sampling` | Reservoir sampling · Algorithm R | O(n) | O(n) | O(n) | O(k) | `table` |

### Closest pair of points

Divide points by median x-coordinate, solve halves recursively, then inspect strip within distance d.

Identifier: `closest_pair_points` · Input mode: `params` · View: `structure` · Tags: `divide-and-conquer`, `geometry`

```text
sort points by x and by y
if n <= 3: check all pairs directly
split around median x into left and right halves
d = min(solve(left), solve(right))
filter points within d of split line sorted by y
compare each strip point with up to 7 neighbors
return global minimum distance and pair
```

### Strassen matrix multiplication

Pads matrices to a power of two and computes 7 recursive block products instead of 8.

Identifier: `strassen_matrix` · Input mode: `params` · View: `table` · Tags: `divide-and-conquer`, `matrix`

```text
pad A and B to next power of 2 size n
if n == 1: return [[A[0][0] * B[0][0]]]
partition A and B into 4 quadrants each
compute 7 Strassen products M1..M7
combine M1..M7 into C11, C12, C21, C22
strip padding to original output dimensions
```

### Maximum subarray · divide & conquer

Finds the maximum contiguous subarray sum by taking the best of left, right, and midpoint-crossing sums.

Identifier: `max_subarray_dc` · Input mode: `array` · View: `array` · Tags: `divide-and-conquer`, `subarray`

```text
if empty: return sum 0
if low == high: return values[low]
mid = (low + high) // 2
solve left [low, mid] and right [mid+1, high]
scan left suffix and right prefix for best crossing sum
compare left, right, and crossing sums
return best sum and endpoints
```

### Karatsuba fast multiplication

Splits operands into high/low halves and computes three recursive products instead of four.

Identifier: `karatsuba_mult` · Input mode: `params` · View: `table` · Tags: `divide-and-conquer`, `arithmetic`

```text
handle signs and zero operands
if single digit: return a * b
split a, b at half digit length m
z0 = low1 * low2; z2 = high1 * high2
z1 = (low1 + high1) * (low2 + high2) - z2 - z0
combine z2 * 10^(2m) + z1 * 10^m + z0
```

### Cooley–Tukey FFT

Iterative radix-2 Fast Fourier Transform (with optional zero-padding and inverse mode) via real/imag butterflies.

Identifier: `fft_cooley_tukey` · Input mode: `params` · View: `table` · Tags: `divide-and-conquer`, `signal-processing`

```text
zero-pad signal to power of 2 length N
permute elements by bit-reversed indices
for butterfly block size 2, 4, ..., N:
    compute twiddle factors cos(θ), sin(θ)
    combine upper and lower butterfly pairs
scale by 1/N if inverse transform requested
```

### Activity selection · greedy

Selects the maximum number of mutually compatible activities by sorting on earliest finish time.

Identifier: `activity_selection` · Input mode: `params` · View: `table` · Tags: `greedy`, `scheduling`

```text
sort activities by finish time ascending
last_finish = -infinity
for each activity (start, finish):
    if start >= last_finish: select and update last_finish
    else: skip overlapping activity
```

### Fractional knapsack

Greedily takes items by highest value-to-weight ratio, taking a fraction of the last item if needed.

Identifier: `fractional_knapsack` · Input mode: `params` · View: `table` · Tags: `greedy`, `optimization`

```text
compute value/weight ratio and sort descending
for each item while remaining capacity > 0:
    if item weight <= remaining: take whole item
    else: take remaining / weight fraction
return maximum achievable total value
```

### Job sequencing with deadlines

Schedules unit-time jobs in descending profit order into the latest free slot before each deadline.

Identifier: `job_sequencing` · Input mode: `params` · View: `table` · Tags: `greedy`, `scheduling`

```text
sort jobs by profit descending
allocate timeline slots up to max deadline
for each job: find latest free slot <= deadline
if found: schedule job and add profit; else reject
```

### Huffman coding

Builds an optimal prefix-free binary code by repeatedly merging the two lowest-frequency nodes.

Identifier: `huffman_coding` · Input mode: `params` · View: `table` · Tags: `greedy`, `compression`

```text
handle empty or single-symbol alphabets
push all (frequency, symbol) nodes onto min-heap
while heap has more than one node:
    pop two smallest nodes and merge their frequencies
traverse tree to assign '0'/'1' prefix-free codes
```

### Optimal merge pattern

Minimizes total record movements when merging sorted files by always merging the two smallest files.

Identifier: `optimal_merge_pattern` · Input mode: `params` · View: `table` · Tags: `greedy`, `heap`

```text
if <= 1 file: merge cost is 0
heapify file sizes into a min-heap
while > 1 file: pop two smallest, add cost, push sum
return cumulative merge cost
```

### Coin change · greedy

Takes as many of the largest coin <= remaining amount. Optimal for canonical coin systems (not arbitrary ones).

Identifier: `coin_change_greedy` · Input mode: `params` · View: `table` · Tags: `greedy`, `coins`

```text
sort positive coin denominations descending
for each coin while remaining > 0:
    count = remaining // coin; remaining %= coin
return coins used and whether change is exact
```

### Interval scheduling · earliest finish

Selects a maximum-cardinality subset of non-overlapping intervals by earliest finishing endpoint.

Identifier: `interval_scheduling` · Input mode: `params` · View: `table` · Tags: `greedy`, `intervals`

```text
sort intervals by end time ascending
track end time of last accepted interval
if interval start >= last_end: accept interval
else: reject due to overlap
```

### Minimum railway platforms

Sweeps sorted arrival and departure times with two pointers to find peak concurrent trains.

Identifier: `minimum_platforms` · Input mode: `params` · View: `table` · Tags: `greedy`, `sweep-line`

```text
sort arrival and departure times separately
initialize pointers i = j = 0, platforms = 0
while arrivals remain:
    if arrival <= departure: increment platforms; else decrement
return maximum concurrent platforms needed
```

### Egyptian fraction · Fibonacci–Sylvester

Decomposes a positive fraction into distinct unit fractions 1/d by greedily choosing d = ceil(dr / nr).

Identifier: `egyptian_fraction` · Input mode: `params` · View: `table` · Tags: `greedy`, `number-theory`

```text
extract integer part if numerator >= denominator
while remaining numerator > 0:
    d = ceil(dr / nr); record 1/d
    subtract 1/d and reduce fraction by gcd
```

### Fibonacci · top-down memoization

Computes Fibonacci numbers recursively while caching solved subproblems in a memo table.

Identifier: `fib_memoization` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `memoization`

```text
if k in memo: return memo[k]
if k <= 1: memo[k] = k
else: solve(k - 1) + solve(k - 2)
store memo[k] and return value
```

### Fibonacci · bottom-up tabulation

Fills a 1D DP table iteratively from F(0) and F(1) up to F(n).

Identifier: `fib_tabulation` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `tabulation`

```text
dp[0] = 0
if n >= 1: dp[1] = 1
for i from 2 to n:
    dp[i] = dp[i - 1] + dp[i - 2]
```

### 0/1 Knapsack · DP

Computes maximum value without splitting items via 2D DP table over item prefix and capacity.

Identifier: `knapsack_01` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `knapsack`

```text
initialize (n+1) x (W+1) DP table to 0
for each item i and capacity w:
    dp[i][w] = dp[i-1][w]
    if weight[i] <= w: maximize with value[i] + dp[i-1][w - weight[i]]
backtrack table to reconstruct chosen item indices
```

### Unbounded knapsack · DP

Allows unlimited copies of each item type using a 1D DP table over capacity 0..W.

Identifier: `unbounded_knapsack` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `knapsack`

```text
initialize dp[0..W] = 0
for each capacity w from 1 to W:
    for each item with weight <= w: maximize dp[w - weight] + value
reconstruct item choices from parent pointers
```

### Coin change · minimum coins DP

Finds the minimum number of coins summing to target amount (or reports impossibility as 'inf').

Identifier: `coin_change_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `coins`

```text
dp[0] = 0; dp[1..amount] = inf
for a from 1 to amount:
    for each coin <= a:
        dp[a] = min(dp[a], dp[a - coin] + 1)
reconstruct coins used if dp[amount] is finite
```

### Longest common subsequence · DP

Finds the longest common subsequence between two strings via a 2D prefix DP table.

Identifier: `lcs_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `strings`

```text
initialize (m+1) x (n+1) table to 0
for i in 1..m, j in 1..n:
    if s1[i-1] == s2[j-1]: dp[i][j] = 1 + dp[i-1][j-1]
    else: dp[i][j] = max(dp[i-1][j], dp[i][j-1])
backtrack from (m, n) to recover LCS characters
```

### Longest common substring · DP

Tracks the longest matching suffix at each (i, j) pair; resets to 0 on character mismatch.

Identifier: `longest_common_substring` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `strings`

```text
initialize (m+1) x (n+1) table to 0
for i in 1..m, j in 1..n:
    if s1[i-1] == s2[j-1]: dp[i][j] = dp[i-1][j-1] + 1
    else: dp[i][j] = 0; track global maximum length
```

### Edit distance (Levenshtein) · DP

Computes minimum single-character insertions, deletions, and replacements to transform s1 into s2.

Identifier: `edit_distance` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `strings`

```text
initialize row 0 and col 0 with prefix lengths
for i in 1..m, j in 1..n:
    if s1[i-1] == s2[j-1]: dp[i][j] = dp[i-1][j-1]
    else: dp[i][j] = 1 + min(insert, delete, replace)
trace operations back from (m, n) to (0, 0)
```

### Matrix chain multiplication · DP

Finds the optimal parenthesization minimizing scalar multiplications for a chain of matrices.

Identifier: `matrix_chain_mult` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `interval-dp`

```text
dp[i][i] = 0 for single matrices
for chain length L from 2 to n:
    for start i, end j = i + L - 1:
        try every split k in [i, j-1] and keep minimum cost
reconstruct optimal parenthesization from split table
```

### Rod cutting · DP

Determines the optimal cuts of a rod of length n to maximize total sale revenue.

Identifier: `rod_cutting` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `optimization`

```text
dp[0] = 0
for length i from 1 to L:
    for first cut j from 1 to min(i, len(prices)):
        dp[i] = max(dp[i], prices[j-1] + dp[i-j])
reconstruct optimal piece lengths
```

### Subset sum · DP

Determines if a subset sums to target S and reconstructs a witnessing subset.

Identifier: `subset_sum_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `subset`

```text
dp[i][0] = True for all prefixes
for item i and sum s from 1 to target:
    if negative values: track reachable sum dictionary
    else: dp[i][s] = dp[i-1][s] or dp[i-1][s - val]
reconstruct subset if dp[n][target] is True
```

### Equal sum partition · DP

Checks whether an array can be split into two subsets of equal sum via subset-sum DP on total/2.

Identifier: `equal_sum_partition` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `subset`

```text
compute total sum; return False immediately if odd
initialize subset-sum DP table for target = total // 2
for each item i and sum s:
    dp[i][s] = dp[i-1][s] or dp[i-1][s - val]
partition elements into partition_a and partition_b
```

### Minimum path sum · grid DP

Computes the minimum-cost path from top-left to bottom-right moving only right or down.

Identifier: `min_path_sum_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `grid`

```text
handle empty grid
fill first row and first column prefix sums
for each interior cell (r, c):
    dp[r][c] = grid[r][c] + min(dp[r-1][c], dp[r][c-1])
backtrack from bottom-right to reconstruct path
```

### Unique grid paths · DP

Counts distinct right/down paths from (0, 0) to (rows-1, cols-1), respecting optional obstacles.

Identifier: `unique_paths_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `combinatorics`

```text
return 0 for zero dimensions or blocked cells
dp[0][0] = 1 unless blocked
for each cell (r, c):
    dp[r][c] = dp[r-1][c] + dp[r][c-1]
```

### House robber · 1D DP

Maximizes non-adjacent sum along a row of houses and reconstructs chosen indices.

Identifier: `house_robber` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `1d-dp`

```text
dp[0] = max(0, nums[0])
dp[1] = max(dp[0], nums[1])
for i from 2 to n - 1:
    dp[i] = max(dp[i-1], dp[i-2] + nums[i])
backtrack decisions to list robbed indices
```

### Word break · DP

Checks if string s can be segmented into dictionary words and reconstructs a valid segmentation.

Identifier: `word_break_dp` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `strings`

```text
dp[0] = True (empty prefix)
for prefix length i from 1 to n:
    for split j from 0 to i - 1:
        if dp[j] and s[j:i] in word_dict: dp[i] = True
backtrack parent links to recover word sequence
```

### Longest palindromic subsequence · DP

Computes the longest palindromic subsequence via interval DP and reconstructs the palindrome.

Identifier: `longest_palindromic_subseq` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `strings`

```text
dp[i][i] = 1 for all single characters
for substring length L from 2 to n:
    for start i, end j = i + L - 1:
        if s[i] == s[j]: dp[i][j] = 2 + dp[i+1][j-1]; else max(dp[i+1][j], dp[i][j-1])
reconstruct symmetric left/right characters
```

### Boolean parenthesization · DP

Counts ways to parenthesize a boolean expression of T/F and &, |, ^ operators to evaluate True.

Identifier: `boolean_parenthesization` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `interval-dp`

```text
initialize diagonal T[i][i] and F[i][i]
for subexpression length L from 2 to n:
    for split operator k between i and j:
        accumulate True and False counts per operator truth table
```

### Egg dropping · minimax DP

Finds the minimum worst-case trials needed with e eggs and f floors to locate the critical floor.

Identifier: `egg_dropping` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `minimax`

```text
set base cases dp[1][f] = f and dp[e][1] = 1
for eggs e from 2 to E and floors f from 2 to F:
    for drop floor x in 1..f:
        dp[e][f] = min over x of (1 + max(dp[e-1][x-1], dp[e][f-x]))
```

### Bitmask DP · worker assignment

Solves the minimum-cost bipartite assignment problem using subset bitmasks over assigned tasks.

Identifier: `bitmask_dp_assignment` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `bitmask`

```text
dp[0] = 0
for each reachable bitmask of assigned tasks:
    worker = popcount(mask)
    for each unassigned task: relax dp[mask | (1 << task)]
reconstruct optimal worker-to-task assignment
```

### Digit DP · digit-sum count

Counts integers in [low, high] whose digits sum to digit_sum_target using tight-bound memoization.

Identifier: `digit_dp_count` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `digit-dp`

```text
decompose count([low, high]) = count(high) - count(low - 1)
memoize dfs(pos, cur_sum, tight)
branch over digit d from 0 to (digits[pos] if tight else 9)
return 1 at end iff cur_sum == target_sum
combine prefix counts for exact range answer
```

### Tree DP · max independent set

Computes the maximum-weight independent set on a tree with skip/take states per subtree.

Identifier: `tree_dp_independent_set` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `tree-dp`

```text
build adjacency list from edges
post-order DFS computing dp[u][0] (skip) and dp[u][1] (take)
dp[u][0] += max(dp[v][0], dp[v][1])
dp[u][1] = weight[u] + sum(dp[v][0])
top-down pass reconstructs selected nodes
```

### Burst balloons · interval DP

Maximizes coins by choosing which balloon k bursts LAST inside each open interval (left, right).

Identifier: `interval_dp_burst_balloons` · Input mode: `params` · View: `table` · Tags: `dynamic-programming`, `interval-dp`

```text
pad balloons with virtual boundary 1s
for interval width from 2 to m - 1:
    for each (left, right) pair:
        dp[left][right] = max over last burst k of arr[left]*arr[k]*arr[right] + dp[left][k] + dp[k][right]
```

### N-Queens · backtracking

Places n non-attacking queens row by row while tracking occupied columns and both diagonals.

Identifier: `n_queens` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `constraint-satisfaction`

```text
if row == n: solution complete
for each column c in 0..n-1:
    if c and diagonals safe: place queen
    recurse to row + 1
    if dead end: remove queen and backtrack
report solved board or no solution
```

### Sudoku solver · backtracking

Solves a 4x4 or 9x9 Sudoku using bitmask constraint tracking and Minimum Remaining Values (MRV) selection.

Identifier: `sudoku_solver` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `puzzle`

```text
validate initial clues and build row/col/box bitmasks
if no empty cells remain: return solved
pick empty cell with fewest valid candidate digits (MRV)
try each candidate digit and recurse
undo placement and backtrack on conflict
display solved board or unsolvable status
```

### Rat in a maze · backtracking

Explores open maze cells from (0, 0) to bottom-right via DFS; dead-end cells remain marked visited so each cell is explored at most once.

Identifier: `rat_in_maze` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `maze`

```text
check start and goal cells are open
mark current cell visited and append to path
if at goal: return path
try D, R, U, L unvisited open neighbors recursively
unmark path cell and retain dead-end marker on backtrack
```

### Subset generation · power set

Generates all 2^n subsets via binary include/exclude recursion.

Identifier: `subset_generation` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `combinatorics`

```text
at index == n: record copy of current subset
record snapshot
include nums[index] and recurse
exclude nums[index] and recurse
```

### Permutation generation · backtracking

Generates all n! orderings by swapping each remaining element into the current prefix.

Identifier: `permutation_generation` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `combinatorics`

```text
if start == n: record current permutation
emit snapshot
for i from start to n - 1: swap(start, i), recurse, swap back
```

### Combination sum · backtracking

Finds all unique combinations of positive candidates (with reuse) summing to target.

Identifier: `combination_sum` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `combinatorics`

```text
sort unique positive candidates
if remaining == 0: record combination
for each candidate >= last chosen and <= remaining:
    include candidate and recurse with rem - val
pop candidate on backtrack
```

### Word search in grid · backtracking

Searches 4-adjacent grid cells for a target word without revisiting a cell in the same path.

Identifier: `word_search_grid` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `strings`

```text
handle empty word or empty board
scan every cell matching word[0]
if board[r][c] != word[idx]: return False
mark cell used and match remaining characters in 4 directions
if idx == len(word) - 1: return True
restore cell on backtrack
report search outcome
```

### Knight's tour · Warnsdorff backtracking

Finds a knight's tour on bounded boards (up to 6x6), ordering moves by Warnsdorff's fewest-onward-moves heuristic.

Identifier: `knights_tour` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `chess`

```text
mark start square as step 0
if step_idx == n*n: tour complete
sort unvisited knight moves by onward degree ascending
place knight at next square and recurse
backtrack if all branches fail
report complete tour or no tour
```

### Tower of Hanoi

Recursively transfers n discs from peg A to peg C via auxiliary peg B without placing a larger disc on a smaller one.

Identifier: `tower_of_hanoi` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `recursion`

```text
initialize n discs on Source peg A
move top n - 1 discs from src to aux via dst
move largest disc from src to dst
move n - 1 discs from aux to dst via src
```

### Graph m-coloring · backtracking

Assigns colors 1..m to graph vertices so no adjacent vertices share a color.

Identifier: `m_coloring` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `graph-coloring`

```text
if all vertices colored: return True
for each color c in 1..m:
    if no neighbor uses c: assign c
    recurse to next vertex
    on failure: reset color to 0 and backtrack
```

### Palindrome partitioning · backtracking

Enumerates all partitions of string s where every piece is a palindrome.

Identifier: `palindrome_partitioning` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `strings`

```text
if start == len(s): record current partition
emit partition snapshot
for each palindrome prefix s[start:end]: append and recurse
```

### Crossword puzzle solver · backtracking

Extracts horizontal and vertical word slots and fills matching intersecting words via backtracking.

Identifier: `crossword_solver` · Input mode: `params` · View: `structure` · Tags: `backtracking`, `puzzle`

```text
scan grid for horizontal and vertical slots
if all slots filled: return solved board
try each unused word of matching length and compatible intersections
place word letters and recurse
restore previous slot characters on backtrack
```

### 0/1 Knapsack · branch & bound

Best-first Branch & Bound using fractional-knapsack LP upper bounds to prune suboptimal branches.

Identifier: `knapsack_branch_bound` · Input mode: `params` · View: `table` · Tags: `branch-and-bound`, `knapsack`

```text
sort items by value/weight ratio descending
compute fractional upper bound for root node
pop node with highest upper bound
prune if upper bound <= best integer profit
branch on include (if feasible) and exclude children
```

### Assignment problem · branch & bound

Least-cost Branch & Bound minimizing total assignment cost using remaining row-minimum lower bounds.

Identifier: `assignment_branch_bound` · Input mode: `params` · View: `table` · Tags: `branch-and-bound`, `assignment`

```text
compute initial lower bound as sum of row minimums
pop node with smallest lower bound from min-heap
branch across unassigned tasks for next worker
prune subtrees whose lower bound >= best cost
update best cost and assignment at leaf
```

### Job scheduling · branch & bound

Minimizes late-job penalties via Earliest-Due-Date ordering and Least-Cost Branch & Bound.

Identifier: `job_scheduling_bb` · Input mode: `params` · View: `table` · Tags: `branch-and-bound`, `scheduling`

```text
sort jobs by deadline (EDD feasibility order)
compute lower bound from penalty + infeasible remaining jobs
pop lowest-bound node from min-heap
prune if lower bound >= best penalty
update best schedule when reaching leaf level
```

### Randomized quicksort (3-way)

Selects a seeded random pivot and applies 3-way partitioning so duplicates and adversarial orderings stay fast.

Identifier: `randomized_quicksort` · Input mode: `array` · View: `array` · Tags: `randomized`, `sorting`

```text
if low >= high: return
pick random pivot index in [low, high] and move to front
partition into < pivot, == pivot, > pivot
swap smaller keys left
swap larger keys right
recurse on smaller side and iterate on larger side
```

### Randomized quickselect

Finds the k-th smallest element (1-based) in expected linear time using seeded random 3-way pivots.

Identifier: `randomized_quickselect` · Input mode: `array` · View: `array` · Parameter: **k (1-based)** (default `3`) · Tags: `randomized`, `selection`

```text
return None if empty or k outside [1, n]
pick random pivot in [low, high]
3-way partition into [low..lt-1], [lt..gt], [gt+1..high]
compare elements against pivot
if target index in [lt, gt]: return pivot
narrow search to left or right partition
```

### Miller–Rabin primality test

Seeded probabilistic primality test checking modular exponentiation witnesses for n - 1 = d * 2^s.

Identifier: `miller_rabin` · Input mode: `params` · View: `table` · Tags: `randomized`, `number-theory`

```text
handle n < 2, n in {2, 3}, and even n
factor n - 1 = d * 2^s
for each round up to k:
    choose random base a in [2, n - 2]; compute a^d mod n
    square up to s - 1 times looking for n - 1
    if never -1 mod n: return composite witness
```

### Monte Carlo π estimation

Samples seeded random points in [0, 1]^2 and estimates π = 4 * inside_quarter_circle / samples.

Identifier: `monte_carlo_pi` · Input mode: `params` · View: `structure` · Tags: `randomized`, `monte-carlo`

```text
initialize inside count = 0
for i from 1 to samples:
    sample seeded (x, y) in [0, 1]^2
    if x² + y² <= 1: increment inside; update 4 * inside / i
```

### Las Vegas N-Queens

Places queens row by row by sampling uniformly from safe columns and restarting on dead ends.

Identifier: `las_vegas_nqueens` · Input mode: `params` · View: `structure` · Tags: `randomized`, `las-vegas`

```text
detect trivial impossible sizes n in {2, 3}
for each restart attempt:
    for row 0..n-1: find safe columns
    if no safe column: restart from row 0
    choose random safe column and place queen
return valid board once all n rows succeed
```

### Karger's randomized min cut

Repeatedly contracts seeded random edges until two supernodes remain and retains the minimum cut across T trials.

Identifier: `karger_min_cut` · Input mode: `graph` · View: `graph` · Tags: `randomized`, `graph-cut`

```text
handle <= 1 node or edgeless disconnected graphs
for each randomized contraction trial:
    pick a random edge proportional to weight and contract
    remove self-loops until 2 supernodes remain
retain minimum cut and highlight cut edges
```

### Reservoir sampling · Algorithm R

Selects k items uniformly at random from a single pass over an unknown-length stream.

Identifier: `reservoir_sampling` · Input mode: `params` · View: `table` · Tags: `randomized`, `streaming`

```text
handle k <= 0 or empty stream
copy first k items into reservoir
for stream item at index i >= k:
    draw random j in [0, i]; if j < k: reservoir[j] = item
```

## AI Search & Logic · 39

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `a_star` | A* search | O(E)* | O(E log V) | O(E log V) | O(V) | `array` |
| `greedy_bfs` | Greedy best-first search | O(d)* | O(E log V) | O(E log V) | O(V) | `array` |
| `hill_climbing` | Hill climbing · steepest-ascent | O(d) | O(V) | O(V) | O(1) | `array` |
| `bfs_grid` | Breadth-first search · grid | O(1) | O(V + E) | O(V + E) | O(V) | `array` |
| `uniform_cost_search` | Uniform-cost search (UCS) | O(b^1) | O(b^(1 + floor(C*/ε))) | O(b^(1 + floor(C*/ε))) | O(b^(1 + floor(C*/ε))) | `graph` |
| `depth_limited_search` | Depth-limited search (DLS) | O(1) | O(b^l) | O(b^l) | O(b·l) | `graph` |
| `iterative_deepening_dfs` | Iterative deepening DFS (IDDFS) | O(b) | O(b^d) | O(b^d) | O(b·d) | `graph` |
| `bidirectional_bfs` | Bidirectional BFS | O(1) | O(b^(d/2)) | O(b^(d/2)) | O(b^(d/2)) | `graph` |
| `best_first_search` | Best-first search · greedy graph | O(d) | O(b^m) | O(b^m) | O(b^m) | `graph` |
| `rbfs_search` | Recursive best-first search (RBFS) | O(d) | O(b^d) | O(b^d) | O(b·d) | `graph` |
| `memory_bounded_a_star` | Simplified memory-bounded A* (SMA*) | O(d) | O(E log V) | O(b^d) | O(M) | `graph` |
| `beam_search` | Beam search · graph | O(k·d) | O(k·b·d) | O(k·b·d) | O(k) | `graph` |
| `ida_star` | Iterative deepening A* (IDA*) | O(d) | O(b^d) | O(b^d) | O(d) | `graph` |
| `simple_hill_climbing` | Simple hill climbing | O(1) | O(n) | O(n) | O(1) | `structure` |
| `stochastic_hill_climbing` | Stochastic hill climbing | O(1) | O(n) | O(n) | O(1) | `table` |
| `random_restart_hill_climbing` | Random-restart hill climbing | O(n) | O(r·n) | O(r·n) | O(1) | `table` |
| `simulated_annealing` | Simulated annealing | O(k) | O(k) | O(k) | O(1) | `table` |
| `genetic_algorithm` | Genetic algorithm (GA) | O(g·p) | O(g·p·L) | O(g·p·L) | O(p·L) | `table` |
| `local_beam_search` | Local beam search | O(k) | O(k·d) | O(k·n) | O(k) | `structure` |
| `tabu_search` | Tabu search | O(k) | O(k·b) | O(k·b) | O(tenure) | `table` |
| `minimax` | Minimax game search | O(b^m) | O(b^m) | O(b^m) | O(b·m) | `graph` |
| `alpha_beta_pruning` | Alpha-beta pruning | O(b^(m/2)) | O(b^(3m/4)) | O(b^m) | O(b·m) | `graph` |
| `negamax` | Negamax search | O(b^m) | O(b^m) | O(b^m) | O(b·m) | `graph` |
| `mcts_search` | Monte Carlo tree search (MCTS · UCB1) | O(N) | O(N·d) | O(N·d) | O(N) | `table` |
| `expectiminimax` | Expectiminimax search | O(b^m) | O((b·n)^m) | O((b·n)^m) | O(b·m) | `graph` |
| `csp_backtracking` | CSP backtracking search | O(n) | O(d^n) | O(d^n) | O(n) | `structure` |
| `csp_forward_checking` | CSP with forward checking | O(n) | O(d^n) | O(d^n) | O(n·d) | `structure` |
| `ac3_arc_consistency` | AC-3 arc consistency | O(e·d²) | O(e·d³) | O(e·d³) | O(e) | `table` |
| `csp_mrv_degree_lcv` | CSP with MRV, Degree & LCV | O(n) | O(d^n) | O(d^n) | O(n·d) | `structure` |
| `forward_chaining` | Propositional forward chaining | O(n) | O(|KB|) | O(|KB|) | O(|KB|) | `table` |
| `backward_chaining` | Propositional backward chaining | O(1) | O(|KB|) | O(|KB|) | O(d) | `table` |
| `propositional_resolution` | Propositional resolution refutation | O(1) | O(2^n) | O(2^n) | O(2^n) | `table` |
| `robinson_unification` | Robinson's FOL unification | O(n) | O(n) | O(2^n) | O(2^n) | `table` |
| `semantic_network_reasoning` | Semantic network inheritance | O(1) | O(V + E) | O(V + E) | O(V) | `graph` |
| `rule_based_inference` | Rule-based production system | O(r) | O(r·k) | O(r·k) | O(|WM|) | `table` |
| `wumpus_world` | Wumpus World 4x4 KB agent | O(16) | O(V·|KB|) | O(V·|KB|) | O(16) | `structure` |
| `eight_puzzle_a_star` | 8-Puzzle solver · A* Manhattan | O(d) | O(b^d) | O(b^d) | O(b^d) | `structure` |
| `rule_chatbot_trace` | Rule-based college chatbot | O(r) | O(r·t) | O(r·t) | O(r) | `table` |
| `info_retrieval_tfidf` | Information retrieval · TF-IDF cosine | O(N·V) | O(N·V) | O(N·V) | O(N·V) | `table` |

### A* search

Balances path cost g(n) and admissible Manhattan heuristic h(n) via f(n) = g(n) + h(n). Finds minimum-cost paths on weighted grids and routes around traps.

Identifier: `a_star` · Input mode: `array` · View: `array`

```text
open = min-heap by f = g + h starting at S
while open is not empty:
    pop cell with smallest f = g + h
    if cell == goal: return optimal path
    for each open neighbor:
        tentative_g = g[cell] + step_cost(neighbor)
        if tentative_g < g[neighbor]: update parent and push
return no path if open empties
```

### Greedy best-first search

Orders the frontier strictly by Manhattan distance h(n) to the goal, ignoring g(n). Fast on open maps, but can pick costly paths across weighted terrain.

Identifier: `greedy_bfs` · Input mode: `array` · View: `array`

```text
open = min-heap by h(n) starting at S
while open is not empty:
    pop cell with smallest h(n)
    if cell == goal: return path
    for each unvisited open neighbor:
        mark seen, set parent, push with h(neighbor)
return no path if open empties
```

### Hill climbing · steepest-ascent

Always moves to the neighbor with strictly lowest distance h(n) to the goal without keeping a backtrack frontier. Stops if trapped in a local minimum.

Identifier: `hill_climbing` · Input mode: `array` · View: `array`

```text
current = start
while true:
    if current == goal: return path
    pick open neighbor with strictly lowest h(n)
    if no neighbor improves h(current):
        stop at local minimum
    current = best_neighbor
```

### Breadth-first search · grid

Explores level by level without a heuristic or edge weights. Guarantees fewest steps on unweighted grids, but ignores high-cost terrain.

Identifier: `bfs_grid` · Input mode: `array` · View: `array`

```text
queue = FIFO queue starting at S
while queue is not empty:
    pop oldest cell from queue
    if cell == goal: return path
    for each unvisited open neighbor:
        mark seen, set parent, enqueue
return no path if queue empties
```

### Uniform-cost search (UCS)

Expands the frontier node with lowest cumulative path cost g(n), guaranteeing minimum-cost paths on non-negative edge weights.

Identifier: `uniform_cost_search` · Input mode: `graph` · View: `graph` · Tags: `uninformed`, `optimal`, `graph-search`

```text
push (0, start) into min-heap
while heap is non-empty:
    pop node with minimum g(n)
    if node == goal: return optimal path
    for each neighbor (nxt, w):
        if g(node) + w < best_g[nxt]: update and push
return unreachable if heap empties
```

### Depth-limited search (DLS)

Performs depth-first traversal bounded by cutoff depth l to prevent infinite descent in deep or cyclic graphs.

Identifier: `depth_limited_search` · Input mode: `graph` · View: `graph` · Tags: `uninformed`, `depth-limited`, `graph-search`

```text
call dls(start, depth=0, limit=l)
visit node at current depth
if node == goal: return found
if depth >= limit: signal cutoff
recurse on unvisited path neighbors
```

### Iterative deepening DFS (IDDFS)

Runs depth-limited search for increasing depth bounds 0, 1, ..., max_depth, combining BFS depth optimality with linear DFS space.

Identifier: `iterative_deepening_dfs` · Input mode: `graph` · View: `graph` · Tags: `uninformed`, `optimal-hops`, `iddfs`

```text
for limit from 0 to max_depth:
    run depth_limited_search(limit)
    if goal found:
        return depth-optimal path
    if no cutoff occurred: stop
```

### Bidirectional BFS

Searches simultaneously forward from start and backward from goal until frontiers meet, cutting exponential branching in half.

Identifier: `bidirectional_bfs` · Input mode: `graph` · View: `graph` · Tags: `uninformed`, `bidirectional`, `bfs`

```text
init forward queue at start, backward queue at goal
if start == goal: return [start]
expand smaller frontier (forward)
or expand smaller reverse frontier (backward)
if frontiers intersect at node: stitch path
return unreachable if either queue empties
```

### Best-first search · greedy graph

Orders frontier vertices strictly by heuristic estimate h(n) toward goal, trading optimality for speed.

Identifier: `best_first_search` · Input mode: `graph` · View: `graph` · Tags: `informed`, `greedy`, `heuristic`

```text
push (h(start), start) into min-heap
while heap is non-empty:
    pop node with minimum h(n)
    if node == goal: return path
    for each unseen neighbor:
        mark seen and push h(neighbor)
return unreachable if heap empties
```

### Recursive best-first search (RBFS)

Simulates A* in linear space by tracking an f-limit from the best alternative branch and backing up f-values on unwind.

Identifier: `rbfs_search` · Input mode: `graph` · View: `graph` · Tags: `informed`, `linear-space`, `optimal`

```text
start rbfs(start, f=h(start), f_limit=inf)
expand node and update child f = max(g + h, f_parent)
sort children by backed-up f-value
if best_f > f_limit: unwind returning best_f
recurse on best child with min(f_limit, alt_f)
return optimal path on reaching goal
return unreachable if no path exists
```

### Simplified memory-bounded A* (SMA*)

Expands lowest-f nodes up to memory_limit M; when full, drops the highest-f leaf and backs up its f-value to the parent.

Identifier: `memory_bounded_a_star` · Input mode: `graph` · View: `graph` · Tags: `informed`, `memory-bounded`, `sma-star`

```text
insert root into bounded memory pool (limit M)
while memory pool is non-empty:
    pick lowest-f expandable node
    if node == goal: return path
    generate next child; if memory > M:
        evict worst leaf and back up f to parent
return failure if all routes exceed bound
```

### Beam search · graph

Maintains at most beam_width k top-scoring candidate paths per layer, pruning lower-ranked branches.

Identifier: `beam_search` · Input mode: `graph` · View: `graph` · Tags: `informed`, `beam`, `pruned`

```text
initialize beam with [start]
while beam is non-empty:
    expand all states in current beam
    if any state == goal: return path
    retain top beam_width candidates by score
return unreachable if beam empties
```

### Iterative deepening A* (IDA*)

Performs depth-first contour searches bounded by f(n) = g(n) + h(n) <= threshold, guaranteeing optimal paths in linear space.

Identifier: `ida_star` · Input mode: `graph` · View: `graph` · Tags: `informed`, `optimal`, `ida-star`

```text
threshold = h(start)
loop depth-first search with f <= threshold:
    if f(node) > threshold: return min exceeding f
    visit node within current f-contour
    if node == goal: return optimal path
    update threshold = next smallest f; stop if inf
```

### Simple hill climbing

Moves strictly uphill on an objective landscape until no neighbor improves the score, illustrating local optimum trapping.

Identifier: `simple_hill_climbing` · Input mode: `params` · View: `structure` · Tags: `local-search`, `hill-climbing`

```text
current = start index
evaluate current landscape height
scan neighbors for strictly higher score
if improving neighbor exists: move there
else stop at local optimum
```

### Stochastic hill climbing

Samples probabilistically among uphill neighbors weighted by fitness improvement using a deterministic seeded PRNG.

Identifier: `stochastic_hill_climbing` · Input mode: `params` · View: `table` · Tags: `local-search`, `stochastic`, `seeded`

```text
current = start index
collect uphill neighbors (val > current)
sample one uphill neighbor proportional to delta
stop when no uphill move remains
```

### Random-restart hill climbing

Executes steepest-ascent hill climbing from multiple seeded random starting positions to escape local peaks.

Identifier: `random_restart_hill_climbing` · Input mode: `params` · View: `table` · Tags: `local-search`, `random-restart`

```text
global_best = -inf
for restart in 1..restarts:
    pick random start; climb until peak
    update global_best if peak improves it
```

### Simulated annealing

Accepts uphill moves always and downhill moves with probability exp(delta / T) while cooling temperature T geometrically.

Identifier: `simulated_annealing` · Input mode: `params` · View: `table` · Tags: `metaheuristic`, `annealing`, `seeded`

```text
initialize current state and temperature T
for iter = 1..max_iters:
    sample random neighbor; compute delta
    accept if delta >= 0 or rand < exp(delta / T)
    cool T = T * cooling; track global best
```

### Genetic algorithm (GA)

Evolves a binary population using tournament selection, single-point crossover, bit-flip mutation, and elitism.

Identifier: `genetic_algorithm` · Input mode: `params` · View: `table` · Tags: `evolutionary`, `genetic`, `seeded`

```text
initialize seeded random population of size P
evaluate fitness against target pattern
record generation best, avg, and elite copy
apply tournament selection, crossover, mutation
```

### Local beam search

Maintains k parallel states on the landscape, pooling all neighbors each step and keeping the top k states.

Identifier: `local_beam_search` · Input mode: `params` · View: `structure` · Tags: `local-search`, `beam`

```text
initialize beam with k starting states
emit current beam and global best
generate all neighbors of beam states
keep top k distinct states until convergence
```

### Tabu search

Uses short-term FIFO tabu memory to forbid revisiting recent states while allowing aspiration overrides for new global bests.

Identifier: `tabu_search` · Input mode: `params` · View: `table` · Tags: `metaheuristic`, `tabu`

```text
initialize current state and empty tabu queue
for iter = 1..max_iters:
    select best neighbor not in tabu (or aspiration)
    push new state into FIFO tabu list and update best
```

### Minimax game search

Computes exact zero-sum adversarial game value by alternating MAX and MIN backups from leaf utilities to the root.

Identifier: `minimax` · Input mode: `params` · View: `graph` · Tags: `adversarial`, `game-tree`, `minimax`

```text
if node is leaf: return utility
evaluate leaf utility directly
for MAX: choose max over children; for MIN: choose min
back up optimal minimax value to parent
```

### Alpha-beta pruning

Maintains [alpha, beta] cutoff bounds to prune subtrees that cannot alter the root minimax outcome.

Identifier: `alpha_beta_pruning` · Input mode: `params` · View: `graph` · Tags: `adversarial`, `pruning`, `alpha-beta`

```text
call alphabeta(root, -inf, +inf)
if node is leaf: return utility
update alpha at MAX or beta at MIN
for each child: recurse and update bounds
if alpha >= beta: prune remaining siblings
back up exact value
```

### Negamax search

Simplifies two-player minimax into a single recurrence val = max(-negamax(child, -color)) using signed player color.

Identifier: `negamax` · Input mode: `params` · View: `graph` · Tags: `adversarial`, `negamax`

```text
call negamax(root, color=+1)
if node is leaf: return color * utility
best = max(-negamax(child, -color))
back up negated optimal score
```

### Monte Carlo tree search (MCTS · UCB1)

Balances UCB1 exploration and exploitation with seeded Monte Carlo rollouts on Tic-Tac-Toe states.

Identifier: `mcts_search` · Input mode: `params` · View: `table` · Tags: `mcts`, `ucb1`, `seeded`

```text
select tree path maximizing UCB1 = Q/N + C*sqrt(ln Np / N)
expand an untried legal move
simulate seeded random playout to terminal state
backpropagate win/draw reward up the tree
return highest-visit root move
```

### Expectiminimax search

Extends minimax with stochastic CHANCE nodes computing probability-weighted expected values over random events.

Identifier: `expectiminimax` · Input mode: `params` · View: `graph` · Tags: `stochastic-game`, `expectiminimax`

```text
if node is leaf: return utility
evaluate leaf node
if CHANCE node: sum p_i * expectiminimax(child_i)
back up weighted expectation
if MAX/MIN node: take max/min over children
```

### CSP backtracking search

Assigns CSP variables sequentially using depth-first backtracking whenever binary constraints are violated.

Identifier: `csp_backtracking` · Input mode: `params` · View: `structure` · Tags: `csp`, `backtracking`

```text
if all variables assigned: return solution
select next unassigned variable
for each value consistent with current assignment:
    assign value and recurse
    on failure: unassign and backtrack
```

### CSP with forward checking

Prunes inconsistent values from unassigned neighbors immediately after each assignment and backtracks early on domain wipeout.

Identifier: `csp_forward_checking` · Input mode: `params` · View: `structure` · Tags: `csp`, `forward-checking`

```text
if all variables assigned: return solution
pick next variable and value
prune violating values from neighbor domains
if no neighbor domain empties: recurse
else restore domains and try next value
```

### AC-3 arc consistency

Enforces arc consistency across directed constraint arcs (Xi, Xj), propagating domain reductions until quiescence or wipeout.

Identifier: `ac3_arc_consistency` · Input mode: `params` · View: `table` · Tags: `csp`, `ac-3`, `arc-consistency`

```text
enqueue all directed constraint arcs (Xi, Xj)
while queue non-empty: pop (Xi, Xj)
remove values in D[Xi] lacking valid support in D[Xj]
if D[Xi] changed: re-enqueue incoming arcs (Xk, Xi)
report consistent domains or wipeout
```

### CSP with MRV, Degree & LCV

Combines Minimum Remaining Values, Degree tie-breaking, Least Constraining Value ordering, and forward checking.

Identifier: `csp_mrv_degree_lcv` · Input mode: `params` · View: `structure` · Tags: `csp`, `mrv`, `lcv`

```text
if all variables assigned: return solution
select variable with smallest domain (MRV), breaking ties by Degree
order candidate values by fewest ruled-out neighbor values (LCV)
assign and forward-check; backtrack on wipeout
```

### Propositional forward chaining

Data-driven Horn-clause inference advancing from initial facts until the query symbol is derived or the agenda empties.

Identifier: `forward_chaining` · Input mode: `params` · View: `table` · Tags: `logic`, `horn-clauses`, `forward-chaining`

```text
initialize agenda with known facts
while agenda non-empty: pop symbol p
mark p inferred; if p == query: return True
decrement premise counters of rules using p
enqueue rule conclusion when all premises satisfied
```

### Propositional backward chaining

Goal-driven Horn-clause inference working backward from query to known facts with active-goal cycle detection.

Identifier: `backward_chaining` · Input mode: `params` · View: `table` · Tags: `logic`, `horn-clauses`, `backward-chaining`

```text
call prove(query)
if goal in facts: return True
if goal in active stack: return False
for each rule concluding goal:
    if all premises prove recursively: return True
return False if all rules fail
```

### Propositional resolution refutation

Negates the query into CNF clauses and resolves complementary literals until empty clause [] proves entailment or saturation.

Identifier: `propositional_resolution` · Input mode: `params` · View: `table` · Tags: `logic`, `cnf`, `resolution`

```text
add negated query to CNF clause set
check immediate empty clause
pair distinct clauses sharing complementary literals
derive non-tautological resolvent clause
if resolvent == []: return entailed=True
return False on saturation
```

### Robinson's FOL unification

Computes the Most General Unifier (MGU) of two first-order terms with occurs-check protection against circular substitutions.

Identifier: `robinson_unification` · Input mode: `params` · View: `table` · Tags: `fol`, `unification`, `mgu`

```text
parse left and right first-order terms
unify(x, y, theta): check equality or variable bindings
apply occurs-check before binding var -> term
recurse on matching functor symbols and arity
```

### Semantic network inheritance

Resolves entity properties over IS-A taxonomies using BFS so specialized subclass overrides supersede general ancestor defaults.

Identifier: `semantic_network_reasoning` · Input mode: `params` · View: `graph` · Tags: `knowledge-rep`, `semantic-network`, `inheritance`

```text
enqueue (entity, [entity]) for IS-A BFS
while queue non-empty: pop node
check node properties; closest match overrides ancestors
enqueue unseen IS-A parents
```

### Rule-based production system

Executes recognize-act production cycles with salience and specificity conflict resolution over working memory.

Identifier: `rule_based_inference` · Input mode: `params` · View: `table` · Tags: `expert-system`, `production-rules`

```text
initialize working memory with facts
match all rules whose premises hold in WM
resolve conflicts by priority and specificity
fire chosen rule and assert conclusion into WM
stop at fixed point when no new rule matches
```

### Wumpus World 4x4 KB agent

Navigates a 4x4 Wumpus World safely via propositional inference from Breeze/Stench/Glitter percepts without entering hazards.

Identifier: `wumpus_world` · Input mode: `params` · View: `structure` · Tags: `ai-lab`, `wumpus`, `knowledge-agent`

```text
start at safe cell (1,1)
observe Breeze, Stench, Glitter percepts
propagate no-pit/no-wumpus and disjunction clauses
navigate only across proven-safe squares
if Glitter: grab gold
return safely along proven-safe path to (1,1)
```

### 8-Puzzle solver · A* Manhattan

Checks inversion parity for solvability and solves the 3x3 sliding 8-puzzle optimally using A* with Manhattan distance.

Identifier: `eight_puzzle_a_star` · Input mode: `params` · View: `structure` · Tags: `ai-lab`, `8-puzzle`, `a-star`

```text
check inversion parity for solvability
if odd parity: report unsolvable
run A* min-heap ordered by g + Manhattan
expand lowest-f board state
generate Up/Down/Left/Right blank slides
emit optimal solution move sequence
```

### Rule-based college chatbot

Tokenizes user questions and scores rule patterns for college admissions, courses, hostel, timings, and placements.

Identifier: `rule_chatbot_trace` · Input mode: `params` · View: `table` · Tags: `ai-lab`, `nlp`, `chatbot`

```text
normalize and tokenize user query
score each rule by keyword overlap
select highest-scoring rule or fallback
emit rule score trace and chatbot reply
```

### Information retrieval · TF-IDF cosine

Computes smoothed TF-IDF weights for documents and query, ranking documents by cosine similarity.

Identifier: `info_retrieval_tfidf` · Input mode: `params` · View: `table` · Tags: `ai-lab`, `ir`, `tfidf`

```text
tokenize documents and query
compute document frequencies and smooth IDF
construct normalized TF-IDF vectors
compute cosine similarity against query vector
rank documents in descending relevance order
```

## Machine Learning · 42

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `find_s` | Find-S concept learning | O(n·d) | O(n·d) | O(n·d) | O(d) | `table` |
| `candidate_elimination` | Candidate-Elimination version space | O(n·d) | O(n·|S|·|G|) | O(n·2^d) | O(|S| + |G|) | `table` |
| `id3_decision_tree` | ID3 decision tree · Entropy/InfoGain | O(n·d) | O(n·d·depth) | O(n·d²) | O(nodes) | `table` |
| `c45_decision_tree` | C4.5 decision tree · Gain Ratio | O(n·d) | O(n·d·depth) | O(n²·d) | O(nodes) | `table` |
| `cart_tree` | CART decision tree · Gini Impurity | O(n·d) | O(n·d·depth) | O(n²·d) | O(nodes) | `table` |
| `perceptron_learning` | Perceptron learning rule | O(n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `ann_backpropagation` | ANN backpropagation · 2-layer MLP | O(e·n·h) | O(e·n·h·d) | O(e·n·h·d) | O(h·d) | `table` |
| `gradient_descent` | Batch gradient descent | O(e·n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `sgd_optimizer` | Stochastic gradient descent (SGD) | O(e·n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `mini_batch_gd` | Mini-batch gradient descent | O(e·n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `mlp_classifier` | MLP classifier · tanh + softmax | O(e·n·h) | O(e·n·h·d) | O(e·n·h·d) | O(h·d) | `table` |
| `naive_bayes` | Naive Bayes · Categorical Laplace | O(n·d) | O(n·d) | O(n·d) | O(|C|·|V|) | `table` |
| `gaussian_naive_bayes` | Gaussian Naive Bayes | O(n·d) | O(n·d) | O(n·d) | O(|C|·d) | `table` |
| `multinomial_naive_bayes` | Multinomial Naive Bayes | O(n·d) | O(n·d) | O(n·d) | O(|C|·d) | `table` |
| `bernoulli_naive_bayes` | Bernoulli Naive Bayes | O(n·d) | O(n·d) | O(n·d) | O(|C|·d) | `table` |
| `bayesian_network_inference` | Bayesian network exact enumeration | O(2^n) | O(2^n) | O(2^n) | O(n) | `graph` |
| `kmeans_clustering` | K-Means clustering | O(i·n·k·d) | O(i·n·k·d) | O(i·n·k·d) | O(n + k·d) | `table` |
| `kmedoids_clustering` | K-Medoids clustering (PAM) | O(k·n²) | O(i·k·n²) | O(i·k·n²) | O(n) | `table` |
| `agglomerative_clustering` | Agglomerative hierarchical clustering | O(n²) | O(n³) | O(n³) | O(n²) | `table` |
| `divisive_clustering` | Divisive hierarchical clustering | O(k·n) | O(k·n·d) | O(k·n²) | O(n) | `table` |
| `em_gmm_clustering` | EM Gaussian Mixture Model (GMM) | O(i·n·k·d) | O(i·n·k·d) | O(i·n·k·d) | O(n·k) | `table` |
| `dbscan_clustering` | DBSCAN density clustering | O(n log n) | O(n²) | O(n²) | O(n) | `table` |
| `mean_shift_clustering` | Mean shift clustering | O(i·n²) | O(i·n²) | O(i·n²) | O(n) | `table` |
| `knn_classifier` | k-Nearest Neighbors (k-NN) | O(n·d) | O(n·d) | O(n·d) | O(n·d) | `table` |
| `weighted_knn` | Distance-weighted k-NN | O(n·d) | O(n·d) | O(n·d) | O(n·d) | `table` |
| `locally_weighted_regression` | Locally weighted regression (LWR / LOESS) | O(n·d²) | O(q·n·d²) | O(q·(n·d² + d³)) | O(d²) | `table` |
| `simple_linear_regression` | Simple linear regression · OLS | O(n) | O(n) | O(n) | O(1) | `table` |
| `multiple_linear_regression` | Multiple linear regression | O(n·d² + d³) | O(n·d² + d³) | O(n·d² + d³) | O(d²) | `table` |
| `polynomial_regression` | Polynomial regression | O(n·p² + p³) | O(n·p² + p³) | O(n·p² + p³) | O(p²) | `table` |
| `ridge_regression` | Ridge regression (L2) | O(n·d² + d³) | O(n·d² + d³) | O(n·d² + d³) | O(d²) | `table` |
| `lasso_regression` | Lasso regression (L1 coordinate descent) | O(i·n·d) | O(i·n·d) | O(i·n·d) | O(d) | `table` |
| `logistic_regression` | Logistic regression · BCE | O(e·n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `linear_svm_hinge` | Linear SVM · Hinge loss | O(e·n·d) | O(e·n·d) | O(e·n·d) | O(d) | `table` |
| `random_forest_bagging` | Random forest · bagging + feature subset | O(T·n·m) | O(T·n·m·log n) | O(T·n²·m) | O(T·nodes) | `table` |
| `adaboost` | AdaBoost · weighted decision stumps | O(T·n·d) | O(T·n²·d) | O(T·n²·d) | O(n + T) | `table` |
| `gradient_boosting_stumps` | Gradient boosting · regression/log-odds stumps | O(T·n·d) | O(T·n²·d) | O(T·n²·d) | O(n + T) | `table` |
| `pca_power_iteration` | PCA · power iteration & deflation | O(k·d²) | O(k·i·d²) | O(k·i·d²) | O(d²) | `table` |
| `lda_fisher` | Fisher's Linear Discriminant Analysis (LDA) | O(n·d² + d³) | O(n·d² + d³) | O(n·d² + d³) | O(d²) | `table` |
| `apriori_association` | Apriori frequent itemset & rule mining | O(n·|L|) | O(2^|I|) | O(2^|I|) | O(|C|) | `table` |
| `fp_growth` | FP-Growth · conditional FP-tree mining | O(n·|I|) | O(n·|I|) | O(2^|I|) | O(tree) | `table` |
| `q_learning` | Q-Learning · off-policy TD control | O(E·T) | O(E·T) | O(E·T) | O(|S|·|A|) | `table` |
| `sarsa_rl` | SARSA · on-policy TD control | O(E·T) | O(E·T) | O(E·T) | O(|S|·|A|) | `table` |

### Find-S concept learning

Finds the maximally specific conjunctive hypothesis consistent with all positive training examples (defaults to Mitchell's EnjoySport).

Identifier: `find_s` · Input mode: `dataset` · View: `table` · Tags: `concept-learning`, `jntua-lab`, `enjoysport`

```text
initialize h = [Ø, ..., Ø]
for each training example (x, label):
    if positive:
        generalize conflicting attributes in h toward x / ?
    else: ignore negative example
```

### Candidate-Elimination version space

Maintains specific boundary S and general boundary G of the version space consistent with positive and negative examples.

Identifier: `candidate_elimination` · Input mode: `dataset` · View: `table` · Tags: `concept-learning`, `version-space`, `enjoysport`

```text
initialize S = {[Ø...Ø]}, G = {[?... ?]}
for each training example (x, label):
    if positive: prune G and minimally generalize S
    else: prune S and minimally specialize G
keep maximally specific S and maximally general G
```

### ID3 decision tree · Entropy/InfoGain

Constructs a decision tree greedily maximizing Shannon information gain (defaults to Quinlan's PlayTennis dataset).

Identifier: `id3_decision_tree` · Input mode: `dataset` · View: `table` · Tags: `decision-tree`, `id3`, `playtennis`

```text
compute class entropy of current subset
if pure or empty attributes: return leaf
score each attribute by Information Gain
split on highest-gain attribute and recurse
```

### C4.5 decision tree · Gain Ratio

Normalizes information gain by SplitInfo (Gain Ratio) to avoid bias toward high-cardinality attributes and handles numeric thresholds.

Identifier: `c45_decision_tree` · Input mode: `dataset` · View: `table` · Tags: `decision-tree`, `c4.5`, `gain-ratio`

```text
compute parent entropy
evaluate Gain(A) and SplitInfo(A) for each attribute
pick attribute maximizing GainRatio = Gain / SplitInfo
recurse on split partitions
```

### CART decision tree · Gini Impurity

Builds binary decision trees minimizing weighted Gini impurity over continuous thresholds and categorical values.

Identifier: `cart_tree` · Input mode: `dataset` · View: `table` · Tags: `decision-tree`, `cart`, `gini`

```text
compute parent Gini impurity 1 - sum(p_c^2)
if stopping criteria met: return majority leaf
scan candidate binary splits maximizing Gini gain
split left/right subsets and recurse
```

### Perceptron learning rule

Updates linear separating weights via Rosenblatt's rule w <- w + lr * (y - y_hat) * x until convergence or epoch limit.

Identifier: `perceptron_learning` · Input mode: `dataset` · View: `table` · Tags: `neural-network`, `perceptron`, `linear`

```text
standardize features and init weights = 0
for epoch = 1..epochs:
    for each (x, y): compute sign(w·x + b)
    if misclassified: update w and b
```

### ANN backpropagation · 2-layer MLP

Trains a 2-layer sigmoid neural network with momentum backpropagation (solves non-linear XOR by default).

Identifier: `ann_backpropagation` · Input mode: `params` · View: `table` · Tags: `neural-network`, `backprop`, `xor`

```text
initialize seeded weights W1, W2
forward pass: hidden = sigmoid(W1·x + b1), out = sigmoid(W2·h + b2)
backward pass: propagate output and hidden error deltas
update weights with momentum and log epoch MSE
```

### Batch gradient descent

Minimizes MSE loss by taking full-dataset gradient steps on standardized features for smooth monotonic convergence.

Identifier: `gradient_descent` · Input mode: `params` · View: `table` · Tags: `optimization`, `gradient-descent`

```text
standardize X and initialize w = 0, b = 0
for epoch = 1..epochs:
    compute full-batch gradient and update w, b
```

### Stochastic gradient descent (SGD)

Updates parameters per shuffled training sample using a seeded PRNG.

Identifier: `sgd_optimizer` · Input mode: `params` · View: `table` · Tags: `optimization`, `sgd`, `seeded`

```text
standardize X and initialize w = 0, b = 0
for epoch = 1..epochs: shuffle sample indices
    update w, b on single-sample gradient
```

### Mini-batch gradient descent

Balances variance and throughput by averaging gradients over seeded shuffled mini-batches.

Identifier: `mini_batch_gd` · Input mode: `params` · View: `table` · Tags: `optimization`, `mini-batch`, `seeded`

```text
standardize X and initialize w = 0, b = 0
for epoch = 1..epochs: shuffle and slice batches
    update w, b from mini-batch gradient
```

### MLP classifier · tanh + softmax

Multi-layer perceptron with tanh hidden activations and softmax cross-entropy loss supporting binary and multi-class datasets.

Identifier: `mlp_classifier` · Input mode: `dataset` · View: `table` · Tags: `neural-network`, `mlp`, `classification`

```text
standardize features and map classes
forward pass: tanh hidden layer -> softmax logits
compute cross-entropy loss and gradients
update weights over epochs
```

### Naive Bayes · Categorical Laplace

Categorical Naive Bayes classifier with Laplace smoothing in log-probability space.

Identifier: `naive_bayes` · Input mode: `dataset` · View: `table` · Tags: `bayesian`, `naive-bayes`, `jntua-lab`

```text
estimate log class priors P(c)
count conditional feature occurrences per class
apply Laplace smoothing (count + alpha) / (N_c + alpha*|V|)
classify via argmax log posterior
```

### Gaussian Naive Bayes

Models continuous feature likelihoods per class as independent Gaussians with variance smoothing against zero-variance collapse.

Identifier: `gaussian_naive_bayes` · Input mode: `dataset` · View: `table` · Tags: `bayesian`, `gaussian-nb`

```text
compute per-class mean and smoothed variance
for each sample and class:
    sum Gaussian log-likelihoods + log prior
predict class with maximum posterior
```

### Multinomial Naive Bayes

Models discrete word/event frequency vectors with Dirichlet-smoothed multinomial log likelihoods.

Identifier: `multinomial_naive_bayes` · Input mode: `dataset` · View: `table` · Tags: `bayesian`, `multinomial-nb`, `text`

```text
clamp counts >= 0 and sum counts per class
compute smoothed log P(feature | class)
score samples via dot(counts, log_probs) + log_prior
predict highest-scoring class
```

### Bernoulli Naive Bayes

Binarizes features around a threshold and explicitly models both feature presence and absence probabilities.

Identifier: `bernoulli_naive_bayes` · Input mode: `dataset` · View: `table` · Tags: `bayesian`, `bernoulli-nb`

```text
binarize features (x > threshold)
estimate smoothed P(x_j = 1 | c)
sum presence and absence log-probabilities
predict class maximizing log posterior
```

### Bayesian network exact enumeration

Computes exact conditional posteriors over ALARM (Burglary-Earthquake-Alarm) or Rain-Sprinkler DAGs using Enumeration-Ask.

Identifier: `bayesian_network_inference` · Input mode: `params` · View: `graph` · Tags: `bayesian-network`, `enumeration`, `alarm`

```text
build causal DAG and conditional probability tables
fix evidence variables in joint assignment
recursively enumerate hidden variables over CPT factors
sum out hidden variables and normalize posterior
report normalized P(query | evidence)
```

### K-Means clustering

Iteratively assigns points to nearest centroids and updates cluster means until SSE inertia stabilizes.

Identifier: `kmeans_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `kmeans`, `em-comparison`

```text
sample k initial centroids deterministically
assign each point to nearest centroid
recompute cluster means (guarding empty clusters)
repeat until assignments converge
```

### K-Medoids clustering (PAM)

Selects actual representative dataset medoids minimizing Manhattan dissimilarity via iterative swap search.

Identifier: `kmedoids_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `kmedoids`, `pam`

```text
choose k initial representative medoids
assign points to nearest medoid
test medoid/non-medoid swaps reducing total cost
converge when no swap improves cost
```

### Agglomerative hierarchical clustering

Bottom-up hierarchical clustering merging the closest cluster pair under single, complete, or average linkage down to k clusters.

Identifier: `agglomerative_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `hierarchical`, `agglomerative`

```text
start with n singleton clusters
compute pairwise linkage distances
merge closest cluster pair
repeat until k clusters remain
```

### Divisive hierarchical clustering

Top-down hierarchical clustering recursively bisecting the highest-SSE cluster until reaching k clusters.

Identifier: `divisive_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `hierarchical`, `divisive`

```text
start with all points in one cluster
select cluster with highest internal SSE
bisect cluster around farthest seed pair
repeat until k clusters formed
```

### EM Gaussian Mixture Model (GMM)

Fits soft probabilistic Gaussian clusters via E-step posterior responsibilities and M-step parameter updates, maximizing log-likelihood.

Identifier: `em_gmm_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `em`, `gmm`, `em-comparison`

```text
initialize k Gaussian means, variances, priors
E-step: compute normalized soft responsibilities
M-step: update weights, means, and regularized variances
evaluate log-likelihood until convergence
```

### DBSCAN density clustering

Discovers arbitrarily shaped dense clusters with eps-neighborhoods and min_samples while flagging outliers as noise (-1).

Identifier: `dbscan_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `density`, `dbscan`

```text
visit unvisited points and inspect eps-neighborhood
if neighbors < min_samples: mark noise
else start new cluster and expand density-reachable points
repeat until all points labeled
```

### Mean shift clustering

Non-parametric mode-seeking algorithm shifting points toward Gaussian kernel density peaks and merging close modes.

Identifier: `mean_shift_clustering` · Input mode: `dataset` · View: `table` · Tags: `clustering`, `kernel`, `mean-shift`

```text
initialize shifted points at dataset positions
compute Gaussian kernel weighted mean shift
iterate shifts until movement < tolerance
merge modes within bandwidth / 2 into clusters
```

### k-Nearest Neighbors (k-NN)

Instance-based classifier predicting majority class among k closest training points by Euclidean distance.

Identifier: `knn_classifier` · Input mode: `dataset` · View: `table` · Tags: `instance-based`, `knn`, `jntua-lab`

```text
store labeled training vectors
compute Euclidean distance from query to training points
select k nearest neighbors
predict majority vote class
```

### Distance-weighted k-NN

Weights each of the k nearest neighbors by inverse distance 1 / (d + eps) so closer neighbors exert stronger influence.

Identifier: `weighted_knn` · Input mode: `dataset` · View: `table` · Tags: `instance-based`, `weighted-knn`

```text
compute distances to training points
pick k closest neighbors
accumulate votes weighted by 1 / (dist + eps)
return highest-weight class
```

### Locally weighted regression (LWR / LOESS)

Fits local weighted normal equations (X^T W X + eps I) theta = X^T W y around each query using Gaussian or tricube kernels.

Identifier: `locally_weighted_regression` · Input mode: `dataset` · View: `table` · Tags: `nonparametric`, `lwr`, `jntua-lab`

```text
compute kernel weights w_i around query point
assemble weighted matrix X^T W X and X^T W y
solve regularized normal equations for local theta
predict local linear estimate theta · q
```

### Simple linear regression · OLS

Computes exact closed-form 1D ordinary least squares slope and intercept with zero-variance protection.

Identifier: `simple_linear_regression` · Input mode: `dataset` · View: `table` · Tags: `regression`, `ols`, `linear`

```text
compute sample means x_bar, y_bar
compute Sxx and Sxy
slope = Sxy / Sxx (or 0 if Sxx == 0)
intercept = y_bar - slope * x_bar
```

### Multiple linear regression

Solves multivariate OLS normal equations via partial-pivoted Gaussian elimination with automatic singularity fallback.

Identifier: `multiple_linear_regression` · Input mode: `dataset` · View: `table` · Tags: `regression`, `ols`, `multivariate`

```text
standardize design matrix and prepend intercept
accumulate normal equations X^T X and X^T y
solve via partial-pivoted elimination
map coefficients back and report MSE & R²
```

### Polynomial regression

Expands 1D feature x into polynomial basis [x, x², ..., x^d] and solves regularized OLS for smooth curve fitting.

Identifier: `polynomial_regression` · Input mode: `dataset` · View: `table` · Tags: `regression`, `polynomial`

```text
construct degree-d polynomial Vandermonde features
standardize polynomial basis columns
solve normal equations for coefficients
evaluate curve predictions, MSE, and R²
```

### Ridge regression (L2)

Adds L2 penalty alpha * ||w||² (excluding intercept) to stabilize regression under multicollinear features.

Identifier: `ridge_regression` · Input mode: `dataset` · View: `table` · Tags: `regression`, `ridge`, `regularization`

```text
standardize features and form X^T X
add alpha to non-intercept diagonal entries
solve stabilized system for weights
report weights, MSE, and R²
```

### Lasso regression (L1 coordinate descent)

Solves L1-regularized linear regression via cyclic coordinate descent and soft-thresholding to induce sparse feature weights.

Identifier: `lasso_regression` · Input mode: `dataset` · View: `table` · Tags: `regression`, `lasso`, `sparse`

```text
standardize X and center y
for each iteration and feature j:
    compute partial residual correlation rho_j
    apply soft-thresholding S(rho_j, alpha)
```

### Logistic regression · BCE

Optimizes binary cross-entropy loss via gradient descent with overflow-clamped sigmoid activations.

Identifier: `logistic_regression` · Input mode: `dataset` · View: `table` · Tags: `classification`, `logistic-regression`

```text
standardize features and init w = 0, b = 0
compute clamped sigmoid probabilities p = σ(w·x + b)
evaluate binary cross-entropy loss
update w, b along negative gradient
```

### Linear SVM · Hinge loss

Optimizes soft-margin SVM objective 0.5*lambda*||w||² + mean(max(0, 1 - y*(w·x + b))) via subgradient descent.

Identifier: `linear_svm_hinge` · Input mode: `dataset` · View: `table` · Tags: `svm`, `hinge-loss`, `classification`

```text
map labels to {-1, +1} and standardize X
compute margin y_i * (w·x_i + b)
accumulate L2 + hinge subgradients
update weights and report margin width 2/||w||
```

### Random forest · bagging + feature subset

Trains an ensemble of Gini CART trees over seeded bootstrap samples and random sqrt(d) feature subsets, predicting by majority vote.

Identifier: `random_forest_bagging` · Input mode: `dataset` · View: `table` · Tags: `ensemble`, `random-forest`, `bagging`

```text
for tree t = 1..n_estimators:
    draw bootstrap sample of size n
    train CART tree sampling mtry features per split
aggregate predictions via majority vote
```

### AdaBoost · weighted decision stumps

Sequentially trains weighted decision stumps emphasizing previously misclassified samples with weight updates exp(-alpha * y * h(x)).

Identifier: `adaboost` · Input mode: `dataset` · View: `table` · Tags: `ensemble`, `boosting`, `adaboost`

```text
initialize uniform sample weights 1/n
find decision stump minimizing weighted error
compute stump weight alpha = 0.5 * ln((1 - err)/err)
reweight samples and combine stump predictions
```

### Gradient boosting · regression/log-odds stumps

Fits sequential depth-1 decision stumps to negative loss gradients (residuals), reducing training loss monotonically.

Identifier: `gradient_boosting_stumps` · Input mode: `dataset` · View: `table` · Tags: `ensemble`, `gradient-boosting`

```text
initialize F_0 to mean (or log-odds)
for round m = 1..n_estimators:
    compute negative gradient pseudo-residuals
    fit stump to residuals and update F += lr * stump
```

### PCA · power iteration & deflation

Extracts top principal components from the sample covariance matrix via power iteration and Hotelling deflation.

Identifier: `pca_power_iteration` · Input mode: `dataset` · View: `table` · Tags: `dimensionality-reduction`, `pca`, `eigen`

```text
center features and compute sample covariance C
for component k = 1..n_components:
    run power iteration v <- C·v / ||C·v||
    record eigenvalue & deflate C <- C - eig * v·v^T
```

### Fisher's Linear Discriminant Analysis (LDA)

Maximizes between-class separation relative to pooled within-class scatter S_W via regularized linear projection.

Identifier: `lda_fisher` · Input mode: `dataset` · View: `table` · Tags: `dimensionality-reduction`, `lda`, `classification`

```text
compute class means and pooled within-class scatter S_W
solve regularized (S_W + eps·I)·w = mu_1 - mu_0
normalize discriminant axis w
classify samples by nearest projected class centroid
```

### Apriori frequent itemset & rule mining

Generates level-wise frequent itemsets L_k using downward-closure pruning and derives support/confidence/lift rules.

Identifier: `apriori_association` · Input mode: `dataset` · View: `table` · Tags: `association-rules`, `apriori`, `market-basket`

```text
scan baskets to build frequent 1-itemsets L1
join L_{k-1} and prune candidates with infrequent subsets
count support in baskets to form L_k
extract rules meeting min_confidence
```

### FP-Growth · conditional FP-tree mining

Compresses baskets into a frequency-ordered FP-tree with header links and mines conditional FP-trees without candidate generation.

Identifier: `fp_growth` · Input mode: `dataset` · View: `table` · Tags: `association-rules`, `fp-growth`, `tree`

```text
count item frequencies and sort transactions descending
insert baskets into compressed FP-tree with node links
extract conditional pattern bases per header item
recursively mine conditional FP-trees
```

### Q-Learning · off-policy TD control

Learns optimal action-value table Q(s, a) off-policy using max_a' Q(s', a') on a 4x4 cliff-walking GridWorld.

Identifier: `q_learning` · Input mode: `params` · View: `table` · Tags: `reinforcement-learning`, `q-learning`, `off-policy`

```text
initialize Q(s, a) = 0
for each episode: start at (3,0)
    pick epsilon-greedy action; observe r, s'
    Q(s,a) += alpha * (r + gamma * max Q(s',a') - Q(s,a))
```

### SARSA · on-policy TD control

Learns action-value table Q(s, a) on-policy using the actual epsilon-greedy next action a', favoring safer cliff-avoidance paths.

Identifier: `sarsa_rl` · Input mode: `params` · View: `table` · Tags: `reinforcement-learning`, `sarsa`, `on-policy`

```text
initialize Q(s, a) = 0
for each episode: pick initial a at s
    step to s', r and choose epsilon-greedy a'
    Q(s,a) += alpha * (r + gamma * Q(s',a') - Q(s,a))
```

## Cryptography & Number Theory · 36

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `xor_with_0` | XOR string with 0 | O(n) | O(n) | O(n) | O(n) | `table` |
| `and_with_127` | AND string with 127 (0x7F) | O(n) | O(n) | O(n) | O(n) | `table` |
| `xor_with_127` | XOR string with 127 (0x7F) | O(n) | O(n) | O(n) | O(n) | `table` |
| `bitwise_shift_mask` | Bitwise shift & mask | O(n) | O(n) | O(n) | O(n) | `table` |
| `caesar_cipher` | Caesar cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `substitution_cipher` | Monoalphabetic substitution cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `hill_cipher` | Hill cipher (2x2 mod 26) | O(n) | O(n) | O(n) | O(n) | `table` |
| `vigenere_cipher` | Vigenere cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `playfair_cipher` | Playfair digraph cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `affine_cipher` | Affine cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `rail_fence_cipher` | Rail fence transposition | O(n) | O(n) | O(n) | O(n) | `table` |
| `columnar_transposition` | Columnar transposition cipher | O(n) | O(n) | O(n) | O(n) | `table` |
| `des_cipher` | DES (64-bit FIPS 46-3) | O(1) | O(1) | O(1) | O(1) | `table` |
| `triple_des` | Triple DES (3DES EDE) | O(1) | O(1) | O(1) | O(1) | `table` |
| `aes_rijndael` | AES-128 (Rijndael FIPS 197) | O(1) | O(1) | O(1) | O(1) | `table` |
| `blowfish_cipher` | Blowfish (64-bit Feistel) | O(1) | O(1) | O(1) | O(1) | `table` |
| `rc4_stream` | RC4 stream cipher (KSA + PRGA) | O(n) | O(n) | O(n) | O(1) | `table` |
| `chacha20_quarter` | ChaCha20 Quarter Round (RFC 8439) | O(1) | O(1) | O(1) | O(1) | `table` |
| `rsa_cipher` | RSA cryptosystem | O(log^3 n) | O(log^3 n) | O(log^3 n) | O(log n) | `table` |
| `diffie_hellman` | Diffie-Hellman key exchange | O(log e) | O(log e) | O(log e) | O(1) | `table` |
| `elgamal_cipher` | ElGamal encryption | O(log p) | O(log p) | O(log p) | O(1) | `table` |
| `dsa_signature` | DSA digital signature | O(log p) | O(log p) | O(log p) | O(1) | `table` |
| `ecdh_toy` | ECDH (toy prime-field curve) | O(log k) | O(log k) | O(log k) | O(1) | `table` |
| `md5_hash` | MD5 hash (RFC 1321) | O(n) | O(n) | O(n) | O(1) | `table` |
| `sha1_hash` | SHA-1 hash (FIPS 180-4) | O(n) | O(n) | O(n) | O(1) | `table` |
| `sha256_hash` | SHA-256 hash (FIPS 180-4) | O(n) | O(n) | O(n) | O(1) | `table` |
| `hmac_sha256` | HMAC-SHA256 (RFC 4231) | O(n) | O(n) | O(n) | O(1) | `table` |
| `pbkdf2_hmac` | PBKDF2-HMAC-SHA256 (RFC 8018) | O(c * n) | O(c * n) | O(c * n) | O(1) | `table` |
| `euclidean_gcd` | Euclidean GCD | O(1) | O(log min(a,b)) | O(log min(a,b)) | O(1) | `table` |
| `extended_euclidean` | Extended Euclidean algorithm | O(1) | O(log min(a,b)) | O(log min(a,b)) | O(1) | `table` |
| `modular_exponentiation` | Modular exponentiation | O(log e) | O(log e) | O(log e) | O(1) | `table` |
| `modular_inverse` | Modular multiplicative inverse | O(log m) | O(log m) | O(log m) | O(1) | `table` |
| `fermat_euler_totient` | Euler's totient & Fermat-Euler theorem | O(sqrt(n)) | O(sqrt(n)) | O(sqrt(n)) | O(1) | `table` |
| `chinese_remainder` | Chinese Remainder Theorem | O(k log M) | O(k log M) | O(k log M) | O(1) | `table` |
| `sieve_eratosthenes` | Sieve of Eratosthenes | O(n log log n) | O(n log log n) | O(n log log n) | O(n) | `table` |
| `sieve_atkin` | Sieve of Atkin | O(n) | O(n) | O(n) | O(n) | `table` |

### XOR string with 0

CNS Lab 1a: XOR each ASCII/UTF-8 byte with 0 (identity under XOR).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `xor_with_0` · Input mode: `text_pair` · View: `table` · Tags: `cns-lab`, `bitwise`, `xor`

```text
for each byte b in text:
    emit b ^ 0x00 (unchanged)
```

### AND string with 127 (0x7F)

CNS Lab 1b: Bitwise AND with 127 clears the high bit to mask 7-bit ASCII.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `and_with_127` · Input mode: `text_pair` · View: `table` · Tags: `cns-lab`, `bitwise`, `and`

```text
for each byte b in text:
    emit b & 0x7F (7-bit ASCII mask)
```

### XOR string with 127 (0x7F)

CNS Lab 1b: Bitwise XOR with 127 inverts the lower 7 bits (self-inverse involution).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `xor_with_127` · Input mode: `text_pair` · View: `table` · Tags: `cns-lab`, `bitwise`, `xor`

```text
for each byte b in text:
    emit b ^ 0x7F
```

### Bitwise shift & mask

Demonstrates byte-level left/right shifts, circular rotations, and bit masking.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `bitwise_shift_mask` · Input mode: `text_pair` · View: `table` · Tags: `cns-lab`, `bitwise`, `shift`

```text
parse shift mode, amount, and 8-bit mask
for each byte b in text:
    apply shift/rotate and mask & 0xFF
```

### Caesar cipher

Monoalphabetic shift cipher shifting A-Z by key k modulo 26.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `caesar_cipher` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `substitution`

```text
parse shift k mod 26
shift each letter by +k mod 26
decrypt by -k mod 26 to verify
```

### Monoalphabetic substitution cipher

Maps A-Z onto a keyed 26-letter permutation alphabet.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `substitution_cipher` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `substitution`

```text
construct 26-letter keyed permutation
map each letter through substitution table
invert table to verify decryption
```

### Hill cipher (2x2 mod 26)

Polygraphic linear algebra cipher multiplying 2-letter vectors by an invertible 2x2 matrix mod 26.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `hill_cipher` · Input mode: `text_pair` · View: `table` · Prerequisites: Invertible 2x2 key matrix mod 26 · Tags: `classical`, `linear-algebra`

```text
validate gcd(det(K), 26) == 1 and compute K^-1 mod 26
pad digraphs with X if odd length
multiply K * v mod 26 per digraph
```

### Vigenere cipher

Polyalphabetic substitution cycling key letters across plaintext letters.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `vigenere_cipher` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `polyalphabetic`

```text
repeat alphabetic key over plaintext
shift each letter by key_char - 'A' mod 26
reverse shift to verify roundtrip
```

### Playfair digraph cipher

5x5 I/J-merged key square encrypting letter pairs by row, column, or rectangle rules.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `playfair_cipher` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `digraph`

```text
build 5x5 I/J-merged key square
split digraphs inserting X on repeats
apply row/column/rectangle shifts
```

### Affine cipher

Linear cipher E(x) = (a*x + b) mod 26 with gcd(a, 26) == 1.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `affine_cipher` · Input mode: `text_pair` · View: `table` · Prerequisites: gcd(a, 26) == 1 · Tags: `classical`, `modular-arithmetic`

```text
verify gcd(a, 26) == 1 and compute a^-1 mod 26
encrypt E(x) = (a*x + b) mod 26
decrypt D(y) = a^-1*(y - b) mod 26
```

### Rail fence transposition

Zig-zag transposition across k rails read off row by row.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `rail_fence_cipher` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `transposition`

```text
parse number of rails k
write characters in zig-zag across rails
read rails top-to-bottom for ciphertext
```

### Columnar transposition cipher

Writes plaintext row-wise into keyword columns and reads columns in sorted key order.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `columnar_transposition` · Input mode: `text_pair` · View: `table` · Tags: `classical`, `transposition`

```text
rank keyword columns alphabetically
fill grid row-by-row
read columns in key rank order
```

### DES (64-bit FIPS 46-3)

Canonical 16-round Feistel cipher with IP, 48-bit round subkeys, 8 S-boxes, P-box, and FP.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `des_cipher` · Input mode: `params` · View: `table` · Tags: `feistel`, `fips-46-3`, `block-cipher`

```text
derive 16 48-bit subkeys via PC-1 and PC-2
apply Initial Permutation IP -> L0, R0
run 16 Feistel rounds with E, S-boxes, P
swap L16/R16 and apply Inverse IP
```

### Triple DES (3DES EDE)

Applies DES Encrypt(K1) -> Decrypt(K2) -> Encrypt(K3) and verifies D(K1,E(K2,D(K3,C))).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `triple_des` · Input mode: `params` · View: `table` · Tags: `feistel`, `ede`, `block-cipher`

```text
split 192-bit key into K1, K2, K3
compute E(K3, D(K2, E(K1, P)))
verify roundtrip D(K1, E(K2, D(K3, C)))
```

### AES-128 (Rijndael FIPS 197)

Full FIPS 197 AES-128: KeyExpansion, SubBytes, ShiftRows, MixColumns, AddRoundKey, and InvCipher.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `aes_rijndael` · Input mode: `params` · View: `table` · Tags: `aes`, `fips-197`, `spn`

```text
expand 16-byte key to 11 round keys
initial AddRoundKey (round 0)
for rounds 1..9: SubBytes, ShiftRows, MixColumns, AddRoundKey
round 10: SubBytes, ShiftRows, AddRoundKey
```

### Blowfish (64-bit Feistel)

16-round Feistel cipher initializing P-array and S-boxes from fractional bits of pi.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `blowfish_cipher` · Input mode: `params` · View: `table` · Tags: `feistel`, `blowfish`

```text
initialize P[0..17] and S[0..3][0..255] from pi-3
XOR key cyclically and self-encrypt zero block 521 times
run 16 Feistel rounds with F(XL)
```

### RC4 stream cipher (KSA + PRGA)

Key-Scheduling Algorithm (KSA) + Pseudo-Random Generation Algorithm (PRGA) XOR stream.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `rc4_stream` · Input mode: `text_pair` · View: `table` · Tags: `stream-cipher`, `rc4`

```text
init S = [0..255]
KSA: permute S using key bytes
for each plaintext byte:
    PRGA: advance i, j, swap S[i], S[j], XOR byte
```

### ChaCha20 Quarter Round (RFC 8439)

ARX (Add-Rotate-XOR) quarter-round transformation on four 32-bit state words.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `chacha20_quarter` · Input mode: `params` · View: `table` · Tags: `arx`, `rfc-8439`, `chacha20`

```text
load 4 32-bit words (a, b, c, d)
a += b; d ^= a; d <<<= 16
c += d; b ^= c; b <<<= 12
a += b; d ^= a; d <<<= 8
c += d; b ^= c; b <<<= 7
```

### RSA cryptosystem

Textbook RSA key generation, modular exponentiation encryption, and private-key decryption.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `rsa_cipher` · Input mode: `params` · View: `table` · Tags: `public-key`, `rsa`

```text
compute n = p*q and phi = (p-1)*(q-1)
choose e coprime to phi
compute d = e^-1 mod phi
encrypt c = m^e mod n
decrypt m' = c^d mod n
```

### Diffie-Hellman key exchange

Two parties exchange public residues g^a mod p and g^b mod p to derive identical shared secret g^(ab) mod p.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `diffie_hellman` · Input mode: `params` · View: `table` · Tags: `key-exchange`, `discrete-log`

```text
Alice sends A = g^a mod p
Bob sends B = g^b mod p
Alice computes B^a mod p
Bob computes A^b mod p
```

### ElGamal encryption

Probabilistic public-key encryption over cyclic group Z_p*.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `elgamal_cipher` · Input mode: `params` · View: `table` · Tags: `public-key`, `elgamal`

```text
public key y = g^x mod p
c1 = g^k mod p
s = y^k mod p
c2 = m * s mod p
decrypt m' = c2 * (c1^x)^-1 mod p
```

### DSA digital signature

Digital Signature Algorithm signing SHA-256 digest and verifying (r, s) modulo subgroup prime q.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `dsa_signature` · Input mode: `params` · View: `table` · Tags: `signature`, `dsa`

```text
compute H(m) mod q and y = g^x mod p
r = (g^k mod p) mod q
s = k^-1 (H(m) + x*r) mod q
w = s^-1 mod q
u1 = H(m)*w, u2 = r*w mod q
accept iff ((g^u1 * y^u2) mod p) mod q == r
```

### ECDH (toy prime-field curve)

Elliptic-curve Diffie-Hellman using double-and-add point arithmetic over y^2 = x^3 + ax + b (mod p).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `ecdh_toy` · Input mode: `params` · View: `table` · Tags: `ecc`, `ecdh`, `key-exchange`

```text
verify G lies on y^2 = x^3 + ax + b (mod p)
Alice computes Q_A = d_A * G
Bob computes Q_B = d_B * G
Alice computes S_A = d_A * Q_B
Bob computes S_B = d_B * Q_A
```

### MD5 hash (RFC 1321)

Pure Python RFC 1321 128-bit Merkle-Damgard digest tracing 64 F/G/H/I compression steps.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `md5_hash` · Input mode: `text_pair` · View: `table` · Tags: `hash`, `rfc-1321`, `md5`

```text
pad message with 0x80 and 64-bit little-endian length
for each 512-bit block:
    run 64 bitwise rounds (F, G, H, I)
output little-endian (A, B, C, D)
```

### SHA-1 hash (FIPS 180-4)

Pure Python FIPS 180-4 160-bit hash with 80-word message schedule and compression rounds.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `sha1_hash` · Input mode: `text_pair` · View: `table` · Tags: `hash`, `fips-180-4`, `sha1`

```text
pad message with 0x80 and 64-bit big-endian length
expand 16 words to W[0..79]
run 80 compression rounds updating (a..e)
output 160-bit digest
```

### SHA-256 hash (FIPS 180-4)

Pure Python FIPS 180-4 256-bit digest tracing sigma/Sigma/Ch/Maj bitwise compression.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `sha256_hash` · Input mode: `text_pair` · View: `table` · Tags: `hash`, `fips-180-4`, `sha256`

```text
pad message with 0x80 and 64-bit big-endian length
expand W[0..63] via sigma0, sigma1
run 64 compression rounds over (a..h)
output 256-bit digest
```

### HMAC-SHA256 (RFC 4231)

Keyed-hash MAC computing SHA256((K' ^ opad) || SHA256((K' ^ ipad) || msg)).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `hmac_sha256` · Input mode: `text_pair` · View: `table` · Tags: `mac`, `hmac`, `rfc-4231`

```text
normalize key K' to 64 bytes
inner = SHA256((K' ^ 0x36) || msg)
outer = SHA256((K' ^ 0x5c) || inner)
```

### PBKDF2-HMAC-SHA256 (RFC 8018)

Password-based key derivation chaining bounded HMAC-SHA256 iterations with XOR accumulation.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `pbkdf2_hmac` · Input mode: `text_pair` · View: `table` · Tags: `kdf`, `pbkdf2`, `rfc-8018`

```text
U_1 = HMAC(P, S || INT(i))
for j = 2..c: U_j = HMAC(P, U_{j-1})
T_i = U_1 ^ U_2 ^ ... ^ U_c
```

### Euclidean GCD

Repeatedly replaces (a, b) with (b, a mod b) until remainder is zero.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `euclidean_gcd` · Input mode: `params` · View: `table` · Tags: `number-theory`, `gcd`

```text
while b != 0:
    q, r = divmod(a, b); a, b = b, r
return a
```

### Extended Euclidean algorithm

Computes gcd(a, b) and Bezout coefficients (x, y) satisfying a*x + b*y = gcd(a, b).

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `extended_euclidean` · Input mode: `params` · View: `table` · Tags: `number-theory`, `bezout`, `gcd`

```text
init r=(a,b), s=(1,0), t=(0,1)
while r != 0:
    q = old_r // r; update (r, s, t)
return gcd, x, y
```

### Modular exponentiation

Binary square-and-multiply computing (base^exp) mod m in O(log exp) multiplications.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `modular_exponentiation` · Input mode: `params` · View: `table` · Tags: `number-theory`, `modular-arithmetic`

```text
result = 1; base %= mod
while exp > 0:
    if exp & 1: result = (result * base) % mod
    base = (base * base) % mod; exp >>= 1
```

### Modular multiplicative inverse

Finds x in [0, m-1] such that (a * x) mod m == 1 via Extended GCD, or null if gcd(a, m) != 1.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `modular_inverse` · Input mode: `params` · View: `table` · Tags: `number-theory`, `inverse`

```text
run Extended GCD on (a mod m, m)
if gcd == 1: return s mod m
else: return null (non-invertible)
```

### Euler's totient & Fermat-Euler theorem

Computes phi(n) via prime factorization and checks a^phi(n) ≡ 1 (mod n) for coprime a.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `fermat_euler_totient` · Input mode: `params` · View: `table` · Tags: `number-theory`, `totient`, `euler`

```text
factorize n to find distinct primes p
multiply phi by (1 - 1/p)
verify a^phi(n) mod n == 1 when gcd(a,n) == 1
```

### Chinese Remainder Theorem

Solves simultaneous congruences x ≡ a_i (mod m_i) for pairwise coprime moduli.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `chinese_remainder` · Input mode: `params` · View: `table` · Prerequisites: Pairwise coprime positive moduli · Tags: `number-theory`, `crt`

```text
verify moduli m_i are pairwise coprime; M = prod(m_i)
for each (a_i, m_i):
    M_i = M / m_i; y_i = M_i^-1 mod m_i
sum a_i * M_i * y_i mod M
```

### Sieve of Eratosthenes

Iteratively marks multiples of each discovered prime p starting from p^2.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `sieve_eratosthenes` · Input mode: `params` · View: `table` · Tags: `primes`, `sieve`

```text
mark 2..n initially prime
for p = 2..isqrt(n):
    if prime[p]: cross out multiples p^2, p^2+p, ...
collect remaining primes
```

### Sieve of Atkin

Modern prime sieve toggling mod-12 quadratic forms and eliminating prime squares.

> **Educational Demonstration Only — Not Production-Secure. Verifies textbook/specification steps only; do not use custom educational implementations for real security.**

Identifier: `sieve_atkin` · Input mode: `params` · View: `table` · Tags: `primes`, `sieve`

```text
init sieve[0..limit] = false
flip candidates via 4x^2+y^2, 3x^2+y^2, 3x^2-y^2 mod 12
include 2, 3 and clear multiples of r^2
collect primes
```

## Computer Networks · 14

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `distance_vector_routing` | Distance Vector routing (RIP / Bellman-Ford) | O(VE) | O(VE) | O(VE) | O(V^2) | `graph` |
| `link_state_routing` | Link-State routing (OSPF Dijkstra SPF) | O((V+E) log V) | O((V+E) log V) | O((V+E) log V) | O(V) | `graph` |
| `path_vector_routing` | Path Vector routing (BGP AS-path) | O(VE) | O(VE) | O(VE) | O(V^2) | `graph` |
| `flooding_routing` | Hop-limited flooding routing | O(V+E) | O(V+E) | O(V+E) | O(V) | `graph` |
| `leaky_bucket` | Leaky Bucket traffic shaping | O(n) | O(n) | O(n) | O(1) | `table` |
| `token_bucket` | Token Bucket traffic policing | O(n) | O(n) | O(n) | O(1) | `table` |
| `stop_and_wait_arq` | Stop-and-Wait ARQ | O(n) | O(n) | O(n) | O(1) | `table` |
| `go_back_n_arq` | Go-Back-N sliding window ARQ | O(n) | O(n) | O(n*W) | O(1) | `table` |
| `selective_repeat_arq` | Selective Repeat ARQ | O(n) | O(n) | O(n) | O(W) | `table` |
| `tcp_congestion_control` | TCP congestion control (Slow Start & AIMD) | O(n) | O(n) | O(n) | O(n) | `table` |
| `parity_check` | Single-bit parity check | O(n) | O(n) | O(n) | O(n) | `table` |
| `checksum_16bit` | 16-bit Internet checksum | O(n) | O(n) | O(n) | O(1) | `table` |
| `crc_remainder` | CRC polynomial division (GF(2)) | O(n*k) | O(n*k) | O(n*k) | O(n) | `table` |
| `hamming_code_7_4` | Hamming(7,4) SEC error correction | O(1) | O(1) | O(1) | O(1) | `table` |

### Distance Vector routing (RIP / Bellman-Ford)

Distributed Bellman-Ford distance vector exchange converging on shortest hop/cost tables.

Identifier: `distance_vector_routing` · Input mode: `graph` · View: `graph` · Tags: `routing`, `bellman-ford`, `rip`

```text
init DV[u][v] from direct neighbor link costs
for each round up to |V|:
    relax DV[u][d] via neighbor DV[nbr][d]
```

### Link-State routing (OSPF Dijkstra SPF)

Builds shortest-path tree from source router via Dijkstra SPF over flooded LSAs.

Identifier: `link_state_routing` · Input mode: `graph` · View: `graph` · Prerequisites: Non-negative link weights · Tags: `routing`, `ospf`, `dijkstra`

```text
init dist[source]=0, others=inf
pop minimum-cost router from priority queue
relax neighbor costs and record next-hop
```

### Path Vector routing (BGP AS-path)

Advertises full AS-path lists and rejects routes containing the local AS to prevent loops.

Identifier: `path_vector_routing` · Input mode: `graph` · View: `graph` · Tags: `routing`, `bgp`, `loop-prevention`

```text
originate [dest] from goal AS
propagate path advertisements to peers
drop advertisement if peer already in AS-path
```

### Hop-limited flooding routing

Forwards packets across non-incoming links while TTL > 0 and suppresses duplicates.

Identifier: `flooding_routing` · Input mode: `graph` · View: `graph` · Tags: `routing`, `flooding`

```text
enqueue (source, ttl)
pop node; if ttl > 0 forward to unseen neighbors
suppress duplicate deliveries
```

### Leaky Bucket traffic shaping

Smooths bursty arrivals by capping bucket queue and draining at a constant leak rate.

Identifier: `leaky_bucket` · Input mode: `params` · View: `table` · Tags: `qos`, `traffic-shaping`

```text
accept arrivals up to bucket capacity; drop overflow
leak min(level, leak_rate) per tick
update bucket level
```

### Token Bucket traffic policing

Allows bursts up to token capacity while replenishing tokens at refill_rate per tick.

Identifier: `token_bucket` · Input mode: `params` · View: `table` · Tags: `qos`, `traffic-policing`

```text
refill tokens = min(capacity, tokens + refill_rate)
if tokens >= packet: transmit and deduct tokens
else: drop non-conformant packet
```

### Stop-and-Wait ARQ

Sends one frame with 1-bit alternating sequence number and waits for ACK before advancing.

Identifier: `stop_and_wait_arq` · Input mode: `params` · View: `table` · Tags: `arq`, `data-link`

```text
for each frame with seq = id % 2:
    retransmit on lost frame until received
    retransmit on lost ACK (receiver deduplicates)
    advance on valid ACK
```

### Go-Back-N sliding window ARQ

Pipelined ARQ discarding out-of-order frames and rewinding sender window on loss.

Identifier: `go_back_n_arq` · Input mode: `params` · View: `table` · Tags: `arq`, `sliding-window`

```text
while base < total_frames:
    send frames in [base, base+W)
    deliver in-order prefix; go back to first lost frame
```

### Selective Repeat ARQ

Buffers out-of-order frames inside receiver window and retransmits only lost frames.

Identifier: `selective_repeat_arq` · Input mode: `params` · View: `table` · Tags: `arq`, `sliding-window`

```text
while base < total_frames:
    send unacknowledged frames in window
    buffer valid frames; advance base over contiguous ACKs
```

### TCP congestion control (Slow Start & AIMD)

Simulates Slow Start exponential growth, Congestion Avoidance AIMD, Fast Recovery, and Timeout.

Identifier: `tcp_congestion_control` · Input mode: `params` · View: `table` · Tags: `tcp`, `aimd`, `congestion`

```text
init cwnd=1, ssthresh=8
for each RTT event:
    ACK -> double cwnd if < ssthresh else cwnd += 1
    triple_dup_ack -> halve ssthresh, cwnd=ssthresh; timeout -> cwnd=1
```

### Single-bit parity check

Appends even or odd parity bit and verifies single-bit error detection.

Identifier: `parity_check` · Input mode: `params` · View: `table` · Tags: `error-detection`, `parity`

```text
count 1-bits to append even/odd parity bit
simulate optional bit flip
recount 1-bits to detect parity mismatch
```

### 16-bit Internet checksum

One's complement sum over 16-bit big-endian words with end-around carry and verification.

Identifier: `checksum_16bit` · Input mode: `text_pair` · View: `table` · Tags: `error-detection`, `checksum`, `ip-tcp`

```text
pad input to even byte count and split 16-bit words
sum words with end-around carry
invert bits for checksum
verify ~(sum + checksum) == 0
```

### CRC polynomial division (GF(2))

Computes modulo-2 polynomial remainder over GF(2) and verifies zero remainder on codeword.

Identifier: `crc_remainder` · Input mode: `text_pair` · View: `table` · Tags: `error-detection`, `crc`

```text
append deg(G) zeros to data bits
XOR generator polynomial at each 1-bit
append remainder; verify receiver division gives all zeros
```

### Hamming(7,4) SEC error correction

Places 3 even parity bits at powers of 2 to detect and correct any single-bit error.

Identifier: `hamming_code_7_4` · Input mode: `params` · View: `table` · Tags: `error-correction`, `hamming`

```text
compute p1, p2, p4 at positions 1, 2, 4
inject optional single-bit flip at error_pos
compute syndrome s4s2s1 and flip bit if non-zero
```

## String Matching · 9

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `naive_string_match` | Naive string matching | O(n) | O(n*m) | O(n*m) | O(1) | `table` |
| `kmp_matcher` | Knuth-Morris-Pratt (KMP) matcher | O(n+m) | O(n+m) | O(n+m) | O(m) | `table` |
| `rabin_karp` | Rabin-Karp rolling hash matcher | O(n+m) | O(n+m) | O(n*m) | O(1) | `table` |
| `boyer_moore_bad_char` | Boyer-Moore (bad character rule) | O(n/m) | O(n) | O(n*m) | O(Sigma) | `table` |
| `z_algorithm` | Z-algorithm pattern matcher | O(n+m) | O(n+m) | O(n+m) | O(n+m) | `table` |
| `aho_corasick` | Aho-Corasick multi-pattern automaton | O(n + sum|P| + z) | O(n + sum|P| + z) | O(n + sum|P| + z) | O(sum|P|) | `structure` |
| `manacher_palindrome` | Manacher's longest palindrome | O(n) | O(n) | O(n) | O(n) | `table` |
| `longest_common_prefix` | Longest Common Prefix (LCP) | O(S) | O(S) | O(S) | O(1) | `structure` |
| `suffix_array_build` | Suffix array + Kasai LCP | O(n log n) | O(n log n) | O(n log^2 n) | O(n) | `table` |

### Naive string matching

Checks every alignment i in [0, n-m] character by character.

Identifier: `naive_string_match` · Input mode: `text_pair` · View: `table` · Tags: `string-matching`, `brute-force`

```text
if pattern empty or longer than text: return []
for each shift i from 0 to n - m:
    compare window text[i..i+m-1] with pattern
    if all characters match: record index i
```

### Knuth-Morris-Pratt (KMP) matcher

Precomputes Longest Proper Prefix-Suffix (LPS) table for zero-backtrack linear scanning.

Identifier: `kmp_matcher` · Input mode: `text_pair` · View: `table` · Tags: `string-matching`, `kmp`, `linear-time`

```text
if pattern empty: return []
build LPS prefix-function array of length m
scan text with index i and pattern index q:
    on match advance both; if q == m record match
    on mismatch fall back to LPS[q - 1]
```

### Rabin-Karp rolling hash matcher

Uses base-256 mod-101 rolling hashes and verifies exact substring on hash hits.

Identifier: `rabin_karp` · Input mode: `text_pair` · View: `table` · Tags: `string-matching`, `rolling-hash`

```text
if pattern empty or longer than text: return []
compute initial pattern and window hashes mod 101
for each alignment:
    if hash matches: verify exact characters; roll hash
```

### Boyer-Moore (bad character rule)

Compares pattern right-to-left and jumps past mismatched characters using last-occurrence table.

Identifier: `boyer_moore_bad_char` · Input mode: `text_pair` · View: `table` · Tags: `string-matching`, `boyer-moore`

```text
if pattern empty or longer than text: return []
build last-occurrence table for pattern
scan pattern right-to-left at shift s
if full match: record s and advance
else shift by max(1, j - last_occ[bad_char])
```

### Z-algorithm pattern matcher

Maintains rightmost Z-box [L, R] over pattern + <SEP> + text to detect all exact matches.

Identifier: `z_algorithm` · Input mode: `text_pair` · View: `table` · Tags: `string-matching`, `z-array`, `linear-time`

```text
if pattern empty or longer than text: return []
concatenate pattern + unique sentinel + text
compute Z[k] reusing Z-box [L, R] bounds
any k > m with Z[k] == m yields match at k - m - 1
```

### Aho-Corasick multi-pattern automaton

Constructs trie with BFS failure links and dictionary outputs for simultaneous multi-pattern matching.

Identifier: `aho_corasick` · Input mode: `text_pair` · View: `structure` · Tags: `multi-pattern`, `automaton`, `trie`

```text
insert comma-separated patterns into goto trie
BFS to build failure links and merge outputs
scan text following goto/fail transitions
emit matched patterns at each state
```

### Manacher's longest palindrome

Finds the longest palindromic substring in O(n) by mirroring palindrome radii around center C.

Identifier: `manacher_palindrome` · Input mode: `text_pair` · View: `table` · Tags: `palindrome`, `linear-time`

```text
insert # separators around characters
mirror radius P[i] across center C while i < R
expand around i using character comparisons
update C, R and track longest palindrome
```

### Longest Common Prefix (LCP)

Horizontal prefix-shrinking scan finding the longest common prefix across comma/space-separated words.

Identifier: `longest_common_prefix` · Input mode: `text_pair` · View: `structure` · Tags: `string`, `prefix`

```text
initialize prefix = first word
for each subsequent word:
    shrink prefix until word starts with prefix
```

### Suffix array + Kasai LCP

Builds lexicographically sorted suffix indices by prefix doubling and computes Kasai LCP array.

Identifier: `suffix_array_build` · Input mode: `text_pair` · View: `table` · Tags: `suffix-array`, `lcp`, `indexing`

```text
rank suffixes by length 1, 2, 4, ... prefixes
compute Kasai LCP array in O(n)
record sorted suffix positions
```

## OS, Geometry & Systems · 25

| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |
| --- | --- | --- | --- | --- | --- | --- |
| `gaussian_elimination` | Gaussian elimination | O(n^3) | O(n^3) | O(n^3) | O(n^2) | `table` |
| `gauss_jordan` | Gauss-Jordan elimination (RREF) | O(n^3) | O(n^3) | O(n^3) | O(n^2) | `table` |
| `graham_scan` | Graham scan convex hull | O(n log n) | O(n log n) | O(n log n) | O(n) | `structure` |
| `jarvis_march` | Jarvis march (gift wrapping) | O(nh) | O(nh) | O(n^2) | O(h) | `structure` |
| `line_segment_intersection` | 2D line segment intersection | O(1) | O(1) | O(1) | O(1) | `structure` |
| `run_length_encoding` | Run-Length Encoding (RLE) | O(n) | O(n) | O(n) | O(n) | `table` |
| `lzw_compression` | LZW dictionary compression | O(n) | O(n) | O(n) | O(n) | `table` |
| `conv_2d_filter` | 2D convolution / spatial filter | O(HW*kh*kw) | O(HW*kh*kw) | O(HW*kh*kw) | O(HW) | `table` |
| `newton_raphson` | Newton-Raphson root finder | O(k) | O(k) | O(k) | O(1) | `table` |
| `cpu_fcfs` | CPU Scheduling · FCFS | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `cpu_sjf` | CPU Scheduling · SJF / SRTF | O(n^2) | O(n^2) | O(n^2) | O(n) | `table` |
| `cpu_round_robin` | CPU Scheduling · Round Robin | O(n) | O(n*B/q) | O(n*B/q) | O(n) | `table` |
| `cpu_priority_sched` | CPU Scheduling · Priority | O(n^2) | O(n^2) | O(n^2) | O(n) | `table` |
| `bankers_algorithm` | Banker's deadlock avoidance algorithm | O(n^2 * m) | O(n^2 * m) | O(n^2 * m) | O(n * m) | `table` |
| `page_fifo` | Page Replacement · FIFO | O(n) | O(n*f) | O(n*f) | O(f) | `table` |
| `page_lru` | Page Replacement · LRU | O(n) | O(n*f) | O(n*f) | O(f) | `table` |
| `page_optimal` | Page Replacement · Optimal (Belady) | O(n^2) | O(n^2) | O(n^2) | O(f) | `table` |
| `disk_fcfs` | Disk Scheduling · FCFS | O(n) | O(n) | O(n) | O(n) | `table` |
| `disk_sstf` | Disk Scheduling · SSTF | O(n^2) | O(n^2) | O(n^2) | O(n) | `table` |
| `disk_scan` | Disk Scheduling · SCAN (Elevator) | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `disk_cscan` | Disk Scheduling · C-SCAN | O(n log n) | O(n log n) | O(n log n) | O(n) | `table` |
| `regex_thompson_nfa` | Thompson's Regex-to-NFA construction | O(|R|) | O(|R|) | O(|R|) | O(|R|) | `graph` |
| `nfa_to_dfa_subset` | NFA-to-DFA Subset Construction | O(|R|*2^|R|) | O(states) | O(2^|Q|) | O(2^|Q|) | `graph` |
| `first_follow_sets` | Compiler · FIRST & FOLLOW sets | O(|G|^2) | O(|G|^2) | O(|G|^2) | O(|G|) | `table` |
| `ll1_parse_table` | Compiler · LL(1) parse table & trace | O(|G|+|w|) | O(|G|+|w|) | O(|G|+|w|) | O(|N|*|T|) | `table` |

### Gaussian elimination

Solves Ax = b via partial-pivoting forward elimination and back substitution.

Identifier: `gaussian_elimination` · Input mode: `params` · View: `table` · Tags: `linear-algebra`, `matrix`

```text
augment [A | b]
for each pivot column: swap max row and eliminate below
back-substitute from bottom row up
```

### Gauss-Jordan elimination (RREF)

Reduces augmented matrix [A | b] to Reduced Row Echelon Form [I | x].

Identifier: `gauss_jordan` · Input mode: `params` · View: `table` · Tags: `linear-algebra`, `rref`

```text
augment [A | b]
scale each pivot row to 1
eliminate both above and below pivot
```

### Graham scan convex hull

Sorts points by polar angle around lowest (y, x) anchor and pops non-left turns.

Identifier: `graham_scan` · Input mode: `params` · View: `structure` · Tags: `geometry`, `convex-hull`

```text
pick lowest-y leftmost anchor
sort remaining points by polar angle
pop while orientation <= 0 (non-CCW); push point
```

### Jarvis march (gift wrapping)

Wraps convex hull starting from lowest (y, x) point by picking most clockwise/outermost next vertex.

Identifier: `jarvis_march` · Input mode: `params` · View: `structure` · Tags: `geometry`, `convex-hull`

```text
start at lowest-y leftmost point
select candidate making most CCW boundary turn
repeat until returning to start
```

### 2D line segment intersection

Tests segment intersection via triplet orientations, collinear bounding-box checks, and intersection point.

Identifier: `line_segment_intersection` · Input mode: `params` · View: `structure` · Tags: `geometry`, `orientation`

```text
compute 4 triplet orientations (o1..o4)
if general straddle (o1!=o2 and o3!=o4): intersect
check collinear on-segment boundary cases
```

### Run-Length Encoding (RLE)

Compresses consecutive identical character runs and verifies exact lossless decoding.

Identifier: `run_length_encoding` · Input mode: `text_pair` · View: `table` · Tags: `compression`, `lossless`

```text
scan input counting consecutive equal chars
emit (char, count) token
```

### LZW dictionary compression

Builds dynamic phrase dictionary over 0..255 byte alphabet and verifies lossless LZW decompression.

Identifier: `lzw_compression` · Input mode: `text_pair` · View: `table` · Tags: `compression`, `lzw`, `dictionary`

```text
init dictionary with 0..255 single-byte entries
extend w while w+k in dictionary
emit code(w), add w+k to dictionary, reset w=k
decode stream to verify lossless roundtrip
```

### 2D convolution / spatial filter

Slides 2D kernel over input matrix (valid or zero-padded same mode) computing dot products.

Identifier: `conv_2d_filter` · Input mode: `params` · View: `table` · Tags: `image-processing`, `convolution`

```text
apply optional zero padding
for each output coordinate (r, c):
    accumulate element-wise kernel product
```

### Newton-Raphson root finder

Iteratively refines polynomial root via x_{k+1} = x_k - f(x_k) / f'(x_k) with zero-derivative guard.

Identifier: `newton_raphson` · Input mode: `params` · View: `table` · Tags: `optimization`, `root-finding`

```text
evaluate f(x) and analytic derivative f'(x)
if |f'(x)| < eps: stop safely
x_next = x - f(x) / f'(x)
stop when |dx| <= tol
```

### CPU Scheduling · FCFS

Non-preemptive First-Come First-Served CPU scheduler tracking completion, turnaround, and waiting times.

Identifier: `cpu_fcfs` · Input mode: `params` · View: `table` · Tags: `os`, `cpu-scheduling`

```text
sort processes by arrival time
dispatch next process (advance idle clock if needed)
compute turnaround and waiting metrics
```

### CPU Scheduling · SJF / SRTF

Shortest Job First (non-preemptive default, or preemptive SRTF) minimizing average waiting time.

Identifier: `cpu_sjf` · Input mode: `params` · View: `table` · Tags: `os`, `cpu-scheduling`, `sjf`

```text
at current time select ready process with smallest remaining burst
run to completion (SJF) or 1 tick (SRTF)
compute turnaround and waiting metrics
```

### CPU Scheduling · Round Robin

Time-sliced FIFO ready queue with quantum q, enqueuing new arrivals before re-queuing preempted job.

Identifier: `cpu_round_robin` · Input mode: `params` · View: `table` · Tags: `os`, `cpu-scheduling`, `round-robin`

```text
enqueue arrivals <= t
pop front process and run min(quantum, rem)
enqueue arrivals up to t+slice, then re-enqueue if rem > 0
```

### CPU Scheduling · Priority

Selects the highest-priority arrived process (lower numeric priority = higher urgency by default).

Identifier: `cpu_priority_sched` · Input mode: `params` · View: `table` · Tags: `os`, `cpu-scheduling`, `priority`

```text
wait until at least one process has arrived
pick ready process with highest priority
run burst and record metrics
```

### Banker's deadlock avoidance algorithm

Checks resource safety by finding a safe execution sequence where Need[i] <= Work at every step.

Identifier: `bankers_algorithm` · Input mode: `params` · View: `table` · Tags: `os`, `deadlock`, `bankers`

```text
compute Need = Max - Allocation
work = Available; finish = [false]*n
find unfinished P_i with Need[i] <= work; work += Allocation[i]
safe iff all processes finish
```

### Page Replacement · FIFO

Replaces the oldest resident page in memory on a page fault.

Identifier: `page_fifo` · Input mode: `params` · View: `table` · Tags: `os`, `paging`, `fifo`

```text
if page in frames: hit
else if space < frames: append page
else evict oldest loaded page (FIFO queue)
```

### Page Replacement · LRU

Replaces the page with the oldest last-reference timestamp on a page fault.

Identifier: `page_lru` · Input mode: `params` · View: `table` · Tags: `os`, `paging`, `lru`

```text
if page in frames: hit; update last_used
else if space < frames: load page
else evict frame with minimum last_used
```

### Page Replacement · Optimal (Belady)

Theoretical lower bound evicting the resident page unused for the longest time in the future.

Identifier: `page_optimal` · Input mode: `params` · View: `table` · Tags: `os`, `paging`, `optimal`

```text
if page in frames: hit
else if space < frames: load page
else evict frame with farthest next future reference
```

### Disk Scheduling · FCFS

Services disk I/O cylinder requests strictly in arrival order.

Identifier: `disk_fcfs` · Input mode: `params` · View: `table` · Tags: `os`, `disk-scheduling`, `fcfs`

```text
start at initial head
for each request r: seek |r - head|; head = r
sum total head movement
```

### Disk Scheduling · SSTF

Shortest Seek Time First greedily selects the pending cylinder closest to current head.

Identifier: `disk_sstf` · Input mode: `params` · View: `table` · Tags: `os`, `disk-scheduling`, `sstf`

```text
while pending requests exist:
    pick request minimizing |r - head|
    move head and accumulate seek distance
```

### Disk Scheduling · SCAN (Elevator)

Sweeps head to track boundary in one direction before reversing to serve remaining cylinders.

Identifier: `disk_scan` · Input mode: `params` · View: `table` · Tags: `os`, `disk-scheduling`, `scan`

```text
split requests < head and >= head
sweep in chosen direction to boundary if reversal needed
reverse direction to serve remaining requests
```

### Disk Scheduling · C-SCAN

Circular SCAN sweeps to end boundary, wraps to opposite end, and continues in same direction.

Identifier: `disk_cscan` · Input mode: `params` · View: `table` · Tags: `os`, `disk-scheduling`, `cscan`

```text
serve requests in sweep direction up to disk boundary
wrap from disk_size-1 to 0 (or 0 to disk_size-1)
serve remaining requests in same sweep direction
```

### Thompson's Regex-to-NFA construction

Compiles regular expression into an epsilon-NFA graph and simulates matching on test_string.

Identifier: `regex_thompson_nfa` · Input mode: `params` · View: `graph` · Tags: `compiler`, `regex`, `nfa`

```text
convert regex to postfix with explicit concatenation
compose literal, union, concat, *, +, ? NFA fragments
simulate epsilon-closures over test_string
```

### NFA-to-DFA Subset Construction

Determinizes a Thompson epsilon-NFA via reachable epsilon-closure subset states.

Identifier: `nfa_to_dfa_subset` · Input mode: `params` · View: `graph` · Tags: `compiler`, `dfa`, `subset-construction`

```text
start with D0 = eps_closure({q0})
for each unmarked DFA subset S and input symbol a:
    T = eps_closure(move(S, a))
simulate DFA and verify agreement with NFA
```

### Compiler · FIRST & FOLLOW sets

Computes fixed-point FIRST and FOLLOW sets for a context-free grammar.

Identifier: `first_follow_sets` · Input mode: `params` · View: `table` · Tags: `compiler`, `cfg`, `parsing`

```text
init FIRST and FOLLOW[start] = {'$'}
repeat FIRST propagation until fixed point
repeat FOLLOW propagation across RHS tails until fixed point
```

### Compiler · LL(1) parse table & trace

Builds LL(1) predictive parsing table M[A, a], detects conflicts, and parses token stream.

Identifier: `ll1_parse_table` · Input mode: `params` · View: `table` · Tags: `compiler`, `ll1`, `parsing`

```text
compute FIRST and FOLLOW sets
populate M[A, a] (and M[A, b] on eps in FIRST)
detect multiple entries (LL(1) conflicts)
drive stack predictive parser on input tokens
```
