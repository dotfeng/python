from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.repo import InMemoryTaskRepo
from app.routers import tasks
from app.schemas import ErrorOut
from app.service import InvalidTransition, TaskNotFound


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """启动时建资源，关闭时释放。生产里这里换 asyncpg 连接池。"""
    app.state.repo = InMemoryTaskRepo()
    yield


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
