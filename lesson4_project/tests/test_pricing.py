from decimal import Decimal

import pytest

from shop.errors import InvalidDiscountError, OutOfStockError
from shop.models import Item
from shop.pricing import check_stock, subtotal, total


@pytest.fixture
def items() -> list[Item]:
    return [Item("键盘", Decimal("299.00"), 2), Item("鼠标", Decimal("99.50"))]


def test_subtotal(items: list[Item]) -> None:
    assert subtotal(items) == Decimal("697.50")


@pytest.mark.parametrize(
    ("discount", "expected"),
    [
        ("0", "739.35"),
        ("100", "633.35"),
    ],
)
def test_total(items: list[Item], discount: str, expected: str) -> None:
    assert total(items, Decimal(discount)) == Decimal(expected)


def test_negative_raises(items: list[Item]) -> None:
    with pytest.raises(InvalidDiscountError, match="折后金额不能为负"):
        total(items, Decimal("99999"))


def test_out_of_stock() -> None:
    item = Item("键盘", Decimal("299.00"), 5)
    with pytest.raises(OutOfStockError) as exc_info:
        check_stock([item], {"键盘": 2})
    assert exc_info.value.available == 2
    assert "库存不足" in str(exc_info.value)
