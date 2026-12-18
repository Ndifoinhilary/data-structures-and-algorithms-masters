"""Lab 4, part 3: compare AVL and red-black trees.

Run from the project root:

    uv run python -m lab4_trees.bench_trees

Measures, after inserting 1,000 / 10,000 / 100,000 keys in random, ascending and
descending order: tree height, number of rotations, and search time. Saves the
numbers (JSON) and two pictures to lab4_trees/results/.
"""

import json
import math
import random
from pathlib import Path
from time import perf_counter

from lab4_trees.avl import AVLTree
from lab4_trees.red_black import BLACK, RedBlackTree

RESULTS_DIR = Path(__file__).parent / "results"
SIZES = [1_000, 10_000, 100_000]
ORDERS = ["random", "ascending", "descending"]
TREE_KINDS = {"AVL": AVLTree, "Red-Black": RedBlackTree}
LOOKUP_COUNT = 50_000
REPEATS = 5


def make_keys(order, item_count, seed=42):
    """The numbers 0..item_count-1, inserted in the given order."""
    if order == "ascending":
        return list(range(item_count))
    if order == "descending":
        return list(range(item_count - 1, -1, -1))
    if order == "random":
        keys = list(range(item_count))
        random.Random(seed).shuffle(keys)
        return keys
    raise ValueError(f"unknown insertion order {order!r}; choose from {ORDERS}")


def avl_height_bound(item_count):
    """Largest height an AVL tree of this many nodes can have (known worst case)."""
    return 1.4405 * math.log2(item_count + 2) - 0.3277


def red_black_height_bound(item_count):
    """Largest height a red-black tree of this many nodes can have."""
    return 2 * math.log2(item_count + 1)


def measure_tree(tree_class, keys, lookup_count=LOOKUP_COUNT, repeats=REPEATS, seed=7):
    """Build a tree from `keys`, validate it, and measure it."""
    build_times = []
    for _ in range(repeats):
        tree = tree_class()
        start_time = perf_counter()
        for key in keys:
            tree.insert(key)
        build_times.append(perf_counter() - start_time)
    tree.validate()  # never report numbers for a broken tree

    lookup_keys = random.Random(seed).choices(keys, k=lookup_count)
    search_times = []
    for _ in range(repeats):
        start_time = perf_counter()
        for key in lookup_keys:
            tree.search(key)
        search_times.append(perf_counter() - start_time)

    return {
        "height": tree.height,
        "rotation_count": tree.rotation_count,
        "color_flips": getattr(tree, "color_flips", None),
        "build_seconds": min(build_times),
        "search_seconds_per_lookup": min(search_times) / lookup_count,
    }


def run_comparison(sizes=SIZES, orders=ORDERS, lookup_count=LOOKUP_COUNT, repeats=REPEATS, progress=None):
    """Returns {order: {item_count: {"AVL": {...}, "Red-Black": {...}}}}."""
    results = {}
    for order in orders:
        results[order] = {}
        for item_count in sizes:
            keys = make_keys(order, item_count)
            results[order][item_count] = {
                kind: measure_tree(tree_class, keys, lookup_count, repeats)
                for kind, tree_class in TREE_KINDS.items()
            }
            if progress:
                progress(f"{order} n={item_count:,} done")
    return results


def print_table(results):
    print(f"{'order':<11}{'n':>9}  {'tree':<10}{'height':>7}{'bound':>7}{'rotations':>11}"
          f"{'build (s)':>11}{'search (us)':>13}")
    for order, per_size in results.items():
        for item_count, by_kind in per_size.items():
            for kind, measurement in by_kind.items():
                bound = (avl_height_bound if kind == "AVL" else red_black_height_bound)(int(item_count))
                print(f"{order:<11}{int(item_count):>9,}  {kind:<10}{measurement['height']:>7}{bound:>7.1f}"
                      f"{measurement['rotation_count']:>11,}{measurement['build_seconds']:>11.3f}"
                      f"{measurement['search_seconds_per_lookup'] * 1e6:>13.2f}")
        print()


# --- pictures ----------------------------------------------------------------------------

def _describe(root, children_of, is_empty, label_of, color_of=None):
    """Lay out a tree for drawing: x = in-order position, y = depth."""
    nodes, edges = [], []
    next_x = [0]  # a one-item list so the nested function can update it

    def visit(node, depth):
        if is_empty(node):
            return
        left_child, right_child = children_of(node)
        visit(left_child, depth + 1)
        entry = {"key": node.key, "x": next_x[0], "depth": depth, "label": label_of(node)}
        if color_of:
            entry["color"] = color_of(node)
        nodes.append(entry)
        next_x[0] += 1
        for child in (left_child, right_child):
            if not is_empty(child):
                edges.append((node.key, child.key))
        visit(right_child, depth + 1)

    visit(root, 0)
    return {"nodes": nodes, "edges": edges}


