"""第 1 课 1.3 配套：`match` 的六种模式逐个实测。

    python lesson1_match.py

每个函数都返回「命中了哪个分支 + 绑定了什么」，输出即实测结果。
跑完你就知道：什么时候 match 比 when 强，什么时候它只是换了个写法的 if。
"""

from __future__ import annotations

import timeit
from dataclasses import dataclass
from enum import Enum
from types import SimpleNamespace


def line(title: str) -> None:
    print(f"\n{'=' * 66}\n{title}\n{'=' * 66}")


# --------------------------------------------------------------------------- #
# 1. 字面量模式：就是 ==，不是 is
# --------------------------------------------------------------------------- #
def lit(v):
    match v:
        case (0, 0):
            return "原点"
        case (0, y):
            return f"y 轴, y={y}"
        case (x, 0):
            return f"x 轴, x={x}"
        case (x, y):
            return f"象限点 ({x},{y})"


def lit_scalar(v):
    match v:
        case 1:
            return "命中字面量 1"
        case "1":
            return "命中字符串 '1'"
    return "都不中"


# --------------------------------------------------------------------------- #
# 2. 捕获 + 结构：x 是新绑定，不是拿外面同名变量比较
# --------------------------------------------------------------------------- #
def cap(p, outer_x):
    x = outer_x                     # 外层已有的 x
    match p:
        case (x, 0):                # x 在这里被重新绑定，与 outer_x 无关
            return f"命中 (x,0)，x 现在 = {x}，外层原来是 {outer_x}"
        case other:
            return f"兜底，other={other}"


def cap_wrong_way(p, expected):
    """想「比较」怎么办：捕获 + 守卫。"""
    match p:
        case (got, 0) if got == expected:
            return f"第一个元素确实等于 {expected}"
        case (got, 0):
            return f"第一个元素是 {got}，不是 {expected}"
    return "形状不对"


# --------------------------------------------------------------------------- #
# 3. 序列模式：list / tuple / range 都算，str 和 bytes 不算
# --------------------------------------------------------------------------- #
def seq(v):
    match v:
        case []:
            return "空序列"
        case [x]:
            return f"单元素 {x}"
        case [a, b, *rest] if rest:
            return f"a={a} b={b} 其余={rest}"
        case [a, b]:
            return f"正好两个: {a},{b}"


def seq_probe(v):
    match v:
        case [a, b]:
            return f"匹配成序列，a={a} b={b}"
        case other:
            return f"不是序列模式能吃的类型: {type(other).__name__}"


# --------------------------------------------------------------------------- #
# 4. 映射模式：子集匹配，多余的键不影响
# --------------------------------------------------------------------------- #
def mp(msg):
    match msg:
        case {"type": "ping"}:
            return "心跳（没取任何值）"
        case {"type": "move", "x": x, "y": y}:
            return f"移动 → ({x},{y})"
        case {"type": t, **rest}:
            return f"未知类型 {t}，剩余键 {sorted(rest)}"
        case {}:
            return "空 dict"
        case _:
            return f"根本不是 mapping: {type(msg).__name__}"


# --------------------------------------------------------------------------- #
# 5. 类模式
# --------------------------------------------------------------------------- #
class NoMatchArgs:                   # 没有 __match_args__ 的普通类
    def __init__(self, x, y):
        self.x, self.y = x, y


class WithMatchArgs:
    __match_args__ = ("x", "y")      # 有了它才能用位置模式

    def __init__(self, x, y):
        self.x, self.y = x, y


@dataclass
class Point:                         # dataclass 自动生成 __match_args__
    x: int
    y: int


INIT_CALLS = 0


@dataclass
class Counted:
    x: int

    def __post_init__(self):
        global INIT_CALLS
        INIT_CALLS += 1


@dataclass
class HasProp:
    _raw: int

    @property
    def x(self):
        global PROP_CALLS
        PROP_CALLS += 1
        return self._raw


PROP_CALLS = 0


