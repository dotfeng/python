"""实测：把数据层改成 async，在 SQLite 上到底是快了还是慢了。

单看"async 更现代"就动手改，是要付代价的 —— 代价有两块：
1. 代码代价：TaskRepo 每个方法都变成 async，service.py 6 个方法全要加 await（本题里就是"一行不改"直接作废）
2. 运行代价：aiosqlite 本质是"把同步调用丢进线程池"，多一次跨线程调度

不猜，量给你看。
"""

import asyncio
import sqlite3
import tempfile
import time
from pathlib import Path

import aiosqlite

from app.db import make_engine, make_session_factory, prepare_schema
from app.models import Task
from app.repo_sql import SqlTaskRepo

N = 2000


def bench_sync(db: Path, n: int) -> float:
    engine = make_engine(f"sqlite:///{db.as_posix()}")
    prepare_schema(engine, reset=True)
    repo = SqlTaskRepo(make_session_factory(engine))
    t0 = time.perf_counter()
    for i in range(n):
        repo.add(Task(id=0, title=f"t{i}"))
    dt = (time.perf_counter() - t0) * 1000
    engine.dispose()
    return dt


async def bench_async(db: Path, n: int) -> float:
    conn = await aiosqlite.connect(db.as_posix())
    await conn.execute(
        "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL)"
    )
    await conn.commit()
    t0 = time.perf_counter()
    for i in range(n):
        await conn.execute("INSERT INTO tasks (title) VALUES (?)", (f"t{i}",))
        await conn.commit()          # 每条都提交：和上面 repo.add 的行为对齐（各自一个事务）
    dt = (time.perf_counter() - t0) * 1000
    await conn.close()
    return dt


async def bench_async_batched(db: Path, n: int) -> float:
    conn = await aiosqlite.connect(db.as_posix())
    await conn.execute(
        "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL)"
    )
    t0 = time.perf_counter()
    await conn.executemany(
        "INSERT INTO tasks (title) VALUES (?)", [(f"t{i}",) for i in range(n)]
    )
    await conn.commit()              # 一个事务
    dt = (time.perf_counter() - t0) * 1000
    await conn.close()
    return dt


def bench_sync_batched(db: Path, n: int) -> float:
    """同步 + 单事务，作为公平对照。"""
    with sqlite3.connect(db.as_posix()) as c:
        c.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT)")
        t0 = time.perf_counter()
        c.executemany("INSERT INTO tasks (title) VALUES (?)", [(f"t{i}",) for i in range(n)])
        c.commit()
        dt = (time.perf_counter() - t0) * 1000
    return dt


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="async_"))
    s1 = bench_sync(tmp / "s.db", N)
    a1 = asyncio.run(bench_async(tmp / "a.db", N))
    s2 = bench_sync_batched(tmp / "sb.db", N)
    a2 = asyncio.run(bench_async_batched(tmp / "ab.db", N))

    print(f"{N} 条 INSERT，每条一个事务（等价于 repo.add 逐条调用）：")
    print(f"  同步 SQLAlchemy (ORM)   {s1:8.1f} ms")
    print(f"  asyncio + aiosqlite     {a1:8.1f} ms   {a1 / s1:5.2f}x")
    print(f"\n{N} 条 INSERT，单个事务（executemany）：")
    print(f"  同步 sqlite3            {s2:8.1f} ms")
    print(f"  asyncio + aiosqlite     {a2:8.1f} ms   {a2 / s2:5.2f}x")
    print("\n结论：本地 SQLite 上 async 没有收益（服务 CPU 和 IO 是同一台机器，"
          "没啥可等的）；\n"
          "      收益只在'等网络'时才出现 —— 换成 Postgres 跨机器，"
          "同步驱动会把线程池占死，async 才真正省资源。")


if __name__ == "__main__":
    main()
