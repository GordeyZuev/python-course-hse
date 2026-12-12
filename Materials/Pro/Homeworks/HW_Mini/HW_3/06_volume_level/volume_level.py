# 6. Громкость без сюрпризов.


class Speaker:
    def __init__(self, volume):
        self.volume = volume

    @property
    def volume(self):
        ...

    @volume.setter
    def volume(self, value):
        ...


# Оставляйте только класс Speaker.
# Для запуска тестов: python -m pytest test.py.
