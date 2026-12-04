"""Load -> chunk -> embed -> store, for one experiment config.

    python scripts/ingest.py                         # uses configs/e0_baseline.yaml
    python scripts/ingest.py configs/e1_xxx.yaml

Safe to re-run: each chunk is stored under its chunk_id, so running again
overwrites the same points instead of adding duplicates.
"""
import sys
import time

import yaml

from paydocs.chunking import chunk_docs
from paydocs.embeddings import get_embeddings
from paydocs.loading import load_docs
from paydocs.vectorstore import count, get_vectorstore

BATCH_SIZE = 50


def main(config_path="configs/e0_baseline.yaml"):
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    docs = load_docs(cfg["corpus"]["docs_dir"])
    chunks = chunk_docs(docs, cfg["chunking"]["chunk_size"], cfg["chunking"]["chunk_overlap"])
    print(f"{len(docs)} documents -> {len(chunks)} chunks")

    collection = cfg["vectorstore"]["collection"]
    store = get_vectorstore(collection, get_embeddings(cfg["embeddings"]["model"]), create=True)

    start = time.time()
    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i:i + BATCH_SIZE]
        store.add_documents(batch, ids=[c.metadata["chunk_id"] for c in batch])
        print(f"  stored {min(i + BATCH_SIZE, len(chunks))}/{len(chunks)}")

    print(f"\nDone in {time.time() - start:.0f}s. "
          f"Collection '{collection}' now holds {count(collection)} points "
          f"(should equal {len(chunks)}).")
    print("Browse it at http://localhost:6333/dashboard")


if __name__ == "__main__":
    main(*sys.argv[1:])
