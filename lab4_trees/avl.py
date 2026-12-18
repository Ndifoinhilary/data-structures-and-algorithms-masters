"""Lab 4, part 1: an AVL tree (a self-balancing binary search tree).

The AVL rule: for EVERY node, the heights of its left and right subtrees differ
by at most 1. After each insertion we walk back up the path we came down and,
wherever that rule is broken, repair it with one or two rotations.

Height convention: an empty tree has height 0 and a single node has height 1
(height = the number of nodes on the longest downward path).

The four unbalanced shapes (the name says where the new key went, relative to
the node that became unbalanced):
    LL  left child's left subtree is too tall    -> one RIGHT rotation
    RR  right child's right subtree is too tall  -> one LEFT rotation
    LR  left child's right subtree is too tall   -> LEFT rotation on the child, then RIGHT
    RL  right child's left subtree is too tall   -> RIGHT rotation on the child, then LEFT
"""

from lab4_trees.errors import InvariantError

__all__ = ["AVLNode", "AVLTree", "InvariantError", "balance_factor", "node_height"]


class AVLNode:
    __slots__ = ("key", "left", "right", "height")

    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None
        self.height = 1  # a new node is a leaf


def node_height(node):
    return node.height if node is not None else 0


def balance_factor(node):
    """Left height minus right height. Valid AVL nodes have a value of -1, 0 or +1."""
    if node is None:
        return 0
    return node_height(node.left) - node_height(node.right)


def _update_height(node):
    node.height = 1 + max(node_height(node.left), node_height(node.right))


class AVLTree:
    def __init__(self):
        self.root = None
        self._size = 0
        self._key_was_added = False  # set by _insert so insert() can report duplicates
        # How many times each of the four repair cases happened.
        self.rotations = {"LL": 0, "RR": 0, "LR": 0, "RL": 0}

    # --- measurements ---------------------------------------------------------------

    @property
    def rotation_count(self):
        """Total single rotations performed (LR and RL each use two)."""
        return (self.rotations["LL"] + self.rotations["RR"]
                + 2 * (self.rotations["LR"] + self.rotations["RL"]))

    @property
    def height(self):
        return node_height(self.root)

    def __len__(self):
        return self._size

    # --- rotations ------------------------------------------------------------------

    @staticmethod
    def _rotate_right(unbalanced):
        """Lift the left child above `unbalanced`; returns the new subtree root.

                unbalanced              new_root
                 /      \\               /      \\
            new_root     C     ->      A      unbalanced
             /    \\                           /      \\
            A      B                          B        C
        """
        new_root = unbalanced.left
        unbalanced.left = new_root.right
        new_root.right = unbalanced
        _update_height(unbalanced)  # the lowered node first, because new_root's height depends on it
        _update_height(new_root)
        return new_root

    @staticmethod
    def _rotate_left(unbalanced):
        """Mirror image of _rotate_right: lift the right child above `unbalanced`."""
        new_root = unbalanced.right
        unbalanced.right = new_root.left
        new_root.left = unbalanced
        _update_height(unbalanced)
        _update_height(new_root)
        return new_root

    def _rebalance(self, node):
        """Restore the AVL rule at `node` (assuming both subtrees already obey it)."""
        _update_height(node)
        balance = balance_factor(node)
        if balance > 1:  # left side too tall
            if balance_factor(node.left) >= 0:  # LL: the extra height is on the outside
                self.rotations["LL"] += 1
                return self._rotate_right(node)
            self.rotations["LR"] += 1  # LR: the extra height is on the inside: straighten first
            node.left = self._rotate_left(node.left)
            return self._rotate_right(node)
        if balance < -1:  # right side too tall
            if balance_factor(node.right) <= 0:  # RR
                self.rotations["RR"] += 1
                return self._rotate_left(node)
            self.rotations["RL"] += 1  # RL
            node.right = self._rotate_right(node.right)
            return self._rotate_left(node)
        return node

    # --- operations -----------------------------------------------------------------

    def insert(self, key):
        """Add `key`. Returns True if it was added, False if it was already present."""
        self._key_was_added = False
        self.root = self._insert(self.root, key)
        if self._key_was_added:
            self._size += 1
        return self._key_was_added

    def _insert(self, node, key):
        if node is None:
            self._key_was_added = True
            return AVLNode(key)
        if key < node.key:
            node.left = self._insert(node.left, key)
        elif key > node.key:
            node.right = self._insert(node.right, key)
        else:
            return node  # duplicate: nothing changes
        return self._rebalance(node)

    def search(self, key):
        node = self.root
        while node is not None:
            if key < node.key:
                node = node.left
            elif key > node.key:
                node = node.right
            else:
                return True
        return False

    def __contains__(self, key):
        return self.search(key)

    def inorder(self):
        """All keys in increasing order."""
        keys = []
        pending_nodes = []
        node = self.root
        while pending_nodes or node is not None:
            while node is not None:
                pending_nodes.append(node)
                node = node.left
            node = pending_nodes.pop()
            keys.append(node.key)
            node = node.right
        return keys

    # --- validation -----------------------------------------------------------------

    def validate(self):
        """Raise InvariantError unless this is a valid AVL tree.

        Checks, for every node: search order, stored height, and balance factor.
        """
        self._validate_subtree(self.root, None, None)

    def is_valid(self):
        try:
            self.validate()
        except InvariantError:
            return False
        return True

    def _validate_subtree(self, node, smallest_allowed, largest_allowed):
        """Returns the real height of the subtree (computed from scratch)."""
        if node is None:
            return 0
        if smallest_allowed is not None and node.key <= smallest_allowed:
            raise InvariantError(f"search order broken at key {node.key!r}")
        if largest_allowed is not None and node.key >= largest_allowed:
            raise InvariantError(f"search order broken at key {node.key!r}")
        left_height = self._validate_subtree(node.left, smallest_allowed, node.key)
        right_height = self._validate_subtree(node.right, node.key, largest_allowed)
        real_height = 1 + max(left_height, right_height)
        if node.height != real_height:
            raise InvariantError(
                f"stored height {node.height} at key {node.key!r} should be {real_height}"
            )
        if abs(left_height - right_height) > 1:
            raise InvariantError(
                f"balance factor {left_height - right_height} at key {node.key!r} is outside -1..1"
            )
        return real_height
