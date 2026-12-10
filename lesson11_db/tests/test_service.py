from datetime import date

import pytest

from app.models import TaskStatus
from app.repo import InMemoryTaskRepo
from app.service import InvalidTransition, TaskNotFound, TaskService


@pytest.fixture
def svc() -> TaskService:
    return TaskService(InMemoryTaskRepo())


def test_create_and_get(svc: TaskService) -> None:
    task = svc.create("  写周报  ", priority=2, due=date(2026, 12, 10))
    assert task.id == 1
    assert task.title == "写周报"          # 自动 strip
    assert task.status is TaskStatus.TODO
    assert svc.get(1) == task


def test_empty_title_rejected(svc: TaskService) -> None:
    with pytest.raises(ValueError, match="标题不能为空"):
        svc.create("   ")


def test_status_flow(svc: TaskService) -> None:
    svc.create("a")
    assert svc.change_status(1, TaskStatus.DOING).status is TaskStatus.DOING
    assert svc.change_status(1, TaskStatus.DONE).status is TaskStatus.DONE


def test_cannot_go_back(svc: TaskService) -> None:
    svc.create("a")
    svc.change_status(1, TaskStatus.DONE)
    with pytest.raises(InvalidTransition):
        svc.change_status(1, TaskStatus.TODO)


def test_missing_task(svc: TaskService) -> None:
    with pytest.raises(TaskNotFound):
        svc.get(99)
    with pytest.raises(TaskNotFound):
        svc.delete(99)


def test_list_pagination(svc: TaskService) -> None:
    for i in range(5):
        svc.create(f"t{i}")
    assert len(svc.list(limit=2, offset=0)) == 2
    assert len(svc.list(limit=2, offset=4)) == 1
