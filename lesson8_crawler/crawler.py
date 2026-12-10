"""合规爬虫（串行版）：只依赖标准库。

    python crawler.py http://127.0.0.1:8765/ -n 40 -o out/products.csv

设计要点：
  1. 先读 robots.txt，不允许的一律不抓
  2. 带 UA、超时、重试与指数退避
  3. 页面之间有礼貌间隔（robots 的 Crawl-delay 优先）
  4. 抓一条落一条（JSONL），中途挂了也不丢数据
  5. 状态（已抓集合 + 待抓队列）原子落盘，支持断点续爬
  6. 解析与抓取分离，解析器可单测
"""

import argparse
import csv
import json
import logging
import sys
import time
from collections import deque
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

UA = "StudyBot/1.0 (+local learning crawler)"
log = logging.getLogger("crawler")


@dataclass(frozen=True, slots=True)
class Product:
    url: str
    title: str
    price: str


class PageParser(HTMLParser):
    """只解析需要的三个字段。别为了抓标题引一个浏览器引擎。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.title: str = ""
        self.price: str = ""
        self._want: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"] or "")
        elif tag == "h1":
            self._want, self._buf = "title", []
        elif tag == "span" and "price" in (a.get("class") or ""):
            self._want, self._buf = "price", []

    def handle_data(self, data: str) -> None:
        if self._want:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._want == "title" and tag == "h1":
            self.title = "".join(self._buf).strip()
            self._want = None
        elif self._want == "price" and tag == "span":
            self.price = "".join(self._buf).strip()
            self._want = None


class Crawler:
    def __init__(
        self,
        start: str,
        *,
        max_pages: int = 40,
        delay: float = 0.2,
        depth: int = 2,
        retries: int = 3,
        timeout: float = 10.0,
        data_file: Path | None = None,
        state_file: Path | None = None,
    ) -> None:
        self.start = start
        self.max_pages = max_pages
        self.delay = delay
        self.depth = depth
        self.retries = retries
        self.timeout = timeout
        self.data_file = data_file
        self.state_file = state_file

        self.seen: set[str] = set()          # 已成功抓取
        self.queue: deque[tuple[str, int]] = deque()   # (url, depth)
        self.robots: RobotFileParser | None = None

        self._load_state()
        self._load_robots()

    # ---------- robots ----------
    @staticmethod
    def _parse_crawl_delay(text: str) -> float:
        """标准库只认整数（0.05 会被静默丢弃），所以自己解析一份。"""
        for line in text.splitlines():
            key, _, value = line.partition(":")
            if key.strip().lower() == "crawl-delay":
                try:
                    return float(value.strip())
                except ValueError:
                    return 0.0
        return 0.0

    def _load_robots(self) -> None:
        url = urljoin(self.start, "/robots.txt")
        rp = RobotFileParser()
        rp.set_url(url)
        try:
            req = Request(url, headers={"User-Agent": UA})
            with urlopen(req, timeout=self.timeout) as resp:
                text = resp.read().decode("utf-8", errors="replace")
        except HTTPError as e:
            if e.code == 404:
                log.info("站点没有 robots.txt，视为全站允许")
                return
            # RobotFileParser 未成功解析时 can_fetch 一律返回 False
            log.warning("robots.txt 返回 %s，保守起见按全站禁止处理", e.code)
            self.robots = rp
            return
        except (URLError, OSError) as e:
            log.warning("robots.txt 读不到（%s），本次允许但强制降速", e)
            self.delay = max(self.delay, 1.0)
            return

        rp.parse(text.splitlines())
        self.robots = rp
        cd = self._parse_crawl_delay(text)
        if cd:
            self.delay = max(self.delay, cd)
            log.info("robots.txt 要求 crawl-delay=%ss，已采用", cd)

    def allowed(self, url: str) -> bool:
        return self.robots is None or self.robots.can_fetch(UA, url)

    # ---------- 状态持久化 ----------
    def _load_state(self) -> None:
        if not self.state_file or not self.state_file.exists():
            return
        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.warning("状态文件损坏，重新开始")
            return
        self.seen = set(data.get("seen", []))
        self.queue = deque((u, int(d)) for u, d in data.get("queue", []))
        log.info("恢复断点：已抓 %d 页，待抓 %d 个 URL", len(self.seen), len(self.queue))

    def _save_state(self) -> None:
        if not self.state_file:
            return
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(self.state_file.suffix + ".tmp")
        payload = {"seen": sorted(self.seen), "queue": [list(x) for x in self.queue]}
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.state_file)   # 原子替换，写到一半断电也不会留坏文件

    def _append_product(self, product: Product) -> None:
        if not self.data_file:
            return
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        with self.data_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(product), ensure_ascii=False) + "\n")

    # ---------- 抓取 ----------
    def fetch(self, url: str) -> str:
        req = Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
        for attempt in range(1, self.retries + 1):
            try:
                with urlopen(req, timeout=self.timeout) as resp:
                    ctype = resp.headers.get("Content-Type", "")
                    if "text/html" not in ctype:
                        log.debug("跳过非 HTML：%s (%s)", url, ctype)
                        return ""
                    charset = resp.headers.get_content_charset() or "utf-8"
                    return resp.read().decode(charset, errors="replace")
            except HTTPError as e:
                if e.code in (429, 503) and attempt < self.retries:
                    wait = float(e.headers.get("Retry-After") or 2**attempt)
                    log.warning("%s -> %s，%.1fs 后重试", url, e.code, wait)
                    time.sleep(wait)
                    continue
                if e.code >= 500 and attempt < self.retries:
                    time.sleep(2**attempt)
                    continue
                log.warning("HTTP %s：%s", e.code, url)
                return ""
            except (URLError, TimeoutError) as e:
                if attempt < self.retries:
                    backoff = 2**attempt
                    log.warning("%s 失败（%s），%ds 后重试", url, e, backoff)
                    time.sleep(backoff)
                    continue
                log.warning("放弃 %s：%s", url, e)
                return ""
        return ""

    # ---------- 主循环 ----------
    def _same_site(self, url: str) -> bool:
        a, b = urlparse(self.start), urlparse(url)
        return a.netloc == b.netloc and b.path.startswith(a.path)

    def crawl(self) -> int:
        if not self.queue:
            self.queue.append((self.start, 0))
        pages = 0
        try:
            while self.queue and pages < self.max_pages:
                url, depth = self.queue.popleft()
                if url in self.seen:
                    continue
                if not self.allowed(url):
                    # 记入 seen，否则同一个被禁链接会从每个列表页反复入队
                    self.seen.add(url)
                    log.info("robots.txt 禁止，跳过：%s", url)
                    continue

                html = self.fetch(url)
                if not html:
                    continue
                self.seen.add(url)
                pages += 1

                parser = PageParser()
                parser.feed(html)
                if parser.price:
                    self._append_product(Product(url, parser.title, parser.price))

                if depth < self.depth:
                    for href in parser.links:
                        nxt = urljoin(url, href).split("#")[0]
                        if self._same_site(nxt) and nxt not in self.seen:
                            self.queue.append((nxt, depth + 1))

                time.sleep(self.delay)      # 礼貌间隔
                self._save_state()          # 每页存一次，随时可中断
        except KeyboardInterrupt:
            log.warning("被中断，已保存断点，下次运行自动继续")
        finally:
            self._save_state()
        return pages


def export_csv(data_file: Path, out: Path) -> int:
    """JSONL 是落地层，CSV 是导出层 —— 这样中途挂了也不会丢已抓数据。"""
    if not data_file.exists():
        return 0
    rows: dict[str, dict[str, str]] = {}
    for line in data_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        rows[item["url"]] = item        # 同 URL 后者覆盖前者

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["url", "title", "price"])
        writer.writerows((r["url"], r["title"], r["price"]) for r in rows.values())
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="合规爬虫（标准库版）")
    ap.add_argument("start", help="起始 URL")
    ap.add_argument("-n", "--max-pages", type=int, default=40, help="本次最多抓多少页")
    ap.add_argument("-d", "--delay", type=float, default=0.2, help="请求间隔秒数")
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("-o", "--out", type=Path, default=Path("out/products.csv"))
    ap.add_argument("--data", type=Path, default=Path("out/products.jsonl"), help="落地 JSONL")
    ap.add_argument("--state", type=Path, default=Path("out/state.json"))
    ap.add_argument("--reset", action="store_true", help="清空断点，从头开始")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
        stream=sys.stderr,
    )

    if args.reset:
        for p in (args.state, args.data):
            p.unlink(missing_ok=True)
        log.info("已清空断点与数据")

    crawler = Crawler(
        args.start,
        max_pages=args.max_pages,
        delay=args.delay,
        depth=args.depth,
        data_file=args.data,
        state_file=args.state,
    )
    t0 = time.perf_counter()
    pages = crawler.crawl()
    cost = time.perf_counter() - t0
    total = export_csv(args.data, args.out)

    print(f"本轮抓取 {pages} 页，耗时 {cost:.2f}s")
    print(f"累计商品 {total} 条 -> {args.out}")
    if crawler.queue:
        print(f"仍有 {len(crawler.queue)} 个 URL 待抓，再次运行可继续")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
