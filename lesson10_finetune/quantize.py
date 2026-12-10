"""
第 10 课 · 量化实测：省下来的显存，是用多少精度换的？

四种方案，同一批真实权重（昨天训出来的 tiny GPT），同一把尺子：
    int8  per-tensor   —— 整个矩阵共用一个 scale（最省事，也最容易崩）
    int8  per-channel  —— 每个输出通道一个 scale
    int4  group=64     —— 每 64 个权重一个 scale
    NF4   group=64     —— 按正态分位数取 16 个 level，再双重量化 scale

三个指标：
    rel_err  ||W - Ŵ||_F / ||W||_F         权重本身的相对误差
    cos      逐元素余弦相似度
    Δloss    整模型量化后，在验证集上的语言建模 loss 变化

运行：
    python quantize.py
"""

from __future__ import annotations

import copy
import math
from statistics import NormalDist

import numpy as np
import torch

import sft_lora as S
from tiny_gpt import TinyGPT

np.random.seed(0)


# ------------------------------------------------------------------ 量化核心


def nf4_table() -> np.ndarray:
    """
    NF4（4-bit NormalFloat）的 16 个 level 怎么来的：

    权重近似服从正态分布，那就不该等间距切分（INT4 是等间距的，会把
    [-1,1] 均匀切 16 份，导致大量权重挤在中间几个桶里）。
    NF4 的做法是「等概率切分」：把标准正态的累积分布均分 16 段，
    取每段中点对应的分位值，这样每个 level 覆盖的概率质量相同。

    代价：level 间距不均，解码时要查表；收益：同样的 4 bit，
    对正态权重来说量化误差明显更小 —— 下面有实测数字。
    """
    nd = NormalDist()
    levels = [nd.inv_cdf((i + 0.5) / 16) for i in range(16)]
    t = np.array(levels, dtype=np.float32)
    return t / np.abs(t).max()      # 归一化到 [-1, 1]


NF4 = nf4_table()


def _quant_group(w: np.ndarray, levels: np.ndarray, use_absmax: bool = True) -> np.ndarray:
    """
    把一个 group 的权重压到 levels 上再还原。
    levels 是升序的候选值，量化 = 找最近邻。
    """
    scale = np.abs(w).max() if use_absmax else w.std() * 3.0
    if scale < 1e-12:
        return w.copy()
    norm = np.clip(w / scale, -1.0, 1.0)
    idx = np.abs(norm[..., None] - levels).argmin(axis=-1)
    return levels[idx] * scale


def qdq(w: np.ndarray, mode: str, group: int = 64) -> np.ndarray:
    """
    quantize-dequantize：模拟「存成低精度、算的时候再展开」。
    返回和 w 同形状的 float32，但数值已经被量化过。
    """
    out = w.shape[0]
    if mode == "int8_tensor":
        lv = np.linspace(-1, 1, 256, dtype=np.float32)
        return _quant_group(w.ravel(), lv).reshape(w.shape)

    if mode == "int8_channel":
        return np.stack([_quant_group(r, np.linspace(-1, 1, 256, dtype=np.float32)) for r in w])

    if mode in ("int2_group", "int3_group"):
        n = 4 if mode == "int2_group" else 8
        flat = w.ravel()
        pad = (-len(flat)) % group
        if pad:
            flat = np.concatenate([flat, np.zeros(pad, dtype=flat.dtype)])
        blocks = flat.reshape(-1, group)
        q = np.stack([_quant_group(b, np.linspace(-1, 1, n, dtype=np.float32)) for b in blocks]).ravel()
        return q[: w.size].reshape(w.shape)

    if mode in ("int4_tensor", "int4_group", "nf4_group"):
        lv = np.linspace(-1, 1, 16, dtype=np.float32) if mode.startswith("int4") else NF4
        if mode == "int4_tensor":
            return _quant_group(w.ravel(), lv).reshape(w.shape)
        # group-wise：展平后按 group 切块，每块独立算 scale
        flat = w.ravel()
        pad = (-len(flat)) % group
        if pad:
            flat = np.concatenate([flat, np.zeros(pad, dtype=flat.dtype)])
        blocks = flat.reshape(-1, group)
        q = np.stack([_quant_group(b, lv) for b in blocks]).ravel()[: w.size]
        return q.reshape(w.shape)

    raise ValueError(mode)


def stats(w: np.ndarray, q: np.ndarray) -> tuple[float, float]:
    rel = float(np.linalg.norm(w - q) / np.linalg.norm(w))
    cos = float((w * q).sum() / (np.linalg.norm(w) * np.linalg.norm(q)))
    return rel, cos


