# 16. Эксперимент с откатом.

class Todo:
    def __init__(self):
        self.items = []

    def add(self, text):
        self.items.append(text)


class Batch:
    def __init__(self, todo):
        self.todo = todo

    def __enter__(self):
        ...

    def __exit__(self, exc_type, exc_value, traceback):
        ...

# Оставляйте только классы Todo и Batch.
# Для запуска тестов: python -m pytest test.py.
