"""mock_llm.py —— 一个 OpenAI 兼容的模拟 LLM 服务。

用途：在没有外网、没有 API Key 的机器上完整演练 LLM 应用开发。
它实现的是**协议**，不是语言模型：不会推理，只按规则拼装响应。
换真实服务时，把 base_url 指向 https://api.openai.com/v1（或本地 Ollama /v1、
vLLM、DeepSeek、通义千问兼容模式），客户端代码一行不用改。

启动：
    python mock_llm.py --port 8766
    python mock_llm.py --port 8766 --chunk-delay 0.005    # 流式每块间隔

支持的端点：
    GET  /v1/models                  模型列表
    POST /v1/chat/completions        对话补全（stream 与非 stream）
    GET  /admin/stats                本次进程的请求统计（教学用）

触发错误（写在最后一条 user 消息里）：
    __401__   401 无效 Key
    __429__   429 限流，带 Retry-After: 1
    __500__   500 服务端错误
    __LONG__  400 context_length_exceeded
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator

# ---------------------------------------------------------------- 分词近似

# 说明：这不是真正的 BPE 分词器。真实分词器要下载词表（tiktoken 等），
# 而且不同模型完全不同。这里用「字符级代理」让相对量级可比较：
#   英文/数字：按 4 字符 1 token 近似（真实英语约 4 字符/token）
#   中日韩字符：1 字符 1 token（真实约 1~2 字符/token）
#   标点符号：1 个 1 token
# 结论只在「相对比较」时可信，绝对数请信 API 返回的 usage。
_WORD_RE = re.compile(r"[A-Za-z]+|[0-9]+|\s+|[^\sA-Za-z0-9]")


def count_tokens(text: str) -> int:
    total = 0
    for m in _WORD_RE.finditer(text):
        w = m.group()
        if w.isspace():
            continue
        if w.isascii() and w.isalnum():
            total += max(1, -(-len(w) // 4))
        else:
            total += 1
    return total


def messages_token_estimate(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> int:
    """粗略估算 prompt token：所有文本 + 每条消息的角色开销 + 工具 schema。"""
    total = 0
    for m in messages:
        total += 4  # 每条消息的固定开销（role、分隔符），真实实现同理
        content = m.get("content")
        if isinstance(content, str):
            total += count_tokens(content)
        elif isinstance(content, list):  # 多模态：只算文本块
            for blk in content:
                if isinstance(blk, dict) and blk.get("type") == "text":
                    total += count_tokens(str(blk.get("text", "")))
    if tools:
        total += count_tokens(json.dumps(tools, ensure_ascii=False))
    return total


# ---------------------------------------------------------------- 回答合成

_TEMPLATES = [
    """关于「{q}」，建议先把它拆成三个问题：

1. **边界**：输入范围多大，输出精度要求是什么。
2. **代价**：延迟、成本、可维护性，哪个是硬约束。
3. **可验证性**：你怎么判断这次输出是对的。

多数技术争论吵不出结果，是因为双方在第 2 点上默认了不同的取舍却没说出来。先把这条摆上桌，讨论会快很多。

```python
def evaluate(fn, cases):
    return sum(1 for x, want in cases if fn(x) == want) / len(cases)
```

这个函数的价值不在于它多准，而在于它让「这次改动是变好还是变坏」从感觉变成了数字。""",
    """「{q}」这件事，我先给一个可以直接落地的判断：

- 如果已经有成熟方案，不要自己造；
- 如果没有，先做最笨的版本，跑通再优化；
- 优化之前一定要有测量，否则你优化的是自己的直觉，不是系统。

大部分项目的失败不是选错了方案，而是**在没有反馈的情况下走得太远**。""",
    """短回答：取决于你的约束。

