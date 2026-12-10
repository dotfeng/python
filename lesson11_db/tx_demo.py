"""事务实测：四种写法，四种结果。全部用真实文件库，dot 完用新引擎重查。

结论先放这里：**能保证原子性的只有 `with session.begin()` 这一种**。
仓储层每个方法自己开一个事务，是为了让单条操作简单；
一旦一个业务动作要改多行，"每次调用一个事务"就等于没有事务。
"""

import tempfile
from datetime import UTC, datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError, StatementError

from app.db import make_engine, make_session_factory, prepare_schema
from app.models import Task
from app.repo_sql import SqlTaskRepo
from app.tables import TaskRow


def fresh(path: Path) -> Engine:
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    prepare_schema(engine, reset=True)
    return engine


def rows(path: Path) -> int:
    """另开一个引擎来数 —— 不复用被观测的那个连接，避免看到未提交的脏读。"""
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    with engine.connect() as c:
        n = c.execute(sa.text("SELECT count(*) FROM tasks")).scalar_one()
    engine.dispose()
    return int(n)


def case_a(path: Path) -> str:
    """A. session.begin() 块内抛异常 → 回滚"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    try:
        with sf.begin() as s:
            s.add(TaskRow(title="A", status="todo"))
            s.flush()
            raise RuntimeError("业务校验失败")
    except RuntimeError:
        pass
    engine.dispose()
    return f"事务块内抛异常后 → {rows(path)} 行"


def case_b(path: Path) -> str:
    """B. 裸 Session，flush 了但没 commit 就 close → 一样回滚"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    s = sf()
    s.add(TaskRow(title="B", status="todo"))
    s.flush()
    s.close()                     # 没有 commit，close 时回滚
    engine.dispose()
    return f"flush 后未 commit 就 close → {rows(path)} 行"


def case_c(path: Path) -> str:
    """C. commit 成功之后才抛异常 → 数据已经落盘，回不去"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    with sf.begin() as s:
        s.add(TaskRow(title="C", status="todo"))
    try:
        raise RuntimeError("提交之后才发现下游通知失败")
    except RuntimeError:
        pass
    engine.dispose()
    return f"commit 之后抛异常 → {rows(path)} 行（数据留下了）"


def case_d(path: Path) -> str:
    """D. 逐条调用仓储：第 3 条失败，前 2 条已经各自提交 → 半截数据"""
    engine = fresh(path)
    repo = SqlTaskRepo(make_session_factory(engine))
    good = datetime.now(UTC)
    bad = datetime(2026, 1, 1)          # naive：被 UTCDateTime 拒绝
    ok = fail = 0
    last = ""
    for i, ts in enumerate([good, good, bad]):
        try:
            repo.add(Task(id=0, title=f"import-{i}", created_at=ts))
            ok += 1
        except (ValueError, StatementError) as exc:
            fail += 1
            last = type(exc).__name__
    engine.dispose()
    return f"逐条导入 3 条（第 3 条失败{last}）→ 成功 {ok} 失败 {fail}，库里 {rows(path)} 行"


def case_e(path: Path) -> str:
    """E. 反过来：把 3 条包在同一个事务里，第 3 条失败 → 全都没进"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    good = datetime.now(UTC)
    bad = datetime(2026, 1, 1)
    try:
        with sf.begin() as s:
            for i, ts in enumerate([good, good, bad]):
                s.add(TaskRow(title=f"bulk-{i}", status="todo", created_at=ts))
                s.flush()
    except (ValueError, StatementError):
        pass
    engine.dispose()
    return f"同一事务内批量 3 条（第 3 条失败）→ 库里 {rows(path)} 行"


def case_f(path: Path) -> str:
    """F. SQLite 不检查 VARCHAR 长度，也不检查 NOT NULL 之外的很多东西"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    with sf.begin() as s:
        s.add(TaskRow(title="字" * 5000, status="todo"))   # 列声明是 String(200)
    engine.dispose()
    return f"title 塞 5000 字进 String(200) → 库里 {rows(path)} 行，没有报错"


def case_g(path: Path) -> str:
    """G. 但 CHECK 约束（我们的 status 枚举）是真拦的"""
    engine = fresh(path)
    sf = make_session_factory(engine)
    msg = "没报错"
    try:
        with sf.begin() as s:
            s.add(TaskRow(title="x", status="invalid_status"))
    except (IntegrityError, LookupError, ValueError) as exc:
        msg = type(exc).__name__
    engine.dispose()
    return f"status 写非法值 → {msg}，库里 {rows(path)} 行"


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="tx_"))
    for i, case in enumerate([case_a, case_b, case_c, case_d, case_e, case_f, case_g]):
        print(case(tmp / f"t{i}.db"))


if __name__ == "__main__":
    main()
