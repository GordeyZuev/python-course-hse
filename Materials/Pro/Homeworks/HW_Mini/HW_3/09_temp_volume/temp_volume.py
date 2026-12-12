# 9. Временная громкость.

class Speaker:
    def __init__(self, volume):
        self.volume = volume


class TemporaryVolume:
    def __init__(self, speaker, level):
        self.speaker = speaker
        self.level = level

    def __enter__(self):
        ...

    def __exit__(self, exc_type, exc_value, traceback):
        ...

# Оставляйте только классы Speaker и TemporaryVolume.
# Для запуска тестов: python -m pytest test.py.
