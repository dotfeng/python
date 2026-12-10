"""把 Python学习讲义.md 转成单文件 HTML（侧边栏 + 深色模式）。

    python build_html.py

设计说明：
  * 环境里没有 markdown 库，这里针对本讲义实际用到的 Markdown 子集写了一个转换器
    （ATX 标题、围栏代码、表格、引用块、有序/无序列表、水平线、行内代码/粗体/斜体/链接），
    不做通用 Markdown 支持。
  * 代码高亮是自己写的分词器，只覆盖讲义里出现的语言，避免引入外部 CDN（要求单文件离线可用）。
"""

from __future__ import annotations

import html
import re
from pathlib import Path

SRC = Path(__file__).with_name("Python学习讲义.md")
# 产物直接写成 index.html：本目录同时作为 GitHub Pages 站点根（https://p.fengg.net）
OUT = Path(__file__).with_name("index.html")
TITLE = "Python 学习讲义"

# 副标题直接从 md 里抽，别再硬编码 —— 之前写死「八课体系」，
# 讲义加到第 10 课时 HTML 的副标题和 meta description 一直没跟着变。
_md_head = SRC.read_text(encoding="utf-8")[:4000]
_m = re.search(r"^### (写给[^\n]+)$", _md_head, re.M)
SUBTITLE = _m.group(1).strip() if _m else "写给 Kotlin 开发者的十课体系"


# --------------------------------------------------------------------------- #
# 行内格式
# --------------------------------------------------------------------------- #
def esc(text: str) -> str:
    return html.escape(text, quote=False)


CODE_SPAN = re.compile(r"`([^`]+)`")


