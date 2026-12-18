from functools import lru_cache
import numpy as np
from sentence_transformers import SentenceTransformer
from app.config import settings

@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model)

def embed_dense(texts: list[str]) -> np.ndarray:
    """Возвращает np.ndarray shape (N, D) dtype float32, нормализованный."""
    vecs = get_model().encode(texts, normalize_embeddings=True)
    return np.asarray(vecs, dtype=np.float32)

def embed_dense_one(text: str) -> np.ndarray:
    return embed_dense([text])[0]