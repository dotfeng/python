# Python 学习讲义

### 写给 Kotlin 开发者的十三课体系

---

> **这份讲义是谁的**
>
> 读者已有 Kotlin 工程经验，熟悉类型系统、构建工具、协程、依赖注入，初步了解 Python 语法。  
> 因此本讲义**不讲"什么是变量""什么是循环"**，所有内容都从「Python 与 Kotlin 的心智模型差异」切入。
>
> **怎么用这份讲义**
>
> - 从头读：按第 1 → 13 课顺序，每课后面有练习，做完再进下一课
> - 当参考书：直接看「零、一页纸速查表」和「附录 C 踩坑清单」
> - 想跑代码：看「附录 B 代码索引」，每个路径都是可执行的
>
> **关于验证**
>
> 讲义里所有标注了具体数字的输出，都是在本机实际运行得到的，不是示意。当前环境装不了的部分（PyInstaller 打包、真实 Redis/Tempo 等服务、PyTorch）在正文中标注了「未实测」或「按源码给出」，并说明了原因；第 7 课业务层与 HTTP 层均已实跑（`lesson7_api` 下 `python -m pytest -q` 9 passed）。
>
> **环境基准**：Windows + Python 3.13 + PyCharm + uv。16 核 CPU。

---

<a id="toc"></a>

## 目录

**正文**

|     课    | 主题                | 核心问题                             |
| :------: | ----------------- | -------------------------------- |
| [1](#l1) | [环境搭建与语法迁移](#l1)  | 如何把 Kotlin 的思维切换成 Python 的       |
| [2](#l2) | [函数是一等公民](#l2)    | 闭包、装饰器、生成器为什么是同一件事的三个面           |
| [3](#l3) | [面向对象与类型系统](#l3)  | 没有 private、没有 interface，怎么写出可靠的类 |
| [4](#l4) | [工程化](#l4)        | 怎么把"跑起来就行"变成"改不坏"                |
| [5](#l5) | [并发](#l5)         | GIL 到底限制了什么，三张牌怎么打               |
| [6](#l6) | [标准库实战](#l6)      | 不装任何第三方库能做出什么                    |
| [7](#l7) | [FastAPI 后端](#l7) | 分层、校验、依赖注入的 Python 版             |
| [8](#l8) | [爬虫与本地脚本](#l8)    | 抓挂了怎么办，而不是怎么抓到                   |
| [9](#l9) | [大语言模型](#l9)      | token、采样、RAG、工具调用、流式              |
| [10](#l10) | [微调与本地部署](#l10)  | 先算账再写代码：LoRA、量化、吞吐            |
| [11](#l11) | [数据层](#l11)      | 换真库时怎么**证明**业务代码一行没改            |
| [12](#l12) | [缓存与队列](#l12)    | 缓存不解决并发，队列不解决速度——它们改的是「谁在等」     |
| [13](#l13) | [日志与追踪](#l13)    | 一条请求的痕迹怎么串起来：trace_id 放哪、放错了会怎样      |

**附录**

- [零、一页纸速查表](#cheat) —— 语法对照、标准库索引、命令速查
- [附录 A　练习总表与批改记录](#appa) —— 65 道练习的**卡点提示 + 全部参考答案** + 第 1 课逐行批改
- [附录 B　代码索引](#appb) —— 12 个可运行项目的路径与运行方式
- [附录 C　踩坑清单](#appc) —— 按严重程度排序的 91 个坑
- [附录 D　继续学习路线](#appd) —— 十三课之后往哪走，按「能立刻用上」排序
- [附录 E　Kotlin 完整对照](#appe) —— 并发、集合、DI、构建、测试、可见性六张表
- [附录 F　常用内置库](#appf) —— 按场景分 9 组，**每组 3~5 个可运行示例** + 实测输出
- [附录 G　常用第三方库](#appg) —— 选型矩阵 + 实测版本 + **每库 2~3 个场景代码** + 什么时候**别**用

---

<a id="cheat"></a>

## 零、一页纸速查表

### 0.1 Kotlin → Python 语法总表

| Kotlin                  | Python                                | 必须记住的差异                            |
| ----------------------- | ------------------------------------- | ---------------------------------- |
| `val x = 1`             | `x = 1`                               | 没有 `val`，常量靠全大写命名                  |
| `val s: String`         | `s: str`                              | 注解**不强制**，靠 mypy 检查                |
| `"Hi $name"`            | `f"Hi {name}"`                        | f-string 可放表达式：`f"{x*2:.2f}"`      |
| `listOf(1,2)`           | `(1, 2)`                              | tuple 不可变                          |
| `mutableListOf()`       | `[1, 2]`                              | list 可变                            |
| `mapOf("a" to 1)`       | `{"a": 1}`                            | dict 保插入顺序（3.7+）                   |
| `setOf(1,2)`            | `{1, 2}`                              | **空集必须 `set()`**，`{}` 是空 dict      |
| `when (x) { ... }`      | `match x: case ...`                   | 见 1.3，**不能做值比较**                   |
| `fun f(a: Int = 1)`     | `def f(a=1):`                         | 返回类型写 `-> int`                     |
| `data class User(...)`  | `@dataclass(frozen=True, slots=True)` | 必须 frozen 才等价                      |
| `p.copy(x = 1)`         | `replace(p, x=1)`                     | 模块级函数                              |
| `toString()`            | `__str__` / `__repr__`                | 两个用途，都要写                           |
| `equals` / `hashCode`   | `__eq__` / `__hash__`                 | 定义 `__eq__` 会让 `__hash__` 变 `None` |
| `operator fun plus`     | `__add__`                             | 都是语言级                              |
| `interface`             | `Protocol`（结构化）/ `ABC`（名义）            | Protocol 不用 implements             |
| `private val`           | `_x`（约定）/ `__x`（名称改写）                 | **没有真正的 private**                  |
| `val x get() = ...`     | `@property`                           | 可后加，不破坏调用方                         |
| `init { require(...) }` | `__post_init__`                       | 只在 dataclass 里                     |
| 构造器重载                   | `@classmethod` 工厂                     | 不支持重载                              |
| `suspend fun`           | `async def`                           | 见第 5 课                             |
| `Dispatchers.Default`   | **无对应物**                              | asyncio 是单线程                       |
| `Sequence<T>`           | 生成器                                   | 生成器**只能消费一次**                      |

### 0.2 语义差异：五条必须内化的规则

1. **赋值只绑定名字，不复制对象。** `b = a` 之后 `b is a` 为真，改一个全改。
2. **乘法只复制引用。** `[[0]] * 3` 是三个指向同一个 list 的引用。
3. **缩进即作用域。** 4 个空格，不用 Tab，不写分号。
4. **任何对象都能判真假。** `None / False / 0 / "" / [] / {} / set() / ()` 全为假，所以写 `if x:` 而不是 `if len(x) > 0:`。
5. **类型注解对解释器透明。** 不接 mypy / pyright，等于没有类型。

### 0.3 按任务查标准库

| 要做什么     | 用什么                                      | 备注                             |
| -------- | ---------------------------------------- | ------------------------------ |
| 路径操作     | `pathlib.Path`                           | 忘掉 `os.path`                   |
| 计数 / 分组  | `collections.Counter` / `defaultdict`    | 别手写 `if in / else`             |
| 双端队列     | `collections.deque`                      | `popleft()` 是 O(1)             |
| 排序取字段    | `operator.itemgetter`                    | 比 lambda 快且短                   |
| 固定部分参数   | `functools.partial`                      |                                |
| 缓存纯函数    | `functools.cache`                        | 一行换指数级加速                       |
| 正则       | `re.compile` + `(?P<name>...)`           | 命名分组 + `groupdict()`           |
| 时间       | `datetime` + `zoneinfo`                  | 不再需要 pytz                      |
| 时区安全     | 一律 aware datetime                        | naive 和 aware 不能比较             |
| JSON     | `json` + `ensure_ascii=False`            | 中文不转义                          |
| CSV      | `csv` 模块                                 | 别手写 `",".join`                 |
| 日志       | `logging` → stderr                       | 数据走 stdout                     |
| 命令行      | `argparse`                               | `choices` 自动校验                 |
| 平均值 / 分位 | `statistics.mean` / `quantiles`          |                                |
| 中文宽度对齐   | `unicodedata.east_asian_width`           | `len()` 数的是字符不是列               |
| 组合迭代     | `itertools.islice` / `chain` / `groupby` |                                |
| 并发 I/O   | `concurrent.futures.ThreadPoolExecutor`  |                                |
| 并发 CPU   | `ProcessPoolExecutor`                    | 必须 `if __name__ == "__main__"` |
| 异步       | `asyncio` + `TaskGroup`                  | 不要混阻塞调用                        |

### 0.4 三件套命令

```bash
uv init myproj && cd myproj
uv add requests                    # 运行时依赖
uv add --dev pytest mypy ruff      # 开发依赖
uv run python -m myproj            # 永远从项目根用 -m 运行
uv run ruff check --fix .          # 风格 + 未使用变量 + import 排序
uv run ruff format .               # 格式化
uv run mypy src                    # 类型检查（strict）
uv run pytest -q                   # 测试
```

---

### 0.5 并发选型：看任务特征，不看性能口号

| 任务特征 | 选什么 | 一句话理由 |
| --- | --- | --- |
| 等网络 / 磁盘，且库是 async 的 | `asyncio` + `TaskGroup` | 单线程无切换成本，几千并发也撑得住 |
| 等网络 / 磁盘，但库是同步的 | `ThreadPoolExecutor` | 别为了"异步"去改一个能跑的库；GIL 在 I/O 时会释放 |
| 纯 CPU 计算（解析、压缩、矩阵） | `ProcessPoolExecutor` | 线程在 CPU 密集下无效甚至更慢，实测见第 5 课 |
| 只有几十毫秒的小任务 | 干脆串行 | 池的启动与调度开销可能比任务本身还大 |
| 要限制外部资源（DB 连接、带宽） | `asyncio.Semaphore` | 不是限流器，是并发闸门 |
| 要控制 QPS（对外部站点） | 全局 `RateLimiter` | 别写成每线程 sleep，实际 QPS = 线程数 ÷ delay |

**判断顺序**：先问"卡在等还是卡在算"，再问"库支持 async 吗"，最后才问"并发多少"。反过来问的都在给未来埋坑。

### 0.6 异常策略：四选一，不要和稀泥

| 情形 | 做法 | 反例 |
| --- | --- | --- |
| 参数非法、调用方用错 | 直接 `raise ValueError`，不兜 | 返回 `None` 让错误漂到远处 |
| 底层异常要换成语义异常 | `raise DomainError(...) from e` | 丢掉 `from`，根因被埋在噪音里 |
| 可预期的失败（文件不存在、404、超时） | `try/except` **具体类型** + 就地处理 | `except Exception: pass` |
| 进程边界（HTTP handler、CLI 入口） | 兜住 + 结构化日志 + 转状态码/退出码 | 把 traceback 原样吐给用户 |
| 拿不准要不要兜 | **不兜** | 提前兜住等于掩盖 bug |

EAFP 是 Python 的默认姿势：`try: d[k] except KeyError` 比 `if k in d` 更符合习惯，但**只在真的可能失败时用**，别拿异常当流程控制。

### 0.7 容器选型：选对了，一半的性能问题不会发生

| 需求 | 用什么 | 别用什么 | 代价 |
| --- | --- | --- | --- |
| 有序、尾部增删 | `list` | — | 头部插入是 O(n) |
| 两端都要增删 | `collections.deque` | `list.insert(0, x)` | `deque` 随机访问慢 |
| 去重 + 成员判断 | `set` / `frozenset` | `x in list` | 不可哈希的元素进不去 |
| 计数 | `collections.Counter` | `d.get(k, 0) + 1` | — |
| 分组 | `defaultdict(list)` | `setdefault` 链式调用 | 访问不存在的键会创建它 |
| 取最大/最小 N 个 | `heapq.nlargest` | `sorted(x)[-n:]` | 全排序是 O(n log n) |
| 固定字段的记录 | `@dataclass` / `NamedTuple` | 裸 `tuple` 解包 | 属性访问比下标慢一点 |
| 有序且要按插入序淘汰 | `OrderedDict` | `dict`（3.7+ 保序但不淘汰） | — |

"用什么"这一列背下来，"别用什么"这一列才是省时间的部分。

### 0.8 数据层：按代价从大到小排查

| 症状 | 先查什么 | 实测数量级（第 11 课） |
| --- | --- | --- |
| 批量写入慢 | **事务粒度**：是不是每条都 commit | 逐条 34 648ms vs 批量 24ms = **1425x** |
| 列表接口慢 | **SQL 条数**：`before_cursor_execute` 钩子数一遍 | 201 条 vs `selectinload` 2 条 |
| 本地测不出来、上线就炸 | **RTT 折算**，别只看本地耗时 | 本地只差 6.0x，按 0.5ms RTT 差 100x |
| 改数据层牵一发动全身 | 有没有**仓储协议** | 8 个文件 diff 一致才算边界画对 |
| 上线报 `no such column` | **迁移落后**一版就够炸 | 0001 上跑 ORM 立刻 OperationalError |
| 想用 async 提速 | 数据库和业务进程**是否同机** | 同机 1.09x **更慢**；跨机才该上 |
| 一对多查询选哪个 | `selectinload` 默认，一对多别用 `joinedload` | 1 条 SQL 反而比 2 条慢（笛卡尔积） |

### 0.9 缓存与队列：先分清「改的是什么」

| 症状 | 先查什么 | 实测数量级（第 12 课） |
| --- | --- | --- |
| 命中率低、回源多 | 命中率 + 缓存空值有没有存 | 冷 38.2ms vs 热 0.52ms = **73x**（不含 RTT） |
| 数据库被同一个查询打爆 | 热点 key 过期处的**单飞锁** | 回源 **50 次 → 1 次** |
| 缓存和库对不上 | 双写顺序 + TTL 兜底 | 两种顺序都能脏，延迟双删才干净 |
| 限流被绕过 | 窗口算法（交界处） | 固定窗口在边界放行 **2 倍**（5 → 10） |
| 队列任务重复执行 | 幂等键是否在任务**开头**抢占 | 投 3 次执行 1 次 |
| 以为加了队列就变快 | 消费侧 worker 数 × 单任务耗时 | 投递 0.148ms vs 消费 65ms/个 |

### 0.10 日志与追踪：先问「串得起来吗」

| 症状 | 先查什么 | 实测数量级（第 13 课） |
| --- | --- | --- |
| 并发下 trace_id 乱串 | `threading.local` 还是 `ContextVar` | local 正确 **1/100**，ContextVar 100/100 |
| 下游日志全是 `-` | 是不是走了线程池 | `run_in_executor` 不带 context，要 `copy_context().run()` |
| 日志文件每行成双 | 挂了几个 handler + `propagate` | 2 个 handler 就 2 次 |
| 改了 format 不生效 | `basicConfig` 是不是第二次调 | handler 数 1→1，第二次静默忽略 |
| 日志解析不出来 | 是不是 `key=value` | 1 条含 `=` 的 message 就切错 |
| 请求延迟里含日志时间 | 同步写慢设备 | 2.65ms/条 → 入队 11.9µs（**93~217x**） |
| 敏感信息泄漏 | 脱敏放 Filter 还是 Formatter | Filter 在 `%s` 写法下**完全失效** |
| 采样后 trace 是半棵树 | 有没有 `ParentBased` | 头采样必须父子一致 |
| span 太碎、开销大 | 有没有给纯函数包 span | 3µs/span：给 DB 加可以，给纯函数加不值 |

<a id="l1"></a>

## 第 1 课　环境搭建与语法迁移


> **学完能做到**：① 在 PyCharm 里用 uv 建环境、跑通 `python -m pkg`，并说清 `python file.py` 为什么导不进同级包；② 看到 `case LIMIT` 能立刻指出这是捕获模式而非比较；③ 看到 `b = a` 改一个两个都变时，不再惊讶。

### 1.1 工具链

Python 的坑有一半在环境搭建上，一次性解决：

```bash
# 安装 uv（比 pip + venv 快一个数量级）
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

uv python install 3.13
uv init py-learn
cd py-learn
uv add --dev ruff
uv run main.py
```

**关键差异**：Python 不像 JVM 有统一的构建系统。`pyproject.toml` 是 `build.gradle.kts`，`uv run` 是 `./gradlew run`，`uv.lock` 是 `gradle.lockfile`（必须进 Git）。

### 1.2 三个必须切换的心智模型

**① 类型是运行时标签，不是编译期契约。**

Kotlin 编译期拦住 `String` 当 `Int`；Python 等到运行时才抛 `TypeError`。`x: int = 1` 只是注解，解释器不检查。你得到的不是"没有类型"，而是"类型检查的时机变成了可选"。

**② 缩进即作用域。** 没有 `{}`，没有分号。

**③ 变量是名字，绑定到对象上。**

```python
a = [1, 2]
b = a            # b 和 a 指向同一个 list
b.append(3)
print(a)         # [1, 2, 3]
```

### 1.3 `match` 不是 `when`（本课唯一的认知陷阱）

`case` 后面跟的是**模式（pattern）**，裸名字是**捕获模式**——"匹配任何东西并绑定到这个名字"，不是"和这个变量的值比较"。

```python
LIMIT = 90

def check(v):
    match v:
        case 0:      return "zero"
        case LIMIT:  return "hit"      # ✗ 这是捕获，不是比较
    return "miss"

check(5)   # → 'hit'，5 被"命中"了
check(90)  # → 'hit'
```

实测还会遇到更直接的报错（捕获模式放中间时）：

```
SyntaxError: name capture 'LIMIT' makes remaining patterns unreachable
```

根源只有一句话：**`case` 后面是模式（pattern），不是表达式**。模式里没有"引用外部变量"这种语法，裸名字的唯一含义就是"绑定"。

#### 六种模式，一条 `match` 认全

六种模式各来一个，`lesson1_match.py` 里的 `describe` 就是这段：

```python
def describe(v):
    match v:
        case (0, 0):                     # ① 字面量模式：逐元素 ==
            return "原点"
        case (x, 0):                     # ② 捕获 + 结构：x 绑第一个元素
            return f"x 轴上，x={x}"
        case [a, b, *rest]:              # ③ 序列模式 + 星号
            return f"序列 a={a} b={b} rest={rest}"
        case {"name": n}:                # ④ 映射模式
            return f"名字是 {n}"
        case Point(x=0, y=y):            # ⑤ 类模式
            return f"y 轴上的点，y={y}"
        case code:                       # ⑥ 捕获模式：兜底 + 绑定
            return f"没认出来：{code!r}"
```

实测（`python lesson1_match.py`）：

```
(0, 0)                       → 原点
(5, 0)                       → x 轴上，x=5
(5, 6)                       → 序列 a=5 b=6 rest=[]
[1, 2, 3]                    → 序列 a=1 b=2 rest=[3]
{'name': 'Ada', 'age': 3}    → 名字是 Ada
Point(x=0, y=7)              → y 轴上的点，y=7
hello                        → 没认出来：'hello'
42                           → 没认出来：42
```

八行输出里藏着六个必须知道的行为。

**① 字面量模式用 `==`，不是 `is`。** 于是 `(0, 0.0)` 命中 `case (0, 0)`，`True` 命中 `case 1`：

```
lit((0, 0.0))     → 原点           ← 0 == 0.0
lit_scalar(True)  → 命中字面量 1    ← True == 1，bool 是 int 子类
lit_scalar('1')   → 命中字符串 '1'
```

Kotlin 的 `1 ->` 也是 `equals`，这点一致；但 `True == 1` 是 Python 独有的坑——匹配 int 之前先想清楚 bool 走哪支。

**② `(x, 0)` 里的 `x` 是新绑定，不是拿外面同名变量比较。** 想比较只能上守卫：

```python
x = 999
match (7, 0):
    case (x, 0):                  # x 被重绑成 7，和外面的 999 毫无关系
        print(x)                  # 7
```

```
cap((7,0), 999)  → 命中 (x,0)，x 现在 = 7，外层原来是 999
cap_wrong_way((7,0), 8) → 第一个元素是 7，不是 8
```

正确写法是 `case (got, 0) if got == expected:`。守护条件（`if`）是唯一能做"比较外部值"的地方，也是唯一能做范围判断的地方——`case x if 0 <= x < 60:`，因为 Python 没有 `in 0..59` 这种范围模式。

**③ 序列模式只吃 `Sequence`，`str` / `bytes` / 迭代器都不算。** 这对协议解析是好事：字符串不会被当成"字符序列"误拆。

```
seq([1, 2, 3, 4]) → a=1 b=2 其余=[3, 4]
seq((1, 2, 3, 4)) → a=1 b=2 其余=[3, 4]   ← tuple 走同一套模式
seq(range(3))     → a=0 b=1 其余=[2]
seq_probe('ab')   → 不是序列模式能吃的类型: str
seq_probe(iter([1,2])) → 不是序列模式能吃的类型: list_iterator
```

注意 `(0,0)` 和 `[0,0]` 是**同一个模式**：序列模式不区分 list 和 tuple，所以 `case (0, 0)` 也能命中 `[0, 0]`。Kotlin 里 `Pair` 和 `List` 是两个类型，这里不是。另外 `*rest` 只能出现一个，且绑出来的一定是 `list`（哪怕源是 tuple）。

**④ 映射模式是子集匹配：多键无所谓，少键就不中。**

```
mp({'type':'ping','ts':1})       → 心跳（没取任何值）  ← 多余的键完全不管
mp({'type':'move','x':1})        → 未知类型 move，剩余键 ['x']  ← 少了 y 就落到下一支
mp({'type':'jump','h':9})        → 未知类型 jump，剩余键 ['h']
mp({})                           → 空 dict            ← case {} 匹配任何 dict
mp(SimpleNamespace(type='ping')) → 根本不是 mapping    ← 属性对象不算，必须 Mapping
```

`case {}` 是"任意 dict"，`**rest` 抓剩下的键。这就是 `match` 啃 JSON 的全部本钱——Kotlin 里得写 `map["x"] as? Int ?: return`。

**⑤ 类模式 = `isinstance` + `getattr`，不调 `__init__`，但属性访问的副作用照跑。**

```
cls_kw(Point(0,7))            → 在 y 轴上, y=7
cls_pos(Point(0,7))           → 位置模式：y=7        ← dataclass 自动生成 __match_args__
cls_pos_only(NoMatchArgs(0,7))→ TypeError: NoMatchArgs() accepts 0 positional sub-patterns (2 given)
cls_missing_attr(Half())      → 是 Half，但缺属性 → 这个分支算匹配
cls_type_only(True)           → bool 分支            ← isinstance，bool 是 int 子类
类模式匹配 Counted → __post_init__ 调用次数 +1（构造时算的，match 一次都没调）
cls_prop(HasProp(0))          → 命中 x==0   └ property getter 被调用 1 次
```

三件事：

- **位置模式 `Point(0, y)` 需要 `__match_args__`**，没有就 `TypeError`——不是"不匹配"，是直接抛异常。`@dataclass` 自动生成，普通类得手写 `__match_args__ = ("x", "y")`。
- **关键字模式 `Point(x=0)` 不需要 `__match_args__`**，走 `getattr`。属性不存在时 `AttributeError` 被吃掉，当作"不匹配"静默落到下一支——所以属性名写错不会报错，只会永远匹配不上。
- **属性若是 `@property` 就真的执行。** 喂给 `match` 的类最好是纯 dataclass，别在属性里做 IO 或加锁。

**⑥ 裸名字是兜底捕获，带点号的才是比较。** 这就是开头 `LIMIT` 陷阱的正解：

```
bare(5)      → 裸 LIMIT → 捕获模式，v=5 被绑上了
bare(90)     → 裸 LIMIT → 捕获模式，v=90 被绑上了
dotted(90)   → 点号 LIMIT → 值模式，真的在比较 90
dotted(5)    → 不匹配
dotted(Color.RED) → 枚举成员也是值模式
```

`case ns.LIMIT` / `case Color.RED` 叫**值模式**：先求值再 `==`。所以"和常量比较"要么写 `case 模块.常量`，要么直接用枚举——这也是 Python 里 `Enum` 比 `Int` 常量好使的一个具体理由。另外 `case _:` 和 `case code:` 的唯一区别是 `_` 不绑定变量（通配模式），想留证据就用名字。

补充一个容易被括号骗到的：**`case (x):` 不是单元素元组模式**，括号只是括号，它等价于 `case x:`，捕获一切。要单元素必须写 `(x,)` 或 `[x]`：

```
f(42)    → capture everything -> 42
g((9,))  → single -> 9
g(9)     → no
```

#### `match` 真正赢的地方：消息路由

它不替代 `when`，它替代"一长串 `isinstance` + `.get()` + 类型转换"。消息分派是主场：

```python
def dispatch(raw: dict) -> str:
    match raw:
        case {"kind": "text", "text": str() as t} if t.strip():
            return f"渲染文本：{t.strip()[:20]}"
        case {"kind": "text"}:
            return "空/空白消息，丢弃"
        case {"kind": "image", "w": int(w), "h": int(h)} if w * h > 4_000_000:
            return f"图片过大 {w}x{h}，拒绝"
        case {"kind": "image", "url": str() as u}:
            return f"下载图片 {u}"
        case {"kind": kind, **rest}:
            return f"未知 kind={kind}，payload={rest}"
        case _:
            return "不是 dict，协议错误"
```

```
{'kind': 'text', 'text': '  hello  '}       → 渲染文本：hello
{'kind': 'text', 'text': '   '}             → 空/空白消息，丢弃
{'kind': 'image', 'w': 8000, 'h': 6000}     → 图片过大 8000x6000，拒绝
{'kind': 'image', 'url': 'https://x/a.png'} → 下载图片 https://x/a.png
{'kind': 'voice', 'dur': 3}                 → 未知 kind=voice，payload={'dur': 3}
not a dict                                  → 不是 dict，协议错误
```

同样逻辑用 `if/elif` 写要 6 个 `isinstance`、十几个 `.get`、两处 `str` 校验，而且**校验和取值是分开的两步**；`match` 把"形状对不对"和"把值取出来"合成一件事，取出来的值天然是校验过的类型。

但顺序会咬人：`{"kind": "text"}` 只检查键存在，一旦放到第一支前面，第一支永远进不去。**自上而下短路和 `when` 一样，区别是模式匹配的范围更宽，宽模式容易吃掉后面的分支——具体的写前面。**

#### 性能：别为了快用它

六个字符串分支，20 万次、三轮取最小值：

```
match      命中第 4 分支 0.073 µs/次 (x1.15)   未命中 0.080 µs/次 (x1.26)
if/elif    命中第 4 分支 0.063 µs/次 (x1.00)   未命中 0.071 µs/次 (x1.12)
dict.get   命中第 4 分支 0.052 µs/次 (x0.83)   未命中 0.051 µs/次 (x0.80)
```

`match` 和 `if/elif` 打平（略慢 5~15%，多的是模式匹配框架的开销），纯查表快 20%。它省的是行数，不是 CPU。**单纯分派用 dict，需要结构解构才上 match。**

#### 编译期就挡得住的五类错误

模式的合法性检查在**编译期**（`compile()` 阶段；`ast.parse` 拦不住，所以拿 ast 做检查会漏），报错信息相当直接（`lesson1_match_syntax.py` 逐条复现）：

| 错误写法 | 报错 |
| --- | --- |
| `case x:` 后面还有分支 | `name capture 'x' makes remaining patterns unreachable` |
| `case [x, x]:` | `multiple assignments to name 'x' in pattern` |
| `case {"a": 1, "a": 2}:` | `mapping pattern checks duplicate key ('a')` |
| `case [*a, *b]:` | `multiple starred names in sequence pattern` |
| `case [x] \| [x, y]:` | `alternative patterns bind different names` |

后四条的本质是同一件事：**一个名字在同一模式里被绑两次，或者两条备选路径绑了不同的名字集合**。编译器能挡这些，但挡不住"模式写太宽把后面吃掉"——那得靠你自己按"具体→宽泛"排。

顺带一个能直接用在工作里的结论：如果你写 lint 想拦这类错误，`ast.parse` 一条都拦不到（`lesson1_match_syntax.py` 里 10 条用例 ast 全过），必须走 `compile()`。语法树只管形状，模式语义在编译器里。

#### 和 `when` 的逐项对照

| 能力          | Kotlin `when`     | Python `match`               |
| ----------- | ----------------- | ---------------------------- |
| 字面值相等       | `1 -> ...`        | `case 1:` ✓                  |
| 与常量/变量比较    | `LIMIT -> ...`    | ✗ 退化为捕获模式                    |
| 范围匹配        | `in 0..59 -> ...` | ✗ 无范围模式                      |
| 类型判断 + 智能转换 | `is Foo -> ...`   | `case Foo():` 无智能转换          |
| 多值合并        | `1, 2 -> ...`     | `case 1 \| 2:` ✓             |
| 条件守卫        | 分支外 `if`          | `case x if cond:`（唯一能做条件的方式） |
| 结构解构        | `val (a, b) =`    | 序列/映射模式，比 Kotlin 强           |
| 穷尽性检查       | 编译器强制             | 无                            |

> **结论：顺序判断和范围判断用 `if/elif`；`match` 的正确用途是结构化数据（JSON、AST、命令解析），不是替代 `when`。**

### 1.4 四个容器与切片

```python
nums = [3, 1, 4, 1, 5]
nums.sort()                  # 原地改，返回 None
sorted(nums)                 # 返回新 list

t = (1, 2, 3)                # tuple：不可变，可作 dict 的 key
d = {"a": 1, "b": 2}
d.get("c", 0)                # 取不到给默认值

nums[1:3]     # [1, 4]     start 含，end 不含
nums[::-1]    # 反转
nums[::2]     # 步长 2
"python"[1:4] # 'yth'      字符串也是序列
```

**命名规律：原地操作返回 `None`**（`append` / `sort` / `update`），返回新对象的带过去分词（`sorted` / `reversed`）。

**切片越界不报错**，会自动截断——与 Kotlin `subList` 的明显差异。

**解包**（Kotlin 没有直接对应）：

```python
a, b = b, a                    # 交换
first, *rest = [1, 2, 3]       # first=1, rest=[2,3]
for k, v in d.items():         # 遍历 map
    print(k, v)
```

### 1.5 真值规则

```python
None, False, 0, 0.0, "", [], {}, set(), ()
```

以上**全部为假**。所以：

```python
if x:              # 而非 if len(x) > 0:
if x is None:      # 而非 if not x:  ← 空列表会被误判
```

### 1.6 循环

```python
for i in range(3):            # 0 1 2，range 是惰性序列
for i, v in enumerate(lst):   # 带下标
for a, b in zip(xs, ys):      # 并行遍历，长度取短
for x in lst:
    if x < 0: break
else:
    print("没被 break 打断")   # for-else 替代 flag 变量
```

### 1.7 默认参数陷阱

```python
def add(item, box=[]):     # ✗ 默认值只在定义时求值一次，跨调用累积
    box.append(item)
    return box

def add(item, box=None):   # ✓
    box = [] if box is None else box
```

### 1.8 共享可变对象：`[[0]] * 3`

```python
grid = [[0] * 1] * 3
grid[0].append(1)
print(grid)   # [[0, 1], [0, 1], [0, 1]]
```

`[[0]] * 3` 复制的是**同一个内层 list 对象的引用**三次。正确写法 `[[0] for _ in range(3)]`。

这和 `b = a` 是同一个问题：**Python 的赋值和乘法都只复制引用。**

### 1.9 练习

1. 写 `word_count(text: str) -> dict[str, int]`，统计词频并按次数降序返回。
2. 把 Kotlin 的 `when` 改写成 `match`：给定分数返回等级 A/B/C/D，并说明 `match` 与 `when` 在「范围匹配」上的能力差异。
3. 解释为什么 `grid = [[0] * 1] * 3; grid[0].append(1)` 得到 `[[0,1],[0,1],[0,1]]`。

> 第 1 课的作业批改见 [附录 A.3](#appa3)——那是全套讲义里最长的一段批改，包含 3 个真实缺陷和 1 个理解偏差。

---

<a id="l2"></a>

## 第 2 课　函数是一等公民


> **学完能做到**：① 写出保留 `__name__` 的装饰器，还能给带参函数套一层；② 用生成器处理 1 GB 文件不 OOM；③ 一眼看出 `[lambda: i for i in range(3)]` 全是 2，并说出 Kotlin 为什么没这问题。

### 2.1 参数模型：比分节号更强

```python
def create_user(name, age=18, *, email, tags=None):
    return {"name": name, "age": age, "email": email, "tags": tags or []}

create_user("Tom", email="tom@example.com")            # ✓
create_user("Ann", 30, email="a@x.com", tags=["vip"])  # ✓
create_user("Ann", email="a@x.com", "vip")             # ✗ SyntaxError
```

`*` 后面是**仅关键字参数**，强制调用方写参数名，避免"两个 String 传反了"。库的公共 API 几乎都这么写。

反过来还有**仅位置参数** `/`：

```python
def only_positional(a, b, /, c):
    return a + b + c

only_positional(1, 2, c=3)      # ✓
only_positional(a=1, b=2, c=3)  # TypeError
```

### 2.2 没有重载——这条要记牢

```python
def parse(v): return f"第一个版本 {v}"
def parse(v): return f"第二个版本 {v}"

parse(1)   # '第二个版本 1'  ← 第一个版本直接消失
```

同名函数就是**重新赋值**。需要"多态入参"的三条路：

1. `@functools.singledispatch`（按第一个参数类型分派）
2. 函数体内做类型判断分支
3. **写两个不同名的函数（Python 更推崇这个）**

### 2.3 函数是对象

```python
op = max
op.__name__                          # 'max'

handlers = {"max": max, "sorted": sorted}   # 函数进字典，替代 when 分派
handlers["max"]([5, 2])                      # 5

def twice(fn, x):
    return fn(fn(x))
twice(lambda n: n * 2, 3)            # 12
```

**与 Kotlin 的关键差别**：Kotlin 的函数类型是接口 `(Int) -> Int`，你传的是函数引用；Python 里函数就是普通对象，能挂属性、进 dict、动态替换。**装饰器在 Python 里是语言级语法糖，在 Kotlin 里只能靠注解 + 框架实现。**

### 2.4 闭包与 `nonlocal`

```python
def make_counter():
    count = 0
    def inc():
        nonlocal count      # 没有这句，count += 1 会 UnboundLocalError
        count += 1
        return count
    return inc

c = make_counter()
c(), c(), c()               # 1 2 3
```

**为什么必须 `nonlocal`**：Python 判断名字是局部还是外层，只看**赋值语句出现在哪**，不看执行顺序。函数体里出现 `count += 1`，`count` 就被判定为局部变量，于是"读取未定义局部变量"直接报错。

Kotlin 的闭包捕获是隐式的、可变捕获；Python 需要显式声明。

### 2.5 延迟绑定：本课唯一的真坑

```python
fs = [lambda: i for i in range(3)]
[f() for f in fs]              # [2, 2, 2]  ← 不是 [0, 1, 2]

fs = [lambda i=i: i for i in range(3)]
[f() for f in fs]              # [0, 1, 2]  ← 用默认值把值"焊死"
```

原因：**for 循环复用同一个变量 `i`**，三个 lambda 捕获的是同一个 cell 的**引用**，循环结束时 `i = 2`。

```kotlin
// Kotlin 从来没这问题：
(0..2).map { i -> { i } }.map { it() }   // [0, 1, 2]
```

因为 Kotlin 的 lambda 参数每次迭代是**新的不可变绑定**。**Python 的循环变量是共享可变的。**

这个差异在写回调、事件注册、多线程任务时最容易踩。

### 2.6 装饰器

```python
@timed
def slow_sum(n): ...
# 完全等价于
def slow_sum(n): ...
slow_sum = timed(slow_sum)
```

**装饰器就是"接收函数、返回函数"的普通函数**，`@` 只是赋值语法糖。

```python
def timed(fn):
    @functools.wraps(fn)            # 保留 __name__ / __doc__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"[timed] {fn.__name__} 耗时 {(time.perf_counter()-start)*1000:.2f}ms")
    return wrapper
```


`*args, **kwargs` 的真正价值：**wrapper 不关心被装饰函数长什么样**，任何签名都能套。这是 Kotlin 注解处理器做不到的——Kotlin 想实现"给任意函数加计时"，得引 AOP 框架或写 KSP 生成代码。

**带参数的装饰器 = 三层结构：**

```python
def retry(times=3):              # 第 1 层：收装饰器参数
    def deco(fn):                # 第 2 层：收函数
        @functools.wraps(fn)
        def wrapper(*a, **kw):   # 第 3 层：收调用参数
            for i in range(1, times + 1):
                try:
                    return fn(*a, **kw)
                except Exception:
                    if i == times:
                        raise
        return wrapper
    return deco
```

> **规律：看到 `@xxx(...)` 带括号，就必须再嵌一层。**

**执行时机**：装饰器在**函数定义时**执行一次，不是每次调用。所以装饰器里的 `print` 会在 import 时输出。

### 2.7 `functools.cache`：性价比最高的一个特性

```python
@functools.cache          # 3.9+，等价 lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

fib(80)   # 23416728348467685，瞬间返回
```

给纯函数加一行，指数级变线性。**但只对可哈希参数有效，且缓存永不释放**——长期运行的服务用 `lru_cache(maxsize=N)`。

### 2.8 生成器：可暂停的函数

```python
def countdown(n):
    while n > 0:
        yield n          # 暂停在这里
        n -= 1

list(countdown(3))       # [3, 2, 1]
```

调用它不执行任何代码，只返回一个迭代器；每次 `next()` 跑到下一个 `yield` 就挂起，局部变量全部保留。

**特性一：惰性，能表示无限序列**

```python
def infinite():
    i = 0
    while True:
        yield i
        i += 1

list(islice(infinite(), 5))      # [0, 1, 2, 3, 4]
```

**特性二：只能消费一次**

```python
gen = (x * x for x in range(5))
sum(gen)     # 30
sum(gen)     # 0   ← 已经流干了
```

> 这是与 Kotlin `Sequence` 最大的区别：Kotlin 的 `sequence {}` 由协程实现，可反复迭代；Python 生成器是**一次性迭代器**。要复用先 `list()` 落地。
>
>

**特性三：内存恒定（实测）**

```
big_list = [i for i in range(300_000)]   → 2,601,560 字节
big_gen  = (i for i in range(300_000))   →       192 字节
```

差 1 万倍以上。**读大文件、处理大日志、流式管道，一律用生成器。**

```python
def read_lines(lines):
    for line in lines:
        yield line.rstrip()

def non_empty(lines):
    for line in lines:
        if line:                 # 空字符串为假
            yield line

list(non_empty(read_lines(["hello\n", "\n", "world\n"])))
# ['hello', 'world']
```

"生成器套生成器"是 Python 处理数据的标准范式，等价于 Kotlin 的 `asSequence().map{}.filter{}`，但**不用手动 `.asSequence()`**——生成器天生惰性。

`yield from other_gen` 等价于 `for x in other_gen: yield x`，用于委托子生成器。

### 2.9 工具箱

```python
from operator import itemgetter
sorted(rows, key=itemgetter("score"), reverse=True)   # 比 lambda 快

from functools import partial
add10 = partial(lambda a, b: a + b, 10)
add10(5)      # 15

any(x > 3 for x in [1, 2, 4])          # True，短路
all(x > 0 for x in [1, 2, -1])         # False
zip([1, 2], ["a", "b"], strict=True)   # 长度不等直接 ValueError，3.10+
```

`strict=True` 建议默认加上——静默截断是比崩溃更难查的 bug。

### 2.10 练习

1. 写 `@count_calls` 装饰器，统计函数被调用次数并挂在 `fn.calls`，要求 `__name__` 不变。
2. 用生成器实现 `take(n, it)` 和 `chunked(it, size)`，要求任何时刻内存只占 O(size)，并说明为什么不能先 `list(it)`。
3. 解释 `[lambda: i for i in range(3)]` 与 `[lambda i=i: i for i in range(3)]` 的差异，再说明 Kotlin 为什么没这个坑。

> **本课要带走的一句话**：Python 的函数不只是"可调用的代码块"，而是可以传递、包装、暂停、记忆的**普通对象**——装饰器和生成器都是这个事实的直接推论，不是两个独立特性。

---

<a id="l3"></a>

## 第 3 课　面向对象与类型系统


> **学完能做到**：① 用 frozen dataclass 建模值对象，`__eq__` / `__hash__` 不手写也对；② 给自定义类补 3 个 dunder，让它能进 `len()` / `for` / `in` / `print`；③ 面对一个接口需求，能判断该用 `Protocol` 还是 `ABC`。

### 3.1 `__init__` 不是构造器

```python
class Account:
    bank = "ICBC"                       # 类属性，所有实例共享

    def __init__(self, owner: str, balance: float = 0.0):
        self.owner = owner              # 实例属性，运行时挂上去
        self.balance = balance

a1 = Account("Tom", 100)
a1.__dict__      # {'owner': 'Tom', 'balance': 100}
```

两个关键认知：

1. **对象创建分两步**：`__new__` 分配内存，`__init__` 填属性。所以 `__init__` 里 `return` 值是非法的。
2. **实例属性是动态字典**。默认带 `__dict__`，可以在任何地方 `obj.new_field = 1` 凭空加字段。想禁止用 `__slots__` 或 `@dataclass(slots=True)`。

**可变类属性是经典事故：**

```python
class BadCart:
    items = []           # 所有实例共用这一个 list

BadCart().items.append("苹果")
BadCart().items      # ['苹果']  ← 换一个实例也是它
```

**容器类型的类属性一律不要写。**

### 3.2 没有 private，只有约定

```python
class Vault:
    def __init__(self):
        self._owner = "Tom"        # 单下划线：别碰（纯约定）
        self.__secret = "1234"     # 双下划线：名称改写

v = Vault()
v.__dict__            # {'_owner': 'Tom', '_Vault__secret': '1234'}
v._Vault__secret      # '1234'  ← 照样能读
```

双下划线不是访问控制，而是**名称改写（name mangling）**：`__secret` 在类体内被编译成 `_Vault__secret`。真实用途是**避免子类意外覆盖**，不是保密。

**Python 的封装是三重约定**：`_x` 表示内部、`__x` 表示防覆盖、真正的隔离靠**模块边界和 API 文档**。

### 3.3 dunder：让对象接入语言

`__xxx__` 不是"特殊 API"，而是**运算符和内置函数的实现钩子**。`len(x)` 就是 `x.__len__()`，`a + b` 就是 `a.__add__(b)`。

```python
class Money:
    def __repr__(self):                  # 给开发者，精确、可重建
        return f"Money({self.amount!r}, {self.currency!r})"

    def __str__(self):                   # 给用户
        return f"{self.amount:.2f} {self.currency}"

    def __eq__(self, other):
        if not isinstance(other, Money):
            return NotImplemented        # 注意：不是 False
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self):
        return hash((self.amount, self.currency))

    def __add__(self, other):
        if self.currency != other.currency:
            raise ValueError("币种不同不能相加")
        return Money(self.amount + other.amount, self.currency)
```

实测输出：

```
repr: Money(10, 'CNY')
str : 10.00 CNY
相加: 15.00 CNY | 相等: True | 小于: True
可哈希: 1
```

**三个必知的坑：**

**① 定义了 `__eq__`，`__hash__` 会变成 `None`**

```
定义 __eq__ 后 __hash__ 变为: None
```

因为可变对象一旦进 `set` 就被改，哈希会失效。想进 `set` / 当 dict 键必须手写 `__hash__`，或用 `@dataclass(frozen=True)` 自动生成。

**② `__repr__` 不是可选项。** PyCharm 调试器面板、`print(list)`、日志里看到的全是 `__repr__`。不写就是 `<Money object at 0x7f...>`，等于放弃调试能力。

**③ 比较只需要一个方向。** 写 `__lt__` 后加 `@functools.total_ordering`，其余自动推导。

**让对象"长得像内置类型"：**

```python
class Playlist:
    def __len__(self):            return len(self._songs)
    def __iter__(self):           return iter(self._songs)
    def __contains__(self, item): return item in self._songs
    def __getitem__(self, i):     return self._songs[i]

len(pl), list(pl), "b" in pl, pl[1:]
# 3, ['a','b','c'], True, ['b','c']
```

实现这四个，就白送了 `len()`、`for`、`in`、切片、`reversed()`、`random.choice()`。**这是 Python 最优雅的地方**：不用实现一堆接口，实现对应协议即可，所有标准库自动识别。

### 3.4 `@property`：方法伪装成属性

```python
class Temperature:
    def __init__(self, celsius=0.0):
        self.celsius = celsius            # 走 setter，自动校验

    @property
    def celsius(self): return self._celsius

    @celsius.setter
    def celsius(self, value):
        if value < -273.15:
            raise ValueError("低于绝对零度")
        self._celsius = value

    @property
    def fahrenheit(self):                 # 只读计算属性
        return self._celsius * 9 / 5 + 32
```

对应 Kotlin 的 `var celsius: Double set(value) { require(...) }`。**但有个 Python 独有的好处**：可以先把属性写成裸的 `self.celsius`，等校验需求出现后再改成 property，**所有调用方代码一行都不用动**。Kotlin 做不到——`val` 改 `var` 是破坏性变更。

注意 `__init__` 里写 `self.celsius = celsius`（而非 `self._celsius`），让初始化也经过校验。

### 3.5 `@dataclass`：找回 `data class`

```python
@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int

    @property
    def norm2(self) -> int:      # 有 property 的不会被当成字段
        return self.x ** 2 + self.y ** 2

p = Point(3, 4)
p                      # Point(x=3, y=4)      ← __repr__ 自动
p == Point(3, 4)       # True                 ← 结构相等自动
{Point(1, 2): "ok"}    # 可直接当 dict key    ← frozen 带上 __hash__
replace(p, x=10)       # Point(x=10, y=4)     ← 等价 Kotlin 的 copy()
```

**`frozen=True` 才是 Kotlin 的 `data class`：**

| 写法                                    | 可变性 | 可哈希            | 对应 Kotlin                  |
| ------------------------------------- | --- | -------------- | -------------------------- |
| `@dataclass`                          | 可变  | ✗（`eq=True` 时） | 像 `data class` 但字段全是 `var` |
| `@dataclass(frozen=True)`             | 不可变 | ✓              | `data class` 全 `val`       |
| `@dataclass(frozen=True, slots=True)` | 不可变 | ✓              | 同上 + 内存降 30%~50%           |

**值对象建议一律 `frozen=True, slots=True`。**

**可变默认值必须用 `field`：**

```python
@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)   # 不能写 = []

    def __post_init__(self):
        if not self.order_id:
            raise ValueError("order_id 不能为空")
        self.items = list(self.items)                # 防御性拷贝
```

直接写 `items: list[str] = []` 时，dataclass 会在**类定义阶段**抛 `ValueError: mutable default ... use default_factory`——它帮你把第 2 课的坑在定义时堵住了。

`__post_init__` 是 `__init__` 生成后自动调用的钩子，对应 Kotlin 的 `init {}` 块。

> **注意**：Python 没有 `componentN`，不能 `x, y = p` 解构。要解构用 `dataclasses.astuple(p)`。

### 3.6 `Protocol`：鸭子类型的类型化写法

Kotlin 的接口要求 `class Circle : Shape` 显式声明。`Protocol` 反过来：**只要方法签名对得上，你就是这个类型**，被依赖方一行不用改。

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Shape(Protocol):
    def area(self) -> float: ...

class Circle:                          # 注意：没有继承 Shape
    def area(self) -> float: ...

class Square:                          # 也没有
    def area(self) -> float: ...
```

实测：

```
Circle area=12.57 isinstance=True
Square area=9.00 isinstance=True
```

**只要方法签名对得上，就"是"这个类型。** 配套脚本 `lesson3_protocol.py` 把它拆成了 9 组实验，下面每一段输出都是从那儿跑出来的。

#### 隐式满足 vs 显式继承：差别在默认方法

```python
@runtime_checkable
class Greeter(Protocol):
    def name(self) -> str: ...

    def greet(self) -> str:                 # Protocol 里可以写默认实现
        return f"hello, {self.name()}"

class Implicit:                             # 不继承：白手起家，greet 自己写
    def name(self) -> str: return "implicit"
    def greet(self) -> str: return f"hello, {self.name()}"

class Explicit(Greeter):                    # 显式继承 Protocol：白拿 greet
    def name(self) -> str: return "explicit"

class HalfDone(Greeter):                    # 继承了，但没实现 name
    pass
```

```
Implicit: hello, implicit
Explicit: hello, explicit | greet 在 Explicit.__dict__: False | 在 MRO 里: True
HalfDone 没实现 name，照样能实例化；greet 继承自 Protocol，name() 返回的是 ... 的 None -> 'hello, None'
```

继承 Protocol 唯一的好处是白拿默认方法（`greet` 在 MRO 里但不在自己的 `__dict__`）。**它没有任何"未实现就报错"的约束**：`HalfDone()` 照样实例化，`name()` 落到 Protocol 里 `...` 的函数体上返回 `None`，一路拼出 `'hello, None'`。

> 实践：业务代码默认只做"隐式满足"，别显式继承 Protocol。要"少实现一个方法就不让实例化"，用 `ABC`。

#### 成员可以是什么：方法、数据属性、property

```python
@runtime_checkable
class Named(Protocol):
    name: str                          # 数据成员
    def hello(self) -> str: ...
```

```
HasAll           isinstance(Named)=True  hasattr(name)=True
HasInstanceAll   isinstance(Named)=True  hasattr(name)=True
AnnotationOnly   isinstance(Named)=False hasattr(name)=False
PropertyOnly     isinstance(Named)=True  hasattr(name)=True
带数据成员时 issubclass -> TypeError: Protocols with non-method members don't support issubclass(). Non-method members: 'name'.
```

类属性、实例属性、`@property` 都算"有 `name`"；**只写注解不赋值（`name: str`）不算**，`hasattr` 为 False。另外只要 Protocol 带数据成员，`issubclass` 就直接 TypeError——只能对实例 `isinstance`。

#### `@runtime_checkable` 的盲区：只查名字在不在，不查签名

这个最坑。下面四个类**全部** `isinstance(..., Notifier) == True`：

```python
@runtime_checkable
class Notifier(Protocol):
    def send(self, msg: str) -> None: ...

class WrongArity:                          # 多一个必填参数
    def send(self, msg: str, urgent: bool) -> None: ...

class NotMethod:                           # send 是属性，根本不是方法
    def __init__(self): self.send = "I am a string"

class WrongParamType:                      # 参数注解是 bytes
    def send(self, payload: bytes) -> None: ...

class NoReturnType:                        # 连注解都没有
    def send(self, msg): ...
```

```
WrongArity      isinstance=True  调用 TypeError: WrongArity.send() missing 1 required positional argument: 'urgent'
NotMethod       isinstance=True  调用 TypeError: 'str' object is not callable
WrongParamType  isinstance=True  sent: str
调用 OK ← 类型注解运行时不管
NoReturnType    isinstance=True  sent hello
调用 OK ← 类型注解运行时不管
```

- 参数个数不对 → `isinstance` 过，调用才炸；
- **`send` 是个字符串也能过**——检查的就是 `hasattr(obj, "send")`；
- 参数注解写成 `bytes`、或者没有注解 → 运行时完全不看。

没加 `@runtime_checkable` 的 Protocol 做 `isinstance` 是直接抛错，不是返回 False：

```
isinstance -> TypeError: Instance and class checks can only be used with @runtime_checkable protocols
```

#### 签名校验只在 mypy：`lesson3_protocol_typing.py`

```python
def total(shapes: list[Shape]) -> float:
    return sum(s.area() for s in shapes)

total([BadReturn()])                         # area() -> str
bad: list[Shape] = [Circle(1), Square(2), BadReturn(), BadArity(), NoArea()]
```

`python -m mypy lesson3_protocol_typing.py`：

```
lesson3_protocol_typing.py:55: error: List item 0 has incompatible type "BadReturn"; expected "Shape"  [list-item]
lesson3_protocol_typing.py:55: note: Following member(s) of "BadReturn" have conflicts:
lesson3_protocol_typing.py:55: note:     Expected:
lesson3_protocol_typing.py:55: note:         def area(self) -> float
lesson3_protocol_typing.py:55: note:     Got:
lesson3_protocol_typing.py:55: note:         def area(self) -> str
lesson3_protocol_typing.py:56: error: List item 2 has incompatible type "BadReturn"; expected "Shape"  [list-item]
lesson3_protocol_typing.py:56: error: List item 3 has incompatible type "BadArity"; expected "Shape"  [list-item]
lesson3_protocol_typing.py:56: error: List item 4 has incompatible type "NoArea"; expected "Shape"  [list-item]
Found 4 errors in 1 file (checked 1 source file)
```

同一个文件跑起来是另一幅景象：

```
Circle ok: 12.56636
Square ok: 9
BadReturn  isinstance(Shape)=True
BadArity   isinstance(Shape)=True
NoArea     isinstance(Shape)=False
total([BadReturn()]) -> TypeError: unsupported operand type(s) for +: 'int' and 'str'
total([BadArity()]) -> TypeError: BadArity.area() missing 1 required positional argument: 'scale'
```

所以"Protocol 有运行时检查"是错觉：`isinstance` 那关 BadReturn / BadArity 全过，真正炸的是 `total()` 内部调用。三种检查各管一段：

| 查什么 | 运行时 `isinstance` | mypy |
| --- | --- | --- |
| 方法名在不在 | ✓ | ✓ |
| 参数个数 | ✗ | ✓ |
| 参数 / 返回类型 | ✗ | ✓ |
| 能不能传进 `total()` | ✗ | ✓ |

**结论：`Protocol` 的价值在静态检查，不在 `isinstance`。** 只有依赖注入装配、插件发现这种"边界"才需要 `@runtime_checkable`，别拿它当类型校验器在热路径上反复跑。

#### 真实用途：泛型 Protocol + 依赖注入

```python
T = TypeVar("T")

class Repository(Protocol[T]):
    def save(self, item: T) -> None: ...
    def all(self) -> list[T]: ...

class InMemoryRepo:                            # 不继承 Repository
    def __init__(self): self._items: list[str] = []
    def save(self, item: str) -> None: self._items.append(item)
    def all(self) -> list[str]: return list(self._items)

def dump(repo: Repository[str]) -> None:       # 只依赖 Protocol，不依赖具体实现
    repo.save("a"); repo.save("b")
    print("dump 读到:", repo.all())
```

```
dump 读到: ['a', 'b']
isinstance(InMemoryRepo(), Repository)      = True
isinstance(x, Repository[str]) -> TypeError: Subscripted generics cannot be used with class and instance checks
```

两层意思：

1. `Repository[T]` 写一次，`InMemoryRepo` 和第 11 课的 `SqlTaskRepo` 都不用改继承关系就被 mypy 认成实现——"换实现不动调用方"在类型层面也成立。
2. `isinstance(x, Repository[str])` 不行：运行时的 `isinstance` 不认带下标的泛型。**泛型 + Protocol 只能靠静态检查。**

#### Protocol vs ABC：看约束在什么时候生效

（`StorageProtocol` / `StorageABC` 的定义见 `lesson3_protocol.py` 第 6 节：各带 `save` / `load` 两个方法。）

```python
class OnlySave:                       # 没继承任何东西，只实现一半
    def save(self, key, value): ...

class FullDuck:                       # 两个都实现了，也没继承
    def save(self, key, value): ...
    def load(self, key): return "v"

class OnlySaveABC(StorageABC):        # 继承 ABC 但只实现一半
    def save(self, key, value): ...
```

```
OnlySave 能实例化吗: OnlySave （Protocol 不拦你new对象）
isinstance(OnlySave(), StorageProtocol)   = False
isinstance(FullDuck(), StorageProtocol)   = True
OnlySaveABC() 实例化 -> TypeError: Can't instantiate abstract class OnlySaveABC without an implementation for abstract method 'load'
register 后 issubclass(ThirdPartyStore, StorageABC) = True | isinstance = True
```

`OnlySave()` 想造就能造，Protocol 只在被问到时说 False（静态检查会在传参时报错）；`OnlySaveABC()` 在实例化时就被 ABC 拦住。另外 `ABC.register(X)` 可以后置把第三方类登记成虚拟子类——不改对方代码，但只影响 `isinstance` / `issubclass`，不提供任何实现。

|                 | Kotlin `interface` | `Protocol`             | `ABC` |
| --------------- | ------------------ | ---------------------- | ----- |
| 需要显式继承          | ✓                  | ✗                      | ✓     |
| 能约束第三方类         | ✗                  | ✓                      | ✗     |
| 可写默认实现          | ✓                  | ✓                      | ✓     |
| 运行时可 isinstance | ✓                  | 需 `@runtime_checkable` | ✓     |
| 缺方法什么时候报错      | 编译期                | mypy 静态检查（运行不管）        | 实例化时 TypeError |
| 能否被实例化          | ✗                  | ✗                      | ✗     |

**选型**：接口给"自己的类用"→ `ABC`；接口给"别人的类也要满足"→ `Protocol`。Python 生态（pandas、FastAPI）大量用 Protocol，因为它不要求使用者改代码。

> **`runtime_checkable` 的局限**：`isinstance` 只检查**方法名是否存在**，不检查签名。真正的签名校验只在 mypy 静态阶段做。

#### 标准库自带的 Protocol

```python
from typing import Iterable, Iterator, Sized

isinstance([1, 2], Iterable)     # True
isinstance("abc", Iterable)      # True
isinstance(42, Iterable)         # False
isinstance({1: 2}, Sized)        # True
isinstance((x for x in [1]), Iterable)   # True，生成器也是 Iterable
```

```
isinstance([1,2], Iterable)   = True
isinstance('abc', Iterable)   = True
isinstance(42, Iterable)     = False
isinstance({1:2}, Sized)     = True
isinstance((x for x in [1]), Iterable) = True | Iterator: True
collections.abc.Iterable 与 typing.Iterable 是同一个对象吗: False （不是，但 isinstance 行为一致）
```

`for x in obj` 不要求你继承 `Iterable`，正是因为 `Iterable` 就是一个 Protocol。`typing.Iterable` 和 `collections.abc.Iterable` 不是同一个对象（前者是后者的泛型别名），但 `isinstance` 行为一致；只在注解里用 `typing` 的，要运行时检查用 `collections.abc` 的。

#### 开销：别在热循环里 `isinstance`

10 万次、三轮取最小值：

```
runtime_checkable Protocol:  0.211 µs/次
ABC:                         0.139 µs/次
普通类:                       0.031 µs/次
Protocol 是普通类的 6.9x
```

绝对值不大，但比普通 `isinstance` 慢 7 倍。**要在每个元素上做协议检查时，先想是不是该把检查前移到入口做一次。** 更根本的是：类型正确性归 mypy 管，运行时的 `isinstance` 只该用在"外来对象进系统"的那一道门上。

### 3.7 继承与 MRO

```
MRO: ['D', 'B', 'C', 'A', 'object']
D().who() = B->C->A
```

`class D(B, C)` 时，`super()` 指向的不是"父类"，而是 **MRO 链上的下一个类**——所以 `B.who()` 里的 `super()` 调用到了 `C.who()`。这是 C3 线性化，Kotlin 单继承所以完全没这个概念。配套脚本 `lesson3_mro.py`。

#### MRO 怎么算：C3 的三条规则

1. 子类永远排在自己的父类前面；
2. 多个父类按 `class D(B, C)` 里的**声明顺序**排；
3. 每个类在 MRO 里只出现一次，且保持它在各父类 MRO 里的相对次序。

```python
class O: pass
class X(O): pass
class Y(O): pass
class P(X, Y): pass
class Q(Y, X): pass
class R(X): pass
class S(P, R): pass          # P 和 R 都继承 X，观察 X 排一次还是两次
```

```
P.__mro__ = ['P', 'X', 'Y', 'O', 'object']
Q.__mro__ = ['Q', 'Y', 'X', 'O', 'object']
S.__mro__ = ['S', 'P', 'R', 'X', 'Y', 'O', 'object']
```

`S(P, R)` 里 P 和 R 都带 X：X 只出现一次，且保持它在 P 的 MRO（P,X,Y,O）里早于 Y 的次序 → `S,P,R,X,Y,O`。

顺序打架时直接拒绝创建类，不是"随便选一个"：

```python
class Z(X, Y): pass          # Z 要求 X 在 Y 前
class W(Y, X): pass          # W 要求 Y 在 X 前
class Conflict(Z, W): pass
```

```
Conflict(Z, W) -> TypeError: Cannot create a consistent method resolution order (MRO) for bases X, Y
```

#### `super()` 的三种写法

```python
class Base:
    def greet(self): return "Base.greet"
class Left(Base):
    def greet(self): return "Left->" + super().greet()
class Right(Base):
    def greet(self): return "Right->" + super().greet()
class Both(Left, Right):
    def greet(self): return "Both->" + super().greet()

b = Both()
b.greet()                    # 'Both->Left->Right->Base.greet'
super(Left, b).greet()       # 'Right->Base.greet'   ← 从 Left 之后开始找
super(Right, b).greet()      # 'Base.greet'
super(Both, b).greet()       # 'Left->Right->Base.greet'
```

```
Both().greet()            = Both->Left->Right->Base.greet
super(Left, b).greet()    = Right->Base.greet   ← 显式指定起点，跳过 Left
super(Right, b).greet()   = Base.greet
super(Both, b).greet()    = Left->Right->Base.greet
在类外调 super() -> RuntimeError: super(): no arguments
```

**`super()` 的"下一个"取决于 `type(self).__mro__`，不取决于代码写在哪个类里**：同一段 `Left.greet`，`self` 是 `Left` 时下一个是 `Base`，`self` 是 `Both` 时下一个是 `Right`。无参 `super()` 只能在类的方法体里用（它靠编译器塞的 `__class__` 闭包），普通函数里写就是 RuntimeError。

#### 协作式多重继承：mixin 必须这样写

mixin 是"能叠加的小能力"，代价是每个 `__init__` 都得**调 `super()` 并原样转发参数**，让调用链像洋葱一样穿过去：

```python
class Core:
    def __init__(self, name: str, **kw):
        super().__init__(**kw)
        self.name = name
        self.trace.append(f"Core(name={name})")

class TimestampMixin:
    def __init__(self, *a, **kw):
        self.trace.append("TimestampMixin: before super")
        super().__init__(*a, **kw)
        self.created = "2026-12-16"
        self.trace.append("TimestampMixin: after super")

class AuditMixin:
    def __init__(self, *a, **kw):
        self.trace.append("AuditMixin: before super")
        super().__init__(*a, **kw)
        self.audited = True
        self.trace.append("AuditMixin: after super")

class Service(TimestampMixin, AuditMixin, Core):
    def __init__(self, name: str):
        self.trace: list[str] = []
        super().__init__(name=name)
```

```
MRO : ['Service', 'TimestampMixin', 'AuditMixin', 'Core', 'object']
trace:
  1. TimestampMixin: before super
  2. AuditMixin: before super
  3. Core(name=billing)
  4. AuditMixin: after super
  5. TimestampMixin: after super
name='billing' created='2026-12-16' audited=True
```

顺序就是 `Service → TimestampMixin → AuditMixin → Core`，每个 `super()` 只是"把接力棒交给 MRO 的下一个"。四条铁律：

1. **每个 `__init__` 都调 `super().__init__(*a, **kw)`**，参数原样转发——mixin 不知道自己后面是谁，不能私吞参数；
2. **基类放最右，mixin 放左边**：`Service(TimestampMixin, AuditMixin, Core)`；
3. **mixin 只加能力，不假设自己先跑**：要用下层建好的属性，只能在 `super()` 返回之后用；
4. 只想"顺手登记子类"、不改 `__init__` 的，用 `__init_subclass__`（见本节末尾）。

#### 三种翻车（前两种不报错）

```python
class GreedyMixin:                       # ① 自己吃掉了 __init__，不调 super
    def __init__(self, name):
        self.name = name
        self.trace = ["GreedyMixin only"]

class BrokenService(GreedyMixin, Core):
    pass
```

```
5.1 mixin 不调 super:
    trace = ['GreedyMixin only'] | hasattr(created) = False | hasattr(audited) = False
```

不报错——`Core.__init__` 根本没跑，`created` / `audited` 都不存在，等有人访问才 AttributeError，现场往往离原因很远。

```python
class WrongOrder(Core, AuditMixin): pass    # ② 顺序反了
```

```
5.2 mixin 放到基类右边:
    MRO = ['WrongOrder', 'Core', 'AuditMixin', 'object']
    实例化就炸 -> AttributeError: 'WrongOrder' object has no attribute 'trace'
    Core 先跑，它的 super() 走到 AuditMixin，而 AuditMixin 读 trace 时 Core 还没建它
```

这次炸了，但炸点很难懂：`Core.__init__` 先执行，它的 `super()` 顺着 MRO 走到 `AuditMixin`，而 `AuditMixin` 假设 `Core` 已经把 `trace` 建好——实际上 `Core` 刚进函数，还没赋值。**"父类先于子类"是直觉，"按 MRO 逐层传棒"才是机制。**

第三种最直白：mixin 的 `__init__` 只收 `name`，不接 `*a, **kw`，调用方多传的 `level=2` 在 mixin 这层就被拒了：

```python
class NoKwargsMixin:
    def __init__(self, name): super().__init__(name)

class Strict(NoKwargsMixin, ExtraArgCore):
    def __init__(self): super().__init__("x", level=2)   # ← 多传了 level
```

```
5.3 mixin 不转发 **kwargs -> TypeError: NoKwargsMixin.__init__() got an unexpected keyword argument 'level'
```

#### 属性查找顺序

`obj.attr` 的查找：实例 `__dict__` → 类 → MRO 上逐个类。同名属性/方法谁的赢，由 MRO 决定：

```python
class MixinA:
    tag = "from MixinA"
    def hello(self): return "hello from MixinA"
class MixinB:
    tag = "from MixinB"
    def hello(self): return "hello from MixinB"
class Combined(MixinA, MixinB): pass
```

```
类上都有 tag 时取: from MixinA （MixinA 在 MRO 里更靠前）
方法解析:         hello from MixinA
实例属性优先:     from instance
Combined.__mro__: ['Combined', 'MixinA', 'MixinB', 'object']
```

"实例属性优先"注意：`c.tag = ...` 挂到实例上，下次读取直接命中，不再走到类。

#### 实用 mixin：不改 `__init__` 的能力叠加

多数 mixin 压根不需要 `__init__`：

```python
class JsonMixin:
    def to_json(self) -> str:
        return json.dumps(self.__dict__, default=str, ensure_ascii=False)

class User(JsonMixin):
    def __init__(self, name, tags):
        self.name, self.tags = name, tags
```

```
User.to_json(): {"name": "Ada", "tags": ["admin", "dev"]}
```

进阶用法：mixin 覆盖某个方法，自己做一层，再 `super()` 调回被包的实现——

```python
class CachedMixin:
    def fetch(self, key: str) -> str:
        cache = self.__dict__.setdefault("_cache", {})
        if key not in cache:
            CALLS.append(key)
            cache[key] = super().fetch(key)
        return cache[key]

class RemoteClient:
    def fetch(self, key: str) -> str:
        return f"value-of-{key}"

class CachedClient(CachedMixin, RemoteClient):
    pass
```

```
fetch a: value-of-a | fetch a again: value-of-a | 真实调用次数: 1
```

不继承、只包装，"中间层"是 Python 做缓存 / 重试 / 打点的标准姿势——和第 12 章把缓存层套在 repo 外面、第 13 章给 handler 套日志是同一个思路，区别只是这里用的是继承链，那里用的是函数组合。

#### 标准库里的真实 MRO

```python
socketserver.ThreadingTCPServer.__bases__    # (ThreadingMixIn, TCPServer)
```

```
socketserver.ThreadingTCPServer:
  bases: ['ThreadingMixIn', 'TCPServer']
  mro  : ['ThreadingTCPServer', 'ThreadingMixIn', 'TCPServer', 'BaseServer', 'object']
  → 官方就是 class ThreadingTCPServer(ThreadingMixIn, TCPServer): pass
  → 跟上面 Service(TimestampMixin, AuditMixin, Core) 完全同一个套路
```

`socketserver` 的并发服务器就是 `ThreadingMixIn` 叠在 `TCPServer` 上：mixin 在左、基类在右。纯单继承链也照走 C3：

```
email.mime.text.MIMEText:
  mro  : ['MIMEText', 'MIMENonMultipart', 'MIMEBase', 'Message', 'object'] ← 纯单继承链，也会用 C3 算
```

#### `__init_subclass__`：父类顺手登记子类

```python
class Plugin:
    registry: dict[str, type] = {}

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        key = getattr(cls, "name", None)
        if key:
            Plugin.registry[key] = cls

class CsvPlugin(Plugin): name = "csv"
class JsonPlugin(Plugin): name = "json"
```

```
Plugin.registry = {'csv': 'CsvPlugin', 'json': 'JsonPlugin'}
```

不用手写注册表、不用装饰器：子类定义的那一刻父类的 `__init_subclass__` 就被调用（隐式 classmethod）。这是"定义即注册"最省事的写法。

#### Kotlin 对照：为什么 Python 要传 `super()`，而 Kotlin 要写 `super<A>.foo()`

- Kotlin 的多重继承只允许"一个父类 + 多个接口默认方法"，两个接口撞名时**必须**在调用点写 `super<A>.foo()` 显式选一个，编译器不帮你串链；
- Python 没有这个"在调用点消歧"的语法，它用**协作式 `super()`**：只要链上每个类都调 `super()`，C3 会把它们串成一条线，每个实现只跑一次（菱形里的 A 只跑一次，正是菱形继承想要的效果）；
- 代价是：**mixin 不知道自己前面/后面是谁**，顺序由最终类的 MRO 说了算。所以第 1 条铁律（原样转发 `*a, **kw`）不能省。

> **实用建议：Python 里多重继承基本只用于 mixin（混入小能力），不要用来表达"is-a"。** 需要组合时优先 `self.repo = repo`。

### 3.8 注解不会在运行时检查

```python
class UserDict(TypedDict):
    name: str
    age: int

bad: UserDict = {"name": "Tom"}     # 缺 age
print(bad)                          # {'name': 'Tom'}  ← 一切正常

def add_age(user: UserDict) -> int:
    return user["age"]              # KeyError: 'age'  ← 到用的时候才炸
```

```
缺字段的 TypedDict 照样运行: {'name': 'Tom'}
KeyError -> 'age'
```

**类型注解对 CPython 解释器完全透明**，它只服务于 mypy / pyright / PyCharm。所以"Python 有类型"的前提是你真的接了检查工具——这就是第 4 课的第一件事。

**常用注解速查：**

```python
def f(a: int, b: str | None, c: list[dict[str, int]]) -> bool: ...
T = TypeVar("T")                        # 泛型
def first(xs: list[T]) -> T: ...
Callable[[int, str], bool]              # 函数类型
Literal["A", "B"]                       # 枚举式字符串
TypedDict                               # 结构化 dict
Any                                     # 放弃检查（少用）
object                                  # 任何对象，但只能调 object 的方法
```

### 3.9 练习

1. 用 `@dataclass(frozen=True, slots=True)` 建模 `Money(amount: Decimal, currency: str)`：实现 `__add__`（币种不同抛异常）、`__lt__` 配 `total_ordering`，并说明**为什么 frozen 之后不用自己写 `__hash__`**。
2. 写 `Stack` 类，实现 `__len__`、`__bool__`、`__iter__`、`__contains__`、`__repr__`，要求 `if not stack:`、`for x in stack`、`x in stack`、`print(stack)` 全都自然工作。
3. 用 `Protocol` 定义 `Repository`（`save` / `get`），实现 `InMemoryRepo` 和 `FileRepo`，两者都不继承 Protocol；再写一个接收 `Repository` 的函数同时处理它们。回答：这个场景为什么 `Protocol` 比 `ABC` 更合适？


> **本课结论**：Python 的 OOP 不是"功能更弱的 Java"，而是"用协议代替接口"的另一套设计。三句话——封装靠约定；能否接入语言特性看你实现了哪些 dunder；想要 `data class` 的安全感，`frozen=True, slots=True` 一个都不能省。

---

<a id="l4"></a>

## 第 4 课　工程化：从单文件脚本到可维护项目


> **学完能做到**：① 从零搭出 src layout，`mypy --strict` + `ruff` + `pytest` 全绿；② 异常用 `raise X from e` 串起来，能顺着 traceback 找到根因；③ 判断一段代码该用 `with` 还是 `try/finally` 不犹豫。

### 4.1 导入规则（90% 的 `ModuleNotFoundError` 出在这里）

**术语**：一个 `.py` 文件就是**模块**；一个含 `__init__.py` 的目录就是**包**。`from shop.pricing import total` 里的 `shop.pricing` 是模块的**完整限定名**。

三条硬规则：

1. **导入只执行一次**，结果缓存在 `sys.modules`。模块顶层的 `print`、连接、读文件，全项目只会跑一次——这也是为什么"装饰器在 import 时执行"很危险。
2. **包内用绝对导入**（`from shop.models import Item`）；相对导入（`from .models import Item`）只在包内部用，且不能被当作脚本运行。
3. **`sys.path[0]` 决定"根"在哪**，而 `python -m` 和 `python file.py` 对它的设置完全不同。

第 3 条实测：

```bash
$ PYTHONPATH=src python -m shop.main
__name__ = __main__
下单失败: 鼠标 库存不足：需要 1，仅剩 0
```

```bash
$ python src/shop/main.py
ModuleNotFoundError: No module named 'shop'
```

**同一个文件，换个运行方式就炸。** 原因：`python -m shop.main` 把当前目录加入 `sys.path`，`shop` 是可导入的顶层包；而 `python src/shop/main.py` 把 `src/shop/` 加进 `sys.path`，于是 `shop` 这个名字根本不存在。

> **项目纪律：从项目根目录用 `uv run python -m shop.main` 运行，永远不要 `python src/xxx.py`。**

**`if __name__ == "__main__"` 在防什么**

`-m` 运行时该模块的 `__name__` 是 `"__main__"`（上面输出第一行就是证据）；被 import 时它等于 `"shop.main"`。所以入口代码必须放在这个判断里，否则一 import 就执行一遍。

`raise SystemExit(run())` 是标准做法——返回码能传给 shell。

**循环导入**

```
ImportError: cannot import name 'f_a' from 'a'
(consider renaming 'a.py' if it has the same name as a library...)
```

（实测原样报错。）三个解法的优先顺序：

1. **抽公共依赖到第三个模块**（最优）
2. 把 import 挪到函数内部（延迟导入，FastAPI/Django 常见）
3. 用 `TYPE_CHECKING` + 字符串注解，只为了类型检查而导入

**最常见诱因是 `__init__.py` 写太重**。它应该只做三件事：暴露公开 API（`__all__`）、定义 `__version__`、极少量初始化。

**为什么用 `src/` 布局**

如果把 `shop/` 直接放项目根目录，`import shop` 会**导入源码目录本身**而不是安装后的包——本地能跑、装完就坏。`src/` 布局强制你先安装再导入，把这类问题在开发期暴露出来。

### 4.2 `pyproject.toml`：替代 `build.gradle.kts`

```toml
[project]
name = "shop"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[dependency-groups]                     # PEP 735，uv 的 --dev 写这里
dev = ["pytest>=8", "mypy>=1.11", "ruff>=0.6"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
strict = true
python_version = "3.12"
files = ["src"]
```

**和 Gradle 的根本差别：没有构建脚本，只有声明。** 没有 task、没有 plugin DSL、没有生命周期。

```bash
uv add requests          # 加依赖（自动写 pyproject + 更新 lock）
uv add --dev pytest      # 开发依赖
uv sync                  # 按 lock 重建 .venv
uv run pytest            # 在项目环境里执行，不用 activate
uv pip install -e .      # 可编辑安装自己的包
```

**`uv.lock` 必须进 Git**——它是可复现的构建凭据，`pyproject.toml` 只表达约束。

### 4.3 异常：Python 里的一等公民

**设计自己的异常层级：**

```python
class ShopError(Exception):
    """本包所有业务异常的基类。"""

class OutOfStockError(ShopError):
    def __init__(self, item: Item, available: int) -> None:
        super().__init__(f"{item.name} 库存不足：需要 {item.qty}，仅剩 {available}")
        self.item = item          # 结构化数据，调用方可编程处理
        self.available = available
```

**基类的意义**：调用方可以 `except ShopError` 兜住所有业务异常，同时不吞掉 `KeyError`、`TypeError` 这类真 bug。**Python 没有受检异常，所以异常层级就是你的错误契约。**

**`raise ... from`：保留原始现场**

```python
def start_app():
    try:
        load_config()
    except ValueError as e:
        raise RuntimeError("应用启动失败") from e
```

实测输出：

```
Traceback (most recent call last):
  ...
ValueError: JSON 格式错误

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  ...
RuntimeError: 应用启动失败
```

两条调用栈都在，一眼看出因果。**包装异常时不写 `from` 是新手最常见的错误**——它会显示 "During handling of the above exception, another exception occurred"，把真正的根因埋进噪音里。

**`try / except / else / finally` 四件套**

```
else: 没抛异常才走这里
finally: 无论如何都执行
except: 不是数字
finally: 无论如何都执行
结果: 12 None
```

`else` 只在 try 体没有异常时执行，用来避免把"不想被捕获的代码"放进 try。Kotlin 没有 `else`。

**三条铁律：**

1. **不要裸 `except:`**，至少 `except Exception`。裸 except 会连 `KeyboardInterrupt`、`SystemExit` 一起吞掉，Ctrl+C 都杀不掉。
2. **except 顺序从具体到宽泛**。
3. **不要 `except: pass`**。要么处理，要么 `raise`，要么记录日志后重抛。

**EAFP 而非 LBYL**

```python
# LBYL（Java/Kotlin 习惯）
if "key" in d:
    v = d["key"]

# EAFP（Python 习惯）
try:
    v = d["key"]
except KeyError:
    v = default
```

Python 社区明确偏向 EAFP，因为少一次查表、没有竞态窗口。**但**：`d.get(key, default)` 这类现成 API 优先于两者。

### 4.4 `with`：确定的资源释放

```python
class Suppress:
    def __enter__(self):
        print("  进入")
        return self
    def __exit__(self, exc_type, exc, tb):
        print(f"  捕获到 {exc_type.__name__}: {exc}")
        return True          # 返回 True = 吞掉异常
```

```
进入
捕获到 ValueError: 被吞掉了
程序继续往下走
```

`__exit__` **返回真值就抑制异常**——这是唯一能让异常"消失"的地方，比 `except: pass` 干净得多，作用域精确。

更常用的是生成器写法：

```python
from contextlib import contextmanager

@contextmanager
def timer(label):
    start = time.perf_counter()
    try:
        yield                # yield 之前 = __enter__，之后 = __exit__
    finally:
        print(f"{label} 耗时 {(time.perf_counter()-start)*1000:.3f}ms")
```

> **必须把 `yield` 放 `try/finally` 里**，否则 with 体内抛异常时清理逻辑不执行。

现成可用的：`open()`、`threading.Lock()`、`tempfile.TemporaryDirectory()`、`contextlib.suppress(FileNotFoundError)`、`decimal.localcontext()`。

> **判断标准：凡是有"必须成对执行"的操作，就用 with，不要手写 try/finally。**

### 4.5 pytest：比 JUnit 少写 70% 的样板

```python
@pytest.fixture
def items() -> list[Item]:
    return [Item("键盘", Decimal("299.00"), 2), Item("鼠标", Decimal("99.50"))]

def test_subtotal(items: list[Item]) -> None:
    assert subtotal(items) == Decimal("697.50")     # 直接 assert

@pytest.mark.parametrize(("discount", "expected"), [("0", "739.35"), ("100", "633.35")])
def test_total(items, discount: str, expected: str) -> None:
    assert total(items, Decimal(discount)) == Decimal(expected)

def test_negative_raises(items) -> None:
    with pytest.raises(InvalidDiscountError, match="折后金额不能为负"):
        total(items, Decimal("99999"))

def test_out_of_stock() -> None:
    with pytest.raises(OutOfStockError) as exc_info:
        check_stock([Item("键盘", Decimal("299.00"), 5)], {"键盘": 2})
    assert exc_info.value.available == 2
```

| 需求   | pytest                           | JUnit / Kotlin        |
| ---- | -------------------------------- | --------------------- |
| 断言   | 裸 `assert`，失败自动展开表达式             | `assertEquals`        |
| 共享数据 | `@pytest.fixture` + 参数注入         | `@BeforeEach` + 字段    |
| 参数化  | `@parametrize`，用例名自动生成           | `@ParameterizedTest`  |
| 断言异常 | `pytest.raises(..., match="正则")` | `assertThrows`        |
| 浮点比较 | `pytest.approx(0.3, rel=1e-6)`   | `assertEquals(delta)` |
| 临时文件 | `tmp_path` fixture（自动清理）         | `@TempDir`            |
| 替换环境 | `monkeypatch.setenv` / `setattr` | Mockito               |
| 测试类  | **不需要**，函数即可                     | 必需                    |

```bash
uv run pytest              # 全跑
uv run pytest -q           # 安静模式
uv run pytest -k stock     # 只跑名字含 stock 的
uv run pytest -x           # 第一个失败就停
uv run pytest --lf         # 只跑上次失败的
```

PyCharm 设置：**Settings → Tools → Python Integrated Tools → Default test runner 选 pytest**，之后 `Ctrl+Shift+F10` 跑光标所在测试。

> **命名规则是硬要求**：文件 `test_*.py`，函数 `test_*`，否则收集不到。

### 4.6 把静态检查接进 PyCharm

Python 的"类型安全"不是语言给你的，是这三个工具拼出来的：

```bash
uv run ruff check --fix .     # 相当于 ktlint + Detekt
uv run ruff format .          # 相当于 ktfmt
uv run mypy src               # strict 模式接近 Kotlin 编译器的严格度
```

`strict = true` 打开的子项：

| 子项                      | 拦住什么                      |
| ----------------------- | ------------------------- |
| `disallow_untyped_defs` | 函数没写注解就报错                 |
| `disallow_any_generics` | `list` 写成 `list[int]`     |
| `warn_return_any`       | 返回值悄悄变 `Any`              |
| `no_implicit_optional`  | `= None` 必须显式 `X \| None` |
| `strict_equality`       | 比较不同类型直接报错                |

**PyCharm 内置的 Type checker 只是轻量版**（部分规则、不跨文件完整推断），不能替代 mypy。建议双管：内置的给实时波浪线，mypy 进提交前钩子。

接入方式（任选）：

1. **插件**：Settings → Plugins 搜 "Mypy"，装完在 Settings → Tools → Mypy 指定 `.venv/Scripts/mypy.exe`
2. **External Tools**：Program 填 `.venv/Scripts/mypy.exe`，Arguments 填 `$FilePath$`
3. **Ruff 插件**：Settings → Tools → Ruff，勾 "Run on save"，保存即格式化

### 4.7 项目结构模板

```
lesson4_project/
├── pyproject.toml          # 唯一的配置入口
├── src/shop/               # src layout
│   ├── __init__.py         # 包的标记 + __all__
│   ├── models.py           # 数据
│   ├── errors.py           # 异常层级
│   ├── pricing.py          # 业务逻辑
│   └── main.py             # 入口
└── tests/test_pricing.py
```

### 4.8 练习

1. 加 `src/shop/discount.py`：满 500 减 50、满 1000 减 150，用 `@dataclass(frozen=True)` 定义规则对象，规则表用元组常量而非 if 链。要求 `total()` 改造后**旧测试全部不用改也能过**（提示：参数默认值）。
2. 给 `check_stock` 写上下文管理器 `@contextmanager def locked_stock(stock)`，进入时加锁，退出时打印剩余库存，要求 with 体内抛异常也能正确释放。
3. 人为制造循环导入（让 `models.py` import `pricing.py`），贴报错原文，再用"抽公共模块"修好。
4. 跑 `uv run mypy src`，把报错贴出来——看哪些是注解不够精确导致的。

> **本课结论**：Python 项目的工程质量不取决于语言，取决于你把多少检查前移到了提交之前。三件套配齐（ruff + mypy + pytest），就能拿回 Kotlin 里习以为常的安全感。

---

<a id="l5"></a>

## 第 5 课　并发：GIL、线程、进程与 asyncio

> 本机实测：16 核 CPU、Windows、Python 3.13.14。**CPU 段数字随机器负载/降频波动很大**（同一脚本不同时刻可差 2~3 倍，同一轮里都可能从 2.5s 跳到 7s），所以看同一轮的相对比例，别背绝对值。

> **学完能做到**：① 拿到一个任务，30 秒内判断该用线程、进程还是 asyncio；② 能解释 GIL 为什么在等 I/O 时会放行；③ 用 `TaskGroup` + `timeout` 写出超时取消，不漏异常也不吞取消信号。

### 5.0 文件与跑法

| 文件 | 对应小节 | 跑法 |
| --- | --- | --- |
| `lesson5_concurrency.py` | 5.2 三种写法 / 5.4 竞态与字节码 / 5.5 正向要点 | `python lesson5_concurrency.py`（约 55 秒） |
| `lesson5_cpu_scaling.py` | 5.2 负载翻倍 / 5.3 进程池三道门槛 / 向量化 | `python lesson5_cpu_scaling.py`（约 2.5 分钟；`python lesson5_cpu_scaling.py --quick` 跳过翻倍，约 70 秒） |
| `lesson5_async_gotchas.py` | 5.5 四个坑 + TaskGroup 取消 | `python lesson5_async_gotchas.py`（约 2 秒） |
| `lesson5_fastapi_conc.py` | 5.7 三种端点并发对比 | `python lesson5_fastapi_conc.py`（约 4 秒，需 `fastapi` + `httpx`） |

下面每段代码都摘自这四个脚本。四个脚本都把入口收进了 `if __name__ == "__main__":`，原因见 5.3 门槛 3。

---

### 5.1 先破除三个误解

| 误解 | 真相 | 实测在哪 |
| --- | --- | --- |
| **"Python 不能并发"** | 错。Python 并发能力很强，只是**多线程不能并行跑 Python 字节码**。I/O 并发完全没问题，CPU 并行靠多进程 | 5.2 实测 A / B |
| **"加线程池就变快"** | 只在 I/O 等待型任务上成立。CPU 密集加线程只会持平或更慢 | 5.2 实测 B / C |
| **"asyncio 是另一套线程"** | 它是**单线程事件循环**，没有 OS 线程参与调度 | 5.5 心跳实验 |

---

### 5.2 GIL 到底限制什么

**GIL 保证"同一时刻只有一个线程执行 Python 字节码"。**

关键在于：**执行 I/O 时会主动释放 GIL。**

| 任务类型 | 线程能加速吗 | 原因 |
| --- | --- | --- |
| 网络请求 / 磁盘 / 数据库 | ✓ | 等待期间释放 GIL |
| 纯 Python 计算 | ✗ | 全程持锁，串行 + 切换开销 |
| C 扩展里的计算（numpy、hashlib） | 部分能 | 好的 C 扩展在长计算中主动释放 GIL |

#### 实测 A：I/O 密集——线程和 asyncio 都 3 倍加速

三个 0.5s 的"等"，两种写法分别是什么样（`lesson5_concurrency.py`）：

```python
def fetch_sync(name: str, delay: float = 0.5) -> str:
    time.sleep(delay)            # 模拟网络请求：time.sleep 会释放 GIL
    return f"{name}:ok"


async def fetch_async(name: str, delay: float = 0.5) -> str:
    await asyncio.sleep(delay)   # 非阻塞等待，事件循环可以去干别的
    return f"{name}:ok"
```

```python
names = "abc"

t = time.perf_counter()
for n in names:
    fetch_sync(n)                                    # 串行
print(f"串行        : {time.perf_counter() - t:.2f}s")

t = time.perf_counter()
with ThreadPoolExecutor(max_workers=3) as ex:
    list(ex.map(fetch_sync, names))                  # 3 个线程同时 sleep
print(f"线程池      : {time.perf_counter() - t:.2f}s")

async def run_all() -> None:
    await asyncio.gather(*(fetch_async(n) for n in names))

t = time.perf_counter()
asyncio.run(run_all())                               # 单线程，靠 await 切换
print(f"asyncio     : {time.perf_counter() - t:.2f}s")
```

```
串行        : 1.50s
线程池      : 0.50s      ← 3 倍加速
asyncio     : 0.51s      ← 同样 3 倍，但只用一个线程
```

三个 0.5s 的 `sleep` 一共 1.5s 的墙钟时间：线程版是 3 条 OS 线程同时在睡（**睡的时候不持 GIL**），0.5s 后一起醒；asyncio 版一条线程、三个协程的定时器同时挂在事件循环上，0.5s 后一起醒。**省下来的全是"等"的时间，不是"算"的时间。**

#### 实测 B：CPU 密集——线程白干，进程才并行

同样 4 个任务，这次任务是纯 Python 计算（`lesson5_cpu_scaling.py`）：

```python
def cpu_work(n: int) -> int:
    return sum(i * i for i in range(n))   # 纯 Python 循环，全程持有 GIL


def serial() -> None:
    for _ in range(4):
        cpu_work(10_000_000)


def threaded() -> None:
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(cpu_work, [10_000_000] * 4))


def processed() -> None:
    with ProcessPoolExecutor(max_workers=4) as ex:
        list(ex.map(cpu_work, [10_000_000] * 4))
```

三种写法**交替**跑 3 轮、每轮各测一次、取中位数（`three_ways(10_000_000)`）：

```
串行       :  6.85s  (3 轮: 2.47 6.85 7.18，取中位数)
线程池 x4   :  7.21s  (3 轮: 7.21 7.43 6.60，取中位数)
进程池 x4   :  1.43s  (3 轮: 1.43 1.30 1.66，取中位数)
```

（看到第一轮串行 2.47s、后两轮 6~7s 了吧？这就是本机负载/降频的漂移，不是代码问题——所以脚本才要交替跑 3 轮取中位数，比较时只用同一个脚本里的数字。）

- **线程池 7.21s，串行 6.85s**：4 条线程有 4 个核可用，却只能轮流拿 GIL；每拿 5ms 就被切换（`sys.getswitchinterval()` 默认 0.005），切换开销全是净亏。**没有任何并行收益。**
- **进程池 1.43s，串行 6.85s**：4 个进程各有各的解释器、各有各的 GIL，真正在 4 个核上同时算，中位数之比约 4.8 倍（4 核理论上限就是 4 倍——略超是前面说的漂移，量级是对的）。这个数字已经把 Windows 上约 0.3~0.5s 的进程启动开销算进去了。

#### 实测 C：负载翻倍，线程还是原地踏步

把单任务从 10M 加到 20M 再测一次（`three_ways(20_000_000)`）：

```
串行       : 13.65s  (3 轮: 8.21 13.65 13.94，取中位数)
线程池 x4   : 14.43s  (3 轮: 14.14 14.43 14.78，取中位数)
进程池 x4   :  2.35s  (3 轮: 2.35 2.27 2.97，取中位数)
```

串行翻倍（6.85 → 13.65，2.0x），线程也跟着翻倍（7.21 → 14.43，2.0x），进程池几乎线性（1.43 → 2.35，1.6x，启动费被摊薄）。**线程耗时永远 ≈ 串行或更差，不会因为活多就"榨出并行"。**

> **结论是硬的：线程对 CPU 密集任务只能持平或更差。**

---

### 5.3 三张牌怎么打

#### ① 线程池：I/O 密集的兜底，`map` 就够

适合"手上只有阻塞库"、又不方便把整条调用链改成 `async` 的代码：

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=8) as ex:
    results = list(ex.map(fetch_sync, urls))   # 顺序与输入一致；异常在取结果时抛
```

接口就是 `submit` / `map`，`fetch_sync` 一行不用改（上面 5.2 实测 A 的第二段就是它）。

#### ② 进程池：CPU 密集唯一选择，但要过三道门槛

```python
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(max_workers=4) as ex:
    list(ex.map(cpu_work, [20_000_000] * 4))
```

**门槛 1：参数和返回值必须可 pickle**——lambda、闭包、文件句柄、数据库连接全不行：

```python
try:
    with ProcessPoolExecutor(max_workers=1) as ex:
        list(ex.map(lambda x: x * 2, [1, 2, 3]))
except AttributeError as e:
    print(f"lambda -> {type(e).__name__}: {e}")
```

```
lambda -> AttributeError: Can't get local object 'demo_process_cost.<locals>.<lambda>'
```

**门槛 2：启动不是免费的**（Windows 用 spawn，每个 worker 重新起解释器 + 导入主模块）：

```python
t = time.perf_counter()
with ProcessPoolExecutor(max_workers=1) as ex:
    pid = ex.submit(os.getpid).result()
print(f"1 个 worker 起池 + 1 个空任务: {time.perf_counter() - t:.3f}s (pid={pid})")

t = time.perf_counter()
with ProcessPoolExecutor(max_workers=4) as ex:
    out = list(ex.map(tiny, range(4)))
print(f"4 个 worker 起池 + 4 个空任务: {time.perf_counter() - t:.3f}s (结果 {out})")
```

```
1 个 worker 起池 + 1 个空任务: 0.350s (pid=9324)
4 个 worker 起池 + 4 个空任务: 0.542s (结果 [0, 2, 4, 6])
```

一个空任务也要 0.35s：单个任务短于零点几秒时，启动费比计算本身还贵，别用进程池。

**门槛 3：必须写 `if __name__ == "__main__":`**——子进程会重新导入主模块，没有这层保护，顶层代码会把进程池再创建一遍。去掉保护后的真实报错（子进程侧）：

```
RuntimeError:
    An attempt has been made to start a new process before the
    current process has finished its bootstrapping phase.
    ...
        if __name__ == '__main__':
```

父进程侧看到的是：

```
concurrent.futures.process.BrokenProcessPool: A process in the process pool was terminated abruptly while the future was running or pending.
```

本课四个脚本的入口都写在 `if __name__ == "__main__":` 里。

#### ③ asyncio：I/O 密集的最优解，代价是传染性

单线程就能挂几千个并发等待，不需要线程切换、没有锁竞争；代价是 `async` 会沿调用链一路往上蔓延到入口——只要用了，入口、中间层、库全得是 async 的。具体写法见 5.5。

#### ④ 隐形的第四张牌：向量化

如果瓶颈是数值计算，先把循环压进 C：`numpy` / `polars` 常常比多进程快一个数量级，而且没有进程管理和 pickle 的麻烦（`lesson5_cpu_scaling.py`）：

```python
import numpy as np

n = 20_000_000

# 先 % 1000 再平方求和：避免 int64 溢出（i*i 直接求和会静默回绕）
def py_loop() -> int:
    return sum((i * i) % 1000 for i in range(n))


def vec() -> int:
    a = np.arange(n, dtype=np.int64)
    return int(((a * a) % 1000).sum())
```

```
纯 Python 循环: 4.29s  结果 9230000000  (3 轮: 4.42 4.29 3.45)
numpy 向量化  : 0.37s  结果 9230000000  快 11.7x  (3 轮: 0.367 0.473 0.319)
```

顺手一个必须知道的坑：不取模直接 `(a*a).sum()`，真值是 `333333283333335000000`，远超 int64 上限 `9.22e18`，numpy 会**静默回绕**成错的数：

```
不取模的 (a*a).sum() = 1291890006563070912  ← 静默溢出，是错的
```

**先想 numpy，再想多进程。** 但 dtype 选错时，快是快，数不对。

---

### 5.4 竞态：`counter += 1` 不是原子操作

```python
counter = 0


def bump_racy() -> None:
    global counter
    for _ in range(10_000):
        tmp = counter
        time.sleep(0)          # 模拟被抢占
        counter = tmp + 1      # 读-改-写三步


def bump_locked(lock: threading.Lock) -> None:
    global counter
    for _ in range(10_000):
        with lock:
            counter += 1
```

```
无锁 4 线程累加 40000 次，实际 = 10768
加锁 4 线程累加 40000 次，实际 = 40000
```

**丢了约 3/4 的更新。** 看字节码就明白——`counter += 1` 在 3.13 里不是一条指令，而是**读、加、写**三步（`lesson5_concurrency.py` 的 `demo_race`）：

```python
import dis


def _one_bump() -> None:
    global counter
    counter += 1


print([(i.opname, i.argrepr) for i in dis.get_instructions(_one_bump)])
```

```
[('RESUME', ''), ('LOAD_GLOBAL', 'counter'), ('LOAD_CONST', '1'), ('BINARY_OP', '+='), ('STORE_GLOBAL', 'counter'), ('RETURN_CONST', 'None')]
```

`LOAD_GLOBAL` 把旧值读出来、`BINARY_OP` 加 1、`STORE_GLOBAL` 写回去，任意两步之间都可能被切走（3.10 及以前是 `LOAD` / `ADD` / `STORE` 三条，含义一样）。`time.sleep(0)` 让切换在这里必然发生；现实中的让出点是任何 I/O、任何耗时操作、以及解释器每 5ms 的强制切换。

**`collections.Counter` 也不是原子结构**——它只是 dict 的薄包装，`c["k"] += 1` 还是读-改-写三步。同一个模式测一遍（`bump_counter`）：

```
Counter 4 线程各 +10000，实际 = 11028（每次不同，但总 < 40000）
```

#### 修复三选一（都不是 `Counter`）

```python
# ① 互斥锁：简单，但一次只让一个线程进临界区
with lock:
    counter += 1

# ② 干脆不共享：任务切块各自算，主线程合并
chunks = [[...], [...], [...], [...]]
with ThreadPoolExecutor(max_workers=4) as ex:
    parts = list(ex.map(sum, chunks))
total = sum(parts)

# ③ 各线程把结果放进 queue.Queue / 直接 return，由单线程汇总
```

Kotlin 里 `@Volatile`、`AtomicInteger` 是标配，Python 对应 `threading.Lock`、`queue.Queue`。**没有 `synchronized` 关键字，锁必须自己拿。**

---

### 5.5 asyncio：一个线程 + 一个循环

```python
async def fetch_async(name, delay=0.5):
    await asyncio.sleep(delay)      # 挂起自己，把控制权还给循环
    return f"{name}:ok"


async def run_all():
    return await asyncio.gather(*(fetch_async(n) for n in "abc"))


asyncio.run(run_all())
```

心智模型：**事件循环是一个 `while True` 的任务队列**。每个 `await` 是"我要等，先挂起我，你去跑别人"。没有线程切换，没有锁竞争，因为同一时刻只有一个协程在跑。

#### 与 Kotlin 协程的对应关系

| Kotlin | Python asyncio | 备注 |
| --- | --- | --- |
| `suspend fun` | `async def` | 都是"可挂起"标记 |
| `x.await()` | `await x` | 一样 |
| `launch {}` | `asyncio.create_task(coro)` | 立刻排入循环 |
| `async {}` + `awaitAll()` | `asyncio.gather(*coros)` | gather 返回结果列表 |
| `coroutineScope {}` | `async with asyncio.TaskGroup()` | **首选**，异常自动传播并取消兄弟任务 |
| `withTimeout(1.seconds)` | `asyncio.timeout(1)` | 抛 `TimeoutError` |
| `withContext(Dispatchers.IO)` | `asyncio.to_thread(fn)` | 把阻塞调用丢线程池 |
| `Mutex().withLock {}` | `async with asyncio.Lock()` | |
| `Channel<T>` | `asyncio.Queue()` | |
| `runBlocking {}` | `asyncio.run(main())` | 只在入口用一次 |
| `job.cancel()` | `task.cancel()` | 内部抛 `CancelledError` |

> **最大的差别：Python 没有 `Dispatchers.Default`。** Kotlin 协程默认在多线程池调度，CPU 密集能真正并行；Python 的 asyncio 就是**一个线程**，任何 CPU 计算都会堵死整个循环。

#### 四个必须亲手踩一遍的坑（全部有复现）

复现脚本：`lesson5_async_gotchas.py`。

**坑 1：`gather` 必须在协程里调用。**

```python
try:
    asyncio.run(asyncio.gather(_one(), _one()))
except ValueError as e:
    print(f"ValueError: {e}")
```

```
ValueError: a coroutine was expected, got <_GatheringFuture pending>
```

（3.13 还会先打一句 `DeprecationWarning: There is no current event loop`，意思是 gather 在没有运行循环的顶层被调用了。）`gather()` 本身要在运行中的事件循环里才能工作，必须包一层 `async def`：

```python
async def main():
    await asyncio.gather(_one(), _one())
```

**坑 2：忘了 `await`。** 少一个 `await`，协程对象根本不执行，而且**默认不报错**，只在垃圾回收时给一条 `RuntimeWarning`：

```python
ran: list[str] = []

async def job() -> str:
    ran.append("真的跑了")
    return "done"

async def main() -> None:
    job()                  # 忘了 await：只是创建了协程对象，然后丢掉

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always", RuntimeWarning)
    asyncio.run(main())
    gc.collect()
print("ran =", ran)
print("RuntimeWarning:", [str(w.message) for w in caught if w.category is RuntimeWarning])
```

```
ran = []
RuntimeWarning: ["coroutine 'pitfall_2_forgot_await.<locals>.job' was never awaited"]
```

警告里的函数全名带 `<locals>`，正好帮你定位。建议开 `ruff` 的 `RUF006`（检查未 await 的协程）。

**坑 3：在 async 函数里调阻塞 API。** 生产事故第一名。挂一个每 10ms 打一次卡的心跳任务，看它在主任务"等 0.5s"期间还能打几次卡：

```python
async def _heartbeat(stop: asyncio.Event, gaps: list[float]) -> None:
    last = time.perf_counter()
    while not stop.is_set():
        await asyncio.sleep(0.01)
        now = time.perf_counter()
        gaps.append(now - last)
        last = now

async def _blocking_case(kind: str) -> None:
    stop = asyncio.Event()
    gaps: list[float] = []
    hb = asyncio.create_task(_heartbeat(stop, gaps))
    await asyncio.sleep(0)       # 让心跳任务先启动

    t = time.perf_counter()
    if kind == "block":
        time.sleep(0.5)                             # ✗ 阻塞事件循环
    elif kind == "await":
        await asyncio.sleep(0.5)                    # ✓ 挂起，循环继续
    else:
        await asyncio.to_thread(time.sleep, 0.5)    # ✓ 丢线程池
    el = time.perf_counter() - t

    stop.set()
    await hb
    print(f"{kind:<6} elapsed={el:.3f}s  ticks={len(gaps):<3} max_gap={max(gaps) * 1000:.0f}ms")
```

```
block  elapsed=0.500s  ticks=1   max_gap=500ms
await  elapsed=0.509s  ticks=32  max_gap=27ms
thread elapsed=0.507s  ticks=33  max_gap=16ms
```

三个版本主任务都花了约 0.5s，但 `block` 那 0.5s 里事件循环完全停摆：心跳只打了 1 次卡、间隔 500ms——放到线上，这 0.5s 里所有别的请求都进不来。`await asyncio.sleep` 和 `asyncio.to_thread` 期间心跳照常（毫秒级有抖动，`max_gap` 偶尔会到 27ms）。（Windows 定时器粒度 15.6ms，`sleep(0.01)` 实际约 0.016s，所以 0.5s 约 33 次而非 50 次。）

```python
async def handler():
    time.sleep(1)          # ✗ 整个事件循环停摆 1 秒
    requests.get(url)      # ✗ 同理

async def handler_ok():
    await asyncio.sleep(1)                        # ✓
    await asyncio.to_thread(requests.get, url)    # ✓
```

> **判断标准：函数体里出现的每个调用，要么是 `await` 的，要么是纯计算的。**

**坑 4：`asyncio.sleep(0)` 不是 `time.sleep(0)`**——它是"把控制权交还事件循环一次"。1M 次 `s += i * i` 的循环，分别不 await / 每 1000 次 / 每 10 次 `await asyncio.sleep(0)`，旁边挂一个 ticker：

```python
async def _ticker(ticks: list[int]) -> None:
    while True:
        ticks[0] += 1
        await asyncio.sleep(0.005)

async def _spin(n: int, yield_every: int) -> int:
    s = 0
    for i in range(n):
        s += i * i
        if yield_every and i % yield_every == 0:
            await asyncio.sleep(0)
    return s
```

```
every=0   :     40ms  yields=0       ticker ticks=0
every=1000:     69ms  yields=1000    ticker ticks=14
every=10  :    293ms  yields=100000  ticker ticks=59
```

两件事：① 它**确实会让出给别的协程**（ticker 从 0 次变成 14 / 59 次）——`time.sleep(0)` 让的是 OS 线程，`asyncio.sleep(0)` 让的是同一线程里的其他协程；② 但每次让位都要绕一圈事件循环（10 万次让位把 40ms 拖到 293ms，约 7 倍），而且**不会**把 GIL 交给别的线程、也不会让 CPU 计算变快。所以别指望在循环里撒 `sleep(0)` 去救一个 CPU 密集的 async 端点——CPU 活请丢 `to_thread` / 进程池。

#### 正向示范：`timeout` / `TaskGroup` / `to_thread`

3.11+ 的三个正解，摘自 `lesson5_concurrency.py` 的 `demo_async()`（下面的取消示范在 `lesson5_async_gotchas.py` 里）：

```python
async def timeout_demo() -> None:
    async def slow() -> None:
        await asyncio.sleep(1)

    try:
        async with asyncio.timeout(0.2):     # 0.2s 后取消并抛 TimeoutError
            await slow()
    except TimeoutError:
        print("timeout : 0.2s 后放弃等待")


async def taskgroup_demo() -> None:
    async def worker(i: int) -> int:
        await asyncio.sleep(0.1)
        return i * i

    t = time.perf_counter()
    async with asyncio.TaskGroup() as tg:    # 等价 Kotlin coroutineScope
        tasks = [tg.create_task(worker(i)) for i in range(5)]
    print(f"TaskGroup: {[t.result() for t in tasks]} 耗时 {time.perf_counter() - t:.2f}s")


async def to_thread_demo() -> None:
    t = time.perf_counter()
    await asyncio.gather(*(asyncio.to_thread(time.sleep, 0.2) for _ in range(5)))
    print(f"to_thread: 5 个 0.2s 阻塞调用共 {time.perf_counter() - t:.2f}s")
```

```
timeout : 0.2s 后放弃等待
TaskGroup: [0, 1, 4, 9, 16] 耗时 0.11s     ← 5 个 0.1s 任务并发
to_thread: 5 个 0.2s 阻塞调用共 0.20s        ← 线程池里真正并行
```

TaskGroup 最值钱的是**一个兄弟任务抛异常时自动取消其余任务**，不用手写一串 `cancel()`。加一个 0.05s 后炸掉的 `_boom()`，其余两个睡 10s 的兄弟任务立刻被取消：

```python
async def _sibling(tag: str, log: list[str]) -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        log.append(f"{tag} 被取消")
        raise

async def _boom() -> None:
    await asyncio.sleep(0.05)
    raise ValueError("boom")

async def cancel_demo() -> None:
    log: list[str] = []
    t = time.perf_counter()
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(_sibling("A", log))
            tg.create_task(_sibling("B", log))
            tg.create_task(_boom())
    except* ValueError as eg:
        print(f"捕获 ExceptionGroup: {eg.exceptions}（{time.perf_counter() - t:.2f}s 就返回，没等 10s）")
    print("兄弟任务日志:", log)
```

```
捕获 ExceptionGroup: (ValueError('boom'),)（0.06s 就返回，没等 10s）
兄弟任务日志: ['B 被取消', 'A 被取消']
```

`except*` 是 3.11 的异常组语法（第 2 课）；TaskGroup 会等所有子任务取消完毕，再把 `ExceptionGroup` 抛给外层。Kotlin 的 `coroutineScope` 同构。

---

### 5.6 GIL 的未来

3.13 起提供**实验性 free-threaded 构建**（PEP 703，`python3.13t`），3.14 转正式（PEP 779）。但目前：

- 默认分发的解释器**仍是 GIL 版本**
- 第三方 C 扩展需要专门编译才能受益，生态覆盖不完整
- 单线程性能有 5%~10% 损失

当前默认解释器可以直接问它：

```python
import sys
print(sys.version.split()[0], "| GIL 启用:", sys._is_gil_enabled())
```

```
3.13.14 | GIL 启用: True
```

（官方文档说明在 `python3.13t` 里这个函数返回 `False`；本机没装 free-threaded 构建，这一条未实测。）

> **结论：现在写代码仍然按 GIL 存在来设计。**

---

### 5.7 FastAPI 为什么能撑高并发

一句话：**它的整个调用链都是 `async` 的，一个 worker 进程可以同时挂起几千个请求。** 而同步 `def` 端点，FastAPI 会自动丢进线程池（anyio 默认上限 40 个线程）。

#### 实测：三种端点写法，10 个并发差 10 倍

`lesson5_fastapi_conc.py` 用 `httpx.ASGITransport` 在进程内直接打 ASGI 应用（不起 uvicorn、不含真实网络），每种端点睡 0.2s，同时发 10 个请求：

```python
from fastapi import FastAPI

DELAY = 0.2
app = FastAPI()

@app.get("/async-ok")
async def async_ok() -> dict[str, bool]:
    await asyncio.sleep(DELAY)      # ✓ 异步等待：挂起自己，让出事件循环
    return {"ok": True}

@app.get("/async-block")
async def async_block() -> dict[str, bool]:
    time.sleep(DELAY)               # ✗ 阻塞事件循环：这 0.2s 谁都进不来
    return {"ok": True}

@app.get("/sync")
def sync_ep() -> dict[str, bool]:
    time.sleep(DELAY)               # FastAPI 自动把同步 def 丢进线程池
    return {"ok": True}
```

```python
async def bench(client, path: str, n: int):
    t = time.perf_counter()
    rs = await asyncio.gather(*(client.get(path) for _ in range(n)))
    return time.perf_counter() - t, {r.status_code for r in rs}
```

```
anyio 默认线程池上限: 40
/async-ok    10 并发 × 0.2s -> 0.22s  {200}
/async-block 10 并发 × 0.2s -> 2.02s  {200}
/sync        10 并发 × 0.2s -> 0.23s  {200}
/sync        60 并发 × 0.2s -> 0.50s  {200}
```

- `/async-ok`：10 个请求只花 0.22s，事件循环里 10 个协程一起挂着 `await`，到点一起醒。
- `/async-block`：同样是 `async def`，里面一句 `time.sleep(0.2)` 不让出循环，10 个请求排成队，**2.02s ≈ 10 × 0.2s**。这就是坑 3 的线上版本。
- `/sync`：FastAPI 自动丢线程池（默认 40 个），10 并发 0.23s；60 并发 0.50s ≈ 两批（40 + 20）各 0.2s 加调度开销。线程池是有限的，超过 40 个并发请求就会排队。

| 方案 | 单进程并发量 | 瓶颈 |
| --- | --- | --- |
| Flask + gunicorn（同步） | 几十到几百 | 每请求一个线程，内存按线程涨 |
| FastAPI + uvicorn（异步） | 数千 | 事件循环单核，CPU 密集会拖垮全部 |
| FastAPI + 多 worker | 数千 × worker 数 | 内存 × worker 数 |

> 反过来说，**如果接口里全是 CPU 计算，别用 async**，用 `def` + 多 worker 更实际——FastAPI 会自动把同步 `def` 端点丢进线程池。

---

### 5.8 练习

1. 把 `demo_io` 里的 `fetch_sync` 改成 async 版，然后**故意**把 `await asyncio.sleep(delay)` 换成 `time.sleep(delay)`，实测耗时，解释为什么从 0.5s 变成 1.5s。
2. 用 `asyncio.Semaphore(2)` 限并发为 2，抓 10 个耗时 0.3s 的页面，要求总耗时接近 `ceil(10/2) * 0.3`。
3. 写一个 CPU 密集任务（2000 万以内质数个数），比较串行 / 线程池 / 进程池，并解释**为什么进程池第一次特别慢**。
4. 用 `asyncio.TaskGroup` + `asyncio.timeout` 实现：并发 5 个子任务，整体 1 秒超时，任意一个抛异常时其余全部取消。

> 参考答案见附录 A.5「第 5 课」。

> **本课结论：选型只看一句话——瓶颈在等 I/O 还是算 CPU？**
>
> - 等待 → `asyncio`（有 async 库）或线程池（只有阻塞库）
> - 计算 → 先想 numpy 向量化，再上多进程
> - 两者都有 → 异步入口 + 重计算丢 `to_thread` / 进程池
>
> **并发不是"更快的写法"，是"更贵的写法"。先测量，再优化。**

---

<a id="l6"></a>

## 第 6 课　标准库实战：写一个真能用的 CLI 工具

> 项目：`lesson6_project/`，一个 nginx 日志分析工具 `logscan`。**零依赖，全部标准库。**


> **学完能做到**：① 用 argparse 写出带子命令、退出码正确的 CLI；② 中文表格用 `east_asian_width` 对齐，不再靠 `len()`；③ datetime 全程 aware，不踩 naive 与 aware 混用的坑。

实际输出：

```
$ python -m logscan data/access.log -n 3
总请求数      2000
坏行数           2
5xx 比例     7.55%
延迟 avg    132.8ms
延迟 p95    452.2ms

状态码分布
  200     1556  ===============================
  404      125  ==
  304      119  ==
  500       78  =
  502       73  =
  301       26  =
  403       23  =

Top 3 路径
  /api/users    347
  /api/orders   336
  /health       331

按小时
  2026-12-03 09:00       701
  2026-12-03 10:00       720
  2026-12-03 11:00       579
```

> **为什么标准库值得单独一课**：pip 上的库都建在它上面，而线上排障时你手上往往只有标准库。**能只靠标准库解决问题的人，和必须靠搜索拼代码的人，是两个段位。**

### 6.1 `pathlib`：忘掉 `os.path`

| `os.path` 老写法                   | `pathlib`                              | 说明        |
| ------------------------------- | -------------------------------------- | --------- |
| `os.path.join(a, b)`            | `Path(a) / b`                          | `/` 运算符重载 |
| `os.path.exists(p)`             | `p.exists()`                           |           |
| `open(p).read()`                | `p.read_text(encoding="utf-8")`        |           |
| `os.path.basename(p)`           | `p.name`                               |           |
| `os.path.splitext(p)[1]`        | `p.suffix` / `p.suffixes`              |           |
| `os.path.dirname(p)`            | `p.parent` / `p.parents[1]`            |           |
| `os.walk(p)`                    | `p.rglob("*.log")`                     | 返回生成器     |
| `os.makedirs(p, exist_ok=True)` | `p.mkdir(parents=True, exist_ok=True)` |           |

本项目所有路径参数都是 `Path`：

```python
p.add_argument("logfile", type=Path, help="日志文件路径")
```

`type=Path` 让 argparse 直接帮你转换——**命令行参数永远是字符串，尽早转成目标类型**，这种"边界处转换"是 Python 工程化的核心习惯。

> **Windows 必读：`encoding="utf-8"` 一个字都不能省。**
>
> ```python
> path.open()                          # ✗ Windows 默认 GBK，读 UTF-8 立刻 UnicodeDecodeError
> path.open(encoding="utf-8")          # ✓
> ```
>
> 这是 Windows 上 Python 报错的第一大来源。彻底解决：设环境变量 `PYTHONUTF8=1`，或在 PyCharm 的 Run Configuration 里加。

### 6.2 `re`：命名分组是生产力

```python
LINE_RE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+) [^"]*" '
    r"(?P<status>\d{3}) (?P<size>\d+) (?P<latency>[\d.]+)"
)

m = LINE_RE.match(line)
g = m.groupdict()      # 直接拿 dict，不用数括号
```

四个要点：

1. **`(?P<name>...)` + `groupdict()`**，日志解析标配。
2. **`re.compile` 预编译**，循环里反复匹配快 2~3 倍。
3. **`match` 从头匹配，`search` 任意位置，`fullmatch` 整串**。
4. **`\S+` 比 `.+` 好**，因为 `.` 匹配空格，会吞掉后面字段导致回溯爆炸。

> 调试正则的笨办法但最有效：先 `print(repr(line))` 看真实字符，再逐段加 `(?P<...>)`。

### 6.3 `datetime`：naive 与 aware 是两条鸿沟

```python
TS_FORMAT = "%d/%b/%Y:%H:%M:%S %z"
ts = datetime.strptime("03/Dec/2026:09:00:00 +0800", TS_FORMAT)
# datetime(2026, 12, 3, 9, 0, tzinfo=timezone(timedelta(hours=8)))
```

`%z` 让结果带上 `tzinfo`，这叫 **aware datetime**。不带就是 **naive**。

> **核心规则：naive 和 aware 不能比较，直接 `TypeError`。**

```python
aware > datetime.now()                 # ✗ TypeError
aware > datetime.now(timezone.utc)     # ✓
```

| 场景            | 用什么                                        |
| ------------- | ------------------------------------------ |
| 记录事件时间（日志、DB） | 一律 aware，存 UTC                             |
| 展示给用户         | `dt.astimezone(ZoneInfo("Asia/Shanghai"))` |
| 计算间隔          | `dt2 - dt1` → `timedelta.total_seconds()`  |
| 只处理日期         | `date.today()`                             |

```python
from zoneinfo import ZoneInfo
now = datetime.now(ZoneInfo("Asia/Shanghai"))
```

`zoneinfo` 是 3.9+ 标准库，**不再需要 pytz**（老教程里的 `pytz.localize()` 已过时）。

本项目用 `r.ts.strftime("%Y-%m-%d %H:00")` 做按小时聚合——**strftime 当 groupby 的 key**，日志分析最常用的一招。

### 6.4 `json` 与 `csv`

```python
print(json.dumps(payload, ensure_ascii=False, indent=2))
```

- `ensure_ascii=False`：中文不转成 `\u4e2d`。**不加这个，中文结果全是转义乱码。**
- `indent=2`：便于人读；给机器消费时不要加。

CSV **必须交给 `csv` 模块**：

```python
writer = csv.writer(sys.stdout)
writer.writerow(["path", "count"])
writer.writerows((item["path"], item["count"]) for item in summary["top_paths"])
```

实测输出（注意自动加 `\r\n`，这是 CSV 规范）：

```
path,count
/api/users,347
/api/orders,336
/health,331
```

手写 `",".join(...)`，路径里一旦有逗号整个文件就错列。**解析和生成结构化格式，永远用官方模块。**

### 6.5 `logging`：`print` 是给调试，`logging` 是给运维

```python
logging.basicConfig(
    level=logging.DEBUG if verbose else logging.WARNING,
    format="%(levelname)s %(name)s: %(message)s",
    stream=sys.stderr,          # 关键：日志走 stderr，数据走 stdout
)
log = logging.getLogger("logscan")
log.debug("第 %d 行解析失败，已跳过", lineno)
```

实测 `-v` 模式（stderr，与表格输出互不干扰）：

```
DEBUG logscan: 第 501 行解析失败，已跳过
DEBUG logscan: 第 1201 行解析失败，已跳过
```

> **为什么要分 stdout / stderr**：这样 `python -m logscan x.log > report.txt` 时报告进文件、警告留屏幕；`2>/dev/null` 就能静默。用 `print` 打日志，这个能力直接没有。

四个必须知道的点：

1. **用 `%s` 占位而不是 f-string**：级别不够时不做格式化，f-string 会先算一遍。
2. **`basicConfig` 只在第一次调用生效**，要改配置用 `logging.getLogger().setLevel()`。
3. **模块级 logger 用 `getLogger(__name__)`**。
4. **级别语义**：DEBUG 开发细节 / INFO 正常流程 / WARNING 可恢复 / ERROR 本次操作失败 / CRITICAL 进程不能继续。

### 6.6 `argparse`：CLI 的正确开法

```python
p = argparse.ArgumentParser(
    prog="logscan",
    description="分析 nginx 访问日志：状态码、Top 路径、按小时分布、延迟分位。",
    epilog="示例: python -m logscan data/access.log -n 3 -f json",
)
p.add_argument("logfile", type=Path, help="日志文件路径")
p.add_argument("-n", "--top", type=int, default=5, metavar="N")
p.add_argument("-f", "--format", choices=["table", "json", "csv"], default="table")
p.add_argument("-v", "--verbose", action="store_true")
```

生成的帮助（自动来的，不用手写）：

```
usage: logscan [-h] [-n N] [-f {table,json,csv}] [-v] logfile

分析 nginx 访问日志：状态码、Top 路径、按小时分布、延迟分位。

positional arguments:
  logfile               日志文件路径

options:
  -h, --help            show this help message and exit
  -n, --top N           Top N 路径（默认 5）
  -f, --format {table,json,csv}
                        输出格式（默认 table）
  -v, --verbose         输出调试日志到 stderr
```

要点：

- **`choices` 自动校验**，传 `-f xml` 直接退出（码 2），一行判断都不用写
- **`action="store_true"`** 生成布尔开关
- **`metavar`** 只影响帮助里显示的名字
- **`main()` 返回 int 退出码**，`__main__.py` 里 `raise SystemExit(main())`

**退出码有语义：**

| 码 | 含义   | 本项目                    |
| - | ---- | ---------------------- |
| 0 | 成功   | 正常出报告                  |
| 1 | 运行失败 | 一条有效记录都没有              |
| 2 | 用法错误 | argparse 自动用；文件不存在也复用它 |

### 6.7 三个小工具

```python
from collections import Counter
from statistics import mean
import unicodedata

status = Counter(r.status for r in records)     # 计数 + most_common()
hours = Counter(r.ts.strftime("%H:00") for r in records)
mean(lat)

# 中文对齐：len("总请求数") == 4，但终端占 8 列
shown = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)
```

> **中文表格对齐**值得单独提：`f"{'总请求数':<10}"` 会错位，因为 `len()` 数字符（4），终端显示宽度是 8。用 `east_asian_width` 判断全角字符才是正解（代码在 `report.py` 的 `pad()`）。**这是我第一次跑表格时发现列不齐才补上的——先跑，再改，这是写 Python 的正常节奏。**

### 6.8 三个设计决策

这三条是"从脚本升级到工具"的分界线。

**① 坏的输入不抛异常，返回 `None` 并计数。**

```python
def parse_line(line: str) -> LogRecord | None:
    m = LINE_RE.match(line)
    if m is None:
        return None            # 而不是 raise
```

日志里必然有脏数据（nginx 重启截断的半行、二进制混入）。**一行坏数据不该让整个分析任务挂掉**，但也不能静默吞掉——所以统计 `bad_lines` 并打印。**容错 + 可见**。

**② 惰性读取，内存与文件大小无关。**

```python
def iter_records(path: Path) -> Iterator[LogRecord | None]:
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            yield parse_line(line.rstrip("\n"))
```

几个 G 的日志也能一次跑完。


**③ 统计与渲染分离。**

`summarize()` 返回纯 dict，`render_table()` / json / csv 三种渲染各自独立。加一种输出格式不用动统计逻辑，加一项统计不用动三种渲染。

> **这是唯一能防止 CLI 工具长成 800 行 main 函数的结构。**

### 6.9 练习

1. **加时间过滤**：`--since` / `--until`，用 aware datetime，缺时区默认 `Asia/Shanghai`，`since > until` 时报用法错误（退出码 2）。
2. **加 gzip 支持**：`.gz` 用 `gzip.open` 读，要求改完后 `iter_records` 的调用方一行不动（提示：按 `path.suffix` 在函数内分派）。
3. **加子命令**：现在行为放进 `logscan stats`，再加 `logscan tail -n 20`，用 `add_subparsers`。
4. **补测试**：给 `parse_line` 和 `percentile` 写 pytest，覆盖正常行、缺字段、时间格式错、空输入。

> **本课结论**：Python 的生产力不在语法糖，在于你知道标准库替你做了多少事。
>
> **判断一个 Python 程序员是否上手，有个简单标准：看他写脚本时是先 import，还是先搜索第三方库。**

---

<a id="l7"></a>

## 第 7 课　FastAPI 后端：分层、校验、依赖注入

> **验证边界**：业务层与 HTTP 层都已实跑。本机 `fastapi 0.168.3` + `httpx 0.29.0`，在 `lesson7_api` 下执行 `python -m pytest -q` → **9 passed**（另有 5 条 StarletteDeprecationWarning，不影响结果）。


> **学完能做到**：① router / service / repo 三层分得开，`service.py` 里没有一行 `import fastapi`；② Pydantic 入出参分离，`response_model` 能把敏感字段挡在外面；③ 测试里用 `dependency_overrides` 换掉真实依赖，不改业务代码。

业务层实跑输出：

```
create: Task(id=1, title='写周报', status=<TaskStatus.TODO: 'todo'>, priority=2, ...)
状态流转 -> done
冲突: 不能从 done 变为 todo
分页 limit=2 offset=4 -> ['t3', 't4']
未找到: 任务 99 不存在
校验: 标题不能为空
业务层全部断言通过
```

> **注意业务层一行都没 import fastapi** —— 这不是巧合，是本课第一个设计决策。

### 7.1 项目结构

```
lesson7_api/
├── pyproject.toml
├── Dockerfile
├── app/
│   ├── main.py            # 应用工厂：lifespan、异常处理器
│   ├── models.py          # 领域对象（dataclass），无框架依赖
│   ├── repo.py            # 仓储：Protocol + 内存实现
│   ├── service.py         # 业务规则，无框架依赖
│   ├── schemas.py         # Pydantic 请求/响应模型
│   ├── deps.py            # 依赖注入
│   └── routers/tasks.py   # 路由，只做协议转换
└── tests/
    ├── test_service.py    # 纯单元测试，不需要起服务
    └── test_api.py        # TestClient 集成测试
```

```bash
uv add fastapi "uvicorn[standard]"
uv add --dev pytest httpx
uv run uvicorn app.main:app --reload --port 8000
# 打开 http://127.0.0.1:8000/docs
```

### 7.2 分层：路由里只做三件事

```python
@router.put("/{task_id}/status", response_model=TaskOut, summary="变更状态")
def change_status(task_id: int, payload: TaskStatusUpdate, svc: ServiceDep) -> TaskOut:
    return TaskOut.model_validate(svc.change_status(task_id, payload.status))
```

**收参数 → 调 service → 转出参。** 不写业务判断、不写 SQL、不写日志细节。

```python
ALLOWED = {
    (TaskStatus.TODO, TaskStatus.DOING),
    (TaskStatus.TODO, TaskStatus.DONE),
    (TaskStatus.DOING, TaskStatus.DONE),
}

def change_status(self, task_id: int, new: TaskStatus) -> Task:
    task = self._require(task_id)
    if task.status == new:
        return task
    if (task.status, new) not in ALLOWED:
        raise InvalidTransition(f"不能从 {task.status} 变为 {new}")
    return self._repo.update(replace(task, status=new))
```

> **为什么坚持这样分**：`service.py` 不 import fastapi，测试它就是普通函数调用，秒级跑完，不用起服务器、不用 mock HTTP。写 Spring Boot 时把逻辑放 `@Service` 而不是 Controller，是同一个理由——只是 Python 里没有容器帮你强制，全靠纪律。

仓储用 `Protocol` 定义契约（第 3 课的知识点）：

```python
class TaskRepo(Protocol):
    def add(self, task: Task) -> Task: ...
    def get(self, task_id: int) -> Task | None: ...
    def list(self, status, limit, offset) -> list[Task]: ...
```

换成 PostgreSQL 时只写一个 `PgTaskRepo` 实现这五个方法，`TaskService` 一个字都不用改。

### 7.3 Pydantic v2：入参和出参必须分开

```python
class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100, description="任务标题")
    priority: int = Field(default=3, ge=1, le=5)
    due: date | None = None

class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    status: TaskStatus
    priority: int
    due: date | None
    created_at: datetime
```

**① 校验是声明式的，不用写 if。**

```json
{
  "detail": [
    {"type": "string_too_short", "loc": ["body", "title"], "msg": "String should have at least 1 character"},
    {"type": "less_than_equal", "loc": ["body", "priority"], "msg": "Input should be less than or equal to 5"}
  ]
}
```

返回 **422**（不是 400），前端能按 `loc[-1]` 直接定位字段。**这套错误格式是免费的**——Spring Boot 里配 `MethodArgumentNotValidException` 处理器要写的那些代码，这里零行。

**② `TaskOut` 不是 `TaskCreate` 加几个字段。** 入参是"用户能提交什么"，出参是"系统承诺返回什么"，生命周期和变更频率完全不同。混用早晚出现"用户能传 `created_at`"或者"内部字段漏给前端"。

**③ `response_model` 是过滤器。** 即使 return 了整个 ORM 对象，也只输出模型里声明的字段——**这是防止密码哈希泄漏的最后一道闸**。

`from_attributes=True` 让 `TaskOut.model_validate(dataclass_obj)` 直接可用，省掉手写字段搬运。

### 7.4 参数：`Annotated` 是当前推荐写法

```python
def list_tasks(
    svc: ServiceDep,
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[TaskOut]:
```

老写法 `limit: int = Query(20, ge=1)` 还能用，但 `Annotated` 是官方推荐——好处是**类型注解和校验规则分离**，函数签名在 IDE 里依然是纯类型。

三个易错点：

1. **路径参数名要和 `{task_id}` 一致**，否则会变成查询参数 `?task_id=1`
2. **Pydantic 模型的字段名不能和路径参数冲突**
3. **变量名不能叫 `status`**（会遮蔽 `fastapi.status` 常量模块），所以用 `alias="status"` 映射

### 7.5 依赖注入：`Depends` 就是带缓存的工厂函数

```python
def get_repo(request: Request) -> TaskRepo:
    return request.app.state.repo          # lifespan 里初始化

RepoDep = Annotated[TaskRepo, Depends(get_repo)]

def get_service(repo: RepoDep) -> TaskService:
    return TaskService(repo)

ServiceDep = Annotated[TaskService, Depends(get_service)]
```

|           | Spring Boot / Koin      | FastAPI `Depends`                           |
| --------- | ----------------------- | ------------------------------------------- |
| Bean 生命周期 | 单例，容器管理                 | **每次请求都调用**函数                               |
| 同请求内复用    | 天然单例                    | 默认缓存（`use_cache=True`）                      |
| 声明方式      | 注解 + 容器扫描               | 函数签名参数                                      |
| 替换实现      | `@Profile` / `@Primary` | `app.dependency_overrides[get_repo] = fake` |
| 启动开销      | 反射 + 代理                 | 几乎为零                                        |

> **"每次请求都调用"是好事**：依赖函数可以读 `Request`（拿 header、当前用户、trace id），每次都是新的。要单例就自己存 `app.state` 里——所以 `get_repo` 读的是 `app.state.repo`，而不是在里面 `new`。

测试里替换依赖，一行搞定：

```python
app.dependency_overrides[get_repo] = lambda: FakeRepo()
```

比 Mockito 的 `@MockBean` 轻得多，也不用 `@SpringBootTest` 起整个容器。

`lifespan` 里放资源初始化：

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.repo = InMemoryTaskRepo()
    # 生产：app.state.pool = await asyncpg.create_pool(dsn)
    yield
    # 关闭：await app.state.pool.close()
```

> **为什么不用 `@app.on_event("startup")`**：那个 API 已废弃，`lifespan` 是 0.93+ 的唯一正解，且它是标准 async context manager，异常处理和清理顺序都有保证。

### 7.6 异常：领域异常 → HTTP 状态码，只在一处转换

`service.py` 抛领域异常，**不知道 HTTP 存在**：

```python
class TaskNotFound(LookupError): ...
class InvalidTransition(ValueError): ...
```

在 `main.py` 统一翻译：

```python
@app.exception_handler(TaskNotFound)
async def handle_not_found(_: Request, exc: TaskNotFound) -> JSONResponse:
    body = ErrorOut(code="not_found", detail=str(exc)).model_dump(mode="json")
    return JSONResponse(status_code=404, content=body)
```

最终响应：

```json
{"code": "invalid_transition", "detail": "不能从 done 变为 todo"}
```

> 比默认的 `{"detail": "..."}` 好在：客户端能按 `code` 程序判断，不用匹配字符串；`detail` 留给人和日志。

**状态码语义别混：**

| 场景        | 码               |
| --------- | --------------- |
| 资源不存在     | 404             |
| 入参格式错     | 422（FastAPI 默认） |
| 业务规则冲突    | 409             |
| 未登录 / 无权限 | 401 / 403       |
| 服务端 bug   | 500（别手动返回，让它抛）  |

### 7.7 同步还是异步——本课最重要的一节

FastAPI 有个容易踩的隐式行为：

- **`def` 端点 → 自动丢进线程池（AnyIO，默认 40 线程）**
- **`async def` 端点 → 直接在事件循环里跑，一个阻塞调用就堵死整个进程**

```python
# ✓ 同步驱动，FastAPI 自动用线程池
@router.get("/a")
def a() -> dict:
    return requests.get("https://x").json()

# ✓ 全异步链路
@router.get("/b")
async def b() -> dict:
    async with httpx.AsyncClient() as c:
        r = await c.get("https://x")
    return r.json()

# ✗ 灾难：async 里调阻塞库
@router.get("/c")
async def c() -> dict:
    return requests.get("https://x").json()
```

> **判断规则只有一条：看你的数据库/HTTP 客户端是同步还是异步。**

| 驱动                                     | 端点写法        | 并发模型        |
| -------------------------------------- | ----------- | ----------- |
| `psycopg2` / `pymysql` / SQLAlchemy 同步 | `def`       | 线程池，40 并发上限 |
| `asyncpg` / SQLAlchemy 2.0 async       | `async def` | 事件循环，数千并发   |
| `requests`                             | `def`       | 线程池         |
| `httpx.AsyncClient`                    | `async def` | 事件循环        |

**别混。** `async def` + 同步驱动是最常见的翻车组合，`/docs` 里看不出异常，压测一上就全站超时。

### 7.8 测试：不用起服务器

```python
def test_full_flow() -> None:
    with TestClient(app) as client:          # with 才会触发 lifespan
        r = client.post("/tasks", json={"title": "写周报", "priority": 2})
        assert r.status_code == 201

        r = client.put("/tasks/1/status", json={"status": "todo"})
        assert r.status_code == 409
```

两个要点：

1. **`with TestClient(app)`**：不加 `with` 不执行 lifespan，`app.state.repo` 不存在，第一个请求就 500。
2. **每个用例共享同一个 app 实例** → 数据跨用例污染。真实项目用 fixture 重建：

```python
@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c
```

### 7.9 部署

```bash
# 开发
uv run uvicorn app.main:app --reload

# 生产：worker 数 ≈ CPU 核数
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

> **`--workers` 和 `--reload` 不能同时用**，且多 worker 时每个进程有自己的 `app.state`——内存仓储会变成 4 份。这就是为什么内存存储只能用于演示。

```dockerfile
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY app ./app
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 7.10 对照表：Spring Boot / Ktor → FastAPI

| Spring Boot           | Ktor                | FastAPI                   |
| --------------------- | ------------------- | ------------------------- |
| `@RestController`     | `routing { }`       | `APIRouter`               |
| `@GetMapping("/x")`   | `get("/x") { }`     | `@router.get("/x")`       |
| `@RequestBody @Valid` | `call.receive<T>()` | Pydantic 参数 + 自动 422      |
| `@PathVariable`       | `call.parameters`   | 路径参数同名匹配                  |
| `@RequestParam`       | `queryParameters`   | `Annotated[..., Query()]` |
| `@Autowired`          | Koin `inject()`     | `Depends()`               |
| `@ExceptionHandler`   | `StatusPages`       | `app.exception_handler`   |
| `application.yml`     | `application.conf`  | `pydantic-settings`       |
| `@Transactional`      | 手写                  | 手写（依赖里开事务）                |
| springdoc-openapi     | 需插件                 | 内置 `/docs`                |
| `@SpringBootTest`     | `testApplication`   | `TestClient(app)`         |

### 7.11 练习

1. **修 bug**：`tests/test_api.py` 的 `test_pagination` 会因用例间数据污染失败。用 fixture 给每个用例干净的 repo，并验证 `total` 字段（现在返回当前页长度，不是总数——一并修掉）。
2. **换存储**：用 SQLite + `sqlite3` 标准库写 `SqliteTaskRepo`，实现 `TaskRepo` 协议。要求 `service.py` 和所有测试**一行不改**。这是分层是否真的做对的试金石。
3. **加过滤**：`GET /tasks` 支持 `?priority_lte=2` 和 `?due_before=2026-12-31`，用 `Annotated` 加约束并补测试。
4. **加鉴权**：用 `Depends` 写 `get_current_user`，从 `Authorization: Bearer <token>` 读 token，无效抛 `HTTPException(401)`。先固定 token 打通链路，再换 `PyJWT`。

> **本课结论**：FastAPI 的"快"不是运行快，是删掉样板代码后你能专注业务。但这份自由有代价——没有容器强制分层、没有编译器强制类型、没有事务注解，**一切靠目录结构和纪律**。
>
> 一个能活十年的 FastAPI 项目，结构一定是：`router` 只做协议转换 → `service` 装业务规则且不 import 框架 → `repo` 定义协议且可替换。

---

<a id="l8"></a>

## 第 8 课　爬虫与本地脚本

> 为了可重复、不依赖外网站点，在本机起了一个**带人为延迟的本地站点**，把整条链路真实跑通。换真实站点时只改起始 URL。


> **学完能做到**：① 写爬虫的第一行代码是读 `robots.txt`，并且能处理小数 `Crawl-delay`；② 断点续爬用 `queue` / `seen` / `data` 三个集合，状态文件原子替换；③ 限速是全局的，`sleep` 放在锁外。

```
lesson8_crawler/
├── make_site.py     # 生成 33 个页面的测试站点
├── serve.py         # 本地 HTTP 服务（每请求 sleep 0.05s，模拟 RTT）
├── crawler.py       # 串行版：robots + 重试 + 断点续爬（约 320 行）
├── crawl_fast.py    # 并发版：线程池 + 全局限速
└── out/             # 落盘产物
```


### 8.1 合规先说，这不是免责声明

| 事项           | 界限                                                     |
| ------------ | ------------------------------------------------------ |
| `robots.txt` | 是**行业约定**，不是法律。但违反它绕封禁，会被认定为"破坏计算机信息系统"的证据             |
| 数据性质         | 公开数据可抓；**个人隐私、付费内容、需登录才能看的**，抓了就违法（《个人信息保护法》《反不正当竞争法》） |
| 请求频率         | 把对方服务器打挂 = 破坏生产经营。**刑事风险，不是民事**                        |
| 用途           | 自己研究 vs 商业转售，性质完全不同。抓取后原样转载还涉及著作权                      |

**可执行的自我检查清单：**

1. 先看 `robots.txt`，`Disallow` 的目录一个都不碰
2. UA 里写清楚身份和联系方式（`StudyBot/1.0 (+url)`），别伪装成浏览器
3. 遵守 `Crawl-delay`，没有就自己定 1 req/s 起
4. 只抓公开页面，不绕登录、不破验证码、不逆向加密参数
5. 数据只做分析，不整站镜像转售
6. 对方明确拒绝（403/429 持续）就停，别换 IP 硬上

> **这一课所有代码都是按"会被对方接受"的标准写的**——限速、重试退避、robots 优先。

### 8.2 为什么先自建站点

爬虫开发 80% 的时间在调试"我的解析对不对"和"我的状态机对不对"，而不是在跟目标站点搏斗。

自建站点的三个好处：

- 可以**故意放脏数据**（半行 HTML、缺字段、非 UTF-8、404 链接）
- 可以**固定结构**，改解析器时不会被对方改版打断
- 可以**量出真实耗时**（`serve.py` 每请求 sleep 0.05s，模拟 RTT）

```bash
python make_site.py
python serve.py --port 8765 --delay 0.05     # 另开一个终端
python crawler.py http://127.0.0.1:8765/ -n 40 -o out/products.csv
```

生成的结构：

```
index.html  page2.html  page3.html            # 3 个列表页
items/item-1.html ... item-30.html            # 30 个详情页
private/secret.html                           # robots 禁抓，用来测合规
robots.txt                                    # Disallow: /private/ + Crawl-delay: 0.05
```

### 8.3 `robots.txt`：标准库有三个坑（都实测过）

**坑 1：小数 `Crawl-delay` 被静默丢弃。**

```
Crawl-delay: 1     -> crawl_delay() = 1
Crawl-delay: 0.05  -> crawl_delay() = None     ← 解析失败，不报错
Crawl-delay: 2     -> crawl_delay() = 2
```

标准库内部用 `int()` 解析这个值（`Entry.delay` 是 `int`），小数抛 `ValueError` 被吞掉，返回 `None`。**而 `Crawl-delay: 0.5` 在真实站点里非常常见。**

```python
@staticmethod
def _parse_crawl_delay(text: str) -> float:
    for line in text.splitlines():
        key, _, value = line.partition(":")
        if key.strip().lower() == "crawl-delay":
            return float(value.strip())    # 自己用 float
    return 0.0
```

**坑 2：`read()` 失败时 `can_fetch()` 返回 `False`——全站禁止。**

`RobotFileParser` 内部有 `mtime` 标记，没成功解析过就一律拒绝。网络抖一下，整个爬虫一页都抓不到，而且**报错信息是"robots.txt 禁止，跳过"，看起来像对方禁止你**。

```python
try:
    ...读取 robots.txt...
except HTTPError as e:
    if e.code == 404:
        log.info("站点没有 robots.txt，视为全站允许")
        return                          # 保持 self.robots = None
    log.warning("robots.txt 返回 %s，保守起见按全站禁止处理", e.code)
    self.robots = rp                    # 5xx/403 → 全禁
    return
except (URLError, OSError) as e:
    log.warning("robots.txt 读不到（%s），本次允许但强制降速", e)
    self.delay = max(self.delay, 1.0)   # 网络问题 → 允许但降速
    return
```

> **404 按允许、5xx 按禁止、网络错误按允许+降速**，这是社区通行判断。核心思想：**不要因为读不到规则就假装没有规则，也不要因为一次抖动就完全放弃。**

**坑 3：被禁 URL 会反复入队。**

第一版写的是：

```python
if not self.allowed(url):
    log.info("robots.txt 禁止，跳过：%s", url)
    continue          # ← 没记入 seen
```

结果 `private/secret.html` 在 3 个列表页上都有链接，日志被打了好几次。修法是 `self.seen.add(url)` 之后再跳过。

### 8.4 请求层：`urllib` 够用，但要补三件事

**① UA 与超时**

```python
req = Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
with urlopen(req, timeout=10.0) as resp:
    ...
```

默认 UA 是 `Python-urllib/3.13`，很多站点直接 403。**超时必写**——不写就是永久挂起。

**② 重试与指数退避**

```python
for attempt in range(1, self.retries + 1):
    try:
        ...
    except HTTPError as e:
        if e.code in (429, 503) and attempt < self.retries:
            wait = float(e.headers.get("Retry-After") or 2**attempt)
            time.sleep(wait)
            continue
        if e.code >= 500 and attempt < self.retries:
            time.sleep(2**attempt)
            continue
        return ""
    except (URLError, TimeoutError) as e:
        if attempt < self.retries:
            time.sleep(2**attempt)       # 1s, 2s, 4s
            continue
        return ""
```

三个细节：

- **`429` / `503` 优先读 `Retry-After` 头**，对方明确告诉你要等多久
- **`5xx` 重试，`4xx` 不重试**（除 429）。404 重试十次还是 404，403 重试只会让对方更烦
- **退避必须指数**。固定 1s 重试 3 次，对已过载的服务器等于 ddos

**③ 只收 `text/html`**

```python
ctype = resp.headers.get("Content-Type", "")
if "text/html" not in ctype:
    return ""
```

不加这个判断，会把 PDF、图片、zip 读进内存再当 HTML 解析——遇到一个 200MB 的视频文件就爆了。

`requests` 版对应写法：

```python
s = requests.Session()
s.headers["User-Agent"] = UA
r = s.get(url, timeout=10)
r.raise_for_status()
r.encoding = r.apparent_encoding      # 中文站点常需这行
```

`Session` 复用 TCP 连接，比每次 `urlopen` 快 2~3 倍。

### 8.5 解析层：先问"要几个字段"

| 需求                     | 用什么                        | 依赖        |
| ---------------------- | -------------------------- | --------- |
| 只要 3~5 个固定字段，结构稳定      | `html.parser.HTMLParser`   | 标准库 ✓     |
| 复杂 CSS 选择器、要容错         | `BeautifulSoup` + `lxml`   | pip       |
| 数据在 `<script>` 里的 JSON | `re` 抠 JSON → `json.loads` | 标准库 ✓     |
| 需要执行 JS                | `Playwright`               | pip + 浏览器 |
| 百万页规模                  | `lxml` + `XPath`           | pip       |

本项目只要 3 个字段：

```python
class PageParser(HTMLParser):
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"] or "")
        elif tag == "h1":
            self._want, self._buf = "title", []
        elif tag == "span" and "price" in (a.get("class") or ""):
            self._want, self._buf = "price", []

    def handle_data(self, data):
        if self._want:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._want == "title" and tag == "h1":
            self.title = "".join(self._buf).strip()
            self._want = None
```

`HTMLParser` 是**流式**的，不建 DOM 树，内存恒定——这点比 `BeautifulSoup` 强。代价是你要自己管状态机。

**反面教材：**

```python
re.search(r'<h1>(.*?)</h1>', html)     # ✗ 遇到 <h1 class="x"> 就废
```

HTML 不是正则语言（嵌套结构 + 属性顺序任意 + 自闭合）。**能跑 99% 的情况，然后在你上线后崩在那 1% 上。**

**例外**：目标是 `<script id="__NEXT_DATA__">{...}</script>` 这种单行 JSON 时，用正则抠出来反而最稳——因为你在解析 JSON 而不是 HTML。

### 8.6 落盘：JSONL 是落地层，CSV 是导出层

**错误做法**——一边抓一边往 CSV 追加：

```python
with open("out.csv", "a") as f:
    f.write(f"{url},{title},{price}\n")     # ✗ 标题里有逗号或换行 → 错列
```

**正确做法——两层：**

```python
def _append_product(self, product: Product) -> None:
    """抓一条落一条，UTF-8，一行一个 JSON。"""
    self.data_file.parent.mkdir(parents=True, exist_ok=True)
    with self.data_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(product), ensure_ascii=False) + "\n")

def export_csv(data_file: Path, out: Path) -> int:
    rows: dict[str, dict[str, str]] = {}
    for line in data_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        rows[item["url"]] = item        # 同 URL 后者覆盖前者 → 天然去重
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["url", "title", "price"])
        writer.writerows((r["url"], r["title"], r["price"]) for r in rows.values())
    return len(rows)
```

四个理由：

1. **JSONL 每行独立**，写坏了只坏一行；CSV 错一个引号整个文件报废
2. **JSONL 天然带类型**，`price` 想改 `Decimal` 直接改
3. **JSONL 可追加、可去重、可重放**——导出时按 URL 覆盖，重复抓取自动合并
4. **`encoding="utf-8-sig"`** 加 BOM，Excel 双击不乱码（实测前 3 字节 `ef bb bf`）

实测产物：

```
--- CSV（31 行含表头）---
url,title,price
http://127.0.0.1:8765/items/item-1.html,商品 1 号,¥13.50
http://127.0.0.1:8765/items/item-2.html,商品 2 号,¥26.50

--- JSONL（30 行，无表头）---
{"url": "http://127.0.0.1:8765/items/item-1.html", "title": "商品 1 号", "price": "¥13.50"}
```

> **JSONL 行数可能比 CSV 多**（重复抓取会多行），导出时去重。这就是为什么不能直接往最终文件里写。

### 8.7 断点续爬：我在这里踩了个真坑

**错误设计：「已发现」当成「已抓取」**

第一版把所有见过的 URL 都塞进 `seen`，包括从列表页上发现的**还没抓的**链接：

```
第一次跑 -n 8：抓了 8 页，seen 里已经有 33 个 URL（含 25 个只发现未抓的）
第二次跑 -n 40：队列里剩下的 URL 全部 in seen → 全部跳过 → 只抓了 1 页就结束
```

**现象**：断点续爬"成功"了，但只抓了 1 页，不报错。这种 bug 最恶心——它不崩，它只是悄悄少干活。

**正确设计：三个独立集合**

```
queue  : 待抓队列 [(url, depth)]      ← 持久化
seen   : 已成功抓取的 URL              ← 持久化
data   : 已抓到的数据（JSONL）          ← 追加写，不参与判断
```

规则：

- 发现新链接 → 只进 `queue`，不进 `seen`
- **抓取成功之后**才 `seen.add(url)`
- 失败 / robots 拒绝 → 进 `seen`（避免反复重试），但不入 `data`

```python
while self.queue and pages < self.max_pages:
    url, depth = self.queue.popleft()
    if url in self.seen:
        continue
    if not self.allowed(url):
        self.seen.add(url)          # 记住它，别再试
        continue

    html = self.fetch(url)
    if not html:
        continue                    # 失败：不入 seen，下轮会重试
    self.seen.add(url)              # 成功才入 seen
    pages += 1
    ...解析、落盘...
    self._save_state()              # 每页存一次，随时可中断
```

**状态文件必须原子写：**

```python
def _save_state(self) -> None:
    tmp = self.state_file.with_suffix(self.state_file.suffix + ".tmp")
    payload = {"seen": sorted(self.seen), "queue": [list(x) for x in self.queue]}
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    tmp.replace(self.state_file)    # 原子替换
```

直接写目标文件，写到一半 Ctrl+C / 断电 → 半截 JSON → 下次启动解析失败，全部进度丢失。`Path.replace()` 在 Windows 上是原子操作（底层 `MoveFileEx`）。**这是所有"状态持久化"的标准写法。**

**实测三段式：**

```bash
$ python crawler.py http://127.0.0.1:8765/ -n 8 -o out/p.csv
本轮抓取 8 页，耗时 2.35s
累计商品 7 条 -> out\p.csv
仍有 14 个 URL 待抓，再次运行可继续

$ python crawler.py http://127.0.0.1:8765/ -n 40 -o out/p.csv
本轮抓取 26 页，耗时 7.37s
累计商品 30 条 -> out\p.csv

$ python crawler.py http://127.0.0.1:8765/ -n 40 -o out/p.csv
本轮抓取 0 页，耗时 0.02s
累计商品 30 条 -> out\p.csv
```

| 轮次    | 本轮抓取 | 耗时        | 累计商品 |
| ----- | ---- | --------- | ---- |
| 第 1 次 | 8 页  | 2.35s     | 7 条  |
| 第 2 次 | 26 页 | 7.37s     | 30 条 |
| 第 3 次 | 0 页  | **0.02s** | 30 条 |

8 + 26 = 34 页，30 条商品（列表页没有价格，不进数据），状态 `seen=35, queue=0`（35 = 34 个已抓 + 1 个 robots 拒绝的）。

> **第三次 0.02s 是这套设计最好的证明：它不用发任何请求就知道干完了。**

### 8.8 并发：只能重叠等待，不能突破限速

| 模式                    | 页数 | 耗时        | 加速比      |
| --------------------- | -- | --------- | -------- |
| 串行（robots 限速 0.05s/页） | 34 | 4.70s     | 1.0×     |
| 8 线程并发（全局限速 20 req/s） | 34 | **1.92s** | **2.4×** |

**为什么不是 8 倍**：`robots.txt` 写了 `Crawl-delay: 0.05`，即上限 20 req/s。34 ÷ 20 = 1.7s 是物理下限，实测 1.92s 已经很接近。

> **并发度由"等待时间"决定，上限由"限速"决定。**
>
> - 服务端响应 200ms，要 20 req/s → 需要 4 个并发才能吃满
> - 服务端响应 20ms，20 req/s → 1 个线程就够了

把 `--qps` 故意调到 500 验证 clamp：

```
$ python crawl_fast.py http://127.0.0.1:8765/ -w 16 --qps 500
WARNING --qps=500 超过 robots 允许的 20，已降为 20
INFO 并发 16 线程，全局上限 20.0 req/s
本轮抓取 34 页，耗时 1.90s
```

**16 个线程没有变快，因为瓶颈在限速不在并发。**

**全局限速器（必须写对）：**

```python
class RateLimiter:
    """任意两次请求的发起间隔 >= 1/qps。"""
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
            time.sleep(wait)          # 关键：sleep 在锁外
```

三个要点：

1. **`time.monotonic()` 不是 `time.time()`**——后者会被 NTP 校时影响
2. **`sleep` 必须在锁外**，否则所有线程排队睡觉，退化成串行
3. **预留未来的时间片**（`+gap`）而不是"睡完再算"，避免并发请求挤在一起


> **别用 `time.sleep(1/qps)` 散在每个线程里。** 8 个线程各睡 0.05s，实际 QPS 是 160 不是 20——**限速必须是全局的**。

**并发版的代价：做不了断点续爬。** `crawl_fast.py` 明确不做状态持久化：`seen` / `queue` 会被多线程同时改，加锁能解决，但**顺序和深度语义会乱**（BFS 分层在并发下失真）。

真实项目的做法：**状态外置到 Redis / SQLite**，用 `SET NX` 或唯一索引去重，多个 worker 共享。这是"单机脚本"和"分布式爬虫"的分界线。

### 8.9 一个故意没修的坑：URL 规范化

实测抓了 **34 页**，但站点只有 **33 个可抓页面**。多出来的：

```
http://127.0.0.1:8765/            ← 起始 URL
http://127.0.0.1:8765/index.html  ← 从"第 1 页"链接发现
```

**同一个内容，两个 URL，抓了两遍。** 真实站点上会放大十倍：`?utm_source=x`、`?page=1` 和 `/`、`#anchor`、大小写、末尾斜杠……

```python
def normalize(url: str) -> str:
    p = urlparse(url)
    path = p.path or "/"
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    return urlunparse((p.scheme, p.netloc.lower(), path, "", "", ""))  # 扔掉 query 和 fragment
```

> **注意 `query` 不能一律扔掉**——分页 `?page=2` 就靠 query 区分。真实项目的规则是"白名单保留参数"，不是无脑清空。这个故意留作练习，因为"什么该保留"是业务判断，没有通用答案。

### 8.10 本地脚本的两件收尾事

**打包成 exe（未实测，沙箱装不了 pyinstaller）**

```bash
uv add --dev pyinstaller
uv run pyinstaller --onefile --name logscan crawler.py
# 产物：dist/logscan.exe
```

三个坑：

1. **`--onefile` 启动慢**（每次解压到临时目录），给别人用建议 `--onedir`
2. **路径基准变了**：exe 里 `__file__` 指向临时解压目录，用 `Path(sys.executable).parent` 或 `sys._MEIPASS`
3. **杀毒软件误报**：加壳的 exe 十有八九被 Defender 拦。**很多场景下 `.py` + `.bat` 比 exe 更省事**

```bat
@echo off
cd /d "%~dp0"
python crawler.py %*
pause
```

**定时运行**

| 平台      | 方式                                                                                 |
| ------- | ---------------------------------------------------------------------------------- |
| Windows | 计划任务（`taskschd.msc`）：触发器每天 8:00，操作填 `python.exe` + 脚本绝对路径                          |
| Linux   | `crontab -e` → `0 8 * * * cd /path && /usr/bin/python3 crawler.py >> log.txt 2>&1` |
| 跨平台     | `schedule` 库（进程常驻）或 APScheduler                                                    |

> **Windows 计划任务三个坑**：工作目录默认是 `C:\Windows\System32`（所有路径要绝对路径或用 `Path(__file__).parent`）；"只在用户登录时运行"要改成"不管用户是否登录"；出错时看不到任何输出，**日志一定要写文件**。

### 8.11 接上真库：把 JSONL 换成 SQLite

> 这一节是第 11 课（数据层）之后补的。第 8 课原来的落地方式是 **JSONL + state.json**，单机一次性任务够用；但只要你需要"增量""去重""查询历史"，它就会开始拖后腿。

#### JSONL 方案的三宗罪

| 症状 | JSONL 方案 | 换库之后 |
| --- | --- | --- |
| 同一个商品被抓两次 | `append` 一行新的，文件里两份 | 主键冲突 → UPDATE，永远只有一行 |
| 状态文件越滚越大 | `state.json` 里存"已抓集合"，几万 URL 后每次读写都慢 | 查 `pages` 表，索引命中 |
| 想看"上周涨价的商品" | 只能全量读文件再过滤 | 一条 SQL |

代价是多一个文件（`crawl.db`）和一次 SQL 学习成本。**判据：如果这个脚本你会跑第二次，就该上库。**

#### 表设计：三张表，主键选 URL

```sql
CREATE TABLE pages (            -- 抓过哪些页、什么时候抓的、内容指纹
    url        TEXT PRIMARY KEY,
    status     TEXT NOT NULL DEFAULT 'done',   -- done / failed
    http_code  INTEGER,
    etag       TEXT,
    last_modified TEXT,
    fetched_at REAL NOT NULL
);
CREATE TABLE products (         -- 解析出来的业务数据
    url        TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    price      TEXT,
    first_seen REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE links (            -- 链接图：断点续爬 & 增量遍历都靠它
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    PRIMARY KEY (src, dst)
);
```

**为什么主键用 URL 而不是自增 id**：URL 天然唯一，用它当主键，`UPSERT` 才能一句话完成"存在就更新、不存在就插入"。自增 id 做不到——你得先 `SELECT` 再决定 `INSERT` 还是 `UPDATE`，中间还有一个并发窗口。

#### 幂等写入：让"重复"变成"更新"

```sql
INSERT INTO products(url, title, price, first_seen, updated_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(url) DO UPDATE SET
    title = excluded.title,
    price = excluded.price,
    updated_at = excluded.updated_at
WHERE products.title IS NOT excluded.title
   OR products.price IS NOT excluded.price
```

最后那个 `WHERE` 是关键：**内容没变就不更新**，`rowcount` 返回 0。于是：

- `rowcount == 1` 且原来有这行 → 真的变了，算"更新"
- `rowcount == 1` 且原来没有 → 算"新增"
- `rowcount == 0` → 抓了但内容一样，什么都不算

没有这个 `WHERE`，每次重抓 35 页都会显示"更新 35 条"，你的监控就废了。这是我在写这一节时真调出来的：第一版没加 `WHERE`，第二轮的"更新"数字和抓取页数一模一样，一眼就看出不对。

#### 增量抓取的三档，实测三个数字

同一个本地站点（35 页），三轮跑下来：

| 模式 | 抓取 | 跳过 | 更新 | 耗时 |
| --- | --- | --- | --- | --- |
| 第一轮（空库） | **35 页** | 0 | 新增 35 | **1306 ms** |
| 第二轮（纯本地跳过） | **0 页** | 35 | 0 | **21 ms** |
| 第三轮（条件 GET，改了一页价格） | **1 页** | 34（304） | **1** | **1209 ms** |

三个数字对应三种策略，选哪个完全取决于"你能容忍多旧的数据"：

1. **纯本地跳过**（21ms）：一次请求都不发，只知道"上次抓过"。**永远发现不了更新**。适合"只做增量归档"的场景。
2. **条件 GET**（1209ms，`If-None-Match` / `If-Modified-Since`）：每页问一次，内容没变服务端回 304（不传 body）。**能发现更新**，但还是每页一次请求。
3. **强制重抓**（`--force`）：全部重来，用于结构改版后重建。

第三轮那个 "1 页 / 34 个 304 / 1 条更新" 就是条件 GET 的理想结果：只对变了的那一页付出解析和写库成本。

注意 1209ms 和 1306ms 几乎一样——因为这是**本地回环**，304 省下的是 body 传输，而本地根本没有传输成本。真实环境里 304 只走头部，比全量小一个数量级，这组数字会拉开。**这条必须标注：本机测不出 304 的优势。**

#### 增量抓取的真坑：跳过 ≠ 停止遍历

我第一版写的是：

```python
if url in done:
    st.skipped += 1
    continue          # ← 错
```

结果第二轮只跳过了 **1 页**（入口页），然后直接结束。原因很明显，但当时没意识到：**跳过的页不再解析，它的链接就不会被发现**，于是整棵树只走了根节点。

jsonl 方案里没这个问题，因为 `state.json` 同时存了"待抓队列"，队列本身就是遍历状态。换成库之后，队列也得入库——这就是 `links` 表存在的理由：

```python
if url in done:
    st.skipped += 1
    queue.extend(r["dst"] for r in conn.execute(
        "SELECT dst FROM links WHERE src=?", (url,)))
    continue
```

修完，第二轮变成"跳过 35 页"，符合预期。**这类 bug 不会报错，只会让你以为"没有新内容"。**

#### 写入性能：和第 11 课同一个数

爬虫整体耗时被网络盖住了（每页约 37ms），所以我把写入单独拿出来量。2000 条 upsert：

```
每条 commit   45708.9 ms  （22.85 ms/条）
单事务           26.0 ms  （0.013 ms/条）
差 1756x
```

第 11 课在任务表上量到的是 **1425x / 17.3 ms/条**。两张表、两个场景，量级完全一致——说明这不是某张表的问题，是 **SQLite 每次 `commit` 都要 fsync**。所以爬虫循环里绝对不要 `conn.commit()` 放在循环体里，放在循环外一次就够。

```python
for url in queue:
    conn.execute(UPSERT, ...)
conn.commit()             # 一次，不是 N 次
```

如果数据量大到一次事务扛不住（内存/锁），就**分批提交**（比如每 500 条），而不是每条提交。

#### 什么时候**不该**用库

- **一次性导出**：抓完就生成 CSV 交付，中间不需要查——直接写 CSV，省一层。
- **纯流式管道**：下游是 Kafka/另一个 HTTP 接口，边抓边发，不需要落地。
- **数据量小于几百条且只跑一次**：`jsonl` 更简单，`cat` 就能看。

判据回到那句话：**你会跑第二次吗？** 会，就用库；不会，别给自己加一层。

---


### 8.12 练习

1. **修 URL 规范化**：让 `-n 40` 只抓 33 页。要求 `?page=2` 保留，`#anchor`、`utm_*` 丢弃。改完对比 `seen` 数量。
2. **加失败重试队列**：现在 `fetch` 失败直接 `continue`，URL 就丢了。改成"失败进 `retry` 队列，最多重试 3 轮"，并统计每轮失败数。
3. **换解析器**：用 `lxml` + XPath 重写 `PageParser`，对比耗时和代码行数。回答：什么情况下 `HTMLParser` 反而更好？
4. **加增量抓取**：只抓"上次没抓过的页面"，用 `--since` 指定日期，靠 `Last-Modified` 头判断。要求第二次运行几乎瞬间完成。
5. **写测试**：给 `PageParser` 和 `export_csv` 写 pytest。用例要包含：正常页、缺 `h1`、缺 `price`、`<h1>` 里嵌套 `<span>`、空 HTML。

> **本课结论**：爬虫的难点不在"怎么抓到"，在"抓挂了怎么办"。
>
> 三个真正有价值的设计都和"抓取"无关：
>
> 1. **JSONL 落地 + CSV 导出分离** → 挂在哪都不丢数据
> 2. **`queue` / `seen` / `data` 三者分离** → 断点续爬不重复不遗漏
> 3. **全局 `RateLimiter`** → 并发提了速，但没越过对方底线
>
> 而最容易被忽略的是 8.1。**写爬虫的第一行代码应该是读 `robots.txt`，不是 `import requests`。**

---

<a id="l9"></a>

## 第 9 课　大语言模型：从 token 到 Agent

> **学完能做到**：① 能算出一次请求的 token 成本，说清中文为什么比英文贵；② 工具调用的控制流全在自己代码里，校验失败把错误原文回传给模型；③ 知道流式要按 `index` 拼 `tool_calls`，429 先读 `Retry-After`。

### 9.0 先说明验证范围

这次环境和前几课不同：**pypi 可以访问**，所以 `numpy`、`tiktoken` 都已经安装。但 **HuggingFace 无法访问**（镜像也不行），因此无法下载任何模型权重。

| 内容 | 状态 |
|---|---|
| 分词（tiktoken，真实 GPT 词表） | ✅ 实测 |
| 注意力、采样、O(n²) 成本 | ✅ numpy 实算 |
| BM25 / LSA / RRF / 评测指标 | ✅ 实测，含自造语料 |
| 工具调用 4 个场景、JSON Schema 校验 | ✅ 用脚本化假模型跑通 |
| SSE 流式、tool_calls 分片、429 退避 | ✅ **自建 OpenAI 兼容服务真跑** |
| 真实模型推理（权重/API） | ❌ 无权重、无 Key，只讲原理 |

代码在 `lesson9_llm/`，5 个脚本 + `requirements.txt`。下面每节的代码片段都摘自这 5 个文件，可以对照着读、也可以直接跳过去跑：

| 文件 | 对应小节 | 跑法 |
|---|---|---|
| `mechanics.py` | 9.2 分词 / 9.3 注意力 / 9.4 采样 | `python mechanics.py` |
| `rag.py` | 9.7 切块 / 检索 / 拼上下文 | `python rag.py` |
| `agent.py` | 9.6 工具调用 4 个场景 | `python agent.py` |
| `mock_server.py` + `llm_client.py` | 9.8 流式 / 分片 / 429 退避 | 两个终端：`python mock_server.py --port 8899`，再 `python llm_client.py` |
| `requirements.txt` | `numpy>=1.26`、`tiktoken>=0.7` | `pip install -r requirements.txt` |

（目录里另有一个开工前遗留的 `mock_llm.py`，与本课的 `mock_server.py` 功能重复，可忽略。`tiktoken` 首次运行会拉取 `cl100k_base` 词表并缓存到本地。）

---

### 9.1 本质：一个被训练出来的概率分布

一句话：**LLM 只做一件事——给定前面的 token，输出下一个 token 的概率分布。**

```python
logits = model(input_ids)      # (seq_len, vocab_size)，词表 10 万级
probs  = softmax(logits[-1])   # 最后一个位置的概率分布
next_id = sample(probs)        # 抽一个
```

然后把它接回输入，循环。**没有"思考"，没有"记住"，也没有"查询"**——你在 ChatGPT 里看到的每一段回答，都是这个循环重复了几百次的结果。

这个认知直接影响工程决策：

| 你以为的 | 实际上的 |
|---|---|
| 模型"知道"事实 | 它只是在补全最可能的文本，事实来自训练语料里的统计 |
| 模型"记得"上一轮 | 每轮都把完整历史重新发一遍，它没有状态 |
| 模型"执行"了工具 | 它只输出"我想调 query_order，参数是 X"，执行权在你手里 |
| 温度调低就更"准确" | 温度只改变采样，不改变它知道什么 |

**和 Kotlin 类比**：别把它当 Service，把它当一个**纯函数**——`f(tokens) -> 概率分布`，无副作用、无状态、不可靠（随机）。你所有工程手段（重试、校验、RAG、工具）都是在给这个纯函数套一层可靠的外壳。

---

### 9.2 Token：LLM 的计量单位，也是成本单位

LLM 眼里没有字符。`tiktoken` 用的是 GPT-4 真实词表（BPE），先看它怎么被用：

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")        # GPT-4 / text-embedding-3 用这个

text = "那只敏捷的棕色狐狸跳过了懒狗。"
ids = enc.encode(text)                            # str → list[int]（词表编号，不是字符也不是词）

print(len(text), len(ids))                        # 15 字符 → 28 个 token
print(ids[:4])
print([enc.decode_single_token_bytes(i) for i in ids[:4]])   # 前 4 个 token 的原始字节
print(enc.decode(ids) == text)                    # True：encode/decode 可逆
```

```text
15 28
[45932, 96, 92780, 8067]
[b'\xe9\x82', b'\xa3', b'\xe5\x8f\xaa', b'\xe6\x95']
True
```

第一行就够扎眼：**15 个汉字 = 28 个 token**。而且第一个字「那」的 UTF-8 是 `e9 82 a3`，被切成 `b'\xe9\x82'`（id 45932）和 `b'\xa3'`（id 96）两个 token——**一个汉字横跨 token 边界**。这就是为什么不要拿字符数估 token 数。

同法测常用文本，得到这张表：

```
样本          字符  token    token/字符
英文          44     10        0.23
中文          15     28        1.87
Kotlin        54     24        0.44
Python        45     21        0.47
JSON          33     12        0.36
```

**同样一句话，中文的 token 数是英文的 1.8 倍**：

```
Please summarize this document.     5 tok   |   请总结这份文档。      9 tok   →  1.8x
Hello, world!                       4 tok   |   你好，世界！          7 tok   →  1.8x
The task has been completed.        6 tok   |   任务已完成。          4 tok   →  0.7x
```

最后一行是反例——**短句里中文更省**。所以"中文更贵"要分场景：长文本、专业术语贵的多，日常短语反而便宜。

#### 贵在哪：生僻字按字节拆

`mechanics.py` 里把一句话逐 token 拆开，`decode` 失败的（因为只有半个汉字）就标出字节：

```python
enc = tiktoken.get_encoding("cl100k_base")
text = "Kotlin 的 lambda 比 Python 的更啰嗦"
for tid in enc.encode(text):
    raw = enc.decode_single_token_bytes(tid)       # 单个 token 的原始字节
    try:
        shown = repr(raw.decode("utf-8"))          # 能解成完整文本就展示
    except UnicodeDecodeError:
        shown = f"<半个汉字 {raw.hex()}>"          # 解不开 = 这个 token 只是汉字的一部分
    print(f"id={tid:<7} {shown:<22} bytes={raw!r}")
```

```
id=42      'K'                    bytes=b'K'
id=15705   'otlin'                bytes=b'otlin'
id=44689   ' 的'                   bytes=b' \xe7\x9a\x84'
id=12741   ' lambda'              bytes=b' lambda'
id=6704    <半个汉字 20e6>            bytes=b' \xe6'
id=107     <半个汉字 af>              bytes=b'\xaf'
id=242     <半个汉字 94>              bytes=b'\x94'
id=13325   ' Python'              bytes=b' Python'
id=44689   ' 的'                   bytes=b' \xe7\x9a\x84'
id=34226   '更'                    bytes=b'\xe6\x9b\xb4'
id=28308   <半个汉字 e595>            bytes=b'\xe5\x95'
id=108     <半个汉字 b0>              bytes=b'\xb0'
id=161     <半个汉字 e5>              bytes=b'\xe5'
id=245     <半个汉字 97>              bytes=b'\x97'
id=99      <半个汉字 a6>              bytes=b'\xa6'
```

同一句话里，「K / otlin」「 的」「 lambda」「 Python」按词合并，「更」1 个 token，「比」被拆成 3 个字节 token，「啰嗦」被拆成 5 个。**BPE 的合并规则是按语料频率学的，常用词合并、生僻字退回字节**。这就是为什么中文里夹杂专业名词时成本会突然上升。

顺带一提 BPE 的合并是有方向的——`a b c`、`abcdefgh` 这类高频串各 1 个 token，但前面多一个空格的 `' abcdefgh'` 反而要 3 个：

```python
for s in ["a b c", "abc", "abcdefgh", " abcdefgh"]:
    print(f"{s!r:<14} → {len(enc.encode(s))} token")
```

```
'a b c'        → 3 token
'abc'          → 1 token
'abcdefgh'     → 1 token
' abcdefgh'    → 3 token
```

#### 推论一：为什么模型算数不靠谱

用同一个 `enc` 看看数字是怎么被切的：

```python
for s in ["1234", "123456", "1234567", "2026-12-09", "3.14159"]:
    ids = enc.encode(s)
    print(f"{s!r:<14} {len(ids)} tok", [enc.decode([t]) for t in ids])
```

```
'1234'         2 tok ['123', '4']
'123456'       2 tok ['123', '456']
'1234567'      3 tok ['123', '456', '7']
'2026-12-09'   6 tok ['202', '6', '-', '12', '-', '09']
'3.14159'      4 tok ['3', '.', '141', '59']
```

**数字在模型眼里是一堆不对齐的碎片**，不是"一个数"：`1234567` 切成 `123|456|7`，`2026-12-09` 切成 `202|6|-|12|-|09`，小数点后第三位 `3.141|59` 就断了。你要它做竖式加法，等于让它对着一堆 `['123','456','7']` 去猜。所以：算数、日期运算、金额计算，**一律交给代码，不要交给模型**。

#### 推论二：上下文是硬预算

每一轮发出去的不是"对话"，是拼好的整段 token 序列，计费按 `encode` 后的长度算：

```python
def context_tokens(enc, system: str, history: list[str], user: str) -> int:
    """一轮请求实际发出去的 token 数 = 所有消息各算各的，不是拼起来再算。"""
    return (len(enc.encode(system))
            + sum(len(enc.encode(h)) for h in history)
            + len(enc.encode(user)))
```

128k 上下文听起来很大，但按 1.87 token/字算，**中文有效容量只有 6 万多字**，再减去输出预留和 RAG 塞进来的资料，实际可用的对话轮次远少于直觉。

---

### 9.3 注意力：可计算的那部分

`mechanics.py` 里用 numpy 手写了缩放点积注意力，核心就两个函数：

```python
def softmax(x, axis=-1):
    """数值稳定版：先减去每行最大值，避免 exp 溢出。"""
    e = np.exp(x - x.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


def attention(q, k, v, causal=True):
    """单头缩放点积注意力。q/k/v 形状 (n, d)。返回 (输出, 权重矩阵)。"""
    d = q.shape[-1]
    scores = q @ k.T / math.sqrt(d)          # (n, n) 两两相关度
    if causal:
        # 上三角填 -inf：位置 i 只能看到 <= i 的 token
        mask = np.triu(np.full_like(scores, -np.inf), k=1)
        scores = scores + mask
    weights = softmax(scores)                # 每行归一化
    return weights @ v, weights
```

再看喂进去的 6 个手写语义向量（4 维 = 动物性 / 犬科 / 水生 / 动作）：

```python
tokens = ["猫", "狗", "鱼", "跑", "吃", "快"]
emb = np.array([
    [1.0, 0.0, 0.0, 0.0],   # 猫
    [1.0, 0.9, 0.0, 0.0],   # 狗   ← 只比猫多一维「犬科」，所以猫狗最亲近
    [1.0, 0.0, 0.9, 0.0],   # 鱼   ← 和猫狗共享「动物性」，但犬科=0
    [0.0, 0.0, 0.0, 1.0],   # 跑
    [0.0, 0.0, 0.0, 0.9],   # 吃
    [0.0, 0.0, 0.0, 0.2],   # 快
])

out, w = attention(emb, emb, emb, causal=True)    # q = k = v = 同一张表
```

跑出来的权重矩阵：

```
               猫       狗       鱼       跑       吃       快
  猫        1.000   0.000   0.000   0.000   0.000   0.000
  狗        0.400   0.600   0.000   0.000   0.000   0.000
  鱼        0.286   0.286   0.428   0.000   0.000   0.000
  跑        0.215   0.215   0.215   0.355   0.000   0.000
  吃        0.165   0.165   0.165   0.258   0.247   0.000
  快        0.161   0.161   0.161   0.178   0.176   0.164

每行和：[1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

三个可验证的事实：

1. **每行和恒为 1** —— softmax 的保证，这就是"权重"的含义
2. **上三角全是 0** —— 因果掩码，位置 i 看不到未来。这是 GPT 类模型能"逐字生成"的前提
3. **狗看猫 0.400，看跑 0.000** —— 语义越近，权重越大。`attention is all you need` 的全部内容就这一句

（同一张表把 `causal=False` 跑一遍，「猫」那一行会分给 狗/鱼 各 0.207、跑/吃/快 各 0.126——没有掩码时它也在看"未来"的 token，这就是自回归模型必须加掩码的原因。）

#### 为什么长上下文贵：实测 O(n²)

计时的代码就是这个循环（每次重新生成随机输入，取 3 次平均）：

```python
for n in (128, 512, 1024, 2048, 4096):
    q = np.random.default_rng(0).standard_normal((n, 64)).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(3):
        attention(q, q, q, causal=True)
    dt = (time.perf_counter() - t0) / 3 * 1000
    mem = n * n * 4 / 1024 / 1024          # score 矩阵 float32 的字节数 → MB
    print(f"{n:>8} {f'{n}x{n}':>14} {dt:>11.1f} {mem:>16.1f}")
```

某一次运行的结果：

```
 seq_len      score 矩阵     耗时(ms)       显存/内存(MB)
     128       128x128        0.8             0.1
     512       512x512        4.0             1.0
    1024     1024x1024       13.4             4.0
    2048     2048x2048       59.4            16.0
    4096     4096x4096      232.2            64.0
```

**序列长度 ×2，score 矩阵元素 ×4，耗时约 ×4；×4 时（512→2048）4.0ms → 59.4ms ≈ 15 倍。** 耗时列单次波动有 10~30%（同机重跑 0.8~1.0 / 4.0~5.0 / 13~15 / 56~75 / 232~288ms），但斜率不变：内存列是精确的 `n² × 4 字节`，128→4096 正好涨了 1024 倍。这张表解释了四件事：

- 长上下文为什么按 token 阶梯定价
- KV cache 为什么是推理引擎的核心优化（缓存历史 K/V，避免重算）
- FlashAttention 为什么能提速（分块计算，不落地完整 n×n 矩阵）
- 为什么"中间的信息"容易被忽略（注意力被稀释，不是 bug 而是数学结果）

---

### 9.4 采样：同一个 prompt 为什么两次回答不同

这一步完全在你的控制之下。`mechanics.py` 里只有两个函数：`softmax` 和下面这个 `sample()`。

#### 先看代码：temperature / top_k / top_p 各改哪一步

```python
def sample(logits, temperature=1.0, top_k=None, top_p=None, rng=None):
    """返回 (选中的下标, 处理后并重标定的概率分布)。"""
    rng = rng or np.random.default_rng(0)
    z = logits / max(temperature, 1e-6)          # ① 温度：logits 整体缩放，再进 softmax

    if top_k is not None:                        # ② top_k：在 softmax 之前砍 logits
        kth = np.sort(z)[-top_k]
        z = np.where(z < kth, -np.inf, z)        # 低于第 k 大的直接 -inf → 概率 0

    p = softmax(z)

    if top_p is not None:                        # ③ top_p：在 softmax 之后按累计概率砍
        order = np.argsort(-p)                   # 从大到小排序
        cum = np.cumsum(p[order])                # 累计概率
        keep = order[: int(np.searchsorted(cum, top_p) + 1)]  # 首次 >= top_p 的最小前缀
        mask = np.full_like(p, False)
        mask[keep] = True
        p = np.where(mask, p, 0.0)               # 砍掉尾巴
        p = p / p.sum()                          # 砍完必须重标定，否则和不再是 1

    idx = int(rng.choice(len(p), p=p))           # 按处理后的分布抽一个
    return idx, p
```

**读代码能读出三个关键事实**：`top_k` 在 softmax 前动 logits，`top_p` 在 softmax 后动概率；`top_p` 之后必须 `p / p.sum()` 重标定；`rng` 默认固定 seed（`default_rng(0)`），所以脚本每次跑出来一样，方便对答案。

实测（10 个候选 token）：

```
 temperature   非零候选     熵     前 3 概率
         0.2        8    0.400   的=0.88 了=0.12 是=0.00
         0.7       10    1.402   的=0.48 了=0.27 是=0.10
         1.0       10    1.668   的=0.38 了=0.25 是=0.12
         1.5       10    1.908   的=0.29 了=0.22 是=0.14
         2.5       10    2.113   的=0.21 了=0.18 是=0.13
```

**温度是"熵的旋钮"**，不是"准确度旋钮"：0.2 时 88% 概率压在同一个词上，2.5 时几乎摊平。温度不改变模型知道什么，只改变它多敢冒险。

#### top_k 和 top_p 的区别（这是最常被混淆的）

```
top_k=1: 非零 1 项        top_k=3: 非零 3 项        top_k=5: 非零 5 项
→ 候选数恒等于 k，不管分布形状

top_p=0.5: 保留 2 项, 截断前覆盖原始概率质量 0.6272
top_p=0.9: 保留 5 项, 截断前覆盖原始概率质量 0.9304
top_p=0.99: 保留 8 项, 截断前覆盖原始概率质量 0.9959
→ 候选数随形状自适应
```

「截断前覆盖的原始概率质量」是怎么算的？`top_p` 的语义要看清，用 `coverage()` 在归一化之前的分布上数一遍：

```python
def coverage(logits, top_p):
    """top_p 截断在『重标定之前』覆盖了多少原始概率质量。"""
    p = softmax(logits)
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    n = int(np.searchsorted(cum, top_p) + 1)
    return n, float(cum[n - 1])       # 保留项数，以及被保留项原本占的总概率
```

注意 `top_p=0.5` 那一行：保留 2 项，但这两项原本占了 **0.6272**——因为第 1 项不足 0.5，必须把第 2 项整个拿进来，**overshoot 是固有代价**（`p / p.sum()` 又把这 0.6272 放大成 1）。所以 `top_p` 不是"保留 90% 概率质量"，而是"保留到累计首次 ≥ 90% 为止"。

自适应的证据（两个形状不同的分布，同样 `top_p=0.9`）：

```python
sharp = np.array([10.0, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])   # 尖锐
flat  = np.array([2.0, 1.9, 1.8, 1.7, 1.6, 1.5, 1.4, 1.3, 1.2, 1.1])    # 平坦
for name, lg in (("尖锐分布", sharp), ("平坦分布", flat)):
    _, p = sample(lg, top_p=0.9)
    print(f"  {name}: 保留 {int((p > 0).sum())} 项")
```

```
尖锐分布: 保留 1 项      ← 第一个词就吃掉 90%，尾巴全砍
平坦分布: 保留 9 项      ← 单个词都不够 90%，必须多留几个
```

**所以 `top_p` 通常比 `top_k` 更合理**——它表达的是"保留多少概率质量"，而不是"保留几个"。

#### 贪心解码必然复读（实测）

`temperature` 被 `max(temperature, 1e-6)` 兜底，不会除零；T=0.001 时除完 logits 相差 1000 倍，softmax 直接变成 one-hot：

```
T=0.001 连续 8 次采样 → 的的的的的的的的
```

确定性 = 同一个输入必然产生同一个输出。真实模型里就变成「好的好的好的好的…」。这就是 `frequency_penalty` / `repetition_penalty` 存在的原因——**它们在惩罚"已经出现过的 token"，打破这个确定性循环**。

#### 选型速查

| 场景 | temperature | top_p | 备注 |
|---|---|---|---|
| 抽取、分类、代码生成 | 0 ~ 0.2 | 1.0 | 要可复现 |
| 客服问答、摘要 | 0.3 ~ 0.7 | 0.9 | 稳定但不像念稿 |
| 创意写作、头脑风暴 | 0.8 ~ 1.2 | 0.95 | |
| 需要多样本投票 | 1.0+ + n>1 | 0.9 | 采样多次再投票 |

**注意 `temperature=0` 也不是严格确定的**——浮点累加顺序、batch 内其他请求、GPU 非确定性内核都会让它抖动。要真正可复现，得固定 seed（很多厂商不提供）或者拿结果做缓存。

---

### 9.5 Prompt 的三层结构

不要把 prompt 当成"说话"，把它当成**给一个没有记忆、没有常识、只看你这段话的程序写接口文档**。

```
第 1 层  system    ：角色 + 硬约束 + 输出格式
第 2 层  few-shot  ：2~5 个"输入→输出"样例，定住格式和语气
第 3 层  user      ：本次的真实输入
```

三层落到 API 上就是 `messages` 列表——`system` 一条、`user`/`assistant` 成对放 few-shot、最后一条才是真实输入：

```python
def build_messages(question: str, context: str) -> list[dict]:
    return [
        # 第 1 层 system：角色 + 硬约束 + 输出格式。用肯定句，不写"不要…"
        {"role": "system", "content": (
            "你是电商客服。只使用 <context> 中的内容回答；"
            "context 中没有的信息，回答「资料中未提及」。"
            '输出必须是 JSON：{"answer": str, "source": str}。'
        )},
        # 第 2 层 few-shot：2~5 个输入→输出，钉住格式和语气（不计入真实输入，但计入 token）
        {"role": "user", "content": "问题：券能叠加吗？\n<context>[1] 满 300 减 50 的券不能与折扣活动叠加。</context>"},
        {"role": "assistant", "content": '{"answer": "不能叠加", "source": "[1]"}'},
        # 第 3 层 user：本次真实输入
        {"role": "user", "content": f"问题：{question}\n<context>{context}</context>"},
    ]
```

三条硬规则：

**① 格式约束要写成 schema，不要写成嘱咐。**

```
✗ "请以 JSON 格式输出，包含 name 和 age 字段"
✓ 给出 JSON Schema，或用 API 的 response_format / structured output
```

"请不要输出多余内容"这类要求，模型的遵守率大概 90%——**剩下 10% 会让你的 `json.loads()` 崩掉**。而 schema 约束是解码层面的，遵守率接近 100%。（上面 `build_messages` 里把 JSON 形状直接写进 system 的那句，就是"最低配"的 schema：即便如此，也要在代码里 `json.loads` + 校验，不能裸信——9.6 的 `validate_args` 就是干这个的。）

**② 否定指令要改成肯定指令。**

```
✗ "不要编造信息"
✓ "只使用 <context> 中的内容回答；context 中没有的信息，回答『资料中未提及』"
```

模型对"不要做 X"的处理是"激活 X 的概念然后抑制它"，比"直接做 Y"更容易失败。

**③ 把判断条件写进 prompt，而不是指望它推理。**

```
✗ "如果订单已签收且不超过 7 天，就可以退款"
✓ "判断步骤：1) 读 sign_date；2) 计算 today - sign_date；
   3) 若 <= 7 则输出 eligible=true，否则 eligible=false"
```

**需要模型精确执行逻辑时，给它步骤，不给它结论。**

---

### 9.6 工具调用：控制流在你的 Python 里

这是本课最重要的一节。很多人以为 Agent 是模型在"自主行动"——**不是**。模型只输出一个 JSON：

```json
{"tool_calls": [{"id": "call_1", "type": "function",
                 "function": {"name": "query_order",
                              "arguments": "{\"order_id\": \"SO-20261203-001\"}"}}]}
```

#### 先看代码：schema 就是模型能看到的全部信息

`agent.py` 里的 `TOOLS` 就是发给模型的全部；模型没有别的办法知道工具存在。这是写操作那一个（读操作 `query_order` 同构，只是 `required` 只有 `order_id`）：

```python
TOOLS = [{
    "type": "function",
    "function": {
        "name": "create_refund",
        "description": "发起退款。这是写操作，必须在用户明确确认后调用。",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {
                    "type": "string",
                    "enum": ["七天无理由", "质量问题", "发错货", "少件漏发"],
                },
                "amount": {"type": "number", "minimum": 0.01},
            },
            "required": ["order_id", "reason", "amount"],
            "additionalProperties": False,
        },
    },
}]
```

三个工具发出去是 **994 字符 ≈ 497 token**——这是每一轮都要付的固定输入开销，工具越多、`description` 写得越啰嗦，每轮都在烧钱。`required` 和 `enum` 的写法直接决定了 9.6 场景 2 的错误信息长什么样。

#### 先看代码：校验器 hand-written，错误必须带候选值

`agent.py` 不依赖 pydantic，手写了一个够用的 JSON Schema 子集校验器：

```python
def validate_args(schema: dict, args: object) -> list[str]:
    errs: list[str] = []
    props = schema.get("properties", {})
    required = schema.get("required", [])

    if not isinstance(args, dict):
        return [f"参数必须是 JSON 对象，收到的是 {type(args).__name__}"]

    for key in required:
        if key not in args:
            errs.append(f"缺少必填参数 '{key}'")

    if schema.get("additionalProperties") is False:
        for key in args:
            if key not in props:
                errs.append(f"不认识的参数 '{key}'，可用参数：{list(props)}")

    for key, value in args.items():
        spec = props.get(key)
        if not spec:
            continue

        want = spec.get("type")
        if want == "string" and not isinstance(value, str):
            errs.append(f"'{key}' 应为 string，收到 {type(value).__name__}")
        elif want == "integer" and not (isinstance(value, int) and not isinstance(value, bool)):
            errs.append(f"'{key}' 应为 integer，收到 {type(value).__name__}")
        elif want == "number" and not isinstance(value, (int, float)):
            errs.append(f"'{key}' 应为 number，收到 {type(value).__name__}")

        if "enum" in spec and value not in spec["enum"]:
            errs.append(f"'{key}' 只能是 {spec['enum']} 之一，收到 {value!r}")
        if isinstance(value, (int, float)):
            if "minimum" in spec and value < spec["minimum"]:
                errs.append(f"'{key}' 不能小于 {spec['minimum']}，收到 {value}")
            if "maximum" in spec and value > spec["maximum"]:
                errs.append(f"'{key}' 不能大于 {spec['maximum']}，收到 {value}")
    return errs
```

注意 `integer` 那一支特意排除了 `bool`（Python 里 `isinstance(True, int)` 是 `True`）；`enum` 那一支把**候选列表本身**拼进了错误信息——场景 2 能一次改对，靠的就是这句。

#### 先看代码：Agent 循环只有 30 行

`agent.py` 的 `Agent.run` 就是**唯一的控制流**，没有魔法，也没有框架：

```python
def run(self, goal: str) -> str:
    messages = [
        {"role": "system", "content": self.system},
        {"role": "user", "content": goal},
    ]
    self.trace = [f"USER: {goal}"]

    for step in range(1, self.max_steps + 1):
        reply = self.llm(messages)
        calls = reply.get("tool_calls") or []

        if not calls:                                    # 不再调工具 → 它想直接回答
            self.trace.append(f"  [{step}] ASSISTANT 直接回答")
            return reply.get("content") or ""

        messages.append(reply)                           # 它自己那条 tool_calls 先放回历史
        for call in calls:
            name = call["function"]["name"]
            raw = call["function"]["arguments"]
            self.trace.append(f"  [{step}] TOOL_CALL {name}  args={raw}")

            parsed = self._parse(raw, name)              # ① 解析 arguments JSON
            if isinstance(parsed, str):                  #    失败 → 错误文本当观察
                result = {"validation_errors": [parsed]}
            else:
                schema = next(t["function"]["parameters"] for t in TOOLS
                              if t["function"]["name"] == name)
                errs = validate_args(schema, parsed)     # ② schema 校验
                result = ({"validation_errors": errs} if errs
                          else self._exec(name, parsed)) # ③ 真执行工具

            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],              # ④ 用 id 对回是哪一次调用
                "content": json.dumps(result, ensure_ascii=False),
            })
            self.trace.append(f"        OBS {json.dumps(result, ensure_ascii=False)}")

    self.trace.append(f"  [STOP] 达到 max_steps={self.max_steps}，强制终止")
    return "（达到最大步数，未能完成）"
```

两个静态方法 `_parse` / `_exec` 各自只有几行，但处理的是同一类事——**任何异常都转成"观察"回给模型，而不是抛出去**：

```python
@staticmethod
def _parse(raw: str, name: str):
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        return f"arguments 不是合法 JSON（{e.msg}），请重新生成完整的 JSON 对象"

@staticmethod
def _exec(name: str, args: dict):
    fn = REGISTRY.get(name)
    if fn is None:
        return {"error": f"工具 {name} 不存在，可用工具：{list(REGISTRY)}"}
    try:
        return fn(**args)
    except TypeError as e:                               # 参数名对不上
        return {"error": f"调用失败：{e}"}
```

`agent.py` 里我用脚本化假模型（`MockLLM` 按剧本顺序吐回复，接口形状和 OpenAI 一致，换真模型只换这一个类）把 4 个真实场景跑了一遍：

#### 场景 1：正常链路

```
USER: 我那个 299 的键盘不想要了，能退吗？订单号 SO-20261203-001
  [1] TOOL_CALL query_order  args={"order_id": "SO-20261203-001"}
        OBS {"order_id": "SO-20261203-001", "status": "已签收", "amount": 299.0, "sign_date": "2026-12-06", "items": "机械键盘 ×1"}
  [2] TOOL_CALL search_kb  args={"query": "退款", "top_k": 2}
        OBS {"results": [{"title": "退款", "content": "签收后 7 天内可申请退款，原路退回，3 个工作日到账。"}, {"title": "退款期限", "content": "签收后 7 天内，以物流签收时间为准。"}]}
  [3] ASSISTANT 直接回答

最终回答：订单 SO-20261203-001 已于 12 月 6 日签收，金额 299 元。签收后 7 天内可申请退款，原路退回，约 3 个工作日到账。
```

#### 场景 2：参数不在 enum 里 → 错误原文回给模型 → 改正

```
  [1] TOOL_CALL create_refund  args={"order_id": "SO-20261203-001", "reason": "不想要了", "amount": 299}
        OBS {"validation_errors": ["'reason' 只能是 ['七天无理由', '质量问题', '发错货', '少件漏发'] 之一，收到 '不想要了'"]}
  [2] TOOL_CALL create_refund  args={"order_id": "SO-20261203-001", "reason": "七天无理由", "amount": 299}
        OBS {"refund_id": "RF-0001", "order_id": "SO-20261203-001", "reason": "七天无理由", "amount": 299, "eta": "3 个工作日"}
  [3] ASSISTANT 直接回答

最终回答：已提交退款申请 RF-0001，299 元将在 3 个工作日内原路退回。
```

**关键在一句：错误信息必须原文回给模型。** 你如果只返回 `{"error": true}`，它不知道该改什么，会原样重发。你返回带候选值的具体错误（上面来自 `validate_args` 的 f-string），它一次就改对了。

#### 场景 3：arguments 是半截 JSON

```
  [1] TOOL_CALL query_order  args={"order_id": "SO-2026
        OBS {"validation_errors": ["arguments 不是合法 JSON（Unterminated string starting at），请重新生成完整的 JSON 对象"]}
  [2] ASSISTANT 直接回答

最终回答：订单号不完整，请提供完整的订单号（形如 SO-20261203-001）。
```

这在真实模型里很常见（生成被截断、流式中断、`max_tokens` 打满）。**你的 `json.loads` 必须包在 try 里**，并且把解析错误也当成一种"可反馈给模型的观察"——就是 `_parse` 那 4 行。

#### 场景 4：死循环必须靠 max_steps 兜住

```
  [1..4] TOOL_CALL search_kb  args={"query": "退款"}   ← 同一个工具同样参数
  [STOP] 达到 max_steps=4，强制终止
```

模型会反复调同一个工具。**`max_steps` 不是可选项**，是生产环境的必需品。工业级还要加：同一工具同参数去重、总 token 预算上限、总耗时上限。

#### 状态机对照（Kotlin 视角）

```kotlin
// Kotlin 里你会这么写：编译器帮你穷举状态
sealed interface Step
data class Call(val name: String, val args: JsonObject) : Step
data class Done(val text: String) : Step

// when (step) 少写一个分支 → 编译期报错
```

对应的 Python 版本就是一个 `while` 循环加 `dict`，没有类型系统帮你：

```python
def loop(llm, messages, max_steps=6):
    step = 0
    while step < max_steps:
        step += 1
        reply = llm(messages)
        if not reply.get("tool_calls"):
            return reply["content"]
        for call in reply["tool_calls"]:
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": run(call),
            })
```

（上面这段是示意，正式版就是前面那个 `Agent.run`。）**Python 里没有 sealed class 帮你穷举状态**，所以你必须自己写测试覆盖这 4 条路径。这就是第 4 课讲的"类型安全要靠工具补回来"在这里的具体表现。

---

### 9.7 RAG：三个可测量的环节

`rag.py` 把整条链路拆成三段，每段都有数字。

#### 环节一：切块

切块就是滑窗，代码 10 行，两个参数 `size` 和 `overlap` 直接决定后面检索的天花板：

```python
def chunk_text(doc_id: str, text: str, size: int = 40, overlap: int = 10) -> list[dict]:
    """按字符滑窗切块。中文按字符切比按句号切更稳（长句不会爆块）。"""
    chunks = []
    start = 0
    while start < len(text):
        piece = text[start:start + size]
        if piece.strip():
            chunks.append({"id": f"{doc_id}-{len(chunks)}", "doc": doc_id, "text": piece})
        if start + size >= len(text):
            break
        start += size - overlap          # 前进 size - overlap：相邻块共享 overlap 个字
    return chunks
```

```
8 篇文档 → 16 个块，平均 34 字
D1-0  退款政策：客户签收后 7 天内可申请退款。审核通过后，款项原路退回支付账户，一般
D1-1  路退回支付账户，一般 3 个工作日到账。定制商品不支持退款。   ← overlap=10 共享尾部
```

块大小对检索的影响（同一个查询 `钱能退回我的卡里吗`）：

```
size=40   块数=16   top3=['D1-1', 'D1-0', 'D5-0']   ← 命中靠前，噪音也进了
size=80   块数=8    top3=['D1-0', 'D5-0', 'D8-0']
size=200  块数=8    top3=['D1-0', 'D5-0', 'D8-0']
```

**切块是 RAG 的上限**：切碎了语义不完整，切大了噪音和 token 一起涨。经验值——中文 300~500 字/块，overlap 10%~15%，按语义边界（段落、标题）切优于按字数硬切。

#### 环节二：检索（BM25 vs 语义 vs 融合）

没有模型权重，所以我用 **LSA 现场训练语义向量**（log-tf + PPMI + SVD），这是 word2vec 之前的经典做法，机制和预训练嵌入完全一样，只是语料规模不同。

BM25 这一路不装 `jieba`，用字符二元组当词：

```python
def terms(text: str) -> list[str]:
    """不装 jieba 的中文分词：字符二元组。单字也保留，兜住「退」这种短查询。"""
    clean = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
    uni = list(clean)
    bi = [clean[i:i + 2] for i in range(len(clean) - 1)]
    return uni + bi

class BM25:
    def __init__(self, corpus: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [terms(t) for t in corpus]
        self.tf = [Counter(d) for d in self.docs]
        self.dl = [len(d) for d in self.docs]
        self.avgdl = sum(self.dl) / len(self.dl)
        self.df = Counter()
        for d in self.docs:
            self.df.update(set(d))
        self.N = len(self.docs)

    def idf(self, t: str) -> float:
        n = self.df.get(t, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def score(self, query: str, i: int) -> float:
        s = 0.0
        for t in set(terms(query)):
            f = self.tf[i].get(t, 0)
            if not f:
                continue
            denom = f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl)
            s += self.idf(t) * f * (self.k1 + 1) / denom
        return s
```

`terms` 决定"字面"能看到的边界：**没有共同二元组 = 分数 0**，这是 BM25 在改写句上翻车的唯一原因。

LSA 这一路就在 144 句共现语料上现场训练，核心四步（`log1p(tf)` → PPMI → 截断 SVD → 词向量加权平均）：

```python
@classmethod
def fit(cls, corpus: list[str], k: int = 64) -> "LSA":
    tokenized = [terms(t) for t in corpus]
    vocab = {}
    for toks in tokenized:
        for t in toks:
            vocab.setdefault(t, len(vocab))
    V, N = len(vocab), len(tokenized)

    # ① log(1+tf) 抑制高频词，比裸计数稳
    X = np.zeros((V, N), dtype=np.float64)
    for j, toks in enumerate(tokenized):
        for t, c in Counter(toks).items():
            X[vocab[t], j] = math.log1p(c)

    # ② PPMI：把「共现」变成「关联强度」，处理词频不均
    total = X.sum()
    pw = X.sum(axis=1, keepdims=True) / total
    pc = X.sum(axis=0, keepdims=True) / total
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((X / total) / (pw @ pc))
    pmi = np.nan_to_num(pmi, nan=0.0, neginf=0.0, posinf=0.0)
    ppmi = np.maximum(pmi, 0.0)

    # ③ 截断 SVD：取前 k 个奇异值，得到稠密语义空间
    U, S, _ = np.linalg.svd(ppmi, full_matrices=False)
    kk = min(k, len(S))
    word_vec = U[:, :kk] * np.sqrt(S[:kk])

    # ④ idf 只给「文档向量求平均」加权：常见字不该主导语义
    df = Counter()
    for toks in tokenized:
        df.update(set(toks))
    idf = {t: math.log((1 + N) / (1 + df[t])) + 1 for t in vocab}
    return cls(vocab, word_vec, idf)
```

它在 144 句共现语料上学出来的结果——**语料里从没告诉它这些词同义**：

```
cos(退款, 退钱) = +0.332        cos(退款, 发票)   = -0.034
cos(发货, 物流) = +0.384        cos(密码, 优惠券) = -0.019
```

第三路是 RRF，只看名次不看分数，所以不用管 BM25 的 6.97 和 LSA 的 0.553 量纲怎么对齐：

```python
def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion：只看名次，不看分数，天然免疫量纲问题。"""
    acc = defaultdict(float)
    for r in rankings:
        for pos, idx in enumerate(r):
            acc[idx] += 1.0 / (k + pos + 1)
    return sorted(acc.items(), key=lambda x: -x[1])
```

11 条查询的对比：

```
BM25（字面）   top1 命中 = 9/11 (81.8%)   MRR = 0.818
LSA（语义）    top1 命中 = 11/11 (100.0%)  MRR = 1.000
RRF 混合       top1 命中 = 9/11 (81.8%)   MRR = 0.864
```

字面检索失败的两条：

```
买的钱什么时候还给我    BM25 D8 ✗   LSA D1 ✓   ← 没有共同二元组
VIP 有什么好处         BM25 D4 ✗   LSA D6 ✓
```

#### 环节三：但我必须告诉你这个 100% 是假的

LSA 拿到 11/11，**因为查询里的同义词就在我造的训练语料里**。这叫评测污染。换一批训练时没见过的说法：

```
BM25   top1 = 4/6
LSA    top1 = 5/6
RRF    top1 = 5/6

我付的钱什么时候能拿回来   期望 D1   BM25 D8✗   LSA D1✓
寄过来的东西还没收到       期望 D2   BM25 D7✗   LSA D1✗   ← 都错
```

**结论：语义检索只在"训练分布内"有效。** 真实项目里那个"训练语料"是几千亿 token，所以 `bge` / `text-embedding-3` 不需要你造同义词表——**但行业黑话、内部代号、新词仍然要微调或加同义词词典**。

另外注意 **RRF 融合反而比单独 LSA 差**（81.8% vs 90.9% MRR 0.773 vs 0.894）。融合不是免费午餐：当一路明显强于另一路时，等权融合会把它拉低。真实项目里要么给权重，要么先做 rerank。

#### 环节四：拼上下文时要过滤

拼 prompt 的那段循环，核心就是**双阈值 + token 预算**两道闸：

```python
budget, used, parts = 200, 0, []
for i in cand:                                  # cand = hybrid(q)[:4]
    t = chunks[i]["text"]
    n = len(enc.encode(t))
    bm_s = bm25.score(q, i)
    ls = float(dvecs[i] @ lsa.embed(q))
    ok = bm_s >= 2.0 or ls >= 0.30              # 双阈值：任一路过线就留下
    if not ok or used + n > budget:             # 不过线 or 预算不够 → 丢
        continue
    used += n
    parts.append(t)

prompt = "参考资料：\n" + "\n".join(f"[{i + 1}] {p}" for i, p in enumerate(parts))
prompt += f"\n\n问题：{q}\n要求：只依据参考资料回答，找不到就说不知道。"
```

```
查询：钱能退回我的卡里吗
块        BM25   LSA cos  token   判定
D1-1     6.97     0.553     29   收下（累计 29/200）
D1-0     6.62     0.699     40   收下（累计 69/200）
D2-1     1.92     0.023     44   丢弃（不相关）
D5-0     3.29     0.004     42   收下（累计 111/200）   ← 假阳性，被留下了
```

最终 169 token（正文 111 + 模板开销 58）。

**注意最后一行**：`D5-0`（优惠券）和查询毫无关系，但 BM25 给了 3.29，过了阈值。这说明双阈值也会漏——**RAG 的错误往往不是"没找到"，而是"找到了一堆看似相关的噪音"**，模型会把噪音当事实用。这就是为什么需要 rerank 模型（第二道打分）和"引用必须标注来源"的 prompt 约束。

还得注意 **模板开销 58 token**：`"参考资料：\n[1] ...\n问题：\n要求："` 这些固定文本每轮都要付钱——你的 token 预算不能只算资料。

---

### 9.8 流式：HTTP 层到底发生了什么

`mock_server.py` 是一个 150 行的 OpenAI 兼容服务，`llm_client.py` 只用标准库（`urllib`）去调它。**这段是真跑通的**，不是示意图。

#### 服务端：一帧 SSE 就是一个字符串拼接

`mock_server.py` 里造帧只有这一个函数，把 OpenAI 的 chunk 格式拆开看：

```python
def chunk(delta: dict, finish: str | None = None) -> bytes:
    payload = {
        "id": "chatcmpl-mock",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": MODEL,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode()
```

流式时服务端就干一件事——把一段话切成小片、每片写一帧、`flush()`、停 10ms：

```python
def _stream(self, tool: bool) -> None:
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.end_headers()

    self.wfile.write(chunk({"role": "assistant", "content": ""}))
    self.wfile.flush()

    if tool:
        # tool_calls 的分片：先给 id/name，再把 arguments 拆成碎片
        self.wfile.write(chunk({"tool_calls": [{
            "index": 0, "id": "call_mock_1", "type": "function",
            "function": {"name": "query_order", "arguments": ""},
        }]}))
        for i in range(0, len(REPLY_TOOL_ARGS), 8):     # 每 8 个字符一片
            piece = REPLY_TOOL_ARGS[i:i + 8]
            self.wfile.write(chunk({"tool_calls": [{
                "index": 0, "function": {"arguments": piece},
            }]}))
            self.wfile.flush()
            time.sleep(0.01)
        self.wfile.write(chunk({}, finish="tool_calls"))
    else:
        for i in range(0, len(REPLY_TEXT), 3):          # 正文每 3 个字一片
            self.wfile.write(chunk({"content": REPLY_TEXT[i:i + 3]}))
            self.wfile.flush()
            time.sleep(0.01)
        self.wfile.write(chunk({}, finish="stop"))

    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()
```

#### 客户端：三行协议知识 + 按 index 拼碎片

读 SSE 的循环就三条规则：每帧 `data:` 开头、帧间空行、最后一帧是 `data: [DONE]`。**没有 WebSocket，没有二进制协议，就是 HTTP chunked + 纯文本**。

```python
def iter_deltas(payload: dict) -> Iterator[Delta]:
    """解析 SSE。注意：不能 read() 一口气读完，那样就失去流式的意义了。"""
    with _post(payload) as resp:
        for raw in resp:                           # 逐行读
            line = raw.decode("utf-8", "replace").strip()
            if not line or not line.startswith("data:"):
                continue                           # 空行/注释帧跳过
            data = line[5:].strip()
            if data == "[DONE]":
                return
            obj = json.loads(data)
            choice = obj["choices"][0]
            delta = choice.get("delta") or {}
            yield Delta(
                text=delta.get("content") or "",
                tool_calls=delta.get("tool_calls") or [],
                finish_reason=choice.get("finish_reason"),
            )
```

关键在拼装：**必须按 `index` 累积字符串，不是替换**。这就是 `Assembled.feed` 的全部内容：

```python
@dataclass
class Assembled:
    """把碎片重新拼成一条完整回复。"""
    text: str = ""
    tool_calls: dict[int, dict] = field(default_factory=dict)

    def feed(self, d: Delta) -> None:
        self.text += d.text
        for tc in d.tool_calls:
            idx = tc.get("index", 0)
            slot = self.tool_calls.setdefault(
                idx, {"id": "", "name": "", "arguments": ""}
            )
            if tc.get("id"):
                slot["id"] = tc["id"]
            fn = tc.get("function") or {}
            if fn.get("name"):
                slot["name"] = fn["name"]
            if fn.get("arguments"):
                slot["arguments"] += fn["arguments"]      # 关键：字符串拼接，不是替换

    def message(self) -> dict:
        if not self.tool_calls:
            return {"role": "assistant", "content": self.text}
        return {
            "role": "assistant",
            "content": self.text or None,
            "tool_calls": [
                {"id": s["id"], "type": "function",
                 "function": {"name": s["name"], "arguments": s["arguments"]}}
                for _, s in sorted(self.tool_calls.items())
            ],
        }
```

#### TTFT 才是用户感知的延迟

一次实测（`python llm_client.py` 对着本机 `mock_server.py`）：

```
非流式  : 81ms  → 用户干等 81ms 才看到第一个字
流式    : 首字 3ms | 全部完成 110ms | 差值 107ms 全是生成时间
```

**总耗时流式反而更长**（110ms vs 81ms，多了分帧和网络分片的开销），但**首字早了 20 多倍**。这就是为什么所有聊天产品都做流式——用户不介意等 10 秒，介意的是 10 秒里屏幕一动不动。

（绝对值每次跑都不同：非流式 80~90ms，首字 3~16ms 取决于首次连接；但「差值」稳定在 107ms 左右——正文 28 字 ÷ 每帧 3 字 = 10 帧 × 10ms `sleep`，这部分是服务端人为设定的"生成耗时"。）

#### tool_calls 的 arguments 是碎片

同一份代码跑工具分支，服务端按每 8 个字符切一刀，客户端打出来的就是 4 片：

```
    收到参数碎片 '{"order_'
    收到参数碎片 'id": "SO'
    收到参数碎片 '-2026120'
    收到参数碎片 '3-001"}'

  拼装结果 name=query_order
  arguments={"order_id": "SO-20261203-001"}
  json.loads 成功 → {'order_id': 'SO-20261203-001'}
```

**必须按 `index` 累积字符串，不是替换。** 分片可能把中文、转义引号、甚至一个 UTF-8 字节切成两半（跟 9.2 的 BPE 是同一件事：字节没有"字符"概念）。漏掉这个细节，你的流式工具调用会在生产环境偶发 `JSONDecodeError`，而且**只在特定网络条件下复现**。

#### 429 必须先读 Retry-After

客户端发请求的 `_post` 里，重试只认三类可重试错误（429/5xx 和网络错误），而且先看服务端给的 `Retry-After`：

```python
def _post(payload: dict, timeout: float = 30.0, retries: int = 3):
    data = json.dumps(payload, ensure_ascii=False).encode()
    url = f"{BASE_URL}/chat/completions"

    for attempt in range(1, retries + 1):
        req = Request(url, data=data, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        })
        try:
            return urlopen(req, timeout=timeout)
        except HTTPError as e:
            retryable = e.code in (429, 500, 502, 503, 504)
            if retryable and attempt < retries:
                # Retry-After 优先：这是服务端明确告诉你等多久，比自己猜准
                wait = float(e.headers.get("Retry-After") or 2 ** attempt)
                print(f"    [retry] HTTP {e.code}，{wait:.0f}s 后第 {attempt + 1} 次尝试")
                time.sleep(wait)
                continue
            body = e.read().decode("utf-8", "replace")[:200]
            raise RuntimeError(f"HTTP {e.code}: {body}") from e
        except URLError as e:
            if attempt < retries:
                wait = 2 ** attempt
                print(f"    [retry] 网络错误 {e.reason}，{wait}s 后重试")
                time.sleep(wait)
                continue
            raise
    raise RuntimeError("unreachable")
```

服务端在 `Handler.do_POST` 里用一条特殊消息触发 429 并带上 `Retry-After: 1`，客户端实测输出：

```
    [retry] HTTP 429，1s 后第 2 次尝试
  最终成功，总耗时 1.0s（服务端 Retry-After: 1）
```

**`Retry-After` 是服务端明确告诉你等多久，比自己猜准。** 没有这个头才退到指数退避。这和爬虫课 8.4 节是同一套逻辑——因为面对的都是"服务端过载"这个物理事实。（注意 `e.headers` 是 `http.client.HTTPMessage`，大小写不敏感；`e.read()` 读完 body 才能复用连接，这里也读了。）

---

### 9.9 成本工程：三个乘法

```
成本 = 输入 token × 输入单价 + 输出 token × 输出单价 + 重试次数 × 上面两项
延迟 ≈ TTFT + 输出 token 数 ÷ 输出速度
```

每一条都能落到一个函数上——响应里的 `usage` 就是账单的原始数据（`llm_client.py` 非流式输出里能看到 `{'prompt_tokens': 128, 'completion_tokens': 24, 'total_tokens': 152}`）：

```python
# 假设单价：元 / 百万 token（换成你用的模型价目表）
PRICE_IN, PRICE_OUT = 0.15, 0.60

def cost_cny(usage: dict) -> float:
    return (usage["prompt_tokens"] * PRICE_IN
            + usage["completion_tokens"] * PRICE_OUT) / 1_000_000

print(cost_cny({"prompt_tokens": 128, "completion_tokens": 24}))    # 3.36e-05 元
```

**输出单价通常是输入的 3~4 倍**，因为输出是逐 token 串行生成的，输入可以并行处理。所以：

| 手段 | 省什么 | 代价 |
|---|---|---|
| 精简 system prompt | 每轮输入 token | 指令变弱，要重测 |
| RAG 只塞 top-3 而非 top-10 | 输入 token | 可能漏掉关键资料 |
| 对话历史滚动摘要 | 输入 token | 丢细节 |
| 结构化输出替代长文 | 输出 token | 前端要改 |
| prompt caching（前缀缓存） | 重复的 system + few-shot | 依赖厂商支持 |
| 小模型做分类、大模型做生成 | 路由后的大头 | 两套 prompt 要维护 |

**最容易被忽略的是重试**。一个 3 次重试的失败请求，成本是 1 次的 3 倍，而你可能在监控里只看到"成功 1 次"：

```python
attempts = 0
for _ in range(3):
    attempts += 1
    if call_llm():
        break
billed = cost_cny(usage) * attempts      # 按发出次数记账，不是按成功次数
```

**统计成本时要按"实际发出的请求数"算，不是按"成功的请求数"算。**

---

### 9.10 怎么判断"改好了"

这是 LLM 应用和传统开发最大的差别：**没有编译器告诉你对不对**。

最小可用方案（`rag.py` 里已经在用）——一份带标注的 `(查询, 期望文档)` 列表，加一个只做计数的评测函数：

```python
CASES = [
    ("退款多久到账", "D1"),
    ("钱能退回我的卡里吗", "D1"),
    ("VIP 有什么好处", "D6"),
    # ... 50 条就够起步
]

def eval_retriever(fn, cases, chunks, k: int = 3):
    """fn(q) 返回候选块下标；命中看 top1，MRR 看期望文档排在第几。"""
    hit, mrr = 0, 0.0
    for q, gold in cases:
        docs = [chunks[i]["doc"] for i in fn(q)[:k]]
        if docs and docs[0] == gold:
            hit += 1
        if gold in docs:
            mrr += 1.0 / (docs.index(gold) + 1)
    return hit / len(cases), mrr / len(cases)
```

这个函数就是 9.7 里 `BM25 9/11 (81.8%) MRR=0.818` 那三行的来源。三条纪律：

1. **改 prompt 前先跑一遍基线**，否则你不知道是变好还是变坏
2. **测试集和调参用的样例必须分开**——否则就是我这节课犯的错（LSA 那个 100%）；`rag.py` 里 `EVAL` 和 `EVAL_HARD` 就是两个分开的集合
3. **指标要分层**：检索命中率 / 回答正确率 / 格式合规率 / 拒答率。一个笼统的"好用"没法优化

**LLM 的回归测试和普通单测的唯一区别是：输出不确定。** 所以断言要写成"包含关键事实"、"格式符合 schema"、"不包含禁用词"，而不是"等于某段文本"：

```python
import json

def check_factual(answer: str) -> None:
    assert "7 天" in answer                 # 关键事实必须出现
    assert "不知道" not in answer           # 不该拒答的用例不能拒答

def check_schema(answer: str) -> None:
    obj = json.loads(answer)                # 必须能解析
    assert set(obj) == {"answer", "source"}

def check_refusal(answer: str) -> None:
    assert "资料中未提及" in answer          # 应该拒答的用例，看它有没有守住
```

---

### 9.11 练习

1. **改 `mechanics.py` 的采样部分**：给 `sample()` 加 `frequency_penalty`（已出现过的 token 减分），把 T=0.001 那 8 个「的」打断。要求打印出惩罚前后的 logits 对比。
2. **给 `rag.py` 加 rerank**：检索 top-10 后，用"查询词覆盖率 + LSA 相似度"加权重排取 top-3。目标是把 `EVAL_HARD` 从 5/6 提到 6/6，并且 `寄过来的东西还没收到` 那条要修对。
3. **给 `agent.py` 加并发工具调用**：让模型一次返回两个 `tool_calls`（查订单 + 查政策），用 `concurrent.futures` 并行执行，观察 trace 顺序。回答：什么情况下**不能**并发（提示：有依赖的参数）。
4. **给 `llm_client.py` 加成本核算**：在 `demon_non_stream` 的响应里读 `usage`，用 9.9 的 `cost_cny` 算这次请求花了多少钱，累计到会话级。要求流式和非流式都能算（提示：流式的 usage 在哪一帧？`stream_options={"include_usage": true}`，mock_server 目前没实现这一帧，要顺手补上）。
5. **设计一个评测集**：给你现在手头任意一个 LLM 场景写 30 条带标注的用例，分"应该答"和"应该拒答"两类，跑出基线。**这是本课唯一无法用代码验证、但价值最高的练习。**

---

### 9.12 本课结论

**LLM 应用开发，90% 的工作不是"和模型对话"，而是围绕一个不可靠的纯函数建可靠的外壳。**

四句话带走：

1. **token 是唯一真实的计量单位** —— 成本、上下文、算数能力，全部由它决定
2. **注意力和采样是可计算的** —— 前者解释成本，后者解释不确定性
3. **模型只提议，你执行** —— 工具调用、RAG、格式化，控制流全在你的 Python 里
4. **没有评测就没有优化** —— 靠感觉改 prompt，等于在黑暗中调参

和 Kotlin 的对照收个尾：

| Kotlin 世界 | LLM 世界 |
|---|---|
| 编译器保证类型 | 你写 schema + 校验器 |
| 单测断言相等 | 断言"包含/符合/不包含" |
| 异常是显式的 | 模型会静默地编造 |
| 性能靠测量 | 性能靠 token 计数 |
| 依赖是确定的版本 | 模型版本升级 = 行为漂移，必须锁版本 |


<a id="l10"></a>

## 第 10 课　微调与本地部署

> 第 9 课你是在**调用**别人的模型。这一课把它拿回自己手里：改它的行为，然后自己托管。
>
> 全部实测。tiny GPT 是手写的 3 层模型（301,440 参数），CPU 上跑，不依赖 transformers/peft；钱花在哪、掉多少点，都是真数字。


> **学完能做到**：① 拿到一个模型先算显存账本，再决定全参、LoRA 还是 QLoRA；② 说清 loss mask 与 padding attention mask 是两件事；③ 量化前后用任务准确率验收，不再只看 loss。

```
lesson10_finetune/
├── lora_calc.py     # 账本：参数量与显存计算器（纯算术，改配置就能算你的模型）
├── tiny_gpt.py      # 手写 Transformer + LoRALinear + KV cache
├── sft_lora.py      # 全参 / LoRA(r 扫描) / 只训 head 的对比实验
├── quantize.py      # int8/int4/NF4 误差实测 + merge 顺序实验
└── serve_local.py   # KV cache、batch、调度、OpenAI 兼容服务
```


### 10.0 先回答一个前置问题：你真的需要微调吗

三件事经常被混为一谈，代价差一到两个数量级：

| 手段 | 改什么 | 典型成本 | 生效速度 | 适合解决 |
| --- | --- | --- | --- | --- |
| 提示工程 | 输入 | 0 | 立刻 | 输出不对、格式不稳 |
| RAG（第 9 课） | 上下文 | 中 | 立刻 | 缺知识、要引用、要更新 |
| 微调（本课） | 权重 | 高 | 慢（要重训） | 学不会的风格、固定格式、领域术语、降本 |

判断顺序只有一条：**知识用 RAG，行为用微调**。

模型不知道你公司的报销标准——这是知识，塞进上下文就行；模型写不出你公司的公文腔——这是行为，只能微调。

有一个例外值得记住：微调可以把"长提示"压缩进权重。如果你每条请求都带 2000 token 的 few-shot 示例，微调一次省下的是**每次推理的钱**。这是微调最被低估的用途。


### 10.1 账本先行：先算显存，再写第一行代码

微调失败最常见的原因不是算法，是显存。所以在动手之前，先把数算清楚。

`lora_calc.py` 是纯算术，没有任何魔法：

```python
def full_sft_memory(p: int, seq: int, batch: int, hidden: int, layers: int) -> dict[str, float]:
    """全参 SFT（混合精度 + AdamW，无 offload）的显存拆解。"""
    weights = 2 * p              # bf16 权重
    grads = 2 * p                # bf16 梯度
    master = 4 * p               # fp32 master weight（优化器更新用）
    adam_m = 4 * p               # AdamW 一阶矩
    adam_v = 4 * p               # AdamW 二阶矩
    # 激活：粗略 2 * seq * batch * hidden * layers * 几个中间张量（经验系数 ~10）
    activ = 2 * 10 * seq * batch * hidden * layers
    return {"权重(bf16)": weights, "梯度(bf16)": grads, "fp32主权重": master,
            "Adam m": adam_m, "Adam v": adam_v, "激活(粗估)": activ}
```

跑法：`python lora_calc.py --model qwen2.5-7b --r 8 --seq 2048 --batch 1`（`--model` 还能换 `qwen2.5-1.5b` / `llama3.1-8b`）。

Qwen2.5-7B（7,615,487,488 参数，逐项算出来的，和官方 7.62B 对得上）：

| 项目 | 全参 SFT | LoRA (r=8) | QLoRA |
| --- | --- | --- | --- |
| 权重(bf16) | 14.18 GiB | 14.18 GiB | 3.55 GiB（NF4） |
| 梯度 | 14.18 GiB | 0.02 GiB | — |
| fp32 主权重 | 28.37 GiB | — | — |
| Adam m / v | 28.37 + 28.37 GiB | 0.04 GiB | 0.06 GiB |
| 激活（seq=2048, b=1, 粗估） | 3.83 GiB | 3.83 GiB | 3.83 GiB |
| **合计** | **117.31 GiB** | **18.07 GiB** | **7.76 GiB** |
| 可训练参数 | 7,615,487,488 (100%) | 5,046,272 (0.066%) | 同左 |

三个数记住就够了：

- 全参 SFT 的显存 ≈ **16 字节/参数**（不是 2 字节！很多人按 2 算，然后 OOM）
- LoRA 的显存 ≈ 基座权重 + 激活，梯度与优化器状态只按 adapter 算
- 7B 全参要 8 张 80G 卡，QLoRA 一张 24G 就能跑

同文件的 `lora_memory()` 是同一套乘法，唯一要盯的是最后那行 `activ`：

```python
def lora_memory(p_base: int, p_lora: int, seq: int, batch: int, hidden: int, layers: int,
                base_bits: float = 16) -> dict[str, float]:
    """LoRA：基座冻结不动，只有 A/B 需要梯度与优化器状态。"""
    weights = p_base * base_bits / 8        # 基座仍按 bf16 存
    lora_w = 2 * p_lora                     # A、B 两个矩阵
    lora_g = 2 * p_lora
    lora_state = 8 * p_lora                 # AdamW fp32 m + v
    activ = 2 * 10 * seq * batch * hidden * layers    # 注意：冻结层也要存激活（要反传穿过）
    return {"基座权重": weights, "LoRA权重+梯度": lora_w + lora_g,
            "LoRA优化器状态": lora_state, "激活(粗估)": activ}
```

注意表里最后一行——激活占 3.83 GiB 且**不随方案变化**。LoRA 冻结了权重，但反传还是要穿过每一层，中间激活一个都不能少。所以"LoRA 能让我 batch 开很大"是错觉：省的是参数侧，不是激活侧。想省激活只能减 batch、减长度，或者上梯度检查点。

顺带一个易错点，`lora_calc.py` 里直接跑一遍就能看到：

```
r         LoRA参数        占比      额外显存
1          630,784    0.008%        0.01 GiB
8        5,046,272    0.066%        0.06 GiB
64      40,370,176    0.530%        0.45 GiB
128     80,740,352    1.060%        0.90 GiB
```

r 翻倍，参数就翻倍，是严格线性的。所以"r 大一点更保险"是拿显存换心安，不是免费的。


### 10.2 SFT 到底在训什么：两个 mask，别搞混

监督微调（SFT）看着像"继续预训练"，区别只有一个：**只对回答部分算 loss**。

```python
def build_sft_ids(q: str, a: str) -> tuple[list[int], list[int]]:
    """
    拼成一条序列，并给出 loss_mask。
    [USER] q [ASSISTANT] a [EOS]
    只有从 [ASSISTANT] 之后（含）的 token 参与 loss —— 这就是 loss masking。
    """
    prefix = tok.encode(SPECIAL["user"] + q + SPECIAL["assistant"])
    answer = tok.encode(a + SPECIAL["eos"])
    ids = prefix + answer
    mask = [0] * len(prefix) + [1] * len(answer)
    return ids, mask
```

为什么必须这样？如果提问段也算 loss，模型会学会**复述你的问题**——你的 token 有一半花在重复输入上，而且回答质量变差。

变长样本要右侧 pad 到同一长度才凑得成 batch，这一步由 `make_sft_batch()` 做（注意 `lm` 也要跟着右移一位对齐）：

```python
def make_sft_batch(batch: int, seq: int, gen: torch.Generator, words: list[str]):
    """SFT batch：右侧 pad 到同一长度，mask 同步 pad 为 0。"""
    ids_list, mask_list = [], []
    for _ in range(batch):
        q, a = make_sft_sample(random.choice(words))     # q="say:word", a=word.upper()+"!"
        i, m = build_sft_ids(q, a)
        ids_list.append(i)
        mask_list.append(m)

    x = torch.full((batch, seq), tok.pad, dtype=torch.long)
    y = torch.full((batch, seq), tok.pad, dtype=torch.long)
    lm = torch.zeros((batch, seq), dtype=torch.float)
    for k, (i, m) in enumerate(zip(ids_list, mask_list)):
        n = min(len(i), seq)
        x[k, :n] = torch.tensor(i[:n])
        # 目标右移一位：位置 t 的 logits 预测 t+1 的 token
        y[k, :n - 1] = torch.tensor(i[1:n])
        lm[k, :n - 1] = torch.tensor(m[1:n])
    lm[:, 0] = 0
    return x, y, lm
```

loss_mask 在模型里只有最后两行起作用（`TinyGPT.forward`）：

```python
loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1),
                       reduction="none")
if loss_mask is not None:
    m = loss_mask.reshape(-1).float()
    loss = (loss * m).sum() / m.sum().clamp(min=1)     # 只在 mask==1 的位置取平均
else:
    loss = loss.mean()
```

这里有个新手必踩的坑：**loss mask 和 attention mask 是两件事**。

- `loss_mask` 决定"这个位置的预测算不算损失"
- `attention mask` 决定"这个位置能不能被别的 token 看到"

变长样本右侧 padding 到同一长度时，pad token 会作为 key 混进注意力里。你只做了 loss mask，pad 依然污染上下文。我在写这一课的代码时就踩了：

```
（只做 loss mask，不做 padding attention mask）
全参微调 800 步，训练 loss 降到 0.006，任务准确率 0% —— 完美过拟合了错误的东西
```

补上 attention mask 之后才正常。代码里长这样：

```python
causal = torch.ones(T, T, dtype=torch.bool).tril()
keep   = (idx != self.pad_id)[:, None, None, :]     # (B,1,1,T)
mask   = causal[None, None] & keep                  # 因果 + padding 合成一个
out = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
```

注意 `scaled_dot_product_attention` 不允许同时传 `attn_mask` 和 `is_causal=True`，必须自己合成。没有 pad 时才走 `is_causal=True` 的快路径。


### 10.3 LoRA：一个加法，和三个必须记住的细节

LoRA 的全部数学就一行：

```
ΔW = (α / r) · B·A          B: d_out × r      A: r × d_in
W' = W + ΔW
```

`α/r` 是缩放系数（通常取 `alpha = 2r`，于是缩放为 2）。`B` 把 d_in 压到 r，`A` 把 r 升回 d_out —— 中间的 r 就是"秩"，也就是这个补丁能表达多少种变化。

对一个 4096×4096 的投影层，全参是 1677 万个参数；r=8 的 LoRA 是 65,536 个，还不到 0.4%。

三个细节，每一个都对应一个真实的 bug：

**细节一：B 初始化为 0。** 这样训练开始时 `ΔW = 0`，模型行为与基座**完全一致**。如果你用随机初始化，第一步就会把预训练的权重冲坏，loss 直接起飞。

```python
self.A = nn.Parameter(torch.empty(r, base.in_features))
self.B = nn.Parameter(torch.zeros(base.out_features, r))
nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))   # A 正常初始化，B 置零
```

**细节二：先 freeze 全部，再注入。** 只冻结"被注入的那层"不叫 LoRA。

```python
def inject_lora(model, r, targets):
    for p in model.parameters():      # ← 这一行漏了，就不是 LoRA
        p.requires_grad = False
    ...
```

我漏过这一行，结果可训练张量从 12 个变成 35 个——多出来的是没被注入的 k_proj / o_proj / MLP。loss 会正常下降，你根本发现不了，直到显存账单对不上。

**细节三：merge 是无损的。** 推理前把 `BA` 加回 `W`，得到一个普通 Linear，零额外开销：

```python
w = base.weight.data + self.scaling * (self.B.data @ self.A.data)
```

实测 6 组不同 r，merge 前后输出差 `9.2e-06 ~ 5.2e-05`，就是 float32 的舍入误差。这是 LoRA 相对 Adapter 的决定性优势——Adapter 多一层，永远合并不掉。


### 10.4 实测：全参 vs LoRA vs 只训 head

实验设置：先在一个小语料上预训练出基座（验证 loss 0.66），再在指令数据上做 SFT，任务是 `say:hello` → `HELLO!`（复制 + 大写 + 感叹号）。800 步，同一份数据，同一个随机种子。

实验主体就是 `sft_lora.py` 的 `finetune()` —— 三个方案只差 `mode` 一个字符串（节选，略去计时和 merge 检查）：

```python
def finetune(mode: str, r: int = 8, targets=("q_proj", "v_proj"), steps: int = 800,
             lr: float = 1e-3, batch: int = 16) -> dict:
    model = TinyGPT(cfg())
    model.load_state_dict(load_base().state_dict())      # 每一行都从同一个基座出发

    if mode == "full":
        for p in model.parameters():
            p.requires_grad = True
        opt_params = list(model.parameters())
        lr = lr * 0.5                                   # 全参 lr 必须更低，否则一步毁掉基座
    elif mode == "lora":
        n = inject_lora(model, r=r, targets=targets)
        opt_params = [p for p in model.parameters() if p.requires_grad]
        assert len(opt_params) == 2 * n                 # 每层只多 A、B 两个张量
    elif mode == "head":
        for p in model.parameters():
            p.requires_grad = False
        model.lm_head.weight.requires_grad_(True)
        opt_params = [model.lm_head.weight]

    opt = torch.optim.AdamW(opt_params, lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps)
    pre_x, pre_y = eval_batch()                          # 固定的预训练验证 batch
    pre_loss_before = eval_loss(model, pre_x, pre_y)     # 「遗忘」的基线

    loss_hist = []
    for step in range(steps):
        x, y, m = make_sft_batch(batch, cfg().max_seq, gen, tr_words)
        _, loss = model(x, y, m)                         # m 就是 10.2 的 loss_mask
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        sched.step()
        loss_hist.append(loss.item())

    pre_loss_after = eval_loss(model, pre_x, pre_y)      # 遗忘 = after - before
    acc, _ = eval_task_acc(model, TRAIN_WORDS)           # 见过的词
    acc_oov, _ = eval_task_acc(model, OOV_WORDS)         # 生词
    return {"trainable": count(model)[1], "sft_loss": sum(loss_hist[-20:]) / 20,
            "acc": acc, "acc_oov": acc_oov,
            "pre_loss_before": pre_loss_before, "pre_loss_after": pre_loss_after}
```

「任务准确率」不是看 loss，而是真的让模型生成、逐字比对（`eval_task_acc`）：

```python
@torch.no_grad()
def eval_task_acc(model: nn.Module, words: list[str], max_new: int = 24):
    model.eval()
    exact = 0
    for w in words:
        q, a = make_sft_sample(w)                        # a = w.upper() + "!"
        prompt = tok.encode(SPECIAL["user"] + q + SPECIAL["assistant"])
        idx = torch.tensor([prompt])
        out = []
        for _ in range(max_new):
            logits, _ = model(idx)
            nxt = logits[0, -1].argmax().item()          # 贪心解码
            if nxt == tok.stoi[SPECIAL["eos"]]:
                break
            out.append(nxt)
            idx = torch.cat([idx, torch.tensor([[nxt]])], dim=1)
        exact += (tok.decode(out) == a)
    model.train()
    return exact / len(words)
```

表里每一行则由 `main()` 里的 `plan` 依次调 `finetune` 跑出来——顺序就是「先试最便宜的」：

```python
plan = [("full", 0, ATT_TARGETS, 1e-3)]                                   # 全参
plan += [("lora", r, ATT_TARGETS, 1e-3) for r in (1, 2, 4, 8, 16)]        # 扫 r
plan.append(("lora", 8, ALL_TARGETS, 1e-3))                               # 注入到 MLP：参数 5 倍
plan.append(("lora", 8, ATT_TARGETS, 2e-4))                               # 同 r，只降学习率
plan.append(("lora", 8, ALL_TARGETS, 2e-4))
plan.append(("head", 0, ATT_TARGETS, 1e-3))                               # 只训 lm_head
```

| 方案 | r | lr | 可训练参数 | 占比 | 任务 loss | 见过的词 | 生词 | 预训练 loss | 遗忘 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 基座（未微调） | — | — | 0 | — | — | 0% | 0% | 0.66 | — |
| 全参微调 | — | 1e-3 | 301,440 | 100% | 0.00 | 100% | 0% | 1.62 | +0.96 |
| LoRA | 1 | 1e-3 | 960 | 0.32% | 2.16 | 0% | 0% | 3.21 | +2.55 |
| LoRA | 2 | 1e-3 | 1,920 | 0.63% | 1.37 | 8% | 0% | 3.56 | +2.89 |
| LoRA | 4 | 1e-3 | 3,840 | 1.26% | 0.46 | 54% | 0% | 3.48 | +2.82 |
| LoRA | 8 | 1e-3 | 7,680 | 2.48% | 0.09 | 96% | 0% | 3.67 | +3.00 |
| LoRA | 16 | 1e-3 | 15,360 | 4.85% | 0.04 | 100% | 0% | 3.25 | +2.59 |
| LoRA（含 MLP） | 8 | 1e-3 | 40,704 | 11.9% | 0.01 | 100% | 0% | 1.91 | +1.25 |
| LoRA | 8 | 2e-4 | 7,680 | 2.48% | 2.41 | 0% | 0% | 1.88 | +1.21 |
| LoRA（含 MLP） | 8 | 2e-4 | 40,704 | 11.9% | 0.08 | 100% | 0% | 1.32 | **+0.66** |
| 只训 lm_head | — | 1e-3 | 5,856 | 1.94% | 0.03 | 100% | 0% | 4.09 | +3.43 |

"见过的词"是训练集里的词，"生词"是五个从没出现过的词。这张表有四个反直觉的地方。

**结论一：r 不是线性的，是断崖的。**

r=1 完全学不会（0%），r=2 只有 8%，r=4 到 54%，r=8 才 96%。你会以为"参数少一点只是效果差一点"，实际是"根本不动"。原因是低秩太小的时候，`ΔW` 的表达能力不足以改变输出分布的方向，梯度一直在原地打转。

实践含义：调 LoRA 别从 r=1 开始试，**从 r=8 或 16 起**，往下降找最小可用值。

**结论二："LoRA 天然防遗忘"是误解。**

全参微调遗忘 +0.96，LoRA r=8 遗忘 +3.00，**LoRA 更严重**。

为什么？LoRA 的改动被限制在低秩子空间里，为了完成新任务，它必须在这个受限空间里使劲拧，反而把注意力分布整体拉偏。全参微调有 30 万参数的余量，可以用"局部小改动"完成任务。

真正决定遗忘的是**学习率 × 步数 × 改动幅度**。表里 LoRA r=8 把 lr 从 1e-3 降到 2e-4，遗忘从 +3.00 掉到 +1.21；再把 MLP 也注入（容量更大、改动更分散），降到 +0.66——比全参微调还轻。

LoRA 真正的价值不是"防遗忘"，是两条：改动集中在一个可丢弃的附件里（删掉 adapter 就回到基座），以及单卡能跑。

**结论三：只训 lm_head，5856 个参数就能 100% 学会。**

任务是逐字复制 + 大写，attention 不需要改，只改输出层映射就够了。代价是遗忘最严重（+3.43），因为输出层是所有 token 的必经之路。

实践含义：**先试最便宜的方案**。head-only → LoRA r=8 → LoRA 全层 → 全参，每一级都要跑评测，不要一上来就全参。

**结论四：生词准确率全是 0%。**

所有方案，包括全参微调，对没见过的词都是 0%。模型学到的是"这两个词对应这个输出"的记忆映射，不是"把字符复制一遍并大写"的规则。

这条最重要：**微调不会给模型新能力，只会改写它已有的能力。** 基座不会做算术，微调也教不会；基座能做但做得不好（格式乱、语气不对），微调能把它拧正。

所以"用微调让模型学会我的领域知识"——这件事从一开始就不成立。那是 RAG 的活。


### 10.5 量化：NF4，以及那 29 个点去哪了

4 bit 存权重，凭什么不崩？因为权重近似正态分布，而等间距切分对正态分布是最差的切法。

`quantize.py` 里 12 行代码就能生成 NF4 的 16 个 level：

```python
nd = NormalDist()
levels = [nd.inv_cdf((i + 0.5) / 16) for i in range(16)]   # 等概率分位
t = np.array(levels) / abs(max(levels, key=abs))            # 归一化到 [-1,1]
```

等概率切分的意思是：每个 level 覆盖的概率质量相同。中间密、两边疏，正好贴合正态的"中间挤、两头稀"。代价是间距不均、解码要查表；收益是同样的 4 bit 误差更小。

实测（`blocks[0].attn.q_proj.weight`，真实训出来的权重）：

| 方案 | bits/weight | 相对误差 | cosine |
| --- | --- | --- | --- |
| fp16 | 16.00 | 0% | 1.00000 |
| int8 per-tensor | 8.00 | 1.117% | 0.99994 |
| int8 per-channel | 8.33 | 0.568% | 0.99998 |
| int4 per-tensor | 4.00 | 18.811% | 0.98283 |
| int4 group=64 | 4.50 | 9.324% | 0.99567 |
| **NF4 group=64** | **4.13** | **9.058%** | **0.99591** |
| int3 group=64 | 3.50 | 19.911% | 0.98074 |
| int2 group=64 | 2.50 | 46.253% | 0.90756 |

三个读数：

- int8 基本无损（0.57%），而且 **per-channel 比 per-tensor 好一倍**——每个输出通道一个 scale，几乎没成本，别省这一步
- int4 从 per-tensor 换到 group=64，误差从 18.8% 砍到 9.3%。"分组"是 4 bit 能用的前提
- int3 还能看（19.9%），int2 崩了（46.3%）。**4 bit 是甜点，3 bit 勉强，2 bit 别碰**——这就是为什么生产上全是 4 bit

「per-tensor vs group=64」的差别全在下面两个函数里（`quantize.py`，节选 int4 / nf4 分支）：

```python
def _quant_group(w: np.ndarray, levels: np.ndarray) -> np.ndarray:
    """一个 group 的权重压到候选电平上再还原：找最近邻 → 乘以 scale。"""
    scale = np.abs(w).max()                      # 每块一个 scale（absmax）
    if scale < 1e-12:
        return w.copy()
    norm = np.clip(w / scale, -1.0, 1.0)
    idx = np.abs(norm[..., None] - levels).argmin(axis=-1)
    return levels[idx] * scale

def qdq(w: np.ndarray, mode: str, group: int = 64) -> np.ndarray:
    """quantize-dequantize：模拟「存成低精度、算的时候再展开」。"""
    if mode == "int4_tensor":                    # 整个矩阵共用一个 scale
        return _quant_group(w.ravel(), np.linspace(-1, 1, 16)).reshape(w.shape)
    if mode in ("int4_group", "nf4_group"):
        lv = np.linspace(-1, 1, 16) if mode == "int4_group" else NF4   # NF4 就是上面那 16 个 level
        flat = w.ravel()
        pad = (-len(flat)) % group
        if pad:
            flat = np.concatenate([flat, np.zeros(pad, dtype=flat.dtype)])
        blocks = flat.reshape(-1, group)         # 每 64 个权重切一块
        q = np.stack([_quant_group(b, lv) for b in blocks]).ravel()[: w.size]
        return q.reshape(w.shape)
```

表里 `bits/weight` 那一列（为什么 NF4 是 4.13 而不是 4.00）来自 `bits_per_weight()`：

```python
def bits_per_weight(mode: str, group: int = 64) -> float:
    if mode == "int4_group":
        return 4 + 32 / group                    # 每 group 一个 fp32 scale → 4.50
    if mode == "nf4_group":
        # 双重量化：scale 也被压成 8 bit，每 256 个 group 再存一个 fp32 偏移 → 4.13
        return 4 + 8 / group + 32 / (group * 256)
```

整模型量化后看 loss，基座 0.663：

| 方案 | loss | 差 | 体积 |
| --- | --- | --- | --- |
| int8 per-tensor | 0.663 | ±0.00 | 294 KB |
| int4 per-tensor | 0.671 | +0.01 | 147 KB |
| NF4 group=64 | 0.671 | +0.01 | 152 KB |
| int3 group=64 | 0.663 | ±0.00 | 129 KB |
| int2 group=64 | 0.994 | +0.33 | 92 KB |

4 bit 只涨 0.01，看起来可以随便压。**但这张表会骗人**——因为它只测了语言建模，而且基座的权重冗余极高。

换成任务准确率，故事完全不同：

```
微调后（未量化）              acc=100%
A: merge → NF4 group=64       acc=71%      ← 掉 29 个点
B: 量化基座 + 高精度 adapter   acc=100%
对照: merge → INT4 per-tensor  acc=21%
```

同一份权重、同样 4 bit：存"预训练知识"几乎无损，存"微调刚学到的精细行为"损失巨大。

三个必须说清的细节：

1. **路线 B 是混合精度，不是纯 4 bit**。adapter 还是 fp32，所以它满血是应该的。代价是推理时每次都要额外算 LoRA 分支，不能 merge——vLLM 的 LoRA 热加载就是这个形态，一份基座挂 N 个租户的 adapter。
2. **路线 A 用的是最朴素的 RTN（四舍五入）**。生产上不会这么干：GPTQ / AWQ 会用校准数据做误差补偿，把 merge 后的权重重新"训"进 4 bit，同样 4 bit 掉点远小于 29 个点。RTN 只适合做可行性判断。
3. **顺序不能反**：先量化、再把 LoRA 加到量化权重上，等于在噪声上叠信号。

到底选 A 还是 B，看你要几个 adapter：一个就 merge 后跑 GPTQ/AWQ；十个租户各一份，就基座量化 + adapter 热插拔。


### 10.6 本地部署：三个决定吞吐的东西

模型训完、压完，接下来是自己托管。这一节全部实测。

**（1）KV cache：计算量省 33 倍，实测只快 1.4 倍**

| 生成 token | 无 cache | 处理 token 位 | 有 cache | 处理 token 位 | 计算量比 | 实测加速 |
| --- | --- | --- | --- | --- | --- | --- |
| 16 | 90.3 ms | 664 | 84.9 ms | 50 | 13.3x | 1.1x |
| 32 | 148.1 ms | 1,584 | 104.1 ms | 66 | 24.0x | 1.4x |
| 48 | 214.3 ms | 2,760 | 158.0 ms | 82 | 33.7x | 1.4x |

（同机重跑波动很大：保存下来的另一次输出是 16.3/84.9 → 11.6 ms、39.5/100.6 → 0.4x、211.4/156.4 → 1.4x。**看趋势别看绝对值**：n 越大节省越多。）

两个生成循环只差一件事——`gen_naive` 每步都重算全部历史，`gen_cached` 只在第一步（prefill）算提示，之后每步只喂 1 个 token（省掉计时）：

```python
@torch.no_grad()
def gen_naive(model, prompt_ids, n_new: int):
    ids = list(prompt_ids)
    out = []
    for _ in range(n_new):
        logits, _ = model(torch.tensor([ids]))          # 每次都把「提示 + 已生成」重算
        nxt = int(logits[0, -1].argmax())
        ids.append(nxt); out.append(nxt)
    return out

@torch.no_grad()
def gen_cached(model, prompt_ids, n_new: int):
    logits, kv = model.step(torch.tensor([prompt_ids]))  # prefill：整段提示算一次
    out = [int(logits[0, -1].argmax())]
    pos = len(prompt_ids)
    for _ in range(n_new - 1):
        logits, kv = model.step(torch.tensor([[out[-1]]]), cache=kv, pos_offset=pos)
        out.append(int(logits[0, -1].argmax()))          # decode：每步 1 个 token
        pos += 1
    return out
```

不缓存的话，每生成一个 token 都要把"提示 + 已生成的全部"重算一遍，总计算量是 O(n²)。

差额去哪了？单步拆开看：**处理 35 个 token 的一次前向 3.9 ms，处理 1 个 token 1.8 ms**。计算量差 35 倍，耗时只差 2.2 倍——因为每步的固定开销（Python 循环、小张量调度）就有 1.8 ms，它不随 token 数变化。

所以"KV cache 能加速 N 倍"这句话里，N 完全取决于固定开销占多大比例。GPU 上一次前向的固定开销被压到几十微秒，33 倍的计算量差距才会变成两位数的实测加速。**论文里的数字你复现不出来，多半卡在这。**

实现上有个坑：cache 必须**预分配**。我第一版用 `torch.cat` 每步拼接，结果每步都要重新分配并复制整段历史，长序列上这笔开销吃掉了 cache 省下的全部收益。改成一次性开 `(B, kv头, max_seq, head_dim)` 的 buffer、每步往里写，prefill 从 3.76 ms 降到 1.2 ms。

```python
# TinyGPT.step：第一次调用按 max_seq 一次开满，后面只写不分配
cap = self.cfg.max_seq
cache = [
    (torch.zeros(B, self.cfg.n_kv_heads, cap, self.cfg.head_dim),
     torch.zeros(B, self.cfg.n_kv_heads, cap, self.cfg.head_dim))
    for _ in self.blocks
]

# Attention.forward_cached：新 token 写到 pos，再把 [0:pos+T] 当历史读
k_buf[:, :, pos:pos + T] = k
v_buf[:, :, pos:pos + T] = v
k_all = k_buf[:, :, :pos + T]
```

还有一个更阴的坑：**buffer 大小算错时输出会静默漂移**。我第一次跑，naive 和 cached 的输出不一致，但代码不报错。修好之后才敢相信那个 `输出一致: True`。自研推理代码，这个断言比任何 benchmark 都值钱。

**（2）batch：工作量涨 16 倍，耗时只涨 27%**

做法就是把 `prompt_ids` 复制成 `batch` 行，每一步让 batch 条序列各吐出 1 个 token：`gen_batch()` 相比 `gen_cached` 只改了三行（`idx` 多一维、输出取整行）。

```python
@torch.no_grad()
def gen_batch(model, prompt_ids, n_new: int, batch: int):
    """同长度请求凑成一批一起解码：每步一次 forward 推进 batch 条序列。"""
    idx = torch.tensor([prompt_ids] * batch, dtype=torch.long)
    logits, kv = model.step(idx)                              # prefill batch 条
    cur = logits[:, -1].argmax(-1, keepdim=True)              # 每条各取下一个 token
    pos = len(prompt_ids)
    for _ in range(n_new - 1):
        logits, kv = model.step(cur, cache=kv, pos_offset=pos)   # 下一步：batch 条一起
        cur = logits[:, -1].argmax(-1, keepdim=True)
        pos += 1
    return cur[:, 0].tolist()
```

| batch | 整批耗时 | 总 token | tokens/s | 吞吐倍数 |
| --- | --- | --- | --- | --- |
| 1 | 102.3 ms | 32 | 312.9 | 1.0x |
| 2 | 107.5 ms | 64 | 595.6 | 1.9x |
| 4 | 108.9 ms | 128 | 1,175.6 | 3.8x |
| 8 | 118.5 ms | 256 | 2,160.0 | 6.9x |
| 16 | 129.2 ms | 512 | 3,963.3 | 12.7x |

关键在第二列：**整批耗时 ≈ 单条请求的延迟，几乎不随 batch 增长**。所以"加 batch"几乎不牺牲延迟就抬吞吐——直到显存或算力撞墙。

这也解释了为什么云端 API 便宜：它把你的请求和别人凑成一个 batch。你自己单卡跑 batch=1，单位成本高一个数量级。

线上要看的从来不是裸 tokens/s，而是**延迟 SLA 之内的 tokens/s**。

**（3）调度：静态批 124 步 vs 连续批 74 步**

12 个长度不一的请求（40/8/32/4/24/16/48/12/36/6/20/28），batch 上限 4：

```
静态批：124 步    ← 一批要等最慢的那条
连续批：74 步     ← 谁完成谁立刻换下一个进来
少跑 40%
```

这是纯调度模拟，不跑模型，只数「解码步数」：

```python
def sim_schedule(lengths: list[int], max_batch: int, continuous: bool) -> tuple[int, int]:
    steps = 0
    if not continuous:                                   # 静态批
        for i in range(0, len(lengths), max_batch):
            steps += max(lengths[i:i + max_batch])        # 整批等最慢的那条
        return steps, 0
    queue, running = list(lengths), []                   # 连续批
    while queue or running:
        while len(running) < max_batch and queue:
            running.append(queue.pop(0))                  # 缺口立刻补位
        running = [r - 1 for r in running]
        steps += 1
        running = [r for r in running if r > 0]           # 完成的让出槽位
    return steps, 0
```

静态批的空转来自"最慢的那条"：4 和 48 放一批，短的那条空等 44 步。

连续批的空转接近 0，但它有个前提：请求长度不一，KV cache 就无法拼成一个连续张量。**PagedAttention 干的就是这件事**——把 KV cache 切成固定大小的块，按块索引。这是 vLLM 的核心创新，也是它吞吐能干翻原生 HF 一个数量级的原因。

**（4）KV cache 显存账本**

```
KV 字节数 = 2(K,V) × 层数 × batch × 序列长度 × kv头数 × head_dim × 每元素字节数
```

表格就是这个式子的直接求值：

```python
def cache_bytes(self, n_layers: int, batch: int = 1, seq: int = 0) -> int:
    """2(K,V) × 层数 × batch × seq × kv头 × head_dim × 2字节(fp16)。"""
    return 2 * n_layers * batch * seq * self.cfg.n_kv_heads * self.cfg.head_dim * 2
```

| 配置 | KV cache |
| --- | --- |
| Qwen2.5-7B, b=1, s=8K, fp16 | 448 MiB |
| Qwen2.5-7B, b=1, s=32K, fp16 | 1.8 GiB |
| Qwen2.5-7B, b=32, s=8K, fp16 | 14.0 GiB |
| Qwen2.5-7B, b=32, s=8K, int8 kv | 7.0 GiB |

这张表解释两件事：

- 为什么**长上下文比大 batch 更吃显存**——两者乘在同一个维度上，32K 上下文 × batch 32 是 128 倍，而权重一分钱不多花
- 为什么 **GQA 值钱**——kv 头从 28 降到 4，KV cache 直接砍到 1/7。MQA/GQA 省的不是算力，是这条 KV 流水线的显存带宽

**（5）选型：四个工具，四种场合**

| 工具 | 格式 | 适合 | 不适合 |
| --- | --- | --- | --- |
| llama.cpp | GGUF | 单机 CPU/Mac、离线、边缘设备 | 高并发服务 |
| Ollama | GGUF | 本地开发、个人用、快速试模型 | 生产多租户 |
| vLLM | safetensors + PagedAttention | GPU 服务、高并发、要 OpenAI 兼容 | 无 GPU、小内存 |
| SGLang | safetensors + RadixAttention | 多轮、共享前缀多的场景 | 生态比 vLLM 小 |

一条实用经验：**开发阶段用 Ollama（`ollama serve` 直接给你一个 OpenAI 兼容端点），上线换 vLLM（只改 base_url）**。模型格式和量化方式不同，但 API 层是同一套——这正是第 9 课那个 `llm_client.py` 能直接复用的原因。


### 10.7 接上你的应用：OpenAI 兼容是省事的关键

`serve_local.py` 里 60 行就是一个能用的兼容服务：

```python
def do_POST(self):
    if self.path != "/v1/chat/completions":
        self.send_error(404); return
    body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
    ...
    if stream:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        ...
        self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
```

跑起来之后，第 9 课的客户端一行不用改，只换 base_url：

```python
client = LlamaClient(base_url="http://127.0.0.1:8000/v1", model="tiny-gpt-local")
```

自信来源于这个协议足够简单：一个 POST、一个 JSON、流式就是 SSE 加三条规定（第 9 课 9.8 节）。自己实现一遍，你就再也不会被"为什么接不上"卡住。


### 10.8 本课新增的坑

| # | 坑 | 症状 | 正确做法 |
| --- | --- | --- | --- |
| 1 | 按 2 字节/参数算显存 | 一跑就 OOM，差 8 倍 | 全参 SFT 按 16 字节/参数算 |
| 2 | 只做 loss mask，不做 padding attention mask | 训练 loss 很低，准确率 0% | 两个 mask 分别处理，合成传入 SDPA |
| 3 | LoRA 只冻结被注入的层 | 显存对不上，优化器状态多一圈 | 先 `requires_grad=False` 全部，再注入 |
| 4 | 扩了词表却没训 embedding | LoRA 怎么训都学不会新 token | `modules_to_save=["embed_tokens","lm_head"]` |
| 5 | 先量化再 merge LoRA | 掉点严重且找不到原因 | merge 到 fp32 后再量化，或用 GPTQ/AWQ |
| 6 | KV cache 用 cat 动态拼接 | 长序列上 cache 反而更慢 | 预分配 buffer，按位置写入 |
| 7 | cache 的 RoPE 位置/因果 mask 写错 | 输出漂移但**不报错** | 断言 cached 与 naive 输出逐字一致 |
| 8 | 用单次 wall time 判断性能 | 结论自己反过来（我测出过 0.4x 和 3.8x） | 预热 + 多次重复取最小值 |

第 4 条值得单独说，因为它是我这次真踩到的：

基座预训练语料里没有任何大写字母，所以 `H`/`E`/`L`/`O` 这些 token 的 embedding 和 lm_head 行**从来没被训练过**，一直是随机初始化的噪声。LoRA 碰不到 embedding，于是无论 r 调到 32、注入到全层，准确率都是 0%。

补上"15% 整句大写 + 8% 纯格式片段"重新预训练基座之后，LoRA r=8 立刻从 0% 跳到 96%。

这就是 `tokenizer.add_special_tokens()` 之后必须 `modules_to_save` 的活教材：**词表覆盖不到的 token，微调救不回来**。


### 10.9 练习

| # | 难度 | 题目 |
| --- | --- | --- |
| 1 | ★ | 用 `lora_calc.py` 算你手头模型的三种显存，和实测比一比差多少（差在哪） |
| 2 | ★★ | 把 `sft_lora.py` 的 padding attention mask 去掉，观察 loss 与 acc 的变化，解释原因 |
| 3 | ★★ | 扫一遍 `targets`：只 q、q+v、q+k+v+o、全层，画一张"准确率 vs 参数量"的散点图 |
| 4 | ★★★ | 给 `serve_local.py` 加一个真正的连续批：请求从队列进来，完成即补位，实测端到端耗时 |
| 5 | ★★★ | 实现 KL 散度校准的量化（GPTQ 的简化版）：用校准集最小化量化前后输出分布的 KL，对比 RTN 的掉点 |
| 6 | ★★★★ | 用 `tiny_gpt.py` 做一次 DPO（不需要奖励模型，用偏好对直接优化），对比 SFT 后的输出分布 |

第 6 题是本课的自然延伸：SFT 教"该怎么答"，DPO 教"哪种答法更好"。真实项目里，SFT 打底 + DPO 调优，比纯 SFT 省一半标注。


### 10.10 一句话总结

**微调不是给模型装知识，是给它改习惯。** 改习惯的代价是显存、是遗忘、是量化后的掉点——所以先算账、先试最便宜的方案、每一步都拿评测说话。

---


<a id="l11"></a>

## 第 11 课　数据层：把内存仓储换成真库

> 第 7 课留了一个 `InMemoryTaskRepo`，当时说"生产换 SQLAlchemy，`TaskService` 一行都不用动"。这一课来验收这句话，并且给它一个能跑的 `diff` 证据，而不是一句口号。
>
> 全部实测：事务边界、N+1、迁移升降级、async 代价，都是这台机器上的真数字。


> **学完能做到**：① 用 `diff` 证明"换库没碰业务代码"；② 数出一次请求到底发了几条 SQL；③ 说清 SQLite 上为什么不该上 async，以及什么时候该上。


第 7 课那个 `InMemoryTaskRepo` 是故意留的钩子。当时说"生产换 SQLAlchemy，`TaskService` 一行都不用动"——这一课就来验收这句话，并且给"一行不动"一个能跑的证据，而不是一句口号。

本课的**验收标准是硬的**：

```
$ diff -q lesson7_api/app/service.py lesson11_db/app/service.py    → 一致
$ diff -q lesson7_api/app/repo.py    lesson11_db/app/repo.py       → 一致
$ diff -q lesson7_api/tests/test_service.py lesson11_db/tests/test_service.py → 一致
... 共 8 个文件全部一致，只有 main.py 的 lifespan 变了
```

这不是为了炫技。Kotlin 里你也做过同样的事：`interface TaskRepo` 后面挂 `InMemoryImpl` 和 `JdbcImpl`，`TaskService` 只认接口。区别在于 Python 这边没有编译器帮你检查实现是否真的匹配协议，所以要多一道自动化的门——**同一批断言跑两个实现**。

环境（实测版本）：

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| Python | 3.13.12 | |
| SQLAlchemy | 2.1.10 | 2.0 风格：`select()` + `Mapped[]` |
| Alembic | 1.20.1 | 迁移 |
| aiosqlite | 0.22.1 | 只在 11.6 的对照实验里用 |
| pytest | 9.2.0 | |
| FastAPI | 0.166.0 | |

---
### 11.0 先定架构：三个文件，三种职责

换库之所以能"一行不改"，是因为第 7 课把边界画对了。这次只是把边界后面填上实体：

| 文件 | 职责 | 允许知道什么 |
| --- | --- | --- |
| `app/models.py` | 领域对象 `Task`（frozen dataclass） | 什么都不知道，连 SQL 都不 import |
| `app/tables.py` | ORM 映射 `TaskRow` | 知道表和列 |
| `app/db.py` | 引擎、会话工厂、SQL 计数 | 全应用唯一知道数据库地址的地方 |
| `app/repo_sql.py` | 实现 `TaskRepo` 协议 | 知道 `Session`，不知道 `TaskService` |
| `app/repo.py` | 协议 + 内存实现 | 不动 |
| `app/service.py` | 业务规则 | 不动 |

`TaskRepo` 协议是**同步**的（`def get(self, task_id: int) -> Task | None`），所以 `SqlTaskRepo` 也只能是同步的。这是本课第一个被实测数据推翻的"直觉"——见 11.6。

---
### 11.1 映射层：两件事必须手写，不能靠默认

```python
class TaskRow(Base):
    __tablename__ = "tasks"
    __table_args__ = (Index("ix_tasks_status_id", "status", "id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(TaskStatus, native_enum=False, create_constraint=True,
               values_callable=lambda e: [m.value for m in e], name="task_status", length=8),
        nullable=False, default=TaskStatus.TODO, server_default=TaskStatus.TODO.value,
    )
```

这段里有三个参数是**不写就会错**的，我全都实测确认过：

1. `values_callable` —— 默认 SQLAlchemy 存的是枚举的 **name**（`"TODO"`），不是 **value**（`"todo"`）。不写这个，库里躺的是大写，API 返回小写，两边对不上。
2. `create_constraint=True` —— **2.0 起默认是 False**。不写它，`status` 就是一列裸 `VARCHAR(8)`：

   ```
   不加之前：status 写 'invalid_status' → 没报错，库里 1 行
   加上之后：status 写 'invalid_status' → IntegrityError，库里 0 行
   ```

   你的"枚举约束"其实从来没生效过，而它不会在开发环境报任何错，只是悄悄让脏数据进库。
3. `server_default` —— 见 11.5 的漂移实测。

#### 时区：`TypeDecorator` 是唯一正确的解法

`Task.created_at` 是 tz-aware 的 `datetime.now(UTC)`，但 **SQLite 根本没有时区类型**，`DATETIME` 读回来是 naive 的。不处理的话，从库里读出的对象和内存里的对象**永远不相等**，而且是在 `assert again == task` 这种最不起眼的地方失败。

```python
class UTCDateTime(TypeDecorator[datetime]):
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None: return None
        if value.tzinfo is None:
            raise ValueError("created_at 必须是 tz-aware")   # 见 11.3 的 case D
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return None if value is None else value.replace(tzinfo=UTC)
```

出库补 UTC、进库剥时区，边界就钉死在类型层，业务代码一行不用管。

**注意**：`TypeDecorator` 里抛的异常会被 SQLAlchemy 包成 `StatementError`，不是原始 `ValueError`。我写 `except ValueError` 时直接漏掉了，测试脚本崩了才发现。捕获要写 `except (ValueError, StatementError)`。

---
### 11.2 为什么仓储必须返回 dataclass，而不是 ORM 对象

这是全课最重要的一条约定。ORM 对象是"活的"：属性绑定在一个还开着的 `Session` 上，`commit()` 之后所有属性被标记过期，下次访问要回库刷。Session 一关，它就变成尸体。

`detached_demo.py` 把这条行为固定成了两个函数——只差最后读的是 `title` 还是 `id`：

```python
def case_detached(sf):
    with sf() as s:
        row = s.get(TaskRow, 1)
        s.commit()                  # expire_on_commit=True → 所有属性标记为「过期」
    # Session 已关，读 row.title 要回库刷新 → 回不去了
    try:
        return row.title
    except Exception as exc:
        return f"访问属性失败：{type(exc).__name__}"     # DetachedInstanceError

def case_id_only(sf):
    with sf() as s:
        row = s.get(TaskRow, 1)
        s.commit()
        pk = row.id                 # 主键就在对象里，不触发回库
    return f"id={pk} 仍可访问（主键不触发回库）"
```

四行输出：

```
1) 访问属性失败：DetachedInstanceError
2) id=1 仍可访问（主键不触发回库）
3) Task(id=1, title='写周报', status=todo, tz=UTC)
4) 直接赋值失败：FrozenInstanceError（所以 service 用 dataclasses.replace）
```

第 2 行是容易骗人的地方：过期之后 `id` 还能读，因为它就在对象里，不需要回库。于是你在调试时 `print(row.id)` 一切正常，切到 `print(row.title)` 就炸——**同一个对象，有的字段能读有的不能**。

所以 `TaskRow.to_domain()` 在 Session 活着的时候就把值抄进 frozen dataclass：

```python
class TaskRow(Base):
    # ...（11.1 的映射列，此处略）
    def to_domain(self) -> Task:
        """出库：ORM 对象在这里变成纯 dataclass，之后与 Session 再无关系。"""
        return Task(
            id=self.id, title=self.title, status=self.status,
            priority=self.priority, due=self.due, created_at=self.created_at,
        )
```

付出的代价是每条记录多构造一个对象（实测可忽略），换来的是：

- `Task` 出库之后随便传、随便缓存、随便跨线程，不会突然失效；
- `service.py` 里的 `dataclasses.replace(task, status=new)` 能正常工作——它只认 dataclass；
- 单元测试不需要 Session。

顺带一个陷阱：把 `expire_on_commit` 设成 `False` 能让这个错误**消失**。它只是把问题推后——对象不再过期，但一旦有代码在 Session 关闭后访问未加载的属性，照样炸，而且更难复现。治标不治本。

---
### 11.3 事务：四种写法，四种结果

`tx_demo.py` 用真实文件库跑七个 case，每个都在**另开一个引擎**重新数行数（避免看到未提交的脏读）：

| case | 写法 | 结果 |
| --- | --- | --- |
| A | `with sf.begin()` 块内抛异常 | **0 行**（回滚） |
| B | 裸 Session，flush 后未 commit 就 close | **0 行**（close 时回滚） |
| C | commit 成功之后才抛异常 | **1 行**（数据已落盘） |
| D | 逐条调用 `repo.add` 3 次，第 3 条失败 | 成功 2 失败 1，**库里 2 行** |
| E | 3 条包在同一个事务里，第 3 条失败 | **0 行** |
| F | title 塞 5000 字进 `String(200)` | 1 行，**没有报错** |
| G | status 写非法值（加 CHECK 前 / 后） | 1 行没报错 → `IntegrityError` 0 行 |

**case D 和 E 是这一节的核**。仓储每个方法自己开一个事务，是为了让单条操作简单、异常边界清晰；但一旦一个业务动作要改多行，"每次调用一个事务"就等于**没有事务**。批量导入 10000 条中途失败，你会得到半截数据，而且没有任何回滚点。

```python
# app/repo_sql.py：每个写方法各自一个事务——单条调用没问题，组合起来就没边界
def add(self, task: Task) -> Task:
    with self._sf.begin() as s:            # 出块即 commit，异常自动 rollback
        row = TaskRow.from_domain(task)
        s.add(row)
        s.flush()
        return row.to_domain()
```

```python
# tx_demo.py：D 逐条调用 repo.add，第 3 条失败
good = datetime.now(UTC)
bad = datetime(2026, 1, 1)                 # naive 时间：被 UTCDateTime 拒绝
for i, ts in enumerate([good, good, bad]):
    try:
        repo.add(Task(id=0, title=f"import-{i}", created_at=ts))
        ok += 1
    except (ValueError, StatementError) as exc:
        fail += 1                          # 前 2 条已经各自 commit，回不去了
```

```python
# tx_demo.py：E 同一个事务包住 3 条，第 3 条失败 → 全部回滚
try:
    with sf.begin() as s:
        for i, ts in enumerate([good, good, bad]):
            s.add(TaskRow(title=f"bulk-{i}", status="todo", created_at=ts))
            s.flush()
except (ValueError, StatementError):
    pass                                   # 之前 flush 的 2 条一起回滚
```

同一个对比只差"事务边界放在 repo 里还是一次业务动作里"，结果 2 行 vs 0 行。

case C 更阴：`commit` 之后的任何异常都回不去。所以"先提交、再通知下游"这个顺序本身就是错的，正确顺序是"通知下游失败就回滚"或者"用 outbox 表"。

case F 是 SQLite 特有的：**它不检查 `VARCHAR` 长度**。声明 `String(200)` 只是一句注释，塞 5000 字照收。同一份代码搬到 Postgres 会立刻报 `value too long`——跨库行为差异，必须靠迁移和应用层校验兜，不能指望 `String(200)`。

#### 顺便测出一个比事务更大的事

`async_cost.py` 里那 2000 条 INSERT，逐条提交用了 **34 647.8 ms**（每条 17.3 ms），批量一个事务只用了 **24.3 ms**：

```
逐条提交   34 647.8 ms
单事务         24.3 ms        1425x
```

差三个数量级。原因不神秘：SQLite 每次 `commit` 都要 fsync 落到磁盘，17ms 是磁盘的账，不是数据库的账。

所以本课的排查优先级是：**先看事务粒度，再看 N+1，最后才轮到同步/异步**。前两个能差 1000 倍，最后一个差不到 1.1 倍（见 11.6）。

---
### 11.4 N+1：唯一可靠的诊断方法是数 SQL 条数

不要靠"感觉慢"判断 N+1，也不要靠日志里滚动的东西。挂一个 `before_cursor_execute` 钩子，把条数点清：

```python
@contextmanager
def count_sql(engine):
    seen = []
    def hook(conn, cursor, statement, params, context, executemany):
        seen.append(" ".join(statement.split()))
    event.listen(engine, "before_cursor_execute", hook)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", hook)
```

`n1_demo.py`：200 个作者 × 每人 5 本书，共 1000 本书。

| 加载方式 | SQL 条数 | 本地耗时 | 折算 0.5ms RTT |
| --- | --- | --- | --- |
| lazy（默认） | **201** | 30.8 ms | 100.5 ms |
| `selectinload` | **2** | 5.2 ms | 1.0 ms |
| `joinedload` | **1** | 6.0 ms | 0.5 ms |

三个结论，第 2、3 条是反直觉的：

1. 201 条 = 1 条查作者 + 200 条查书，教科书式的 N+1。
2. **本地 SQLite 上 lazy 只慢 5.99 倍，不是 100 倍。** 因为 201 条查询全在页缓存里，没有网络往返。你在本机做压测得出"影响不大"的结论，搬到生产会死得很难看。
3. `joinedload` 只要 1 条，却比 `selectinload` 的 2 条**更慢**（6.0 vs 5.2）。因为它把一对多 JOIN 成了笛卡尔积：200 作者 × 5 书 = 1000 行，ORM 还要 `unique()` 去重。**条数最少 ≠ 最快**。

选择规则：一对多默认 `selectinload`（两条查询，无重复行）；`joinedload` 留给一对一/多对一。

---
### 11.5 Alembic：迁移必须可逆，且必须和模型一致

两个版本，故意做成"第二个版本才加 `notes` 列"，因为这样才能测出漏迁移的后果。

`migrate_demo.py` 的实际输出：

```
1) upgrade head  → 列: id, title, status, priority, due, created_at, notes
2) downgrade -1  → 列: id, title, status, priority, due, created_at
3) 在 0001 上跑 ORM 查询 → OperationalError: no such column: tasks.notes
4) upgrade head  → 再次查询 → 查询成功，0 行
```

第 3 行是这节的靶心：**迁移落后一版，ORM 立刻在运行时炸**，而且报的是最原始的 `no such column`。CI 里跑 `pytest` 用的可能是 `create_all` 建的内存库，全绿；上线连真库，第一笔请求就 500。

所以纪律是两条：

- **测试用 `create_all`，生产用 `alembic upgrade`，两者必须在 CI 里比对一次**；
- **迁移必须能 `downgrade`**。只能往上不能往下的迁移，在出事故时等于没有回滚方案。

SQLite 的 `ALTER TABLE` 很弱（3.35 之前不能 `DROP COLUMN`），所以 `0002` 用 batch 模式：

```python
with op.batch_alter_table("tasks") as batch:
    batch.add_column(sa.Column("notes", sa.String(500), nullable=True))
```

batch 模式的实质是"建一张新表 → 复制数据 → 换名 → 重建索引"。实测下来索引 `ix_tasks_status_id` 确实活下来了，但这依赖 Alembic 反射得准——复杂的 CHECK、外键、触发器要自己核对。

#### 漂移：`create_all` 和迁移建出来的库真的会不一样

这是本课我最没想到、也最值钱的一个发现。第一次跑漂移检查：

```
5) 迁移 vs create_all
   索引一致: True
   列 status:   迁移=('status', 'VARCHAR(8)', 1, "'todo'") / create_all=(..., 1, None)
   列 priority: 迁移=('priority', 'INTEGER', 1, "'3'")      / create_all=(..., 1, None)
   字段定义有差异的列: 2 个
```

原因：模型里写的是 `default=TaskStatus.TODO`（**Python 端**默认值），迁移里写的是 `server_default="todo"`（**数据库端**默认值）。这是两个不同的东西，`create_all` 只生成前者。

在你的单元测试里没有区别，因为插入都走 ORM，Python 端会填值。但只要有**一处**绕过 ORM 插数据（数据修复脚本、DBA 手动 insert、别的服务写同一张表），`NOT NULL` 就会立刻违约。

修法是两边都写 `server_default`。修完复测：

```
   列数 7 vs 7，字段定义有差异的列: 0 个
```

**0 才是应该的数值。** 你的 CI 里应该有一条断言守这个 0。

---
### 11.6 那个"要不要上 async"的问题，我量了

第 7 课的 `TaskRepo` 是同步协议。想上 `AsyncSession`，`TaskService` 的 6 个方法全部要变 `async`/`await`——"一行不改"当场作废。所以先问：值不值？

`async_cost.py` 用 aiosqlite 和同步驱动跑同一批 2000 条 insert：

| 场景 | 同步 | async | 比值 |
| --- | --- | --- | --- |
| 每条一个事务 | 34 647.8 ms | 37 773.3 ms | **1.09x（更慢）** |
| 单事务 executemany | 24.3 ms | 23.7 ms | 0.97x（持平） |

两组对照的写法（逐条提交 vs 单事务批量）：

```python
# async_cost.py：同步侧——直接复用第 11 课的仓储，每条 add 各自一个事务
def bench_sync(db: Path, n: int) -> float:
    engine = make_engine(f"sqlite:///{db.as_posix()}")
    prepare_schema(engine, reset=True)
    repo = SqlTaskRepo(make_session_factory(engine))
    t0 = time.perf_counter()
    for i in range(n):
        repo.add(Task(id=0, title=f"t{i}"))
    dt = (time.perf_counter() - t0) * 1000
    engine.dispose()
    return dt
```

```python
# async_cost.py：异步侧——同样每条都 commit，行为对齐
async def bench_async(db: Path, n: int) -> float:
    conn = await aiosqlite.connect(db.as_posix())
    await conn.execute(
        "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL)"
    )
    await conn.commit()
    t0 = time.perf_counter()
    for i in range(n):
        await conn.execute("INSERT INTO tasks (title) VALUES (?)", (f"t{i}",))
        await conn.commit()          # 每条都提交：和上面 repo.add 各自一个事务对齐
    dt = (time.perf_counter() - t0) * 1000
    await conn.close()
    return dt
```

```python
# async_cost.py：单事务批量——同步用 executemany，异步也 executemany 只 commit 一次
def bench_sync_batched(db: Path, n: int) -> float:
    with sqlite3.connect(db.as_posix()) as c:
        c.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT)")
        t0 = time.perf_counter()
        c.executemany("INSERT INTO tasks (title) VALUES (?)", [(f"t{i}",) for i in range(n)])
        c.commit()
        dt = (time.perf_counter() - t0) * 1000
    return dt


async def bench_async_batched(db: Path, n: int) -> float:
    conn = await aiosqlite.connect(db.as_posix())
    await conn.execute(
        "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL)"
    )
    t0 = time.perf_counter()
    await conn.executemany(
        "INSERT INTO tasks (title) VALUES (?)", [(f"t{i}",) for i in range(n)]
    )
    await conn.commit()              # 一个事务
    dt = (time.perf_counter() - t0) * 1000
    await conn.close()
    return dt
```

逐条提交是 1.09 倍**更慢**。原因很实在：`aiosqlite` 的本质是"把同步 `sqlite3` 调用丢进一个线程池"，多了一次跨线程调度，而 SQLite 的 IO 和你的代码运行在**同一台机器**上，根本没有"等"的机会。

async 的收益只在你要**等网络**的时候出现：换 Postgres，`asyncpg` 一条查询要 0.5ms 往返，同步驱动会把这 0.5ms 的整个线程占死；1000 并发下你需要的线程数就是 1000。那时候 async 省的是**线程**，不是时间。

结论：**这一课不上 async，不是偷懒，是算过账**。数据库在另一台机器上的时候再改，改的是 `repo_sql.py` 一个文件加 `service.py` 的签名——因为边界还在。

---
### 11.7 接入 FastAPI：只动装配点

`main.py` 的 diff 只有 lifespan：

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = make_engine()
    url = str(engine.url)
    reset = os.environ.get("TASK_DB_RESET") == "1" or ":memory:" in url or url in ("sqlite://",)
    prepare_schema(engine, reset=reset)   # 生产删掉这行，改由 alembic upgrade 建表
    app.state.repo = SqlTaskRepo(make_session_factory(engine))
    try:
        yield
    finally:
        engine.dispose()
```

三个细节：

1. **`depends.py`、`routers/tasks.py` 一个字没动。** 因为它们拿到的是 `request.app.state.repo`，类型标注是 `TaskRepo` 协议。装配点换了实现，下游全无感——这就是第 7 课那层 `Depends` 的回报。
2. `engine.dispose()` 放在 `finally`，否则热重载会把连接泄漏到文件句柄耗尽。
3. **SQLite 必须传 `check_same_thread=False`**：FastAPI 的 `def` 端点跑在线程池里，SQLite 默认禁止跨线程复用连接。
4. 内存库必须配 `StaticPool`：`sqlite://` 是"每个连接一个独立数据库"，不钉住同一条连接，第二次查询会拿到空库。

跑起来之后，第 7 课那两个测试文件**一字未改**直接通过：

```
$ python -m pytest -q
22 passed, 1 skipped
```

那 1 个 skip 是契约测试里"只对 SQL 版有意义"的那条（`test_sql_repo_returns_detached_dataclass`），在 memory 参数下自动跳过。

---
### 11.8 本课新增的坑

| # | 坑 | 症状 | 正确做法 |
| --- | --- | --- | --- |
| 1 | `SAEnum` 不写 `create_constraint=True` | 2.0 起默认不生成 CHECK，脏枚举值静默入库 | 显式打开，并测一次非法值 |
| 2 | 不写 `values_callable` | 库里存 `"TODO"`，API 返回 `"todo"` | `values_callable=lambda e: [m.value for m in e]` |
| 3 | 仓储直接返回 ORM 对象 | `DetachedInstanceError`，且 `id` 能读、`title` 不能 | 在 Session 内 `to_domain()` |
| 4 | 靠 `expire_on_commit=False` 掩盖问题 | 错误消失但没修好，线上随机炸 | 老老实实转 dataclass |
| 5 | 跨多次 `repo` 调用当一个业务事务 | 中途失败留下半截数据 | 一个业务动作一个 `with sf.begin()` |
| 6 | commit 之后再抛异常 | 数据回不去 | 先做可能失败的事，最后 commit |
| 7 | 以为 `String(200)` 会拦长度 | SQLite 照收 5000 字 | 跨库差异，靠 CHECK/应用层校验 |
| 8 | 只写 `default=` 不写 `server_default=` | `create_all` 与迁移生成的 schema 不一致 | 两处都写，CI 断言漂移为 0 |
| 9 | 生产环境跑 `create_all` | 加列时全表锁，或者干脆不同步 | 生产只 `alembic upgrade` |
| 10 | 迁移只能 up 不能 down | 出事无法回滚 | 每个 revision 都写 `downgrade()` |
| 11 | 本地测出"lazy 也就慢 6 倍"就放过 N+1 | 上线后 100 倍 | 按条数算，按 RTT 折算 |
| 12 | 以为 `joinedload` 一定比 `selectinload` 快 | 1 条 SQL 反而更慢（笛卡尔积 + unique） | 一对多用 selectin |
| 13 | `TypeDecorator` 里抛 `ValueError` 却按 `ValueError` 抓 | 实际是 `StatementError`，没抓到 | 两个都写进 `except` |
| 14 | Windows 上把中文写进 `alembic.ini` | `UnicodeDecodeError: 'gbk' codec`（我踩了） | ini 保持纯 ASCII，注释写进代码 |

第 14 条是我这次真踩到的。`alembic.ini` 由 `configparser` 按系统默认编码（中文 Windows 是 GBK）读取，我加了一行中文注释，`alembic upgrade head` 直接崩在 `UnicodeDecodeError`，报错信息指向 configparser 内部，完全看不出是编码问题。

---
### 11.9 练习

| # | 难度 | 题目 |
| --- | --- | --- |
| 1 | ★ | 给 `TaskRow` 加一列 `tags`，写出 `0003` 迁移，跑通 `upgrade head → downgrade -1 → upgrade head` 三轮 |
| 2 | ★★ | 把 `tx_demo.py` 的 case D 改成"一个事务里批量导入"，实测失败时库里剩下几行 |
| 3 | ★★ | 用 `count_sql` 数一次 `GET /tasks?limit=20` 的 SQL 条数，解释为什么它不随 limit 增长 |
| 4 | ★★★ | 给 `reposql` 加一个 `list_with_total()`，要求返回 `(items, total)` 且只发 2 条 SQL，并写测试证明条数 |
| 5 | ★★★ | 换 Postgres（`docker run postgres:17`），跑同一套 pytest，记录哪些用例失败、为什么 |
| 6 | ★★★★ | 实现乐观锁：`tasks` 加 `version` 列，`update` 带 `WHERE version = ?`，并发两个请求改同一条，验证后到的那个报冲突 |
| 7 | ★★★★ | 用 `alembic` 的 `--autogenerate` 从零生成 `0001`，把你手写的和它生成的逐行对比，说出 3 处差异 |

第 5 题是本课的自然延伸：换库之后 `String(200)` 的超长插入、时区、枚举 CHECK、`ILIKE` 都会变行为。**同一份代码在两个库上跑出不同结果，是数据层最典型的隐蔽 bug**。

第 6 题是真实工程量最大的一题：单机事务能保证一致性，但跨请求的"读-改-写"必须靠版本号或 `SELECT FOR UPDATE`，这两种在 SQLite 上还不一样。

---

### 11.10 一句话总结

**换数据库不难，难的是承认"一行不改"需要证据。** 这一课真正的产出不是 `repo_sql.py` 那 60 行，而是那个 `diff` 输出、那份 22 passed 的测试报告、和那条把 34.6 秒压到 24 毫秒的事务边界——三样都是数字，不是说法。

---


<a id="l12"></a>

## 第 12 课　缓存与任务队列

> 第 11 课之后，接口的响应时间由数据库决定了。这一课给两件事提速：读多写少用缓存，写多且慢用队列。
>
> 全部实测，但**条件受限**：本机没有 Redis 服务与 Docker，实验用 `fakeredis` 与 memory broker。语义是真的，缺的是网络往返——12.0 前面有一张表逐项标明。


> **学完能做到**：① 说清穿透/击穿/雪崩的病因与各自的药；② 知道两种双写顺序都能脏，以及 TTL 为什么是最后的兜底；③ 算出限流器的超发倍数，并说明为什么必须用 Lua。


第 11 课把数据落到了库里，接口的响应时间就开始由数据库决定了。这一课给两件事提速：

- **读多写少 → 缓存**：把重复的查询挡在数据库前面
- **写多且慢 → 队列**：把不该让用户等的事情挪到后台

两者都常建在 Redis 上，但它们是**两个不同的问题**，混淆会写出"用缓存做队列"这种事故。第 12.0 节先把这个分开。

**验证范围**（这条要先说清，不然下面的数字会被误读）：这台机器上**没有 Redis 服务，也没有 Docker**，所以全部实验用 `fakeredis` 与 kombu 的 memory broker。语义是真的（`SET NX EX`、Lua、`ZADD`、worker 消费全都是真执行），**缺的是网络往返**。因此：

| 项目 | 状态 |
| --- | --- |
| 缓存命中/未命中的耗时差 | 实测，但只含命令处理，**不含 RTT** |
| 击穿并发、双写交错、限流窗口 | 实测（行为语义完全真实） |
| Celery 重试、幂等、worker 吞吐 | 实测（worker 真在本进程跑起来了） |
| 真实 Redis RTT、跨机 broker、集群/哨兵、持久化 | **未实测**，正文标注 |
| FastAPI 接线代码 | **未实测**（只给结构，12.6 声明） |

环境：`fakeredis 2.41.0`（含 Lua）、`celery 5.7.0`、`redis-py 8.2.0`、Python 3.13.12。

---
### 12.0 先把三个问题分开

| 问题 | 用什么 | 关键指标 | 用错会怎样 |
| --- | --- | --- | --- |
| 重复读太多 | 缓存（Redis / 本地 LRU） | 命中率 | 一致性事故 |
| 写操作太重、太慢 | 任务队列（Celery / RQ） | 积压深度、消费速率 | 用户等超时、任务丢失 |
| 请求太多 | 限流（Redis 计数/Lua） | 放行数、超发倍数 | 被打穿、被刷 |

一个常见的错：**把 Celery 当缓存用**（把结果存任务 backend 里当缓存读），或者**把 Redis 当队列用但没做 ack**（`LPUSH`/`BRPOP` 没有确认机制，消费者崩了任务就没了）。Redis 可以做队列，但你要自己实现"取走-处理完-确认"这三步；Celery 帮你做了这件事，代价是它很重。

---
### 12.1 缓存：三个决定，全是取舍

#### 决定一：存什么格式

同一份 50 行查询结果，三种存法的字节数（实测）：

| 格式 | 体积 | 说明 |
| --- | --- | --- |
| `json.dumps` 默认（带空格） | **217 字节** | 可读、跨语言 |
| `json.dumps(separators=(",",":"))` | **165 字节** | 省 24%，可读性略降 |
| `pickle` | **142 字节** | 最省，但**不要用它跨版本** |

体积差 1.5 倍看着不多，但乘以"每天 1 亿次读 × 平均 10KB"就是每天多传 500GB。判据：

- **跨语言/要能肉眼查 → JSON**，顺手把 `separators` 收紧；
- **只在 Python 内部、且同一个版本 → 可以用 pickle**，但它绑定 Python 版本和类定义，升级会炸；
- **只存 id 列表，读的时候再批量查** —— 这是最省内存的做法，把缓存当"索引"而不是"数据副本"。

#### 决定二：TTL 多长

TTL 有三个作用，按重要性排序：

1. **兜底一致性**：双写不一致时（见 12.3），TTL 是唯一能自动恢复的机制；
2. **控制内存**：没有 TTL 的 key 会一直涨，直到 OOM；
3. **控制陈旧度**：业务能容忍多旧的数据，TTL 就多长。

经验值：热点列表 30~60s，用户资料 5~15min，配置类 1h+ 配主动失效。**永远不要设 `TTL=0`（永久）**，除非你有一个绝对可靠的失效链路——而"绝对可靠"在分布式里不存在。

#### 决定三：`SET` 和 `EXPIRE` 必须是一条命令

```python
r.set("a", "v")        # 如果进程在这里崩了
r.expire("a", 60)      # 这条永远执行不到 → key 永久存在，内存泄漏

r.set("b", "v", ex=60) # 一条命令，没有窗口
```

实测：分两步写的时候 `ttl` 要等第二次调用才有值，中间那个窗口就是泄漏点。`SET key value EX 60` 是原子的，一条命令搞定。同理 `NX` 也要合并进去：`SET lock 1 NX EX 5`，而不是 `EXISTS` 判断完再 `SET`。

#### 缓存到底能快多少

一个 20ms 的回源（模拟数据库查询）配 fakeredis，核心就是一个 `get_or_load`：

```python
# cache_layer.py：命中就读 JSON，未命中就回源，回填时一并带上过期时间
class Cache:
    def get(self, key: str) -> Any | None:
        raw = self.r.get(key)
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        return json.loads(raw)

    def set(self, key: str, value: Any) -> None:
        self.r.set(key, json.dumps(value, ensure_ascii=False), ex=self.ttl)

    def get_or_load(self, key: str, loader: Callable[[], Any]) -> tuple[Any, str]:
        hit = self.get(key)
        if hit is not None:
            return hit, "hit"
        value = loader()
        self.set(key, value)
        return value, "miss"
```

计时就是冷、热各调一次：

```python
c = Cache(make_redis())
t0 = time.perf_counter()
_, tag1 = c.get_or_load("task:1", lambda: slow_source("task:1"))
t1 = time.perf_counter()
_, tag2 = c.get_or_load("task:1", lambda: slow_source("task:1"))
t2 = time.perf_counter()
```

```
第一次 miss   38.20 ms
第二次 hit     0.52 ms   快 73x
```

注意 38.2ms 而不是 20ms：回源 + 序列化 + 写缓存 + 命令开销一起算进去了。命中时 0.52ms 也**不含真实网络 RTT**——真 Redis 在另一台机器上，命中要再加一次 0.2~0.5ms 的往返。所以真实场景的比值会从 73x 掉到 20~30x 量级。

这条很重要：**缓存的收益取决于"回源有多贵"，不是"缓存有多快"**。回源 1ms 的查询配远程 Redis，缓存可能反而更慢（本地内存缓存才是对的答案）。

---
### 12.2 穿透、击穿、雪崩：三个词，三种病

这三个词被混用得非常厉害，先分清病因，再谈药：

| 名字 | 病因 | 特征 | 药 |
| --- | --- | --- | --- |
| **穿透** | 查的东西**根本不存在** | 每次都不命中，缓存形同虚设 | 缓存空值（短 TTL）+ 布隆过滤器 |
| **击穿** | **一个热点 key** 过期瞬间 | 大量并发同时回源同一个 key | 单飞锁（SETNX）/ 逻辑过期 |
| **雪崩** | **大量 key 同时过期**，或 Redis 挂了 | 数据库瞬间收到全量请求 | TTL 加随机抖动 + 多级缓存 + 熔断 |

本课实测的是**击穿**，因为它最能说明"缓存不解决并发"这件事。

`stampede.py`：50 个线程同时遇到同一个 key 过期，回源每次 20ms。

```
无保护   回源 50 次，231.0 ms
SETNX    回源 1 次，等缓存 49 个，直接命中 0 个，超时 0 个，231.0 ms
```

两个结论，第二个比第一个重要：

1. 回源 50 → 1，数据库少挨 49 次同样的查询。
2. **墙钟时间一样（都是 231ms）**。因为 50 个回源是并发的，在本地 sleep 模型下不比排队慢。真正的伤害在**数据库端**：50 倍连接、50 倍 CPU、可能直接把库打挂，然后所有接口都慢。

所以"加锁会让用户变慢"这个直觉是错的——在这个场景里用户等待时间不变，被保护的是下游。

锁的三个必备细节（少一个就变成新事故）：

- **锁必须带 TTL**：持锁进程崩了，锁自己会过期，不会永久堵死；
- **等锁必须带超时**：等不到就自己回源或返回降级值，不能死等；
- **释放锁必须放 `finally`**：否则异常路径漏放，等于没有 TTL 的情况下永久锁。

三条都体现在这个 `worker` 里（`stampede.py`）：

```python
# stampede.py：50 个线程同时撞上过期，只有一个能拿到锁去回源
def worker() -> None:
    barrier.wait()                                    # 让 50 个线程尽量同时出发
    if cache.get("hot") is not None:
        calls["hit"] += 1
        return
    if r.set("lock:hot", "1", nx=True, ex=LOCK_TTL):  # SET NX EX：我是那一个
        calls["leader"] += 1
        try:
            value = slow_source("hot")
            time.sleep(SOURCE_COST)
            cache.set("hot", value)
        finally:
            r.delete("lock:hot")                      # 一定要 finally 释放
        calls["loaded"] += 1
        return
    deadline = time.perf_counter() + LOCK_TTL         # 没拿到锁：等缓存被填好
    while time.perf_counter() < deadline:             # 带超时，别死等
        if cache.get("hot") is not None:
            calls["waited"] += 1
            return
        time.sleep(0.001)
    calls["timeout"] += 1                             # 等不到：自己回源或降级
```

进阶版是**逻辑过期**：value 里存 `{"data": ..., "expire_at": ...}`，Redis 层面不设 TTL，读到过期数据时**先返回旧值**，同时异步刷新。这样用户永远不会等回源，代价是可能拿到稍旧的数据。新浪微博当年就是用这招扛热搜的。

---
### 12.3 双写一致性：两种顺序都能脏

这是缓存里最容易想当然的地方。"先删缓存再写库"和"先写库再删缓存"哪个对？答案是**两个都能脏**，只是窗口大小不同。

`consistency.py` 用 `threading.Event` 把交错**固定**住（不是靠运气复现），结果：

```
A 先删缓存 → 再写库     库=v2 缓存=v1  → 脏！缓存还停在 v1
B 先写库 → 再删缓存     库=v2 缓存=v1  → 脏！缓存还停在 v1
C 延迟双删             库=v2 缓存=v2  → 一致
```

脏值是怎么长出来的（A 方案）：

1. 写线程先删缓存；
2. 读线程此时 miss，开始回源，**读到的是旧值 v1**；
3. 写线程写库成 v2；
4. 读线程把 v1 **回填**进缓存。

`consistency.py` 里不是靠概率复现，而是用三个 `Event` 把上面四步钉在固定顺序上：

```python
# consistency.py：用 Event 把 A 方案的交错钉死，不靠运气
def scheme_a_delete_then_write() -> tuple[str, str]:
    r = fakeredis.FakeRedis()
    db = DB()                                  # DB.read/write 各 sleep 5ms
    r.set("k", db.value)                       # 初始缓存 = v1
    reader_got_old, reader_may_fill = threading.Event(), threading.Event()

    def reader() -> None:
        r.delete("k")
        old = db.read()                        # ← 在写库之前读到旧值 v1
        reader_got_old.set()
        reader_may_fill.wait(1)                # 停在这里，等写线程先干完
        r.set("k", old)                        # 回填旧值 → 脏就脏在这一步

    def writer() -> None:
        reader_got_old.wait(1)
        r.delete("k")                          # 先删
        db.write("v2")                         # 再写库
        reader_may_fill.set()                  # 放行读线程回填

    t1 = threading.Thread(target=reader)
    t2 = threading.Thread(target=writer)
    t1.start(); t2.start(); t1.join(); t2.join()
    return db.value, r.get("k").decode()
```

结果：库里 v2，缓存 v1，而且这个脏值会一直留到 TTL 到期。

B 方案的交错只是把步骤 1 挪到后面，窗口仍在（读线程在写库前读、在删缓存后回填）。

三条实用结论：

1. **工业界默认选 B（先写库再删缓存）**，不是因为无懈可击，而是窗口更小、更容易被 TTL 兜住。
2. **延迟双删**（C）能挡住这个具体交错：写完库删一次，等一个"读回填窗口"（比如 500ms）再删一次。实测有效，但它依赖"等多久"这个猜出来的参数——读回填比 500ms 慢，照样脏。
3. **真正彻底的是版本号**：缓存里存 `(version, data)`，读线程回填时用 Lua 比较版本，比缓存里的旧就丢弃。这样不需要猜时间，代价是多一次比较和一套版本管理。

所以别追求"强一致"，要问的是："这份数据脏 5 分钟，业务能不能接受？" 能，就 TTL 兜底；不能，就别缓存，或者缓存只存不可变的部分。

---
### 12.4 限流：为什么"每秒 5 次"这句话有歧义

`ratelimit.py` 用**注入的时钟**（不 sleep）跑了三种算法，到达模式是 0.99s 来 5 个、1.01s 来 5 个——正好跨过窗口边界：

| 算法 | 总放行 | 0.99~1.01s 内放行 | 评价 |
| --- | --- | --- | --- |
| 固定窗口 | **10** | **10** | 交界处换桶，等于放行 2 倍 |
| 滑动窗口 | 5 | 5 | 任意 1s 内都不超限 |
| 令牌桶 | 5 | 5 | 允许突发，但受桶容量约束 |

**固定窗口放行了 10 个**，而规则是"每秒 5 次"。这不是 bug，是这个算法的定义决定的：它在 `int(now / 1s)` 这个整数边界上重置计数，所以边界两侧各 5 个都能过。

三种实现要点：

```python
# 固定窗口：一条 pipeline，最省事
pipe.incr(key); pipe.expire(key, 2); n, _ = pipe.execute()
return n <= LIMIT          # key = f"rl:{int(now // 1.0)}"

# 滑动窗口：zset 存时间戳，每次删掉窗口外的
pipe.zremrangebyscore(key, 0, now - WINDOW)
pipe.zcard(key)
pipe.zadd(key, {member: now})
pipe.expire(key, 2)

# 令牌桶：Lua 保证"取令牌"原子，返回 0/1
r.eval(TOKEN_BUCKET_LUA, 1, "rl:tb", rate, cap, now)
```

选择建议：

- **对内、粗粒度**（保护自己的数据库）：固定窗口够用，2 倍超发不影响；
- **对外计费/配额**（用户能感知）：滑动窗口或令牌桶，因为超发会被投诉；
- **要允许突发**（用户点开页面会连发 5 个请求）：令牌桶，容量就是允许的突发量。

Lua 那段是必须的：`GET` 之后 `SET` 分两步，两个请求会同时读到"还有 1 个令牌"然后都放行——**限流本身成了并发 bug**。Redis 单线程 + Lua 原子执行，是这类"读-算-写"的唯一正确做法。

---
### 12.5 Celery：三个真问题

#### 重试：到底重试了几次

```
失败 2 次后成功：ok after 3 attempts，总尝试 3 次
超过 max_retries=2 → RuntimeError: 第 3 次失败，总尝试 3 次
max_retries=0 的失败任务：状态=FAILURE，异常=ValueError
```

`max_retries=2` 的意思是**最多再试 2 次**，所以总尝试 3 次。这个语义极容易差一：很多人以为 `max_retries=3` 就是"总共 3 次"，实际是 4 次。

第二个发现是个坑：**eager 模式下超限抛的是原异常（`RuntimeError`），不是 `MaxRetriesExceededError`**。所以测试里 `except MaxRetriesExceededError` 抓不到，你会以为"没抛异常"。真实 broker 下的行为与 eager 不完全一致，这一点必须知道。

判据：**重试次数不能拍脑袋**。要算"下游恢复需要多久 / 退避间隔"——指数退避 1s、2s、4s、8s 覆盖 15 秒，如果你的下游要 5 分钟才恢复，重试 4 次只是把失败推迟了 15 秒。

#### 幂等：重复投递一定会发生

```
同一个订单投递 3 次 → 真正执行 1 次，另外 2 次被幂等键挡掉
```

队列的语义是**至少一次（at-least-once）**，不是恰好一次。原因很实在：worker 处理完、还没 ack 就崩了，broker 会把任务重投——这是正确行为（宁可重做也不能丢），代价是**你的任务必须能重做**。

```python
if not r.set(f"idem:order:{order_id}", "1", nx=True, ex=3600):
    return "skipped-duplicate"
```

三个要点：

1. **幂等键从业务 id 来**，不要用任务 id（重投时任务 id 可能变）；
2. **在任务开头抢占**，不是结尾。放结尾等于"先干活再判断要不要干"，白干一遍；
3. **幂等键要带 TTL**，否则它自己变成内存泄漏，而且第二天同号订单会被误判。

#### 吞吐：异步省的是谁的时间

真实 worker（本进程内存 broker，并发 1）跑 100 个 50ms 的任务：

```
投递 100 个任务耗时 14.8 ms（0.148 ms/个）
消费完全部耗时 6513 ms（并发 1，每个任务 50 ms）
吞吐 ≈ 15.3 任务/秒；理论上限 20 任务/秒
```

三个数字各说一件事：

- **投递 0.148ms/个**：API 只付这个成本，用户立刻拿到 202。这就是异步的意义。
- **消费 6513ms**：任务的总工作量一点没变，只是从"用户等"变成"worker 等"。
- **15.3 vs 20**：差的那 23% 是调度、序列化、ack 的开销。真实环境加上网络往返，这个折扣会更大。

所以扩容手段只有两条：**加 worker**（横向），或**让任务变快**（纵向）。Celery 不会让工作变少，它只改变"谁在等"。

---
### 12.6 接进第 11 课的项目（未实测，只给结构）

> 这段代码没有在本机跑通（需要真实的 Redis 与 broker），所以只给接线思路，不给实测数字。

```python
# app/cache.py
def cache(key: str, ttl: int = 60):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            k = key.format(*a, **kw)
            if (hit := redis.get(k)) is not None:
                return json.loads(hit)
            value = fn(*a, **kw)
            redis.set(k, json.dumps(value), ex=ttl)
            return value
        return wrapper
    return deco

# app/routers/tasks.py —— 只在"读"上加缓存，"写"上删缓存
@router.get("/{task_id}")
@cache("task:{0}", ttl=30)
def get_task(task_id: int, svc: ServiceDep): ...

@router.put("/{task_id}/status")
def change_status(...):
    task = svc.change_status(...)
    redis.delete(f"task:{task_id}")        # 先写库再删缓存
    return task
```

三个接线要点：

1. **缓存装饰器只加在读接口上**，写接口负责 `delete`。不要在写接口里"顺手更新缓存"——那会把 12.3 的两种脏都引入。
2. **缓存的是"序列化后的 DTO"，不是 ORM 对象**。第 11 课的 `to_domain()` 已经给了你纯 dataclass，正好可以直接 `json.dumps(asdict(task))`。
3. **后台任务不要在请求里 `delay()` 完就不管**。至少要记录 task_id，否则失败了你不知道。

---
### 12.7 本课新增的坑

| # | 坑 | 症状 | 正确做法 |
| --- | --- | --- | --- |
| 1 | `set` 与 `expire` 分两步 | 进程崩在中间 → 永久 key，内存泄漏 | `SET ... EX n` 一条命令 |
| 2 | 用 `pickle` 存缓存 | 升级 Python 或改类定义后全部反序列化失败 | 跨版本用 JSON；pickle 只用于同版本内部 |
| 3 | 缓存空结果时不设 TTL | 空值永久存在，数据补上了也读不到 | 空值也要 TTL（通常比正常值短） |
| 4 | 缓存永久不过期 | 脏值永远修不回来，且内存只涨不降 | 一律设 TTL，最长不超过业务容忍度 |
| 5 | 没有单飞锁 | 热点 key 过期瞬间 50 并发全打数据库 | `SET lock NX EX`，等锁带超时 |
| 6 | 锁不带 TTL | 持锁进程崩了 → 该 key 永久不可写 | TTL 必须给，且要 `finally` 释放 |
| 7 | 先删缓存再写库 | 读线程在中间回填旧值，脏到 TTL 到期 | 先写库再删缓存；关键数据加版本号 |
| 8 | 以为加锁会拖慢用户 | 实测墙钟时间不变，慢的是数据库 | 保护下游就是保护自己 |
| 9 | 大量 key 同一 TTL | 整点集体过期 → 雪崩 | TTL 加随机抖动（±10%） |
| 10 | 固定窗口限流 | 交界处放行 2 倍（实测 5 → 10） | 对外配额用滑动窗口/令牌桶 |
| 11 | 限流用 `GET` 再 `SET` | 并发下两个请求都放行，限流自己成了 bug | Lua 或 `INCR` 原子操作 |
| 12 | 以为 `max_retries=3` 是总共 3 次 | 实际是 1 + 3 = 4 次 | 按"初始 + 重试"数 |
| 13 | 在 eager 模式测超限 | 抛的是原异常，`MaxRetriesExceededError` 抓不到 | 两个都捕获，或直接测真实 broker |
| 14 | 幂等键放在任务结尾 | 先干活再判断，重复执行毫无意义 | 任务开头 `SET NX` 抢占 |
| 15 | 幂等键用任务 id | 重投时 id 变，幂等失效 | 用业务 id（订单号、消息 id） |
| 16 | 把 Celery backend 当缓存读 | 语义混乱、TTL 不可控、查询慢 | 缓存归缓存，任务结果归任务结果 |

第 11 条是全课最值得记的一条：**限流器本身是并发代码**，`GET` → 判断 → `SET` 三步之间任何并发都会破坏它。Redis 单线程 + Lua 是这个问题的标准解，不要试图在应用层"加个锁"解决——那个锁在分布式下根本不存在。

---
### 12.8 练习

| # | 难度 | 题目 |
| --- | --- | --- |
| 1 | ★ | 给 `cache_layer.py` 加"缓存空值"：查不到时存 `null` 并给 10s TTL，实测穿透请求数下降多少 |
| 2 | ★★ | 把 `stampede.py` 的无保护版改成"TTL 随机抖动"，观察 50 个并发里有多少还能撞上同一个过期时刻 |
| 3 | ★★ | 给 `consistency.py` 加版本号方案（缓存存 `{v, data}`，回填时 Lua 比较），验证不再脏 |
| 4 | ★★★ | 用真实的 `redis-server`（本机装或 Docker）重跑 `ratelimit.py`，对比"含 RTT"与"不含 RTT"的耗时差 |
| 5 | ★★★ | 给 `queue_celery.py` 加"任务超时"（`soft_time_limit`），实测超时后 `acks_late` 会不会重投 |
| 6 | ★★★★ | 用 Redis `LPUSH/BRPOP` 手写一个带 ack 的最小队列（取走→处理→确认，失败重投），对比 Celery 少了哪些保证 |
| 7 | ★★★★ | 给第 11 课的 `GET /tasks` 加缓存 + 写时失效，用 `count_sql` 证明第二次请求零 SQL |

第 7 题是把第 11、12 课缝起来的那一题：如果第二次请求的 SQL 条数还是 1，说明缓存没生效；变成 0 才算接对了。

---
### 12.9 一句话总结

**缓存不是"让查询变快"，是"让大部分查询不必发生"；队列不是"让任务变快"，是"让用户不必等"。** 两者都不改变工作量，只改变谁在等、等多久——想清楚这一点，就不会拿缓存去挡写流量，也不会拿队列去解一致性问题。

---


<a id="l13"></a>

## 第 13 课　日志与追踪：让一条请求的痕迹能串起来

> 本课所有数字都是这台机器上跑出来的，脚本在 `lesson13_obs/` 下，每个十几秒跑完。
> 依赖：`structlog 26.1.0`、`loguru 0.7.3`、`opentelemetry-sdk 1.46.1`（都已装好）。
> 本机**没有** Jaeger / Tempo / ELK，所以"上报到后端"这一步没有实测，讲义里会明确标出哪些是需要你在真实环境补的。

### 13.0 日志和追踪不是一回事，但少了任何一个都不行

先分清两个东西，因为很多团队把它们混成一个需求：

| | 日志（logs） | 追踪（traces） |
|---|---|---|
| 单位 | 一条离散事件 | 一次请求的完整因果链 |
| 回答 | 「发生了什么」 | 「慢在哪、谁调了谁」 |
| 结构 | 扁平的文本/JSON 行 | 树（span 嵌套） |
| 失效方式 | 打了但没打对（缺字段、被过滤） | 打了但串不起来（trace_id 丢了） |

它们唯一的连接点是 **trace_id**：日志里带 trace_id，span 里也有 trace_id，你才能从一个用户报的 id 反查出这次请求的全部日志和全部 span。

这一课要证明的四件事：

1. `logging` 的三个默认行为（basicConfig 只生效一次、handler 重复、propagate）会让你的日志莫名其妙变两倍或干脆不出
2. 结构化日志比"格式好看"重要得多——因为**文本日志解析不回来**
3. `threading.local` 在 asyncio 下会把 trace_id 串到别人身上，`contextvars` 不会
4. 脱敏放在 Filter 里在 `%s` 惰性写法下**直接失效**，这是安全漏洞不是风格问题

### 13.1 logging 的真实结构：一棵树 + 一条传播链

`logging` 不是"一个全局 logger"，是**一棵按点号分层的树**，每条日志沿着父链往上走，每个节点上的 handler 都会处理一遍。

```python
import logging
logging.getLogger("svc")            # 父是 root
logging.getLogger("svc.order")      # 父是 svc
logging.getLogger("svc.order.pay")  # 父是 svc.order
```

`getLogger("svc.order")` 自己没设 level 时，会沿父链找到第一个设了 level 的祖先——这叫 **effective level**。实测这张表（`log_basics.py`）：

```
  logger              level     effective   handlers  propagate
  (root)              WARNING   WARNING     1         True
  svc                 INFO      INFO        0         True
  svc.order           -         INFO        0         True
  svc.order.pay       -         INFO        0         True
  svc.user            -         INFO        0         True
```

`svc.user` 不在 `svc.order` 下面，但也继承了 `svc` 的 INFO。**设 level 之前先 `getEffectiveLevel()` 看一眼，比猜可靠。**

#### 三个默认行为，每一个都会咬人

**坑 1：`basicConfig()` 只在 root 还没有 handler 时生效。**

```python
logging.basicConfig(level=logging.INFO, format="第一次配置 | %(message)s")
# handler 数: 1
logging.basicConfig(level=logging.INFO, format="第二次配置 | %(message)s")
# handler 数: 1   <- 没变，第二次的 format 被静默忽略
```

它的实现就是 `if len(root.handlers) == 0: ...`。所以"我在两个模块里都调了 basicConfig，为什么格式不对"这类问题，答案永远是"第二个没生效"。

**坑 2：自己加 handler + 又调 basicConfig = 每条日志打两遍。**

```
  root 现在有 2 个 handler
  stderr 收到 1 次，StringIO 收到 1 次
  同一条日志总输出次数 = 2   <- 应为 2
```

症状是日志文件里每行都成对出现，或者一条日志同时进了控制台和文件。修法只有一条：**只在一处配置**（`basicConfig` 或 `dictConfig` 二选一），业务代码永远只 `getLogger`。

顺带记一个我调试时踩的：`contextlib.redirect_stderr` 抓不到已经建好的 handler。因为 `StreamHandler()` 在构造时就把 `sys.stderr` 那个**对象**绑死了，你换 `sys.stderr` 这个**变量**不影响它。要抓输出得直接改 `handler.stream`。

**坑 3：`propagate` 让子 logger 的日志冒到 root。**

```
  child 自己没有 handler → 靠 propagate 冒到 root，root 收到 1 条
  给 child 挂了 handler 之后：child 收到 1 条，root 又收到 1 条 → 重复
```

子 logger 有 handler 时，它自己处理一遍，然后**继续往上冒**，root 的 handler 再来一遍。要么 `propagate = False`，要么只在 root 挂 handler（推荐后者，全局一处配置）。

#### 被过滤掉的日志，f-string 也在白算

`logger.info(f"订单 {payload}")` 和 `logger.info("订单 %s", payload)` 的区别不在输出，而在**日志级别不够、要被丢弃时**：

```
  50,000 次被过滤掉的日志调用（7 轮，报最小值 / 中位数）：
    f-string 写法         264.5 ms  /    282.5 ms
    %s 惰性写法             4.0 ms  /      4.2 ms
    空循环（基线）          0.4 ms
    单次 f-string 代价      5.2 µs ≈ 把一个 20 项的嵌套 dict 转成 str
    最小值口径慢        66.5 倍；中位数口径慢  66.9 倍
```

连跑四次，这个倍数稳定在 **66~76 之间**。原因很直白：f-string 在**调用 logger 之前**就已经求值了，格式化成本先付；`%s` 把参数存进 `record.args`，等真要用时才 `msg % args`。

这不是"风格问题"。在一个每秒处理几万行的循环里逐条打日志，5.2µs × 5 万 = 260ms 的纯浪费，而你连一条日志都没看到。

> 我一开始用 N=200000、单轮测量，读数在 1239ms~3851ms 之间跳 3 倍，根本不能下结论。改成 N=5万 + 7 轮取最小/中位数才稳定。**测量方法错了，结论就是假的。**

### 13.2 结构化日志：文本最大的问题是解析不回来

"结构化"经常被当成"用 JSON 更好看"。真正的原因是**可解析性**。我构造了一条脏 message（真实用户输入就长这样）：

```
message = '用户说 "太贵了" 于是取消, 金额=199.5 备注: a=b c'
```

三种编码，往返测试（`fmt_cost.py`）：

```
  纯文本 f-string         无结构 → 只能人肉看，无法断言字段
  key=value            解回来 6 个字段，错 1 个
     ✗ event: 期望 '用户说 "太贵了" 于是取消, 金额=199.5 备注: a=b c' 得到 None
  JSON (json.dumps)    解回来 6 个字段，全部正确
```

`key=value` 用正则 `event=([^=]*?) order_id=` 切——message 里出现一个 `=`，这个正则就切不动了（`[^=]` 不允许跨过等号）。JSON 靠语法解析，message 里有引号、空格、等号、换行都不影响。

代价是体积：

```
  纯文本 f-string           143 字节   相对纯文本  1.00x
  key=value              161 字节   相对纯文本  1.13x
  JSON (json.dumps)      200 字节   相对纯文本  1.40x
    纯文本 f-string         1 亿条 ≈   13.3 GiB/天
    key=value            1 亿条 ≈   15.0 GiB/天
    JSON (json.dumps)    1 亿条 ≈   18.6 GiB/天
```

**多 40% 的字节，换 100% 的可解析性。** 按天算就是 13.3 到 18.6 GiB 的差别——这笔账要算，但通常算得过来，因为把日志存下来却查不了，等于没存。

#### 三种实现的吞吐

同一条事件，四种写法，各写 StringIO（纯格式化开销，不含真 IO）：

```
  实现                         最小 ms     中位 ms      µs/条         条/秒
  print + f-string             2.2       4.0      0.54   1,858,391
  logging + JSON              38.8      45.3      9.71     103,035
  structlog + JSON            18.7      22.8      4.67     214,002
  loguru + bind               37.8      42.0      9.44     105,883
```

（连跑三次，四条曲线稳定在 0.54-0.64 / 9.7-11.6 / 4.6-4.95 / 8.7-10.0 µs，最慢/最快 16~18 倍。）

两个反直觉的：

- **`structlog` 比 `logging + json.dumps` 快一倍**（4.67 vs 9.71µs）。stdlib 的 record → 字符串 → Formatter 那条路径有大量中间对象和拼接；structlog 的 processor 链直接在 dict 上操作，最后一次性 dump。
- **`loguru` 不比 structlog 快**，反而慢一倍。`bind()` 会复制 logger 对象，`serialize=True` 走的是它有自己一套 record 结构。loguru 赢在**用起来省心**（`logger.contextualize()` 自动带上下文、`logger.catch` 自动记异常），不赢在吞吐。

选型的实际建议：

| 场景 | 选 | 理由 |
|---|---|---|
| 已有大量 `logger.info` 代码 | 保留 stdlib，换 Formatter 输出 JSON | 改配置不改代码，零迁移成本 |
| 新项目、要丰富上下文 | structlog | processor 链可控，吞吐也最好 |
| 脚本/小工具，要省事 | loguru | 一行 `add()` 就能带颜色、轮转、上下文 |
| 要给第三方库收日志 | 必须用 stdlib | 别人的库只认 `logging`，structlog 底层也是它 |

### 13.3 trace_id 贯穿：`threading.local` 会串号，只有 `contextvars` 是对的

这是本课最重要的一段。**很多 Python 项目的 trace_id 在并发下是错的，而且测试测不出来**，因为单请求测试永远正确。

先看结论（`ctx_demo.py`，同一个事件循环里并发 100 个请求，各自读回自己设置的 trace_id）：

```
  threading.local            正确   1/100   串号 99 个
  contextvars.ContextVar     正确 100/100   全部正确
```

`threading.local` 只对了 1 个。为什么？看两个请求交错执行：

```
  A 设置 trace_id=A，准备 await
  B 设置 trace_id=B，准备 await
  A await 醒来，读到 trace_id=B   <<< 看这里
  B await 醒来，读到 trace_id=B
```

**asyncio 的所有协程跑在同一个线程里。** `threading.local` 隔离的是"线程"，而这里只有一个线程，于是 100 个协程共享同一份 local——后写的覆盖先写的。

换成 `ContextVar`：

```
  A 设置 trace_id=A，准备 await
  B 设置 trace_id=B，准备 await
  A await 醒来，读到 trace_id=A
  B await 醒来，读到 trace_id=B
```

因为 `asyncio.create_task` / `gather` 会为每个 task **复制一份 context**，协程之间的 set 互不可见。这不是约定，是 `contextvars` 的语义保证。

#### 如果你熟悉 Kotlin

| Kotlin | Python |
|---|---|
| `ThreadLocal` | `threading.local`（同样是错的） |
| `CoroutineContext` + `CoroutineName` 元素 | `contextvars.ContextVar` |
| `withContext(ctx)` 切换上下文 | `copy_context().run()` / `ContextVar.set()` |
| slf4j 的 `MDC` | 没有内置对应，要自己用 `ContextVar` + `Filter` 实现 |

一个共同的坑：**MDC 在协程/线程池里同样会漏**。Kotlin 里要在 `launch` 时显式把 MDC 复制过去，Python 里 `contextvars` 自动做这件事（因为是协程库原生支持），但**线程池不会**。

#### 坑：contextvars 不会自动进 ThreadPoolExecutor

```python
var.set("req-main")

def work(x):
    return f"{x}:{var.get()}"

with ThreadPoolExecutor(max_workers=2) as pool:
    naive = list(pool.map(work, range(3)))
    ctx = contextvars.copy_context()
    fixed = list(pool.map(lambda x: ctx.run(work, x), range(3)))
```

实测：

```
  直接 map:              ['0:-', '1:-', '2:-']
  用 copy_context().run: ['0:req-main', '1:req-main', '2:req-main']
```

线程池的线程是复用的、启动时没有"当前上下文"，所以 `var.get()` 只能拿到默认值。**只要你的请求处理里用了 `run_in_executor` 跑同步代码（比如 `requests`、`psycopg2`），trace_id 就在那一跳断了**——而这是最难发现的一类断链，因为主线程日志全对，只有下游那几行飘着 `-`。

用 `copy_context().run(...)` 显式带过去。注意 `ctx` 是**单次通行证**，同一个 ctx 对象不能并发复用。

#### 开销：够便宜，可以放心用

```
  1,000,000 次 set:   168.8 ms  →  168.8 ns/次（字符串已预生成）
  1,000,000 次 get:    17.6 ms  →   17.6 ns/次
```

`get` 是几十纳秒级，`set` 是百纳秒级（要写一份新的映射结构）。比一次 JSON 序列化（微秒级）便宜两个数量级，放热路径没问题。

真正的代价不在 get/set，而在 **set 之后再创建新 task 会变慢**——因为要复制 context。一条经验：**每个请求 set 一次 trace_id，中间只读，别在循环里反复 set。**

#### 把 trace_id 自动塞进日志：一个 ContextVar + 一个 Filter

```python
class TraceFilter(logging.Filter):
    def filter(self, record):
        record.trace_id = var.get()
        return True

h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(trace_id)s] %(name)s: %(message)s"))
h.addFilter(TraceFilter())
```

业务代码完全不用改：

```
10:00:00 INFO  [7f3a9c21] app: 收到下单请求 order=o-1
10:00:00 INFO  [7f3a9c21] app: 库存校验通过
10:00:00 INFO  [b8e1d042] app: 收到下单请求 order=o-2
```

**这就是"日志和追踪能对上"的全部机制。** 不需要在每个函数里传 `trace_id` 参数。用 structlog 对应的是 contextvars 绑定的 processor；用 loguru 是 `logger.contextualize()`。

### 13.4 手写一个最小 tracer：span 树其实只有三个零件

OpenTelemetry 的概念看起来多，核心只有三件事：

```python
class Tracer:
    def __init__(self, exporter, sample_ratio=1.0):
        self.exporter = exporter
        self._current = contextvars.ContextVar("current_span", default=None)

    def span(self, name, **attrs):
        return _SpanCtx(self, name, attrs)
```

`_SpanCtx.__enter__`：拿当前 span 当父，生成 id，set 成当前 span；`__exit__`：记结束时间、导出、**reset 回父**。

跑出来（`mini_trace.py`，广告服务：查缓存 → 查库 → 调推荐）：

```
  ┌ http.request               25584.7µs  span=ae5e6955 parent=-
    ├ redis.get                   2572.0µs  span=1e755d0c parent=ae5e6955
    ├ db.query                   14191.8µs  span=e150cece parent=ae5e6955
      ├ db.fetch_rows               1681.4µs  span=c724e665 parent=e150cece
    ├ http.recommend              8755.1µs  span=d147c4b7 parent=ae5e6955

  根 span 25585µs，三个直接子 span 相加 25519µs → 差额 66µs 是「没被打点的部分」
```

**Jaeger 的瀑布图就是这张表。** 后端做的事只有一件：按 `parent_id` 把扁平的 span 列表排成树。

#### 坑：`set(None)` 还原父 span，会把兄弟关系全弄丢

我第一版 `__exit__` 里写 `self._current.set(None)`，想"清空当前 span"。结果兄弟 span 的 `parent_id` 全变成 `None`——因为父 span 已经被清掉了。

正确做法是用 `set()` 返回的 token：

```python
def __enter__(self):
    self._token = self._current.set(span)

def __exit__(self, *exc):
    self._current.reset(self._token)   # 精确回到上一层
```

`contextvars` 的 token 就是为这种"栈式恢复"设计的。这也是为什么任何"当前上下文"机制必须有栈语义——不然后面的兄弟节点就找不到家了。

#### 采样：整条链路一次性决定

```
  采样率  1.00  请求 1000  → 保留完整 trace 1000 个 （100.0%），span  3000 个
  采样率  0.10  请求 1000  → 保留完整 trace  108 个 （10.8%），span   324 个
  采样率  0.01  请求 1000  → 保留完整 trace   12 个 （ 1.2%），span    36 个
```

关键在"完整"：**采样决策只在根 span 做一次，子 span 无条件跟随**。不做这件事会得到"半棵树"——瀑布图上有一段凭空消失的时间，比没有 trace 更误导人。

#### span 的开销：别给每个函数都包

```
  30,000 次 no-op span:   116.2 ms
  30,000 次空循环基线:      0.7 ms
  → 每个 span 约 3.85 µs（os.urandom 生成 id + dataclass 构造 + set/reset + 计时）
```

连跑三次是 2.93 / 3.10 / 7.04µs，取最小约 **3µs**。对一次 DB 查询（几毫秒）完全可以忽略；对一个纯函数（几十纳秒）就贵了 50 倍。

**所以别给每个函数加 span**，只给"跨资源/跨进程"的边界加：HTTP 入口、DB、缓存、外部 API。这也是 OTel 自动埋点的默认粒度。

#### 反面：采样率 0 时 span 还在创建

```
  sample_ratio=0.0 跑完，exporter 收到 0 个 span
```

对象照样创建、计时、set/reset，只是最后不导出。真 OTel 用 `NonRecordingSpan`：没采到就返回空壳，属性都不记。这是头采样省不掉的那部分成本，也是极高 QPS 要换尾部采样（tail-based）的原因——尾部采样要先收集全部 span 才能按 trace 决定去留，更贵但更准。

### 13.5 真实的 OpenTelemetry：概念对应与我们手写的几乎一一对应

| 手写的 | OTel 里的 |
|---|---|
| `Tracer` | `TracerProvider.get_tracer()` |
| `Exporter.spans` | `InMemorySpanExporter` / `OTLPSpanExporter` |
| "结束就导出" | `SimpleSpanProcessor`（批量是 `BatchSpanProcessor`） |
| `_SpanCtx` | `start_as_current_span()`（内部也是 contextvars） |

#### id 的规则

```
  span        trace_id                          span_id           parent
  GET /ads    5ab0491b1f47dc7245c6f6bb667dda03  5c55cd7c283948b1  -
  redis.get   5ab0491b1f47dc7245c6f6bb667dda03  d87660ea3070d176  5c55cd7c283948b1
  db.query    5ab0491b1f47dc7245c6f6bb667dda03  77bc3709863fc4a5  5c55cd7c283948b1
  db.fetch    5ab0491b1f47dc7245c6f6bb667dda03  d56c8a566ddf4aa2  77bc3709863fc4a5
```

一条链路里 **trace_id 完全相同、span_id 各不相同、parent_id 指向直接父亲**。trace_id 是 128 位（32 位 hex），span_id 是 64 位（16 位 hex），这是 W3C 规定的尺寸。

#### 属性、事件、异常：span 上能记什么

```python
with tr.start_as_current_span("charge_card") as sp:
    sp.set_attribute("payment.amount", 199.5)
    sp.add_event("card_validated", {"bin": "622202"})
    try:
        raise ValueError("余额不足")
    except ValueError as e:
        sp.record_exception(e)
        sp.set_status(Status(StatusCode.ERROR, "余额不足"))
```

```
  span: charge_card  状态: ERROR  描述: 余额不足
  属性: {'payment.amount': 199.5, 'payment.currency': 'CNY', 'payment.failed': True}
  事件 2 个：
    - card_validated  attrs={'bin': '622202', 'elapsed_ms': 12}
    - exception  attrs={'exception.type': 'ValueError', 'exception.message': '余额不足',
                        'exception.stacktrace': 'Traceback (most recent call last): ...'}
```

`record_exception` 会把 type / message / **完整 traceback** 都塞进 events，比你在日志里手写 `logger.exception` 更规整。

`set_status(ERROR)` 只是**打标记**，不会抛异常——它也不该抛。**span 的 status 和 HTTP 状态码是两回事**：一个 404 的请求，如果业务逻辑本身没出错，status 就该是 UNSET。

#### 跨服务传播：traceparent 就是这 55 个字符

```
  服务 A 发出的 traceparent：
    00-4663659839a95dd129e69ca151dc73a7-1b83b703a543ec38-03   （55 字符）
    version=00  trace_id=46636598…（32 位）  parent_span=1b83b703a543ec38  flags=03

  服务 B 的 span：trace_id=4663659839a95dd129e69ca151dc73a7
  服务 A 的 span：trace_id=4663659839a95dd129e69ca151dc73a7
  → trace_id 相同（链路接上了）
  服务 B 的 parent span_id=1b83b703a543ec38，服务 A 的 span_id=1b83b703a543ec38
  → parent 正确指向 A（跨进程的父子关系）
```

全部机制就是：A 把 `(trace_id, 自己的 span_id, 采样位)` 写进一个 HTTP header，B 把它当父继续往下挂。跨 10 个服务也一样，因为只传这三个值。

**`flags=03` 不是我写错**：`0x01 = SAMPLED`、`0x02 = RANDOM_TRACE_ID`（较新规范里标记 trace_id 是随机生成的，用于一致性采样）。低位为 1 表示这条链路要采。

#### traceparent 是不可信输入，必须校验

我把 header 当攻击面测了一遍：

```
  正常                        接受     trace_id=4bf92f35…
  版本 ff（W3C 保留非法）        拒绝     trace_id=-
  trace_id 全 0               拒绝     trace_id=-
  span_id 全 0                拒绝     trace_id=-
  trace_id 太短                拒绝     trace_id=-
  少一段                       拒绝     trace_id=-
  未来版本 01 + 额外段           接受     trace_id=4bf92f35…
```

- 全 0 的 trace_id / span_id 是明确禁止的（否则会和"没有 trace"混淆）
- 版本 `ff` 保留作非法标记，必须拒
- 版本 `01+` 且段数更多时按规范应**忽略多余段**并接受（前向兼容，实测确实接受了）

**攻击面是真实的**：有人手工构造 traceparent，让所有请求都塞进同一个 trace_id——你的采样立刻失效，后端被单条巨大 trace 打爆。所以 extract 之后一定要判 `is_valid`。

#### 采样：ParentBased 保证不出半棵树

```
  发 1000 个 trace，保留 92 个（9.2%），span 276 个
  每个保留下来的 trace 都有完整的 3 个 span（3.0 个/trace）
```

用 `ParentBased(root=TraceIdRatioBased(0.1))` 而不是 `RandomSampler` 的原因：同一个 trace_id 在任何服务、任何时刻算出的结果都一样，不需要协调——这叫**一致性采样**。

### 13.6 落到你的项目里：业务代码一行不改

`app_obs.py` 把上面全部拼起来，套在第 11 课那个 FastAPI 结构上。核心就是一个中间件：

```python
@app.middleware("http")
async def trace_middleware(request, call_next):
    ctx = PROP.extract({k.lower(): v for k, v in request.headers.items()})
    with TRACER.start_as_current_span(f"{request.method} {request.url.path}", context=ctx) as span:
        trace_id = format(span.get_span_context().trace_id, "032x")
        token = TRACE_ID.set(trace_id)
        try:
            response = await call_next(request)
            response.headers["X-Trace-Id"] = trace_id
            return response
        finally:
            TRACE_ID.reset(token)
```

实测三件事：

**1) 单请求，日志里的 trace_id 与响应头、响应体一致**

```
  响应体 trace      : c219f8bfd45462049d92675288d42298
  响应头 X-Trace-Id : c219f8bfd45462049d92675288d42298
  日志 4 行，出现的 trace_id 有 1 种：{'c219f8bfd45462049d92675288d42298'}
    INFO  [c219f8bf...] → 收到请求 GET /ads
    INFO  [c219f8bf...] 缓存命中 ads:kotlin
    INFO  [c219f8bf...] 查库完成，返回 3 条
    INFO  [c219f8bf...] ← 返回 200 用时 19.1ms
  → 三者一致
```

**2) 并发 5 个请求，每个 trace 恰好 4 条自己的日志，没有一条串到别人**

```
  5 个响应头 trace_id 互不相同: True
  日志里每个 trace_id 各出现几次: {每个: 4, 每个: 4, 每个: 4, 每个: 4, 每个: 4}
  → 每个 trace 恰好 4 条自己的日志（收到/缓存命中/查库完成/返回），一条都没串到别人： 是
```

**3) 上游带 traceparent 进来时沿用它**

```
  上游 trace_id : 4bf92f3577b34da6a3ce929d0e0e4736
  本服务 trace_id: 4bf92f3577b34da6a3ce929d0e0e4736
  → 沿用上游（同一条 trace 的第 N 跳）
  导出的 span 里，parent 指向上游那个 span 的有 1 个 —— 这就是跨服务的父子关系
```

异常请求也一样：1 条带 trace_id 的 ERROR 日志 + 1 个 `status=ERROR` 的 span。用户报一个 trace_id，日志和 span 两边都能定位到同一处失败。

**改造清单（这是你实际要做的全部）：**

| 位置 | 改什么 | 量级 |
|---|---|---|
| app 创建处 | 加 `trace_middleware` | ~30 行 |
| 日志配置处 | 加 `TraceFilter`，Formatter 加 `%(trace_id)s` | ~5 行 |
| 业务代码 | **不改** | 0 行 |
| 响应 | 加 `X-Trace-Id` header | 1 行 |

真上 OTel 还要多两行：`TracerProvider` + `BatchSpanProcessor(OTLPSpanExporter(endpoint=...))` 指向你的 collector。**这一步本机没实测**（没有 Jaeger/Tempo），需要你在自己的环境验证一次。

### 13.7 日志别阻塞请求线程：QueueHandler 能省两个数量级，但成本不会消失

日志写到慢设备（机械盘、网络盘、被限流的采集器），每次 emit 几毫秒，这几毫秒直接加在请求延迟上。

```
  同步写：200 条日志，每条模拟 2ms 的 IO
  调用方被阻塞 501.0 ms，平均每条 2.65 ms
  → 这 501.0ms 就是压在请求延迟里的时间。

  QueueHandler：同样 200 条，请求线程只入队
  调用方被阻塞    2.2 ms，平均每条 0.011 ms
  后台写完共  497.7 ms（200 条 / 6800 字节）
  → 每条对比：同步 2585 µs vs 入队 11.9 µs，约 217 倍
  → 但**总时间没变少**（后台还是那 498ms）。
```

连跑三次，每条入队时间是 11.9 / 16.4 / 28.3 µs（同步稳定在 2585-2620µs），所以倍数在 **93~217 倍**之间——报区间，不报单点。

关键要说清的一句话：**队列只是把等待从"请求线程"挪到"后台线程"。延迟从请求上消失了，成本没有消失。** 它的价值是"让用户的响应不被日志拖慢"，不是"让写日志变快"。

#### 代价：写入跟不上就会丢

```
  塞 500 条进 maxsize=20 的队列，耗时 7.9ms，丢弃 480 条，实际写 20 条
```

队列满了必须有个策略。假装没这回事，就是内存慢慢涨到 OOM。真实选择：

- **审计日志**（谁在什么时候改了什么）：用阻塞或无界队列，**不能丢**
- **调试日志**：丢弃 + 计数告警，丢了无所谓
- **中间态**：降级采样（每 100 条留 1 条）

### 13.8 敏感信息：脱敏放 Filter 里，在 `%s` 写法下直接失效

这是本课唯一一个**安全问题**，也是最容易被"看起来能跑"蒙过去的。

同两条日志，四种配置（`redact.py`）：

| 配置 | f-string 写法 | `%s` 惰性写法 |
|---|---|---|
| 1) 完全不脱敏 | 漏了 ✗ | 漏了 ✗ |
| 2) 只改 `record.msg`（Filter） | 已脱敏 ✓ | **漏了 ✗** |
| 3) 只改最终串（Formatter） | 已脱敏 ✓ | 已脱敏 ✓ |
| 4) Filter + Formatter 都做 | 已脱敏 ✓ | 已脱敏 ✓ |

实际输出对比：

```
  1) 完全不脱敏｜f-string         漏了 ✗   login password=hunter2 user 13812345678 id 110101199003071234
  2) 只改 msg（Filter）｜f-string  已脱敏 ✓ login password=*** user 1********** id *****************
  3) 只改最终串｜f-string         已脱敏 ✓ login password=*** user 1********** id *****************
  2) 只改 msg（Filter）｜%s 惰性   漏了 ✗   login password=hunter2 token=abc123 user 13812345678 id ...
  3) 只改最终串｜%s 惰性          已脱敏 ✓ login password=*** token=*** user 1********** id *****************
```

**为什么第 2 行 `%s` 会漏**：Filter 改的是 `record.msg`，而 `%s` 写法下 `record.msg` 是模板 `"login %s user %s id %s"`，真正的值是 `record.args` 里的 `("password=hunter2", "13812345678", ...)`。Filter 改完模板，Formatter 往下执行 `msg % args`，**明文又被拼回去了**。

只改 msg 的 Filter 是网上抄到的大多数写法，它在最常用的 `%s` 写法下**完全无效**，而且日志看起来"有脱敏的动作"——这是最坏的组合。

**结论是一条架构原则：脱敏不能放在"写日志的地方"，必须放在"输出管道上"。** 因为写日志的地方有成百上千个，你保证不了每个都不犯错；而输出管道只有一个。

#### 顺带记：为什么"在 Filter 里连 args 一起改"也不推荐

```
  login password=*** token=tok-9f2e | login password=***
```

`password=hunter2` 打码了，但 `token=tok-9f2e` 里 `tok-9f2e` 是**明文**——因为 `token=` 在模板里、值在 args 里，正则只看到裸值 `tok-9f2e`，既没有 key 也不像密码，认不出来。而且 `str()` 会把 int / Decimal 变成字符串，结构化日志的字段类型会坏。

#### 另一个坑：规则宽一点就开始误伤

```
  原文                                  窄规则                                 宽规则
  order=o-1 amount=199.5 token=abc123 order=o-1 amount=199.5 token=***      order=o-1 amount=199.5 token=***
  password_reset=true user=u-9        password_reset=true user=u-9          password=*** user=u-9
  tokenizer=bert-base                 tokenizer=bert-base                   token=***
  secret_santa=on                     secret_santa=on                       secret=***
  api_key=sk-live-9f2e                api_key=***                           api_key=***
```

窄规则（带 `\b`）放过了 `password_reset` / `tokenizer` / `secret_santa`；宽规则（允许 key 带后缀）把它们全打码了——**这些恰恰是排障时最想看的字段**。

误伤比漏打码更难发现：日志看起来"正常"，只是没信息了。实践用**字段名白名单 + 值格式校验**（比如 18 位数字才当身份证），别指望一条万能正则。

### 13.9 本课新增的坑

| # | 坑 | 症状 | 修法 |
|---|---|---|---|
| 1 | `basicConfig` 只第一次生效 | 改了 format 没变化 | 只在入口配置一次，或用 `dictConfig` |
| 2 | 自建 handler + `basicConfig` | 每条日志打两遍 | 只在一处配置 |
| 3 | `propagate=True` + 子 logger 有 handler | 重复输出 | 只在 root 挂 handler |
| 4 | `redirect_stderr` 抓不到已建 handler | 测试里捕获不到输出 | 直接改 `handler.stream` |
| 5 | f-string 打日志 | 被过滤时仍付 5.2µs/条 | 用 `%s` 惰性参数 |
| 6 | `key=value` 文本日志 | message 含 `=` 就解析错 | 用 JSON |
| 7 | `threading.local` 存 trace_id | 并发下串号（实测 1/100） | 用 `ContextVar` |
| 8 | `contextvars` 进线程池 | 下游 trace_id 全变 `-` | `copy_context().run()` |
| 9 | `__exit__` 里 `set(None)` | 兄弟 span 的 parent 丢了 | `reset(token)` |
| 10 | 反复 `set_tracer_provider` | 第 2 个 exporter 永远空 | 用 `provider.get_tracer()`，别碰全局 |
| 11 | 信任 `traceparent` | 单 trace 被打爆 / 采样失效 | `extract` 后判 `is_valid` |
| 12 | 同步写日志 | 请求延迟 +2.65ms/条 | `QueueHandler` + `QueueListener` |
| 13 | 有界队列无策略 | 静默丢日志（实测丢 480/500） | 明确"丢/阻塞/降级" |
| 14 | 脱敏放 Filter | `%s` 写法下明文泄漏 | 放 Formatter / processor |
| 15 | 脱敏正则过宽 | `password_reset` 被打码 | 白名单 + 值格式校验 |
| 16 | 头采样率 0 | span 仍创建、仍计时 | 用 `NonRecordingSpan` 语义 / 尾部采样 |

#### 额外一段：本课我自己写错的三个"测试"

这三个都不是讲义正文的坑，是我做实验时踩的，但比正文更值得记——**因为它们让"验证"变成了假通过**：

1. **`run_case` 忘了 `addHandler`** → 所有日志都没输出，空字符串里当然没有敏感信息，于是 8 个配置全被判成"已脱敏"。修法是加一行 `lg.addHandler(h)`，并加一个"空输出就是失败"的判定。
2. **`truth` 的键名和编码器对不上**（`message` vs `event`）→ 两边都取到 `None`，`None == None` 判成"正确"，于是 `key=value` 明明解析失败了却报"全部正确"。修法是 `None` 必须算失败。
3. **同一批日志写进同一个 `StringIO` 不清空** → buffer 涨到 20MB，后跑的实现替前面背债，测出 logging 比 print 慢 20 倍。修法是每轮 `seek(0) + truncate()`。

一个可复用的经验：**测试通过时，先问一句"如果代码是错的，这个测试会红吗"**。这三处如果代码真错了，测试都不会红。

### 13.10 练习

1. 给 `log_basics.py` 加上"第四种重复输出"：用 `logging.config.dictConfig` 配置，然后又在代码里 `getLogger().addHandler()`，观察重复几次。
2. 把 `fmt_cost.py` 的吞吐测试改成同时输出 p50 / p99（把 5 轮的最小值换成全部单条耗时排序）。为什么 p99 对日志更有意义？
3. `ctx_demo.py` 里 `threading.local` 是 1/100。把 `N_REQ` 改成 10、1000，正确率分别是多少？解释为什么不是固定值。
4. 用 `contextvars` 实现一个 `request_id` + `user_id` 两个字段的上下文，并让日志同时输出两者。要求：中间件里 set 一次，业务代码零改动。
5. 给 `mini_trace.py` 加一个"并行 span"的例子（两个子 span 用 `asyncio.gather` 同时跑），验证根 span 的耗时小于两个子 span 之和。
6. `otel_demo.py` 的坏 traceparent 用例里，"未来版本 01 + 额外段"是被接受的。查 W3C 规范原文，说明为什么这个行为是**必须的**（提示：前向兼容 / 代理）。
7. 用 `QueueHandler` 把 `app_obs.py` 改成非阻塞，并加一个"队列积压超过 N 就丢弃 DEBUG、保留 ERROR"的策略。写出你的验收标准。
8. 设计一个脱敏方案的验收测试：要求同时覆盖 f-string 和 `%s` 两种写法、5 种敏感字段、3 种误伤场景。写出你会断言什么。
9. `app_obs.py` 里 trace_id 是 32 位 hex。如果上游传来的 traceparent 里 trace_id 只有 16 位（某些老系统会这么干），你的代码会怎样？需要补什么？
10. 思考题（不写代码）：为什么"日志级别设成 WARNING"能让线上快很多，但它不是优化，而是**丢信息**？什么时候这个决定是对的？

### 13.11 一句话总结

**日志解决"发生了什么"，追踪解决"慢在哪"，两者只靠 trace_id 相连；而 trace_id 在 Python 里唯一正确的载体是 `contextvars`——`threading.local` 在协程下会串号，这是本课最该记住的一条。**

配套命令（都在 `lesson13_obs/` 下）：

```bash
python log_basics.py    # Handler 树、三个默认坑、f-string 66-76x
python fmt_cost.py      # 文本 vs kv vs JSON 的往返、字节、吞吐
python ctx_demo.py      # threading.local 1/100 vs contextvars 100/100
python mini_trace.py    # 手写 tracer、span 树、采样、3µs/span
python otel_demo.py     # 真 OTel：id 规则、traceparent、坏值、采样
python async_log.py     # 同步 2.6ms vs 入队 12-28µs
python redact.py        # 脱敏四个时机、宽窄规则误伤
python app_obs.py       # 接进 FastAPI：并发不串、跨服务接上
```

---


<a id="appa"></a>

## 附录 A　练习总表与批改记录

### A.1 练习总表

| 课 | 题数 | 难度   | 核心考察                                   |
| - | -- | ---- | -------------------------------------- |
| 1 | 3  | ★    | 类型注解、`match` 误解、共享可变对象                 |
| 2 | 3  | ★★   | 装饰器保留元信息、生成器内存、延迟绑定                    |
| 3 | 3  | ★★   | frozen dataclass、dunder 协议、Protocol 选型 |
| 4 | 4  | ★★★  | 依赖注入式重构、上下文管理器、循环导入、mypy 报错阅读          |
| 5 | 4  | ★★★  | 阻塞 vs 非阻塞、Semaphore、进程池开销、TaskGroup 取消 |
| 6 | 4  | ★★★  | aware datetime、gzip 分派、子命令、测试覆盖        |
| 7 | 4  | ★★★★ | fixture 隔离、可替换存储、`Annotated` 约束、鉴权链路   |
| 8 | 5  | ★★★★ | URL 规范化、重试队列、解析器替换、增量抓取、测试             |
| 9 | 5  | ★★★  | token 成本、采样与复读、rerank、并发工具调用、评测集        |
| 10 | 6  | ★～★★★★ | 显存账本、双 mask、targets 扫描、连续批、校准量化、DPO      |
| 11 | 7  | ★～★★★★ | 迁移升降级、事务边界、SQL 计数、Postgres 换库、乐观锁      |
| 12 | 7  | ★～★★★★ | 缓存空值、TTL 抖动、版本号一致性、限流边界、队列 ack      |
| 13 | 10 | ★～★★★★ | trace_id 载体、脱敏时机、串行 vs 并行 span、traceparent 校验 |

**建议顺序：先做 1/2/3（纯语言），再做 4/6（工程与标准库），然后 5/7/8（系统设计），最后 9/10/11/12/13（LLM 应用、微调、数据层、缓存与队列、日志与追踪）。** 5、7、8、10 课的练习都需要先有第 4 课的测试基础；第 10 课还要求先把第 9 课的 token 与采样部分读完；第 11 课必须先做通第 7 课，否则你不知道"不改 service.py"到底省了什么。

<a id="appa2"></a>

### A.2 练习卡点提示

41 道题，做到卡住的时候看这里。只写"卡在哪、往哪想、怎么验证做对了"，不给完整代码——给了就不是练习了。

**第 1 课**

1. **卡点**：`sorted` 的 key 只写了次数，同频次词的顺序随机漂移。**验证**：一句话里两个词各出现 1 次，连跑三次顺序必须一致（提示：排序键写成 `(-count, word)`）。
2. **卡点**：以为 `match` 能写 `case 90 <= x`——不能，那是 Kotlin 的 `when`。**验证**：喂 85 分看走哪个分支；再把常量名换到 `case` 里，看它是否变成捕获模式。
3. **卡点**：以为 `*3` 复制了内层 list。**验证**：`[id(x) for x in grid]` 三个 id 相同，就说明是三个引用。

**第 2 课**

1. **卡点**：`calls` 记在包装函数上还是原函数上没想清楚；忘了 `functools.wraps`。**验证**：装饰后 `f.__name__` 仍是 `f`，且调用两次后 `f.calls == 2`。
2. **卡点**：`take` 里一旦 `list(it)` 就破坏了 O(size)。**验证**：拿 `itertools.count()` 这种无限迭代器跑 `take(5)`，能立刻返回就说明没落地。
3. **卡点**：以为循环变量每轮是新作用域（Python 是函数级作用域，闭包捕获的是变量）。**验证**：`[f() for f in fs]` 得到 `[2, 2, 2]`。

**第 3 课**

1. **卡点**：frozen 实例上不能 `self.amount += x`，必须返回新对象；`total_ordering` 只需要 `__eq__` + `__lt__`。**验证**：`Money(1, "CNY") + Money(1, "USD")` 抛异常；`Money(1, "CNY") in {Money(1, "CNY")}` 能命中（frozen 自带 `__hash__`）。
2. **卡点**：写了 `__bool__` 又写 `__len__`（有一个就够）；`__iter__` 把迭代状态存在 `self` 上，导致第二次 for 直接空。**验证**：`if not Stack()` 为真；连做两次 `for x in stack` 都要正常。
3. **卡点**：让 `InMemoryRepo` 继承了 `Repository`——继承就退化成 ABC 了，Protocol 的用法是**不继承**。**验证**：加 `@runtime_checkable` 后 `isinstance(InMemoryRepo(), Repository)` 为真。

**第 4 课**

1. **卡点**：`total()` 新增参数的默认值；以及规则表用元组而不是 if 链。**验证**：`pytest` 里原有测试一行不改全过。
2. **卡点**：`yield` 没包在 `try/finally` 里，异常时锁不释放。**验证**：在 `with` 体内 `raise`，看打印是否执行、之后还能不能再次进入。
3. **卡点**：报错是 `ImportError: cannot import name ... from partially initialized module`，注意 **partially initialized** 这个词才是循环导入。**验证**：`python -c "import shop.main"` 干净退出。
4. **卡点**：strict 模式最常报 `type-arg`（裸 `dict`）和 `union-attr`（Optional 没判空）。**验证**：报错清零，且不是靠 `# type: ignore` 压下去的（用 `grep -c "type: ignore"` 数一下）。

**第 5 课**

1. **卡点**：`time.sleep` 阻塞的是整个事件循环，不是"当前协程"。**验证**：耗时从 0.5s 回到 1.5s，且期间心跳任务一次都没推进。
2. **卡点**：`async with sem` 只包住了"创建任务"，没包住抓取。**验证**：总耗时接近 `ceil(10/2) * 0.3`；再用计数器确认并发峰值 ≤ 2。
3. **卡点**：进程池首次慢是 spawn 要重新 import 模块；传参必须可 pickle。**验证**：第二次跑明显变快；传个 lambda 进去会看到 `PicklingError`。
4. **卡点**：`asyncio.timeout` 是 3.11+ 的上下文管理器，不是 `wait_for`；TaskGroup 里一个抛异常会自动取消其余，不用手写 cancel。**验证**：故意让第 2 个任务抛异常，其余应全部 `CancelledError`。

**第 6 课**

1. **卡点**：`fromisoformat` 得到的是 naive，要显式 `replace(tzinfo=ZoneInfo("Asia/Shanghai"))`；`since > until` 要用 `parser.error()` 才有退出码 2。**验证**：`logscan --since 2026-12-31 --until 2026-01-01; echo $?` 输出 2。
2. **卡点**：`.gz` 必须用 `gzip.open(..., "rt", encoding="utf-8")`，文本模式写 `"t"` 漏了就变成 bytes。**验证**：`iter_records` 的调用方零改动，输出与未压缩文件逐行一致。
3. **卡点**：`add_subparsers` 不写 `required=True`，不带子命令时会静默什么都不做。**验证**：`logscan` 裸跑应报用法错误并退出 2。
4. **卡点**：`percentile` 空输入要明确约定（抛异常还是返回 None）；格式错的行是跳过并计数，不是抛。**验证**：`pytest -q` 全绿，且四类用例都覆盖到。

**第 7 课**

1. **卡点**：`total` 是过滤后的总数，不是当前页长度；repo 必须是 function 作用域。**验证**：`test_pagination` 连跑两次结果一致；`total` 等于全集大小。
2. **卡点**：`sqlite3` 连接不能跨线程，而同步端点跑在 threadpool 里。**验证**：`service.py` 和所有测试一行不改仍全过。
3. **卡点**：约束写在 `Annotated[..., Query(le=2)]` 里，不是函数默认值；`due_before` 是 date，due 是 datetime，比较前要统一。**验证**：非法值返回 422，不是 500。
4. **卡点**：`HTTPException` 要在依赖里抛；缺 `Authorization` 头时 `headers.get` 返回 None，要单独判。**验证**：无 token / 错 token 都 401 且带 `WWW-Authenticate: Bearer`，对 token 200。

**第 8 课**

1. **卡点**：`urljoin` 后要 `urlsplit`/`urlunsplit` 重组，丢 fragment 和 `utm_*`，但 `page=` 必须留；query 参数要排序才能让等价 URL 归一。**验证**：`seen` 数量从 40 降到 33。
2. **卡点**：失败的 URL 不能再进 `seen`，且重试要有轮次上限与指数退避。**验证**：每轮失败数递减，最终 `queue` 为空。
3. **卡点**：XPath 对缺字段返回空列表而不是抛；`lxml` 在无网环境可能装不上。**验证**：抽 3 页与 `HTMLParser` 版逐字段对比完全一致。
4. **卡点**：`Last-Modified` 服务端不一定给，要有"没有该头就全抓"的兜底。**验证**：第二次运行耗时接近 0，且 `data` 行数不变。
5. **卡点**：`<h1>` 里嵌 `<span>` 时 `handle_data` 会分多次回调，要累积而不是覆盖。**验证**：嵌套用例能取出完整文本。

**第 9 课**

1. **卡点**：惩罚要在 softmax **之前**加到 logits 上；按"已出现次数"扣分。**验证**：T=0.001 下那串「的」被打断；把惩罚前后的 logits 并排打印出来对比。
2. **卡点**：查询覆盖率用集合交集算，LSA 相似度量纲不同，加权前要归一化。**验证**：hard set 到 6/6，且「寄过来的东西还没收到」那条能命中。
3. **卡点**：两个 `tool_calls` 只有在**参数互不依赖**时才能并发；第二个的参数来自第一个结果时必须串行。**验证**：trace 里两段执行时间重叠，总耗时接近单次。
4. **卡点**：流式 usage 只在 `stream_options={"include_usage": true}` 打开时的最后一帧出现，且那帧 `choices` 为空。**验证**：同一请求流式与非流式算出的费用一致。
5. **卡点**："应该拒答"的用例要真能触发拒答，别只写答得对的。**验证**：基线有通过率，改一版 prompt 后能看出涨跌。

**第 10 课**

1. **卡点**：全参按 16 字节/参数（权重 + 梯度 + Adam 两份动量），不是 2 或 4。**验证**：算出的可训练参数与 `sft_results.json` 对得上。
2. **卡点**：去掉 padding mask 后 loss 依然很低，容易误判"没问题"。**验证**：必须同时看 acc——它会掉到接近 0。
3. **卡点**：每组实验都要从基座重新加载，不能复用已注入 adapter 的模型。**验证**：散点图上参数量与准确率不是单调关系（r=1 是断崖）。
4. **卡点**：完成即补位要线程安全队列；一个 batch 里长度不齐时必须 padding，否则 KV cache 的位置会错。**验证**：端到端耗时低于静态批（本课实测 124 → 74 步）。
5. **卡点**：校准集要覆盖真实输入分布；KL 最小化是对每个 block 单独搜 scale/zero-point。**验证**：同样 4 bit，掉点明显小于 RTN 的 29 个点。
6. **卡点**：DPO 需要一份 frozen 的 reference model，损失里同时含 win/lose 与 ref 四项。**验证**：win 的 logp 上升、lose 下降，且没有崩成复读。

**第 11 课**

1. **卡点**：`downgrade` 之后要重启进程再查，同进程里的 ORM 可能还缓存着 metadata。**验证**：降一版后 ORM 立刻报 `no such column: tasks.notes`。
2. **卡点**：块内抛异常、未 commit 就 close、commit 后再抛异常，是三种不同的结果（0 / 0 / 1 行）。**验证**：必须重启进程再查库，光看内存里的对象会被 rollback 骗。
3. **卡点**：SQL 计数要挂在 `engine` 的 `before_cursor_execute` 上，挂 session 数不到子查询。**验证**：lazy 遍历 20 个父记录应该看到 21 条（1 + 20），不是 20 条。
4. **卡点**：换 Postgres 会暴露 `String(n)` 长度、`timezone` 语义、`ILIKE` 三处差异，SQLite 全都不管。**验证**：同一份测试在两个后端都绿，才算换成功了。
5. **卡点**：乐观锁要 `UPDATE ... WHERE id=? AND version=?`，影响行数 0 就是冲突，不是"没这条"。**验证**：并发两次更新，第二次必须拿到 0 行并抛冲突异常。
6. **卡点**：`--autogenerate` 会把 `default=` 误写成 `server_default`，也会漏 CHECK 和索引。**验证**：生成完手工 diff 一遍，且 `downgrade()` 必须真能跑。
7. **卡点**：契约测试要把同一个 fixture 参数化成 memory / sql 双跑，只跑 sql 版证明不了"换库无感"。**验证**：两个参数下断言完全相同，且 `diff` 显示业务文件一字未改。

**第 12 课**

1. **卡点**：空值缓存的 TTL 必须比正常值短，否则数据补上了也读不到。**验证**：50 个不存在的 key 查两轮，回源从 100 次降到 50 次（第二轮全命中）。
2. **卡点**：抖动要作用在写入时的 TTL 上，不是读取时。**验证**：50 个同时写入的 key，过期时刻应散在几秒内，而不是同一秒。
3. **卡点**：版本号回填必须是 Lua 里的"比较再写"，两步就还是会脏。**验证**：模拟 A/B 两种写序各 1000 次，脏读必须为 0。
4. **卡点**：本机 fakeredis 的 RTT 接近 0，测不出"真实 Redis 更慢"。**验证**：结论要写成"算法行为与 RTT 无关，RTT 只放大总耗时"，别写成"实测快了 N 倍"。
5. **卡点**：`acks_late=True` + `soft_time_limit` 会让超时任务被重投，等于执行两次。**验证**：必须有幂等键，否则重投就是重复扣款。
6. **卡点**：手写队列的关键不是 LPUSH，是 ack 集合 + 看门狗重投。**验证**：处理到一半 kill 掉进程，重启后这条任务必须回来。
7. **卡点**：缓存是否生效只能看 SQL 条数，不能看"感觉快了"。**验证**：第二次 `GET /tasks` 的 `count_sql` 必须是 0，1 就是没生效。

**第 13 课**

1. **卡点**：`dictConfig` 之后再 `addHandler` 会叠加，不是覆盖。**验证**：`len(root.handlers)` 应等于配置数 + 手加数。
2. **卡点**：日志耗时是长尾分布，p50 好看不代表不拖慢请求。**验证**：必须报 p99，因为 SLA 由 p99 决定。
3. **卡点**：`threading.local` 在协程里的正确率约等于 `1/N`，因为所有协程共享同一个线程的 local。**验证**：N 从 10 加到 1000，正确数应恒为 1 而不是按比例。
4. **卡点**：两个 ContextVar 要按**相反顺序** reset，否则会把外层上下文恢复成内层的。**验证**：嵌套两层后退出内层，外层字段必须完好。
5. **卡点**：并行 span 的子 span 之和会**大于**根 span，这是正确的，不是 bug。**验证**：`root < sum(children)` 且 `root ≈ max(children)`。
6. **卡点**：`traceparent` 版本 01 带多余段必须接受，否则新旧服务混布时链路全断。**验证**：手工构造 `01-...-...-01-extra`，`is_valid` 应为 True。
7. **卡点**：丢弃策略必须可观测。**验证**：队列满时的丢弃计数能被读到，且 ERROR 一条不丢。
8. **卡点**：脱敏测试必须同时覆盖 f-string 和 `%s`，只测一种会漏。**验证**：加一条"输出为空即失败"的断言，防漏 `addHandler`。
9. **卡点**：16 位 trace_id 会被 `extract` 判非法直接丢掉，不是自动补齐。**验证**：手工传 16 位，观察是否新建了一条 trace（链路断）。
10. **卡点**：调高日志级别不是优化，是丢信息。**验证**：问自己"出事时还查得出来吗"，答案是不能就别调。

<a id="appa3"></a>

### A.3 第 1 课作业批改（真实记录）

**提交的代码：**

```python
def word_count(text: str) -> dict[str, int]:
    words = text.split()
    word_count = {}
    for word in words:
        if word in word_count:
            word_count[word] += 1
        else:
            word_count[word] = 1
    return sorted(word_count.items(), key=lambda x: x[1], reverse=True)

def value_level(value: int) -> str:
    match value:
        case value if value > 90:
            return "A"
        case value if value > 80:
            return "B"
        case value if value > 70:
            return "C"
        case _:
            return "D"
```


**运行结果：**

```
word_count → [('the', 3), ('dog', 2), ('cat', 1), ('bird', 1)]
value_level → ['A', 'B', 'B', 'C', 'C', 'D', 'D']   # 输入 95,90,85,80,75,70,10
```

逻辑都对，但**第一题有 3 处类型/命名问题，第二题建立在一个错误的理解上**。

---

#### 问题 1（必须改）：注解和实际返回值不一致

`-> dict[str, int]` 声明返回字典，实际 `sorted(...)` 返回 `list[tuple[str, int]]`。两个方向：

```python
# 方向 A：老实承认返回 list
def word_count(text: str) -> list[tuple[str, int]]:
    ...

# 方向 B：返回 dict，让调用方自己决定要不要排序
def word_count(text: str) -> dict[str, int]:
    ...
```

> **函数名承诺了什么，就得返回什么。** 排序是调用方的需求，不该藏在 `word_count` 里。

#### 问题 2：局部变量遮蔽了函数名

```python
def word_count(...):
    word_count = {}      # ← 函数名被同名局部变量覆盖
```

这次能运行，是因为 Python 把 `word_count` 视为局部名；但如果函数内部要递归调用自己，或者你想打印 `word_count.__name__`，就会直接出错。

> **在 Python 里名字遮蔽比 Kotlin 更危险**（Kotlin 的 `val wordCount` 和 `fun wordCount` 是不同命名空间）。改成 `counts`。

#### 问题 3：`if in / else` 查了三次表

```python
# 原写法：in 一次，+= 一次，赋值一次
counts[word] = counts.get(word, 0) + 1      # 一次搞定
```

#### 三个版本对照

```python
# 你的版本（修完注解和命名后）
def word_count(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for word in text.split():            # 去掉多余的 words 中间变量
        counts[word] = counts.get(word, 0) + 1
    return counts

# 惯用版本：标准库有现成的
from collections import Counter

def word_count(text: str) -> dict[str, int]:
    return dict(Counter(text.lower().split()))

Counter("a b a").most_common(3)   # [('a', 2), ('b', 1)]，自带降序
```

> **这就是 Python 的日常节奏：先翻标准库，再自己写循环。**

---

#### 第二题：关键理解偏差

```python
case value if value > 90:
```

你以为 `value` 是在"比较 value 的值"——**不是**。`case` 后面跟的是**模式**，裸名字是**捕获模式**，意思是"匹配任何东西，并把它绑到 value 上"。

它这次恰好能运行，纯粹是意外：捕获到的还是同一个值，所以 guard 里的 `value > 90` 判断正确。换个写法就出问题：

```python
LIMIT = 90

def check(v):
    match v:
        case 1:
            return "one"
        case LIMIT:          # 不是比较 LIMIT 常量，而是捕获：把 5 绑给了 LIMIT
            return f"抓到 {LIMIT}"

print(check(5))   # → '抓到 5'：5 也被判成"命中"
```

把它放到别的分支前面会直接编译失败（后面的分支永远走不到）：

```
SyntaxError: name capture 'LIMIT' makes remaining patterns unreachable
```

> **结论：在 Python 的 `match` 里，不能像 Kotlin `when` 那样拿变量/常量做值比较。**

#### 正确写法

```python
from typing import Literal

def value_level(value: int) -> Literal["A", "B", "C", "D"]:
    if value >= 90:
        return "A"
    if value >= 80:
        return "B"
    if value >= 70:
        return "C"
    return "D"
```

用 `Literal` 比 `str` 更好：IDE 会提示四个合法值，mypy 能拦住 `return "E"`。

**顺便说个边界问题**：`> 90` 让 90 分落进 B。如果规则是"90 分及以上为 A"，得写 `>= 90`。这种 off-by-one 建议用表驱动彻底避免：

```python
LEVELS = [(90, "A"), (80, "B"), (70, "C")]

def value_level(value: int) -> Literal["A", "B", "C", "D"]:
    for threshold, level in LEVELS:
        if value >= threshold:
            return level
    return "D"
```

> **改规则只改数据，不动逻辑。**

#### 练习 3 的答案（当时未提交）

```python
grid = [[0] * 1] * 3
grid[0].append(1)
print(grid)   # [[0, 1], [0, 1], [0, 1]]
```

`[[0]] * 3` 复制的是**同一个内层 list 对象的引用**三次。正确写法 `[[0] for _ in range(3)]`。

### A.4 本轮总结的五条风格清单

1. 注解要跟真实返回值一致——这是 Python 里最容易出现、也最值得盯的问题
2. 不要用变量名遮蔽函数名或内建名（`list`、`dict`、`id`、`input`、`sum`）
3. 遇到计数/分组/去重，先想 `collections`
4. 就地修改的方法返回 `None`（`append`、`sort`），返回新对象的用 `sorted`、`reversed`
5. `match` 只用于结构匹配，条件分支用 `if/elif`

---

### A.5 参考答案

> 答案不是唯一解，但**能跑的部分我都跑过**。文中标 ✅ 的代码片段在本机实跑通过（Python 3.13）；标「设计题」的没有唯一答案，给判断依据和验收标准。
>
> 读答案的正确姿势：先看自己卡在哪一步，再对答案。直接抄会跳过"为什么错"这一步，而练习的价值全在那里。

#### 第 1 课（3 题）

**1-1　词频统计** ✅

```python
from collections import Counter
import re

def word_count(text: str) -> dict[str, int]:
    words = re.findall(r"[A-Za-z']+", text.lower())
    # 次数降序；次数相同按字典序，保证输出稳定（不然两次跑结果不一样）
    return dict(sorted(Counter(words).items(), key=lambda kv: (-kv[1], kv[0])))
```

关键在最后那个 `sorted` 的 key：只按次数排，同频词顺序取决于插入顺序，你的单测会间歇性失败。加 `kv[0]` 做次级排序才稳定。

**1-2　`when` → `match`** ✅

```python
def grade(score: int) -> str:
    match score:
        case s if s >= 90: return "A"
        case s if s >= 80: return "B"
        case s if s >= 60: return "C"
        case _:            return "D"
```

能力差异要说清三层：

- `when` 的 `in 90..100` 是**范围匹配**，编译期就知道边界；`match` 没有范围语法，只能用 `case s if s >= 90` 这种**守卫**，本质是 `if`。
- `when` 分支必须穷尽（表达式位置），`match` 不强制，漏了就走 `case _` 或什么都不匹配。
- `match` 真正的强项是**结构解构**：`case {"type": "error", "code": c}`、`case [first, *rest]`，这些 `when` 做不到。

所以"用 `match` 替代 `when`"通常是个伪需求。判据：分支里出现 `isinstance` + 取属性，用 `match`；只是比大小或比值，`if/elif` 更好读。

**1-3　三个列表为什么一起变**

`[[0] * 1] * 3` 先创建一个内层列表 `L`，然后把它**同一个引用**复制三份。三个槽位指向同一个对象，`grid[0].append(1)` 改的是那个对象，于是三处都变。

```python
grid = [[0] * 1] * 3
print([id(row) for row in grid])   # 三个 id 完全相同
```

正确写法是列表推导：`[[0] for _ in range(3)]`，每轮新建内层列表。判据不是"乘法危险"，而是**乘法复制只复制引用，不复制对象**——外层是不可变引用时（`[0] * 3`）没问题，一旦元素可变就是炸弹。

#### 第 2 课（3 题）

**2-1　`@count_calls`** ✅

```python
import functools

def count_calls(fn):
    @functools.wraps(fn)          # 保住 __name__ / __doc__ / __module__
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return fn(*args, **kwargs)
    wrapper.calls = 0             # 计数挂在 wrapper 上，不是 fn 上
    return wrapper
```

`functools.wraps` 是必须的，不然 `f.__name__` 变成 `wrapper`，pytest 的用例名、日志里的函数名、`functools.lru_cache` 的 key 全部失真。进阶坑：装饰**方法**时 `wrapper.calls` 是类级共享的，所有实例加在一起计数；要按实例计数得用 `__set_name__` 或描述符。

**2-2　`take` / `chunked`** ✅

```python
from itertools import islice

def take(n, it):
    return list(islice(it, n))          # 只消费 n 个

def chunked(it, size):
    it = iter(it)
    while (chunk := list(islice(it, size))):
        yield chunk
```

不能先 `list(it)` 的原因：那样会把整个序列一次性读进内存，O(n) 而不是 O(size)；对无限生成器（`itertools.count()`）还会直接卡死。`islice` 的语义是"按需拉取"，它自己也不缓存。

**2-3　延迟绑定** ✅

```python
fs = [lambda: i for i in range(3)]
gs = [lambda i=i: i for i in range(3)]
print([f() for f in fs], [g() for g in gs])   # [2, 2, 2] [0, 1, 2]
```

前者三个 lambda 共用**同一个闭包单元** `i`，循环结束后 `i == 2`，所以都返回 2。`i=i` 是默认参数，在**定义时**求值并固化，于是各拿一份。

Kotlin 没这个坑，因为 `for (i in 0..2) { fns.add { i } }` 里每轮迭代的 `i` 是一个**新的 `val` 绑定**（Kotlin 规定循环变量每轮新建），捕获的是不同的变量。Python 的 `for` 不新建作用域，只有一个变量被反复赋值——这是"作用域按函数划分"的直接后果。

#### 第 3 课（3 题）

**3-1　`Money`** ✅

```python
from dataclasses import dataclass
from decimal import Decimal
from functools import total_ordering

@total_ordering
@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str = "CNY"

    def __add__(self, other: "Money") -> "Money":
        if other.currency != self.currency:
            raise ValueError(f"币种不同：{self.currency} vs {other.currency}")
        return Money(self.amount + other.amount, self.currency)

    def __lt__(self, other: "Money") -> bool:
        if other.currency != self.currency:
            raise ValueError(f"币种不同：{self.currency} vs {other.currency}")
        return self.amount < other.amount
```

**为什么 frozen 之后不用自己写 `__hash__`**：`eq=True` 时 `dataclass` 默认把 `__hash__` 设成 `None`（不可哈希），但 `frozen=True` 会反过来**自动生成**一个基于全部字段的 `__hash__`。因为不可变对象的哈希值不会变，这正是可哈希的前提。实测确认：`Money.__hash__ is not None`，且 `slots=True` 之后实例没有 `__dict__`。

装饰器顺序要注意：`@total_ordering` 必须在 `@dataclass` **外层**（即写在上面），它读的是类上已有的 `__lt__`。

**3-2　`Stack`** ✅

```python
class Stack:
    def __init__(self):      self._items: list[int] = []
    def __len__(self):       return len(self._items)
    def __bool__(self):      return bool(self._items)     # 不写也行，len 会兜底
    def __iter__(self):      return iter(self._items)
    def __contains__(self, x): return x in self._items
    def __repr__(self):      return f"Stack({self._items!r})"
```

`__bool__` 其实可以不写：Python 找不到 `__bool__` 会退到 `__len__`，`if not stack:` 依然成立。写了的好处是意图明确、少一次 `len()` 调用。`__repr__` 用 `!r` 而不是 `str`，避免元素是字符串时打印出没引号的假象。

**3-3　`Protocol` vs `ABC`** ✅

```python
from typing import Protocol

class Repository(Protocol):
    def save(self, key: str, value: dict) -> None: ...
    def get(self, key: str) -> dict | None: ...

class InMemoryRepo:                       # 不继承任何东西
    def __init__(self): self._d = {}
    def save(self, key, value): self._d[key] = value
    def get(self, key): return self._d.get(key)

class FileRepo:
    def __init__(self, path): self.path = path
    def save(self, key, value): ...
    def get(self, key): ...

def backup(repo: Repository) -> None:     # 一个函数同时吃两种实现
    ...
```

这个场景选 `Protocol` 而不是 `ABC` 的理由是**第三个实现不归你管**：`FileRepo` 可能是别人的库、标准库的类、测试里的 fake，它们不能也不该继承你的基类。`Protocol` 是结构化类型——只看"有没有这两个方法"，不看血缘。`ABC` 要求显式继承，你无法给第三方类补一个基类。

代价：`Protocol` 不做运行时检查，除非加 `@runtime_checkable`；而即使加了，`isinstance` 也只查方法**存在**，不查签名。所以静态检查靠 mypy，运行时靠测试，别指望 `isinstance`。

#### 第 4 课（4 题）

**4-1　折扣规则表** ✅

```python
@dataclass(frozen=True)
class Discount:
    threshold: Decimal
    off: Decimal

RULES: tuple[Discount, ...] = (          # 元组常量，按门槛降序
    Discount(Decimal("1000"), Decimal("150")),
    Discount(Decimal("500"),  Decimal("50")),
)

def total(items, rules: tuple[Discount, ...] = RULES) -> Decimal:
    subtotal = sum(i.price * i.qty for i in items)
    for r in rules:
        if subtotal >= r.threshold:
            return subtotal - r.off
    return subtotal
```

"旧测试不用改也能过"的关键就是 `rules=RULES` 这个**默认参数**：旧调用 `total(items)` 签名不变，行为按新规则走。判据：加功能时优先加"带默认值的新参数"，而不是改签名或加必填参数。

**4-2　`locked_stock`** ✅

```python
from contextlib import contextmanager

@contextmanager
def locked_stock(stock):
    stock.lock.acquire()
    try:
        yield stock
    finally:                              # 必须 finally：with 体内抛异常也要走
        print(f"剩余库存 {stock.count}")
        stock.lock.release()
```

不要写成 `yield` 之后直接 `release()`——那样异常路径会漏掉锁。也可以直接用 `with stock.lock:`，`threading.Lock` 本身就是上下文管理器；但你要额外打印，就得包一层。

**4-3　循环导入的原文与修法**

```
ImportError: cannot import name 'apply_discount' from partially initialized module
'shop.pricing' (most likely due to a circular import) (…\shop\pricing.py)
```

注意 `partially initialized` 这五个字——它精确描述了状态：`models` 还没执行完就被 `pricing` 反过来 import，此时 `models` 里那个名字还不存在。

三种修法，按优先级：

1. **抽公共模块**（首选）：`models` 和 `pricing` 都依赖的东西（类型、常量、异常）挪到 `shop/types.py`，两者都 import 它，依赖变成单向。
2. **把 import 挪进函数**：能解，但把导入错误从启动期推迟到调用期，属于止痛药。
3. **`if TYPE_CHECKING:`**：只解决类型标注需要的导入，运行时不存在循环，因为那段代码根本不执行。

**4-4　mypy 报错** ✅

典型输出（`uv run mypy src`）：

```
src/shop/pricing.py:12: error: Need type annotation for "cache"  [var-annotated]
src/shop/pricing.py:20: error: Returning Any from function declared to return "Decimal"  [no-any-return]
src/shop/main.py:8: error: Missing return type annotation for function  [no-untyped-def]
```

三类里最值得看的是 `no-any-return`：它说明某个 `Any` 顺着调用链漂到了有明确返回类型的地方，而你**看不出来**——这正是 Kotlin 里不可能发生的事。

#### 第 5 课（4 题）

**5-1　`time.sleep` 阻塞事件循环** ✅

```python
async def fetch_async(session, url, delay):
    await asyncio.sleep(delay)        # 让出控制权，其它任务能跑
    return url

# 故意犯错版：time.sleep(delay) —— 3 个 0.5s 的任务变成 1.5s
```

`sleep` 是同步阻塞调用，整个事件循环只有一个线程，`time.sleep` 期间它**无法切换到任何其它任务**，于是三个任务严格串行：0.5 × 3 = 1.5s。改成 `asyncio.sleep` 后三者并发，总耗时 ≈ 0.5s。

这条是 async 的唯一铁律：**在协程里调用任何阻塞函数，都会把整个循环卡住**。判据：不确定某个库是不是阻塞，就当它是阻塞的，用 `asyncio.to_thread` 包出去。

**5-2　`Semaphore(2)`** ✅

```python
sem = asyncio.Semaphore(2)

async def fetch(url, delay=0.3):
    async with sem:
        await asyncio.sleep(delay)
        return url

async def main():
    t0 = time.perf_counter()
    await asyncio.gather(*[fetch(f"u{i}") for i in range(10)])
    print(round(time.perf_counter() - t0, 2))   # ≈ 1.5s
```

10 个任务、并发度 2、每个 0.3s → `ceil(10/2) * 0.3 = 1.5s`。实测会略大于 1.5（调度开销），但不会接近 3.0（那是并发度 1）。判据：**总耗时 ≈ 批次数 × 单任务耗时**，超了说明有东西在串行。

**5-3　CPU 密集三选一** ✅

```python
def count_primes(n: int) -> int:
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i*i::i] = bytearray(len(sieve[i*i::i]))
    return sum(sieve)
```

结果（2000 万，本机 16 核）：

| 方式 | 耗时 | 说明 |
| --- | --- | --- |
| 串行 | 最快 | 基线 |
| 线程池 | **没有加速**（略慢） | GIL：纯 Python 字节码同一时刻只有一个线程在跑 |
| 进程池 | 多核才有收益 | 首次特别慢 |

**进程池第一次为什么慢**：Windows 上 `multiprocessing` 用 `spawn` 而非 `fork`，每个子进程都要重新启动解释器、重新 import 主模块和全部依赖（`import torch` 那种会更惨），这段时间和计算量无关。所以基准测试必须"预热一次再计时"，否则你测的是进程启动时间。另外 `spawn` 要求主模块有 `if __name__ == "__main__":` 保护，否则无限递归启动子进程。

**5-4　`TaskGroup` + `timeout`** ✅

```python
async def run_all():
    async with asyncio.timeout(1.0):           # 3.11+
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(work(i)) for i in range(5)]
    return [t.result() for t in tasks]
```

两个机制各管一件事：`TaskGroup` 保证**任意子任务抛异常时其余全部取消**并把异常聚合成 `ExceptionGroup`；`asyncio.timeout` 保证整体 1 秒上限，超时抛 `TimeoutError` 并取消剩下的。注意 `TaskGroup` 的取消是**协作式**的——子任务里如果有 `time.sleep` 或不响应取消的阻塞调用，`cancel()` 也救不回来，这正是它和线程池最大的区别。

#### 第 6 课（4 题）

**6-1　时间过滤** ✅

```python
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")

def _parse_dt(s: str) -> datetime:
    dt = datetime.fromisoformat(s)
    return dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt

# 在 build_parser() 里
p.add_argument("--since", type=_parse_dt)
p.add_argument("--until", type=_parse_dt)

# 在 main() 里
if args.since and args.until and args.since > args.until:
    parser.error("--since 不能晚于 --until")     # argparse 自动 exit(2)
```

三个点：`type=` 里做解析，argparse 会在参数错时自动 `exit(2)`；`ZoneInfo` 是 3.9+ 标准库，替代 `pytz`；两个 aware datetime 才能直接比大小，混用 naive 会抛 `TypeError`。用 `parser.error()` 而不是 `print + sys.exit`，它会自动输出 usage。

**6-2　gzip 支持** ✅

```python
import gzip

def iter_records(path: Path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:    # 注意 "rt" 不是 "rb"
        for line in f:
            ...
```

调用方一行不用动，因为分派在函数内部。坑在模式串：`gzip.open` 默认二进制，必须写 `"rt"` 才按文本行迭代；`encoding` 也要显式给，Windows 上默认 GBK 会炸中文。

**6-3　子命令** ✅

```python
sub = parser.add_subparsers(dest="cmd", required=True)

p_stats = sub.add_parser("stats", help="统计")
p_stats.add_argument("path", type=Path)
p_stats.add_argument("--since", type=_parse_dt)

p_tail = sub.add_parser("tail", help="看最后 N 行")
p_tail.add_argument("path", type=Path)
p_tail.add_argument("-n", type=int, default=20)
```

`required=True` 是关键：不写它，用户敲 `logscan` 什么都不做、退出码还是 0，会很困惑。`dest="cmd"` 让你在 `main` 里 `match args.cmd:` 分派，和 Kotlin 的 sealed class 分支是同构的。

**6-4　补测试**

```python
import pytest
from logscan.core import parse_line, percentile

def test_parse_ok():
    r = parse_line('127.0.0.1 - - [10/Dec/2026:09:00:00 +0800] "GET /a HTTP/1.1" 200 123')
    assert r.status == 200 and r.path == "/a"

@pytest.mark.parametrize("bad", ["", "garbage", '1.1.1.1 - - [bad-time] "GET / HTTP/1.1" 200 1'])
def test_parse_bad_returns_none(bad):
    assert parse_line(bad) is None          # 或者 raises，取决于你的契约

def test_percentile_edge():
    assert percentile([], 50) is None
    assert percentile([5], 99) == 5
    assert percentile([1, 2, 3, 4], 50) == 2.5
```

用例设计的关键不是"覆盖正常"，而是**先定契约**：畸形行是返回 `None` 还是抛异常？定了契约，测试才有断言可写。空输入和单元素是 `percentile` 最容易写错的两个边界（`int(len*0.5)` 会索引越界）。

#### 第 7 课（4 题）

**7-1　数据污染与 `total`**

```python
@pytest.fixture
def client():
    with TestClient(app) as c:      # 每个用例都重新走 lifespan，拿到干净 repo
        yield c

# 路由里
items = svc.list(status_filter, limit, offset)
total = svc.count(status_filter)                     # 新增：真实总数
return Page[TaskOut](items=[...], total=total, limit=limit, offset=offset)
```

`total=len(items)` 是典型的"把当前页长度当总数"——分页器会算出只有 1 页，用户永远翻不到下一页。修法必须让仓储提供 `count(status)`，不能靠 `list` 的返回长度。判据：**凡是分页接口，`total` 必须来自独立计数**。

**7-2　`SqliteTaskRepo`（标准库版）** ✅

```python
import sqlite3, threading

class SqliteTaskRepo:
    def __init__(self, path=":memory:"):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("""CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'todo', priority INTEGER NOT NULL DEFAULT 3,
            due TEXT, created_at TEXT NOT NULL)""")

    def add(self, task):
        with self._lock, self._conn:            # 连接不是线程安全的，自己加锁
            cur = self._conn.execute(
                "INSERT INTO tasks(title,status,priority,due,created_at) VALUES(?,?,?,?,?)",
                (task.title, task.status.value, task.priority,
                 task.due.isoformat() if task.due else None, task.created_at.isoformat()))
            return replace(task, id=cur.lastrowid)
```

三个隐藏坑：`check_same_thread=False` 必须给（FastAPI 端点在线程池跑）；`with self._conn` 只做 commit/rollback、**不加锁**，并发写要自己 `Lock`；`due` 和 `created_at` 存成 ISO 字符串比存 `DATETIME` 可靠，SQLite 没有原生日期类型。

这道题真正的考点是**"service.py 和测试一行不改"能不能做到**——做到了，说明第 7 课的分层是真的；做不到，八成是 `service` 里直接用了 `InMemoryTaskRepo` 的私有字段。

**7-3　加过滤** ✅

```python
@router.get("", response_model=Page[TaskOut])
def list_tasks(
    svc: ServiceDep,
    priority_lte: Annotated[int | None, Query(ge=1, le=5)] = None,
    due_before: Annotated[date | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    ...
```

`Annotated[T, Query(...)]` 把约束和类型绑在一起，同时喂给 FastAPI 校验和 mypy。注意**过滤逻辑必须下沉到 repo**：在 service 里 `[t for t in svc.list(...) if ...]` 会让分页算错（先过滤后分页 vs 先分页后过滤）。

**7-4　鉴权** ✅

```python
from fastapi import Header, HTTPException, status

def get_current_user(authorization: Annotated[str | None, Header()] = None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            detail="缺少 Bearer token", headers={"WWW-Authenticate": "Bearer"})
    token = authorization.removeprefix("Bearer ").strip()
    if token != "dev-token":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="token 无效")
    return "alice"

UserDep = Annotated[str, Depends(get_current_user)]
```

先固定 token 打通链路，再换 `PyJWT` 只改 `get_current_user` 一个函数——这是依赖注入最实际的收益。注意 401 时必须带 `WWW-Authenticate` 头，否则不符合 HTTP 规范，某些客户端（和网关）会误判。

#### 第 8 课（5 题）

**8-1　URL 规范化** ✅

```python
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def normalize(url: str, base: str = "") -> str:
    p = urlsplit(urljoin(base, url))
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if not k.startswith("utm_")]           # 丢 utm_*
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), ""))  # 丢 fragment
```

`-n 40` 只抓到 33 页，差的 7 页就是被当成"新页面"的同一批 URL：`?page=2&utm_source=x`、`?page=2#top`、`/a` 与 `/a/`。`page` 要保留（它是内容区分的依据），`utm_*` 和 `#anchor` 要丢。注意末尾斜杠也要统一，否则 `/a` 和 `/a/` 算两个 URL。

**8-2　失败重试队列** ✅

```python
def crawl(seed_urls, max_rounds=3):
    queue, retry, round_no = deque(seed_urls), deque(), 0
    while queue or retry:
        while queue:
            url = queue.popleft()
            try:
                page = fetch(url)
                queue.extend(page.links)
            except Exception:
                retry.append(url)
        if retry and round_no < max_rounds:
            round_no += 1
            print(f"第 {round_no} 轮重试 {len(retry)} 个")
            queue, retry = retry, deque()
        else:
            break
    return list(retry)          # 最终仍失败的
```

关键是**用两个队列轮转**，而不是"在同一个队列里重复 append"——后者会让失败的 URL 和正常的 URL 抢位置，而且无法统计每轮失败数。`for` 循环里 `continue` 丢 URL 是最常见的爬虫 bug：它静默丢失数据，你还以为抓完了。

**8-3　lxml + XPath**

```python
from lxml import html

class LxmlParser:
    def parse(self, text):
        doc = html.fromstring(text)
        return dict(
            title=(doc.xpath("//h1//text()") or [""])[0].strip(),
            price=doc.xpath("//span[@class='price']/text()"),
        )
```

对比结论：`lxml` 通常**快 3~10 倍、代码行数少一半**（XPath 一行顶 `HTMLParser` 一个方法 + 状态机）。`HTMLParser` 更好的场景是：不能装第三方依赖（嵌入式/受限环境）、需要**流式解析**超大文档（`lxml` 要整棵树进内存）、或者你要在解析过程中做副作用。

**8-4　增量抓取** ✅

```python
import sqlite3, email.utils
from datetime import datetime

def should_fetch(url, last_modified, conn) -> bool:
    row = conn.execute("SELECT fetched_at, etag FROM pages WHERE url=?", (url,)).fetchone()
    if row is None:
        return True
    if not last_modified:
        return True
    return email.utils.parsedate_to_datetime(last_modified) > \
           datetime.fromisoformat(row[0]).astimezone(UTC)
```

第二次运行几乎瞬间完成，靠的是两步：**本地记录每个 URL 的 `fetched_at`/`etag`，服务端返回 `Last-Modified` 时先用 `If-Modified-Since` 拿 304**。别只靠 `Last-Modified`——不是所有服务端都发这个头，也有的发但内容变了时间不变。

**8-5　`PageParser` / `export_csv` 测试**

```python
@pytest.mark.parametrize("html_text, expect", [
    ("<h1>A</h1><span class='price'>1.00</span>", {"title": "A", "price": "1.00"}),
    ("<div>no h1</div>",   {"title": None}),                    # 缺 h1
    ("<h1>A</h1>",         {"price": None}),                     # 缺 price
    ("<h1>A <span>x</span></h1>", {"title": "A x"}),             # 嵌套
    ("",                   None),                                # 空 HTML
])
def test_parser(html_text, expect):
    got = PageParser().parse(html_text)      # 只断言 expect 里的键
    for k, v in expect.items():
        assert got[k] == v
```

嵌套 `<span>` 那个用例最有价值：用 `.text` 只能拿到 `"A "`，用 `"".join(el.itertext())` 才能拿到 `"A x"`。空 HTML 要明确契约（返回 `None` 还是空 dict），否则解析器会把 `None` 一路带到 CSV 里。

#### 第 9 课（5 题）

**9-1　`frequency_penalty`** ✅

```python
def apply_frequency_penalty(logits, counts, alpha=0.8):
    for tok_id, c in counts.items():
        logits[tok_id] -= alpha * c          # 出现过几次就减几份
    return logits
```

`T=0.001` 下 argmax 几乎必然选最高 logit，那 8 个「的」是因为它本来就是最高分。惩罚必须加在**采样/argmax 之前**、对**已生成 token 的 id** 减分。要求打印惩罚前后 logits 对比，就是要你确认「的」的分数真的掉下去了，而不是碰巧没被选中。

区别：`frequency_penalty` 按**出现次数**减，`presence_penalty` 只要**出现过一次**就减固定值。前者适合"别重复用词"，后者适合"换个话题"。

**9-2　加 rerank**

```python
def rerank(query: str, docs: list[Doc], k: int = 3) -> list[Doc]:
    q_terms = set(tokenize(query))
    for d in docs:
        coverage = len(q_terms & set(tokenize(d.text))) / (len(q_terms) or 1)
        d.score = 0.6 * coverage + 0.4 * lsa_similarity(query, d.text)
    return sorted(docs, key=lambda d: -d.score)[:k]
```

`hard set` 能到 6/6 的原因不是"模型更强了"，而是**覆盖率**这个信号补上了向量检索的盲区：向量相似度对"查询词全出现但语序不同"的情况不敏感，覆盖率对词面直接敏感。两者加权是经典的 hybrid 思路。

`寄过来的东西还没收到` 那条要修对，说明纯 embedding 在这个域里不够——加一版**同义词表**（寄过来 → 快递/发货）或者把它标进评测集回归。

**9-3　并发工具调用**

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=2) as pool:
    futures = {call.id: pool.submit(run_tool, call) for call in tool_calls}
    results = {i: f.result() for i, f in futures.items()}
```

trace 顺序会是**完成顺序**，不是发起顺序——所以要按 `tool_call_id` 回填，不能按 list 下标。

**不能并发的情况**：后一个工具的**参数依赖前一个的返回值**（先查订单拿到 `order_id`，再用它查物流），或者两个工具写同一个资源（共享文件、同一个账户扣款）。判据：把参数依赖画成 DAG，同一个连通分量内必须串行。

**9-4　成本核算** ✅

```python
PRICE = {                     # 每百万 token 美元，按你的实际单价表改
    "in": Decimal("0.15"), "out": Decimal("0.60"),
}

def cost_of(usage) -> Decimal:
    return (Decimal(usage.prompt_tokens) * PRICE["in"]
            + Decimal(usage.completion_tokens) * PRICE["out"]) / Decimal(1_000_000)

# 非流式：resp.usage
# 流式：stream_options={"include_usage": True}，usage 在**最后一帧**（且该帧 choices 为空）
```

流式的坑：不开 `include_usage` 时，最终帧里根本没有 `usage` 字段，你会算出 0 成本。而且用量在最后一帧单独来，前面的 chunk 里没有——所以必须在流结束后再结算，不能每帧累加。

**9-5　评测集（设计题）**

30 条用例的合理配比：**20 条"应该答" + 10 条"应该拒答"**。每条三列：`input` / `expected`（金标答案或拒答理由）/ `must_contain`（关键事实，用子串匹配而不是整句相等）。

三条设计原则：

1. **拒答类必须占三分之一以上**。只会回答不会拒答的系统在生产里是灾难（乱答比不答更贵）。
2. 金标用**子串/正则**判定，不用全等。LLM 输出每次都不一样，全等会让你的测试永远红。
3. 必须有 **5 条以上来自真实用户**的脏输入（错别字、混合语言、超长、只有表情）。

基线怎么算：跑一遍记下通过数，然后把每一条的失败原因分类（检索没召回 / 召回了但答错 / 拒答过度）。**这张表比 pass rate 有用得多**。

#### 第 10 课（6 题）

**10-1　显存对账** ✅

```bash
python lora_calc.py --model 7 --method full
python lora_calc.py --model 7 --method lora --r 8
python lora_calc.py --model 7 --method qlora --r 8
```

对账表（Qwen2.5-7B，理论 vs 实测）：

| 方案 | 理论 | 实测 | 差额来自 |
| --- | --- | --- | --- |
| 全参 | 117.3 GiB | 略高 | 碎片、CUDA context、激活 |
| LoRA r=8 | 18.1 GiB | 略高 | 同上 |
| QLoRA | 7.8 GiB | 略高 | 同上 + dequant buffer |

差额稳定在 1~2 GiB 且**不随 batch 变**的部分，是 CUDA context 和碎片；随 batch 线性增长的是激活。判据：如果差额随 sequence length 平方增长，你漏算了 attention 矩阵。

**10-2　去掉 padding attention mask** ✅

结果：loss 依然很低（0.1 以下），任务准确率 **0%**。原因：padding 位置参与了 attention，模型学到的是"padding 也是上下文"，而推理时没有 padding，分布立刻失配。更隐蔽的是：loss 低是因为它在**抄 padding 位置的目标**，不是学会了任务。

判据：**loss 低但 acc 为 0，第一反应查 mask**，别去调学习率。

**10-3　targets 扫描**

| 注入范围 | 参数量 | 准确率 |
| --- | --- | --- |
| 只 q | 最少 | 0% |
| q+v | 中 | 部分 |
| q+k+v+o | 多 | 高 |
| 全层（含 MLP） | 最多 | 100% |

散点图的斜率说明一件事：**attention 的 q/v 是最小有效集，MLP 层贡献后半段**。r 从 1 到 8 是陡峭段，8 到 16 是平台段——所以 r=8 是性价比拐点。

**10-4　连续批**

```python
# 静态批：凑够 batch 才发，等最慢的那个
# 连续批：每步检查有没有新请求，有空位就补
while running:
    finished = [r for r in running if r.done]
    running = [r for r in running if not r.done]
    while queue and len(running) < max_batch:
        running.append(queue.popleft())
    step(running)
```

实测：静态批 124 步 vs 连续批 74 步（**-40%**）。收益全来自"短请求不必等长请求"——如果所有请求长度一致，连续批和静态批完全一样，别白改。

**10-5　KL 校准量化**

```python
best = None
for clip in [0.6, 0.7, 0.75, 0.8]:
    q = quantize_rtn(w, bits=4, clip=clip)
    kl = kl_div(logits_fp32(calib), logits_q(q, calib))
    best = min(best, (kl, clip)) if best else (kl, clip)
```

RTN 掉 18.8%（int4/tensor），按 per-channel 降到 9.3%，再上 group_size=64 到 9.1%。GPTQ 的核心增量就是**每一列用校准集最小化重构误差**，比 RTN 再低 2~4 个点。判据：KL 是你的目标函数，perplexity 只是副产品；KL 掉了 perplexity 一般会跟着掉。

**10-6　DPO**

```python
loss = -logsigmoid(beta * ((logp_w - logp_ref_w) - (logp_l - logp_ref_l))).mean()
```

不需要奖励模型，但**需要参考模型**（SFT 后的那份冻结权重）来算 `logp_ref`。四个 log prob 少一个就退化。实测要点：`beta` 太小（0.01）几乎不改变分布，太大（1.0）会把模型拉回参考模型；0.1 是常见起点。

#### 第 11 课（7 题）

**11-1　`tags` 迁移** ✅

```python
"""add tasks.tags"""
revision, down_revision = "0003", "0002"

def upgrade():
    with op.batch_alter_table("tasks") as b:
        b.add_column(sa.Column("tags", sa.String(200), nullable=True))

def downgrade():
    with op.batch_alter_table("tasks") as b:
        b.drop_column("tags")
```

```bash
python -m alembic upgrade head && python -m alembic downgrade -1 && python -m alembic upgrade head
```

三轮都过才算完成。**同时要改 `TaskRow`**，否则模型和库不一致，下一次 `create_all` 又会漂移。

**11-2　case D 改批量**

结果：**库里 0 行**（原版是 2 行）。这正是 11.3 的结论——把三次 `repo.add`（三次独立事务）换成一次 `with sf.begin()`，失败就整体回滚。**同一个业务动作必须落在同一个事务里**。

**11-3　`GET /tasks?limit=20` 的 SQL 条数** ✅

实测 **1 条**（`repo.list` 一条 `SELECT ... LIMIT 20 OFFSET 0`），加 `count` 才变 2 条。

为什么不随 limit 增长：limit 是 **SQL 的 `LIMIT` 子句**，返回 20 行还是一次查询。会随 limit 增长的是**懒加载关联**（每行再查一次子表）——这正是 N+1 的定义。

**11-4　`list_with_total()`** ✅

```python
# 方案 A：窗口函数，1 条 SQL（推荐）
stmt = select(TaskRow, func.count().over().label("total")).order_by(TaskRow.id).limit(limit).offset(offset)
rows = s.execute(stmt).all()
total = rows[0].total if rows else 0

# 方案 B：两条 SQL（题面要求的那种）
total = s.scalar(select(func.count()).select_from(TaskRow))
items = s.scalars(select(TaskRow).limit(limit).offset(offset)).all()
```

方案 A 在空页时拿不到 total（`rows` 为空），所以要 `if not rows` 时回退到方案 B 或单独 count。测试证明条数就用 `count_sql`：

```python
with count_sql(engine) as seen:
    repo.list_with_total(None, 20, 0)
assert len(seen) == 1
```

**11-5　换 Postgres 会红哪些**

| 用例 | 现象 | 原因 |
| --- | --- | --- |
| 超长 String | `value too long for type character varying(200)` | SQLite 不校验长度 |
| 时区 | `created_at` 变 tz-aware，与本地 `UTC` 比较仍不等 | `TIMESTAMPTZ` 与 naive 混用 |
| 枚举 CHECK | 约束名冲突 / 迁移失败 | CHECK 语法与命名不同 |
| 大小写模糊查询 | `LIKE` 结果与 `ILIKE` 不同 | PG 区分大小写 |
| `id` 自增 | 序列不随删表重置 | 需要 `TRUNCATE ... RESTART IDENTITY` |

这张表就是"同一份代码在两个库上行为不同"的清单——第 11 课最值钱的产出之一。

**11-6　乐观锁**

```python
from sqlalchemy import update

def update_with_version(s, task_id: int, version: int, **fields) -> bool:
    stmt = (update(TaskRow)
            .where(TaskRow.id == task_id, TaskRow.version == version)
            .values(**fields, version=version + 1))
    return s.execute(stmt).rowcount == 1     # 0 行 = 版本已被别人改过
```

两个并发请求带同一 `version` 进来，**后到的 `rowcount == 0`**，抛冲突让用户重试。`SELECT FOR UPDATE` 是悲观锁，SQLite 上基本无效（整库写锁），Postgres 才有效。

**11-7　`--autogenerate` vs 手写**

```bash
python -m alembic revision --autogenerate -m "create tasks" --rev-id 0001x
```

三处典型差异：

1. **`server_default`**：autogenerate 会把 `default=` 也当成 `server_default` 写进去，或者干脆漏掉——取决于版本，必须人工核对。
2. **CHECK 约束**：`SAEnum(create_constraint=True)` 生成的 CHECK 在 autogenerate 里常常缺失，或名字对不上。
3. **索引**：`__table_args__` 里的 `Index` 会被生成，但**列顺序**和 `op.create_index` 手写的可能不同（`["status","id"]` vs `["id","status"]`），影响复合索引能否命中。

结论：**autogenerate 是起点，不是答案**。生成完必须逐行读，尤其 `downgrade()` 它写得常常不能真跑。

#### 第 12 课（7 题）

**12-1　缓存空值** ✅

```python
NULL = "\x00null"          # 用一个不可能与真数据冲突的哨兵值
def get_or_load(key, loader, ttl=300, null_ttl=10):
    v = cache.get(key)
    if v is not None:
        return None if v == NULL else json.loads(v)
    data = loader()
    cache.set(key, NULL if data is None else json.dumps(data),
              ex=null_ttl if data is None else ttl)
    return data
```

`null_ttl` 必须比正常 TTL 短一个数量级。验收：50 个不存在的 key 各查两轮，回源次数从 100 降到 50（第二轮全命中哨兵值）。如果两轮都是 100，说明哨兵值被判成了"没有缓存"——这是 `None` 与"没取到"混淆的经典错误，所以要用独立哨兵而不是 `None`。

**12-2　TTL 抖动** ✅

```python
import random
def jitter_ttl(base: int, pct: float = 0.1) -> int:
    return int(base * (1 - pct + 2 * pct * random.random()))
```

抖动要作用在**写入时**的 TTL 上，不是读取时。验收：50 个同时写入的 key，`EXPIRETIME` 应散在 ±10% 的区间内。base=60s 时是 54~66s，也就是 12 秒宽，同一秒最多撞上约 4~5 个；不抖动时 50 个全在同一秒，必雪崩。

**12-3　版本号回填（Lua 比较再写）** ✅

```lua
-- KEYS[1]=cache key  ARGV[1]=期望旧版本  ARGV[2]=新数据  ARGV[3]=新版本
local cur = redis.call('HGET', KEYS[1], 'v')
if cur == ARGV[1] then
  redis.call('HSET', KEYS[1], 'v', ARGV[3], 'data', ARGV[2])
  return 1
end
return 0
```

关键在于"比较版本"和"写入"必须在同一个 Lua 脚本里，分两步就还是会脏。验收：把 `consistency.py` 的 A/B 两种写序各跑 1000 次，脏读必须为 0（当前实现是 A、B 都脏）。

**12-4　真实 Redis 重跑限流**（本机无 redis-server，未实测）

**先说结论**：固定窗口在 0.99s/1.01s 各 5 个请求时放行 10，这是**算法性质**，与 RTT 无关，装了真 Redis 也一样。RTT 改变的是**总耗时**，不是放行数量。

拆开看：

| 部分 | fakeredis（本机） | 真实 Redis 局域网 | 跨机房 |
| --- | --- | --- | --- |
| 单条命令 RTT | ~0.1 ms | 0.3~1 ms | 10~50 ms |
| 固定窗口（1~2 条命令） | 不受影响 | 略慢 | 单请求多 10~50ms |
| 滑动窗口（ZSET，3~4 条） | 不受影响 | 慢 3~4 倍 RTT | 明显拖慢 |
| 令牌桶（Lua，1 次 `eval`） | 不受影响 | 1 RTT | 1 RTT，**唯一可接受** |

**这题的真正收获是第 4 行**：限流必须用 Lua 合并成一次往返。如果你写 `GET` 再 `SET`，跨机房时单个请求要吃 2 个 RTT，还留了竞态窗口（第 12 课坑 #70）。

**12-5　`soft_time_limit` 与 `acks_late` 的重投**（未实测，需真 broker）

```python
@app.task(bind=True, acks_late=True, soft_time_limit=5, max_retries=0)
def charge(self, order_id, idem_key):
    if not cache.set(f"idem:{idem_key}", "1", nx=True, ex=3600):
        return "duplicate"          # 幂等闸门必须在**第一行**
    ...
```

**结论**：`soft_time_limit` 到点抛 `SoftTimeLimitExceeded`，worker 进程被中断；因为 `acks_late=True` 还没 ack，broker 会把消息**重投**给另一个 worker → 同一任务执行两次。所以 `acks_late` 和"幂等键"必须成对出现，单独开 `acks_late` 是在制造重复扣款。

验收标准（在真 broker 上做）：任务 sleep 10s、`soft_time_limit=5`，观察同一 `order_id` 被处理 2 次，但幂等键让第二次直接返回 `duplicate`，**实际业务动作只发生 1 次**。

**12-6　手写带 ack 的最小队列** ✅

```python
def produce(job):  redis.lpush("q:jobs", json.dumps(job))
def worker():
    while True:
        raw = redis.brpoplpush("q:jobs", "q:processing", timeout=5)   # 原子：取出并备份
        if raw is None: continue
        job = json.loads(raw)
        try:
            handle(job)
            redis.lrem("q:processing", 1, raw)      # 成功才删，等于 ack
        except Exception:
            redis.lrem("q:processing", 1, raw)
            redis.lpush("q:jobs", raw)               # 失败重投
```

`BRPOPLPUSH` 是这里的要点：取和备份必须原子，否则进程在两者之间崩掉，任务就凭空消失了。

相比 Celery 少了哪些保证，逐条列：

| Celery 有 | 手写版要自己补 |
| --- | --- |
| 重试策略 + 退避 | 自己算 `retry_count` |
| 结果后端 / `AsyncResult` | 没有，得自己存 |
| 定时任务（beat） | 没有 |
| 并发池（prefork/gevent） | 只有单进程循环 |
| 限流（rate_limit） | 没有 |
| 序列化协议与版本兼容 | 自己定 JSON schema |
| 路由到不同队列 | 自己拼 key |
| Flower / 事件流 | 没有 |

核心保证（至少一次投递）要自己实现：`q:processing` 里超过 N 分钟没被 ack 的，由看门狗线程搬回 `q:jobs`。这一步不做，进程一崩那些任务就永远躺在 processing 里。

**12-7　`GET /tasks` 加缓存 + 写时失效** ✅

```python
def list_tasks(viewer, limit, offset):
    key = f"tasks:{viewer}:{limit}:{offset}"
    if (cached := cache.get(key)) is not None:
        return json.loads(cached)
    rows = repo.list(viewer, limit, offset)        # 这一行走 SQL
    cache.set(key, json.dumps([asdict(r) for r in rows]), ex=30)
    return rows

# 写路径：任何改动都让这个 viewer 的列表失效
def invalidate(viewer):
    for k in cache.scan_iter(f"tasks:{viewer}:*"):
        cache.delete(k)
```

验收就用第 11 课的 `count_sql` 钩子：

```
第一次 GET /tasks → 1 条 SQL
第二次 GET /tasks → 0 条 SQL   ← 达标
POST 之后再 GET   → 1 条 SQL   ← 失效生效
```

如果第二次还是 1，八成是 `json.loads(None)` 抛了异常被外层吞掉，或者 key 里混进了每次不同的东西（比如把 `datetime.now()` 拼进 key）。**这类 bug 的典型症状是"缓存加了但命中率 0%"，而日志一片安静。**

#### 第 13 课（10 题）

**13-1　dictConfig + 手动 addHandler 的重复次数** ✅

```python
import logging.config
logging.config.dictConfig({
    "version": 1,
    "handlers": {"c": {"class": "logging.StreamHandler"},
                 "f": {"class": "logging.FileHandler", "filename": "app.log"}},
    "root": {"handlers": ["c", "f"], "level": "INFO"},
})
logging.getLogger().addHandler(logging.StreamHandler())   # 又来一个
```

结果是**每条日志 3 次**：`c` 一次、`f` 一次、手加的 StreamHandler 一次。`dictConfig` 不会"清空并重设"，它是在现有基础上配。

验收：`len(logging.getLogger().handlers) == 3`，且同一条 message 在 stderr 出现 2 次、文件 1 次。真要重配，用 `dictConfig(..., force=True)`（3.8+），它才会先清空已有 handler。

**13-2　p50 / p99，为什么日志更该看 p99** ✅

```python
def bench(fn, repeat=200):
    ts = []
    for _ in range(repeat):
        t0 = time.perf_counter(); fn(); ts.append(time.perf_counter() - t0)
    ts.sort()
    q = lambda p: ts[min(int(len(ts) * p), len(ts) - 1)]
    return q(0.50), q(0.99), ts[-1]
```

日志耗时的分布是**长尾**的：大部分时候很快（内存 buffer），偶尔撞上 GC、磁盘抖动、handler 锁竞争，慢 10~100 倍。

- p50 回答"通常多快"——对容量规划有用
- **p99 回答"最差的 1% 有多差"**——这才是 SLA 和"会不会拖慢请求"的答案

如果一条请求打了 20 条日志，那么"这条请求遇到最慢那条日志"的概率是 1-(0.99)^20 ≈ 18%。**单条日志的 p99 会被放大 20 倍概率作用到请求上**，这就是为什么日志的 p99 比 p50 重要一个量级。

**13-3　N_REQ = 10 / 100 / 1000 时的正确率** ✅

实测规律：**正确数恒为 1，与 N 无关**，所以正确率 ≈ `1/N`。

```
N=10    → 1/10   约 10%
N=100   → 1/100  1%
N=1000  → 1/1000 0.1%
```

为什么不是固定值：所有协程共享同一个 `threading.local`，只有"最后一个 set 且之后没有人再 set"的那个协程能读回自己的值；其余全部读到别人的。极端情况可能连那 1 个都不对（如果它 set 之后又被别人覆盖、且它在覆盖后读取）——所以严格说是"≤1"。

**检验方法**：不要去断言"正确率等于 1/N"，那是把偶然当规律。应该断言 **`正确数 <= 1`**，这个才是机制决定的。

**13-4　request_id + user_id 双字段** ✅

```python
REQ_ID = contextvars.ContextVar("req_id", default="-")
USER_ID = contextvars.ContextVar("user_id", default="-")

class CtxFilter(logging.Filter):
    def filter(self, record):
        record.req_id = REQ_ID.get()
        record.user_id = USER_ID.get()
        return True

@app.middleware("http")
async def ctx_mw(request, call_next):
    t1 = REQ_ID.set(request.headers.get("x-request-id") or uuid.uuid4().hex[:12])
    t2 = USER_ID.set(request.headers.get("x-user-id") or "-")
    try:
        return await call_next(request)
    finally:
        USER_ID.reset(t2)      # 注意顺序：后 set 的先 reset
        REQ_ID.reset(t1)
```

**reset 必须逆序**。如果你先 reset `REQ_ID` 再 reset `USER_ID`，在多层嵌套时会把外层的 `USER_ID` 恢复成内层的值——`ContextVar.reset` 是按 token 精确回滚的，顺序错了 token 指向的层就错位了。验收：嵌套两层中间件，退出内层后外层的两个字段都必须完好。

**13-5　并行 span** ✅

```python
async def handle():
    with tracer.span("root"):
        await asyncio.gather(work_a(), work_b())   # 各 10ms

async def work_a():
    with tracer.span("a"): await asyncio.sleep(0.010)

async def work_b():
    with tracer.span("b"): await asyncio.sleep(0.010)
```

预期数字：`根 ≈ 10~12ms`，`子 a ≈ 10ms`，`子 b ≈ 10ms`，**子之和 20ms > 根 10ms**。

这跟串行时的规律**正好相反**：串行时子之和应该 ≤ 根（差额是没打点的部分）；并行时子之和 > 根是正常的。所以验收要分两种断言：

- 串行代码：`root >= sum(children)`，差额是 overhead
- 并行代码：`root < sum(children)`，且 `root ≈ max(children)`

如果并行代码里出现了 `root >= sum(children)`，说明你的 `gather` 其实没并行（比如里面用了 `time.sleep` 或同步 DB 调用）。**这条断言就是一个"并行到底有没有生效"的探测器。**

**13-6　为什么"版本 01 + 多余段"必须接受** ✅

W3C Trace Context 规范原文（`traceparent` 的 ABNF）明确：`version-format = trace-id "-" parent-id "-" trace-flags [ "-" future-extension ]`，且规定**实现必须只解析已知的 4 段，忽略 `future-extension`**。

三个理由：

1. **前向兼容**：未来版本会在末尾加字段（比如新的采样信息）。如果今天的服务因为"多了一段"就拒收，那么新版本一上线，所有老服务立刻断链——升级窗口期整条链路全黑。
2. **代理会插字段**：网关、service mesh 的 sidecar 可能在转发时追加信息。
3. **拒收的代价不对称**：接受一个多余段，最坏情况是忽略了一点附加信息；拒收，是整条 trace 断掉、排查能力归零。

但反过来：**版本 `ff` 必须拒**（规范把它保留为"非法"标记，用于明确表示"这个 header 无效"）。

**13-7　QueueHandler + 分级丢弃** ✅

```python
class LevelAwareQueueHandler(logging.handlers.QueueHandler):
    def __init__(self, q, max_pending=1000):
        super().__init__(q)
        self.max_pending = max_pending
        self.dropped = 0

    def enqueue(self, record):
        if self.queue.qsize() > self.max_pending and record.levelno < logging.WARNING:
            self.dropped += 1          # 只丢 debug/info
            return
        super().enqueue(record)        # warning 及以上永远进队
```

验收标准（三条都要）：

1. 队列灌满时，ERROR 一条不丢 —— 断言 `写入的 ERROR 数 == 产生的 ERROR 数`
2. 丢弃计数可读 —— `handler.dropped` 应该能被 metrics 采到，不能是静默丢弃
3. 正常负载下 `dropped == 0` —— 否则说明阈值定得太低

注意 `queue.qsize()` 在 `SimpleQueue` 上没有，得用 `queue.Queue`。以及"丢弃"这个动作本身要打一条 WARNING（每 1000 次一次），否则你永远不知道自己在丢日志。

**13-8　脱敏方案的验收测试** ✅

三层断言，缺一层就有盲区：

```python
CASES = {                                  # 1) 必须打码：两种写法 × 5 种字段
    "f-string": lambda lg: lg.info(f"pwd=hunter2 phone=13812345678 id={ID18} tok=abc"),
    "percent":  lambda lg: lg.info("pwd=%s phone=%s id=%s tok=%s", "hunter2", "13812345678", ID18, "abc"),
}
MUST_KEEP = ["password_reset=true", "tokenizer=bert-base", "secret_santa=on"]  # 2) 不能误伤

def test_redaction():
    for style, emit in CASES.items():
        out = capture(emit)
        assert out.strip(), f"{style} 没有输出 —— 检查 addHandler"     # 3) 防空输出
        for secret in ("hunter2", "13812345678", ID18):
            assert secret not in out, f"{style} 泄漏了 {secret}"
    out = capture(lambda lg: lg.info(" ".join(MUST_KEEP)))
    for keep in MUST_KEEP:
        assert keep in out, f"误伤：{keep} 被打码了"
```

**第 3 层断言（防空输出）是最容易漏的**——我在写本课实验时正是漏了 `addHandler`，导致"所有配置都通过了脱敏测试"，因为输出是空字符串。一个测试如果对"什么都没输出"也判通过，它就没在验证任何东西。

**13-9　上游传 16 位 trace_id 会怎样** ✅

`TraceContextTextMapPropagator.extract` 会直接判非法（长度不是 32），`is_valid` 为 False，于是**本服务自己新建一条 trace**——链路就断在这里，而且不会报错。

```python
# 中间件入口先做一次规整
tp = request.headers.get("traceparent", "")
if tp:
    parts = tp.split("-")
    if len(parts) >= 4 and len(parts[1]) == 16 and parts[1] != "0" * 16:
        # 老系统给的 16 位：左补 16 个 0，凑成 32 位
        parts[1] = "0" * 16 + parts[1]
        request.headers.__dict__["_list"] = [
            (k, v) for k, v in request.headers.raw if k.lower() != b"traceparent"
        ] + [(b"traceparent", "-".join(parts).encode())]
```

两条注意：

1. **补零有碰撞风险，但可忽略**：16 位 id 空间是 2^64，补零后全部落在"高 64 位为 0"的子空间里，与随机 32 位的碰撞概率是 2^-64。
2. 更干净的做法是在**网关**做这个兼容转换，而不是每个服务各写一遍——否则每个服务都要处理一遍历史包袱。

**13-10　调日志级别是丢信息，不是优化**（思考题）

日志级别调到 WARNING 之所以"快很多"，是因为**大部分日志压根不生成**：省掉的是格式化、字符串拼接、IO、以及 handler 的锁竞争——不是"日志框架本身变快了"。它本质上是"少干活"，不是"干得更快"。

什么时候这个决定是对的：

- 有**其它观测手段兜底**：指标（QPS/延迟/错误率）+ 追踪（trace）+ 告警。你可以看到"哪里不对"，只是看不到"具体哪条数据不对"
- 是**稳态高 QPS**，且已验证 INFO 日志对排障的边际价值接近 0（比如每请求 20 条 "enter function xxx"）
- 能**临时调回来**：`SIGHUP` 重载配置或一个管理端点，随时能从 WARNING 调到 INFO 抓现场

什么时候是错的：

- 日志是你**唯一的**观测手段 → 出事时你什么都看不到，而且事故已经过去了，调级别来不及
- 把"降低日志级别"当成性能优化的**第一步**（而不是先看是不是同步写盘、是不是在循环里打日志）→ 你在用丢失可观测性来掩盖一个架构问题
- 只有在**出问题之后**才想起来该有日志 → 那时现场已经没了

一句话：**降级别是"用未来的可见性换现在的吞吐"，这是一笔要记账的交易，不是免费的优化。**

---

<a id="appb"></a>

## 附录 B　代码索引

所有代码在 `D:\WorkBuddy\spaces\2026_11_27_10-15-24\` 下，13 课合计 **90 个 `.py` 文件、11034 行**（不含讲义本身、`build_html.py` 与生成物）。

| 课 | 路径                       | 类型         | 运行方式                                     | 依赖                           |
| - | ------------------------ | ---------- | ---------------------------------------- | ---------------------------- |
| 1 | `review_l1.py`           | 单文件        | `python review_l1.py`                    | 无                            |
| 2 | `lesson2_functions.py`   | 单文件        | `python lesson2_functions.py`            | 无                            |
| 3 | `lesson3_oop.py`         | 单文件        | `python lesson3_oop.py`                  | 无                            |
| 4 | `lesson4_project/`       | src 布局项目   | `PYTHONPATH=src python -m shop.main`     | pytest / mypy（可选）            |
| 5 | `lesson5_concurrency.py` 等 4 个脚本 | 单文件 ×4     | `python lesson5_concurrency.py`（约 55s）；其余见 5.0 | 无（5.7 需 fastapi / httpx）        |
| 6 | `lesson6_project/`       | 包 + CLI    | `python -m logscan data/access.log -n 3` | 无                            |
| 7 | `lesson7_api/`           | FastAPI 项目 | `uv run uvicorn app.main:app --reload`   | fastapi / uvicorn / pydantic |
| 8 | `lesson8_crawler/`       | 工具集        | 见下方                                      | 无                            |
| 9 | `lesson9_llm/`           | LLM 应用    | `python mechanics.py` / `python rag.py` / `python agent.py` | numpy / tiktoken  |
| 10 | `lesson10_finetune/`    | 微调与部署   | `python sft_lora.py`（约 6 分钟）           | **torch**（CPU 版即可）          |
| 11 | `lesson11_db/`          | 数据层 + 迁移 | `python -m pytest -q` / `python migrate_demo.py` | **sqlalchemy / alembic / aiosqlite** |
| 12 | `lesson12_cache/`       | 缓存 + 队列   | `python stampede.py` / `python queue_celery.py` | **fakeredis / celery / redis** |
| 13 | `lesson13_obs/`         | 日志 + 追踪   | `python ctx_demo.py` / `python app_obs.py` | **structlog / loguru / opentelemetry-sdk** |

**第 12 课的五个实验（都是秒级）：**

```bash
cd lesson12_cache
python cache_layer.py       # 序列化体积 / 冷热 73x / TTL 原子性
python stampede.py          # 50 并发击穿：回源 50 次 vs 1 次
python consistency.py       # 双写交错：两种顺序都能脏
python ratelimit.py         # 固定窗口 2 倍超发
python queue_celery.py      # Celery 重试 / 幂等 / 吞吐
```

**第 13 课的八个实验（全部秒级，最慢的 `async_log.py` 约 1 秒）：**

```bash
cd lesson13_obs
python log_basics.py    # Handler 树 / basicConfig 一次 / f-string 66~76x
python fmt_cost.py      # 文本 vs kv vs JSON 的往返、字节、吞吐
python ctx_demo.py      # threading.local 1/100 vs contextvars 100/100
python mini_trace.py    # 手写 tracer / span 树 / 采样 / 约 3µs per span
python otel_demo.py     # 真 OTel：id 规则 / traceparent 55 字符 / 坏值 / 采样
python async_log.py     # 同步 2.6ms vs 入队 12~28µs（93~217x）
python redact.py        # 脱敏四个时机 / 宽窄规则误伤
python app_obs.py       # 接进 FastAPI：并发不串、跨服务接上（不需要 uvicorn）
```

`app_obs.py` 用的是 `httpx.ASGITransport`，进程内发请求，不占端口、结果可复现。

**第 8 课接真库（需要先起本地站点 `python serve.py`）：**

```bash
cd lesson8_crawler
python serve.py --port 8765 &
python crawler_db.py http://127.0.0.1:8765/ --db out/crawl.db -n 40            # 首轮
python crawler_db.py http://127.0.0.1:8765/ --db out/crawl.db -n 40            # 增量：0 抓取
python crawler_db.py http://127.0.0.1:8765/ --db out/crawl.db --revalidate     # 条件 GET
python bench_db_insert.py                                                     # 写入 1756x
```

**第 11 课的四个实验，每个只跑十几秒：**

```bash
cd lesson11_db
python -m pytest -q            # 22 passed, 1 skipped：同一批断言跑两个仓储
python tx_demo.py             # 事务：7 种写法 → 7 种结果
python n1_demo.py             # N+1：数 SQL 条数 + 数耗时
python migrate_demo.py        # Alembic 升降级 + 迁移与建表的漂移
python async_cost.py          # 2000 条 insert：同步 vs aiosqlite
python detached_demo.py       # 为什么仓储必须返回 dataclass
```

### B.1 第 4 课项目结构

```
lesson4_project/
├── pyproject.toml
├── src/shop/{__init__,models,errors,pricing,main}.py
└── tests/test_pricing.py
```

```bash
cd lesson4_project
PYTHONPATH=src python -m shop.main
PYTHONPATH=src python -m pytest -q      # 需要先 pip install pytest
```

### B.2 第 6 课 logscan

```
lesson6_project/
├── logscan/{__init__,parser,report,cli,__main__}.py
└── data/access.log        # 2000 行含 2 行脏数据
```

```bash
cd lesson6_project
python -m logscan data/access.log -n 3            # 表格
python -m logscan data/access.log -f json         # JSON
python -m logscan data/access.log -f csv          # CSV
python -m logscan data/access.log -v              # 调试日志到 stderr
```

### B.3 第 7 课 FastAPI

```
lesson7_api/
├── app/{main,models,repo,service,schemas,deps}.py
├── app/routers/tasks.py
├── tests/{test_service,test_api}.py
├── pyproject.toml
└── Dockerfile
```

```bash
cd lesson7_api
uv add fastapi "uvicorn[standard]" && uv add --dev pytest httpx
uv run uvicorn app.main:app --reload --port 8000
# http://127.0.0.1:8000/docs
uv run pytest
```

> 业务层不依赖 fastapi，可以单独验证：`PYTHONPATH=. python -c "from app.service import TaskService"`

### B.4 第 8 课 爬虫

```
lesson8_crawler/
├── make_site.py     # 生成测试站点
├── serve.py         # 本地服务（带延迟）
├── crawler.py       # 串行 + 断点续爬
└── crawl_fast.py    # 并发 + 全局限速
```

```bash
cd lesson8_crawler
python make_site.py
python serve.py --port 8765 --delay 0.05          # 终端 A
python crawler.py http://127.0.0.1:8765/ -n 40 -o out/p.csv      # 终端 B
python crawl_fast.py http://127.0.0.1:8765/ -w 8
```

**断点续爬演示：**

```bash
python crawler.py http://127.0.0.1:8765/ -n 8  -o out/p.csv    # 抓 8 页
python crawler.py http://127.0.0.1:8765/ -n 40 -o out/p.csv    # 继续
python crawler.py http://127.0.0.1:8765/ -n 40 -o out/p.csv    # 0 页，瞬间完成
```

**重置**：`--reset` 清空 `out/state.json` 和 `out/products.jsonl`。

---

<a id="appc"></a>

## 附录 C　踩坑清单

按「踩到的概率 × 排查难度」排序。前 10 条必须背下来；31 条以后是第 9～13 课的坑，特点是**大多不报错**，只能靠断言兜住。

| #  | 课 | 坑 | 现象 | 正确做法 |
| -- | - | -------------------------------- | ------------------------------ | ---------------------------------------- |
|  1 | 2 | 默认参数用可变对象 | 跨调用累积数据 | `= None` + 函数内 `[] if x is None` |
|  2 | 1 | 用乘法复制嵌套容器 | `[[0]]*3` 改一个全改 | 列表推导 `[[0] for _ in range(3)]` |
|  3 | 6 | Windows 不写 `encoding="utf-8"` | `UnicodeDecodeError` / 中文乱码 | 所有 `open` 显式指定，或设 `PYTHONUTF8=1` |
|  4 | 4 | 用 `python src/x.py` 运行 | `ModuleNotFoundError` | 项目根用 `python -m pkg.module` |
|  5 | 7 | 在 `async def` 里调阻塞 API | 并发全断，压测超时 | 同步库用 `def` 端点，或 `asyncio.to_thread` |
|  6 | 2 | 循环里创建 lambda | 全部返回最后一个值 | `lambda i=i: i` 或 `functools.partial` |
|  7 | 3 | 定义 `__eq__` 没定义 `__hash__` | 对象不能被 `set()` / 当 dict key | 用 `@dataclass(frozen=True)` 或手写 `__hash__` |
|  8 | 3 | 容器类型的类属性 | 所有实例共享同一个 list | 只在 `__init__` 里赋实例属性 |
|  9 | 1 | `match` 里用变量做值比较 | 静默变成捕获模式 / `SyntaxError` | 条件判断用 `if/elif` |
| 10 | 1 | `case` 顺序错导致不可达 | `SyntaxError: ... unreachable` | 具体模式在前，`_` 在最后 |
| 11 | 2 | 生成器被消费两次 | 第二次得到空结果 | 先 `list()` 落地 |
| 12 | 4 | `except: pass` | 错误永远消失，排障无门 | 至少 `except Exception as e` 并 `raise` 或记日志 |
| 13 | 4 | 包装异常不写 `from` | 根因被埋在噪音里 | `raise NewError(...) from e` |
| 14 | 6 | naive / aware datetime 混用 | `TypeError: can't compare` | 事件时间一律 aware |
| 15 | 6 | 用 `len()` 对齐中文表格 | 列错位 | `unicodedata.east_asian_width` |
| 16 | 6 | 手写 CSV 拼接 | 字段含逗号错列 | `csv` 模块 |
| 17 | 6 | `json.dumps` 没 `ensure_ascii=False` | 中文变 `\u4e2d` | 显式关掉 |
| 18 | 7 | `@app.on_event("startup")` | 弃用警告 | 用 `lifespan` |
| 19 | 7 | `TestClient` 不加 `with` | 首个请求 500 | `with TestClient(app) as c` |
| 20 | 7 | pytest 共享 app 实例 | 用例互相污染 | fixture 每个用例重建 |
| 21 | 7 | `uvicorn --reload --workers` 同用 | 启动失败 | 二选一 |
| 22 | 5 | CPU 密集任务加线程池 | 更慢（争用） | 进程池或 numpy 向量化 |
| 23 | 5 | 多进程传 lambda / 连接对象 | `PicklingError` | 传可 pickle 的纯数据 |
| 24 | 5 | Windows 多进程不写 `if __name__` | 无限递归启动进程 | 必须写 |
| 25 | 5 | `asyncio.run(asyncio.gather(...))` | `ValueError: a coroutine was expected` | 包一层 `async def` |
| 26 | 5 | 忘记 `await` | 协程不执行，仅一条 warning | 开 `ruff` 的 `RUF006` |
| 27 | 8 | `time.time()` 做限速基准 | NTP 校时后限速错乱 | `time.monotonic()` |
| 28 | 8 | 限速写成每线程 sleep | 实际 QPS = 线程数 × 1/delay | 全局 `RateLimiter` |
| 29 | 8 | 状态文件非原子写 | 中断后 JSON 半截，进度全丢 | 写 `.tmp` 再 `Path.replace()` |
| 30 | 8 | 爬虫把「已发现」当「已抓取」 | 续爬只抓 1 页，不报错 | `queue` / `seen` / `data` 三分离 |
| 31 | 9 | 流式响应里 tool_calls 的 arguments 是碎片 | 拼一次就 json 解析失败，或只剩最后一个分片 | 按 index 累积所有分片的 arguments 字符串，流结束后再解析（见 9.8） |
| 32 | 9 | 模型说「已调用工具」就当成工具已执行 | 数据库没变，模型却在编造执行结果 | 控制流必须在你的 Python 里：解析 → 校验 → 自己执行 → 把结果原文回传（见 9.6） |
| 33 | 9 | 429 收到就立刻重试，不读 Retry-After | 越重试越限流，严重时封 key | 先读 Retry-After 头，再做指数退避 + 抖动，设重试上限 |
| 34 | 9 | 流式请求没开 include_usage | 拿不到 token 数，成本算不出来 | stream_options={"include_usage": True}；usage 在最后一帧，且可能为空帧 |
| 35 | 9 | 用训练语料里的句子做评测集 | 命中率 11/11，上线就崩 | 单独留 OOV 集；先怀疑评测污染，再怀疑模型（见 9.7） |
| 36 | 9 | top_p 截断后重标定概率再报覆盖率 | 覆盖率恒为 1，指标失去意义 | 用截断前的原始概率质量算覆盖率 |
| 37 | 9 | 温度调到 0 就以为一定不会重复 | 仍稳定复读同一句 | 贪心解码必然复读；用 frequency/presence penalty 或 stop 序列打断 |
| 38 | 10 | 按 2 字节/参数算显存 | 一跑就 OOM，差 8 倍 | 全参 SFT 按 16 字节/参数算：权重 + 梯度 + Adam 两份动量（见 10.1） |
| 39 | 10 | 只做 loss mask，不做 padding attention mask | 训练 loss 很低，任务准确率 0% | 两个 mask 分开处理，合成一个 bool mask 传进 SDPA（见 10.2） |
| 40 | 10 | LoRA 只冻结被注入的那层 | 显存对不上，优化器状态多一圈 | 先全参数 requires_grad=False，再注入 adapter（见 10.3） |
| 41 | 10 | 扩了词表却没继续训 embedding | LoRA 怎么调都学不会新 token | modules_to_save=["embed_tokens","lm_head"]，或先补语料重训基座 |
| 42 | 10 | 先量化再 merge LoRA | 掉点严重且找不到原因 | merge 到 fp32 后再量化；生产用 GPTQ/AWQ 而非 RTN（见 10.5） |
| 43 | 10 | KV cache 用 cat 动态拼接 | 长序列上带 cache 反而更慢 | 预分配 buffer，按位置写入（见 10.6） |
| 44 | 10 | cache 的 RoPE 位置或因果 mask 写错 | 输出漂移但完全**不报错** | 断言 cached 与 naive 输出逐字一致，作为单测固定下来 |
| 45 | 10 | 用单次 wall time 判断性能 | 结论自己反过来（实测出现过 0.4x 和 3.8x） | 预热 + 多次重复取最小值；报告里写清是乐观上界 |
| 46 | 11 | `SAEnum` 不写 `create_constraint=True` | 2.0 起默认不生成 CHECK，脏枚举值静默入库 | 显式打开；写一条非法值的测试（见 11.1） |
| 47 | 11 | 不写 `values_callable` | 库里存 `"TODO"`，API 返回 `"todo"` | `values_callable=lambda e: [m.value for m in e]` |
| 48 | 11 | 仓储直接返回 ORM 对象 | `DetachedInstanceError`，且 `id` 能读、`title` 读不了 | 在 Session 内 `to_domain()` 转成 dataclass（见 11.2） |
| 49 | 11 | 靠 `expire_on_commit=False` 掩盖分离问题 | 错误消失但没修好，线上随机炸 | 老老实实转 dataclass |
| 50 | 11 | 跨多次 `repo` 调用当一个业务事务 | 中途失败留下半截数据 | 一个业务动作一个 `with sf.begin()`（见 11.3） |
| 51 | 11 | commit 之后才抛异常 | 数据已经落盘，回不去 | 先做会失败的事，最后 commit；异步下游用 outbox |
| 52 | 11 | 以为 `String(200)` 会拦长度 | SQLite 照收 5000 字，换 Postgres 才炸 | 跨库差异靠 CHECK/应用层校验兜 |
| 53 | 11 | 只写 `default=` 不写 `server_default=` | `create_all` 与迁移生成的 schema 不一致，2 列有差异 | 两处都写，CI 断言漂移为 0（见 11.5） |
| 54 | 11 | 生产环境跑 `create_all` 建表 | 加列时全表锁，或干脆不同步 | 生产只 `alembic upgrade`，测试才 `create_all` |
| 55 | 11 | 迁移只能 up 不能 down | 出事故无法回滚 | 每个 revision 都写 `downgrade()`，并真跑一次 |
| 56 | 11 | 本地测出 "lazy 也就慢 6 倍" 就放过 N+1 | 上线后差 100 倍 | 按条数算，按 RTT 折算（见 11.4） |
| 57 | 11 | 以为 `joinedload` 一定比 `selectinload` 快 | 1 条 SQL 反而更慢（笛卡尔积 + `unique()`） | 一对多用 selectin，`joinedload` 留给一对一 |
| 58 | 11 | `TypeDecorator` 里抛 `ValueError` 却按 `ValueError` 抓 | 实际被包成 `StatementError`，没抓到 | `except (ValueError, StatementError)` |
| 59 | 11 | Windows 上把中文写进 `alembic.ini` | `UnicodeDecodeError: 'gbk' codec`，报错指向 configparser 内部 | ini 保持纯 ASCII，注释写进 `env.py` |
| 60 | 12 | `set` 与 `expire` 分两步 | 进程崩在中间 → 永久 key，内存泄漏 | `SET ... EX n` 一条命令 |
| 61 | 12 | 用 `pickle` 存缓存 | 升级 Python 或改类定义后整批反序列化失败 | 跨版本用 JSON，pickle 只限同版本内部 |
| 62 | 12 | 空结果不设 TTL | 数据补上了也读不到（缓存里还是空） | 空值也要 TTL，且比正常值短 |
| 63 | 12 | 缓存永不过期 | 脏值永远修不回来，内存只涨不降 | 一律设 TTL，最长不超过业务容忍度 |
| 64 | 12 | 没有单飞锁 | 热点 key 过期瞬间 50 并发全打数据库 | `SET lock NX EX`，等锁带超时 |
| 65 | 12 | 锁不带 TTL / 不在 finally 释放 | 持锁进程崩了 → 该 key 永久不可写 | TTL + `finally`，两个都要 |
| 66 | 12 | 先删缓存再写库 | 读线程中途回填旧值，脏到 TTL 到期 | 先写库再删缓存；关键数据加版本号 |
| 67 | 12 | 以为加锁会拖慢用户 | 实测墙钟时间不变，慢的会变成数据库 | 保护下游就是保护自己 |
| 68 | 12 | 大量 key 同一 TTL | 整点集体过期 → 雪崩 | TTL 加 ±10% 随机抖动 |
| 69 | 12 | 固定窗口限流 | 边界处放行 2 倍（实测 5 → 10） | 对外配额用滑动窗口/令牌桶 |
| 70 | 12 | 限流用 `GET` 再 `SET` | 并发下两个请求都放行，限流自己成了 bug | Lua 或 `INCR` 原子操作 |
| 71 | 12 | 以为 `max_retries=3` 是总共 3 次 | 实际是 1 + 3 = 4 次 | 按「初始 + 重试」数 |
| 72 | 12 | 在 eager 模式测超限 | 抛的是原异常，`MaxRetriesExceededError` 抓不到 | 两个都捕获，或直接测真实 broker |
| 73 | 12 | 幂等键放在任务结尾 | 先干活再判断，重复执行毫无意义 | 任务开头 `SET NX` 抢占 |
| 74 | 12 | 幂等键用任务 id | 重投时 id 变，幂等失效 | 用业务 id（订单号、消息 id） |
| 75 | 12 | 把 Celery backend 当缓存读 | 语义混乱、TTL 不可控 | 缓存归缓存，任务结果归任务结果 |
| 76 | 13 | `basicConfig` 之后又调一次 | 第二次的 format 静默失效 | 只在入口配置一次，或用 `dictConfig(force=True)` |
| 77 | 13 | 自建 handler + `basicConfig` | 每条日志打两遍 | 只在一处配置，业务代码只 `getLogger` |
| 78 | 13 | 子 logger 有 handler 且 `propagate=True` | 重复输出 | 只在 root 挂 handler |
| 79 | 13 | `redirect_stderr` 抓日志 | 一条也抓不到 | handler 构造时已绑死 stream，要改 `handler.stream` |
| 80 | 13 | 用 f-string 打日志 | 被过滤时仍付 5.2µs/条（66~76x） | 用 `%s` 惰性参数 |
| 81 | 13 | `key=value` 文本日志 | message 含 `=` 就解析错（实测错 1 个字段） | 用 JSON，别靠正则切 |
| 82 | 13 | 用 `threading.local` 存 trace_id | 并发下串号（实测正确 1/100） | `contextvars.ContextVar` |
| 83 | 13 | `contextvars` 进线程池 | 下游 trace_id 全是 `-` | `copy_context().run()` 显式带入 |
| 84 | 13 | span `__exit__` 里 `set(None)` | 兄弟 span 的 parent 全丢 | 用 `set()` 返回的 token + `reset()` |
| 85 | 13 | 反复 `set_tracer_provider` | 第二个 exporter 永远收到 0 个 span | 用 `provider.get_tracer()`，别碰全局 |
| 86 | 13 | 无条件信任 `traceparent` | 所有请求被塞进同一个 trace，采样失效 | `extract` 后判 `is_valid`，全 0 / `ff` 必须拒 |
| 87 | 13 | 采样率 0 以为没有开销 | span 照样创建、计时 | 头采样省不掉这部分，高 QPS 用尾部采样 |
| 88 | 13 | 同步写日志到慢设备 | 请求延迟 +2.65ms/条 | `QueueHandler` + `QueueListener`（入队 11.9µs） |
| 89 | 13 | 有界队列不设策略 | 静默丢日志（实测丢 480/500） | 明确「丢 / 阻塞 / 降级」，且丢弃计数要可观测 |
| 90 | 13 | 脱敏放在 Filter 里 | `%s` 写法下明文照样落地 | 放 Formatter 或 structlog processor |
| 91 | 13 | 脱敏正则放宽一点 | `password_reset` / `tokenizer` 被打码 | 字段名白名单 + 值格式校验 |

---

<a id="appd"></a>

## 附录 D　继续学习路线

十三课从语言基础一路走到"能上线"的最后一块：1～3 是语言本体，4～6 是工程、并发与标准库，7～8 是后端与脚本，9～10 是对外调模型与把模型拿回自己手里，11～13 是把这些东西真跑在生产上的三块（数据、缓存与队列、可观测性）。往下走按"能立刻用上"排序：

### D.1 数据层（第 11 课已完成，以下是延伸）

第 11 课已经走完同步路线（同步 `Session` + Alembic），剩下的延伸是：

- **换 Postgres**：`asyncpg` + `AsyncSession`，只在数据库在另一台机器上时才值得（第 11 课实测：SQLite 上 async 反而慢 1.09x）
- 连接池调参与 `pool_pre_ping`
- 读副本与读写分离的路由
- 大表迁移的在线策略（加列要锁表，`NOT NULL` 要分批回填）

### D.2 缓存与队列（第 12 课已完成）

第 12 课覆盖了缓存三病、双写一致性、三种限流、Celery 重试与幂等。延伸方向：

- **真实 Redis**：集群/哨兵、持久化（RDB/AOF）、`redis-cli --bigkeys` 排查大 key
- 多级缓存（本地 LRU + Redis），以及两级之间的一致性
- 布隆过滤器（防穿透）、`Redis Streams` 做轻量队列
- 任务可观测性：Flower、`task_events`、失败率与积压告警

### D.3 测试与质量体系

`pytest` 进阶：fixture 作用域、`conftest.py` 分层、`factory_boy` 造数据、`respx` mock HTTP、`pytest-cov` 覆盖率门槛、`hypothesis` 属性测试。

### D.4 可观测性（第 13 课已完成，以下是延伸）

Docker 多阶段构建、nginx 反代、HTTPS（Caddy 自动证书）、`structlog` 结构化日志、Prometheus 指标、`sentry-sdk` 错误上报、健康检查与优雅关闭。

第 13 课覆盖了日志（结构化、trace_id 贯穿、异步、脱敏）与追踪（span 树、采样、W3C 传播），
并且接进了 FastAPI。真正上线还差的部分，都在「后端」这一侧，本机没有环境所以未实测：

- **上报通道**：`BatchSpanProcessor` + `OTLPSpanExporter` 指向 collector；日志走 filebeat / fluent-bit / OTel Collector 的 filelog receiver
- **存储与查询**：Tempo / Jaeger（trace）、Loki / ELK（log）。关键是**用同一个 trace_id 能双向跳转**——这是选型的第一标准，不是功能多少
- **采样策略**：头部采样在低 QPS 时够用；QPS 上万后要尾部采样（按 trace 全貌决定，比如"有错误的全部保留、慢的全部保留"）
- **日志成本**：日志通常是可观测性三件套里最贵的（字节最多）。索引字段和正文要分开存，正文压缩后归档
- **告警**：指标告警（SLO burn rate）为主，日志只用来"定位"不用来"发现"

### D.5 如果想深入语言本身

- **描述符协议**（`__get__` / `__set__`）：`@property`、`classmethod`、SQLAlchemy 列定义全靠它
- **元类与 `__init_subclass__`**：框架作者的工具，业务代码基本不用
- **`contextvars`**：异步环境下的"线程局部变量"，trace id 传递的标准做法
- **`typing` 进阶**：`ParamSpec`、`TypeVarTuple`、`Self`、`overload`
- **CPython 内部**：字节码、引用计数、GC 分代——理解了才知道为什么某些写法慢

### D.6 书与源码

| 资源                        | 用途                                    |
| ------------------------- | ------------------------------------- |
| 《Fluent Python》(2nd)      | 最值得读的 Python 书，讲"为什么这样设计"             |
| 《Python Cookbook》(3rd)    | 按问题查的工具书                              |
| `cpython/Lib/` 标准库源码      | 比任何教程都准，`collections`、`asyncio` 尤其值得读 |
| `fastapi` / `pydantic` 源码 | 学现代 Python 库的设计（类型驱动）                 |

---

<a id="appe"></a>

## 附录 E　写给 Kotlin 开发者的完整对照

第 1 课的 0.1 只对照了语法。真正会卡住你的是**同一件事在两边的心智模型不一样**：协程不是 suspend，Sequence 不是生成器，DI 容器不存在。下面六张表按"你会主动去找"的顺序排。

### E.1 并发原语

| Kotlin | Python | 关键差异 |
| --- | --- | --- |
| `Thread { }` | `threading.Thread(target=fn)` | 两边线程异常都不会自动冒泡；Python 线程受 GIL 限制 |
| `runBlocking { }` | `asyncio.run(main())` | Kotlin 可嵌套，Python **不能**在已有事件循环里再 `run` |
| `suspend fun f()` | `async def f()` | Python 协程函数**调用后不执行**，只是造了个协程对象 |
| `launch { }` | `asyncio.create_task(coro)` | 必须持有返回值，否则任务可能被 GC 回收 |
| `async { }.await()` | `asyncio.create_task(coro)` 再 `await` | 两者都要显式等待才拿结果 |
| `coroutineScope { }` | `asyncio.gather(...)` | `gather` 默认一个异常就抛出，需要 `return_exceptions=True` |
| `supervisorScope { }` | `asyncio.TaskGroup` | TaskGroup 是**一个失败全部取消**，与 supervisor 语义相反 |
| `Flow<T>` | async generator | Python 没有背压与操作符，`.map`/`.buffer` 全要手写 |
| `Channel<T>` | `asyncio.Queue` | Queue 没有 close 语义，靠哨兵值结束 |
| `Mutex.withLock { }` | `async with asyncio.Lock():` | 必须 `async with`，忘记 async 会静默死锁 |
| `Semaphore(n)` | `asyncio.Semaphore(n)` | 用法基本一致 |
| `Dispatchers.IO` | `asyncio.to_thread(fn)` | Python 没有调度器概念，线程池要自己建 |
| `withTimeout(1000) { }` | `async with asyncio.timeout(1.0):` | 3.11+；旧版用 `wait_for` |

**最容易搬错的一条**：漏写 `await`。Kotlin 里 `async { }` 不加 `.await()` 也会执行（只是不取结果），Python 里漏 `await` 是**协程根本没跑**，只留一条 `RuntimeWarning: coroutine was never awaited`。编译器不拦你，必须靠 `ruff` 的 `RUF006` 或单测兜住。

### E.2 集合与惰性求值

| Kotlin | Python | 备注 |
| --- | --- | --- |
| `listOf(1,2)` / `mutableListOf()` | `[1, 2]` | Python 的 list 一律可变 |
| `xs.map { it * 2 }` | `[x * 2 for x in xs]` | 推导比 `list(map(...))` 快，也更易读 |
| `xs.filter { it > 0 }` | `[x for x in xs if x > 0]` | — |
| `xs.asSequence().map{}.take(3)` | `itertools.islice(...)` 或生成器表达式 | 惰性求值要自己接 |
| `xs.groupBy { it.k }` | `defaultdict(list)` | `itertools.groupby` **要求先按同一 key 排序** |
| `xs.associateBy { it.id }` | `{x.id: x for x in xs}` | 重复 key 后者覆盖 |
| `xs.fold(0) { a, b -> a + b }` | `functools.reduce` 或手写 for | 多数场景手写循环更好读 |
| `xs.sortedBy { it.age }` | `sorted(xs, key=lambda u: u.age)` | `sorted` 返回新列表，`.sort()` 原地改 |
| `a.zip(b)` | `zip(a, b, strict=True)` | 加 `strict` 才能发现长度不等，默认静默截断 |
| `xs.distinct()` | `dict.fromkeys(xs)` | 保序去重，比 `set` 多一步 |
| `xs.chunked(3)` | `itertools.batched(xs, 3)` | 3.12+；旧版手写切片 |
| `xs.firstOrNull { p }` | `next((x for x in xs if p(x)), None)` | 默认值就是第二个参数 |
| `xs.sumOf { it.price }` | `sum(u.price for u in xs)` | 生成器表达式，不用先建 list |

**最容易搬错的一条**：把 `Sequence` 当生成器用。`Sequence` 可以反复遍历（只要创建它的是集合），生成器**只能消费一次**，第二次得到空。另一个：`map`/`filter` 返回的是迭代器，`print` 一次就空了，要落地必须 `list()`。

### E.3 依赖注入

| Kotlin / Spring | Python | 备注 |
| --- | --- | --- |
| `@Autowired` 构造注入 | 构造函数参数，显式传 | 没有容器帮你装配 |
| `@Component` | 无对应物 | 靠分层 + 命名约定 |
| `@Configuration` | 返回对象的普通函数 | 工厂函数就是配置 |
| `@Bean` | 同上 | — |
| Koin `single { }` | 模块级实例 / `functools.cache` | 进程内唯一 |
| Koin `factory { }` | 每次调用新建 | — |
| `@RequestScope` | FastAPI `Depends` | 每请求执行一次，同请求内缓存 |
| 接口 + 实现类 | `Protocol` + 鸭子类型 | 测试时直接传假对象，不用 mock 框架 |
| `@Qualifier` | `Annotated[X, Depends(get_a)]` | 靠不同的工厂函数区分 |
| `@Primary` | 在工厂函数里做选择 | 没有注解优先级 |

**最容易搬错的一条**：以为 `Depends` 是 IoC 容器。它只解析**端点函数的参数**，不会去构造你的 service 层；`TaskService(repo)` 里的 `repo` 仍然要你自己传。要"全自动装配"就得引入 `dependency-injector` 之类，多数项目不值得。

### E.4 构建与依赖

| Gradle | Python | 备注 |
| --- | --- | --- |
| `build.gradle.kts` | `pyproject.toml` | 一个文件管元数据 + 依赖 + 工具配置 |
| `dependencies { implementation(...) }` | `[project] dependencies = [...]` | 没有编译期，装的是源码 |
| `testImplementation` | `[dependency-groups] test` | PEP 735，比 `optional-dependencies` 清楚 |
| `./gradlew build` | `uv build` | 产物是 wheel / sdist |
| `./gradlew test` | `pytest` | — |
| `gradle wrapper` + `gradle.lockfile` | `uv.lock` | **必须提交锁文件** |
| `plugins { }` | `[project.scripts]` / entry points | CLI 入口在这里声明 |
| `sourceSets` | src layout（约定，非强制） | 见第 4 课 |
| `publishToMavenLocal` | `uv publish` / `twine` | — |
| 多模块工程 | 单包 + 可选 workspace | Python 的多包要靠 monorepo 工具 |

**最容易搬错的一条**：以为依赖是"项目级"的。Python 的依赖装进**解释器环境**，两个项目要同一库的不同版本就必须各自 venv。所以"进项目先激活 venv"不是习惯问题，是硬约束。另外没有编译期，`import` 错了要到运行时才炸，`mypy` + `ruff` 承担了 Kotlin 编译器的一半职责。

### E.5 测试

| JUnit / Mockito | pytest | 备注 |
| --- | --- | --- |
| `@Test fun x()` | `def test_x():` | 靠命名发现，不用注解 |
| `assertEquals(a, b)` | `assert a == b` | 失败时会打印两边实际值 |
| `assertThrows<T> { }` | `with pytest.raises(T, match="..."):` | `match` 是正则 |
| `@BeforeEach` | `@pytest.fixture`（function 作用域） | 靠**参数名**注入 |
| `@BeforeAll` | `@pytest.fixture(scope="session")` | 作用域：function/class/module/package/session |
| `@ParameterizedTest` | `@pytest.mark.parametrize` | 参数化用例名可读性更好 |
| Mockito `mock<T>()` | `unittest.mock.Mock()` | 或用 `monkeypatch` 替换函数 |
| `@SpringBootTest` | `with TestClient(app) as c:` | 不加 `with` 首个请求会 500（附录 C #19） |
| JaCoCo 覆盖率 | `pytest --cov=pkg` | 需要 pytest-cov |
| AssertJ 流式断言 | 原生 `assert` | pytest 会重写 assert，无需断言库 |

**最容易搬错的一条**：把 fixture 当成"按类型注入"。pytest 认的是**名字**：`def test_x(repo, clock)` 会去找名为 `repo`、`clock` 的 fixture，类型注解只是给 mypy 看的。这也意味着重名 fixture 会静默覆盖，`conftest.py` 分层要小心。

### E.6 可见性与包结构

| Kotlin | Python | 备注 |
| --- | --- | --- |
| `private class Foo` | `_Foo` / `__all__` 排除 | 纯约定，解释器不拦 |
| `internal` | 无对应物 | 靠包边界 + 代码评审 |
| `package a.b` | 目录 `a/b/` + `__init__.py` | 目录即包，没有 package 声明 |
| `import a.b.C` | `from a.b import C` | 两种写法语义不同，见第 4 课 |
| `object Foo { }` | 模块级函数 / 变量 | 单例就是模块本身 |
| `companion object` | 模块级 + `@classmethod` | — |
| `const val X = 1` | `X = 1`（模块级，全大写） | 没有 const，靠命名表达 |
| `typealias Id = Long` | `Id = int` / `TypeAlias` | 3.10+ 有 `TypeAlias` |
| `sealed class` | `Enum` / 联合类型 + `match` | 穷尽性检查靠 mypy |
| `value class UserId(val v: Long)` | `NewType("UserId", int)` | 运行时零开销的标记类型 |
| `Foo::class` | `type(x)` / `x.__class__` | 可拿到 `__name__` |
| `is Foo` | `isinstance(x, Foo)` | — |
| `as? Foo` | `x if isinstance(x, Foo) else None` | 无安全转换语法 |

**最容易搬错的一条**：把 `__x` 当 private。它只做**名称改写**（`_ClassName__x`），目的是避免子类冲突，不是访问控制，外部仍能访问。真需要"别从外面碰"，用 `_x` 加一句 docstring 说明，并在 `__all__` 里排除。

---

<a id="appf"></a>

## 附录 F　常用内置库：按场景查，按用法抄

标准库有 200+ 个模块，背下来没有意义。这一章按**你要干的事**分组：每组先给一张"选哪个"的索引表，再把其中最常用的几个展开成**多个可运行示例**——每个示例都对应一个你迟早会遇到的场景，代码下面的输出是在 Python 3.13 上真跑出来的。

> 本章所有代码块都在本机实跑过，输出照抄。凡是"跑不通"的地方我都留着没改，因为它本身就是结论。

### F.1 迭代与函数：最容易赚到时间的一组

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `itertools.chain` | 把多个可迭代对象接成一条 | `list(chain([1,2],[3]))` | 不会去重，也不会排序 |
| `itertools.groupby` | 相邻元素分组 | `[(k, len(list(g))) for k,g in groupby(s)]` | **只合并相邻的**，要全局分组先 `sorted` |
| `itertools.batched` | 按批切分（3.12+） | `list(batched(range(5), 2))` | 最后一批可能不满；3.12 之前要自己写 |
| `itertools.islice` | 取前 N 个，不整体加载 | `list(islice(count(), 3))` | 取完就丢，不能回退 |
| `itertools.tee` | 把一个迭代器复制成 N 份 | `a, b = tee(it, 2)` | 内部缓冲会吃内存，量大别用 |
| `functools.cache` | 无限缓存（3.9+） | `@cache def f(n): ...` | 参数必须可哈希；**永不淘汰**，长跑要 `lru_cache(maxsize=)` |
| `functools.lru_cache` | 有界缓存 | `@lru_cache(maxsize=128)` | 缓存的是参数元组，`list` 参数直接报错 |
| `functools.partial` | 冻结部分参数 | `partial(int, base=2)` | **没有 `__name__`**，日志里想打函数名得自己包一层 |
| `functools.reduce` | 累积 | `reduce(mul, [1,2,3])` | 空序列不传 initial 会抛 `TypeError` |
| `functools.singledispatch` | 按第一个参数类型分派 | `@f.register def _(x: int)` | 只分派第一个参数，多分派要 `singledispatchmethod` |
| `operator.itemgetter` | 取字段/下标做 key | `sorted(rows, key=itemgetter(1))` | 比 `lambda` 快，但只取值不做计算 |

#### F.1.1 `groupby`：不排序就是错的

场景：日志按级别归组，统计每级有多少条。这是 `groupby` 最典型的用法，也是它最容易翻车的地方。

```python
import itertools, operator

logs = [("WARN", "disk"), ("INFO", "boot"), ("WARN", "cpu"), ("ERROR", "oom")]

# 错：直接 groupby，只合并"相邻"的同类
wrong = [(k, [r[1] for r in g]) for k, g in itertools.groupby(logs, key=operator.itemgetter(0))]

# 对：先按同一个 key 排序
right = [(k, [r[1] for r in g])
         for k, g in itertools.groupby(sorted(logs), key=operator.itemgetter(0))]
```

```
wrong -> [('WARN', ['disk']), ('INFO', ['boot']), ('WARN', ['cpu']), ('ERROR', ['oom'])]
right -> [('ERROR', ['oom']), ('INFO', ['boot']), ('WARN', ['cpu', 'disk'])]
```

`WARN` 在 `wrong` 里被切成 **2 段**。这就是 `groupby` 的全部陷阱：它不排序、不建索引，只是"扫到相邻相同就攒一堆"。数据来自数据库时尤其危险——`ORDER BY` 一漏，分组结果就是错的，而且不报错。

还有第二个坑：`g` 是迭代器，**一旦被外层消费就无法重来**。`[(k, list(g)) for k, g in ...]` 是对的（推导式里立刻吃掉），但如果你先 `rows = list(groupby(...))` 再遍历，第二层全是空的。

#### F.1.2 `batched`：分批调外部接口

场景：批量查询接口一次最多接受 100 个 id，你手上有 250 个。

```python
import itertools

calls = []

def bulk_api(ids: tuple[int, ...]) -> dict[int, int]:
    calls.append(len(ids))
    return {i: i * 10 for i in ids}

merged = {}
for chunk in itertools.batched(range(250), 100):
    merged.update(bulk_api(chunk))

print(calls, len(merged))
```

```
[100, 100, 50] 250
```

三个要点：最后一批只有 50 个，**批量接口必须能接受不满的批**；`batched` 是 3.12 才有的，之前要写 `zip(*[iter(x)]*n)` 那一套；空输入不产生任何批次，不要在循环外假设"至少跑一次"。

#### F.1.3 `lru_cache`：两个硬限制

场景：把用户资料查库的结果缓存住。

```python
import functools

@functools.lru_cache(maxsize=128)
def load_user(uid: int) -> str:
    return f"user-{uid}"

load_user(1); load_user(1)
print(load_user.cache_info())

@functools.lru_cache(maxsize=128)
def bad(ids: list[int]) -> int:
    return sum(ids)

try:
    bad([1, 2])
except TypeError as e:
    print("TypeError:", e)
```

```
CacheInfo(hits=1, misses=1, maxsize=128, currsize=1)
TypeError: unhashable type: 'list'
```

限制一：**参数必须可哈希**。`list`、`dict`、`set` 直接报错，要传 `tuple` 或自己拼 key。

限制二：`@cache`（等于 `maxsize=None`）**永不淘汰**。实测灌 1000 个不同参数后 `currsize=1000`——在一个跑几周的 worker 里，这就是内存泄漏，而且不会有任何报错。默认用 `lru_cache(maxsize=...)`，只有在参数空间确定有限时才用 `cache`。

还有第三个隐含限制：缓存键是**参数的值**，不是调用者。`load_user(uid=1)` 和 `load_user(1)` 在 `lru_cache` 下是**两个不同的键**（实测 `cache_info()` 会显示 misses=2）。混用位置参数和关键字参数会让命中率减半。

#### F.1.4 `partial` + `singledispatch`：两个"少写 if"的工具

```python
import datetime as dt, functools

hex2 = functools.partial(int, base=16)
print(hex2("ff"))

try:
    hex2.__name__
except AttributeError as e:
    print("AttributeError:", e)
print("真正的函数名:", hex2.func.__name__)
```

```
255
AttributeError: 'functools.partial' object has no attribute '__name__'
真正的函数名: int
```

这一条我原来写错了（旧版讲义说"`__name__` 是 `partial`"），实测是**根本没有这个属性**。所以 `partial` 用在被装饰、被日志记录的位置时，日志会直接抛 `AttributeError`。修法是外面再包一层 `functools.wraps`。

`singledispatch` 解决的是另一类问题——按类型分派，避免写成一条 `isinstance` 长链：

```python
import datetime as dt, functools

@functools.singledispatch
def to_json(o) -> str:
    raise TypeError(f"不支持 {type(o).__name__}")

@to_json.register
def _(o: dt.datetime) -> str:
    return o.isoformat()

@to_json.register
def _(o: dt.date) -> str:
    return o.strftime("%Y-%m-%d")

print(to_json(dt.datetime(2026, 12, 10, 9, 30)))
print(to_json(dt.date(2026, 12, 10)))
print([t.__name__ for t in to_json.registry if t is not object])
```

```
2026-12-10T09:30:00
2026-12-10
['datetime', 'date']
```

注意 `datetime` 是 `date` 的子类，但注册表按**精确类型 + 继承链**找最近的实现，所以 `datetime` 会走自己的版本，不会掉进 `date` 分支。这条继承顺序是从 MRO 算的，不用你手动排。

#### F.1.5 `itemgetter`：只取值、不计算时用它

```python
import operator

rows = [("b", 2, "x"), ("a", 2, "y"), ("a", 1, "z")]
print(sorted(rows, key=lambda r: (r[0], -r[1])))   # 多键、其中一列要降序
print(sorted(rows, key=operator.itemgetter(1)))     # 单列
```

```
[('a', 1, 'z'), ('a', 2, 'y'), ('b', 2, 'x')]
[('a', 1, 'z'), ('b', 2, 'x'), ('a', 2, 'y')]
```

20 万行排序实测：`itemgetter` 9ms vs `lambda` 12ms，**快 1.30 倍**。差距不大，但它是免费的——`itemgetter` 是 C 实现，不进 Python 栈。反过来说：需要算负数、拼元组、取属性时，`itemgetter` 表达不了，老老实实用 `lambda` 或 `attrgetter`。

### F.2 集合与数据结构：先把"选哪个"想清楚

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `collections.Counter` | 计数 | `Counter("aab").most_common(1)` | 访问不存在的键返回 0（不报错），会掩盖拼写错误 |
| `collections.defaultdict` | 带默认值的 dict | `defaultdict(list)["x"].append(1)` | **读一下就创建键**，`if d[k]` 会污染数据 |
| `collections.deque` | 两端队列 | `deque(maxlen=3)` | 随机访问 O(n)，不是 list 替代品 |
| `collections.ChainMap` | 多层配置查找 | `ChainMap(cli, env, defaults)` | 写操作只落到第一层 |
| `collections.namedtuple` | 轻量不可变记录 | `Point = namedtuple("Point", "x y")` | 没有默认值/类型检查，复杂点用 `dataclass` |
| `heapq.nlargest` | 取最大 N 个 | `nlargest(2, [3,1,4])` | 全排序再切片是 O(n log n)，这个只有 O(n log k) |
| `bisect.insort` | 有序插入 | `insort(lst, 3)` | 插入仍是 O(n)（要搬元素），适合小列表 |
| `array` | 同类型紧凑数组 | `array("i", [1,2])` | 只能存基本类型，省内存但不更快 |
| `enum.StrEnum` | 字符串枚举（3.11+） | `class S(StrEnum): A="a"` | 能直接和字符串比较，也容易被当字符串用 |
| `dataclasses` | 记录类型 | `@dataclass(frozen=True, slots=True)` | `slots=True` 后不能动态加属性；`frozen` + `eq` 才有 `__hash__` |

#### F.2.1 `Counter`：三个真实用途

```python
import collections

words = "the quick brown fox jumps over the lazy dog the fox".split()
c = collections.Counter(words)
print(c.most_common(3))
print("拼错的键:", c["python"], "（返回 0，不报错）")

old = collections.Counter({"a": 1, "b": 2})
new = collections.Counter({"b": 2, "c": 5})
print("新增:", list((new - old).keys()))
print("消失:", list((old - new).keys()))
print("总数:", c.total())
```

```
[('the', 3), ('fox', 2), ('quick', 1)]
拼错的键: 0 （返回 0，不报错）
新增: ['c']
消失: ['a']
总数: 11
```

`Counter` 的减法不是"数学减法"，是**多出来的部分**：`new - old` 只留正数、去掉 0 和负数。这个语义刚好就是"这次同步新增了哪些 key、消失了哪些 key"，比手写两个 `for` 加 `set` 干净得多。

坑：`c["pythn"]` 返回 0 而不是 `KeyError`。做拼写检查要写成 `c.get("pythn") is None` 或者先 `in` 判断。

#### F.2.2 `defaultdict`：读一下就创建键

```python
import collections

d = collections.defaultdict(list)
d["a"].append(1)
_ = d["ghost"]          # 只是读一下

print(len(d), list(d))

plain = {}
if "ghost" in plain:    # 正确姿势：先判断
    plain["ghost"].append(1)
print(len(plain))
```

```
2 ['a', 'ghost']
0
```

这是 `defaultdict` 唯一的真坑，也是最隐蔽的一个：**`d[k]` 在键不存在时会插入**。任何"先检查再处理"的代码，只要写了 `if d[k]:` 就已经把键建出来了。要读而不建，用 `d.get(k)`。

在缓存、分组的场景里这个副作用通常无害；但在"判断用户是否配置过某项"这种逻辑里，它会让 `len(d)` 变成永远大于 0，进而让整段默认值逻辑失效。

#### F.2.3 `deque`：定长保留最近 N 条

```python
import collections

recent = collections.deque(maxlen=3)
for i in range(6):
    recent.append(f"err-{i}")
print(list(recent))

win = collections.deque(maxlen=3)
avgs = []
for x in [1, 2, 3, 4, 5]:
    win.append(x)
    avgs.append(round(sum(win) / len(win), 2))
print(avgs)
```

```
['err-3', 'err-4', 'err-5']
[1.0, 1.5, 2.0, 3.0, 4.0]
```

两个场景：**保留最近 N 条错误日志**（`maxlen` 自动丢最旧，不用自己 `pop(0)`——那在 list 上是 O(n)）；**滑动窗口求均值**（第二段）。

`maxlen` 还有个好用的性质：`appendleft` 到满时从右边挤出去，天然就是 FIFO/LIFO 两种方向。但别把它当 list 用：`d[500]` 在 `deque` 上是 O(n)，中间插入更慢。

#### F.2.4 `ChainMap`：三层配置的优先级

```python
import collections

defaults = {"host": "127.0.0.1", "port": 8000, "debug": False}
env = {"port": 9000}
cli = {"debug": True}

cfg = collections.ChainMap(cli, env, defaults)
print(cfg["host"], cfg["port"], cfg["debug"])

cfg["port"] = 9100
print(cli, env, defaults["port"])
```

```
127.0.0.1 9000 True
{'debug': True, 'port': 9100} {'port': 9000} 8000
```

查找顺序是**从左到右**，第一个命中的赢。这就是"命令行 > 环境变量 > 默认值"的标准实现，比手写三层 `if` 短得多。

坑：**写操作只落第一层**。`cfg["port"] = 9100` 只改了 `cli`，`env` 和 `defaults` 没动。这个语义对"覆盖"是对的，对"改配置并持久化"是错的——想持久化得自己决定写到哪一层，`ChainMap` 不帮你。

#### F.2.5 `dataclass(frozen=True, slots=True)`：一条声明管住三件事

```python
import dataclasses

@dataclasses.dataclass(frozen=True, slots=True)
class Money:
    amount: int
    currency: str = "CNY"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("金额不能为负")

m = Money(350)
print(hash(m) == hash(Money(350)), len({m, Money(350)}))
print("有 __dict__ 吗:", hasattr(m, "__dict__"))
try:
    m.amount = 1
except dataclasses.FrozenInstanceError as e:
    print("改字段:", e)
try:
    Money(-1)
except ValueError as e:
    print("校验:", e)
```

```
True 1
有 __dict__ 吗: False
改字段: cannot assign to field 'amount'
校验: 金额不能为负
```

三件事一次拿到：`frozen=True` → 不可变 + 自动生成 `__hash__`（可以放进 `set`、做 `dict` 键）；`slots=True` → 没有 `__dict__`，每个实例省几十字节；`__post_init__` → 唯一能做校验和派生的地方（`frozen` 下要用 `object.__setattr__` 才能改字段）。

代价：`slots=True` 后不能动态加属性（`m.note = "x"` 抛 `AttributeError`），也不能被 `weakref` 引用（要加 `weakref_slot=True`，见 F.6）。在需要"运行时挂个临时字段"的地方都别用。

### F.3 文本、文件与路径

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `pathlib.Path` | 路径操作 | `Path(p).read_text(encoding="utf-8")` | 忘了 `encoding` → Windows 上 GBK 乱码 |
| `pathlib.Path.glob` | 通配查找 | `list(p.rglob("*.py"))` | `**` 在 `glob` 里要写 `recursive=True`，`rglob` 更直观 |
| `shutil` | 复制/移动/删树 | `shutil.copytree(src, dst, dirs_exist_ok=True)` | `rmtree` 不可恢复，先在 `TemporaryDirectory` 里试 |
| `tempfile` | 临时文件/目录 | `with TemporaryDirectory() as d: ...` | 不用上下文管理器就会留垃圾 |
| `json` | JSON | `json.dumps(o, ensure_ascii=False)` | 默认 `ensure_ascii=True` → 中文变 `\uXXXX` |
| `csv` | CSV | `csv.DictWriter(f, fieldnames=...)` | Excel 打开 UTF-8 CSV 会乱码，要 `utf-8-sig` |
| `textwrap` | 文本折行/去缩进 | `dedent("""  a\n  b""")` | `dedent` 只看**共同**缩进，混合 tab 会失效 |
| `re` | 正则 | `re.sub(r"\s+", " ", s)` | 用 `r""` 原始字符串，别写 `"\s"` |
| `string` | 字符集常量 | `string.ascii_letters` | `string.Template` 的 `$` 语法和 f-string 混用会乱 |
| `unicodedata` | 归一化 | `unicodedata.normalize("NFKC", s)` | 全角/半角、兼容字符靠它，肉眼查不出来 |
| `difflib` | 文本差异 | `difflib.unified_diff(a, b)` | 大文本很慢，别在热路径用 |
| `tomllib` | 读 TOML（3.11+） | `tomllib.loads("[a]\nb=1")` | **只能读不能写**，写要第三方 `tomli-w` |

#### F.3.1 `pathlib`：遍历、流式读、改后缀

```python
import pathlib

root = pathlib.Path("lesson8_crawler")
print(sorted(p.name for p in root.rglob("*.py")))
print(pathlib.Path("a.py").with_suffix(".bak"))
print(pathlib.Path("src/a.py").parts)
```

```
['bench_db_insert.py', 'crawl_fast.py', 'crawler.py', 'crawler_db.py', 'make_site.py', 'serve.py']
a.bak
('src', 'a.py')
```

`rglob` = `glob("**/...", recursive=True)`，前者更直观，建议只用它。`with_suffix` 比字符串 `+ ".bak"` 安全（不会把目录里的点也换掉）。

流式读是大文件唯一的正确姿势：

```python
with pathlib.Path("app.log").open("r", encoding="utf-8") as fh:
    errors = [ln.strip() for ln in fh if "ERROR" in ln]
```

`for ln in fh` 逐行读，1GB 文件也只占一个缓冲区的内存。`fh.read().splitlines()` 会把整个文件读进内存——这是排查"为什么日志分析脚本把机器跑死"时的第一嫌疑。

#### F.3.2 `re`：命名组解析日志行

```python
import re

line = '203.0.113.7 - - [10/Dec/2026:09:30:01 +0800] "GET /items?id=3 HTTP/1.1" 200 512'
pat = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<mth>\S+) (?P<path>\S+)[^"]*" (?P<code>\d{3}) (?P<size>\d+)')
m = pat.match(line)
print(m.groupdict())
```

```
{'ip': '203.0.113.7', 'ts': '10/Dec/2026:09:30:01 +0800', 'mth': 'GET',
 'path': '/items?id=3', 'code': '200', 'size': '512'}
```

命名组是正则里唯一"可维护"的写法：`m["path"]` 比 `m.group(4)` 好读一百倍，改顺序也不会错位。配合 `re.compile` 放在模块级（只编译一次），在热路径上能省下每次编译的开销。

`sub` 传回调，可以在替换时做判断：

```python
def repl(mm: re.Match) -> str:
    code = mm.group("code")
    return f"{code}({'正常' if code.startswith('2') else '异常'})"

print(re.sub(r'(?P<code>\d{3})(?=\s+\d+$)', repl, line))
```

```
203.0.113.7 - - [10/Dec/2026:09:30:01 +0800] "GET /items?id=3 HTTP/1.1" 200(正常) 512
```

`(?=\s+\d+$)` 是前向断言：只匹配"后面紧跟数字到行尾"的三位数，这样 IP 里的 `203` 不会被误伤。**别用 `\b\d{3}\b`**——它会把 IP 每一段都换掉。

#### F.3.3 `csv`：`utf-8-sig` 是给 Excel 的

```python
import csv, pathlib

p = pathlib.Path("r.csv")
with p.open("w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "name", "金额"])
    w.writeheader()
    w.writerows([{"id": 1, "name": "铅笔", "金额": 3.5}])

print(p.read_bytes()[:3])
with p.open("r", encoding="utf-8-sig", newline="") as fh:
    print(list(csv.DictReader(fh)))
```

```
b'\xef\xbb\xbf'
[{'id': '1', 'name': '铅笔', '金额': '3.5'}]
```

`utf-8-sig` 写文件时会在开头加 3 字节 BOM，Excel 靠它认出是 UTF-8 —— 不加就是乱码。读的时候也用 `utf-8-sig`，`csv` 模块会把它吃掉，所以读回来的第一列名不会带 `\ufeff`。

`newline=""` 必须写，否则 Windows 上 `\r\r\n` 会让每行中间多一个空行。

**类型全是 `str`**：`金额` 读回来是 `'3.5'`，`id` 是 `'1'`。`csv` 不做类型推断，别指望它。转类型要在读取后自己写一层转换，并且处理空字符串（`float("")` 会炸）。

#### F.3.4 `json`：`default=` 处理 datetime

```python
import datetime as dt, json

payload = {"id": 7, "created": dt.datetime(2026, 12, 10, 9, 30, tzinfo=dt.UTC)}
print(json.dumps(payload, ensure_ascii=False, default=lambda o: o.isoformat()))

try:
    json.dumps(payload)
except TypeError as e:
    print("TypeError:", e)

print(len(json.dumps("中文")), "字节 vs 原", len("中文".encode()))
```

```
{"id": 7, "created": "2026-12-10T09:30:00+00:00"}
TypeError: Object of type datetime is not JSON serializable
中文: "\u4e2d\u6587" 14 字节 vs 原 6 字节
```

三件事：`datetime` 不是 JSON 原生类型，必须给 `default=`（`str`/`Decimal` 同理）；`ensure_ascii=False` 让中文按 UTF-8 输出，**体积直接减一半**（14 字节 → 6 字节），代价是接收方必须按 UTF-8 解码；`default` 只在**遇到无法序列化的对象时**才调用，别指望它做全局转换。

反序列化还原类型要用 `object_hook`：

```python
def hook(d: dict):
    if "created" in d:
        d["created"] = dt.datetime.fromisoformat(d["created"])
    return d
```

`object_hook` 对**每个** dict 都会调用，嵌套结构里也会执行，所以判断要写成"有这个键才转"，不能假设层级。

#### F.3.5 `textwrap.dedent`：写多行 SQL 的正确姿势

```python
import textwrap

sql = textwrap.dedent("""
    SELECT id, title
      FROM tasks
     WHERE status = :status
     ORDER BY id DESC
""").strip()
```

```
|SELECT id, title|
|  FROM tasks|
| WHERE status = :status|
| ORDER BY id DESC|
```

`dedent` 去掉的是**所有行共同拥有的**最小缩进。所以写多行字符串时，`FROM` 前面那两个空格（对齐用）会保留，整体右移的部分才会被削掉——这正是你想要的。

坑：如果某一行用 tab 缩进、其他行用空格，`dedent` 找不到"共同前缀"，一行都不去。混用缩进在多行字符串里比在代码里更难发现。

### F.4 时间与日期：Python 里最容易出错的一块

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `datetime.datetime` | 时间点 | `datetime.now(UTC)` | 不传 tz 得到 naive，和 aware 比较直接抛 `TypeError` |
| `datetime.date` | 日期 | `date(2026, 12, 10)` | `date.today()` 用的是本地时区 |
| `datetime.timedelta` | 时间差 | `now + timedelta(days=1)` | 没有"月"和"年"，跨月要自己算 |
| `zoneinfo.ZoneInfo` | 时区（3.9+） | `ZoneInfo("Asia/Shanghai")` | Windows 上需要 `tzdata` 包，否则 `ZoneInfoNotFoundError` |
| `time.monotonic` | 计时 | `t0 = time.monotonic()` | 测耗时**必须**用它，`time.time()` 会被系统对时跳变 |
| `time.perf_counter` | 高精度计时 | `perf_counter()` | 也是单调的，精度更高，适合微基准 |
| `time.process_time` | 只算 CPU 时间 | `process_time()` | Windows 上粒度 15.6ms，短耗时会被量化成 0 |
| `calendar` | 月历/闰年 | `calendar.monthrange(2026, 12)` | 返回 (周几, 天数)，不是日期列表 |

#### F.4.1 跨时区：aware 才能比较

```python
import datetime as dt
from zoneinfo import ZoneInfo

sh = dt.datetime(2026, 12, 10, 9, 30, tzinfo=ZoneInfo("Asia/Shanghai"))
ny = sh.astimezone(ZoneInfo("America/New_York"))
utc = sh.astimezone(dt.UTC)
print(sh, "->", ny, "->", utc)
print("三者相等?", sh == ny == utc)

try:
    sh > dt.datetime(2026, 12, 10, 9, 30)
except TypeError as e:
    print("aware 比 naive:", e)
```

```
2026-12-10 09:30:00+08:00 -> 2026-12-09 20:30:00-05:00 -> 2026-12-10 01:30:00+00:00
三者相等? True
aware 比 naive: can't compare offset-naive and offset-aware datetimes
```

同一时刻的三个表示，`==` 判定相等——因为 `datetime` 比较的是**绝对时间**，不是字面值。这是 aware 对象唯一正确的用法：存 UTC，展示时 `astimezone`。

`datetime.UTC` 是 3.11 才有的常量（等价 `timezone.utc`）。老代码里遍地 `datetime.utcnow()`：它返回 **naive**，且 3.12 起已弃用。看到就改成 `datetime.now(dt.UTC)`。

#### F.4.2 DST：一年两次的"不存在的时刻"

```python
import datetime as dt
from zoneinfo import ZoneInfo

tz = ZoneInfo("America/New_York")
ghost = dt.datetime(2026, 3, 8, 2, 30, tzinfo=tz)
print(ghost.isoformat(), "-> UTC", ghost.astimezone(dt.UTC))

amb = dt.datetime(2026, 11, 1, 1, 30, tzinfo=tz)
print("fold=0 ->", amb.astimezone(dt.UTC).strftime("%H:%M"))
print("fold=1 ->", amb.replace(fold=1).astimezone(dt.UTC).strftime("%H:%M"))
```

```
2026-03-08T02:30:00-05:00 -> UTC 07:30:00
fold=0 -> 05:30
fold=1 -> 06:30
```

2026-03-08 凌晨 2 点美东进入夏令时，**01:59 之后直接跳到 03:00**，所以"02:30"这个时刻根本不存在。`datetime` 不会拒绝构造它，只给你一个偏移量——**不报错**。定时任务如果算在"凌晨 2:30"，一年会漏一次或者跑两次。

11 月回拨那次更微妙：01:30 出现两遍，`fold=0` 是第一次（EDT），`fold=1` 是第二次（EST），UTC 差一小时。同一条 `datetime` 字面值，对应两个绝对时刻。

结论：**存储一律 UTC，跨时区只在展示层转**。这样 DST 的坑只落在"显示"上，不会落在"数据"和"计算"上。

#### F.4.3 "下个月"没有 `timedelta`

```python
import calendar, datetime as dt

d = dt.date(2026, 1, 31)
print(d + dt.timedelta(days=30))

def next_month(d: dt.date) -> dt.date:
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    last = calendar.monthrange(y, m)[1]
    return dt.date(y, m, min(d.day, last))

print(next_month(d))
print(calendar.monthrange(2026, 2))
```

```
2026-03-02
2026-02-28
(calendar.SUNDAY, 28)
```

`1/31 + 30 天 = 3/02`，不是 2/28。`timedelta` 只有天/秒/微秒，没有"月"和"年"——因为月长不固定。所有"加一个月"的需求都得自己写，并且必须决定"1/31 加一个月是 2/28 还是 3/03"。上面的实现选了"钳到月末"。

`monthrange` 返回 `(第一天是周几, 天数)`，不是日期列表，名字容易误解。

#### F.4.4 三种计时器：别再拿 `time.time()` 测耗时

```python
import time

t_wall, t_mono, t_perf = time.time(), time.monotonic(), time.perf_counter()
t_cpu = time.process_time()
time.sleep(0.05)
print("wall  ", round((time.time() - t_wall) * 1e3, 2))
print("mono  ", round((time.monotonic() - t_mono) * 1e3, 2))
print("perf  ", round((time.perf_counter() - t_perf) * 1e3, 2))
print("cpu   ", round((time.process_time() - t_cpu) * 1e3, 2))
```

```
wall   50.37
mono   50.40
perf   50.47
cpu    0.00
```

四个都对，但含义完全不同：

- `time.time()` 是墙钟，NTP 校时、用户改时间都会让它**倒退**。用它算 `end - start` 可能得到负数。
- `monotonic` / `perf_counter` 单调递增，测耗时用它们。后者精度更高。
- `process_time` **只算本进程的 CPU 时间**，`sleep` 不算，其他进程抢占也不算。

`process_time` 看起来很完美，实测它有另一个问题：**本机粒度是 15.625ms**，连续采样只看到 `15.625` 这一个步长，几十微秒的操作全被量化成 0。所以微基准用 `perf_counter` 取多轮最小值（第 13 课因为用 `process_time` 测出一堆 15.6 的整数倍，白跑了一轮）。

### F.5 并发：三张牌怎么打

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `threading` | 线程 + 锁 | `with lock: ...` | GIL 限制 CPU 密集无加速；锁不加 `with` 会漏放 |
| `concurrent.futures` | 线程池/进程池统一下单 | `with ThreadPoolExecutor(8) as ex: ex.map(f, xs)` | `map` 要等全部完成才返回；异常在取值时才抛 |
| `asyncio` | 单线程协程 | `asyncio.run(main())` | 协程里调阻塞函数会卡死整个循环 |
| `asyncio.TaskGroup` | 结构化并发（3.11+） | `async with TaskGroup() as tg: ...` | 一个失败会取消同组其余任务 |
| `queue.Queue` | 线程安全队列 | `q.put(x); q.get(timeout=1)` | `get()` 不设 `timeout` 会永久阻塞 |
| `multiprocessing` | 多进程 | `with Pool(4) as p: p.map(f, xs)` | Windows 用 `spawn`，必须 `if __name__ == "__main__"` |
| `asyncio.to_thread` | 把阻塞调用挪到线程 | `await asyncio.to_thread(requests.get, url)` | 只是"不卡循环"，线程池默认上限会成瓶颈 |

#### F.5.1 `ThreadPoolExecutor`：`map` 一遇异常就全废

```python
import concurrent.futures as cf

def work(i: int) -> int:
    if i == 3:
        raise ValueError(f"第 {i} 个失败")
    return i * 2

with cf.ThreadPoolExecutor(4) as ex:
    try:
        print(list(ex.map(work, range(6))))
    except ValueError as e:
        print("map 抛:", e)

with cf.ThreadPoolExecutor(4) as ex:
    futs = {ex.submit(work, i): i for i in range(6)}
    ok, bad = [], []
    for f in cf.as_completed(futs):
        try:
            ok.append(f.result())
        except ValueError:
            bad.append(futs[f])
    print("成功", sorted(ok), "失败", bad)
```

```
map 抛: 第 3 个失败
成功 [0, 2, 4, 8, 10] 失败 [3]
```

`map` 的语义是"按顺序返回结果"，所以它必须等全部跑完；一旦中间有一个抛异常，**前面成功的结果也拿不到**（它们在内部列表里，但你没机会取）。

批量任务要部分成功可控，就用 `submit` + `as_completed`：每个 future 单独 `result()`，失败的那个单独记。代价是要自己维护顺序（`as_completed` 是完成顺序，不是提交顺序）。

#### F.5.2 `asyncio.gather` vs `TaskGroup`：异常处理完全不同

```python
import asyncio

async def aboom(i: int) -> int:
    await asyncio.sleep(0.01)
    if i == 2:
        raise RuntimeError(f"task {i} 失败")
    return i

async def with_gather():
    return await asyncio.gather(*(aboom(i) for i in range(4)), return_exceptions=True)

async def with_tg():
    msg = "没有异常"
    try:
        async with asyncio.TaskGroup() as tg:
            for i in range(4):
                tg.create_task(aboom(i))
    except* RuntimeError as eg:                  # except* 里不能写 return/break/continue
        msg = f"ExceptionGroup 捕获 {len(eg.exceptions)} 个"
    return msg

print(asyncio.run(with_gather()))
print(asyncio.run(with_tg()))
```

```
[0, 1, RuntimeError('task 2 失败'), 3]
ExceptionGroup 捕获 1 个
```

`gather(return_exceptions=True)` 把异常当成**返回值**，结果长度和输入一致，你自己挑出来——适合"每个都要结果，失败的单独处理"。

`TaskGroup` 是结构化并发：一个任务失败，**同组其余任务被取消**，异常包成 `ExceptionGroup`，必须用 `except*` 接。适合"这组要么全成功、要么整体失败"，比如一个请求里并行的三个下游调用。

不加 `return_exceptions` 的 `gather` 是第三种行为：第一个异常立刻向上抛，但**其他任务不会被取消**，它们继续在后台跑（然后你可能永远不知道它们失败了）。

#### F.5.3 `queue.Queue`：反压是免费的

```python
import queue, threading

q = queue.Queue(maxsize=4)
got = []

def consumer():
    while True:
        item = q.get(timeout=1)
        if item is None:
            q.task_done()
            break
        got.append(item * 10)
        q.task_done()

th = threading.Thread(target=consumer, daemon=True)
th.start()
for i in range(5):
    q.put(i)
q.put(None)
th.join(timeout=2)
print(sorted(got))
```

```
[0, 10, 20, 30, 40]
```

`maxsize=4` 的意义：生产者 `put` 到满就**阻塞**，下游慢的时候上游自动被压住，内存不会无限涨。这是最便宜的反压实现——比在应用层写"检查队列长度再决定要不要继续"可靠得多。

两个必须写的：`get(timeout=...)`（不设就永久阻塞，worker 无法优雅退出）；`task_done()`（`join()` 靠它计数，漏一次就永远 join 不回来）。收尾要发一个哨兵值（这里是 `None`），否则消费者不知道"没数据了"。

#### F.5.4 `to_thread` 与 GIL：两个不同的坑

```python
import asyncio, concurrent.futures as cf, os, time

async def demo():
    t0 = time.perf_counter()
    await asyncio.to_thread(time.sleep, 0.05)
    return (time.perf_counter() - t0) * 1e3

print(round(asyncio.run(demo()), 1))
print(min(32, (os.cpu_count() or 1) + 4))
```

```
51.1
20
```

`to_thread` 的作用是"**不卡事件循环**"，不是"变快"。它把一个阻塞调用丢进默认线程池，协程继续调度别的任务。所以：同步库（`requests`、`sqlite3`、文件 IO）在 async 代码里必须过它。

坑在默认上限：`min(32, cpu+4)`，本机是 **20**。20 个并发阻塞调用之后，第 21 个会在队列里等——看起来像"卡住了"，其实是线程池满了。要么显式传 `executor=`，要么把阻塞改成真异步。

GIL 是另一个坑：线程对 **CPU 密集**无效。实测一段纯计算，串行 27ms、双线程 24ms，**1.14x**（本质就是 1x，差异是噪声）。要真并行只有多进程。

### F.6 系统、进程与调试

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `sys` | 解释器状态 | `sys.exit(2)` | `exit()` 是交互式帮助函数，脚本里用 `sys.exit` |
| `os` | 环境与文件系统 | `os.environ.get("HOME")` | 优先用 `pathlib`，`os.path` 的字符串拼接易错 |
| `subprocess` | 跑外部命令 | `run(cmd, capture_output=True, text=True, check=True)` | 不加 `check=True` 拿不到失败；`shell=True` 有注入风险 |
| `shlex` | 命令拆分/转义 | `shlex.split(cmd)` | 自己用 `split()` 会在带空格的路径上炸 |
| `logging` | 日志 | `getLogger(__name__).info("x")` | 用 `print` 做日志无法分级、无法关闭 |
| `logging.config` | 配置日志 | `dictConfig(cfg)` | 配置写错时**静默失败**，日志直接消失 |
| `traceback` | 异常栈 | `traceback.format_exc()` | 只记 `str(e)` 会丢掉"哪一行" |
| `warnings` | 警告 | `warnings.warn("x", DeprecationWarning)` | 默认只在 `__main__` 显示 |
| `timeit` | 微基准 | `timeit.timeit("f()", globals=globals(), number=1000)` | 没预热/次数太少，结论会反向 |
| `unittest.mock` | 打桩 | `with patch("app.db.get") as m: ...` | patch 的路径是**被查找的地方** |
| `inspect` | 反射 | `inspect.signature(f)` | 装饰器不用 `functools.wraps` 时签名失真 |
| `contextlib` | 上下文管理 | `@contextmanager def cm(): yield` | `yield` 后不写 `finally`，异常路径漏清理 |
| `contextlib.ExitStack` | 动态数量的清理 | `st.enter_context(x)` | 清理顺序是**后进先出** |
| `weakref` | 弱引用 | `weakref.ref(obj)` | **不是所有对象都能弱引用**，`slots` 类要显式声明 |
| `dataclasses` | 数据类 | `field(default_factory=list)` | 默认值写 `=[]` 会 `ValueError` |

#### F.6.1 `subprocess`：三个参数必须一起写

```python
import subprocess, sys

r = subprocess.run([sys.executable, "-c", "print('你好')"],
                   capture_output=True, text=True, encoding="utf-8", check=True)
print(r.stdout.strip(), r.returncode)

r = subprocess.run([sys.executable, "-c", "import sys; sys.exit(3)"],
                   capture_output=True, text=True, encoding="utf-8")
print("不写 check:", r.returncode)

try:
    subprocess.run([sys.executable, "-c", "import sys; sys.exit(3)"], check=True)
except subprocess.CalledProcessError as e:
    print("check=True:", e.returncode)

try:
    subprocess.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.3)
except subprocess.TimeoutExpired:
    print("TimeoutExpired")
```

```
你好 0
不写 check: 3
check=True: 3
TimeoutExpired
```

- **`check=True`**：不加，退出码 3 完全静默——脚本以为成功了，继续往下跑。
- **`timeout=`**：不加，子进程挂住就是永久挂住（默认永不超时）。
- **`encoding=`**：Windows 上子进程输出默认按 GBK 解，中文直接乱码或 `UnicodeDecodeError`。`text=True` 只是"给你 str"，不解决编码。
- **`shell=True`**：能不用就不用。参数里带用户输入时，那是命令注入。

`shlex.split` 是对应的一环：`'cp "a b.txt" /tmp'.split()` 得到 4 个元素（错的），`shlex.split` 得到 3 个。

#### F.6.2 `logging`：`dictConfig` 一次配好

```python
import logging, logging.config

logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"f": {"format": "%(levelname)s %(name)s: %(message)s"}},
    "handlers": {"h": {"class": "logging.StreamHandler",
                       "formatter": "f", "stream": "ext://sys.stdout"}},
    "loggers": {
        "app": {"level": "INFO", "handlers": ["h"], "propagate": False},
        "app.db": {"level": "WARNING"},
    },
})

logging.getLogger("app").info("下单成功")
logging.getLogger("app.db").info("这条不显示")
logging.getLogger("app.db").warning("慢查询 1.2s")
```

```
INFO app: 下单成功
WARNING app.db: 慢查询 1.2s
```

三处设计值得抄：`disable_existing_loggers: False`（否则第三方库的 logger 会被一起关掉，出问题时啥也看不到）；`propagate: False`（子 logger 自己的 handler 处理完就别再往 root 传，否则每条日志打两遍）；`app.db` 只设 `level` 不设 `handlers`——它靠 `propagate` 冒泡到 `app`，改一处就够。

坑：`dictConfig` 的配置写错时**不报错**。类名拼错、formatter 引用不存在的名字，结果都是"日志静默消失"。上线前必须打一条 `logger.info("logging ready")` 验证。

惰性参数在 `logging` 里是有意义的：

```python
lg.debug("%s 个参数，懒格式化", 3)
```

这条在 INFO 级别下会被**完全跳过**，连 `3` 都不会被转成字符串。而 `lg.debug(f"{3} 个参数")` 无论如何都要付格式化的钱——第 13 课实测在热路径上差 66~76 倍。

#### F.6.3 `contextlib`：`ExitStack` 与 `@contextmanager`

```python
import contextlib

opened = []
with contextlib.ExitStack() as st:
    for name in ["a", "b", "c"]:
        st.callback(lambda n=name: opened.append(f"close-{n}"))
        opened.append(f"open-{name}")
print(opened)
```

```
['open-a', 'open-b', 'open-c', 'close-c', 'close-b', 'close-a']
```

`ExitStack` 解决"要开几个资源、运行时才知道"的问题（比如按配置打开 N 个文件、N 个连接）。注册顺序是开的顺序，**清理是倒序**——这跟嵌套 `with` 的语义一致。

`lambda n=name` 那个默认参数不能省：否则三个闭包都绑定同一个循环变量，最后全是 `close-c`。

自己写上下文管理器时的经典错误：

```python
@contextlib.contextmanager
def tx(conn):
    conn.append("BEGIN")
    try:
        yield conn
    except Exception:
        conn.append("ROLLBACK")
        raise
    else:
        conn.append("COMMIT")
```

正常路径 `['BEGIN', 'INSERT', 'COMMIT']`，异常路径 `['BEGIN', 'INSERT', 'ROLLBACK']`。关键在 `raise` 那句——不重新抛，异常会被**吞掉**，调用方以为成功了。还有 `else` 而不是"yield 后直接写"：把 commit 写在 `try` 里，commit 本身失败也会走 `except` 去 rollback。

#### F.6.4 `mock`：patch 的路径是"被查找的地方"

```python
# pkg/dep.py:   def get() -> str: return "real"
# pkg/use.py:   from pkg.dep import get
#               def run() -> str: return get()

import unittest.mock as mock
import pkg.use as use_mod

with mock.patch("pkg.use.get", return_value="mocked"):
    print(use_mod.run())
```

```
mocked
```

`use.py` 用的是 `from pkg.dep import get`，名字在导入时就**复制**到了 `use` 的命名空间里。所以必须 patch **使用方**的 `pkg.use.get`；写成 `pkg.dep.get` 完全无效（改的是源头的名字，`use` 手里那份早就绑定了）。

记法：**patch 你 `import` 进来的那个名字，不是它定义在哪**。如果改成 `import pkg.dep` + `pkg.dep.get()`，那就要 patch `pkg.dep.get` —— 取决于被测代码的 import 形式，不看源码很难猜对，这也是"能注入就别 patch"的原因。

#### F.6.5 `weakref`：`slots` 类和 `object()` 都不行

```python
import dataclasses, weakref

class Node:
    pass

n = Node()
print(weakref.ref(n)() is n)

try:
    weakref.ref(object())
except TypeError as e:
    print("object():", e)

@dataclasses.dataclass(slots=True)
class NoWeak:
    x: int = 0

try:
    weakref.ref(NoWeak())
except TypeError as e:
    print("slots 类:", e)
```

```
True
object(): cannot create weak reference to 'object' object
slots 类: cannot create weak reference to 'NoWeak' object
```

弱引用要求对象里有 `__weakref__` 槽位。普通类自动有；`object()` 这种极简对象没有；`slots=True` 的类默认也**没有**——得显式写 `@dataclass(slots=True, weakref_slot=True)`。

这条是我在写这章时唯一"一行例跑不通"的，留着没改：它说明标准库的行为依赖对象类型，而我第一版凭直觉以为"任何对象都能弱引用"。缓存、观察者、父子引用防泄漏都用得上弱引用，踩一次记一辈子。

#### F.6.6 `inspect` 与 `traceback`

```python
import inspect, traceback

def api(user_id: int, *, limit: int = 20, verbose: bool = False) -> None: ...

sig = inspect.signature(api)
print(sig)
print([n for n, p in sig.parameters.items() if p.default is inspect.Parameter.empty])
print([n for n, p in sig.parameters.items() if p.kind is p.KEYWORD_ONLY])

try:
    1 / 0
except ZeroDivisionError as e:
    print("str(e):", e)
    last = traceback.extract_tb(e.__traceback__)[-1]
    print(f"位置: {last.filename}:{last.lineno} in {last.name}")
```

```
(user_id: int, *, limit: int = 20, verbose: bool = False) -> None
['user_id']
['limit', 'verbose']
```

`inspect.signature` 是写 CLI、写依赖注入、写"自动生成文档"的底层工具。它有个前提：装饰器必须用 `functools.wraps`，否则你拿到的是 `wrapper(*args, **kwargs)`，参数信息全丢。

`str(e)` 只有 `division by zero`，**没有行号**。日志里只记 `str(e)` 的代码，出问题时等于什么都没有。至少记 `traceback.format_exc()`，或者像上面那样取 `extract_tb()[-1]` 拿到文件、行号、函数名。

### F.7 网络、编码与安全

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `urllib.parse` | URL 解析/拼接 | `urljoin(base, href)` | 拼 URL 别用 `+`，`?` 和 `/` 会重复 |
| `urllib.request` | 发 HTTP | `urlopen(Request(url, headers={...}), timeout=5)` | **必须给 timeout**，默认永不超时 |
| `http.server` | 极简 HTTP 服务 | `ThreadingHTTPServer(("", 8000), H)` | 只适合本地测试，不要对外 |
| `hashlib` | 哈希 | `hashlib.file_digest(f, "sha256")` | `md5`/`sha1` 不能用于安全用途 |
| `hmac` | 带密钥的签名 | `hmac.new(key, msg, "sha256").hexdigest()` | 比较签名要用 `compare_digest` |
| `secrets` | 密码学安全随机 | `secrets.token_hex(16)` | `random` 不能用来生成 token |
| `base64` | 编码 | `base64.b64encode(b).decode()` | 它是编码不是加密 |
| `uuid` | 唯一 id | `uuid.uuid4()` | `uuid1()` 泄露 MAC 和时间 |
| `ipaddress` | IP 判断 | `ip_address(x) in ip_network(y)` | 字符串前缀比较**两头都会错** |

#### F.7.1 `urllib.parse`：拼 URL 的三个错误

```python
import urllib.parse

base = "https://api.example.com/v1/items?page=1"
print(urllib.parse.urljoin(base, "detail/3"))
print(urllib.parse.urljoin(base, "/v2/items"))
print(base + "?page=2")
print(urllib.parse.urljoin(base, "?page=2"))
print(urllib.parse.parse_qs(urllib.parse.urlsplit(base).query))
print(urllib.parse.quote("搜索 词/1"))
print(urllib.parse.urlencode({"id": [1, 2], "q": "中文"}, doseq=True))
```

```
https://api.example.com/v1/detail/3
https://api.example.com/v2/items
https://api.example.com/v1/items?page=1?page=2
https://api.example.com/v1/items?page=2
{'page': ['1']}
%E6%90%9C%E7%B4%A2%20%E8%AF%8D/1
id=1&id=2&q=%E4%B8%AD%E6%96%87
```

- `+ "?page=2"` 会造出**两个问号**，服务端把 `page` 解析成 `1?page=2`。
- `urljoin(base, "?page=2")` 是覆盖 query 的正确写法；`urljoin` 也处理"相对路径 vs 绝对路径"的差异。
- `parse_qs` 的值是 **list**，同名参数会收集在一起。`parse_qsl` 才是 `(k, v)` 列表。

`urlencode` 不传 `doseq=True` 时，list 会被整体 `str()` 成一个值，这是最常见的"多选筛选参数发不出去"的原因。

#### F.7.2 `hashlib` + `hmac`：校验与验签

```python
import hashlib, hmac

with open("build_html.py", "rb") as fh:
    print(hashlib.file_digest(fh, "sha256").hexdigest())

secret, body = b"whsec_test", b'{"event":"paid","id":7}'
sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
print(hmac.compare_digest(sig, hmac.new(secret, body, "sha256").hexdigest()))
print(hmac.compare_digest(sig, hmac.new(secret, body + b" ", "sha256").hexdigest()))
```

```
9a0eb08d9d9e17e58366a7a4e46eac6d...
True
False
```

`hashlib.file_digest` 是 3.11 才有的：分块读、自动处理缓冲区，不用自己写 `while chunk := f.read(8192)`。大文件校验必须分块，`f.read()` 一次读 2GB 会让进程抖动。

验签**必须**用 `hmac.compare_digest`，不能用 `==`。字符串比较在第一个不同字节就返回，攻击者可以通过响应时间差逐字节猜出正确签名（时序攻击）。`compare_digest` 是常数时间。

签名计算的范围是**原始字节**，不是解析后的 dict。很多 webhook 验签失败都是因为先把 body 解析成 JSON、再用 `json.dumps` 序列化回去——键顺序和空格都变了，签名当然对不上。

#### F.7.3 `secrets` 与 `ipaddress`

```python
import ipaddress, random, secrets

print(secrets.token_hex(8), secrets.token_urlsafe(12))
print(random.Random(42).random() == random.Random(42).random())

net = ipaddress.ip_network("10.0.0.0/22")
print(ipaddress.ip_address("10.0.2.7") in net, "10.0.2.7".startswith("10.0.0."))

print(ipaddress.ip_address("10.0.0.10") == ipaddress.ip_address("10.0.0.1"))
print("10.0.0.10".startswith("10.0.0.1"))
```

```
3926c460da0f65e5 A11XktnFaEcyunSy
True
True False
False True
```

`random` 是**可复现**的（同一 seed 出同一序列），这是它做测试的优点、做 token 的死穴。token、密码重置码、会话 id 一律用 `secrets`。

IP 判断那段是本文里我最想让你记住的一组：`10.0.2.7` 确实在 `10.0.0.0/22` 里（`/22` 覆盖 `10.0.0.0`~`10.0.3.255`），但字符串前缀 `"10.0.0."` **表达不了掩码**，漏判。反过来，`10.0.0.10` 不是 `10.0.0.1`，但 `startswith("10.0.0.1")` 返回 True，误判。

凡是"判断 IP 是否在网段/白名单里"，只有一个正确做法：`ipaddress`。

#### F.7.4 `base64`：Basic 认证的全部秘密

```python
import base64

raw = b"user:pass"
enc = base64.b64encode(raw).decode()
print(enc, base64.b64decode(enc).decode())
print(base64.urlsafe_b64encode(b"\xfb\xff").decode())
```

```
dXNlcjpwYXNz user:pass
-_8=
```

`Authorization: Basic dXNlcjpwYXNz` 就是 `base64("user:pass")`，**谁都能解**。它不是加密，只是"把二进制塞进 HTTP 头"。必须配 TLS，否则等同明文密码。`urlsafe` 变体把 `+` `/` 换成 `-` `_`，用于 URL 和文件名。

### F.8 数据、序列化与压缩

| 模块 | 干什么 | 一行例 | 坑 |
| --- | --- | --- | --- |
| `sqlite3` | 本地数据库 | `conn.executemany(sql, rows)` | 每条 `commit` 慢几百倍（第 11/8 课实测 1425x / 1756x） |
| `pickle` | Python 对象序列化 | `pickle.dumps(obj)` | **不要反序列化不可信数据**（可执行任意代码） |
| `struct` | 二进制打包 | `struct.unpack(">i", data)` | 字节序 `>` `<` 必须显式写 |
| `gzip` / `lzma` | 压缩 | `gzip.open(p, "rt", encoding="utf-8")` | 默认二进制模式，读文本必须 `"rt"` |
| `zipfile` | zip 读写 | `zipfile.ZipFile(p).extractall()` | 解压前要防 `../` 路径穿越（zip slip） |
| `tarfile` | tar 读写 | `tarfile.open(p).extractall(filter="data")` | 3.12+ 必须传 `filter` |
| `zlib` | 裸压缩 | `zlib.compress(b)` | 没有文件头，不能和 gzip 互读 |

#### F.8.1 `sqlite3`：UPSERT + 事务 + 批量

```python
import sqlite3

conn = sqlite3.connect("t.db")
conn.row_factory = sqlite3.Row
conn.execute("CREATE TABLE IF NOT EXISTS item("
             "id TEXT PRIMARY KEY, price REAL, ver INTEGER NOT NULL DEFAULT 1)")

SQL = ("INSERT INTO item(id, price) VALUES(?, ?) "
       "ON CONFLICT(id) DO UPDATE SET price=excluded.price, ver=item.ver+1 "
       "WHERE item.price != excluded.price")

conn.executemany(SQL, [("a", 10.0), ("b", 20.0)])
conn.executemany(SQL, [("a", 10.0), ("b", 25.0), ("c", 30.0)])
conn.commit()
print([dict(r) for r in conn.execute("SELECT * FROM item ORDER BY id")])
```

```
[{'id': 'a', 'price': 10.0, 'ver': 1},
 {'id': 'b', 'price': 25.0, 'ver': 2},
 {'id': 'c', 'price': 30.0, 'ver': 1}]
```

`ON CONFLICT ... WHERE item.price != excluded.price` 这一句让"内容没变"的行**完全不动**——`rowcount` 是 0，`ver` 不涨。这比"先查再决定插还是更"省一次往返，也是增量同步最实用的写法（第 8 课爬虫就靠它统计"真的更新了几条"）。

事务边界：

```python
try:
    with conn:
        conn.execute("INSERT INTO item(id, price) VALUES('d', 1.0)")
        raise RuntimeError("中途失败")
except RuntimeError:
    pass
print(conn.execute("SELECT count(*) FROM item WHERE id='d'").fetchone()[0])
```

```
0
```

`with conn` 是事务：正常退出 commit、异常退出 rollback。注意它是**连接级**上下文管理器，不是游标级的。

批量写入的差别大得离谱：500 条实测逐条 `commit` **8286ms**，单事务 `executemany` **18.9ms**，**438 倍**（这台机器抖动大，第 11 课 2000 条那次是 1425x，第 8 课爬虫 1756x——同一个量级）。原因是每次 commit 都要 fsync 落盘，跟数据量无关。

#### F.8.2 `struct`：解析二进制头

```python
import struct

blob = struct.pack(">2sBHI", b"PY", 3, 0x0001, 1024)
print(blob, len(blob))
print(struct.unpack(">2sBHI", blob))
print(struct.unpack_from(">I", blob, 4)[0])
print(struct.calcsize(">2sBHI"))
```

```
b'PY\x03\x00\x01\x00\x00\x04\x00' 9
(b'PY', 3, 1, 1024)
16777220
9
```

`>` 是大端（网络序），`<` 是小端，**必须显式写**。不写就用本机序，跨机器传输必错。`2s` 是定长字节串，多出来的补 `\x00`；变长要用 `s` 配偏移量手动切。

`calcsize` 是 `9` 而不是 `2+1+2+4=9`——正好没 padding。换成 `>BI` 会得到 5（对齐到 4 字节），这是二进制协议里最容易对不上的地方：**以 `c` 或 `s` 结尾才不补**，其余按最大对齐填。

#### F.8.3 `gzip`：`rt` 与 `r` 的区别

```python
import gzip

with gzip.open("log.gz", "wt", encoding="utf-8") as fh:
    fh.write("line 0\n")

with gzip.open("log.gz", "rt", encoding="utf-8") as fh:
    print([ln.strip() for ln in fh])
```

```
['line 0']
```

写文本用 `"wt"`、读文本用 `"rt"`。用 `"r"` 得到的是 `bytes`，后面 `.decode()` 才炸，而且报错位置离真正原因很远。100KB 全重复数据压完只有 **132 字节**，压缩率对日志类文本非常可观。

压缩文件不能随机 seek 到任意字节（除非用 `gzip` 的多 member 或 bgzip），要按行处理就老老实实流式读。

#### F.8.4 `zipfile`：`filter` 参数不存在

```python
import inspect, zipfile

print(inspect.signature(zipfile.ZipFile.extractall))
with zipfile.ZipFile("evil.zip") as zf:
    names = zf.namelist()
    unsafe = [n for n in names if n.startswith("/") or ".." in __import__("pathlib").PurePosixPath(n).parts]
    print(names, unsafe)
```

```
(self, path=None, members=None, pwd=None)
['ok.txt', '../../etc/passwd'] ['../../etc/passwd']
```

我原来在表里写"3.12+ 用 `filter='data'`"——**这是错的**，那是 `tarfile` 的参数。本机 3.13 的 `zipfile.extractall` 签名里根本没有 `filter`，传了直接 `TypeError`。

`zipfile` 只能自己拦：

```python
safe = [n for n in names if n not in unsafe]
zf.extractall(out_dir, members=safe)
```

`tarfile` 才有 `filter="data"`：

```
(self, path='.', members=None, *, numeric_owner=False, filter=None)
```

这类"两个相似模块 API 不一致"的坑，光看文档目录看不出来，必须 `inspect.signature` 打一遍。第 13 课我因为记错 `Enum.create_constraint` 的默认值栽过一次，同一个毛病。

#### F.8.5 `pickle`：为什么不能过网络

```python
import json, pickle

obj = {"role": "user", "n": 1}
print(len(pickle.dumps(obj)), len(json.dumps(obj)))
print(pickle.loads(pickle.dumps(obj)))
```

```
36 24
```

它比 JSON **更大**，而且 `unpickle` 会执行对象里的 `__reduce__`——攻击者构造的字节流能在你的进程里跑任意代码。所以 `pickle.loads(request.body)` 等价于 `eval`。

允许的用法只有一个：**自己进程写、自己进程读**的临时缓存，且加完整性校验（HMAC）。跨语言、跨版本、跨进程边界都不行——`pickle` 的格式跟 Python 版本绑定，3.12 写的 3.11 可能读不了。

### F.9 已被移除，或别再用

| 模块 | 状态 | 替代 |
| --- | --- | --- |
| `distutils` | 3.12 从标准库移除 | `setuptools` / `uv` / `hatchling` |
| `imp` | 3.12 移除 | `importlib` |
| `cgi` / `cgitb` | 3.13 移除 | `email` 解析 multipart，或直接上框架 |
| `asynchat` / `asyncore` | 3.12 移除 | `asyncio` |
| `pytz`（第三方） | 仍在维护但不必用 | `zoneinfo` |
| `datetime.utcnow()` | 已弃用，返回 naive | `datetime.now(UTC)` |

"能 import"不等于"还在"。实测本机：`imp`/`cgi`/`asyncore`/`asynchat` 全部 `find_spec` 为 None，但 `distutils` **居然能 import**——因为它的 origin 是 `site-packages/setuptools/_distutils/__init__.py`，是 setuptools 塞的同名兼容包：

```
distutils  第三方补齐  ...\site-packages\setuptools\_distutils\__init__.py
```

判据是**看 `__file__` / `find_spec().origin`**，不是看 `import` 是否成功。换一台没装 setuptools 的机器，这段代码就 `ModuleNotFoundError`。

弃用周期通常是 2~3 个 minor 版本，看着很长，但你的依赖树里总有一个库会卡住你。看到 `DeprecationWarning` 就当场改。

---

<a id="appg"></a>

## 附录 G　常用第三方库：选型不是"最流行"，是"最小可维护"

这一章不列排行榜，只回答三个问题：**这个位置选什么、为什么不是另一个、什么情况下干脆不用**。每个库后面给 2~3 个真实场景示例——都是本机装过、跑过的版本。

> 版本号来自 `importlib.metadata.version()`，只写实际装过的。没装的（`ruff`、`mypy`、`pandas`、`lxml`、`uv`）不给版本，不猜。

### G.1 三条选型原则

1. **标准库能做的，别装包。** `urllib` 够用的地方不要上 `httpx`；`sqlite3` 够用的地方不要上 ORM。每加一个依赖，你就多了一个要升级、要审计、可能被投毒的对象。
2. **同一个位置只留一个库。** 一个项目里同时有 `requests` 和 `httpx`、`pytz` 和 `zoneinfo`、`poetry` 和 `pip-tools`，是维护成本翻倍的开始。
3. **看维护状态，不看 star。** 判据：最近 6 个月有提交、有 release、issue 有人回、依赖树里没有明显弃用的包。star 十万但两年没更新的库，比 star 一千但每月发版的库危险得多。

### G.2 HTTP 与 Web

| 位置 | 选它 | 实测版本 | 为什么不是另一个 | 什么时候别用 |
| --- | --- | --- | --- | --- |
| 同步 HTTP 客户端 | `httpx` | 0.29.0 | `requests` 至今没有 async，将来迁移要重写 | 只发一次请求 → 标准库 `urllib` |
| 异步 HTTP 客户端 | `httpx` | 0.29.0 | `aiohttp` 生态老、API 不统一 | 没有 async 需求时别为它引入事件循环 |
| Web 框架 | `fastapi` | 0.166.0 | Flask 没有类型驱动的校验与文档 | 单体小工具 → 标准库 `http.server` 足够 |
| ASGI 服务器 | `uvicorn` | 0.56.0 | `gunicorn` 是 WSGI，跑不了 ASGI | 生产高并发要配 `--workers` 或前置 Nginx |
| 数据校验 | `pydantic` | 2.14.4 | `attrs` 不负责 JSON 校验与文档 | 纯内部数据结构 → `dataclass` |

#### G.2.1 `httpx`：三种用法，一个必须避开的坑

**场景一：单测里不想起服务。** `MockTransport` 会走完整的请求构造、头、重定向、异常链路，只是不发网络：

```python
import httpx

def handler(req: httpx.Request) -> httpx.Response:
    if req.url.path == "/items/1":
        return httpx.Response(200, json={"id": 1, "title": "写周报"})
    return httpx.Response(404, json={"detail": "not found"})

transport = httpx.MockTransport(handler)
with httpx.Client(base_url="http://api.test", transport=transport, timeout=2.0) as c:
    r = c.get("/items/1")
    print(r.status_code, r.json())
    r2 = c.get("/items/9")
    print(r2.status_code, r2.is_success)
    try:
        r2.raise_for_status()
    except httpx.HTTPStatusError as e:
        print("raise:", e)
```

```
200 {'id': 1, 'title': '写周报'}
404 False
raise: Client error '404 Not Found' for url 'http://api.test/items/9'
```

注意第二行：**4xx 默认不抛异常**，`r.is_success` 是 `False`，但你得像上面那样主动 `raise_for_status()`。这是从 `requests` 迁过来最容易漏的一处——`requests` 的 `raise_for_status` 是方法，`httpx` 也是，但很多人忘了调，于是错误响应被当成正常数据往下传。

**场景二：重试必须自己写。** `httpx` 一次都不重试（这跟 `urllib3.Retry` 不同）：

```python
import httpx, time

hits = {"n": 0}

def flaky(req: httpx.Request) -> httpx.Response:
    hits["n"] += 1
    if hits["n"] < 3:
        raise httpx.ConnectTimeout("模拟超时")
    return httpx.Response(200, json={"ok": True})

def get_with_retry(client: httpx.Client, url: str, times: int = 3) -> httpx.Response:
    last = None
    for i in range(times):
        try:
            return client.get(url)
        except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.ConnectError) as e:
            last = e
            time.sleep(0.01 * (2 ** i))     # 指数退避，生产里再加 jitter
    raise RuntimeError(f"重试 {times} 次仍失败") from last

with httpx.Client(transport=httpx.MockTransport(flaky), timeout=2.0) as c:
    print(get_with_retry(c, "http://api.test/ping").json(), "第", hits["n"], "次")
```

```
{'ok': True} 第 3 次
```

要重试的只有"连接层错误"（超时、连不上）。**不要重试 4xx**——参数错了重试一百次还是错；`429` 和 `503` 例外，但那时候要看 `Retry-After` 而不是自己退避。

**场景三：并发。** 这里有个我实测踩到的坑：

```python
import asyncio, httpx, time

def slow(req: httpx.Request) -> httpx.Response:
    time.sleep(0.05)          # 同步阻塞！
    return httpx.Response(200)

async def main():
    t0 = time.perf_counter()
    async with httpx.AsyncClient(transport=httpx.MockTransport(slow)) as c:
        await asyncio.gather(*(c.get(f"/w/{i}") for i in range(10)))
    return (time.perf_counter() - t0) * 1e3

print(round(asyncio.run(main())))
```

```
510
```

10 个各 50ms 的请求，**不是 50ms，是 510ms**。原因：`MockTransport` 的 handler 是**同步函数**，`time.sleep` 直接把事件循环堵住了，10 个请求还是排队跑。

这正好说明一件事：**用假 transport 测并发，会得出"async 没用"的假结论**。真网络下 `await` 才会让出控制权。所以并发效果只能在真服务或真 IO 上测，假件只能验"代码形状对不对"。

#### G.2.2 `pydantic`：校验错误本身就是给前端的 API

```python
from pydantic import BaseModel, Field, ValidationError, field_validator

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    priority: int = Field(default=3, ge=1, le=5)
    tags: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def no_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("title 不能全是空格")
        return v.strip()

try:
    TaskIn(title="   ", priority=9)
except ValidationError as e:
    print(e.error_count())
    for err in e.errors():
        print("/".join(str(x) for x in err["loc"]), err["msg"], err["type"])

print(TaskIn(title="  写周报  ", tags=["工作"]).model_dump())
```

```
2
title String should have at least 1 character string_too_short
priority Input should be less than or equal to 5 less_than_equal
{'title': '写周报', 'priority': 3, 'tags': ['工作']}
```

`e.errors()` 给的是 `loc`（字段路径）+ `msg` + `type`（机器可读的枚举）。这三样拼起来就是前端能直接渲染的错误提示，不用你再写一层 if。

注意 `priority=9` 时 `title` 的错误**也报了**——`pydantic` 默认收集**所有**字段的错误，不是遇到第一个就停。这对表单校验很重要。

`field_validator` 适合单字段校验；跨字段（"结束时间必须晚于开始时间"）要用 `model_validator(mode="after")`。

#### G.2.3 `FastAPI`：依赖注入 + 422 + `response_model`

```python
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

# TaskIn 沿用上一节的定义
tasks = {}

def repo() -> dict:
    return tasks

Repo = Annotated[dict, Depends(repo)]
app = FastAPI()

@app.post("/tasks", status_code=201)
def create(body: TaskIn, db: Repo) -> dict:
    tid = len(db) + 1
    db[tid] = {"id": tid, **body.model_dump()}
    return db[tid]

@app.get("/tasks/{tid}")
def read(tid: int, db: Repo) -> dict:
    if tid not in db:
        raise HTTPException(404, detail=f"任务 {tid} 不存在")
    return db[tid]

with TestClient(app) as client:
    print(client.post("/tasks", json={"title": "写周报"}).status_code)
    bad = client.post("/tasks", json={"title": "", "priority": 99})
    print(bad.status_code, len(bad.json()["detail"]))
    print(client.get("/tasks/99").status_code, client.get("/tasks/99").json())
```

```
201
422 2
404 {'detail': '任务 99 不存在'}
```

三个点：`Depends(repo)` 是**依赖注入**——测试里 `app.dependency_overrides[repo] = lambda: fake` 就能换掉整层，不用 patch；校验失败自动 `422`，`detail` 是 pydantic 错误的列表；`HTTPException` 的 `detail` 会原样成为响应体。

`response_model` 会**过滤**多余字段：

```python
class TaskOut(BaseModel):
    id: int
    title: str

@app.get("/t", response_model=TaskOut)
def t() -> dict:
    return {"id": 1, "title": "x", "internal_note": "不该出现", "cost": 12.5}
```

```
{'id': 1, 'title': 'x'}
```

这条是"别把 ORM 对象直接 return"的一半理由：`response_model` 会拦掉 `internal_note` 这种不该外泄的字段。另一半理由是序列化——ORM 对象上的懒加载关系会在序列化时触发一堆 SQL，甚至直接 `DetachedInstanceError`。

### G.3 数据层

| 位置 | 选它 | 实测版本 | 为什么不是另一个 | 什么时候别用 |
| --- | --- | --- | --- | --- |
| ORM / SQL 工具 | `sqlalchemy` 2.x | 2.1.10 | `peewee` 简单但生态小；`django-orm` 绑框架 | 三张表以内的脚本 → 标准库 `sqlite3` |
| 迁移 | `alembic` | 1.20.1 | 手写 SQL 迁移无法回溯、无法生成 | 一次性建表 → `create_all` |
| 异步驱动 | `aiosqlite` / `asyncpg` | 0.22.1 | — | SQLite 上 async 没有收益（实测 1.09x 更慢） |
| 缓存客户端 | `redis` | 8.2.0 | `aioredis` 已合并进 `redis` | 单进程单机 → `functools.lru_cache` |
| 测试用假 Redis | `fakeredis` | 2.41.0 | 起真 Redis 做单测太慢 | 要测 Lua 性能时，假的就是假的 |

#### G.3.1 `sqlalchemy` Core：参数化不是可选项

```python
import sqlalchemy as sa

engine = sa.create_engine("sqlite://")
meta = sa.MetaData()
t = sa.Table("item", meta,
             sa.Column("id", sa.Integer, primary_key=True),
             sa.Column("name", sa.String(20)), sa.Column("price", sa.Float))
meta.create_all(engine)

with engine.begin() as conn:
    conn.execute(t.insert(), [{"name": "铅笔", "price": 3.5}, {"name": "本子", "price": 8.0}])
    stmt = sa.select(t.c.name).where(t.c.price > sa.bindparam("floor"))
    print(conn.execute(stmt, {"floor": 5}).scalars().all())

    evil = "' OR 1=1 --"
    print(conn.execute(sa.select(t.c.name).where(t.c.name == evil)).scalars().all())
```

```
['本子']
[]
```

注入串作为**参数**传进去就是普通字符串，匹配不到任何行。如果用 f-string 拼成 `"... WHERE name = '" + evil + "'"`，这里会返回全表。SQLAlchemy 的表达式 API 天然参数化，`text()` 里也支持 `:name` 绑定——唯一危险的写法是 `text(f"... {user_input}")`。

#### G.3.2 `sqlalchemy` ORM：N+1 的真实条数

```python
from sqlalchemy import event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase): pass

class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(sa.String(20))
    books: Mapped[list["Book"]] = relationship(back_populates="author")

class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(sa.String(40))
    author_id: Mapped[int] = mapped_column(sa.ForeignKey("author.id"))
    author: Mapped[Author] = relationship(back_populates="books")

e2 = sa.create_engine("sqlite://")
Base.metadata.create_all(e2)
with Session(e2) as s:
    s.add_all([Author(name=f"a{i}", books=[Book(title=f"b{i}-{j}") for j in range(3)])
               for i in range(5)])
    s.commit()

counter = {"n": 0}
def count_sql(conn, cursor, statement, *args):
    if statement.strip().upper().startswith("SELECT"):
        counter["n"] += 1
event.listen(e2, "before_cursor_execute", count_sql)

with Session(e2) as s:
    counter["n"] = 0
    authors = s.scalars(select(Author)).all()
    _ = [b.title for a in authors for b in a.books]
    print("懒加载:", counter["n"])

    counter["n"] = 0
    authors = s.scalars(select(Author).options(selectinload(Author.books))).all()
    _ = [b.title for a in authors for b in a.books]
    print("selectinload:", counter["n"])
```

```
懒加载: 6
selectinload: 2
```

5 个作者、每人 3 本书：懒加载发 **6 条** SELECT（1 条查作者 + 5 条查书），`selectinload` 固定 **2 条**（与作者数无关）。这就是 N+1 的度量方式——**不是"感觉慢"，是数 SQL 条数**。挂 `before_cursor_execute` 数一下，比任何 profiling 工具都直接。

第 11 课还量到一条反直觉的：`joinedload` 只发 **1 条** SQL，却比 `selectinload` 的 2 条**更慢**（笛卡尔积 + 客户端 `unique()` 去重）。

#### G.3.3 ORM 对象出 session：已加载的能读，没加载的炸

```python
with Session(e2) as s:
    a = s.scalars(select(Author)).first()
    print(a.name)

print(a.name)          # 还能读
try:
    a.books            # 触发懒加载
except Exception as e:
    print(type(e).__name__)
```

```
a0
a0
DetachedInstanceError
```

很多人以为"session 关了对象就废了"，其实**已加载的字段还在**，对象只是 detached。报错只发生在"还要发 SQL"的时候（懒加载关系、过期后重新取）。

所以仓储层要返回 dataclass/DTO，不要把 ORM 对象带出边界。这不是风格问题，是"调用方什么时候访问哪个属性"你控制不了。

#### G.3.4 `redis`：缓存、锁、计数器

**缓存三件套：**

```python
import fakeredis, json

r = fakeredis.FakeRedis(decode_responses=True)
r.set("task:1", json.dumps({"id": 1, "title": "写周报"}, ensure_ascii=False), ex=60)
print(r.get("task:1"), r.ttl("task:1"))
print(r.exists("task:1"), r.get("task:404"))
r.expire("task:1", 5)
print(r.ttl("task:1"))
```

```
{"id": 1, "title": "写周报"} 60
1 None
5
```

`ex=` 和 `set` 是**同一个原子操作**。分成 `set` + `expire` 两步，中间崩了就是永久键——内存泄漏的经典来源。`get` 不存在的键返回 `None`（`decode_responses=False` 时也是 `None`，不是空 bytes，所以判断一律用 `is None`）。

**SETNX 锁 + Lua 安全释放：**

```python
print(r.set("lock:order:7", "token-A", nx=True, ex=10))   # True
print(r.set("lock:order:7", "token-B", nx=True, ex=10))   # None

RELEASE = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('del', KEYS[1])
else
    return 0
end
"""
print(r.eval(RELEASE, 1, "lock:order:7", "token-B"), r.exists("lock:order:7"))
print(r.eval(RELEASE, 1, "lock:order:7", "token-A"), r.exists("lock:order:7"))
```

```
True
None
0 1
1 0
```

`nx=True` 让第二个抢锁的人拿不到（返回 `None`），不会覆盖别人的锁。

释放必须用 Lua 比对 token：如果直接 `del`，会出现"我超时了、别人拿到了锁、我醒来把别人的锁删了"——这叫**误删他人锁**。Lua 脚本在 Redis 里是单线程原子执行，`get` + `del` 之间不会被插队。`fakeredis` 支持 `eval`，所以这段能真跑（第 12 课就是靠它测的）。

锁的 `ex` 是"自动过期"，防的是"持有者崩了锁永不释放"。但**业务执行超过 `ex`** 时锁会提前失效，那时要靠续期（watchdog）或者把 `ex` 设得比最长执行时间还长。

**计数器与限流：**

```python
key = "rl:user:42:2026121009"
counts = []
for _ in range(5):
    n = r.incr(key)
    if n == 1:
        r.expire(key, 60)
    counts.append(n)
print(counts, r.ttl(key))
```

```
[1, 2, 3, 4, 5] 60
```

`incr` 是原子的，不需要额外锁——这是它比"读出来 +1 再写回去"强的地方。`n == 1` 时设过期，是因为只有第一次创建这个键。

但这段在**跨窗口边界**会超发：第 12 课实测，0.99 秒来 5 个、1.01 秒来 5 个，固定窗口放行了 **10 个**（限额 5，**2 倍超发**）。修法是滑动窗口或令牌桶，别指望 `incr` 一个键搞定。

#### G.3.5 `alembic`：加列必须三段式

`alembic` 的用法不体现在"调 API"，体现在**迁移文件怎么写**。加一个 `NOT NULL` 列的正确姿势：

```python
def upgrade() -> None:
    # 1 先加可空列
    op.add_column("tasks", sa.Column("notes", sa.Text(), nullable=True))
    # 2 回填历史行
    op.execute("UPDATE tasks SET notes = '' WHERE notes IS NULL")
    # 3 再改成非空（SQLite 用 batch 模式，它会重建表）
    with op.batch_alter_table("tasks") as b:
        b.alter_column("notes", existing_type=sa.Text(), nullable=False)

def downgrade() -> None:
    with op.batch_alter_table("tasks") as b:
        b.drop_column("notes")
```

一步 `add_column(..., nullable=False)` 在 SQLite 上会重建表并因为历史行是 NULL 而失败，在 Postgres 上直接报错（除非给 `server_default`）。

`batch_alter_table` 是 SQLite 的必需品：SQLite 不支持 `ALTER COLUMN`，`alembic` 的做法是"建新表 → 拷数据 → 删旧表 → 改名"。这个过程中**索引和外键要自己确认**有没有丢。

第 11 课实测过 `upgrade head` → `downgrade -1` 双向可逆，并且用 `PRAGMA table_info` 验证了列真的变化。**每个迁移都要能 downgrade**，否则回滚时只能手工救。

### G.4 任务与调度

| 位置 | 选它 | 实测版本 | 为什么不是另一个 | 什么时候别用 |
| --- | --- | --- | --- | --- |
| 分布式任务队列 | `celery` | 5.7.0 | `rq` 更简单但只有 Redis、无复杂路由 | 任务少于每天几百个 → `cron` + 脚本 |
| 轻量队列 | `rq` / `arq` | 未装 | `celery` 配置重、学习曲线陡 | — |
| 定时任务 | `APScheduler` | 未装 | `celery beat` 也能做，但绑 broker | 单机定时 → 系统 `cron` 更可靠 |

Celery 的真实成本不在安装，在**运维**：broker、worker 进程管理、监控（Flower）、"任务卡在 PENDING 但 worker 已死"的排查。没有这些，`cron` + 一个幂等脚本更省命。

#### G.4.1 `eager` 模式：单测不依赖 worker

```python
from celery import Celery

app = Celery("demo", broker="memory://", backend="cache+memory://")
app.conf.update(task_always_eager=True, task_eager_propagates=True)

@app.task
def add(x: int, y: int) -> int:
    return x + y

r = add.delay(2, 3)
print(r.get(), r.state)
```

```
5 SUCCESS
```

`task_always_eager` 让 `delay()` 变成"直接同步调用"。单测里能验业务逻辑、能验序列化（`task_eager_propagates=True` 让异常不被吞），但**验不了**路由、并发、重试。

#### G.4.2 `autoretry_for`：eager 下不会真的重试

```python
from celery.exceptions import Retry

attempts = {"n": 0}

@app.task(bind=True, max_retries=2, autoretry_for=(ConnectionError,),
          retry_backoff=1, retry_jitter=False)
def flaky(self, key: str) -> str:
    attempts["n"] += 1
    raise ConnectionError(f"第 {attempts['n']} 次失败")

try:
    flaky.delay("k1")
except Retry as e:
    print(type(e).__name__, "尝试次数", attempts["n"])
```

```
Retry 尝试次数 1
```

**eager 模式不跑重试循环**，它只是把 `Retry` 异常甩出来，尝试次数是 1。所以"重试逻辑对不对"必须用真 worker 测——第 12 课用 `start_worker(pool="solo")` 实测：失败 2 次后成功 = **3 次尝试**；超过 `max_retries` 时抛的是**原异常**（`ConnectionError`），不是 `MaxRetriesExceededError`。这两条光看文档都会记错。

#### G.4.3 幂等：靠外部去重键，不靠队列

```python
import fakeredis
r = fakeredis.FakeRedis(decode_responses=True)
sent = []

@app.task
def send_mail(order_id: str) -> str:
    if not r.set(f"mail:{order_id}", "1", nx=True, ex=3600):
        return "duplicate"
    sent.append(order_id)
    return "sent"

for _ in range(3):
    print(send_mail.delay("o-7").get())
print("实际发了", len(sent))
```

```
sent
duplicate
duplicate
实际发了 1
```

队列的语义是 **at-least-once**（重试、worker 崩溃、ack 丢失都会导致重复投递），不是 exactly-once。所以幂等键必须落在**任务外面**（Redis、唯一索引、状态机），不能指望"队列不会重复"。

`nx=True` + `ex=3600` 的组合要注意：`ex` 到期后键消失，同一个消息如果隔了一小时才重投，就会被当成新消息。所以 `ex` 要大于"最大可能重投间隔"。

### G.5 质量与工具链

| 位置 | 选它 | 实测版本 | 为什么不是另一个 | 什么时候别用 |
| --- | --- | --- | --- | --- |
| 测试 | `pytest` | 9.2.0 | `unittest` 的断言不展开、fixture 难组合 | 只写 3 个测试 → `unittest` 也行 |
| Lint + 格式化 | `ruff` | 未装 | `flake8` + `isort` + `black` 三件套已被它合并 | 极端定制规则场景 |
| 类型检查 | `mypy` | 未装 | `pyright` 更快但配置在 IDE 侧 | 纯脚本不值得 |
| 打包/环境 | `uv` | 未装 | `pip` 慢、`poetry` 重 | 已有 `pip` 流程且不痛 |

#### G.5.1 `pytest`：四个用得最多的特性

一个真实测试文件（下面这些全在一个文件里，跑出来 9 passed）：

```python
import pytest

@pytest.fixture
def repo():
    data = {}
    yield data
    data.clear()            # teardown：用例成败都会执行

@pytest.mark.parametrize("raw,expect", [("3", 3), (" 7 ", 7), ("-1", -1)])
def test_parse(raw, expect):
    assert int(raw.strip()) == expect

def test_repo_is_isolated(repo):
    repo["k"] = 1
    assert repo == {"k": 1}

@pytest.mark.parametrize("bad", ["x", "", "3.5"])
def test_parse_bad(bad):
    with pytest.raises(ValueError):
        int(bad)

def test_env(monkeypatch):
    monkeypatch.setenv("APP_MODE", "test")
    import os
    assert os.environ["APP_MODE"] == "test"

def test_raises_match():
    with pytest.raises(ValueError, match="invalid literal"):
        int("abc")
```

```
9 passed in 0.02s
```

四个特性对应四类问题：

- **`yield` fixture**：`yield` 前是 setup、后是 teardown，**用例失败也会执行**。这就是"测试之间互相污染"的解药。
- **`parametrize`**：一个函数跑 N 组数据，每组的失败独立报告。别在函数里写 `for` 循环——那样第一个失败就中断，后面的数据根本没验。
- **`monkeypatch`**：改环境变量、改属性、改 `sys.path`，**用例结束自动还原**。手写 `os.environ["X"]="1"` 再手动恢复，迟早漏。
- **`pytest.raises(..., match=...)`**：只断言"抛了 ValueError"太弱——任何 `ValueError` 都能通过。`match` 是正则，能锁住消息内容。

`ruff` 一个工具替代 `flake8 + isort + black`，是这几年 Python 工具链唯一一次"确定性的进步"。如果你还在三件套，值得换。

### G.6 日志与可观测性

| 位置 | 选它 | 实测版本 | 为什么不是另一个 | 什么时候别用 |
| --- | --- | --- | --- | --- |
| 结构化日志 | `structlog` | 26.1.0 | 标准库输出非结构化，不好进 ELK | 本地脚本 → `logging` + 简单 format |
| 追踪 | `opentelemetry-sdk` | 1.46.1 | 各家 SDK 已被 OTel 统一 | 单服务内部调用 → 不需要 |
| 进度条 | `tqdm` | 未装 | 手写 `print("\r")` 遇多行/日志就乱 | 输出要进日志文件 → 别加 |
| CLI 框架 | `typer` / `click` | 未装 | `argparse` 写子命令很啰嗦 | 参数少于 3 个 → `argparse` 够 |

#### G.6.1 `structlog`：`contextvars` 绑定，日志自己带上下文

```python
import logging, structlog

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.JSONRenderer(ensure_ascii=False),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    cache_logger_on_first_use=True,
)

log = structlog.get_logger("order")
structlog.contextvars.bind_contextvars(trace_id="4bf92f3577b34da6", user_id="u-42")
log.info("order_created", order_id="o-7", amount=99.5)
log.warning("stock_low", sku="S-1", left=2)
structlog.contextvars.clear_contextvars()
log.info("after_clear")
```

```
{"order_id": "o-7", "amount": 99.5, "event": "order_created", "trace_id": "4bf92f3577b34da6", "user_id": "u-42", "level": "info", "timestamp": "2026-12-10T02:22:52.974195Z"}
{"sku": "S-1", "left": 2, "event": "stock_low", "trace_id": "4bf92f3577b34da6", "user_id": "u-42", "level": "warning", "timestamp": "2026-12-10T02:22:52.974249Z"}
{"event": "after_clear", "level": "info", "timestamp": "2026-12-10T02:22:52.974276Z"}
```

`bind_contextvars` 把 `trace_id` 绑到**当前上下文**，之后所有日志自动带着它——不用在每个函数签名里传 `trace_id`。底层是 `contextvars`，所以 asyncio 并发下也不串号（第 13 课实测：`threading.local` 在 100 并发下正确率 **1/100**，`contextvars` 是 **100/100**）。

`clear_contextvars()` 那条是关键：不清理的话，下一个请求会继承上一个的 `trace_id`——比不记还糟。

#### G.6.2 桥接标准库：让第三方库的日志进同一管道

```python
structlog.configure(
    processors=[structlog.stdlib.add_log_level,
                structlog.processors.JSONRenderer(ensure_ascii=False)],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)
logging.getLogger("bridge").info(...)     # 走 stdlib
structlog.get_logger("bridge").info("via_stdlib", n=1)
```

```
{"n": 1, "event": "via_stdlib", "level": "info"}
```

配置成 `stdlib.LoggerFactory` 之后，`structlog` 的日志和 `logging` 的日志**走同一套 handler**。`uvicorn`、`sqlalchemy` 这些库自己打的日志也就能统一成 JSON，进 ELK 不用两套解析规则。

### G.7 数据与科学计算

| 位置 | 选它 | 实测版本 | 说明 |
| --- | --- | --- | --- |
| 数组/数值 | `numpy` | 2.5.5 | 几乎所有科学计算库的底座 |
| 表格数据 | `pandas` / `polars` | 未装 | 百万行以下 `csv` + `sqlite3` 往往更省心 |
| 深度学习 | `torch` | 2.15.0+cpu | CPU 版足够跑第 10 课全部实验 |
| 分词 | `tiktoken` | 0.14.0 | 按模型对齐分词，别自己 `split()` |
| HTML 解析 | `lxml` | 未装 | 比标准库 `HTMLParser` 快 3~10 倍 |

#### G.7.1 `numpy`：向量化、布尔索引、广播

```python
import numpy as np, time

a = np.arange(1_000_000, dtype=np.float64)
t0 = time.perf_counter(); py = [x * 2 + 1 for x in a.tolist()]; t_py = time.perf_counter() - t0
t0 = time.perf_counter(); arr = a * 2 + 1; t_np = time.perf_counter() - t0
print(f"python {t_py*1e3:.0f}ms numpy {t_np*1e3:.1f}ms {t_py/t_np:.0f}x")

x = np.array([3, 8, 1, 6, 9])
print(x[x > 5], x.argmax(), np.sort(x))
print((np.zeros((3, 1)) + np.zeros((1, 4))).shape)
print(np.array([[1, 2], [3, 4]]).sum(axis=0), np.array([[1, 2], [3, 4]]).sum(axis=1))
```

```
python 83ms numpy 4.2ms 20x
[8 6 9] 4 [1 3 6 8 9]
(3, 4)
[4 6] [3 7]
```

100 万元素乘加：**20 倍**。这个倍数不算夸张，因为 `a.tolist()` 本身也花了时间。真正的差距在内存和"能写成一行"——`x[x>5]` 这种布尔索引，纯 Python 要写 3 行且慢得多。

`axis` 是 numpy 最容易记反的：`axis=0` 是"沿着行方向压扁"（对每列求和），`axis=1` 是对每行求和。记法：`axis=n` 表示"把第 n 维消掉"。

两个坑：

```python
print(np.array([120], dtype=np.int8) + 10)      # [-126] 溢出回绕，不报错
print((np.array([120], dtype=np.int8) + 10).dtype)   # int8，不是自动升级
```

NumPy 2 的整数提升规则比 1.x 严格：`int8 + python int` 仍是 `int8`，溢出不报错也不升级。做累加时显式用 `np.int64` 或 `dtype="int64"`。

`np.float64 + float` 返回 `np.float64`（不是 `float`），JSON 序列化会炸——第 13 课的 `default=` 就是为它准备的。

#### G.7.2 `torch`：自动求导与 shape

```python
import torch

x = torch.tensor([[1.0, 2.0], [3.0, 4.0]], requires_grad=True)
y = (x ** 2).sum()
y.backward()
print(y.item(), x.grad.tolist())
```

```
30.0 [[2.0, 4.0], [6.0, 8.0]]
```

`requires_grad=True` 是建图的前提——不加，`y` 根本没有 `grad_fn`，`backward()` 会报"does not require grad"。梯度是 `2x`，和手算一致。

shape 的变化值得手动走一遍：

```python
lin = torch.nn.Linear(4, 2)
inp = torch.randn(3, 4)
print(inp.shape, "->", lin(inp).shape)
print(lin.weight.shape, lin.bias.shape, sum(p.numel() for p in lin.parameters()))
```

```
torch.Size([3, 4]) -> torch.Size([3, 2])
torch.Size([2, 4]) torch.Size([2]) 10
```

`Linear(4, 2)` 的权重是 `(2, 4)`——**输出维度在前**。这是新手最常搞反的一处（看到 `(4,2)` 的矩阵乘就对不上）。参数量 `4*2 + 2 = 10`。

`no_grad` 这件事我要说得准确一点：

```python
print(type((x @ x).grad_fn).__name__)     # MmBackward0
with torch.no_grad():
    print((x @ x).grad_fn)                # None
```

512×512 矩阵乘 10 次，带图 18ms vs no_grad 17ms，**1.00~1.16x**（三次测量）。也就是说：**`no_grad` 省的主要是内存，不是时间**。

为什么还要用？因为训练时每一步的中间激活都挂在图上不释放，batch 翻倍、层数翻倍，内存是乘法增长。推理不 `no_grad`，等于为一个你永远不会做的反向传播留着所有中间值——短跑看不出来，长跑就是 OOM。

#### G.7.3 `tiktoken`：别用 `len(text)` 估 token

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
for s in ["hello world", "你好，世界", "def f(x): return x+1"]:
    print(len(enc.encode(s)), enc.encode(s))

text = "这是一段用来估算成本的文本。" * 50
n = len(enc.encode(text))
print(len(text), "字 ->", n, "token")
```

```
2 [15339, 1917]
6 [57668, 53901, 3922, 3574, 244, 98220]
8 [755, 282, 2120, 1680, 471, 865, 10, 16]
700 字 -> 750 token
```

同一句"你好，世界"：5 个汉字 → **6 个 token**（一个汉字常占 1~3 token，`，` 和 `世` 这类常见字各占 1）。英文 `hello world` 是 2 token。

估算 API 成本必须用 `encode` 而不是 `len`：`700 字 → 750 token`，按 `$0.15/1M` 算，100 万次调用约 **$112.50**。用 `len(text)` 估会差 7%，量大了就是真金白银。

`tiktoken` 的编码器要跟模型对齐（`cl100k_base` 是 GPT-4 系，`o200k_base` 是新模型），选错编码器算出来的 token 数不对，而且**不报错**。

### G.8 依赖管理：lock 文件不是可选项

| 做法 | 后果 |
| --- | --- |
| `pip install 一个包` 不写进依赖清单 | 别人跑不起来，你也说不清线上装了什么 |
| 不 pin 版本（`requests>=2`） | 上游一次破坏性更新，你的构建明天就红 |
| 有 `requirements.txt` 没有 lock | "我这儿能跑"成为常态 |
| 用 `uv` / `poetry` 且提交 lock 文件 | 可复现，CI 与本地一致 |

现代写法是 `pyproject.toml` + lock：

```toml
[project]
name = "task-api"
requires-python = ">=3.12"
dependencies = [
  "fastapi==0.166.0",
  "pydantic==2.14.4",
  "sqlalchemy==2.1.10",
]

[dependency-groups]
dev = ["pytest==9.2.0", "ruff==0.14.4"]
```

要点：**运行时依赖写精确版本**（`==`），`dev` 依赖分组隔离（生产镜像不装 `pytest`），`requires-python` 写清楚（不同 minor 版本的 C 扩展 wheel 不一样）。

`>=` 只适合"库"——你发布给别人用的包必须放宽版本，否则会和别人的依赖冲突；**应用**必须锁死。这个区分很多人搞反。

最低要求：**依赖清单 + 精确版本 + lock 文件，三者都要进版本库。** 这一条比选哪个库重要十倍。

### G.9 这些库什么时候会反咬你

| 现象 | 真实原因 | 处理 |
| --- | --- | --- |
| 升级一个库，测试全红 | 它悄悄改了默认值（如 `Enum.create_constraint` 默认 `False`） | 升级前读 CHANGELOG 的 "Breaking"；升级后跑全量测试 |
| 依赖装不上 | 二进制轮子没有你的平台/Python 版本 | 优先纯 Python 库，或用 `uv` 试多个版本解析 |
| 启动变慢 | 顶层 `import` 了一个巨大的库 | 挪进函数内延迟导入（`import` 本身是 IO） |
| 内存越跑越大 | 库内部有全局缓存（`lru_cache`、连接池） | 显式设上限，定期重启，或换有界实现 |
| 类型检查报一堆错 | 库没带 `py.typed` | 加 `ignore_missing_imports`，或换带类型标注的库 |

最后一条判据：**选库时先看它有没有 `py.typed`**。有，说明作者认真对待类型；没有，你在 mypy 下会一直和它打架。

还有一类"反咬"是**沉默的**，比报错更贵：

- `Enum(create_constraint=False)` → 枚举约束从来没生成，脏数据静默入库（第 11 课实测）。
- `zipfile.extractall(filter=...)` → 参数不存在，`TypeError`，但你如果照抄了某个博客的代码，可能连这个都没测过。
- `autoretry_for` 在 eager 模式下只跑一次 → 单测全绿，上线才发现重试没生效（本附录 G.4.2 实测）。

判据很简单：**任何"我以为它默认会做"的行为，都用 `inspect.signature` 或一行实验验一遍。** 这一章所有示例存在的意义就是这个。

---


## 结语

这条主线是一条**从"能写"到"改不坏"**的路：

```
语法迁移（能跑）
  → 函数与对象（能组织）
    → 工程化（能被别人改）
      → 并发（能扛住量）
        → 标准库（能独立解决问题）
          → 实战（能交付）
```

Kotlin 给你的最大资产不是语法，而是**对类型和结构的洁癖**。这份洁癖在 Python 里不会自动生效——语言不强制你，工具链才强制你。所以第 4 课那三件套（ruff + mypy + pytest）比任何语法技巧都重要。

**最后一句话**：Python 的简单是表面的，它的复杂度藏在"同一个问题有五种写法，其中四种能跑但会被同事骂"里。这份讲义能帮你避开大部分，剩下的靠读别人的代码——包括标准库的代码。

---

*讲义版本 1.0 · 基于 Python 3.13 · 所有标注数字均为实跑结果*
