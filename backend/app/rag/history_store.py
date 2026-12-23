import uuid
from datetime import datetime, timezone
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue,
)

from app.config import settings
from app.rag.embeddings import embed_dense_one

HISTORY_COLLECTION = "chat_history"


@lru_cache(maxsize=1)
def _client() -> QdrantClient:
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
        prefer_grpc=False,
    )


def ensure_history_collection() -> None:
    client = _client()
    existing = {c.name for c in client.get_collections().collections}
    if HISTORY_COLLECTION not in existing:
        client.create_collection(
            collection_name=HISTORY_COLLECTION,
            vectors_config=VectorParams(
                size=settings.embedding_dim,
                distance=Distance.COSINE,
            ),
        )
    try:
        client.create_payload_index(
            collection_name=HISTORY_COLLECTION,
            field_name="session_id",
            field_schema="keyword",
        )
    except Exception:
        pass


def add_history_message(session_id: str, role: str, text: str) -> None:
    ensure_history_collection()
    vec = embed_dense_one(text)
    point = PointStruct(
        id=str(uuid.uuid4()),
        vector=vec,
        payload={
            "session_id": session_id,
            "role": role,
            "text": text,
            "created_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    _client().upsert(collection_name=HISTORY_COLLECTION, points=[point])


def search_history(session_id: str, query: str, top_k: int = 3) -> list[dict]:
    ensure_history_collection()
    vec = embed_dense_one(query)
    qfilter = Filter(
        must=[FieldCondition(key="session_id", match=MatchValue(value=session_id))]
    )
    res = _client().query_points(
        collection_name=HISTORY_COLLECTION,
        query=vec,
        limit=top_k,
        query_filter=qfilter,
        with_payload=True,
    )
    return [
        {"role": p.payload.get("role"), "text": p.payload.get("text"), "score": p.score}
        for p in res.points
    ]