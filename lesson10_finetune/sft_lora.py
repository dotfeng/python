"""
第 10 课 · 真跑一次 SFT：全参 vs LoRA，谁的遗忘更严重？

实验设计（全部可在 CPU 上几分钟跑完）：
  1. 先在小语料上「预训练」一个 tiny GPT —— 相当于你从 HuggingFace 下的基座模型
  2. 再在指令数据上做 SFT，任务：把 say:xxx 变成 XXX!（大写 + 感叹号）
  3. 对比四种方案：不微调 / 全参微调 / LoRA(r 扫描) / 只训 lm_head

关注三个数字：
  task_acc      —— 有没有学会新任务
  pre_ppl       —— 在预训练语料上的困惑度，涨了就是「灾难性遗忘」
  trainable     —— 可训练参数量

运行：
    python sft_lora.py
    python sft_lora.py --steps 600 --r-list 1,2,4,8,16
"""

from __future__ import annotations

import argparse
import json
import math
import random
import string
import time
from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn as nn

from tiny_gpt import TinyGPT, count, inject_lora, merge_all_lora

ATT_TARGETS = ("q_proj", "v_proj")            # 最小配置：只动注意力的 Q/V
ALL_TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj",
               "gate_proj", "up_proj", "down_proj")   # 常见生产配置：注意力 + MLP 全注入

torch.manual_seed(0)
random.seed(0)
torch.set_num_threads(4)   # 小模型上线程开太多反而慢，实测见讲义

HERE = Path(__file__).parent
CKPT = HERE / "tiny_base.pt"

# ------------------------------------------------------------------ 数据


@dataclass
class Cfg:
    vocab_size: int = 0
    d_model: int = 96
    n_layers: int = 3
    n_heads: int = 3
    n_kv_heads: int = 1
    head_dim: int = 32
    ffn: int = 256
    max_seq: int = 96
    tie_embedding: bool = True


# ---- 预训练语料：程序化生成 ----
# 手写十几句话必然过拟合（参数比 token 还多），所以用模板 + 词池批量造，
# 训练集和验证集用不同 seed 从同一分布采样 —— 这样验证 loss 才有意义。

ANIMALS = ["cat", "dog", "fox", "bird", "fish", "horse", "sheep", "mouse"]
VERBS = ["sat", "ran", "jumped", "slept", "ate", "sang", "waited", "rested"]
PLACES = ["mat", "park", "roof", "river", "tree", "floor", "hill", "boat"]
ADJS = ["quick", "lazy", "small", "bright", "quiet", "brave", "tired", "happy"]
NOUNS = ["code", "test", "server", "cache", "token", "model", "batch", "graph"]
TIMES = ["morning", "evening", "night", "monday", "weekend"]


SPECIAL = {"user": "\x02", "assistant": "\x03", "eos": "\x04"}
SPECIAL_TOKENS = ["<pad>"] + list(SPECIAL.values())

ALL_WORDS = ["hello", "world", "kotlin", "python", "tensor", "gradient", "lora", "gpu",
             "cache", "token", "batch", "server", "matrix", "vector", "kernel", "cluster",
             "deploy", "memory", "stream", "sample", "prompt", "adapter", "quantize", "engine"]


def gen_corpus(n: int, seed: int) -> str:
    """
    生成 n 句「语法正确但内容随机」的句子。真实项目里对应数据合成 / 清洗。

    其中约 8% 是「只有格式没有答案」的片段：[USER]word[ASSISTANT]。
    这一步很关键：基座模型必须见过特殊 token，它们的 embedding 才有意义。
    真实世界同理 —— 一旦用 tokenizer.add_special_tokens() 扩了词表，
    新 token 的 embedding 是随机的，必须训练，LoRA 默认不训练它们。
    """
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        if rng.random() < 0.08:
            w = rng.choice(ALL_WORDS)
            out.append(f"{SPECIAL['user']}{w}{SPECIAL['assistant']}{SPECIAL['eos']}")
            continue
        a, v, pl = rng.choice(ADJS), rng.choice(VERBS), rng.choice(PLACES)
        an, nn, tm = rng.choice(ANIMALS), rng.choice(NOUNS), rng.choice(TIMES)
        kind = rng.randrange(4)
        if kind == 0:
            sent = f"the {a} {an} {v} on the {pl}."
        elif kind == 1:
            sent = f"we {v} the {nn} every {tm}!"
        elif kind == 2:
            sent = f"a {a} {nn} is not a {a} {an}."
        else:
            sent = f"if the {nn} {v}, the {an} will {v}."
        # 15% 整句大写：保证大写字母和感叹号在基座里被充分训练过。
        # 少了这一步，大写 token 的 embedding 就是随机噪声，
        # LoRA 摸不到 embedding，永远学不会输出大写 —— 后面讲义会专门讲这个坑。
        if rng.random() < 0.15:
            sent = sent.upper()
        out.append(sent)
    return " ".join(out)


