"""生成一个用于练习的本地站点（33 个页面）。

    python make_site.py
"""

from pathlib import Path

ROOT = Path(__file__).parent / "site"
ITEMS_PER_PAGE = 10
PAGES = 3


def item_page(n: int) -> str:
    return f"""<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><title>商品 {n}</title></head>
<body>
<h1>商品 {n} 号</h1>
<span class="price">¥{n * 13 + 0.5:.2f}</span>
<p>这是一个用于练习抓取的页面。</p>
<a href="../index.html">返回目录</a>
</body></html>
"""


def list_page(page: int) -> str:
    links = "\n".join(
        f'<li><a href="items/item-{(page - 1) * ITEMS_PER_PAGE + i}.html">商品 {(page - 1) * ITEMS_PER_PAGE + i}</a></li>'
        for i in range(1, ITEMS_PER_PAGE + 1)
    )
    nav = []
    for p in range(1, PAGES + 1):
        name = "index.html" if p == 1 else f"page{p}.html"
        nav.append(f'<a href="{name}">第 {p} 页</a>')
    return f"""<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><title>商品目录 第 {page} 页</title></head>
<body>
<h1>商品目录 第 {page} 页</h1>
<ul>
{links}
</ul>
<nav>{' | '.join(nav)}</nav>
<a href="private/secret.html">内部页面</a>
</body></html>
"""


def main() -> None:
    (ROOT / "items").mkdir(parents=True, exist_ok=True)
    (ROOT / "private").mkdir(parents=True, exist_ok=True)

    (ROOT / "robots.txt").write_text(
        "User-agent: *\nDisallow: /private/\nCrawl-delay: 0.05\n", encoding="utf-8"
    )

    for p in range(1, PAGES + 1):
        name = "index.html" if p == 1 else f"page{p}.html"
        (ROOT / name).write_text(list_page(p), encoding="utf-8")

    for n in range(1, PAGES * ITEMS_PER_PAGE + 1):
        (ROOT / "items" / f"item-{n}.html").write_text(item_page(n), encoding="utf-8")

    (ROOT / "private" / "secret.html").write_text(
        "<html><head><title>内部</title></head><body><h1>不该被抓</h1></body></html>",
        encoding="utf-8",
    )
    total = 1 + PAGES + PAGES * ITEMS_PER_PAGE + 1
    print(f"已生成 {total} 个文件 -> {ROOT}")


if __name__ == "__main__":
    main()
