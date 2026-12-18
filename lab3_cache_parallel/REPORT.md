# Lab 3 report: cache-aware and parallel MergeSort (DRAFT)

> **Draft written with an AI assistant. Rewrite it in your own words** and re-check every
> number against `results/lab3_results.json` before handing it in. Statements marked
> *(untested)* are explanations I did not verify by experiment. The one explanation I
> did test is marked *(tested)*.

## What was done

* Four MergeSorts in Python: **standard** (top-down recursive), **cache-aware** (sort blocks of `block_size` items first, then merge the blocks bottom-up), **parallel with threads**, **parallel with processes**. Each has timing instrumentation (`stats`).
* The same standard and cache-aware sorts in **C** (`native/sortsim.c`), also run inside a **cache simulator** (L1 32 KiB 8-way, L2 256 KiB 4-way, L3 8 MiB 16-way, 64-byte lines, LRU).
* Datasets: random integers, 10K, 100K, 1M and 10M items.

**Cachegrind was not run.** valgrind is not installed on this machine and I have no root access to install it. `scripts/cachegrind.sh` is the real command for a machine that has it, but it has never been executed (only its syntax was checked). The simulator is a model of an ideal LRU cache, not a measurement of the real CPU (no prefetching, no other programs sharing the cache). Ask the lecturer whether it is acceptable as the substitute.

**Machine:** Python 3.14.7 with the GIL **enabled**, 8 cores, shared and busy. Load average was 8.4 when the main benchmark started and 5.5 when it ended, and 3.1 to 11.3 during the worker/block-sweep re-run. Timings are therefore noisy (I saw swings of 15 to 20% between repeated runs of the same configuration); the simulator's counts are exact and repeatable. Each timing is the best of several repeats (5 for up to 100K items, 3 at 1M, 2 at 10M, 7 for the re-run sweeps).

## 1. Runtime vs input size (Python, seconds, `results/lab3_benchmark.png`, top left)

| variant | 10,000 | 100,000 | 1,000,000 | 10,000,000 |
|---|---:|---:|---:|---:|
| standard | 0.025 | 0.307 | 4.074 | 63.836 |
| cache-aware (B=4,096) | 0.024 | 0.293 | 4.002 | 63.518 |
| threads (4) | 0.025 | 0.293 | 5.020 | 79.504 |
| processes (4) | 0.013 | 0.099 | 1.360 | 36.881 |

* Standard and cache-aware are **indistinguishable** in Python (within 5%, less than the noise).
* Threads are **slower** than the sequential sort at 1M and above (1.23 times at 1M, 1.25 times at 10M): the GIL means only one thread runs Python code at a time, so the threads add overhead and no parallelism.
* Processes are fastest: 2.0 times faster than standard at 10K, 3.1 times at 100K, 3.0 times at 1M, but only 1.7 times at 10M. I did not investigate why the gain shrinks at 10M; one candidate is the cost of copying 10M items between processes, and memory was tight on this machine (only 2 to 3 GB free) *(untested)*.

## 2. Effect of block size (Python, 1,000,000 items, best of 7)

| block size | 1 | 16 | 128 | 1,024 | 4,096 | 32,768 | 262,144 | 1,000,000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| total (s) | 5.19 | 5.01 | 4.59 | **4.13** | **4.14** | 5.20 | 5.26 | 4.90 |

The standard (top-down) sort took 3.69 s in this run.

* The cache-aware sort is best around B = 1,024 to 4,096 (about 20% faster than B = 1) and gets slower again for B of 32,768 and above. That fits the idea that a block of that size stays in the CPU cache while it is being sorted, but I only measured times, not Python cache misses *(untested)*. The dip at B = 1,024 appeared in both runs I made; B = 4,096 took 5.13 s in the first run and 4.14 s in this one, which shows how noisy it is.
* Even at its best, the cache-aware sort (4.1 s) **did not beat the standard sort** (3.7 s). In Python, the interpreter's overhead on every comparison and move seems to hide any cache effect *(untested)*.

## 3. Cache behaviour (C port in the simulator)

Misses at 1,000,000 items (80.8 million memory accesses each):

| version | L1 misses | L2 misses | L3 misses |
|---|---:|---:|---:|
| standard (top-down) | 2,121,558 | 1,370,567 | 125,000 |
| cache-aware B = 1 | 3,495,304 | 3,112,975 | 125,000 |
| cache-aware B = 2,048 | 2,245,400 | 1,863,071 | 125,000 |
| cache-aware B = 32,768 | 3,495,304 | 1,363,287 | 125,000 |