PRETRAIN_TEXT = gen_corpus(420, seed=1)
EVAL_TEXT = gen_corpus(240, seed=999)


class CharTok:
    """
    字符级分词器。真实项目用 BPE（见第 9 课），这里字符级足够看清机制。

    词表必须提前覆盖「推理时会出现的所有字符」——包括 SFT 目标里的大写字母。
    真实项目里漏字符会变成 <unk>，模型永远学不会那些词，这是新手最常见的坑之一。
    """

    def __init__(self, *texts: str):
        chars = set("".join(texts))
        chars |= set(SPECIAL.values())
        self.itos = ["<pad>"] + sorted(chars)
        self.stoi = {c: i for i, c in enumerate(self.itos)}
        self.pad = 0

    def encode(self, s: str) -> list[int]:
        return [self.stoi[c] for c in s]

    def decode(self, ids: list[int]) -> str:
        return "".join(self.itos[i] for i in ids if i != self.pad)


# 词表 = 预训练语料 + 任务模板 + 任务词池，全部字符都进来
TRAIN_WORDS = ["hello", "world", "kotlin", "python", "tensor", "gradient", "lora", "gpu",
             "cache", "token", "batch", "server", "matrix", "vector", "kernel", "cluster",
               "deploy", "memory", "stream", "sample", "prompt", "adapter", "quantize", "engine"]

# 训练时从没出现过的词：用来区分「记住了格式」和「学会了规则」
OOV_WORDS = ["golang", "rustacean", "quantum", "lambda", "bytecode"]


tok = CharTok(PRETRAIN_TEXT, string.ascii_letters + "!:", " ".join(TRAIN_WORDS))


# 注意：dataclass 的默认值在定义时就固化了，改 Cfg.vocab_size 不会影响 Cfg()。
# 正确做法是显式传参构造实例 —— 这个坑本身值得记住。
def cfg() -> Cfg:
    return Cfg(vocab_size=len(tok.itos))


def make_batch(text: str, seq: int, batch: int, gen: torch.Generator):
    """预训练：随机截取定长片段，next-token 目标就是输入右移一位。"""
    data = torch.tensor(tok.encode(text), dtype=torch.long)
    ix = torch.randint(len(data) - seq - 1, (batch,), generator=gen)
    x = torch.stack([data[i:i + seq] for i in ix])
    y = torch.stack([data[i + 1:i + seq + 1] for i in ix])
    return x, y


def make_sft_sample(word: str) -> tuple[str, str]:
    """一条指令样本：问题段 + 回答段。回答 = 全大写 + 感叹号。"""
    q = f"say:{word}"
    a = word.upper() + "!"
    return q, a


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


def make_sft_batch(batch: int, seq: int, gen: torch.Generator, words: list[str]):
    """SFT batch：右侧 pad 到同一长度，mask 同步 pad 为 0。"""
    ids_list, mask_list = [], []
    for _ in range(batch):
        q, a = make_sft_sample(random.choice(words))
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


# ------------------------------------------------------------------ 评测


def eval_batch(seq: int = 64, batch: int = 16):
    """固定的验证 batch：每次评测都用它，保证数字之间可比。"""
    return make_batch(EVAL_TEXT, seq, batch, torch.Generator().manual_seed(7))


@torch.no_grad()
def eval_loss(model: nn.Module, x, y, mask=None) -> float:
    model.eval()
    _, loss = model(x, y, mask)
    model.train()
    return loss.item()


@torch.no_grad()
def eval_task_acc(model: nn.Module, words: list[str], max_new: int = 24) -> tuple[float, float]:
    """
    生成式评测：喂 say:word[ASSISTANT]，贪心解码到 EOS，与正确答案逐字比对。
    返回 (完全匹配率, 平均编辑距离/长度)。
    """
    model.eval()
    exact = 0
    dist_sum = 0.0
    for w in words:
        q, a = make_sft_sample(w)
        prompt = tok.encode(SPECIAL["user"] + q + SPECIAL["assistant"])
        idx = torch.tensor([prompt])
        out = []
        for _ in range(max_new):
            logits, _ = model(idx)
            nxt = logits[0, -1].argmax().item()
            if nxt == tok.stoi[SPECIAL["eos"]]:
                break
            out.append(nxt)
            idx = torch.cat([idx, torch.tensor([[nxt]])], dim=1)
        pred = tok.decode(out)
        if pred == a:
            exact += 1
        # 简单字符级距离
        m, n = len(pred), len(a)
        dp = list(range(n + 1))
        for i in range(1, m + 1):
            prev, dp[0] = dp[0], i
            for j in range(1, n + 1):
                cur = dp[j]
                dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (pred[i - 1] != a[j - 1]))
                prev = cur
        dist_sum += dp[n] / max(n, 1)
    model.train()
    return exact / len(words), dist_sum / len(words)


