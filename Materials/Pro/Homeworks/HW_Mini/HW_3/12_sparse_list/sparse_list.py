# 12. Разреженный список.

class SparseList:
    def __init__(self):
        self._items = {}
        self._length = 0

    def __len__(self):
        ...

    def __getitem__(self, index):
        ...

    def __setitem__(self, index, value):
        ...

# Оставляйте только класс SparseList.
# Для запуска тестов: python -m pytest test.py.
