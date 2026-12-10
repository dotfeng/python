"""缓存击穿（stampede / dog-pile）：50 个并发请求遇上同一个 key 过期。

不加锁：50 个请求全都没命中，全都回源 → 数据库瞬间被同一个查询打 50 次。
加 SETNX 单飞锁：只有 1 个回源，其余 49 个等它写进缓存后直接读。

这是"缓存"和"锁"必须一起讲的原因：缓存本身不解决并发，只把并发推到了回源那一刻。
"""

import threading
import time
from collections import Counter

import fakeredis

from cache_layer import Cache, slow_source

N = 50
SOURCE_COST = 0.02          # 回源 20ms
LOCK_TTL = 5


def run_plain() -> tuple[int, float]:
    """无保护：所有人都回源。"""
    r = fakeredis.FakeRedis()
    cache = Cache(r)
    calls: Counter[str] = Counter()
    barrier = threading.Barrier(N)

    def worker() -> None:
        barrier.wait()                     # 让 20 个线程尽量同时出发
        def loader():
            calls["load"] += 1
            time.sleep(SOURCE_COST)
            return slow_source("hot")
        cache.get_or_load("hot", loader)

    threads = [threading.Thread(target=worker) for _ in range(N)]
    t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    return calls["load"], (time.perf_counter() - t0) * 1000


def run_with_lock() -> tuple[dict[str, int], float]:
    """SETNX 单飞：只有拿到锁的那个回源。"""
    r = fakeredis.FakeRedis()
    cache = Cache(r)
    calls: Counter[str] = Counter()
    barrier = threading.Barrier(N)
    lock_key = "lock:hot"

    def worker() -> None:
        barrier.wait()
        hit = cache.get("hot")
        if hit is not None:
            calls["hit"] += 1
            return
        if r.set(lock_key, "1", nx=True, ex=LOCK_TTL):    # 我是那一个
            calls["leader"] += 1
            try:
                value = slow_source("hot")
                time.sleep(SOURCE_COST)
                cache.set("hot", value)
            finally:
                r.delete(lock_key)                        # 一定要 finally 释放
            calls["loaded"] += 1
            return
        # 没拿到锁：等缓存被填好（带超时，别死等）
        deadline = time.perf_counter() + LOCK_TTL
        while time.perf_counter() < deadline:
            hit = cache.get("hot")
            if hit is not None:
                calls["waited"] += 1
                return
            time.sleep(0.001)
        calls["timeout"] += 1

    threads = [threading.Thread(target=worker) for _ in range(N)]
    t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    return dict(calls), (time.perf_counter() - t0) * 1000


def main() -> None:
    n_plain, ms_plain = run_plain()
    print(f"无保护   回源 {n_plain} 次，{ms_plain:.1f} ms")

    calls, ms_lock = run_with_lock()
    print(f"SETNX    回源 {calls.get('loaded', 0)} 次，"
          f"等缓存 {calls.get('waited', 0)} 个，"
          f"直接命中 {calls.get('hit', 0)} 个，"
          f"超时 {calls.get('timeout', 0)} 个，{ms_lock:.1f} ms")

    print(f"\n回源次数：{n_plain} → {calls.get('loaded', 0)}，"
          f"降了 {n_plain / max(calls.get('loaded', 1), 1):.0f}x")
    print("代价：其余请求要等一次回源的时间（这里约 20ms），"
          "换来数据库少挨 49 次同样的查询。")
    print("\n两个必须补的细节：")
    print("  · 锁要带 TTL：持有锁的进程崩了，锁自己会过期，不会永久阻塞")
    print("  · 等锁要有超时：等不到就自己回源或返回降级值，别死等")


if __name__ == "__main__":
    main()
