"""Lab 6: a small graph module (adjacency list) with BFS, DFS and topological sort.

Vertices are numbered 0 .. vertex_count-1. `graph.adj[vertex]` is the list of
vertices you can reach from `vertex` by following one edge, in the order the
edges were added.
"""

from collections import deque, namedtuple

NOT_A_DAG_MESSAGE = "Not a DAG – topological order does not exist."

# distance[v]: number of edges on the shortest path from the source (None if unreachable)
# parent[v]:   the vertex we came from when we first reached v (None for the source/unreached)
# order:       the reachable vertices in the order BFS visited them
BFSResult = namedtuple("BFSResult", ["distance", "parent", "order"])

# discovery[v] / finish[v]: the clock values (1..2n) when DFS first reached v / finished with v
# parent[v]: the DFS-tree parent (None for the root of each tree)
# order:     vertices in discovery order
DFSResult = namedtuple("DFSResult", ["discovery", "finish", "parent", "order"])


class NotADAGError(ValueError):
    """Raised when a topological order was requested for a graph that has a cycle."""

    def __init__(self):
        super().__init__(NOT_A_DAG_MESSAGE)


class Graph:
    def __init__(self, vertex_count, directed=False):
        if vertex_count < 0:
            raise ValueError("vertex_count must not be negative")
        self.vertex_count = vertex_count
        self.directed = directed
        self.adj = [[] for _ in range(vertex_count)]

    def add_edge(self, source, target):
        """Add the edge source -> target (and target -> source if the graph is undirected)."""
        self.check_vertex(source)
        self.check_vertex(target)
        self.adj[source].append(target)
        if not self.directed and source != target:  # a self-loop is stored only once
            self.adj[target].append(source)

    def check_vertex(self, vertex):
        """Raise ValueError unless `vertex` is a valid vertex number."""
        if not 0 <= vertex < self.vertex_count:
            raise ValueError(f"vertex {vertex} is outside 0..{self.vertex_count - 1}")


# --- BFS ------------------------------------------------------------------------------

def bfs(graph, source):
    """Breadth-first search from `source`: shortest distances (in edges) and parents."""
    graph.check_vertex(source)
    distance = [None] * graph.vertex_count
    parent = [None] * graph.vertex_count
    distance[source] = 0
    order = []
    waiting = deque([source])  # a real queue: popleft() is O(1), list.pop(0) would be O(n)
    while waiting:
        vertex = waiting.popleft()
        order.append(vertex)
        for neighbor in graph.adj[vertex]:
            if distance[neighbor] is None:  # first time we reach this neighbor
                distance[neighbor] = distance[vertex] + 1
                parent[neighbor] = vertex
                waiting.append(neighbor)
    return BFSResult(distance, parent, order)


# --- DFS ------------------------------------------------------------------------------

def dfs(graph):
    """Depth-first search over ALL vertices (so every component is covered).

    Written with an explicit stack instead of recursion so that a very long
    path (100,000 vertices) cannot crash Python's recursion limit.
    """
    discovery = [None] * graph.vertex_count
    finish = [None] * graph.vertex_count
    parent = [None] * graph.vertex_count
    order = []
    next_neighbor_position = [0] * graph.vertex_count  # how far we got through adj[vertex]
    clock = 0

    for root in range(graph.vertex_count):
        if discovery[root] is not None:
            continue
        clock += 1
        discovery[root] = clock
        order.append(root)
        open_vertices = [root]  # the current path from the root down to where we are
        while open_vertices:
            vertex = open_vertices[-1]
            if next_neighbor_position[vertex] < len(graph.adj[vertex]):
                neighbor = graph.adj[vertex][next_neighbor_position[vertex]]
                next_neighbor_position[vertex] += 1
                if discovery[neighbor] is None:  # a new vertex: go deeper
                    parent[neighbor] = vertex
                    clock += 1
                    discovery[neighbor] = clock
                    order.append(neighbor)
                    open_vertices.append(neighbor)
            else:  # no neighbors left: this vertex is finished, step back up
                clock += 1
                finish[vertex] = clock
                open_vertices.pop()
    return DFSResult(discovery, finish, parent, order)


def _is_back_edge(result, vertex, neighbor):
    """True if the edge vertex -> neighbor points to an ancestor of vertex (or to itself).

    That is exactly what a cycle looks like to DFS: `neighbor` was discovered
    no later than `vertex` and is not finished until after `vertex` finishes.
    """
    return (
        result.discovery[neighbor] <= result.discovery[vertex]
        and result.finish[vertex] <= result.finish[neighbor]
    )


def _kind_of_non_tree_edge(result, vertex, neighbor):
    """back / forward / cross, decided purely from the DFS clock values."""
    if _is_back_edge(result, vertex, neighbor):
        return "back"  # points to an ancestor (or to itself): this closes a cycle
    if result.discovery[vertex] < result.discovery[neighbor] and result.finish[neighbor] < result.finish[vertex]:
        return "forward"  # points to a descendant that was reached some other way
    return "cross"  # points to a vertex in a different, already finished branch


