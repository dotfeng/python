"""第 3 课 3.7 配套：MRO、super() 的真实行为、协作式 mixin 怎么才不坑。

    python lesson3_mro.py

记住三句话：
  1. super() 不是「调父类」，是「调 MRO 链上的下一个类」；
  2. 多重继承要成立，链条上每一环都必须调 super()，而且参数要原样转发；
  3. mixin 放左边，基类放最右，顺序反了不报错——只是静默失效。
"""

from __future__ import annotations

import io
import json


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ============ 1. 菱形：super() 调到的是 MRO 下一个 ============
section("1. 菱形继承：MRO 与 super()")


class A:
    def who(self) -> str:
        return "A"


class B(A):
    def who(self) -> str:
        return "B->" + super().who()


class C(A):
    def who(self) -> str:
        return "C->" + super().who()


class D(B, C):
    pass


print("D.__mro__:", [c.__name__ for c in D.__mro__])
print("D().who() =", D().who())
print("说明：B.who 里的 super() 在 D 的 MRO 上下文中，B 的下一个不是 A，是 C")


# ============ 2. C3 线性化：更复杂也照样算得出来 ============
section("2. C3 线性化：F(D, E) 这种交叉继承")


class O:
    pass


class X(O):
    pass


class Y(O):
    pass


class P(X, Y):
    pass


class Q(Y, X):
    pass


class R(X):
    pass


class S(P, R):
    pass


for cls in (P, Q, S):
    print(f"{cls.__name__}.__mro__ =", [c.__name__ for c in cls.__mro__])

# 顺序冲突：Z(X,Y) 和 W(Y,X) 放到一起没有合法线性化
try:
    class Z(X, Y):
        pass

    class W(Y, X):
        pass

    class Conflict(Z, W):
        pass
except TypeError as e:
    print("Conflict(Z, W) -> TypeError:", e)


# ============ 3. super() 的写法 ============
section("3. super() 的三种形态")


class Base:
    def greet(self) -> str:
        return "Base.greet"


class Left(Base):
    def greet(self) -> str:
        return "Left->" + super().greet()


class Right(Base):
    def greet(self) -> str:
        return "Right->" + super().greet()


class Both(Left, Right):
    def greet(self) -> str:
        return "Both->" + super().greet()


b = Both()
print("Both().greet()            =", b.greet())
print("super(Left, b).greet()    =", super(Left, b).greet(), "  ← 显式指定起点，跳过 Left")
print("super(Right, b).greet()   =", super(Right, b).greet())
print("super(Both, b).greet()    =", super(Both, b).greet())


def not_a_method():
    return super()


try:
    not_a_method()
except RuntimeError as e:
    print("在类外调 super() -> RuntimeError:", e)


# ============ 4. 协作式多重继承：每一环都要 super() ============
section("4. 协作式 mixin：调用链是一层洋葱")


class Core:
    def __init__(self, name: str, **kw):
        super().__init__(**kw)
        self.name = name
        self.trace.append(f"Core(name={name})")


class TimestampMixin:
    def __init__(self, *a, **kw):
        self.trace.append("TimestampMixin: before super")
        super().__init__(*a, **kw)
        self.created = "2026-12-16"
        self.trace.append("TimestampMixin: after super")


class AuditMixin:
    def __init__(self, *a, **kw):
        self.trace.append("AuditMixin: before super")
        super().__init__(*a, **kw)
        self.audited = True
        self.trace.append("AuditMixin: after super")


class Service(TimestampMixin, AuditMixin, Core):
    def __init__(self, name: str):
        self.trace: list[str] = []
        super().__init__(name=name)


svc = Service("billing")
print("MRO :", [c.__name__ for c in Service.__mro__])
print("trace:")
for i, line in enumerate(svc.trace, 1):
    print(f"  {i}. {line}")
print(f"name={svc.name!r} created={svc.created!r} audited={svc.audited!r}")


# ============ 5. 三种翻车姿势（全都不报错） ============
section("5. 三种静默失效")


class GreedyMixin:
    """自己把 __init__ 吃掉了，不调 super。"""

    def __init__(self, name: str):
        self.name = name
        self.trace: list[str] = ["GreedyMixin only"]


class BrokenService(GreedyMixin, Core):
    pass


bs = BrokenService("x")
print("5.1 mixin 不调 super:")
print("    trace =", bs.trace, "| hasattr(created) =", hasattr(bs, "created"),
      "| hasattr(audited) =", hasattr(bs, "audited"))


