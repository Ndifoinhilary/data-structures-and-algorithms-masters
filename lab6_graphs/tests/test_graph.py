import random
import time
from itertools import product

import pytest

from lab6_graphs.graph import (
    Graph,
    NotADAGError,
    bfs,
    classify_edges,
    dfs,
    read_graph,
    topological_sort,
)

NOT_A_DAG = "Not a DAG – topological order does not exist."


def make(vertex_count, edges, directed=False):
    graph = Graph(vertex_count, directed=directed)
    for vertex, neighbor in edges:
        graph.add_edge(vertex, neighbor)
    return graph


# 6 vertices, several routes between them:
#   0-1, 0-2, 1-3, 2-3, 3-4   (vertex 5 is isolated)
UNDIRECTED = make(6, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)])
# Prerequisite-style DAG: 0->1, 0->2, 1->3, 2->3, 3->4, 2->5
DAG = make(6, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 5)], directed=True)
# The lab's cycle 1->2->3->1, in 0-based labels: 0->1->2->0
CYCLE = make(3, [(0, 1), (1, 2), (2, 0)], directed=True)


# --- Graph construction ------------------------------------------------------------

def test_undirected_edge_is_stored_in_both_adjacency_lists():
    graph = make(3, [(0, 1)])
    assert graph.adj[0] == [1] and graph.adj[1] == [0] and graph.adj[2] == []


def test_directed_edge_is_stored_only_at_its_source():
    graph = make(3, [(0, 1)], directed=True)
    assert graph.adj[0] == [1] and graph.adj[1] == []


def test_adjacency_lists_keep_insertion_order():
    graph = make(4, [(0, 3), (0, 1), (0, 2)], directed=True)
    assert graph.adj[0] == [3, 1, 2]


def test_self_loop_is_stored_once_even_when_undirected():
    graph = make(2, [(1, 1)])
    assert graph.adj[1] == [1]


@pytest.mark.parametrize("vertex, neighbor", [(-1, 0), (0, 3), (3, 3)])
def test_add_edge_rejects_unknown_vertices(vertex, neighbor):
    with pytest.raises(ValueError):
        Graph(3).add_edge(vertex, neighbor)


def test_negative_vertex_count_is_rejected():
    with pytest.raises(ValueError):
        Graph(-1)


# --- BFS ------------------------------------------------------------------------------

def test_bfs_distances_and_parents_on_the_undirected_example():
    result = bfs(UNDIRECTED, 0)
    assert result.distance == [0, 1, 1, 2, 3, None]  # vertex 5 unreachable
    assert result.parent[0] is None
    assert result.parent[1] == 0 and result.parent[2] == 0
    assert result.parent[3] == 1  # first discovered via 1 (lower adjacency order)
    assert result.parent[4] == 3
    assert result.parent[5] is None


def test_bfs_order_lists_reachable_vertices_nearest_first():
    assert bfs(UNDIRECTED, 0).order == [0, 1, 2, 3, 4]


def test_bfs_from_another_source():
    assert bfs(UNDIRECTED, 4).distance == [3, 2, 2, 1, 0, None]


def test_bfs_respects_edge_direction():
    result = bfs(DAG, 3)
    assert result.distance == [None, None, None, 0, 1, None]


def test_bfs_parents_trace_back_to_the_source_along_shortest_paths():
    result = bfs(UNDIRECTED, 0)
    for vertex, distance in enumerate(result.distance):
        if distance is None:
            continue
        hop_count, current_vertex = 0, vertex
        while result.parent[current_vertex] is not None:
            assert result.distance[result.parent[current_vertex]] == result.distance[current_vertex] - 1
            current_vertex = result.parent[current_vertex]
            hop_count += 1
        assert current_vertex == 0 and hop_count == distance


@pytest.mark.parametrize("bad", [-1, 6, 100])
def test_bfs_rejects_an_unknown_source(bad):
    with pytest.raises(ValueError):
        bfs(UNDIRECTED, bad)


