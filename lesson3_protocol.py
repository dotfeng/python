"""第 3 课 3.6 配套：Protocol 的静态约束 + runtime_checkable 的真实盲区。

    python lesson3_protocol.py

结论先放这：
  1. Protocol 的「类型正确」只在 mypy/pyright 阶段成立；
  2. runtime_checkable 的 isinstance 只查「名字在不在」，不查签名、不查是不是方法；
  3. 想用 ABC 那种「少实现一个方法就不让实例化」的硬约束，Protocol 给不了。
"""

from __future__ import annotations

import timeit
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ============ 1. 最小例子：不继承也算实现 ============
section("1. 最小 Protocol：Circle/Square 没有继承 Shape")


@runtime_checkable
class Shape(Protocol):
    def area(self) -> float: ...


class Circle:
    def __init__(self, r: float):
        self.r = r

    def area(self) -> float:
        return 3.14159 * self.r ** 2


class Square:
    def __init__(self, side: float):
        self.side = side

    def area(self) -> float:
        return self.side ** 2


for s in (Circle(2), Square(3)):
    print(f"{type(s).__name__:<7} area={s.area():6.2f} isinstance={isinstance(s, Shape)}")

try:
    Shape()
except TypeError as e:
    print("直接实例化 Protocol ->", e)


# ============ 2. 显式继承 Protocol：只为拿默认实现 ============
section("2. 显式继承 Protocol 能继承默认方法")


@runtime_checkable
class Greeter(Protocol):
    def name(self) -> str: ...

    def greet(self) -> str:                 # 默认实现
        return f"hello, {self.name()}"


class Implicit:                             # 不继承，必须自己写 greet
    def name(self) -> str:
        return "implicit"

    def greet(self) -> str:
        return f"hello, {self.name()}"


class Explicit(Greeter):                    # 继承 Protocol：白拿 greet
    def name(self) -> str:
        return "explicit"


class HalfDone(Greeter):                    # 继承了，但没实现 name
    pass


print("Implicit:", Implicit().greet())
print("Explicit:", Explicit().greet(),
      "| greet 在 Explicit.__dict__:", "greet" in Explicit.__dict__,
      "| 在 MRO 里:", Greeter in Explicit.__mro__)
print("HalfDone 没实现 name，照样能实例化；greet 继承自 Protocol，name() 返回的是 ... 的 None ->",
      repr(HalfDone().greet()))


# ============ 3. 数据成员的 Protocol ============
section("3. 数据成员 Protocol：isinstance 只查 hasattr")


@runtime_checkable
class Named(Protocol):
    name: str

    def hello(self) -> str: ...


class HasAll:
    name = "class-attr"                     # 类属性

    def hello(self) -> str:
        return "hi"


class HasInstanceAll:
    def __init__(self):
        self.name = "instance-attr"

    def hello(self) -> str:
        return "hi"


class AnnotationOnly:
    name: str                               # 只有注解，没有值
    def hello(self) -> str:
        return "hi"


class PropertyOnly:
    @property
    def name(self) -> str:
        return "from-property"

    def hello(self) -> str:
        return "hi"


for o in (HasAll(), HasInstanceAll(), AnnotationOnly(), PropertyOnly()):
    print(f"{type(o).__name__:<16} isinstance(Named)={isinstance(o, Named)!s:<5} hasattr(name)={hasattr(o, 'name')}")

try:
    issubclass(HasAll, Named)
except TypeError as e:
    print("带数据成员时 issubclass -> TypeError:", e)


# ============ 4. 三类假阳性：isinstance=True，调用就炸 ============
section("4. isinstance 的盲区（都能过检查）")


@runtime_checkable
class Notifier(Protocol):
    def send(self, msg: str) -> None: ...


class WrongArity:                           # 参数个数不对
    def send(self, msg: str, urgent: bool) -> None:
        print("sent")


class NotMethod:                            # send 是属性，不是方法
    def __init__(self):
        self.send = "I am a string"


class WrongParamType:                       # 参数名/类型不对
    def send(self, payload: bytes) -> None:
        print("sent:", type(payload).__name__)


class NoReturnType:                         # 没有参数注解
    def send(self, msg):
        print("sent", msg)


for obj in (WrongArity(), NotMethod(), WrongParamType(), NoReturnType()):
    ok = isinstance(obj, Notifier)
    print(f"{type(obj).__name__:<15} isinstance={ok}", end="  ")
    try:
        obj.send("hello")
        print("调用 OK ← 类型注解运行时不管")
    except TypeError as e:
        print(f"调用 TypeError: {e}")


# ============ 5. 没加 runtime_checkable 会怎样 ============
section("5. 忘了 @runtime_checkable")


class PlainProtocol(Protocol):              # 没有装饰器
    def send(self, msg: str) -> None: ...


try:
    isinstance(HasAll(), PlainProtocol)
except TypeError as e:
    print("isinstance -> TypeError:", e)


# ============ 6. Protocol vs ABC：硬约束的差别 ============
section("6. Protocol vs ABC")


