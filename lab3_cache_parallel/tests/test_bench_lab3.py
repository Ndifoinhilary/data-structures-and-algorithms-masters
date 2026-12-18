import shutil

import pytest

from lab3_cache_parallel import bench_lab3 as bench

needs_gcc = pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc not installed")


# --- pure helpers ---------------------------------------------------------------------

def test_speedup_is_sequential_time_over_parallel_time():
    assert bench.speedup(10.0, 4.0) == 2.5
    assert bench.speedup(3.0, 6.0) == 0.5  # slower than sequential => below 1


def test_miss_rate_is_misses_over_accesses():
    assert bench.miss_rate({"accesses": 200, "hits": 150, "misses": 50}) == 0.25


def test_miss_rate_with_no_accesses_is_zero_not_a_crash():
    assert bench.miss_rate({"accesses": 0, "hits": 0, "misses": 0}) == 0.0


def test_sizes_that_fit_drops_sizes_that_would_not_fit_in_memory():
    sizes = [10_000, 1_000_000, 10_000_000]
    per_item = bench.BYTES_PER_ITEM_ESTIMATE
    assert bench.sizes_that_fit(sizes, available_bytes=10**12) == sizes
    assert bench.sizes_that_fit(sizes, available_bytes=2_000_000 * per_item) == [10_000, 1_000_000]
    assert bench.sizes_that_fit(sizes, available_bytes=0) == []


def test_best_run_is_the_whole_stats_dict_of_the_fastest_run():
    # Phases must come from the SAME run as the total, not be mixed across runs.
    runs = [
        {"total_seconds": 3.0, "sort_seconds": 2.0, "merge_seconds": 1.0},
        {"total_seconds": 1.5, "sort_seconds": 1.0, "merge_seconds": 0.5},
        {"total_seconds": 2.0, "sort_seconds": 0.5, "merge_seconds": 1.5},
    ]
    assert bench.best_run(runs) == runs[1]


def test_repeats_shrink_as_inputs_grow_but_never_below_one():
    assert bench.repeats_for(10_000) > bench.repeats_for(1_000_000) >= bench.repeats_for(10_000_000) >= 1


def test_load_average_is_reported_in_the_environment():
    assert "load_average_start" in bench.environment()


# --- experiments (tiny inputs; checks shape and sanity, not speed) ---------------------

def test_python_benchmark_times_every_variant_at_every_size():
    sizes = [200, 500]
    results = bench.run_python_benchmarks(sizes, repeats=1, workers=2, block_size=64)
    assert set(results) == {"standard", "cache_aware", "threads", "processes"}
    for timings in results.values():
        assert len(timings) == len(sizes) and all(t > 0 for t in timings)


def test_block_sweep_reports_each_block_size_and_the_standard_baseline():
    results = bench.run_block_sweep(item_count=2000, block_sizes=[1, 64, 4096], repeats=1)
    assert results["standard"] > 0
    assert set(results["blocks"]) == {1, 64, 4096}
    for stats in results["blocks"].values():
        assert stats["total_seconds"] > 0
        assert stats["block_sort_seconds"] >= 0 and stats["merge_seconds"] >= 0


def test_worker_sweep_reports_threads_and_processes_for_each_worker_count():
    results = bench.run_worker_sweep(item_count=2000, worker_counts=[1, 2], repeats=1)
    assert results["sequential"] > 0
    for kind in ("threads", "processes"):
        assert set(results[kind]) == {1, 2}
        for stats in results[kind].values():
            assert stats["total_seconds"] > 0
            assert stats["sort_seconds"] >= 0 and stats["merge_seconds"] >= 0


@needs_gcc
def test_native_timing_covers_standard_and_each_block_size():
    results = bench.run_native_timing(sizes=[1000, 5000], blocks=[1, 256], repeats=1)
    assert len(results["standard"]) == 2
    assert set(results["cache_aware"]) == {1, 256}
    assert all(len(v) == 2 for v in results["cache_aware"].values())


@needs_gcc
def test_cache_profile_returns_counters_for_every_level_and_configuration():
    results = bench.run_cache_profile(sizes=[2000], blocks=[1, 64])
    assert set(results) == {"standard", "cache_aware_B1", "cache_aware_B64"}
    for per_size in results.values():
        counters = per_size[2000]
        assert set(counters) == {"L1", "L2", "L3"}
        assert counters["L1"]["accesses"] > 0


# --- reporting: the printed summary and the saved graph ------------------------------------

@pytest.fixture(scope="module")
def tiny_results():
    """A complete (tiny) results dict, shaped exactly like the saved JSON."""
    import json

    sizes = [200, 400]
    results = {
        "sizes": sizes,
        "python": bench.run_python_benchmarks(sizes, repeats=1, workers=2, block_size=64),
        "block_sweep": bench.run_block_sweep(item_count=300, block_sizes=[1, 64], repeats=1),
        "worker_sweep": bench.run_worker_sweep(item_count=300, worker_counts=[1, 2], repeats=1),
    }
    if shutil.which("gcc"):
        results["native_timing"] = bench.run_native_timing(sizes, blocks=[1, 64], repeats=1)
        results["cache_profile"] = bench.run_cache_profile(sizes, blocks=[1, 64])
    return json.loads(json.dumps(results))  # int keys become strings, as in the real file


def test_print_summary_puts_each_section_header_on_its_own_line(tiny_results, capsys):
    bench.print_summary(tiny_results)
    lines = capsys.readouterr().out.splitlines()
    assert "=== Python: seconds to sort (random data) ===" in lines
    assert any(line.startswith("=== Worker sweep at n=300") for line in lines)
    assert any(line.startswith("workers") and "threads" in line and "processes" in line for line in lines)
    if "cache_profile" in tiny_results:
        assert "=== Simulated cache miss rates (misses / accesses at that level) ===" in lines


def test_print_summary_lists_every_variant_and_worker_count(tiny_results, capsys):
    bench.print_summary(tiny_results)
    printed = capsys.readouterr().out
    for variant_name in ("standard", "cache_aware", "threads", "processes"):
        assert variant_name in printed
    assert "x" in printed and "1 " in printed and "2 " in printed


def test_plot_results_writes_a_png(tiny_results, tmp_path):
    path = bench.plot_results(tiny_results, tmp_path / "plot.png")
    assert path.exists() and path.stat().st_size > 10_000


# --- re-running only the noisy sweeps ------------------------------------------------------

def test_rerun_sweeps_replaces_only_the_two_sweeps_and_records_how_it_was_done(tiny_results):
    saved = {**tiny_results, "marker": "keep me"}
    updated = bench.rerun_sweeps(
        saved, sweep_size=300, block_sizes=[1, 64], worker_counts=[1, 2], repeats=1
    )

    assert updated["marker"] == "keep me"
    assert updated["python"] == saved["python"]  # untouched
    assert set(updated["block_sweep"]["blocks"]) == {"1", "64"}
    assert set(updated["worker_sweep"]["threads"]) == {"1", "2"}
    note = updated["environment"]["sweeps_rerun"]
    assert note["repeats"] == 1 and "load_average_start" in note and "load_average_end" in note
    assert "environment" not in saved  # the caller's dict was not modified
