#!/usr/bin/env bash
# Profile the C port of the sorts with the real `valgrind --tool=cachegrind`.
#
#   ./scripts/cachegrind.sh [item_count]   (default item_count = 1,000,000)
#
# Needs valgrind:  sudo apt install valgrind
# NOT run during development of this lab: valgrind was not installed on the
# machine and there was no root access. The simulator in native/sortsim.c
# (see REPORT.md) was used instead; this script lets you cross-check it.
#
# Why profile the C port and not `valgrind python sort.py`? Python lists hold
# pointers to heap-allocated int objects and the interpreter's own memory
# traffic dwarfs the list's, so cachegrind on Python mostly measures CPython.
# (You can still try:  valgrind --tool=cachegrind python -m lab3_cache_parallel.bench_lab3 --quick)
#
# cachegrind models two data-cache levels: D1 (first level) and LL (the
# last-level cache, i.e. L3 here). Use --D1/--LL to match your CPU.
set -euo pipefail
cd "$(dirname "$0")/.."

command -v valgrind >/dev/null || { echo "valgrind not found: sudo apt install valgrind" >&2; exit 1; }

item_count="${1:-1000000}"
mkdir -p native/build
gcc -O2 -g -std=c11 -o native/build/sortsim_cg native/sortsim.c   # -g gives cg_annotate source lines

for configuration in "standard 0" "cache_aware 1" "cache_aware 2048" "cache_aware 32768"; do
    read -r variant block <<<"$configuration"
    output_file="native/build/cachegrind.${variant}.${block}.out"
    echo "=== ${variant} block=${block} item_count=${item_count} ==="
    valgrind --tool=cachegrind --cache-sim=yes \
        --D1=32768,8,64 --LL=8388608,16,64 \
        --cachegrind-out-file="$output_file" \
        ./native/build/sortsim_cg "$variant" "$item_count" "$block" >/dev/null
    cg_annotate "$output_file" | head -25
done
