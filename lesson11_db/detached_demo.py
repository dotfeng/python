"""为什么仓储必须返回 dataclass，而不是 ORM 对象。

一句话：ORM 对象是"活的"，它的属性绑定在一个还开着的 Session 上。
Session 一关，它就变成一具尸体 —— 访问属性直接抛异常。
"""

from sqlalchemy.orm import Session, sessionmaker

from app.db import make_engine, make_session_factory, prepare_schema
from app.models import Task, TaskStatus
from app.repo_sql import SqlTaskRepo
from app.tables import TaskRow


def setup() -> tuple[object, sessionmaker[Session]]:
    engine = make_engine("sqlite://")
    prepare_schema(engine, reset=True)
    sf = make_session_factory(engine)
    with sf.begin() as s:
        s.add(TaskRow(title="写周报", status=TaskStatus.TODO, priority=2))
    return engine, sf


def case_detached(sf: sessionmaker[Session]) -> str:
    """commit 之后再出块 → 属性全部过期，Session 已关，取不回来。"""
    with sf() as s:
        row = s.get(TaskRow, 1)
        assert row is not None
        s.commit()                 # expire_on_commit=True → 所有属性标记为"过期"
    try:
        return f"读到 {row.title!r}"     # 这一行会炸
    except Exception as exc:
        return f"访问属性失败：{type(exc).__name__}"


def case_id_only(sf: sessionmaker[Session]) -> str:
    """主键是例外：过期状态下拿 id 不需要回库，所以它活着。"""
    with sf() as s:
        row = s.get(TaskRow, 1)
        assert row is not None
        s.commit()
        pk = row.id
    return f"id={pk} 仍可访问（主键不触发回库）"


def case_domain(sf: sessionmaker[Session]) -> str:
    """仓储层在 Session 活着的时候就把值抄进 dataclass，出去随便用。"""
    repo = SqlTaskRepo(sf)
    task = repo.get(1)
    assert isinstance(task, Task)
    return (f"Task(id={task.id}, title={task.title!r}, status={task.status.value}, "
            f"tz={task.created_at.tzinfo})")


def case_frozen() -> str:
    """顺带一句：Task 是 frozen 的，改状态只能 replace 出新对象。"""
    t = Task(id=1, title="a")
    try:
        t.title = "b"          # type: ignore[misc]
        return "居然改成功了"
    except Exception as exc:
        return f"直接赋值失败：{type(exc).__name__}（所以 service 用 dataclasses.replace）"


def main() -> None:
    engine, sf = setup()
    print("1)", case_detached(sf))
    print("2)", case_id_only(sf))
    print("3)", case_domain(sf))
    print("4)", case_frozen())
    engine.dispose()           # type: ignore[attr-defined]


if __name__ == "__main__":
    main()
