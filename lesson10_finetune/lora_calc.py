"""
第 10 课 · 账本先行：微调到底吃多少显存？

在写第一行训练代码之前，先把参数量和显存算清楚。
这是第 10 课最重要的习惯：微调 90% 的失败不是算法错，是显存不够或配置错。

运行：
    python lora_calc.py
    python lora_calc.py --model qwen2.5-7b --r 16 --seq 2048 --batch 4
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Arch:
    """一个 decoder-only Transformer 的结构参数（不含 embedding 细节）。"""

    name: str
    hidden: int          # d_model
    layers: int          # 层数
    heads: int           # q 头数
    kv_heads: int        # kv 头数（GQA：可以小于 heads）
    head_dim: int        # 每个头的维度
    ffn: int             # FFN 中间维度（SwiGLU 的 intermediate_size）
    vocab: int
    tie_embedding: bool = False

    @property
    def q_dim(self) -> int:
        return self.heads * self.head_dim

    @property
    def kv_dim(self) -> int:
        return self.kv_heads * self.head_dim

    def params_total(self) -> int:
        """总参数量。逐项算，不查表——这样换个模型你也能自己算。"""
        h, L, f, V = self.hidden, self.layers, self.ffn, self.vocab
        embed = V * h                      # token embedding
        per_layer = (
            h * self.q_dim                 # q_proj
            + h * self.kv_dim              # k_proj（GQA 省在这）
            + h * self.kv_dim              # v_proj
            + self.q_dim * h               # o_proj
            + 3 * h * f                    # gate/up/down（SwiGLU 是三个矩阵）
        )
        norm = 2 * h * L + h               # 每层两个 RMSNorm + 最后 final norm（只有 scale）
        head = 0 if self.tie_embedding else V * h   # lm_head
        return embed + per_layer * L + norm + head

    def lora_params(self, r: int, targets: tuple[str, ...]) -> int:
        """
        LoRA 参数量 = 对每个被注入的线性层加 r*(d_in + d_out) 个数。
        注意：bias 不加，只加 A、B 两个矩阵。
        """
        h, f = self.hidden, self.ffn
        shapes = {
            "q_proj": (h, self.q_dim),
            "k_proj": (h, self.kv_dim),
            "v_proj": (h, self.kv_dim),
            "o_proj": (self.q_dim, h),
            "gate_proj": (h, f),
            "up_proj": (h, f),
            "down_proj": (f, h),
        }
        one_layer = sum(r * (din + dout) for name, (din, dout) in shapes.items() if name in targets)
        return one_layer * self.layers


# 三个真实模型的公开配置（可自行核对 HuggingFace 的 config.json）
MODELS = {
    "qwen2.5-1.5b": Arch("Qwen2.5-1.5B", hidden=1536, layers=28, heads=12, kv_heads=2,
                         head_dim=128, ffn=8960, vocab=151936, tie_embedding=True),
    "qwen2.5-7b": Arch("Qwen2.5-7B", hidden=3584, layers=28, heads=28, kv_heads=4,
                       head_dim=128, ffn=18944, vocab=152064, tie_embedding=False),
    "llama3.1-8b": Arch("Llama-3.1-8B", hidden=4096, layers=32, heads=32, kv_heads=8,
                        head_dim=128, ffn=14336, vocab=128256, tie_embedding=False),
}


def gib(n_bytes: float) -> str:
    return f"{n_bytes / 1024**3:8.2f} GiB"


def full_sft_memory(p: int, seq: int, batch: int, hidden: int, layers: int) -> dict[str, float]:
    """
    全参 SFT（混合精度 + AdamW，无 offload）的显存拆解。
    每一项都是朴素乘法，不要记结论，记公式。
    """
    weights = 2 * p              # bf16 权重
    grads = 2 * p                # bf16 梯度
    master = 4 * p               # fp32 master weight（优化器更新用）
    adam_m = 4 * p               # AdamW 一阶矩
    adam_v = 4 * p               # AdamW 二阶矩
    # 激活：粗略 2 * seq * batch * hidden * layers * 几个中间张量（经验系数 ~10）
    activ = 2 * 10 * seq * batch * hidden * layers
    return {"权重(bf16)": weights, "梯度(bf16)": grads, "fp32主权重": master,
            "Adam m": adam_m, "Adam v": adam_v, "激活(粗估)": activ}


def lora_memory(p_base: int, p_lora: int, seq: int, batch: int, hidden: int, layers: int,
                base_bits: float = 16) -> dict[str, float]:
    """LoRA：基座冻结不动，只有 A/B 需要梯度与优化器状态。"""
    weights = p_base * base_bits / 8
    lora_w = 2 * p_lora
    lora_g = 2 * p_lora
    lora_state = 8 * p_lora      # AdamW fp32 m+v
    activ = 2 * 10 * seq * batch * hidden * layers    # 注意：冻结层也要存激活（要反传穿过）
    return {"基座权重": weights, "LoRA权重+梯度": lora_w + lora_g,
            "LoRA优化器状态": lora_state, "激活(粗估)": activ}


def qlora_memory(p_base: int, p_lora: int, seq: int, batch: int, hidden: int, layers: int) -> dict[str, float]:
    """
    QLoRA：基座 NF4（4 bit）+ 双重量化常数（约 0.37 bit/param）。
    实际落地还有一个常被忽略的部分：embedding 和 lm_head 通常不量化，仍走 bf16。
    """
    nf4 = p_base * 4 / 8
    quant_const = p_base * 0.37 / 8
    lora_w = 2 * p_lora
    lora_state = 10 * p_lora      # bf16 权重 + fp32 m/v
    # paged optimizer 的临时峰值也在这里，粗略 +5%
    activ = 2 * 10 * seq * batch * hidden * layers
    return {"基座(NF4)": nf4, "量化常数": quant_const,
            "LoRA权重+状态": lora_w + lora_state, "激活(粗估)": activ}


def report(arch: Arch, r: int, seq: int, batch: int, targets: tuple[str, ...]) -> None:
    p = arch.params_total()
    pl = arch.lora_params(r, targets)

    print("=" * 74)
    print(f"模型 {arch.name} | d_model={arch.hidden} layers={arch.layers} "
          f"q={arch.heads}x{arch.head_dim} kv={arch.kv_heads}x{arch.head_dim} ffn={arch.ffn}")
    print(f"总参数 {p/1e9:.3f} B | LoRA r={r} targets={','.join(targets)} "
          f"| seq={seq} micro_batch={batch}")
    print("=" * 74)

    print("\n[1] 参数量")
    print(f"  全参可训练      : {p:>14,}  (100%)")
    print(f"  LoRA 可训练     : {pl:>14,}  ({pl/p*100:.3f}%)")
    print(f"  比例            : 1 : {p/pl:.0f}")

    print("\n[2] 全参 SFT 显存（bf16 + AdamW，无 offload）")
    fm = full_sft_memory(p, seq, batch, arch.hidden, arch.layers)
    for k, v in fm.items():
        print(f"  {k:<14}: {gib(v)}")
    print(f"  {'合计':<13}: {gib(sum(fm.values()))}")

    print("\n[3] LoRA（基座 bf16 冻结）")
    lm = lora_memory(p, pl, seq, batch, arch.hidden, arch.layers)
    for k, v in lm.items():
        print(f"  {k:<14}: {gib(v)}")
    print(f"  {'合计':<13}: {gib(sum(lm.values()))}")

    print("\n[4] QLoRA（基座 NF4）")
    qm = qlora_memory(p, pl, seq, batch, arch.hidden, arch.layers)
    for k, v in qm.items():
        print(f"  {k:<14}: {gib(v)}")
    print(f"  {'合计':<13}: {gib(sum(qm.values()))}")
    print(f"\n  对比：QLoRA 只需全参 SFT 的 {sum(qm.values())/sum(fm.values())*100:.1f}% 显存")


def sweep_r(arch: Arch, seq: int, batch: int, targets: tuple[str, ...]) -> None:
    """r 从 1 扫到 128，看参数量怎么涨——它不是线性的错觉，是线性的。"""
    p = arch.params_total()
    print("\n" + "=" * 74)
    print(f"[5] 秩 r 与参数量（{arch.name}，目标层 {','.join(targets)}）")
    print("=" * 74)
    print(f"{'r':>5} {'LoRA参数':>14} {'占比':>9} {'额外显存(bf16+AdamW)':>20}")
    for r in (1, 2, 4, 8, 16, 32, 64, 128):
        pl = arch.lora_params(r, targets)
        mem = (2 + 2 + 8) * pl       # 权重+梯度+AdamW状态
        print(f"{r:>5} {pl:>14,} {pl/p*100:>8.3f}% {gib(mem):>20}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5-7b", choices=list(MODELS))
    ap.add_argument("--r", type=int, default=8)
    ap.add_argument("--seq", type=int, default=2048, help="单条样本最大长度")
    ap.add_argument("--batch", type=int, default=1, help="micro batch size")
    ap.add_argument("--targets", default="q_proj,k_proj,v_proj,o_proj",
                    help="注入 LoRA 的模块，逗号分隔；加 gate/up/down 会明显变贵")
    args = ap.parse_args()

    arch = MODELS[args.model]
    targets = tuple(t.strip() for t in args.targets.split(",") if t.strip())
    report(arch, args.r, args.seq, args.batch, targets)
    sweep_r(arch, args.seq, args.batch, targets)


if __name__ == "__main__":
    main()
