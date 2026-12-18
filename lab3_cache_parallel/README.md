# Lab 3: Benchmarking Sorting: Cache and Parallel

Four MergeSort variants, a benchmark for all of them, and a cache profile.

| Variant | What is different |
|---|---|
| **standard** | The usual top-down recursive MergeSort (the Lab 2 one): split in half, sort each half, merge |
| **cache-aware** | Bottom-up MergeSort with a tunable block: first sort each block of `block_size` items completely (so it can stay in cache), then merge the sorted blocks, doubling the run length each pass |
| **parallel (threads)** | Split the array into chunks, sort the chunks in threads, merge neighbours |
| **parallel (processes)** | Same, with worker *processes* (a `ProcessPoolExecutor`) |

## Files

| File | Purpose |
|---|---|
| `mergesorts.py` | `merge_sort_standard`, `merge_sort_cache_aware`, `merge_runs`; every sort takes an optional `stats` dict that is filled with timings |
| `parallel.py` | `merge_sort_parallel_threads`, `merge_sort_parallel_processes` |
| `native/sortsim.c`, `native.py` | The same two sorts in C, plus a small cache simulator; `native.py` builds it with `gcc` and drives it |
| `bench_lab3.py` | The whole benchmark (5 experiments); writes `results/lab3_results.json` and `results/lab3_benchmark.png` |
| `cachegrind.py`, `scripts/cachegrind.sh` | Run the real `valgrind --tool=cachegrind` on the C port and parse its summary (`results/lab3_cachegrind.json`); the script is the plain command-line version |
| `tests/` | Unit tests for the sorts, the C port, the simulator and the benchmark's helpers |
| `REPORT.md` | Results and analysis (a draft: rewrite it in your own words) |

## Run it

From the project root:

```
uv run pytest lab3_cache_parallel                          # tests
uv run python -m lab3_cache_parallel.bench_lab3 --quick    # about a minute, sizes up to 100K
uv run python -m lab3_cache_parallel.bench_lab3            # full run: sizes up to 10M, takes a long time
uv run python -m lab3_cache_parallel.bench_lab3 --sweeps-only --sweep-repeats 7   # redo only the block/worker sweeps
```

Other options: `--max-size N` (stop at a smaller size) and `--no-native` (skip the C experiments).
The full run at 10M items needs several GB of memory; the script checks available memory first and skips sizes that do not fit.

## The five experiments

1. **Runtime vs input size** (10K, 100K, 1M, 10M) for each Python variant.
2. **Block-size sweep** at 1M items: how the cache-aware sort's time changes with `block_size`, split into the "sort blocks" and "merge blocks" phases.
3. **Worker sweep** at 1M items: threads and processes with 1, 2, 4, 8 workers, speedup against the sequential sort, with the processes' sort time and merge time separated.
4. **Native (C) timing**: the same two algorithms in C, where there is no interpreter hiding the memory behaviour.
5. **Simulated cache misses**: the C sort run under a small simulator of this machine's caches (L1 32 KiB 8-way, L2 256 KiB 4-way, L3 8 MiB 16-way, 64-byte lines, LRU) that counts hits and misses per level.

## Cachegrind and the simulator

The lab sheet asks for `valgrind --tool=cachegrind`. valgrind is not installed here and
I have no root, so I unpacked Ubuntu's `valgrind` package into a private folder
(`apt-get download valgrind && dpkg -x valgrind_*.deb root`, then run it with
`VALGRIND_LIB=$PWD/root/usr/libexec/valgrind`) and ran it for real:

```
VALGRIND_LIB=<root>/usr/libexec/valgrind uv run python -m lab3_cache_parallel.cachegrind --valgrind <root>/usr/bin/valgrind
```

(With a normal valgrind on your PATH just run `uv run python -m lab3_cache_parallel.cachegrind`.
The profile takes a few minutes; the 10M-item runs dominate.)

* I profiled the **C port**, not the Python script. Under cachegrind a Python script mostly shows the interpreter's own memory traffic, and a Python list holds pointers to separately allocated number objects, so the list's layout is not what the cache sees. The sheet says to agree this with your lecturer.
* Cachegrind models two data-cache levels only: D1 (first level) and LL (last level, set to this machine's 8 MiB L3). It has no L2, and it is itself a simulation, not a read of hardware counters.
* My own simulator in `native/sortsim.c` therefore adds the L2 level and serves as a cross-check. It models an ideal LRU cache and counts only the sort's memory accesses. It is tested against cases whose answer is known (e.g. an array that fits in L1 misses only on the first pass; one that does not fit misses every pass). In the report it agrees with cachegrind on the ordering of every version and within 1% (at 1M items) to 18% (at 10M) on last-level misses.

## Notes on parallel sorting in Python

* Threads share the GIL (this Python build has it enabled), so CPU-bound threads take turns rather than run together. Expect no speedup from `threads`.
* Processes do run in parallel, but must copy the data to the workers and back, which costs time. That copying is why the benchmark reports sort time and merge time separately, and why the final merge (done by one process) limits the speedup (Amdahl's law).
