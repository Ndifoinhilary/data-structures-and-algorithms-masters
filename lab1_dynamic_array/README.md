# Lab 1: Dynamic Array

A resizable array built by hand on top of a fixed-size block of slots, with
**access, insert, delete and search**, benchmarked against Python's `list`.

The lab slide in `labs.md` is cut off after its first bullet, so only the
visible requirement (plus benchmarking, from the lab's title) is covered.
Check with the lecturer for any further parts.

## Files

| File | Purpose |
|---|---|
| `dynamic_array.py` | The `DynamicArray` class |
| `bench_dynamic_array.py` | Benchmark vs built-in `list`, prints a table and saves a graph |
| `tests/` | Unit tests (written before the code) |
| `results/lab1_dynamic_array.png` | Benchmark graph (log-log) |

## How it works

- Capacity **doubles** when full (amortized O(1) append) and **halves** when
  only a quarter is used (never below the starting capacity).
- `insert` shifts later items right (walking backwards); `delete` shifts them
  left. Both are O(n) in the middle or at the front, O(1) at the end.
- Out-of-range indexes raise `IndexError`; negative indexes work like a list.

## Run

From the project root:

```
uv run pytest lab1_dynamic_array
uv run python -m lab1_dynamic_array.bench_dynamic_array
```

## Result in one line

Access and end-operations stayed flat as n grew (O(1)); search and front
insert/delete grew about 10x per 10x of data (O(n)). The built-in `list` is
faster by a constant factor (it is written in C), but the curve shapes match.
