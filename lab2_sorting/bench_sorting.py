"""Lab 2 benchmark: QuickSort (3 pivots), MergeSort (2 ways), HeapSort.

Run it from the project root with:

    uv run python -m lab2_sorting.bench_sorting

It prints a table per data shape, saves the raw numbers as JSON and saves a
graph, both in lab2_sorting/results/. Expect it to take a few minutes: sorting a
million items in pure Python is slow, and HeapSort is the slowest.
"""

import json
import random
import statistics
from pathlib import Path
from time import perf_counter

from lab2_sorting.sorting import (
    heap_sort,
    merge_sort_iterative,
    merge_sort_recursive,
    quicksort,
)

SIZES = [1_000, 10_000, 100_000, 1_000_000]
SHAPES = ["random", "sorted", "reverse"]

# QuickSort with a first-element pivot on already-ordered data is O(n^2): at
# 100K items that's ~5 billion steps, hours in pure Python. We run those cases
# only up to this size and record "skipped" above it.
QUADRATIC_LIMIT = 10_000

OUTPUT_DIR = Path(__file__).parent / "results"

ALGORITHMS = {
    "quick_first": lambda a: quicksort(a, pivot="first"),
    "quick_middle": lambda a: quicksort(a, pivot="middle"),
    "quick_median_of_three": lambda a: quicksort(a, pivot="median_of_three"),
    "merge_recursive": merge_sort_recursive,
    "merge_iterative": merge_sort_iterative,
    "heap_sort": heap_sort,
    # Python's own sort, written in C. Not part of the lab: it's a yardstick.
    "builtin_sorted": sorted,
}


def make_dataset(shape, n, seed=42):
    """A list holding exactly the numbers 0..n-1, arranged by `shape`."""
    if shape == "sorted":
        return list(range(n))
    if shape == "reverse":
        return list(range(n - 1, -1, -1))
    if shape == "random":
        return random.Random(seed).sample(range(n), n)  # a shuffle of 0..n-1
    raise ValueError(f"unknown shape {shape!r}; choose from {SHAPES}")


def is_skipped(name, shape, n, quadratic_limit=QUADRATIC_LIMIT):
    """True for runs that would take hours (the O(n^2) worst case)."""
    return name == "quick_first" and shape in ("sorted", "reverse") and n > quadratic_limit


def repeats_for_size(n):
    """Fewer repeats for big inputs: one 1M-item run is already slow."""
    if n <= 10_000:
        return 3
    if n <= 100_000:
        return 2
    return 1


def _time_sort(sort, data, repeats):
    """Median seconds to sort `data`, and the last result (to check it)."""
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        result = sort(data)
        samples.append(perf_counter() - start)
    return statistics.median(samples), result


def run_benchmarks(
    sizes=SIZES,
    shapes=SHAPES,
    repeats=None,
    quadratic_limit=QUADRATIC_LIMIT,
    algorithms=ALGORITHMS,
    progress=None,
):
    """Return {shape: {algorithm: [seconds or None for each size]}}.

    None means the run was skipped as too slow. Every sorted result is checked
    for correctness, so we never publish a time for a broken sort.
    """
    results = {shape: {name: [] for name in algorithms} for shape in shapes}
    for shape in shapes:
        for n in sizes:
            data = make_dataset(shape, n)
            expected = list(range(n))  # every dataset is a permutation of 0..n-1
            for name, sort in algorithms.items():
                if is_skipped(name, shape, n, quadratic_limit):
                    seconds = None
                else:
                    seconds, result = _time_sort(
                        sort, data, repeats or repeats_for_size(n)
                    )
                    assert result == expected, f"{name} sorted {shape} n={n} wrongly"
                results[shape][name].append(seconds)
                if progress:
                    progress(shape, name, n, seconds)
    return results


def _format_seconds(seconds):
    return "skipped" if seconds is None else f"{seconds:.4f}"


def print_tables(results, sizes):
    for shape, by_algorithm in results.items():
        print(f"\n=== {shape} data (seconds) ===")
        print(f"{'algorithm':<24}" + "".join(f"{n:>12,}" for n in sizes))
        for name, timings in by_algorithm.items():
            print(f"{name:<24}" + "".join(f"{_format_seconds(t):>12}" for t in timings))


def save_json(results, sizes, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"sizes": sizes, "results": results}, indent=2))
    return path


def plot_results(results, sizes, path):
    import matplotlib

    matplotlib.use("Agg")  # draw to a file, no window needed
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(results), figsize=(6.5 * len(results), 5.5))
    if len(results) == 1:
        axes = [axes]
    names = list(next(iter(results.values())))
    colors = {name: plt.get_cmap("tab10")(i) for i, name in enumerate(names)}
    for ax, (shape, by_algorithm) in zip(axes, results.items()):
        for name, timings in by_algorithm.items():
            points = [(n, t) for n, t in zip(sizes, timings) if t is not None]
            if not points:
                continue
            xs, ys = zip(*points)
            ax.plot(
                xs, ys, marker="o", color=colors[name], label=name,
                linestyle="--" if name == "builtin_sorted" else "-",
            )
        ax.set_title(f"{shape} data")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("number of items (n)")
        ax.set_ylabel("time to sort (seconds)")
        ax.grid(True, which="both", alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.suptitle(
        "Lab 2: sorting runtime vs input size (log-log). "
        f"quick_first on sorted/reverse data stops at n={QUADRATIC_LIMIT:,} (O(n^2))."
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main():
    print(f"Benchmarking sizes {SIZES} on shapes {SHAPES}. This takes a few minutes.\n")

    def progress(shape, name, n, seconds):
        print(f"  {shape:<8} n={n:>9,}  {name:<22} {_format_seconds(seconds)}", flush=True)

    results = run_benchmarks(progress=progress)
    print_tables(results, SIZES)
    json_path = save_json(results, SIZES, OUTPUT_DIR / "lab2_results.json")
    png_path = plot_results(results, SIZES, OUTPUT_DIR / "lab2_sorting.png")
    print(f"\nSaved {json_path} and {png_path}")


if __name__ == "__main__":
    main()
