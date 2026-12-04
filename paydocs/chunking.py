"""Split loaded Documents into chunks for embedding.

E0 uses a deliberately naive splitter (fixed ~1000 characters, 150 overlap) so later
experiments, such as heading-aware chunking in E1, have a clear baseline to beat.

Every chunk keeps its page's metadata and gets two more fields:
  chunk_index  position of the chunk within its page (0, 1, 2, ...)
  chunk_id     stable UUID from source_url + chunk_index, so re-ingesting the same
               chunks overwrites them in the vector store instead of duplicating them
"""
import uuid

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_id_for(source_url, chunk_index):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_url}#{chunk_index}"))


def chunk_docs(docs, chunk_size=1000, chunk_overlap=150):
    """Split each Document into chunks. Returns a flat list[Document]."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = []
    for doc in docs:
        pieces = splitter.split_text(doc.page_content)
        for i, text in enumerate(pieces):
            metadata = {
                **doc.metadata,
                "chunk_index": i,
                "chunk_id": chunk_id_for(doc.metadata["source_url"], i),
            }
            chunks.append(Document(page_content=text, metadata=metadata))
    return chunks


if __name__ == "__main__":
    import random
    import statistics
    from collections import Counter

    import yaml

    from paydocs.loading import load_docs

    with open("configs/e0_baseline.yaml") as f:
        cfg = yaml.safe_load(f)["chunking"]

    docs = load_docs()
    chunks = chunk_docs(docs, cfg["chunk_size"], cfg["chunk_overlap"])
    lengths = [len(c.page_content) for c in chunks]

    print(f"{len(docs)} documents -> {len(chunks)} chunks "
          f"(chunk_size={cfg['chunk_size']}, overlap={cfg['chunk_overlap']})")
    print(f"chunk length: min {min(lengths)}, median {statistics.median(lengths):.0f}, max {max(lengths)}")
    print(f"chunks under 200 chars: {sum(n < 200 for n in lengths)}\n")

    print("chunks per page:")
    for name, n in Counter(c.metadata["file_name"] for c in chunks).most_common():
        print(f"  {n:4d}  {name}")

    print("\n3 random chunks (read them: if they look bad to you, they look bad to the model)")
    random.seed(0)
    for c in random.sample(chunks, 3):
        print("-" * 80)
        print(f"{c.metadata['file_name']}  chunk {c.metadata['chunk_index']}  ({len(c.page_content)} chars)")
        print(c.page_content)
