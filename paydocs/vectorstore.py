"""The only file that knows about Qdrant.

Everything else asks for a vector store through get_vectorstore(), so swapping
Qdrant for Chroma or pgvector later only changes this file.
"""
import os

from dotenv import load_dotenv
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

load_dotenv()


def get_client():
    return QdrantClient(url=os.environ.get("QDRANT_URL", "http://localhost:6333"))


def get_vectorstore(collection, embeddings, create=False):
    """Return a LangChain vector store for `collection`.

    With create=True the collection is created if it doesn't exist yet, sized to
    the embedding model's vector length, using cosine distance.
    """
    client = get_client()
    if create and not client.collection_exists(collection):
        dims = len(embeddings.embed_query("dimension probe"))
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=dims, distance=Distance.COSINE),
        )
    return QdrantVectorStore(client=client, collection_name=collection, embedding=embeddings)


def count(collection):
    return get_client().count(collection_name=collection, exact=True).count
