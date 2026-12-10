# Python 学习讲义

写给 Kotlin 开发者的十三课体系，从语法迁移一路写到数据库、缓存与可观测性。

- 在线版：**https://p.fengg.net**
- `index.html` 是自包含的单文件页面（CSS、JS、代码高亮全部内联，不依赖任何 CDN），下载后断网也能打开
- `Python学习讲义.md` 是源文件，HTML 由它生成

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `index.html` | 讲义本体（由 `build_html.py` 从 md 生成，即在线站点首页） |
| `Python学习讲义.md` | 讲义 Markdown 源文件 |
| `build_html.py` | 生成脚本，零第三方依赖 |
| `lesson2_functions.py` / `lesson3_oop.py` / `lesson5_concurrency.py` / `review_l1.py` | 第 2、3、5 课与复习课的独立示例 |
| `lesson4_project/` | 第 4 课：包结构、依赖、测试（`src/shop` + `tests`） |
| `lesson6_project/` | 第 6 课：只用标准库写的日志扫描 CLI（`logscan`，`python -m logscan`） |
| `lesson7_api/` | 第 7 课：FastAPI 分层后端（`app` + `tests` + `Dockerfile`） |
| `lesson8_crawler/` | 第 8 课：爬虫与本地脚本，含示例站点 `site/`、抓取产物 `out/` |
| `lesson9_llm/` | 第 9 课：LLM 客户端、RAG、Agent（全部离线可跑，含 mock 服务） |
| `lesson10_finetune/` | 第 10 课：LoRA 计算、量化演示、本地推理服务，含微型权重 `tiny_base.pt` |
| `lesson11_db/` | 第 11 课：SQLAlchemy 仓储、Alembic 迁移、FastAPI 集成与测试 |
| `lesson12_cache/` | 第 12 课：缓存层、缓存击穿与一致性、限流、Celery 队列 |
| `lesson13_obs/` | 第 13 课：日志、结构化字段、上下文传递、链路追踪 |
| `第N课-*.md` | 第 8—13 课的单课讲义，与正文同源 |

## 阅读

双击 `index.html` 即可，左侧有目录，右上角可切换深浅色。

## 重新生成讲义

```bash
python build_html.py     # 读 Python学习讲义.md，输出 index.html
```

脚本只用标准库，不装任何东西；改 md 后重跑一次即可。

## 跑里面的代码

各课依赖不同，按需安装：

```bash
# 第 4 课（无运行时依赖，只需 pytest / mypy / ruff）
cd lesson4_project && uv sync --group dev && uv run pytest

# 第 7 课（FastAPI）
cd lesson7_api && uv sync --group dev && uv run pytest
uv run uvicorn app.main:app --reload

# 第 9 课（numpy、tiktoken）
cd lesson9_llm && pip install -r requirements.txt

# 第 11 课需要 sqlalchemy / fastapi / alembic / pytest
# 第 12 课的 Celery 部分需要 redis 与 celery
```

第 2、3、5、6 课和 `lesson8_crawler`、`lesson13_obs` 都只用标准库，`python 文件名` 直接跑。

## 说明

讲义中标注了具体数字的输出均来自本机实际运行；少数无法验证的部分（FastAPI 的 HTTP 层、PyInstaller 打包）在正文里单独注明。
