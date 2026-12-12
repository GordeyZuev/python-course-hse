# 11. Подборка для эфира.


class Track:
    def __init__(self, title):
        self.title = title


class Playlist:
    def __init__(self, tracks):
        self._tracks = list(tracks)

    def __len__(self):
        ...

    def __getitem__(self, index):
        ...

    def __contains__(self, track):
        ...

    def __iter__(self):
        ...


# Оставляйте только классы Track и Playlist.
# Для запуска тестов: python -m pytest test.py.
