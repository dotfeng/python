"""第 3 课配套代码：面向对象与类型注解

PyCharm 里右键 Run。建议边看输出边对照 lesson3 讲义。
"""

from dataclasses import dataclass, field, replace
from typing import Protocol, TypedDict, TypeVar, runtime_checkable


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ============ 1. class 基础 ============
section("1. class 基础")


class Account:
    bank = "ICBC"  # 类属性，所有实例共享

    def __init__(self, owner: str, balance: float = 0.0):
        self.owner = owner        # 实例属性，运行时动态挂上去
        self.balance = balance

    def deposit(self, amount: float) -> None:
        self.balance += amount


a1 = Account("Tom", 100)
a2 = Account("Ann")
print(a1.owner, a1.balance, a1.bank)
print("实例 __dict__:", a1.__dict__)


# 可变类属性 = 所有实例共享同一个对象
class BadCart:
    items = []           # ✗ 灾难：所有实例共用这一个 list


class GoodCart:
    def __init__(self):
        self.items = []


BadCart().items.append("苹果")
print("BadCart 共享:", BadCart().items)


# ============ 2. 没有 private ============
section("2. 访问控制是约定，不是语法")


class Vault:
    def __init__(self):
        self._owner = "Tom"        # 单下划线：内部用，别碰（仅约定）
        self.__secret = "1234"     # 双下划线：名称改写，不是真私有

    def check(self, code: str) -> bool:
        return code == self.__secret


v = Vault()
print("直接读单下划线:", v._owner)
print("实例字典:", v.__dict__)
print("改写后仍可访问:", v._Vault__secret)
print("check:", v.check("1234"))


# ============ 3. dunder 方法 ============
section("3. dunder：让对象接入语言")


class Money:
    def __init__(self, amount: float, currency: str = "CNY"):
        self.amount = amount
        self.currency = currency

    def __repr__(self) -> str:            # 给开发者看，越精确越好
        return f"Money({self.amount!r}, {self.currency!r})"

    def __str__(self) -> str:             # 给用户看
        return f"{self.amount:.2f} {self.currency}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("币种不同不能相加")
        return Money(self.amount + other.amount, self.currency)

    def __lt__(self, other: "Money") -> bool:
        return self.amount < other.amount


m = Money(10)
print("repr:", repr(m))
print("str :", str(m))
print("相加:", m + Money(5), "| 相等:", m == Money(10), "| 小于:", m < Money(20))
print("可哈希:", len({Money(10), Money(10)}))


class NoHash:
    def __init__(self, x):
        self.x = x

    def __eq__(self, other):
        return isinstance(other, NoHash) and self.x == other.x


print("定义 __eq__ 后 __hash__ 变为:", NoHash.__hash__)


class Playlist:
    def __init__(self, songs: list[str]):
        self._songs = list(songs)

    def __len__(self) -> int:
        return len(self._songs)

    def __iter__(self):
        return iter(self._songs)

    def __contains__(self, item: str) -> bool:
        return item in self._songs

    def __getitem__(self, i):
        return self._songs[i]


pl = Playlist(["a", "b", "c"])
print("len:", len(pl), "| 遍历:", list(pl), "| in:", "b" in pl, "| 切片:", pl[1:])


# ============ 4. @property ============
section("4. @property：方法伪装成属性")


class Temperature:
    def __init__(self, celsius: float = 0.0):
        self.celsius = celsius          # 走 setter，自动校验

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError("低于绝对零度")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:      # 只读计算属性
        return self._celsius * 9 / 5 + 32


t = Temperature(25)
print(f"25C = {t.fahrenheit}F")
t.celsius = 100
print(f"100C = {t.fahrenheit}F")
try:
    t.celsius = -300
except ValueError as e:
    print("ValueError ->", e)


# ============ 5. @dataclass ============
section("5. @dataclass")


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int

    @property
    def norm2(self) -> int:            # 计算属性不会被当成字段
        return self.x ** 2 + self.y ** 2


p = Point(3, 4)
print("自动 repr:", p, "| 结构相等:", p == Point(3, 4), "| norm2:", p.norm2)
print("可作 dict key:", {Point(1, 2): "ok"})
print("replace:", replace(p, x=10))


@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)   # 可变默认值必须用 factory

    def __post_init__(self):
        if not self.order_id:
            raise ValueError("order_id 不能为空")
        self.items = list(self.items)                # 防御性拷贝


o1, o2 = Order("A001"), Order("A002")
o1.items.append("书")
print("o1:", o1)
print("o2:", o2, "| 两个 items 是不同对象:", o1.items is not o2.items)


# ============ 6. Protocol ============
section("6. Protocol：结构化子类型")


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


# 两者都没有继承 Shape，但都满足协议
for s in (Circle(2), Square(3)):
    print(f"{type(s).__name__} area={s.area():.2f} isinstance={isinstance(s, Shape)}")


# ============ 7. 继承与 MRO ============
section("7. 继承与 MRO")


class A:
    def who(self):
        return "A"


class B(A):
    def who(self):
        return "B->" + super().who()


class C(A):
    def who(self):
        return "C->" + super().who()


class D(B, C):
    pass


print("MRO:", [c.__name__ for c in D.__mro__])
print("D().who() =", D().who())


# ============ 8. 注解不等于运行时检查 ============
section("8. 注解只在静态检查时有效")

T = TypeVar("T")


def first(xs: list[T]) -> T:
    return xs[0]


class UserDict(TypedDict):
    name: str
    age: int


bad: UserDict = {"name": "Tom"}      # 缺 age：mypy 会报，运行时不报
print("first:", first([1, 2, 3]))
print("缺字段的 TypedDict 照样运行:", bad)


def add_age(user: UserDict) -> int:
    return user["age"]                # 运行时才 KeyError


try:
    add_age(bad)
except KeyError as e:
    print("KeyError ->", e)
