# Lab 4: AVL and Red-Black Trees

Two self-balancing binary search trees, plus a benchmark that compares them.

| File | Purpose |
|---|---|
| `avl.py` | `AVLTree`: height field on every node, balance factor, the four rotations (LL, RR, LR, RL), `validate()` |
| `red_black.py` | `RedBlackTree`: red/black colours, a shared `nil` sentinel, insertion fix-up, `check_properties()` for all 5 properties, `validate()` |
| `errors.py` | `InvariantError`, raised when a tree breaks one of its rules |
| `bench_trees.py` | The comparison: heights, rotation counts, search times, pictures |
| `tests/` | Unit tests, one file per tree plus one for the benchmark helpers |
| `results/` | `lab4_results.json` (the numbers), `lab4_comparison.png`, `lab4_trees.png` |
| `REPORT.md` | Findings and recommendations (a draft: rewrite it in your own words) |

## How the trees work (short version)

**AVL.** Every node remembers its height. After each insertion, walking back up,
we compute each node's *balance factor* (left height minus right height). If it
becomes +2 or -2 the node is out of balance, and one of four fixes applies:

| Case | Where the new key went | Fix |
|---|---|---|
| LL | left child's left side | one right rotation |
| RR | right child's right side | one left rotation |
| LR | left child's right side | left rotation on the child, then right rotation |
| RL | right child's left side | right rotation on the child, then left rotation |

**Red-black.** Every node is red or black, and five rules hold:

1. every node is red or black
2. the root is black
3. the leaves (the `nil` sentinel) are black
4. a red node has no red child
5. every path from a node down to a leaf has the same number of black nodes

A new node starts red. If its parent is red (breaking rule 4), the fix-up looks at the
uncle: a red uncle means *recolour* and move up; a black uncle means *rotate* (once or twice) and stop.

## Run it

From the project root:

```
uv run pytest lab4_trees                  # tests
uv run python -m lab4_trees.bench_trees   # comparison, about half a minute
```

```python
from lab4_trees.avl import AVLTree
from lab4_trees.red_black import RedBlackTree

tree = AVLTree()
for key in (30, 20, 10):      # a left-left chain: triggers one right rotation
    tree.insert(key)
print(tree.rotations)         # {'LL': 1, 'RR': 0, 'LR': 0, 'RL': 0}
tree.validate()               # raises InvariantError if anything is wrong
```

## What counts as "height" and "rotation" here

* **Height** is the number of nodes on the longest root-to-leaf path (one node has height 1). The benchmark compares it with the textbook worst-case bounds: AVL `1.4405 * log2(n + 2) - 0.3277`, red-black `2 * log2(n + 1)`. A test requires measured heights never to exceed them.
* **Rotation count**: every single rotation counts once, so an LR or RL case counts as **two** (`rotation_count`). `rotations` keeps the per-case tally (LR and RL each appear once there).
* Every measured tree is validated first (`validate()`), so numbers are never reported for a broken tree.