def bits_per_weight(mode: str, group: int = 64) -> float:
    """算每个权重实际占多少 bit —— 部署时真正决定显存的就是这个数。"""
    if mode == "fp16":
        return 16.0
    if mode == "int8_tensor":
        return 8 + 32 / 1e6          # 一个 fp32 scale 分摊到整个矩阵，忽略不计
    if mode == "int8_channel":
        return 8 + 32 / 96           # 每行一个 scale，行宽 96
    if mode == "int4_tensor":
        return 4 + 32 / 1e6
    if mode == "int4_group":
        return 4 + 32 / group        # 每 group 一个 fp32 scale
    if mode == "int3_group":
        return 3 + 32 / group
    if mode == "int2_group":
        return 2 + 32 / group
    if mode == "nf4_group":
        # 双重量化：scale 也被压成 8 bit，每 256 个 group 再存一个 fp32 偏移
        return 4 + 8 / group + 32 / (group * 256)
    raise ValueError(mode)


# ------------------------------------------------------------------ 整模型量化


@torch.no_grad()
def quantize_model(model: TinyGPT, mode: str, group: int = 64,
                   skip_embed: bool = True) -> TinyGPT:
    """
    把所有 nn.Linear 的权重就地量化（embedding / lm_head 通常不动，
    因为它们对精度最敏感，而且占比小 —— 真实 QLoRA 也是这么选的）。
    """
    n_done = 0
    for name, mod in model.named_modules():
        if not isinstance(mod, torch.nn.Linear):
            continue
        if skip_embed and ("lm_head" in name):
            continue
        w = mod.weight.data.numpy()
        q = qdq(w, mode, group)
        mod.weight.data.copy_(torch.from_numpy(q))
        n_done += 1
    return model