def cls_kw(p):
    match p:
        case Point(x=0, y=y):
            return f"在 y 轴上, y={y}"
        case Point(x=x, y=0):
            return f"在 x 轴上, x={x}"
        case Point(x=x, y=y):
            return f"普通点 ({x},{y})"


def cls_pos(p):
    match p:
        case Point(0, y):            # 位置模式，靠 __match_args__
            return f"位置模式：y={y}"
        case _:
            return "没中"


def cls_prop(o):
    match o:
        case HasProp(x=0):           # 属性模式 → getattr → property 会执行
            return "命中 x==0"
        case HasProp(x=x):
            return f"命中 x={x}"


def cls_pos_only(o):
    match o:
        case NoMatchArgs(0, y):      # 没有 __match_args__ → TypeError，不是"不匹配"
            return f"y={y}"


class Half:
    """只实现了一半属性：匹配 y 时 getattr 会炸。"""
    __match_args__ = ("x", "y")

    def __init__(self):
        self.x = 0


def cls_missing_attr(o):
    match o:
        case Half(x=0, y=y):
            return f"y={y}"
        case Half():
            return "是 Half，但缺属性 → 这个分支算匹配"
        case _:
            return "不是 Half"


def cls_no_match_args(o):
    match o:
        case WithMatchArgs(0, y):
            return f"WithMatchArgs 位置模式 OK, y={y}"
        case NoMatchArgs(x=0, y=y):
            return f"NoMatchArgs 只能用关键字模式, y={y}"
        case NoMatchArgs(a, b):
            return "不可能到这"


def cls_type_only(v):
    match v:
        case bool():
            return "bool 分支"
        case int():
            return "int 分支（bool 是 int 的子类，但它先被上面吃掉了）"
        case str() as s:
            return f"str 分支, 内容={s!r}"
        case list() as lst if len(lst) > 2:
            return f"长 list, {len(lst)} 个"


# --------------------------------------------------------------------------- #
# 6. 值模式：带点号的才是「比较常量」，裸名字永远是捕获
# --------------------------------------------------------------------------- #
LIMIT = 90


class Color(Enum):
    RED = 1
    GREEN = 2


ns = SimpleNamespace(LIMIT=90)


def bare(v):
    match v:
        case LIMIT:
            return f"裸 LIMIT → 捕获模式，v={v} 被绑上了"
    return "到不了"


def dotted(v):
    match v:
        case ns.LIMIT:
            return "点号 LIMIT → 值模式，真的在比较 90"
        case Color.RED:
            return "枚举成员也是值模式"
    return "不匹配"


# --------------------------------------------------------------------------- #
# 7. 兜底写法：`_` 不绑定，`name` 绑定
# --------------------------------------------------------------------------- #
def fallback(v):
    match v:
        case (0, _):
            return "用 _ 占位，拿不到第二个元素"
        case (a, b):
            return f"捕获 b={b}"


# --------------------------------------------------------------------------- #
# 8. 真实场景：消息路由（match 的正确用途）
# --------------------------------------------------------------------------- #
def dispatch(raw: dict) -> str:
    match raw:
        case {"kind": "text", "text": str() as t} if t.strip():
            return f"渲染文本：{t.strip()[:20]}"
        case {"kind": "text"}:       # 只查键存在，不看值 → 兜住所有没通过守卫的文本
            return "空/空白消息，丢弃"
        case {"kind": "image", "w": int(w), "h": int(h)} if w * h > 4_000_000:
            return f"图片过大 {w}x{h}，拒绝"
        case {"kind": "image", "url": str() as u}:
            return f"下载图片 {u}"
        case {"kind": kind, **rest}:
            return f"未知 kind={kind}，payload={rest}"
        case _:
            return "不是 dict，协议错误"


# --------------------------------------------------------------------------- #
# 9. 分派性能：match vs if/elif vs dict
# --------------------------------------------------------------------------- #
def by_match(cmd: str) -> int:
    match cmd:
        case "start":
            return 1
        case "stop":
            return 2
        case "pause":
            return 3
        case "resume":
            return 4
        case "status":
            return 5
        case _:
            return 0


