import uuid
import pytest
from app.rag.embeddings import embed_dense
from app.rag.sparse import embed_sparse
from app.rag.store import (
    get_client,
    ensure_collection,
    upsert_chunks,
    query,
    delete_source,
)

COLLECTION = "docs_test_integration"

@pytest.fixture(scope="module")
def qdrant_available():
    try:
        get_client().get_collections()
        return True
    except Exception:
        pytest.skip("Qdrant is not running; skipping integration tests")

@pytest.mark.integration
def test_upsert_and_query(qdrant_available):
    coll = f"{COLLECTION}_{uuid.uuid4().hex[:6]}"
    client = get_client()
    ensure_collection(collection=coll, quantization="none")
    chunks = [
        "FastAPI - это асинхронный веб-фреймворк для Python.",
        "Qdrant - векторная база данных с поддержкой HNSW.",
        "RRF - Reciprocal Rank Fusion для гибридного поиска.",
    ]
    dense = embed_dense(chunks)
    sparse = embed_sparse(chunks)
    metas = [{"source": "test", "chunk": i, "text": chunks[i], "tenant_id": "t1"} for i in range(3)]
    ids = [f"p-{i}" for i in range(3)]

    upsert_chunks(dense, sparse, metas, ids, collection=coll)

    res_dense = query(
        dense[1], sparse[1],
        top_k=3, tenant_id="t1", hybrid=False, collection=coll,
    )
    assert len(res_dense) == 3
    assert "Qdrant" in (res_dense[0].payload or {}).get("text", "")

    res_hybrid = query(
        dense[1], sparse[1],
        top_k=3, tenant_id="t1", hybrid=True, collection=coll,
    )
    assert len(res_hybrid) >= 1

    res_other = query(
        dense[1], sparse[1],
        top_k=3, tenant_id="other", hybrid=True, collection=coll,
    )
    assert len(res_other) == 0

    client.delete_collection(collection_name=coll)