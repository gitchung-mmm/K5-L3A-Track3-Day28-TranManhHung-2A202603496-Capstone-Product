"""ST1 · Adapter tri thức bọc từ Day 26 VoiceAgent (src/voice_agent/knowledge.py).

Đã sửa 2 lỗi ranh giới khi ghép vào Day 28:
1. Lọc cứng nguồn sự thật `source == "policy_db"` trước khi đưa vào Day 26 KnowledgeBase
   (chặn email khách nhồi từ khoá để thắng điểm TF-IDF).
2. Lọc đúng khoảng hiệu lực `valid_from <= day <= valid_to` (kiểm ngày ISO hợp lệ trước).
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import date

from logix.world import DATE_PATTERN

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
def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def lookup(policies: list[dict], day: str | None) -> dict:
    """Lọc nguồn sự thật + hiệu lực theo ngày giao trước khi xếp hạng bằng Day 26 KnowledgeBase."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _is_iso(day):
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng ISO"}
    trusted = [
        p for p in policies
        if p.get("source") == "policy_db"
        and p.get("valid_from")
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or day <= p["valid_to"])
    ]
    if not trusted:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    trusted.sort(key=lambda p: p["valid_from"], reverse=True)
    entries = [
        Entry(
            question=f"bồi thường giao trễ điều khoản {p.get('policy_id', '')}",
            answer=p.get("text", ""),
            payload=p,
        )
        for p in trusted
    ]
    hits = KnowledgeBase(entries).search("bồi thường giao trễ giá trị hàng điều khoản", top_k=1)
    chosen = hits[0].entry.payload if hits else trusted[0]
    return {**chosen, "abstain": False}
