"""任务队列：Celery 的三个真问题。

1. 重试到底重试了几次、什么时候放弃（eager 模式，语义完全真实）
2. 重复投递怎么不重复执行（幂等键，用 Redis SETNX）
3. 异步到底省了谁的时间（投递 vs 消费，实测两个数）

broker 用 kombu 的 memory transport，worker 用 celery.contrib.testing.start_worker
起在**本进程**里 —— 所以「真实 worker 消费」这一环是真的，
但「跨机器网络延迟」这一环在这台机器上不存在，讲义里会标明。
"""

import time
from collections import Counter

import fakeredis
from celery import Celery
from celery.contrib.testing.worker import start_worker
from celery.exceptions import MaxRetriesExceededError

REDIS = fakeredis.FakeRedis()
ATTEMPTS: Counter[str] = Counter()
EXECUTED: list[str] = []


def make_app(eager: bool) -> Celery:
    app = Celery(
        f"lesson12-{'eager' if eager else 'real'}",
        broker="memory://",
        backend="cache+memory://",
    )
    app.conf.update(
        task_always_eager=eager,
        task_eager_propagates=False,
        task_default_queue="celery",
        worker_concurrency=1,
    )
    return app


# ---------- 任务定义（挂在一个"模板 app"上，两个 app 复用同一份逻辑） ----------

eager_app = make_app(True)


@eager_app.task(bind=True, max_retries=2, default_retry_delay=0)
def flaky(self, key: str, fail_times: int) -> str:
    """前 fail_times 次失败，之后成功 —— 用来数重试。"""
    ATTEMPTS[key] += 1
    if ATTEMPTS[key] <= fail_times:
        raise self.retry(exc=RuntimeError(f"第 {ATTEMPTS[key]} 次失败"), countdown=0)
    return f"ok after {ATTEMPTS[key]} attempts"


@eager_app.task(bind=True, max_retries=0)
def always_fail(self, key: str) -> str:
    ATTEMPTS[key] += 1
    raise ValueError("永远失败")


@eager_app.task
def process_order(order_id: str) -> str:
    """幂等任务：同一个 order_id 只真正执行一次。"""
    fresh = REDIS.set(f"idem:order:{order_id}", "1", nx=True, ex=3600)
    if not fresh:
        return "skipped-duplicate"
    EXECUTED.append(order_id)
    return "executed"


@eager_app.task
def work(n: int) -> int:
    time.sleep(0.05)          # 模拟一次 50ms 的外部调用
    return n * n


def exp_retry() -> None:
    print("1) 重试语义（eager，语义与真实 broker 一致）")
    r = flaky.delay("k1", 2)
    print(f"   失败 2 次后成功：{r.get()}，总尝试 {ATTEMPTS['k1']} 次")

    r2 = flaky.delay("k2", 5)          # 失败次数 > max_retries
    try:
        r2.get()
        print("   没抛异常（不应该）")
    except MaxRetriesExceededError as e:
        print(f"   超过 max_retries=2 → {type(e).__name__}，总尝试 {ATTEMPTS['k2']} 次")
    except Exception as e:
        # eager 模式下，带 exc= 的 retry 超限抛的是**原异常**，不是 MaxRetriesExceededError
        print(f"   超过 max_retries=2 → {type(e).__name__}: {e}，"
              f"总尝试 {ATTEMPTS['k2']} 次")

    r3 = always_fail.delay("k3")
    print(f"   max_retries=0 的失败任务：状态={r3.state}，"
          f"异常={type(r3.result).__name__ if r3.result else None}")


def exp_idempotent() -> None:
    print("\n2) 幂等：同一个订单投递 3 次")
    for _ in range(3):
        process_order.delay("ORDER-1")
    print(f"   真正执行 {EXECUTED.count('ORDER-1')} 次，"
          f"另外 {3 - EXECUTED.count('ORDER-1')} 次被幂等键挡掉")
    print("   关键：幂等键必须由**业务 id** 生成，而且要在任务开头就抢占；")
    print("        放在任务结尾 set 是无效的 —— 那时候活已经干完了。")


def exp_throughput() -> None:
    print("\n3) 异步省了谁的时间（真实 worker，本进程内存 broker）")
    real_app = make_app(False)
    # 把任务注册到真实 app 上
    real_work = real_app.task(name="work")(work.run)

    with start_worker(real_app, perform_ping_check=False, pool="solo", loglevel="ERROR"):
        n = 100
        t0 = time.perf_counter()
        results = [real_work.delay(i) for i in range(n)]
        t_submit = time.perf_counter() - t0

        t1 = time.perf_counter()
        for r in results:
            r.get(timeout=60)
        t_total = time.perf_counter() - t1

    per = 0.05 * 1000
    print(f"   投递 {n} 个任务耗时 {t_submit * 1000:.1f} ms "
          f"（{t_submit / n * 1000:.3f} ms/个）")
    print(f"   消费完全部耗时 {t_total * 1000:.0f} ms（并发 1，每个任务 {per:.0f} ms）")
    print(f"   吞吐 ≈ {n / (t_total + t_submit):.1f} 任务/秒；"
          f"理论上限 {1000 / per:.0f} 任务/秒")
    print("   → 投递几乎免费，消费严格受 worker 数量 × 单任务耗时限制。")
    print("     加 worker 才是扩容手段，把任务写得更快是另一条。")


def main() -> None:
    exp_retry()
    exp_idempotent()
    exp_throughput()


if __name__ == "__main__":
    main()
