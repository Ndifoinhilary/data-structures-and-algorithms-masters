"""Lab 1 benchmark: our DynamicArray versus Python's built-in list.

Run it from the project root with:

    uv run python -m lab1_dynamic_array.bench_dynamic_array

It prints a table of timings and saves a graph to lab1_dynamic_array/results/.
"""

import statistics
from pathlib import Path
from time import perf_counter

from lab1_dynamic_array.dynamic_array import DynamicArray

DEFAULT_SIZES = [1_000, 10_000, 100_000]
DEFAULT_REPEATS = 15
OUTPUT_PNG = Path(__file__).parent / "results" / "lab1_dynamic_array.png"

# Each operation: (what it does, how to undo it, how many times to run it per
# timing sample). Undo puts the container back to its original size so every
# sample is measured on an array of the same length. Undo is NOT timed.
# "access" is so fast that one call is lost in timer noise, so we run it 1000
# times per sample and divide.
_ADAPTERS = {
    "DynamicArray": {
        "access": (lambda c: c[len(c) // 2], None, 1000),
        "search (missing)": (lambda c: c.search(-1), None, 1),
        "insert at front": (lambda c: c.insert(0, 0), lambda c: c.delete(0), 1),
        "insert at end": (lambda c: c.append(0), lambda c: c.delete(-1), 1),
        "delete at front": (lambda c: c.delete(0), lambda c: c.insert(0, 0), 1),
        "delete at end": (lambda c: c.delete(-1), lambda c: c.append(0), 1),
    },
    "list": {
        "access": (lambda c: c[len(c) // 2], None, 1000),
        "search (missing)": (lambda c: -1 in c, None, 1),
        "insert at front": (lambda c: c.insert(0, 0), lambda c: c.pop(0), 1),
        "insert at end": (lambda c: c.append(0), lambda c: c.pop(), 1),
        "delete at front": (lambda c: c.pop(0), lambda c: c.insert(0, 0), 1),
        "delete at end": (lambda c: c.pop(), lambda c: c.append(0), 1),
    },
}

# "append (amortized)" is special: it builds the whole container from empty by
# appending n items, then reports the average cost of ONE append. That average
# includes the occasional expensive resize, which is the whole point.
OPERATIONS = list(_ADAPTERS["DynamicArray"]) + ["append (amortized)"]


def build_dynamic_array(n):
    arr = DynamicArray()
    for i in range(n):
        arr.append(i)
    return arr


def build_list(n):
    return list(range(n))


_BUILDERS = {"DynamicArray": build_dynamic_array, "list": build_list}


def time_operation(action, undo, inner_reps, repeats):
    """Median seconds for ONE call of `action`, measured `repeats` times."""
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        for _ in range(inner_reps):
            action()
        elapsed = perf_counter() - start
        samples.append(elapsed / inner_reps)
        if undo is not None:
            undo()
    return statistics.median(samples)


def _time_amortized_append(build, n, repeats):
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        build(n)
        samples.append((perf_counter() - start) / n)
    return statistics.median(samples)


def run_benchmarks(sizes=DEFAULT_SIZES, repeats=DEFAULT_REPEATS):
    """Return {implementation: {operation: [seconds for each size]}}."""
    results = {
        impl: {op: [] for op in OPERATIONS} for impl in _ADAPTERS
    }
    for n in sizes:
        for impl, ops in _ADAPTERS.items():
            container = _BUILDERS[impl](n)
            for op, (action, undo, inner_reps) in ops.items():
                seconds = time_operation(
                    action=lambda: action(container),
                    undo=(lambda: undo(container)) if undo else None,
                    inner_reps=inner_reps,
                    repeats=repeats,
                )
                results[impl][op].append(seconds)
            results[impl]["append (amortized)"].append(
                _time_amortized_append(_BUILDERS[impl], n, max(3, repeats // 5))
            )
    return results


def print_table(results, sizes):
    header = f"{'operation':<22}{'size':>9}{'DynamicArray':>16}{'list':>14}{'ratio':>9}"
    print(header)
    print("-" * len(header))
    for op in OPERATIONS:
        for i, n in enumerate(sizes):
            ours = results["DynamicArray"][op][i]
            builtin = results["list"][op][i]
            print(
                f"{op:<22}{n:>9,}{ours * 1e6:>13.3f} us{builtin * 1e6:>11.3f} us"
                f"{ours / builtin:>8.1f}x"
            )
        print()


def plot_results(results, sizes, path=OUTPUT_PNG):
    import matplotlib

    matplotlib.use("Agg")  # draw to a file, no window needed
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 4, figsize=(18, 8))
    flat_axes = list(axes.flat)
    for ax, op in zip(flat_axes, OPERATIONS):
        for impl in results:
            ax.plot(sizes, [t * 1e6 for t in results[impl][op]], marker="o", label=impl)
        ax.set_title(op)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("number of items (n)")
        ax.set_ylabel("time per operation (microseconds)")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
    for ax in flat_axes[len(OPERATIONS):]:
        ax.set_visible(False)
    fig.suptitle("Lab 1: DynamicArray vs built-in list (log-log scale)")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main():
    print(f"Benchmarking sizes {DEFAULT_SIZES} ({DEFAULT_REPEATS} samples each)...\n")
    results = run_benchmarks()
    print_table(results, DEFAULT_SIZES)
    path = plot_results(results, DEFAULT_SIZES)
    print(f"Graph saved to {path}")


if __name__ == "__main__":
    main()
