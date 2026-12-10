from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import ServiceDep
from app.models import TaskStatus
from app.schemas import ErrorOut, Page, TaskCreate, TaskOut, TaskStatusUpdate, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="创建任务",
    responses={422: {"model": ErrorOut}},
)
def create_task(payload: TaskCreate, svc: ServiceDep) -> TaskOut:
    return TaskOut.model_validate(svc.create(payload.title, payload.priority, payload.due))


@router.get("", response_model=Page[TaskOut], summary="分页查询任务")
def list_tasks(
    svc: ServiceDep,
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[TaskOut]:
    items = svc.list(status_filter, limit, offset)
    return Page[TaskOut](
        items=[TaskOut.model_validate(t) for t in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@router.get("/{task_id}", response_model=TaskOut, summary="查单个任务")
def get_task(task_id: int, svc: ServiceDep) -> TaskOut:
    return TaskOut.model_validate(svc.get(task_id))


@router.patch("/{task_id}", response_model=TaskOut, summary="改名或改优先级")
def update_task(task_id: int, payload: TaskUpdate, svc: ServiceDep) -> TaskOut:
    task = svc.get(task_id)
    if payload.title is not None:
        task = svc.rename(task_id, payload.title)
    return TaskOut.model_validate(task)


@router.put("/{task_id}/status", response_model=TaskOut, summary="变更状态")
def change_status(task_id: int, payload: TaskStatusUpdate, svc: ServiceDep) -> TaskOut:
    return TaskOut.model_validate(svc.change_status(task_id, payload.status))


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除任务")
def delete_task(task_id: int, svc: ServiceDep) -> None:
    svc.delete(task_id)
