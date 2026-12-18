"""Lab 3, part 1: standard and cache-aware MergeSort, both with timing.

Both functions return a NEW sorted list and take an optional `stats` dict that
they fill with timing information (the "timing instrumentation" the lab asks
for). Pass `stats={}` and read it afterwards.

Ranges are half-open like Python slices: `start` is included, `end` is the
position just past the range.
"""

from time import perf_counter

from lab2_sorting.sorting import merge_ranges, merge_sort_recursive

DEFAULT_BLOCK_SIZE = 4096


def merge_sort_standard(items, stats=None):
    """Plain top-down recursive MergeSort (the Lab 2 implementation, timed)."""
    start_time = perf_counter()
    sorted_items = merge_sort_recursive(items)
    if stats is not None:
        stats["total_seconds"] = perf_counter() - start_time
    return sorted_items


def merge_runs(values, scratch, start, end, run_length):
    """Bottom-up merging of values[start:end], starting from sorted runs of `run_length`.

    Keeps doubling the run length until the whole range is one sorted run.
    """
    while run_length < end - start:
        for run_start in range(start, end, 2 * run_length):
            run_middle = min(run_start + run_length, end)
            run_end = min(run_start + 2 * run_length, end)
            if run_middle < run_end:
                merge_ranges(values, scratch, run_start, run_middle, run_end)
        run_length *= 2


def merge_sort_cache_aware(items, block_size=DEFAULT_BLOCK_SIZE, stats=None):
    """MergeSort that first finishes small blocks completely, then merges them.

    Phase 1: cut the list into blocks of `block_size` items and sort each block
             start to finish. If a block (plus its scratch space) fits in the
             CPU cache, all of that work happens on data that is already cached.
    Phase 2: merge the sorted blocks together, doubling the run length each pass.

    `block_size` is the tunable knob: the ideal value depends on the cache size.
    block_size=1 degenerates to plain bottom-up MergeSort, where every pass
    streams over the whole array.
    """
    if block_size < 1:
        raise ValueError("block_size must be at least 1")
    start_time = perf_counter()
    values = list(items)
    item_count = len(values)
    scratch = [None] * item_count

    for block_start in range(0, item_count, block_size):
        block_end = min(block_start + block_size, item_count)
        merge_runs(values, scratch, block_start, block_end, 1)
    blocks_sorted_time = perf_counter()
    merge_runs(values, scratch, 0, item_count, block_size)
    finish_time = perf_counter()

    if stats is not None:
        stats["block_size"] = block_size
        stats["block_sort_seconds"] = blocks_sorted_time - start_time
        stats["merge_seconds"] = finish_time - blocks_sorted_time
        stats["total_seconds"] = finish_time - start_time
    return values
