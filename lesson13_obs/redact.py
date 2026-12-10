"""13.8 日志里的敏感信息：Filter 脱敏为什么经常失效。

核心问题：脱敏有「三个时机」，选错了就会漏。
    时机 1：改 record.msg（日志模板）
    时机 2：logger 调用处（用 f-string 已经把值拼进去了）
    时机 3：Formatter 拿到最终字符串之后

用 %s 惰性参数时，值在 record.args 里，不在 record.msg 里 ——
只改 msg 的 Filter 完全碰不到那个值，最终 format 时它还会被拼回去。

跑法： python redact.py
"""
from __future__ import annotations

import io
import logging
import re
import sys

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 74}\n{title}\n{'=' * 74}")


RULES = [
    (re.compile(r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key)=([^\s,;]+)"), r"\1=***"),
    (re.compile(r"\b1[3-9]\d{9}\b"), "1**********"),
    (re.compile(r"\b\d{17}[\dXx]\b"), "*****************"),
]


def redact(text: str) -> tuple[str, int]:
    hits = 0
    for pat, repl in RULES:
        text, n = pat.subn(repl, text)
        hits += n
    return text, hits


# ---------------------------------------------------------------- 时机 1
class MsgOnlyFilter(logging.Filter):
    """只改 record.msg —— 网上抄到的大多数写法长这样。"""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg, n = redact(str(record.msg))
        if n:
            record.redacted = n
        return True


# ---------------------------------------------------------------- 时机 3
class RedactingFormatter(logging.Formatter):
    """在最终字符串上脱敏 —— 不管业务用 f-string 还是 %s 都不会漏。"""

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))[0]


def run_case(label: str, setup, emit) -> None:
    buf = io.StringIO()
    lg = logging.getLogger(label)
    lg.handlers = []
    lg.propagate = False
    lg.setLevel(logging.INFO)
    h = logging.StreamHandler(buf)
    setup(h, lg)
    lg.addHandler(h)          # 第一版漏了这行：日志一条都没输出，于是「有没有泄漏」全判成「没漏」
    emit(lg)
    out = buf.getvalue().strip()
    leaked = any(s in out for s in ("hunter2", "13812345678", "110101199003071234"))
    empty = "  (没有输出!)" if not out else ""
    print(f"  {label:<34}{'漏了 ✗' if leaked else '已脱敏 ✓' if out else '空 ✗':<10}{out}{empty}")


def demo() -> None:
    section("同样两条日志，四种配置的结果")

    print("  原始数据：password=hunter2  token=abc123  手机 13812345678  身份证 110101199003071234\n")

    def no_redact(h, lg):
        h.setFormatter(logging.Formatter("%(message)s"))

    def msg_only(h, lg):
        h.setFormatter(logging.Formatter("%(message)s"))
        lg.addFilter(MsgOnlyFilter())

    def fmt_only(h, lg):
        h.setFormatter(RedactingFormatter("%(message)s"))

    def both(h, lg):
        h.setFormatter(RedactingFormatter("%(message)s"))
        lg.addFilter(MsgOnlyFilter())

    cases = [
        ("1) 完全不脱敏", no_redact),
        ("2) 只改 msg（Filter）", msg_only),
        ("3) 只改最终串（Formatter）", fmt_only),
        ("4) Filter + Formatter 都做", both),
    ]
    for label, setup in cases:
        # 写法 A：f-string，值已经在 msg 里
        run_case(f"{label}｜f-string", setup,
                 lambda lg: lg.info(f"login password=hunter2 user 13812345678 id 110101199003071234"))

    print()
    for label, setup in cases:
        # 写法 B：%s 惰性，值在 args 里
        run_case(f"{label}｜%s 惰性", setup,
                 lambda lg: lg.info("login %s user %s id %s",
                                    "password=hunter2 token=abc123", "13812345678",
                                    "110101199003071234"))

    print("\n  读这张表：")
    print("  · 第 2 行 f-string 那一格是「已脱敏」——因为值确实在 msg 里，Filter 改得到。")
    print("  · 第 2 行 %s 那一格是「漏了」——Filter 改的是 'login %s user %s id %s'，")
    print("    而 hunter2 / 手机号 / 身份证都在 record.args 里，format 时又被拼了回去。")
    print("  · 只有把脱敏放到 Formatter（拿到最终字符串之后）才两种写法都安全。")
    print("  → 这条决定了架构：脱敏不能放在「写日志的地方」，必须放在「输出管道上」。")
    print("    因为写日志的地方有成百上千个，你保证不了每个都不犯错。")


