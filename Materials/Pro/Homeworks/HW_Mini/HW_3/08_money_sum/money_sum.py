# 8. Деньги в одной валюте.

class Money:
    def __init__(self, amount, currency):
        self.amount = amount
        self.currency = currency

    def __add__(self, other):
        ...

# Оставляйте только класс Money.
# Для запуска тестов: python -m pytest test.py.
