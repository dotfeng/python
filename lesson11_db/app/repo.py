"""仓储层：业务层只依赖这个 Protocol，换数据库时只改实现。"""

from typing import Protocol

from app.models import Task, TaskStatus


class TaskRepo(Protocol):
    def add(self, task: Task) -> Task: ...
    def get(self, task_id: int) -> Task | None: ...
    def list(self, status: TaskStatus | None, limit: int, offset: int) -> list[Task]: ...
    def update(self, task: Task) -> Task: ...
    def delete(self, task_id: int) -> bool: ...


class InMemoryTaskRepo:
    """演示用。生产换 SQLAlchemy / asyncpg，TaskService 一行都不用动。"""

    def __init__(self) -> None:
        self._data: dict[int, Task] = {}
        self._next_id = 1

    def add(self, task: Task) -> Task:
        stored = Task(
            id=self._next_id,
            title=task.title,
            status=task.status,
            priority=task.priority,
            due=task.due,
            created_at=task.created_at,
        )
        self._data[stored.id] = stored
        self._next_id += 1
        return stored

    def get(self, task_id: int) -> Task | None:
        return self._data.get(task_id)

    def list(self, status: TaskStatus | None, limit: int, offset: int) -> list[Task]:
        items = [t for t in self._data.values() if status is None or t.status == status]
        items.sort(key=lambda t: t.id)
        return items[offset : offset + limit]

    def update(self, task: Task) -> Task:
        self._data[task.id] = task
        return task

    def delete(self, task_id: int) -> bool:
        return self._data.pop(task_id, None) is not None
