import math
import random

import pytest

from lab4_trees.red_black import BLACK, RED, InvariantError, RedBlackTree


def build(keys):
    tree = RedBlackTree()
    for key in keys:
        tree.insert(key)
    return tree


# --- the five properties, each checked on its own ---------------------------------------
# 1. every node is red or black      2. the root is black    3. every leaf (NIL) is black
# 4. a red node has two black children
# 5. every path from a node down to a leaf holds the same number of black nodes

ALL_OK = {"1_colors": True, "2_root_black": True, "3_leaves_black": True,
          "4_no_red_red": True, "5_black_height": True}


def test_a_freshly_built_tree_satisfies_all_five_properties():
    assert build(range(1, 16)).check_properties() == ALL_OK


def test_empty_tree_satisfies_all_properties():
    assert RedBlackTree().check_properties() == ALL_OK


def test_property_1_detects_a_node_with_an_invalid_color():
    tree = build(range(1, 8))
    tree.root.left.color = "green"
    properties = tree.check_properties()
    assert properties["1_colors"] is False


def test_property_2_detects_a_red_root():
    tree = build([10, 5, 15, 1])  # root 10 black, its children 5 and 15 black, 1 red
    tree.root.color = RED  # the red root's children are black, so only property 2 breaks
    properties = tree.check_properties()
    assert properties["2_root_black"] is False
    assert properties["1_colors"] and properties["4_no_red_red"] and properties["5_black_height"]


def test_property_3_detects_a_red_leaf_sentinel():
    tree = build(range(1, 8))
    tree.nil.color = RED
    assert tree.check_properties()["3_leaves_black"] is False


def test_property_4_detects_two_reds_in_a_row():
    # Inserting 1..7 in order gives:  2(black) -> 1(black), 4(red) -> 3(black), 6(black) -> 5(red), 7(red)
    tree = build(range(1, 8))
    red_node = tree.root.right
    assert red_node.key == 4 and red_node.color == RED
    assert red_node.left.key == 3 and red_node.left.color == BLACK
    red_node.left.color = RED  # now red node 4 has a red child
    assert tree.check_properties()["4_no_red_red"] is False


def test_property_5_detects_unequal_black_heights_even_when_no_reds_touch():
    tree = build([1, 2, 3])  # 2 black with red children 1 and 3
    tree.root.left.color = BLACK  # left path now has one more black node than the right
    properties = tree.check_properties()
    assert properties["5_black_height"] is False
    assert properties["4_no_red_red"] is True and properties["2_root_black"] is True


def test_validate_raises_and_names_the_broken_property():
    tree = build(range(1, 8))
    tree.root.color = RED
    with pytest.raises(InvariantError, match="2_root_black"):
        tree.validate()


def test_validate_rejects_a_broken_search_order():
    tree = build(range(1, 8))
    tree.root.left.key = 99
    with pytest.raises(InvariantError, match="order"):
        tree.validate()


def test_validate_rejects_a_wrong_parent_pointer():
    tree = build(range(1, 8))
    tree.root.left.parent = tree.root.right
    with pytest.raises(InvariantError, match="parent"):
        tree.validate()


def test_is_valid_is_a_non_raising_check():
    tree = build(range(1, 8))
    assert tree.is_valid()
    tree.root.color = RED
    assert not tree.is_valid()


# --- insertion keeps the properties, for many insertion sequences --------------------------

@pytest.mark.parametrize("item_count", [1, 2, 3, 10, 64, 200])
@pytest.mark.parametrize("order", ["ascending", "descending", "zigzag"])
def test_properties_hold_after_every_single_insertion(item_count, order):
    keys = list(range(item_count))
    if order == "descending":
        keys.reverse()
    elif order == "zigzag":
        keys = [key for pair in zip(range(item_count // 2), range(item_count - 1, item_count // 2 - 1, -1)) for key in pair]
        keys += [item_count // 2] if item_count % 2 else []
    tree = RedBlackTree()
    for key in keys:
        tree.insert(key)
        tree.validate()
    assert tree.inorder() == sorted(keys)


@pytest.mark.parametrize("seed", range(8))
def test_properties_hold_after_every_insertion_of_random_sequences(seed):
    random_generator = random.Random(seed)
    keys = random_generator.sample(range(5000), 150)
    tree = RedBlackTree()
    for key in keys:
        tree.insert(key)
        tree.validate()
    assert tree.inorder() == sorted(keys)


def test_large_random_tree_is_valid_at_the_end():
    keys = random.Random(9).sample(range(100_000), 20_000)
    tree = build(keys)
    tree.validate()
    assert len(tree) == 20_000


# --- fix-up cases ------------------------------------------------------------------------

def test_root_is_always_black_even_for_the_first_insert():
    tree = build([42])
    assert tree.root.color == BLACK and tree.root.left is tree.nil


def test_red_uncle_is_fixed_by_a_color_flip_with_no_rotation():
    tree = build([10, 5, 15, 1])  # inserting 1: parent 5 and uncle 15 are both red
    assert tree.color_flips == 1 and tree.rotation_count == 0
    assert tree.root.color == BLACK
    assert tree.root.left.color == BLACK and tree.root.right.color == BLACK
    assert tree.root.left.left.key == 1 and tree.root.left.left.color == RED


def test_black_uncle_straight_line_needs_one_rotation():
    tree = build([1, 2, 3])
    assert tree.rotation_count == 1 and tree.color_flips == 0
    assert tree.root.key == 2 and tree.root.color == BLACK
    assert {tree.root.left.color, tree.root.right.color} == {RED}


def test_black_uncle_zigzag_needs_two_rotations():
    tree = build([1, 3, 2])
    assert tree.rotation_count == 2
    assert tree.root.key == 2


def test_new_nodes_start_red_so_black_height_is_untouched_until_fixup():
    tree = build([10, 20])
    assert tree.root.right.color == RED


# --- dictionary behaviour ------------------------------------------------------------------

def test_empty_tree():
    tree = RedBlackTree()
    assert len(tree) == 0 and tree.height == 0
    assert tree.inorder() == [] and not tree.search(3)


def test_duplicates_are_ignored():
    tree = RedBlackTree()
    assert tree.insert(7) is True
    assert tree.insert(7) is False
    assert len(tree) == 1


def test_search_and_contains():
    tree = build([8, 3, 10, 1, 6])
    assert all(tree.search(key) for key in (8, 3, 10, 1, 6))
    assert not any(tree.search(key) for key in (0, 2, 7, 11))
    assert 6 in tree and 7 not in tree


def test_height_counts_nodes_on_the_longest_path():
    assert build([1]).height == 1
    assert build([2, 1, 3]).height == 2


@pytest.mark.parametrize("order", ["ascending", "descending", "random"])
def test_height_stays_within_the_red_black_bound(order):
    item_count = 5000
    keys = list(range(item_count))
    if order == "descending":
        keys.reverse()
    elif order == "random":
        random.Random(4).shuffle(keys)
    tree = build(keys)
    assert tree.height <= 2 * math.log2(item_count + 1)
