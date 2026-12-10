"""13.4 自己写一个最小 tracer：span 树、父子关系、采样、开销。

为什么先手写：OpenTelemetry 的概念（trace / span / parent / context）看着多，
真正核心只有三件事——一个 id 生成器、一个「当前 span」的 contextvar、
一个把结束的 span 收走的 exporter。手写一遍之后 OTel 的 API 就没有神秘感了。

跑法： python mini_trace.py
"""
from __future__ import annotations

import contextvars
import os
import random
import sys
import time
from dataclasses import dataclass, field

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")


# ---------------------------------------------------------------- 数据结构
@dataclass
class Span:
    name: str
    trace_id: str
    span_id: str
    parent_id: str | None
    start_ns: int
    end_ns: int = 0
    attrs: dict = field(default_factory=dict)
    sampled: bool = True

    @property
    def duration_us(self) -> float:
        return (self.end_ns - self.start_ns) / 1000.0


class Exporter:
    """真 OTel 里这里是 SimpleSpanProcessor + OTLP / Jaeger / Tempo。这里只存内存。"""

    def __init__(self) -> None:
        self.spans: list[Span] = []

    def export(self, span: Span) -> None:
        self.spans.append(span)

    def tree(self, trace_id: str) -> int:
        """按 parent_id 把 span 排成树打印出来。Jaeger 的瀑布图做的就是这件事。"""
        rows = [s for s in self.spans if s.trace_id == trace_id]
        if not rows:
            return 0
        by_parent: dict[str | None, list[Span]] = {}
        for s in rows:
            by_parent.setdefault(s.parent_id, []).append(s)
        own_ids = {s.span_id for s in rows}
        roots = [s for s in rows if s.parent_id not in own_ids]

        def walk(span: Span, depth: int) -> None:
            print(f"  {'  ' * depth}{'┌' if depth == 0 else '├'} {span.name:<26}"
                  f"{span.duration_us:>8.1f}µs  span={span.span_id[:8]} "
                  f"parent={'-' if not span.parent_id else span.parent_id[:8]}")
            for child in by_parent.get(span.span_id, []):
                walk(child, depth + 1)

        for r in roots:
            walk(r, 0)
        return len(rows)


# ---------------------------------------------------------------- Tracer
class Tracer:
    """核心就三样：id 生成、当前 span 的 contextvar、结束时的 export。"""

    def __init__(self, exporter: Exporter, sample_ratio: float = 1.0, seed: int = 42) -> None:
        self.exporter = exporter
        self.sample_ratio = sample_ratio
        self._rng = random.Random(seed)
        self._current: contextvars.ContextVar[Span | None] = contextvars.ContextVar(
            "current_span", default=None)

    @staticmethod
    def new_id() -> str:
        # 真 OTel 是 16 字节 trace_id / 8 字节 span_id（hex 32 / 16 位）。这里 8 字节够唯一。
        return os.urandom(8).hex()

    def span(self, name: str, **attrs):
        return _SpanCtx(self, name, attrs)


class _SpanCtx:
    """用 with 包住一段代码，进入时成为「当前 span」，退出时结束并还原父 span。

    踩过的坑：第一版在 __exit__ 里写 self._current.set(None) 想「清空当前 span」，
    结果**兄弟 span 的 parent 全变成 None**（因为父 span 已经被清掉了）。
    正确做法是 __enter__ 里保存 contextvar.set() 返回的 token，__exit__ 里 reset(token)。
    contextvar 的 token 就是为这种「精确回到上一层」设计的。
    """

    def __init__(self, tracer: Tracer, name: str, attrs: dict) -> None:
        self.tracer = tracer
        self.name = name
        self.attrs = attrs
        self.span: Span | None = None
        self._token: contextvars.Token | None = None

    def __enter__(self) -> Span:
        parent = self.tracer._current.get()
        if parent is None:
            trace_id = Tracer.new_id()
            parent_id = None
            # 头采样：只在根 span 掷一次骰子，整条链路跟着这个决定走
            sampled = self.tracer._rng.random() < self.tracer.sample_ratio
        else:
            trace_id = parent.trace_id
            parent_id = parent.span_id
            sampled = parent.sampled          # 子 span 无条件跟随根的决定
        span = Span(name=self.name, trace_id=trace_id, span_id=Tracer.new_id(),
                    parent_id=parent_id, start_ns=time.perf_counter_ns(),
                    attrs=dict(self.attrs), sampled=sampled)
        self.span = span
        self._token = self.tracer._current.set(span)
        return span

    def __exit__(self, *exc) -> None:
        assert self.span is not None and self._token is not None
        self.span.end_ns = time.perf_counter_ns()
        if self.span.sampled:
            self.tracer.exporter.export(self.span)
        self.tracer._current.reset(self._token)
        return False


