"""测试夹具：同一批断言，跑在两个仓储实现上。

顶部这行必须在 import app.* 之前执行 —— 因为 `app.db.make_engine` 读的是
环境变量。测试用内存库，这样每个测试都是干净的，也不留下 .db 文件。
"""

import os

os.environ["TASK_DB_URL"] = "sqlite://"

from collections.abc import Iterator

import pytest

from app.db import make_engine, make_session_factory, prepare_schema
from app.repo import TaskRepo, InMemoryTaskRepo
from app.repo_sql import SqlTaskRepo


@pytest.fixture(params=["memory", "sql"])
def repo(request: pytest.FixtureRequest) -> Iterator[TaskRepo]:
    if request.param == "memory":
        yield InMemoryTaskRepo()
        return
    engine = make_engine("sqlite://")          # StaticPool：全测试共用一个连接
    prepare_schema(engine, reset=True)
    yield SqlTaskRepo(make_session_factory(engine))
    engine.dispose()
