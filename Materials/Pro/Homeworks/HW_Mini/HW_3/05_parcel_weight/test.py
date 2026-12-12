import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parcel_weight import Parcel


def test_conversion():
    for kg, grams in [(1.001, 1001), (1.025, 1025), (0.001, 1), (2, 2000)]:
        result = Parcel.from_kg(kg)
        assert type(result.grams) is int
        assert result.grams == grams
    for kg in [0, -1]:
        with TestCase().assertRaises(ValueError):
            Parcel.from_kg(kg)


def test_subclass_constructor():
    class Express(Parcel):
        def __init__(self, grams):
            super().__init__(grams)
            self.label = f"{grams} г"

    result = Express.from_kg(0.125)
    assert isinstance(result, Express)
    assert result.label == "125 г"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
