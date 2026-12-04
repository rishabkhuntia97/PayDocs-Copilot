"""The embedding model, set up in one place.

Uses Gemini through Vertex AI (GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION and
GOOGLE_GENAI_USE_VERTEXAI come from .env). The same model must embed both the
chunks and the questions, or they won't be comparable.
"""
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()


def get_embeddings(model="gemini-embedding-001"):
    return GoogleGenerativeAIEmbeddings(model=model)
