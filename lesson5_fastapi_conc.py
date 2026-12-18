"""第 5 课配套：FastAPI 三种端点写法的并发对比

    python lesson5_fastapi_conc.py     # 约 5 秒

用 httpx.ASGITransport 在进程内直接调 ASGI 应用（不起 uvicorn、没有真实网络），
所以数字反映的是「事件循环 + 线程池」的调度本身，不含网络与序列化开销。
依赖：fastapi、httpx（`pip install fastapi httpx`）。
"""

import asyncio
import time

import anyio.to_thread
import httpx
from fastapi import FastAPI

DELAY = 0.2

app = FastAPI()


@app.get("/async-ok")
async def async_ok() -> dict[str, bool]:
    await asyncio.sleep(DELAY)      # ✓ 异步等待：挂起自己，让出事件循环
    return {"ok": True}


@app.get("/async-block")
async def async_block() -> dict[str, bool]:
    time.sleep(DELAY)               # ✗ 阻塞事件循环：这 0.2s 谁都进不来
    return {"ok": True}


@app.get("/sync")
def sync_ep() -> dict[str, bool]:
    time.sleep(DELAY)               # FastAPI 自动把同步 def 丢进线程池
    return {"ok": True}


async def bench(client: httpx.AsyncClient, path: str, n: int) -> tuple[float, set[int]]:
    t = time.perf_counter()
    rs = await asyncio.gather(*(client.get(path) for _ in range(n)))
    return time.perf_counter() - t, {r.status_code for r in rs}


async def main() -> None:
    print("anyio 默认线程池上限:", anyio.to_thread.current_default_thread_limiter().total_tokens)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/sync")       # 预热线程池
        await client.get("/async-ok")

        for path in ("/async-ok", "/async-block", "/sync"):
            el, codes = await bench(client, path, 10)
            print(f"{path:<12} 10 并发 × {DELAY}s -> {el:.2f}s  {codes}")

        el, codes = await bench(client, "/sync", 60)
        print(f"{'/sync':<12} 60 并发 × {DELAY}s -> {el:.2f}s  {codes}")


if __name__ == "__main__":
    asyncio.run(main())