def describe_avl(tree):
    from lab4_trees.avl import balance_factor

    return _describe(
        tree.root,
        children_of=lambda node: (node.left, node.right),
        is_empty=lambda node: node is None,
        label_of=lambda node: f"{node.key}\nbf={balance_factor(node):+d}",
    )


def describe_red_black(tree):
    return _describe(
        tree.root,
        children_of=lambda node: (node.left, node.right),
        is_empty=lambda node: node is tree.nil,
        label_of=lambda node: str(node.key),
        color_of=lambda node: node.color,
    )


def _draw(axis, drawing, title, red_black):
    position_of = {node["key"]: (node["x"], -node["depth"]) for node in drawing["nodes"]}
    for parent_key, child_key in drawing["edges"]:
        (parent_x, parent_y), (child_x, child_y) = position_of[parent_key], position_of[child_key]
        axis.plot([parent_x, child_x], [parent_y, child_y], color="gray", zorder=1)
    for node in drawing["nodes"]:
        fill = ("black" if node["color"] == BLACK else "#d62728") if red_black else "#cfe2f3"
        axis.scatter([node["x"]], [-node["depth"]], s=700, color=fill, edgecolor="black", zorder=2)
        axis.text(node["x"], -node["depth"], node["label"], ha="center", va="center", zorder=3,
                  color="white" if red_black else "black", fontsize=8)
    axis.set_title(title)
    axis.axis("off")


def draw_example_trees(path):
    """Side-by-side pictures of both trees after inserting the same keys."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    examples = [("keys 0..14 inserted in ascending order", make_keys("ascending", 15)),
                ("15 keys inserted in random order", make_keys("random", 15, seed=5))]
    figure, panels = plt.subplots(2, 2, figsize=(16, 9))
    for row, (description, keys) in zip(panels, examples):
        avl, red_black = AVLTree(), RedBlackTree()
        for key in keys:
            avl.insert(key)
            red_black.insert(key)
        _draw(row[0], describe_avl(avl), f"AVL, {description}\n(height {avl.height}, "
              f"{avl.rotation_count} rotations; bf = balance factor)", red_black=False)
        _draw(row[1], describe_red_black(red_black), f"Red-Black, {description}\n(height "
              f"{red_black.height}, {red_black.rotation_count} rotations, {red_black.color_flips} colour flips)",
              red_black=True)
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=120)
    plt.close(figure)
    return path


def plot_comparison(results, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    orders = list(results)
    sizes = sorted(int(item_count) for item_count in results[orders[0]])
    figure, panels = plt.subplots(3, len(orders), figsize=(5.5 * len(orders), 12), squeeze=False)
    for column, order in enumerate(orders):
        # Sizes are ints in a fresh run but strings after a JSON round trip; accept both.
        per_size = {int(item_count): value for item_count, value in results[order].items()}

        def series(kind, field):
            return [per_size[item_count][kind][field] for item_count in sizes]

        height_panel, rotation_panel, search_panel = panels[0][column], panels[1][column], panels[2][column]
        for kind in TREE_KINDS:
            height_panel.plot(sizes, series(kind, "height"), marker="o", label=kind)
            rotation_panel.plot(sizes, series(kind, "rotation_count"), marker="o", label=kind)
            search_panel.plot(sizes, [seconds * 1e6 for seconds in series(kind, "search_seconds_per_lookup")],
                              marker="o", label=kind)
        height_panel.plot(sizes, [avl_height_bound(item_count) for item_count in sizes], "k:", label="AVL bound")
        height_panel.plot(sizes, [red_black_height_bound(item_count) for item_count in sizes], "k--",
                          label="red-black bound")
        height_panel.set(title=f"{order} insertions: height", ylabel="height (nodes on longest path)")
        rotation_panel.set(title="rotations performed", ylabel="rotations", yscale="log")
        search_panel.set(title="search time", ylabel="microseconds per lookup", xlabel="number of keys")
        for panel in (height_panel, rotation_panel, search_panel):
            panel.set_xscale("log")
            panel.grid(True, which="both", alpha=0.3)
            panel.legend(fontsize=8)
    figure.suptitle("Lab 4: AVL vs red-black tree", fontsize=14)
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=120)
    plt.close(figure)
    return path


def main():
    def progress(message):
        print("  " + message, flush=True)

    results = run_comparison(progress=progress)
    # JSON turns the integer sizes into strings; do the round trip so tables and plots see the same thing
    results = json.loads(json.dumps(results))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "lab4_results.json").write_text(json.dumps(results, indent=2))
    print_table(results)
    comparison = plot_comparison(results, RESULTS_DIR / "lab4_comparison.png")
    trees = draw_example_trees(RESULTS_DIR / "lab4_trees.png")
    print(f"Saved {comparison} and {trees}")


if __name__ == "__main__":
    main()
