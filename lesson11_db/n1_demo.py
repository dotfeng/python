"""N+1 实测：数 SQL 条数，也数耗时 —— 两件事结论不一样，这才是有意思的地方。

场景：200 个作者，每人 5 本书，遍历作者并取书。
- lazy（默认）：1 条查作者 + 200 条查书 = 201 条
- selectinload：2 条（1 查作者 + 1 条 IN 查书）
- joinedload：1 条（LEFT JOIN，行数会被放大）

本地 SQLite 上 201 条也不会慢，因为每条都在页缓存里、没有网络往返。
到 Postgres + 跨机房就完全是另一件事 —— 下面用 0.5ms RTT 折算给你看。
"""


import time

from sqlalchemy import Engine, ForeignKey, String, create_engine, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    joinedload,
    mapped_column,
    relationship,
    selectinload,
    sessionmaker,
)

from app.db import count_sql

N_AUTHORS = 200
BOOKS_PER = 5
RTT_MS = 0.5            # 同机房 TCP + 查询的平均往返，乐观值


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    books: Mapped[list["Book"]] = relationship(back_populates="author", lazy="select")


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"), index=True)
    title: Mapped[str] = mapped_column(String(50))
    author: Mapped[Author] = relationship(back_populates="books")


def build() -> tuple[Engine, sessionmaker[Session]]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sf = sessionmaker(engine, expire_on_commit=False)
    with sf.begin() as s:
        for i in range(N_AUTHORS):
            s.add(Author(name=f"a{i}", books=[Book(title=f"b{i}-{j}") for j in range(BOOKS_PER)]))
    return engine, sf


def bench(fn, repeat: int = 7, warmup: int = 2) -> float:
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    return min(times)          # 取最小值：抗抖动，得到"乐观上界"


def run(engine: Engine, sf: sessionmaker[Session], mode: str) -> tuple[int, int]:
    """返回 (SQL 条数, 取到的书总数)。"""
    with count_sql(engine) as seen:
        with sf() as s:
            if mode == "lazy":
                authors = s.scalars(select(Author)).all()
                total = sum(len(a.books) for a in authors)
            elif mode == "selectin":
                authors = s.scalars(
                    select(Author).options(selectinload(Author.books))
                ).all()
                total = sum(len(a.books) for a in authors)
            else:
                authors = s.scalars(
                    select(Author).options(joinedload(Author.books))
                ).unique().all()
                total = sum(len(a.books) for a in authors)
    return len(seen), total


def main() -> None:
    engine, sf = build()
    rows = []
    for mode, label in [
        ("lazy", "lazy（默认）"),
        ("selectin", "selectinload"),
        ("joined", "joinedload"),
    ]:
        n_sql, total = run(engine, sf, mode)
        ms = bench(lambda m=mode: run(engine, sf, m))
        rows.append((label, n_sql, ms, total))

    print(f"{N_AUTHORS} 作者 × {BOOKS_PER} 书，共 {N_AUTHORS * BOOKS_PER} 本书\n")
    print(f"{'加载方式':<16}{'SQL 条数':>8}{'耗时(ms)':>12}{'取到书数':>10}{'折算 RTT 代价(ms)':>20}")
    print("-" * 68)
    for label, n_sql, ms, total in rows:
        rtt_cost = n_sql * RTT_MS
        print(f"{label:<16}{n_sql:>8}{ms:>12.1f}{total:>10}{rtt_cost:>20.1f}")

    lazy_ms = rows[0][2]
    best_ms = min(r[2] for r in rows[1:])
    print(f"\n本地耗时：lazy {lazy_ms:.1f}ms vs 最优预加载 {best_ms:.1f}ms "
          f"（lazy 只有 {lazy_ms / best_ms:.2f}x）")
    print(f"若每条 SQL 有 {RTT_MS}ms 网络往返："
          f"{rows[0][1]} × {RTT_MS} = {rows[0][1] * RTT_MS:.0f}ms "
          f"vs {rows[1][1]} × {RTT_MS} = {rows[1][1] * RTT_MS:.1f}ms "
          f"（{rows[0][1] * RTT_MS / (rows[1][1] * RTT_MS):.0f}x）")


if __name__ == "__main__":
    main()
