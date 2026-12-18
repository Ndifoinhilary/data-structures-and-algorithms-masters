# Lab 4 report: AVL vs red-black trees (DRAFT)

> **Draft written with an AI assistant. Rewrite it in your own words** and re-check
> every number against `results/lab4_results.json` before handing it in. Statements
> marked *(untested)* are explanations I did not verify by experiment.

## What was measured

Both trees were built from the keys 0..n-1 inserted in **random**, **ascending**
and **descending** order, for n = 1,000, 10,000 and 100,000. For each tree:
height, number of rotations, build time (best of 5) and search time (50,000
random lookups, best of 5). Every tree was validated after being built.
Python 3.14.7, one machine that was **busy** (load average about 5 on 8 cores
while measuring), so timings are noisy; heights and rotation counts are exact
and repeatable.

Pictures: `results/lab4_comparison.png` (all measurements) and
`results/lab4_trees.png` (both trees drawn after the same 15 insertions).

## Results

Height (nodes on the longest path) after n insertions. Bounds are the
theoretical worst cases (AVL 1.4405 log2(n+2) - 0.3277; red-black 2 log2(n+1)).

| Order | n | AVL | Red-black | AVL bound | RB bound |
|---|---:|---:|---:|---:|---:|
| random | 1,000 | 12 | 12 | 14.0 | 19.9 |
| random | 10,000 | 16 | 16 | 18.8 | 26.6 |
| random | 100,000 | 20 | 20 | 23.6 | 33.2 |
| ascending | 1,000 | 10 | 17 | 14.0 | 19.9 |
| ascending | 10,000 | 14 | 24 | 18.8 | 26.6 |
| ascending | 100,000 | 17 | 31 | 23.6 | 33.2 |
| descending | 100,000 | 17 | 31 | 23.6 | 33.2 |

(Descending gives the same heights as ascending for every n.)

Rotations (an LR/RL case counts as two) for n = 100,000:

| Order | AVL | Red-black | Red-black / AVL |
|---|---:|---:|---:|
| random | 69,976 | 58,241 | 0.83 |
| ascending | 99,983 | 99,969 | 1.00 |
| descending | 99,983 | 99,969 | 1.00 |

Red-black trees also did 51,416 colour flips on the random input.

Timings at n = 100,000 (noisy machine):

| Order | Build AVL | Build RB | Search AVL | Search RB |
|---|---:|---:|---:|---:|
| random | 0.858 s | 0.249 s | 1.28 us | 1.42 us |
| ascending | 0.630 s | 0.226 s | 1.08 us | 1.35 us |
| descending | 0.681 s | 0.234 s | 1.08 us | 1.49 us |

## Findings

1. **On random input the two trees end up the same height** (12, 16, 20), well
   below both worst-case bounds.
2. **On sorted input AVL is clearly shallower**: 17 vs 31 levels at n = 100,000.
   The red-black height (31) is within about 7% of its theoretical worst case
   (33.2), so sorted input comes close to showing the weak side of red-black's
   looser balancing. AVL (17) stays well under its tighter bound (23.6).
3. **Rotations:** on random input red-black used about 17% fewer rotations
   (0.83 to 0.84 of AVL's at every size). On sorted input both need roughly one
   rotation per insertion (about n), so there is no difference.
4. **Search:** red-black took 11% to 38% longer than AVL in 8 of the 9 cases; at
   n = 1,000 ascending they tie (red-black took 0.98 times as long). On sorted input this matches the extra depth of red-black. On
   random input the heights are equal and red-black was still 11 to 27% slower,
   so the height alone does not explain it. A possible cause is the extra work
   per step in my implementation, such as comparing against the `nil` sentinel
   *(untested)*. These gaps are small enough that the busy machine could account
   for part of them, so I would not treat them as firm.
5. **Build time:** red-black was 2.4 to 4.1 times faster to build in my Python
   code. My guess is that the AVL version recomputes heights recursively on
   every insertion while red-black only fixes up near the bottom *(untested)*.
   This is a property of these two implementations; a C implementation could
   differ.

## Recommendations

* If the workload is **lookup-heavy** (many searches, few inserts), choose **AVL**:
  it is at least as shallow, and was faster to search here.
* If the workload has **many inserts and deletes**, choose **red-black**: it did
  fewer rotations on random input, and in this Python code it built faster. (Deletion was not
  implemented in this lab, so that part is general theory, not a measurement.)
* For **sorted or nearly sorted input** and lookups, AVL gave the shallower tree.

## Limitations

* Timings come from a busy, shared machine; only the shape of the results is reliable, not the exact microseconds.
* Only insertion and search were implemented and measured (as the lab sheet asks); deletion would change the rotation story.
* Keys were integers 0..n-1; other key types would change the comparison cost.
* Pure-Python trees: the constant factors say little about trees written in C or Rust.