# ---------------------------------------------------------------- 演示
def demo_tree() -> None:
    section("一个请求的 span 树（广告服务：查缓存 → 查库 → 调推荐）")
    exp = Exporter()
    tr = Tracer(exp)

    def cache_get(key: str) -> None:
        with tr.span("redis.get", key=key):
            time.sleep(0.002)

    def db_query() -> None:
        with tr.span("db.query", table="ads"):
            time.sleep(0.012)
            with tr.span("db.fetch_rows", rows=42):
                time.sleep(0.001)

    def recommend() -> None:
        with tr.span("http.recommend"):
            time.sleep(0.008)

    def handle_http() -> None:
        with tr.span("http.request", route="/ads", method="GET"):
            cache_get("ads:42")
            db_query()
            recommend()

    handle_http()
    trace_id = exp.spans[0].trace_id
    n = exp.tree(trace_id)
    # 注意：exp.spans[0] 不是根！span 是在 __exit__ 时才导出的，所以先落地的是叶子
    # （redis.get），最后才是 http.request。要找根得靠 parent_id is None。
    root = next(s for s in exp.spans if s.parent_id is None)
    print(f"\n  trace_id = {trace_id}   共 {n} 个 span")
    print("  redis.get / db.query / http.recommend 三个兄弟 span 的 parent 都是 http.request，")
    print("  db.fetch_rows 的 parent 是 db.query —— 因果关系就是这么拼出来的。")
    child_sum = sum(s.duration_us for s in exp.spans if s.parent_id == root.span_id)
    print(f"  根 span {root.duration_us:.0f}µs，三个直接子 span 相加 {child_sum:.0f}µs → "
          f"差额 {root.duration_us - child_sum:.0f}µs 是「没被打点的部分」")
    print("  （差额为正说明还有活没包 span；如果子 span 相加比根还大，说明子 span 有重叠/并行，")
    print("    那也正是瀑布图能帮你看出来的东西——串行的 code 不该出现这种情况）")


def demo_sampling() -> None:
    section("采样率到底省了什么（head-based sampling）")
    N = 1000
    for ratio in (1.0, 0.1, 0.01):
        exp = Exporter()
        tr = Tracer(exp, sample_ratio=ratio, seed=7)
        for i in range(N):
            with tr.span("http.request", route=f"/ads/{i}"):
                with tr.span("db.query"):
                    pass
                with tr.span("http.recommend"):
                    pass
        kept = len({s.trace_id for s in exp.spans if s.parent_id is None})
        print(f"  采样率 {ratio:>5.2f}  请求 {N}  → 保留完整 trace {kept:>4} 个 "
              f"（{kept / N:5.1%}），span {len(exp.spans):>5} 个")
    print("\n  关键：采样是**整条链路一次性决定**的。根不采，子全丢，不会出现「半棵树」。")
    print("  残缺的 trace 比没有更误导人——你会在瀑布图上看到一段凭空消失的时间。")


def demo_overhead() -> None:
    section("span 的开销：能不能给每个函数都包一层")
    exp = Exporter()
    tr = Tracer(exp)
    N = 30_000

    def with_spans() -> None:
        for i in range(N):
            with tr.span("op", i=i):
                pass

    def without() -> None:
        for i in range(N):
            pass

    def bench(fn, repeat: int = 5, clear=None) -> float:
        samples = []
        for _ in range(repeat):
            if clear is not None:
                clear()   # 不清的话 5 轮会灌进 15 万个对象，后几轮连 GC 都不公平
            t0 = time.perf_counter()
            fn()
            samples.append(time.perf_counter() - t0)
        return min(samples)

    t_on = bench(with_spans, clear=exp.spans.clear)
    n_spans = len(exp.spans)      # 必须在跑 without 之前取，避免被它的 clear 抹掉
    t_off = bench(without)
    per = (t_on - t_off) / N * 1e6
    print(f"  {N:,} 次 no-op span: {t_on * 1e3:7.1f} ms")
    print(f"  {N:,} 次空循环基线:  {t_off * 1e3:7.1f} ms")
    print(f"  → 每个 span 约 {per:.2f} µs（os.urandom 生成 id + dataclass 构造 + set/reset + 计时）")
    print(f"  单轮导出 {n_spans:,} 个 Span 对象（记在内存里，真环境会走队列批量上报）")
    print("\n  对一次 DB 查询（几毫秒）完全可以忽略；对一个纯函数（几十纳秒）就贵了 50 倍。")
    print("  → 别给每个函数加 span，只给「跨资源/跨进程」的边界加：HTTP 入口、DB、缓存、外部 API。")


def demo_zero_sampling() -> None:
    section("反面：采样率 0 时还在算 span 吗")
    exp = Exporter()
    tr = Tracer(exp, sample_ratio=0.0, seed=1)
    with tr.span("http.request"):
        with tr.span("db.query"):
            pass
    print(f"  sample_ratio=0.0 跑完，exporter 收到 {len(exp.spans)} 个 span")
    print("  → span 对象照样创建、计时、set/reset，只是最后不导出。")
    print("  真 OTel 用 NonRecordingSpan：没采到就返回空壳，属性都不记。")
    print("  这是头采样省不掉的那部分成本，也是极高 QPS 下要换尾部采样（tail-based）的原因。")


if __name__ == "__main__":
    demo_tree()
    demo_sampling()
    demo_overhead()
    demo_zero_sampling()
    print("\n完成。")
