"""第 9 课 · 工具调用与 Agent 循环。

用脚本化的假模型驱动，把 OpenAI tool_calls 协议的每一步真实跑出来，
包括参数校验失败、模型改正、以及死循环被步数上限兜住。
运行：cd lesson9_llm && python agent.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

SEP = "=" * 72


# ---------------------------------------------------------------- 工具定义
# 这份 schema 就是发给模型的全部信息。模型没有别的办法知道工具存在。
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "query_order",
            "description": "按订单号查询订单状态。仅在用户提供了订单号时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "订单号，形如 SO-20261203-001"},
                },
                "required": ["order_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_kb",
            "description": "在企业知识库中检索政策条款。用于回答规则类问题。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "检索关键词"},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 5, "default": 3},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_refund",
            "description": "发起退款。这是写操作，必须在用户明确确认后调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "reason": {
                        "type": "string",
                        "enum": ["七天无理由", "质量问题", "发错货", "少件漏发"],
                    },
                    "amount": {"type": "number", "minimum": 0.01},
                },
                "required": ["order_id", "reason", "amount"],
                "additionalProperties": False,
            },
        },
    },
]


# ---------------------------------------------------------------- 校验器
def validate_args(schema: dict[str, Any], args: Any) -> list[str]:
    """手写一个够用的 JSON Schema 子集校验器。

    真实项目用 pydantic / jsonschema，但原理就是下面这些判断，
    而且你必须把错误信息**原文回给模型**，它才知道怎么改。
    """
    errs: list[str] = []
    props = schema.get("properties", {})
    required = schema.get("required", [])

    if not isinstance(args, dict):
        return [f"参数必须是 JSON 对象，收到的是 {type(args).__name__}"]

    for key in required:
        if key not in args:
            errs.append(f"缺少必填参数 '{key}'")

    if schema.get("additionalProperties") is False:
        for key in args:
            if key not in props:
                errs.append(f"不认识的参数 '{key}'，可用参数：{list(props)}")

    for key, value in args.items():
        spec = props.get(key)
        if not spec:
            continue

        want = spec.get("type")
        if want == "string" and not isinstance(value, str):
            errs.append(f"'{key}' 应为 string，收到 {type(value).__name__}")
        elif want == "integer" and not (isinstance(value, int) and not isinstance(value, bool)):
            errs.append(f"'{key}' 应为 integer，收到 {type(value).__name__}")
        elif want == "number" and not isinstance(value, (int, float)):
            errs.append(f"'{key}' 应为 number，收到 {type(value).__name__}")

        if "enum" in spec and value not in spec["enum"]:
            errs.append(f"'{key}' 只能是 {spec['enum']} 之一，收到 {value!r}")
        if isinstance(value, (int, float)):
            if "minimum" in spec and value < spec["minimum"]:
                errs.append(f"'{key}' 不能小于 {spec['minimum']}，收到 {value}")
            if "maximum" in spec and value > spec["maximum"]:
                errs.append(f"'{key}' 不能大于 {spec['maximum']}，收到 {value}")
    return errs


# ---------------------------------------------------------------- 假数据与工具实现
ORDERS = {
    "SO-20261203-001": {"status": "已签收", "amount": 299.0, "sign_date": "2026-12-06",
                        "items": "机械键盘 ×1"},
    "SO-20261205-017": {"status": "运输中", "amount": 99.5, "sign_date": None,
                        "items": "鼠标 ×1"},
}
KB = {
    "退款": "签收后 7 天内可申请退款，原路退回，3 个工作日到账。",
    "退款期限": "签收后 7 天内，以物流签收时间为准。",
    "运费": "质量问题由商家承担运费，七天无理由由买家承担。",
}


def tool_query_order(order_id: str) -> dict[str, Any]:
    o = ORDERS.get(order_id)
    if not o:
        return {"error": f"订单 {order_id} 不存在"}
    return {"order_id": order_id, **o}


def tool_search_kb(query: str, top_k: int = 3) -> dict[str, Any]:
    hits = [(k, v) for k, v in KB.items() if any(ch in k for ch in query)]
    if not hits:
        return {"results": [], "note": "知识库无匹配条款"}
    return {"results": [{"title": k, "content": v} for k, v in hits[:top_k]]}


def tool_create_refund(order_id: str, reason: str, amount: float) -> dict[str, Any]:
    return {"refund_id": "RF-0001", "order_id": order_id, "reason": reason,
            "amount": amount, "eta": "3 个工作日"}


REGISTRY: dict[str, Callable[..., Any]] = {
    "query_order": tool_query_order,
    "search_kb": tool_search_kb,
    "create_refund": tool_create_refund,
}


# ---------------------------------------------------------------- 假模型
@dataclass
class MockLLM:
    """按剧本顺序回复。接口形状与 OpenAI 完全一致，换成真模型只需换这一个类。

    真实模型不是"按状态跳转"，而是每轮读完整上下文重新决策。
    这里用「顺序队列」模拟：第 N 轮返回剧本第 N 条。
    参数错→改正 这种链路，天然就是队列里的相邻两条。
    """

    script: list[dict[str, Any]]
    repeat_last: bool = False       # 模拟死循环
    calls: int = 0

    def __call__(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        i = min(self.calls, len(self.script) - 1)
        if not self.repeat_last and self.calls >= len(self.script):
            return {"role": "assistant", "content": "（剧本结束）", "tool_calls": None}
        self.calls += 1
        return self.script[i]


def tc(name: str, args: dict[str, Any], cid: str = "call_1") -> dict[str, Any]:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [{
            "id": cid,
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
        }],
    }


# ---------------------------------------------------------------- Agent 循环
@dataclass
class Agent:
    llm: Callable[[list[dict[str, Any]]], dict[str, Any]]
    system: str
    max_steps: int = 6
    trace: list[str] = field(default_factory=list)

    def run(self, goal: str) -> str:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.system},
            {"role": "user", "content": goal},
        ]
        self.trace = [f"USER: {goal}"]

        for step in range(1, self.max_steps + 1):
            reply = self.llm(messages)
            calls = reply.get("tool_calls") or []

            if not calls:
                self.trace.append(f"  [{step}] ASSISTANT 直接回答")
                return reply.get("content") or ""

            messages.append(reply)
            for call in calls:
                name = call["function"]["name"]
                raw = call["function"]["arguments"]
                self.trace.append(f"  [{step}] TOOL_CALL {name}  args={raw}")

                parsed = self._parse(raw, name)
                if isinstance(parsed, str):                 # JSON 语法错误
                    result = {"validation_errors": [parsed]}
                else:
                    schema = next(t["function"]["parameters"] for t in TOOLS
                                  if t["function"]["name"] == name)
                    errs = validate_args(schema, parsed)
                    result = ({"validation_errors": errs} if errs
                              else self._exec(name, parsed))

                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                })
                self.trace.append(f"        OBS {json.dumps(result, ensure_ascii=False)}")

        self.trace.append(f"  [STOP] 达到 max_steps={self.max_steps}，强制终止")
        return "（达到最大步数，未能完成）"

    @staticmethod
    def _parse(raw: str, name: str) -> dict[str, Any] | str:
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            return f"arguments 不是合法 JSON（{e.msg}），请重新生成完整的 JSON 对象"

    @staticmethod
    def _exec(name: str, args: dict[str, Any]) -> dict[str, Any]:
        fn = REGISTRY.get(name)
        if fn is None:
            return {"error": f"工具 {name} 不存在，可用工具：{list(REGISTRY)}"}
        try:
            return fn(**args)
        except TypeError as e:                             # 参数名对不上
            return {"error": f"调用失败：{e}"}


SYSTEM = (
    "你是电商客服助手。规则：\n"
    "1. 涉及订单事实必须调 query_order，不要凭记忆回答；\n"
    "2. 涉及政策条款必须调 search_kb；\n"
    "3. 写操作（create_refund）只能在该订单已签收且用户明确要求时调用；\n"
    "4. 工具报错时读取错误信息修正参数后重试，不要原样重发。"
)


def show(title: str, agent: Agent, goal: str) -> None:
    print("\n" + SEP)
    print(title)
    print(SEP)
    out = agent.run(goal)
    for line in agent.trace:
        print(line)
    print(f"\n最终回答：{out}")


def main() -> None:
    print(SEP)
    print("工具 schema 才是模型能看到的全部信息")
    print(SEP)
    print(f"共 {len(TOOLS)} 个工具，发出去的 JSON 体积 "
          f"{len(json.dumps(TOOLS, ensure_ascii=False))} 字符 "
          f"≈ {len(json.dumps(TOOLS, ensure_ascii=False)) // 2} token")
    print("\n写操作的 schema 与读操作必须区别对待：")
    print("  query_order  required=['order_id']                    幂等，可随便调")
    print("  create_refund required=['order_id','reason','amount']  有副作用，要确认")

    # ---- 场景 1：正常链路
    happy = MockLLM(script=[
        tc("query_order", {"order_id": "SO-20261203-001"}),
        tc("search_kb", {"query": "退款", "top_k": 2}, "call_2"),
        {
            "role": "assistant",
            "content": "订单 SO-20261203-001 已于 12 月 6 日签收，金额 299 元。"
                       "签收后 7 天内可申请退款，原路退回，约 3 个工作日到账。",
            "tool_calls": None,
        },
    ])
    show("场景 1：正常链路（查订单 → 查政策 → 回答）", Agent(happy, SYSTEM),
         "我那个 299 的键盘不想要了，能退吗？订单号 SO-20261203-001")

    # ---- 场景 2：参数非法 → 模型改正
    fix = MockLLM(script=[
        tc("create_refund", {"order_id": "SO-20261203-001",
                             "reason": "不想要了", "amount": 299}),
        tc("create_refund", {"order_id": "SO-20261203-001",
                             "reason": "七天无理由", "amount": 299}, "call_2"),
        {
            "role": "assistant",
            "content": "已提交退款申请 RF-0001，299 元将在 3 个工作日内原路退回。",
            "tool_calls": None,
        },
    ])
    show("场景 2：参数不在 enum 里 → 错误原文回给模型 → 改正", Agent(fix, SYSTEM),
         "确认退款，键盘不要了")

    # ---- 场景 3：JSON 语法错
    broken = MockLLM(script=[
        {
            "role": "assistant", "content": None,
            "tool_calls": [{"id": "call_1", "type": "function", "function": {
                "name": "query_order", "arguments": '{"order_id": "SO-2026'}}],
        },
        {
            "role": "assistant",
            "content": "订单号不完整，请提供完整的订单号（形如 SO-20261203-001）。",
            "tool_calls": None,
        },
    ])
    show("场景 3：arguments 是半截 JSON（真实模型经常发生）", Agent(broken, SYSTEM),
         "帮我查下订单 SO-2026")

    # ---- 场景 4：死循环
    loop = MockLLM(script=[tc("search_kb", {"query": "退款"})], repeat_last=True)
    show("场景 4：模型反复调同一个工具（必须靠 max_steps 兜住）",
         Agent(loop, SYSTEM, max_steps=4), "退款政策是什么")

    print("\n" + SEP)
    print("四个场景的共同点：控制流全在你的 Python 里，不在模型里。")
    print("模型只输出『我想调什么工具、参数是什么』，执行与否由你决定。")
    print(SEP)


if __name__ == "__main__":
    main()
