import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shared_cart import Cart


def test_checkout_sees_every_update():
    cart = Cart([])
    checkout = cart
    cart += ["микрофон", "кабель"]
    assert cart is checkout
    assert checkout.items == ["микрофон", "кабель"]
    checkout += ["кабель", "стойка", "кабель"]
    assert cart is checkout
    assert cart.items == ["микрофон", "кабель", "кабель", "стойка", "кабель"]


def test_empty_delivery_keeps_the_cart():
    for items in [[], ["микрофон"]]:
        cart = Cart(items)
        checkout = cart
        cart += []
        assert cart is checkout
        assert cart.items == items


def test_preview_is_independent_in_both_directions():
    cart = Cart(["микрофон"])
    checkout = cart
    preview = cart + ["стойка"]
    assert isinstance(preview, Cart) and preview is not cart
    assert cart.items == ["микрофон"]
    preview += ["чехол"]
    cart += ["кабель"]
    assert checkout is cart
    assert cart.items == ["микрофон", "кабель"]
    assert preview.items == ["микрофон", "стойка", "чехол"]


def test_adding_own_items_doubles_them_once():
    class GuardedList(list):
        def __iter__(self):
            original_size = len(self)
            for index, item in enumerate(super().__iter__()):
                # Останавливаем ошибочный обход растущего списка до расхода памяти.
                if index >= original_size:
                    raise AssertionError(
                        "Добавленные товары снова попали в цикл: "
                        "нужно добавить только исходное содержимое списка"
                    )
                yield item

    cart = Cart(["микрофон", "кабель"])
    cart.items = GuardedList(cart.items)
    checkout = cart
    cart += cart.items
    assert cart is checkout
    assert cart.items == ["микрофон", "кабель", "микрофон", "кабель"]


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
