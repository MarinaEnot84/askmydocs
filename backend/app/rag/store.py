from functools import lru_cache
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    SparseVectorParams,
    SparseVector,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    FilterSelector,
    PayloadSchemaType,
    KeywordIndexParams,
    Prefetch,
    FusionQuery,
    Fusion,
    ScalarQuantization,
    ScalarQuantizationConfig,
    ScalarType,
    BinaryQuantization,
    BinaryQuantizationConfig,
)
from app.config import settings

@lru_cache(maxsize=1)
def get_client() -> QdrantClient:
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
    )

def _quantization_config(quantization: str):
    if quantization == "scalar":
        return ScalarQuantization(
            scalar=ScalarQuantizationConfig(
                type=ScalarType.INT8,
                quantile=0.99,
                always_ram=True,
            )
        )
    if quantization == "binary":
        return BinaryQuantization(
            binary=BinaryQuantizationConfig(always_ram=True)
        )
    return None

def _create_tenant_index(client: QdrantClient, collection: str):
    """is_tenant=True — оптимизация под мультитенантность в Qdrant."""
    try:
        client.create_payload_index(
            collection_name=collection,
            field_name="tenant_id",
            field_schema=KeywordIndexParams(type="keyword", is_tenant=True),
        )
    except Exception:
        try:
            client.create_payload_index(
                collection_name=collection,
                field_name="tenant_id",
                field_schema=PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass

def ensure_collection(collection: str | None = None, quantization: str | None = None) -> QdrantClient:
    collection = collection or settings.collection_name
    quantization = quantization if quantization is not None else settings.quantization

    client = get_client()
    existing = {c.name for c in client.get_collections().collections}
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config={
                "dense": VectorParams(
                    size=settings.embedding_dim,
                    distance=Distance.COSINE,
                ),
            },
            sparse_vectors_config={
                "sparse": SparseVectorParams(),
            },
            quantization_config=_quantization_config(quantization),
        )
    try:
        client.create_payload_index(
            collection_name=collection,
            field_name="source",
            field_schema=PayloadSchemaType.KEYWORD,
        )
        client.create_payload_index(
            collection_name=collection,
            field_name="chunk",
            field_schema=PayloadSchemaType.INTEGER,
        )
    except Exception:
        pass
    _create_tenant_index(client, collection)
    return client


def delete_source(source: str, tenant_id: str, collection: str | None = None) -> None:
    collection = collection or settings.collection_name
    ensure_collection(collection).delete(
        collection_name=collection,
        points_selector=FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(key="source", match=MatchValue(value=source)),
                    FieldCondition(key="tenant_id", match=MatchValue(value=tenant_id)),
                ]
            )
        ),
    )

def upsert_chunks(
    dense_vectors,
    sparse_vectors,
    metadatas: list[dict],
    ids: list[str],
    collection: str | None = None,
) -> None:
    collection = collection or settings.collection_name
    points = []
    for i in range(len(ids)):
        sv = sparse_vectors[i]
        points.append(
            PointStruct(
                id=ids[i],
                vector={
                    "dense": dense_vectors[i],
                    "sparse": SparseVector(
                        indices=sv.indices.tolist(),
                        values=sv.values.tolist(),
                    ),
                },
                payload=metadatas[i],
            )
        )
    ensure_collection(collection).upsert(collection_name=collection, points=points)

def _build_filter(tenant_id: str, where: dict | None = None) -> Filter:
    conditions = [
        FieldCondition(key="tenant_id", match=MatchValue(value=tenant_id))
    ]
    if where:
        for k, v in where.items():
            conditions.append(FieldCondition(key=k, match=MatchValue(value=v)))
    return Filter(must=conditions)

def query(
    dense_vector,
    sparse_vector,
    top_k: int = 5,
    tenant_id: str | None = None,
    where: dict | None = None,
    hybrid: bool | None = None,
    collection: str | None = None,
):
    """
    Возвращает список ScoredPoint.
    hybrid=True: dense + sparse через prefetch и RRF fusion.
    hybrid=False: только dense.
    """
    collection = collection or settings.collection_name
    tenant_id = tenant_id or settings.default_tenant
    hybrid = settings.hybrid if hybrid is None else hybrid

    qfilter = _build_filter(tenant_id, where)
    client = ensure_collection(collection)

    if hybrid:
        prefetch_limit = top_k * 4
        result = client.query_points(
            collection_name=collection,
            prefetch=[
                Prefetch(query=dense_vector, using="dense", limit=prefetch_limit, filter=qfilter),
                Prefetch(
                    query=SparseVector(
                        indices=sparse_vector.indices.tolist(),
                        values=sparse_vector.values.tolist(),
                    ),
                    using="sparse",
                    limit=prefetch_limit,
                    filter=qfilter,
                ),
            ],
            query=FusionQuery(fusion=Fusion.RRF),
            limit=top_k,
            query_filter=qfilter,
            with_payload=True,
            with_vectors=False,
        )
    else:
        result = client.query_points(
            collection_name=collection,
            query=dense_vector,
            using="dense",
            limit=top_k,
            query_filter=qfilter,
            with_payload=True,
            with_vectors=False,
        )
    return result.points