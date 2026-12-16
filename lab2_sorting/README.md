# Lab 2: Sorting Algorithms

QuickSort (first / middle / median-of-three pivot), MergeSort (recursive and
iterative) and HeapSort (with `heapify`), benchmarked on random, sorted and
reverse-sorted data at n = 1K, 10K, 100K and 1M.

The write-up is in [`REPORT.md`](REPORT.md). It is a draft: rewrite it in your
own words before submitting.

## Files

| File | Purpose |
|---|---|
| `sorting.py` | The algorithms |
| `bench_sorting.py` | Benchmark; prints tables, saves JSON and a graph |
| `tests/` | Unit tests (written before the code) |
| `results/lab2_results.json` | Raw timings |
| `results/lab2_sorting.png` | Benchmark graph (log-log) |
| `REPORT.md` | Theory-vs-actual analysis and trade-offs |

## Run

From the project root:

```
uv run pytest lab2_sorting
uv run python -m lab2_sorting.bench_sorting   # takes a few minutes
```

Note: QuickSort with a first-element pivot on sorted/reverse data is O(n^2), so
those runs are only measured up to n = 10,000 and shown as `skipped` above it.
