"""A dynamic (resizable) array built on top of a fixed-size block of slots."""


class DynamicArray:
    """Array that grows by doubling its capacity when it runs out of room.

    `_slots` is a plain Python list that is created with a fixed length and is
    never appended to or popped. We only ever read and write `_slots[position]`, so it
    behaves like a classic fixed-size array. All growing, shifting and copying
    is done by hand in this class.
    """

    def __init__(self, initial_capacity=4):
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1")
        self._min_capacity = initial_capacity
        self._capacity = initial_capacity
        self._size = 0
        self._slots = [None] * initial_capacity

    @property
    def capacity(self):
        return self._capacity

    def __len__(self):
        return self._size

    def _normalize_index(self, index):
        """Turn a possibly-negative index into 0.._size-1 or raise IndexError."""
        if index < 0:
            index += self._size
        if not 0 <= index < self._size:
            raise IndexError("index out of range")
        return index

    def __getitem__(self, index):
        return self._slots[self._normalize_index(index)]

    def __setitem__(self, index, value):
        self._slots[self._normalize_index(index)] = value

    def _resize(self, new_capacity):
        """Allocate a bigger block and copy every item across."""
        new_slots = [None] * new_capacity
        for item_index in range(self._size):
            new_slots[item_index] = self._slots[item_index]
        self._slots = new_slots
        self._capacity = new_capacity

    def append(self, value):
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        self._slots[self._size] = value
        self._size += 1

    def insert(self, index, value):
        """Insert `value` so it ends up at `index`, shifting later items right.

        `index` may equal len(self), which means "add at the end".
        """
        if not 0 <= index <= self._size:
            raise IndexError("index out of range")
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        # Walk from the back so we never overwrite an item we still need.
        for target_index in range(self._size, index, -1):
            self._slots[target_index] = self._slots[target_index - 1]
        self._slots[index] = value
        self._size += 1

    def delete(self, index):
        """Remove and return the item at `index`, shifting later items left."""
        index = self._normalize_index(index)
        removed = self._slots[index]
        for target_index in range(index, self._size - 1):
            self._slots[target_index] = self._slots[target_index + 1]
        self._size -= 1
        self._slots[self._size] = None  # don't keep a stale reference alive
        self._shrink_if_sparse()
        return removed

    def _shrink_if_sparse(self):
        """Halve the capacity when only a quarter is used.

        Shrinking at 1/4 (not 1/2) stops the array flip-flopping between
        grow and shrink when you add/remove around a boundary.
        """
        half = self._capacity // 2
        if self._size <= self._capacity // 4 and half >= self._min_capacity:
            self._resize(half)

    def search(self, value):
        """Return the index of the first item equal to `value`, or -1."""
        for item_index in range(self._size):  # only look at used slots
            if self._slots[item_index] == value:
                return item_index
        return -1
