# 4. Почему микрофон всё ещё в эфире?

class Channel:
    # Сначала запустите пример из условия на этом классе.
    def __init__(self, name):
        self.name = name
        self.muted = False

    def indicator(self):
        return "MUTE" if self.muted else "ON AIR"

# Оставляйте только класс Channel.
# Для запуска тестов: python -m pytest test.py.
