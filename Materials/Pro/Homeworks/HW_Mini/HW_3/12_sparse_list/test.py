import sys
from itertools import product
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sparse_list import SparseList


def test_sparse_updates():
    xs = SparseList()
    assert len(xs) == 0
    xs[100_000] = 0
    assert len(xs) == 100_001
    assert xs._items == {}
    xs[5] = 3
    xs[100_000] = -1
    xs[5] = 8
    assert (xs[0], xs[5], xs[99_999], xs[100_000]) == (0, 8, 0, -1)
    assert xs._items == {5: 8, 100_000: -1}
    xs[100_000] = 0
    assert xs._items == {5: 8}
    assert (len(xs), xs[100_000]) == (100_001, 0)


def test_bounds_and_independent_instances():
    xs, other = SparseList(), SparseList()
    with TestCase().assertRaises(IndexError):
        xs[0]
    xs[0] = 7
    assert len(xs) == 1
    assert len(other) == 0 and other._items == {}
    for i in [-2, -1, 1, 10]:
        with TestCase().assertRaises(IndexError):
            xs[i]
    for i, value in [(-1, 9), (-2, 0)]:
        with TestCase().assertRaises(IndexError):
            xs[i] = value
    assert len(xs) == 1 and xs._items == {0: 7}


def check_writes(operations):
    xs = SparseList()
    values = []
    for index, value in operations:
        if index >= len(values):
            values.extend([0] * (index + 1 - len(values)))
        values[index] = value
        xs[index] = value
        assert len(xs) == len(values), operations
        assert [xs[i] for i in range(len(values))] == values, operations
        assert xs._items == {i: v for i, v in enumerate(values) if v}, operations


def test_writes_against_small_list():
    check_writes([(0, 0), (3, 5), (1, -3), (3, 8), (9, 0), (1, 0)])


def test_short_write_sequences():
    writes = list(product([0, 2, 4], [-1, 0, 1]))
    for operations in product(writes, repeat=3):
        check_writes(operations)


def test_distant_write_does_not_allocate_the_gap():
    import tracemalloc

    xs = SparseList()
    tracing = tracemalloc.is_tracing()
    if not tracing:
        tracemalloc.start()
    try:
        # Миллион ссылок в обычном списке занимает несколько мегабайт.
        tracemalloc.reset_peak()
        before, _ = tracemalloc.get_traced_memory()
        xs[1_000_000] = 3
        _, peak = tracemalloc.get_traced_memory()
    finally:
        if not tracing:
            tracemalloc.stop()
    assert peak - before < 512 * 1024, "При записи выделена память под пропуски"
    assert xs._items == {1_000_000: 3}
    assert len(xs) == 1_000_001 and xs[999_999] == 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