def inline(text: str) -> str:
    """行内标记 → HTML。先把行内代码抽出来，避免其中的 * _ [ ] 被后续规则误伤。"""
    slots: list[str] = []

    def stash(m: re.Match[str]) -> str:
        slots.append(m.group(1))
        return f"\x00{len(slots) - 1}\x00"

    t = CODE_SPAN.sub(stash, text)
    t = esc(t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", t)

    def restore(m: re.Match[str]) -> str:
        return "<code>" + esc(slots[int(m.group(1))]) + "</code>"

    return re.sub(r"\x00(\d+)\x00", restore, t)


def plain(text: str) -> str:
    """去掉行内标记，用于生成 TOC 文本与标题 id。"""
    t = re.sub(r"`([^`]+)`", r"\1", text)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = t.replace("**", "").replace("*", "")
    return t.strip()


def slugify(text: str) -> str:
    t = plain(text).lower()
    t = re.sub(r"[\s\u3000]+", "-", t)
    t = re.sub(r"[^\w\u4e00-\u9fff-]", "", t)
    return t.strip("-") or "sec"


# --------------------------------------------------------------------------- #
# 代码高亮
# --------------------------------------------------------------------------- #
PY_KEYWORDS = (
    "def class return if elif else for while break continue try except finally raise "
    "with as import from lambda yield global nonlocal pass assert del in not and or is "
    "None True False async await match case self cls"
)
PY_BUILTINS = (
    "print len range enumerate zip sorted list dict set frozenset tuple str int float bool "
    "bytes sum min max abs any all open isinstance issubclass super type getattr setattr "
    "hasattr repr format iter next map filter object Exception ValueError TypeError "
    "KeyError IndexError RuntimeError NotImplemented"
)

PY_PATTERN = re.compile(
    r"""
      (?P<com>\#[^\n]*)
    | (?P<str>[rbfuRBFU]{0,2}(?:"{3}[\s\S]*?"{3}|'{3}[\s\S]*?'{3}|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'))
    | (?P<dec>@[A-Za-z_][\w.]*)
    | (?P<num>\b(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)\b)
    | (?P<kw>\b(?:%s)\b)
    | (?P<biu>\b(?:%s)\b)
    | (?P<fn>\b[A-Za-z_]\w*(?=\s*\())
    """
    % ("|".join(PY_KEYWORDS.split()), "|".join(PY_BUILTINS.split())),
    re.X,
)

BASH_PATTERN = re.compile(
    r"""
      (?P<com>(?<!\S)\#[^\n]*)
    | (?P<str>"(?:[^"\\]|\\.)*"|'[^']*')
    | (?P<var>\$\{[^}]*\}|\$\w+)
    | (?P<flag>(?<![\w-])--?[A-Za-z][\w-]*)
    | (?P<fn>\b(?:python|pip|uv|git|cd|curl|powershell|uvicorn|pytest|ruff|mypy|docker|crontab|grep|wc|ls|cat|echo|mkdir|rm|sed|awk|tail|head|du|find|source|export|set|if|then|fi|for|do|done|else)\b)
    """,
    re.X,
)

JSON_PATTERN = re.compile(
    r"""
      (?P<key>"(?:[^"\\]|\\.)*"(?=\s*:))
    | (?P<str>"(?:[^"\\]|\\.)*")
    | (?P<num>-?\b\d+(?:\.\d+)?\b)
    | (?P<kw>\b(?:true|false|null)\b)
    """,
    re.X,
)

TOML_PATTERN = re.compile(
    r"""
      (?P<com>\#[^\n]*)
    | (?P<kw>^\s*\[[^\]\n]+\])
    | (?P<key>[A-Za-z_][\w.-]*(?=\s*=))
    | (?P<str>"(?:[^"\\]|\\.)*")
    | (?P<num>\b\d+(?:\.\d+)?\b)
    | (?P<dec>^\s*(?:\w[\w-]*\.)?\w[\w-]*(?=\s*\{))
    """,
    re.X | re.M,
)

KOTLIN_PATTERN = re.compile(
    r"""
      (?P<com>//[^\n]*)
    | (?P<str>"(?:[^"\\]|\\.)*")
    | (?P<dec>@[A-Za-z_]\w*)
    | (?P<num>\b\d+(?:\.\d+)?\b)
    | (?P<kw>\b(?:fun|val|var|class|object|interface|data|if|else|when|for|while|return|null|true|false|import|package|private|public|suspend|override|companion|init|is|as|in|by)\b)
    | (?P<fn>\b[A-Za-z_]\w*(?=\s*\()\b)
    """,
    re.X,
)

PATTERNS = {
    "python": PY_PATTERN,
    "bash": BASH_PATTERN,
    "json": JSON_PATTERN,
    "toml": TOML_PATTERN,
    "kotlin": KOTLIN_PATTERN,
}


def highlight(code: str, lang: str) -> str:
    pattern = PATTERNS.get(lang)
    if pattern is None:
        return esc(code)
    out: list[str] = []
    pos = 0
    for m in pattern.finditer(code):
        if m.start() > pos:
            out.append(esc(code[pos : m.start()]))
        kind = m.lastgroup or "text"
        out.append(f'<span class="t-{kind}">{esc(m.group())}</span>')
        pos = m.end()
    out.append(esc(code[pos:]))
    return "".join(out)


# --------------------------------------------------------------------------- #
# 块级解析
# --------------------------------------------------------------------------- #
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
ANCHOR = re.compile(r'^<a id="([^"]+)"></a>$')
TABLE_SEP = re.compile(r"^\|[\s:|-]+\|$")
ORDERED = re.compile(r"^(\d+)\.\s+(.*)$")
BULLET = re.compile(r"^(\s*)-\s+(.*)$")


def split_cells(row: str) -> list[str]:
    """按未转义、且不在行内代码里的 | 切分表格行。"""
    s = row.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, buf, in_code = [], [], False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def join_lines(parts: list[str]) -> str:
    """CJK 之间不插空格，其余插一个空格。"""
    out = parts[0]
    for line in parts[1:]:
        if not line:
            continue
        prev, nxt = out[-1], line[0]
        if ord(prev) > 0x2E80 or ord(nxt) > 0x2E80:
            out += line
        else:
            out += " " + line
    return out


class Builder:
    def __init__(self) -> None:
        self.blocks: list[str] = []
        self.toc: list[tuple[int, str, str]] = []  # (level, id, 纯文本)
        self._used: dict[str, int] = {}

    # -- 工具 ------------------------------------------------------------- #
    def _uid(self, base: str) -> str:
        n = self._used.get(base, 0)
        self._used[base] = n + 1
        return base if n == 0 else f"{base}-{n}"

    def _code(self, code: str, lang: str) -> str:
        lang = lang or "text"
        label = {"text": "输出", "bash": "Shell", "python": "Python"}.get(lang, lang)
        return (
            f'<div class="codeblock" data-lang="{lang}">'
            f'<div class="cb-head"><span class="cb-lang">{esc(label)}</span>'
            f'<button class="cb-copy" type="button">复制</button></div>'
            f'<pre><code class="language-{lang}">{highlight(code, lang)}</code></pre>'
            f"</div>"
        )

    # -- 主循环 ----------------------------------------------------------- #
    def run(self, lines: list[str]) -> None:
        n, i, pending_id = len(lines), 0, None
        while i < n:
            line = lines[i]
            s = line.strip()

            if not s:
                i += 1
                continue

            m = ANCHOR.match(s)
            if m:
                pending_id = m.group(1)
                i += 1
                continue

            if s.startswith("```"):
                lang = s[3:].strip().lower()
                buf, i = [], i + 1
                while i < n and not lines[i].strip().startswith("```"):
                    buf.append(lines[i])
                    i += 1
                i += 1
                self.blocks.append(self._code("\n".join(buf), lang))
                continue

            m = HEADING.match(s)
            if m:
                level = len(m.group(1))
                raw = m.group(2).strip()
                hid = pending_id or self._uid(slugify(raw))
                pending_id = None
                text_html = inline(raw)
                self.blocks.append(
                    f'<h{level} id="{hid}">{text_html}'
                    f'<a class="hlink" href="#{hid}" aria-label="链接">#</a></h{level}>'
                )
                self.toc.append((level, hid, plain(raw)))
                i += 1
                continue

            if s == "---":
                self.blocks.append("<hr>")
                i += 1
                continue

            if s.startswith(">"):
                buf = []
                while i < n and lines[i].strip().startswith(">"):
                    stripped = lines[i].strip()[1:]
                    buf.append(stripped[1:] if stripped.startswith(" ") else stripped)
                    i += 1
                inner = Builder()
                inner.run(buf)
                self.blocks.append('<blockquote>' + "".join(inner.blocks) + "</blockquote>")
                continue

            if s.startswith("|") and i + 1 < n and TABLE_SEP.match(lines[i + 1].strip()):
                head = split_cells(s)
                aligns = []
                for cell in split_cells(lines[i + 1].strip()):
                    if cell.startswith(":") and cell.endswith(":"):
                        aligns.append("center")
                    elif cell.endswith(":"):
                        aligns.append("right")
                    else:
                        aligns.append("left")
                i += 2
                body = []
                while i < n and lines[i].strip().startswith("|"):
                    body.append(split_cells(lines[i].strip()))
                    i += 1

                def cell_html(tag: str, text: str, idx: int) -> str:
                    al = aligns[idx] if idx < len(aligns) else "left"
                    return f'<{tag} style="text-align:{al}">{inline(text)}</{tag}>'

                t = ["<div class=\"table-wrap\"><table><thead><tr>"]
                t += [cell_html("th", c, k) for k, c in enumerate(head)]
                t.append("</tr></thead><tbody>")
                for row in body:
                    t.append("<tr>")
                    for k, c in enumerate(row):
                        t.append(cell_html("td", c, k))
                    t.append("</tr>")
                t.append("</tbody></table></div>")
                self.blocks.append("".join(t))
                continue

            if ORDERED.match(s):
                items = []
                while i < n and ORDERED.match(lines[i].strip()):
                    items.append(ORDERED.match(lines[i].strip()).group(2))
                    i += 1
                self.blocks.append(
                    "<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>"
                )
                continue

            if BULLET.match(line):
                html_list, i = self._list(lines, i)
                self.blocks.append(html_list)
                continue

            # 段落
            buf = []
            while i < n:
                cur = lines[i]
                cs = cur.strip()
                if (
                    not cs
                    or cs.startswith("```")
                    or cs.startswith(">")
                    or cs == "---"
                    or HEADING.match(cs)
                    or ANCHOR.match(cs)
                    or BULLET.match(cur)
                    or ORDERED.match(cs)
                    or (cs.startswith("|") and i + 1 < n and TABLE_SEP.match(lines[i + 1].strip()))
                ):
                    break
                buf.append(cs)
                i += 1
            if buf:
                self.blocks.append(f"<p>{inline(join_lines(buf))}</p>")

    def _list(self, lines: list[str], i: int) -> tuple[str, int]:
        """按缩进构建嵌套 <ul>。本讲义的列表项都是单行，够用。"""
        items: list[tuple[int, str]] = []
        n = len(lines)
        while i < n:
            m = BULLET.match(lines[i])
            if not m:
                break
            indent = len(m.group(1).replace("\t", "  "))
            items.append((indent, m.group(2)))
            i += 1

        out: list[str] = []
        stack: list[int] = []
        for indent, text in items:
            if not stack:
                out.append("<ul>")
                stack.append(indent)
            elif indent > stack[-1]:
                out.append("<ul>")
                stack.append(indent)
            else:
                while len(stack) > 1 and indent < stack[-1]:
                    out.append("</li></ul>")
                    stack.pop()
                out.append("</li>")
            out.append(f"<li>{inline(text)}")
        while stack:
            out.append("</li></ul>")
            stack.pop()
        return "".join(out), i


# --------------------------------------------------------------------------- #
# 预处理
# --------------------------------------------------------------------------- #
def preprocess(text: str) -> list[str]:
    lines = text.splitlines()

    # 去掉 h1 与副标题（HTML 头部单独渲染）
    lines = [l for l in lines if not re.match(r"^#\s+Python 学习讲义\s*$", l)]
    lines = [l for l in lines if l.strip() != f"### {SUBTITLE}"]

    # 去掉「目录」整节（侧边栏替代它）
    start = next(
        (k for k, l in enumerate(lines) if re.match(r"^##\s+目录\s*$", l.strip())), None
    )
    if start is not None:
        s = start
        k = start - 1
        while k >= 0 and (not lines[k].strip() or ANCHOR.match(lines[k].strip())):
            if ANCHOR.match(lines[k].strip()):
                s = k
            k -= 1
        end = len(lines)
        for j in range(start + 1, len(lines)):
            if re.match(r"^##\s+", lines[j].strip()):
                end = j
                break
        e = end
        while e - 1 > s and not lines[e - 1].strip():
            e -= 1
        lines = lines[:s] + lines[e:]

    # 去掉开头的空行与分隔线
    while lines and (not lines[0].strip() or lines[0].strip() == "---"):
        lines.pop(0)
    return lines


# --------------------------------------------------------------------------- #
# 模板
# --------------------------------------------------------------------------- #
PAGE = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<meta name="description" content="@@TITLE@@ · @@SUBTITLE@@">
<style>
:root{
  --bg:#ffffff; --bg-soft:#f7f8fa; --bg-elev:#ffffff;
  --text:#1f2328; --text-dim:#5b6470; --text-faint:#8a9199;
  --border:#e4e7ec; --border-soft:#eef1f4;
  --accent:#2563eb; --accent-soft:#eaf1ff;
  --code-bg:#f6f8fa; --code-head:#eef1f4;
  --quote-bg:#f3f7ff; --quote-bar:#7aa7f5;
  --shadow:0 1px 2px rgba(16,24,40,.05),0 8px 24px -12px rgba(16,24,40,.12);
  --t-kw:#a626a4; --t-str:#2e7d32; --t-com:#8a9199; --t-num:#b76b01;
  --t-fn:#1c6fd0; --t-biu:#0f766e; --t-dec:#7c3aed; --t-flag:#b76b01; --t-var:#0f766e;
  --sb-w:296px; --top-h:56px;
}
html[data-theme="dark"]{
  --bg:#0f1216; --bg-soft:#141920; --bg-elev:#151a21;
  --text:#e6e9ee; --text-dim:#9aa4b2; --text-faint:#6b7684;
  --border:#252c35; --border-soft:#1c222a;
  --accent:#6ea8fe; --accent-soft:#1a2433;
  --code-bg:#121820; --code-head:#182029;
  --quote-bg:#141d28; --quote-bar:#3d6ea8;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 28px -14px rgba(0,0,0,.7);
  --t-kw:#c792ea; --t-str:#a5d6a7; --t-com:#6b7684; --t-num:#ffb86c;
  --t-fn:#82aaff; --t-biu:#7fdbca; --t-dec:#c792ea; --t-flag:#ffb86c; --t-var:#7fdbca;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; background:var(--bg); color:var(--text);
  font:15.5px/1.78 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;
  font-feature-settings:"kern" 1,"liga" 1;
}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}

