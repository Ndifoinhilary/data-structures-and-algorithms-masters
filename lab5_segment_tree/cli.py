"""Console program for Lab 5 (steps 1 and 2 of the lab sheet).

Input, in order:
    n                      how many numbers are in the array
    a1 a2 ... an           the numbers (may be split over several lines)
    then any number of commands, one per line:
        Q L R              print the sum of positions L..R
        U i x              set position i to x
        P                  print the array and the tree
        quit               stop (end of input also stops)

Example session (the one from the lab sheet):
    6
    2 4 5 7 8 9
    Q 1 4        ->  24
    U 2 10
    Q 1 4        ->  29

Run it with:  uv run python -m lab5_segment_tree.cli            (or add --trace)
"""

import argparse
import sys

from lab5_segment_tree.segment_tree import SegmentTree


class _InputEnded(Exception):
    pass


def _describe_state(segment_tree):
    """Lines showing the array and, node by node, the tree (for checking build/update)."""
    return [f"array: {segment_tree.to_list()}", "tree (each node: stretch covered and its sum):"] + [
        "  " + line for line in segment_tree.describe()
    ]


def _handle_command(segment_tree, words, output_stream, trace):
    """Run one command; returns False when the session should stop."""
    command = words[0].upper()
    arguments = words[1:]
    if command in ("QUIT", "EXIT"):
        return False
    if command == "Q":
        if len(arguments) != 2:
            raise ValueError("usage: Q L R")
        print(segment_tree.query(int(arguments[0]), int(arguments[1])), file=output_stream)
    elif command == "U":
        if len(arguments) != 2:
            raise ValueError("usage: U i x")
        segment_tree.update(int(arguments[0]), int(arguments[1]))
        if trace:
            print("\n".join(_describe_state(segment_tree)), file=output_stream)
    elif command == "P":
        print("\n".join(_describe_state(segment_tree)), file=output_stream)
    else:
        raise ValueError(f"unknown command {words[0]!r} (use Q L R, U i x, P or quit)")
    return True


def run(input_stream, output_stream, trace=False, interactive=False):
    """Run a whole session. Returns the process exit code (0 = fine, 1 = bad input)."""
    lines = iter(input_stream)

    def next_nonblank_line(prompt):
        while True:
            if interactive:
                print(prompt, end="", file=output_stream, flush=True)
            try:
                line = next(lines)
            except StopIteration:
                raise _InputEnded from None
            if line.strip():
                return line

    try:
        item_count = int(next_nonblank_line("Number of elements n: ").split()[0])
        if item_count < 0:
            raise ValueError("n must not be negative")
        values = []
        while len(values) < item_count:
            values += [int(token) for token in next_nonblank_line(f"Enter {item_count} integers: ").split()]
        if len(values) != item_count:
            raise ValueError(f"expected {item_count} numbers but got {len(values)}")
    except _InputEnded:
        print("error: input ended before the array was complete", file=output_stream)
        return 1
    except ValueError as problem:
        print(f"error: {problem}", file=output_stream)
        return 1

    segment_tree = SegmentTree(values)
    if interactive or trace:
        print("Tree built successfully", file=output_stream)
    if trace:
        print("\n".join(_describe_state(segment_tree)), file=output_stream)

    while True:
        try:
            line = next_nonblank_line("> ")
        except _InputEnded:
            return 0
        try:
            if not _handle_command(segment_tree, line.split(), output_stream, trace):
                return 0
        except (ValueError, IndexError) as problem:
            print(f"error: {problem}", file=output_stream)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Segment tree range-sum console (Lab 5).")
    parser.add_argument("--trace", action="store_true",
                        help="print the array and tree after building and after every update")
    arguments = parser.parse_args(argv)
    sys.exit(run(sys.stdin, sys.stdout, trace=arguments.trace, interactive=sys.stdin.isatty()))


if __name__ == "__main__":
    main()