def _reference_distances(graph, source):
    """Bellman-Ford style relaxation: slow but obviously correct."""
    inf = float("inf")
    distance = [inf] * graph.vertex_count
    distance[source] = 0
    for _ in range(graph.vertex_count):
        for vertex in range(graph.vertex_count):
            for neighbor in graph.adj[vertex]:
                distance[neighbor] = min(distance[neighbor], distance[vertex] + 1)
    return [None if distance == inf else distance for distance in distance]


@pytest.mark.parametrize("directed", [False, True])
def test_bfs_matches_a_reference_on_random_graphs(directed):
    random_generator = random.Random(7)
    for _ in range(100):
        vertex_count = random_generator.randint(1, 12)
        edges = [(random_generator.randrange(vertex_count), random_generator.randrange(vertex_count)) for _ in range(random_generator.randint(0, 25))]
        graph = make(vertex_count, edges, directed=directed)
        source = random_generator.randrange(vertex_count)
        assert bfs(graph, source).distance == _reference_distances(graph, source)


def test_bfs_uses_a_real_queue_so_it_stays_linear_on_a_wide_graph():
    # A star puts ~200k vertices in the queue at once. With list.pop(0) every
    # dequeue would shift the whole list (quadratic); a deque makes it instant.
    vertex_count = 200_000
    star = make(vertex_count, [(0, neighbor) for neighbor in range(1, vertex_count)])
    start = time.perf_counter()
    result = bfs(star, 0)
    assert time.perf_counter() - start < 3
    assert result.distance[vertex_count - 1] == 1


# --- DFS ------------------------------------------------------------------------------

def test_dfs_times_on_a_small_directed_graph_are_exactly_as_worked_by_hand():
    graph = make(4, [(0, 1), (0, 2), (1, 3)], directed=True)
    result = dfs(graph)
    # 0 in(1) -> 1 in(2) -> 3 in(3) out(4) -> 1 out(5) -> 2 in(6) out(7) -> 0 out(8)
    assert result.discovery == [1, 2, 6, 3]
    assert result.finish == [8, 5, 7, 4]
    assert result.parent == [None, 0, 0, 1]


def test_dfs_visits_every_vertex_including_other_components():
    result = dfs(UNDIRECTED)  # vertex 5 is isolated
    assert all(distance is not None for distance in result.discovery)
    assert result.parent[5] is None


def test_dfs_start_times_come_from_label_order_for_new_trees():
    graph = make(4, [(2, 3)], directed=True)
    result = dfs(graph)
    assert result.discovery[0] < result.discovery[1] < result.discovery[2]


def test_dfs_times_are_a_permutation_of_1_to_2n():
    result = dfs(UNDIRECTED)
    assert sorted(result.discovery + result.finish) == list(range(1, 2 * UNDIRECTED.vertex_count + 1))


@pytest.mark.parametrize("directed", [False, True])
def test_dfs_intervals_obey_the_parenthesis_theorem(directed):
    random_generator = random.Random(3)
    for _ in range(50):
        vertex_count = random_generator.randint(1, 10)
        edges = [(random_generator.randrange(vertex_count), random_generator.randrange(vertex_count)) for _ in range(random_generator.randint(0, 20))]
        result = dfs(make(vertex_count, edges, directed=directed))
        for vertex, neighbor in product(range(vertex_count), repeat=2):
            if vertex == neighbor:
                continue
            vertex_discovery, vertex_finish, neighbor_discovery, neighbor_finish = result.discovery[vertex], result.finish[vertex], result.discovery[neighbor], result.finish[neighbor]
            assert vertex_discovery < vertex_finish and neighbor_discovery < neighbor_finish
            nested = (vertex_discovery < neighbor_discovery < neighbor_finish < vertex_finish) or (neighbor_discovery < vertex_discovery < vertex_finish < neighbor_finish)
            disjoint = vertex_finish < neighbor_discovery or neighbor_finish < vertex_discovery
            assert nested or disjoint, (vertex, neighbor)


