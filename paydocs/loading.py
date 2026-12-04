"""Load downloaded Stripe docs into LangChain Documents.

Each file in data/stripe_docs/ starts with a header line written by
scripts/fetch_stripe_docs.py:

    <!-- source: <url> | topic: <topic> | fetched: <date> | title: <title> -->

load_docs() splits that header off: the article text becomes page_content and the
header fields become metadata, so every later step can cite and filter by source.
"""
import pathlib
import re

from langchain_core.documents import Document

DEFAULT_DOCS_DIR = pathlib.Path("data/stripe_docs")

HEADER_RE = re.compile(r"^<!--(.*?)-->\s*\n", re.DOTALL)
# Header field name -> metadata key
FIELD_NAMES = {"source": "source_url", "topic": "topic", "fetched": "fetched_at", "title": "title"}


def parse_header(header_body):
    """Turn ' source: X | topic: Y | ... ' into {'source_url': X, 'topic': Y, ...}."""
    metadata = {}
    for part in header_body.split("|"):
        key, sep, value = part.partition(":")   # split on the FIRST colon only (URLs contain colons)
        key = key.strip()
        if sep and key in FIELD_NAMES:
            metadata[FIELD_NAMES[key]] = value.strip()
    return metadata


def load_file(path):
    """Load one file into a Document. Raises ValueError if the header is missing."""
    path = pathlib.Path(path)
    text = path.read_text(encoding="utf-8")
    match = HEADER_RE.match(text)
    if not match:
        raise ValueError(f"{path}: missing source header on line 1")
    metadata = parse_header(match.group(1))
    if "source_url" not in metadata:
        raise ValueError(f"{path}: header has no 'source' field")
    metadata["file_name"] = path.name
    return Document(page_content=text[match.end():].strip(), metadata=metadata)


def load_docs(docs_dir=DEFAULT_DOCS_DIR):
    """Load every .md file in docs_dir, in a stable (sorted) order."""
    docs_dir = pathlib.Path(docs_dir)
    paths = sorted(docs_dir.glob("*.md"))
    if not paths:
        raise FileNotFoundError(f"No .md files in {docs_dir}. Run scripts/fetch_stripe_docs.py first.")
    return [load_file(p) for p in paths]


if __name__ == "__main__":
    docs = load_docs()
    print(f"Loaded {len(docs)} documents\n")
    example = next(d for d in docs if d.metadata["topic"] == "disputes")
    print("metadata:", example.metadata)
    print("page_content (first 300 chars):")
    print(example.page_content[:300])
