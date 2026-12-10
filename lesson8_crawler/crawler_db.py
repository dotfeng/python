"""第 8 课的爬虫换成真库落盘：把 state.json + products.jsonl 换成一个 SQLite。

三件事因此变简单：
  1. 断点续爬不再是"读一个越写越大的 json"，而是 `SELECT ... WHERE status='pending'`
  2. 增量抓取不再是"下一个 --since 参数猜"，而是查 `pages.fetched_at` / ETag
  3. 重复抓到的同一个商品是 UPDATE 而不是再 append 一行（jsonl 方案会一直重复）

    python crawler_db.py http://127.0.0.1:8765/ --db out/crawl.db -n 40
"""

import argparse
import sqlite3
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from crawler import UA, PageParser, Product

SCHEMA = """
CREATE TABLE IF NOT EXISTS pages (
    url        TEXT PRIMARY KEY,
    status     TEXT NOT NULL DEFAULT 'done',   -- done / failed
    http_code  INTEGER,
    etag       TEXT,
    last_modified TEXT,
    fetched_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    url        TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    price      TEXT,
    first_seen REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_pages_fetched ON pages(fetched_at);
CREATE TABLE IF NOT EXISTS links (
    src TEXT NOT NULL,          -- 从哪页发现的
    dst TEXT NOT NULL,          -- 指向哪页
    PRIMARY KEY (src, dst)
);
"""

# 同一个 url 第二次抓到就更新，不新增行 —— 这一句就是"幂等写入"
UPSERT_PRODUCT = """
INSERT INTO products(url, title, price, first_seen, updated_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(url) DO UPDATE SET
    title = excluded.title,
    price = excluded.price,
    updated_at = excluded.updated_at
WHERE products.title IS NOT excluded.title OR products.price IS NOT excluded.price
"""


@dataclass
class Stats:
    fetched: int = 0
    skipped: int = 0
    failed: int = 0
    inserted: int = 0
    updated: int = 0


def connect(db: Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db)
    conn.executescript(SCHEMA)
    conn.row_factory = sqlite3.Row
    return conn


def fetch(url: str, timeout: float = 5.0, retries: int = 2,
          etag: str | None = None, last_modified: str | None = None):
    """返回 (html, 状态码, etag, last_modified)。304 时 html 为空、状态码 304。"""
    headers = {"User-Agent": UA}
    if etag:
        headers["If-None-Match"] = etag            # 条件请求：内容没变就 304
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    req = Request(url, headers=headers)
    for attempt in range(1, retries + 1):
        try:
            with urlopen(req, timeout=timeout) as resp:
                if "text/html" not in resp.headers.get("Content-Type", ""):
                    return "", resp.status, resp.headers.get("ETag"), resp.headers.get("Last-Modified")
                charset = resp.headers.get_content_charset() or "utf-8"
                return (resp.read().decode(charset, errors="replace"), resp.status,
                        resp.headers.get("ETag"), resp.headers.get("Last-Modified"))
        except HTTPError as e:
            if e.code == 304:
                return "", 304, etag, last_modified
            if attempt == retries:
                return "", e.code, None, None
        except (URLError, TimeoutError):
            if attempt == retries:
                return "", 0, None, None
            time.sleep(0.2 * attempt)
    return "", 0, None, None


