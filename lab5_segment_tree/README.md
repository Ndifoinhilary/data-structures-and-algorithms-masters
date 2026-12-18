# Lab 5: Segment Tree, Range Queries

A segment tree that supports, on an integer array:

| Operation | What it does | Cost |
|---|---|---|
| `build` | construct the tree from the array | O(n) |
| `query(L, R)` | sum of the items at positions L..R (inclusive) | O(log n) |
| `update(i, x)` | set `A[i] = x` | O(log n) |

A plain loop answers a range query in O(n); the tree answers it in O(log n).

## The idea

Each tree node stores the **sum of a stretch of the array**. The root covers the
whole array, its children cover the left and right halves, and so on down to
the leaves, which each hold one item.

```
array  [2, 4, 5, 7, 8, 9]            node 1 covers [0..5] sum = 35
                                       node 2 covers [0..2] sum = 11
                                         node 4 covers [0..1] sum = 6 ...
                                       node 3 covers [3..5] sum = 24
```

* **Query:** if a node's stretch is completely inside the query, use its stored
  sum; if completely outside, add nothing; if it only overlaps, ask both children.
* **Update:** walk down to the leaf, change it, and recompute the sums on the way back up.
* The tree lives in a flat list of `4 * n` entries: node `k` has children `2k` and `2k+1`.

## Files

| File | Purpose |
|---|---|
| `segment_tree.py` | `build`, `query`, `update` (the exact signatures from the lab sheet) and a `SegmentTree` class wrapping them |
| `cli.py` | The console program from steps 1 and 2 of the lab sheet |
| `tests/` | Unit tests, including the sheet's scenario and randomised comparison with a plain list |

## Run it

From the project root. This is the lab sheet's test scenario (`Q 1 4` gives 24, then `U 2 10`, then `Q 1 4` gives 29):

```
printf '6\n2 4 5 7 8 9\nQ 1 4\nU 2 10\nQ 1 4\n' | uv run python -m lab5_segment_tree.cli
```

```
24
29
```

Add `--trace` to print the array and the tree after building and after every
update, which is the "print intermediate trees and arrays" check from the sheet:

```
printf '6\n2 4 5 7 8 9\nU 2 10\n' | uv run python -m lab5_segment_tree.cli --trace
```

Run with no piped input and it asks for `n`, then the numbers, prints `Tree built successfully`
(the lab sheet's step-1 result), then reads commands (`Q L R`, `U i x`, `P` to print the state, `quit`).
When the input is piped in, only the answers are printed, so the output is easy to check. Bad commands print
`error: ...` and the session continues.

```
uv run pytest lab5_segment_tree
```

## Design notes

* `query` raises `IndexError` for a range outside the array and `ValueError` when `L > R`.
* `update` **sets** the value; it does not add to it (tested by setting the same value twice).
* The class copies the input array, so changing your list afterwards does not corrupt the tree.
* Recursion depth is only log2(n) (about 17 for 100,000 items), so no recursion-limit risk.
