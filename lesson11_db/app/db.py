"""引擎与会话工厂：整个应用只有这一处知道数据库地址。"""

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.tables import Base

DEFAULT_URL = "sqlite:///./tasks.db"


def make_engine(url: str | None = None) -> Engine:
    url = url or os.environ.get("TASK_DB_URL", DEFAULT_URL)
    kwargs: dict[str, object] = {}
    if url.startswith("sqlite"):
        # FastAPI 的 def 端点跑在线程池里，SQLite 默认禁止跨线程复用一个连接
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url or url in ("sqlite://", "sqlite:///"):
            # 内存库是"每个连接一个独立数据库"，不加 StaticPool 会拿到空库
            kwargs["poolclass"] = StaticPool
    return create_engine(url, **kwargs)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=True)


def prepare_schema(engine: Engine, reset: bool = False) -> None:
    """测试/演示用：直接照 ORM 定义建表。生产走 Alembic，不调这个。"""
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@contextmanager
def count_sql(engine: Engine) -> Iterator[list[str]]:
    """统计这一小段代码到底发了多少条 SQL —— 治 N+1 的唯一可靠办法。"""
    seen: list[str] = []

    def hook(
        conn: object, cursor: object, statement: str, parameters: object,
        context: object, executemany: bool,
    ) -> None:
        seen.append(" ".join(statement.split()))

    event.listen(engine, "before_cursor_execute", hook)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", hook)
