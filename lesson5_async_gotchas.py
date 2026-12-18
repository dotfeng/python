"""第 5 课配套：asyncio 的四个坑 + TaskGroup 取消实测

    python lesson5_async_gotchas.py     # 约 10 秒

四坑：gather 在协程外调 / 忘了 await / async 里调阻塞 API / sleep(0) 的真实语义，
外加 TaskGroup 一个兄弟任务抛异常时其余任务被取消的证据。
"""

import asyncio
import gc
import time
import warnings


def section(title: str) -> None:
    print(f"\n{'=' * 6} {title} {'=' * 6}")


async def _one() -> int:
    return 1


def pitfall_1_gather_at_top_level() -> None:
    section("坑 1：gather 必须在协程里调用")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")          # 3.13 会附赠 DeprecationWarning + never awaited
        try:
            asyncio.run(asyncio.gather(_one(), _one()))
        except ValueError as e:
            print(f"ValueError: {e}")
        finally:
            gc.collect()


def pitfall_2_forgot_await() -> None:
    section("坑 2：忘了 await，协程对象根本不会执行")
    ran: list[str] = []

    async def job() -> str:
        ran.append("真的跑了")
        return "done"

    async def main() -> None:
        job()          # 忘了 await：只是创建了一个协程对象，然后丢掉

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        asyncio.run(main())
        gc.collect()
    msgs = [str(w.message) for w in caught if w.category is RuntimeWarning]
    print("ran =", ran)
    print("RuntimeWarning:", msgs)


async def _heartbeat(stop: asyncio.Event, gaps: list[float]) -> None:
    last = time.perf_counter()
    while not stop.is_set():
        await asyncio.sleep(0.01)
        now = time.perf_counter()
        gaps.append(now - last)
        last = now


async def _blocking_case(kind: str) -> None:
    stop = asyncio.Event()
    gaps: list[float] = []
    hb = asyncio.create_task(_heartbeat(stop, gaps))
    await asyncio.sleep(0)       # 让心跳任务先启动

    t = time.perf_counter()
    if kind == "block":
        time.sleep(0.5)                             # ✗ 阻塞事件循环
    elif kind == "await":
        await asyncio.sleep(0.5)                    # ✓ 挂起，循环继续
    else:
        await asyncio.to_thread(time.sleep, 0.5)    # ✓ 丢线程池
    el = time.perf_counter() - t

    stop.set()
    await hb
    print(f"{kind:<6} elapsed={el:.3f}s  ticks={len(gaps):<3} max_gap={max(gaps) * 1000:.0f}ms")


async def pitfall_3_blocking() -> None:
    section("坑 3：async 里调阻塞 API（旁边挂一个每 10ms 打一次卡的心跳任务）")
    for kind in ("block", "await", "thread"):
        await _blocking_case(kind)
    print("注：Windows 定时器粒度 15.6ms，0.01s 实际约 0.016s，所以 0.5s 约 33 次心跳而非 50 次")


async def _ticker(ticks: list[int]) -> None:
    while True:
        ticks[0] += 1
        await asyncio.sleep(0.005)


async def _spin(n: int, yield_every: int) -> int:
    s = 0
    for i in range(n):
        s += i * i
        if yield_every and i % yield_every == 0:
            await asyncio.sleep(0)
    return s


async def pitfall_4_sleep0() -> None:
    section("坑 4：sleep(0) 是“让出事件循环一次”，不是“时间片/让 GIL”")
    n = 1_000_000
    for every in (0, 1000, 10):
        ticks = [0]
        tk = asyncio.create_task(_ticker(ticks))
        t = time.perf_counter()
        await _spin(n, every)
        el = time.perf_counter() - t
        tk.cancel()
        try:
            await tk
        except asyncio.CancelledError:
            pass
        per_yield = (n - 1) // every + 1 if every else 0
        print(f"every={every:<4}: {el * 1000:6.0f}ms  yields={per_yield:<6} ticker ticks={ticks[0]}")


async def _sibling(tag: str, log: list[str]) -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        log.append(f"{tag} 被取消")
        raise


async def _boom() -> None:
    await asyncio.sleep(0.05)
    raise ValueError("boom")


async def taskgroup_cancel() -> None:
    section("TaskGroup：一个兄弟抛异常，其余任务被自动取消")
    log: list[str] = []
    t = time.perf_counter()
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(_sibling("A", log))
            tg.create_task(_sibling("B", log))
            tg.create_task(_boom())
    except* ValueError as eg:
        print(f"捕获 ExceptionGroup: {eg.exceptions}（{time.perf_counter() - t:.2f}s 就返回，没等 10s）")
    print("兄弟任务日志:", log)


def main() -> None:
    pitfall_1_gather_at_top_level()
    pitfall_2_forgot_await()
    asyncio.run(pitfall_3_blocking())
    asyncio.run(pitfall_4_sleep0())
    asyncio.run(taskgroup_cancel())


if __name__ == "__main__":
    main()
