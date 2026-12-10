"""第 5 课配套代码：并发模型实测

    python lesson5_concurrency.py

注意：所有演示都收进 main()，因为 Windows 用 spawn 启动子进程，
模块会被重新导入，顶层代码会再执行一遍。
"""

import asyncio
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


# ---------- 1. I/O 密集：三种写法耗时对比 ----------
def fetch_sync(name: str, delay: float = 0.5) -> str:
    time.sleep(delay)          # 模拟网络请求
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


# ---------- 2. 竞态 ----------
counter = 0


def bump_racy() -> None:
    global counter
    for _ in range(10_000):
        tmp = counter
        time.sleep(0)          # 主动让出线程，模拟被抢占
        counter = tmp + 1      # 读-改-写不是原子操作


def bump_locked(lock: threading.Lock) -> None:
    global counter
    for _ in range(10_000):
        with lock:
            counter += 1


def demo_race() -> None:
    global counter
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


# ---------- 3. CPU 密集：线程为什么救不了你 ----------
def cpu_work(n: int = 10_000_000) -> int:
    return sum(i * i for i in range(n))   # 纯 Python 循环，全程持有 GIL


def demo_cpu() -> None:
    jobs = 4

    t = time.perf_counter()
    for _ in range(jobs):
        cpu_work()
    print(f"串行        : {time.perf_counter() - t:.2f}s")

    t = time.perf_counter()
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        list(ex.map(cpu_work, [10_000_000] * jobs))
    print(f"线程池 x{jobs}  : {time.perf_counter() - t:.2f}s")

    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        list(ex.map(cpu_work, [10_000_000] * jobs))
    print(f"进程池 x{jobs}  : {time.perf_counter() - t:.2f}s")


# ---------- 4. asyncio 的四个关键点 ----------
async def demo_async() -> None:
    # (1) 忘了 await：协程对象根本没跑
    async def bad() -> None:
        asyncio.sleep(0.1)     # 少了 await

    await bad()                # 不报错，但什么都没发生

    # (2) 超时
    async def slow() -> None:
        await asyncio.sleep(1)

    try:
        async with asyncio.timeout(0.2):
            await slow()
    except TimeoutError:
        print("timeout: 0.2s 后放弃等待")

    # (3) TaskGroup：结构化并发，等价 Kotlin 的 coroutineScope
    async def worker(i: int) -> int:
        await asyncio.sleep(0.1)
        return i * i

    t = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(worker(i)) for i in range(5)]
    print(f"TaskGroup: {[t.result() for t in tasks]} 耗时 {time.perf_counter() - t:.2f}s")

    # (4) 阻塞库怎么办：丢到线程池，别卡住事件循环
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