/* ---------- 顶栏 ---------- */
#topbar{
  position:fixed; inset:0 0 auto 0; height:var(--top-h); z-index:60;
  display:flex; align-items:center; gap:12px; padding:0 18px;
  background:color-mix(in srgb,var(--bg) 88%,transparent);
  backdrop-filter:saturate(160%) blur(12px);
  border-bottom:1px solid var(--border);
}
#topbar .brand{display:flex;align-items:center;gap:9px;font-weight:650;font-size:14.5px;letter-spacing:.2px}
#topbar .brand .dot{width:9px;height:9px;border-radius:3px;background:linear-gradient(135deg,#4f8ef7,#8b5cf6)}
#topbar .spacer{flex:1}
#menuBtn{
  display:none;align-items:center;justify-content:center;
  width:34px;height:34px;border-radius:8px;border:1px solid var(--border);
  background:var(--bg-soft);color:var(--text);cursor:pointer;font-size:15px;
}
#themeBtn{
  display:inline-flex;align-items:center;gap:7px;
  height:34px;padding:0 12px;border-radius:9px;cursor:pointer;
  border:1px solid var(--border);background:var(--bg-soft);color:var(--text-dim);
  font:inherit;font-size:13px;transition:.15s;
}
#themeBtn:hover{color:var(--text);border-color:var(--accent);background:var(--accent-soft)}
#themeBtn svg{width:15px;height:15px;flex:none}
html[data-theme="light"] .ico-sun{display:none}
html[data-theme="dark"] .ico-moon{display:none}
#menuBtn svg,#toTop svg{width:17px;height:17px}
#progress{position:fixed;top:0;left:0;height:2.5px;width:0;z-index:70;
  background:linear-gradient(90deg,#4f8ef7,#8b5cf6);transition:width .08s linear}

/* ---------- 侧边栏 ---------- */
#sidebar{
  position:fixed;top:var(--top-h);bottom:0;left:0;width:var(--sb-w);z-index:50;
  display:flex;flex-direction:column;
  background:var(--bg-soft);border-right:1px solid var(--border);
}
.sb-search{padding:14px 14px 8px}
#sbFilter{
  width:100%;height:34px;padding:0 11px;font:inherit;font-size:13px;
  color:var(--text);background:var(--bg-elev);
  border:1px solid var(--border);border-radius:9px;outline:none;
}
#sbFilter:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
#sbFilter::placeholder{color:var(--text-faint)}
#srResults{flex:1;overflow-y:auto;padding:4px 10px 40px;scrollbar-width:thin}
#srResults::-webkit-scrollbar{width:8px}
#srResults::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px;border:2px solid var(--bg-soft)}
.sr-hit{
  display:block;padding:8px 10px;margin:2px 0;border-radius:8px;
  text-decoration:none;color:var(--text-dim);font-size:12.5px;line-height:1.55;
}
.sr-hit:hover{background:var(--bg-elev);color:var(--text)}
.sr-sec{display:block;font-size:11px;font-weight:600;color:var(--text-faint);margin-bottom:2px}
.sr-hit mark{background:var(--accent-soft);color:var(--accent);border-radius:3px;padding:0 1px}
.sr-empty{padding:14px 10px;font-size:12.5px;color:var(--text-faint);line-height:1.6}
.cp{cursor:pointer}
.cp:hover{background:var(--accent-soft)}
.cp-done{background:var(--accent-soft);box-shadow:0 0 0 2px var(--accent-soft)}
.flash{animation:flash 1.8s ease-out}
@keyframes flash{0%{background:var(--accent-soft)}100%{background:transparent}}
#tocList{flex:1;overflow-y:auto;padding:4px 10px 40px;scrollbar-width:thin}
#tocList::-webkit-scrollbar{width:8px}
#tocList::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px;border:2px solid var(--bg-soft)}
.toc-group{margin:1px 0}
.toc-h2{
  display:flex;align-items:center;gap:6px;
  padding:7px 9px;border-radius:8px;cursor:pointer;
  font-size:13.5px;font-weight:600;color:var(--text-dim);line-height:1.45;
}
.toc-h2:hover{background:var(--bg-elev);color:var(--text);text-decoration:none}
.toc-h2 > span:last-child{
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
}
.toc-h2 .chev{
  flex:none;width:14px;text-align:center;font-size:9px;color:var(--text-faint);
  transition:transform .16s;
}
.toc-group.open .toc-h2 .chev{transform:rotate(90deg)}
.toc-group.active > .toc-h2{color:var(--accent);background:var(--accent-soft)}
.toc-sub{display:none;margin:2px 0 6px 15px;padding-left:9px;border-left:1px solid var(--border-soft)}
.toc-group.open .toc-sub{display:block}
.toc-h3{
  display:block;padding:4.5px 8px;border-radius:6px;
  font-size:12.8px;color:var(--text-faint);line-height:1.5;
}
.toc-h3:hover{color:var(--text);background:var(--bg-elev);text-decoration:none}
.toc-h3.active{color:var(--accent);background:var(--accent-soft);font-weight:600}
.hidden{display:none !important}

