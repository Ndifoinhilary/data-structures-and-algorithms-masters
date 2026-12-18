import os
import shutil

import pytest

from lab3_cache_parallel import cachegrind

SAMPLE_STDERR = """\
==720313== Cachegrind, a high-precision tracing profiler
==720313== Command: ./native/build/sortsim_cg standard 100000 0
==720313==
--720313-- warning: L3 cache found, using its data for the LL simulation.
==720313==
==720313== I refs:        30,757,376
==720313== I1  misses:           796
==720313== LLi misses:           786
==720313== I1  miss rate:       0.00%
==720313== LLi miss rate:       0.00%
==720313==
==720313== D refs:         8,820,008  (4,572,109 rd   + 4,247,899 wr)
==720313== D1  misses:       154,961  (   80,519 rd   +    74,442 wr)
==720313== LLd misses:        13,527  (      867 rd   +    12,660 wr)
==720313== D1  miss rate:        1.8% (      1.8%     +       1.8%  )
==720313== LLd miss rate:        0.2% (      0.0%     +       0.3%  )
==720313==
==720313== LL refs:          155,757  (   81,315 rd   +    74,442 wr)
==720313== LL misses:         14,313  (    1,653 rd   +    12,660 wr)
==720313== LL miss rate:         0.0% (      0.0%     +       0.3%  )
"""


def test_parse_summary_reads_data_accesses_and_misses_without_the_commas():
    summary = cachegrind.parse_summary(SAMPLE_STDERR)
    assert summary["data_refs"] == 8_820_008
    assert summary["d1_misses"] == 154_961
    assert summary["ll_data_misses"] == 13_527


def test_parse_summary_computes_miss_rates_as_fractions():
    summary = cachegrind.parse_summary(SAMPLE_STDERR)
    assert summary["d1_miss_rate"] == pytest.approx(154_961 / 8_820_008)
    # the last level only sees the accesses that missed in D1
    assert summary["ll_data_miss_rate"] == pytest.approx(13_527 / 154_961)


def test_parse_summary_rejects_output_that_is_not_cachegrind():
    with pytest.raises(cachegrind.CachegrindError):
        cachegrind.parse_summary("==1== nothing useful here\n")


def test_missing_valgrind_gives_a_clear_error(tmp_path):
    with pytest.raises(cachegrind.CachegrindError, match="valgrind"):
        cachegrind.run_cachegrind(
            "standard", 1000, 0, valgrind=str(tmp_path / "no-such-valgrind")
        )


REAL_VALGRIND = os.environ.get("VALGRIND") or shutil.which("valgrind")


@pytest.mark.skipif(REAL_VALGRIND is None, reason="valgrind not installed (set VALGRIND to its path)")
def test_real_cachegrind_run_counts_more_accesses_for_a_bigger_input():
    small = cachegrind.run_cachegrind("standard", 2_000, 0, valgrind=REAL_VALGRIND)
    large = cachegrind.run_cachegrind("standard", 20_000, 0, valgrind=REAL_VALGRIND)
    assert large["data_refs"] > 5 * small["data_refs"]
    assert large["sorted"] is True
