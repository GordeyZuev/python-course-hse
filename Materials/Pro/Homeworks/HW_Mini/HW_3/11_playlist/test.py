import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playlist import Playlist, Track


def test_all_four_methods_are_defined():
    for name in ["__len__", "__getitem__", "__contains__", "__iter__"]:
        assert callable(Playlist.__dict__.get(name)), (
            f"Добавьте {name}: в этой задаче каждый метод реализуется явно"
        )


def test_length_and_indexing_keep_original_tracks():
    intro, song = Track("Вступление"), Track("Ночной эфир")
    finale = Track("Финал")
    tracks = [intro, song, finale, intro]
    playlist = Playlist(tracks)
    assert len(playlist) == 4, "Повторы тоже входят в длину подборки"
    for index in range(-len(tracks), len(tracks)):
        assert playlist[index] is tracks[index], "Верните трек именно по указанному индексу"
    for index in [-5, 4, 10]:
        with TestCase().assertRaises(IndexError):
            playlist[index]
    assert tracks == [intro, song, finale, intro]


def test_membership_does_not_compare_titles():
    first, second = Track("Эфир"), Track("Эфир")
    playlist = Playlist([first])
    assert first in playlist
    assert second not in playlist, "Одинаковое название не делает треки одним объектом"
    assert "Эфир" not in playlist
    assert None not in playlist
    assert list(playlist) == [first], "Поиск не должен удалять треки"


def test_repeated_traversals_preserve_order_and_duplicates():
    intro, song = Track("Вступление"), Track("Ночной эфир")
    tracks = [intro, song, intro]
    playlist = Playlist(tracks)
    for _ in range(3):
        result = list(playlist)
        assert len(result) == len(tracks)
        assert all(got is expected for got, expected in zip(result, tracks))
    assert tracks == [intro, song, intro]
    assert playlist[0] is intro


def test_two_iterators_move_independently():
    intro, song = Track("Вступление"), Track("Ночной эфир")
    playlist = Playlist([intro, song, intro])
    player = iter(playlist)
    assert next(player) is intro
    editor = iter(playlist)
    assert next(editor) is intro
    assert next(player) is song, "Новый обход сбросил позицию первого"
    assert song in playlist
    assert playlist[0] is intro
    assert next(editor) is song
    assert next(player) is intro
    assert next(editor) is intro
    for iterator in [player, editor]:
        for _ in range(2):
            with TestCase().assertRaises(StopIteration):
                next(iterator)
    assert list(playlist) == [intro, song, intro], "Подборку можно обойти ещё раз"


def test_nested_traversals_visit_every_pair():
    tracks = [Track("А"), Track("Б")]
    playlist = Playlist(tracks)
    pairs = [(left.title, right.title) for left in playlist for right in playlist]
    assert pairs == [("А", "А"), ("А", "Б"), ("Б", "А"), ("Б", "Б")]


def test_empty_and_single_track():
    empty = Playlist([])
    assert len(empty) == 0
    assert Track("А") not in empty
    assert list(empty) == []
    for index in [-1, 0]:
        with TestCase().assertRaises(IndexError):
            empty[index]
    with TestCase().assertRaises(StopIteration):
        next(iter(empty))
    track = Track("А")
    single = Playlist([track])
    assert len(single) == 1
    assert single[0] is single[-1] is track
    assert track in single
    assert list(single) == [track]

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
