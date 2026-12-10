"""第 2 课配套代码：函数是一等公民

在 PyCharm 里右键 Run，或终端 `python lesson2_functions.py`。
建议按小节打断点，用 Debug 走一遍 —— 尤其第 3 节的延迟绑定。
"""

import functools
import sys
import time
from functools import partial
from itertools import islice
from operator import itemgetter


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ============ 1. 参数模型 ============
section("1. 参数模型")


def create_user(name, age=18, *, email, tags=None):
    # tags=None 而不是 tags=[]，避免可变默认值跨调用累积
    return {"name": name, "age": age, "email": email, "tags": tags or []}


print(create_user("Tom", email="tom@example.com"))
print(create_user("Ann", 30, email="a@x.com", tags=["vip"]))


def only_positional(a, b, /, c):
    """/ 之前的参数只能按位置传，不能写 a=1"""
    return a + b + c


print("位置传参:", only_positional(1, 2, 3))
print("混合传参:", only_positional(1, 2, c=3))
try:
    only_positional(a=1, b=2, c=3)
except TypeError as e:
    print("TypeError ->", e)


def collect(*args, **kwargs):
    """*args 收集多余位置参数为 tuple，**kwargs 收集为 dict"""
    return args, kwargs


print(collect(1, 2, x=3))


# Python 没有函数重载：同名函数，后定义的覆盖前定义的
def parse(v):
    return f"第一个版本 {v}"


def parse(v):
    return f"第二个版本 {v}"


print("所谓重载:", parse(1))


# ============ 2. 函数是对象 ============
section("2. 函数是对象")

op = max
print(op([3, 1, 4]), "| name =", op.__name__)

handlers = {"max": max, "sorted": sorted}
print(handlers["max"]([5, 2]))


def twice(fn, x):
    return fn(fn(x))


print(twice(lambda n: n * 2, 3))


# ============ 3. 闭包与延迟绑定 ============
section("3. 闭包与延迟绑定")


def make_counter():
    count = 0

    def inc():
        nonlocal count  # 不加 nonlocal，count += 1 会报 UnboundLocalError
        count += 1
        return count

    return inc


c = make_counter()
print("计数器:", c(), c(), c())

fs = [lambda: i for i in range(3)]
print("延迟绑定:", [f() for f in fs])

fs = [lambda i=i: i for i in range(3)]
print("默认参数固定:", [f() for f in fs])


# ============ 4. 装饰器 ============
section("4. 装饰器")


def timed(fn):
    @functools.wraps(fn)  # 保留原函数的 __name__ / __doc__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            cost = (time.perf_counter() - start) * 1000
            print(f"[timed] {fn.__name__} 耗时 {cost:.2f}ms")

    return wrapper


@timed
def slow_sum(n):
    return sum(range(n))


print("结果:", slow_sum(1_000_000), "| name =", slow_sum.__name__)


@functools.cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


print("fib(80) =", fib(80))


def retry(times=3):
    """带参数的装饰器：三层嵌套"""

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            for i in range(1, times + 1):
                try:
                    return fn(*a, **kw)
                except Exception as e:
                    print(f"  第 {i} 次失败: {e}")
                    if i == times:
                        raise

        return wrapper

    return deco


attempts = {"n": 0}


@retry(times=3)
def unstable():
    attempts["n"] += 1
    if attempts["n"] < 3:
        raise ValueError("还没好")
    return "ok"


print("重试结果:", unstable())


# ============ 5. 生成器 ============
section("5. 生成器")


def countdown(n):
    while n > 0:
        yield n
        n -= 1


print("倒计时:", list(countdown(3)))


def infinite():
    i = 0
    while True:
        yield i
        i += 1


print("无限流前 5 个:", list(islice(infinite(), 5)))

gen = (x * x for x in range(5))
print("生成器第一次消费:", sum(gen), "| 第二次:", sum(gen))

big_list = [i for i in range(300_000)]
big_gen = (i for i in range(300_000))
print(
    "list 占用字节:",
    sys.getsizeof(big_list),
    "| 生成器占用字节:",
    sys.getsizeof(big_gen),
)


def read_lines(lines):
    for line in lines:
        yield line.rstrip()


def non_empty(lines):
    for line in lines:
        if line:
            yield line


raw = ["hello\n", "\n", "world\n"]
print("管道过滤:", list(non_empty(read_lines(raw))))


# ============ 6. 常用工具箱 ============
section("6. 工具箱")

rows = [{"name": "a", "score": 90}, {"name": "b", "score": 78}, {"name": "c", "score": 95}]
print("按分排序:", [r["name"] for r in sorted(rows, key=itemgetter("score"), reverse=True)])

add = lambda a, b: a + b
add10 = partial(add, 10)
print("partial:", add10(5))

print("any:", any(x > 3 for x in [1, 2, 4]), "| all:", all(x > 0 for x in [1, 2, -1]))
print("zip strict:", list(zip([1, 2], ["a", "b"], strict=True)))
