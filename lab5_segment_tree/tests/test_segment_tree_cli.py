import io

from lab5_segment_tree.cli import run

SAMPLE_INPUT = """6
2 4 5 7 8 9
Q 1 4
U 2 10
Q 1 4
"""


def run_cli(text, trace=False):
    output = io.StringIO()
    exit_code = run(io.StringIO(text), output, trace=trace)
    return exit_code, output.getvalue()


def test_lab_sheet_session_prints_24_then_29():
    exit_code, output = run_cli(SAMPLE_INPUT)
    assert exit_code == 0
    assert output.split() == ["24", "29"]


def test_array_may_be_spread_over_several_lines():
    exit_code, output = run_cli("6\n2 4 5\n7 8 9\nQ 0 5\n")
    assert output.split() == ["35"]


def test_commands_are_case_insensitive_and_blank_lines_are_ignored():
    exit_code, output = run_cli("3\n1 2 3\n\nq 0 2\n\nu 0 10\nQ 0 2\n")
    assert output.split() == ["6", "15"]


def test_quit_stops_processing():
    exit_code, output = run_cli("3\n1 2 3\nQ 0 2\nquit\nQ 0 0\n")
    assert output.split() == ["6"]


def test_bad_commands_report_an_error_and_the_session_continues():
    exit_code, output = run_cli("3\n1 2 3\nQ 0 9\nQ 2 1\nX 1 2\nQ 1\nU a b\nQ 0 2\n")
    lines = output.strip().splitlines()
    assert lines[-1] == "6"
    assert len([line for line in lines if line.startswith("error:")]) == 5


def test_trace_mode_prints_the_array_and_tree_after_each_change():
    exit_code, output = run_cli(SAMPLE_INPUT, trace=True)
    assert "array: [2, 4, 5, 7, 8, 9]" in output
    assert "array: [2, 4, 10, 7, 8, 9]" in output
    assert "tree" in output
    assert "29" in output.split()


def test_p_command_prints_array_and_tree_on_demand():
    exit_code, output = run_cli("3\n1 2 3\nP\n")
    assert "array: [1, 2, 3]" in output and "tree" in output


def test_missing_input_is_a_clean_error_not_a_traceback():
    exit_code, output = run_cli("")
    assert exit_code == 1 and output.startswith("error:")


def test_wrong_number_of_array_values_is_a_clean_error():
    exit_code, output = run_cli("3\n1 2\n")
    assert exit_code == 1 and output.startswith("error:")


# --- the lab sheet's "Tree built successfully" confirmation ---------------------------------

def test_interactive_session_confirms_that_the_tree_was_built():
    output = io.StringIO()
    run(io.StringIO("3\n1 2 3\nQ 0 2\n"), output, interactive=True)
    assert "Tree built successfully" in output.getvalue()


def test_trace_session_confirms_that_the_tree_was_built():
    _, output = run_cli(SAMPLE_INPUT, trace=True)
    assert "Tree built successfully" in output


def test_piped_session_without_trace_prints_only_the_answers():
    _, output = run_cli(SAMPLE_INPUT)
    assert "built" not in output
