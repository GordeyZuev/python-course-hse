import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ticket_numbers import TicketNumbers


def test_independent_counters():
    a, b = TicketNumbers(), TicketNumbers(40)
    assert (a(), b(), b(), a()) == (1, 40, 41, 2)


def test_zero_and_negative_start():
    for start in [0, -4, 9, 99, 2**53 + 1]:
        counter = TicketNumbers(start=start)
        assert [counter() for _ in range(12)] == list(range(start, start + 12))


def test_same_start_is_independent():
    first = TicketNumbers(7)
    assert first() == 7
    second = TicketNumbers(7)
    assert second() == 7
    assert (first(), first(), second()) == (8, 9, 8)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