def by_elif(cmd: str) -> int:
    if cmd == "start":
        return 1
    elif cmd == "stop":
        return 2
    elif cmd == "pause":
        return 3
    elif cmd == "resume":
        return 4
    elif cmd == "status":
        return 5
    else:
        return 0


TABLE = {"start": 1, "stop": 2, "pause": 3, "resume": 4, "status": 5}


def by_dict(cmd: str) -> int:
    return TABLE.get(cmd, 0)


def bench() -> None:
    n = 200_000
    rows = []
    for name, fn in (("match", by_match), ("if/elif", by_elif),
                     ("dict.get", by_dict)):
        hit = min(timeit.repeat(lambda: fn("resume"), number=n, repeat=3))
        miss = min(timeit.repeat(lambda: fn("nope"), number=n, repeat=3))
        rows.append((name, hit / n * 1e6, miss / n * 1e6))
    base = rows[1][1]                       # 以 if/elif 为 1.00
    for name, hit, miss in rows:
        print(f"{name:<10} 命中第 4 分支 {hit:5.3f} µs/次 (x{hit / base:.2f})   "
              f"未命中 {miss:5.3f} µs/次 (x{miss / base:.2f})")


# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# 0. 一条 match 串起六种模式（顺序就是语义）
# --------------------------------------------------------------------------- #
def describe(v):
    match v:
        case (0, 0):                     # ① 字面量模式
            return "原点"
        case (x, 0):                     # ② 捕获 + 结构
            return f"x 轴上，x={x}"
        case [a, b, *rest]:              # ③ 序列模式 + 星号
            return f"序列 a={a} b={b} rest={rest}"
        case {"name": n}:                # ④ 映射模式
            return f"名字是 {n}"
        case Point(x=0, y=y):            # ⑤ 类模式
            return f"y 轴上的点，y={y}"
        case code:                       # ⑥ 捕获模式兜底
            return f"没认出来：{code!r}"