/* ---------- 正文 ---------- */
main{
  margin-left:var(--sb-w);padding:calc(var(--top-h) + 40px) 40px 120px;
}
#content{max-width:920px;margin:0 auto}
.hero{margin-bottom:34px}
.hero h1{
  margin:0 0 10px;font-size:34px;line-height:1.25;letter-spacing:-.4px;font-weight:750;
}
.hero .sub{color:var(--text-dim);font-size:15px;margin:0}
.hero .meta{
  display:flex;flex-wrap:wrap;gap:8px;margin-top:18px;
}
.hero .meta span{
  font-size:12px;padding:4px 11px;border-radius:999px;
  background:var(--bg-soft);border:1px solid var(--border);color:var(--text-dim);
}

h1,h2,h3,h4{scroll-margin-top:calc(var(--top-h) + 18px)}
h2{
  margin:56px 0 18px;padding-top:14px;font-size:25px;line-height:1.35;font-weight:700;
  letter-spacing:-.2px;border-top:1px solid var(--border-soft);
}
h3{margin:34px 0 12px;font-size:18.5px;font-weight:650;line-height:1.45}
h2 .hlink,h3 .hlink{
  margin-left:8px;color:var(--border);font-weight:400;font-size:.8em;
  opacity:0;transition:.15s;text-decoration:none;
}
h2:hover .hlink,h3:hover .hlink{opacity:1}
h2 .hlink:hover,h3 .hlink:hover{color:var(--accent)}
p{margin:12px 0}
strong{font-weight:650;color:var(--text)}
em{font-style:italic}
hr{border:0;border-top:1px solid var(--border);margin:34px 0}
ul,ol{margin:12px 0;padding-left:24px}
li{margin:6px 0}
li::marker{color:var(--text-faint)}
ul ul,ol ol,ul ol,ol ul{margin:5px 0}

