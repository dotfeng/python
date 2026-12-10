"""并发版：线程池 + 全局 QPS 限速。

    python crawl_fast.py http://127.0.0.1:8765/ -w 8

关键点：并发只能重叠"网络等待"，**不能突破 robots.txt 的速率上限**。
--qps 超过 1/crawl-delay 会被 clamp 回去。
并发版不做断点续爬（状态要加锁，实际上应该交给外部队列，见文末说明）。
"""

import argparse
import logging
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

from crawler import Crawler, PageParser, Product, export_csv

log = logging.getLogger("crawler.fast")


class RateLimiter:
    """全局限速：任意两次请求的发起间隔 >= 1/qps。"""

    def __init__(self, qps: float) -> None:
        self.gap = 1.0 / qps if qps > 0 else 0.0
        self._next = 0.0
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            wait = max(0.0, self._next - now)
            self._next = max(now, self._next) + self.gap
        if wait:
            time.sleep(wait)


class FastCrawler(Crawler):
    def __init__(self, start: str, *, workers: int = 8, qps: float = 0.0, **kwargs: object) -> None:
        super().__init__(start, **kwargs)  # type: ignore[arg-type]
        self.workers = workers
        ceiling = 1.0 / max(self.delay, 1e-3)
        if qps <= 0:
            qps = ceiling
        elif qps > ceiling:
            log.warning("--qps=%.0f 超过 robots 允许的 %.0f，已降为 %.0f", qps, ceiling, ceiling)
            qps = ceiling
        self.qps = qps
        self.limiter = RateLimiter(qps)
        log.info("并发 %d 线程，全局上限 %.1f req/s", workers, qps)

    def _fetch_one(self, url: str) -> tuple[str, str]:
        self.limiter.acquire()
        return url, self.fetch(url)

    def crawl(self) -> int:  # type: ignore[override]
        pages = 0
        self.seen.add(self.start)
        frontier = [self.start]

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            for depth in range(self.depth + 1):
                frontier = [u for u in frontier if self.allowed(u)]
                if not frontier or pages >= self.max_pages:
                    break

                results = list(pool.map(self._fetch_one, frontier))
                next_frontier: list[str] = []

                for url, html in results:
                    if not html or pages >= self.max_pages:
                        continue
                    pages += 1
                    parser = PageParser()
                    parser.feed(html)
                    if parser.price:
                        self._append_product(Product(url, parser.title, parser.price))

                    if depth < self.depth:
                        for href in parser.links:
                            nxt = urljoin(url, href).split("#")[0]
                            if self._same_site(nxt) and nxt not in self.seen:
                                self.seen.add(nxt)
                                next_frontier.append(nxt)

                frontier = next_frontier
                log.debug("第 %d 层完成，累计 %d 页", depth, pages)

        return pages


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="并发爬虫（线程池 + 限速）")
    ap.add_argument("start")
    ap.add_argument("-w", "--workers", type=int, default=8)
    ap.add_argument("--qps", type=float, default=0.0, help="全局每秒请求数，0 = 按 robots 推导")
    ap.add_argument("-n", "--max-pages", type=int, default=40)
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("-o", "--out", type=Path, default=Path("out/products_fast.csv"))
    ap.add_argument("--data", type=Path, default=Path("out/products_fast.jsonl"))
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
        stream=sys.stderr,
    )

    if args.reset:
        args.data.unlink(missing_ok=True)

    crawler = FastCrawler(
        args.start,
        max_pages=args.max_pages,
        delay=0.0,
        depth=args.depth,
        data_file=args.data,
        state_file=None,
        workers=args.workers,
        qps=args.qps,
    )
    t0 = time.perf_counter()
    pages = crawler.crawl()
    cost = time.perf_counter() - t0
    total = export_csv(args.data, args.out)
    print(f"本轮抓取 {pages} 页，耗时 {cost:.2f}s，累计 {total} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
