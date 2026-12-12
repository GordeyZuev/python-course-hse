# 2. Одна рассылка.

class Mailbox:
    def __init__(self):
        self.messages = []

    def send(self, text):
        self.messages.append(text)


def notify_all(recipients, text):
    ...

# Оставляйте только класс Mailbox и функцию notify_all.
# Для запуска тестов: python -m pytest test.py.
