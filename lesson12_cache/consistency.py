"""缓存与数据库的双写一致性：脏读窗口是怎么长出来的。

不改代码靠想象是想不明白的，所以这里用 threading.Event 把交错**固定**下来：
让"读线程读到旧值"和"写线程改完库"精确地在同一个窗口里发生。

结论先给：
  · 先删缓存再写库 → 能脏，窗口最大
  · 先写库再删缓存 → 也能脏，但窗口更小（工业界默认选它）
  · 延迟双删 → 能挡住这个具体交错
  · 版本号 → 唯一真正彻底的解法
"""

import threading
import time
from dataclasses import dataclass

import fakeredis


@dataclass
class DB:
    value: str = "v1"
    lock: threading.Lock = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.lock = threading.Lock()

    def read(self) -> str:
        time.sleep(0.005)                     # 模拟一次 5ms 的查询
        with self.lock:
            return self.value

    def write(self, v: str) -> None:
        time.sleep(0.005)
        with self.lock:
            self.value = v


def scheme_a_delete_then_write() -> tuple[str, str]:
    """先删缓存，再写库。"""
    r = fakeredis.FakeRedis()
    db = DB()
    r.set("k", db.value)                      # 初始缓存 = v1
    reader_got_old, reader_may_fill = threading.Event(), threading.Event()
    writer_done = threading.Event()

    def reader() -> None:
        r.delete("k")                          # 模拟缓存刚好过期/被删
        old = db.read()                        # ← 读到旧值 v1
        reader_got_old.set()
        reader_may_fill.wait(1)                # 停在这里，等写线程先干完
        r.set("k", old)                        # 回填旧值

    def writer() -> None:
        reader_got_old.wait(1)
        r.delete("k")                          # 先删
        db.write("v2")                         # 再写库
        writer_done.set()
        reader_may_fill.set()                  # 放行读线程回填

    t1 = threading.Thread(target=reader); t2 = threading.Thread(target=writer)
    t1.start(); t2.start(); t1.join(); t2.join()
    return db.value, r.get("k").decode()


def scheme_b_write_then_delete() -> tuple[str, str]:
    """先写库，再删缓存（推荐方案），同样能被交错打败。"""
    r = fakeredis.FakeRedis()
    db = DB()
    r.set("k", db.value)
    reader_got_old, reader_may_fill = threading.Event(), threading.Event()

    def reader() -> None:
        r.delete("k")
        old = db.read()                        # 读到 v1
        reader_got_old.set()
        reader_may_fill.wait(1)
        r.set("k", old)                        # 回填 v1

    def writer() -> None:
        reader_got_old.wait(1)
        db.write("v2")                         # 先写库
        r.delete("k")                          # 再删缓存 —— 但读者马上又填回去
        reader_may_fill.set()

    t1 = threading.Thread(target=reader); t2 = threading.Thread(target=writer)
    t1.start(); t2.start(); t1.join(); t2.join()
    return db.value, r.get("k").decode()


def scheme_c_delayed_double_delete() -> tuple[str, str]:
    """延迟双删：写库后删一次，等一个"读回填窗口"再删一次。"""
    r = fakeredis.FakeRedis()
    db = DB()
    r.set("k", db.value)
    reader_got_old, reader_may_fill = threading.Event(), threading.Event()

    def reader() -> None:
        r.delete("k")
        old = db.read()
        reader_got_old.set()
        reader_may_fill.wait(1)
        r.set("k", old)

    def writer() -> None:
        reader_got_old.wait(1)
        db.write("v2")
        r.delete("k")                          # 第一次删
        reader_may_fill.set()                  # 放行回填（脏值进缓存）
        time.sleep(0.05)                       # 等回填写完
        r.delete("k")                          # 第二次删：把脏值清掉
        time.sleep(0.005)
        r.set("k", db.value)                   # 或者直接回填正确值

    t1 = threading.Thread(target=reader); t2 = threading.Thread(target=writer)
    t1.start(); t2.start(); t1.join(); t2.join()
    return db.value, r.get("k").decode()


def main() -> None:
    for name, fn in [
        ("A 先删缓存 → 再写库", scheme_a_delete_then_write),
        ("B 先写库 → 再删缓存", scheme_b_write_then_delete),
        ("C 延迟双删", scheme_c_delayed_double_delete),
    ]:
        db_v, cache_v = fn()
        verdict = "一致" if db_v == cache_v else f"脏！缓存还停在 {cache_v}"
        print(f"{name:<22} 库={db_v} 缓存={cache_v}  → {verdict}")
    print("\n注意：A/B 的脏值会一直留着，直到 TTL 到期 —— ")
    print("这就是为什么缓存 TTL 不只是省内存，它是最后的兜底。")


if __name__ == "__main__":
    main()
