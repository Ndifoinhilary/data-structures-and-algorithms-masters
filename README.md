# Data Structures and Algorithms: lab work

Lab solutions for **COME6103 Advanced Data Structures and Algorithms**
(instructor: Mama Nsangou Mouchili). The lab sheet is in [`labs.md`](labs.md).
Everything is written in Python and each lab lives in its own folder with its code,
tests, benchmark results and a README.

## The labs

| Lab | Folder | What it covers | Headline result |
|---|---|---|---|
| 1 | [`lab1_dynamic_array`](lab1_dynamic_array/README.md) | Dynamic array (doubling and shrinking): access, insert, delete, search, benchmark | Access and end operations are O(1); search and front insert/delete are O(n) |
| 2 | [`lab2_sorting`](lab2_sorting/README.md) | QuickSort (3 pivot rules), MergeSort (recursive and iterative), HeapSort | A first-element pivot is O(n²) on sorted input, about 185× slower than a middle pivot at 10K items |
| 3 | [`lab3_cache_parallel`](lab3_cache_parallel/README.md) | Standard, cache-aware and parallel MergeSort; a C port profiled with cachegrind | Threads are slower than sequential (the GIL); processes reach about 2.6× on 8 workers |
| 4 | [`lab4_trees`](lab4_trees/README.md) | AVL and red-black trees, with a height, rotation and search comparison | Equal heights on random input; on sorted input AVL is shallower (17 vs 31 levels at 100K keys) |
| 5 | [`lab5_segment_tree`](lab5_segment_tree/README.md) | Segment tree with range-sum query and point update, plus a console | The lab sheet's scenario gives 24, then 29 |
| 6 | [`lab6_graphs`](lab6_graphs/README.md) | Graph with BFS, DFS, edge classification and topological sort | A cycle prints `Not a DAG – topological order does not exist.` |

Labs 1 to 4 each have a benchmark that saves a figure to that lab's `results/` folder. Labs 2 to 4 also write their numbers there as JSON; Lab 1 only prints its table.
Labs 2, 3 and 4 also have a `REPORT.md` (see the note on reports below).

## Getting started

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 (uv will fetch it). Lab 3 also compiles a C port with `gcc`; without `gcc` its native tests are skipped and its benchmark cannot run the C part.

```
uv sync                  # create .venv and install matplotlib and pytest
uv run pytest            # run every lab's tests
uv run pytest lab4_trees # or just one lab
```

Run a lab's benchmark or program from the project root, for example:

```
uv run python -m lab1_dynamic_array.bench_dynamic_array
uv run python -m lab2_sorting.bench_sorting                   # a few minutes
uv run python -m lab3_cache_parallel.bench_lab3 --quick       # about a minute; drop --quick for the full run
uv run python -m lab4_trees.bench_trees                       # about half a minute
printf '6\n2 4 5 7 8 9\nQ 1 4\nU 2 10\nQ 1 4\n' | uv run python -m lab5_segment_tree.cli
printf '3 3\n1 2\n2 3\n3 1\n' | uv run python -m lab6_graphs.cli --directed --one-indexed
```

Each lab's README lists its files, options and design notes.

## Layout

```
labs.md                  the lab instructions
lab1_dynamic_array/      one folder per lab, each with:
  <module>.py              the implementation
  bench_*.py               benchmark (labs 1 to 4)
  tests/                   pytest tests
  results/                 benchmark figures (PNG), plus numbers (JSON) for labs 2 to 4
  README.md, REPORT.md     how to use it; findings (labs 2 to 4)
lab2_sorting/ ... lab6_graphs/
pyproject.toml           dependencies and pytest settings (uv project)
src/                     the unused scaffold that `uv init` created
```

## Testing approach

* Tests were written before the code (watch each one fail, then make it pass).
* Several tests were checked by *mutation*: I deliberately broke the code (for example, a stack instead of a queue in BFS, a missing colour flip in the red-black tree) to confirm a test fails. Tests that did not fail were strengthened.
* The sorts, trees and graph algorithms are also compared against simple reference implementations on random inputs.

## Notes

* **Reports are drafts.** The `REPORT.md` files were written with an AI assistant from measured numbers. They are meant to be rewritten in your own words and re-checked against each lab's `results/` files before submission. Explanations I did not verify are marked *(untested)*.
* **Timings are noisy.** The benchmarks were run on a shared, busy 8-core laptop (load average 3 to 11), so each timing is the best of several repeats and the load average is recorded in the results. Trust the shape of the results more than the exact seconds.
* **Lab 3 and valgrind.** valgrind is not installed here and there is no root, so I unpacked Ubuntu's `valgrind` package into a private folder to run cachegrind on the C port (Lab 3's README has the commands). The `cachegrind.py` test that needs a real valgrind is skipped when none is available, which shows as one skipped test.
* **Variable names are descriptive** on purpose (`first_index`, `scan_start`, `item_count` and so on instead of `lo`, `hi`, `n`), because the code is meant to be read and learned from.
