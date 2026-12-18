"""Lab 2: QuickSort, MergeSort (recursive + iterative) and HeapSort.

Every public sort takes a list and returns a NEW sorted list. The input list
is never modified.

A note on index names used below:
  * "first_index" / "last_index" describe an INCLUSIVE range: both positions
    are part of the range (used by QuickSort).
  * "start" / "end" describe a HALF-OPEN range: `start` is included but `end`
    is the position just past the range, like Python slices (used by MergeSort).
"""

# =============================================================================
# QuickSort
# =============================================================================
#
# Idea: pick a "pivot" value, rearrange the list so everything <= pivot is on
# the left and everything >= pivot is on the right, then sort each side the
# same way.
#
# Two implementation choices worth knowing about:
#   * We use an explicit stack (a list of "ranges still to sort") instead of
#     recursion. With a bad pivot on sorted data, recursion would nest one call
#     per item and hit Python's recursion limit (~1000) and crash.
#   * We use Hoare partitioning. It splits runs of equal values evenly, so a
#     list full of duplicates doesn't become quadratic.


def _pivot_first(values, first_index, last_index):
    return first_index


def _pivot_middle(values, first_index, last_index):
    return (first_index + last_index) // 2


def _pivot_median_of_three(values, first_index, last_index):
    """Index of the median of the first, middle and last values of the range."""
    middle_index = (first_index + last_index) // 2
    first_value = values[first_index]
    middle_value = values[middle_index]
    last_value = values[last_index]
    if first_value < middle_value:
        if middle_value < last_value:
            return middle_index  # first < middle < last
        return last_index if first_value < last_value else first_index
    if first_value < last_value:
        return first_index  # middle <= first < last
    return last_index if middle_value < last_value else middle_index


_PIVOT_STRATEGIES = {
    "first": _pivot_first,
    "middle": _pivot_middle,
    "median_of_three": _pivot_median_of_three,
}


def _partition(values, first_index, last_index, pivot_index):
    """Rearrange values[first_index..last_index] around a pivot; return the split index.

    Afterwards every item in values[first_index..split_index] is <= every item in
    values[split_index+1..last_index], and both parts are non-empty, so the next
    round always works on smaller ranges.
    """
    # Move the chosen pivot to the front so we can treat "first element" as the
    # pivot no matter which strategy picked it. This is what makes Hoare's
    # scheme guaranteed to terminate.
    values[first_index], values[pivot_index] = values[pivot_index], values[first_index]
    pivot_value = values[first_index]

    left_scan = first_index - 1
    right_scan = last_index + 1
    while True:
        left_scan += 1
        while values[left_scan] < pivot_value:  # skip items already on the correct side
            left_scan += 1
        right_scan -= 1
        while values[right_scan] > pivot_value:  # skip items already on the correct side
            right_scan -= 1
        if left_scan >= right_scan:  # the two scans met: partition is done
            return right_scan
        # Both items are on the wrong side: swap them.
        values[left_scan], values[right_scan] = values[right_scan], values[left_scan]


def quicksort(items, pivot="median_of_three"):
    """Sort with QuickSort. `pivot` is "first", "middle" or "median_of_three"."""
    if pivot not in _PIVOT_STRATEGIES:
        raise ValueError(
            f"unknown pivot strategy {pivot!r}; choose from {sorted(_PIVOT_STRATEGIES)}"
        )
    choose_pivot = _PIVOT_STRATEGIES[pivot]

    values = list(items)
    ranges_to_sort = [(0, len(values) - 1)]  # (first_index, last_index) pairs
    while ranges_to_sort:
        first_index, last_index = ranges_to_sort.pop()
        while first_index < last_index:
            pivot_index = choose_pivot(values, first_index, last_index)
            split_index = _partition(values, first_index, last_index, pivot_index)
            # Keep working on the smaller side right now and park the larger
            # side on the stack. That keeps the stack at O(log n) entries.
            left_size = split_index - first_index + 1
            right_size = last_index - split_index
            if left_size < right_size:
                ranges_to_sort.append((split_index + 1, last_index))
                last_index = split_index
            else:
                ranges_to_sort.append((first_index, split_index))
                first_index = split_index + 1
    return values


