"""Lab 4, part 2: a red-black tree (another self-balancing binary search tree).

Every node is coloured red or black, and these five properties must always hold:
    1. Every node is either red or black.
    2. The root is black.
    3. Every leaf (the empty "NIL" end of a branch) is black.
    4. A red node never has a red child (so no two reds in a row).
    5. Every path from a node down to a leaf passes the same number of black nodes.
Together they force the longest path to be at most twice the shortest, which
keeps the height at O(log n) while doing fewer rotations than AVL.

Insertion adds the new node as RED (that cannot break property 5), then repairs
property 4 if the new node's parent is also red:
    * uncle is red      -> "colour flip": recolour parent, uncle and grandparent, move up
    * uncle is black    -> one or two rotations plus a recolour, and we are done

Missing children point to one shared black sentinel node, `tree.nil`, instead of None.
Height convention: empty tree = 0, single node = 1.
"""

from lab4_trees.errors import InvariantError

__all__ = ["BLACK", "RED", "InvariantError", "RedBlackNode", "RedBlackTree"]

RED = "red"
BLACK = "black"


class RedBlackNode:
    __slots__ = ("key", "color", "left", "right", "parent")

    def __init__(self, key, color, nil=None):
        self.key = key
        self.color = color
        self.left = nil
        self.right = nil
        self.parent = nil


