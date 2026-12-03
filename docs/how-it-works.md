# How it works

[← Back to the README](../README.md)

## From texts to passages

Uploads are processed in the background. HistFig extracts the text, splits it into passages at
paragraph and sentence boundaries (Chinese and Western punctuation), sends them to the embedding
model in batches, and stores everything in SQLite. If HistFig is stopped midway, it continues where
it left off on the next start.

**Passage size** is counted in Chinese characters, with about three letters of English (or any other
alphabet) counting as one, because a character carries about as much as three letters. So passages
hold a similar amount of text in any language: 1000 is about 1000 Chinese characters or 500 English
words. Consecutive passages overlap a little, so sentences at the edges aren't lost.

## Finding passages for a question

1. **Hybrid search.** Vector similarity (meaning) and keyword search (BM25) each propose candidates,
   merged with reciprocal rank fusion. Keywords are words (jieba segments Chinese), English words
   are stemmed (rivers → river), and pairs of neighbouring words are added, so a shared phrase
   counts for more. Matches only by meaning must reach `min_similarity`.
2. **Duplicates are left out.** Of passages with the same text (ignoring spacing and case), or with
   vectors at least `duplicate_similarity` alike, only the best ranked is kept. So the same book
   uploaded twice, say as a PDF and as a TXT, doesn't fill the results with copies. You can turn this
   off in Settings (`remove_duplicates`).
3. **Reranking** (optional). A reranker model reads the question together with each of the best
   `candidates` passages and orders them by how well they answer it. It's more precise than search
   alone, and adds a few seconds and a small cost per question. If the reranker fails, the search
   order is used, with a warning.
4. The best `top_k` passages go to the chat model with the question, numbered so the answer can
   cite them.

With agent search, the chat model runs these searches itself, as often as it needs to; duplicates
are also left out across its searches.

## Development

```bash
uv sync
uv run pytest
```

The code is in `src/histfig/`:
- **Core:** `config.py`, `wizard.py`, `cli.py`, `db.py` and `agent.py`.
- **Packages:**
  - `providers/`: chat, embedding and rerank clients
  - `ingest/`: extracting and chunking texts
  - `retrieval/`: search
  - `server/`: the API
- **Browser UI:** `static/`, in plain JavaScript with no build step.
