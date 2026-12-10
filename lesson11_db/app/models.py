from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum


class TaskStatus(StrEnum):
    TODO = "todo"
    DOING = "doing"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class Task:
    id: int
    title: str
    status: TaskStatus = TaskStatus.TODO
    priority: int = 3
    due: date | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
