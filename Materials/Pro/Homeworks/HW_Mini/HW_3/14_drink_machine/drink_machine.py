# 14. Автомат с напитками.

# Объявите здесь PurchaseError, SoldOut и NotEnoughMoney.


class DrinkMachine:
    def __init__(self, prices, stock):
        self.prices = dict(prices)
        self.stock = dict(stock)
        self.balance = 0

    def deposit(self, amount):
        self.balance += amount

    def buy(self, drink):
        price = self.prices[drink]
        # Проверьте остаток напитка и внесённую сумму.

        self.balance -= price
        self.stock[drink] -= 1


def press_button(machine, drink):
    ...

# Оставляйте только классы PurchaseError, SoldOut, NotEnoughMoney, DrinkMachine и функцию press_button.
# Для запуска тестов: python -m pytest test.py.
