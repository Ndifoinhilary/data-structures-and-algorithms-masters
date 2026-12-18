import math

import pytest

from lab4_trees import bench_trees as bench
from lab4_trees.avl import AVLTree
from lab4_trees.red_black import BLACK, RED, RedBlackTree


# --- inputs ------------------------------------------------------------------------------

def test_ascending_and_descending_keys_are_ordered():
    assert bench.make_keys("ascending", 5) == [0, 1, 2, 3, 4]
    assert bench.make_keys("descending", 5) == [4, 3, 2, 1, 0]


def test_random_keys_are_a_reproducible_shuffle_of_the_same_numbers():
    keys = bench.make_keys("random", 200, seed=3)
    assert sorted(keys) == list(range(200)) and keys != list(range(200))
    assert keys == bench.make_keys("random", 200, seed=3)
    assert keys != bench.make_keys("random", 200, seed=4)


def test_unknown_insertion_order_is_rejected():
    with pytest.raises(ValueError):
        bench.make_keys("zigzag", 10)


# --- theoretical height bounds -----------------------------------------------------------

def test_avl_bound_matches_the_known_formula():
    assert bench.avl_height_bound(1_000) == pytest.approx(1.4405 * math.log2(1_002) - 0.3277)


def test_red_black_bound_matches_the_known_formula():
    assert bench.red_black_height_bound(1_000) == pytest.approx(2 * math.log2(1_001))


def test_avl_bound_is_tighter_than_red_black_bound_for_large_trees():
    assert bench.avl_height_bound(100_000) < bench.red_black_height_bound(100_000)


# --- measuring ---------------------------------------------------------------------------

@pytest.mark.parametrize("tree_class", [AVLTree, RedBlackTree])
def test_measure_tree_reports_height_rotations_and_timings(tree_class):
    keys = bench.make_keys("random", 500)
    measurement = bench.measure_tree(tree_class, keys, lookup_count=200, repeats=1)
    assert 1 <= measurement["height"] <= 30
    assert measurement["rotation_count"] >= 0
    assert measurement["build_seconds"] > 0
    assert measurement["search_seconds_per_lookup"] > 0


def test_measure_tree_validates_the_tree_it_measured():
    class BrokenTree(AVLTree):
        def insert(self, key):
            super().insert(key)
            self.root.height = 999  # corrupt it
            return True

    with pytest.raises(Exception):
        bench.measure_tree(BrokenTree, [3, 1, 2], lookup_count=3, repeats=1)


def test_run_comparison_covers_every_order_size_and_tree_kind():
    results = bench.run_comparison(sizes=[100, 400], orders=["random", "ascending"], lookup_count=50, repeats=1)
    assert set(results) == {"random", "ascending"}
    for per_size in results.values():
        assert set(per_size) == {100, 400}
        for by_kind in per_size.values():
            assert set(by_kind) == {"AVL", "Red-Black"}


def test_measured_heights_never_exceed_the_theoretical_bounds():
    results = bench.run_comparison(
        sizes=[1_000], orders=["random", "ascending", "descending"], lookup_count=100, repeats=1
    )
    for per_size in results.values():
        for item_count, by_kind in per_size.items():
            assert by_kind["AVL"]["height"] <= bench.avl_height_bound(item_count)
            assert by_kind["Red-Black"]["height"] <= bench.red_black_height_bound(item_count)


def test_red_black_trees_do_fewer_rotations_than_avl_on_random_input():
    results = bench.run_comparison(sizes=[5_000], orders=["random"], lookup_count=50, repeats=1)
    by_kind = results["random"][5_000]
    assert by_kind["Red-Black"]["rotation_count"] < by_kind["AVL"]["rotation_count"]


# --- drawing -----------------------------------------------------------------------------

def test_describing_an_avl_tree_gives_positions_edges_and_balance_labels():
    tree = AVLTree()
    for key in (2, 1, 3):
        tree.insert(key)
    drawing = bench.describe_avl(tree)
    by_key = {node["key"]: node for node in drawing["nodes"]}
    assert by_key[2]["depth"] == 0 and by_key[1]["depth"] == 1 and by_key[3]["depth"] == 1
    assert by_key[1]["x"] < by_key[2]["x"] < by_key[3]["x"]  # in-order left to right
    assert sorted(drawing["edges"]) == [(2, 1), (2, 3)]
    assert by_key[2]["label"].startswith("2") and "0" in by_key[2]["label"]  # balance factor 0


def test_describing_a_red_black_tree_includes_node_colors():
    tree = RedBlackTree()
    for key in (1, 2, 3):
        tree.insert(key)
    by_key = {node["key"]: node for node in bench.describe_red_black(tree)["nodes"]}
    assert by_key[2]["color"] == BLACK and by_key[1]["color"] == RED and by_key[3]["color"] == RED


def test_describing_an_empty_tree_gives_nothing_to_draw():
    assert bench.describe_avl(AVLTree()) == {"nodes": [], "edges": []}
    assert bench.describe_red_black(RedBlackTree()) == {"nodes": [], "edges": []}


def test_plots_are_written_as_png_files(tmp_path):
    results = bench.run_comparison(sizes=[50, 100], orders=["random", "ascending"], lookup_count=20, repeats=1)
    comparison = bench.plot_comparison(results, tmp_path / "comparison.png")
    trees = bench.draw_example_trees(tmp_path / "trees.png")
    assert comparison.stat().st_size > 5_000 and trees.stat().st_size > 5_000