def test_dfs_order_is_the_discovery_order():
    result = dfs(make(4, [(0, 1), (0, 2), (1, 3)], directed=True))
    assert result.order == [0, 1, 3, 2]


def test_dfs_does_not_hit_the_recursion_limit_on_a_very_deep_graph():
    vertex_count = 100_000  # a path 0-1-2-...: recursion depth would be 100k
    path = make(vertex_count, [(vertex, vertex + 1) for vertex in range(vertex_count - 1)], directed=True)
    result = dfs(path)
    assert result.finish[0] == 2 * vertex_count


# --- edge classification --------------------------------------------------------------

def test_directed_edges_are_classified_tree_forward_back_and_cross():
    graph = make(4, [(0, 1), (0, 2), (1, 2), (2, 0), (3, 1)], directed=True)
    kinds = {(vertex, neighbor): kind for vertex, neighbor, kind in classify_edges(graph, dfs(graph))}
    assert kinds == {
        (0, 1): "tree",
        (0, 2): "forward",  # 2 is already finished: a descendant reached via 1
        (1, 2): "tree",
        (2, 0): "back",  # 0 is still open: a cycle
        (3, 1): "cross",
    }


def test_every_edge_gets_exactly_one_class():
    graph = make(5, [(0, 1), (1, 2), (2, 0), (3, 4), (0, 2)], directed=True)
    classes = classify_edges(graph, dfs(graph))
    assert len(classes) == sum(len(neighbors) for neighbors in graph.adj)
    assert {kind for _, _, kind in classes} <= {"tree", "forward", "back", "cross"}


def test_undirected_tree_has_only_tree_edges():
    graph = make(4, [(0, 1), (1, 2), (1, 3)])
    kinds = [kind for _, _, kind in classify_edges(graph, dfs(graph))]
    assert kinds == ["tree", "tree", "tree"]


def test_undirected_triangle_has_exactly_one_back_edge():
    graph = make(3, [(0, 1), (1, 2), (2, 0)])
    kinds = [kind for _, _, kind in classify_edges(graph, dfs(graph))]
    assert kinds.count("tree") == 2 and kinds.count("back") == 1


def test_undirected_parallel_edge_counts_as_a_cycle():
    graph = make(2, [(0, 1), (0, 1)])
    kinds = [kind for _, _, kind in classify_edges(graph, dfs(graph))]
    assert kinds.count("tree") == 1 and kinds.count("back") == 1


def test_undirected_edges_are_reported_once_not_twice():
    graph = make(3, [(0, 1), (1, 2)])
    assert len(classify_edges(graph, dfs(graph))) == 2


# --- topological sort -----------------------------------------------------------------

def _respects_all_edges(graph, order):
    position = {vertex: place for place, vertex in enumerate(order)}
    return sorted(order) == list(range(graph.vertex_count)) and all(
        position[vertex] < position[neighbor]
        for vertex in range(graph.vertex_count)
        for neighbor in graph.adj[vertex]
    )


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_topological_order_respects_every_edge_of_the_prerequisite_dag(method):
    assert _respects_all_edges(DAG, topological_sort(DAG, method=method))


