import random

import pytest

from lab3_cache_parallel.mergesorts import (
    merge_sort_cache_aware,
    merge_sort_standard,
)
from lab3_cache_parallel.parallel import (
    merge_sort_parallel_processes,
    merge_sort_parallel_threads,
)

SORTS = {
    "standard": merge_sort_standard,
    "cache_aware_default": merge_sort_cache_aware,
    "cache_aware_block_1": lambda items, **options: merge_sort_cache_aware(items, block_size=1, **options),
    "cache_aware_block_7": lambda items, **options: merge_sort_cache_aware(items, block_size=7, **options),
    "cache_aware_block_64": lambda items, **options: merge_sort_cache_aware(items, block_size=64, **options),
    "cache_aware_block_huge": lambda items, **options: merge_sort_cache_aware(items, block_size=10**9, **options),
    "threads_1": lambda items, **options: merge_sort_parallel_threads(items, workers=1, **options),
    "threads_3": lambda items, **options: merge_sort_parallel_threads(items, workers=3, **options),
    "threads_4": lambda items, **options: merge_sort_parallel_threads(items, workers=4, **options),
    "threads_16": lambda items, **options: merge_sort_parallel_threads(items, workers=16, **options),
    "processes_2": lambda items, **options: merge_sort_parallel_processes(items, workers=2, **options),
    "processes_3": lambda items, **options: merge_sort_parallel_processes(items, workers=3, **options),
}
every_sort = pytest.mark.parametrize("sort", SORTS.values(), ids=SORTS.keys())

CASES = {
    "empty": [],
    "single": [1],
    "two_swapped": [2, 1],
    "sorted": list(range(50)),
    "reverse": list(range(50, 0, -1)),
    "duplicates": [3, 1, 3, 2, 1, 2, 3, 3, 1],
    "all_equal": [4] * 33,
    "negatives": [-5, 3, -1, 0, 9, -5],
    "fewer_items_than_workers": [3, 2, 1],
}


@every_sort
@pytest.mark.parametrize("data", CASES.values(), ids=CASES.keys())
def test_matches_builtin_sorted_on_small_cases(sort, data):
    assert sort(data) == sorted(data)


@every_sort
def test_matches_builtin_sorted_on_random_lists_of_awkward_lengths(sort):
    rng = random.Random(99)
    for item_count in (2, 3, 5, 17, 63, 64, 65, 100, 129, 1000):
        data = [rng.randint(-50, 50) for _ in range(item_count)]
        assert sort(data) == sorted(data), item_count


@every_sort
def test_does_not_modify_the_input(sort):
    data = [5, 2, 9, 1, 5, 6, 0, 7]
    original = list(data)
    sort(data)
    assert data == original


# --- timing instrumentation ---------------------------------------------------------

@every_sort
def test_fills_stats_with_total_seconds(sort):
    stats = {}
    sort([3, 1, 2], stats=stats)
    assert stats["total_seconds"] >= 0


def test_stats_is_optional():
    assert merge_sort_standard([2, 1]) == [1, 2]


def test_cache_aware_stats_split_time_between_block_sort_and_merge_phases():
    stats = {}
    merge_sort_cache_aware(list(range(200, 0, -1)), block_size=16, stats=stats)
    assert stats["block_size"] == 16
    assert stats["block_sort_seconds"] >= 0
    assert stats["merge_seconds"] >= 0
    assert stats["total_seconds"] >= stats["block_sort_seconds"]


@pytest.mark.parametrize("sort", [merge_sort_parallel_threads, merge_sort_parallel_processes])
def test_parallel_stats_report_workers_and_phase_times(sort):
    stats = {}
    sort(list(range(300, 0, -1)), workers=3, stats=stats)
    assert stats["workers"] == 3
    assert stats["sort_seconds"] >= 0
    assert stats["merge_seconds"] >= 0
    assert stats["total_seconds"] >= stats["sort_seconds"]


# --- argument validation ------------------------------------------------------------

@pytest.mark.parametrize("bad", [0, -4])
def test_cache_aware_rejects_non_positive_block_size(bad):
    with pytest.raises(ValueError):
        merge_sort_cache_aware([2, 1], block_size=bad)


@pytest.mark.parametrize("sort", [merge_sort_parallel_threads, merge_sort_parallel_processes])
@pytest.mark.parametrize("bad", [0, -1])
def test_parallel_rejects_non_positive_workers(sort, bad):
    with pytest.raises(ValueError):
        sort([2, 1], workers=bad)


# --- the cache-aware algorithm really does what it claims ---------------------------

def test_cache_aware_sorts_each_block_before_merging_across_blocks():
    # Spy on merge_ranges: with block_size=4 and 16 items the first merges must all
    # stay inside one 4-item block; only afterwards may a merge cross a block edge.
    from lab3_cache_parallel import mergesorts

    calls = []
    real = mergesorts.merge_ranges

    def spy(values, scratch, start, middle, end):
        calls.append((start, end))
        return real(values, scratch, start, middle, end)

    mergesorts.merge_ranges = spy
    try:
        merge_sort_cache_aware(list(range(16, 0, -1)), block_size=4)
    finally:
        mergesorts.merge_ranges = real

    crosses = [start // 4 != (end - 1) // 4 for start, end in calls]
    first_cross = crosses.index(True)
    assert not any(crosses[:first_cross])
    assert all(crosses[first_cross:])  # once merging crosses blocks, it never goes back
    assert first_cross == 12  # 4 blocks x 3 merges each to sort 4 items


# --- reusing a process pool ---------------------------------------------------------

def test_processes_can_reuse_a_caller_supplied_pool():
    from concurrent.futures import ProcessPoolExecutor

    data = list(range(500, 0, -1))
    with ProcessPoolExecutor(max_workers=2) as pool:
        first = merge_sort_parallel_processes(data, workers=2, executor=pool)
        second = merge_sort_parallel_processes(data, workers=2, executor=pool)
    assert first == second == sorted(data)
