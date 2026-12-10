"""迁移实测：升降级是否真的可逆，以及"忘记迁移"会怎么炸。

四个动作：
1. `upgrade head`  → 建库
2. `downgrade -1`  → 0002 回退，notes 列应消失
3. 在 0001 上跑一次 ORM 查询 → 应当报 no such column: tasks.notes
4. `upgrade head` 再跑一次 → 恢复
5. 对比"迁移建出来的库"和"create_all 建出来的库" → 看漂移
"""

import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from app.db import make_engine, make_session_factory, prepare_schema
from app.repo_sql import SqlTaskRepo


def alembic(db: Path, *args: str) -> str:
    r = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**__import__("os").environ, "TASK_DB_URL": f"sqlite:///{db.as_posix()}"},
    )
    return (r.stdout + r.stderr).strip().splitlines()[-1]


def schema(db: Path) -> tuple[list[tuple], list[str]]:
    c = sqlite3.connect(db)
    cols = [(r[1], r[2], r[3], r[4]) for r in c.execute("PRAGMA table_info(tasks)")]
    idx = sorted(r[0] for r in c.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='tasks'"
    ))
    c.close()
    return cols, idx


def probe(db: Path) -> str:
    """用应用代码去查表 —— 这才是真实受害者。"""
    repo = SqlTaskRepo(make_session_factory(make_engine(f"sqlite:///{db.as_posix()}")))
    try:
        return f"查询成功，{len(repo.list(None, 10, 0))} 行"
    except Exception as exc:
        text = str(exc).split("[SQL")[0].strip()
        return f"{type(exc).__name__}: {text}"


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="mig_"))
    db = tmp / "migrated.db"

    print("1) upgrade head  ->", alembic(db, "upgrade", "head"))
    cols, idx = schema(db)
    print("   列:", [c[0] for c in cols])
    print("   索引:", idx)

    print("2) downgrade -1  ->", alembic(db, "downgrade", "-1"))
    cols, _ = schema(db)
    print("   列:", [c[0] for c in cols])

    print("3) 在 0001 上跑 ORM 查询 ->", probe(db))

    print("4) upgrade head  ->", alembic(db, "upgrade", "head"))
    print("   再次查询 ->", probe(db))

    # 5) 漂移检查
    db2 = tmp / "createall.db"
    prepare_schema(make_engine(f"sqlite:///{db2.as_posix()}"), reset=True)
    mig_cols, mig_idx = schema(db)
    ca_cols, ca_idx = schema(db2)
    print("5) 迁移 vs create_all")
    same_idx = mig_idx == ca_idx
    print(f"   索引一致: {same_idx}  {mig_idx}")
    diff = 0
    for m, c in zip(mig_cols, ca_cols, strict=False):
        if m != c:
            diff += 1
            print(f"   列 {m[0]}: 迁移={m} / create_all={c}")
    print(f"   列数 {len(mig_cols)} vs {len(ca_cols)}，字段定义有差异的列: {diff} 个")


if __name__ == "__main__":
    main()
