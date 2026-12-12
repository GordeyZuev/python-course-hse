import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from limited_pass import Pass, LimitedPass


def test_limits_and_independence():
    assert issubclass(LimitedPass, Pass)
    a, b = LimitedPass(2), LimitedPass(0)
    assert a.visit("Ира") is True
    assert b.visit("Макс") is False
    assert a.visit("Макс") is True
    assert a.visit("Лена") is False
    assert a.history == ["Ира", "Макс"]
    assert b.history == []


def test_parent_constructor_runs():
    class FamilyPass(Pass):
        def __init__(self):
            super().__init__()
            self.owner = "семья"

    class FamilyLimitedPass(LimitedPass, FamilyPass):
        pass

    # После LimitedPass следующим в MRO идёт FamilyPass.
    card = FamilyLimitedPass(1)
    assert getattr(card, "owner", None) == "семья", (
        "Вызовите родительский конструктор через super(): "
        "он может создавать и другие поля, кроме history"
    )
    assert card.history == []
    assert card.visit("Ира") is True
    assert card.history == ["Ира"]
    assert card.visit("Маша") is False


def test_base_method_handles_allowed_visit():
    token = object()

    class LoggedPass(Pass):
        def visit(self, name):
            super().visit(name)
            return token if len(self.history) == 1 else None

    class LoggedLimitedPass(LimitedPass, LoggedPass):
        pass

    # После LimitedPass следующим в MRO идёт LoggedPass.
    card = LoggedLimitedPass(2)
    assert card.visit("Маша") is token
    assert card.visit("Маша") is None
    assert card.visit("Маша") is False
    assert card.history == ["Маша", "Маша"]


def test_two_active_cards():
    short = LimitedPass(1)
    long = LimitedPass(3)
    assert short.visit("А") is True
    assert long.visit("Б") is True
    assert short.visit("В") is False
    assert long.visit("В") is True
    assert long.visit("Г") is True
    assert long.visit("Д") is False
    assert (short.history, long.history) == (["А"], ["Б", "В", "Г"])


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
