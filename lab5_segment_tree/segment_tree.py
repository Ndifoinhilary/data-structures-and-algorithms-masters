"""Lab 5: a segment tree for range-sum queries and point updates.

A segment tree stores, in each node, the SUM of a stretch of the array:
  * the root (node 1) holds the sum of the whole array,
  * its two children hold the sums of the left half and the right half,
  * and so on, down to the leaves, which each hold a single array item.

Because every node summarises a stretch, a range query only has to combine
O(log n) nodes instead of adding up every item, and changing one item only
has to repair the O(log n) nodes above it.

Layout (the classic "heap" numbering stored in a flat list):
  node 1 is the root; the children of node k are 2k (left) and 2k+1 (right).
  Each node is responsible for array positions start..end (both inclusive).
  A list of 4 * n entries is always big enough for an array of n items.
"""


def build(array, tree, node, start, end):
    """Fill tree[node], and every node below it, for array[start..end]."""
    if start == end:  # a leaf covers exactly one array item
        tree[node] = array[start]
        return
    middle = (start + end) // 2
    left_child = 2 * node
    right_child = 2 * node + 1
    build(array, tree, left_child, start, middle)
    build(array, tree, right_child, middle + 1, end)
    tree[node] = tree[left_child] + tree[right_child]


def query(tree, node, start, end, query_left, query_right):
    """Sum of array[query_left..query_right], looking at the node covering start..end."""
    if query_right < start or end < query_left:
        return 0  # this node's stretch is completely outside the query: adds nothing
    if query_left <= start and end <= query_right:
        return tree[node]  # completely inside the query: use the stored sum directly
    middle = (start + end) // 2  # partly inside: ask both halves and add the answers
    left_sum = query(tree, 2 * node, start, middle, query_left, query_right)
    right_sum = query(tree, 2 * node + 1, middle + 1, end, query_left, query_right)
    return left_sum + right_sum


def update(tree, node, start, end, index, new_value):
    """Set array[index] = new_value and repair the sums on the way back up."""
    if start == end:  # reached the leaf for this index
        tree[node] = new_value
        return
    middle = (start + end) // 2
    left_child = 2 * node
    right_child = 2 * node + 1
    if index <= middle:
        update(tree, left_child, start, middle, index, new_value)
    else:
        update(tree, right_child, middle + 1, end, index, new_value)
    tree[node] = tree[left_child] + tree[right_child]  # recompute this node's sum


class SegmentTree:
    """Friendly wrapper around build/query/update that remembers the array size."""

    def __init__(self, values):
        self._values = list(values)  # our own copy, so later changes to the caller's list don't leak in
        self._item_count = len(self._values)
        self.tree = [0] * (4 * self._item_count)
        if self._item_count > 0:
            build(self._values, self.tree, 1, 0, self._item_count - 1)

    def __len__(self):
        return self._item_count

    def query(self, query_left, query_right):
        """Sum of the items at positions query_left..query_right (both inclusive)."""
        if query_left < 0 or query_right >= self._item_count or query_right < 0 or query_left >= self._item_count:
            raise IndexError(
                f"range {query_left}..{query_right} is outside the array (0..{self._item_count - 1})"
            )
        if query_left > query_right:
            raise ValueError(f"left end {query_left} is greater than right end {query_right}")
        return query(self.tree, 1, 0, self._item_count - 1, query_left, query_right)

    def update(self, index, new_value):
        """Set the item at `index` to `new_value` (replaces the old value, does not add)."""
        if not 0 <= index < self._item_count:
            raise IndexError(f"index {index} is outside the array (0..{self._item_count - 1})")
        update(self.tree, 1, 0, self._item_count - 1, index, new_value)
        self._values[index] = new_value

    def to_list(self):
        """The current array contents."""
        return list(self._values)

    def describe(self):
        """One line per used node, indented by depth: which stretch it covers and its sum."""
        lines = []

        def visit(node, start, end, depth):
            lines.append(f"{'  ' * depth}node {node} covers [{start}..{end}] sum = {self.tree[node]}")
            if start < end:
                middle = (start + end) // 2
                visit(2 * node, start, middle, depth + 1)
                visit(2 * node + 1, middle + 1, end, depth + 1)

        if self._item_count:
            visit(1, 0, self._item_count - 1, 0)
        return lines
