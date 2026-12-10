"""13.2 日志格式选型：字节数、吞吐、以及「能不能解析回来」。

核心结论提前说：文本日志在 message 含空格/等号/引号时会解析出错，
JSON 贵一点但永远不会错。这个「贵」到底贵多少，下面有数字。

跑法： python fmt_cost.py
"""
from __future__ import annotations

import io
import json
import logging
import re
import sys
import time

import structlog
from loguru import logger as loguru_logger

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 68}\n{title}\n{'=' * 68}")


# 同一条业务事件的四个字段
EVENT = {
    "order_id": "o-20261210-0001",
    "amount": 199.5,
    "user": "u-10086",
    # 下面这个 message 是故意做脏的：真实用户的输入就长这样
    "message": '用户说 "太贵了" 于是取消, 金额=199.5 备注: a=b c',
}
LEVEL = "info"
TS = "2026-12-10T01:54:28.628203Z"


# ---------------------------------------------------------------- 编码
def enc_text(e: dict) -> str:
    """无结构：人读着舒服，机器基本没法读。"""
    return f"{TS} {LEVEL.upper()} {e['message']} order={e['order_id']} amount={e['amount']} user={e['user']}"


def enc_kv(e: dict) -> str:
    """key=value：看起来能解析，实际遇到空格和引号就废。"""
    return f"ts={TS} level={LEVEL} event={e['message']} order_id={e['order_id']} amount={e['amount']} user={e['user']}"


def enc_json(e: dict) -> str:
    """JSON：机器友好，代价是字节多、人读累。"""
    return json.dumps({"ts": TS, "level": LEVEL, **e}, ensure_ascii=False)


ENCODERS = [("纯文本 f-string", enc_text), ("key=value", enc_kv), ("JSON (json.dumps)", enc_json)]


# ---------------------------------------------------------------- 解码
KV_RULES = [
    ("ts", r"ts=([^\s]+)"),
    ("level", r"level=([^\s]+)"),
    ("event", r"event=([^=]*?) order_id="),   # 只能靠「下一个 key」当结尾，message 里出现 = 就切错
    ("order_id", r"order_id=([^\s]+)"),
    ("amount", r"amount=([^\s]+)"),
    ("user", r"user=([^\s]+)"),
]


def decode_kv(line: str) -> dict:
    out = {}
    for name, pat in KV_RULES:
        m = re.search(pat, line)
        out[name] = m.group(1) if m else None
    return out


def decode_json(line: str) -> dict:
    return json.loads(line)


def roundtrip_demo() -> None:
    section("能不能原样读回来：一条脏 message 的往返测试")
    # 注意：这里必须按各自编码器的实际键名来比。kv 把正文叫 event，JSON 沿用 message。
    # 我第一版直接写 {**EVENT} 加一个 "event" 键，结果 JSON 那边取不到 event 就判失败——
    # 测试写错比代码写错更难发现，因为它「看起来通过了/看起来失败了」而你没在验证真东西。
    truth_kv = {
        "ts": TS, "level": LEVEL, "event": EVENT["message"],
        "order_id": EVENT["order_id"], "amount": EVENT["amount"], "user": EVENT["user"],
    }
    truth_json = {"ts": TS, "level": LEVEL, **EVENT}
    for name, enc in ENCODERS:
        line = enc(EVENT)
        if name == "纯文本 f-string":
            print(f"  {name:<20} 无结构 → 只能人肉看，无法断言字段")
            print(f"    {line}")
            continue
        if name == "key=value":
            got = decode_kv(line)
            # None 必须算失败，否则「两边都缺这个字段」会被误判成正确
            errs = {k: (truth_kv.get(k), v) for k, v in got.items()
                    if v is None or str(truth_kv.get(k)) != str(v)}
            print(f"  {name:<20} 解回来 {len(got)} 个字段，错 {len(errs)} 个")
            for k, (want, have) in list(errs.items())[:3]:
                print(f"     ✗ {k}: 期望 {want!r} 得到 {have!r}")
            if not errs:
                print("     全部正确")
        else:
            got = decode_json(line)
            ok = all(k in got and str(got[k]) == str(v) for k, v in truth_json.items())
            print(f"  {name:<20} 解回来 {len(got)} 个字段，{'全部正确' if ok else '有错'}")
    print("\n  → 差别的根源：message 里有空格、等号、引号。key=value 靠正则切，切不准；JSON 靠语法，切得准。")


def bytes_demo() -> None:
    section("体积：JSON 到底比文本贵多少")
    rows = [(n, len(enc(EVENT).encode("utf-8")) ) for n, enc in ENCODERS]
    base = rows[0][1]
    for n, b in rows:
        print(f"  {n:<20}{b:>6} 字节   相对纯文本 {b / base:5.2f}x")
    print("  单条差几十字节；但按每天 1 亿条算，差的就不是几十字节了（下面算）")
    per_day = 100_000_000
    for n, b in rows:
        print(f"    {n:<20} 1 亿条 ≈ {b * per_day / 1024 / 1024 / 1024:6.1f} GiB/天")


