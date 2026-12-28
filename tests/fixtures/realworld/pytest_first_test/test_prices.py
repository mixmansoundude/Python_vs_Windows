import pytest


def with_tax(price):
    return round(price * 1.2, 2)


def test_tax():
    assert with_tax(10) == 12.0


def test_text_is_refused():
    with pytest.raises(TypeError):
        with_tax("ten")
