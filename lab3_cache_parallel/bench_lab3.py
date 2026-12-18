"""Lab 3 benchmark: standard vs cache-aware vs parallel MergeSort.

Run from the project root:

    uv run python -m lab3_cache_parallel.bench_lab3            # full run (~15-25 min)
    uv run python -m lab3_cache_parallel.bench_lab3 --quick    # small smoke run

Five experiments, all saved to lab3_cache_parallel/results/:
  1. Python runtime vs input size           (standard / cache-aware / threads / processes)
  2. Python block-size sweep                (the cache-aware "tunable knob")
  3. Worker-count sweep and speedup         (threads vs processes)
  4. C port wall-clock time                 (real hardware effect of blocking)
  5. C port cache profile                   (simulated L1/L2/L3 hits and misses)
"""

import argparse
import copy
import json
import os
import platform
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from operator import eq
from pathlib import Path

from lab2_sorting.bench_sorting import make_dataset
from lab3_cache_parallel import native
from lab3_cache_parallel.mergesorts import DEFAULT_BLOCK_SIZE, merge_sort_cache_aware, merge_sort_standard
from lab3_cache_parallel.parallel import (
    sort_chunk,
    merge_sort_parallel_processes,
    merge_sort_parallel_threads,
)

RESULTS_DIR = Path(__file__).parent / "results"

SIZES = [10_000, 100_000, 1_000_000, 10_000_000]
# Python-level peak memory per input item, a deliberately generous estimate: the
# input list, its copy, the scratch list and the int objects themselves.
BYTES_PER_ITEM_ESTIMATE = 150
SWEEP_N = 1_000_000
BLOCK_SIZES = [1, 16, 128, 1024, 4096, 32_768, 262_144, 1_000_000]
WORKER_COUNTS = [1, 2, 4, 8]
NATIVE_BLOCKS = [1, 256, 2048, 8192, 65_536]
# 2048 ints = 8 KiB; block + scratch = 16 KiB, which fits the 32 KiB L1 data cache.
L1_SIZED_BLOCK = 2048
PROFILE_BLOCKS = [1, L1_SIZED_BLOCK, 32_768]
PROFILE_SIZES = [10_000, 100_000, 1_000_000]
PROFILE_BIG_SIZE = 10_000_000  # simulating this takes about a minute per configuration


# --- small pure helpers ----------------------------------------------------------------

def speedup(sequential_seconds, parallel_seconds):
    return sequential_seconds / parallel_seconds


def miss_rate(level):
    return level["misses"] / level["accesses"] if level["accesses"] else 0.0


def sizes_that_fit(sizes, available_bytes):
    return [item_count for item_count in sizes if item_count * BYTES_PER_ITEM_ESTIMATE <= available_bytes]


def available_memory_bytes():
    """Linux MemAvailable, or None if unknown."""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def best_run(runs):
    """The fastest run's whole stats dict (phases stay consistent with their total).

    We report the best of several runs, not the average: on a shared machine
    other programs only ever make a run slower, so the minimum is the
    least-disturbed measurement (this is also what Python's timeit docs advise).
    """
    return min(runs, key=lambda run: run["total_seconds"])


def repeats_for(item_count):
    return 5 if item_count <= 100_000 else 3 if item_count <= 1_000_000 else 2


def _is_sorted_permutation(result, item_count):
    """Our datasets are permutations of 0..item_count-1, so a correct result equals range(item_count)."""
    return len(result) == item_count and all(map(eq, result, range(item_count)))


def _measure(sort, data, repeats, **kwargs):
    """Run `sort` `repeats` times; check the answer; return the best run's stats dict."""
    runs = []
    for _ in range(repeats):
        stats = {}
        result = sort(data, stats=stats, **kwargs)
        assert _is_sorted_permutation(result, len(data)), f"{sort.__name__} gave a wrong answer"
        runs.append(stats)
        del result
    return best_run(runs)