/* 行内代码 */
code{
  font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Consolas,"Cascadia Code",monospace;
  font-size:.875em;padding:.16em .38em;border-radius:5px;
  background:var(--code-bg);border:1px solid var(--border-soft);color:#c0392b;
}
html[data-theme="dark"] code{color:#ff9c8a}
h2 code,h3 code{font-size:.86em}
a code{color:inherit}

/* 代码块 */
.codeblock{
  margin:18px 0;border:1px solid var(--border);border-radius:11px;overflow:hidden;
  background:var(--code-bg);box-shadow:var(--shadow);
}
.cb-head{
  display:flex;align-items:center;justify-content:space-between;
  height:33px;padding:0 8px 0 13px;background:var(--code-head);
  border-bottom:1px solid var(--border-soft);
}
.cb-lang{font-size:11.5px;font-weight:600;letter-spacing:.5px;color:var(--text-faint);text-transform:uppercase}
.cb-copy{
  font:inherit;font-size:11.5px;padding:3px 10px;border-radius:6px;cursor:pointer;
  color:var(--text-faint);background:transparent;border:1px solid transparent;transition:.14s;
}
.cb-copy:hover{color:var(--text);border-color:var(--border);background:var(--bg-elev)}
.cb-copy.done{color:#16a34a;border-color:#16a34a}
.codeblock pre{
  margin:0;padding:14px 16px;overflow-x:auto;
  font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Consolas,"Cascadia Code",monospace;
  font-size:13px;line-height:1.72;tab-size:4;
}
.codeblock pre code{
  padding:0;background:none;border:0;color:var(--text);font-size:inherit;
}
.t-kw{color:var(--t-kw)} .t-str{color:var(--t-str)} .t-com{color:var(--t-com);font-style:italic}
.t-num{color:var(--t-num)} .t-fn{color:var(--t-fn)} .t-biu{color:var(--t-biu)}
.t-dec{color:var(--t-dec)} .t-flag{color:var(--t-flag)} .t-var{color:var(--t-var)}
.t-key{color:var(--t-fn)}

/* 引用块 → 提示条 */
blockquote{
  margin:18px 0;padding:14px 18px;border-radius:10px;
  background:var(--quote-bg);border-left:3px solid var(--quote-bar);
  color:var(--text);font-size:14.8px;
}
blockquote > :first-child{margin-top:0}
blockquote > :last-child{margin-bottom:0}
blockquote p{margin:9px 0}
blockquote strong{color:var(--text)}
blockquote ul,blockquote ol{margin:8px 0}
blockquote .codeblock{margin:12px 0;box-shadow:none}

/* 表格 */
.table-wrap{
  margin:18px 0;overflow-x:auto;border:1px solid var(--border);border-radius:10px;
  background:var(--bg-elev);
}
table{border-collapse:collapse;width:100%;font-size:14.2px}
th,td{padding:9px 13px;border-bottom:1px solid var(--border-soft);vertical-align:top}
thead th{
  background:var(--bg-soft);font-weight:650;font-size:13.4px;color:var(--text);
  white-space:nowrap;position:sticky;top:0;
}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:var(--bg-soft)}
td code{white-space:nowrap}

#toTop{
  position:fixed;right:24px;bottom:24px;width:40px;height:40px;z-index:55;
  display:flex;align-items:center;justify-content:center;
  border-radius:11px;border:1px solid var(--border);background:var(--bg-elev);
  color:var(--text-dim);cursor:pointer;font-size:15px;box-shadow:var(--shadow);
  opacity:0;pointer-events:none;transition:.2s;
}
#toTop.show{opacity:1;pointer-events:auto}
#toTop:hover{color:var(--accent);border-color:var(--accent)}

