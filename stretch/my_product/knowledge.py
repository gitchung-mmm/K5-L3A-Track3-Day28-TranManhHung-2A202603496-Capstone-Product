"""ST1 · Adapter tri thức bọc từ Day 26 VoiceAgent (src/voice_agent/knowledge.py).

Bản v0 (chưa sửa ranh giới) để chạy contract test trước khi vá:
- Dùng nguyên thuật toán chuẩn hoá tiếng Việt + n-gram + IDF KnowledgeBase từ Day 26.
- Lỗi thật khi ghép vào Day 28: KnowledgeBase chỉ xếp hạng theo từ khoá TF-IDF, không lọc
  source == "policy_db" và không kiểm khoảng hiệu lực [valid_from, valid_to].
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass

# ---- Trích từ Day 26 VoiceAgent: src/voice_agent/knowledge.py ---------------
_STOPWORD_TEXT = (
    "la gi cua va co khong the nao nhu cho voi duoc mot cac nhung toi minh ban "
    "em anh chi a oi nhe ha vay thi ma de o tai sao bao nhieu hay lam ra"
)
STOPWORDS = frozenset(_STOPWORD_TEXT.split(" "))
QUESTION_WEIGHT = 1.0
ANSWER_WEIGHT = 0.6


@dataclass(frozen=True)
class Entry:
    question: str
    answer: str
    payload: dict


@dataclass(frozen=True)
class Hit:
    entry: Entry
    score: float


def normalize(text: str) -> str:
    text = text.lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def ngrams(text: str) -> set[str]:
    tokens = [t for t in normalize(text).split() if t not in STOPWORDS]
    grams = set(tokens)
    grams.update(f"{a} {b}" for a, b in zip(tokens, tokens[1:], strict=False))
    return grams


class KnowledgeBase:
    def __init__(self, entries: list[Entry]):
        self.entries = entries
        self._index = [(e, ngrams(e.question), ngrams(e.answer)) for e in entries]
        df: dict[str, int] = {}
        for _, q_grams, a_grams in self._index:
            for gram in q_grams | a_grams:
                df[gram] = df.get(gram, 0) + 1
        n = max(1, len(entries))
        self._idf = {g: math.log(1 + n / c) for g, c in df.items()}
        self._max_idf = math.log(1 + n)

    def search(self, query: str, top_k: int = 3) -> list[Hit]:
        query_grams = ngrams(query)
        if not query_grams:
            return []
        weights = {g: self._idf.get(g, self._max_idf) for g in query_grams}
        denominator = sum(weights.values())
        ranked: list[tuple[float, float, Hit]] = []
        for entry, q_grams, a_grams in self._index:
            total = 0.0
            for gram, weight in weights.items():
                if gram in q_grams:
                    total += QUESTION_WEIGHT * weight
                elif gram in a_grams:
                    total += ANSWER_WEIGHT * weight
            score = total / denominator
            if score > 0:
                coverage = len(q_grams & query_grams) / len(q_grams) if q_grams else 0.0
                ranked.append((score, coverage, Hit(entry, score)))
        ranked.sort(key=lambda t: (t[0], t[1]), reverse=True)
        return [h for _, _, h in ranked[:top_k]]


# ---- Adapter sang hợp đồng tri_thuc (Day 28) --------------------------------
def lookup(policies: list[dict], day: str | None) -> dict:
    """Bản adapter v0 trước khi sửa: xếp hạng thuần từ khoá bằng Day 26 KnowledgeBase."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    entries = [
        Entry(
            question=f"bồi thường giao trễ điều khoản {p.get('policy_id', '')}",
            answer=p.get("text", ""),
            payload=p,
        )
        for p in policies
    ]
    if not entries:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    hits = KnowledgeBase(entries).search("bồi thường giao trễ giá trị hàng điều khoản", top_k=1)
    if not hits:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    return {**hits[0].entry.payload, "abstain": False}