# --- experiments -----------------------------------------------------------------------

def run_python_benchmarks(sizes, repeats=None, workers=4, block_size=DEFAULT_BLOCK_SIZE, progress=None):
    """Experiment 1. Returns {variant: [median seconds for each size]}."""
    results = {"standard": [], "cache_aware": [], "threads": [], "processes": []}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        list(pool.map(sort_chunk, [[2, 1]] * workers))  # warm up: start the workers now
        for item_count in sizes:
            data = make_dataset("random", item_count)
            repeat_count = repeats or repeats_for(item_count)
            variant_runners = {
                "standard": lambda: _measure(merge_sort_standard, data, repeat_count),
                "cache_aware": lambda: _measure(merge_sort_cache_aware, data, repeat_count, block_size=block_size),
                "threads": lambda: _measure(merge_sort_parallel_threads, data, repeat_count, workers=workers),
                "processes": lambda: _measure(
                    merge_sort_parallel_processes, data, repeat_count, workers=workers, executor=pool
                ),
            }
            for name, run in variant_runners.items():
                seconds = run()["total_seconds"]
                results[name].append(seconds)
                if progress:
                    progress(f"python n={item_count:,} {name}: {seconds:.3f}s")
            del data
    return results


def run_block_sweep(item_count, block_sizes, repeats=2, progress=None):
    """Experiment 2: how the cache-aware block size changes Python runtime."""
    data = make_dataset("random", item_count)
    results = {"n": item_count, "standard": _measure(merge_sort_standard, data, repeats)["total_seconds"], "blocks": {}}
    for block in block_sizes:
        results["blocks"][block] = _measure(merge_sort_cache_aware, data, repeats, block_size=block)
        if progress:
            progress(f"block sweep B={block:,}: {results['blocks'][block]['total_seconds']:.3f}s")
    return results


def run_worker_sweep(item_count, worker_counts, repeats=2, progress=None):
    """Experiment 3: threads vs processes as the number of workers grows."""
    data = make_dataset("random", item_count)
    results = {
        "n": item_count,
        "sequential": _measure(merge_sort_standard, data, repeats)["total_seconds"],
        "threads": {},
        "processes": {},
    }
    for worker_count in worker_counts:
        results["threads"][worker_count] = _measure(merge_sort_parallel_threads, data, repeats, workers=worker_count)
        with ProcessPoolExecutor(max_workers=worker_count) as pool:
            list(pool.map(sort_chunk, [[2, 1]] * worker_count))  # warm up
            results["processes"][worker_count] = _measure(
                merge_sort_parallel_processes, data, repeats, workers=worker_count, executor=pool
            )
        if progress:
            progress(
                f"workers={worker_count}: threads {results['threads'][worker_count]['total_seconds']:.3f}s, "
                f"processes {results['processes'][worker_count]['total_seconds']:.3f}s"
            )
    return results


def run_native_timing(sizes, blocks, repeats=5, progress=None):
    """Experiment 4: real wall-clock time of the C port."""
    native.build()

    def best(variant, item_count, block):
        return min(native.run_sort(variant, item_count, block)["seconds"] for _ in range(repeats))

    results = {"standard": [], "cache_aware": {block: [] for block in blocks}}
    for item_count in sizes:
        results["standard"].append(best("standard", item_count, 0))
        for block in blocks:
            results["cache_aware"][block].append(best("cache_aware", item_count, block))
        if progress:
            progress(f"native n={item_count:,} done")
    return results


def run_cache_profile(sizes, blocks, include_standard=True, progress=None):
    """Experiment 5: simulated cache counters. {config: {item_count: {"L1": {...}, "L2": ..., "L3": ...}}}"""
    native.build()
    configs = ({"standard": ("standard", 0)} if include_standard else {})
    configs.update({f"cache_aware_B{block}": ("cache_aware", block) for block in blocks})
    results = {name: {} for name in configs}
    for item_count in sizes:
        for name, (variant, block) in configs.items():
            simulation = native.run_sim(variant, item_count, block)
            assert simulation["sorted"], f"{name} n={item_count} sorted wrongly under simulation"
            results[name][item_count] = {level: simulation[level] for level in ("L1", "L2", "L3")}
            if progress:
                progress(f"cache sim n={item_count:,} {name}: L1 miss {miss_rate(simulation['L1']):.2%}")
    return results