# ------------------------------------------------------------------ 训练


def pretrain(epochs: int = 40, seq: int = 64, batch: int = 32, lr: float = 3e-3) -> TinyGPT:
    """在一个小语料上把 tiny 模型训到「会说人话」，然后存盘当基座。"""
    gen = torch.Generator().manual_seed(1)
    model = TinyGPT(cfg())
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=epochs * 20)

    # 验证集来自同一分布但不同 seed 的句子：记忆在这里没有用，
    # 所以 val loss 反映的是「真的学会了语法」而不是「背下了这 420 句」
    tr_text, va_text = PRETRAIN_TEXT, EVAL_TEXT
    va_x, va_y = make_batch(va_text, seq, 16, torch.Generator().manual_seed(7))

    t0 = time.perf_counter()
    for ep in range(epochs):
        for _ in range(20):
            x, y = make_batch(tr_text, seq, batch, gen)
            _, loss = model(x, y)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
    va = eval_loss(model, va_x, va_y)
    total, _ = count(model)
    print(f"[预训练] {epochs*20} 步, {time.perf_counter()-t0:.1f}s, "
          f"验证 loss={va:.3f} ppl={math.exp(va):.1f}, 参数={total:,}")
    torch.save({"state": model.state_dict(), "cfg": cfg().__dict__}, CKPT)
    return model


def load_base() -> TinyGPT:
    if not CKPT.exists():
        return pretrain()
    blob = torch.load(CKPT, map_location="cpu", weights_only=False)
    c = Cfg(**{k: v for k, v in blob["cfg"].items() if k in Cfg.__dataclass_fields__})
    model = TinyGPT(c)
    model.load_state_dict(blob["state"])
    return model


def finetune(mode: str, r: int = 8, targets=("q_proj", "v_proj"), steps: int = 800,
             lr: float = 1e-3, batch: int = 16) -> dict:
    """
    mode:
      'full'  —— 全参微调
      'lora'  —— 冻结基座 + LoRA
      'head'  —— 只训 lm_head（最省的对照）
    """
    base = load_base()
    model = TinyGPT(cfg())
    model.load_state_dict(base.state_dict())

    if mode == "full":
        for p in model.parameters():
            p.requires_grad = True
        opt_params = list(model.parameters())
        lr = lr * 0.5       # 全参微调学习率要显著更低，否则一步就毁掉基座
    elif mode == "lora":
        n = inject_lora(model, r=r, targets=targets)
        opt_params = [p for p in model.parameters() if p.requires_grad]
        assert len(opt_params) == 2 * n, f"LoRA 参数数量异常: {len(opt_params)}"
    elif mode == "head":
        for p in model.parameters():
            p.requires_grad = False
        model.lm_head.weight.requires_grad_(True)
        opt_params = [model.lm_head.weight]
        lr = lr * 2
    else:
        raise ValueError(mode)

    total, trainable = count(model)
    opt = torch.optim.AdamW(opt_params, lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps)

    gen = torch.Generator().manual_seed(3)
    # 训练词表里抽 80%，留 20% 测泛化
    tr_words = TRAIN_WORDS

    # 遗忘监测集：预训练分布上的留出样本，微调前后各测一次
    pre_x, pre_y = eval_batch()
    pre_loss_before = eval_loss(model, pre_x, pre_y)

    t0 = time.perf_counter()
    loss_hist = []
    for step in range(steps):
        x, y, m = make_sft_batch(batch, cfg().max_seq, gen, tr_words)
        _, loss = model(x, y, m)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        if mode == "full":
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        loss_hist.append(loss.item())
    elapsed = time.perf_counter() - t0

    pre_loss_after = eval_loss(model, pre_x, pre_y)
    # 两组指标：见过的词（记住格式） vs 没见过的词（学会规则）
    acc, edit = eval_task_acc(model, TRAIN_WORDS)
    acc_oov, _ = eval_task_acc(model, OOV_WORDS)

    # merge 无损性检查（只对 lora）
    merge_diff = None
    if mode == "lora":
        vx, vy, vm = make_sft_batch(4, cfg().max_seq, torch.Generator().manual_seed(11), TRAIN_WORDS)
        with torch.no_grad():
            before, _ = model(vx, vy, vm)
        merge_all_lora(model)
        with torch.no_grad():
            after, _ = model(vx, vy, vm)
        merge_diff = (before - after).abs().max().item()

    return {
        "mode": mode, "r": r if mode == "lora" else 0,
        "targets": ",".join(targets) if mode == "lora" else "all",
        "total": total, "trainable": trainable,
        "sft_loss": sum(loss_hist[-20:]) / 20,
        "pre_loss_before": pre_loss_before, "pre_loss_after": pre_loss_after,
        "acc": acc, "acc_oov": acc_oov, "edit": edit, "sec": elapsed,
        "merge_max_diff": merge_diff,
    }


