import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from temp_volume import Speaker, TemporaryVolume


def test_restore_value_at_entry():
    s = Speaker(70)
    quiet = TemporaryVolume(s, 20)
    assert s.volume == 70
    s.volume = 55
    with quiet as active:
        assert active is s and s.volume == 20
        s.volume = 30
    assert s.volume == 55


def test_nested_exception():
    s = Speaker(70)
    error = ValueError("стоп")
    with TemporaryVolume(s, 20):
        with TestCase().assertRaises(ValueError) as caught:
            with TemporaryVolume(s, 0):
                assert s.volume == 0
                raise error
        assert caught.exception is error
        assert s.volume == 20
    assert s.volume == 70


def test_exception_unwinds_both_levels():
    speaker = Speaker(0)
    error = RuntimeError("прерван эфир")
    with TestCase().assertRaises(RuntimeError) as caught:
        with TemporaryVolume(speaker, 30):
            with TemporaryVolume(speaker, 40):
                speaker.volume = 10
                raise error
    assert caught.exception is error
    assert speaker.volume == 0


def test_nested_managers_for_different_speakers():
    first, second = Speaker(70), Speaker(90)
    with TemporaryVolume(first, 10) as first_active:
        assert first_active is first
        with TemporaryVolume(second, 20) as second_active:
            assert second_active is second
            assert (first.volume, second.volume) == (10, 20)
            second.volume = 35
        assert (first.volume, second.volume) == (10, 90)
    assert (first.volume, second.volume) == (70, 90), (
        "Каждый менеджер должен восстановить громкость своей колонки"
    )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
