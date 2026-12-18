# Lab 6: Graph Traversal

A small graph module (adjacency list) with BFS, DFS and topological sort.

| Algorithm | Gives you | Cost |
|---|---|---|
| **BFS** from a source | shortest distance (in edges) and parent of every reachable vertex | O(V + E) |
| **DFS** over all vertices | discovery time, finish time and parent of every vertex; optional edge classification | O(V + E) |
| **Topological sort** (DFS-based or Kahn's) | an order in which every edge goes from earlier to later, or "Not a DAG" | O(V + E) |

## Files

| File | Purpose |
|---|---|
| `graph.py` | `Graph`, `bfs`, `dfs`, `classify_edges`, `topological_sort`, `read_graph` |
| `cli.py` | Console program: read a graph, print BFS / DFS / topological order |
| `tests/` | Unit tests, including the three test cases suggested on the lab sheet |

## Run it

From the project root. Input format: `n m`, then `m` lines `u v`, then an optional BFS source.

```
printf '6 5\n0 1\n0 2\n1 3\n2 3\n3 4\n0\n' | uv run python -m lab6_graphs.cli
uv run python -m lab6_graphs.cli --directed --classify graph.txt
uv run python -m lab6_graphs.cli --directed --one-indexed graph.txt   # vertices 1..n
```

Options: `--directed`, `--one-indexed`, `--source S`, `--classify` (tree / back / forward / cross).
With no file and a terminal attached it asks for each value, including the source.

```
uv run pytest lab6_graphs
```

## The lab sheet's test cases

| Graph type | Description | What the tests verify |
|---|---|---|
| Undirected | 6 vertices, several routes (`0-1 0-2 1-3 2-3 3-4`, vertex 5 isolated) | BFS distances and parents; DFS covers every vertex including the isolated one |
| DAG | prerequisite-like, 6 nodes | The topological order puts every edge's source before its target (both methods) |
| With cycle | `1 -> 2 -> 3 -> 1` | Prints exactly `Not a DAG – topological order does not exist.` |

## Design notes

* **BFS uses `collections.deque`.** `list.pop(0)` is O(n) and would break the O(V+E) bound. A test runs BFS on a star graph with 200,000 vertices (where the queue gets huge) and requires it to finish in seconds.
* **DFS and the topological sort are iterative** (an explicit stack, no recursion), so a path of 100,000 vertices cannot hit Python's recursion limit. This is also tested.
* **Cycle detection:** the DFS-based method looks for a *back edge* (an edge to an ancestor that is still open). Kahn's method counts the vertices it managed to process: fewer than `n` means a cycle. A test checks the two methods agree on 200 random graphs.
* **Undirected edges** are stored in both adjacency lists, and a self-loop only once. Edge classification reports each undirected edge once and only ever calls it `tree` or `back`; a duplicate (parallel) edge counts as a cycle.
* DFS times run from 1 to 2n (a vertex's discovery and finish times are all distinct), and the tests check the parenthesis theorem: for any two vertices, their [discovery, finish] intervals are either nested or disjoint.
