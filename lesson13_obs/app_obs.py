"""13.9 落到项目里：给第 11 课那个 API 加上 trace_id 贯穿。

要证明三件事：
  1. 同一个请求内，所有日志的 trace_id 一致，且等于响应头里的那个
  2. 并发请求之间不串号（这是 contextvars 的功劳，threading.local 做不到）
  3. 上游带 traceparent 进来时，沿用它 —— 链路就能跨服务接上

不启 uvicorn，直接用 httpx 的 ASGITransport 在进程内打请求，结果可复现。

跑法： python app_obs.py
"""
from __future__ import annotations

import asyncio
import contextvars
import io
import logging
import sys
import time
import uuid

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 74}\n{title}\n{'=' * 74}")


# ---------------------------------------------------------------- 可观测性装配
TRACE_ID: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="-")
PROP = TraceContextTextMapPropagator()

LOG_BUF = io.StringIO()


class TraceFilter(logging.Filter):
    """把当前 trace_id 塞进每条日志。业务代码一行都不用改。"""

    def filter(self, record: logging.LogRecord) -> bool:
        record.trace_id = TRACE_ID.get()
        return True


def setup_logging() -> None:
    lg = logging.getLogger("app")
    lg.handlers = []
    lg.propagate = False
    lg.setLevel(logging.INFO)
    h = logging.StreamHandler(LOG_BUF)
    h.setFormatter(logging.Formatter("%(levelname)-5s [%(trace_id)s] %(message)s"))
    h.addFilter(TraceFilter())
    lg.addHandler(h)


EXPORTER = InMemorySpanExporter()
PROVIDER = TracerProvider()
PROVIDER.add_span_processor(SimpleSpanProcessor(EXPORTER))
TRACER = PROVIDER.get_tracer("lesson13.app")


def setup_tracing(app: FastAPI) -> None:
    @app.middleware("http")
    async def trace_middleware(request: Request, call_next):
        # 1) 上游有没有传来 traceparent？有就沿用（链路接上），没有就新建
        incoming = {k.lower(): v for k, v in request.headers.items()}
        ctx = PROP.extract(incoming)
        parent = trace.get_current_span(ctx)

        # 2) 建一个 HTTP 层的 span，挂到上游 context 下
        with TRACER.start_as_current_span(
            f"{request.method} {request.url.path}", context=ctx
        ) as span:
            trace_id = format(span.get_span_context().trace_id, "032x")
            token = TRACE_ID.set(trace_id)      # 3) 让日志能拿到
            log = logging.getLogger("app")
            log.info("→ 收到请求 %s %s", request.method, request.url.path)
            try:
                t0 = time.perf_counter()
                response = await call_next(request)
                span.set_attribute("http.status_code", response.status_code)
                log.info("← 返回 %s 用时 %.1fms", response.status_code,
                         (time.perf_counter() - t0) * 1000)
                # 4) 把 trace 信息回给调用方，排查时前端/网关能直接给到你
                response.headers["X-Trace-Id"] = trace_id
                response.headers["traceparent"] = _make_traceparent(span)
                return response
            except Exception as e:      # noqa: BLE001 — 中间件这里就该兜住一切
                log.exception("请求炸了: %s", e)
                span.record_exception(e)
                raise
            finally:
                TRACE_ID.reset(token)


def _make_traceparent(span) -> str:
    ctx = span.get_span_context()
    flags = "01" if ctx.trace_flags.sampled else "00"
    return f"00-{format(ctx.trace_id, '032x')}-{format(ctx.span_id, '016x')}-{flags}"


# ---------------------------------------------------------------- 应用
def build_app() -> FastAPI:
    setup_logging()
    app = FastAPI()

    @app.get("/ads")
    async def ads(q: str = "python") -> dict:
        log = logging.getLogger("app")
        with TRACER.start_as_current_span("cache.get") as s:
            s.set_attribute("cache.key", f"ads:{q}")
            await asyncio.sleep(0.002)          # 模拟 redis
        log.info("缓存命中 ads:%s", q)
        with TRACER.start_as_current_span("db.query") as s:
            s.set_attribute("db.table", "ads")
            await asyncio.sleep(0.005)          # 模拟 DB
        log.info("查库完成，返回 3 条")
        return {"items": [1, 2, 3], "trace": TRACE_ID.get()}

    @app.get("/boom")
    async def boom() -> dict:
        raise RuntimeError("下游推荐服务超时")

    setup_tracing(app)
    return app