{q} 涉及的取舍主要有三处——一致性、延迟、成本。三者通常只能保两样。
先把「不能让步的那一个」写下来，剩下的就是工程问题，不再是设计问题。""",
]

_CITY_RE = re.compile(
    r"(北京|上海|广州|深圳|杭州|成都|武汉|南京|西安|重庆|苏州|天津|长沙|青岛|厦门|郑州|合肥|福州|济南|大连)"
)
_EXPR_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)")
_CONTEXT_RE = re.compile(r"<context>(.*?)</context>", re.S)


def _last_user_text(messages: list[dict[str, Any]]) -> str:
    for m in reversed(messages):
        if m.get("role") != "user":
            continue
        c = m.get("content")
        if isinstance(c, str):
            return c
        if isinstance(c, list):
            return " ".join(str(b.get("text", "")) for b in c if isinstance(b, dict))
    return ""


def _short(q: str, n: int = 40) -> str:
    q = " ".join(q.split())
    return q if len(q) <= n else q[:n] + "…"


def _has_tool_result(messages: list[dict[str, Any]]) -> str | None:
    for m in messages:
        if m.get("role") == "tool":
            return str(m.get("content", ""))
    return None


def _make_tool_call(tools: list[dict[str, Any]], user_text: str) -> tuple[str, list[dict[str, Any]]]:
    """按工具名造一个看起来合理的调用。"""
    names = [t.get("function", {}).get("name", "") for t in tools]
    if "get_weather" in names:
        city = _CITY_RE.search(user_text)
        args = {"city": city.group(1) if city else "北京", "days": 1}
        name = "get_weather"
    elif "calc" in names:
        expr = _EXPR_RE.search(user_text)
        args = {"expression": f"{expr.group(1)}{expr.group(2)}{expr.group(3)}" if expr else "1+1"}
        name = "calc"
    else:
        name = names[0] if names else "noop"
        args = {}

    call = {
        "id": "call_" + uuid.uuid4().hex[:16],
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
    }
    return name, [call]


def synthesize(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None,
) -> tuple[str, list[dict[str, Any]] | None, str]:
    """返回 (content, tool_calls, finish_reason)。"""
    user_text = _last_user_text(messages)
    tool_result = _has_tool_result(messages)

    # 1) 有工具定义、且还没有工具结果 → 发起调用
    if tools and tool_result is None:
        _, calls = _make_tool_call(tools, user_text)
        return "", calls, "tool_calls"

    # 2) 已有工具结果 → 用结果组织最终答案
    if tool_result is not None:
        content = (
            f"工具返回的结果是：{tool_result}\n\n"
            f"据此回答你的问题：{_short(user_text, 60)}。"
            "如果需要更精确的值，可以换用带时区或更高精度的数据源。\n\n"
            "[mock] 本响应由本地模拟服务生成。"
        )
        return content, None, "stop"

    # 3) 有 <context> 块 → 抽取式回答（用来验证检索内容确实进了 prompt）
    ctx = _CONTEXT_RE.search(user_text)
    if ctx:
        body = ctx.group(1).strip()
        first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
        content = (
            "根据检索到的资料：\n\n"
            f"> {first}\n\n"
            "以上是资料里与该问题最相关的一段。若这没有回答你的问题，说明检索没有命中，"
            "需要换关键词或补充语料，而不是让模型硬猜。\n\n"
            "[mock] 本响应由本地模拟服务生成。"
        )
        return content, None, "stop"

    # 4) 要求 JSON 输出
    if user_text.strip().startswith("__JSON__"):
        payload = {
            "topic": _short(user_text.replace("__JSON__", "").strip(), 24),
            "confidence": 0.72,
            "points": ["边界要先定清楚", "先测量再优化", "保留可回滚的路径"],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2), None, "stop"

    # 5) 默认模板
    idx = sum(map(ord, user_text)) % len(_TEMPLATES)
    return _TEMPLATES[idx].replace("{q}", _short(user_text, 30)), None, "stop"


def _chunks(text: str) -> Iterator[str]:
    """按「词/空白/单字符」切成小块，模拟 token 级流式输出。"""
    for m in re.finditer(r"[A-Za-z]+|\s+|[^\s]", text):
        yield m.group()


# ---------------------------------------------------------------- HTTP 服务

STATS = {"requests": 0, "tokens_in": 0, "tokens_out": 0, "errors": 0}
_STATS_LOCK = threading.Lock()


def _bump(**kw: int) -> None:
    with _STATS_LOCK:
        for k, v in kw.items():
            STATS[k] = STATS.get(k, 0) + v


class Handler(BaseHTTPRequestHandler):
    server_version = "MockLLM/0.1"
    protocol_version = "HTTP/1.1"

    # --- 基础设施 -------------------------------------------------

    def log_message(self, fmt: str, *args: Any) -> None:
        if self.server.verbose:  # type: ignore[attr-defined]
            sys.stderr.write("[mock] " + fmt % args + "\n")

    def _json(self, status: int, payload: dict[str, Any], extra: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, code: str, message: str, extra: dict[str, str] | None = None) -> None:
        _bump(errors=1)
        self._json(status, {"error": {"message": message, "type": code, "code": code}}, extra)

    # --- 路由 -----------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/v1/models":
            self._json(200, {
                "object": "list",
                "data": [
                    {"id": "mock-small", "object": "model", "owned_by": "local"},
                    {"id": "mock-large", "object": "model", "owned_by": "local"},
                ],
            })
        elif self.path == "/admin/stats":
            with _STATS_LOCK:
                self._json(200, dict(STATS))
        else:
            self._error(404, "not_found", f"no route for GET {self.path}")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/v1/chat/completions":
            self._error(404, "not_found", f"no route for POST {self.path}")
            return

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            self._error(400, "invalid_json", "请求体不是合法 JSON")
            return

        _bump(requests=1)

        # 鉴权
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or len(auth) < 12:
            self._error(401, "invalid_api_key", "缺少或无效的 API Key")
            return

        messages = req.get("messages") or []
        tools = req.get("tools")
        model = req.get("model", "mock-small")
        stream = bool(req.get("stream"))
        user_text = _last_user_text(messages)

        # 教学用的错误注入
        if "__401__" in user_text:
            self._error(401, "invalid_api_key", "注入的 401：API Key 无效")
            return
        if "__429__" in user_text:
            self._error(429, "rate_limit_exceeded", "注入的 429：请求过于频繁", {"Retry-After": "1"})
            return
        if "__500__" in user_text:
            self._error(500, "server_error", "注入的 500：上游模型服务异常")
            return
        if "__LONG__" in user_text:
            self._error(400, "context_length_exceeded", "注入的 400：输入超过上下文窗口 8192 tokens")
            return

        content, tool_calls, finish = synthesize(messages, tools)
        prompt_tokens = messages_token_estimate(messages, tools)
        completion_tokens = count_tokens(content) + (count_tokens(json.dumps(tool_calls, ensure_ascii=False)) if tool_calls else 0)
        _bump(tokens_in=prompt_tokens, tokens_out=completion_tokens)

        resp_id = "chatcmpl-" + uuid.uuid4().hex[:20]
        created = int(datetime.now(timezone.utc).timestamp())
        usage = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }

        if stream:
            self._stream(resp_id, created, model, content, usage, finish)
        else:
            msg: dict[str, Any] = {"role": "assistant", "content": content}
            if tool_calls:
                msg["tool_calls"] = tool_calls
            self._json(200, {
                "id": resp_id,
                "object": "chat.completion",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "message": msg, "finish_reason": finish}],
                "usage": usage,
            })

    # --- 流式 -----------------------------------------------------

    def _stream(
        self,
        resp_id: str,
        created: int,
        model: str,
        content: str,
        usage: dict[str, int],
        finish: str,
    ) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

        delay = getattr(self.server, "chunk_delay", 0.0)

        def emit(delta: dict[str, Any], finish_reason: str | None) -> None:
            chunk = {
                "id": resp_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
            }
            self.wfile.write(b"data: " + json.dumps(chunk, ensure_ascii=False).encode("utf-8") + b"\n\n")
            self.wfile.flush()

        try:
            emit({"role": "assistant", "content": ""}, None)
            for piece in _chunks(content):
                emit({"content": piece}, None)
                if delay:
                    time.sleep(delay)
            # 注意：真实 OpenAI 的流式默认不返回 usage，需要传 stream_options={"include_usage": true}
            emit({}, finish)
            final = {
                "id": resp_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [],
                "usage": usage,
            }
            self.wfile.write(b"data: " + json.dumps(final, ensure_ascii=False).encode("utf-8") + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass  # 客户端提前断开是正常情况


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenAI 兼容的模拟 LLM 服务")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--chunk-delay", type=float, default=0.005, help="流式每块间隔秒数")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    server.chunk_delay = args.chunk_delay  # type: ignore[attr-defined]
    server.verbose = args.verbose          # type: ignore[attr-defined]

    print(f"mock LLM 已启动: http://{args.host}:{args.port}/v1  (Ctrl+C 停止)")
    print(f"  chunk-delay = {args.chunk_delay}s")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