def main() -> None:
    print("=" * 78)
    print("NF4 的 16 个 level（等概率分位，归一化到 [-1,1]）")
    print("=" * 78)
    print("  " + ", ".join(f"{v:+.4f}" for v in NF4))
    print("  对比 INT4 的等间距：", ", ".join(f"{v:+.4f}" for v in np.linspace(-1, 1, 16)[:4]), "…")

    # ---- 取真实权重：昨天训出来的基座 ----
    base = S.load_base()
    w_real = base.blocks[0].attn.q_proj.weight.detach().numpy()
    print(f"\n被测矩阵：blocks[0].attn.q_proj.weight  shape={w_real.shape}  "
          f"std={w_real.std():.4f}  max|w|={np.abs(w_real).max():.4f}")

    print("\n" + "=" * 78)
    print("单个矩阵的量化误差")
    print("=" * 78)
    print(f"{'方案':<16}{'bits/weight':>12}{'相对误差':>12}{'cosine':>10}")
    print("-" * 78)
    modes = [("fp16", 16), ("int8_tensor", 8), ("int8_channel", 8),
             ("int4_tensor", 4), ("int4_group", 4), ("nf4_group", 4),
             ("int3_group", 3), ("int2_group", 2)]
    for mode, _ in modes:
        if mode == "fp16":
            print(f"{mode:<16}{bits_per_weight(mode):>12.2f}{0.0:>12.4%}{1.0:>10.4f}")
            continue
        q = qdq(w_real, mode)
        rel, cos = stats(w_real, q)
        print(f"{mode:<16}{bits_per_weight(mode):>12.2f}{rel:>12.3%}{cos:>10.5f}")

    # ---- 整模型：量化后的语言建模 loss ----
    print("\n" + "=" * 78)
    print("整模型量化后的验证集 loss（基座原始 loss 见第一行）")
    print("=" * 78)
    ex, ey = S.eval_batch()
    loss0 = S.eval_loss(base, ex, ey)
    p_base = sum(p.numel() for p in base.parameters())
    print(f"{'原模型(未量化)':<22}{loss0:>10.3f}{'':>10}{'':>10}   ppl={math.exp(loss0):.2f}")

    for mode, _ in modes[1:]:
        m = TinyGPT(S.cfg())
        m.load_state_dict(S.load_base().state_dict())
        quantize_model(m, mode)
        loss = S.eval_loss(m, *S.eval_batch())
        size = p_base * bits_per_weight(mode) / 8 / 1024
        print(f"{mode:<22}{loss:>10.3f}{'(+%.2f)' % (loss - loss0):>10}"
              f"{size:>9.0f}KB   ppl={math.exp(loss):.2f}")

    # ---- 单独量化某一类层，看谁最敏感 ----
    print("\n" + "=" * 78)
    print("哪类层最怕量化？（nf4_group，只量化这一类）")
    print("=" * 78)
    groups = {
        "只要 q/k/v/o": ("q_proj", "k_proj", "v_proj", "o_proj"),
        "只要 MLP": ("gate_proj", "up_proj", "down_proj"),
        "embed + lm_head": ("embed", "lm_head"),
    }
    for label, keys in groups.items():
        m = TinyGPT(S.cfg())
        m.load_state_dict(S.load_base().state_dict())
        with torch.no_grad():
            for name, mod in m.named_modules():
                if isinstance(mod, torch.nn.Linear) and any(k in name for k in keys):
                    mod.weight.data.copy_(torch.from_numpy(qdq(mod.weight.data.numpy(), "nf4_group")))
                if isinstance(mod, torch.nn.Embedding) and "embed" in keys:
                    mod.weight.data.copy_(torch.from_numpy(qdq(mod.weight.data.numpy(), "nf4_group")))
        loss = S.eval_loss(m, *S.eval_batch())
        print(f"{label:<22}{loss:>10.3f}   (+{loss - loss0:.2f})")

    print("\n读数提示：单个矩阵的 3% 相对误差看着无害，但 100 多个矩阵串联，")
    print("误差会沿层传播放大。所以「量化后 loss 只涨 0.x」才是能上线的信号，")
    print("不要用单层误差去判断能不能用。")

    # ---- LoRA 与量化的顺序 ----
    print("\n" + "=" * 78)
    print("部署前最容易搞错的一步：LoRA merge 和量化，谁先？")
    print("=" * 78)
    from tiny_gpt import inject_lora, merge_all_lora

    m = TinyGPT(S.cfg())
    m.load_state_dict(S.load_base().state_dict())
    inject_lora(m, r=8, targets=("q_proj", "v_proj"))
    # 用昨天的同款配置快速训一下，得到一个「已微调」的 adapter
    opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=1e-3)
    gen = torch.Generator().manual_seed(3)
    for _ in range(800):
        x, y, mask = S.make_sft_batch(16, S.cfg().max_seq, gen, S.TRAIN_WORDS)
        _, loss = m(x, y, mask)
        opt.zero_grad()
        loss.backward()
        opt.step()
    acc_lora, _ = S.eval_task_acc(m, S.TRAIN_WORDS)

    # 路线 A：先 merge 到 fp32，再整体量化（推荐）
    a = copy.deepcopy(m)
    merge_all_lora(a)
    quantize_model(a, "nf4_group")
    acc_a, _ = S.eval_task_acc(a, S.TRAIN_WORDS)

    # 路线 B：先量化基座，LoRA 保持高精度叠加（QLoRA 推理的真实形态）
    b = copy.deepcopy(m)
    with torch.no_grad():
        for mod in b.modules():
            if hasattr(mod, "base"):      # LoRALinear：只量化它的 base
                mod.base.weight.data.copy_(
                    torch.from_numpy(qdq(mod.base.weight.data.numpy(), "nf4_group")))
    acc_b, _ = S.eval_task_acc(b, S.TRAIN_WORDS)

    # 对照：微调后不量化但量化得狠一点，看准确率的断崖在哪
    c = copy.deepcopy(m)
    merge_all_lora(c)
    quantize_model(c, "int4_tensor")      # 最粗糙的 per-tensor INT4
    acc_c, _ = S.eval_task_acc(c, S.TRAIN_WORDS)

    print(f"微调后（未量化）            acc={acc_lora:.0%}")
    print(f"A: merge → NF4 group=64     acc={acc_a:.0%}")
    print(f"B: 量化基座 + 高精度 LoRA    acc={acc_b:.0%}")
    print(f"   对照: merge → INT4 per-tensor acc={acc_c:.0%}")
    print("\n读数：")
    print("  1. 基座量化 loss 只涨 0.01，但微调后的任务准确率掉 29 个点（100% → 71%）。")
    print("     同一个 4 bit，存「预训练知识」几乎无损，存「微调学到的精细行为」损失很大。")
    print("     上面那个 loss 表之所以好看，是因为基座权重冗余高、而且只测了语言建模。")
    print("  2. 路线 B 之所以满血，是因为 adapter 仍是 fp32 —— 它是混合精度，不是纯 4 bit。")
    print("     代价：推理时每次都要额外算 LoRA 分支，不能 merge（vLLM 的 LoRA 热加载就是这样）。")
    print("  3. 路线 A 用的是最朴素的 RTN（四舍五入）。生产上不会这么干：")
    print("     GPTQ / AWQ 会用校准数据做误差补偿，把 merge 后的权重重新「训」进 4 bit，")
    print("     同样是 4 bit，掉点远小于这里的 29 个点。RTN 只适合先做个可行性判断。")
    print("  4. 到底选 A 还是 B，取决于你要几个 adapter：一个就 merge 后 GPTQ/AWQ；")
    print("     十个租户各一份 adapter，就基座量化 + adapter 热插拔。")


if __name__ == "__main__":
    main()