def demo_args_surgery() -> None:
    section("如果非要在 Filter 里做：得把 args 也过一遍")
    buf = io.StringIO()

    class ArgsFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            # 只在有 args 时处理 args。顺手处理 msg 会踩另一个坑：
            # 模板 "login %s token=%s" 里的 token=%s 会被规则替换成 token=***，
            # 占位符少了一个，而 args 还是 2 个 → format 时抛 "not all arguments converted"，
            # 结果不是脱敏失败，是整条日志变成 "--- Logging error ---"。
            if record.args:
                if isinstance(record.args, tuple):
                    record.args = tuple(redact(str(a))[0] for a in record.args)
                elif isinstance(record.args, dict):
                    record.args = {k: redact(str(v))[0] for k, v in record.args.items()}
            else:
                record.msg = redact(str(record.msg))[0]
            return True

    lg = logging.getLogger("args")
    lg.handlers = [logging.StreamHandler(buf)]
    lg.handlers[0].setFormatter(logging.Formatter("%(message)s"))
    lg.propagate = False
    lg.setLevel(logging.INFO)
    lg.addFilter(ArgsFilter())

    lg.info("login %s token=%s", "password=hunter2", "tok-9f2e")
    lg.info("login %(cred)s", {"cred": "password=hunter2"})
    print(f"  {buf.getvalue().strip().replace(chr(10), ' | ')}")
    print("  → password=hunter2 打码了（key 和 value 在同一个 arg 里）。")
    print("  → 但 token=tok-9f2e 里 tok-9f2e 是**明文**：因为 `token=` 在模板里、值在 args 里，")
    print("    正则看到的只有裸值 'tok-9f2e'，既没有 key 也不像密码，认不出来。")
    print("    Formatter 方案没这个问题——它拿到的是拼好的整串 'token=tok-9f2e'。")
    print("  → 还有：args 里的对象被 str() 了，原本 int/Decimal 的字段变字符串，结构化日志的字段类型会坏。")
    print("    所以结论还是那条：脱敏放 Formatter（或结构化日志的 processor），别放 Filter。")


def demo_false_positive() -> None:
    section("脱敏的另一个坑：规则放宽一点就开始误伤")
    # 窄规则：要求 key 后面紧跟 =（\b 让 password_reset 的 _ 断开，避免误伤）
    narrow = [(re.compile(r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key)=([^\s,;]+)"), r"\1=***")]
    # 宽规则：允许 key 后面还带后缀（password_reset、token_ttl 都算）—— 这才是常见的"保险起见"
    loose = [(re.compile(r"(?i)(password|passwd|pwd|token|secret|api[_-]?key)\w*[=:]\s*\S+"), r"\1=***")]

    samples = [
        "order=o-1 amount=199.5 token=abc123",
        "password_reset=true user=u-9",          # 是「是否重置密码」这个开关，不是密码
        "tokenizer=bert-base",                    # 分词器名，不是 token
        "secret_santa=on",                        # 圣诞活动开关
        "api_key=sk-live-9f2e",                   # 这个真的该打
    ]

    def apply(rules, s):
        for pat, repl in rules:
            s = pat.sub(repl, s)
        return s

    print(f"  {'原文':<36}{'窄规则':<38}{'宽规则'}")
    for s in samples:
        print(f"  {s:<36}{apply(narrow, s):<38}{apply(loose, s)}")
    print("\n  → 窄规则漏掉的只有「值本身没有 key 前缀」的情况（下面 demo_args_surgery 里就有）。")
    print("  → 宽规则把 password_reset / tokenizer / secret_santa 全打码了，")
    print("    这些恰恰是排障时最想看的字段。误伤比漏打码更难发现——日志看起来「正常」，只是没信息了。")
    print("  实践：字段名白名单 + 值格式校验（比如 18 位才当身份证），别指望一条万能正则。")


if __name__ == "__main__":
    demo()
    demo_args_surgery()
    demo_false_positive()
    print("\n完成。")
