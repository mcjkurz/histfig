"""Hybrid retrieval: cosine similarity over stored vectors + BM25, fused with RRF.

Each figure's index (vector matrix + BM25) is built from SQLite on first use and
cached in memory until that figure's documents change.

Duplicates (the same text uploaded twice, e.g. as a PDF and as a TXT) are left out: of passages
with the same text, or with nearly the same vector, only the best ranked one is kept.
"""

from __future__ import annotations

import itertools
import json
import threading
from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np

from histfig.config import RetrievalConfig
from histfig.db import Database
from histfig.retrieval.bm25 import BM25
from histfig.retrieval.tokenize import tokenize


@dataclass
class FigureIndex:
    chunk_ids: np.ndarray  # (n,)
    vectors: np.ndarray | None  # (n, dim) or None if any chunk lacks a vector
    bm25: BM25 | None
    fingerprints: list[int] = field(default_factory=list)  # (n,) hash of the text, spacing and case ignored
    positions: dict[int, int] = field(default_factory=dict)  # chunk id -> row


def _duplicate_similarity(cfg: RetrievalConfig) -> float | None:
    """How similar counts as a duplicate; None = keep duplicates."""
    return cfg.duplicate_similarity if cfg.remove_duplicates else None


def fingerprint(text: str) -> int:
    return hash(" ".join(text.split()).casefold())


@dataclass
class Hit:
    chunk_id: int
    document_id: int
    filename: str
    idx: int
    text: str
    similarity: float | None
    bm25: float | None
    score: float
    rerank: float | None = None

    @classmethod
    def from_row(cls, row, similarity: float | None = None, bm25: float | None = None,
                 score: float = 0.0) -> "Hit":
        """From a row with id, document_id, idx, text and filename."""
        return cls(row["id"], row["document_id"], row["filename"], row["idx"], row["text"],
                   similarity, bm25, score)

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "filename": self.filename,
            "chunk": self.idx,
            "text": self.text,
            "similarity": None if self.similarity is None else round(self.similarity, 4),
            "bm25": None if self.bm25 is None else round(self.bm25, 3),
            "score": round(self.score, 5),
            "rerank": None if self.rerank is None else round(self.rerank, 4),
        }


def rrf(rankings: list[list[int]], k: int = 60) -> dict[int, float]:
    """Reciprocal rank fusion: score(d) = sum over lists of 1 / (k + rank)."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return scores


class SearchIndex:
    def __init__(self, db: Database):
        self.db = db
        self._cache: dict[int, FigureIndex] = {}
        self._lock = threading.Lock()

    def invalidate(self, figure_id: int) -> None:
        with self._lock:
            self._cache.pop(figure_id, None)

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def _build(self, figure_id: int) -> FigureIndex:
        rows = self.db.all(
            """SELECT c.id, c.text, c.tokens, c.embedding FROM chunks c
               JOIN documents d ON d.id = c.document_id
               WHERE c.figure_id = ? AND d.status = 'ready' ORDER BY c.id""",
            (figure_id,),
        )
        ids = np.array([r["id"] for r in rows], dtype=np.int64)
        tokens = [json.loads(r["tokens"]) for r in rows]
        bm25 = BM25(tokens) if rows and any(tokens) else None
        vectors = None
        if rows and all(r["embedding"] is not None for r in rows):
            vectors = np.stack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
        fingerprints = [fingerprint(r["text"]) for r in rows]
        return FigureIndex(ids, vectors, bm25, fingerprints, {int(c): i for i, c in enumerate(ids)})

    @staticmethod
    def _distinct(index: FigureIndex, rows: Iterable[int], similarity: float | None, limit: int) -> list[int]:
        """The rows in the given order, without duplicates of an earlier row (similarity None:
        with them), at most limit."""
        if similarity is None:
            return list(itertools.islice(rows, limit))
        kept: list[int] = []
        seen: set[int] = set()
        for i in rows:
            if index.fingerprints[i] in seen:
                continue
            if similarity < 1 and index.vectors is not None and kept and \
                    float(np.max(index.vectors[kept] @ index.vectors[i])) >= similarity:
                continue
            kept.append(i)
            seen.add(index.fingerprints[i])
            if len(kept) >= limit:
                break
        return kept

    def drop_duplicates(self, figure_id: int, hits: list[dict], cfg: RetrievalConfig) -> list[dict]:
        """Hits (as dicts, best first) without duplicates of a better one, if cfg says so; for
        passages gathered by several searches (agent search). Passages not in the index are kept."""
        similarity = _duplicate_similarity(cfg)
        if similarity is None:
            return hits
        index = self.get(figure_id)
        rows = [index.positions.get(h["chunk_id"]) for h in hits]
        keep = set(self._distinct(index, [r for r in rows if r is not None], similarity, len(rows)))
        return [h for h, r in zip(hits, rows) if r is None or r in keep]

    def get(self, figure_id: int) -> FigureIndex:
        with self._lock:
            index = self._cache.get(figure_id)
        if index is None:
            index = self._build(figure_id)
            with self._lock:
                self._cache[figure_id] = index
        return index

    def search(
        self,
        figure_id: int,
        query: str,
        query_vector: np.ndarray | None,
        cfg: RetrievalConfig,
        top_k: int | None = None,
    ) -> list[Hit]:
        top_k = top_k or cfg.top_k
        index = self.get(figure_id)
        n = len(index.chunk_ids)
        if n == 0:
            return []
        m = min(cfg.candidates, n)

        sims = None
        vector_rank: list[int] = []
        if query_vector is not None and index.vectors is not None:
            if index.vectors.shape[1] == query_vector.shape[0]:
                sims = index.vectors @ query_vector
                vector_rank = list(np.argsort(-sims)[:m])

        bm25_scores = None
        bm25_rank: list[int] = []
        q_tokens = tokenize(query)
        if index.bm25 is not None and q_tokens:
            bm25_scores = index.bm25.get_scores(q_tokens)
            order = np.argsort(-bm25_scores)[:m]
            bm25_rank = [int(i) for i in order if bm25_scores[i] > 0]

        fused = rrf([[int(i) for i in vector_rank], bm25_rank], cfg.rrf_k)
        in_bm25 = set(bm25_rank)

        def keep(i: int) -> bool:
            if sims is None:
                return True
            # Keyword matches get a looser similarity floor than vector-only hits.
            floor = cfg.min_similarity / 2 if i in in_bm25 else cfg.min_similarity
            return float(sims[i]) >= floor

        ranked = (i for i in sorted(fused, key=fused.get, reverse=True) if keep(i))
        best = self._distinct(index, ranked, _duplicate_similarity(cfg), top_k)
        if not best:
            return []

        id_list = [int(index.chunk_ids[i]) for i in best]
        placeholders = ",".join("?" * len(id_list))
        rows = self.db.all(
            f"""SELECT c.id, c.document_id, c.idx, c.text, d.filename FROM chunks c
                JOIN documents d ON d.id = c.document_id WHERE c.id IN ({placeholders})""",
            id_list,
        )
        by_id = {r["id"]: r for r in rows}
        hits = []
        for i in best:
            row = by_id.get(int(index.chunk_ids[i]))
            if row is None:  # deleted meanwhile
                continue
            hits.append(Hit.from_row(
                row,
                similarity=None if sims is None else float(sims[i]),
                bm25=None if bm25_scores is None else float(bm25_scores[i]),
                score=fused[i],
            ))
        return hits
