"""13.3 trace_id 贯穿请求：threading.local 在 asyncio 下会串号，contextvars 不会。

这是第 13 课的核心实验。结论：协程场景下只能用 contextvars。

跑法： python ctx_demo.py
"""
from __future__ import annotations

import asyncio
import contextvars
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)

N_REQ = 100


def section(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


# ---------------------------------------------------------------- 两种存储
class ThreadLocalStore:
    """每个线程一份。经典做法，在「一个请求一个线程」的同步框架里是对的。"""

    def __init__(self) -> None:
        import threading
        self._local = threading.local()

    def set(self, trace_id: str) -> None:
        self._local.trace_id = trace_id

    def get(self) -> str:
        return getattr(self._local, "trace_id", "-")


class ContextVarStore:
    """每个「执行上下文」一份。asyncio 的每个 task 会自动拿到一份拷贝。"""

    def __init__(self) -> None:
        self._var: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="-")

    def set(self, trace_id: str) -> None:
        self._var.set(trace_id)

    def get(self) -> str:
        return self._var.get()


# ---------------------------------------------------------------- 串号实验
async def handle(store, req_id: str, hops: int = 3) -> bool:
    """模拟一个请求：进来时打上 trace_id，中间 await 若干次，最后核对还是不是自己的。"""
    store.set(req_id)
    for _ in range(hops):
        # 关键：await 会让出控制权给事件循环，同线程里的别的协程会趁机改 store
        await asyncio.sleep(0)
    return store.get() == req_id


async def run_all(store) -> tuple[int, int]:
    tasks = [handle(store, f"req-{i:03d}") for i in range(N_REQ)]
    results = await asyncio.gather(*tasks)
    return sum(results), len(results)


def compare_local_vs_contextvar() -> None:
    section(f"同一个事件循环里并发 {N_REQ} 个请求，各自读回自己的 trace_id")
    for name, store in [("threading.local", ThreadLocalStore()),
                        ("contextvars.ContextVar", ContextVarStore())]:
        ok, total = asyncio.run(run_all(store))
        verdict = "全部正确" if ok == total else f"串号 {total - ok} 个"
        print(f"  {name:<26} 正确 {ok:>3}/{total}   {verdict}")
    print("\n  为什么：asyncio 所有协程跑在**同一个线程**里。")
    print("  threading.local 隔离的是「线程」，但这里只有一个线程，于是 100 个协程共享同一份 → 后写的覆盖先写的。")
    print("  contextvars 隔离的是「上下文」，asyncio.create_task / gather 会为每个 task 复制一份 context → 天然隔离。")


# ---------------------------------------------------------------- 单请求示意
async def show_interleaving() -> None:
    section("串号是怎么发生的：两个请求交错执行")
    store = ThreadLocalStore()
    log_lines: list[str] = []

    async def req(name: str) -> None:
        store.set(name)
        log_lines.append(f"  {name} 设置 trace_id={name}，准备 await")
        await asyncio.sleep(0)
        log_lines.append(f"  {name} await 醒来，读到 trace_id={store.get()}   <<< 看这里")

    await asyncio.gather(req("A"), req("B"))
    print("\n".join(log_lines))
    print("  A 读到的是 B —— 因为两次 set 都落在同一个 threading.local 上，中间没有任何隔离。")

    print("\n  换成 ContextVar：")
    store2 = ContextVarStore()
    lines2: list[str] = []

    async def req2(name: str) -> None:
        store2.set(name)
        lines2.append(f"  {name} 设置 trace_id={name}，准备 await")
        await asyncio.sleep(0)
        lines2.append(f"  {name} await 醒来，读到 trace_id={store2.get()}")

    await asyncio.gather(req2("A"), req2("B"))
    print("\n".join(lines2))


# ---------------------------------------------------------------- 线程池陷阱
def threadpool_trap() -> None:
    section("坑：contextvars 不会自动传进 ThreadPoolExecutor")
    var: contextvars.ContextVar[str] = contextvars.ContextVar("tid", default="-")
    var.set("req-main")

    def work(x: int) -> str:
        return f"{x}:{var.get()}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        naive = list(pool.map(work, range(3)))

        # 正确做法：用 copy_context() 显式把当前上下文带进去
        ctx = contextvars.copy_context()
        fixed = list(pool.map(lambda x: ctx.run(work, x), range(3)))

    print(f"  直接 map:              {naive}")
    print("    ↑ 全读到默认值 '-'：线程池的线程是复用的、启动时没有当前上下文")
    print(f"  用 copy_context().run: {fixed}")
    print("    ↑ 带上了 'req-main'")
    print("  注意：同一个 ContextVar 在多个线程里同时 set 是安全的（各自有副本），")
    print("        但 ctx.run() 不能并发复用同一个 ctx 对象——它是单次通行证。")


# ---------------------------------------------------------------- 开销
def overhead() -> None:
    section("contextvars 的开销：够不够放进热路径")
    var: contextvars.ContextVar[str] = contextvars.ContextVar("bench", default="-")
    N = 1_000_000

    def bench(fn, repeat: int = 5) -> float:
        samples = []
        for _ in range(repeat):
            t0 = time.perf_counter()
            fn()
            samples.append(time.perf_counter() - t0)
        return min(samples)

    def do_set() -> None:
        # 先把字符串造好，否则 f-string 的成本会被算进 set 头上
        ids = [f"x{i}" for i in range(N)]
        for s in ids:
            var.set(s)

    def do_get() -> None:
        for _ in range(N):
            var.get()

    t_set = bench(do_set)
    t_get = bench(do_get)
    print(f"  {N:,} 次 set: {t_set * 1e3:7.1f} ms  → {t_set / N * 1e9:6.1f} ns/次（字符串已预生成）")
    print(f"  {N:,} 次 get: {t_get * 1e3:7.1f} ms  → {t_get / N * 1e9:6.1f} ns/次")
    print("  get 是几十纳秒级，set 是百纳秒级（要写一份新的映射结构），比一次 json 序列化（微秒级）便宜两个数量级")
    print("  真正的代价不在 get/set，而在 set 之后会拖慢「创建新 task」——因为要复制 context")
    print("  一条经验：每个请求 set 一次 trace_id，中间只读，别在循环里反复 set")


# ---------------------------------------------------------------- 与 logging 结合
def inject_into_logging() -> None:
    section("把 trace_id 自动塞进每一条日志（业务代码完全不用改）")
    var: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="-")

    class TraceFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.trace_id = var.get()
            return True

    logger = logging.getLogger("app")
    logger.handlers = []
    logger.propagate = False
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-5s [%(trace_id)s] %(name)s: %(message)s",
                                    datefmt="%H:%M:%S"))
    h.addFilter(TraceFilter())
    logger.addHandler(h)
    logger.setLevel(logging.INFO)

    print("  下面三条日志来自两个不同的『请求』，业务代码只写了 logger.info('...')，")
    print("  trace_id 是 Filter 从 contextvars 里自动取的：\n")
    var.set("7f3a9c21")
    logger.info("收到下单请求 order=o-1")
    logger.info("库存校验通过")
    var.set("b8e1d042")
    logger.info("收到下单请求 order=o-2")
    print("\n  这就是「日志和追踪能对上」的全部机制：一个 ContextVar + 一个 Filter。")
    print("  用 structlog 的话对应的是 contextvars 绑定的 processor；用 loguru 是 logger.contextualize()。")


if __name__ == "__main__":
    compare_local_vs_contextvar()
    asyncio.run(show_interleaving())
    threadpool_trap()
    overhead()
    inject_into_logging()
    print("\n完成。")