# =============================================================================
# MergeSort
# =============================================================================
#
# Idea: split in half, sort each half, then MERGE the two sorted halves by
# repeatedly taking the smaller front item. Both versions below share the same
# `merge_ranges`; they only differ in how they decide which ranges to merge.


def merge_ranges(values, scratch, start, middle, end):
    """Merge sorted values[start:middle] and values[middle:end] so values[start:end] is sorted.

    `scratch` is a temporary list of the same length as `values`.
    """
    left_index = start  # next unused item in the left run
    right_index = middle  # next unused item in the right run
    output_index = start  # where the next smallest item goes in `scratch`
    while left_index < middle and right_index < end:
        # "<=" (not "<") takes from the left run on ties, which keeps equal
        # items in their original order. That property is called "stable".
        if values[left_index] <= values[right_index]:
            scratch[output_index] = values[left_index]
            left_index += 1
        else:
            scratch[output_index] = values[right_index]
            right_index += 1
        output_index += 1
    # One run ran out; the other run's leftovers are already in order.
    if left_index < middle:
        scratch[output_index:end] = values[left_index:middle]
    else:
        scratch[output_index:end] = values[right_index:end]
    values[start:end] = scratch[start:end]


def _merge_sort_range(values, scratch, start, end):
    if end - start <= 1:  # 0 or 1 items are already sorted
        return
    middle = (start + end) // 2
    _merge_sort_range(values, scratch, start, middle)
    _merge_sort_range(values, scratch, middle, end)
    merge_ranges(values, scratch, start, middle, end)


def merge_sort_recursive(items):
    """Top-down MergeSort: split in half, sort both halves, merge."""
    values = list(items)
    _merge_sort_range(values, [None] * len(values), 0, len(values))
    return values


def merge_sort_iterative(items):
    """Bottom-up MergeSort: merge runs of 1, then 2, then 4, ... no recursion."""
    values = list(items)
    item_count = len(values)
    scratch = [None] * item_count
    run_length = 1  # current size of the already-sorted runs
    while run_length < item_count:
        for start in range(0, item_count, 2 * run_length):
            middle = min(start + run_length, item_count)
            end = min(start + 2 * run_length, item_count)
            if middle < end:  # a lone leftover run has nothing to merge with
                merge_ranges(values, scratch, start, middle, end)
        run_length *= 2
    return values


# =============================================================================
# HeapSort
# =============================================================================
#
# A "max-heap" is a list viewed as a tree: the children of the item at
# `root_index` live at 2*root_index+1 and 2*root_index+2, and every parent is
# >= its children, so the biggest item is always at index 0.


def heapify(values, heap_size, root_index):
    """Sink values[root_index] down until the subtree rooted there is a valid max-heap.

    Assumes the subtrees below `root_index` are already valid heaps. Only the
    first `heap_size` items count as part of the heap.
    """
    while True:
        left_child = 2 * root_index + 1
        right_child = left_child + 1
        largest_index = root_index
        if left_child < heap_size and values[left_child] > values[largest_index]:
            largest_index = left_child
        if right_child < heap_size and values[right_child] > values[largest_index]:
            largest_index = right_child
        if largest_index == root_index:  # parent already >= both children: done
            return
        values[root_index], values[largest_index] = values[largest_index], values[root_index]
        root_index = largest_index  # keep sinking the item we just pushed down


def heap_sort(items):
    """Build a max-heap, then repeatedly move the biggest item to the end."""
    values = list(items)
    item_count = len(values)
    # Phase 1: turn the whole list into a heap. Leaves (the second half) are
    # already one-item heaps, so start at the last parent and go backwards.
    last_parent_index = item_count // 2 - 1
    for parent_index in range(last_parent_index, -1, -1):
        heapify(values, item_count, parent_index)
    # Phase 2: swap the max to the end, shrink the heap by one, repair the root.
    for last_heap_index in range(item_count - 1, 0, -1):
        values[0], values[last_heap_index] = values[last_heap_index], values[0]
        heapify(values, last_heap_index, 0)
    return values
