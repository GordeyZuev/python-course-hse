import sys
from math import isclose
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from money_sum import Money


def test_amount_and_operands():
    a, b = Money(130, "EUR"), Money(-130, "EUR")
    result = a + b
    assert isinstance(result, Money)
    assert (result.amount, result.currency) == (0, "EUR")
    restored = result + a
    assert (restored.amount, restored.currency) == (130, "EUR")
    assert (a.amount, b.amount) == (130, -130)
    zero = Money(0, "RUB")
    zero_sum = zero + zero
    assert zero_sum is not zero
    assert (zero_sum.amount, zero_sum.currency) == (0, "RUB")


def test_currency_mismatch():
    left = Money(3, "RUB")
    with TestCase().assertRaises(ValueError):
        left + Money(2, "EUR")
    zero = Money(0, "USD")
    with TestCase().assertRaises(ValueError):
        left + zero
    assert (left.amount, left.currency) == (3, "RUB")
    assert (zero.amount, zero.currency) == (0, "USD")


def test_foreign_operands_and_reflected_addition():
    left = Money(3, "RUB")
    assert left.__add__(4) is NotImplemented

    class Collector:
        def __radd__(self, amount):
            return amount.currency

    assert left + Collector() == "RUB"

    class PriceTag:
        amount = 3
        currency = "RUB"

    assert left.__add__(PriceTag()) is NotImplemented


def test_negative_total_and_inherited_money():
    class Cash(Money):
        pass

    left = Money(7, "RUB")
    right = Cash(-20, "RUB")
    result = left + right
    assert isinstance(result, Money)
    assert result is not left and result is not right
    assert (result.amount, result.currency) == (-13, "RUB")
    assert (left.amount, right.amount) == (7, -20)


def test_rubles_with_fractional_amounts():
    cases = [
        (100.50, -30.25, 70.25),
        (100, -30.25, 69.75),
        (-30.25, 100, 69.75),
        (0.1, 0.2, 0.3),
        (0.0, -2.75, -2.75),
        (-2.75, 2.75, 0.0),
        (1.234, 0.002, 1.236),
    ]
    for first, second, expected in cases:
        left, right = Money(first, "RUB"), Money(second, "RUB")
        result = left + right
        assert isinstance(result, Money)
        assert result is not left and result is not right
        assert result.currency == "RUB"
        # У float возможна небольшая погрешность, например при 0.1 + 0.2.
        assert isclose(result.amount, expected, rel_tol=1e-12, abs_tol=1e-12), (
            f"{first} ₽ + {second} ₽: ожидали {expected} ₽, получили {result.amount} ₽"
        )
        assert (left.amount, right.amount) == (first, second)


def test_equal_currency_strings_and_zero_operand():
    currency = "".join(["U", "SD"])
    other_currency = "USD"
    assert currency == other_currency and currency is not other_currency
    zero = Money(0, currency)
    amount = Money(75, other_currency)
    for left, right in [(amount, zero), (zero, amount)]:
        result = left + right
        assert result is not left and result is not right
        assert (result.amount, result.currency) == (75, "USD")
        assert (zero.amount, amount.amount) == (0, 75)


def test_self_addition_and_repeated_additions():
    amount = Money(12.5, "RUB")
    doubled = amount + amount
    assert doubled is not amount
    assert (doubled.amount, doubled.currency) == (25, "RUB")
    assert (amount.amount, amount.currency) == (12.5, "RUB")
    total = doubled + Money(-5, "RUB")
    assert (total.amount, total.currency) == (20, "RUB")
    assert (doubled.amount, doubled.currency) == (25, "RUB"), (
        "Следующее сложение не должно менять предыдущий результат"
    )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
