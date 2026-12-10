"""缓存层：一个 get_or_load，三个必须想清楚的点。

1. 存什么格式（json / pickle / 只存 id）
2. TTL 多长，以及过期后第一个请求会怎样
3. 缓存穿了、击穿了、雪崩了分别怎么办

这台机器上没有 Redis 服务，所以用 fakeredis —— 它实现了 redis-py 的完整命令集
（含 Lua / SETNX / ZADD），语义是真的，唯一没有的是**网络往返**。
所以下面所有耗时都是"命令处理时间"，不含 RTT；讲义里会标明这一点。
"""

import json
import pickle
import time
from typing import Any, Callable

import fakeredis

TTL = 60


def make_redis() -> fakeredis.FakeRedis:
    return fakeredis.FakeRedis()


# ---------- 序列化：三种存法的体积差 ----------

def sizes(payload: dict[str, Any]) -> dict[str, int]:
    as_json = json.dumps(payload, ensure_ascii=False).encode()
    as_pickle = pickle.dumps(payload)
    as_msgpack_like = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
    return {
        "json(默认空格)": len(as_json),
        "json(紧凑)": len(as_msgpack_like),
        "pickle": len(as_pickle),
    }


# ---------- 基础读写 ----------

class Cache:
    def __init__(self, r: fakeredis.FakeRedis, ttl: int = TTL) -> None:
        self.r = r
        self.ttl = ttl
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Any | None:
        raw = self.r.get(key)
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        return json.loads(raw)

    def set(self, key: str, value: Any) -> None:
        self.r.set(key, json.dumps(value, ensure_ascii=False), ex=self.ttl)

    def get_or_load(self, key: str, loader: Callable[[], Any]) -> tuple[Any, str]:
        hit = self.get(key)
        if hit is not None:
            return hit, "hit"
        value = loader()
        self.set(key, value)
        return value, "miss"

    def stats(self) -> str:
        total = self.hits + self.misses
        rate = self.hits / total * 100 if total else 0
        return f"hits={self.hits} misses={self.misses} 命中率={rate:.1f}%"


def slow_source(key: str) -> dict[str, Any]:
    """假装是一次 20ms 的数据库查询。"""
    time.sleep(0.02)
    return {"key": key, "rows": list(range(50))}


def main() -> None:
    r = make_redis()

    print("1) 序列化体积（同一份 50 行结果）")
    for k, v in sizes(slow_source("task:1")).items():
        print(f"   {k:<16}{v:>7} 字节")

    print("\n2) 冷 vs 热（回源 20ms）")
    c = Cache(r)
    t0 = time.perf_counter()
    _, tag1 = c.get_or_load("task:1", lambda: slow_source("task:1"))
    t1 = time.perf_counter()
    _, tag2 = c.get_or_load("task:1", lambda: slow_source("task:1"))
    t2 = time.perf_counter()
    print(f"   第一次 {tag1:<4} {(t1-t0)*1000:7.2f} ms")
    print(f"   第二次 {tag2:<4} {(t2-t1)*1000:7.2f} ms   "
          f"快 {(t1-t0)/(t2-t1):.0f}x")
    print("   " + c.stats())

    print("\n3) TTL 语义")
    r.set("k", "v", ex=2)
    print(f"   写入后 ttl={r.ttl('k')}s, 存在={r.exists('k')}")
    print(f"   2 秒后再看（这里不真等，用 pexpire 手工推进语义）：")
    r.pexpire("k", 1)
    time.sleep(0.01)
    print(f"   设置 1ms 过期后 exists={r.exists('k')}（已过期，get 返回 None）")

    print("\n4) 先 SET 再 EXPIRE 的原子性缺口")
    r.delete("a")
    r.set("a", "v")          # 如果进程在这里崩掉 → 永久 key，内存泄漏
    r.expire("a", 60)
    print(f"   分两步：set 与 expire 之间有窗口，崩了就是永不过期的 key")
    r.set("b", "v", ex=60)
    print(f"   一步到位：SET b v EX 60 → ttl={r.ttl('b')}s，没有窗口")


if __name__ == "__main__":
    main()
