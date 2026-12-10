"""第 9 课 · LLM 的三个可计算机制：分词、注意力、采样。

全部用标准库 + numpy + tiktoken 真实计算，不调用任何 API。
运行：cd lesson9_llm && python mechanics.py
"""

from __future__ import annotations

import math
import time

import numpy as np
import tiktoken

SEP = "=" * 68


# ---------------------------------------------------------------- 1. 分词
def section_tokens() -> None:
    print(SEP)
    print("1. 分词：LLM 眼里没有字符，只有 token")
    print(SEP)

    enc = tiktoken.get_encoding("cl100k_base")  # GPT-4 / text-embedding-3 用这个

    samples = {
        "英文": "The quick brown fox jumps over the lazy dog.",
        "中文": "那只敏捷的棕色狐狸跳过了懒狗。",
        "Kotlin": "fun main() { println(listOf(1, 2, 3).map { it * 2 }) }",
        "Python": "def main(): print([x * 2 for x in [1, 2, 3]])",
        "JSON": '{"status": "todo", "priority": 2}',
    }

    print(f"{'样本':<8}{'字符':>6}{'token':>7}{'token/字符':>12}")
    for name, text in samples.items():
        n_char = len(text)
        n_tok = len(enc.encode(text))
        print(f"{name:<8}{n_char:>6}{n_tok:>7}{n_tok / n_char:>12.2f}")

    print("\n同一个意思，中英 token 数差多少：")
    for en, zh in [
        ("Hello, world!", "你好，世界！"),
        ("Please summarize this document.", "请总结这份文档。"),
        ("The task has been completed.", "任务已完成。"),
    ]:
        a, b = len(enc.encode(en)), len(enc.encode(zh))
        print(f"  {en:<34} {a:>2} tok   |   {zh:<12} {b:>2} tok   →  {b / a:.1f}x")

    print("\n切分实况（注意空格粘在词上，以及中文被切成字节碎片）：")
    text = "Kotlin 的 lambda 比 Python 的更啰嗦"
    ids = enc.encode(text)
    for tid in ids:
        raw = enc.decode_single_token_bytes(tid)
        try:
            shown = repr(raw.decode("utf-8"))
        except UnicodeDecodeError:
            shown = f"<半个汉字 {raw.hex()}>"     # 一个汉字被拆到两个 token 里
        print(f"  id={tid:<7} {shown:<22} bytes={raw!r}")

    print("\nBPE 的核心：高频序列被合并成一个 token")
    for s in ["a b c", "abc", "abcdefgh", " abcdefgh"]:
        print(f"  {s!r:<14} → {len(enc.encode(s))} token")


