"""Build and drive the C port (native/sortsim.c) from Python."""

import json
import subprocess
from pathlib import Path

NATIVE_DIR = Path(__file__).parent / "native"
BUILD_DIR = NATIVE_DIR / "build"
SOURCE = NATIVE_DIR / "sortsim.c"
FAST = BUILD_DIR / "sortsim_fast"
SIM = BUILD_DIR / "sortsim_sim"


class NativeError(RuntimeError):
    pass


def build(force=False):
    """Compile both binaries (skipped if already up to date). Returns their paths."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    for binary, flags in ((FAST, []), (SIM, ["-DSIM=1"])):
        if force or not binary.exists() or binary.stat().st_mtime < SOURCE.stat().st_mtime:
            command = ["gcc", "-O2", "-Wall", "-Wextra", "-std=c11", *flags,
                   "-o", str(binary), str(SOURCE)]
            completed = subprocess.run(command, capture_output=True, text=True)
            if completed.returncode != 0:
                raise NativeError(f"compile failed:\n{completed.stderr}")
    return {"fast": FAST, "sim": SIM}


def _run(binary, *args, timeout=1800):
    completed = subprocess.run(
        [str(binary), *map(str, args)], capture_output=True, text=True, timeout=timeout
    )
    if completed.returncode not in (0, 1) or not completed.stdout.strip():
        raise NativeError(completed.stderr.strip() or f"exit code {completed.returncode}")
    return json.loads(completed.stdout)


def run_sort(variant, item_count, block_size, seed=1):
    """Real wall-clock timing of the C sort (no simulation)."""
    return _run(FAST, variant, item_count, block_size, seed)


def run_sim(variant, item_count, block_size, seed=1):
    """Run the C sort under the cache simulator; returns hit/miss counts per level."""
    return _run(SIM, variant, item_count, block_size, seed)


def run_scan(size_bytes, passes):
    """Simulator self-check: read an array of `size_bytes` front to back `passes` times."""
    return _run(SIM, "scan", size_bytes, passes)
