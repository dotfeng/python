from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import os

from app.db import make_engine, make_session_factory, prepare_schema
from app.repo_sql import SqlTaskRepo
from app.routers import tasks
from app.schemas import ErrorOut
from app.service import InvalidTransition, TaskNotFound


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """启动时建资源，关闭时释放。生产里这里换 asyncpg 连接池。"""
    engine = make_engine()
    url = str(engine.url)
    reset = os.environ.get("TASK_DB_RESET") == "1" or ":memory:" in url or url in ("sqlite://", "sqlite:///")
    prepare_schema(engine, reset=reset)   # 生产环境删掉这行，改由 alembic upgrade 建表
    app.state.repo = SqlTaskRepo(make_session_factory(engine))
    try:
        yield
    finally:
        engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Task API",
        version="0.1.0",
        description="第 7 课示例：分层 + Pydantic 校验 + 依赖注入",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(TaskNotFound)
    async def handle_not_found(_: Request, exc: TaskNotFound) -> JSONResponse:
        body = ErrorOut(code="not_found", detail=str(exc)).model_dump(mode="json")
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content=body)

    @app.exception_handler(InvalidTransition)
    async def handle_conflict(_: Request, exc: InvalidTransition) -> JSONResponse:
        body = ErrorOut(code="invalid_transition", detail=str(exc)).model_dump(mode="json")
        return JSONResponse(status_code=status.HTTP_409_CONFLICT, content=body)

    @app.get("/health", tags=["ops"], summary="健康检查")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(tasks.router)
    return app


app = create_app()
