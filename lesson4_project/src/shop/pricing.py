"""价格计算。所有金额用 Decimal，不用 float。"""

from collections.abc import Iterable
from decimal import Decimal

from shop.errors import InvalidDiscountError, OutOfStockError
from shop.models import Item

TAX_RATE = Decimal("0.06")


def subtotal(items: Iterable[Item]) -> Decimal:
    return sum((item.amount for item in items), Decimal("0"))


def total(items: Iterable[Item], discount: Decimal = Decimal("0")) -> Decimal:
    base = subtotal(items) - discount
    if base < 0:
        raise InvalidDiscountError(f"折后金额不能为负: {base}")
    return (base * (1 + TAX_RATE)).quantize(Decimal("0.01"))


def check_stock(items: Iterable[Item], stock: dict[str, int]) -> None:
    for item in items:
        available = stock.get(item.name, 0)
        if item.qty > available:
            raise OutOfStockError(item, available)
