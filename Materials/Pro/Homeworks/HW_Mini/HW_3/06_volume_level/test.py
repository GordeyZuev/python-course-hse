import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from volume_level import Speaker


def test_volume_is_a_property_with_a_setter():
    descriptor = getattr(Speaker, "volume", None)
    assert isinstance(descriptor, property), "volume должно быть свойством"
    assert descriptor.fget is not None, "Добавьте геттер volume"
    assert descriptor.fset is not None, "Добавьте сеттер volume"


def test_initial_volume_including_boundaries():
    for value in [0, 100, 1, 99, 20.4, 20.6, 20.5, 21.5, 0.125, 99.875]:
        speaker = Speaker(value)
        assert speaker.volume == round(value), "Начальную громкость нужно округлить"
        assert speaker._volume == round(value), "Храните округлённую громкость в _volume"
        assert type(speaker.volume) is int and type(speaker._volume) is int, (
            "После round(value) громкость должна быть целым числом int"
        )


def test_changes_round_valid_values():
    speaker = Speaker(60)
    for value in [0, 100, 35, 20.4, 20.6, 20.5, 21.5, 0.125, 99.875]:
        speaker.volume = value
        assert speaker.volume == round(value), "Округляйте допустимое значение как round(value)"
        assert speaker._volume == round(value), "Сеттер должен обновлять _volume"
        assert type(speaker.volume) is int and type(speaker._volume) is int, (
            "Округлённое значение храните и возвращайте как int"
        )


def test_invalid_initial_volume():
    for value in [-1, 101, -0.01, 100.01, -0.4, 100.4]:
        with TestCase().assertRaises(ValueError):
            Speaker(value)


def test_rejected_change_preserves_previous_volume():
    speaker = Speaker(37.6)
    for value in [-1, 101, -0.01, 100.01, -0.4, 100.4]:
        with TestCase().assertRaises(ValueError):
            speaker.volume = value
        assert speaker.volume == 38, "Ошибка не должна менять прежнюю громкость"
        assert speaker._volume == 38
    speaker.volume = 80
    assert speaker.volume == 80, "После отказа можно задать допустимую громкость"


def test_speakers_have_independent_volume():
    first, second = Speaker(30), Speaker(80)
    first.volume = 12.6
    assert (first.volume, second.volume) == (13, 80)
    second.volume = 0
    assert (first.volume, second.volume) == (13, 0)

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
