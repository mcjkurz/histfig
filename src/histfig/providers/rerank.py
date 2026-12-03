"""Reranker backends behind one interface: ``rerank(query, texts) -> scores``.

A reranker reads the question together with each passage (unlike embeddings, which compare
two separately made vectors), so it judges relevance more precisely, but it is too slow to
run over a whole corpus: it only re-orders the candidates that search already found.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import httpx

from histfig.config import RerankConfig
from histfig.providers.chat import ProviderError, _error_text, _headers


class Reranker:
    def __init__(self, cfg: RerankConfig, key: Callable[[], str] | None = None):
        self.cfg = cfg
        self.key = key or cfg.resolved_key  # e.g. Config.rerank_key, to share the chat key

    async def rerank(self, query: str, texts: list[str]) -> list[float]:
        """One score per text, in the order given; higher = more relevant."""
        raise NotImplementedError


async def check_reranker(reranker: Reranker) -> str:
    """One tiny request (Settings' Test button, `histfig doctor`); raises on failure."""
    scores = await reranker.rerank("Where was Confucius born?",
                                   ["Confucius was born in the state of Lu.", "The weather is mild today."])
    if not scores[0] > scores[1]:
        raise ProviderError(f"The reranker answered, but ranked an unrelated passage first (scores {scores}).")
    return f"relevant passage scored {scores[0]:.2f}, unrelated one {scores[1]:.2f}"


class HTTPReranker(Reranker):
    """POST {base_url}/rerank {model, query, documents} -> {results: [{index, relevance_score}]}:
    the format of OpenRouter, Cohere, Jina, Voyage, vLLM and llama.cpp's server."""

    retries = 3

    async def rerank(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        url = self.cfg.base_url.rstrip("/") + "/rerank"
        payload = {"model": self.cfg.model, "query": query, "documents": texts, "top_n": len(texts)}
        headers = _headers(self.key())
        last_error = ""
        async with httpx.AsyncClient(timeout=httpx.Timeout(self.cfg.timeout, connect=15)) as client:
            for attempt in range(self.retries):
                try:
                    resp = await client.post(url, json=payload, headers=headers)
                except httpx.HTTPError as e:
                    last_error = f"Could not reach {url}: {e!r}"
                else:
                    if resp.status_code == 200:
                        return _scores(resp.json(), len(texts))
                    last_error = _error_text(resp)
                    if resp.status_code not in (408, 409, 429) and resp.status_code < 500:
                        break  # not retryable (bad model name, bad key, ...)
                await asyncio.sleep(2**attempt)
        raise ProviderError(last_error)


def _scores(body, n: int) -> list[float]:
    """Scores in the order of the documents sent (results come sorted best first)."""
    results = body.get("results") if isinstance(body, dict) else None
    if not isinstance(results, list):
        raise ProviderError(f"Unexpected reply from the reranker: {str(body)[:200]}")
    scores = [float("-inf")] * n  # a passage the reply leaves out goes last
    for r in results:
        try:
            i = int(r["index"])
            score = float(r.get("relevance_score", r.get("score")))
        except (KeyError, TypeError, ValueError) as e:
            raise ProviderError(f"Unexpected result from the reranker: {str(r)[:200]}") from e
        if 0 <= i < n:
            scores[i] = score
    return scores


class CrossEncoderReranker(Reranker):
    """Runs a sentence-transformers CrossEncoder in-process (optional `local` extra)."""

    _model = None

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as e:
                raise ProviderError(
                    "sentence-transformers is not installed. Install it with "
                    "`uv sync --extra local` (or `pip install sentence-transformers`)."
                ) from e
            self._model = CrossEncoder(self.cfg.model)
        return self._model

    async def rerank(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []

        def run():
            return [float(s) for s in self._load().predict([(query, t) for t in texts])]

        return await asyncio.to_thread(run)


def make_reranker(cfg: RerankConfig, key: Callable[[], str] | None = None) -> Reranker:
    if cfg.provider == "sentence_transformers":
        return CrossEncoderReranker(cfg)
    return HTTPReranker(cfg, key)
