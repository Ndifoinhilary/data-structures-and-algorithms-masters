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
        "access": (lambda container: container[len(container) // 2], None, 1000),
        "search (missing)": (lambda container: container.search(-1), None, 1),
        "insert at front": (lambda container: container.insert(0, 0), lambda container: container.delete(0), 1),
        "insert at end": (lambda container: container.append(0), lambda container: container.delete(-1), 1),
        "delete at front": (lambda container: container.delete(0), lambda container: container.insert(0, 0), 1),
        "delete at end": (lambda container: container.delete(-1), lambda container: container.append(0), 1),
    },
    "list": {
        "access": (lambda container: container[len(container) // 2], None, 1000),
        "search (missing)": (lambda container: -1 in container, None, 1),
        "insert at front": (lambda container: container.insert(0, 0), lambda container: container.pop(0), 1),
        "insert at end": (lambda container: container.append(0), lambda container: container.pop(), 1),
        "delete at front": (lambda container: container.pop(0), lambda container: container.insert(0, 0), 1),
        "delete at end": (lambda container: container.pop(), lambda container: container.append(0), 1),
    },
}

# "append (amortized)" is special: it builds the whole container from empty by
# appending n items, then reports the average cost of ONE append. That average
# includes the occasional expensive resize, which is the whole point.
OPERATIONS = list(_ADAPTERS["DynamicArray"]) + ["append (amortized)"]


def build_dynamic_array(item_count):
    array = DynamicArray()
    for value in range(item_count):
        array.append(value)
    return array


def build_list(item_count):
    return list(range(item_count))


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


def _time_amortized_append(build, item_count, repeats):
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        build(item_count)
        samples.append((perf_counter() - start) / item_count)
    return statistics.median(samples)


def run_benchmarks(sizes=DEFAULT_SIZES, repeats=DEFAULT_REPEATS):
    """Return {implementation: {operation: [seconds for each size]}}."""
    results = {
        implementation: {operation_name: [] for operation_name in OPERATIONS} for implementation in _ADAPTERS
    }
    for item_count in sizes:
        for implementation, operations in _ADAPTERS.items():
            container = _BUILDERS[implementation](item_count)
            for operation_name, (action, undo, inner_reps) in operations.items():
                seconds = time_operation(
                    action=lambda: action(container),
                    undo=(lambda: undo(container)) if undo else None,
                    inner_reps=inner_reps,
                    repeats=repeats,
                )
                results[implementation][operation_name].append(seconds)
            results[implementation]["append (amortized)"].append(
                _time_amortized_append(_BUILDERS[implementation], item_count, max(3, repeats // 5))
            )
    return results


def print_table(results, sizes):
    header = f"{'operation':<22}{'size':>9}{'DynamicArray':>16}{'list':>14}{'ratio':>9}"
    print(header)
    print("-" * len(header))
    for operation_name in OPERATIONS:
        for size_index, item_count in enumerate(sizes):
            ours = results["DynamicArray"][operation_name][size_index]
            builtin = results["list"][operation_name][size_index]
            print(
                f"{operation_name:<22}{item_count:>9,}{ours * 1e6:>13.3f} us{builtin * 1e6:>11.3f} us"
                f"{ours / builtin:>8.1f}x"
            )
        print()


def plot_results(results, sizes, path=OUTPUT_PNG):
    import matplotlib

    matplotlib.use("Agg")  # draw to a file, no window needed
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 4, figsize=(18, 8))
    flat_axes = list(axes.flat)
    for axis, operation_name in zip(flat_axes, OPERATIONS):
        for implementation in results:
            axis.plot(sizes, [t * 1e6 for t in results[implementation][operation_name]], marker="o", label=implementation)
        axis.set_title(operation_name)
        axis.set_xscale("log")
        axis.set_yscale("log")
        axis.set_xlabel("number of items (n)")
        axis.set_ylabel("time per operation (microseconds)")
        axis.grid(True, which="both", alpha=0.3)
        axis.legend()
    for axis in flat_axes[len(OPERATIONS):]:
        axis.set_visible(False)
    figure.suptitle("Lab 1: DynamicArray vs built-in list (log-log scale)")
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=130)
    plt.close(figure)
    return path


def main():
    print(f"Benchmarking sizes {DEFAULT_SIZES} ({DEFAULT_REPEATS} samples each)...\n")
    results = run_benchmarks()
    print_table(results, DEFAULT_SIZES)
    path = plot_results(results, DEFAULT_SIZES)
    print(f"Graph saved to {path}")


if __name__ == "__main__":
    main()
