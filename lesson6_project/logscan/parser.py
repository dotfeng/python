"""解析 nginx combined 格式（末尾多一个 latency 字段）。"""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

LINE_RE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+) [^"]*" '
    r"(?P<status>\d{3}) (?P<size>\d+) (?P<latency>[\d.]+)"
)
TS_FORMAT = "%d/%b/%Y:%H:%M:%S %z"


@dataclass(frozen=True, slots=True)
class LogRecord:
    ip: str
    ts: datetime
    method: str
    path: str
    status: int
    size: int
    latency: float


def parse_line(line: str) -> LogRecord | None:
    """解析一行，失败返回 None —— 不抛异常，因为日志里一定存在脏数据。"""
    m = LINE_RE.match(line)
    if m is None:
        return None
    g = m.groupdict()
    try:
        ts = datetime.strptime(g["ts"], TS_FORMAT)
    except ValueError:
        return None
    return LogRecord(
        ip=g["ip"],
        ts=ts,
        method=g["method"],
        path=g["path"],
        status=int(g["status"]),
        size=int(g["size"]),
        latency=float(g["latency"]),
    )


def iter_records(path: Path) -> Iterator[LogRecord | None]:
    """逐行读取，惰性解析 —— 几个 G 的日志也不会占满内存。"""
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            yield parse_line(line.rstrip("\n"))
