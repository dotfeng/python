"""契约测试：不关心底层是 dict 还是 SQLite，只关心 `TaskRepo` 这个契约成立。

`repo` 夹具会把每个用例跑两遍（memory / sql），
`test_service.py` 里那 6 条断言一条没改 —— 这就是"服务层无感换库"的证据。
"""

from datetime import UTC, date, datetime

import pytest

from app.models import Task, TaskStatus
from app.repo import TaskRepo
from app.repo_sql import SqlTaskRepo
from app.service import InvalidTransition, TaskNotFound, TaskService


@pytest.fixture
def svc(repo) -> TaskService:
    return TaskService(repo)


def test_create_assigns_id_starting_at_1(svc: TaskService) -> None:
    task = svc.create("  写周报  ", priority=2, due=date(2026, 12, 10))
    assert task.id == 1
    assert task.title == "写周报"
    assert task.status is TaskStatus.TODO
    assert svc.get(1) == task


def test_pagination_is_stable(svc: TaskService) -> None:
    for i in range(5):
        svc.create(f"t{i}")
    assert [t.title for t in svc.list(limit=2, offset=0)] == ["t0", "t1"]
    assert len(svc.list(limit=2, offset=4)) == 1
    assert len(svc.list(status=TaskStatus.DONE)) == 0


def test_status_flow_and_guard(svc: TaskService) -> None:
    svc.create("a")
    assert svc.change_status(1, TaskStatus.DOING).status is TaskStatus.DOING
    assert svc.change_status(1, TaskStatus.DONE).status is TaskStatus.DONE
    with pytest.raises(InvalidTransition):
        svc.change_status(1, TaskStatus.TODO)


def test_delete_reports_whether_it_hit(svc: TaskService) -> None:
    svc.create("a")
    assert svc.delete(1) is None                # service 返回 None
    with pytest.raises(TaskNotFound):
        svc.delete(1)                           # 第二次就没了


def test_missing_task(svc: TaskService) -> None:
    with pytest.raises(TaskNotFound):
        svc.get(99)


def test_created_at_keeps_timezone(svc: TaskService) -> None:
    """这一条是 in-memory 版免费通过、SQLite 版最容易翻车的地方。"""
    task = svc.create("a")
    assert task.created_at.tzinfo is not None
    assert task.created_at.astimezone(UTC).replace(microsecond=0) <= datetime.now(UTC)

    again = svc.get(1)
    assert again is not None
    assert again == task                        # 从库里读回来必须与原对象相等


def test_sql_repo_returns_detached_dataclass(repo: TaskRepo) -> None:
    """仓储返回的必须是领域对象，而不是绑在 Session 上的 ORM 实例。"""
    if not isinstance(repo, SqlTaskRepo):
        pytest.skip("只对 SQL 版有意义")
    got = repo.add(Task(id=0, title="x"))
    assert type(got) is Task                    # 不是 TaskRow
    assert not hasattr(got, "_sa_instance_state")
