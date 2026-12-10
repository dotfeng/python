"""限流三件套：固定窗口 / 滑动窗口 / 令牌桶。

用**注入的时钟**跑，不 sleep —— 这样边界行为能精确复现，不用等真实时间。

要证明的事：固定窗口在"窗口交界处"会放行 2 倍流量。
一个每秒 5 次的限制，在 0.9s 和 1.1s 各来 5 个请求，能过 10 个。
"""

import time

import fakeredis

LIMIT = 5
WINDOW = 1.0

# 到达时刻：0.99s 来 5 个，1.01s 来 5 个 —— 全部落在固定窗口的交界处
ARRIVALS = [0.99] * 5 + [1.01] * 5


# ---------- 1. 固定窗口 ----------

def fixed_window(r: fakeredis.FakeRedis, now: float) -> bool:
    key = f"rl:fixed:{int(now // WINDOW)}"
    pipe = r.pipeline()
    pipe.incr(key)
    pipe.expire(key, int(WINDOW) + 1)   # 要 > 窗口，否则 key 提前消失
    n, _ = pipe.execute()
    return n <= LIMIT


# ---------- 2. 滑动窗口（zset） ----------

def sliding_window(r: fakeredis.FakeRedis, now: float, member: str) -> bool:
    key = "rl:sliding"
    pipe = r.pipeline()
    pipe.zremrangebyscore(key, 0, now - WINDOW)      # 清掉窗口外的
    pipe.zcard(key)
    pipe.zadd(key, {member: now})
    pipe.expire(key, int(WINDOW) + 1)
    _, n, _, _ = pipe.execute()
    return n < LIMIT


# ---------- 3. 令牌桶（Lua，原子） ----------

TOKEN_BUCKET_LUA = """
local key   = KEYS[1]
local rate  = tonumber(ARGV[1])   -- 每秒补充
local cap   = tonumber(ARGV[2])   -- 桶容量
local now   = tonumber(ARGV[3])

local data  = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(data[1])
local ts     = tonumber(data[2])
if tokens == nil then tokens = cap; ts = now end

local delta = math.max(0, now - ts)
tokens = math.min(cap, tokens + delta * rate)

local allowed = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
end
redis.call('HMSET', key, 'tokens', tokens, 'ts', now)
redis.call('EXPIRE', key, 3600)
return allowed
"""


def token_bucket(r: fakeredis.FakeRedis, now: float) -> bool:
    return bool(r.eval(TOKEN_BUCKET_LUA, 1, "rl:tb", LIMIT, LIMIT, now))


def run(algo) -> list[bool]:
    r = fakeredis.FakeRedis()
    out = []
    for i, t in enumerate(ARRIVALS):
        if algo is sliding_window:
            out.append(algo(r, t, f"req{i}"))
        elif algo is token_bucket:
            out.append(algo(r, t))
        else:
            out.append(algo(r, t))
    return out


def span_count(passed: list[bool], lo: float, hi: float) -> int:
    return sum(1 for t, ok in zip(ARRIVALS, passed) if lo <= t <= hi and ok)


def main() -> None:
    print(f"规则：每 {WINDOW}s 最多 {LIMIT} 次；到达模式 "
          f"0.99s×5 / 1.01s×5（正好跨窗口边界）\n")
    print(f"{'算法':<14}{'总放行':>7}{'0.99~1.01s 内放行':>18}  说明")
    print("-" * 74)
    for name, algo, note in [
        ("固定窗口", fixed_window, "窗口交界处换桶，等于双倍"),
        ("滑动窗口", sliding_window, "任意 1s 内都不超限"),
        ("令牌桶", token_bucket, "允许短突发，但受桶容量约束"),
    ]:
        passed = run(algo)
        burst = span_count(passed, 0.99, 1.01)
        print(f"{name:<14}{sum(passed):>7}{burst:>18}  {note}")

    print("\n结论：固定窗口实现最省事，但交界处能超发到 2 倍；")
    print("      滑动窗口最严格，代价是要维护 zset（每请求一次写 + 一次范围删）；")
    print("      令牌桶保留突发能力，是对外 API 最常用的选择。")


if __name__ == "__main__":
    main()
