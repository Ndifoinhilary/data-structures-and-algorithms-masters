import random

import pytest

from lab5_segment_tree.segment_tree import SegmentTree, build, query, update

SAMPLE = [2, 4, 5, 7, 8, 9]


# --- the exact scenario from the lab sheet ---------------------------------------------

def test_lab_sheet_scenario_with_the_function_api():
    array = list(SAMPLE)
    item_count = len(array)
    tree = [0] * (4 * item_count)  # Step 1: "Allocate tree = [0] * (4*item_count)"
    build(array, tree, 1, 0, item_count - 1)  # "Call build(array, tree, 1, 0, item_count-1)"

    assert query(tree, 1, 0, item_count - 1, 1, 4) == 24  # 4+5+7+8
    update(tree, 1, 0, item_count - 1, 2, 10)  # sets A[2] = 10
    assert query(tree, 1, 0, item_count - 1, 1, 4) == 29  # 4+10+7+8


def test_lab_sheet_scenario_with_the_class_api():
    segment_tree = SegmentTree(SAMPLE)
    assert segment_tree.query(1, 4) == 24
    segment_tree.update(2, 10)
    assert segment_tree.to_list() == [2, 4, 10, 7, 8, 9]
    assert segment_tree.query(1, 4) == 29


def test_build_puts_the_total_sum_at_the_root():
    array = list(SAMPLE)
    tree = [0] * (4 * len(array))
    build(array, tree, 1, 0, len(array) - 1)
    assert tree[1] == sum(SAMPLE)


# --- queries --------------------------------------------------------------------------

def test_single_element_query_returns_that_element():
    segment_tree = SegmentTree(SAMPLE)
    assert [segment_tree.query(index, index) for index in range(6)] == SAMPLE


def test_full_range_query_is_the_total():
    assert SegmentTree(SAMPLE).query(0, 5) == sum(SAMPLE)


def test_single_element_array():
    segment_tree = SegmentTree([7])
    assert segment_tree.query(0, 0) == 7
    segment_tree.update(0, -3)
    assert segment_tree.query(0, 0) == -3


def test_negative_values_and_zeros():
    segment_tree = SegmentTree([-5, 0, 3, -2, 0])
    assert segment_tree.query(0, 4) == -4
    assert segment_tree.query(1, 3) == 1


def test_every_possible_range_matches_brute_force():
    data = [3, -1, 4, 1, -5, 9, 2, -6, 5, 3, 5]  # odd length on purpose
    segment_tree = SegmentTree(data)
    for left in range(len(data)):
        for right in range(left, len(data)):
            assert segment_tree.query(left, right) == sum(data[left : right + 1]), (left, right)


@pytest.mark.parametrize("item_count", [1, 2, 3, 4, 5, 7, 8, 9, 16, 17, 100])
def test_random_operations_match_a_plain_list_for_many_sizes(item_count):
    random_generator = random.Random(item_count)
    data = [random_generator.randint(-100, 100) for _ in range(item_count)]
    segment_tree = SegmentTree(data)
    for _ in range(300):
        if random_generator.random() < 0.4:
            index = random_generator.randrange(item_count)
            new_value = random_generator.randint(-100, 100)
            data[index] = new_value
            segment_tree.update(index, new_value)
        else:
            left = random_generator.randrange(item_count)
            right = random_generator.randrange(left, item_count)
            assert segment_tree.query(left, right) == sum(data[left : right + 1])
    assert segment_tree.to_list() == data


# --- updates --------------------------------------------------------------------------

def test_update_sets_the_value_it_does_not_add_to_it():
    segment_tree = SegmentTree([1, 1, 1])
    segment_tree.update(1, 5)
    segment_tree.update(1, 5)  # setting twice must not double-count
    assert segment_tree.query(0, 2) == 7


def test_update_only_changes_ranges_that_contain_the_index():
    segment_tree = SegmentTree(SAMPLE)
    segment_tree.update(5, 100)
    assert segment_tree.query(0, 4) == sum(SAMPLE[:5])
    assert segment_tree.query(5, 5) == 100


def test_update_to_the_same_value_changes_nothing():
    segment_tree = SegmentTree(SAMPLE)
    segment_tree.update(3, 7)
    assert segment_tree.to_list() == SAMPLE and segment_tree.query(0, 5) == sum(SAMPLE)


# --- input is not aliased ---------------------------------------------------------------

def test_class_copies_the_input_array():
    data = [1, 2, 3]
    segment_tree = SegmentTree(data)
    data[0] = 99
    assert segment_tree.query(0, 2) == 6


# --- errors ----------------------------------------------------------------------------

@pytest.mark.parametrize("left, right", [(-1, 2), (0, 6), (7, 8), (-3, -1)])
def test_query_outside_the_array_raises_index_error(left, right):
    with pytest.raises(IndexError):
        SegmentTree(SAMPLE).query(left, right)


def test_query_with_left_greater_than_right_raises_value_error():
    with pytest.raises(ValueError):
        SegmentTree(SAMPLE).query(4, 1)


@pytest.mark.parametrize("index", [-1, 6, 100])
def test_update_outside_the_array_raises_index_error(index):
    with pytest.raises(IndexError):
        SegmentTree(SAMPLE).update(index, 1)


def test_empty_array_builds_but_every_query_and_update_fails_cleanly():
    segment_tree = SegmentTree([])
    assert len(segment_tree) == 0
    with pytest.raises(IndexError):
        segment_tree.query(0, 0)
    with pytest.raises(IndexError):
        segment_tree.update(0, 1)


# --- shape / size -----------------------------------------------------------------------

def test_tree_storage_is_four_times_n():
    assert len(SegmentTree(SAMPLE).tree) == 4 * len(SAMPLE)


def test_large_input_is_answered_correctly_and_in_logarithmic_time():
    # 20,000 range queries over 100,000 items: if each query scanned its range
    # this would be billions of steps; O(log item_count) per query makes it about a second.
    import time

    item_count = 100_000
    segment_tree = SegmentTree(list(range(item_count)))  # array[index] = index, so the sum over left..right is (left + right) * (right - left + 1) / 2
    start = time.perf_counter()
    for query_number in range(20_000):
        left, right = query_number, item_count - 1 - query_number
        assert segment_tree.query(left, right) == (left + right) * (right - left + 1) // 2
    assert time.perf_counter() - start < 10