# ---------------------------------------------------------------- 2. 注意力
def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """数值稳定版：先减去每行最大值，避免 exp 溢出。"""
    e = np.exp(x - x.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


def attention(q: np.ndarray, k: np.ndarray, v: np.ndarray, causal: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """单头缩放点积注意力。q/k/v 形状 (n, d)。返回 (输出, 权重矩阵)。"""
    d = q.shape[-1]
    scores = q @ k.T / math.sqrt(d)          # (n, n) 两两相关度
    if causal:
        # 上三角填 -inf：位置 i 只能看到 <= i 的 token
        mask = np.triu(np.full_like(scores, -np.inf), k=1)
        scores = scores + mask
    weights = softmax(scores)                # 每行归一化
    return weights @ v, weights


def section_attention() -> None:
    print("\n" + SEP)
    print("2. 注意力：一次矩阵乘法决定「该看谁」")
    print(SEP)

    tokens = ["猫", "狗", "鱼", "跑", "吃", "快"]
    # 4 维手写语义空间：维度 = [动物性, 犬科, 水生, 动作]
    # 猫狗语义接近 → 它们的向量点积应该大，注意力应该互相高
    emb = np.array([
        [1.0, 0.0, 0.0, 0.0],   # 猫
        [1.0, 0.9, 0.0, 0.0],   # 狗
        [1.0, 0.0, 0.9, 0.0],   # 鱼
        [0.0, 0.0, 0.0, 1.0],   # 跑
        [0.0, 0.0, 0.0, 0.9],   # 吃
        [0.0, 0.0, 0.0, 0.2],   # 快
    ])

    out, w = attention(emb, emb, emb, causal=True)

    print("注意力权重矩阵（行=查询，列=被看的 token）：")
    print("        " + "".join(f"{t:>8}" for t in tokens))
    for i, t in enumerate(tokens):
        cells = "".join(f"{w[i, j]:>8.3f}" for j in range(len(tokens)))
        print(f"  {t:<6}{cells}")

    print("\n每行和（必须为 1.000，这是 softmax 的保证）：")
    print("  ", [round(float(s), 4) for s in w.sum(axis=1)])

    print("\n因果掩码的证据（位置 i 看不到 i 之后的 token）：")
    for i in (0, 2, 5):
        future = w[i, i + 1:]
        print(f"  第 {i} 行对未来的权重 = {[round(float(x), 6) for x in future] or '（已是最后）'}")

    print("\n第 1 行（'狗'）看到 '猫' 的权重 = "
          f"{w[1, 0]:.3f}，看到 '跑' 的权重 = {w[1, 3]:.3f}")
    print("  → 语义越接近，注意力越大。这就是 'attention is all you need' 的全部。")

    print("\n『猫』这一行（无掩码版本）会额外关注谁：")
    _, w_full = attention(emb, emb, emb, causal=False)
    for j, t in enumerate(tokens):
        if j > 0:
            print(f"  → {t}: {w_full[0, j]:.3f}")


def section_attention_cost() -> None:
    print("\n" + SEP)
    print("3. 为什么上下文翻倍，成本翻四倍")
    print(SEP)

    print(f"{'seq_len':>8}{'score 矩阵':>14}{'耗时(ms)':>11}{'显存/内存(MB)':>16}")
    for n in (128, 512, 1024, 2048, 4096):
        q = np.random.default_rng(0).standard_normal((n, 64)).astype(np.float32)
        t0 = time.perf_counter()
        for _ in range(3):
            attention(q, q, q, causal=True)
        dt = (time.perf_counter() - t0) / 3 * 1000
        cells = n * n
        mem = cells * 4 / 1024 / 1024          # float32
        print(f"{n:>8}{f'{n}x{n}':>14}{dt:>11.1f}{mem:>16.1f}")

    print("\n注意增长比：")
    print("  seq 128 → 512  (4x)   score 元素 16 倍")
    print("  seq 512 → 2048 (4x)   score 元素 16 倍")
    print("  这就是为什么长上下文贵，也是 FlashAttention / KV cache 存在的理由。")


# ---------------------------------------------------------------- 4. 采样
def sample(logits: np.ndarray, temperature: float = 1.0, top_k: int | None = None,
           top_p: float | None = None, rng: np.random.Generator | None = None) -> tuple[int, np.ndarray]:
    """返回 (选中的下标, 处理后并重标定的概率分布)。"""
    rng = rng or np.random.default_rng(0)
    z = logits / max(temperature, 1e-6)

    if top_k is not None:
        kth = np.sort(z)[-top_k]
        z = np.where(z < kth, -np.inf, z)

    p = softmax(z)

    if top_p is not None:
        order = np.argsort(-p)
        cum = np.cumsum(p[order])
        # 保留累计概率首次 >= top_p 的最小集合
        keep = order[: int(np.searchsorted(cum, top_p) + 1)]
        mask = np.full_like(p, False)
        mask[keep] = True
        p = np.where(mask, p, 0.0)
        p = p / p.sum()

    idx = int(rng.choice(len(p), p=p))
    return idx, p


def coverage(logits: np.ndarray, top_p: float) -> tuple[int, float]:
    """顶层 top_p 截断在『重标定之前』覆盖了多少原始概率质量。"""
    p = softmax(logits)
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    n = int(np.searchsorted(cum, top_p) + 1)
    return n, float(cum[n - 1])


def section_sampling() -> None:
    print("\n" + SEP)
    print("4. 采样：temperature / top_k / top_p 到底改了什么")
    print(SEP)

    vocab = ["的", "了", "是", "我", "他", "猫", "狗", "跑", "。", "很"]
    logits = np.array([6.2, 5.8, 5.1, 4.9, 4.6, 3.8, 3.5, 2.1, 1.4, 0.3])

    def entropy(p: np.ndarray) -> float:
        nz = p[p > 0]
        return float(-(nz * np.log(nz)).sum())

    print("原始 logits:", dict(zip(vocab, logits.round(1))))

    print(f"\n{'temperature':>12}{'非零候选':>10}{'熵':>8}   前 3 概率")
    for t in (0.2, 0.7, 1.0, 1.5, 2.5):
        _, p = sample(logits, temperature=t)
        top3 = " ".join(f"{vocab[i]}={p[i]:.2f}" for i in np.argsort(-p)[:3])
        print(f"{t:>12}{int((p > 1e-9).sum()):>10}{entropy(p):>8.3f}   {top3}")

    print("\ntemperature → 0 时退化成贪心（argmax），完全确定：")
    for t in (0.01, 0.001):
        _, p = sample(logits, temperature=t)
        print(f"  T={t}: 概率最大项 {vocab[int(p.argmax())]} = {p.max():.6f}")

    print("\ntop_k 固定砍掉尾巴，非零候选数恒为 k：")
    for k in (1, 3, 5):
        _, p = sample(logits, top_k=k)
        print(f"  top_k={k}: 非零 {int((p > 0).sum())} 项, 最小概率 {p[p > 0].min():.4f}")

    print("\ntop_p 是『累计概率』截断，候选数随分布形状自适应：")
    for pp in (0.5, 0.9, 0.99):
        n, mass = coverage(logits, pp)
        print(f"  top_p={pp}: 保留 {n} 项, 截断前覆盖原始概率质量 {mass:.4f}")

    print("\ntop_p 自适应的证据（两个形状不同的分布，同样 top_p=0.9）：")
    sharp = np.array([10.0, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])
    flat = np.array([2.0, 1.9, 1.8, 1.7, 1.6, 1.5, 1.4, 1.3, 1.2, 1.1])
    for name, lg in (("尖锐分布", sharp), ("平坦分布", flat)):
        _, p = sample(lg, top_p=0.9)
        print(f"  {name}: 保留 {int((p > 0).sum())} 项")

    print("\n贪心解码的经典翻车（确定性 = 必然复读）：")
    logits_loop = np.array([3.0, 2.9, 2.8, 2.7, 2.6, 2.5, 2.4, 2.3, 2.2, 2.1])
    greedy = []
    for _ in range(8):
        idx, _ = sample(logits_loop, temperature=0.001)
        greedy.append(vocab[idx])
    print("  T=0.001 连续 8 次采样 →", "".join(greedy))
    print("  真实模型里这会变成「好的好的好的好的…」——这就是重复惩罚的来源。")


if __name__ == "__main__":
    section_tokens()
    section_attention()
    section_attention_cost()
    section_sampling()
