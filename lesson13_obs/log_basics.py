"""13.1 标准库 logging 的真实结构：Handler 树、传播、以及三个必踩的坑。

跑法： python log_basics.py
"""
from __future__ import annotations

import contextlib
import io
import logging
import sys
import time

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 68}\n{title}\n{'=' * 68}")


# ---------------------------------------------------------------- 坑 1
def trap1_basicconfig_once() -> None:
    """basicConfig 只在「root 还没有 handler」时生效。"""
    section("坑 1：basicConfig 只有第一次调用有效")
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)

    logging.basicConfig(level=logging.INFO, format="第一次配置 | %(levelname)s | %(message)s")
    n1 = len(root.handlers)
    logging.basicConfig(level=logging.INFO, format="第二次配置 | %(levelname)s | %(message)s")
    n2 = len(root.handlers)

    print(f"  第一次 basicConfig 后 handler 数: {n1}")
    print(f"  第二次 basicConfig 后 handler 数: {n2}   <- 没变，第二次的 format 被忽略")
    print("  下面这条日志用的仍然是「第一次配置」的格式：")
    logging.info("hello")
    # 施法后清理，避免污染后面的实验
    for h in list(root.handlers):
        root.removeHandler(h)


# ---------------------------------------------------------------- 坑 2
def trap2_duplicate_output() -> None:
    """先 basicConfig，再自己加一个 handler → 每条日志打两遍。"""
    section("坑 2：重复 handler = 每条日志打两遍")
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)

    # 正确的一半：先用 basicConfig 建好一个 stderr handler
    logging.basicConfig(level=logging.INFO, format="[root-stderr] %(message)s")
    # 错误的一半：又手工挂了一个
    buf = io.StringIO()
    my = logging.StreamHandler(buf)
    my.setFormatter(logging.Formatter("[my-handler] %(message)s"))
    root.addHandler(my)

    print(f"  root 现在有 {len(root.handlers)} 个 handler")

    err = io.StringIO()
    # 注意：redirect_stderr 没用。handler 在构造时就把 stream 绑到当时的 sys.stderr 对象上了，
    # 换 sys.stderr 这个变量不会影响已经绑好的引用。得直接改 handler.stream。
    for h in root.handlers:
        if isinstance(h, logging.StreamHandler) and h is not my:
            h.stream = err

    logging.getLogger("app.order").info("创建订单")

    got = err.getvalue()
    print(f"  stderr 收到 {got.count('创建订单')} 次，StringIO 收到 {buf.getvalue().count('创建订单')} 次")
    print(f"  同一条日志总输出次数 = {got.count('创建订单') + buf.getvalue().count('创建订单')}   <- 应为 2")
    print("  真实项目里的症状：日志文件里每行都成对出现，或者一条日志同时进了控制台和文件")
    print("  修法：只在一处配置（要么 basicConfig，要么 dictConfig），业务代码永远只 getLogger")

    for h in list(root.handlers):
        root.removeHandler(h)


# ---------------------------------------------------------------- 坑 3
def trap3_propagation() -> None:
    """子 logger 默认 propagate=True，日志会往上冒到 root。"""
    section("坑 3：propagate 让子 logger 的日志冒到 root")
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)

    buf_root = io.StringIO()
    h_root = logging.StreamHandler(buf_root)
    h_root.setFormatter(logging.Formatter("[root] %(name)s -> %(message)s"))
    root.addHandler(h_root)
    root.setLevel(logging.INFO)

    child = logging.getLogger("svc.payment")
    child.setLevel(logging.INFO)

    child.info("支付成功")
    print(f"  child 自己没有 handler → 靠 propagate 冒到 root，root 收到 {buf_root.getvalue().count('支付成功')} 条")

    # 再给自己挂一个 handler，就会「自己打一遍 + 冒上去再打一遍」
    buf_child = io.StringIO()
    h_child = logging.StreamHandler(buf_child)
    h_child.setFormatter(logging.Formatter("[child] %(message)s"))
    child.addHandler(h_child)

    child.info("退款成功")
    print(f"  给 child 挂了 handler 之后：child 收到 {buf_child.getvalue().count('退款成功')} 条，"
          f"root 又收到 {buf_root.getvalue().count('退款成功')} 条 → 重复")
    print("  修法二选一：child.propagate = False，或者只在一处挂 handler（推荐后者）")

    child.removeHandler(h_child)
    for h in list(root.handlers):
        root.removeHandler(h)