def crawl(base: str, db: Path, max_pages: int = 40, delay: float = 0.0,
          force: bool = False, batch: bool = True, revalidate: bool = False) -> Stats:
    conn = connect(db)
    st = Stats()
    start = urlparse(base)
    seen: set[str] = set()
    queue: list[str] = [base]
    now = time.time()

    # 已抓过的页面：增量模式直接跳过，force 模式重新抓
    done_rows = {r["url"]: r for r in conn.execute(
        "SELECT url, etag, last_modified FROM pages WHERE status='done'")}
    done = set(done_rows)

    while queue and st.fetched < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not force and url in done and not revalidate:
            st.skipped += 1
            # 关键：跳过不等于放弃遍历。链接存在库里，靠它继续发现后面的页
            queue.extend(r["dst"] for r in conn.execute(
                "SELECT dst FROM links WHERE src=? ORDER BY dst", (url,)))
            continue

        prev = done_rows.get(url)
        html, code, etag, last_modified = fetch(
            url,
            etag=prev["etag"] if prev else None,
            last_modified=prev["last_modified"] if prev else None,
        )
        if code == 304:
            st.skipped += 1
            queue.extend(r["dst"] for r in conn.execute(
                "SELECT dst FROM links WHERE src=? ORDER BY dst", (url,)))
            if delay:
                time.sleep(delay)
            continue
        if not html:
            st.failed += 1
            conn.execute(
                "INSERT INTO pages(url,status,http_code,fetched_at) VALUES(?,?,?,?) "
                "ON CONFLICT(url) DO UPDATE SET status='failed', http_code=excluded.http_code",
                (url, "failed", code, now))
        else:
            st.fetched += 1
            parser = PageParser()
            parser.feed(html)
            conn.execute(
                "INSERT INTO pages(url,status,http_code,etag,last_modified,fetched_at) "
                "VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(url) DO UPDATE SET status='done', http_code=excluded.http_code, "
                "etag=excluded.etag, last_modified=excluded.last_modified, "
                "fetched_at=excluded.fetched_at",
                (url, "done", code, etag, last_modified, now))
            if parser.title:
                existed = conn.execute(
                    "SELECT 1 FROM products WHERE url=?", (url,)).fetchone() is not None
                cur = conn.execute(UPSERT_PRODUCT,
                                   (url, parser.title, parser.price, now, now))
                # UPSERT 的 WHERE 让"内容没变"时 rowcount=0，于是只数真正变了的那条
                if cur.rowcount == 1:
                    st.updated += 1 if existed else 0
                    st.inserted += 0 if existed else 1
            for link in parser.links:
                nxt = urljoin(url, link)
                if urlparse(nxt).netloc != start.netloc or nxt in seen:
                    continue
                conn.execute("INSERT OR IGNORE INTO links(src,dst) VALUES(?,?)", (url, nxt))
                queue.append(nxt)
            if delay:
                time.sleep(delay)
        if not batch:
            conn.commit()          # 逐条提交：见第 11 课，1425x 的代价

    conn.commit()
    conn.close()
    return st


def summary(db: Path) -> str:
    conn = sqlite3.connect(db)
    pages = conn.execute("SELECT count(*) FROM pages WHERE status='done'").fetchone()[0]
    prods = conn.execute("SELECT count(*) FROM products").fetchone()[0]
    conn.close()
    return f"pages={pages} products={prods}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--db", type=Path, default=Path("out/crawl.db"))
    ap.add_argument("-n", "--max-pages", type=int, default=40)
    ap.add_argument("--force", action="store_true", help="忽略增量，强制重抓")
    ap.add_argument("--no-batch", action="store_true", help="逐条提交（对照用）")
    ap.add_argument("--revalidate", action="store_true",
                    help="条件 GET：每个页面问一次，内容没变就 304（能发现更新）")
    ap.add_argument("--delay", type=float, default=0.0)
    args = ap.parse_args(argv)

    t0 = time.perf_counter()
    st = crawl(args.base, args.db, args.max_pages, args.delay,
               force=args.force, batch=not args.no_batch, revalidate=args.revalidate)
    ms = (time.perf_counter() - t0) * 1000
    print(f"抓取 {st.fetched} 页，跳过 {st.skipped} 页，失败 {st.failed} 页，"
          f"新增 {st.inserted} 条，更新 {st.updated} 条，{ms:.0f} ms")
    print("库内：" + summary(args.db))
    return 0


if __name__ == "__main__":
    sys.exit(main())
