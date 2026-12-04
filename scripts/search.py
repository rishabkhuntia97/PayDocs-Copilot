"""Ask a question and see which chunks the vector search returns (Phase 1, step 5).

    python -m scripts.search "How do I verify a webhook signature?"
    python -m scripts.search "How do I verify a webhook signature?" -k 8 --full

Uses the collection, embedding model and k from the config (default E0).
Each run embeds the question once through Vertex AI (a small paid call).
"""
import argparse
import textwrap

import yaml

from paydocs.embeddings import get_embeddings
from paydocs.vectorstore import get_vectorstore

PREVIEW_CHARS = 400


def main():
    parser = argparse.ArgumentParser(description="Show the top-k chunks for a question.")
    parser.add_argument("question", help="the question to search for, in quotes")
    parser.add_argument("-k", type=int, help="how many chunks to return (default: config's k)")
    parser.add_argument("--config", default="configs/e0_baseline.yaml")
    parser.add_argument("--full", action="store_true", help="print whole chunks, not a preview")
    args = parser.parse_args()

    with open(args.config) as f:
        cfg = yaml.safe_load(f)
    k = args.k or cfg["retrieval"]["k"]

    store = get_vectorstore(cfg["vectorstore"]["collection"], get_embeddings(cfg["embeddings"]["model"]))
    results = store.similarity_search_with_score(args.question, k=k)

    print(f"\nQ: {args.question}")
    print(f"top {k} from '{cfg['vectorstore']['collection']}' (score = cosine similarity, higher is closer)\n")
    for rank, (doc, score) in enumerate(results, 1):
        m = doc.metadata
        print(f"#{rank}  score {score:.3f}  |  {m['file_name']}  chunk {m['chunk_index']}  |  topic: {m['topic']}")
        print(f"    {m['source_url']}")
        text = doc.page_content if args.full else doc.page_content[:PREVIEW_CHARS]
        print(textwrap.indent(text, "    │ "))
        if not args.full and len(doc.page_content) > PREVIEW_CHARS:
            print(f"    │ ... ({len(doc.page_content) - PREVIEW_CHARS} more chars, use --full)")
        print()


if __name__ == "__main__":
    main()
