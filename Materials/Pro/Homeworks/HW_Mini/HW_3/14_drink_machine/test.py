import sys
from itertools import product
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drink_machine as drinks


def test_purchase_errors_have_a_common_base():
    assert issubclass(drinks.PurchaseError, Exception)
    assert issubclass(drinks.SoldOut, drinks.PurchaseError)
    assert issubclass(drinks.NotEnoughMoney, drinks.PurchaseError)
    assert drinks.NotEnoughMoney(17).missing == 17


def test_shortfall_message():
    for missing in [1, 17, 100]:
        error = drinks.NotEnoughMoney(missing)
        message = f"Не хватает {missing} ₽"
        assert error.missing == missing, "Сохраните недостающую сумму в missing"
        assert str(error) == message, "Сообщение исключения должно объяснять отказ"
        assert error.args == (message,), "Передайте сообщение родительскому конструктору"


def test_declined_purchase_and_retry():
    machine = drinks.DrinkMachine({"чай": 90, "кофе": 100}, {"чай": 0, "кофе": 1})
    machine.deposit(80)
    with TestCase().assertRaises(drinks.SoldOut):
        machine.buy("чай")
    with TestCase().assertRaises(drinks.NotEnoughMoney) as caught:
        machine.buy("кофе")
    assert caught.exception.missing == 20
    assert machine.balance == 80 and machine.stock == {"чай": 0, "кофе": 1}

    machine.deposit(20)
    machine.buy("кофе")
    assert machine.balance == 0 and machine.stock == {"чай": 0, "кофе": 0}
    assert drinks.press_button(machine, "кофе") == "Выберите другой напиток"


def test_sold_out_with_enough_money():
    machine = drinks.DrinkMachine({"чай": 35}, {"чай": 0})
    machine.deposit(50)
    with TestCase().assertRaises(drinks.SoldOut):
        machine.buy("чай")
    assert machine.balance == 50 and machine.stock == {"чай": 0}


def test_balance_carries_over_between_drinks():
    machine = drinks.DrinkMachine({"какао": 55, "чай": 35}, {"какао": 2, "чай": 1})
    assert drinks.press_button(machine, "чай") == "Добавьте 35 ₽"
    machine.deposit(89)
    assert drinks.press_button(machine, "какао") == "Заберите напиток"
    assert drinks.press_button(machine, "чай") == "Добавьте 1 ₽"
    assert machine.balance == 34 and machine.stock == {"какао": 1, "чай": 1}
    machine.deposit(1)
    assert drinks.press_button(machine, "чай") == "Заберите напиток"
    assert machine.balance == 0 and machine.stock == {"какао": 1, "чай": 0}


def test_button_reports_one_purchase_attempt():
    class Machine:
        def __init__(self, error):
            self.error = error
            self.calls = []

        def buy(self, drink):
            self.calls.append(drink)
            if self.error is not None:
                raise self.error

    class BottleSoldOut(drinks.SoldOut):
        pass

    class CardShortfall(drinks.NotEnoughMoney):
        pass

    for error, expected in [(None, "Заберите напиток"),
                            (drinks.SoldOut(), "Выберите другой напиток"),
                            (drinks.NotEnoughMoney(43), "Добавьте 43 ₽"),
                            (BottleSoldOut(), "Выберите другой напиток"),
                            (CardShortfall(5), "Добавьте 5 ₽")]:
        machine = Machine(error)
        assert drinks.press_button(machine, "сок") == expected
        assert machine.calls == ["сок"]


def test_button_propagates_unexpected_failure():
    class PaymentUnavailable(drinks.PurchaseError):
        pass

    class BrokenMachine:
        def buy(self, drink):
            raise fault

    machine = BrokenMachine()
    for fault in [RuntimeError("сломалась помпа"), PaymentUnavailable("нет связи")]:
        with TestCase().assertRaises(type(fault)) as caught:
            drinks.press_button(machine, "сок")
        assert caught.exception is fault


def test_short_purchase_sequences():
    prices = {"чай": 2, "сок": 3}
    for actions in product([1, 3, "чай", "сок"], repeat=4):
        balance = 0
        stock = {"чай": 1, "сок": 2}
        machine = drinks.DrinkMachine(prices.copy(), stock.copy())
        for action in actions:
            if isinstance(action, int):
                balance += action
                machine.deposit(action)
            else:
                price = prices[action]
                if stock[action] == 0:
                    expected = "Выберите другой напиток"
                elif balance < price:
                    expected = f"Добавьте {price - balance} ₽"
                else:
                    expected = "Заберите напиток"
                    balance -= price
                    stock[action] -= 1
                assert drinks.press_button(machine, action) == expected, actions
            assert (machine.balance, machine.stock) == (balance, stock), actions


def test_shortfall_initializes_the_next_parent():
    class LoggedPurchaseError(drinks.PurchaseError):
        def __init__(self, message):
            self.parent_message = message
            super().__init__(message)

    class LoggedShortfall(drinks.NotEnoughMoney, LoggedPurchaseError):
        pass

    # super() в NotEnoughMoney должен продолжить цепочку через LoggedPurchaseError.
    error = LoggedShortfall(23)
    assert getattr(error, "parent_message", None) == "Не хватает 23 ₽", (
        "Передайте сообщение конструктору родителя через super()"
    )
    assert error.missing == 23
    assert str(error) == "Не хватает 23 ₽"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
