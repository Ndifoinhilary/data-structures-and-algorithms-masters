import pytest

from lab1_dynamic_array.dynamic_array import DynamicArray


def make(*items):
    arr = DynamicArray()
    for item in items:
        arr.append(item)
    return arr


def contents(arr):
    return [arr[i] for i in range(len(arr))]


# --- creation / append / access -------------------------------------------

def test_new_array_is_empty():
    arr = DynamicArray()
    assert len(arr) == 0


def test_append_then_access_by_index():
    arr = make(10, 20, 30)
    assert len(arr) == 3
    assert arr[0] == 10
    assert arr[2] == 30


def test_access_supports_negative_index():
    arr = make(10, 20, 30)
    assert arr[-1] == 30


@pytest.mark.parametrize("bad_index", [3, 100, -4])
def test_access_out_of_range_raises_index_error(bad_index):
    arr = make(10, 20, 30)
    with pytest.raises(IndexError):
        arr[bad_index]


def test_access_on_empty_array_raises_index_error():
    with pytest.raises(IndexError):
        DynamicArray()[0]


def test_set_item_replaces_value():
    arr = make(1, 2, 3)
    arr[1] = 99
    assert contents(arr) == [1, 99, 3]


def test_set_item_out_of_range_raises_index_error():
    arr = make(1, 2, 3)
    with pytest.raises(IndexError):
        arr[3] = 5


# --- growing ----------------------------------------------------------------

def test_capacity_doubles_when_full():
    arr = DynamicArray(initial_capacity=2)
    arr.append(1)
    arr.append(2)
    assert arr.capacity == 2
    arr.append(3)
    assert arr.capacity == 4


def test_values_survive_many_resizes():
    arr = DynamicArray(initial_capacity=1)
    for i in range(1000):
        arr.append(i)
    assert len(arr) == 1000
    assert contents(arr) == list(range(1000))


def test_initial_capacity_must_be_positive():
    with pytest.raises(ValueError):
        DynamicArray(initial_capacity=0)


# --- insert -----------------------------------------------------------------

def test_insert_at_front_shifts_everything_right():
    arr = make(2, 3, 4)
    arr.insert(0, 1)
    assert contents(arr) == [1, 2, 3, 4]


def test_insert_in_middle():
    arr = make(1, 2, 4, 5)
    arr.insert(2, 3)
    assert contents(arr) == [1, 2, 3, 4, 5]


def test_insert_at_end_is_like_append():
    arr = make(1, 2)
    arr.insert(2, 3)
    assert contents(arr) == [1, 2, 3]


def test_insert_into_empty_array():
    arr = DynamicArray()
    arr.insert(0, "a")
    assert contents(arr) == ["a"]


def test_insert_into_full_array_grows_it():
    arr = DynamicArray(initial_capacity=2)
    arr.append(1)
    arr.append(3)
    arr.insert(1, 2)
    assert contents(arr) == [1, 2, 3]
    assert arr.capacity == 4


@pytest.mark.parametrize("bad_index", [-1, 4, 100])
def test_insert_out_of_range_raises_index_error(bad_index):
    arr = make(1, 2, 3)
    with pytest.raises(IndexError):
        arr.insert(bad_index, 99)
    assert contents(arr) == [1, 2, 3]


# --- delete -----------------------------------------------------------------

def test_delete_from_front_shifts_everything_left():
    arr = make(1, 2, 3)
    arr.delete(0)
    assert contents(arr) == [2, 3]


def test_delete_from_middle():
    arr = make(1, 2, 3, 4)
    arr.delete(1)
    assert contents(arr) == [1, 3, 4]


def test_delete_last_item():
    arr = make(1, 2, 3)
    arr.delete(2)
    assert contents(arr) == [1, 2]


def test_delete_returns_removed_value():
    arr = make("a", "b")
    assert arr.delete(1) == "b"


def test_delete_only_item_leaves_empty_array():
    arr = make(7)
    arr.delete(0)
    assert len(arr) == 0


def test_delete_supports_negative_index():
    arr = make(1, 2, 3)
    arr.delete(-1)
    assert contents(arr) == [1, 2]


@pytest.mark.parametrize("bad_index", [3, -4, 50])
def test_delete_out_of_range_raises_index_error(bad_index):
    arr = make(1, 2, 3)
    with pytest.raises(IndexError):
        arr.delete(bad_index)
    assert contents(arr) == [1, 2, 3]


def test_delete_on_empty_array_raises_index_error():
    with pytest.raises(IndexError):
        DynamicArray().delete(0)


def test_deleted_slot_is_cleared_so_it_does_not_keep_object_alive():
    arr = make("x", "y")
    arr.delete(1)
    assert arr._slots[1] is None


# --- shrinking --------------------------------------------------------------

def test_capacity_halves_when_quarter_full():
    arr = DynamicArray(initial_capacity=4)
    for i in range(16):
        arr.append(i)
    assert arr.capacity == 16
    for _ in range(12):  # leaves 4 items = exactly 1/4 of 16
        arr.delete(len(arr) - 1)
    assert arr.capacity == 8


def test_capacity_never_shrinks_below_initial_capacity():
    arr = DynamicArray(initial_capacity=4)
    for i in range(20):
        arr.append(i)
    while len(arr):
        arr.delete(0)
    assert arr.capacity == 4


# --- search -----------------------------------------------------------------

def test_search_returns_index_of_value():
    arr = make("a", "b", "c")
    assert arr.search("c") == 2


def test_search_returns_first_match_when_duplicates():
    arr = make(5, 7, 5)
    assert arr.search(5) == 0


def test_search_returns_minus_one_when_missing():
    arr = make(1, 2, 3)
    assert arr.search(99) == -1


def test_search_on_empty_array_returns_minus_one():
    assert DynamicArray().search(1) == -1


def test_search_can_find_none_stored_as_a_value():
    arr = make(1, None, 3)
    assert arr.search(None) == 1


def test_search_ignores_unused_slots_past_the_end():
    arr = make(1, 2)  # capacity 4, two unused slots hold None
    assert arr.search(None) == -1
