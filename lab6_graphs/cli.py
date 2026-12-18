"""Console program for Lab 6: reads a graph and prints BFS, DFS and a topological sort.

Input format (from a file, or typed/piped on standard input):
    n m                 number of vertices and number of edges
    u v                 m lines, one edge each
    s                   optional: the BFS source (default: the first vertex)

Examples:
    uv run python -m lab6_graphs.cli graph.txt
    uv run python -m lab6_graphs.cli --directed --one-indexed graph.txt
    printf '4 3\n0 1\n1 2\n2 3\n0\n' | uv run python -m lab6_graphs.cli
Run with no file on a terminal and it asks you for each value.
"""

import argparse
import io
import sys

from lab6_graphs.graph import (
    NotADAGError,
    bfs,
    classify_edges,
    dfs,
    read_graph,
    topological_sort,
)


def run(input_stream, output_stream, directed=False, one_indexed=False, source=None, classify=False):
    """Process one graph. Returns the exit code (0 = fine, 1 = bad input)."""
    shift = 1 if one_indexed else 0  # labels shown to the user are vertex + shift

    def label(vertex):
        return vertex + shift

    try:
        graph, rest = read_graph(input_stream, directed=directed, one_indexed=one_indexed, return_rest=True)
        if source is None:
            source = int(rest[0].split()[0]) if rest else shift  # default: the first vertex
        bfs_result = bfs(graph, source - shift)
    except ValueError as problem:
        print(f"error: {problem}", file=output_stream)
        return 1

    def show(text=""):
        print(text, file=output_stream)

    show(f"BFS from {source}:")
    show("vertex distance parent")
    for vertex in bfs_result.order:  # only the reachable vertices, nearest first
        parent = bfs_result.parent[vertex]
        show(f"{label(vertex)} {bfs_result.distance[vertex]} {'-' if parent is None else label(parent)}")

    dfs_result = dfs(graph)
    show()
    show("DFS:")
    show("vertex discovery finish parent")
    for vertex in range(graph.vertex_count):
        parent = dfs_result.parent[vertex]
        show(
            f"{label(vertex)} {dfs_result.discovery[vertex]} {dfs_result.finish[vertex]} "
            f"{'-' if parent is None else label(parent)}"
        )

    if classify:
        show()
        show("Edge classification:")
        for edge_source, edge_target, kind in classify_edges(graph, dfs_result):
            show(f"{label(edge_source)} -> {label(edge_target)}: {kind}")

    if graph.directed:
        show()
        try:
            order = topological_sort(graph)
            show("Topological order: " + " ".join(str(label(vertex)) for vertex in order))
        except NotADAGError as problem:
            show(str(problem))
    return 0


def _ask_for_graph_on_terminal():
    """Prompt for every value, then return the same text a file would contain."""
    vertex_count, edge_count = input("Number of vertices n and edges m (e.g. 6 5): ").split()
    lines = [f"{vertex_count} {edge_count}"]
    for edge_number in range(1, int(edge_count) + 1):
        lines.append(input(f"Edge {edge_number} (u v): "))
    lines.append(input("BFS source vertex s: "))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Graph traversal: BFS, DFS, topological sort (Lab 6).")
    parser.add_argument("file", nargs="?", help="graph file (default: standard input)")
    parser.add_argument("--directed", action="store_true", help="edges u v go from u to v only")
    parser.add_argument("--one-indexed", action="store_true", help="vertices are numbered 1..n")
    parser.add_argument("--source", type=int, help="BFS source vertex (default: first vertex)")
    parser.add_argument("--classify", action="store_true", help="also label edges tree/back/forward/cross")
    arguments = parser.parse_args(argv)

    if arguments.file:
        with open(arguments.file) as graph_file:
            stream = io.StringIO(graph_file.read())
    elif sys.stdin.isatty():
        stream = io.StringIO(_ask_for_graph_on_terminal())
    else:
        stream = sys.stdin
    sys.exit(run(stream, sys.stdout, directed=arguments.directed, one_indexed=arguments.one_indexed,
                 source=arguments.source, classify=arguments.classify))


if __name__ == "__main__":
    main()
