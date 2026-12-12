import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from free_places import Enrollment


def test_current_capacity():
    group = Enrollment(2)
    assert group.free_places == 2
    group.enroll()
    assert group.free_places == 1
    group.enroll()
    assert group.free_places == 0
    group.enroll()
    assert group.free_places == 0
    assert Enrollment(0).free_places == 0

    large = Enrollment(30)
    large.enroll()
    assert large.free_places == 29
    large.capacity = 32
    assert large.free_places == 31


def test_read_only():
    with TestCase().assertRaises(AttributeError):
        Enrollment(3).free_places = 8


def test_reading_does_not_change_the_group():
    first, second = Enrollment(5), Enrollment(8)
    first.enrolled = 2
    second.enrolled = 1
    for _ in range(3):
        assert (first.free_places, second.free_places) == (3, 7)
        assert (first.capacity, first.enrolled) == (5, 2), (
            "Чтение free_places не должно менять данные группы"
        )
    first.capacity = 6
    first.enrolled = 4
    assert first.free_places == 2, "Свойство должно учитывать текущие данные"
    assert second.free_places == 7, "Данные разных групп независимы"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
