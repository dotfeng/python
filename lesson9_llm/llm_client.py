"""第 9 课 · 一个不依赖 SDK 的 LLM 客户端。

只用标准库（urllib + json），因此你能看清 HTTP 层的每一个字节：
SSE 帧格式、tool_calls 的 arguments 为什么是碎片、429 该怎么退避。

默认指向 mock_server.py。换成真服务只需改 base_url / api_key / model。
运行：
  python mock_server.py --port 8899        # 终端 A
  python llm_client.py                      # 终端 B
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Iterator
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8899/v1"
API_KEY = "sk-mock"
MODEL = "mock-gpt"

TOOLS: list[dict[str, Any]] = [{
    "type": "function",
    "function": {
        "name": "query_order",
        "description": "按订单号查询订单状态",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
}]


@dataclass
class Delta:
    """一次流式增量的解析结果。"""
    text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str | None = None


def _post(payload: dict[str, Any], timeout: float = 30.0, retries: int = 3):
    """带指数退避的 POST。429/5xx 重试，4xx 直接抛。"""
    data = json.dumps(payload, ensure_ascii=False).encode()
    url = f"{BASE_URL}/chat/completions"

    for attempt in range(1, retries + 1):
        req = Request(url, data=data, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        })
        try:
            return urlopen(req, timeout=timeout)
        except HTTPError as e:
            retryable = e.code in (429, 500, 502, 503, 504)
            if retryable and attempt < retries:
                # Retry-After 优先：这是服务端明确告诉你等多久，比自己猜准
                wait = float(e.headers.get("Retry-After") or 2 ** attempt)
                print(f"    [retry] HTTP {e.code}，{wait:.0f}s 后第 {attempt + 1} 次尝试")
                time.sleep(wait)
                continue
            body = e.read().decode("utf-8", "replace")[:200]
            raise RuntimeError(f"HTTP {e.code}: {body}") from e
        except URLError as e:
            if attempt < retries:
                wait = 2 ** attempt
                print(f"    [retry] 网络错误 {e.reason}，{wait}s 后重试")
                time.sleep(wait)
                continue
            raise
    raise RuntimeError("unreachable")


# ---------------------------------------------------------------- 非流式
def chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"model": MODEL, "messages": messages}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    with _post(payload) as resp:
        return json.loads(resp.read().decode())


# ---------------------------------------------------------------- 流式
def iter_deltas(payload: dict[str, Any]) -> Iterator[Delta]:
    """解析 SSE。协议就三行知识：
       每帧以 'data: ' 开头、帧之间空行分隔、最后一帧是 'data: [DONE]'。
        注意：不能让 urllib 一口气 read()，那样就失去流式的意义了。
    """
    with _post(payload) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                return
            obj = json.loads(data)
            choice = obj["choices"][0]
            delta = choice.get("delta") or {}
            yield Delta(
                text=delta.get("content") or "",
                tool_calls=delta.get("tool_calls") or [],
                finish_reason=choice.get("finish_reason"),
            )


@dataclass
class Assembled:
    """把碎片重新拼成一条完整回复。"""
    text: str = ""
    tool_calls: dict[int, dict[str, Any]] = field(default_factory=dict)

    def feed(self, d: Delta) -> None:
        self.text += d.text
        for tc in d.tool_calls:
            idx = tc.get("index", 0)
            slot = self.tool_calls.setdefault(
                idx, {"id": "", "name": "", "arguments": ""}
            )
            if tc.get("id"):
                slot["id"] = tc["id"]
            fn = tc.get("function") or {}
            if fn.get("name"):
                slot["name"] = fn["name"]
            if fn.get("arguments"):
                slot["arguments"] += fn["arguments"]      # 关键：字符串拼接，不是替换

    def message(self) -> dict[str, Any]:
        if not self.tool_calls:
            return {"role": "assistant", "content": self.text}
        return {
            "role": "assistant",
            "content": self.text or None,
            "tool_calls": [
                {"id": s["id"], "type": "function",
                 "function": {"name": s["name"], "arguments": s["arguments"]}}
                for _, s in sorted(self.tool_calls.items())
            ],
        }


# ---------------------------------------------------------------- 演示
def demo_non_stream() -> None:
    print("=" * 72)
    print("一、非流式：一次请求，一个完整 JSON")
    print("=" * 72)
    t0 = time.perf_counter()
    resp = chat([{"role": "user", "content": "退款要多久"}])
    dt = (time.perf_counter() - t0) * 1000

    msg = resp["choices"][0]["message"]
    print(f"content   : {msg['content']}")
    print(f"finish    : {resp['choices'][0]['finish_reason']}")
    print(f"usage     : {resp['usage']}")
    print(f"耗时      : {dt:.0f}ms（用户等了整整这么久才有第一个字）")


def demo_stream() -> None:
    print("\n" + "=" * 72)
    print("二、流式：TTFT 才是用户感知的延迟")
    print("=" * 72)
    t0 = time.perf_counter()
    first = None
    asm = Assembled()
    for d in iter_deltas({"model": MODEL, "stream": True,
                          "messages": [{"role": "user", "content": "退款要多久"}]}):
        if d.text and first is None:
            first = (time.perf_counter() - t0) * 1000
            print(f"    首字到达 {first:.0f}ms：", end="")
        if d.text:
            print(d.text, end="", flush=True)
        asm.feed(d)
    total = (time.perf_counter() - t0) * 1000

    print(f"\n  首字 {first:.0f}ms | 全部完成 {total:.0f}ms | "
          f"差值 {(total - first):.0f}ms 全是生成时间")
    print(f"  拼装后的 content 与非流式一致：{asm.text == '签收后 7 天内可以退，原路退回，约 3 个工作日到账。'}")


def demo_tool_stream() -> None:
    print("\n" + "=" * 72)
    print("三、流式 + 工具调用：arguments 是碎片")
    print("=" * 72)
    asm = Assembled()
    for d in iter_deltas({
        "model": MODEL,
        "stream": True,
        "tools": TOOLS,
        "messages": [{"role": "user", "content": "这个订单要不要退款，帮我查 SO-20261203-001"}],
    }):
        for tc in d.tool_calls:
            fn = tc.get("function") or {}
            if fn.get("arguments"):
                print(f"    收到参数碎片 {fn['arguments']!r}")
        asm.feed(d)

    msg = asm.message()
    call = msg["tool_calls"][0]
    print(f"\n  拼装结果 name={call['function']['name']}")
    print(f"  arguments={call['function']['arguments']}")
    print(f"  json.loads 成功 → {json.loads(call['function']['arguments'])}")
    print("  这就是为什么客户端必须按 index 累积 args 字符串：")
    print("  分片可能把中文、转义引号、甚至一个 UTF-8 字节切成两半。")


def demo_retry() -> None:
    print("\n" + "=" * 72)
    print("四、429 退避：先读 Retry-After，再退到指数退避")
    print("=" * 72)
    t0 = time.perf_counter()
    resp = chat([{"role": "user", "content": "TRIGGER_429 你好"}])
    dt = time.perf_counter() - t0
    print(f"  最终成功，总耗时 {dt:.1f}s（服务端 Retry-After: 1）")
    print(f"  content = {resp['choices'][0]['message']['content']}")


if __name__ == "__main__":
    demo_non_stream()
    demo_stream()
    demo_tool_stream()
    demo_retry()
    print("\n" + "=" * 72)
    print("换成真服务只改三行：BASE_URL / API_KEY / MODEL")
    print("=" * 72)
