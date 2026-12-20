"""Mistral embeddings with a dependency-free fallback for hosted demos."""

import hashlib
import math
import re

from mistralai.client import Mistral

from app.config import MISTRAL_API_KEY, MISTRAL_MODEL

_client = None


def _get_client() -> Mistral:
    global _client
    if _client is None:
        if not MISTRAL_API_KEY:
            raise RuntimeError(
                "MISTRAL_API_KEY is not set. Add it to backend/.env "
                "(get a free key at https://console.mistral.ai/api-keys)."
            )
        _client = Mistral(api_key=MISTRAL_API_KEY)
    return _client


def _hashed_embedding(text: str, dimensions: int = 384) -> list[float]:
    vector = [0.0] * dimensions
    tokens = re.findall(r"[A-Za-z0-9]+", text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        position = int.from_bytes(digest[:4], "little") % dimensions
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[position] += sign

    norm = math.sqrt(sum(value * value for value in vector))
    if norm:
        vector = [value / norm for value in vector]
    return vector


def _embed(texts: list[str]) -> list[list[float]]:
    try:
        client = _get_client()
        response = client.embeddings.create(model=MISTRAL_MODEL, inputs=texts)
        return [item.embedding for item in response.data]
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        message = str(exc).lower()
        if status not in (402, 401) and "subscription" not in message and "api budget" not in message:
            raise
        return [_hashed_embedding(text) for text in texts]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document/chunk texts."""
    return _embed(texts)


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return _embed([text])[0]


def _fallback_hash(text: str) -> list[float]:
    """Generate a deterministic hash-based embedding for the fallback."""
    # Normalize the text to ensure consistent hashing
    text = re.sub(r"\s+", " ", text.strip())

    # Create a hash of the text
    hash_object = hashlib.sha256(text.encode("utf-8"))
    hash_digest = hash_object.hexdigest()

    # Convert the hash to a list of floats
    # Using a simple scheme: convert each pair of hex digits to a float in [0, 1]
    embedding = [
        int(hash_digest[i : i + 2], 16) / 255.0 for i in range(0, len(hash_digest), 2)
    ]

    # Normalize the embedding to have unit length
    norm = math.sqrt(sum(x * x for x in embedding))
    if norm > 0:
        embedding = [x / norm for x in embedding]

    return embedding


def embed_documents_fallback(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document/chunk texts using the fallback method."""
    return [_fallback_hash(text) for text in texts]


def embed_query_fallback(text: str) -> list[float]:
    """Embed a single query string using the fallback method."""
    return _fallback_hash(text)
