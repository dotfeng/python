"""业务异常。继承项目自己的基类，方便调用方统一捕获。"""

from shop.models import Item


class ShopError(Exception):
    """本包所有业务异常的基类。"""


class OutOfStockError(ShopError):
    def __init__(self, item: Item, available: int) -> None:
        super().__init__(f"{item.name} 库存不足：需要 {item.qty}，仅剩 {available}")
        self.item = item
        self.available = available


class InvalidDiscountError(ShopError):
    pass