#mask{display:none}

/* ---------- 响应式 ---------- */
@media (max-width:1080px){
  :root{--sb-w:270px}
  main{padding-left:28px;padding-right:28px}
}
@media (max-width:860px){
  #menuBtn{display:inline-flex}
  #sidebar{transform:translateX(-100%);transition:transform .22s ease;box-shadow:var(--shadow)}
  body.nav-open #sidebar{transform:none}
  body.nav-open #mask{
    display:block;position:fixed;inset:var(--top-h) 0 0 0;z-index:45;
    background:rgba(0,0,0,.35);
  }
  main{margin-left:0;padding:calc(var(--top-h) + 26px) 18px 100px}
  .hero h1{font-size:27px}
  h2{font-size:21.5px;margin-top:42px}
  h3{font-size:17px}
  .codeblock pre{font-size:12.4px}
  table{font-size:13.4px}
}
@media print{
  #topbar,#sidebar,#toTop,#progress,#mask{display:none !important}
  main{margin:0;padding:0}
  .codeblock{box-shadow:none;break-inside:avoid}
  h2{break-after:avoid}
}
</style>
</head>
<body>
<div id="progress"></div>

<header id="topbar">
  <button id="menuBtn" aria-label="打开目录">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
  </button>
  <div class="brand"><span class="dot"></span>@@TITLE@@</div>
  <div class="spacer"></div>
  <button id="themeBtn" type="button" aria-label="切换深浅色">
    <svg class="ico-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 14.6A8.6 8.6 0 0 1 9.4 3.5a8.6 8.6 0 1 0 11.1 11.1Z"/></svg>
    <svg class="ico-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.4v2.2M12 19.4v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.4 12h2.2M19.4 12h2.2M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6"/></svg>
    <span id="themeText">深色</span>
  </button>
</header>

<nav id="sidebar" aria-label="目录">
  <div class="sb-search">
    <input id="sbFilter" type="search" placeholder="搜正文 / 筛章节…" autocomplete="off">
  </div>
  <div id="srResults" hidden></div>
  <div id="tocList">
@@TOC@@
  </div>
</nav>
<div id="mask"></div>

<main>
  <article id="content">
    <div class="hero">
      <h1>@@TITLE@@</h1>
      <p class="sub">@@SUBTITLE@@</p>
      <div class="meta">
        <span>@@COURSE_META@@</span>
        <span>基于 Python 3.13</span>
        <span>PyCharm + uv</span>
        <span>所有数字均为实跑</span>
      </div>
    </div>
@@BODY@@
  </article>
</main>

<button id="toTop" aria-label="回到顶部">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/></svg>
</button>

