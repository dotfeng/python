"""13.7 日志不要阻塞请求线程：QueueHandler + QueueListener。

场景很常见：日志写到慢设备（机械盘、网络盘、被限流的采集器），
每次 emit 要几毫秒。同步写的话，这几毫秒直接加在请求延迟上。
QueueHandler 把「写」推到后台线程，请求线程只做一次入队。

跑法： python async_log.py
"""
from __future__ import annotations

import logging
import logging.handlers
import queue
import sys
import threading
import time

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", line_buffering=True)


def section(title: str) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")


IO_COST = 0.002      # 每次真实写入 2ms（模拟慢盘 / 被限流的采集器）
N = 200


class SlowHandler(logging.Handler):
    """模拟慢速 sink：每次 emit 睡 2ms，再把字节数累加。"""

    def __init__(self) -> None:
        super().__init__()
        self.bytes_written = 0
        self.calls = 0
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        time.sleep(IO_COST)
        msg = self.format(record)
        with self._lock:
            self.bytes_written += len(msg.encode("utf-8")) + 1
            self.calls += 1


def make_logger(name: str, handler: logging.Handler) -> logging.Logger:
    lg = logging.getLogger(name)
    lg.handlers = [handler]
    lg.propagate = False
    lg.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(message)s"))
    return lg


def sync_demo() -> tuple[float, SlowHandler]:
    section(f"同步写：{N} 条日志，每条模拟 {IO_COST * 1e3:.0f}ms 的 IO")
    h = SlowHandler()
    lg = make_logger("sync", h)
    t0 = time.perf_counter()
    for i in range(N):
        lg.info("order o-%04d created amount=%.2f", i, 99.5)
    elapsed = time.perf_counter() - t0
    print(f"  调用方被阻塞 {elapsed * 1e3:.1f} ms，平均每条 {elapsed / N * 1e3:.2f} ms")
    print(f"  handler 实际写入 {h.calls} 次 / {h.bytes_written} 字节")
    print("  → 这 {:.1f}ms 就是压在请求延迟里的时间。".format(elapsed * 1e3))
    return elapsed, h


def queue_demo() -> tuple[float, float, SlowHandler]:
    section(f"QueueHandler：同样 {N} 条，请求线程只入队")
    h = SlowHandler()
    q: queue.SimpleQueue = queue.SimpleQueue()
    qh = logging.handlers.QueueHandler(q)
    lg = make_logger("queued", qh)

    listener = logging.handlers.QueueListener(q, h, respect_handler_level=True)
    listener.start()

    t0 = time.perf_counter()
    for i in range(N):
        lg.info("order o-%04d created amount=%.2f", i, 99.5)
    enqueue_elapsed = time.perf_counter() - t0

    # 等队列排空（真实服务里不需要等，这里只是为了量出后台总耗时）
    while not q.empty():
        time.sleep(0.001)
    time.sleep(IO_COST * 2)   # 给最后一条留出处理时间
    drain_elapsed = time.perf_counter() - t0
    listener.stop()

    print(f"  调用方被阻塞 {enqueue_elapsed * 1e3:6.1f} ms，平均每条 {enqueue_elapsed / N * 1e6:.1f} µs")
    print(f"  后台写完共 {drain_elapsed * 1e3:6.1f} ms（{h.calls} 条 / {h.bytes_written} 字节）")
    per_sync, per_queue = sync_time / N, enqueue_elapsed / N
    print(f"  → 每条对比：同步 {per_sync * 1e6:.0f} µs vs 入队 {per_queue * 1e6:.1f} µs，"
          f"约 {per_sync / max(per_queue, 1e-9):.0f} 倍（用「每条」比用「总额」稳，总额会随抖动翻倍）")
    print(f"  → 但**总时间没变少**（后台还是那 {drain_elapsed * 1e3:.0f}ms）。")
    print("    队列只是把等待从「请求线程」挪到了「后台线程」——延迟从请求上消失了，成本没有消失。")
    return enqueue_elapsed, drain_elapsed, h


def overflow_demo() -> None:
    section("队列的代价：写入跟不上就会丢（或者内存涨）")
    h = SlowHandler()
    q: queue.Queue = queue.Queue(maxsize=20)   # 有界队列，满了就丢
    qh = logging.handlers.QueueHandler(q)
    lg = make_logger("bounded", qh)
    listener = logging.handlers.QueueListener(q, h)
    listener.start()

    dropped = 0
    t0 = time.perf_counter()
    for i in range(500):
        try:
            q.put_nowait(qh.prepare(lg.makeRecord(
                "bounded", logging.INFO, __file__, 0, f"burst {i}", None, None)))
        except queue.Full:
            dropped += 1
    produce_elapsed = time.perf_counter() - t0
    while not q.empty():
        time.sleep(0.001)
    time.sleep(IO_COST * 2)
    listener.stop()
    print(f"  塞 500 条进 maxsize=20 的队列，耗时 {produce_elapsed * 1e3:.1f}ms，丢弃 {dropped} 条，实际写 {h.calls} 条")
    print("  → 队列满了必须有个策略：丢、阻塞、还是降级采样。假装没这回事，就是内存慢慢涨到 OOM。")
    print("  真实选择：审计日志用阻塞（不能丢），调试日志用丢弃（丢了无所谓）。")


if __name__ == "__main__":
    sync_time, _ = sync_demo()
    queue_demo()
    overflow_demo()
    print("\n完成。")
