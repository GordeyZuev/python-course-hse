import sys
from itertools import product
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unique_tickets import Ticket


def test_equality_uses_session_and_seat():
    keys = [(1, 2), (1, 12), (2, 1), (2, 2), (10, 2)]
    for left_key, right_key in product(keys, repeat=2):
        left, right = Ticket(*left_key), Ticket(*right_key)
        assert (left == right) == (left_key == right_key), (
            f"Сравниваем билеты {left_key} и {right_key}"
        )
        assert (left != right) == (left_key != right_key)
        assert left == left


def test_equal_tickets_have_equal_stable_hashes():
    for session, seat in [(1, 2), (2, 1), (2, 12), (10, 100)]:
        left, right = Ticket(session, seat), Ticket(session, seat)
        before = hash(left)
        assert before == hash(right), "Хеши равных билетов должны совпадать"
        assert hash(left) == before, "Хеш одного билета не должен меняться"
    # У разных билетов хеши могут совпасть. Их различает равенство.


def test_set_keeps_distinct_seats_and_removes_duplicates():
    tickets = [Ticket(2, 12), Ticket(1, 20), Ticket(2, 3), Ticket(2, 12)]
    unique = set(tickets)
    assert len(unique) == 3, "Повторяется только билет (2, 12)"
    assert Ticket(2, 12) in unique, "Новый объект того же билета должен найтись"
    assert Ticket(1, 12) not in unique, "То же место на другом сеансе – другой билет"
    assert Ticket(2, 20) not in unique
    assert len(set(Ticket(1, 5) for _ in range(10))) == 1
    assert len({Ticket(1, 2), Ticket(2, 1)}) == 2


def test_strict_order_uses_numeric_session_then_seat():
    keys = [(2, 12), (1, 20), (2, 3), (10, 1), (1, 2)]
    for left_key, right_key in product(keys, repeat=2):
        assert (Ticket(*left_key) < Ticket(*right_key)) == (left_key < right_key), (
            f"Сравниваем порядок билетов {left_key} и {right_key}"
        )
    tickets = [Ticket(*key) for key in keys]
    result = sorted(tickets)
    assert [(t.session, t.seat) for t in result] == sorted(keys)
    assert [(t.session, t.seat) for t in tickets] == keys


def test_subclasses_follow_the_same_rules():
    class OnlineTicket(Ticket):
        pass

    regular = Ticket(2, 12)
    online = OnlineTicket(2, 12)
    assert regular == online and online == regular
    assert hash(regular) == hash(online)
    assert len({regular, online}) == 1
    assert Ticket(2, 3) < online
    assert OnlineTicket(1, 20) < regular
    assert not regular < online and not online < regular


def test_foreign_types_return_not_implemented():
    class TicketLike:
        session = 2
        seat = 12

    ticket = Ticket(2, 12)
    for other in [None, 12, (2, 12), TicketLike()]:
        assert ticket.__eq__(other) is NotImplemented, (
            "Для чужого типа метод равенства должен вернуть NotImplemented"
        )
        assert ticket.__lt__(other) is NotImplemented, (
            "Для чужого типа метод порядка должен вернуть NotImplemented"
        )
        assert (ticket == other) is False
        with TestCase().assertRaises(TypeError):
            ticket < other


def test_deduplication_and_sorting_together():
    keys = [(10, 2), (2, 12), (2, 3), (1, 20), (2, 12), (1, 20)]
    tickets = [Ticket(*key) for key in keys]
    result = sorted(set(tickets))
    assert [(t.session, t.seat) for t in result] == [(1, 20), (2, 3), (2, 12), (10, 2)]
    assert [(t.session, t.seat) for t in tickets] == keys


def test_hash_collisions_do_not_make_tickets_equal():
    class CollidingTicket(Ticket):
        def __hash__(self):
            return 0

    first = CollidingTicket(1, 2)
    second = CollidingTicket(1, 3)
    duplicate = CollidingTicket(1, 2)
    assert hash(first) == hash(second)
    assert first != second, "Совпадение хешей не означает равенства билетов"
    assert first == duplicate
    unique = {first, second, duplicate}
    assert len(unique) == 2, "Множество должно сохранить разные места при коллизии"
    assert [(t.session, t.seat) for t in sorted(unique)] == [(1, 2), (1, 3)]


def test_equal_numbers_are_compared_by_value():
    first = Ticket(int("1025"), int("2049"))
    duplicate = Ticket(int("1025"), int("2049"))
    assert first == duplicate, "Сравнивайте значения номеров, а не идентичность объектов int"
    assert hash(first) == hash(duplicate)
    assert not first < duplicate and not duplicate < first
    assert len({first, duplicate}) == 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
