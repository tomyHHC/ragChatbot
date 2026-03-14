import os
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536


def embed(text: str) -> list[float]:
    """Return embedding vector for a single text string."""
    response = _client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text.replace("\n", " "),
    )
    return response.data[0].embedding


def embed_batch(texts: list[str]) -> list[list[float]]:
    """Return embedding vectors for multiple texts in one API call."""
    cleaned = [t.replace("\n", " ") for t in texts]
    response = _client.embeddings.create(model=EMBEDDING_MODEL, input=cleaned)
    return [item.embedding for item in response.data]
