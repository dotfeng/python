"""一个最小的 OpenAI 兼容 mock 服务。

用途：让 llm_client.py 里的流式解析、tool_calls 分片拼装、重试逻辑
都能被真实验证，而不是"写了但没跑过"。
它只实现 /v1/chat/completions，协议细节按 OpenAI 官方格式。

运行：python mock_server.py --port 8899
"""

from __future__ import annotations

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MODEL = "mock-gpt"

# 一次回复被拆成多少个 delta —— 真实模型也是这样逐 token 吐的
REPLY_TEXT = "签收后 7 天内可以退，原路退回，约 3 个工作日到账。"
REPLY_TOOL_ARGS = '{"order_id": "SO-20261203-001"}'


def chunk(delta: dict[str, Any], finish: str | None = None) -> bytes:
    payload = {
        "id": "chatcmpl-mock",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": MODEL,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    _throttled: set[str] = set()        # 同一句话只限流一次，方便演示重试成功

    def log_message(self, *args: Any) -> None:      # 关掉访问日志，免得刷屏
        pass

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return

        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.loads(raw or b"{}")

        last = body.get("messages", [{}])[-1].get("content") or ""
        # 用一条特殊用户消息触发第一次 429，验证客户端的退避重试
        if "TRIGGER_429" in last and last not in Handler._throttled:
            Handler._throttled.add(last)
            self.send_response(429)
            self.send_header("Retry-After", "1")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "34")
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"rate limit"}}')
            return

        wants_tools = bool(body.get("tools"))
        stream = bool(body.get("stream"))

        if not stream:
            self._non_stream(wants_tools)
        else:
            self._stream(wants_tools)

    # ---------------------------------------------------------- 非流式
    def _non_stream(self, tool: bool) -> None:
        if tool:
            message: dict[str, Any] = {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call_mock_1",
                    "type": "function",
                    "function": {"name": "query_order", "arguments": REPLY_TOOL_ARGS},
                }],
            }
            finish = "tool_calls"
        else:
            message = {"role": "assistant", "content": REPLY_TEXT}
            finish = "stop"

        payload = {
            "id": "chatcmpl-mock",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": MODEL,
            "choices": [{"index": 0, "message": message, "finish_reason": finish}],
            "usage": {"prompt_tokens": 128, "completion_tokens": 24, "total_tokens": 152},
        }
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---------------------------------------------------------- 流式 SS
    def _stream(self, tool: bool) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        self.wfile.write(chunk({"role": "assistant", "content": ""}))
        self.wfile.flush()

        if tool:
            # tool_calls 的分片：先给 id/name，再把 arguments 拆成碎片
            self.wfile.write(chunk({"tool_calls": [{
                "index": 0, "id": "call_mock_1", "type": "function",
                "function": {"name": "query_order", "arguments": ""},
            }]}))
            for i in range(0, len(REPLY_TOOL_ARGS), 8):
                piece = REPLY_TOOL_ARGS[i:i + 8]
                self.wfile.write(chunk({"tool_calls": [{
                    "index": 0, "function": {"arguments": piece},
                }]}))
                self.wfile.flush()
                time.sleep(0.01)
            self.wfile.write(chunk({}, finish="tool_calls"))
        else:
            for i in range(0, len(REPLY_TEXT), 3):
                self.wfile.write(chunk({"content": REPLY_TEXT[i:i + 3]}))
                self.wfile.flush()
                time.sleep(0.01)
            self.wfile.write(chunk({}, finish="stop"))

        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8899)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"mock OpenAI server on http://127.0.0.1:{args.port}/v1")
    srv.serve_forever()


if __name__ == "__main__":
    main()
