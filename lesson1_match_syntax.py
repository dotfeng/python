"""第 1 课 1.3 配套：模式的语法检查发生在编译期，不在 ast 阶段。

    python lesson1_match_syntax.py

每个用例都过两遍：ast.parse() 建语法树（全过），compile() 真编译（该报的才报）。
PEP 634 的语义检查在编译器里，用 ast 做静态检查会全部漏掉——这一点很实用，
比如你写个 lint 脚本想拦 case 顺序错误，用 ast 是拦不到的。
"""

import ast
import sys

CASES = {
    "单元素括号 case (x):": "def f(v):\n    match v:\n        case (x):\n            return x\n",
    "捕获在前 unreachable": "def f(v):\n    match v:\n        case x:\n            return 1\n        case 1:\n            return 2\n",
    "重复捕获名 case [x, x]": "def f(v):\n    match v:\n        case [x, x]:\n            return x\n",
    "映射重复键": "def f(v):\n    match v:\n        case {'a': 1, 'a': 2}:\n            return 1\n",
    "两个星号 case [*a, *b]": "def f(v):\n    match v:\n        case [*a, *b]:\n            return 1\n",
    "or 绑定不一致": "def f(v):\n    match v:\n        case [x] | [x, y]:\n            return 1\n",
    "裸名字放进 or": "def f(v):\n    match v:\n        case 1 | LIMIT:\n            return 1\n",
    "负数字面量": "def f(v):\n    match v:\n        case -1:\n            return 'neg'\n        case 1.5:\n            return 'float'\n",
    "as 绑定整体": "def f(v):\n    match v:\n        case [1, *rest] as whole:\n            return whole, rest\n",
    "位置+关键字混用": "def f(v):\n    match v:\n        case Point(0, y=1):\n            return 1\n",
}

print(f"Python {sys.version.split()[0]}")
for name, src in CASES.items():
    ast_ok = True
    try:
        ast.parse(src)
    except SyntaxError:
        ast_ok = False
    try:
        compile(src, "<probe>", "exec")
        verdict = "OK 可编译"
    except SyntaxError as e:
        verdict = f"SyntaxError: {e.msg}"
    print(f"{name:<24} ast={'过' if ast_ok else '失败'}  compile → {verdict}")


# 绑定泄漏：分支里的名字在函数作用域里可见（Kotlin 的 val 不会）
def scope(v):
    match v:
        case [a, b]:
            pass
    return a, b


print("\n分支外可见:", scope([1, 2]))

# 守卫只在该分支「形状已匹配」之后才求值
order = []


def guard(v):
    match v:
        case [x, y] if (order.append((x, y)) or True):
            return "guard-true"
        case _:
            return "fallthrough"


print(guard([1, 2]), "→ 形状匹配，守卫求值过", order)
print(guard("ab"), "→ 不是序列，守卫根本没跑", order)
