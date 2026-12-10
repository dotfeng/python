"""聚合统计与三种输出格式。"""

import unicodedata
from collections import Counter
from collections.abc import Sequence
from statistics import mean

from logscan.parser import LogRecord


def pad(text: str, width: int) -> str:
    """按终端显示宽度左对齐 —— 中文占 2 列，len() 只算 1 个字符。"""
    shown = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)
    return text + " " * max(0, width - shown)


def percentile(values: Sequence[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def summarize(records: Sequence[LogRecord], top: int = 5) -> dict:
    status = Counter(r.status for r in records)
    paths = Counter(r.path for r in records)
    hours = Counter(r.ts.strftime("%Y-%m-%d %H:00") for r in records)
    lat = [r.latency for r in records]
    errors = sum(n for code, n in status.items() if code >= 500)
    return {
        "total": len(records),
        "status": dict(status.most_common()),
        "error_rate": round(errors / len(records) * 100, 2) if records else 0.0,
        "top_paths": [{"path": p, "count": c} for p, c in paths.most_common(top)],
        "by_hour": dict(sorted(hours.items())),
        "latency_ms": {
            "avg": round(mean(lat), 2) if lat else 0.0,
            "p95": round(percentile(lat, 95), 2),
            "max": round(max(lat), 2) if lat else 0.0,
        },
    }


def render_table(summary: dict, bad_lines: int) -> str:
    lat = summary["latency_ms"]
    out = [
        f"{pad('总请求数', 10)}{summary['total']:>8}",
        f"{pad('坏行数', 10)}{bad_lines:>8}",
        f"{pad('5xx 比例', 10)}{summary['error_rate']:>7.2f}%",
        f"{pad('延迟 avg', 10)}{lat['avg']:>7.1f}ms",
        f"{pad('延迟 p95', 10)}{lat['p95']:>7.1f}ms",
        "",
        "状态码分布",
    ]
    for code, n in summary["status"].items():
        bar = "=" * max(1, int(n / summary["total"] * 40)) if summary["total"] else ""
        out.append(f"  {pad(str(code), 6)}{n:>6}  {bar}")

    out += ["", f"Top {len(summary['top_paths'])} 路径"]
    width = max((len(p["path"]) for p in summary["top_paths"]), default=4)
    for item in summary["top_paths"]:
        out.append(f"  {pad(item['path'], width)}{item['count']:>6}")

    out += ["", "按小时"]
    for hour, n in summary["by_hour"].items():
        out.append(f"  {pad(hour, 20)}{n:>6}")
    return "\n".join(out)
