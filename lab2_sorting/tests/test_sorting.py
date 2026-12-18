import random

import pytest

from lab2_sorting.sorting import (
    heap_sort,
    heapify,
    merge_sort_iterative,
    merge_sort_recursive,
    quicksort,
)

ALGORITHMS = {
    "quick_first": lambda a: quicksort(a, pivot="first"),
    "quick_middle": lambda a: quicksort(a, pivot="middle"),
    "quick_median_of_three": lambda a: quicksort(a, pivot="median_of_three"),
    "merge_recursive": merge_sort_recursive,
    "merge_iterative": merge_sort_iterative,
    "heap_sort": heap_sort,
}

sort_algorithms = pytest.mark.parametrize(
    "sort", ALGORITHMS.values(), ids=ALGORITHMS.keys()
)

SMALL_CASES = {
    "empty": [],
    "single": [42],
    "two_in_order": [1, 2],
    "two_swapped": [2, 1],
    "already_sorted": [1, 2, 3, 4, 5, 6, 7],
    "reverse_sorted": [7, 6, 5, 4, 3, 2, 1],
    "with_duplicates": [3, 1, 3, 2, 1, 2, 3],
    "all_equal": [5, 5, 5, 5, 5],
    "negatives": [-3, 10, -50, 0, 7, -3],
    "floats": [2.5, -1.5, 3.25, 0.0],
    "strings": ["pear", "apple", "fig", "banana"],
    "odd_length": [9, 4, 7, 1, 8],
}


@sort_algorithms
@pytest.mark.parametrize("data", SMALL_CASES.values(), ids=SMALL_CASES.keys())
def test_sorts_small_cases_like_builtin_sorted(sort, data):
    assert sort(data) == sorted(data)


@sort_algorithms
def test_sorts_many_random_lists_like_builtin_sorted(sort):
    rng = random.Random(1234)
    for _ in range(200):
        size = rng.randint(0, 60)
        data = [rng.randint(-20, 20) for _ in range(size)]  # many duplicates
        assert sort(data) == sorted(data), data


@sort_algorithms
def test_does_not_modify_the_input_list(sort):
    data = [5, 2, 9, 1, 5, 6]
    original = list(data)
    sort(data)
    assert data == original


@sort_algorithms
def test_returns_a_new_list_object(sort):
    data = [1, 2, 3]
    assert sort(data) is not data


# --- QuickSort specifics ------------------------------------------------------

def test_quicksort_default_pivot_works():
    assert quicksort([3, 1, 2]) == [1, 2, 3]


def test_quicksort_rejects_unknown_pivot_strategy():
    with pytest.raises(ValueError):
        quicksort([3, 1, 2], pivot="random")


@pytest.mark.parametrize("pivot", ["first", "middle", "median_of_three"])
@pytest.mark.parametrize("shape", ["sorted", "reverse"])
def test_quicksort_survives_input_deeper_than_python_recursion_limit(pivot, shape):
    # 3000 > Python's default recursion limit (1000). With first-element pivot
    # on sorted data, a recursive QuickSort would nest ~3000 calls deep and
    # crash. Ours uses an explicit stack, so it must just work (slowly).
    data = list(range(3000))
    if shape == "reverse":
        data.reverse()
    assert quicksort(data, pivot=pivot) == sorted(data)


def test_quicksort_handles_all_equal_values_quickly():
    # Hoare-style partitioning splits equal values evenly; a naive partition
    # would go quadratic here. 20,000 equal items must finish promptly.
    data = [7] * 20_000
    assert quicksort(data, pivot="median_of_three") == data


# --- MergeSort specifics ------------------------------------------------------

def test_merge_sorts_are_stable():
    class Item:
        def __init__(self, key, tag):
            self.key, self.tag = key, tag

        def __lt__(self, other):
            return self.key < other.key

        def __le__(self, other):
            return self.key <= other.key

        def __gt__(self, other):
            return self.key > other.key

        def __ge__(self, other):
            return self.key >= other.key

    items = [Item(1, "a"), Item(0, "b"), Item(1, "c"), Item(0, "d"), Item(1, "e")]
    for sort in (merge_sort_recursive, merge_sort_iterative):
        result = sort(items)
        assert [(i.key, i.tag) for i in result] == [
            (0, "b"), (0, "d"), (1, "a"), (1, "c"), (1, "e"),
        ]


def test_iterative_merge_sort_works_on_non_power_of_two_length():
    data = list(range(37, 0, -1))
    assert merge_sort_iterative(data) == sorted(data)


# --- HeapSort / heapify -------------------------------------------------------

def test_heapify_sinks_a_small_root_to_restore_max_heap():
    # Both subtrees below the root are already valid max-heaps; only the root
    # (1) is out of place.
    heap = [1, 9, 8, 7, 6, 5, 4]
    heapify(heap, len(heap), 0)
    assert heap == [9, 7, 8, 1, 6, 5, 4]


def test_heapify_leaves_a_valid_heap_unchanged():
    heap = [9, 7, 8, 1, 6, 5, 4]
    heapify(heap, len(heap), 0)
    assert heap == [9, 7, 8, 1, 6, 5, 4]


def test_heapify_respects_heap_size_and_ignores_items_beyond_it():
    # Only the first 3 items count as the heap; 100 sits outside it and must
    # not be pulled in.
    data = [1, 5, 4, 100]
    heapify(data, 3, 0)
    assert data == [5, 1, 4, 100]


# --- Pivot strategies pick the index they promise -------------------------------
# A wrong pivot still gives a correctly sorted list (just slower), so the
# sorting tests above can't notice. These pin down the choice itself.

from itertools import permutations  # noqa: E402

from lab2_sorting.sorting import (  # noqa: E402
    _pivot_first,
    _pivot_median_of_three,
    _pivot_middle,
)


def test_pivot_first_picks_the_low_index():
    assert _pivot_first([9, 8, 7, 6, 5], 1, 4) == 1


def test_pivot_middle_picks_the_middle_index_of_the_range():
    assert _pivot_middle([0] * 10, 0, 8) == 4
    assert _pivot_middle([0] * 10, 2, 5) == 3


@pytest.mark.parametrize("values", list(permutations([10, 20, 30])))
def test_median_of_three_picks_the_index_holding_the_median_value(values):
    # Range 0..2 so the three candidates are the first, middle and last items.
    index = _pivot_median_of_three(list(values), 0, 2)
    assert values[index] == 20


def test_median_of_three_looks_at_first_middle_and_last_of_the_range():
    a = [99, 99, 3, 99, 1, 99, 2, 99, 99]  # range 2..6: first=3, mid=1, last=2
    index = _pivot_median_of_three(a, 2, 6)
    assert a[index] == 2


# --- merge_ranges is public: other labs build on it -----------------------------

def test_merge_ranges_merges_two_adjacent_sorted_runs_in_place():
    from lab2_sorting.sorting import merge_ranges

    a = [9, 1, 4, 8, 2, 3, 7, 0]  # runs a[1:4] = [1,4,8] and a[4:7] = [2,3,7]
    merge_ranges(a, [None] * len(a), 1, 4, 7)
    assert a == [9, 1, 2, 3, 4, 7, 8, 0]  # only a[1:7] touched
