"""第 9 课 · RAG 三件套：切块、检索、拼上下文。

没有下载到嵌入模型（HF 不可达），所以语义向量用 LSA 现场训练：
log-tf + PPMI + SVD，等价于 word2vec 之前的经典做法。
它和预训练嵌入的差别只有「语料规模」和「训练目标」，机制是同一套。
运行：cd lesson9_llm && python rag.py
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

SEP = "=" * 70


# ============================================================ 0. 语料
# 8 个主题的知识库文档（模拟企业内部的客服 FAQ）
DOCS: dict[str, str] = {
    "D1": "退款政策：客户签收后 7 天内可申请退款。审核通过后，款项原路退回支付账户，"
          "一般 3 个工作日到账。定制商品不支持退款。",
    "D2": "发货说明：现货商品在付款后 24 小时内发出，使用顺丰或京东物流，"
          "快递单号在订单页可查。偏远地区可能延迟 1 到 2 天，节假日顺延。",
    "D3": "发票规则：订单完成后可在订单详情页申请开票，支持电子普票和专票。"
          "专票需要提供税号和开户行信息，开具后 5 个工作日内发送到邮箱。",
    "D4": "账号安全：连续 5 次输入错误密码会锁定账号 30 分钟。"
          "忘记密码可通过绑定手机号重置，重置链接 10 分钟内有效。",
    "D5": "优惠券使用：满 300 减 50 的券不能与折扣活动叠加，单笔订单限用一张。"
          "券过期后不补发，不可兑换现金。",
    "D6": "会员权益：年费会员享受 9 折优惠和专属客服，每月赠送 2 张免邮券。"
          "会员到期后权益立即停止，剩余免邮券作废。",
    "D7": "售后维修：非人为损坏在保修期内免费维修，人为损坏按成本收费。"
          "寄修需先在工单系统登记，运费由寄出方承担。",
    "D8": "价格保护：商品降价后 15 天内可申请差价补偿，需提供订单号和截图。"
          "大促期间的限时特价不参与价格保护。",
}

# 8 个主题各自的同义表达，用来生成「共现语料」
PARAPHRASE: dict[str, tuple[list[str], list[str]]] = {
    "退款": (["退款", "退钱", "返还货款"], ["原路退回", "退到支付账户", "打回银行卡"]),
    "发货": (["发货", "出货", "安排配送"], ["物流单号", "快递信息", "运输进度"]),
    "发票": (["发票", "开票", "票据"], ["税号", "抬头", "开票信息"]),
    "账号": (["账号", "账户", "登录名"], ["密码", "口令", "登录凭证"]),
    "优惠券": (["优惠券", "折扣券", "代金券"], ["满减", "折扣", "抵扣"]),
    "会员": (["会员", "年费用户", "VIP"], ["权益", "特权", "专属服务"]),
    "维修": (["维修", "修理", "返修"], ["保修", "质保", "售后"]),
    "价保": (["价格保护", "价保", "补差价"], ["降价", "调价", "优惠变动"]),
}


def build_train_corpus() -> list[str]:
    """用同义词的笛卡尔积造共现语料。

    「退款」和「退钱」本身不相似，但它们出现在同样的上下文里
    （都和「原路退回」共现），共现矩阵就会把它们拉到一起。
    预训练嵌入模型做的是同一件事，只是语料是万亿 token。
    """
    sents: list[str] = []
    for topic, (actions, objects) in PARAPHRASE.items():
        for a in actions:
            for o in objects:
                sents.append(f"用户咨询{topic}问题时，客服告知{a}后可以{o}。")
                sents.append(f"关于{a}的流程，系统会自动处理{o}相关的事项。")
    return sents


# ============================================================ 1. 切块
def chunk_text(doc_id: str, text: str, size: int = 40, overlap: int = 10) -> list[dict]:
    """按字符滑窗切块。中文按字符切比按句号切更稳（长句不会爆块）。"""
    chunks = []
    start = 0
    while start < len(text):
        piece = text[start:start + size]
        if piece.strip():
            chunks.append({"id": f"{doc_id}-{len(chunks)}", "doc": doc_id, "text": piece})
        if start + size >= len(text):
            break
        start += size - overlap
    return chunks


# ============================================================ 2. BM25
def terms(text: str) -> list[str]:
    """不装 jieba 的中文分词：字符二元组。单字也保留，兜住「退」这种短查询。"""
    clean = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
    uni = list(clean)
    bi = [clean[i:i + 2] for i in range(len(clean) - 1)]
    return uni + bi


class BM25:
    def __init__(self, corpus: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [terms(t) for t in corpus]
        self.tf = [Counter(d) for d in self.docs]
        self.dl = [len(d) for d in self.docs]
        self.avgdl = sum(self.dl) / len(self.dl)
        self.df: Counter[str] = Counter()
        for d in self.docs:
            self.df.update(set(d))
        self.N = len(self.docs)

    def idf(self, t: str) -> float:
        n = self.df.get(t, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def score(self, query: str, i: int) -> float:
        s = 0.0
        for t in set(terms(query)):
            f = self.tf[i].get(t, 0)
            if not f:
                continue
            denom = f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl)
            s += self.idf(t) * f * (self.k1 + 1) / denom
        return s

    def rank(self, query: str) -> list[tuple[int, float]]:
        scored = [(i, self.score(query, i)) for i in range(self.N)]
        return sorted(scored, key=lambda x: -x[1])


# ============================================================ 3. LSA
@dataclass
class LSA:
    vocab: dict[str, int]
    word_vec: np.ndarray          # (V, k)
    idf: dict[str, float]

    @classmethod
    def fit(cls, corpus: list[str], k: int = 64) -> "LSA":
        tokenized = [terms(t) for t in corpus]
        vocab: dict[str, int] = {}
        for toks in tokenized:
            for t in toks:
                vocab.setdefault(t, len(vocab))
        V, N = len(vocab), len(tokenized)

        # log(1+tf) 抑制高频词，比裸计数稳
        X = np.zeros((V, N), dtype=np.float64)
        for j, toks in enumerate(tokenized):
            for t, c in Counter(toks).items():
                X[vocab[t], j] = math.log1p(c)

        # PPMI：把「共现」变成「关联强度」，处理词频不均
        total = X.sum()
        pw = X.sum(axis=1, keepdims=True) / total
        pc = X.sum(axis=0, keepdims=True) / total
        with np.errstate(divide="ignore", invalid="ignore"):
            pmi = np.log((X / total) / (pw @ pc))
        pmi = np.nan_to_num(pmi, nan=0.0, neginf=0.0, posinf=0.0)
        ppmi = np.maximum(pmi, 0.0)

        # 截断 SVD：取前 k 个奇异值，得到稠密语义空间
        U, S, _ = np.linalg.svd(ppmi, full_matrices=False)
        kk = min(k, len(S))
        word_vec = U[:, :kk] * np.sqrt(S[:kk])

        # idf 只用来给「文档向量求平均」加权：常见字不该主导语义
        df: Counter[str] = Counter()
        for toks in tokenized:
            df.update(set(toks))
        idf = {t: math.log((1 + N) / (1 + df[t])) + 1 for t in vocab}
        return cls(vocab, word_vec, idf)

    def embed(self, text: str) -> np.ndarray:
        toks = [t for t in terms(text) if t in self.vocab]
        if not toks:
            return np.zeros(self.word_vec.shape[1])
        w = np.array([self.idf.get(t, 1.0) for t in toks])
        v = (self.word_vec[[self.vocab[t] for t in toks]] * w[:, None]).sum(axis=0)
        n = np.linalg.norm(v)
        return v / n if n else v


# ============================================================ 4. 混合检索
def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion：只看名次，不看分数，天然免疫量纲问题。"""
    acc: defaultdict[int, float] = defaultdict(float)
    for r in rankings:
        for pos, idx in enumerate(r):
            acc[idx] += 1.0 / (k + pos + 1)
    return sorted(acc.items(), key=lambda x: -x[1])


