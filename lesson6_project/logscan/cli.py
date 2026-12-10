import argparse
import csv
import json
import logging
import sys
from pathlib import Path

from logscan.parser import LogRecord, iter_records
from logscan.report import render_table, summarize

log = logging.getLogger("logscan")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="logscan",
        description="分析 nginx 访问日志：状态码、Top 路径、按小时分布、延迟分位。",
        epilog="示例: python -m logscan data/access.log -n 3 -f json",
    )
    p.add_argument("logfile", type=Path, help="日志文件路径")
    p.add_argument("-n", "--top", type=int, default=5, metavar="N", help="Top N 路径（默认 5）")
    p.add_argument(
        "-f",
        "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="输出格式（默认 table）",
    )
    p.add_argument("-v", "--verbose", action="store_true", help="输出调试日志到 stderr")
    return p


def configure_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def load(path: Path) -> tuple[list[LogRecord], int]:
    records: list[LogRecord] = []
    bad = 0
    for lineno, rec in enumerate(iter_records(path), start=1):
        if rec is None:
            bad += 1
            log.debug("第 %d 行解析失败，已跳过", lineno)
        else:
            records.append(rec)
    return records, bad


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)

    try:
        records, bad = load(args.logfile)
    except FileNotFoundError:
        log.error("找不到文件: %s", args.logfile)
        return 2
    except PermissionError:
        log.error("没有读取权限: %s", args.logfile)
        return 2

    if not records:
        log.error("没有解析出任何有效记录: %s", args.logfile)
        return 1

    summary = summarize(records, top=args.top)

    if args.format == "json":
        print(json.dumps({"bad_lines": bad, **summary}, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        writer = csv.writer(sys.stdout)
        writer.writerow(["path", "count"])
        writer.writerows((item["path"], item["count"]) for item in summary["top_paths"])
    else:
        print(render_table(summary, bad))
    return 0
