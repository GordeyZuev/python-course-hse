# 7. Абонемент.

class Pass:
    def __init__(self):
        self.history = []

    def visit(self, name):
        self.history.append(name)
        return True


class LimitedPass(Pass):
    def __init__(self, limit):
        ...

    def visit(self, name):
        ...

# Оставляйте только классы Pass и LimitedPass.
# Для запуска тестов: python -m pytest test.py.
