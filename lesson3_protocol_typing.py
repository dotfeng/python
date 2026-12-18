"""第 3 课 3.6 配套（静态检查）：Protocol 真正生效的地方是 mypy，不是运行时。

    python -m mypy lesson3_protocol_typing.py
    python lesson3_protocol_typing.py

运行时这段能跑过 isinstance，但 total() 一调用就炸；
mypy 则在调用点就把签名冲突指出来（连 Expected/Got 都给你列出来）。
对照 lesson3_protocol.py 第 4 节的 isinstance 盲区看。
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Shape(Protocol):
    def area(self) -> float: ...


class Circle:
    def __init__(self, r: float) -> None:
        self.r = r

    def area(self) -> float:
        return 3.14159 * self.r ** 2


class Square:
    def __init__(self, side: float) -> None:
        self.side = side

    def area(self) -> float:
        return self.side ** 2


class BadReturn:
    def area(self) -> str:                    # 返回类型不对
        return "big"


class BadArity:
    def area(self, scale: float) -> float:    # 多一个必填参数
        return scale


class NoArea:
    pass


def total(shapes: list[Shape]) -> float:
    return sum(s.area() for s in shapes)


# ↓↓↓ 下面两行是给 mypy 看的：运行时不走这里，mypy 会报 5 个 error ↓↓↓
def _bad_calls_for_mypy() -> None:
    total([BadReturn()])
    bad: list[Shape] = [Circle(1), Square(2), BadReturn(), BadArity(), NoArea()]


if __name__ == "__main__":
    print("Circle ok:", total([Circle(2)]))
    print("Square ok:", total([Square(3)]))
    for o in (BadReturn(), BadArity(), NoArea()):
        print(f"{type(o).__name__:<10} isinstance(Shape)={isinstance(o, Shape)}")
    try:
        total([BadReturn()])                  # type: ignore[list-item]
    except TypeError as e:
        print("total([BadReturn()]) -> TypeError:", e)
    try:
        total([BadArity()])                   # type: ignore[list-item]
    except TypeError as e:
        print("total([BadArity()]) -> TypeError:", e)
