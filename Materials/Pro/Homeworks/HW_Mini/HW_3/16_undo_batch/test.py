import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from undo_batch import Todo, Batch


def test_commit_and_inner_rollback():
    todo = Todo()
    items = todo.items
    with Batch(todo) as t:
        assert t is todo
        t.add("А")
        with TestCase().assertRaises(ValueError):
            with Batch(todo):
                todo.items.clear()
                todo.add("Б")
                raise ValueError()
        assert todo.items is items and items == ["А"]
        t.add("В")
    assert todo.items is items and items == ["А", "В"]


def test_outer_failure_after_inner_commit():
    todo = Todo()
    batch = Batch(todo)
    todo.add("до входа")
    items = todo.items
    error = RuntimeError("стоп")
    with TestCase().assertRaises(RuntimeError) as caught:
        with batch:
            todo.items[0] = "новое"
            with Batch(todo):
                todo.add("ещё")
            assert items == ["новое", "ещё"]
            raise error
    assert caught.exception is error
    assert todo.items is items and items == ["до входа"]


def test_restore_order_and_duplicates():
    todo = Todo()
    todo.items.extend(["эфир", "анонс", "эфир"])
    previous = todo.items
    with TestCase().assertRaises(ValueError):
        with Batch(todo):
            todo.items.reverse()
            del todo.items[:2]
            todo.add("финал")
            raise ValueError()
    assert todo.items is previous
    assert previous == ["эфир", "анонс", "эфир"]


def test_deletions_commit_on_success():
    todo = Todo()
    todo.add("проверить звук")
    items = todo.items
    with Batch(todo):
        todo.items.clear()
    assert todo.items is items and items == []


def test_exception_unwinds_to_empty_list():
    todo = Todo()
    items = todo.items
    error = LookupError("прервано")
    with TestCase().assertRaises(LookupError) as caught:
        with Batch(todo):
            todo.add("снаружи")
            with Batch(todo):
                todo.add("внутри")
                raise error
    assert caught.exception is error
    assert todo.items is items and items == []


def test_falsey_exception_still_rolls_back():
    class QuietError(Exception):
        def __bool__(self):
            return False

    todo = Todo()
    todo.add("до правок")
    items = todo.items
    error = QuietError("отмена")
    with TestCase().assertRaises(QuietError) as caught:
        with Batch(todo):
            todo.add("правка")
            raise error
    assert caught.exception is error
    assert todo.items is items
    assert items == ["до правок"], "Откат нужен при любом исключении, независимо от bool(error)"


def test_batches_for_different_lists_are_independent():
    first, second = Todo(), Todo()
    first.add("первый список")
    second.add("второй список")
    first_items, second_items = first.items, second.items
    error = ValueError("отменяем только первый список")
    with TestCase().assertRaises(ValueError) as caught:
        with Batch(first):
            first.add("отменить")
            with Batch(second):
                second.add("сохранить")
            raise error
    assert caught.exception is error
    assert first.items is first_items and second.items is second_items
    assert first_items == ["первый список"]
    assert second_items == ["второй список", "сохранить"], (
        "Откат одного списка не должен отменять успешные изменения другого"
    )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
