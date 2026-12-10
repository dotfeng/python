"""SQL 版仓储：实现 `app.repo.TaskRepo` 这个 Protocol，签名一个都没变。

`app/repo.py` 里的 `TaskRepo` 是同步的（`def get(...) -> Task | None`），
所以这里也只能是同步的 —— 一行 async 都不能有，否则 `service.py` 就得跟着改。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Task, TaskStatus
from app.tables import TaskRow


class SqlTaskRepo:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sf = session_factory

    # ---- 写 ----

    def add(self, task: Task) -> Task:
        # sessionmaker.begin() 出块即 commit，异常自动 rollback，不需要手写 try/except
        with self._sf.begin() as s:
            row = TaskRow.from_domain(task)   # 里面没写 id，数据库发号
            s.add(row)
            s.flush()                          # 拿到自增 id，无需 commit
            return row.to_domain()

    def update(self, task: Task) -> Task:
        with self._sf.begin() as s:
            row = s.get(TaskRow, task.id)
            if row is None:                    # service 已经 get 过，正常走不到
                raise LookupError(f"任务 {task.id} 不存在")
            row.title = task.title
            row.status = task.status
            row.priority = task.priority
            row.due = task.due
            s.flush()
            return row.to_domain()

    def delete(self, task_id: int) -> bool:
        with self._sf.begin() as s:
            row = s.get(TaskRow, task_id)
            if row is None:
                return False
            s.delete(row)
            return True

    # ---- 读 ----

    def get(self, task_id: int) -> Task | None:
        with self._sf() as s:
            row = s.get(TaskRow, task_id)
            return None if row is None else row.to_domain()

    def list(self, status: TaskStatus | None, limit: int, offset: int) -> list[Task]:
        stmt = select(TaskRow).order_by(TaskRow.id).limit(limit).offset(offset)
        if status is not None:
            stmt = stmt.where(TaskRow.status == status)
        with self._sf() as s:
            return [row.to_domain() for row in s.scalars(stmt)]
