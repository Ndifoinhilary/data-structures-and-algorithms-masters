# Lab 2 Report: Implementing and Benchmarking Sorting Algorithms

> **DRAFT.** The numbers below are real, copied from `results/lab2_results.json`.
> The wording is a starting point: rewrite it in your own words before submitting.
> Items marked **(untested)** are explanations I did not verify with an experiment.

## 1. What was implemented

All code is in `lab2_sorting/sorting.py`. Every sort returns a new sorted list and leaves the input untouched. 113 unit tests check each sort against Python's built-in `sorted()`.

| Algorithm | Variants | Notes |
|---|---|---|
| QuickSort | pivot = first element, middle element, median-of-three | Hoare partitioning; explicit stack instead of recursion |
| MergeSort | recursive (top-down) and iterative (bottom-up) | Share one `merge_ranges` function; stable |
| HeapSort | uses a `heapify` function | Builds a max-heap, then repeatedly moves the max to the end |

Two design choices worth mentioning:

- **No recursion in QuickSort.** With a bad pivot on sorted data, recursive QuickSort nests one call per item and crashes at Python's ~1000-call limit. An explicit stack avoids the crash, so the bad case shows up as *slowness* (which we can measure) and not as an error.
- **Hoare partitioning** splits runs of equal values evenly, so a list full of duplicates is not quadratic.

## 2. Method

- **Sizes:** n = 1,000; 10,000; 100,000; 1,000,000.
- **Data shapes:** random (a shuffle of 0..n-1, fixed seed 42), already sorted, reverse sorted.
- **Timing:** `time.perf_counter()` around one sort call. Median of 3 runs for n ≤ 10K, 2 runs for 100K, **1 run for 1M**.
- **Correctness:** every result is compared with the expected sorted list before its time is recorded.
- **Reference line:** Python's built-in `sorted()` is included only as a yardstick. It is written in C, so it is not a fair competitor.
- **Environment:** Python 3.14.7, Linux, pure-Python implementations.

### Skipped runs (important)

QuickSort with a **first-element pivot on sorted or reverse-sorted data** is O(n²). At n = 100,000 that is roughly 5 billion steps, hours in pure Python. These runs are only measured up to **n = 10,000** and are shown as `skipped` above that. This is a limitation of the benchmark, not a result.

## 3. Results

Seconds to sort. Full graph: `results/lab2_sorting.png`.

![Sorting runtime vs input size](results/lab2_sorting.png)

**Random data**

| Algorithm | 1K | 10K | 100K | 1M |
|---|---|---|---|---|
| quick_first | 0.0010 | 0.0117 | 0.1429 | 1.9700 |
| quick_middle | 0.0010 | 0.0109 | 0.1394 | 1.8891 |
| quick_median_of_three | 0.0010 | 0.0118 | 0.1500 | 1.7849 |
| merge_recursive | 0.0015 | 0.0173 | 0.2139 | 3.0008 |
| merge_iterative | 0.0015 | 0.0155 | 0.2868 | 4.3253 |
| heap_sort | 0.0015 | 0.0202 | 0.2628 | 4.3465 |
| *builtin_sorted* | 0.0001 | 0.0014 | 0.0172 | 0.3943 |

**Sorted data**

| Algorithm | 1K | 10K | 100K | 1M |
|---|---|---|---|---|
| quick_first | 0.0259 | 1.3170 | skipped | skipped |
| quick_middle | 0.0013 | 0.0070 | 0.0778 | 0.8713 |
| quick_median_of_three | 0.0013 | 0.0071 | 0.0811 | 0.9107 |
| merge_recursive | 0.0018 | 0.0094 | 0.1119 | 1.3596 |
| merge_iterative | 0.0010 | 0.0096 | 0.1145 | 1.4643 |
| heap_sort | 0.0014 | 0.0161 | 0.2062 | 2.6091 |
| *builtin_sorted* | 0.0000 | 0.0001 | 0.0009 | 0.0135 |

**Reverse-sorted data**

