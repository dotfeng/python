"""第 5 课配套：CPU 密集任务——为什么线程救不了，多进程与向量化为什么行

    python lesson5_cpu_scaling.py            # 全部跑完（约 2.5 分钟）
    python lesson5_cpu_scaling.py --quick    # 跳过“负载翻倍”，约 70 秒

入口受 `if __name__ == "__main__":` 保护：Windows 用 spawn 启动子进程，
子进程会重新导入本模块；没有这层保护，子进程会把进程池再建一遍
（报 RuntimeError: bootstrapping phase，父进程侧看到 BrokenProcessPool）。
"""

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


def cpu_work(n: int) -> int:
    return sum(i * i for i in range(n))   # 纯 Python 循环，全程持有 GIL


def tiny(x: int) -> int:
    return x * 2


def three_ways(n: int, jobs: int = 4) -> None:
    """三种写法交替跑 3 轮、每轮各一次，取中位数（机器负载会漂移，交替测才公平）。"""
    def serial() -> None:
        for _ in range(jobs):
            cpu_work(n)

    def threaded() -> None:
        with ThreadPoolExecutor(max_workers=jobs) as ex:
            list(ex.map(cpu_work, [n] * jobs))

    def processed() -> None:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            list(ex.map(cpu_work, [n] * jobs))

    cases = (("串行", serial), ("线程池 x4", threaded), ("进程池 x4", processed))
    rows: dict[str, list[float]] = {name: [] for name, _ in cases}
    for _ in range(3):
        for name, fn in cases:
            t = time.perf_counter()
            fn()
            rows[name].append(time.perf_counter() - t)

    for name, _ in cases:
        vals = rows[name]
        mid = sorted(vals)[len(vals) // 2]
        detail = " ".join(f"{v:.2f}" for v in vals)
        print(f"{name:<9}: {mid:5.2f}s  (3 轮: {detail}，取中位数)")


def demo_doubled() -> None:
    section("2. 单任务负载翻倍（10M → 20M，4 个任务）")
    three_ways(20_000_000)


def demo_process_cost() -> None:
    section("3. 进程池的三道门槛")

    # (1) 参数/返回值必须可 pickle：lambda 不行
    try:
        with ProcessPoolExecutor(max_workers=1) as ex:
            list(ex.map(lambda x: x * 2, [1, 2, 3]))
    except Exception as e:
        print(f"lambda -> {type(e).__name__}: {e}")

    # (2) Windows(spawn) 启动开销：新池子要重新起解释器、导入模块
    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=1) as ex:
        pid = ex.submit(os.getpid).result()
    print(f"1 个 worker 起池 + 1 个空任务: {time.perf_counter() - t:.3f}s (pid={pid})")

    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        out = list(ex.map(tiny, range(4)))
    print(f"4 个 worker 起池 + 4 个空任务: {time.perf_counter() - t:.3f}s (结果 {out})")


def demo_numpy() -> None:
    section("4. 向量化：把循环压进 C")
    import numpy as np

    n = 20_000_000

    # 先 % 1000 再平方求和：避免 int64 溢出（i*i 直接求和会静默回绕）
    def py_loop() -> int:
        return sum((i * i) % 1000 for i in range(n))

    def vec() -> int:
        a = np.arange(n, dtype=np.int64)
        return int(((a * a) % 1000).sum())

    py_vals: list[float] = []
    np_vals: list[float] = []
    res: dict[str, int] = {}
    for _ in range(3):                              # 交替测 3 轮
        for name, fn, box in (("py", py_loop, py_vals), ("np", vec, np_vals)):
            t = time.perf_counter()
            res[name] = fn()
            box.append(time.perf_counter() - t)

    t_py = sorted(py_vals)[1]
    t_np = sorted(np_vals)[1]
    print(f"纯 Python 循环: {t_py:.2f}s  结果 {res['py']}  "
          f"(3 轮: {' '.join(f'{v:.2f}' for v in py_vals)})")
    print(f"numpy 向量化  : {t_np:.2f}s  结果 {res['np']}  快 {t_py / t_np:.1f}x  "
          f"(3 轮: {' '.join(f'{v:.3f}' for v in np_vals)})")

    # 顺手看 int64 溢出：不取模直接平方求和
    big = np.arange(10_000_000, dtype=np.int64)
    wrong = int((big * big).sum())   # 真值 333333283333335000000，远超 int64 上限
    print(f"不取模的 (a*a).sum() = {wrong}  ← 静默溢出，是错的")


def main() -> None:
    quick = "--quick" in sys.argv

    section("1. 基准：4 个任务 × 10M")
    three_ways(10_000_000)

    if not quick:
        demo_doubled()

    demo_process_cost()
    demo_numpy()


if __name__ == "__main__":
    main()