def rerun_sweeps(saved_results, sweep_size, block_sizes, worker_counts, repeats, progress=None):
    """Re-run only the block-size and worker sweeps and return the updated results.

    These two experiments are the ones a busy machine distorts most (they compare
    many close timings, or need idle cores), so they can be repeated with more
    repeats without redoing the multi-minute size benchmarks.
    """
    updated = copy.deepcopy(saved_results)
    load_average_start = round(os.getloadavg()[0], 2)
    updated["block_sweep"] = run_block_sweep(sweep_size, block_sizes, repeats, progress)
    updated["worker_sweep"] = run_worker_sweep(sweep_size, worker_counts, repeats, progress)
    updated = json.loads(json.dumps(updated))  # int keys become strings, like a saved file
    updated.setdefault("environment", {})["sweeps_rerun"] = {
        "repeats": repeats,
        "load_average_start": load_average_start,
        "load_average_end": round(os.getloadavg()[0], 2),
    }
    return updated


# --- reporting ---------------------------------------------------------------------------

def environment():
    gcc = shutil.which("gcc")
    gcc_version = (
        subprocess.run([gcc, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
        if gcc else None
    )
    return {
        "python": sys.version.split()[0],
        "gil_enabled": getattr(sys, "_is_gil_enabled", lambda: True)(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "load_average_start": round(os.getloadavg()[0], 2),  # >~cpu_count => noisy timings
        "gcc": gcc_version,
        "cache_model": "L1d 32K 8-way, L2 256K 4-way, L3 8M 16-way, 64B lines, LRU (simulated)",
    }


def print_summary(results):
    sizes = results["sizes"]
    print("\n=== Python: seconds to sort (random data) ===")
    print(f"{'variant':<14}" + "".join(f"{item_count:>12,}" for item_count in sizes))
    for variant_name, timings in results["python"].items():
        print(f"{variant_name:<14}" + "".join(f"{seconds:>12.3f}" for seconds in timings))

    worker_sweep = results["worker_sweep"]
    sequential_seconds = worker_sweep["sequential"]
    print(
        f"\n=== Worker sweep at n={worker_sweep['n']:,}: speedup vs sequential "
        f"({sequential_seconds:.2f}s) ==="
    )
    print(f"{'workers':<9}{'threads':>10}{'processes':>12}{'proc sort':>12}{'proc merge':>12}")
    for worker_count in worker_sweep["threads"]:
        thread_stats = worker_sweep["threads"][worker_count]
        process_stats = worker_sweep["processes"][worker_count]
        print(
            f"{worker_count:<9}{speedup(sequential_seconds, thread_stats['total_seconds']):>9.2f}x"
            f"{speedup(sequential_seconds, process_stats['total_seconds']):>11.2f}x"
            f"{process_stats['sort_seconds']:>11.2f}s{process_stats['merge_seconds']:>11.2f}s"
        )

    if "cache_profile" in results:
        print("\n=== Simulated cache miss rates (misses / accesses at that level) ===")
        print(f"{'config':<22}{'n':>12}{'L1':>9}{'L2':>9}{'L3':>9}{'L3 misses':>14}")
        for config_name, per_size in results["cache_profile"].items():
            for item_count, levels in sorted(per_size.items(), key=lambda entry: int(entry[0])):
                print(
                    f"{config_name:<22}{int(item_count):>12,}"
                    f"{miss_rate(levels['L1']):>9.1%}{miss_rate(levels['L2']):>9.1%}"
                    f"{miss_rate(levels['L3']):>9.1%}{levels['L3']['misses']:>14,}"
                )


def _block_size_of(config_name):
    """'cache_aware_B2048' -> 2048"""
    return int(config_name.split("B")[1])


def plot_results(results, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, panels = plt.subplots(2, 3, figsize=(19, 10))
    sizes = results["sizes"]

    # 1. Python runtime vs input size
    panel = panels[0][0]
    for variant_name, timings in results["python"].items():
        panel.plot(sizes, timings, marker="o", label=variant_name)
    panel.set(title="Python: runtime vs size (random data)", xlabel="n", ylabel="seconds",
              xscale="log", yscale="log")

    # 2. block-size sweep (Python)
    panel = panels[0][1]
    block_sweep = results["block_sweep"]
    block_sizes = sorted(int(block_size) for block_size in block_sweep["blocks"])
    panel.plot(block_sizes,
               [block_sweep["blocks"][str(block_size)]["total_seconds"] for block_size in block_sizes],
               marker="o", label="cache-aware")
    panel.axhline(block_sweep["standard"], color="gray", linestyle="--", label="standard")
    panel.set(title=f"Python: block-size sweep (n={block_sweep['n']:,})",
              xlabel="block size (items)", ylabel="seconds", xscale="log")

    # 3. speedup vs number of workers
    panel = panels[0][2]
    worker_sweep = results["worker_sweep"]
    worker_counts = sorted(int(count) for count in worker_sweep["threads"])
    for kind in ("threads", "processes"):
        panel.plot(
            worker_counts,
            [speedup(worker_sweep["sequential"], worker_sweep[kind][str(count)]["total_seconds"])
             for count in worker_counts],
            marker="o", label=kind)
    panel.plot(worker_counts, worker_counts, color="gray", linestyle=":", label="ideal")
    panel.axhline(1, color="black", linewidth=0.6)
    panel.set(title=f"Speedup vs workers (n={worker_sweep['n']:,}, baseline = sequential)",
              xlabel="workers", ylabel="speedup (x)")

    # 4. C port wall-clock time
    if "native_timing" in results:
        panel = panels[1][0]
        native_timing = results["native_timing"]
        panel.plot(sizes, native_timing["standard"], marker="o", label="standard")
        for block_size, timings in native_timing["cache_aware"].items():
            panel.plot(sizes, timings, marker="o", label=f"cache-aware B={int(block_size):,}")
        panel.set(title="C port: wall-clock time (real hardware)", xlabel="n", ylabel="seconds",
                  xscale="log", yscale="log")

    if "cache_profile" in results:
        profile = results["cache_profile"]
        biggest_size = max(int(item_count) for per_size in profile.values() for item_count in per_size)

        # 5. miss rate per level at the largest simulated size
        panel = panels[1][1]
        configs_at_biggest = [name for name in profile if str(biggest_size) in profile[name]]
        bar_width = 0.8 / len(configs_at_biggest)
        level_names = ("L1", "L2", "L3")
        for config_index, config_name in enumerate(configs_at_biggest):
            levels = profile[config_name][str(biggest_size)]
            bar_positions = [level_index + config_index * bar_width for level_index in range(3)]
            panel.bar(bar_positions, [miss_rate(levels[level]) * 100 for level in level_names],
                      bar_width, label=config_name)
        panel.set_xticks([level_index + 0.4 - bar_width / 2 for level_index in range(3)],
                         list(level_names))
        panel.set(title=f"Simulated miss rate per level (n={biggest_size:,})",
                  ylabel="% of accesses that miss")

        # 6. misses vs block size (at 1M items if simulated, otherwise at the largest size)
        panel = panels[1][2]
        sweep_size = str(SWEEP_N) if str(SWEEP_N) in profile["standard"] else str(biggest_size)
        cache_aware_configs = sorted(
            (name for name in profile if name.startswith("cache_aware_B")), key=_block_size_of)
        for level in level_names:
            panel.plot([_block_size_of(name) for name in cache_aware_configs],
                       [profile[name][sweep_size][level]["misses"] for name in cache_aware_configs],
                       marker="o", label=f"{level} misses")
        panel.set(title=f"Simulated misses vs block size (n={int(sweep_size):,})",
                  xlabel="block size (items)", ylabel="misses", xscale="log", yscale="log")

    for panel in panels.flat:
        panel.grid(True, which="both", alpha=0.3)
        if panel.get_legend_handles_labels()[0]:
            panel.legend(fontsize=8)
    figure.suptitle("Lab 3: standard vs cache-aware vs parallel MergeSort", fontsize=14)
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=120)
    plt.close(figure)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="small sizes only (smoke run)")
    parser.add_argument("--max-size", type=int, default=SIZES[-1], help="largest n to benchmark")
    parser.add_argument("--no-native", action="store_true", help="skip the C experiments")
    parser.add_argument("--sweeps-only", action="store_true",
                        help="re-run only the block-size and worker sweeps and merge them into the saved results")
    parser.add_argument("--sweep-repeats", type=int, default=2,
                        help="repeats per configuration for the sweeps (best run is kept)")
    args = parser.parse_args(argv)

    if args.sweeps_only:
        saved_path = RESULTS_DIR / "lab3_results.json"
        results = rerun_sweeps(
            json.loads(saved_path.read_text()), SWEEP_N, BLOCK_SIZES, WORKER_COUNTS,
            args.sweep_repeats, progress=lambda message: print("  " + message, flush=True),
        )
        saved_path.write_text(json.dumps(results, indent=2))
        print_summary(results)
        print(f"\nSaved {saved_path} and {plot_results(results, RESULTS_DIR / 'lab3_benchmark.png')}")
        return

    sizes = [item_count for item_count in SIZES if item_count <= (100_000 if args.quick else args.max_size)]
    available = available_memory_bytes()
    if available is not None:
        fitting = sizes_that_fit(sizes, available)
        if fitting != sizes:
            print(f"Only {available / 2**30:.1f} GiB free: dropping sizes {sorted(set(sizes) - set(fitting))}")
        sizes = fitting
    sweep_n = min(SWEEP_N, sizes[-1])

    def progress(msg):
        print("  " + msg, flush=True)

    print(f"Sizes: {sizes}")
    results = {"environment": environment(), "sizes": sizes}
    results["python"] = run_python_benchmarks(sizes, progress=progress)
    results["block_sweep"] = run_block_sweep(sweep_n, BLOCK_SIZES, progress=progress)
    results["worker_sweep"] = run_worker_sweep(sweep_n, WORKER_COUNTS, progress=progress)

    if not args.no_native and shutil.which("gcc"):
        results["native_timing"] = run_native_timing(sizes, NATIVE_BLOCKS, progress=progress)
        profile_sizes = [item_count for item_count in PROFILE_SIZES if item_count <= sizes[-1]]
        profile = run_cache_profile(profile_sizes, PROFILE_BLOCKS, progress=progress)
        if sizes[-1] >= PROFILE_BIG_SIZE:
            big = run_cache_profile([PROFILE_BIG_SIZE], [L1_SIZED_BLOCK], progress=progress)
            for name, per_size in big.items():
                profile.setdefault(name, {}).update(per_size)
        results["cache_profile"] = profile
    elif not args.no_native:
        print("gcc not found: skipping the C experiments")

    # JSON turns dict keys into strings; round-trip so the plot/summary see what a reader sees.
    results["environment"]["load_average_end"] = round(os.getloadavg()[0], 2)
    results = json.loads(json.dumps(results))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "lab3_results.json").write_text(json.dumps(results, indent=2))
    print_summary(results)
    png = plot_results(results, RESULTS_DIR / "lab3_benchmark.png")
    print(f"\nSaved {RESULTS_DIR / 'lab3_results.json'} and {png}")


if __name__ == "__main__":
    main()