@runtime_checkable
class StorageProtocol(Protocol):
    def save(self, key: str, value: str) -> None: ...
    def load(self, key: str) -> str: ...


class StorageABC(ABC):
    @abstractmethod
    def save(self, key: str, value: str) -> None: ...

    @abstractmethod
    def load(self, key: str) -> str: ...


class OnlySave:                             # 没继承任何东西，只实现一半
    def save(self, key: str, value: str) -> None:
        print("saved")


class FullDuck:                             # 两个方法都有，但没继承 ABC
    def save(self, key: str, value: str) -> None:
        print("saved")

    def load(self, key: str) -> str:
        return "v"


class OnlySaveABC(StorageABC):              # 显式继承 ABC 只实现一半
    def save(self, key: str, value: str) -> None:
        print("saved")


print("OnlySave 能实例化吗:", type(OnlySave()).__name__, "（Protocol 不拦你new对象）")
print("isinstance(OnlySave(), StorageProtocol)   =", isinstance(OnlySave(), StorageProtocol))
print("isinstance(FullDuck(), StorageProtocol)   =", isinstance(FullDuck(), StorageProtocol))
try:
    OnlySaveABC()
except TypeError as e:
    print("OnlySaveABC() 实例化 -> TypeError:", str(e))


# ABC 还能后置注册虚拟子类：不改第三方类也能让它「成为」子类
class ThirdPartyStore:                      # 不想/不能继承 StorageABC
    def save(self, key: str, value: str) -> None:
        pass

    def load(self, key: str) -> str:
        return ""


StorageABC.register(ThirdPartyStore)
print("register 后 issubclass(ThirdPartyStore, StorageABC) =",
      issubclass(ThirdPartyStore, StorageABC), "| isinstance =",
      isinstance(ThirdPartyStore(), StorageABC))


# ============ 7. 标准库自带的结构化协议 ============
section("7. typing 里的内置协议")

from collections.abc import Iterable as CBIterable  # noqa: E402
from typing import Iterable, Iterator, Sized  # noqa: E402

print("isinstance([1,2], Iterable)   =", isinstance([1, 2], Iterable))
print("isinstance('abc', Iterable)   =", isinstance("abc", Iterable))
print("isinstance(42, Iterable)     =", isinstance(42, Iterable))
print("isinstance({1:2}, Sized)     =", isinstance({1: 2}, Sized))
print("isinstance((x for x in [1]), Iterable) =", isinstance((x for x in [1]), Iterable),
      "| Iterator:", isinstance((x for x in [1]), Iterator))
print("collections.abc.Iterable 与 typing.Iterable 是同一个对象吗:", CBIterable is Iterable,
      "（不是，但 isinstance 行为一致）")


# ============ 8. 泛型 Protocol + 依赖注入 ============
section("8. 泛型 Protocol：Repository[T]")

from typing import TypeVar  # noqa: E402

T = TypeVar("T")


@runtime_checkable
class Repository(Protocol[T]):
    def save(self, item: T) -> None: ...
    def all(self) -> list[T]: ...


class InMemoryRepo:
    def __init__(self) -> None:
        self._items: list[str] = []

    def save(self, item: str) -> None:
        self._items.append(item)

    def all(self) -> list[str]:
        return list(self._items)


class NoisyRepo:                            # 故意做个坏实现，看静态检查
    def save(self, item: int) -> None: ...  # 类型不对
    def all(self) -> list[str]:
        return []


def dump(repo: Repository[str]) -> None:
    repo.save("a")
    repo.save("b")
    print("dump 读到:", repo.all())


dump(InMemoryRepo())
print("isinstance(InMemoryRepo(), Repository)      =", isinstance(InMemoryRepo(), Repository))
try:
    isinstance(InMemoryRepo(), Repository[str])
except TypeError as e:
    print("isinstance(x, Repository[str]) -> TypeError:", e)


# ============ 9. isinstance 的开销 ============
section("9. isinstance 开销：Protocol / ABC / 普通类")


class Plain:
    def area(self) -> float:
        return 0.0


class ShapeABC(ABC):
    @abstractmethod
    def area(self) -> float: ...


class CircleABC(ShapeABC):
    def area(self) -> float:
        return 1.0


@runtime_checkable
class ShapeProto(Protocol):
    def area(self) -> float: ...


class CircleProto:
    def area(self) -> float:
        return 1.0


N = 100_000
cs = CircleProto()
ca = CircleABC()
cp = Plain()
t_proto = min(timeit.repeat(lambda: isinstance(cs, ShapeProto), number=N, repeat=3)) / N * 1e6
t_abc = min(timeit.repeat(lambda: isinstance(ca, ShapeABC), number=N, repeat=3)) / N * 1e6
t_plain = min(timeit.repeat(lambda: isinstance(cp, Plain), number=N, repeat=3)) / N * 1e6
print(f"runtime_checkable Protocol: {t_proto:6.3f} µs/次")
print(f"ABC:                        {t_abc:6.3f} µs/次")
print(f"普通类:                      {t_plain:6.3f} µs/次")
print(f"Protocol 是普通类的 {t_proto / t_plain:.1f}x")