<script>
(function(){
  "use strict";
  var root = document.documentElement;
  var THEME_KEY = "py-handbook-theme";
  var themeBtn = document.getElementById("themeBtn");
  var themeText = document.getElementById("themeText");

  function paintTheme(t){
    root.setAttribute("data-theme", t);
    themeText.textContent = t === "dark" ? "浅色" : "深色";
  }
  var saved = null;
  try { saved = localStorage.getItem(THEME_KEY); } catch(e){}
  var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  paintTheme(saved || (prefersDark ? "dark" : "light"));

  themeBtn.addEventListener("click", function(){
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    paintTheme(next);
    try { localStorage.setItem(THEME_KEY, next); } catch(e){}
  });

  /* ---- 侧边栏折叠 ---- */
  document.querySelectorAll(".toc-group").forEach(function(g){
    var head = g.querySelector(".toc-h2");
    head.addEventListener("click", function(ev){
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
      if (g.classList.contains("open") && ev.target.classList.contains("chev")) {
        ev.preventDefault();
        g.classList.remove("open");
        return;
      }
      g.classList.add("open");
    });
  });

  /* ---- 滚动进度 + 当前章节 ---- */
  var links = Array.prototype.slice.call(document.querySelectorAll("#tocList a"));
  var byId = {};
  links.forEach(function(a){ byId[a.getAttribute("href").slice(1)] = a; });
  var heads = Array.prototype.slice.call(document.querySelectorAll("#content h2[id], #content h3[id]"));
  var progress = document.getElementById("progress");
  var toTop = document.getElementById("toTop");
  var current = null;

  function sync(){
    var y = window.scrollY;
    var h = document.documentElement.scrollHeight - window.innerHeight;
    progress.style.width = (h > 0 ? Math.min(100, y / h * 100) : 0) + "%";
    toTop.classList.toggle("show", y > 600);

    var probe = y + 110, found = null;
    for (var i = 0; i < heads.length; i++){
      if (heads[i].offsetTop <= probe) found = heads[i]; else break;
    }
    if (!found && heads.length) found = heads[0];
    if (found === current) return;
    current = found;

    links.forEach(function(a){ a.classList.remove("active"); });
    document.querySelectorAll(".toc-group").forEach(function(g){ g.classList.remove("active"); });
    if (!found) return;

    var link = byId[found.id];
    if (!link) return;
    link.classList.add("active");
    var group = link.closest(".toc-group");
    if (group){
      group.classList.add("open");
      group.classList.add("active");
      var box = document.getElementById("tocList");
      var br = box.getBoundingClientRect();
      var lr = link.getBoundingClientRect();
      if (lr.top < br.top + 8){
        box.scrollTop -= (br.top + 8) - lr.top;
      } else if (lr.bottom > br.bottom - 8){
        box.scrollTop += lr.bottom - (br.bottom - 8);
      }
    }
  }
  var ticking = false;
  window.addEventListener("scroll", function(){
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function(){ sync(); ticking = false; });
  }, {passive:true});
  window.addEventListener("resize", sync);
  sync();

  /* ---- 全文搜索（输入即搜正文，清空回到目录） ---- */
  var filter = document.getElementById("sbFilter");
  var tocList = document.getElementById("tocList");
  var srBox = document.getElementById("srResults");
  var srIndex = null;

  function srEsc(s){
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function srBuild(){
    if (srIndex) return srIndex;
    srIndex = [];
    var blocks = document.querySelectorAll("#content h2, #content h3, #content h4, #content p, #content li, #content td, #content pre");
    var sec = "开头";
    for (var i = 0; i < blocks.length; i++){
      var el = blocks[i], tag = el.tagName;
      if (tag === "H2" || tag === "H3") sec = (el.textContent || "").replace(/#\\s*$/, "").trim();
      if (tag === "LI" && el.querySelector("p")) continue;      // 避免容器重复收录
      if (tag === "TD" && el.querySelector("p")) continue;
      if (!el.id) el.id = "sr" + i;
      var raw = el;
      if (el.querySelector && el.querySelector(".hlink")) {
        raw = el.cloneNode(true);              // 标题里的「#」锚点不算正文
        raw.querySelectorAll(".hlink").forEach(function(x){ x.remove(); });
      }
      var t = (raw.textContent || "").replace(/\\s+/g, " ").trim();
      if (t.length < 10) continue;
      srIndex.push({ id: el.id, text: t, lower: t.toLowerCase(), sec: sec, tag: tag });
    }
    return srIndex;
  }

  function srRender(q){
    var idx = srBuild(), lq = q.toLowerCase();
    var head = [], body = [], code = [];
    for (var i = 0; i < idx.length && head.length + body.length + code.length < 60; i++){
      var it = idx[i], pos = it.lower.indexOf(lq);
      if (pos === -1) continue;
      var t = it.text;
      var a = Math.max(0, pos - 26), b = Math.min(t.length, pos + q.length + 48);
      var frag = (a > 0 ? "…" : "") + srEsc(t.slice(a, pos))
               + "<mark>" + srEsc(t.slice(pos, pos + q.length)) + "</mark>"
               + srEsc(t.slice(pos + q.length, b)) + (b < t.length ? "…" : "");
      var item = { id: it.id, frag: frag, sec: it.sec, isHead: it.tag === "H2" || it.tag === "H3" || it.tag === "H4" };
      if (it.tag === "PRE") code.push(item);
      else if (it.tag === "H2" || it.tag === "H3" || it.tag === "H4") head.push(item);
      else body.push(item);
    }
    var all = head.concat(body, code), out = [];
    for (var k = 0; k < all.length; k++){
      var o = all[k];
      var sameSec = (k > 0 && all[k - 1].sec === o.sec) || o.isHead;
      out.push('<a class="sr-hit" href="#' + o.id + '">'
             + (sameSec ? "" : '<span class="sr-sec">' + srEsc(o.sec) + "</span>")
             + o.frag + "</a>");
    }
    if (!out.length){
      srBox.innerHTML = '<div class="sr-empty">没有匹配「' + srEsc(q) + '」。<br>试试更短的关键词，或清空后按目录找。</div>';
      return;
    }
    srBox.innerHTML = out.join("");
  }

  filter.addEventListener("input", function(){
    var q = filter.value.trim();
    if (!q){
      srBox.hidden = true;
      srBox.innerHTML = "";
      tocList.style.display = "";
      return;
    }
    tocList.style.display = "none";
    srBox.hidden = false;
    srRender(q);
  });

  srBox.addEventListener("click", function(ev){
    var a = ev.target.closest ? ev.target.closest("a.sr-hit") : null;
    if (!a) return;
    var el = document.getElementById(a.getAttribute("href").slice(1));
    if (!el) return;
    ev.preventDefault();
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.classList.remove("flash");
    void el.offsetWidth;
    el.classList.add("flash");
    if (window.innerWidth <= 860) document.body.classList.remove("nav-open");
  });

  document.addEventListener("keydown", function(e){
    if (e.key === "Escape" && !filter.value){
      srBox.hidden = true; tocList.style.display = "";
    }
  });

  /* ---- 复制代码 ---- */
  document.querySelectorAll(".cb-copy").forEach(function(btn){
    btn.addEventListener("click", function(){
      var code = btn.closest(".codeblock").querySelector("code");
      var text = code.innerText;
      var done = function(){
        btn.textContent = "已复制";
        btn.classList.add("done");
        setTimeout(function(){ btn.textContent = "复制"; btn.classList.remove("done"); }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(text).then(done, function(){});
      } else {
        var ta = document.createElement("textarea");
        ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); done(); } catch(e){}
        document.body.removeChild(ta);
      }
    });
  });

  /* ---- 附录 B：命令行点一下复制 ---- */
  (function(){
    var h = document.getElementById("appb");
    if (!h) return;
    var codes = [], el = h.nextElementSibling;
    while (el && el.tagName !== "H2"){
      if (el.querySelectorAll) Array.prototype.push.apply(codes, el.querySelectorAll("code"));
      el = el.nextElementSibling;
    }
    codes.forEach(function(c){
      if (c.closest("pre")) return;          // 代码块有自己的复制按钮
      c.classList.add("cp");
      c.title = "点击复制";
      c.addEventListener("click", function(){
        var ok = function(){
          c.classList.add("cp-done");
          setTimeout(function(){ c.classList.remove("cp-done"); }, 900);
        };
        if (navigator.clipboard && navigator.clipboard.writeText){
          navigator.clipboard.writeText(c.textContent).then(ok, function(){});
        } else {
          var ta = document.createElement("textarea");
          ta.value = c.textContent; ta.style.position = "fixed"; ta.style.opacity = "0";
          document.body.appendChild(ta); ta.select();
          try { document.execCommand("copy"); ok(); } catch(e){}
          document.body.removeChild(ta);
        }
      });
    });
  })();

  /* ---- 移动端抽屉 ---- */
  var menuBtn = document.getElementById("menuBtn");
  var mask = document.getElementById("mask");
  function closeNav(){ document.body.classList.remove("nav-open"); }
  menuBtn.addEventListener("click", function(){ document.body.classList.toggle("nav-open"); });
  mask.addEventListener("click", closeNav);
  document.querySelectorAll("#tocList a").forEach(function(a){
    a.addEventListener("click", function(){ if (window.innerWidth <= 860) closeNav(); });
  });
  document.addEventListener("keydown", function(e){ if (e.key === "Escape") closeNav(); });

  /* ---- 回顶 ---- */
  toTop.addEventListener("click", function(){ window.scrollTo({top:0, behavior:"smooth"}); });

  /* ---- 图表/宽表在窄屏可横滑 ---- */
  document.querySelectorAll(".table-wrap").forEach(function(w){
    w.setAttribute("tabindex", "0");
  });
})();
</script>
</body>
</html>
"""


def build_toc(toc: list[tuple[int, str, str]]) -> str:
    groups: list[dict] = []
    for level, hid, text in toc:
        if level == 2:
            groups.append({"id": hid, "text": text, "kids": []})
        elif level == 3 and groups:
            groups[-1]["kids"].append((hid, text))

    parts = []
    for idx, g in enumerate(groups):
        open_cls = " open" if idx == 0 else ""
        parts.append(f'<div class="toc-group{open_cls}">')
        parts.append(f'<a class="toc-h2" href="#{g["id"]}"><span class="chev">▶</span>'
                     f'<span>{esc(g["text"])}</span></a>')
        if g["kids"]:
            parts.append('<div class="toc-sub">')
            for hid, text in g["kids"]:
                parts.append(f'<a class="toc-h3" href="#{hid}">{esc(text)}</a>')
            parts.append("</div>")
        parts.append("</div>")
    return "\n".join(parts)


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    lines = preprocess(text)

    b = Builder()
    b.run(lines)

    body = "\n".join(b.blocks)

    # 课数与附录数也从 md 里数出来，避免再出现「加了课但头图还写着 8 课」
    n_lesson = len(re.findall(r"^## 第 \d+ 课", text, re.M))
    n_app = len(re.findall(r"^## 附录 [A-Z]", text, re.M))
    course_meta = f"{n_lesson} 课 + {n_app} 附录"

    out = (
        PAGE.replace("@@TITLE@@", TITLE)
        .replace("@@SUBTITLE@@", SUBTITLE)
        .replace("@@COURSE_META@@", course_meta)
        .replace("@@TOC@@", build_toc(b.toc))
        .replace("@@BODY@@", body)
    )
    OUT.write_text(out, encoding="utf-8")

    h2 = sum(1 for lv, _, _ in b.toc if lv == 2)
    h3 = sum(1 for lv, _, _ in b.toc if lv == 3)
    print(f"生成 {OUT.name}: {len(out) / 1024:.0f} KB, h2={h2}, h3={h3}, "
          f"代码块={out.count('class=\"codeblock\"')}")


if __name__ == "__main__":
    main()
