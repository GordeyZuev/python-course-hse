# 15. Корзина в двух вкладках.

class Cart:
    def __init__(self, items):
        self.items = list(items)

    def __add__(self, products):
        return Cart(self.items + products)

    # После первого опыта добавьте сюда метод __iadd__.

# Оставляйте только класс Cart.
# Для запуска тестов: python -m pytest test.py.
