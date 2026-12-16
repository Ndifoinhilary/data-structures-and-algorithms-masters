"""Lab 2: QuickSort, MergeSort (recursive + iterative) and HeapSort.

Every public sort takes a list and returns a NEW sorted list. The input list
is never modified.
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


def _pivot_first(a, lo, hi):
    return lo


def _pivot_middle(a, lo, hi):
    return (lo + hi) // 2


def _pivot_median_of_three(a, lo, hi):
    """Index of the median of a[lo], a[mid], a[hi]."""
    mid = (lo + hi) // 2
    x, y, z = a[lo], a[mid], a[hi]
    if x < y:
        if y < z:
            return mid
        return hi if x < z else lo
    if x < z:
        return lo
    return hi if y < z else mid


_PIVOT_STRATEGIES = {
    "first": _pivot_first,
    "middle": _pivot_middle,
    "median_of_three": _pivot_median_of_three,
}


def _partition(a, lo, hi, pivot_index):
    """Rearrange a[lo..hi] around a pivot and return the split point p.

    Afterwards every item in a[lo..p] is <= every item in a[p+1..hi], and both
    parts are non-empty, so the next round always works on smaller ranges.
    """
    # Move the chosen pivot to the front so we can treat "first element" as the
    # pivot no matter which strategy picked it. This is what makes Hoare's
    # scheme guaranteed to terminate.
    a[lo], a[pivot_index] = a[pivot_index], a[lo]
    pivot = a[lo]

    i = lo - 1
    j = hi + 1
    while True:
        i += 1
        while a[i] < pivot:  # walk right past items already on the correct side
            i += 1
        j -= 1
        while a[j] > pivot:  # walk left past items already on the correct side
            j -= 1
        if i >= j:  # the two walkers met: partition is done
            return j
        a[i], a[j] = a[j], a[i]  # both are on the wrong side: swap them


def quicksort(arr, pivot="median_of_three"):
    """Sort with QuickSort. `pivot` is "first", "middle" or "median_of_three"."""
    if pivot not in _PIVOT_STRATEGIES:
        raise ValueError(
            f"unknown pivot strategy {pivot!r}; choose from {sorted(_PIVOT_STRATEGIES)}"
        )
    choose_pivot = _PIVOT_STRATEGIES[pivot]

    a = list(arr)
    stack = [(0, len(a) - 1)]  # ranges still waiting to be sorted
    while stack:
        lo, hi = stack.pop()
        while lo < hi:
            split = _partition(a, lo, hi, choose_pivot(a, lo, hi))
            # Keep working on the smaller side right now and park the larger
            # side on the stack. That keeps the stack at O(log n) entries.
            if split - lo < hi - split:
                stack.append((split + 1, hi))
                hi = split
            else:
                stack.append((lo, split))
                lo = split + 1
    return a


# =============================================================================
# MergeSort
# =============================================================================
#
# Idea: split in half, sort each half, then MERGE the two sorted halves by
# repeatedly taking the smaller front item. Both versions below share the same
# `_merge`; they only differ in how they decide which ranges to merge.


def _merge(a, aux, lo, mid, hi):
    """Merge sorted a[lo:mid] and a[mid:hi] so that a[lo:hi] is sorted.

    `aux` is scratch space of the same length as `a`.
    """
    i, j, k = lo, mid, lo
    while i < mid and j < hi:
        # "<=" (not "<") takes from the left half on ties, which keeps equal
        # items in their original order. That property is called "stable".
        if a[i] <= a[j]:
            aux[k] = a[i]
            i += 1
        else:
            aux[k] = a[j]
            j += 1
        k += 1
    # One side ran out; the other side's leftovers are already in order.
    aux[k:hi] = a[i:mid] if i < mid else a[j:hi]
    a[lo:hi] = aux[lo:hi]


def _merge_sort_range(a, aux, lo, hi):
    if hi - lo <= 1:  # 0 or 1 items are already sorted
        return
    mid = (lo + hi) // 2
    _merge_sort_range(a, aux, lo, mid)
    _merge_sort_range(a, aux, mid, hi)
    _merge(a, aux, lo, mid, hi)


def merge_sort_recursive(arr):
    """Top-down MergeSort: split in half, sort both halves, merge."""
    a = list(arr)
    _merge_sort_range(a, [None] * len(a), 0, len(a))
    return a


def merge_sort_iterative(arr):
    """Bottom-up MergeSort: merge runs of 1, then 2, then 4, ... no recursion."""
    a = list(arr)
    n = len(a)
    aux = [None] * n
    width = 1  # current size of the already-sorted runs
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            if mid < hi:  # a lone leftover run has nothing to merge with
                _merge(a, aux, lo, mid, hi)
        width *= 2
    return a


# =============================================================================
# HeapSort
# =============================================================================
#
# A "max-heap" is a list viewed as a tree: the children of index i live at
# 2i+1 and 2i+2, and every parent is >= its children, so the biggest item is
# always at index 0.


def heapify(arr, heap_size, i):
    """Sink arr[i] down until the subtree rooted at i is a valid max-heap.

    Assumes the subtrees below i are already valid heaps. Only the first
    `heap_size` items count as part of the heap.
    """
    while True:
        left = 2 * i + 1
        right = left + 1
        largest = i
        if left < heap_size and arr[left] > arr[largest]:
            largest = left
        if right < heap_size and arr[right] > arr[largest]:
            largest = right
        if largest == i:  # parent already >= both children: done
            return
        arr[i], arr[largest] = arr[largest], arr[i]
        i = largest  # keep sinking the item we just pushed down


def heap_sort(arr):
    """Build a max-heap, then repeatedly move the biggest item to the end."""
    a = list(arr)
    n = len(a)
    # Phase 1: turn the whole list into a heap. Leaves (the second half) are
    # already one-item heaps, so start at the last parent and go backwards.
    for i in range(n // 2 - 1, -1, -1):
        heapify(a, n, i)
    # Phase 2: swap the max to the end, shrink the heap by one, repair the root.
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        heapify(a, end, 0)
    return a
