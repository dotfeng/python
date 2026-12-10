"""13.5 真实的 OpenTelemetry：span 树、属性/事件/异常、W3C traceparent 跨服务传播。

前面手写过一遍，现在看官方 SDK 对应的是哪几行：
    TracerProvider        ≈ 我的 Tracer
    SimpleSpanProcessor   ≈ 我的「结束就 export」
    InMemorySpanExporter  ≈ 我的 Exporter.spans
    start_as_current_span ≈ 我的 _SpanCtx（内部同样是 contextvars）

跑法： python otel_demo.py
"""
from __future__ import annotations

import sys

from opentelemetry import context as otel_context
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 74}\n{title}\n{'=' * 74}")


PROP = TraceContextTextMapPropagator()


def fresh_tracer(sampler=None, name: str = "demo") -> tuple[trace.Tracer, InMemorySpanExporter]:
    """每个实验一套独立的 provider。

    踩过的坑：一开始这里写的是 trace.set_tracer_provider(provider) 想换掉全局的，
    结果第二个实验开始 exporter 永远收到 0 个 span，只在 stderr 留了一句
    "Overriding of current TracerProvider is not allowed"。
    全局 provider 是一次性的（set 只认第一次），所以正确做法是**不碰全局**，
    直接从自己的 provider 上 get_tracer —— 这也是给库写代码时的标准姿势：
    库不该设置全局 provider，只该接收调用方传进来的 tracer。
    """
    exporter = InMemorySpanExporter()
    provider = TracerProvider(sampler=sampler) if sampler else TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider.get_tracer(name), exporter


# ---------------------------------------------------------------- span 树
def demo_ids() -> None:
    section("trace_id 与 span_id：谁相同、谁不同")
    tr, exp = fresh_tracer()
    with tr.start_as_current_span("GET /ads") as root:
        rc = root.get_span_context()
        with tr.start_as_current_span("redis.get") as c1:
            c1c = c1.get_span_context()
        with tr.start_as_current_span("db.query") as c2:
            c2c = c2.get_span_context()
            with tr.start_as_current_span("db.fetch") as gc:
                gcc = gc.get_span_context()

    fmt = lambda i: format(i, "032x")   # trace_id 是 128 位，补到 32 位 hex
    sid = lambda i: format(i, "016x")   # span_id 是 64 位，补到 16 位 hex
    print(f"  {'span':<12}{'trace_id':<34}{'span_id':<18}parent")
    for name, ctx, par in [
        ("GET /ads", rc, "-"),
        ("redis.get", c1c, sid(rc.span_id)),
        ("db.query", c2c, sid(rc.span_id)),
        ("db.fetch", gcc, sid(c2c.span_id)),
    ]:
        print(f"  {name:<12}{fmt(ctx.trace_id):<34}{sid(ctx.span_id):<18}{par}")
    print("\n  规则：一条链路里所有 span 的 trace_id 完全相同；span_id 各不相同；")
    print("       parent_id 指向直接父亲。三者合起来就是一棵可还原的树。")
    print(f"  trace_id 128 位（32 位 hex），span_id 64 位（16 位 hex）——这是 W3C 规定的尺寸。")


# ---------------------------------------------------------------- 属性/事件/异常
def demo_attrs_events() -> None:
    section("属性、事件、异常：span 上到底能记什么")
    tr, exp = fresh_tracer()

    with tr.start_as_current_span("charge_card") as sp:
        sp.set_attribute("payment.amount", 199.5)
        sp.set_attribute("payment.currency", "CNY")
        sp.add_event("card_validated", {"bin": "622202", "elapsed_ms": 12})
        try:
            raise ValueError("余额不足")
        except ValueError as e:
            # record_exception 会把 type/message/traceback 全塞进 span 的 events
            sp.record_exception(e)
            sp.set_status(Status(StatusCode.ERROR, "余额不足"))
            sp.set_attribute("payment.failed", True)

    s = exp.get_finished_spans()[0]
    print(f"  span: {s.name}  状态: {s.status.status_code.name}  描述: {s.status.description}")
    print(f"  属性: {dict(s.attributes)}")
    print(f"  事件 {len(s.events)} 个：")
    for e in s.events:
        print(f"    - {e.name}  attrs={dict(e.attributes)}")
    exc_events = [e for e in s.events if e.name == "exception"]
    print(f"\n  其中 {len(exc_events)} 个是异常事件，带 type/message/stacktrace 三个属性。")
    print("  注意：set_status(ERROR) 只是**打标记**，不会让程序抛出去——也不该抛。")
    print("  span 的 status 和 HTTP 状态码是两回事：500 的请求也可以是 UNSET，")
    print("  只有「这一层自己出了问题」才该 ERROR。")


