import uuid
from pathlib import Path
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_dense
from app.rag.sparse import embed_sparse
from app.rag.store import delete_source, upsert_chunks
from app.config import settings

SUPPORTED = {".md", ".txt", ".py"}

def ingest_file(path: Path, tenant_id: str, collection: str | None = None) -> int:
    text = path.read_text(encoding="utf-8", errors="ignore")
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        return 0

    dense = embed_dense(chunks)
    sparse = embed_sparse(chunks)

    ids = [
        str(uuid.uuid5(uuid.NAMESPACE_URL, f"{tenant_id}:{path}:{i}"))
        for i in range(len(chunks))
    ]
    metadatas = [
        {
            "source": str(path),
            "chunk": i,
            "text": chunks[i],
            "tenant_id": tenant_id,
        }
        for i in range(len(chunks))
    ]

    delete_source(str(path), tenant_id, collection)
    upsert_chunks(dense, sparse, metadatas, ids, collection)
    return len(chunks)

def ingest_dir(dir_path: str, tenant_id: str | None = None, collection: str | None = None) -> int:
    tenant_id = tenant_id or settings.default_tenant
    total = 0
    for p in Path(dir_path).rglob("*"):
        if p.is_file() and p.suffix.lower() in SUPPORTED:
            total += ingest_file(p, tenant_id, collection)
    return total