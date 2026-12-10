"""Pydantic 模型：入参与出参分开，不要一个模型走天下。"""

from datetime import date, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.models import TaskStatus

T = TypeVar("T")


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100, description="任务标题")
    priority: int = Field(default=3, ge=1, le=5, description="1 最高，5 最低")
    due: date | None = Field(default=None, description="截止日期")


class TaskUpdate(BaseModel):
    """全部可选：PATCH 语义，只改传了的字段。"""

    title: str | None = Field(default=None, min_length=1, max_length=100)
    priority: int | None = Field(default=None, ge=1, le=5)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # 允许直接从 dataclass 转换

    id: int
    title: str
    status: TaskStatus
    priority: int
    due: date | None
    created_at: datetime


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class ErrorOut(BaseModel):
    code: str
    detail: str