# ---------------------------------------------------------------- 跨服务传播
def demo_propagation() -> None:
    section("跨服务传播：traceparent 就是这 55 个字符")
    tr_a, exp_a = fresh_tracer(name="svc-a")

    # 服务 A 收到请求，建根 span，然后调服务 B
    with tr_a.start_as_current_span("svc-a.handle") as a_span:
        a_ctx = a_span.get_span_context()
        carrier: dict[str, str] = {}
        PROP.inject(carrier)            # 把当前 span 上下文写进 HTTP header 字典
        tp = carrier["traceparent"]
        print(f"  服务 A 发出的 traceparent：\n    {tp}   （{len(tp)} 字符）")
        ver, tid, sid, flags = tp.split("-")
        print(f"    version={ver}  trace_id={tid[:8]}…（32 位）  parent_span={sid}  flags={flags}")
        print(f"    flags={flags} = SAMPLED(0x01) | RANDOM_TRACE_ID(0x02)，低位为 1 表示这条链路要采")

    # 服务 B 收到 header，extract 之后建自己的 span
    tr_b, exp_b = fresh_tracer(name="svc-b")
    ctx = PROP.extract(carrier)
    with tr_b.start_as_current_span("svc-b.handle", context=ctx) as b_span:
        b_ctx = b_span.get_span_context()

    print(f"\n  服务 B 的 span：trace_id={format(b_ctx.trace_id, '032x')}")
    print(f"  服务 A 的 span：trace_id={format(a_ctx.trace_id, '032x')}")
    print(f"  → trace_id {'相同（链路接上了）' if b_ctx.trace_id == a_ctx.trace_id else '不同（链路断了！）'}")
    b_parent = exp_b.get_finished_spans()[0].parent
    print(f"  服务 B 的 parent span_id={format(b_parent.span_id, '016x')}，"
          f"服务 A 的 span_id={format(a_ctx.span_id, '016x')}")
    print(f"  → {'parent 正确指向 A（跨进程的父子关系）' if b_parent.span_id == a_ctx.span_id else 'parent 丢了'}")
    print("\n  全部机制：A 把 (trace_id, 自己的 span_id, 采样位) 写进一个 header；")
    print("  B 把它当「父」继续往下挂。跨 10 个服务也一样，因为只传这三个值。")


# ---------------------------------------------------------------- traceparent 健壮性
def demo_bad_traceparent() -> None:
    section("traceparent 是不可信输入：坏值必须拒绝")
    cases = [
        ("正常", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"),
        ("版本 ff（W3C 保留非法）", "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"),
        ("trace_id 全 0", "00-00000000000000000000000000000000-00f067aa0ba902b7-01"),
        ("span_id 全 0", "00-4bf92f3577b34da6a3ce929d0e0e4736-0000000000000000-01"),
        ("trace_id 太短", "00-4bf92f-00f067aa0ba902b7-01"),
        ("少一段", "00-4bf92f3577b34da6a3ce929d0e0e4736-01"),
        ("未来版本 01 + 额外段", "01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-extra"),
    ]
    for label, tp in cases:
        ctx = PROP.extract({"traceparent": tp})
        sc = trace.get_current_span(ctx).get_span_context()
        valid = sc.is_valid
        got = format(sc.trace_id, "032x")[:8] + "…" if valid else "-"
        print(f"  {label:<26}{'接受' if valid else '拒绝':<6} trace_id={got}")

    print("\n  读法：")
    print("  · 全 0 的 trace_id / span_id 是明确禁止的（否则会和「没有 trace」混淆）")
    print("  · 版本 ff 保留作非法标记，必须拒；版本 01+ 且段数更多时，按规范应忽略多余段")
    print("  · 长度不对、少段 → 直接丢弃，不能抛异常把请求打断")
    print("  → 所以 extract 之后一定要判 is_valid，别假设 header 一定合法。")
    print("    真实攻击面：有人手工构造 traceparent 让你把所有请求都塞进同一个 trace_id，")
    print("    结果你的采样失效、后端被单条巨大 trace 打爆。这就是为什么要校验。")


# ---------------------------------------------------------------- 采样
def demo_sampling() -> None:
    section("ParentBased + TraceIdRatioBased(0.1)：1000 个 trace 留下多少")
    kept_traces = kept_spans = 0
    N = 1000
    for i in range(N):
        tr, exp = fresh_tracer(sampler=ParentBased(root=TraceIdRatioBased(0.1)), name=f"s{i}")
        with tr.start_as_current_span("root"):
            with tr.start_as_current_span("child1"):
                pass
            with tr.start_as_current_span("child2"):
                pass
        spans = exp.get_finished_spans()
        if spans:
            kept_traces += 1
            kept_spans += len(spans)
    print(f"  发 {N} 个 trace，保留 {kept_traces} 个（{kept_traces / N:.1%}），span {kept_spans} 个")
    print(f"  每个保留下来的 trace 都有完整的 3 个 span（{kept_spans / max(kept_traces, 1):.1f} 个/trace）")
    print("  → ParentBased 保证「父被采、子一定被采」，不会出现半棵树。")
    print("  → 用 TraceIdRatioBased 而不是 RandomSampler 的原因：同一个 trace_id 在任何服务、")
    print("    任何时刻算出的结果都一样，不需要协调，这叫「一致性采样」。")


if __name__ == "__main__":
    demo_ids()
    demo_attrs_events()
    demo_propagation()
    demo_bad_traceparent()
    demo_sampling()
    print("\n完成。")
