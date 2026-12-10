"""依赖注入：FastAPI 的 Depends 就是"带缓存的工厂函数"。"""

from typing import Annotated

from fastapi import Depends, Request

from app.repo import TaskRepo
from app.service import TaskService


def get_repo(request: Request) -> TaskRepo:
    """从 app.state 取仓储 —— 由 lifespan 在启动时初始化。"""
    return request.app.state.repo


RepoDep = Annotated[TaskRepo, Depends(get_repo)]


def get_service(repo: RepoDep) -> TaskService:
    return TaskService(repo)


ServiceDep = Annotated[TaskService, Depends(get_service)]