def test_kahn_gives_the_lowest_label_first_order_here():
    assert topological_sort(DAG, method="kahn") == [0, 1, 2, 3, 5, 4]


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_cycle_is_reported_with_the_exact_message_from_the_lab_sheet(method):
    with pytest.raises(NotADAGError) as excinfo:
        topological_sort(CYCLE, method=method)
    assert str(excinfo.value) == NOT_A_DAG


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_self_loop_is_a_cycle(method):
    with pytest.raises(NotADAGError):
        topological_sort(make(2, [(0, 1), (1, 1)], directed=True), method=method)


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_a_cycle_hidden_in_one_corner_of_a_bigger_graph_is_still_found(method):
    graph = make(7, [(0, 1), (1, 2), (3, 4), (4, 5), (5, 3), (2, 6)], directed=True)
    with pytest.raises(NotADAGError):
        topological_sort(graph, method=method)


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_empty_graph_and_edgeless_graph(method):
    assert topological_sort(Graph(0, directed=True), method=method) == []
    assert sorted(topological_sort(Graph(3, directed=True), method=method)) == [0, 1, 2]


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_random_dags_are_ordered_correctly_and_random_cyclic_graphs_are_rejected(method):
    random_generator = random.Random(11)
    for _ in range(100):
        vertex_count = random_generator.randint(2, 15)
        labels = list(range(vertex_count))
        random_generator.shuffle(labels)  # hide the order so we don't get lucky with 0..vertex_count-1
        edges = []
        for _ in range(random_generator.randint(0, 30)):
            earlier_slot, later_slot = sorted(random_generator.sample(range(vertex_count), 2))
            edges.append((labels[earlier_slot], labels[later_slot]))
        dag = make(vertex_count, edges, directed=True)
        assert _respects_all_edges(dag, topological_sort(dag, method=method))

        earlier_slot, later_slot = sorted(random_generator.sample(range(vertex_count), 2))
        earlier, later = labels[earlier_slot], labels[later_slot]
        cyclic = make(vertex_count, edges + [(later, earlier), (earlier, later)], directed=True)
        with pytest.raises(NotADAGError):
            topological_sort(cyclic, method=method)


def test_dfs_and_kahn_methods_agree_on_whether_a_graph_is_a_dag():
    random_generator = random.Random(5)
    for _ in range(200):
        vertex_count = random_generator.randint(1, 8)
        graph = make(vertex_count, [(random_generator.randrange(vertex_count), random_generator.randrange(vertex_count)) for _ in range(random_generator.randint(0, 12))], directed=True)
        outcomes = []
        for method in ("dfs", "kahn"):
            try:
                topological_sort(graph, method=method)
                outcomes.append(True)
            except NotADAGError:
                outcomes.append(False)
        assert outcomes[0] == outcomes[1]


@pytest.mark.parametrize("method", ["dfs", "kahn"])
def test_a_very_long_chain_does_not_hit_the_recursion_limit(method):
    vertex_count = 100_000
    chain = make(vertex_count, [(vertex, vertex + 1) for vertex in range(vertex_count - 1)], directed=True)
    assert topological_sort(chain, method=method) == list(range(vertex_count))


def test_topological_sort_requires_a_directed_graph():
    with pytest.raises(ValueError):
        topological_sort(UNDIRECTED)


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError):
        topological_sort(DAG, method="magic")


# --- reading graphs ---------------------------------------------------------------------

def test_read_graph_parses_n_m_and_edges():
    graph = read_graph("4 3\n0 1\n1 2\n2 3\n", directed=False)
    assert graph.vertex_count == 4 and graph.adj == [[1], [0, 2], [1, 3], [2]]


def test_read_graph_can_use_one_based_labels():
    graph = read_graph("3 3\n1 2\n2 3\n3 1\n", directed=True, one_indexed=True)
    assert graph.adj == [[1], [2], [0]]


def test_read_graph_ignores_blank_lines_and_trailing_tokens_after_the_edges():
    graph, rest = read_graph("2 1\n\n0 1\n\n1\n", directed=False, return_rest=True)
    assert graph.adj == [[1], [0]] and rest == ["1"]


@pytest.mark.parametrize(
    "text",
    ["", "3", "3 2\n0 1\n", "3 1\n0 9\n", "3 1\n0 x\n", "-1 0\n", "3 -1\n", "2 1\n0\n"],
)
def test_read_graph_rejects_malformed_input_with_a_value_error(text):
    with pytest.raises(ValueError):
        read_graph(text, directed=False)