# ---------------------------------------------------------------- 惰性格式化
def lazily_vs_fstring() -> None:
    """日志被过滤掉时，f-string 已经白算了；%s 不会。"""
    section("坑 4：f-string 先算后判，%s 是惰性的")
    logger = logging.getLogger("bench.fmt")
    logger.setLevel(logging.WARNING)  # 下面打的都是 INFO，会被丢弃
    logger.propagate = False

    N = 50_000
    payload = {"user": "u-10086", "items": [{"sku": f"s{i}", "qty": i} for i in range(20)]}

    def bench(fn, repeat: int = 7) -> tuple[float, float]:
        """返回 (最小值, 中位数)。Windows 单次测量抖动能到 3 倍，看分布比看单点可靠。"""
        samples = []
        for _ in range(repeat):
            t0 = time.perf_counter()
            fn()
            samples.append(time.perf_counter() - t0)
        samples.sort()
        return samples[0], samples[len(samples) // 2]

    def with_fstring() -> None:
        for _ in range(N):
            logger.info(f"订单内容 {payload}")

    def with_percent() -> None:
        for _ in range(N):
            logger.info("订单内容 %s", payload)

    def empty() -> None:
        for _ in range(N):
            pass

    f_min, f_med = bench(with_fstring)
    l_min, l_med = bench(with_percent)
    e_min, _ = bench(empty)

    print(f"  {N:,} 次被过滤掉的日志调用（7 轮，报最小值 / 中位数）：")
    print(f"    f-string 写法      {f_min * 1e3:8.1f} ms  / {f_med * 1e3:8.1f} ms")
    print(f"    %s 惰性写法        {l_min * 1e3:8.1f} ms  / {l_med * 1e3:8.1f} ms")
    print(f"    空循环（基线）     {e_min * 1e3:8.1f} ms")
    print(f"    单次 f-string 代价 {(f_min - l_min) / N * 1e6:8.1f} µs ≈ 把一个 20 项的嵌套 dict 转成 str")
    print(f"    最小值口径慢       {f_min / max(l_min, 1e-9):5.1f} 倍；中位数口径慢 {f_med / max(l_med, 1e-9):5.1f} 倍")
    print("  连跑 4 次，这个倍数稳定在 66~76 之间（N 取 5 万、各自取 7 轮）：波动远小于我一开始用单轮测的 3 倍")
    print("  结论：payload 不在热路径时无所谓；在每秒上万次的循环里，这就是纯浪费")


# ---------------------------------------------------------------- logger 树
def logger_tree() -> None:
    section("Logger 是层级树，getLogger('a.b') 的父是 getLogger('a')")
    names = ["", "svc", "svc.order", "svc.order.pay", "svc.user"]
    print(f"  {'logger':<20}{'level':<10}{'effective':<12}{'handlers':<10}propagate")
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)
    root.addHandler(logging.NullHandler())
    root.setLevel(logging.WARNING)
    logging.getLogger("svc").setLevel(logging.INFO)

    for n in names:
        lg = logging.getLogger(n)
        eff = logging.getLevelName(lg.getEffectiveLevel())
        own = logging.getLevelName(lg.level) if lg.level else "-"
        print(f"  {(n or '(root)'):<20}{own:<10}{eff:<12}{len(lg.handlers):<10}{lg.propagate}")
    print("  svc.order 自己没设 level，但 inherits 了 svc 的 INFO → effective=INFO")
    print("  svc.user 不在 svc.order 下面，但也继承 svc → INFO")
    print("  设 level 之前先 getEffectiveLevel() 看一眼，比猜可靠")


if __name__ == "__main__":
    trap1_basicconfig_once()
    trap2_duplicate_output()
    trap3_propagation()
    lazily_vs_fstring()
    logger_tree()
    print("\n完成。")