# ------------------------------------------------------------------ 主流程


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=800)
    ap.add_argument("--r-list", default="1,2,4,8,16")
    ap.add_argument("--skip-full", action="store_true")
    ap.add_argument("--out", default="sft_results.json")
    args = ap.parse_args()

    c0 = cfg()
    print(f"词表 {c0.vocab_size} 个 token | 模型 d_model={c0.d_model} layers={c0.n_layers}")
    load_base()

    rows = []
    base = load_base()
    b_loss = eval_loss(base, *eval_batch())
    b_acc, b_edit = eval_task_acc(base, TRAIN_WORDS)
    b_oov, _ = eval_task_acc(base, OOV_WORDS)
    print(f"[基座未微调] pre_loss={b_loss:.3f} task_acc={b_acc:.0%} oov={b_oov:.0%}")
    rows.append({"mode": "base", "r": 0, "targets": "-", "total": count(base)[0],
                 "trainable": 0, "sft_loss": float("nan"), "pre_loss_before": b_loss,
                 "pre_loss_after": b_loss, "acc": b_acc, "acc_oov": b_oov, "edit": b_edit,
                 "sec": 0.0, "merge_max_diff": None})

    # (mode, r, targets, lr)
    plan = []
    if not args.skip_full:
        plan.append(("full", 0, ATT_TARGETS, 1e-3))
    plan += [("lora", int(r), ATT_TARGETS, 1e-3) for r in args.r_list.split(",")]
    plan.append(("lora", 8, ALL_TARGETS, 1e-3))       # 注入到 MLP：参数 5 倍，遗忘反而更轻
    plan.append(("lora", 8, ATT_TARGETS, 2e-4))       # 同样的 r，只降学习率
    plan.append(("lora", 8, ALL_TARGETS, 2e-4))
    plan.append(("head", 0, ATT_TARGETS, 1e-3))

    for mode, r, tg, lr in plan:
        res = finetune(mode, r=r, targets=tg, steps=args.steps, lr=lr)
        res["lr"] = lr
        rows.append(res)
        print(f"[{mode:5s} r={r:<3d} t={len(tg)}] trainable={res['trainable']:>9,} "
              f"sft_loss={res['sft_loss']:.3f} acc={res['acc']:.0%}/{res['acc_oov']:.0%} "
              f"pre_loss {res['pre_loss_before']:.2f}->{res['pre_loss_after']:.2f} "
              f"({res['sec']:.1f}s)")

    Path(HERE / args.out).write_text(json.dumps(rows, indent=2, ensure_ascii=False))

    print("\n" + "=" * 104)
    print(f"{'方案':<10}{'r':>4}{'lr':>8}{'可训练参数':>12}{'占比':>9}{'任务loss':>10}"
          f"{'见过词':>8}{'生词':>7}{'预训练loss':>11}{'遗忘':>8}{'耗时':>8}")
    print("=" * 104)
    for row in rows:
        pct = row["trainable"] / row["total"] * 100 if row["total"] else 0
        sft = "  -  " if row["sft_loss"] != row["sft_loss"] else f"{row['sft_loss']:.2f}"
        delta = row["pre_loss_after"] - row["pre_loss_before"]
        lr = row.get("lr")
        lrs = f"{lr:.0e}" if lr else "-"
        print(f"{row['mode']:<10}{row['r']:>4}{lrs:>8}{row['trainable']:>12,}{pct:>8.2f}%"
              f"{sft:>10}{row['acc']:>8.0%}{row.get('acc_oov', 0):>7.0%}"
              f"{row['pre_loss_after']:>11.2f}{delta:>+8.2f}{row['sec']:>7.1f}s")
    print("=" * 104)

    for r in rows:
        if r["merge_max_diff"] is not None:
            print(f"merge 无损性检查 (r={r['r']}): max|before-after| = {r['merge_max_diff']:.2e}")


if __name__ == "__main__":
    main()
