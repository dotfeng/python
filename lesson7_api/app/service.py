"""业务层：不 import fastapi，一行也不。这样它可以用纯单元测试覆盖。"""

from dataclasses import replace
from datetime import date

from app.models import Task, TaskStatus
from app.repo import TaskRepo


class TaskNotFound(LookupError):
    pass


class InvalidTransition(ValueError):
    pass


ALLOWED: set[tuple[TaskStatus, TaskStatus]] = {
    (TaskStatus.TODO, TaskStatus.DOING),
    (TaskStatus.TODO, TaskStatus.DONE),
    (TaskStatus.DOING, TaskStatus.DONE),
}


class TaskService:
    def __init__(self, repo: TaskRepo) -> None:
        self._repo = repo

    def _require(self, task_id: int) -> Task:
        task = self._repo.get(task_id)
        if task is None:
            raise TaskNotFound(f"任务 {task_id} 不存在")
        return task

    def create(self, title: str, priority: int = 3, due: date | None = None) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("标题不能为空")
        return self._repo.add(Task(id=0, title=title, priority=priority, due=due))

    def get(self, task_id: int) -> Task:
        return self._require(task_id)

    def list(self, status: TaskStatus | None = None, limit: int = 20, offset: int = 0) -> list[Task]:
        return self._repo.list(status, limit, offset)

    def rename(self, task_id: int, title: str) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("标题不能为空")
        return self._repo.update(replace(self._require(task_id), title=title))

    def change_status(self, task_id: int, new: TaskStatus) -> Task:
        task = self._require(task_id)
        if task.status == new:
            return task
        if (task.status, new) not in ALLOWED:
            raise InvalidTransition(f"不能从 {task.status} 变为 {new}")
        return self._repo.update(replace(task, status=new))

    def delete(self, task_id: int) -> None:
        if not self._repo.delete(task_id):
            raise TaskNotFound(f"任务 {task_id} 不存在")
