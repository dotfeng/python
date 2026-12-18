"""第 5 课配套代码：并发模型实测（主线）

    python lesson5_concurrency.py

四段：I/O 密集三种写法 / 竞态与字节码 / CPU 密集（3 轮取最好）/ asyncio 三个正向要点。
另外三个配套脚本：
    lesson5_cpu_scaling.py   5.2 负载翻倍 / 5.3 进程池代价、numpy 向量化
    lesson5_async_gotchas.py 5.5 四个坑实录 + TaskGroup 取消兄弟任务
    lesson5_fastapi_conc.py  5.7 FastAPI 三种端点的并发对比

注意：所有演示都收进 main()，因为 Windows 用 spawn 启动子进程，
模块会被重新导入，顶层代码会再执行一遍。
"""

import asyncio
import dis
import threading
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ---------- 1. I/O 密集：三种写法耗时对比 ----------
def fetch_sync(name: str, delay: float = 0.5) -> str:
    time.sleep(delay)          # 模拟网络请求：time.sleep 会释放 GIL
    return f"{name}:ok"


async def fetch_async(name: str, delay: float = 0.5) -> str:
    await asyncio.sleep(delay)  # 非阻塞等待，事件循环可以去干别的
    return f"{name}:ok"


def demo_io() -> None:
    names = "abc"

    t = time.perf_counter()
    for n in names:
        fetch_sync(n)
    print(f"串行        : {time.perf_counter() - t:.2f}s")

    t = time.perf_counter()
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(fetch_sync, names))
    print(f"线程池      : {time.perf_counter() - t:.2f}s")

    async def run_all() -> None:
        await asyncio.gather(*(fetch_async(n) for n in names))

    t = time.perf_counter()
    asyncio.run(run_all())      # gather 必须在协程内调用
    print(f"asyncio     : {time.perf_counter() - t:.2f}s")


# ---------- 2. 竞态：读-改-写三步不是原子的 ----------
counter = 0


def bump_racy() -> None:
    global counter
    for _ in range(10_000):
        tmp = counter
        time.sleep(0)          # 主动让出线程，模拟被抢占
        counter = tmp + 1      # 读-改-写三步


def bump_locked(lock: threading.Lock) -> None:
    global counter
    for _ in range(10_000):
        with lock:
            counter += 1


def bump_counter(c: Counter) -> None:
    for _ in range(10_000):
        tmp = c["k"]
        time.sleep(0)
        c["k"] = tmp + 1


def _one_bump() -> None:
    global counter
    counter += 1


def demo_race() -> None:
    global counter

    print("counter += 1 的字节码:")
    print("  ", [(i.opname, i.argrepr) for i in dis.get_instructions(_one_bump)])

    counter = 0
    threads = [threading.Thread(target=bump_racy) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"无锁 4 线程累加 40000 次，实际 = {counter}")

    counter = 0
    lock = threading.Lock()
    threads = [threading.Thread(target=bump_locked, args=(lock,)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"加锁 4 线程累加 40000 次，实际 = {counter}")

    c: Counter = Counter()
    threads = [threading.Thread(target=bump_counter, args=(c,)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"Counter 4 线程各 +10000，实际 = {c['k']}（每次不同，但总 < 40000）")


# ---------- 3. CPU 密集：线程为什么救不了你 ----------
def cpu_work(n: int = 10_000_000) -> int:
    return sum(i * i for i in range(n))   # 纯 Python 循环，全程持有 GIL


def demo_cpu() -> None:
    """4 个任务 × 10M：串行 / 线程池 / 进程池。

    三种写法交替跑 3 轮、每轮各测一次，取中位数：本机不同时刻会因后台负载
    波动 2~3 倍，交替测能保证三种写法的「同轮对比」仍然公平。
    """
    jobs = 4
    n = 10_000_000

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


# ---------- 4. asyncio 的三个正向要点 ----------
async def demo_async() -> None:
    # (1) 超时：0.2s 后放弃等待
    async def slow() -> None:
        await asyncio.sleep(1)

    try:
        async with asyncio.timeout(0.2):
            await slow()
    except TimeoutError:
        print("timeout : 0.2s 后放弃等待")

    # (2) TaskGroup：结构化并发，等价 Kotlin 的 coroutineScope
    async def worker(i: int) -> int:
        await asyncio.sleep(0.1)
        return i * i

    t = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(worker(i)) for i in range(5)]
    print(f"TaskGroup: {[t.result() for t in tasks]} 耗时 {time.perf_counter() - t:.2f}s")

    # (3) 阻塞库怎么办：丢到线程池，别卡住事件循环
    t = time.perf_counter()
    await asyncio.gather(*(asyncio.to_thread(time.sleep, 0.2) for _ in range(5)))
    print(f"to_thread: 5 个 0.2s 阻塞调用共 {time.perf_counter() - t:.2f}s")


def main() -> None:
    section("1. I/O 密集")
    demo_io()

    section("2. 竞态")
    demo_race()

    section("3. CPU 密集")
    demo_cpu()

    section("4. asyncio 要点")
    asyncio.run(demo_async())


if __name__ == "__main__":
    main()