async def run() -> None:
    app = build_app()
    transport = httpx.ASGITransport(app=app)

    section("单个请求：日志里的 trace_id 和响应头对得上吗")
    LOG_BUF.seek(0), LOG_BUF.truncate()
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        r = await c.get("/ads", params={"q": "kotlin"})
    body = r.json()
    header_tid = r.headers["X-Trace-Id"]
    print(f"  响应体 trace      : {body['trace']}")
    print(f"  响应头 X-Trace-Id : {header_tid}")
    logs = [ln for ln in LOG_BUF.getvalue().splitlines() if ln.strip()]
    tids_in_log = {ln.split("[")[1].split("]")[0] for ln in logs}
    print(f"  日志 {len(logs)} 行，出现的 trace_id 有 {len(tids_in_log)} 种：{tids_in_log}")
    for ln in logs:
        print(f"    {ln}")
    ok = body["trace"] == header_tid and tids_in_log == {header_tid}
    print(f"  → {'三者一致' if ok else '不一致！'}")

    section("并发 5 个请求：trace_id 会不会串")
    LOG_BUF.seek(0), LOG_BUF.truncate()
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        results = await asyncio.gather(*[c.get("/ads", params={"q": f"q{i}"}) for i in range(5)])
    resp_tids = [r.headers["X-Trace-Id"] for r in results]
    logs = [ln for ln in LOG_BUF.getvalue().splitlines() if ln.strip()]
    # 每个请求应该产生 4 条日志：收到 / 缓存命中 / 查库完成 / 返回
    from collections import Counter
    per_trace = Counter(ln.split("[")[1].split("]")[0] for ln in logs)
    print(f"  5 个响应头 trace_id 互不相同: {len(set(resp_tids)) == 5}")
    print(f"  日志里每个 trace_id 各出现几次: {dict(per_trace)}")
    clean = len(per_trace) == 5 and all(v == 4 for v in per_trace.values())
    print(f"  → 每个 trace 恰好 4 条自己的日志（收到/缓存命中/查库完成/返回），一条都没串到别人："
          f" {'是' if clean else '否'}")
    if not clean:
        print("     注意：如果这里出现 20 次或某个 trace 的日志条数不一样，就是 contextvar 没隔离好。")

    section("上游带 traceparent 进来：链路接上")
    upstream_tid = "4bf92f3577b34da6a3ce929d0e0e4736"
    upstream = f"00-{upstream_tid}-00f067aa0ba902b7-01"
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        r = await c.get("/ads", headers={"traceparent": upstream})
    got = r.headers["X-Trace-Id"]
    print(f"  上游 trace_id : {upstream_tid}")
    print(f"  本服务 trace_id: {got}")
    print(f"  → {'沿用上游（同一条 trace 的第 N 跳）' if got == upstream_tid else '自己新建了一条（链路断了）'}")
    spans = EXPORTER.get_finished_spans()
    root = [s for s in spans if s.parent and format(s.parent.span_id, '016x') == "00f067aa0ba902b7"]
    print(f"  导出的 span 里，parent 指向上游那个 span 的有 {len(root)} 个 —— 这就是跨服务的父子关系")

    section("异常请求：span 和日志都要留下证据")
    LOG_BUF.seek(0), LOG_BUF.truncate()
    EXPORTER.clear()
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        try:
            await c.get("/boom")
        except Exception as e:
            print(f"  ASGITransport 把异常原样抛出（真 uvicorn 下会变成 500）：{type(e).__name__}: {e}")
    err_logs = [ln for ln in LOG_BUF.getvalue().splitlines() if "炸了" in ln]
    err_spans = [s for s in EXPORTER.get_finished_spans() if s.status.status_code.name == "ERROR"]
    print(f"  带 trace_id 的异常日志 {len(err_logs)} 条：{err_logs[0][:60] if err_logs else '无'}…")
    print(f"  status=ERROR 的 span {len(err_spans)} 个")
    print("  → 排查时只要用户报一个 trace_id，日志和 span 两边都能定位到同一处失败。")

    section("第 11 课的 API 加上这套东西，需要改几行")
    print("  · 建 app 的地方：加一个 middleware（约 30 行，就是上面的 trace_middleware）")
    print("  · 日志配置处：加一个 Filter（5 行），给 Formatter 加 %(trace_id)s")
    print("  · 业务代码：**一行不改**。logger.info 照旧写。")
    print("  · 出问题时：响应头 X-Trace-Id 直接给到你，去日志系统里 grep 这一个 id 就够。")


if __name__ == "__main__":
    asyncio.run(run())
    print("\n完成。")