| Algorithm | 1K | 10K | 100K | 1M |
|---|---|---|---|---|
| quick_first | 0.0146 | 1.3026 | skipped | skipped |
| quick_middle | 0.0006 | 0.0071 | 0.0818 | 0.9003 |
| quick_median_of_three | 0.0006 | 0.0077 | 0.0849 | 0.9818 |
| merge_recursive | 0.0008 | 0.0104 | 0.1151 | 1.4292 |
| merge_iterative | 0.0008 | 0.0099 | 0.1122 | 1.4662 |
| heap_sort | 0.0011 | 0.0151 | 0.1912 | 2.4728 |
| *builtin_sorted* | 0.0000 | 0.0001 | 0.0009 | 0.0144 |

## 4. Theory vs actual performance

**O(n log n) algorithms grow a little faster than 10x per 10x of data.** Growing n by 10x should multiply the time by about 13.3x (1K to 10K), 12.5x (10K to 100K) and 12.0x (100K to 1M). QuickSort with median-of-three on random data measured 11.6x, 12.7x and 11.9x. That is a close match.

**The O(n²) worst case is real.** QuickSort with a first-element pivot on already-ordered data went from n = 1K to 10K (10x more data) in:
- sorted: 0.0259 s to 1.3170 s, **51x** slower
- reverse: 0.0146 s to 1.3026 s, **89x** slower

Theory predicts about 100x. The 1K figures include fixed overhead, which pulls the ratio below 100. At n = 10K it was **about 185x slower** than the middle pivot on the same data (1.317 s against 0.0070 s). The first-element pivot is always the smallest (or largest) item, so each partition removes only one item.

**Pivot choice fixes it.** Middle and median-of-three pivots stayed O(n log n) on sorted and reverse data, as expected.

**Python's built-in `sorted()` is far ahead** because it is compiled C code. On sorted and reverse data it was about **65x faster** than our best sort at 1M (0.0135 s against 0.8713 s). The reason it gains most on ordered data is that Timsort detects existing runs and finishes in roughly one pass, which is O(n). That is the documented design of Timsort; I did not test it here.

## 5. Which algorithm is best in each scenario

(Excluding `builtin_sorted`.)

| Scenario | Best | Runner-up | Worst |
|---|---|---|---|
| Random data | QuickSort, any pivot (1.8-2.0 s at 1M) | merge_recursive (3.0 s) | heap_sort and merge_iterative (4.3 s) |
| Sorted data | quick_middle / median_of_three (0.87-0.91 s at 1M) | merge sorts (1.4-1.5 s) | quick_first (O(n²), skipped above 10K) |
| Reverse data | quick_middle / median_of_three (0.90-0.98 s at 1M) | merge sorts (1.4-1.5 s) | quick_first (O(n²), skipped above 10K) |

Caveats on these rankings:
- The three QuickSort pivots are within about 10% of each other on random data. The 1M numbers are **single runs**, so the ordering among them is within noise and should not be read as a real difference.
- `merge_iterative` was about 44% slower than `merge_recursive` on random data at 1M (4.33 s against 3.00 s), but equal to it on sorted and reverse data. I do not know why. A memory-access explanation is plausible **(untested)**. Re-running with more repeats would show whether the gap is real.
- `heap_sort` was *faster* on sorted data (2.61 s) than random data (4.35 s) at 1M. I did not investigate this **(untested)**.

## 6. Trade-offs

| | QuickSort | MergeSort | HeapSort |
|---|---|---|---|
| Typical time | O(n log n) | O(n log n) | O(n log n) |
| Worst-case time | **O(n²)** with a bad pivot | O(n log n) | O(n log n) |
| Extra memory | O(log n) (our stack) | **O(n)** (our `aux` list) | **O(1)** |
| Stable (keeps equal items in order)? | No | **Yes** (tested) | No |
| Measured speed here | Fastest | Middle | Slowest on random and sorted data |

- **QuickSort** was fastest in practice, but only if the pivot is chosen sensibly. Its worst case is a real risk when input may already be ordered, which is common.
- **MergeSort** gives guaranteed O(n log n) and stability, at the cost of O(n) extra memory. Choose it when stability matters or a worst-case guarantee is needed.
- **HeapSort** gives a guaranteed O(n log n) with almost no extra memory, but was the slowest here.
- **Practical advice:** use the built-in `sorted()` unless you have a specific reason not to.

## 7. Limitations

- Pure-Python implementations: constant factors differ from C or Java, so ratios between algorithms would differ in another language. The growth shapes should still match.
- Single machine, other programs may have been running; 1M timings are single runs.
- `quick_first` on ordered data was not measured above 10K.
- Only one random seed was used.