def main() -> None:
    print(SEP)
    print("一、切块：决定 RAG 上限的不是模型，是切分")
    print(SEP)

    chunks: list[dict] = []
    for did, text in DOCS.items():
        chunks.extend(chunk_text(did, text))
    texts = [c["text"] for c in chunks]

    print(f"8 篇文档 → {len(chunks)} 个块，平均 {sum(map(len, texts)) / len(texts):.0f} 字")
    print("\n带重叠的证据（overlap=10，相邻块共享尾部）：")
    for c in chunks[:3]:
        print(f"  {c['id']:<6} {c['text']}")

    print("\n块大小对检索的影响（同一个查询，不同 size）：")
    probe = "钱能退回我的卡里吗"
    for size, ov in ((40, 10), (80, 20), (200, 0)):
        cs = [x for d, t in DOCS.items() for x in chunk_text(d, t, size, ov)]
        bm = BM25([x["text"] for x in cs])
        top = bm.rank(probe)[:3]
        hit = [cs[i]["id"] for i, s in top if s > 0]
        print(f"  size={size:<4} 块数={len(cs):<3} top3={hit or '无命中'}")

    # ---------------- 训练语义空间
    train = build_train_corpus()
    print("\n" + SEP)
    print("二、语义向量：在共现语料上训练 LSA")
    print(SEP)
    print(f"训练语料 {len(train)} 句（同义词笛卡尔积生成）")
    lsa = LSA.fit(train, k=64)
    print(f"词表 {len(lsa.vocab)} 项，向量维度 {lsa.word_vec.shape[1]}")

    def cos(a: str, b: str) -> float:
        return float(lsa.embed(a) @ lsa.embed(b))

    print("\n模型自己学出来的相似度（语料里从没告诉它这些词同义）：")
    for a, b in (("退款", "退钱"), ("退款", "发票"), ("发货", "物流"), ("密码", "优惠券")):
        print(f"  cos({a}, {b}) = {cos(a, b):+.3f}")

    # ---------------- 检索对比
    bm25 = BM25(texts)
    dvecs = np.vstack([lsa.embed(t) for t in texts])

    def bm25_rank(q: str) -> list[int]:
        return [i for i, s in bm25.rank(q) if s > 0]

    def lsa_rank(q: str) -> list[int]:
        qv = lsa.embed(q)
        sims = dvecs @ qv
        return list(np.argsort(-sims))

    # 带标注的评测集：(查询, 期望命中的文档)
    EVAL = [
        ("退款多久到账", "D1"),
        ("钱能退回我的卡里吗", "D1"),          # 纯同义改写，无共同二元组
        ("买的钱什么时候还给我", "D1"),        # 更远的口语
        ("下单多久能发出来", "D2"),
        ("快递到哪儿了", "D2"),
        ("怎么开公司抬头的税票", "D3"),
        ("忘记口令怎么办", "D4"),
        ("满减券能叠加打折吗", "D5"),
        ("VIP 有什么好处", "D6"),
        ("东西坏了寄回去修要自己付运费吗", "D7"),
        ("刚买就降价了能赔吗", "D8"),
    ]

    print("\n" + SEP)
    print("三、三路检索对比（11 条查询，含大量同义改写）")
    print(SEP)

    def eval_retriever(fn, name: str) -> tuple[float, float]:
        """命中率按 top1 计（和下面的逐条表一致），MRR 看前 3 名的位置。"""
        hit, mrr = 0, 0.0
        for q, gold in EVAL:
            docs = [chunks[i]["doc"] for i in fn(q)[:3]]
            if docs and docs[0] == gold:
                hit += 1
            if gold in docs:
                mrr += 1.0 / (docs.index(gold) + 1)
        n = len(EVAL)
        print(f"{name:<12} top1 命中 = {hit}/{n} ({hit / n:5.1%})   MRR = {mrr / n:.3f}")
        return hit / n, mrr / n

    def hybrid(q: str) -> list[int]:
        return [i for i, _ in rrf([bm25_rank(q), lsa_rank(q)])]

    eval_retriever(bm25_rank, "BM25（字面）")
    eval_retriever(lsa_rank, "LSA（语义）")
    eval_retriever(hybrid, "RRF 混合")

    # ---------------- 逐条对比
    print("\n逐条看差异（top1 命中文档）：")
    print(f"{'查询':<24}{'BM25':<10}{'LSA':<10}")
    for q, gold in EVAL:
        b = chunks[bm25_rank(q)[0]]["doc"] if bm25_rank(q) else "-"
        l = chunks[lsa_rank(q)[0]]["doc"] if lsa_rank(q) else "-"
        mark = lambda d: f"{d}{'✓' if d == gold else ' '}"
        flag = "  ← 字面检索失败" if b != gold and l == gold else ""
        print(f"{q:<24}{mark(b):<10}{mark(l):<10}{flag}")

    # ---------------- 拼上下文
    print("\n" + SEP)
    print("四、语义检索的边界：换成没见过的说法")
    print(SEP)
    print("上面的评测有个严重问题：查询里的同义说法，全都在训练语料里出现过。")
    print("这叫评测污染，跑出 100% 也不代表什么。换一批训练时没见过的表达：\n")

    EVAL_HARD = [
        ("我付的钱什么时候能拿回来", "D1"),      # 「拿回来」训练语料没有
        ("寄过来的东西还没收到", "D2"),          # 「寄过来」「没收到」
        ("公司报销要凭据", "D3"),                # 「凭据」
        ("密码输错太多被锁了", "D4"),
        ("买贵了能退我差价不", "D8"),
        ("修东西要花多少钱", "D7"),
    ]

    for name, fn in (("BM25", bm25_rank), ("LSA", lsa_rank), ("RRF", hybrid)):
        hit = 0
        for q, gold in EVAL_HARD:
            docs = [chunks[i]["doc"] for i in fn(q)[:3]]
            if docs and docs[0] == gold:
                hit += 1
        print(f"  {name:<6} top1 = {hit}/{len(EVAL_HARD)}")

    print("\n逐条：")
    for q, gold in EVAL_HARD:
        b = chunks[bm25_rank(q)[0]]["doc"] if bm25_rank(q) else "-"
        l = chunks[lsa_rank(q)[0]]["doc"] if lsa_rank(q) else "-"
        mark = lambda d: f"{d}{'✓' if d == gold else '✗'}"
        print(f"  {q:<20} 期望 {gold}   BM25 {mark(b):<5} LSA {mark(l)}")

    print("\n结论：LSA 只在『训练语料覆盖过的说法』上有效。")
    print("真实项目里那个『训练语料』是几千亿 token 的互联网文本，")
    print("所以你用 bge / text-embedding-3 时不用自己造同义词表——但领域黑话仍然要微调。")

    # ---------------- 拼上下文
    print("\n" + SEP)
    print("五、把检索结果拼成 prompt：token 预算怎么算")
    print(SEP)
    import tiktoken

    enc = tiktoken.get_encoding("cl100k_base")
    q = "钱能退回我的卡里吗"
    cand = hybrid(q)[:4]

    print(f"查询：{q}")
    print(f"{'块':<8}{'BM25':>8}{'LSA cos':>10}{'token':>7}   判定")
    budget, used, parts = 200, 0, []
    for i in cand:
        t = chunks[i]["text"]
        n = len(enc.encode(t))
        bm_s = bm25.score(q, i)
        ls = float(dvecs[i] @ lsa.embed(q))
        # 双阈值：任一路过线就留下，防止只靠一种信号
        ok = bm_s >= 2.0 or ls >= 0.30
        if not ok:
            print(f"{chunks[i]['id']:<8}{bm_s:>8.2f}{ls:>10.3f}{n:>7}   丢弃（不相关）")
            continue
        if used + n > budget:
            print(f"{chunks[i]['id']:<8}{bm_s:>8.2f}{ls:>10.3f}{n:>7}   丢弃（预算不足）")
            continue
        used += n
        parts.append(t)
        print(f"{chunks[i]['id']:<8}{bm_s:>8.2f}{ls:>10.3f}{n:>7}   收下（累计 {used}/{budget}）")

    prompt = "参考资料：\n" + "\n".join(f"[{i+1}] {p}" for i, p in enumerate(parts))
    prompt += f"\n\n问题：{q}\n要求：只依据参考资料回答，找不到就说不知道。"
    print(f"\n最终 prompt 共 {len(enc.encode(prompt))} token"
          f"（正文 {used} + 模板开销 {len(enc.encode(prompt)) - used}）")
    print("-" * 60)
    print(prompt)
    print("-" * 60)


if __name__ == "__main__":
    main()