class RedBlackTree:
    def __init__(self):
        self.nil = RedBlackNode(None, BLACK)  # the shared black leaf
        self.nil.left = self.nil.right = self.nil.parent = self.nil
        self.root = self.nil
        self._size = 0
        self.rotation_count = 0
        self.color_flips = 0  # times the "uncle is red" recolouring case ran

    def __len__(self):
        return self._size

    @property
    def height(self):
        def subtree_height(node):
            if node is self.nil:
                return 0
            return 1 + max(subtree_height(node.left), subtree_height(node.right))

        return subtree_height(self.root)

    # --- rotations ------------------------------------------------------------------

    def _rotate_left(self, pivot):
        """Lift pivot's right child above pivot (pivot becomes its left child)."""
        new_top = pivot.right
        pivot.right = new_top.left
        if new_top.left is not self.nil:
            new_top.left.parent = pivot
        new_top.parent = pivot.parent
        if pivot.parent is self.nil:
            self.root = new_top
        elif pivot is pivot.parent.left:
            pivot.parent.left = new_top
        else:
            pivot.parent.right = new_top
        new_top.left = pivot
        pivot.parent = new_top
        self.rotation_count += 1

    def _rotate_right(self, pivot):
        """Mirror image of _rotate_left."""
        new_top = pivot.left
        pivot.left = new_top.right
        if new_top.right is not self.nil:
            new_top.right.parent = pivot
        new_top.parent = pivot.parent
        if pivot.parent is self.nil:
            self.root = new_top
        elif pivot is pivot.parent.right:
            pivot.parent.right = new_top
        else:
            pivot.parent.left = new_top
        new_top.right = pivot
        pivot.parent = new_top
        self.rotation_count += 1

    # --- insertion ------------------------------------------------------------------

    def insert(self, key):
        """Add `key`. Returns True if it was added, False if it was already present."""
        parent = self.nil
        current = self.root
        while current is not self.nil:
            parent = current
            if key < current.key:
                current = current.left
            elif key > current.key:
                current = current.right
            else:
                return False  # duplicate

        new_node = RedBlackNode(key, RED, self.nil)
        new_node.parent = parent
        if parent is self.nil:
            self.root = new_node
        elif key < parent.key:
            parent.left = new_node
        else:
            parent.right = new_node
        self._size += 1
        self._fix_after_insert(new_node)
        return True

    def _fix_after_insert(self, node):
        """Repair "red node with a red parent" violations, moving up the tree."""
        while node.parent.color == RED:
            parent = node.parent
            grandparent = parent.parent  # exists: a red parent cannot be the (black) root
            parent_is_left_child = parent is grandparent.left
            uncle = grandparent.right if parent_is_left_child else grandparent.left

            if uncle.color == RED:
                # Colour flip: push the blackness down from the grandparent.
                parent.color = BLACK
                uncle.color = BLACK
                grandparent.color = RED
                self.color_flips += 1
                node = grandparent  # the grandparent may now clash with ITS parent
                continue

            # Uncle is black: rotate. First straighten a "zig-zag" into a straight line.
            if parent_is_left_child:
                if node is parent.right:
                    node = parent
                    self._rotate_left(node)
                    parent = node.parent
                parent.color = BLACK
                grandparent.color = RED
                self._rotate_right(grandparent)
            else:
                if node is parent.left:
                    node = parent
                    self._rotate_right(node)
                    parent = node.parent
                parent.color = BLACK
                grandparent.color = RED
                self._rotate_left(grandparent)
        self.root.color = BLACK

    # --- queries --------------------------------------------------------------------

    def search(self, key):
        node = self.root
        while node is not self.nil:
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
        while pending_nodes or node is not self.nil:
            while node is not self.nil:
                pending_nodes.append(node)
                node = node.left
            node = pending_nodes.pop()
            keys.append(node.key)
            node = node.right
        return keys

    # --- validation -----------------------------------------------------------------

    def check_properties(self):
        """Test the five red-black properties separately; returns {name: True/False}."""
        return {
            "1_colors": self._all_colors_valid(),
            "2_root_black": self.root.color == BLACK,
            "3_leaves_black": self._leaves_are_black(),
            "4_no_red_red": self._no_red_node_has_a_red_child(),
            "5_black_height": self._black_height_is_consistent(),
        }

    def _real_nodes(self):
        """Every non-NIL node, found by walking the tree."""
        found = []
        pending_nodes = [self.root] if self.root is not self.nil else []
        while pending_nodes:
            node = pending_nodes.pop()
            found.append(node)
            for child in (node.left, node.right):
                if child is not self.nil and child is not None:
                    pending_nodes.append(child)
        return found

    def _all_colors_valid(self):
        return self.nil.color in (RED, BLACK) and all(
            node.color in (RED, BLACK) for node in self._real_nodes()
        )

    def _leaves_are_black(self):
        # Every missing child must be the shared NIL leaf (not None), and NIL must be black.
        every_leaf_is_nil = all(
            node.left is not None and node.right is not None for node in self._real_nodes()
        )
        return every_leaf_is_nil and self.nil.color == BLACK

    def _no_red_node_has_a_red_child(self):
        return not any(
            node.color == RED and (node.left.color == RED or node.right.color == RED)
            for node in self._real_nodes()
        )

    def _black_height_is_consistent(self):
        def black_height(node):
            """Black nodes on the way down (counting the NIL leaf), or -1 if paths disagree."""
            if node is self.nil:
                return 1
            left_height = black_height(node.left)
            right_height = black_height(node.right)
            if left_height == -1 or right_height == -1 or left_height != right_height:
                return -1
            return left_height + (1 if node.color == BLACK else 0)

        return black_height(self.root) != -1

    def validate(self):
        """Raise InvariantError unless this is a valid red-black tree.

        Checks search order, parent pointers and all five red-black properties.
        """
        self._validate_order_and_parents(self.root, self.nil, None, None)
        broken = [name for name, holds in self.check_properties().items() if not holds]
        if broken:
            raise InvariantError("red-black properties violated: " + ", ".join(broken))

    def is_valid(self):
        try:
            self.validate()
        except InvariantError:
            return False
        return True

    def _validate_order_and_parents(self, node, expected_parent, smallest_allowed, largest_allowed):
        if node is self.nil:
            return
        if node.parent is not expected_parent:
            raise InvariantError(f"wrong parent pointer at key {node.key!r}")
        if smallest_allowed is not None and node.key <= smallest_allowed:
            raise InvariantError(f"search order broken at key {node.key!r}")
        if largest_allowed is not None and node.key >= largest_allowed:
            raise InvariantError(f"search order broken at key {node.key!r}")
        self._validate_order_and_parents(node.left, node, smallest_allowed, node.key)
        self._validate_order_and_parents(node.right, node, node.key, largest_allowed)
