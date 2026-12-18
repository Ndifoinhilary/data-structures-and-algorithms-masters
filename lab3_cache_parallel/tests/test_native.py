"""Tests for the C port + cache simulator (skipped when gcc is unavailable)."""

import shutil

import pytest

from lab3_cache_parallel import native

pytestmark = pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc not installed")

LINE = 64
INT = 4


@pytest.fixture(scope="session", autouse=True)
def built():
    return native.build()


# --- the C sorts are correct --------------------------------------------------------

@pytest.mark.parametrize("variant", ["standard", "cache_aware"])
@pytest.mark.parametrize(
    "item_count, block_size",
    [(0, 1), (1, 1), (2, 1), (1000, 7), (12345, 64), (5000, 100_000), (4096, 4096)],
)
def test_fast_binary_sorts_correctly(variant, item_count, block_size):
    result = native.run_sort(variant, item_count, block_size)
    assert result["sorted"] is True
    assert result["n"] == item_count
    assert result["seconds"] >= 0


@pytest.mark.parametrize("variant", ["standard", "cache_aware"])
def test_simulator_binary_sorts_correctly_too(variant):
    assert native.run_sim(variant, 3000, 50)["sorted"] is True


def test_unknown_variant_is_an_error():
    with pytest.raises(native.NativeError):
        native.run_sort("bubble", 10, 1)


# --- the cache simulator counts correctly -------------------------------------------
# Textbook cases with known answers. Geometry (this machine): L1 32K 8-way,
# L2 256K 4-way, L3 8M 16-way, 64-byte lines, LRU.

def test_scan_that_fits_in_l1_misses_once_per_cache_line_then_always_hits():
    size, passes = 16 * 1024, 5
    r = native.run_scan(size, passes)
    lines = size // LINE
    assert r["L1"]["accesses"] == passes * (size // INT)
    assert r["L1"]["misses"] == lines  # only the first pass misses
    assert r["L1"]["hits"] == r["L1"]["accesses"] - lines
    assert r["L2"]["accesses"] == lines
    assert r["L2"]["misses"] == lines
    assert r["L3"]["accesses"] == lines
    assert r["L3"]["misses"] == lines


def test_scan_bigger_than_l1_but_inside_l2_thrashes_l1_and_hits_l2_on_repeat():
    size, passes = 128 * 1024, 2
    lines = size // LINE
    r = native.run_scan(size, passes)
    # Cycling through more lines than a set holds defeats LRU completely.
    assert r["L1"]["misses"] == passes * lines
    assert r["L2"]["accesses"] == passes * lines
    assert r["L2"]["misses"] == lines  # second pass is served by L2
    assert r["L2"]["hits"] == lines
    assert r["L3"]["accesses"] == lines
    assert r["L3"]["misses"] == lines


def test_scan_bigger_than_l3_misses_in_every_level_on_every_pass():
    size, passes = 32 * 1024 * 1024, 2
    lines = size // LINE
    r = native.run_scan(size, passes)
    for level in ("L1", "L2", "L3"):
        assert r[level]["misses"] == passes * lines, level


def test_each_level_is_only_accessed_when_the_level_above_misses():
    r = native.run_sim("standard", 20_000, 1)
    assert r["L2"]["accesses"] == r["L1"]["misses"]
    assert r["L3"]["accesses"] == r["L2"]["misses"]
    for level in ("L1", "L2", "L3"):
        assert r[level]["hits"] + r[level]["misses"] == r[level]["accesses"]


def test_simulated_cache_counts_are_deterministic_for_a_given_seed():
    def counts(seed):
        r = native.run_sim("cache_aware", 5000, 64, seed=seed)
        return {level: r[level] for level in ("L1", "L2", "L3")}  # not wall-clock time

    assert counts(5) == counts(5)
    assert counts(5) != counts(6)  # a different input really is a different trace


# --- the point of the lab: blocking reduces cache misses --------------------------

def test_a_cache_sized_block_causes_far_fewer_l1_misses_than_no_blocking():
    item_count = 1 << 18  # 1 MiB of ints (x2 with scratch): bigger than L1 and L2
    unblocked = native.run_sim("cache_aware", item_count, 1)["L1"]["misses"]
    blocked = native.run_sim("cache_aware", item_count, 1024)["L1"]["misses"]  # 4 KiB blocks
    assert blocked < 0.7 * unblocked