* The block size acts on the cache level it fits in. B = 2,048 ints is 8 KiB, plus 8 KiB of scratch, which fits in L1 (32 KiB): L1 misses drop from 3.50 to 2.25 million. B = 32,768 is 128 KiB plus 128 KiB scratch, which fits in L2 (256 KiB): its L1 misses stay at 3.50 million, but L2 misses drop from 3.11 to 1.36 million.
* The **standard recursive sort is already about as good as the best block size** (2.12 million L1 misses, 1.37 million L2 misses). Top-down recursion works on smaller and smaller pieces, so once a piece fits in cache it stays there without being told the cache size. *(Explanation untested; the counts themselves are exact.)*
* **L3 misses at up to 1M items are just the first load of the data** (1,250 at 10K, 12,500 at 100K, 125,000 at 1M = the array plus scratch, 8 MB in total, which just fits in the 8 MiB L3). The L3 *miss rate* in the printed table (for example 100% at 10K) looks alarming but only means that every access that reached L3 was a first-time access; the number of accesses reaching L3 is tiny. Compare **counts**, not rates, across sizes.
* At **10,000,000** items (80 MB of data, more than L3) the picture changes: standard has 10.7 million L3 misses, cache-aware B = 2,048 has **21.7 million**, twice as many. My explanation was that the cache-aware sort, once the blocks are sorted, still makes one pass over the whole array per doubling of the run length (about 13 passes for B = 2,048), while the recursive sort only does so for its top few levels. **I tested this:** with larger blocks there are fewer such passes, and the L3 misses fall as predicted: 16.7 million (B = 32,768, 9 passes), 12.9 million (B = 262,144, 6 passes) and 10.4 million (B = 1,048,576, 4 passes, about equal to standard's 10.7 million). See `results/lab3_block_size_10m_simulation.json`. So a block that only fits in L1 helps L1 but gives up the locality of the recursive version at the top levels, which suggests the best block is the largest one that still fits the cache level you care about.
* The simulator itself is checked by tests with known answers (an array that fits in L1 misses once per cache line; one that does not fit misses on every pass, and so on).

## 4. C wall-clock time (real hardware, seconds, `bench_lab3.py` experiment 4)

| size | standard | B = 1 | B = 256 | B = 2,048 | B = 8,192 | B = 65,536 |
|---|---:|---:|---:|---:|---:|---:|
| 1,000,000 | 0.115 | 0.117 | 0.110 | 0.114 | 0.111 | 0.103 |
| 10,000,000 | 1.290 | 1.465 | 1.565 | 1.584 | 1.283 | 1.221 |

The differences at 1M are within noise. At 10M the small blocks (B = 2,048 or less) are 14 to 23% slower than standard and B = 65,536 is 5% faster. That ordering matches the simulated L3 misses in section 3, but this is single runs on a busy machine, so I would call it suggestive rather than proven.

## 5. Parallel speedup (1,000,000 items, best of 7, sequential baseline 4.24 s)

| workers | threads | processes | processes: sort part | processes: merge part |
|---:|---:|---:|---:|---:|
| 1 | 0.84x | 1.09x | 3.87 s | 0.00 s |
| 2 | 0.80x | 2.03x | 1.97 s | 0.12 s |
| 4 | 0.74x | 2.51x | 1.43 s | 0.26 s |
| 8 | 0.83x | 2.61x | 1.15 s | 0.47 s |

* **Threads never speed anything up** (always below 1x): the GIL, as expected.
* **Processes: near-ideal at 2 workers (2.03x), then flattening: 2.51x at 4 and 2.61x at 8** on an 8-core machine that was busy with other programs.
* The sort part keeps shrinking (3.87 s down to 1.15 s, 3.4 times faster from 1 to 8 workers), but the **merge part grows** (0.12 s to 0.47 s) and is done by one process. This is Amdahl's law in action: the serial part (merging, which at 8 workers is about 29% of the 1.62 s) limits the speedup. A fit of Amdahl's formula to the 8-worker result gives a parallel fraction of about 0.70, but that fit predicts only 2.1x at 4 workers where I measured 2.5x, so the simple formula is only a rough description here (merging gets more expensive as there are more chunks, so the serial fraction is not constant).
* My first full run gave a much more erratic worker sweep (0.58x, 1.81x, 0.91x, 3.02x at 1, 2, 4, 8 workers) because the machine was loaded (load average 8.4). That is why I repeated just this experiment 7 times; the table above replaces it. Keep this in mind when reading the tables: **two runs of the same experiment disagreed by up to 3 times** on a busy machine.

## Conclusions

1. **Parallelism in Python needs processes.** Threads were slower than sequential (GIL); processes gave 2.0 to 3.1 times, bounded by serial merging and data copying.
2. **Cache-awareness was worth little here.** In Python the interpreter hides it. In the C simulator the standard recursive sort is already cache-friendly, and a cache-aware bottom-up sort only matches it when the block is large enough (it must fit the cache level you care about, and bigger is better as long as it fits).
3. **Compare counts, not percentages, and repeat timings** on a shared machine.

## Limitations

* No cachegrind (not installed, no root). The simulator is a model of an ideal LRU cache; its numbers were not cross-checked against hardware counters (`perf` is also blocked here).
* The machine was busy; sizes up to 10M were timed only 2 to 5 times.
* The process timings reuse one already-started pool of worker processes (created once, outside the timed sort), so the one-off cost of starting processes is not included; a program that sorts once from a cold start would be slower.
* A single input per size (random integers, one seed). Sorted or duplicate-heavy data was not tested in this lab.
* Python 3.14 has a free-threaded build without the GIL. I did not try it; it would be an interesting follow-up for the threads result.
* The C port sorts 32-bit integers; Python lists hold pointers to number objects, so the Python and C memory layouts differ and their cache behaviour is not directly comparable.
