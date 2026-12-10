"""入口模块：用 `python -m shop.main` 运行，不要直接 python src/shop/main.py"""

import sys
from decimal import Decimal

from shop.errors import ShopError
from shop.models import Item
from shop.pricing import check_stock, total


def run() -> int:
    items = [Item("键盘", Decimal("299.00"), 2), Item("鼠标", Decimal("99.50"))]
    stock = {"键盘": 5, "鼠标": 0}
    try:
        check_stock(items, stock)
        print(f"总计: {total(items)}")
    except ShopError as e:
        print(f"下单失败: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    print(f"__name__ = {__name__}")
    raise SystemExit(run())
