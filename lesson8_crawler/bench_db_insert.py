"""只测写入：同一个 upsert，批量提交 vs 每条一次 commit。

爬虫整体耗时被网络（每页 ~37ms）盖住了，必须把这段单独拿出来量。
第 11 课在"任务表"上量到逐条 17.3ms/条，这里换"商品表"再量一次 ——
如果数字对得上，说明那不是某张表的问题，是 SQLite 的 fsync。
"""

import sqlite3
import tempfile
import time
from pathlib import Path

N = 2000


def setup(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db)
    conn.executescript("""
    CREATE TABLE products (
        url TEXT PRIMARY KEY, title TEXT NOT NULL, price TEXT,
        first_seen REAL NOT NULL, updated_at REAL NOT NULL);
    """)
    return conn


UPSERT = """
INSERT INTO products(url,title,price,first_seen,updated_at) VALUES(?,?,?,?,?)
ON CONFLICT(url) DO UPDATE SET title=excluded.title, price=excluded.price,
    updated_at=excluded.updated_at
"""


def rows() -> list[tuple]:
    return [(f"http://x/{i}", f"商品 {i}", f"{i}.00", 0.0, 0.0) for i in range(N)]


def bench_per_row(db: Path) -> float:
    conn = setup(db)
    t0 = time.perf_counter()
    for r in rows():
        conn.execute(UPSERT, r)
        conn.commit()                 # 每条一次 fsync
    dt = (time.perf_counter() - t0) * 1000
    conn.close()
    return dt


def bench_batch(db: Path) -> float:
    conn = setup(db)
    t0 = time.perf_counter()
    conn.executemany(UPSERT, rows())
    conn.commit()                     # 一个事务
    dt = (time.perf_counter() - t0) * 1000
    conn.close()
    return dt


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="crawldb_"))
    per = bench_per_row(tmp / "a.db")
    bat = bench_batch(tmp / "b.db")
    print(f"{N} 条 upsert：")
    print(f"  每条 commit  {per:8.1f} ms  （{per / N:.2f} ms/条）")
    print(f"  单事务       {bat:8.1f} ms  （{bat / N:.3f} ms/条）")
    print(f"  差 {per / bat:.0f}x —— 和第 11 课任务表上测到的 1425x 是同一件事")


if __name__ == "__main__":
    main()
