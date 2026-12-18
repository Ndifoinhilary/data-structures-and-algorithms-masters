"""Run the C sorts under the real `valgrind --tool=cachegrind` and read its summary.

Cachegrind models two data-cache levels: D1 (first level) and LL (the last level,
set here to this machine's L3). It has no separate L2, so the L2 numbers in the
report come from the simulator instead.

The C program is built *statically* (`-static`) so cachegrind does not need the
C library's debug symbols to follow it.

Usage from the project root (a valgrind that was unpacked without root needs
VALGRIND_LIB pointing at its libexec/valgrind folder):

    uv run python -m lab3_cache_parallel.cachegrind --valgrind /path/to/valgrind
"""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from lab3_cache_parallel.native import BUILD_DIR, SOURCE

PROGRAM = BUILD_DIR / "sortsim_cg"
RESULTS_PATH = Path(__file__).parent / "results" / "lab3_cachegrind.json"

# This machine's caches (see `lscpu`): L1d 32 KiB 8-way, L3 8 MiB 16-way, 64-byte lines.
D1_SETTING = "--D1=32768,8,64"
LL_SETTING = "--LL=8388608,16,64"

# (variant, block size) pairs profiled by main(); block size 0 means "not used".
CONFIGURATIONS = [("standard", 0), ("cache_aware", 1), ("cache_aware", 2048), ("cache_aware", 32768)]
SIZES = [10_000, 100_000, 1_000_000, 10_000_000]


class CachegrindError(RuntimeError):
    pass


def build_program(force=False):
    """Compile the static, debug-info build used under cachegrind."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if force or not PROGRAM.exists() or PROGRAM.stat().st_mtime < SOURCE.stat().st_mtime:
        command = ["gcc", "-O2", "-g", "-std=c11", "-static", "-o", str(PROGRAM), str(SOURCE)]
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode != 0:
            raise CachegrindError(f"compile failed:\n{completed.stderr}")
    return PROGRAM


def _number_after(label, text):
    match = re.search(rf"^==\d+== {re.escape(label)}:\s+([\d,]+)", text, re.MULTILINE)
    if match is None:
        raise CachegrindError(f"cachegrind output has no '{label}' line; was it really cachegrind?")
    return int(match.group(1).replace(",", ""))


def parse_summary(stderr_text):
    """Turn cachegrind's summary into numbers (counts, plus miss rates as fractions)."""
    data_refs = _number_after("D refs", stderr_text)
    d1_misses = _number_after("D1  misses", stderr_text)
    ll_data_misses = _number_after("LLd misses", stderr_text)
    return {
        "data_refs": data_refs,
        "d1_misses": d1_misses,
        "ll_data_misses": ll_data_misses,
        "d1_miss_rate": d1_misses / data_refs,
        # the last level only sees the accesses that missed in D1
        "ll_data_miss_rate": ll_data_misses / d1_misses if d1_misses else 0.0,
    }


def run_cachegrind(variant, item_count, block_size, valgrind="valgrind", valgrind_lib=None, seed=1):
    """Profile one configuration; returns the parsed summary plus the program's own JSON."""
    program = build_program()
    environment = dict(os.environ)
    if valgrind_lib:
        environment["VALGRIND_LIB"] = str(valgrind_lib)
    command = [valgrind, "--tool=cachegrind", "--cache-sim=yes", D1_SETTING, LL_SETTING,
               "--cachegrind-out-file=/dev/null", str(program), variant, str(item_count),
               str(block_size), str(seed)]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, env=environment, timeout=3600)
    except FileNotFoundError:
        raise CachegrindError(f"could not run {valgrind!r}: valgrind is not installed there") from None
    if completed.returncode != 0:
        raise CachegrindError(f"cachegrind failed (exit {completed.returncode}):\n{completed.stderr[-2000:]}")
    summary = parse_summary(completed.stderr)
    summary.update(json.loads(completed.stdout))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Profile the C sorts with cachegrind (Lab 3, part 2).")
    parser.add_argument("--valgrind", default="valgrind", help="path to the valgrind executable")
    parser.add_argument("--valgrind-lib", default=None,
                        help="VALGRIND_LIB, needed only for a valgrind unpacked without root")
    parser.add_argument("--max-size", type=int, default=SIZES[-1])
    arguments = parser.parse_args(argv)

    results = {}
    for variant, block_size in CONFIGURATIONS:
        name = variant if variant == "standard" else f"{variant}_B{block_size}"
        results[name] = {}
        for item_count in (size for size in SIZES if size <= arguments.max_size):
            summary = run_cachegrind(variant, item_count, block_size,
                                     arguments.valgrind, arguments.valgrind_lib)
            results[name][str(item_count)] = summary
            print(f"{name:<20} n={item_count:>10,}  D refs {summary['data_refs']:>14,}  "
                  f"D1 miss {summary['d1_miss_rate']:6.2%}  LL misses {summary['ll_data_misses']:>11,}",
                  flush=True)
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2))
    print(f"Saved {RESULTS_PATH}")


if __name__ == "__main__":
    main()
