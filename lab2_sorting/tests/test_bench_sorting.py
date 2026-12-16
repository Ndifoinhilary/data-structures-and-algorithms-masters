import pytest

from lab2_sorting.bench_sorting import (
    ALGORITHMS,
    SHAPES,
    is_skipped,
    make_dataset,
    run_benchmarks,
)


# --- datasets -----------------------------------------------------------------

def test_sorted_dataset_is_ascending():
    assert make_dataset("sorted", 50) == list(range(50))


def test_reverse_dataset_is_descending():
    assert make_dataset("reverse", 50) == list(range(49, -1, -1))


def test_random_dataset_is_a_shuffled_permutation():
    data = make_dataset("random", 200)
    assert sorted(data) == list(range(200))
    assert data != list(range(200))


def test_random_dataset_is_reproducible_for_a_given_seed():
    assert make_dataset("random", 100, seed=7) == make_dataset("random", 100, seed=7)
    assert make_dataset("random", 100, seed=7) != make_dataset("random", 100, seed=8)


def test_unknown_shape_is_rejected():
    with pytest.raises(ValueError):
        make_dataset("zigzag", 10)


# --- which runs are too slow to attempt -----------------------------------------

@pytest.mark.parametrize("shape", ["sorted", "reverse"])
def test_first_pivot_quicksort_on_presorted_data_is_skipped_above_the_limit(shape):
    assert is_skipped("quick_first", shape, 100_000, quadratic_limit=10_000)


def test_first_pivot_quicksort_is_not_skipped_at_or_below_the_limit():
    assert not is_skipped("quick_first", "sorted", 10_000, quadratic_limit=10_000)


def test_first_pivot_quicksort_on_random_data_is_never_skipped():
    assert not is_skipped("quick_first", "random", 1_000_000, quadratic_limit=10_000)


@pytest.mark.parametrize("name", ["quick_middle", "quick_median_of_three",
                                  "merge_recursive", "merge_iterative", "heap_sort"])
def test_other_algorithms_are_never_skipped(name):
    for shape in SHAPES:
        assert not is_skipped(name, shape, 1_000_000, quadratic_limit=10_000)


# --- running ------------------------------------------------------------------

def test_run_benchmarks_returns_a_time_for_every_shape_algorithm_and_size():
    sizes = [10, 50]
    results = run_benchmarks(sizes=sizes, repeats=1, quadratic_limit=10**9)

    assert set(results) == set(SHAPES)
    for shape in SHAPES:
        assert set(results[shape]) == set(ALGORITHMS)
        for timings in results[shape].values():
            assert len(timings) == len(sizes)
            assert all(t is not None and t > 0 for t in timings)


def test_run_benchmarks_records_none_for_skipped_runs():
    results = run_benchmarks(sizes=[10, 50], repeats=1, quadratic_limit=20)

    first_sorted = results["sorted"]["quick_first"]
    assert first_sorted[0] is not None  # n=10 is under the limit
    assert first_sorted[1] is None  # n=50 is over it
    assert results["random"]["quick_first"][1] is not None  # random is fine


def test_run_benchmarks_refuses_to_time_a_sort_that_gives_wrong_answers():
    broken = {"broken": lambda a: list(a)}  # forgets to sort
    with pytest.raises(AssertionError):
        run_benchmarks(sizes=[10], repeats=1, algorithms=broken)