class WrongOrder(Core, AuditMixin):
    pass


print("5.2 mixin 放到基类右边:")
print("    MRO =", [c.__name__ for c in WrongOrder.__mro__])
try:
    ws = WrongOrder("x")
    print("    trace =", ws.trace, "| hasattr(audited) =", hasattr(ws, "audited"))
except AttributeError as e:
    print("    实例化就炸 -> AttributeError:", e)
    print("    Core 先跑，它的 super() 走到 AuditMixin，而 AuditMixin 读 trace 时 Core 还没建它")


class NoKwargsMixin:
    def __init__(self, name):                 # 只接 name，不接 *a/**kw
        super().__init__(name)


class ExtraArgCore:
    def __init__(self, name, level: int = 0):
        self.name = name
        self.level = level


try:
    class Strict(NoKwargsMixin, ExtraArgCore):
        def __init__(self):
            super().__init__("x", level=2)
    Strict()
except TypeError as e:
    print("5.3 mixin 不转发 **kwargs -> TypeError:", e)


# ============ 6. 属性查找顺序 ============
section("6. 属性查找：实例 → 类 → MRO 顺序")


class MixinA:
    tag = "from MixinA"

    def hello(self):
        return "hello from MixinA"


class MixinB:
    tag = "from MixinB"

    def hello(self):
        return "hello from MixinB"


class Combined(MixinA, MixinB):
    pass


c = Combined()
print("类上都有 tag 时取:", c.tag, "（MixinA 在 MRO 里更靠前）")
print("方法解析:        ", c.hello())
c.tag = "from instance"
print("实例属性优先:    ", c.tag)
print("Combined.__mro__:", [k.__name__ for k in Combined.__mro__])


# ============ 7. 实用 mixin：不改 __init__ 的能力叠加 ============
section("7. 实用 mixin 两例")


class JsonMixin:
    def to_json(self) -> str:
        return json.dumps(self.__dict__, default=str, ensure_ascii=False)


class User(JsonMixin):
    def __init__(self, name: str, tags: list[str]):
        self.name = name
        self.tags = tags


u = User("Ada", ["admin", "dev"])
print("User.to_json():", u.to_json())

CALLS: list[str] = []


class CachedMixin:
    """在已有 fetch 外套一层缓存：靠 super() 调到链上的真实现。"""

    def fetch(self, key: str) -> str:
        cache = self.__dict__.setdefault("_cache", {})
        if key not in cache:
            CALLS.append(key)
            cache[key] = super().fetch(key)
        return cache[key]


class RemoteClient:
    def fetch(self, key: str) -> str:
        return f"value-of-{key}"


class CachedClient(CachedMixin, RemoteClient):
    pass


cc = CachedClient()
print("fetch a:", cc.fetch("a"), "| fetch a again:", cc.fetch("a"), "| 真实调用次数:", len(CALLS))


# ============ 8. 标准库里的真实 MRO ============
section("8. 标准库里的 MRO")

import socketserver  # noqa: E402

print("socketserver.ThreadingTCPServer:")
print("  bases:", [c.__name__ for c in socketserver.ThreadingTCPServer.__bases__])
print("  mro  :", [c.__name__ for c in socketserver.ThreadingTCPServer.__mro__])
print("  → 官方就是 class ThreadingTCPServer(ThreadingMixIn, TCPServer): pass")
print("  → 跟上面 Service(TimestampMixin, AuditMixin, Core) 完全同一个套路")

import email.mime.text as mt  # noqa: E402

print("email.mime.text.MIMEText:")
print("  mro  :", [c.__name__ for c in mt.MIMEText.__mro__], "← 纯单继承链，也会用 C3 算")


class MyServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True


print("自己照着写一个:", [c.__name__ for c in MyServer.__mro__])


# ============ 9. __init_subclass__：mixin 还能顺手做登记 ============
section("9. __init_subclass__：父类自动登记子类")


class Plugin:
    registry: dict[str, type] = {}

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        key = getattr(cls, "name", None)
        if key:
            Plugin.registry[key] = cls


class CsvPlugin(Plugin):
    name = "csv"


class JsonPlugin(Plugin):
    name = "json"


print("Plugin.registry =", {k: v.__name__ for k, v in Plugin.registry.items()})
