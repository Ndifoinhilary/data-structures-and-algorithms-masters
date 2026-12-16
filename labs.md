COME6103 Advanced DSA: All Lab
Activities (Lessons 1–6)
Instructor: Mama Nsangou Mouchili, PhD. Language for all labs: Python, as the teacher
instructed. Compiled from the lesson slides for group work.
Overview
LessonLabMain goal
1Implement and Benchmark Data
StructuresDynamic array with insert, delete,
search, access
2Implement and Benchmark Sorting
AlgorithmsQuickSort, MergeSort, HeapSort and
benchmarking
3Benchmarking Sorting Algorithms
(cache and parallel)Standard vs cache-aware vs parallel
MergeSort
4Implement AVL and Red-Black TreesSelf-balancing trees and a
height/rotation comparison
5Segment Tree Range Query
Implementationbuild, query(L, R), update(i, x)
6Graph Traversal AlgorithmsBFS, DFS, topological sort and cycle
detection
Lab 1: Implement and Benchmark Data Structures (Lesson 1)
Part 1: Implementation (40 min)
Implement a dynamic array with insert, delete, search and access.
Note: the slide in the PDF is cut off after this first bullet, so any further parts of this lab are
not visible. Check with the lecturer or the original slides for the rest.
Page 1 of 6Lab 2: Implement and Benchmark Sorting Algorithms (Lesson 2)
Objectives: implement QuickSort, MergeSort and HeapSort; benchmark them on
different dataset sizes; analyze and visualize performance differences; document findings
in a lab report.
Part 1: Implementation (60 min)
Implement QuickSort with different pivot strategies (first element, middle element,
median-of-three).
Implement MergeSort, both iterative and recursive.
Implement HeapSort with a heapify function.
Part 2: Benchmarking (40 min)
Generate random datasets with n = 1K, 10K, 100K and 1M.
Measure runtime using timeit or perf_counter .
Test on random, sorted and reverse-sorted data.
Plot performance graphs.
Part 3: Analysis and Report (20 min)
Compare theoretical vs actual performance.
Identify which algorithm performs best for each scenario.
Write conclusions about algorithm trade-offs.
Lab 3: Benchmarking Sorting Algorithms, Cache and Parallel
(Lesson 3)
Objective: measure cache efficiency and runtime performance of different sorting
implementations.
Part 1: Implementation (30 min)
Implement standard MergeSort.
Implement cache-aware MergeSort with a tunable block size.
Implement parallel MergeSort using threading.
Add timing instrumentation to each implementation.
Part 2: Profiling (40 min)
Test with datasets of 10K, 100K, 1M and 10M elements.
Page 2 of 6Profile cache performance using valgrind --tool=cachegrind .
Measure L1/L2/L3 cache hits, misses and miss rates.
Record execution time for each algorithm and dataset size.
Part 3: Analysis (20 min)
Create performance graphs (runtime vs input size).
Compare cache miss rates across implementations.
Analyze the speedup from parallelization.
Document findings in a brief technical report.
Practical tips (not from the slides): Python threads are limited by the GIL for CPU-bound
work, so multiprocessing or ProcessPoolExecutor will show real speedup. Cachegrind
is a Linux tool and, on a Python script, profiles the interpreter itself, so agree with your
lecturer on how to handle that part.
Lab 4: Implement AVL and Red-Black Trees (Lesson 4)
Objective: implement and compare self-balancing tree structures to understand their
performance trade-offs.
Part 1: AVL Tree Implementation (40 min)
Implement the AVL tree node structure with a height field.
Implement insertion with automatic rebalancing.
Implement all four rotation types (LL, RR, LR, RL).
Add balance factor calculation and validation.
Test with sequences that trigger different rotation types.
Part 2: Red-Black Tree Implementation (50 min)
Implement the Red-Black tree node with a color attribute.
Implement insertion with color flips and rotations.
Implement the fix-up procedure for property violations.
Add property validation (all 5 properties).
Test with various insertion sequences.
Part 3: Performance Comparison (20 min)
Compare tree heights after 1000, 10000 and 100000 insertions.
Page 3 of 6Measure the number of rotations performed.
Benchmark search times for both structures.
Create a visualization comparing both trees.
Document findings and recommendations.
Lab 5: Segment Tree Range Query Implementation (Lesson 5)
Objective: implement a segment tree that supports:
Build from an input array.
Range sum queries query(L, R) .
Point updates update(i, x) , which sets A[i] = x.
Tools: Python (or Java), any IDE (PyCharm, VS Code, IntelliJ), console for input and
output.
Test scenario
StepOperationExpected result
1Build on arr = [2,4,5,7,8,9]Tree built successfully
2query(1,4)24 (4+5+7+8)
3update(2, 10), which sets A[2] = 10Array becomes [2,4,10,7,8,9]
4query(1,4)29 (4+10+7+8)
Step 1: Input
Prompt the user for n (number of elements) and arr (a list of n integers).
Allocate tree = [0] * (4*n) .
Call build(arr, tree, 1, 0, n-1) .
Step 2: Queries
Repeatedly read commands of the form:
Q L R prints query(tree, 1, 0, n-1, L, R) .
U i x updates position i to x.
Test on the sample: Q 1 4 gives 24, then U 2 10 , then Q 1 4 gives 29.
Page 4 of 6During the lab, print intermediate trees and arrays to check that build, query and
update are correct.
Lab 6: Graph Traversal Algorithms (Lesson 6)
Objective: build a small graph module (adjacency list) that supports:
BFS from a chosen source (distances and parents).
DFS over all vertices (discovery and finish times).
Topological sort on directed graphs, with cycle detection.
Environment: Python (or Java), an IDE such as VS Code, PyCharm or IntelliJ, input from
the console or a simple text file.
Step 1: Graph input and adjacency list
Read n (number of vertices) and m (number of edges).
Label vertices 0..n−1 (or 1..n).
Read m edges (u, v) and populate Adj[u] (and Adj[v] if the graph is undirected).
Step 2: BFS
Ask the user for a source s.
Run BFS(s) and print vertex, dist[vertex], parent[vertex] for each reachable
vertex.
Check manually on a small graph that the distances are correct.
Use a real queue ( collections.deque ). list.pop(0) is O(n) and breaks the O(V+E)
bound.
Step 3: DFS
Run DFS across all vertices to cover all components.
Print d[u], f[u] and parent[u] for each u.
Optional: classify edges as tree, back, forward or cross based on times.
Step 4: Topological sort and DAG check
Assume a directed graph.
Implement the DFS-based method or Kahn's algorithm.
If the number of processed vertices is less than n, print: Not a DAG – topological
order does not exist.
Page 5 of 6Suggested test cases
Graph typeDescriptionWhat to verify
Undirected5–6 vertices with multiple pathsBFS distances, DFS tree/forest
DAGPrerequisite-like graph on about 6
nodesTopological order respects all
edges
With cycle1→2→3→1Algorithm reports "Not a DAG"
Page 6 of 6