def main() -> None:
    line("0. 一条 match 里的六种模式（顺序即语义）")
    for v in ((0, 0), (5, 0), (5, 6), [1, 2, 3], {"name": "Ada", "age": 3},
              Point(0, 7), "hello", 42):
        print(f"{str(v):<28} → {describe(v)}")

    line("1. 字面量模式：用 == 比较，不是 is")
    print("lit((0,0))        →", lit((0, 0)))
    print("lit((0,5))        →", lit((0, 5)))
    print("lit((3,0))        →", lit((3, 0)))
    print("lit((3,4))        →", lit((3, 4)))
    print("lit((0, 0.0))     →", lit((0, 0.0)), " ← 0 == 0.0，浮点也能进字面量分支")
    print("lit([0, 0])       →", lit([0, 0]), " ← list 也命中！序列模式不区分 list/tuple")
    print("lit_scalar(1)     →", lit_scalar(1))
    print("lit_scalar(True)  →", lit_scalar(True), " ← True == 1，布尔被当整数")
    print("lit_scalar('1')   →", lit_scalar("1"))

    line("2. 捕获 + 结构：x 是绑定，不是比较")
    print("cap((7,0), 999)   →", cap((7, 0), 999))
    print("cap((7,5), 999)   →", cap((7, 5), 999))
    print("cap_wrong_way((7,0), 7) →", cap_wrong_way((7, 0), 7))
    print("cap_wrong_way((7,0), 8) →", cap_wrong_way((7, 0), 8))

    line("3. 序列模式：Sequence 都吃，str/bytes 除外")
    print("seq([])           →", seq([]))
    print("seq([9])          →", seq([9]))
    print("seq([1, 2])       →", seq([1, 2]))
    print("seq([1, 2, 3, 4]) →", seq([1, 2, 3, 4]))
    print("seq((1, 2, 3, 4)) →", seq((1, 2, 3, 4)), " ← tuple 同一套模式")
    print("seq(range(3))     →", seq(range(3)))
    print("seq_probe([1,2])  →", seq_probe([1, 2]))
    print("seq_probe((1,2))  →", seq_probe((1, 2)))
    print("seq_probe('ab')   →", seq_probe("ab"), " ← str 明确不属于序列模式")
    print("seq_probe(b'ab')  →", seq_probe(b"ab"))
    print("seq_probe(iter([1,2])) →", seq_probe(iter([1, 2])), " ← 迭代器也不行，必须是 Sequence")

    line("4. 映射模式：子集匹配")
    print("mp({'type':'ping'})              →", mp({"type": "ping"}))
    print("mp({'type':'ping','ts':1})       →", mp({"type": "ping", "ts": 1}), " ← 多余键无所谓")
    print("mp({'type':'move','x':1,'y':2})  →", mp({"type": "move", "x": 1, "y": 2}))
    print("mp({'type':'move','x':1})        →", mp({"type": "move", "x": 1}), " ← 少键就不中，落到下一个")
    print("mp({'type':'jump','h':9})        →", mp({"type": "jump", "h": 9}))
    print("mp({})                           →", mp({}))
    print("mp([1,2])                        →", mp([1, 2]), " ← 只有 dict/Mapping 算")
    print("mp(SimpleNamespace(type='ping')) →", mp(SimpleNamespace(type="ping")), " ← 属性对象不算 mapping")

    line("5. 类模式")
    p = Point(0, 7)
    print("cls_kw(Point(0,7))          →", cls_kw(p))
    print("cls_pos(Point(0,7))         →", cls_pos(p), " ← dataclass 自动有 __match_args__")
    print("cls_no_match_args(WithMatchArgs(0,7)) →", cls_no_match_args(WithMatchArgs(0, 7)))
    print("cls_no_match_args(NoMatchArgs(0,7))   →", cls_no_match_args(NoMatchArgs(0, 7)))
    try:
        cls_pos_only(NoMatchArgs(0, 7))
    except TypeError as e:
        print("cls_pos_only(NoMatchArgs(0,7))      → TypeError:", e)
    print("cls_missing_attr(Half())    →", cls_missing_attr(Half()), " ← 属性缺失只算不匹配，不抛异常")
    print("cls_type_only(True)         →", cls_type_only(True), " ← isinstance，bool 是 int 子类")
    print("cls_type_only(1)            →", cls_type_only(1))
    print("cls_type_only('hi')         →", cls_type_only("hi"))
    print("cls_type_only([1,2,3])      →", cls_type_only([1, 2, 3]))

    before = INIT_CALLS
    cls_kw(Counted(0))
    print(f"类模式匹配 Counted → __post_init__ 调用次数 +{INIT_CALLS - before}（构造时算的，不是 match 算的）")
    Prop = HasProp(0)
    print("cls_prop(HasProp(0)) →", cls_prop(Prop))
    print(f"   └ property getter 被调用 {PROP_CALLS} 次（类模式走 getattr，副作用照跑）")

    line("6. 值模式 vs 捕获模式：就看有没有点号")
    print("bare(5)      →", bare(5))
    print("bare(90)     →", bare(90))
    print("dotted(90)   →", dotted(90))
    print("dotted(5)    →", dotted(5))
    print("dotted(Color.RED) →", dotted(Color.RED))

    line("7. 兜底")
    print("fallback((0, 42)) →", fallback((0, 42)))
    print("fallback((1, 42)) →", fallback((1, 42)))

    line("8. 真实场景：消息路由")
    for msg in (
        {"kind": "text", "text": "  hello  "},
        {"kind": "text", "text": "   "},
        {"kind": "image", "w": 8000, "h": 6000},
        {"kind": "image", "url": "https://x/a.png"},
        {"kind": "voice", "dur": 3},
        "not a dict",
    ):
        print(f"{str(msg) if not isinstance(msg, dict) else str(msg)[:52]:<54} → {dispatch(msg)}")

    line("9. 六分支分派：match 并不比 if/elif 快")
    bench()


if __name__ == "__main__":
    main()
