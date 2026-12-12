# 5. Посылка с двух весов.

class Parcel:
    def __init__(self, grams):
        if grams <= 0:
            raise ValueError("Вес должен быть положительным")
        self.grams = grams

    @classmethod
    def from_kg(cls, kg):
        ...

# Оставляйте только класс Parcel.
# Для запуска тестов: python -m pytest test.py.
