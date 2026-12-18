"""Lab 3, part 2: parallel MergeSort with threads and with processes.

Strategy for both: cut the list into one chunk per worker, sort the chunks at
the same time, then merge the sorted chunks together.

Python's GIL lets only one thread run Python bytecode at a time, so the thread
version is NOT expected to be faster on a normal CPython build. It is here
because the lab asks for it, and the benchmark measures it honestly. The
process version sidesteps the GIL (each process has its own interpreter) and
can really use several cores, at the price of copying data between processes.
"""

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from time import perf_counter

from lab2_sorting.sorting import merge_ranges
from lab3_cache_parallel.mergesorts import merge_runs


def _chunk_bounds(item_count, workers):
    """Split range(item_count) into at most `workers` near-equal, non-empty (start, end) ranges."""
    chunk_count = min(workers, item_count)
    if chunk_count == 0:
        return []
    base_size, leftover = divmod(item_count, chunk_count)
    bounds = []
    start = 0
    for chunk_number in range(chunk_count):
        # The first `leftover` chunks take one extra item so sizes differ by at most 1.
        end = start + base_size + (1 if chunk_number < leftover else 0)
        bounds.append((start, end))
        start = end
    return bounds


def _merge_neighbours(bounds, run_all_merges):
    """One round of pairwise merging; returns the bounds of the merged ranges.

    `run_all_merges` receives the list of (start, middle, end) merges to perform
    and may run them in parallel because they touch disjoint ranges.
    """
    merges = []
    merged_bounds = []
    for pair_start in range(0, len(bounds) - 1, 2):
        start, middle = bounds[pair_start]
        _, end = bounds[pair_start + 1]
        merges.append((start, middle, end))
        merged_bounds.append((start, end))
    if len(bounds) % 2:  # an odd one out waits for the next round
        merged_bounds.append(bounds[-1])
    run_all_merges(merges)
    return merged_bounds


def _check_workers(workers):
    if workers < 1:
        raise ValueError("workers must be at least 1")


def merge_sort_parallel_threads(items, workers=4, stats=None):
    """Parallel MergeSort using a thread pool (limited by the GIL, see module doc)."""
    _check_workers(workers)
    start_time = perf_counter()
    values = list(items)
    scratch = [None] * len(values)
    bounds = _chunk_bounds(len(values), workers)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        # Chunks are disjoint slices of `values` and `scratch`, so threads never
        # touch the same slot.
        def sort_one_chunk(chunk_bounds):
            chunk_start, chunk_end = chunk_bounds
            merge_runs(values, scratch, chunk_start, chunk_end, 1)

        list(pool.map(sort_one_chunk, bounds))
        chunks_sorted_time = perf_counter()

        def run_all_merges(merges):
            list(pool.map(lambda merge: merge_ranges(values, scratch, *merge), merges))

        while len(bounds) > 1:
            bounds = _merge_neighbours(bounds, run_all_merges)
    finish_time = perf_counter()

    if stats is not None:
        stats["workers"] = workers
        stats["sort_seconds"] = chunks_sorted_time - start_time
        stats["merge_seconds"] = finish_time - chunks_sorted_time
        stats["total_seconds"] = finish_time - start_time
    return values


def sort_chunk(chunk):
    """Runs inside a worker process: sort one chunk and send it back."""
    merge_runs(chunk, [None] * len(chunk), 0, len(chunk), 1)
    return chunk


def merge_sort_parallel_processes(items, workers=4, stats=None, executor=None):
    """Parallel MergeSort using separate processes (real multi-core speedup).

    Pass a long-lived `executor` (a ProcessPoolExecutor) to avoid paying
    process start-up cost on every call.
    """
    _check_workers(workers)
    start_time = perf_counter()
    values = list(items)
    scratch_size = len(values)
    bounds = _chunk_bounds(len(values), workers)

    owns_pool = executor is None
    pool = ProcessPoolExecutor(max_workers=workers) if owns_pool else executor
    try:
        # Each chunk is pickled to a worker and the sorted chunk pickled back.
        chunks = [values[start:end] for start, end in bounds]
        sorted_chunks = list(pool.map(sort_chunk, chunks))
    finally:
        if owns_pool:
            pool.shutdown()
    for (start, end), sorted_chunk in zip(bounds, sorted_chunks):
        values[start:end] = sorted_chunk
    chunks_sorted_time = perf_counter()

    # The final merging happens in this process, one merge after another: this
    # sequential part is what limits the speedup (Amdahl's law).
    scratch = [None] * scratch_size

    def run_all_merges(merges):
        for merge in merges:
            merge_ranges(values, scratch, *merge)

    while len(bounds) > 1:
        bounds = _merge_neighbours(bounds, run_all_merges)
    finish_time = perf_counter()

    if stats is not None:
        stats["workers"] = workers
        stats["sort_seconds"] = chunks_sorted_time - start_time
        stats["merge_seconds"] = finish_time - chunks_sorted_time
        stats["total_seconds"] = finish_time - start_time
    return values
