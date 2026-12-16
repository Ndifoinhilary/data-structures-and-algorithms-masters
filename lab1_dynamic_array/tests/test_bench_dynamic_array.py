from lab1_dynamic_array.bench_dynamic_array import OPERATIONS, run_benchmarks


def test_run_benchmarks_times_every_operation_for_every_size_and_implementation():
    sizes = [10, 50]
    results = run_benchmarks(sizes=sizes, repeats=3)

    assert set(results) == {"DynamicArray", "list"}
    for impl_results in results.values():
        assert set(impl_results) == set(OPERATIONS)
        for timings in impl_results.values():
            assert len(timings) == len(sizes)
            assert all(t > 0 for t in timings)


def test_benchmark_leaves_no_side_effects_on_container_size():
    # The undo step after each timed operation must restore the container,
    # otherwise later operations would be timed on a different-sized array.
    from lab1_dynamic_array.bench_dynamic_array import build_dynamic_array, time_operation

    arr = build_dynamic_array(100)
    time_operation(
        action=lambda: arr.insert(0, 0),
        undo=lambda: arr.delete(0),
        inner_reps=1,
        repeats=5,
    )
    assert len(arr) == 100
