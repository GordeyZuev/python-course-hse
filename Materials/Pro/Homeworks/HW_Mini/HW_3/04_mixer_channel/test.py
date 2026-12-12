import sys
from pathlib import Path
from types import MemberDescriptorType
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mixer_channel import Channel


def test_typo_is_rejected_at_assignment():
    channel = Channel("Ведущий")
    for field in ("muetd", "volume"):
        with TestCase().assertRaises(AttributeError):
            setattr(channel, field, True)
        assert not hasattr(channel, field)
        assert channel.indicator() == "ON AIR"


def test_channels_can_be_edited_independently():
    host, guest = Channel("Первый"), Channel("Второй")
    assert host.muted is False and guest.muted is False
    host.name = "Ведущий"
    host.muted = True
    assert (host.name, host.indicator()) == ("Ведущий", "MUTE")
    assert (guest.name, guest.indicator()) == ("Второй", "ON AIR")
    host.muted = False
    assert host.indicator() == "ON AIR"


def test_only_the_two_channel_fields_have_slots():
    assert not hasattr(Channel("Эфир"), "__dict__")
    slots = {name for name, value in vars(Channel).items()
             if isinstance(value, MemberDescriptorType)}
    assert slots == {"name", "muted"}, "Объявите слоты для name и muted"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
