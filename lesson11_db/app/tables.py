"""ORM 映射层：数据库表 ↔ 领域对象的边界就画在这里。

这一层存在的唯一理由是：`app/service.py` 里的 `Task` 是 frozen dataclass，
它不知道 Session、不知道 SQL、也不会在 session 关闭后突然"过期"。
"""

from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Index, Integer, String, TypeDecorator
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.models import Task, TaskStatus


class Base(DeclarativeBase):
    pass


class UTCDateTime(TypeDecorator[datetime]):
    """SQLite 根本没有时区类型，DATETIME 读回来是 naive 的。

    不处理的话，`Task.created_at` 从库里读出来就丢了 tzinfo，
    与 in-memory 版本比较会莫名不等。用 TypeDecorator 把边界钉死：
    进库转 UTC 并剥掉时区，出库补上 UTC。
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("created_at 必须是 tz-aware，否则无法确定它是哪一刻")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC)


class TaskRow(Base):
    __tablename__ = "tasks"
    # 索引也要在模型里声明，否则 create_all 和迁移出来的库不一样（"漂移"）
    __table_args__ = (Index("ix_tasks_status_id", "status", "id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        # native_enum=False → 存成 VARCHAR + CHECK 约束，SQLite 也能用
        # values_callable 不能省：默认存的是枚举的 name（"TODO"）而不是 value（"todo"）
        # create_constraint 也不能省：2.0 起它默认是 False，不写就只有一列裸 VARCHAR(8)，
        #   往库里塞 "invalid_status" 都不会报错 —— 这一点我实测过，见 tx_demo.py 的 case G
        SAEnum(
            TaskStatus,
            native_enum=False,
            create_constraint=True,
            values_callable=lambda e: [m.value for m in e],
            name="task_status",
            length=8,
        ),
        nullable=False,
        default=TaskStatus.TODO,
        # server_default 不能只靠 Python 端的 default：迁移里写了 DEFAULT，
        # create_all 却不写，两套 schema 就不一致了（实测过，见 migrate_demo.py）
        server_default=TaskStatus.TODO.value,
    )
    priority: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default="3"
    )
    due: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=lambda: datetime.now(UTC)
    )
    # 这一列由 0002 迁移加上，0001 迁移里没有 —— 故意留的，用来演示迁移与建表的漂移
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)

    def to_domain(self) -> Task:
        """出库：ORM 对象在这里变成纯 dataclass，之后与 Session 再无关系。"""
        return Task(
            id=self.id,
            title=self.title,
            status=self.status,
            priority=self.priority,
            due=self.due,
            created_at=self.created_at,
        )

    @classmethod
    def from_domain(cls, task: Task) -> "TaskRow":
        """入库：id 交给数据库发号，其余字段照抄。"""
        return cls(
            title=task.title,
            status=task.status,
            priority=task.priority,
            due=task.due,
            created_at=task.created_at,
        )
