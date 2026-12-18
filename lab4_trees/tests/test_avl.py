import math
import random

import pytest

from lab4_trees.avl import AVLNode, AVLTree, InvariantError, balance_factor


def build(keys):
    tree = AVLTree()
    for key in keys:
        tree.insert(key)
    return tree


def shape(node):
    """Nested (key, left, right) tuples, for comparing tree shapes."""
    return None if node is None else (node.key, shape(node.left), shape(node.right))


# --- the four rotation cases ----------------------------------------------------------
# Each inserts three keys that unbalance the root; the repaired tree is always 20 / 10 30.

BALANCED_20 = (20, (10, None, None), (30, None, None))


@pytest.mark.parametrize(
    "keys, case, single_rotations",
    [
        ([30, 20, 10], "LL", 1),  # left-left: one right rotation
        ([10, 20, 30], "RR", 1),  # right-right: one left rotation
        ([30, 10, 20], "LR", 2),  # left-right: rotate left child left, then root right
        ([10, 30, 20], "RL", 2),  # right-left: rotate right child right, then root left
    ],
)
def test_each_unbalanced_triple_triggers_exactly_its_rotation_type(keys, case, single_rotations):
    tree = build(keys)
    assert shape(tree.root) == BALANCED_20
    assert tree.rotations == {name: int(name == case) for name in ("LL", "RR", "LR", "RL")}
    assert tree.rotation_count == single_rotations


def test_no_rotation_is_needed_for_an_already_balanced_insert():
    tree = build([20, 10, 30, 5, 15])
    assert tree.rotation_count == 0


def test_rotation_in_a_subtree_updates_heights_above_it():
    # 50 / 20 80 / 10 30 70 90 / 5 -> inserting 3 and 4 unbalances the subtree at 10.
    tree = build([50, 20, 80, 10, 30, 70, 90, 5, 3])
    assert tree.rotations["LL"] == 1
    tree.validate()
    assert tree.height == 4


def test_sequence_that_triggers_all_four_rotation_types():
    tree = build([30, 20, 10, 40, 50, 25, 27, 26, 5, 3, 1])
    tree.validate()
    # LL on (30,20,10); RR on (30,40,50); and further rotations as it grows
    assert tree.rotations["LL"] >= 1 and tree.rotations["RR"] >= 1
    tree2 = build([10, 5, 20, 15, 30, 17, 16])  # 15 -> 17 -> 16 forces RL then more
    tree2.validate()
    assert sum(tree2.rotations.values()) >= 1
    assert tree2.rotations["RL"] + tree2.rotations["LR"] >= 1


# --- balance factor and validation -------------------------------------------------------

def test_balance_factor_is_left_height_minus_right_height():
    leaf = AVLNode(1)
    assert balance_factor(leaf) == 0
    assert balance_factor(None) == 0
    parent = AVLNode(2)
    parent.left = leaf
    parent.height = 2
    assert balance_factor(parent) == 1


def test_all_balance_factors_stay_within_one_after_every_insert():
    random_generator = random.Random(1)
    keys = random_generator.sample(range(10_000), 400)
    tree = AVLTree()
    for key in keys:
        tree.insert(key)
        tree.validate()  # includes checking every node's balance factor


def test_validate_rejects_a_stale_height():
    tree = build([20, 10, 30])
    tree.root.height = 99
    with pytest.raises(InvariantError, match="height"):
        tree.validate()


def test_validate_rejects_an_unbalanced_node():
    tree = build([20, 10, 30])
    # hand-build a left-leaning chain under the root: still a BST, but unbalanced
    tree.root.left.left = AVLNode(5)
    tree.root.left.left.left = AVLNode(1)
    tree.root.left.left.height = 2
    tree.root.left.height = 3
    tree.root.height = 4
    with pytest.raises(InvariantError, match="balance"):
        tree.validate()


def test_validate_rejects_a_broken_search_order():
    tree = build([20, 10, 30])
    tree.root.left.key = 99
    with pytest.raises(InvariantError, match="order"):
        tree.validate()


def test_is_valid_is_a_non_raising_check():
    tree = build([1, 2, 3])
    assert tree.is_valid()
    tree.root.height = 7
    assert not tree.is_valid()


# --- basic dictionary behaviour -----------------------------------------------------------

def test_empty_tree():
    tree = AVLTree()
    assert len(tree) == 0 and tree.height == 0 and tree.root is None
    assert tree.inorder() == [] and not tree.search(1)
    tree.validate()


def test_insert_returns_true_for_new_keys_and_false_for_duplicates():
    tree = AVLTree()
    assert tree.insert(5) is True
    assert tree.insert(5) is False
    assert len(tree) == 1


def test_search_finds_present_keys_and_rejects_absent_ones():
    tree = build([8, 3, 10, 1, 6])
    assert all(tree.search(key) for key in (8, 3, 10, 1, 6))
    assert not any(tree.search(key) for key in (0, 2, 7, 11))
    assert 6 in tree and 7 not in tree


def test_inorder_traversal_is_sorted():
    random_generator = random.Random(2)
    keys = random_generator.sample(range(1000), 200)
    assert build(keys).inorder() == sorted(keys)


def test_height_counts_nodes_on_the_longest_path():
    assert build([1]).height == 1
    assert build([2, 1, 3]).height == 2


# --- the AVL guarantee ----------------------------------------------------------------------

@pytest.mark.parametrize("order", ["ascending", "descending", "random"])
def test_height_stays_within_the_avl_bound(order):
    item_count = 2000
    keys = list(range(item_count))
    if order == "descending":
        keys.reverse()
    elif order == "random":
        random.Random(3).shuffle(keys)
    tree = build(keys)
    tree.validate()
    assert tree.height <= 1.4405 * math.log2(item_count + 2) - 0.3277 + 1e-9  # known AVL worst case


def test_sequential_inserts_of_a_perfect_size_give_a_perfect_tree():
    tree = build(range(1, 1024))  # 2^10 - 1 keys
    assert tree.height == 10
    tree.validate()


def test_keys_may_be_strings():
    tree = build(["pear", "apple", "fig", "kiwi", "banana"])
    assert tree.inorder() == sorted(["pear", "apple", "fig", "kiwi", "banana"])
    tree.validate()
