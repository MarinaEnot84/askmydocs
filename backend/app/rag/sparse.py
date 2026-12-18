from functools import lru_cache
from fastembed import SparseTextEmbedding
from app.config import settings

@lru_cache(maxsize=1)
def get_sparse_model() -> SparseTextEmbedding:
    return SparseTextEmbedding(model_name=settings.sparse_model)

def embed_sparse(texts: list[str]):
    """Возвращает список SparseEmbedding (у каждого .indices и .values — np.ndarray)."""
    return list(get_sparse_model().embed(texts))