# ---------------------------------------------------------------- 吞吐
def throughput_demo() -> None:
    section("吞吐：四种实现的「每条日志」开销")
    # N 的选择有讲究：要让最慢的实现（loguru）单轮跑 200ms 以上，
    # 否则单次测量太短，抖动会吃掉全部信号。N=4000 时 loguru 约 0.2s。
    N = 4_000

    # 1) 纯 print（无 handler、无格式协议）
    b1 = io.StringIO()

    def run_print() -> None:
        f = b1.write
        for _ in range(N):
            f(enc_text(EVENT) + "\n")

    # 2) stdlib logging + json
    b2 = io.StringIO()
    lg = logging.getLogger("bench.json")
    lg.handlers = [logging.StreamHandler(b2)]
    lg.handlers[0].setFormatter(logging.Formatter("%(message)s"))
    lg.setLevel(logging.INFO)
    lg.propagate = False

    def run_stdlib_json() -> None:
        for _ in range(N):
            lg.info(enc_json(EVENT))

    # 3) structlog → JSON
    b3 = io.StringIO()
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
        logger_factory=structlog.WriteLoggerFactory(file=b3),
        cache_logger_on_first_use=True,
    )
    slog = structlog.get_logger("bench")

    def run_structlog() -> None:
        for _ in range(N):
            slog.info("event", **EVENT)

    # 4) loguru —— bind 只做一次，跟真实用法一致（每条都 bind 是滥用，会把开销算到 loguru 头上）
    b4 = io.StringIO()
    loguru_logger.remove()
    loguru_logger.add(b4, format="{message} {extra}", serialize=False)
    bound = loguru_logger.bind(**EVENT)

    def run_loguru() -> None:
        for _ in range(N):
            bound.info("event")

    def bench(fn, sink, repeat: int = 9) -> tuple[float, float]:
        """每轮前清空 buffer，用 perf_counter 取多轮最小值。

        三个都被逼出来的决定：
        1) 不清空 buffer 会单调涨到几十 MB，后跑的实现替前面背债；
        2) 一开始想用 process_time 躲开抢占，结果 Windows 上它的时钟粒度是
           15.625ms——测出来的数全是 15.6 的整数倍，比抢占更没救；
        3) 那就回到 perf_counter（QPC，100ns 精度），靠「单轮够长 + 多轮取 min」压噪声：
           min 会挑到没被抢占的那几轮，中位数只用来判断抖得有多厉害。
        """
        samples = []
        for _ in range(repeat):
            sink.seek(0)
            sink.truncate()
            t0 = time.perf_counter()
            fn()
            samples.append(time.perf_counter() - t0)
        samples.sort()
        return samples[0], samples[len(samples) // 2]

    impls = [
        ("print + f-string", run_print, b1),
        ("logging + JSON", run_stdlib_json, b2),
        ("structlog + JSON", run_structlog, b3),
        ("loguru + bind", run_loguru, b4),
    ]
    rows = []
    for name, fn, sink in impls:
        mn, md = bench(fn, sink)
        rows.append((name, mn, md))
    print(f"  {'实现':<22}{'最小 ms':>10}{'中位 ms':>10}{'µs/条':>10}{'条/秒':>12}")
    for name, mn, md in rows:
        print(f"  {name:<22}{mn * 1e3:>10.1f}{md * 1e3:>10.1f}{mn / N * 1e6:>10.2f}{N / mn:>12,.0f}")
    fastest = min(r[1] for r in rows)
    print(f"  最慢 / 最快 = {max(r[1] for r in rows) / fastest:.1f}x  （差异全在格式化与抽象层，不在 IO —— 都写 StringIO）")
    print("\n  解读：这几倍差距在「每请求 1 条日志」的 Web 服务里完全无所谓；")
    print("        但在循环里逐条打日志（比如逐行处理 CSV）时，1µs 会放大成几十秒。")


# ---------------------------------------------------------------- 上下文比较
def context_demo() -> None:
    section("同一个事件在三种实现里的长相")
    print("-- stdlib logging（%s 惰性，但要在 format 里自己拼 key）")
    line = enc_kv(EVENT)
    print(f"   {line}")

    print("-- structlog（关键字直接成为字段）")
    print(f"   {enc_json(EVENT)}")

    buf = io.StringIO()
    loguru_logger.remove()
    hid = loguru_logger.add(buf, format="{message} | {extra}", serialize=False)
    loguru_logger.bind(**EVENT).info("order_created")
    loguru_logger.remove(hid)
    print(f"   {buf.getvalue().strip()}")
    print("\n   三者能力顺序：loguru 最省心（bind 自动带上下文），structlog 最可控（processor 链），")
    print("   stdlib 最基础（要自己写 Filter 注入字段，第 13.3 节会写）")


if __name__ == "__main__":
    roundtrip_demo()
    bytes_demo()
    throughput_demo()
    context_demo()
    print("\n完成。")