def classify_edges(graph, result):
    """Label every edge tree / back / forward / cross, using the DFS `result`.

    Returns a list of (source, target, kind). In an undirected graph each edge
    is listed once, and only "tree" and "back" can occur.
    """
    classified = []
    if graph.directed:
        for vertex in range(graph.vertex_count):
            seen_targets = set()
            for neighbor in graph.adj[vertex]:
                is_tree_edge = result.parent[neighbor] == vertex and neighbor not in seen_targets
                seen_targets.add(neighbor)
                kind = "tree" if is_tree_edge else _kind_of_non_tree_edge(result, vertex, neighbor)
                classified.append((vertex, neighbor, kind))
        return classified

    # Undirected: every edge sits in adjacency lists twice (once from each end),
    # so skip the second sighting of each edge.
    already_reported_from_other_end = {}
    tree_edge_used_for_child = [False] * graph.vertex_count
    for vertex in range(graph.vertex_count):
        for neighbor in graph.adj[vertex]:
            if already_reported_from_other_end.get((neighbor, vertex), 0) > 0:
                already_reported_from_other_end[(neighbor, vertex)] -= 1
                continue
            if vertex != neighbor:
                already_reported_from_other_end[(vertex, neighbor)] = (
                    already_reported_from_other_end.get((vertex, neighbor), 0) + 1
                )
            if result.parent[neighbor] == vertex and not tree_edge_used_for_child[neighbor]:
                tree_edge_used_for_child[neighbor] = True
                kind = "tree"
            elif result.parent[vertex] == neighbor and not tree_edge_used_for_child[vertex]:
                tree_edge_used_for_child[vertex] = True
                kind = "tree"
            else:
                kind = "back"
            classified.append((vertex, neighbor, kind))
    return classified


# --- topological sort -----------------------------------------------------------------

def topological_sort(graph, method="dfs"):
    """A list of all vertices in which every edge goes from earlier to later.

    method="dfs":  order vertices by decreasing DFS finish time.
    method="kahn": repeatedly take a vertex with no unprocessed incoming edges.
    Raises NotADAGError if the graph has a cycle (no such order exists).
    """
    if method not in ("dfs", "kahn"):
        raise ValueError(f"unknown method {method!r}; use 'dfs' or 'kahn'")
    if not graph.directed:
        raise ValueError("topological sort needs a directed graph")
    if method == "kahn":
        return _topological_sort_kahn(graph)
    return _topological_sort_dfs(graph)


def _topological_sort_dfs(graph):
    result = dfs(graph)
    for vertex in range(graph.vertex_count):
        for neighbor in graph.adj[vertex]:
            if _is_back_edge(result, vertex, neighbor):
                raise NotADAGError()
    return sorted(range(graph.vertex_count), key=lambda vertex: -result.finish[vertex])


def _topological_sort_kahn(graph):
    incoming_edge_count = [0] * graph.vertex_count
    for vertex in range(graph.vertex_count):
        for neighbor in graph.adj[vertex]:
            incoming_edge_count[neighbor] += 1
    ready = deque(vertex for vertex in range(graph.vertex_count) if incoming_edge_count[vertex] == 0)
    order = []
    while ready:
        vertex = ready.popleft()
        order.append(vertex)
        for neighbor in graph.adj[vertex]:
            incoming_edge_count[neighbor] -= 1
            if incoming_edge_count[neighbor] == 0:
                ready.append(neighbor)
    if len(order) < graph.vertex_count:  # some vertices never became ready: they sit on a cycle
        raise NotADAGError()
    return order


# --- reading a graph from text --------------------------------------------------------

def read_graph(source_text, directed, one_indexed=False, return_rest=False):
    """Parse "n m" followed by m lines "u v". Blank lines are ignored.

    `source_text` may be a string or an open file. With one_indexed=True the
    vertices in the text are numbered 1..n and are shifted to 0..n-1 inside.
    With return_rest=True also returns the non-blank lines after the edges.
    """
    text = source_text if isinstance(source_text, str) else source_text.read()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("empty input: expected 'n m' on the first line")

    header = lines[0].split()
    if len(header) != 2:
        raise ValueError(f"first line must be 'n m' (vertex count and edge count), got {lines[0]!r}")
    try:
        vertex_count, edge_count = int(header[0]), int(header[1])
    except ValueError:
        raise ValueError(f"first line must contain two integers, got {lines[0]!r}") from None
    if vertex_count < 0 or edge_count < 0:
        raise ValueError("n and m must not be negative")

    edge_lines = lines[1 : 1 + edge_count]
    if len(edge_lines) < edge_count:
        raise ValueError(f"expected {edge_count} edges but found only {len(edge_lines)}")

    graph = Graph(vertex_count, directed=directed)
    shift = 1 if one_indexed else 0
    for line_number, line in enumerate(edge_lines, start=2):
        words = line.split()
        if len(words) != 2:
            raise ValueError(f"edge line {line_number} must be 'u v', got {line!r}")
        try:
            source, target = int(words[0]) - shift, int(words[1]) - shift
        except ValueError:
            raise ValueError(f"edge line {line_number} must contain two integers, got {line!r}") from None
        graph.add_edge(source, target)

    if return_rest:
        return graph, lines[1 + edge_count :]
    return graph
