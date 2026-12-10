"""
第 10 课 · 一个能自己训的小 GPT（不依赖 transformers）

为什么要自己写：
  transformers 的 Trainer 把一切包好了，你看不见 loss mask、看不见梯度流、
  看不见 LoRA 注入点在哪。自己写一遍 200 行的模型，第 10 课的所有结论
  就都能亲手验证：LoRA 会不会掉点、量化亏多少、merge 是不是无损。

结构对齐真实模型：RMSNorm + GQA attention + SwiGLU + RoPE。
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------- 基础组件


class RMSNorm(nn.Module):
    """Llama 系用 RMSNorm 而不是 LayerNorm：不减均值、不学 bias，省一点算力。"""

    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # 注意先转 float32 再算平方，fp16 直接平方会溢出
        dtype = x.dtype
        x = x.float()
        x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
        return (x * self.weight.float()).to(dtype)


def rope_cache(seq_len: int, head_dim: int, device, base: float = 10000.0):
    """RoPE：把位置信息编码成旋转角度。缓存起来，别每个 forward 重算。"""
    inv_freq = 1.0 / (base ** (torch.arange(0, head_dim, 2, device=device).float() / head_dim))
    t = torch.arange(seq_len, device=device).float()
    freqs = torch.outer(t, inv_freq)          # (seq, head_dim/2)
    return torch.cos(freqs), torch.sin(freqs)


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    """x: (B, H, T, D)，把相邻两维当作复数做旋转。"""
    x1, x2 = x[..., 0::2], x[..., 1::2]
    cos = cos[None, None, :, :]
    sin = sin[None, None, :, :]
    out = torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)
    return out.flatten(-2)


# ---------------------------------------------------------------- LoRA 的核心


class LoRALinear(nn.Module):
    """
    把任意 nn.Linear 包成 W + (alpha/r)·BA。

    三个必须记住的细节：
      1. B 初始化为 0 —— 训练开始时 ΔW == 0，模型行为与基座完全一致，
         不会一上来就把预训练权重冲坏。
      2. A 用 kaiming 初始化、B 用零初始化，所以 scaling 只作用在 BA 上，
         不要再去缩放 W。
      3. 基座权重 requires_grad=False，这样反传时根本不产生它的梯度，
         优化器也就没有它的状态 —— 显存省的正是这部分。
    """

    def __init__(self, base: nn.Linear, r: int = 8, alpha: int | None = None):
        super().__init__()
        self.base = base
        self.r = r
        self.alpha = alpha if alpha is not None else 2 * r   # 惯例 alpha=2r
        self.scaling = self.alpha / r

        for p in self.base.parameters():
            p.requires_grad = False

        self.A = nn.Parameter(torch.empty(r, base.in_features))
        self.B = nn.Parameter(torch.zeros(base.out_features, r))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.base(x)
        # 用 float32 算 LoRA 分支，bf16 下更稳（QLoRA 论文也这么干）
        delta = (x.float() @ self.A.t().float()) @ self.B.t().float()
        return out + (self.scaling * delta).to(out.dtype)

    @torch.no_grad()
    def merged(self) -> nn.Linear:
        """
        推理前把 BA 合并回 W，得到一个普通的 nn.Linear。
        合并后没有任何额外计算开销 —— 这是 LoRA 相对 Adapter 的最大优势。
        """
        w = self.base.weight.data + self.scaling * (self.B.data @ self.A.data).to(self.base.weight.dtype)
        linear = nn.Linear(self.base.in_features, self.base.out_features,
                           bias=self.base.bias is not None)
        linear.weight.data.copy_(w)
        if self.base.bias is not None:
            linear.bias.data.copy_(self.base.bias.data)
        return linear


def inject_lora(model: nn.Module, r: int, targets: tuple[str, ...], alpha: int | None = None) -> int:
    """
    按模块名后缀注入 LoRA，返回替换的层数。targets=('q_proj','v_proj') 这种。

    第一件事必须是冻结全部参数 —— 只把被注入的那层冻住是不够的，
    没被注入的 k_proj / o_proj / MLP 仍然带着梯度，那就不叫 LoRA 了。
    peft 的 get_peft_model 也是先 freeze 再插 adapter，这里手写一遍才看得见。
    """
    for p in model.parameters():
        p.requires_grad = False
    n = 0
    for name, module in list(model.named_modules()):
        for child_name, child in list(module.named_children()):
            if isinstance(child, nn.Linear) and any(child_name.endswith(t) for t in targets):
                setattr(module, child_name, LoRALinear(child, r=r, alpha=alpha))
                n += 1
    return n


def merge_all_lora(model: nn.Module) -> nn.Module:
    """原地把所有 LoRALinear 换回普通 Linear，用于导出部署。"""
    for name, module in list(model.named_modules()):
        for child_name, child in list(module.named_children()):
            if isinstance(child, LoRALinear):
                setattr(module, child_name, child.merged())
    return model


# ---------------------------------------------------------------- Transformer


class Attention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.n_heads = cfg.n_heads
        self.n_kv = cfg.n_kv_heads
        self.head_dim = cfg.head_dim
        self.q_proj = nn.Linear(cfg.d_model, cfg.n_heads * cfg.head_dim, bias=False)
        self.k_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * cfg.head_dim, bias=False)
        self.v_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * cfg.head_dim, bias=False)
        self.o_proj = nn.Linear(cfg.n_heads * cfg.head_dim, cfg.d_model, bias=False)

    def forward(self, x, cos, sin, mask):
        B, T, _ = x.shape
        q = self.q_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_kv, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_kv, self.head_dim).transpose(1, 2)

        q = apply_rope(q, cos, sin)
        k = apply_rope(k, cos, sin)

        # GQA：kv 头数 < q 头数时，把 kv 复制多份对齐（真实推理里是广播，不复制）
        if self.n_kv != self.n_heads:
            rep = self.n_heads // self.n_kv
            k = k.repeat_interleave(rep, dim=1)
            v = v.repeat_interleave(rep, dim=1)

        # 注意：SDPA 不允许同时传 attn_mask 和 is_causal=True。
        # 所以有 padding mask 时必须把因果 mask 一起合成传进来。
        if mask is None:
            out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        else:
            out = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        return self.o_proj(out.transpose(1, 2).reshape(B, T, -1))

    def forward_cached(self, x, cos, sin, k_buf=None, v_buf=None, pos: int = 0):
        """
        带 KV cache 的版本：只算新 token，历史 k/v 直接取缓存。

        这是推理引擎里最值钱的优化。生成第 t 个 token 时，
        它要看的 t 个历史 key/value 在前 t-1 步算过一遍，缓存下来就不必重算。
        缓存存的是【未做 GQA 复制】的 kv —— 复制版会让显存按 head 数膨胀。

        缓存是【预分配】的：一次性开 (B, kv头, max_seq, head_dim) 的 buffer，
        每步往里写，而不是每步 torch.cat 拼接。
        动态拼接看着简单，代价是每步都要重新分配并复制整段历史，
        在长序列上这笔开销会吃掉 KV cache 省下的全部计算量 —— 实测见 serve_local.py。

        返回 (output, k_buf, v_buf)。
        """
        B, T, _ = x.shape
        q = self.q_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_kv, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_kv, self.head_dim).transpose(1, 2)

        q = apply_rope(q, cos, sin)
        k = apply_rope(k, cos, sin)

        if k_buf is None:
            # 没给 buffer 就现开一个：容量按调用方给的 T（一般等于 max_seq）
            k_buf = torch.zeros(B, self.n_kv, pos + T, self.head_dim,
                                dtype=k.dtype, device=k.device)
            v_buf = torch.zeros(B, self.n_kv, pos + T, self.head_dim,
                                dtype=v.dtype, device=v.device)
        k_buf[:, :, pos:pos + T] = k
        v_buf[:, :, pos:pos + T] = v
        k_all = k_buf[:, :, :pos + T]
        v_all = v_buf[:, :, :pos + T]

        kk, vv = k_all, v_all
        if self.n_kv != self.n_heads:
            rep = self.n_heads // self.n_kv
            kk = kk.repeat_interleave(rep, dim=1)
            vv = vv.repeat_interleave(rep, dim=1)

        # prefill 阶段 T>1 需要因果 mask；decode 阶段 T==1 只有一个 query，看全部历史即可
        out = F.scaled_dot_product_attention(q, kk, vv, is_causal=(T > 1))
        # 注意 k_all 是 buffer 的视图，返回时把 buffer 本身带回去
        return self.o_proj(out.transpose(1, 2).reshape(B, T, -1)), k_buf, v_buf


class MLP(nn.Module):
    """SwiGLU：三个矩阵不是笔误，gate 和 up 并联再相乘，比 GELU 效果好。"""

    def __init__(self, cfg):
        super().__init__()
        self.gate_proj = nn.Linear(cfg.d_model, cfg.ffn, bias=False)
        self.up_proj = nn.Linear(cfg.d_model, cfg.ffn, bias=False)
        self.down_proj = nn.Linear(cfg.ffn, cfg.d_model, bias=False)

    def forward(self, x):
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.norm1 = RMSNorm(cfg.d_model)
        self.attn = Attention(cfg)
        self.norm2 = RMSNorm(cfg.d_model)
        self.mlp = MLP(cfg)

    def forward(self, x, cos, sin, mask):
        x = x + self.attn(self.norm1(x), cos, sin, mask)    # pre-norm 残差
        x = x + self.mlp(self.norm2(x))
        return x

    def forward_cached(self, x, cos, sin, k_buf=None, v_buf=None, pos: int = 0):
        o, kb, vb = self.attn.forward_cached(self.norm1(x), cos, sin, k_buf, v_buf, pos)
        x = x + o
        x = x + self.mlp(self.norm2(x))
        return x, kb, vb


class TinyGPT(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.embed = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.blocks = nn.ModuleList([Block(cfg) for _ in range(cfg.n_layers)])
        self.norm_f = RMSNorm(cfg.d_model)
        self.lm_head = nn.Linear(cfg.d_model, cfg.vocab_size, bias=False)
        if cfg.tie_embedding:
            self.lm_head.weight = self.embed.weight    # 小模型惯例：省一半词表参数
        self.pad_id = 0    # <pad> 的 id
        self.apply(self._init)

        # 注册 RoPE 缓存为 buffer，不参与训练、随模型搬设备
        cos, sin = rope_cache(cfg.max_seq, cfg.head_dim, torch.device("cpu"))
        self.register_buffer("cos", cos, persistent=False)
        self.register_buffer("sin", sin, persistent=False)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, std=0.02)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=0.02)

    def forward(self, idx, targets=None, loss_mask=None):
        B, T = idx.shape
        x = self.embed(idx)
        cos, sin = self.cos[:T], self.sin[:T]

        # ---- padding mask：这一行漏掉，SFT 基本学不成 ----
        # 变长样本右侧 pad 到同一长度时，pad token 会作为 key 参与 attention，
        # 把大量无意义向量混进上下文。loss mask 只挡住「算不算损失」，
        # 挡不住「看不看得见」，两件事必须分开做。
        if self.pad_id is not None and bool((idx == self.pad_id).any()):
            causal = torch.ones(T, T, dtype=torch.bool, device=idx.device).tril()
            keep = (idx != self.pad_id)[:, None, None, :]      # (B,1,1,T)
            mask = causal[None, None] & keep                   # (B,1,T,T)
        else:
            mask = None   # 没有 pad 时走 is_causal 快路径
        for blk in self.blocks:
            x = blk(x, cos, sin, mask)
        logits = self.lm_head(self.norm_f(x))

        if targets is None:
            return logits, None

        # ---- SFT 的核心就在这里：loss 只在 loss_mask==1 的位置上算 ----
        # 全参预训练时 mask 全 1；指令微调时只保留「回答」部分，
        # 「问题」部分的 token 不产生梯度，否则模型会学会复述提问。
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            targets.reshape(-1),
            reduction="none",
        )
        if loss_mask is not None:
            m = loss_mask.reshape(-1).float()
            loss = (loss * m).sum() / m.sum().clamp(min=1)
        else:
            loss = loss.mean()
        return logits, loss

    def n_params(self, trainable_only: bool = False) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad or not trainable_only)

    @torch.no_grad()
    def step(self, idx: torch.Tensor, cache: list | None = None, pos_offset: int = 0):
        """
        增量解码：喂新 token，返回 logits 与 KV cache。
        第一次给整段 prompt（prefill，cache 传 None 会自动按 max_seq 预分配），
        之后每次一个 token（decode），cache 原样传回去。
        """
        B, T = idx.shape
        if pos_offset + T > self.cfg.max_seq:
            raise ValueError(f"位置越界：{pos_offset}+{T} > max_seq={self.cfg.max_seq}")
        if cache is None:
            # 一次性开满 max_seq，后面只写不分配 —— 这是推理引擎的标准做法
            cap = self.cfg.max_seq
            cache = [
                (torch.zeros(B, self.cfg.n_kv_heads, cap, self.cfg.head_dim),
                 torch.zeros(B, self.cfg.n_kv_heads, cap, self.cfg.head_dim))
                for _ in self.blocks
            ]
        x = self.embed(idx)
        cos, sin = self.cos[pos_offset:pos_offset + T], self.sin[pos_offset:pos_offset + T]
        new_cache = []
        for i, blk in enumerate(self.blocks):
            kb, vb = cache[i]
            x, kb, vb = blk.forward_cached(x, cos, sin, kb, vb, pos_offset)
            new_cache.append((kb, vb))
        return self.lm_head(self.norm_f(x)), new_cache

    def cache_bytes(self, n_layers: int, batch: int = 1, seq: int = 0) -> int:
        """KV cache 占多少字节：2(K和V) × 层数 × batch × seq × kv头 × head_dim × 2字节(fp16)。"""
        return 2 * n_layers * batch * seq * self.cfg.n_kv_heads * self.cfg.head_dim * 2


def count(model: nn.Module) -> tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    train = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, train
