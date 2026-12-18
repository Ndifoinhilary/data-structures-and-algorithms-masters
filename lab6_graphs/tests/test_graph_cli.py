import io

from lab6_graphs.cli import run

NOT_A_DAG = "Not a DAG – topological order does not exist."

UNDIRECTED_INPUT = "6 5\n0 1\n0 2\n1 3\n2 3\n3 4\n0\n"
DAG_INPUT = "6 6\n0 1\n0 2\n1 3\n2 3\n3 4\n2 5\n"
CYCLE_INPUT = "3 3\n1 2\n2 3\n3 1\n"  # the lab's 1->2->3->1 (1-based)


def run_cli(text, **kwargs):
    output = io.StringIO()
    exit_code = run(io.StringIO(text), output, **kwargs)
    return exit_code, output.getvalue()


def test_undirected_run_prints_bfs_table_for_reachable_vertices_only():
    exit_code, output = run_cli(UNDIRECTED_INPUT)
    assert exit_code == 0
    lines = output.splitlines()
    assert "BFS from 0:" in lines
    assert "0 0 -" in lines  # vertex dist parent (source has no parent)
    assert "3 2 1" in lines and "4 3 3" in lines
    assert not any(line.startswith("5 ") and "BFS" not in line and line.split()[1] == "0" for line in lines[:7])


def test_undirected_run_prints_a_dfs_table_for_every_vertex():
    exit_code, output = run_cli(UNDIRECTED_INPUT)
    section = output.split("DFS:")[1].strip().splitlines()
    rows = [line for line in section if line and line[0].isdigit()]
    assert len(rows) == 6
    assert all(len(row.split()) == 4 for row in rows)  # vertex discovery finish parent


def test_undirected_run_does_not_attempt_a_topological_sort():
    assert "Topological" not in run_cli(UNDIRECTED_INPUT)[1]


def test_source_can_be_given_as_an_option():
    exit_code, output = run_cli("3 2\n0 1\n1 2\n", source=2)
    assert "BFS from 2:" in output and "2 0 -" in output


def test_directed_dag_prints_a_valid_topological_order():
    exit_code, output = run_cli(DAG_INPUT, directed=True)
    assert exit_code == 0
    order = [int(token) for token in output.split("Topological order:")[1].split()]
    position = {vertex: place for place, vertex in enumerate(order)}
    assert sorted(order) == list(range(6))
    for source, target in [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 5)]:
        assert position[source] < position[target]


def test_cycle_prints_the_not_a_dag_message():
    exit_code, output = run_cli(CYCLE_INPUT, directed=True, one_indexed=True)
    assert exit_code == 0  # a cycle is a result, not a failure of the program
    assert NOT_A_DAG in output.splitlines()


def test_one_indexed_labels_are_echoed_back_one_indexed():
    exit_code, output = run_cli("3 2\n1 2\n2 3\n1\n", one_indexed=True)
    assert "BFS from 1:" in output and "3 2 2" in output


def test_classify_flag_lists_edge_kinds():
    exit_code, output = run_cli("3 3\n0 1\n1 2\n2 0\n", directed=True, classify=True)
    assert "0 -> 1: tree" in output and "2 -> 0: back" in output


def test_malformed_input_is_a_clean_error():
    exit_code, output = run_cli("3 2\n0 1\n")
    assert exit_code == 1 and output.startswith("error:")


def test_unknown_source_is_a_clean_error():
    exit_code, output = run_cli("3 1\n0 1\n", source=9)
    assert exit_code == 1 and output.startswith("error:")
