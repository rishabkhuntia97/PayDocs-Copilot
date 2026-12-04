# PayDocs Copilot

A cited, evaluated Q&A assistant over payments documentation. Ask a question about payments (webhooks, refunds, disputes, idempotency, ...) and get an answer that cites the exact documentation page it came from — with an eval suite that measures whether each retrieval technique actually helps.

The corpus starts with Stripe's public docs; US payment regulations (Regulation E, Regulation Z) are added in Phase 2 to give routing and hybrid search a real job.

## Results

Each experiment changes one thing from the baseline and is scored on the same fixed question set.

| Run | Change | Hit@4 | MRR | Correct | Faithful | Tokens/q |
|-----|--------|-------|-----|---------|----------|----------|
| E0  | Baseline: 1000-char chunks, k=4 | – | – | – | – | – |

_Scores are filled in once the golden question set and eval harness are in place._

## Status

**Phase 1 — baseline (in progress)**

| Step | | |
|---|---|---|
| 1. Fetch docs | ✅ | 24 hand-picked Stripe pages across 8 topics, saved as Markdown |
| 2. Load | ✅ | Files → LangChain `Document`s with source URL, topic, date and title as metadata |
| 3. Chunk (naive) | ✅ | Recursive splitter, 1000 chars / 150 overlap → 898 chunks |
| 4. Embed and store | ✅ | Gemini `gemini-embedding-001` (3072 dims) → Qdrant, idempotent re-ingestion |
| 5. Test retrieval by hand | ⏳ | `scripts/search.py` |
| 6. Golden question set | ⬜ | 10–20 questions labelled with their source page |
| 7. Generate answers with citations | ⬜ | |
| 8. Run the eval (E0) | ⬜ | Hit@k, MRR, correctness, faithfulness, tokens/query |
| 9. Improve, one change at a time | ⬜ | Heading-aware chunking, hybrid BM25 + RRF, re-ranking, ... |

## How it works

```
Indexing (runs once)
  scripts/fetch_stripe_docs.py   download pages as Markdown + source header
  paydocs/loading.py             split header → metadata, body → page_content
  paydocs/chunking.py            split pages into chunks, give each a stable chunk_id
  scripts/ingest.py              embed chunks and upsert them into Qdrant

Query (every question)
  embed the question → nearest chunks in Qdrant → (next) prompt + LLM → answer with citations
```

### Design decisions

- **Naive baseline on purpose.** E0 uses the simplest reasonable settings so every later technique has a clear before/after.
- **Stable chunk IDs.** Each chunk's ID is a UUID derived from its page URL + position, so re-running ingestion overwrites instead of duplicating.
- **Metadata travels with every chunk.** `source_url` powers citations and scoring; `topic` enables metadata filters in Phase 2.
- **Vector store behind one file.** Only `paydocs/vectorstore.py` knows about Qdrant, so it can be swapped for Chroma or pgvector and compared on the same eval.
- **Experiments are configs, not code edits.** Each run is a YAML file in `configs/`; results are saved per run in `results/`.
- **Eval labels use page URLs, not chunk IDs,** so they stay valid when chunking changes.

### Observations so far (to verify against E0 scores)

- `testing.md` produces 204 of 898 chunks (23%) and may crowd out other topics.
- Quickstart pages repeat the same step for many languages, creating near-duplicate chunks.
- 63 chunks are under 200 characters (stray headings and fragments).

## Project structure

```
configs/e0_baseline.yaml       experiment settings (chunking, model, k)
scripts/
  fetch_stripe_docs.py         download the corpus
  ingest.py                    load → chunk → embed → store
  search.py                    show the top-k chunks for a question
paydocs/
  loading.py                   Markdown files → Documents
  chunking.py                  Documents → chunks with metadata and IDs
  embeddings.py                embedding model setup
  vectorstore.py               the only Qdrant-specific code
evals/golden.jsonl             golden question set (in progress)
results/                       one JSON file per eval run
docker-compose.yml             Qdrant (pinned to v1.15.5 to match qdrant-client)
```

## Setup

Requires Python 3.11+, Docker, and a Google Cloud project with Vertex AI enabled.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                       # fill in PAYDOCS_CONTACT and GOOGLE_CLOUD_PROJECT
gcloud auth application-default login      # credentials for Vertex AI
docker compose up -d                       # Qdrant; dashboard at http://localhost:6333/dashboard

python scripts/fetch_stripe_docs.py        # download the docs into data/stripe_docs/
python -m scripts.ingest                   # chunk, embed and store (calls Vertex AI)
python -m scripts.search "How do I verify a webhook signature?"
```

Embedding and search call Vertex AI, which is billed to your Google Cloud project; set a budget alert.

Downloaded docs and the Qdrant database are not committed. The fetch script records each page's source URL and fetch date, so anyone can rebuild the same corpus.
