from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Item:
    name: str
    price: Decimal
    qty: int = 1

    def __post_init__(self) -> None:
        if self.qty <= 0:
            raise ValueError(f"数量必须为正: {self.qty}")

    @property
    def amount(self) -> Decimal:
        return self.price * self.qty
